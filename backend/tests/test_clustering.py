"""
Tests for cadastre.clustering module.
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import unittest
import numpy as np
from cadastre.generator import generate_village_cadastre
from cadastre.features import compute_discrepancy_features, get_feature_matrix
from cadastre.clustering import fit_optimal_clusters, rank_and_label_clusters, compute_spatial_survey_route


class TestClustering(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw_gdf = generate_village_cadastre(n_parcels=100, random_state=42)
        gdf_feat = compute_discrepancy_features(raw_gdf)
        X, feat_names = get_feature_matrix(gdf_feat)
        model, best_k, sil, scores = fit_optimal_clusters(X, min_k=3, max_k=5, random_state=42)
        cls.gdf_clustered, cls.profiles = rank_and_label_clusters(gdf_feat, model.labels_)
        cls.best_k = best_k
        cls.sil = sil

    def test_fit_optimal_clusters(self):
        self.assertTrue(3 <= self.best_k <= 5)
        self.assertGreater(self.sil, 0.30, f"Silhouette score {self.sil} is lower than acceptable threshold")

    def test_rank_and_label_clusters(self):
        self.assertEqual(len(self.profiles), self.best_k)
        self.assertIn("cluster_id", self.gdf_clustered.columns)
        self.assertIn("cluster_name", self.gdf_clustered.columns)
        self.assertIn("priority_tier", self.gdf_clustered.columns)

        # Verify that Cluster 0 has higher or equal mean CDI compared to the last cluster
        c0_cdi = self.profiles[0]["mean_composite_discrepancy"]
        clast_cdi = self.profiles[-1]["mean_composite_discrepancy"]
        self.assertGreaterEqual(c0_cdi, clast_cdi, "Clusters should be ranked in descending order of risk")

    def test_spatial_survey_route(self):
        route = compute_spatial_survey_route(self.gdf_clustered, cluster_id=0)

        self.assertIn("route_coords", route)
        self.assertIn("total_distance_km", route)
        self.assertIn("ordered_khasras", route)
        self.assertEqual(route["parcel_count"], self.profiles[0]["parcel_count"])
        self.assertEqual(len(route["route_coords"]), self.profiles[0]["parcel_count"])
        self.assertGreater(route["total_distance_km"], 0)


if __name__ == "__main__":
    unittest.main()
