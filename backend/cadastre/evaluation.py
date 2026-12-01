"""
Comprehensive Benchmark & Quantitative Evaluation Suite.

Evaluates the clustering quality and compares the prioritized survey strategy
against the mandatory baseline (administrative village-order / Khasra sequence):
1. Silhouette Coefficient (feature cohesion & separation)
2. Discrepancy Separation Ratio (ANOVA F-statistic and Between-to-Within Variance)
3. Cluster Stability (Bootstrapped Adjusted Rand Index over 100 iterations)
4. Cumulative Discrepancy Gain & AUPC (Area Under Prioritization Curve) vs. Sequential Baseline
"""

import numpy as np
import pandas as pd
import geopandas as gpd
from scipy import stats
from sklearn.metrics import silhouette_score, adjusted_rand_score
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from typing import Dict, List, Tuple, Any


def evaluate_clustering_quality(
    X: np.ndarray,
    labels: np.ndarray,
    gdf: gpd.GeoDataFrame
) -> Dict[str, Any]:
    """
    Computes Silhouette Score and Discrepancy Separation (ANOVA F-statistic & Variance Ratio).
    """
    scaler = StandardScaler()
    X_scaled = np.clip(scaler.fit_transform(X), -3.0, 3.0)

    # 1. Silhouette Coefficient
    sil_score = float(silhouette_score(X_scaled, labels))

    # 2. Discrepancy Separation Analysis (ANOVA F-test on Composite Discrepancy Index)
    unique_clusters = np.unique(labels)
    cluster_groups_cdi = [
        gdf[gdf["cluster_id"] == c]["composite_discrepancy_index"].values
        for c in unique_clusters
    ]
    f_stat, p_val = stats.f_oneway(*cluster_groups_cdi)

    # Calculate Between-Cluster vs. Within-Cluster Sum of Squares
    grand_mean = gdf["composite_discrepancy_index"].mean()
    ss_total = np.sum((gdf["composite_discrepancy_index"].values - grand_mean) ** 2)
    ss_within = sum(np.sum((grp - grp.mean()) ** 2) for grp in cluster_groups_cdi)
    ss_between = ss_total - ss_within
    variance_ratio = ss_between / (ss_within + 1e-9)

    # Dimension-specific ANOVA F-stats
    dimension_f_stats = {}
    for col in [
        "area_discrepancy_score",
        "landuse_mismatch_score",
        "boundary_irregularity_score",
        "tenure_dormancy_score"
    ]:
        groups = [gdf[gdf["cluster_id"] == c][col].values for c in unique_clusters]
        f_dim, p_dim = stats.f_oneway(*groups)
        dimension_f_stats[col] = {
            "f_statistic": round(float(f_dim), 2),
            "p_value": float(p_dim)
        }

    return {
        "silhouette_score": round(sil_score, 4),
        "discrepancy_separation": {
            "anova_f_statistic": round(float(f_stat), 2),
            "anova_p_value": float(p_val),
            "between_to_within_variance_ratio": round(float(variance_ratio), 3),
            "ss_between": round(float(ss_between), 4),
            "ss_within": round(float(ss_within), 4),
            "ss_total": round(float(ss_total), 4),
            "dimension_f_stats": dimension_f_stats
        }
    }


def evaluate_cluster_stability(
    X: np.ndarray,
    original_labels: np.ndarray,
    k: int,
    n_iterations: int = 100,
    subsample_ratio: float = 0.80,
    random_state: int = 42
) -> Dict[str, Any]:
    """
    Evaluates cluster stability using 100 iterations of bootstrap subsampling
    measuring the Adjusted Rand Index (ARI) against original cluster labels.
    """
    rng = np.random.RandomState(random_state)
    n_samples = len(X)
    subsample_size = int(n_samples * subsample_ratio)

    scaler = StandardScaler()
    X_scaled = np.clip(scaler.fit_transform(X), -3.0, 3.0)

    ari_scores = []

    for i in range(n_iterations):
        indices = rng.choice(n_samples, size=subsample_size, replace=False)
        X_sub = X_scaled[indices]
        original_sub_labels = original_labels[indices]

        # Fit model on subsample
        km = KMeans(n_clusters=k, init="k-means++", n_init=5, random_state=i)
        sub_labels = km.fit_predict(X_sub)

        ari = adjusted_rand_score(original_sub_labels, sub_labels)
        ari_scores.append(ari)

    ari_arr = np.array(ari_scores)
    mean_ari = float(np.mean(ari_arr))
    std_ari = float(np.std(ari_arr))
    ci_lower = float(np.percentile(ari_arr, 2.5))
    ci_upper = float(np.percentile(ari_arr, 97.5))

    return {
        "n_iterations": n_iterations,
        "subsample_ratio": subsample_ratio,
        "mean_ari": round(mean_ari, 4),
        "std_ari": round(std_ari, 4),
        "min_ari": round(float(np.min(ari_arr)), 4),
        "max_ari": round(float(np.max(ari_arr)), 4),
        "ci_95_lower": round(ci_lower, 4),
        "ci_95_upper": round(ci_upper, 4),
        "stability_rating": "Excellent" if mean_ari >= 0.75 else "Moderate" if mean_ari >= 0.60 else "Unstable"
    }


def evaluate_baseline_vs_prioritized(
    gdf: gpd.GeoDataFrame
) -> Dict[str, Any]:
    """
    Computes Cumulative Discrepancy Gain Curves and Area Under Prioritization Curve (AUPC)
    comparing the proposed grouping strategy against the mandatory administrative
    village-order sequence (sequential Khasra numbering order 1, 2, 3... N).
    """
    df = gdf.copy()
    n = len(df)
    total_discrepancy = df["composite_discrepancy_index"].sum()

    # 1. Baseline Order: Administrative Khasra Sequence (1, 2, 3... N)
    # Parse Khasra numeric order (handle "14/1", "14/2", "6/1,6/2" properly)
    import re
    def parse_khasra(k):
        try:
            nums = re.findall(r'\d+', str(k))
            if nums:
                return (int(nums[0]), int(nums[1]) if len(nums) > 1 else 0)
            return (99999, 0)
        except Exception:
            return (99999, 0)

    df["khasra_sort_key"] = df["khasra_no"].map(parse_khasra)
    baseline_df = df.sort_values(by="khasra_sort_key").reset_index(drop=True)

    # 2. Proposed Order: Cluster Priority (0 -> 1 -> 2...) then intra-cluster spatial routing or CDI
    # Priority cluster first, then sorted within cluster by spatial/discrepancy rank
    proposed_df = df.sort_values(
        by=["cluster_id", "composite_discrepancy_index"],
        ascending=[True, False]
    ).reset_index(drop=True)

    # Compute cumulative progress curves
    effort_pct = np.linspace(0, 100, 51)  # 51 sample points from 0% to 100%
    sample_indices = np.clip((effort_pct / 100.0 * n).astype(int), 0, n)

    # Baseline cumulative discrepancy
    baseline_cumsum = np.cumsum(baseline_df["composite_discrepancy_index"].values)
    baseline_gain_pct = []
    for idx in sample_indices:
        val = baseline_cumsum[idx - 1] if idx > 0 else 0.0
        baseline_gain_pct.append(round(float(val / total_discrepancy * 100), 2))

    # Proposed cumulative discrepancy
    proposed_cumsum = np.cumsum(proposed_df["composite_discrepancy_index"].values)
    proposed_gain_pct = []
    for idx in sample_indices:
        val = proposed_cumsum[idx - 1] if idx > 0 else 0.0
        proposed_gain_pct.append(round(float(val / total_discrepancy * 100), 2))

    # Compute Area Under the Prioritization Curve (AUPC) normalized in [0, 1]
    # Baseline expected AUPC ~ 0.50 (linear diagonal discovery)
    effort_norm = effort_pct / 100.0
    baseline_gain_norm = np.array(baseline_gain_pct) / 100.0
    proposed_gain_norm = np.array(proposed_gain_pct) / 100.0

    aupc_baseline = round(float(np.trapezoid(baseline_gain_norm, effort_norm)), 4)
    aupc_proposed = round(float(np.trapezoid(proposed_gain_norm, effort_norm)), 4)
    aupc_gain = round(aupc_proposed - aupc_baseline, 4)

    # Specific operational milestones:
    # Milestones at 20%, 30%, 50% survey effort
    idx_20 = np.argmin(np.abs(effort_pct - 20.0))
    idx_30 = np.argmin(np.abs(effort_pct - 30.0))
    idx_50 = np.argmin(np.abs(effort_pct - 50.0))

    discrepancy_at_20_baseline = baseline_gain_pct[idx_20]
    discrepancy_at_20_proposed = proposed_gain_pct[idx_20]

    discrepancy_at_30_baseline = baseline_gain_pct[idx_30]
    discrepancy_at_30_proposed = proposed_gain_pct[idx_30]

    # Effort required to capture 80% of all discrepancies
    prop_cum_norm = proposed_cumsum / total_discrepancy
    base_cum_norm = baseline_cumsum / total_discrepancy

    idx_80_prop = np.where(prop_cum_norm >= 0.80)[0]
    effort_for_80_prop = round(float((idx_80_prop[0] + 1) / n * 100), 1) if len(idx_80_prop) > 0 else 100.0

    idx_80_base = np.where(base_cum_norm >= 0.80)[0]
    effort_for_80_base = round(float((idx_80_base[0] + 1) / n * 100), 1) if len(idx_80_base) > 0 else 100.0

    efficiency_multiplier = round(effort_for_80_base / (effort_for_80_prop + 1e-6), 2)

    curve_data = [
        {
            "survey_effort_pct": float(effort_pct[i]),
            "baseline_gain_pct": float(baseline_gain_pct[i]),
            "proposed_gain_pct": float(proposed_gain_pct[i])
        }
        for i in range(len(effort_pct))
    ]

    return {
        "aupc_baseline": aupc_baseline,
        "aupc_proposed": aupc_proposed,
        "aupc_improvement": aupc_gain,
        "efficiency_multiplier": efficiency_multiplier,
        "milestones": {
            "discrepancies_resolved_at_20pct_effort": {
                "baseline_pct": discrepancy_at_20_baseline,
                "proposed_pct": discrepancy_at_20_proposed,
                "advantage_ratio": round(discrepancy_at_20_proposed / (discrepancy_at_20_baseline + 1e-6), 2)
            },
            "discrepancies_resolved_at_30pct_effort": {
                "baseline_pct": discrepancy_at_30_baseline,
                "proposed_pct": discrepancy_at_30_proposed,
                "advantage_ratio": round(discrepancy_at_30_proposed / (discrepancy_at_30_baseline + 1e-6), 2)
            },
            "effort_required_for_80pct_discrepancies": {
                "baseline_effort_pct": effort_for_80_base,
                "proposed_effort_pct": effort_for_80_prop,
                "effort_reduction_pct": round(effort_for_80_base - effort_for_80_prop, 1)
            }
        },
        "gain_curve": curve_data
    }
