# Cadastral Resurvey Prioritization & Route Optimization

An end-to-end geospatial analytics, unsupervised clustering, and Web GIS platform for prioritizing rural land resurveys across Indian cadastral parcels (SIH26010).

## Overview

Traditional village resurveys inspect land holdings sequentially by Khasra/survey number, spending equal time on stable farmland and high-risk parcels. This system fuses government cadastral polygons with seasonal Sentinel-2 NDVI indices and Record of Rights (RoR) ownership metadata to rank resurvey urgency and generate an optimized field itinerary.

### Core Capabilities

- **Multi-Dimensional Discrepancy Scoring:** Computes four bounded `[0, 1]` indicators per parcel:
  - `S_area`: Legal RoR area vs. digitized GIS polygon area discrepancy.
  - `S_lu`: Seasonal Sentinel-2 NDVI divergence (`Kharif`, `Rabi`, `Summer`) against expected land-use profiles.
  - `S_bound`: Boundary irregularity using vertex noise and isoperimetric compactness.
  - `S_tenure`: Tenure dormancy combining mutation age, co-owner fragmentation, and litigation flags.
- **Composite Discrepancy Index (CDI) & Unsupervised Clustering:** Standardizes a 7-feature matrix and applies Silhouette-guided `K-Means++` clustering (`k ∈ {3, 4, 5, 6}`) to stratify parcels into actionable priority tiers (**Tier 1: Immediate Resurvey**, **Tier 2: Targeted Verification**, **Tier 3: Routine Maintenance**).
- **2-Opt Spatial Route Optimization:** Sequences urgent Tier 1 holdings into a compact field survey tour using a nearest-neighbor + 2-Opt TSP solver.
- **Interactive Web GIS Portal:** FastAPI backend + React/Leaflet/Chart.js frontend with multi-village switching, parcel inspection, live analytics, and GeoJSON/CSV roster export.

## Supported Datasets

Pre-processed authentic datasets included under `backend/data/processed/`:
- **Kurmatarai (447281)** — Dhamtari, Chhattisgarh (`1,001` parcels)
- **Biretara (447282)** — Dhamtari, Chhattisgarh (`1,162` parcels)
- **Rawanguda (447283)** — Dhamtari, Chhattisgarh (`898` parcels)
- **Telangana Study Village (Golconda Sector)** — Telangana (`350` parcels)

## Project Structure

```text
Project396/
├── backend/
│   ├── app/            # FastAPI server & API routes
│   ├── cadastre/       # Loader, feature engineering, clustering, evaluation, routing, exporter
│   ├── data/           # Processed GeoJSON/CSV village datasets
│   ├── notebook/       # Phase-wise EDA, preprocessing, feature engineering & evaluation notebooks
│   └── tests/          # Unit & integration test suite
├── frontend/           # React + Vite + Tailwind + Leaflet + Chart.js Web GIS UI
├── docs/               # Project data integrity guidelines
├── start_project.py    # One-click backend launcher
├── run_tests.py        # Test runner (unittest)
└── requirements.txt    # Python dependencies
```

## Quick Start

### 1. Backend Setup
```bash
pip install -r requirements.txt
cp .env.example .env
python start_project.py
```
The FastAPI server starts on `http://127.0.0.1:8000` (auto-falling back to `8001+` if busy).

### 2. Frontend Setup (Optional Dev Mode)
```bash
cd frontend
npm install
npm run dev
```

### 3. Run Tests
```bash
python run_tests.py
```
