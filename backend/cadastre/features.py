"""
Multi-Factor Discrepancy Signature & Feature Engineering Module.

Transforms cadastral records and remote sensing inputs into normalized
multi-dimensional discrepancy vectors:
1. Area Discrepancy (RoR recorded vs. digitized GIS polygon)
2. Land-Use Conflict (Recorded crop class vs. multi-temporal satellite NDVI)
3. Boundary Irregularity (Perimeter-area compactness and spatial friction)
4. Tenure & Mutation Dormancy (Years without mutation, co-owners, litigation)
5. Composite Discrepancy Index (CDI)
"""

import numpy as np
import pandas as pd
import geopandas as gpd
from typing import Dict, Tuple


# Baseline expected seasonal NDVI profiles [kharif, rabi, summer]
EXPECTED_NDVI_PROFILES = {
    "Irrigated Agriculture": np.array([0.75, 0.78, 0.28]),
    "Rainfed Agriculture": np.array([0.65, 0.32, 0.16]),
    "Fallow / Banjar": np.array([0.22, 0.20, 0.14]),
    "Orchard / Plantation": np.array([0.70, 0.68, 0.58]),
    "Gram Sabha Commons": np.array([0.28, 0.25, 0.16]),
    "Non-Agricultural / Abadi": np.array([0.12, 0.12, 0.09]),
}


def compute_discrepancy_features(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """
    Computes normalized discrepancy metrics and composite risk index for each parcel.

    Parameters:
        gdf: GeoDataFrame produced by cadastre.generator.

    Returns:
        GeoDataFrame augmented with discrepancy signature columns:
        - area_delta_ha
        - area_discrepancy_ratio
        - landuse_mismatch_score
        - boundary_irregularity_score
        - tenure_dormancy_score
        - composite_discrepancy_index
    """
    df = gdf.copy()
    n = len(df)

    # 1. Area Discrepancy Ratio: |A_rec - A_gis| / max(A_rec, A_gis)
    rec_area = df["recorded_area_ha"].values
    gis_area = df["gis_area_ha"].values
    area_delta = np.abs(rec_area - gis_area)
    max_area = np.maximum(rec_area, gis_area) + 1e-6
    area_disc_ratio = np.clip(area_delta / max_area, 0.0, 1.0)

    # 2. Land-Use Mismatch Score:
    # Distance between observed seasonal NDVI and expected profile for recorded class
    obs_ndvi = np.column_stack([
        df["ndvi_kharif"].values,
        df["ndvi_rabi"].values,
        df["ndvi_summer"].values
    ])

    mismatch_scores = np.zeros(n)
    for i, lu in enumerate(df["recorded_landuse"].values):
        exp_profile = EXPECTED_NDVI_PROFILES.get(lu, np.array([0.5, 0.5, 0.2]))
        # Euclidean distance in 3D seasonal NDVI space
        dist = np.linalg.norm(obs_ndvi[i] - exp_profile)
        # Max theoretical distance in this space is ~sqrt(3) * 0.9 ~ 1.55
        mismatch_scores[i] = np.clip(dist / 0.85, 0.0, 1.0)

    # 3. Boundary Irregularity Score:
    # Derived from polygon perimeter-to-area defect and raw boundary irregularities
    raw_irreg = df["boundary_irregularity_raw"].values
    # Also compute isoperimetric quotient Q = 4 * pi * A / P^2
    # For a circle Q=1, for typical agricultural rectangle Q ~ 0.5-0.7, irregular < 0.35
    # Metric projection perimeter approximation
    try:
        import shapely
        approx_m_per_deg = 111000.0
        perimeters_m = shapely.length(df.geometry.values) * approx_m_per_deg
        areas_sq_m = df["gis_area_ha"].values * 10000.0
        compactness = (4.0 * np.pi * areas_sq_m) / (perimeters_m**2 + 1e-6)
        # Invert compactness (lower compactness = higher irregularity)
        geom_defect = np.clip(1.0 - (compactness / 0.75), 0.0, 1.0)
        boundary_score = np.clip(0.6 * raw_irreg + 0.4 * geom_defect, 0.0, 1.0)
    except Exception:
        boundary_score = np.clip(raw_irreg, 0.0, 1.0)

    # 4. Tenure & Mutation Dormancy Score:
    # Combines years without succession mutation, fragmented co-owner count, and court litigation
    mut_years = df["years_since_mutation"].values if "years_since_mutation" in df.columns else np.zeros(n)
    owners = df["co_owner_count"].values if "co_owner_count" in df.columns else np.ones(n)
    if "is_litigated" in df.columns:
        litigated = df["is_litigated"].values
    elif "dispute_flag" in df.columns:
        litigated = df["dispute_flag"].values
    else:
        litigated = np.zeros(n)

    year_score = np.clip(mut_years / 35.0, 0.0, 1.0)
    owner_score = np.clip(np.log2(np.maximum(1, owners)) / np.log2(10), 0.0, 1.0)
    litigation_boost = litigated.astype(float) * 0.45

    tenure_score = np.clip(0.45 * year_score + 0.25 * owner_score + litigation_boost, 0.0, 1.0)

    # 5. Composite Discrepancy Index (CDI):
    # Weighted operational risk index for survey prioritization
    cdi = (
        0.30 * area_disc_ratio +
        0.25 * mismatch_scores +
        0.25 * boundary_score +
        0.20 * tenure_score
    )
    cdi = np.clip(cdi, 0.0, 1.0)

    # Assign columns
    df["area_delta_ha"] = np.round(area_delta, 3)
    df["area_discrepancy_score"] = np.round(area_disc_ratio, 4)
    df["landuse_mismatch_score"] = np.round(mismatch_scores, 4)
    df["boundary_irregularity_score"] = np.round(boundary_score, 4)
    df["tenure_dormancy_score"] = np.round(tenure_score, 4)
    df["composite_discrepancy_index"] = np.round(cdi, 4)

    return df


def get_feature_matrix(gdf: gpd.GeoDataFrame) -> Tuple[np.ndarray, list]:
    """
    Extracts the feature matrix used for unsupervised clustering.

    Features:
    1. area_discrepancy_score
    2. landuse_mismatch_score
    3. boundary_irregularity_score
    4. tenure_dormancy_score
    5. ndvi_kharif
    6. ndvi_rabi
    7. gis_area_ha (log-transformed)
    """
    features = [
        "area_discrepancy_score",
        "landuse_mismatch_score",
        "boundary_irregularity_score",
        "tenure_dormancy_score",
        "ndvi_kharif",
        "ndvi_rabi"
    ]
    X = gdf[features].values.copy()
    # Append log(gis_area_ha + 0.1) normalized
    log_area = np.log(gdf["gis_area_ha"].values + 0.1)
    norm_log_area = (log_area - np.min(log_area)) / (np.max(log_area) - np.min(log_area) + 1e-6)
    X = np.column_stack([X, norm_log_area])
    feature_names = features + ["norm_log_gis_area"]

    return X, feature_names
