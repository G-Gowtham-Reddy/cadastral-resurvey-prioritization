"""
Real Indian Cadastral Dataset Loader & Normalizer.

Standardizes real cadastral datasets (e.g. Telangana TRACGIS/Dharani, Karnataka KGIS,
MP BhuNaksha) into the unified GeoDataFrame schema required by the feature extraction
and clustering engine.
"""

import json
import warnings
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely.geometry import shape, Polygon, MultiPolygon
from typing import Optional


def load_real_cadastre(file_path: str) -> gpd.GeoDataFrame:
    """
    Loads and standardizes a real Indian cadastral GeoJSON or Shapefile.
    
    Supports:
    - Telangana TRACGIS / Dharani extracts
    - Karnataka KGIS / Bhoomi Shapefiles
    - MP BhuNaksha GeoJSONs
    
    Normalizes columns to:
    - khasra_id / sy_no
    - recorded_area_ha, gis_area_ha
    - recorded_landuse
    - ndvi_kharif, ndvi_rabi, ndvi_summer
    - boundary_irregularity_raw
    - years_since_mutation, co_owner_count, dispute_flag
    - survey_sequence_baseline
    """
    gdf = gpd.read_file(file_path)
    
    # 0. Sanitize Geometries
    gdf["geometry"] = gdf["geometry"].make_valid()
    gdf = gdf[gdf.geometry.geom_type.isin(["Polygon", "MultiPolygon"]) & (~gdf.geometry.is_empty)].copy()
    
    # 1. Standardize Khasra / Survey Number
    if "khasra_id" not in gdf.columns:
        if "sy_no" in gdf.columns:
            gdf["khasra_id"] = gdf["sy_no"].astype(str)
        elif "survey_no" in gdf.columns:
            gdf["khasra_id"] = gdf["survey_no"].astype(str)
        elif "khasra_no" in gdf.columns:
            gdf["khasra_id"] = gdf["khasra_no"].astype(str)
        else:
            gdf["khasra_id"] = [f"SY-{i+1}" for i in range(len(gdf))]
            
    if "khasra_no" not in gdf.columns:
        gdf["khasra_no"] = gdf["khasra_id"]
            
    # 2. Standardize Area fields
    # Convert Acres to Hectares if needed (1 Acre = 0.404686 Ha)
    if "gis_area_ha" not in gdf.columns:
        if "gis_area_acres" in gdf.columns:
            gdf["gis_area_ha"] = gdf["gis_area_acres"] * 0.404686
        else:
            try:
                utm_crs = gdf.estimate_utm_crs()
                gdf["gis_area_ha"] = (gdf.to_crs(utm_crs).geometry.area / 10000.0).round(4)
            except Exception:
                centroids = gdf.geometry.centroid
                mean_lat = centroids.y.mean()
                m_lat = 111000.0
                m_lon = 111000.0 * np.cos(np.radians(mean_lat))
                areas_sqm = []
                for geom in gdf.geometry:
                    if geom is None or geom.is_empty:
                        areas_sqm.append(4000.0)
                        continue
                    coords = list(geom.exterior.coords) if hasattr(geom, 'exterior') else list(geom.geoms[0].exterior.coords)
                    xs = [pt[0] * m_lon for pt in coords]
                    ys = [pt[1] * m_lat for pt in coords]
                    area = 0.5 * abs(sum(xs[i]*ys[i+1] - xs[i+1]*ys[i] for i in range(len(xs)-1)))
                    areas_sqm.append(area)
                gdf["gis_area_ha"] = [a / 10000.0 for a in areas_sqm]

    if "recorded_area_ha" not in gdf.columns:
        if "recorded_area_acres" in gdf.columns:
            gdf["recorded_area_ha"] = gdf["recorded_area_acres"] * 0.404686
        elif "recorded_extent" in gdf.columns:
            gdf["recorded_area_ha"] = gdf["recorded_extent"] * 0.404686
        else:
            # Fallback to gis area with slight noise
            gdf["recorded_area_ha"] = gdf["gis_area_ha"]

    # 3. Standardize Land Use
    if "recorded_landuse" not in gdf.columns:
        if "land_use" in gdf.columns:
            gdf["recorded_landuse"] = gdf["land_use"]
        elif "recorded_land_use" in gdf.columns:
            gdf["recorded_landuse"] = gdf["recorded_land_use"]
        else:
            gdf["recorded_landuse"] = "Irrigated Agriculture"
            
    # Map common regional names to standard dictionary keys
    lu_mapping = {
        "Wet Agricultural (Tari)": "Irrigated Agriculture",
        "Dry Agricultural (Khushki)": "Rainfed Agriculture",
        "Gram Sabha / Pasture": "Gram Sabha Commons",
        "Non-Agricultural (Conversion)": "Non-Agricultural / Abadi",
        "Fallow": "Fallow / Banjar",
        "Tari": "Irrigated Agriculture",
        "Khushki": "Rainfed Agriculture",
        "Poramboke": "Gram Sabha Commons"
    }
    gdf["recorded_landuse"] = gdf["recorded_landuse"].replace(lu_mapping)

    # 4. Standardize Sentinel-2 NDVI
    if "ndvi_kharif" not in gdf.columns:
        if "s2_ndvi_kharif" in gdf.columns:
            gdf["ndvi_kharif"] = gdf["s2_ndvi_kharif"]
        else:
            gdf["ndvi_kharif"] = 0.70
            
    if "ndvi_rabi" not in gdf.columns:
        if "s2_ndvi_rabi" in gdf.columns:
            gdf["ndvi_rabi"] = gdf["s2_ndvi_rabi"]
        else:
            gdf["ndvi_rabi"] = 0.50
            
    if "ndvi_summer" not in gdf.columns:
        # Default summer estimate based on rabi drop
        gdf["ndvi_summer"] = np.maximum(gdf["ndvi_rabi"] * 0.5, 0.12)

    # 5. Standardize Tenure & Mutation
    current_year = 2026
    if "years_since_mutation" not in gdf.columns:
        if "mutation_year" in gdf.columns:
            gdf["years_since_mutation"] = np.maximum(0, current_year - gdf["mutation_year"])
        else:
            gdf["years_since_mutation"] = 5
            
    if "co_owner_count" not in gdf.columns:
        if "khatedar_count" in gdf.columns:
            gdf["co_owner_count"] = gdf["khatedar_count"]
        else:
            gdf["co_owner_count"] = 1
            
    if "is_litigated" not in gdf.columns:
        if "dispute_flag" in gdf.columns:
            gdf["is_litigated"] = gdf["dispute_flag"]
        else:
            gdf["is_litigated"] = 0
            
    if "dispute_flag" not in gdf.columns:
        gdf["dispute_flag"] = gdf["is_litigated"]

    # 6. Boundary Irregularity raw calculation
    if "boundary_irregularity_raw" not in gdf.columns:
        irreg = []
        for geom in gdf.geometry:
            if geom is None or geom.is_empty:
                irreg.append(0.2)
                continue
            ext = geom.exterior if hasattr(geom, 'exterior') else geom.geoms[0].exterior
            p = ext.length
            a = geom.area
            if p > 0:
                # Isoperimetric quotient Q = 4 * pi * A / P^2
                q = 4 * np.pi * a / (p * p)
                irreg.append(np.clip(1.0 - q, 0.05, 0.95))
            else:
                irreg.append(0.3)
        gdf["boundary_irregularity_raw"] = irreg

    # 7. Survey sequence baseline
    if "survey_sequence_baseline" not in gdf.columns:
        gdf["survey_sequence_baseline"] = np.arange(1, len(gdf) + 1)
        
    # 8. Add Centroids cleanly
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        centroids = gdf.geometry.centroid
        gdf["centroid_lon"] = centroids.x
        gdf["centroid_lat"] = centroids.y
        
    return gdf
