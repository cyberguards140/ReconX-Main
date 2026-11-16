import React, { useState, useEffect } from 'react';
import { 
  GitFork, 
  Play, 
  ShieldAlert, 
  ChevronRight, 
  ArrowRight, 
  Activity, 
  Sparkles,
  RefreshCw,
  Layers,
  ChevronDown
} from 'lucide-react';
import { apiFetch } from '../api/client';

export default function AttackPathsView({ activeProject }) {
  const [paths, setPaths] = useState([]);
  const [loading, setLoading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [expandedPathId, setExpandedPathId] = useState(null);

  const fetchPaths = async () => {
    if (!activeProject?.id) return;
    setLoading(true);
    try {
      const data = await apiFetch(`/api/v1/projects/${activeProject.id}/attack-paths`);
      setPaths(data || []);
      if (data && data.length > 0 && !expandedPathId) {
        setExpandedPathId(data[0].id);
      }
    } catch (err) {
      console.error('Failed to load attack paths:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleAnalyze = async () => {
    if (!activeProject?.id) return;
    setAnalyzing(true);
    try {
      await apiFetch(`/api/v1/projects/${activeProject.id}/attack-paths/analyze`, {
        method: 'POST',
        body: JSON.stringify({ max_depth: 5 }),
      });
      await fetchPaths();
    } catch (err) {
      alert('Attack path analysis failed: ' + err.message);
    } finally {
      setAnalyzing(false);
    }
  };

  useEffect(() => {
    fetchPaths();
  }, [activeProject?.id]);

  const criticalCount = paths.filter(p => p.severity === 'CRITICAL').length;
  const highCount = paths.filter(p => p.severity === 'HIGH').length;
  const maxRiskScore = paths.length > 0 ? Math.max(...paths.map(p => p.risk_score)) : 0;

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center bg-slate-900/40 p-4 rounded-xl border border-slate-800">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2 text-slate-100">
            <GitFork className="w-6 h-6 text-rose-500" />
            Attack Paths & Vulnerability Chaining
          </h1>
          <p className="text-sm text-slate-400">
            Automated correlation and synthesis of multi-step security attack paths
          </p>
        </div>
        <button
          onClick={handleAnalyze}
          disabled={analyzing}
          className="flex items-center gap-2 px-4 py-2 bg-rose-600 hover:bg-rose-500 text-white rounded-lg text-sm font-medium transition shadow-lg shadow-rose-900/20"
        >
          {analyzing ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
          {analyzing ? 'Analyzing Paths...' : 'Analyze Attack Paths'}
        </button>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-slate-900/40 border border-slate-800 p-4 rounded-xl">
          <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Attack Paths</span>
          <div className="text-2xl font-bold text-slate-100 mt-1">{paths.length}</div>
          <div className="text-xs text-slate-500 mt-1">Discovered security paths</div>
        </div>
        <div className="bg-slate-900/40 border border-slate-800 p-4 rounded-xl">
          <span className="text-xs font-semibold text-rose-500 uppercase tracking-wider">Critical Paths</span>
          <div className="text-2xl font-bold text-rose-400 mt-1">{criticalCount}</div>
          <div className="text-xs text-slate-500 mt-1">High-impact chains</div>
        </div>
        <div className="bg-slate-900/40 border border-slate-800 p-4 rounded-xl">
          <span className="text-xs font-semibold text-orange-400 uppercase tracking-wider">High Severity</span>
          <div className="text-2xl font-bold text-orange-400 mt-1">{highCount}</div>
          <div className="text-xs text-slate-500 mt-1">Elevated risk</div>
        </div>
        <div className="bg-slate-900/40 border border-slate-800 p-4 rounded-xl">
          <span className="text-xs font-semibold text-cyan-400 uppercase tracking-wider">Max Risk Score</span>
          <div className="text-2xl font-bold text-cyan-400 mt-1">{maxRiskScore.toFixed(1)} / 100</div>
          <div className="text-xs text-slate-500 mt-1">Contextually prioritized</div>
        </div>
      </div>

      {/* Paths List */}
      <div className="space-y-4">
        {paths.map(path => {
          const isExpanded = expandedPathId === path.id;
          return (
            <div
              key={path.id}
              className="bg-slate-900/40 border border-slate-800 rounded-xl overflow-hidden transition"
            >
              {/* Path Card Header */}
              <div
                onClick={() => setExpandedPathId(isExpanded ? null : path.id)}
                className="p-5 flex items-center justify-between cursor-pointer hover:bg-slate-800/20 transition"
              >
                <div className="flex items-center gap-4">
                  <span className="px-2.5 py-1 bg-slate-800 text-slate-300 rounded font-mono text-xs font-bold">
                    #{path.priority_rank}
                  </span>
                  <div>
                    <h3 className="text-base font-semibold text-slate-100 flex items-center gap-2">
                      {path.title}
                    </h3>
                    <p className="text-xs text-slate-400 mt-0.5">
                      Entry: <span className="font-mono text-cyan-400">{path.entry_point}</span>
                    </p>
                  </div>
                </div>

                <div className="flex items-center gap-4">
                  <div className="text-right">
                    <span className="text-xs text-slate-400">Risk Score</span>
                    <div className="text-sm font-bold text-rose-400">{path.risk_score.toFixed(1)}</div>
                  </div>
                  <span className={`px-2.5 py-1 rounded text-xs font-semibold ${
                    path.severity === 'CRITICAL' ? 'bg-rose-950 text-rose-400 border border-rose-800/40' :
                    path.severity === 'HIGH' ? 'bg-orange-950 text-orange-400 border border-orange-800/40' :
                    'bg-amber-950 text-amber-400 border border-amber-800/40'
                  }`}>
                    {path.severity}
                  </span>
                  <span className="px-2 py-0.5 bg-slate-800 text-slate-400 rounded text-xs">
                    {path.confidence} CONF
                  </span>
                  {isExpanded ? <ChevronDown className="w-5 h-5 text-slate-400" /> : <ChevronRight className="w-5 h-5 text-slate-400" />}
                </div>
              </div>

              {/* Step Flow Preview */}
              <div className="px-5 pb-4 flex items-center gap-2 overflow-x-auto text-xs">
                {path.nodes?.map((node, idx) => (
                  <React.Fragment key={node.id || idx}>
                    <div className="flex items-center gap-1.5 px-3 py-1.5 bg-slate-800/60 rounded-lg border border-slate-700/60 text-slate-300 font-medium shrink-0">
                      <span className="text-[10px] uppercase font-bold text-slate-500">{node.node_type}</span>
                      <span>{node.label}</span>
                    </div>
                    {idx < (path.nodes.length - 1) && (
                      <ArrowRight className="w-3.5 h-3.5 text-rose-500 shrink-0" />
                    )}
                  </React.Fragment>
                ))}
              </div>

              {/* Expanded Details */}
              {isExpanded && (
                <div className="p-5 border-t border-slate-800/60 bg-slate-950/40 space-y-4">
                  <div className="text-sm text-slate-300">
                    <span className="font-semibold text-slate-200">Target Impact: </span>
                    {path.target_impact}
                  </div>

                  {/* Edges with Provenance */}
                  {path.edges && path.edges.length > 0 && (
                    <div className="space-y-2">
                      <h4 className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
                        Relationship Provenance & Evidence Links
                      </h4>
                      <div className="space-y-2">
                        {path.edges.map((edge, idx) => (
                          <div
                            key={edge.id || idx}
                            className="p-3 bg-slate-900/60 border border-slate-800 rounded-lg flex justify-between items-center text-xs"
                          >
                            <div className="flex items-center gap-2">
                              <span className="px-2 py-0.5 bg-rose-950 text-rose-400 rounded font-mono font-bold">
                                {edge.edge_type}
                              </span>
                              <span className="text-slate-400">
                                Confidence: <span className="text-slate-200 font-medium">{edge.confidence}</span>
                              </span>
                            </div>
                            <span className="text-slate-500 font-mono text-[11px]">
                              Step {edge.step_order}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          );
        })}

        {paths.length === 0 && !loading && (
          <div className="text-center py-12 bg-slate-900/20 border border-slate-800/60 rounded-xl space-y-3">
            <GitFork className="w-10 h-10 text-slate-600 mx-auto" />
            <h3 className="text-base font-semibold text-slate-300">No attack paths synthesized yet</h3>
            <p className="text-sm text-slate-500 max-w-md mx-auto">
              Run 'Analyze Attack Paths' to construct the security graph and correlate multi-step vulnerability chains.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
