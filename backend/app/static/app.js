/**
 * Cadastral Resurvey Prioritisation Web GIS (SIH26010)
 * Enterprise Government Operations Logic & Map Rendering
 */

let map = null;
let geojsonLayer = null;
let routeLayer = null;
let cadastreData = null;
let clusterProfiles = null;
let evaluationData = null;
let surveyRouteData = null;
let externalApisData = null;

let currentMode = 'cluster'; // 'cluster', 'cdi', 'ndvi'
let gainChart = null;
let radarChart = null;
let selectedParcelLayer = null;

const API_BASE = (window.location.protocol === 'file:') ? 'http://localhost:8000' : '';

document.addEventListener("DOMContentLoaded", () => {
  initMap();
  loadAllData();

  window.addEventListener('resize', () => {
    if (map) {
      setTimeout(() => map.invalidateSize(), 150);
    }
  });
});

/** Initialize Leaflet Map with robust viewport handling */
function initMap() {
  const mapContainer = document.getElementById('map');
  if (!mapContainer) return;

  // Center on Kurmatarai, Dhamtari study area coordinates by default (20.790° N, 81.580° E)
  map = L.map('map', {
    zoomControl: false,
    preferCanvas: true
  }).setView([20.790, 81.580], 15);

  L.control.zoom({ position: 'topleft' }).addTo(map);

  // 1. High-Resolution Esri World Imagery (Satellite Orthophoto) - Zero Watermark
  const satelliteLayer = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {
    attribution: 'Tiles &copy; Esri &mdash; DigitalGlobe, GeoEye, Earthstar Geographics | SIH26010',
    maxZoom: 19
  });

  // 2. OpenStreetMap Standard (Crisp Cadastral Vector Map) - Zero Watermark
  const osmLayer = L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '&copy; OpenStreetMap contributors | Survey of India / SIH26010',
    maxZoom: 19
  });

  // 3. Esri World Topographic
  const topoLayer = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}', {
    attribution: 'Tiles &copy; Esri &mdash; USGS, Intermap, PC, NRCAN | SIH26010',
    maxZoom: 19
  });

  // Default to High-Res Satellite Imagery for rural agricultural fields
  satelliteLayer.addTo(map);

  // Basemap Switcher Control (Collapsed for ultra-clean layout)
  const baseMaps = {
    "Satellite Orthophoto": satelliteLayer,
    "Cadastral Map (OSM)": osmLayer,
    "Topographic Base": topoLayer
  };

  const layerControl = L.control.layers(baseMaps, null, { position: 'topright', collapsed: false });
  layerControl.addTo(map);

  map.on('baselayerchange', (e) => {
    const label = document.getElementById('active-tile-source');
    if (label) label.innerText = e.name;
  });

  // Guaranteed container sizing
  setTimeout(() => {
    map.invalidateSize();
  }, 200);
}

/** Fetch all backend data concurrently */
async function loadAllData() {
  try {
    const [cadastreRes, profilesRes, evalRes, routeRes, apisRes, datasetRes] = await Promise.all([
      fetch(API_BASE + '/api/cadastre'),
      fetch(API_BASE + '/api/cluster-profiles'),
      fetch(API_BASE + '/api/evaluation'),
      fetch(API_BASE + '/api/survey-route?cluster_id=0'),
      fetch(API_BASE + '/api/external-apis').catch(() => null),
      fetch(API_BASE + '/api/current-dataset').catch(() => null)
    ]);

    if (!cadastreRes.ok || !profilesRes.ok || !evalRes.ok || !routeRes.ok) {
      throw new Error(`API Gateway Status: ${cadastreRes.status} / ${profilesRes.status} / ${evalRes.status}`);
    }

    cadastreData = await cadastreRes.json();
    clusterProfiles = await profilesRes.json();
    evaluationData = await evalRes.json();
    surveyRouteData = await routeRes.json();
    if (apisRes && apisRes.ok) externalApisData = await apisRes.json();

    // Update Header
    document.getElementById('header-parcel-count').innerText = cadastreData.features.length;
    document.getElementById('header-efficiency-mult').innerText = 
      evaluationData.baseline_comparison.efficiency_multiplier + "x";

    if (datasetRes && datasetRes.ok) {
      const dsInfo = await datasetRes.json();
      const subtitleEl = document.getElementById('portal-subtitle');
      if (subtitleEl && dsInfo.dataset) {
        subtitleEl.innerText = `Digital India Land Records Modernization • ${dsInfo.dataset}`;
      }
    }

    renderMapLayers();
    renderLegend();
    renderBenchmarkMetrics();
    renderGainChart();
    renderRadarChart();
    renderClusterCards();
    renderLogistics();
    renderExternalApisList();

    // Force map to adapt to flex container size
    setTimeout(() => {
      if (map) map.invalidateSize();
    }, 250);

  } catch (err) {
    console.error("Error loading cadastre data:", err);
    showApiErrorNotification(err.message);
  }
}

function showApiErrorNotification(msg) {
  let errBox = document.getElementById('api-error-banner');
  if (!errBox) {
    errBox = document.createElement('div');
    errBox.id = 'api-error-banner';
    errBox.style.cssText = 'position:fixed;top:70px;left:50%;transform:translateX(-50%);background:#1E293B;color:#F8FAFC;border:1px solid #EF4444;padding:12px 20px;border-radius:8px;font-weight:600;z-index:9999;box-shadow:0 8px 20px rgba(0,0,0,0.5);display:flex;align-items:center;gap:10px;font-size:13px;';
    document.body.appendChild(errBox);
  }
  errBox.innerHTML = `
    <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="#EF4444" stroke-width="2">
      <circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>
    </svg>
    <span>API Connection Status: ${msg}. Backend running on port 8000.</span>
  `;
}

/** Color styler for parcels */
function getParcelStyle(feature) {
  const props = feature.properties;
  let fillColor = '#3B82F6';
  let fillOpacity = 0.65;

  if (currentMode === 'cluster') {
    fillColor = props.cluster_color || '#3B82F6';
    fillOpacity = 0.72;
  } else if (currentMode === 'cdi') {
    const val = props.composite_discrepancy_index || 0;
    fillColor = val > 0.5 ? '#EF4444' : val > 0.35 ? '#F97316' : val > 0.2 ? '#EAB308' : '#10B981';
    fillOpacity = 0.45 + (val * 0.45);
  } else if (currentMode === 'ndvi') {
    const ndvi = props.ndvi_kharif || props.s2_ndvi_kharif || 0;
    fillColor = ndvi > 0.6 ? '#15803D' : ndvi > 0.4 ? '#65A30D' : ndvi > 0.2 ? '#CA8A04' : '#78350F';
    fillOpacity = 0.75;
  }

  return {
    fillColor: fillColor,
    weight: 1.2,
    opacity: 0.9,
    color: '#070B14',
    fillOpacity: fillOpacity
  };
}

/** Render parcel polygon GeoJSON layer */
function renderMapLayers() {
  if (geojsonLayer) {
    map.removeLayer(geojsonLayer);
    geojsonLayer = null;
  }
  if (routeLayer) {
    map.removeLayer(routeLayer);
    routeLayer = null;
  }
  selectedParcelLayer = null;

  geojsonLayer = L.geoJSON(cadastreData, {
    style: getParcelStyle,
    onEachFeature: (feature, layer) => {
      const p = feature.properties;
      const kNo = p.khasra_no || p.sy_no || 'N/A';
      layer.bindTooltip(`<strong>Survey #${kNo}</strong><br>${p.cluster_name}<br>CDI: ${p.composite_discrepancy_index}`, {
        sticky: true,
        direction: 'top',
        className: 'custom-map-tooltip'
      });

      layer.on({
        mouseover: (e) => {
          const l = e.target;
          l.setStyle({ weight: 3, color: '#FFFFFF', fillOpacity: 0.9 });
          l.bringToFront();
          if (routeLayer) routeLayer.bringToFront();
        },
        mouseout: (e) => {
          if (selectedParcelLayer !== e.target) {
            geojsonLayer.resetStyle(e.target);
          }
        },
        click: (e) => {
          selectParcel(feature, e.target);
        }
      });
    }
  }).addTo(map);

  if (cadastreData && cadastreData.features && cadastreData.features.length > 0 && geojsonLayer.getBounds().isValid()) {
    map.flyToBounds(geojsonLayer.getBounds(), { padding: [35, 35], duration: 1.0 });
  }

  renderSurveyRoute();
}

/** Render Spatial Survey Route */
function renderSurveyRoute() {
  if (routeLayer) {
    map.removeLayer(routeLayer);
    routeLayer = null;
  }

  const toggle = document.getElementById('toggle-route');
  if (!toggle || !toggle.checked || !surveyRouteData || !surveyRouteData.route_coords || surveyRouteData.route_coords.length === 0) return;

  const latLngs = surveyRouteData.route_coords.map(c => [c[1], c[0]]);
  routeLayer = L.featureGroup().addTo(map);

  const polyline = L.polyline(latLngs, {
    color: '#F43F5E',
    weight: 3.5,
    dashArray: '8, 8',
    opacity: 0.95
  });
  routeLayer.addLayer(polyline);

  const firstStops = latLngs.slice(0, 10);
  firstStops.forEach((pt, idx) => {
    const marker = L.circleMarker(pt, {
      radius: 6,
      fillColor: '#F43F5E',
      color: '#FFFFFF',
      weight: 1.5,
      fillOpacity: 1.0
    }).bindTooltip(`Waypoint #${idx + 1} (Survey ${surveyRouteData.ordered_khasras[idx]})`, {
      direction: 'top'
    });
    routeLayer.addLayer(marker);
  });
}

function toggleSurveyRoute() {
  renderSurveyRoute();
}

/** Switch Color Visualization Mode */
function switchColorMode(mode) {
  currentMode = mode;
  document.querySelectorAll('.mode-btn').forEach(b => b.classList.remove('active'));
  document.getElementById(`btn-mode-${mode}`).classList.add('active');

  if (geojsonLayer) {
    geojsonLayer.eachLayer(layer => {
      layer.setStyle(getParcelStyle(layer.feature));
    });
  }
  renderLegend();
}

/** Render Legend */
function renderLegend() {
  const container = document.getElementById('legend-items');
  const heading = document.getElementById('legend-heading');
  container.innerHTML = '';

  if (currentMode === 'cluster') {
    heading.innerText = 'Group Classification';
    clusterProfiles.forEach(p => {
      const item = document.createElement('div');
      item.className = 'legend-item';
      item.innerHTML = `
        <div class="legend-swatch" style="background-color: ${p.color};"></div>
        <span class="legend-label" title="${p.cluster_name}"><strong>Grp ${p.cluster_id}:</strong> ${p.cluster_name}</span>
      `;
      container.appendChild(item);
    });
  } else if (currentMode === 'cdi') {
    heading.innerText = 'Discrepancy Scale';
    const scales = [
      { color: '#EF4444', label: 'Severe Discrepancy (> 0.50)' },
      { color: '#F97316', label: 'Moderate Discrepancy (0.35 - 0.50)' },
      { color: '#EAB308', label: 'Low Discrepancy (0.20 - 0.35)' },
      { color: '#10B981', label: 'Consistent / Verified (< 0.20)' }
    ];
    scales.forEach(s => {
      const item = document.createElement('div');
      item.className = 'legend-item';
      item.innerHTML = `
        <div class="legend-swatch" style="background-color: ${s.color};"></div>
        <span class="legend-label">${s.label}</span>
      `;
      container.appendChild(item);
    });
  } else if (currentMode === 'ndvi') {
    heading.innerText = 'Vegetation Index';
    const scales = [
      { color: '#15803D', label: 'High Vigor Crop (NDVI > 0.60)' },
      { color: '#65A30D', label: 'Moderate Cropland (0.40 - 0.60)' },
      { color: '#CA8A04', label: 'Sparse / Fallow (0.20 - 0.40)' },
      { color: '#78350F', label: 'Barren / Non-Agricultural (< 0.20)' }
    ];
    scales.forEach(s => {
      const item = document.createElement('div');
      item.className = 'legend-item';
      item.innerHTML = `
        <div class="legend-swatch" style="background-color: ${s.color};"></div>
        <span class="legend-label">${s.label}</span>
      `;
      container.appendChild(item);
    });
  }
}

function toggleLegendCollapse() {
  const body = document.getElementById('legend-items');
  const btn = document.getElementById('legend-toggle-btn');
  if (body.style.display === 'none') {
    body.style.display = 'flex';
    btn.innerHTML = '&minus;';
  } else {
    body.style.display = 'none';
    btn.innerHTML = '&#43;';
  }
}

/** Inspect Parcel */
function selectParcel(feature, layer) {
  if (selectedParcelLayer && selectedParcelLayer !== layer) {
    geojsonLayer.resetStyle(selectedParcelLayer);
  }
  selectedParcelLayer = layer;
  layer.setStyle({ weight: 3.5, color: '#38BDF8', fillOpacity: 0.95 });

  const p = feature.properties;
  const inspector = document.getElementById('parcel-inspector');
  inspector.style.display = 'flex';

  const kNo = p.khasra_no || p.sy_no || 'N/A';
  document.getElementById('insp-khasra-title').innerText = `Survey #${kNo}`;
  document.getElementById('insp-priority-badge').innerText = p.priority_tier ? p.priority_tier.split(':')[0] : 'Tier 1';
  document.getElementById('insp-priority-badge').style.backgroundColor = p.cluster_color || '#EF4444';
  document.getElementById('insp-cluster-name').innerText = p.cluster_name || 'Consistent Parcel';

  const recArea = p.recorded_area_ha !== undefined ? `${p.recorded_area_ha} ha` : (p.recorded_area_acres ? `${p.recorded_area_acres} ac` : 'N/A');
  const gisArea = p.gis_area_ha !== undefined ? `${p.gis_area_ha} ha` : (p.gis_area_acres ? `${p.gis_area_acres} ac` : 'N/A');
  document.getElementById('insp-rec-area').innerText = recArea;
  document.getElementById('insp-gis-area').innerText = gisArea;

  const delta = p.area_delta_ha !== undefined ? p.area_delta_ha : (p.area_delta_ratio || 0);
  const deltaPct = Math.round(((p.area_delta_ha || 0) / Math.max(p.gis_area_ha || 1, 0.01)) * 100);
  document.getElementById('insp-area-delta').innerText = `${delta >= 0 ? '+' : ''}${delta} ha (${deltaPct}%)`;
  document.getElementById('insp-landuse').innerText = p.recorded_landuse || 'Agricultural';

  updateBar('bar-area', 'val-area', p.area_discrepancy_score || p.area_delta_ratio);
  updateBar('bar-lu', 'val-lu', p.landuse_mismatch_score);
  updateBar('bar-bound', 'val-bound', p.boundary_irregularity_score);
  updateBar('bar-tenure', 'val-tenure', p.tenure_dormancy_score);

  let action = "Standard periodic boundary audit.";
  if (clusterProfiles) {
    const prof = clusterProfiles.find(c => c.cluster_id === p.cluster_id);
    if (prof) action = prof.recommended_action;
  }
  document.getElementById('insp-action-text').innerText = action;
}

function updateBar(barId, valId, val) {
  const v = Math.min(1.0, Math.max(0.0, val || 0));
  const elBar = document.getElementById(barId);
  const elVal = document.getElementById(valId);
  if (elBar) elBar.style.width = `${Math.round(v * 100)}%`;
  if (elVal) elVal.innerText = v.toFixed(2);
}

function closeInspector() {
  document.getElementById('parcel-inspector').style.display = 'none';
  if (selectedParcelLayer) {
    geojsonLayer.resetStyle(selectedParcelLayer);
    selectedParcelLayer = null;
  }
}

/** Search Khasra */
function searchKhasra() {
  const query = document.getElementById('khasra-search').value.trim();
  if (!query || !geojsonLayer) return;

  let found = null;
  geojsonLayer.eachLayer(layer => {
    const p = layer.feature.properties;
    const kNo = String(p.khasra_no || p.sy_no || '');
    if (kNo.toLowerCase() === query.toLowerCase()) {
      found = layer;
    }
  });

  if (found) {
    map.fitBounds(found.getBounds(), { maxZoom: 18, padding: [40, 40] });
    selectParcel(found.feature, found);
  } else {
    alert(`Survey/Khasra #${query} not located in the active village dataset.`);
  }
}

function handleKhasraSearch(e) {
  if (e.key === 'Enter') searchKhasra();
}

/** Render Benchmark Numbers */
function renderBenchmarkMetrics() {
  const ev = evaluationData;
  document.getElementById('metric-silhouette').innerText = ev.silhouette_score.toFixed(3);
  document.getElementById('metric-anova-f').innerText = `F = ${ev.discrepancy_separation.anova_f_statistic}`;
  document.getElementById('metric-stability').innerText = `${ev.cluster_stability.mean_ari} ARI`;
  
  const aupcGain = ev.baseline_comparison.aupc_improvement;
  const aupcBase = ev.baseline_comparison.aupc_baseline;
  const gainPct = Math.round((aupcGain / Math.max(aupcBase, 0.01)) * 100);
  document.getElementById('metric-aupc-gain').innerText = `+${aupcGain.toFixed(2)} (${gainPct}% Gain)`;

  const m = ev.baseline_comparison.milestones;
  document.getElementById('insight-at-20').innerText = 
    `At 20% Survey Effort: Resolved ${m.discrepancies_resolved_at_20pct_effort.proposed_pct}% anomalies (vs ${m.discrepancies_resolved_at_20pct_effort.baseline_pct}% in sequential baseline — ${m.discrepancies_resolved_at_20pct_effort.advantage_ratio}x faster).`;
  
  document.getElementById('insight-at-80').innerText = 
    `80% Discrepancies Resolved: Requires only ${m.effort_required_for_80pct_discrepancies.proposed_effort_pct}% effort (vs ${m.effort_required_for_80pct_discrepancies.baseline_effort_pct}% baseline — saving ${m.effort_required_for_80pct_discrepancies.effort_reduction_pct}% surveyor field days).`;

  const varRatio = ev.discrepancy_separation.between_to_within_variance_ratio;
  const betweenPct = Math.round((varRatio / (varRatio + 1)) * 100);
  document.getElementById('var-bar-between').style.width = `${betweenPct}%`;
  document.getElementById('var-bar-between').innerText = `${betweenPct}% Between`;
  document.getElementById('var-bar-within').style.width = `${100 - betweenPct}%`;
  document.getElementById('var-bar-within').innerText = `${100 - betweenPct}%`;

  const chipsContainer = document.getElementById('dim-f-chips');
  chipsContainer.innerHTML = '';
  const dimStats = ev.discrepancy_separation.dimension_f_stats;
  for (const [key, val] of Object.entries(dimStats)) {
    const chip = document.createElement('div');
    chip.className = 'f-chip';
    const cleanName = key.replace('_score', '').replace('_', ' ').toUpperCase();
    chip.innerHTML = `${cleanName}: <strong>F=${val.f_statistic}</strong>`;
    chipsContainer.appendChild(chip);
  }
}

/** Render Gain Comparison Chart */
function renderGainChart() {
  const curve = evaluationData.baseline_comparison.gain_curve;
  const labels = curve.map(c => `${Math.round(c.survey_effort_pct)}%`);
  const baselineData = curve.map(c => c.baseline_gain_pct);
  const proposedData = curve.map(c => c.proposed_gain_pct);

  const ctx = document.getElementById('gainChart').getContext('2d');
  if (gainChart) gainChart.destroy();

  gainChart = new Chart(ctx, {
    type: 'line',
    data: {
      labels: labels,
      datasets: [
        {
          label: 'Proposed Prioritised Grouping',
          data: proposedData,
          borderColor: '#3B82F6',
          backgroundColor: 'rgba(59, 130, 246, 0.15)',
          fill: true,
          tension: 0.35,
          borderWidth: 2.5,
          pointRadius: 0
        },
        {
          label: 'Baseline: Village Sequential Order',
          data: baselineData,
          borderColor: '#64748B',
          borderDash: [5, 5],
          tension: 0.1,
          borderWidth: 1.8,
          pointRadius: 0
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      plugins: {
        legend: {
          labels: { color: '#CBD5E1', font: { size: 10.5 } }
        }
      },
      scales: {
        x: {
          title: { display: true, text: 'Survey Effort (% Parcels Visited)', color: '#64748B', font: { size: 10 } },
          grid: { color: 'rgba(255, 255, 255, 0.05)' },
          ticks: { color: '#94A3B8', maxTicksLimit: 6 }
        },
        y: {
          title: { display: true, text: 'Discrepancies Resolved (%)', color: '#64748B', font: { size: 10 } },
          grid: { color: 'rgba(255, 255, 255, 0.05)' },
          ticks: { color: '#94A3B8', callback: v => `${v}%` },
          min: 0,
          max: 100
        }
      }
    }
  });
}

/** Render Radar Signatures */
function renderRadarChart() {
  const ctx = document.getElementById('radarChart').getContext('2d');
  if (radarChart) radarChart.destroy();

  const axes = ["Area Delta", "Land Use Mismatch", "Boundary Irregularity", "Tenure Dormancy", "Composite Risk"];

  const datasets = clusterProfiles.map(p => {
    return {
      label: p.cluster_name,
      data: p.radar_coordinates.map(rc => rc.value),
      borderColor: p.color,
      backgroundColor: p.color + '20',
      borderWidth: 2,
      pointRadius: 2.5
    };
  });

  radarChart = new Chart(ctx, {
    type: 'radar',
    data: {
      labels: axes,
      datasets: datasets
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'bottom',
          labels: { color: '#CBD5E1', font: { size: 9.5 }, boxWidth: 10 }
        }
      },
      scales: {
        r: {
          min: 0,
          max: 1.0,
          ticks: { display: false, stepSize: 0.25 },
          grid: { color: 'rgba(255, 255, 255, 0.08)' },
          angleLines: { color: 'rgba(255, 255, 255, 0.08)' },
          pointLabels: { color: '#94A3B8', font: { size: 9.5 } }
        }
      }
    }
  });
}

/** Populate Cluster Cards */
function renderClusterCards() {
  const container = document.getElementById('cluster-cards-list');
  container.innerHTML = '';

  clusterProfiles.forEach(p => {
    const card = document.createElement('div');
    card.className = 'cluster-card';
    card.style.borderLeftColor = p.color;

    card.innerHTML = `
      <div class="c-card-header">
        <h5>${p.cluster_name}</h5>
        <span class="c-tier-badge" style="background-color: ${p.color}; color: #FFF;">${p.priority_tier.split(':')[0]}</span>
      </div>
      <div class="c-stats-row">
        <span>Parcels: <strong>${p.parcel_count}</strong> (${p.percentage_of_total}%)</span>
        <span>Area: <strong>${p.total_area_ha} ha</strong></span>
        <span>Mean Risk: <strong>${p.mean_composite_discrepancy}</strong></span>
      </div>
      <div class="c-action-rec">
        <strong>Directive:</strong> ${p.recommended_action}
      </div>
    `;
    container.appendChild(card);
  });
}

/** Populate Logistics */
function renderLogistics() {
  if (!surveyRouteData) return;
  document.getElementById('route-parcels-count').innerText = `${surveyRouteData.parcel_count} Parcels`;
  document.getElementById('route-distance-km').innerText = `${surveyRouteData.total_distance_km} km`;

  const stopsList = document.getElementById('route-stops-list');
  stopsList.innerHTML = '';
  const first16 = surveyRouteData.ordered_khasras.slice(0, 16);
  first16.forEach((khasra, idx) => {
    const li = document.createElement('li');
    li.className = 'route-stop-item';
    li.innerText = `#${idx + 1}: Survey ${khasra}`;
    stopsList.appendChild(li);
  });
}

/** Render External APIs List */
function renderExternalApisList() {
  const container = document.getElementById('apis-status-list');
  if (!container || !externalApisData) return;
  container.innerHTML = '';

  for (const [key, info] of Object.entries(externalApisData)) {
    const card = document.createElement('div');
    card.className = 'api-status-card';
    card.innerHTML = `
      <div class="api-info">
        <span class="api-name">${info.name}</span>
        <span class="api-auth">${info.auth_type}</span>
      </div>
      <span class="api-badge">${info.status}</span>
    `;
    container.appendChild(card);
  }
}

/** Tab Switching */
function switchTab(tabId) {
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.querySelectorAll('.tab-pane').forEach(c => c.classList.remove('active'));

  const btnMap = {
    'tab-benchmark': 'tab-btn-benchmark',
    'tab-profiles': 'tab-btn-profiles',
    'tab-logistics': 'tab-btn-logistics',
    'tab-apis': 'tab-btn-apis'
  };

  if (btnMap[tabId]) {
    document.getElementById(btnMap[tabId]).classList.add('active');
  }
  document.getElementById(tabId).classList.add('active');
}

/** Switch Active Dataset with visual loader & animated map flight */
async function handleDatasetSwitch(datasetVal) {
  const selectEl = document.getElementById('dataset-select');
  if (selectEl) selectEl.disabled = true;

  closeInspector();
  showMapLoader("Loading authentic cadastral survey & recomputing clusters...");

  try {
    const res = await fetch(`${API_BASE}/api/switch-dataset?dataset=${datasetVal}`, { method: 'POST' });
    if (res.ok) {
      await loadAllData();
    }
  } catch (e) {
    console.error("Dataset switch error:", e);
    showApiErrorNotification("Failed to switch dataset: " + e.message);
  } finally {
    hideMapLoader();
    if (selectEl) selectEl.disabled = false;
  }
}

function showMapLoader(msg) {
  let loader = document.getElementById('map-loading-overlay');
  if (!loader) {
    loader = document.createElement('div');
    loader.id = 'map-loading-overlay';
    loader.className = 'map-loading-overlay';
    const mapViewport = document.querySelector('.map-viewport');
    if (mapViewport) mapViewport.appendChild(loader);
  }
  loader.innerHTML = `
    <div class="map-spinner"></div>
    <span>${msg}</span>
  `;
  loader.style.display = 'flex';
}

function hideMapLoader() {
  const loader = document.getElementById('map-loading-overlay');
  if (loader) loader.style.display = 'none';
}

/** Export Handlers */
function downloadGeoJsonPlan() {
  window.open(`${API_BASE}/api/export/geojson`, '_blank');
}

function downloadCsvRoster() {
  window.open(`${API_BASE}/api/export/csv`, '_blank');
}
