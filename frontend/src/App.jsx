import React, { useState, useEffect } from 'react';
import Navbar from './components/Navbar';
import CadastralMap from './components/CadastralMap';
import Sidebar from './components/Sidebar';
import ParcelInspector from './components/ParcelInspector';
import AnalyticsView from './components/AnalyticsView';
import ExternalApisView from './components/ExternalApisView';

export default function App() {
  const [currentVillage, setCurrentVillage] = useState('kurmatarai');
  const [activeTab, setActiveTab] = useState('map');
  const [geojsonData, setGeojsonData] = useState(null);
  const [profilesData, setProfilesData] = useState([]);
  const [evaluationData, setEvaluationData] = useState(null);
  const [routeData, setRouteData] = useState(null);
  const [selectedParcel, setSelectedParcel] = useState(null);
  const [activeTierFilter, setActiveTierFilter] = useState('ALL');
  const [showSatellite, setShowSatellite] = useState(true);
  const [showRoute, setShowRoute] = useState(true);
  const [isLoading, setIsLoading] = useState(true);

  // Fetch all backend data
  const loadData = async (villageKey = currentVillage) => {
    setIsLoading(true);
    try {
      const [cadastreRes, profilesRes, evalRes, routeRes] = await Promise.all([
        fetch('/api/cadastre'),
        fetch('/api/cluster-profiles'),
        fetch('/api/evaluation'),
        fetch('/api/survey-route?cluster_id=0')
      ]);

      if (cadastreRes.ok) {
        const cadData = await cadastreRes.json();
        setGeojsonData(cadData);
        // Select first Tier 1 parcel by default if available
        if (cadData.features && cadData.features.length > 0) {
          const firstTier1 = cadData.features.find(f => f.properties.cluster_id === 0);
          setSelectedParcel(firstTier1 ? firstTier1.properties : cadData.features[0].properties);
        }
      }

      if (profilesRes.ok) {
        const profData = await profilesRes.json();
        setProfilesData(profData);
      }

      if (evalRes.ok) {
        const evData = await evalRes.json();
        setEvaluationData(evData);
      }

      if (routeRes.ok) {
        const rData = await routeRes.json();
        setRouteData(rData);
      }
    } catch (err) {
      console.error("Error loading cadastre backend data:", err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  // Switch village dataset handler
  const handleSwitchVillage = async (villageKey) => {
    setCurrentVillage(villageKey);
    setIsLoading(true);
    try {
      const res = await fetch(`/api/switch-dataset?dataset=${villageKey}`, {
        method: 'POST'
      });
      if (res.ok) {
        await loadData(villageKey);
      }
    } catch (e) {
      console.error("Failed to switch dataset:", e);
      setIsLoading(false);
    }
  };

  // Export handler
  const handleExport = (type) => {
    const url = type === 'csv' ? '/api/export/csv' : '/api/export/geojson';
    window.open(url, '_blank');
  };

  // Search Khasra handler
  const handleSearchKhasra = (khasraQuery) => {
    if (!geojsonData?.features) return;
    const cleanQ = khasraQuery.trim().toLowerCase();
    const match = geojsonData.features.find(f => {
      const k = String(f.properties.khasra_no || f.properties.khasra_id || '').toLowerCase();
      return k === cleanQ || k.includes(cleanQ);
    });

    if (match) {
      setSelectedParcel(match.properties);
      setActiveTab('map');
    } else {
      alert(`No parcel found matching Khasra / Survey No: "${khasraQuery}"`);
    }
  };

  return (
    <div className="w-screen h-screen flex flex-col bg-slate-100 overflow-hidden font-sans">
      {/* Top Government Navbar */}
      <Navbar
        currentVillage={currentVillage}
        onSwitchVillage={handleSwitchVillage}
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        isLoading={isLoading}
        onExport={handleExport}
      />

      {/* Main Content Area */}
      <main className="flex-1 w-full h-[calc(100vh-50px)] relative overflow-hidden flex">
        {activeTab === 'map' && (
          <>
            {/* Left Control Sidebar */}
            <Sidebar
              activeTierFilter={activeTierFilter}
              setActiveTierFilter={setActiveTierFilter}
              geojsonData={geojsonData}
              routeData={routeData}
              onSearchKhasra={handleSearchKhasra}
              showSatellite={showSatellite}
              setShowSatellite={setShowSatellite}
              showRoute={showRoute}
              setShowRoute={setShowRoute}
              profiles={profilesData}
            />

            {/* Center Cadastral GIS Map */}
            <div className="flex-1 h-full relative">
              <CadastralMap
                geojsonData={geojsonData}
                routeData={routeData}
                selectedParcel={selectedParcel}
                onSelectParcel={setSelectedParcel}
                activeTierFilter={activeTierFilter}
                showSatellite={showSatellite}
                showRoute={showRoute}
              />
            </div>

            {/* Right Parcel Inspector Card */}
            <ParcelInspector
              parcel={selectedParcel}
              onClose={() => setSelectedParcel(null)}
            />
          </>
        )}

        {activeTab === 'analytics' && (
          <AnalyticsView
            evaluationData={evaluationData}
            profilesData={profilesData}
          />
        )}

        {activeTab === 'apis' && (
          <ExternalApisView />
        )}
      </main>
    </div>
  );
}
