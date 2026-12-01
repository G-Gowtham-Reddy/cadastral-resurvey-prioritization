"""
Comprehensive Unit & Integration Test Suite (unittest compatible).
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import unittest
import numpy as np
import geopandas as gpd
from shapely.geometry import Polygon

from cadastre.generator import generate_village_cadastre
from cadastre.features import compute_discrepancy_features, get_feature_matrix
from cadastre.clustering import fit_optimal_clusters, rank_and_label_clusters, compute_spatial_survey_route
from cadastre.evaluation import (
    evaluate_clustering_quality,
    evaluate_cluster_stability,
    evaluate_baseline_vs_prioritized
)
from cadastre.exporter import export_to_geojson, export_to_survey_roster_csv
from fastapi.testclient import TestClient
from app.server import app


class TestCadastreGenerator(unittest.TestCase):
    def test_generator_structure_and_columns(self):
        gdf = generate_village_cadastre(n_parcels=60, random_state=42)
        self.assertIsInstance(gdf, gpd.GeoDataFrame)
        self.assertGreater(len(gdf), 35)
        self.assertEqual(gdf.crs, "EPSG:4326")

        expected_cols = [
            "khasra_no", "village", "tehsil", "district", "state",
            "recorded_area_ha", "gis_area_ha", "recorded_landuse",
            "ndvi_kharif", "ndvi_rabi", "ndvi_summer",
            "years_since_mutation", "co_owner_count", "is_litigated",
            "boundary_irregularity_raw", "ground_truth_anomaly",
            "geometry", "centroid_lon", "centroid_lat"
        ]
        for col in expected_cols:
            self.assertIn(col, gdf.columns)

    def test_geometry_validity(self):
        gdf = generate_village_cadastre(n_parcels=50, random_state=123)
        for geom in gdf.geometry:
            self.assertTrue(geom.is_valid)
            self.assertFalse(geom.is_empty)
            self.assertIsInstance(geom, Polygon)
            self.assertGreater(geom.area, 0)

    def test_khasra_numbers_and_subdivisions(self):
        gdf = generate_village_cadastre(n_parcels=50, random_state=99)
        khasras = gdf["khasra_no"].tolist()
        self.assertEqual(len(khasras), len(set(khasras)))
        self.assertTrue(any("/" in k for k in khasras))


class TestDiscrepancyFeatures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw_gdf = generate_village_cadastre(n_parcels=60, random_state=42)
        cls.gdf = compute_discrepancy_features(raw_gdf)

    def test_score_ranges(self):
        score_cols = [
            "area_discrepancy_score",
            "landuse_mismatch_score",
            "boundary_irregularity_score",
            "tenure_dormancy_score",
            "composite_discrepancy_index"
        ]
        for col in score_cols:
            self.assertIn(col, self.gdf.columns)
            vals = self.gdf[col].values
            self.assertTrue(np.all(vals >= 0.0), f"{col} has negative values")
            self.assertTrue(np.all(vals <= 1.0), f"{col} exceeds 1.0")

    def test_feature_matrix_integrity(self):
        X, names = get_feature_matrix(self.gdf)
        self.assertIsInstance(X, np.ndarray)
        self.assertEqual(X.shape[0], len(self.gdf))
        self.assertEqual(X.shape[1], len(names))
        self.assertFalse(np.isnan(X).any())


class TestClusteringAndProfiling(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw_gdf = generate_village_cadastre(n_parcels=100, random_state=42)
        cls.gdf_feat = compute_discrepancy_features(raw_gdf)
        X, names = get_feature_matrix(cls.gdf_feat)
        cls.X = X
        model, best_k, sil, scores = fit_optimal_clusters(X, min_k=3, max_k=5, random_state=42)
        cls.best_k = best_k
        cls.sil = sil
        cls.gdf_clustered, cls.profiles = rank_and_label_clusters(cls.gdf_feat, model.labels_)

    def test_cluster_silhouette(self):
        self.assertGreaterEqual(self.best_k, 3)
        self.assertLessEqual(self.best_k, 5)
        self.assertGreater(self.sil, 0.30)

    def test_profiles_and_ranking(self):
        self.assertEqual(len(self.profiles), self.best_k)
        # Cluster 0 must have highest or equal mean composite discrepancy
        self.assertGreaterEqual(
            self.profiles[0]["mean_composite_discrepancy"],
            self.profiles[-1]["mean_composite_discrepancy"]
        )

    def test_spatial_tsp_survey_route(self):
        route = compute_spatial_survey_route(self.gdf_clustered, cluster_id=0)
        self.assertIn("route_coords", route)
        self.assertIn("total_distance_km", route)
        self.assertIn("ordered_khasras", route)
        self.assertEqual(route["parcel_count"], self.profiles[0]["parcel_count"])
        self.assertGreater(route["total_distance_km"], 0)


class TestEvaluationSuite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw_gdf = generate_village_cadastre(n_parcels=120, random_state=42)
        gdf_feat = compute_discrepancy_features(raw_gdf)
        X, names = get_feature_matrix(gdf_feat)
        model, best_k, sil, scores = fit_optimal_clusters(X, min_k=3, max_k=4, random_state=42)
        cls.X = X
        cls.gdf_clustered, cls.profiles = rank_and_label_clusters(gdf_feat, model.labels_)
        cls.best_k = best_k

    def test_clustering_quality_and_anova(self):
        labels = self.gdf_clustered["cluster_id"].values
        metrics = evaluate_clustering_quality(self.X, labels, self.gdf_clustered)
        self.assertGreater(metrics["silhouette_score"], 0.30)
        sep = metrics["discrepancy_separation"]
        self.assertGreater(sep["anova_f_statistic"], 10.0)
        self.assertLess(sep["anova_p_value"], 0.001)

    def test_cluster_stability_bootstrap(self):
        labels = self.gdf_clustered["cluster_id"].values
        stability = evaluate_cluster_stability(self.X, labels, k=self.best_k, n_iterations=30, random_state=42)
        self.assertGreater(stability["mean_ari"], 0.65)
        self.assertIn(stability["stability_rating"], ["Excellent", "Moderate"])

    def test_baseline_vs_prioritized_aupc(self):
        res = evaluate_baseline_vs_prioritized(self.gdf_clustered)
        # Sequential baseline should be ~0.50
        self.assertTrue(0.40 <= res["aupc_baseline"] <= 0.60)
        # Prioritized must strictly beat baseline
        self.assertGreater(res["aupc_proposed"], res["aupc_baseline"])
        self.assertGreater(res["aupc_improvement"], 0.15)
        self.assertGreaterEqual(res["efficiency_multiplier"], 1.5)


class TestAppEndpointsAndExports(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_index_page(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)

    def test_cadastre_endpoint(self):
        r = self.client.get("/api/cadastre")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["type"], "FeatureCollection")
        self.assertGreater(len(data["features"]), 0)

    def test_cluster_profiles_endpoint(self):
        r = self.client.get("/api/cluster-profiles")
        self.assertEqual(r.status_code, 200)
        profiles = r.json()
        self.assertIsInstance(profiles, list)
        self.assertGreaterEqual(len(profiles), 3)

    def test_evaluation_endpoint(self):
        r = self.client.get("/api/evaluation")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertIn("silhouette_score", data)
        self.assertIn("discrepancy_separation", data)
        self.assertIn("cluster_stability", data)
        self.assertIn("baseline_comparison", data)

    def test_survey_route_endpoint(self):
        r = self.client.get("/api/survey-route?cluster_id=0")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertIn("route_coords", data)

    def test_export_endpoints(self):
        r_geo = self.client.get("/api/export/geojson")
        self.assertEqual(r_geo.status_code, 200)
        self.assertIn("FeatureCollection", r_geo.text)

        r_csv = self.client.get("/api/export/csv")
        self.assertEqual(r_csv.status_code, 200)
        self.assertIn("Priority_Rank", r_csv.text)
        self.assertIn("Khasra_No", r_csv.text)


if __name__ == "__main__":
    unittest.main()
