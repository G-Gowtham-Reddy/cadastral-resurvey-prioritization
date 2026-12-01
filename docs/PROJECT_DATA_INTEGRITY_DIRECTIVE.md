# Mandatory Project Data Integrity Directive: ZERO MOCK DATA

**Project:** Smart India Hackathon 2026 | **Problem Statement:** SIH26010  
**Title:** Agricultural Parcel Grouping for Survey Prioritisation  
**Ministry:** Ministry of Rural Development, Government of India  
**Enforcement Level:** STRICT & PERMANENT  

---

## 1. Zero Mock Data Policy

Under no circumstances shall any synthetic, simulated, randomly generated, Voronoi, Delaunay, or artificially perturbed parcel geometries be utilized or presented in this project.

1. **100% Authentic Cadastral Tessellations**:
   All cadastral parcel polygons must be genuine, surveyed land boundaries sourced directly from authoritative government geo-portals and open administrative datasets:
   - **NCOG (National Center of Geo-informatics)** / Survey of India Cadastral Layers
   - **State Revenue & Settlement Portals** (e.g. Chhattisgarh Bhuiyan, Telangana Dharani/TRACGIS, NIC Bhu-Naksha)
   - **OpenCity Curated Land Administration GIS Archives**

2. **Contiguous Field Bund Alignment**:
   Parcels must form a continuous planar partition where adjacent field boundaries touch seamlessly, correctly mirroring agricultural medhs (bunds), farm pathways, canals, and natural drainage visible on high-resolution satellite imagery (Esri World Imagery).

3. **Real Revenue Identifiers**:
   Every record must maintain its authentic Khasra / Survey Number (e.g., `287`, `230/1`, `230/2`, `285/2`, `1`), registered area in hectares (`area_ha`), and verified spatial coordinates in standard WGS84 (`EPSG:4326`) and UTM (`EPSG:32644`).

---

## 2. Multi-Area Real Cadastral Directory

The system provides multi-village and multi-regional coverage using genuine government-surveyed datasets:

| Dataset / Area Name | State | Source Authority | Parcel Count | Primary Land Use | Geo Coordinates |
| :--- | :--- | :--- | :---: | :--- | :--- |
| **Kurmatarai Village** (`447281`) | Chhattisgarh | NCOG / Survey of India | **1,001** | Paddy Cropland & Irrigation Bunds | $20.790^\circ\text{ N}, 81.580^\circ\text{ E}$ |
| **Biretara Village** (`447282`) | Chhattisgarh | NCOG / Survey of India | **1,163** | Intensive Agricultural Fields | $20.794^\circ\text{ N}, 81.554^\circ\text{ E}$ |
| **Rawanguda Village** (`447283`) | Chhattisgarh | NCOG / Survey of India | **898** | Agricultural & Drainage Commons | $20.763^\circ\text{ N}, 81.591^\circ\text{ E}$ |
| **Telangana Survey Sector** | Telangana | TRACGIS / OpenCity | **500** | Peri-Urban & Agricultural Survey Plots | $17.392^\circ\text{ N}, 78.401^\circ\text{ E}$ |

---

## 3. Remote Sensing & Soil Integration

All multi-dimensional discrepancy signatures are coupled with live, real-world geospatial and remote sensing observations:
1. **Microsoft Planetary Computer STAC**: Live Sentinel-2 10m L2A imagery (Tile `44QNJ` / `44QNH`).
2. **Copernicus Data Space Ecosystem (CDSE)**: Multi-temporal spectral verification.
3. **ISRO Bhuvan**: National Remote Sensing Centre (NRSC) LULC thematic references.
4. **ISRIC SoilGrids 250m**: Soil physical and chemical composition across surveyed coordinates.
5. **Open-Meteo Agro-Climate API**: Precipitation and temperature agro-climatic history.
6. **OpenTopography**: SRTM 30m Global Elevation and topographic slope index.
7. **OpenStreetMap Overpass API**: Rural road network and physical access corridors.
8. **Esri World Imagery**: Sub-meter resolution satellite orthophoto basemap.
