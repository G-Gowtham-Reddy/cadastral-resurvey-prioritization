"""
Central Configuration & External API Credentials Manager.

Reads environment variables and .env configuration for the 8 external remote sensing
and geospatial APIs used in the Cadastral Resurvey Prioritisation System (SIH26010).
"""

import os
from typing import Dict, Any


def load_env_file(filepath: str = ".env"):
    """Lightweight .env parser without requiring external python-dotenv package."""
    if not os.path.exists(filepath):
        return
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                key, val = line.split("=", 1)
                key = key.strip()
                val = val.strip().strip('"').strip("'")
                if key and key not in os.environ:
                    os.environ[key] = val


# Load .env file automatically on import
load_env_file()


class APIConfig:
    """Configuration endpoints and credentials for the 8 external geospatial resources."""

    # 1. Microsoft Planetary Computer STAC API (Sentinel-2 L2A - Public, Zero-Key)
    PLANETARY_COMPUTER_STAC_URL = os.environ.get(
        "PLANETARY_COMPUTER_STAC_URL",
        "https://planetarycomputer.microsoft.com/api/stac/v1"
    )
    PLANETARY_COMPUTER_API_KEY = os.environ.get("PLANETARY_COMPUTER_API_KEY", "")

    # 2. Copernicus Data Space Ecosystem (CDSE) STAC API (ESA Open Access)
    COPERNICUS_CDSE_STAC_URL = os.environ.get(
        "COPERNICUS_CDSE_STAC_URL",
        "https://catalogue.dataspace.copernicus.eu/stac"
    )
    COPERNICUS_CLIENT_ID = os.environ.get("COPERNICUS_CLIENT_ID", "")
    COPERNICUS_CLIENT_SECRET = os.environ.get("COPERNICUS_CLIENT_SECRET", "")

    # 3. ISRO Bhuvan Web Map Services (National Remote Sensing Centre, India)
    BHUVAN_WMS_URL = os.environ.get(
        "BHUVAN_WMS_URL",
        "https://bhuvan-vec1.nrsc.gov.in/bhuvan/wms"
    )

    # 4. ISRIC SoilGrids REST API (Global Soil Information Facilities - Public, Zero-Key)
    SOILGRIDS_API_URL = os.environ.get(
        "SOILGRIDS_API_URL",
        "https://rest.isric.org/soilgrids/v2.0/properties/query"
    )

    # 5. Open-Meteo Agro-Climate & Weather API (Copernicus Climate - Public, Zero-Key)
    OPEN_METEO_ARCHIVE_URL = os.environ.get(
        "OPEN_METEO_ARCHIVE_URL",
        "https://archive-api.open-meteo.com/v1/archive"
    )

    # 6. OpenTopography Global SRTM 30m DEM API (NASA/USGS Terrain)
    OPENTOPOGRAPHY_API_URL = os.environ.get(
        "OPENTOPOGRAPHY_API_URL",
        "https://portal.opentopography.org/API/globaldem"
    )
    # OpenTopography allows free community API keys; demo public fallback
    OPENTOPOGRAPHY_API_KEY = os.environ.get(
        "OPENTOPOGRAPHY_API_KEY",
        "demo_key_or_user_token"
    )

    # 7. OpenStreetMap / Overpass API (Roads, Waterways, Settlements - Public, Zero-Key)
    OVERPASS_API_URL = os.environ.get(
        "OVERPASS_API_URL",
        "https://overpass-api.de/api/interpreter"
    )

    # 8. CARTO / Mapbox Basemaps Vector Tile API
    CARTO_BASEMAP_URL = os.environ.get(
        "CARTO_BASEMAP_URL",
        "https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png"
    )
    MAPBOX_ACCESS_TOKEN = os.environ.get("MAPBOX_ACCESS_TOKEN", "")

    @classmethod
    def get_summary(cls) -> Dict[str, Any]:
        """Returns the operational status of all 8 API connectors."""
        return {
            "1_planetary_computer": {
                "name": "Microsoft Planetary Computer STAC (Sentinel-2 10m L2A)",
                "auth_type": "Public Open Access (Zero-Key)",
                "endpoint": cls.PLANETARY_COMPUTER_STAC_URL,
                "status": "Configured"
            },
            "2_copernicus_cdse": {
                "name": "Copernicus Data Space Ecosystem (ESA CDSE STAC)",
                "auth_type": "Open STAC Catalog / OAuth Optional",
                "endpoint": cls.COPERNICUS_CDSE_STAC_URL,
                "status": "Configured"
            },
            "3_isro_bhuvan": {
                "name": "ISRO Bhuvan Web Map Services (NRSC LULC & Cadastre)",
                "auth_type": "Public OGC WMS/WFS",
                "endpoint": cls.BHUVAN_WMS_URL,
                "status": "Configured"
            },
            "4_isric_soilgrids": {
                "name": "ISRIC SoilGrids 250m Global Soil Properties REST API",
                "auth_type": "Public Open REST (Zero-Key)",
                "endpoint": cls.SOILGRIDS_API_URL,
                "status": "Configured"
            },
            "5_open_meteo": {
                "name": "Open-Meteo Agro-Climate & Precipitation Archive API",
                "auth_type": "Public Open REST (Zero-Key)",
                "endpoint": cls.OPEN_METEO_ARCHIVE_URL,
                "status": "Configured"
            },
            "6_opentopography": {
                "name": "OpenTopography SRTM 30m Global DEM API",
                "auth_type": "Free Community API Key",
                "endpoint": cls.OPENTOPOGRAPHY_API_URL,
                "status": "Configured (API Key: " + ("Custom Provided" if cls.OPENTOPOGRAPHY_API_KEY != "demo_key_or_user_token" else "Default/Demo") + ")"
            },
            "7_openstreetmap_overpass": {
                "name": "OpenStreetMap Overpass API (Rural Roads & Pathways)",
                "auth_type": "Public Open REST (Zero-Key)",
                "endpoint": cls.OVERPASS_API_URL,
                "status": "Configured"
            },
            "8_carto_mapbox": {
                "name": "CARTO / Mapbox Basemaps Vector Tile Service",
                "auth_type": "Public Tile URL / Mapbox Token Optional",
                "endpoint": cls.CARTO_BASEMAP_URL,
                "status": "Configured"
            }
        }
