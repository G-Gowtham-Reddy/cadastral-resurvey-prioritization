"""
Two-Tier Cadastral Parcel Grouping & Discrepancy Profiling Engine.

Tier 1: Global signature clustering grouping parcels by land-use and record-consistency profiles.
Tier 2: Spatial micro-clustering and survey route optimization within high-priority tiers.
"""

import numpy as np
import pandas as pd
import geopandas as gpd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score
from typing import Dict, List, Tuple, Any


def fit_optimal_clusters(
    X: np.ndarray,
    min_k: int = 3,
    max_k: int = 6,
    random_state: int = 42
) -> Tuple[KMeans, int, float, Dict[int, float]]:
    """
    Evaluates silhouette scores across k in [min_k, max_k] and returns the best model.
    """
    scaler = StandardScaler()
    X_scaled = np.clip(scaler.fit_transform(X), -3.0, 3.0)
    min_cluster_size = max(10, int(len(X) * 0.02))

    best_k = min_k
    best_score = -1.0
    best_model = None
    scores = {}

    for k in range(min_k, max_k + 1):
        model = KMeans(n_clusters=k, init="k-means++", n_init=15, random_state=random_state)
        labels = model.fit_predict(X_scaled)
        counts = np.bincount(labels)
        score = float(silhouette_score(X_scaled, labels))
        scores[k] = round(score, 4)
        
        # Ensure operational viability: do not select k that produces degenerate micro-clusters (<2%)
        if min(counts) < min_cluster_size:
            continue

        if score > best_score:
            best_score = score
            best_k = k
            best_model = model

    if best_model is None:
        best_model = KMeans(n_clusters=min_k, init="k-means++", n_init=15, random_state=random_state).fit(X_scaled)
        best_k = min_k
        best_score = scores.get(min_k, 0.40)

    return best_model, best_k, best_score, scores


def rank_and_label_clusters(
    gdf: gpd.GeoDataFrame,
    labels: np.ndarray
) -> Tuple[gpd.GeoDataFrame, List[Dict[str, Any]]]:
    """
    Ranks clusters by average composite discrepancy index, assigns descriptive
    domain names and operational survey recommendations, and computes the
    full Record-Discrepancy Profile for each group.
    """
    df = gdf.copy()
    df["raw_cluster"] = labels

    # Compute mean composite discrepancy for each cluster to rank them
    cluster_means = df.groupby("raw_cluster")["composite_discrepancy_index"].mean()
    # Rank descending: 0 is highest discrepancy (Priority 1)
    sorted_clusters = cluster_means.sort_values(ascending=False).index.tolist()
    remap = {old_id: new_id for new_id, old_id in enumerate(sorted_clusters)}
    df["cluster_id"] = df["raw_cluster"].map(remap)

    profiles = []
    num_clusters = len(sorted_clusters)

    # Standard palette for clusters
    tier_colors = [
        "#E53935",  # Vibrant Red: Critical Urgent Priority
        "#FB8C00",  # Dark Orange: High Priority
        "#FDD835",  # Gold / Yellow: Moderate Priority
        "#43A047",  # Vibrant Green: Routine / Low Priority
        "#1E88E5",  # Blue
        "#8E24AA",  # Purple
    ]

    for c_id in range(num_clusters):
        c_df = df[df["cluster_id"] == c_id]
        mean_area = float(c_df["area_discrepancy_score"].mean())
        mean_lu = float(c_df["landuse_mismatch_score"].mean())
        mean_bound = float(c_df["boundary_irregularity_score"].mean())
        mean_tenure = float(c_df["tenure_dormancy_score"].mean())
        mean_cdi = float(c_df["composite_discrepancy_index"].mean())
        count = int(len(c_df))
        total_ha = float(c_df["gis_area_ha"].sum())

        # Determine semantic cluster profile based on dominant signature feature
        scores = {
            "area": mean_area,
            "landuse": mean_lu,
            "boundary": mean_bound,
            "tenure": mean_tenure
        }
        dominant_feature = max(scores, key=scores.get)

        used_names = [p["cluster_name"] for p in profiles]
        
        # Rank-based dynamic tier assignment:
        # Cluster 0 is always the top-priority tier
        if c_id == 0:
            priority_tier = "Tier 1: Immediate Field Resurvey"
            if dominant_feature == "boundary":
                cluster_name = "Critical Boundary & Area Conflict"
                action = "Deploy Drone DGPS survey team; reconcile digitized boundaries with RoR Jamabandi; notify adjacent landholders."
            elif dominant_feature == "area":
                cluster_name = "Severe Area Discrepancy & Extent Mismatch"
                action = "Physical Total Station resurvey; re-measure ground parcel against recorded RoR extent."
            elif dominant_feature == "landuse":
                cluster_name = "Severe Land-Use & Crop Inconsistency"
                action = "On-site land inspection; verify unauthorized agricultural diversion; trigger revenue inquiry."
            else:
                cluster_name = "Dormant Title & Succession Disputes"
                action = "Organize village camp for pending succession mutations (Fauti Intaqal) and joint-khata partition."
        elif c_id == 1:
            priority_tier = "Tier 2: Targeted Revenue Reconciliation" if mean_cdi > 0.25 else "Tier 2: Targeted Verification"
            if dominant_feature == "landuse":
                cluster_name = "Land-Use Diversion & Encroachment Risk"
                action = "Reconcile crop classification records with Sentinel-2 multi-temporal observations; inspect public commons."
            elif dominant_feature == "tenure":
                cluster_name = "Tenure Dormancy & Succession Backlog"
                action = "Organize village camp for pending succession mutations (Fauti Intaqal) and joint-khata partition."
            elif dominant_feature == "area":
                cluster_name = "Moderate Area Discrepancy"
                action = "Total Station boundary verification; check settlement maps (Musavi/Shajra)."
            else:
                cluster_name = "Moderate Boundary Irregularity"
                action = "DGPS boundary alignment; verify ground bunds with adjacent survey numbers."
        else:
            priority_tier = "Tier 3: Routine Cadastral Maintenance"
            if dominant_feature == "tenure" and "Dormant Title / Joint Holdings" not in used_names:
                cluster_name = "Joint Khata / Minor Succession Review"
                action = "Routine verification of co-owners during periodic revenue settlement."
            elif mean_bound < 0.25 and "Stable Geometric Field Boundaries" not in used_names:
                cluster_name = "Stable Geometric Field Boundaries"
                action = "Routine desk audit; reconcile with digitized cadastral shajra."
            elif "Verified Active Cultivation (Low Risk)" not in used_names:
                cluster_name = "Verified Active Cultivation (Low Risk)"
                action = "Seasonal crop registry verification; regular maintenance cycle."
            elif "Verified High-Consistency Holdings" not in used_names:
                cluster_name = "Verified High-Consistency Holdings"
                action = "Fast-track digital title issuance; standard periodic certification."
            else:
                cluster_name = f"Consistent Agricultural Holdings Grp {c_id}"
                action = "Standard periodic boundary audit; record archival."

        color = tier_colors[c_id % len(tier_colors)]

        profile = {
            "cluster_id": c_id,
            "cluster_name": cluster_name,
            "priority_tier": priority_tier,
            "color": color,
            "parcel_count": count,
            "percentage_of_total": round((count / len(df)) * 100, 1),
            "total_area_ha": round(total_ha, 2),
            "mean_composite_discrepancy": round(mean_cdi, 4),
            "signature": {
                "area_discrepancy": round(mean_area, 4),
                "landuse_mismatch": round(mean_lu, 4),
                "boundary_irregularity": round(mean_bound, 4),
                "tenure_dormancy": round(mean_tenure, 4)
            },
            "radar_coordinates": [
                {"axis": "Area Delta", "value": round(mean_area, 3)},
                {"axis": "Land Use Mismatch", "value": round(mean_lu, 3)},
                {"axis": "Boundary Irregularity", "value": round(mean_bound, 3)},
                {"axis": "Tenure Dormancy", "value": round(mean_tenure, 3)},
                {"axis": "Composite Risk", "value": round(mean_cdi, 3)}
            ],
            "recommended_action": action
        }
        profiles.append(profile)

    # Assign cluster metadata to dataframe
    cluster_meta = {p["cluster_id"]: (p["cluster_name"], p["priority_tier"], p["color"]) for p in profiles}
    df["cluster_name"] = df["cluster_id"].map(lambda x: cluster_meta[x][0])
    df["priority_tier"] = df["cluster_id"].map(lambda x: cluster_meta[x][1])
    df["cluster_color"] = df["cluster_id"].map(lambda x: cluster_meta[x][2])

    df.drop(columns=["raw_cluster"], inplace=True)
    return df, profiles


def compute_spatial_survey_route(
    gdf: gpd.GeoDataFrame,
    cluster_id: int = 0
) -> Dict[str, Any]:
    """
    Tier-2 Spatial Optimization:
    Solves the Traveling Salesperson Problem (TSP) heuristic (Greedy Nearest Neighbor + 2-Opt)
    over centroids of parcels within the given priority cluster.

    Returns:
        Dictionary with route coordinates, total path distance (km), and ordered parcel IDs.
    """
    subset = gdf[gdf["cluster_id"] == cluster_id].copy()
    if len(subset) == 0:
        return {"route_coords": [], "total_distance_km": 0.0, "ordered_khasras": []}

    if "centroid_lon" in subset.columns and "centroid_lat" in subset.columns:
        coords = subset[["centroid_lon", "centroid_lat"]].values
    else:
        centroids = subset.geometry.centroid
        coords = np.column_stack([centroids.x.values, centroids.y.values])
    khasras = subset["khasra_no"].values
    n = len(coords)

    if n <= 2:
        ordered_indices = list(range(n))
    else:
        # Distance matrix in approx km
        # 1 deg ~ 111 km
        diff = coords[:, np.newaxis, :] - coords[np.newaxis, :, :]
        # Approximate Euclidean distance in km
        lat_mid = np.radians(coords[:, 1].mean())
        dx = diff[:, :, 0] * 111.0 * np.cos(lat_mid)
        dy = diff[:, :, 1] * 111.0
        dist_matrix = np.sqrt(dx**2 + dy**2)

        # Nearest neighbor tour starting from leftmost/topmost parcel
        start_idx = int(np.argmin(coords[:, 0]))
        unvisited = set(range(n))
        unvisited.remove(start_idx)
        tour = [start_idx]

        curr = start_idx
        while unvisited:
            next_idx = min(unvisited, key=lambda i: dist_matrix[curr, i])
            tour.append(next_idx)
            unvisited.remove(next_idx)
            curr = next_idx

        # 2-Opt refinement for smooth surveyor logistics
        improved = True
        iterations = 0
        while improved and iterations < 50:
            improved = False
            iterations += 1
            for i in range(1, n - 2):
                for j in range(i + 1, n):
                    if j - i == 1:
                        continue
                    d_current = dist_matrix[tour[i - 1], tour[i]] + dist_matrix[tour[j - 1], tour[j % n]]
                    d_new = dist_matrix[tour[i - 1], tour[j - 1]] + dist_matrix[tour[i], tour[j % n]]
                    if d_new < d_current - 1e-4:
                        tour[i:j] = tour[i:j][::-1]
                        improved = True

        ordered_indices = tour

    ordered_coords = coords[ordered_indices].tolist()
    ordered_khasras = [str(khasras[i]) for i in ordered_indices]

    # Compute total distance
    total_dist = 0.0
    for i in range(len(ordered_coords) - 1):
        c1, c2 = ordered_coords[i], ordered_coords[i + 1]
        lat_avg = np.radians((c1[1] + c2[1]) / 2.0)
        dx = (c2[0] - c1[0]) * 111.0 * np.cos(lat_avg)
        dy = (c2[1] - c1[1]) * 111.0
        total_dist += np.sqrt(dx**2 + dy**2)

    return {
        "cluster_id": cluster_id,
        "parcel_count": n,
        "route_coords": ordered_coords,
        "ordered_khasras": ordered_khasras,
        "total_distance_km": round(total_dist, 2)
    }
