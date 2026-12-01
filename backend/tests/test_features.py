"""
Tests for cadastre.features module.
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import unittest
import numpy as np
from cadastre.generator import generate_village_cadastre
from cadastre.features import compute_discrepancy_features, get_feature_matrix


class TestFeatures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw_gdf = generate_village_cadastre(n_parcels=60, random_state=42)
        cls.sample_gdf = compute_discrepancy_features(raw_gdf)

    def test_discrepancy_features_ranges(self):
        score_cols = [
            "area_discrepancy_score",
            "landuse_mismatch_score",
            "boundary_irregularity_score",
            "tenure_dormancy_score",
            "composite_discrepancy_index"
        ]
        for col in score_cols:
            self.assertIn(col, self.sample_gdf.columns)
            vals = self.sample_gdf[col].values
            self.assertTrue(np.all(vals >= 0.0), f"{col} has negative values")
            self.assertTrue(np.all(vals <= 1.0), f"{col} exceeds 1.0")

    def test_composite_discrepancy_index_logic(self):
        high_anom = self.sample_gdf[self.sample_gdf["ground_truth_anomaly"] != "consistent"]
        low_anom = self.sample_gdf[self.sample_gdf["ground_truth_anomaly"] == "consistent"]
        self.assertGreater(
            high_anom["composite_discrepancy_index"].mean(),
            low_anom["composite_discrepancy_index"].mean()
        )

    def test_feature_matrix_shape(self):
        X, names = get_feature_matrix(self.sample_gdf)
        self.assertIsInstance(X, np.ndarray)
        self.assertEqual(X.shape[0], len(self.sample_gdf))
        self.assertEqual(X.shape[1], len(names))
        self.assertFalse(np.isnan(X).any(), "Feature matrix must not contain NaNs")


if __name__ == "__main__":
    unittest.main()
