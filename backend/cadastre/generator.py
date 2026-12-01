"""
Synthetic Indian Cadastral Benchmark Dataset Generator.

Simulates rural village revenue parcels (Mauza/Tehsil) with:
- Realistic Voronoi/Delaunay cadastral geometries (irregular parcel polygons)
- Khasra numbering (survey numbers and historical batwara sub-divisions)
- Record of Rights (RoR / Jamabandi) registry attributes
- Drone/GIS digitized survey polygons vs. legacy chain-surveyed areas
- Multi-temporal satellite NDVI spectral responses (Kharif, Rabi, Summer)
- Mutation history, tenure fragmentation, and boundary friction
"""

import numpy as np
from scipy.spatial import Voronoi
from shapely.geometry import Polygon, MultiPolygon, Point, box
from shapely.ops import unary_union
import geopandas as gpd
import pandas as pd


def generate_village_cadastre(
    n_parcels: int = 400,
    village_name: str = "Mauza Rampur",
    tehsil_name: str = "Sadar",
    district_name: str = "Mirzapur",
    state_name: str = "Uttar Pradesh",
    center_lat: float = 25.1337,
    center_lon: float = 82.5644,
    random_state: int = 42
) -> gpd.GeoDataFrame:
    """
    Generates a realistic Indian revenue village cadastral dataset with
    associated RoR Jamabandi records and satellite vegetation signatures.

    Parameters:
        n_parcels: Number of cadastral parcels to synthesize.
        village_name: Name of revenue village (Mauza).
        tehsil_name: Administrative sub-division (Tehsil/Taluk).
        district_name: Revenue district.
        state_name: State jurisdiction.
        center_lat, center_lon: Center coordinates in WGS84.
        random_state: Seed for reproducibility.

    Returns:
        gpd.GeoDataFrame containing parcel geometries and rich cadastral attributes.
    """
    rng = np.random.RandomState(random_state)

    # 1. Generate spatial points in local metric projection (meters)
    # Approx village size: ~150-300 hectares (1.5 - 3 sq km)
    scale_x = 1800.0  # meters width
    scale_y = 1500.0  # meters height

    # Use a clustered Poisson-disk style distribution to simulate natural settlement & fields
    # Center settlement area (Abadi / residential hub) + surrounding fields
    n_seeds = int(n_parcels * 1.35)
    raw_x = rng.uniform(-scale_x / 2, scale_x / 2, n_seeds)
    raw_y = rng.uniform(-scale_y / 2, scale_y / 2, n_seeds)

    # Add slight non-uniform density (higher density near village settlement)
    r = np.sqrt(raw_x**2 + raw_y**2)
    mask = rng.uniform(0, 1, n_seeds) > (r / (np.max(r) * 1.6))**1.5
    seed_x = raw_x[mask]
    seed_y = raw_y[mask]

    # Ensure we have at least n_parcels points
    if len(seed_x) < n_parcels:
        extra_x = rng.uniform(-scale_x / 2, scale_x / 2, n_parcels - len(seed_x))
        extra_y = rng.uniform(-scale_y / 2, scale_y / 2, n_parcels - len(seed_y))
        seed_x = np.concatenate([seed_x, extra_x])
        seed_y = np.concatenate([seed_y, extra_y])

    points = np.column_stack([seed_x[:n_parcels], seed_y[:n_parcels]])

    # 2. Add bounding buffer points to enclose Voronoi cells cleanly
    bound_buffer = max(scale_x, scale_y) * 2.5
    bounding_box = np.array([
        [-bound_buffer, -bound_buffer],
        [bound_buffer, -bound_buffer],
        [bound_buffer, bound_buffer],
        [-bound_buffer, bound_buffer],
        [0, -bound_buffer], [0, bound_buffer],
        [-bound_buffer, 0], [bound_buffer, 0]
    ])
    all_points = np.vstack([points, bounding_box])

    # 3. Voronoi Tessellation
    vor = Voronoi(all_points)

    # Define village boundary polygon (irregular natural boundary)
    envelope = box(-scale_x * 0.48, -scale_y * 0.48, scale_x * 0.48, scale_y * 0.48)

    # Coordinate transformation factors to WGS84 near center_lat, center_lon
    # 1 deg latitude ~ 110,574 meters
    # 1 deg longitude ~ 111,320 * cos(lat) meters
    m_per_deg_lat = 111000.0
    m_per_deg_lon = 111000.0 * np.cos(np.radians(center_lat))

    polygons = []
    centroids_m = []

    for i in range(n_parcels):
        region_idx = vor.point_region[i]
        region = vor.regions[region_idx]
        if not region or -1 in region:
            continue
        poly_coords = [vor.vertices[v] for v in region]
        if len(poly_coords) < 3:
            continue
        try:
            poly = Polygon(poly_coords)
            clipped = poly.intersection(envelope)
            if clipped.is_empty or clipped.area < 100.0:  # Skip degenerate small slivers
                continue
            if isinstance(clipped, MultiPolygon):
                # Keep largest part
                clipped = max(clipped.geoms, key=lambda g: g.area)

            # Convert local meters to WGS84 coordinates
            ext_coords = np.array(clipped.exterior.coords)
            wgs84_lon = center_lon + (ext_coords[:, 0] / m_per_deg_lon)
            wgs84_lat = center_lat + (ext_coords[:, 1] / m_per_deg_lat)
            wgs84_poly = Polygon(np.column_stack([wgs84_lon, wgs84_lat]))

            polygons.append(wgs84_poly)
            centroids_m.append((clipped.centroid.x, clipped.centroid.y, clipped.area))
        except Exception:
            continue

    actual_n = len(polygons)

    # 4. Synthesize Khasra Numbers & Sub-divisions
    # Traditional Indian revenue cadastre has base Khasra numbers 1 to N,
    # with batwara (partition) sub-numbers like 14/1, 14/2
    khasra_ids = []
    base_counter = 1
    i = 0
    while i < actual_n:
        # 15% chance of being a sub-divided parcel
        if rng.uniform(0, 1) < 0.15 and i + 1 < actual_n:
            khasra_ids.append(f"{base_counter}/1")
            khasra_ids.append(f"{base_counter}/2")
            i += 2
        else:
            khasra_ids.append(f"{base_counter}")
            i += 1
        base_counter += 1

    khasra_ids = khasra_ids[:actual_n]

    # 5. Calculate Geodesic GIS Area (Hectares)
    # 1 hectare = 10,000 sq meters
    gis_areas_ha = np.array([c[2] / 10000.0 for c in centroids_m])

    # 6. Synthesize Cadastral Record-of-Rights (RoR / Jamabandi) Attributes
    # Land-use distribution in typical Indian rural village:
    # 60% Irrigated Double Crop (Kharif + Rabi)
    # 15% Rainfed Single Crop
    # 10% Fallow / Banjar Land
    # 7% Orchard / Plantation (Horticulture)
    # 5% Gram Sabha / Community Commons (Gair-Mumkin / Charagah)
    # 3% Non-Agricultural (Abadi / Built-up / Roadside)
    landuse_classes = [
        "Irrigated Agriculture",
        "Rainfed Agriculture",
        "Fallow / Banjar",
        "Orchard / Plantation",
        "Gram Sabha Commons",
        "Non-Agricultural / Abadi"
    ]
    landuse_probs = [0.60, 0.15, 0.10, 0.07, 0.05, 0.03]
    recorded_landuse = rng.choice(landuse_classes, size=actual_n, p=landuse_probs)

    # 7. Synthesize Discrepancies & Anomalies
    # In Indian land administration, roughly:
    # - 65% of parcels are relatively consistent (routine variations: ±1-4% area delta, matching land use, low dormancy)
    # - 15% have Boundary / Area Inconsistencies (legacy chain error, physical encroachment into unmeasured field bunds)
    # - 10% have Land-Use Conflict (recorded as agricultural, but converted to illegal brick kiln/commercial, or fallow, or encroached commons)
    # - 10% have Severe Succession / Legal Dormancy (unmutated deaths > 25 yrs, 5+ dispute-ridden heirs, civil court stay)

    anomaly_type = rng.choice(
        ["consistent", "area_boundary_defect", "landuse_mismatch", "legal_dormancy"],
        size=actual_n,
        p=[0.65, 0.15, 0.10, 0.10]
    )

    recorded_areas_ha = []
    observed_ndvi_kharif = []
    observed_ndvi_rabi = []
    observed_ndvi_summer = []
    years_since_mutation = []
    co_owner_counts = []
    is_litigated = []
    boundary_irregularity_raw = []

    for i in range(actual_n):
        gis_area = gis_areas_ha[i]
        anom = anomaly_type[i]
        lu = recorded_landuse[i]
        poly = polygons[i]

        # Perimeter-to-area compactness ratio (isoperimetric defect)
        # For a circle, 4*pi*area/p^2 = 1.0. For irregular parcels, this drops to 0.2 - 0.7.
        peri_m = poly.length * m_per_deg_lat  # approx meters perimeter
        area_m = centroids_m[i][2]
        compactness = (4.0 * np.pi * area_m) / (peri_m ** 2 + 1e-6)

        # Baseline attributes
        if anom == "consistent":
            # Recorded area very close to GIS area (within ±3%)
            area_factor = rng.normal(1.0, 0.025)
            rec_area = max(0.05, gis_area * area_factor)

            # Normal seasonal NDVI matching land use
            if lu == "Irrigated Agriculture":
                k_ndvi = rng.uniform(0.65, 0.85)
                r_ndvi = rng.uniform(0.70, 0.88)
                s_ndvi = rng.uniform(0.20, 0.35)
            elif lu == "Rainfed Agriculture":
                k_ndvi = rng.uniform(0.55, 0.75)
                r_ndvi = rng.uniform(0.25, 0.40)
                s_ndvi = rng.uniform(0.12, 0.22)
            elif lu == "Fallow / Banjar":
                k_ndvi = rng.uniform(0.18, 0.28)
                r_ndvi = rng.uniform(0.15, 0.25)
                s_ndvi = rng.uniform(0.10, 0.20)
            elif lu == "Orchard / Plantation":
                k_ndvi = rng.uniform(0.60, 0.80)
                r_ndvi = rng.uniform(0.58, 0.78)
                s_ndvi = rng.uniform(0.50, 0.70)
            elif lu == "Gram Sabha Commons":
                k_ndvi = rng.uniform(0.20, 0.38)
                r_ndvi = rng.uniform(0.18, 0.32)
                s_ndvi = rng.uniform(0.12, 0.22)
            else:  # Non-Agricultural
                k_ndvi = rng.uniform(0.08, 0.18)
                r_ndvi = rng.uniform(0.08, 0.18)
                s_ndvi = rng.uniform(0.06, 0.15)

            mut_years = rng.choice([1, 2, 3, 5, 8], p=[0.3, 0.3, 0.2, 0.15, 0.05])
            owners = rng.choice([1, 2, 3], p=[0.60, 0.30, 0.10])
            litigated = 0
            b_irreg = max(0.0, rng.normal(0.15, 0.05))

        elif anom == "area_boundary_defect":
            # Severe discrepancy between legacy RoR area and digitized drone GIS polygon
            # Discrepancy up to 25% - 65%
            delta_dir = rng.choice([-1.0, 1.0])
            rec_area = max(0.05, gis_area * (1.0 + delta_dir * rng.uniform(0.25, 0.65)))

            # Normal crops, but high boundary irregularity / encroachment friction
            k_ndvi = rng.uniform(0.55, 0.80)
            r_ndvi = rng.uniform(0.50, 0.75)
            s_ndvi = rng.uniform(0.18, 0.30)
            mut_years = rng.randint(4, 18)
            owners = rng.choice([2, 3, 4, 5], p=[0.3, 0.3, 0.2, 0.2])
            litigated = int(rng.uniform(0, 1) < 0.25)
            b_irreg = rng.uniform(0.55, 0.95)

        elif anom == "landuse_mismatch":
            # Significant divergence between RoR registered land-use and satellite NDVI
            rec_area = max(0.05, gis_area * rng.normal(1.0, 0.06))
            if lu in ["Irrigated Agriculture", "Rainfed Agriculture"]:
                # Recorded as crop, but observed as completely abandoned or unauthorized structure
                k_ndvi = rng.uniform(0.08, 0.18)
                r_ndvi = rng.uniform(0.08, 0.18)
                s_ndvi = rng.uniform(0.05, 0.14)
            elif lu == "Gram Sabha Commons":
                # Recorded as public commons, but encroached into intensive commercial farming!
                k_ndvi = rng.uniform(0.72, 0.88)
                r_ndvi = rng.uniform(0.75, 0.90)
                s_ndvi = rng.uniform(0.35, 0.55)
            else:
                # Inverted vegetation response
                k_ndvi = rng.uniform(0.10, 0.22)
                r_ndvi = rng.uniform(0.10, 0.22)
                s_ndvi = rng.uniform(0.08, 0.16)

            mut_years = rng.randint(5, 22)
            owners = rng.choice([1, 2, 3, 4], p=[0.4, 0.3, 0.2, 0.1])
            litigated = int(rng.uniform(0, 1) < 0.20)
            b_irreg = rng.uniform(0.25, 0.60)

        else:  # legal_dormancy
            # Unmutated title for decades, multi-party disputed inheritance
            rec_area = max(0.05, gis_area * rng.normal(1.0, 0.12))
            k_ndvi = rng.uniform(0.30, 0.65)
            r_ndvi = rng.uniform(0.28, 0.60)
            s_ndvi = rng.uniform(0.15, 0.25)
            mut_years = rng.randint(22, 48)  # 20 to 48 years dormant!
            owners = rng.randint(5, 14)       # heavily fragmented co-sharers
            litigated = int(rng.uniform(0, 1) < 0.65)  # 65% dispute rate
            b_irreg = rng.uniform(0.30, 0.70)

        recorded_areas_ha.append(round(rec_area, 3))
        observed_ndvi_kharif.append(round(k_ndvi, 3))
        observed_ndvi_rabi.append(round(r_ndvi, 3))
        observed_ndvi_summer.append(round(s_ndvi, 3))
        years_since_mutation.append(mut_years)
        co_owner_counts.append(owners)
        is_litigated.append(litigated)
        boundary_irregularity_raw.append(round(b_irreg, 3))

    # Construct GeoDataFrame
    gdf = gpd.GeoDataFrame({
        "khasra_no": khasra_ids,
        "village": village_name,
        "tehsil": tehsil_name,
        "district": district_name,
        "state": state_name,
        "recorded_area_ha": recorded_areas_ha,
        "gis_area_ha": np.round(gis_areas_ha, 3),
        "recorded_landuse": recorded_landuse,
        "ndvi_kharif": observed_ndvi_kharif,
        "ndvi_rabi": observed_ndvi_rabi,
        "ndvi_summer": observed_ndvi_summer,
        "years_since_mutation": years_since_mutation,
        "co_owner_count": co_owner_counts,
        "is_litigated": is_litigated,
        "boundary_irregularity_raw": boundary_irregularity_raw,
        "ground_truth_anomaly": anomaly_type
    }, geometry=polygons, crs="EPSG:4326")

    # Add centroid lat/lon for easy spatial inspection and marker placement
    import shapely
    centroids = shapely.centroid(gdf.geometry.values)
    gdf["centroid_lon"] = [c.x for c in centroids]
    gdf["centroid_lat"] = [c.y for c in centroids]

    return gdf
