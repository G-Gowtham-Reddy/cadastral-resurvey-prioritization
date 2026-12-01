import React, { useState } from 'react';
import { Search, Filter, Navigation, Layers, CheckCircle2, AlertTriangle, ShieldAlert, Sliders } from 'lucide-react';

export default function Sidebar({
  activeTierFilter,
  setActiveTierFilter,
  geojsonData,
  routeData,
  onSearchKhasra,
  showSatellite,
  setShowSatellite,
  showRoute,
  setShowRoute,
  profiles
}) {
  const [searchTerm, setSearchTerm] = useState('');

  const handleSearch = (e) => {
    e.preventDefault();
    if (searchTerm.trim()) {
      onSearchKhasra(searchTerm.trim());
    }
  };

  // Calculate quick stats
  const totalParcels = geojsonData?.features?.length || 0;
  const tier1Count = geojsonData?.features?.filter(f => f.properties.cluster_id === 0).length || 0;
  const tier2Count = geojsonData?.features?.filter(f => f.properties.cluster_id === 1).length || 0;
  const tier3Count = geojsonData?.features?.filter(f => f.properties.cluster_id >= 2).length || 0;

  return (
    <aside className="w-80 h-full bg-white border-r border-slate-200 flex flex-col justify-between text-slate-800 shadow-sm z-10 select-none">
      <div className="p-4 space-y-4 overflow-y-auto">
        {/* Search Khasra Number */}
        <div>
          <label className="block text-[11px] font-semibold text-slate-500 uppercase tracking-wider mb-1.5">
            Search Land Parcel
          </label>
          <form onSubmit={handleSearch} className="flex gap-1.5">
            <div className="relative flex-1">
              <input
                type="text"
                placeholder="Enter Khasra / Survey No (e.g. 106, 287)..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full bg-slate-50 border border-slate-300 rounded px-2.5 py-1.5 pl-7 text-xs text-slate-800 focus:outline-none focus:ring-1 focus:ring-blue-600 focus:border-blue-600"
              />
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2 top-2" />
            </div>
            <button
              type="submit"
              className="px-3 py-1.5 bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold rounded shadow-sm transition-colors"
            >
              Find
            </button>
          </form>
        </div>

        {/* Operational Tier Filters */}
        <div>
          <div className="flex items-center justify-between mb-2">
            <label className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider">
              Operational Priority Tiers
            </label>
            <Filter className="w-3 h-3 text-slate-400" />
          </div>

          <div className="grid grid-cols-2 gap-1.5 text-xs">
            <button
              onClick={() => setActiveTierFilter('ALL')}
              className={`px-2.5 py-1.5 rounded border text-left transition-all ${
                activeTierFilter === 'ALL'
                  ? 'bg-slate-800 text-white border-slate-800 shadow-sm'
                  : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100'
              }`}
            >
              <div className="font-medium">All Parcels</div>
              <div className="text-[10px] opacity-75 font-mono">{totalParcels} total</div>
            </button>

            <button
              onClick={() => setActiveTierFilter('TIER_1')}
              className={`px-2.5 py-1.5 rounded border text-left transition-all ${
                activeTierFilter === 'TIER_1'
                  ? 'bg-red-600 text-white border-red-600 shadow-sm'
                  : 'bg-red-50 text-red-700 border-red-200 hover:bg-red-100'
              }`}
            >
              <div className="font-semibold flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-red-500"></span>
                Tier 1 Resurvey
              </div>
              <div className="text-[10px] opacity-80 font-mono">{tier1Count} urgent</div>
            </button>

            <button
              onClick={() => setActiveTierFilter('TIER_2')}
              className={`px-2.5 py-1.5 rounded border text-left transition-all ${
                activeTierFilter === 'TIER_2'
                  ? 'bg-amber-600 text-white border-amber-600 shadow-sm'
                  : 'bg-amber-50 text-amber-700 border-amber-200 hover:bg-amber-100'
              }`}
            >
              <div className="font-semibold flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-amber-500"></span>
                Tier 2 Verify
              </div>
              <div className="text-[10px] opacity-80 font-mono">{tier2Count} holdings</div>
            </button>

            <button
              onClick={() => setActiveTierFilter('TIER_3')}
              className={`px-2.5 py-1.5 rounded border text-left transition-all ${
                activeTierFilter === 'TIER_3'
                  ? 'bg-emerald-600 text-white border-emerald-600 shadow-sm'
                  : 'bg-emerald-50 text-emerald-700 border-emerald-200 hover:bg-emerald-100'
              }`}
            >
              <div className="font-semibold flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-emerald-500"></span>
                Tier 3 Routine
              </div>
              <div className="text-[10px] opacity-80 font-mono">{tier3Count} verified</div>
            </button>
          </div>
        </div>

        {/* Map Layer Controls */}
        <div className="border-t border-slate-200 pt-3">
          <label className="block text-[11px] font-semibold text-slate-500 uppercase tracking-wider mb-2">
            Map Overlays & Imagery
          </label>
          <div className="space-y-2 text-xs">
            <label className="flex items-center justify-between p-2 rounded bg-slate-50 border border-slate-200 cursor-pointer hover:bg-slate-100">
              <span className="font-medium text-slate-700">Esri World Satellite Imagery</span>
              <input
                type="checkbox"
                checked={showSatellite}
                onChange={(e) => setShowSatellite(e.target.checked)}
                className="w-4 h-4 text-blue-600 rounded focus:ring-blue-500"
              />
            </label>

            <label className="flex items-center justify-between p-2 rounded bg-slate-50 border border-slate-200 cursor-pointer hover:bg-slate-100">
              <div className="flex items-center gap-1.5">
                <Navigation className="w-3.5 h-3.5 text-red-600" />
                <span className="font-medium text-slate-700">2-Opt Drone Survey Path</span>
              </div>
              <input
                type="checkbox"
                checked={showRoute}
                onChange={(e) => setShowRoute(e.target.checked)}
                className="w-4 h-4 text-blue-600 rounded focus:ring-blue-500"
              />
            </label>
          </div>
        </div>

        {/* Map Symbology & Color Legend */}
        <div className="border-t border-slate-200 pt-3">
          <label className="block text-[11px] font-semibold text-slate-500 uppercase tracking-wider mb-2">
            Map Legend & Symbology
          </label>
          <div className="bg-slate-50 border border-slate-200 rounded p-2.5 space-y-2 text-xs">
            {/* Cyan Selection Highlight explanation */}
            <div className="flex items-start gap-2 p-1.5 rounded bg-cyan-50/80 border border-cyan-200">
              <div className="w-4 h-4 rounded border-2 border-cyan-400 bg-cyan-300/40 flex-shrink-0 mt-0.5"></div>
              <div>
                <span className="font-bold text-cyan-950 block text-[11px]">Selected Parcel (Cyan Outline)</span>
                <span className="text-[10px] text-cyan-800 leading-tight block">
                  Active polygon contour (<code className="font-mono text-[9px]">#00E5FF</code>). Click any parcel to inspect.
                </span>
              </div>
            </div>

            <div className="flex items-center gap-2 text-slate-700 text-[11px]">
              <span className="w-3.5 h-3.5 rounded bg-[#E53935] flex-shrink-0"></span>
              <span><b>Red</b>: Tier 1 Immediate Resurvey</span>
            </div>
            <div className="flex items-center gap-2 text-slate-700 text-[11px]">
              <span className="w-3.5 h-3.5 rounded bg-[#FB8C00] flex-shrink-0"></span>
              <span><b>Orange</b>: Tier 2 Targeted Verification</span>
            </div>
            <div className="flex items-center gap-2 text-slate-700 text-[11px]">
              <span className="w-3.5 h-3.5 rounded bg-[#43A047] flex-shrink-0"></span>
              <span><b>Green</b>: Tier 3 Routine Maintenance</span>
            </div>
          </div>
        </div>

        {/* Survey Logistics Quick Card */}
        {routeData && (
          <div className="bg-slate-50 border border-slate-200 rounded p-3 text-xs space-y-1.5">
            <div className="font-semibold text-slate-800 text-[11px] uppercase tracking-wider flex items-center justify-between">
              <span>Drone Itinerary Metrics</span>
              <span className="text-[10px] font-mono text-blue-700 bg-blue-100 px-1 rounded">TSP 2-Opt</span>
            </div>
            <div className="flex justify-between text-slate-600">
              <span>Targets in flight plan:</span>
              <span className="font-mono font-bold text-slate-900">{routeData.parcel_count} parcels</span>
            </div>
            <div className="flex justify-between text-slate-600">
              <span>Optimized transit path:</span>
              <span className="font-mono font-bold text-slate-900">{routeData.total_distance_km} km</span>
            </div>
          </div>
        )}
      </div>

      {/* Footer Info */}
      <div className="p-3 bg-slate-50 border-t border-slate-200 text-[10px] text-slate-500 text-center">
        National Land Records Modernisation Programme • DILRMP 2.0
      </div>
    </aside>
  );
}
