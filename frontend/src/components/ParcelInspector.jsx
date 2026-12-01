import React, { useEffect, useRef } from 'react';
import Chart from 'chart.js/auto';
import { X, AlertCircle, FileText, CheckCircle2, Navigation, Scale } from 'lucide-react';

export default function ParcelInspector({ parcel, onClose }) {
  const chartCanvasRef = useRef(null);
  const chartInstanceRef = useRef(null);

  useEffect(() => {
    if (!parcel || !chartCanvasRef.current) return;

    if (chartInstanceRef.current) {
      chartInstanceRef.current.destroy();
    }

    const ctx = chartCanvasRef.current.getContext('2d');
    
    // Extract Discrepancy Dimensions
    const areaScore = parcel.area_discrepancy_score || 0;
    const luScore = parcel.landuse_mismatch_score || 0;
    const boundScore = parcel.boundary_irregularity_score || 0;
    const tenureScore = parcel.tenure_dormancy_score || 0;
    const cdi = parcel.composite_discrepancy_index || 0;

    chartInstanceRef.current = new Chart(ctx, {
      type: 'radar',
      data: {
        labels: ['Area Delta', 'Land Use', 'Boundary', 'Tenure', 'Composite CDI'],
        datasets: [{
          label: `Khasra ${parcel.khasra_no || parcel.khasra_id}`,
          data: [areaScore, luScore, boundScore, tenureScore, cdi],
          backgroundColor: 'rgba(229, 57, 53, 0.2)',
          borderColor: '#E53935',
          borderWidth: 2,
          pointBackgroundColor: '#E53935',
          pointBorderColor: '#fff',
          pointHoverBackgroundColor: '#fff',
          pointHoverBorderColor: '#E53935',
          pointRadius: 3
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          r: {
            min: 0,
            max: 0.8,
            ticks: {
              stepSize: 0.2,
              font: { size: 9, family: 'JetBrains Mono' },
              backdropColor: 'transparent',
              color: '#64748b'
            },
            pointLabels: {
              font: { size: 10, weight: 'bold', family: 'Inter' },
              color: '#334155'
            },
            grid: {
              color: '#e2e8f0'
            },
            angleLines: {
              color: '#cbd5e1'
            }
          }
        },
        plugins: {
          legend: {
            display: false
          }
        }
      }
    });

    return () => {
      if (chartInstanceRef.current) {
        chartInstanceRef.current.destroy();
      }
    };
  }, [parcel]);

  if (!parcel) {
    return (
      <div className="w-84 h-full bg-white border-l border-slate-200 p-6 flex flex-col items-center justify-center text-center text-slate-400 select-none">
        <Scale className="w-10 h-10 text-slate-300 mb-3" />
        <div className="text-xs font-semibold text-slate-600 uppercase tracking-wider mb-1">
          Parcel Inspector
        </div>
        <p className="text-[11px] text-slate-400 max-w-[200px]">
          Click any parcel boundary on the map to audit land records and discrepancy metrics.
        </p>
      </div>
    );
  }

  const cId = parcel.cluster_id !== undefined ? parcel.cluster_id : 0;
  const isTier1 = cId === 0;

  // Sanitize Khasra display
  const khasraRaw = String(parcel.khasra_no || parcel.khasra_id || '').trim();
  const isUnassigned = !khasraRaw || khasraRaw.toLowerCase() === 'p' || khasraRaw.toLowerCase() === 'nan';
  const khasraDisplay = isUnassigned ? `Unassigned Communal (GID: #${parcel.gid || 'N/A'})` : `Khasra No: ${khasraRaw}`;

  return (
    <div className="w-80 sm:w-84 flex-shrink-0 h-full bg-white border-l border-slate-200 flex flex-col justify-between overflow-y-auto text-slate-800 shadow-sm z-10 select-none">
      <div className="p-3.5 space-y-3.5">
        {/* Header */}
        <div className="flex items-start justify-between border-b border-slate-200 pb-2">
          <div>
            <div className="text-[10px] font-mono text-slate-500 uppercase">Cadastral Holding</div>
            <div className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <span>{khasraDisplay}</span>
            </div>
            <div className="text-[11px] text-slate-500">
              {parcel.village_name || 'Kurmatarai'}, {parcel.district_name || 'Dhamtari'} • GID: {parcel.gid || 'N/A'}
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1 text-slate-400 hover:text-slate-600 rounded hover:bg-slate-100"
            title="Close Inspector"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Active Selection Map Indicator */}
        <div className="bg-cyan-50 border border-cyan-200 rounded p-2 text-xs flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="w-3 h-3 rounded border-2 border-cyan-500 bg-cyan-200/50 flex-shrink-0 animate-pulse"></span>
            <div>
              <span className="font-bold text-cyan-950 block text-[11px]">Selected on Map</span>
              <span className="text-[10px] text-cyan-800 block">Cyan contour (#00E5FF) highlights this holding</span>
            </div>
          </div>
          <span className="font-mono text-[10px] bg-cyan-100 text-cyan-900 px-1.5 py-0.5 rounded border border-cyan-300 font-bold">
            ACTIVE
          </span>
        </div>

        {/* Priority Tier Alert Card */}
        <div className={`p-2.5 rounded border text-xs ${
          isTier1 
            ? 'bg-red-50 border-red-200 text-red-900' 
            : cId === 1 
            ? 'bg-amber-50 border-amber-200 text-amber-900' 
            : 'bg-emerald-50 border-emerald-200 text-emerald-900'
        }`}>
          <div className="font-bold flex items-center justify-between mb-1">
            <span>{parcel.priority_tier || `Cluster ${cId}`}</span>
            <span className="font-mono text-[11px]">CDI: {parcel.composite_discrepancy_index !== undefined ? Number(parcel.composite_discrepancy_index).toFixed(3) : '-'}</span>
          </div>
          <div className="text-[11px] font-medium leading-relaxed opacity-90">
            {parcel.cluster_name || 'Agricultural Holding'}
          </div>
        </div>

        {/* Land Extent Comparison Table */}
        <div className="border border-slate-200 rounded overflow-hidden text-xs">
          <div className="bg-slate-50 px-2.5 py-1.5 font-semibold text-slate-700 border-b border-slate-200 uppercase text-[10px] tracking-wider">
            Land Area Reconciliation
          </div>
          <div className="divide-y divide-slate-100">
            <div className="flex justify-between items-center p-2">
              <span className="text-slate-600 font-medium">Recorded Extent (RoR):</span>
              <span className="font-mono font-bold text-slate-900 bg-slate-100 px-1.5 py-0.5 rounded">
                {parcel.recorded_area_ha !== undefined ? `${Number(parcel.recorded_area_ha).toFixed(3)} ha` : '-'}
              </span>
            </div>
            <div className="flex justify-between items-center p-2">
              <span className="text-slate-600 font-medium">Digitized GIS Extent:</span>
              <span className="font-mono font-bold text-slate-900 bg-slate-100 px-1.5 py-0.5 rounded">
                {parcel.gis_area_ha !== undefined ? `${Number(parcel.gis_area_ha).toFixed(3)} ha` : '-'}
              </span>
            </div>
            <div className="flex justify-between items-center p-2 bg-slate-50">
              <span className="text-slate-700 font-medium">Area Delta (Defect):</span>
              <span className={`font-mono font-bold px-1.5 py-0.5 rounded ${Math.abs(parcel.area_delta_ha || 0) > 0.05 ? 'text-red-700 bg-red-100' : 'text-slate-900 bg-slate-200'}`}>
                {parcel.area_delta_ha !== undefined ? `${Number(parcel.area_delta_ha).toFixed(3)} ha` : '-'}
              </span>
            </div>
          </div>
        </div>

        {/* 5D Radar Signature Canvas */}
        <div className="border border-slate-200 rounded p-2">
          <div className="text-[10px] font-semibold text-slate-500 uppercase tracking-wider mb-1 text-center">
            Multi-Factor Discrepancy Signature
          </div>
          <div className="h-40 w-full">
            <canvas ref={chartCanvasRef} />
          </div>
        </div>

        {/* Remote Sensing & Legal History */}
        <div className="border border-slate-200 rounded p-2.5 text-xs space-y-1.5">
          <div className="text-[10px] font-semibold text-slate-500 uppercase tracking-wider mb-1">
            Tenure & Remote Sensing Signals
          </div>
          <div className="flex justify-between text-slate-600">
            <span>Recorded Land Use:</span>
            <span className="font-medium text-slate-900">{parcel.recorded_landuse || 'Irrigated Ag'}</span>
          </div>
          <div className="flex justify-between text-slate-600">
            <span>Observed Seasonal NDVI:</span>
            <span className="font-mono text-slate-800">
              K:{parcel.ndvi_kharif !== undefined ? Number(parcel.ndvi_kharif).toFixed(2) : '-'} | R:{parcel.ndvi_rabi !== undefined ? Number(parcel.ndvi_rabi).toFixed(2) : '-'}
            </span>
          </div>
          <div className="flex justify-between text-slate-600">
            <span>Mutation Dormancy:</span>
            <span className="font-mono text-slate-900">{parcel.years_since_mutation || 0} years</span>
          </div>
          <div className="flex justify-between text-slate-600">
            <span>Litigation / Dispute Flag:</span>
            <span className={`font-semibold ${parcel.is_litigated || parcel.dispute_flag ? 'text-red-600' : 'text-emerald-600'}`}>
              {parcel.is_litigated || parcel.dispute_flag ? 'YES (Active Dispute)' : 'None (Clear Title)'}
            </span>
          </div>
        </div>
      </div>

      {/* Action Directive Footer */}
      <div className="p-3 bg-slate-50 border-t border-slate-200 text-xs">
        <div className="text-[10px] font-semibold text-slate-500 uppercase tracking-wider mb-1">
          Operational Directive
        </div>
        <p className="text-[11px] text-slate-700 leading-normal">
          {isTier1 
            ? 'Deploy Drone DGPS survey team for high-precision boundary demarcation and boundary reconciliation.'
            : cId === 1
            ? 'Conduct revenue camp verification for mutation disputes and crop classification audit.'
            : 'Proceed with routine administrative cadastral desk settlement.'}
        </p>
      </div>
    </div>
  );
}
