"""
Tests for cadastre.generator module.
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import unittest
import geopandas as gpd
from shapely.geometry import Polygon
from cadastre.generator import generate_village_cadastre


class TestGenerator(unittest.TestCase):
    def test_generate_village_cadastre_structure(self):
        gdf = generate_village_cadastre(n_parcels=60, random_state=42)

        self.assertIsInstance(gdf, gpd.GeoDataFrame)
        self.assertGreater(len(gdf), 40)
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
            self.assertIn(col, gdf.columns, f"Missing column {col}")

    def test_cadastre_geometry_validity(self):
        gdf = generate_village_cadastre(n_parcels=50, random_state=123)

        for geom in gdf.geometry:
            self.assertTrue(geom.is_valid, "Geometry should be a valid Shapely polygon")
            self.assertFalse(geom.is_empty, "Geometry should not be empty")
            self.assertIsInstance(geom, Polygon, "Geometry should be a Polygon")
            self.assertGreater(geom.area, 0, "Geometry area must be positive")

    def test_khasra_numbering(self):
        gdf = generate_village_cadastre(n_parcels=50, random_state=99)

        khasras = gdf["khasra_no"].tolist()
        self.assertEqual(len(khasras), len(gdf))
        self.assertEqual(len(set(khasras)), len(khasras), "Khasra numbers must be unique within the village")
        has_slash = any("/" in k for k in khasras)
        self.assertTrue(has_slash, "Should include batwara partitioned parcels (e.g. 14/1)")


if __name__ == "__main__":
    unittest.main()
