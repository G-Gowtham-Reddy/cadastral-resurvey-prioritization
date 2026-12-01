import React, { useEffect, useRef } from 'react';
import L from 'leaflet';

export default function CadastralMap({ 
  geojsonData, 
  routeData, 
  selectedParcel, 
  onSelectParcel, 
  activeTierFilter,
  showSatellite,
  showRoute,
  showLabels 
}) {
  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const geojsonLayerRef = useRef(null);
  const routeLayerRef = useRef(null);
  const baseTileRef = useRef(null);

  // Cluster Tier Palette
  const TIER_COLORS = {
    0: '#E53935', // Cluster 0 (Critical Tier 1) - Red
    1: '#FB8C00', // Cluster 1 (Tier 2) - Orange
    2: '#FDD835', // Cluster 2 (Tier 3) - Gold
    3: '#43A047', // Cluster 3 (Routine) - Green
    4: '#1E88E5',
    5: '#8E24AA'
  };

  // 1. Initialize Map Instance
  useEffect(() => {
    if (!mapContainerRef.current) return;
    if (mapInstanceRef.current) return;

    const map = L.map(mapContainerRef.current, {
      center: [20.7073, 81.5498],
      zoom: 15,
      zoomControl: false,
      attributionControl: false,
    });

    L.control.zoom({ position: 'topleft' }).addTo(map);
    L.control.scale({ imperial: false, position: 'bottomleft' }).addTo(map);

    mapInstanceRef.current = map;

    return () => {
      map.remove();
      mapInstanceRef.current = null;
    };
  }, []);

  // 2. Base Tile Switching (Esri World Imagery vs CartoDB Light)
  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map) return;

    if (baseTileRef.current) {
      map.removeLayer(baseTileRef.current);
    }

    let tileUrl = '';
    let maxZoom = 19;

    if (showSatellite) {
      tileUrl = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}';
    } else {
      tileUrl = 'https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png';
      maxZoom = 20;
    }

    const tileLayer = L.tileLayer(tileUrl, { maxZoom }).addTo(map);
    baseTileRef.current = tileLayer;
  }, [showSatellite]);

  // 3. Render Cadastral Parcel Polygons
  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map || !geojsonData) return;

    if (geojsonLayerRef.current) {
      map.removeLayer(geojsonLayerRef.current);
    }

    const geojsonLayer = L.geoJSON(geojsonData, {
      filter: (feature) => {
        if (activeTierFilter === 'ALL') return true;
        const cId = feature.properties.cluster_id;
        if (activeTierFilter === 'TIER_1') return cId === 0;
        if (activeTierFilter === 'TIER_2') return cId === 1;
        if (activeTierFilter === 'TIER_3') return cId >= 2;
        return true;
      },
      style: (feature) => {
        const p = feature.properties;
        const cId = p.cluster_id !== undefined ? p.cluster_id : 0;
        const isSelected = selectedParcel && (
          (selectedParcel.gid && p.gid && String(selectedParcel.gid) === String(p.gid)) ||
          (!selectedParcel.gid && String(selectedParcel.khasra_no) === String(p.khasra_no))
        );
        const baseColor = TIER_COLORS[cId] || '#1E88E5';

        return {
          fillColor: baseColor,
          fillOpacity: isSelected ? 0.85 : (showSatellite ? 0.45 : 0.6),
          weight: isSelected ? 3.5 : 1.2,
          color: isSelected ? '#00E5FF' : '#1e293b',
          dashArray: isSelected ? '4 2' : null,
        };
      },
      onEachFeature: (feature, layer) => {
        const p = feature.properties;
        const cId = p.cluster_id !== undefined ? p.cluster_id : 0;
        const tierName = p.priority_tier ? p.priority_tier.split(':')[0] : `Cluster ${cId}`;
        const isSelected = selectedParcel && (
          (selectedParcel.gid && p.gid && String(selectedParcel.gid) === String(p.gid)) ||
          (!selectedParcel.gid && String(selectedParcel.khasra_no) === String(p.khasra_no))
        );

        // Sanitize Khasra identifier for display
        const khasraRaw = String(p.khasra_no || p.khasra_id || '').trim();
        let khasraTitle = '';
        if (!khasraRaw || khasraRaw.toLowerCase() === 'p' || khasraRaw.toLowerCase() === 'nan') {
          khasraTitle = `Unassigned Land (GID: #${p.gid || 'N/A'})`;
        } else {
          khasraTitle = `Khasra No: ${khasraRaw}`;
        }

        // Hover Tooltip
        layer.bindTooltip(`
          <div class="enterprise-tooltip">
            <div style="font-weight:700; color:#38bdf8; margin-bottom:2px;">${khasraTitle}</div>
            <div>Recorded: <b>${p.recorded_area_ha !== undefined ? Number(p.recorded_area_ha).toFixed(3) : '-'} ha</b> | GIS: <b>${p.gis_area_ha !== undefined ? Number(p.gis_area_ha).toFixed(3) : '-'} ha</b></div>
            <div>Risk Index (CDI): <b>${p.composite_discrepancy_index !== undefined ? Number(p.composite_discrepancy_index).toFixed(3) : '-'}</b></div>
            <div style="color:${TIER_COLORS[cId] || '#fff'}; font-size:10px; margin-top:2px; font-weight:600;">
              ${tierName} ${isSelected ? '• [ACTIVE CYAN SELECTION]' : ''}
            </div>
          </div>
        `, {
          sticky: true,
          className: 'enterprise-tooltip',
          direction: 'top',
          offset: [0, -10]
        });

        // Click Handler
        layer.on('click', () => {
          onSelectParcel(p);
        });

        // Hover styling
        layer.on('mouseover', function () {
          const currentlySelected = selectedParcel && (
            (selectedParcel.gid && p.gid && String(selectedParcel.gid) === String(p.gid)) ||
            (!selectedParcel.gid && String(selectedParcel.khasra_no) === String(p.khasra_no))
          );
          if (!currentlySelected) {
            this.setStyle({
              weight: 2.5,
              color: '#38bdf8',
              fillOpacity: 0.75
            });
          }
        });

        layer.on('mouseout', function () {
          const currentlySelected = selectedParcel && (
            (selectedParcel.gid && p.gid && String(selectedParcel.gid) === String(p.gid)) ||
            (!selectedParcel.gid && String(selectedParcel.khasra_no) === String(p.khasra_no))
          );
          if (!currentlySelected) {
            geojsonLayer.resetStyle(this);
          }
        });
      }
    }).addTo(map);

    geojsonLayerRef.current = geojsonLayer;

    // Fit map bounds to village parcels on load
    try {
      const bounds = geojsonLayer.getBounds();
      if (bounds.isValid()) {
        map.fitBounds(bounds, { padding: [25, 25], maxZoom: 17 });
      }
    } catch (e) {
      console.warn("Could not fit bounds:", e);
    }
  }, [geojsonData, activeTierFilter, selectedParcel, showSatellite]);

  // 4. Render Drone TSP Survey Route Overlay
  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map) return;

    if (routeLayerRef.current) {
      map.removeLayer(routeLayerRef.current);
      routeLayerRef.current = null;
    }

    if (!showRoute || !routeData || !routeData.route_coords || routeData.route_coords.length < 2) {
      return;
    }

    const latLngs = routeData.route_coords.map(c => [c[1], c[0]]);
    const routeGroup = L.featureGroup();

    // Flight Path Line
    const polyline = L.polyline(latLngs, {
      color: '#B71C1C',
      weight: 3.5,
      opacity: 0.9,
      dashArray: '6, 6',
      lineJoin: 'round',
    }).addTo(routeGroup);

    // Waypoints
    latLngs.forEach((pt, idx) => {
      if (idx === 0) {
        // Origin marker (Green)
        L.circleMarker(pt, {
          radius: 8,
          fillColor: '#10B981',
          color: '#FFFFFF',
          weight: 2.5,
          fillOpacity: 1.0,
        }).bindTooltip(`<b>Survey Origin (Waypoint #1)</b>`, { direction: 'top' }).addTo(routeGroup);
      } else if (idx === latLngs.length - 1) {
        // Final Destination (Red)
        L.circleMarker(pt, {
          radius: 7,
          fillColor: '#EF4444',
          color: '#FFFFFF',
          weight: 2,
          fillOpacity: 1.0,
        }).bindTooltip(`<b>Final Waypoint #${idx + 1}</b>`, { direction: 'top' }).addTo(routeGroup);
      } else {
        // Intermediate node
        L.circleMarker(pt, {
          radius: 4,
          fillColor: '#DC2626',
          color: '#FFFFFF',
          weight: 1.5,
          fillOpacity: 0.9,
        }).addTo(routeGroup);
      }
    });

    routeGroup.addTo(map);
    routeLayerRef.current = routeGroup;
  }, [routeData, showRoute]);

  return (
    <div className="relative w-full h-full bg-slate-200">
      <div ref={mapContainerRef} className="w-full h-full" />
    </div>
  );
}
