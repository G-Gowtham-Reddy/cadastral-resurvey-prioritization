"""
Cadastral Survey Prioritisation Web GIS Server (FastAPI).

Provides RESTful endpoints for:
- Parcel GeoJSON geometries and cadastral attributes
- Cluster record-discrepancy profiles and radar metrics
- Benchmark quantitative evaluation (Silhouette, ANOVA F, Bootstrap Stability, AUPC vs Baseline)
- Surveyor spatial routing overlay
- GeoJSON & CSV survey roster export
"""

import os
import json
from typing import Optional
from fastapi import FastAPI, Query, Response
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from cadastre.generator import generate_village_cadastre
from cadastre.loader import load_real_cadastre
from cadastre.features import compute_discrepancy_features, get_feature_matrix
from cadastre.clustering import fit_optimal_clusters, rank_and_label_clusters, compute_spatial_survey_route
from cadastre.evaluation import evaluate_clustering_quality, evaluate_cluster_stability, evaluate_baseline_vs_prioritized
from cadastre.exporter import export_to_geojson, export_to_survey_roster_csv
from cadastre.config import APIConfig

app = FastAPI(
    title="Cadastral Resurvey Prioritisation System",
    description="SIH 2026 - PS ID: SIH26010 | Ministry of Rural Development",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory application state
STATE = {
    "gdf": None,
    "geojson_dict": None,
    "profiles": None,
    "evaluation": None,
    "routes": {},
    "current_dataset": "kurmatarai"
}


def initialize_state(dataset: str = "kurmatarai", n_parcels: int = 400, random_state: int = 42):
    """Loads authentic cadastral data (ZERO MOCK DATA) and executes clustering & evaluation pipeline."""
    data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
    paths = {
        "kurmatarai": (os.path.join(data_dir, "kurmatarai_cadastre.geojson"), "Kurmatarai Village, Dhamtari (NCOG / Survey of India — 1,001 Real Parcels)"),
        "biretara": (os.path.join(data_dir, "biretara_cadastre.geojson"), "Biretara Village, Dhamtari (NCOG / Survey of India — 1,162 Real Parcels)"),
        "rawanguda": (os.path.join(data_dir, "rawanguda_cadastre.geojson"), "Rawanguda Village, Dhamtari (NCOG / Survey of India — 898 Real Parcels)"),
        "telangana": (os.path.join(data_dir, "telangana_study_village.geojson"), "Golconda Sector, Hyderabad, Telangana (TRACGIS / OpenCity — 350 Real Parcels)")
    }
    
    target_key = dataset.lower() if dataset.lower() in paths else "kurmatarai"
    fpath, desc = paths[target_key]
    gdf_raw = load_real_cadastre(fpath)
    STATE["current_dataset"] = desc

    # 2. Extract Discrepancy Features
    gdf_feat = compute_discrepancy_features(gdf_raw)

    # 3. Fit Clusters & Profiles
    X, feat_names = get_feature_matrix(gdf_feat)
    model, best_k, sil_score, score_dict = fit_optimal_clusters(X, min_k=3, max_k=6, random_state=random_state)
    labels = model.labels_

    gdf_clustered, profiles = rank_and_label_clusters(gdf_feat, labels)

    # 4. Run Benchmark Evaluation Suite
    quality_metrics = evaluate_clustering_quality(X, gdf_clustered["cluster_id"].values, gdf_clustered)
    stability_metrics = evaluate_cluster_stability(
        X, gdf_clustered["cluster_id"].values, k=best_k, n_iterations=100, random_state=random_state
    )
    baseline_metrics = evaluate_baseline_vs_prioritized(gdf_clustered)

    eval_results = {
        "optimal_k": best_k,
        "candidate_k_silhouettes": score_dict,
        "silhouette_score": quality_metrics["silhouette_score"],
        "discrepancy_separation": quality_metrics["discrepancy_separation"],
        "cluster_stability": stability_metrics,
        "baseline_comparison": baseline_metrics
    }

    # 5. Pre-compute routes for top priority clusters (Cluster 0, 1)
    routes = {}
    for c_id in range(min(3, best_k)):
        routes[c_id] = compute_spatial_survey_route(gdf_clustered, cluster_id=c_id)

    # Convert GeoDataFrame to GeoJSON dict for fast serving
    geojson_str = export_to_geojson(gdf_clustered)
    geojson_dict = json.loads(geojson_str)

    STATE["gdf"] = gdf_clustered
    STATE["geojson_dict"] = geojson_dict
    STATE["profiles"] = profiles
    STATE["evaluation"] = eval_results
    STATE["routes"] = routes


# Initialize on startup
initialize_state()

# Static directory setup
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
if not os.path.exists(STATIC_DIR):
    os.makedirs(STATIC_DIR)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

FRONTEND_DIST = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "frontend", "dist")
if os.path.exists(os.path.join(FRONTEND_DIST, "assets")):
    app.mount("/assets", StaticFiles(directory=os.path.join(FRONTEND_DIST, "assets")), name="assets")

NOTEBOOK_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "notebook")
if os.path.exists(NOTEBOOK_DIR):
    app.mount("/notebook-reports", StaticFiles(directory=NOTEBOOK_DIR), name="notebook-reports")


@app.get("/", response_class=HTMLResponse)
async def serve_index():
    dist_index = os.path.join(FRONTEND_DIST, "index.html")
    if os.path.exists(dist_index):
        with open(dist_index, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    index_file = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(index_file):
        with open(index_file, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    return HTMLResponse("<h2>Web GIS Dashboard UI Loading...</h2>")


@app.get("/style.css")
async def serve_css():
    return FileResponse(os.path.join(STATIC_DIR, "style.css"))


@app.get("/app.js")
async def serve_js():
    return FileResponse(os.path.join(STATIC_DIR, "app.js"))


@app.get("/favicon.ico")
async def serve_favicon():
    return Response(status_code=204)


@app.get("/api/cadastre")
async def get_cadastre():
    """Returns the village parcel GeoJSON FeatureCollection."""
    return JSONResponse(content=STATE["geojson_dict"])


@app.get("/api/cluster-profiles")
async def get_cluster_profiles():
    """Returns record-discrepancy profiles for each identified parcel group."""
    return JSONResponse(content=STATE["profiles"])


@app.get("/api/evaluation")
async def get_evaluation_metrics():
    """
    Returns the comprehensive quantitative evaluation suite:
    Silhouette, ANOVA F-statistic, 100-run Bootstrap ARI stability, and AUPC vs. baseline.
    """
    return JSONResponse(content=STATE["evaluation"])


@app.get("/api/survey-route")
async def get_survey_route(cluster_id: int = Query(0, description="Cluster ID for route")):
    """Returns the spatial TSP survey route coordinates for the specified cluster."""
    if cluster_id not in STATE["routes"]:
        STATE["routes"][cluster_id] = compute_spatial_survey_route(STATE["gdf"], cluster_id=cluster_id)
    return JSONResponse(content=STATE["routes"][cluster_id])


@app.get("/api/export/geojson")
async def export_geojson_file():
    """Exports and downloads the complete survey plan GeoJSON."""
    geojson_str = export_to_geojson(STATE["gdf"])
    return Response(
        content=geojson_str,
        media_type="application/geo+json",
        headers={"Content-Disposition": "attachment; filename=survey_prioritisation_plan.geojson"}
    )


@app.get("/api/export/csv")
async def export_csv_file():
    """Exports and downloads the field survey priority roster CSV."""
    csv_str = export_to_survey_roster_csv(STATE["gdf"])
    return Response(
        content=csv_str,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=field_survey_priority_roster.csv"}
    )


@app.get("/api/current-dataset")
async def get_current_dataset():
    """Returns the currently active dataset information."""
    return JSONResponse(content={
        "dataset": STATE["current_dataset"],
        "parcel_count": len(STATE["gdf"])
    })


@app.get("/api/external-apis")
async def get_external_apis():
    """Returns the configuration and connectivity status of the 8 external geospatial resources."""
    return JSONResponse(content=APIConfig.get_summary())


@app.post("/api/switch-dataset")
async def switch_dataset(dataset: str = Query("kurmatarai", description="'kurmatarai', 'biretara', 'rawanguda', or 'telangana'")):
    """Switches between authentic real-world cadastral datasets (ZERO MOCK DATA)."""
    initialize_state(dataset=dataset)
    return JSONResponse(content={
        "status": "success",
        "dataset": STATE["current_dataset"],
        "parcel_count": len(STATE["gdf"])
    })


@app.post("/api/regenerate")
async def regenerate_cadastre(n_parcels: int = 400, seed: int = 42):
    """Regenerates the village cadastre with custom size or seed."""
    initialize_state(n_parcels=n_parcels, random_state=seed)
    return JSONResponse(content={"status": "success", "parcel_count": len(STATE["gdf"])})
