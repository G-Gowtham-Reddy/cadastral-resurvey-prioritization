"""
Tests for cadastre.evaluation module.
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import unittest
import numpy as np
from cadastre.generator import generate_village_cadastre
from cadastre.features import compute_discrepancy_features, get_feature_matrix
from cadastre.clustering import fit_optimal_clusters, rank_and_label_clusters
from cadastre.evaluation import (
    evaluate_clustering_quality,
    evaluate_cluster_stability,
    evaluate_baseline_vs_prioritized
)


class TestEvaluation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw_gdf = generate_village_cadastre(n_parcels=120, random_state=42)
        gdf_feat = compute_discrepancy_features(raw_gdf)
        X, feat_names = get_feature_matrix(gdf_feat)
        model, best_k, sil, scores = fit_optimal_clusters(X, min_k=3, max_k=4, random_state=42)
        cls.gdf_clustered, cls.profiles = rank_and_label_clusters(gdf_feat, model.labels_)
        cls.X = X
        cls.best_k = best_k

    def test_evaluate_clustering_quality(self):
        labels = self.gdf_clustered["cluster_id"].values
        metrics = evaluate_clustering_quality(self.X, labels, self.gdf_clustered)

        self.assertIn("silhouette_score", metrics)
        self.assertGreater(metrics["silhouette_score"], 0.30)

        sep = metrics["discrepancy_separation"]
        self.assertGreater(sep["anova_f_statistic"], 10.0, "ANOVA F-statistic should be strong and significant")
        self.assertLess(sep["anova_p_value"], 0.001)
        self.assertGreater(sep["between_to_within_variance_ratio"], 0.5)

    def test_evaluate_cluster_stability(self):
        labels = self.gdf_clustered["cluster_id"].values
        stability = evaluate_cluster_stability(self.X, labels, k=self.best_k, n_iterations=25, random_state=42)

        self.assertGreater(stability["mean_ari"], 0.65, f"Bootstrap ARI {stability['mean_ari']} is too low")
        self.assertIn(stability["stability_rating"], ["Excellent", "Moderate"])

    def test_evaluate_baseline_vs_prioritized(self):
        res = evaluate_baseline_vs_prioritized(self.gdf_clustered)

        # Mandatory baseline check
        self.assertIn("aupc_baseline", res)
        self.assertIn("aupc_proposed", res)
        self.assertIn("efficiency_multiplier", res)

        # Baseline sequential order has AUPC ~ 0.5
        self.assertTrue(0.40 <= res["aupc_baseline"] <= 0.60)

        # Proposed prioritized order must have strictly higher AUPC
        self.assertGreater(res["aupc_proposed"], res["aupc_baseline"])
        self.assertGreater(res["aupc_improvement"], 0.15)
        self.assertGreaterEqual(res["efficiency_multiplier"], 1.5)


if __name__ == "__main__":
    unittest.main()
