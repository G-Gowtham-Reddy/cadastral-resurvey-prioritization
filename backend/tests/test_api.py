"""
Tests for FastAPI server endpoints and exports (unittest compatible).
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import unittest
from fastapi.testclient import TestClient
from app.server import app


class TestApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_index_endpoint(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            "Agricultural Parcel Grouping" in response.text or "Web GIS" in response.text
        )

    def test_api_cadastre_geojson(self):
        response = self.client.get("/api/cadastre")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["type"], "FeatureCollection")
        self.assertGreater(len(data["features"]), 0)
        props = data["features"][0]["properties"]
        self.assertTrue("khasra_no" in props or "sy_no" in props)
        self.assertIn("cluster_name", props)
        self.assertIn("composite_discrepancy_index", props)

    def test_api_cluster_profiles(self):
        response = self.client.get("/api/cluster-profiles")
        self.assertEqual(response.status_code, 200)
        profiles = response.json()
        self.assertIsInstance(profiles, list)
        self.assertGreaterEqual(len(profiles), 3)
        self.assertIn("radar_coordinates", profiles[0])
        self.assertIn("recommended_action", profiles[0])

    def test_api_evaluation_metrics(self):
        response = self.client.get("/api/evaluation")
        self.assertEqual(response.status_code, 200)
        eval_data = response.json()
        self.assertIn("silhouette_score", eval_data)
        self.assertIn("discrepancy_separation", eval_data)
        self.assertIn("cluster_stability", eval_data)
        self.assertIn("baseline_comparison", eval_data)

    def test_api_survey_route(self):
        response = self.client.get("/api/survey-route?cluster_id=0")
        self.assertEqual(response.status_code, 200)
        route = response.json()
        self.assertIn("route_coords", route)
        self.assertIn("total_distance_km", route)

    def test_export_endpoints(self):
        # GeoJSON export
        r_geo = self.client.get("/api/export/geojson")
        self.assertEqual(r_geo.status_code, 200)
        self.assertIn("FeatureCollection", r_geo.text)

        # CSV export
        r_csv = self.client.get("/api/export/csv")
        self.assertEqual(r_csv.status_code, 200)
        self.assertIn("Priority_Rank", r_csv.text)


if __name__ == "__main__":
    unittest.main()
