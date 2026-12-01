import React from 'react';
import { Map, BarChart3, Globe, Download, Layers, ShieldCheck, RefreshCw } from 'lucide-react';

export default function Navbar({ 
  currentVillage, 
  onSwitchVillage, 
  activeTab, 
  setActiveTab, 
  villageInfo, 
  isLoading,
  onExport 
}) {
  return (
    <header className="bg-slate-900 border-b border-slate-800 text-white select-none">
      <div className="px-4 py-2.5 flex items-center justify-between gap-4">
        {/* Brand / Emblem */}
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded bg-blue-900 border border-blue-700/60 flex items-center justify-center text-blue-200">
            <Layers className="w-5 h-5 text-blue-300" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="font-semibold text-sm tracking-wide text-slate-100 uppercase">
                National Cadastral Resurvey Prioritisation
              </span>
              <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-blue-950 text-blue-300 border border-blue-800/80">
                SIH26010
              </span>
            </div>
            <p className="text-[11px] text-slate-400 font-normal">
              Survey of India • Directorate of Land Records (DILRMP)
            </p>
          </div>
        </div>

        {/* Navigation Tabs */}
        <nav className="flex items-center bg-slate-950 p-1 rounded-md border border-slate-800">
          <button
            onClick={() => setActiveTab('map')}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-medium transition-colors ${
              activeTab === 'map'
                ? 'bg-blue-600 text-white shadow-sm'
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900'
            }`}
          >
            <Map className="w-3.5 h-3.5" />
            <span>Interactive Map</span>
          </button>
          <button
            onClick={() => setActiveTab('analytics')}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-medium transition-colors ${
              activeTab === 'analytics'
                ? 'bg-blue-600 text-white shadow-sm'
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900'
            }`}
          >
            <BarChart3 className="w-3.5 h-3.5" />
            <span>Model Analytics</span>
          </button>
          <button
            onClick={() => setActiveTab('apis')}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-medium transition-colors ${
              activeTab === 'apis'
                ? 'bg-blue-600 text-white shadow-sm'
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900'
            }`}
          >
            <Globe className="w-3.5 h-3.5" />
            <span>External APIs</span>
            <span className="ml-1 text-[10px] px-1.5 py-0.2 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-500/40 font-mono">
              8
            </span>
          </button>
        </nav>

        {/* Dataset Selector & Controls */}
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 bg-slate-950 px-2.5 py-1 rounded border border-slate-800">
            <span className="text-[11px] font-medium text-slate-400 uppercase tracking-wider">Village:</span>
            <select
              value={currentVillage}
              onChange={(e) => onSwitchVillage(e.target.value)}
              disabled={isLoading}
              className="bg-transparent text-xs text-slate-200 font-medium focus:outline-none cursor-pointer pr-1"
            >
              <option value="kurmatarai" className="bg-slate-900 text-slate-200">
                Kurmatarai, Dhamtari (CG) — 435 Parcels
              </option>
              <option value="biretara" className="bg-slate-900 text-slate-200">
                Biretara, Durg (CG) — 865 Parcels
              </option>
              <option value="rawanguda" className="bg-slate-900 text-slate-200">
                Rawanguda, Dhamtari (CG) — 1,128 Parcels
              </option>
              <option value="telangana" className="bg-slate-900 text-slate-200">
                Telangana Study Village (TS) — 983 Parcels
              </option>
            </select>
            {isLoading && <RefreshCw className="w-3 h-3 text-blue-400 animate-spin" />}
          </div>

          <div className="flex items-center gap-1.5">
            <button
              onClick={() => onExport('csv')}
              title="Download Priority Roster (CSV)"
              className="flex items-center gap-1 px-2.5 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded text-xs border border-slate-700 transition-colors"
            >
              <Download className="w-3.5 h-3.5 text-slate-300" />
              <span>CSV</span>
            </button>
            <button
              onClick={() => onExport('geojson')}
              title="Download Survey Plan (GeoJSON)"
              className="flex items-center gap-1 px-2.5 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded text-xs border border-slate-700 transition-colors"
            >
              <Download className="w-3.5 h-3.5 text-slate-300" />
              <span>GeoJSON</span>
            </button>
          </div>
        </div>
      </div>
    </header>
  );
}
