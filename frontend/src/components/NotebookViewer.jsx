import React, { useState } from 'react';
import { BookOpen, ExternalLink, FileCode, CheckCircle2 } from 'lucide-react';

export default function NotebookViewer() {
  const NOTEBOOKS = [
    {
      id: 'full_workflow',
      title: 'Complete 5-Phase End-to-End Workflow',
      file: 'Unsupervised_ML_Project_Complete_Workflow.html',
      badge: 'Master Workflow',
      desc: 'Complete unified pipeline consolidating all 5 phases: real data ingestion, discrepancy engineering, K-Means++ clustering, 2-Opt TSP, and statistical validation.'
    },
    {
      id: 'phase_1',
      title: 'Phase 1: Data Cleaning & Exploratory Data Analysis (EDA)',
      file: 'phase_1_data_cleaning_and_eda.html',
      badge: 'Phase 1',
      desc: 'Ingests authentic cadastral datasets, fixes invalid polygon geometries using shapely.make_valid(), audits nulls, and explores area distributions.'
    },
    {
      id: 'phase_2',
      title: 'Phase 2: Data Preprocessing & Coordinate Transformation',
      file: 'phase_2_data_preprocessing.html',
      badge: 'Phase 2',
      desc: 'Converts coordinates into planar metric systems (UTM Zone 44N) to accurately compute perimeters in meters and sets seasonal NDVI agronomic reference profiles.'
    },
    {
      id: 'phase_3',
      title: 'Phase 3: Multi-Factor Feature Engineering & Selection',
      file: 'phase_3_feature_engineering_and_selection.html',
      badge: 'Phase 3',
      desc: 'Formulates the 7-dimensional discrepancy signature vector (Area Delta, Land Use Conflict, Boundary Irregularity, Tenure Dormancy, NDVI) and Composite Discrepancy Index (CDI).'
    },
    {
      id: 'phase_4',
      title: 'Phase 4: Algorithm Selection & Model Building',
      file: 'phase_4_algorithm_selection_and_model_building.html',
      badge: 'Phase 4',
      desc: 'Dynamic K-Means++ sweep across k in [3, 6], ranking clusters into operational survey tiers (Tier 1, 2, 3), 2D PCA projection, and 2-Opt TSP route optimization.'
    },
    {
      id: 'phase_5',
      title: 'Phase 5: Model Evaluation & Cluster Validation',
      file: 'phase_5_model_evaluation_and_cluster_validation.html',
      badge: 'Phase 5',
      desc: 'Quantitative validation via Silhouette score (> 0.40), ANOVA F-test, 100-run Bootstrap ARI stability, and AUPC prioritization gain curves over sequential baseline.'
    }
  ];

  const [selectedNotebook, setSelectedNotebook] = useState(NOTEBOOKS[0]);

  const reportUrl = `/notebook-reports/${selectedNotebook.file}`;

  return (
    <div className="w-full h-full flex flex-col bg-slate-100 overflow-hidden select-none">
      {/* Top Selector Bar */}
      <div className="bg-white border-b border-slate-200 px-6 py-3 flex items-center justify-between shrink-0 shadow-sm">
        <div className="flex items-center gap-3">
          <BookOpen className="w-5 h-5 text-blue-700" />
          <div>
            <h2 className="text-sm font-bold text-slate-900 tracking-tight">
              Machine Learning Methodology & Phase Reports
            </h2>
            <p className="text-[11px] text-slate-500">
              Interactive HTML reports exported directly from pre-executed Jupyter Notebooks (.ipynb)
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          {/* Phase Selector Dropdown */}
          <select
            value={selectedNotebook.id}
            onChange={(e) => {
              const found = NOTEBOOKS.find(n => n.id === e.target.value);
              if (found) setSelectedNotebook(found);
            }}
            className="bg-slate-50 border border-slate-300 rounded px-3 py-1.5 text-xs text-slate-800 font-medium focus:outline-none cursor-pointer"
          >
            {NOTEBOOKS.map(n => (
              <option key={n.id} value={n.id}>
                {n.badge}: {n.title}
              </option>
            ))}
          </select>

          <a
            href={reportUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-1.5 px-3 py-1.5 bg-blue-600 hover:bg-blue-700 text-white rounded text-xs font-medium shadow-sm transition-colors"
          >
            <ExternalLink className="w-3.5 h-3.5" />
            <span>Open in Full Tab</span>
          </a>
        </div>
      </div>

      {/* Description Strip */}
      <div className="bg-slate-50 border-b border-slate-200 px-6 py-2 flex items-center justify-between text-xs text-slate-600 shrink-0">
        <div className="flex items-center gap-2">
          <span className="font-bold text-slate-900">{selectedNotebook.title}:</span>
          <span>{selectedNotebook.desc}</span>
        </div>
        <span className="font-mono text-[11px] text-slate-500 bg-white px-2 py-0.5 rounded border border-slate-200">
          {selectedNotebook.file}
        </span>
      </div>

      {/* Iframe Viewer */}
      <div className="flex-1 w-full bg-white relative">
        <iframe
          src={reportUrl}
          title={selectedNotebook.title}
          className="w-full h-full border-none"
        />
      </div>
    </div>
  );
}
