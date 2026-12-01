"""
Cadastral Survey Plan Exporter.

Exports survey planning results to:
- GeoJSON with complete parcel geometries, discrepancy signatures, and cluster tiers.
- Field Survey Roster CSV for Patwaris, Revenue Inspectors, and Surveyors.
"""

import json
import pandas as pd
import geopandas as gpd
from typing import Dict, Any


def export_to_geojson(gdf: gpd.GeoDataFrame, output_path: str = None) -> str:
    """
    Serializes GeoDataFrame to GeoJSON string and optionally writes to disk.
    """
    # Exclude non-serializable or redundant helper columns if needed
    export_df = gdf.copy()
    geojson_str = export_df.to_json(drop_id=True)

    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(geojson_str)

    return geojson_str


def export_to_survey_roster_csv(
    gdf: gpd.GeoDataFrame,
    output_path: str = None
) -> str:
    """
    Generates an operational Field Survey Priority Roster sorted by priority tier
    and composite discrepancy index.
    """
    df = gdf.copy()

    # Sort by priority cluster and discrepancy
    df = df.sort_values(
        by=["cluster_id", "composite_discrepancy_index"],
        ascending=[True, False]
    ).reset_index(drop=True)

    df["survey_priority_rank"] = df.index + 1

    columns_map = {
        "survey_priority_rank": "Priority_Rank",
        "khasra_no": "Khasra_No",
        "priority_tier": "Priority_Tier",
        "cluster_name": "Cluster_Profile",
        "composite_discrepancy_index": "Discrepancy_Index",
        "recorded_area_ha": "Recorded_Area_Ha",
        "gis_area_ha": "GIS_Area_Ha",
        "area_delta_ha": "Area_Delta_Ha",
        "recorded_landuse": "Recorded_Land_Use",
        "ndvi_kharif": "NDVI_Kharif",
        "ndvi_rabi": "NDVI_Rabi",
        "years_since_mutation": "Years_Since_Mutation",
        "co_owner_count": "Co_Owner_Count",
        "is_litigated": "Court_Litigation_Flag",
        "centroid_lat": "Latitude",
        "centroid_lon": "Longitude"
    }

    roster_df = df[list(columns_map.keys())].rename(columns=columns_map)

    csv_str = roster_df.to_csv(index=False)

    if output_path:
        roster_df.to_csv(output_path, index=False)

    return csv_str
