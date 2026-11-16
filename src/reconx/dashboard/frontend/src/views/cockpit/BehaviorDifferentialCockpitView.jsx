import React, { useState, useEffect } from 'react';
import {
  Activity,
  Search,
  Filter,
  Layers,
  Database,
  ShieldCheck,
  AlertTriangle,
  HelpCircle,
  Download,
  CheckCircle,
  Clock,
  Eye,
  RefreshCw,
  ChevronRight,
  Code2,
  FileText,
  Tag,
  Hash,
  ArrowRight,
  ExternalLink,
  Zap,
  BarChart2,
  GitCommit,
  Sliders,
  X
} from 'lucide-react';

const API_BASE = '/api/v1/behaviors';

export default function BehaviorDifferentialCockpitView({ activeProject, onNavigate }) {
  const targetId = activeProject?.id || activeProject?.target || 'default';

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Data states
  const [observations, setObservations] = useState([]);
  const [totalCount, setTotalCount] = useState(0);
  const [stats, setStats] = useState(null);
  const [selectedObservation, setSelectedObservation] = useState(null);
  const [historyRecords, setHistoryRecords] = useState([]);

  // Filters
  const [searchTerm, setSearchTerm] = useState('');
  const [changeTypeFilter, setChangeTypeFilter] = useState('');
  const [significanceFilter, setSignificanceFilter] = useState('');
  const [dimensionFilter, setDimensionFilter] = useState('');

  // Fetch summary and observations
  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams({ limit: '100' });
      if (changeTypeFilter) params.append('change_type', changeTypeFilter);
      if (significanceFilter) params.append('significance', significanceFilter);
      if (dimensionFilter) params.append('dimension', dimensionFilter);
      if (searchTerm) params.append('parameter', searchTerm);

      const res = await fetch(`${API_BASE}/${targetId}/list?${params.toString()}`);
      if (!res.ok) throw new Error(`HTTP error ${res.status}`);
      const data = await res.json();
      setObservations(data.observations || []);
      setTotalCount(data.total_in_target || data.count || 0);

      // Fetch stats
      const statsRes = await fetch(`${API_BASE}/${targetId}/stats`);
      if (statsRes.ok) {
        const statsData = await statsRes.json();
        setStats(statsData.statistics || statsData);
      }
    } catch (err) {
      console.error('Failed to load behavior differential data:', err);
      setError(err.message || 'Failed to load behavior telemetry');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [targetId, changeTypeFilter, significanceFilter, dimensionFilter]);

  // Load history when observation is selected
  const handleSelectObservation = async (obs) => {
    setSelectedObservation(obs);
    try {
      const res = await fetch(`${API_BASE}/${targetId}/history/${obs.observation_id}`);
      if (res.ok) {
        const hData = await res.json();
        setHistoryRecords(hData.history || []);
      }
    } catch {
      setHistoryRecords([]);
    }
  };

  // Export handler
  const handleExport = (format) => {
    window.open(`${API_BASE}/${targetId}/export?format=${format}`, '_blank');
  };

  const getSignificanceBadge = (sig) => {
    switch (sig) {
      case 'HIGH':
        return <span className="px-2 py-0.5 text-xs font-semibold rounded bg-red-950/60 text-red-400 border border-red-800">HIGH</span>;
      case 'MODERATE':
        return <span className="px-2 py-0.5 text-xs font-semibold rounded bg-amber-950/60 text-amber-400 border border-amber-800">MODERATE</span>;
      case 'LOW':
        return <span className="px-2 py-0.5 text-xs font-semibold rounded bg-blue-950/60 text-blue-400 border border-blue-800">LOW</span>;
      default:
        return <span className="px-2 py-0.5 text-xs font-semibold rounded bg-slate-800 text-slate-400 border border-slate-700">NONE</span>;
    }
  };

  const getChangeTypeBadge = (ct) => {
    const colorMap = {
      ERROR_BEHAVIOR_CHANGE: 'bg-red-900/40 text-red-300 border-red-700',
      STATUS_CHANGE: 'bg-orange-900/40 text-orange-300 border-orange-700',
      REDIRECT_CHANGE: 'bg-amber-900/40 text-amber-300 border-amber-700',
      STRUCTURAL_CHANGE: 'bg-purple-900/40 text-purple-300 border-purple-700',
      CONTENT_CHANGE: 'bg-cyan-900/40 text-cyan-300 border-cyan-700',
      TIMING_CHANGE: 'bg-indigo-900/40 text-indigo-300 border-indigo-700',
      REFLECTION_ONLY: 'bg-emerald-900/40 text-emerald-300 border-emerald-700',
      NO_MEANINGFUL_CHANGE: 'bg-slate-800 text-slate-400 border-slate-700',
    };
    const cls = colorMap[ct] || 'bg-slate-800 text-slate-300 border-slate-700';
    return <span className={`px-2 py-0.5 text-xs font-mono rounded border ${cls}`}>{ct}</span>;
  };

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 overflow-y-auto p-6 space-y-6">
      {/* Top Banner */}
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-5">
        <div>
          <div className="flex items-center gap-3">
            <div className="p-2 bg-indigo-600/20 text-indigo-400 rounded-lg border border-indigo-500/30">
              <Activity className="w-6 h-6" />
            </div>
            <div>
              <h1 className="text-2xl font-bold tracking-tight text-white flex items-center gap-2">
                Behavior Differential Engine
                <span className="text-xs px-2 py-0.5 rounded bg-indigo-900/50 text-indigo-300 border border-indigo-700 font-mono">
                  Phase 145 • Gen 5 Layer 5
                </span>
              </h1>
              <p className="text-sm text-slate-400">
                Observes how application behavior changes when controlled inputs are supplied, isolating true anomalies from benign dynamic noise.
              </p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={fetchData}
            disabled={loading}
            className="flex items-center gap-2 px-3 py-2 text-xs font-medium text-slate-200 bg-slate-800 hover:bg-slate-700 rounded-lg border border-slate-700 transition"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
          <div className="relative group">
            <button className="flex items-center gap-2 px-3 py-2 text-xs font-medium text-slate-200 bg-slate-800 hover:bg-slate-700 rounded-lg border border-slate-700 transition">
              <Download className="w-3.5 h-3.5" />
              Export
            </button>
            <div className="absolute right-0 mt-1 w-32 bg-slate-900 border border-slate-800 rounded-lg shadow-xl hidden group-hover:block z-50">
              <button onClick={() => handleExport('json')} className="w-full text-left px-3 py-2 text-xs text-slate-300 hover:bg-slate-800 rounded-t-lg">JSON</button>
              <button onClick={() => handleExport('csv')} className="w-full text-left px-3 py-2 text-xs text-slate-300 hover:bg-slate-800">CSV</button>
              <button onClick={() => handleExport('markdown')} className="w-full text-left px-3 py-2 text-xs text-slate-300 hover:bg-slate-800 rounded-b-lg">Markdown</button>
            </div>
          </div>
        </div>
      </div>

      {/* KPI Stat Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="p-4 bg-slate-900/80 rounded-xl border border-slate-800">
          <div className="flex items-center justify-between text-slate-400 text-xs font-medium mb-1">
            <span>TOTAL OBSERVATIONS</span>
            <Database className="w-4 h-4 text-indigo-400" />
          </div>
          <div className="text-2xl font-bold text-white">{totalCount}</div>
          <div className="text-xs text-slate-400 mt-1">Multi-dimensional differentials</div>
        </div>

        <div className="p-4 bg-slate-900/80 rounded-xl border border-slate-800">
          <div className="flex items-center justify-between text-slate-400 text-xs font-medium mb-1">
            <span>HIGH SIGNIFICANCE</span>
            <AlertTriangle className="w-4 h-4 text-red-400" />
          </div>
          <div className="text-2xl font-bold text-red-400">
            {stats?.by_significance?.HIGH || 0}
          </div>
          <div className="text-xs text-slate-400 mt-1">Crash, 5xx, or boundary shifts</div>
        </div>

        <div className="p-4 bg-slate-900/80 rounded-xl border border-slate-800">
          <div className="flex items-center justify-between text-slate-400 text-xs font-medium mb-1">
            <span>STRUCTURAL & STATUS SHIFTS</span>
            <Layers className="w-4 h-4 text-purple-400" />
          </div>
          <div className="text-2xl font-bold text-purple-400">
            {(stats?.by_change_type?.STRUCTURAL_CHANGE || 0) + (stats?.by_change_type?.STATUS_CHANGE || 0)}
          </div>
          <div className="text-xs text-slate-400 mt-1">DOM/JSON layout & code deltas</div>
        </div>

        <div className="p-4 bg-slate-900/80 rounded-xl border border-slate-800">
          <div className="flex items-center justify-between text-slate-400 text-xs font-medium mb-1">
            <span>REFLECTION SUPPRESSED</span>
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="text-2xl font-bold text-emerald-400">
            {stats?.by_change_type?.REFLECTION_ONLY || 0}
          </div>
          <div className="text-xs text-slate-400 mt-1">Pure echo false-positives filtered</div>
        </div>
      </div>

      {/* Filter Bar */}
      <div className="flex flex-wrap items-center gap-3 bg-slate-900/60 p-4 rounded-xl border border-slate-800">
        <div className="flex-1 min-w-[200px] relative">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
          <input
            type="text"
            placeholder="Search by parameter name or endpoint..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full bg-slate-950 border border-slate-800 text-slate-200 text-sm rounded-lg pl-9 pr-3 py-2 focus:outline-none focus:border-indigo-500"
          />
        </div>

        <select
          value={changeTypeFilter}
          onChange={(e) => setChangeTypeFilter(e.target.value)}
          className="bg-slate-950 border border-slate-800 text-slate-300 text-xs rounded-lg px-3 py-2 focus:outline-none focus:border-indigo-500"
        >
          <option value="">All Change Types</option>
          <option value="ERROR_BEHAVIOR_CHANGE">ERROR_BEHAVIOR_CHANGE</option>
          <option value="STATUS_CHANGE">STATUS_CHANGE</option>
          <option value="STRUCTURAL_CHANGE">STRUCTURAL_CHANGE</option>
          <option value="REDIRECT_CHANGE">REDIRECT_CHANGE</option>
          <option value="CONTENT_CHANGE">CONTENT_CHANGE</option>
          <option value="TIMING_CHANGE">TIMING_CHANGE</option>
          <option value="REFLECTION_ONLY">REFLECTION_ONLY</option>
          <option value="NO_MEANINGFUL_CHANGE">NO_MEANINGFUL_CHANGE</option>
        </select>

        <select
          value={significanceFilter}
          onChange={(e) => setSignificanceFilter(e.target.value)}
          className="bg-slate-950 border border-slate-800 text-slate-300 text-xs rounded-lg px-3 py-2 focus:outline-none focus:border-indigo-500"
        >
          <option value="">All Significance</option>
          <option value="HIGH">HIGH</option>
          <option value="MODERATE">MODERATE</option>
          <option value="LOW">LOW</option>
          <option value="NONE">NONE</option>
        </select>

        <select
          value={dimensionFilter}
          onChange={(e) => setDimensionFilter(e.target.value)}
          className="bg-slate-950 border border-slate-800 text-slate-300 text-xs rounded-lg px-3 py-2 focus:outline-none focus:border-indigo-500"
        >
          <option value="">All Dimensions</option>
          <option value="STATUS">STATUS</option>
          <option value="HEADERS">HEADERS</option>
          <option value="JSON_STRUCTURE">JSON_STRUCTURE</option>
          <option value="HTML_STRUCTURE">HTML_STRUCTURE</option>
          <option value="REDIRECT">REDIRECT</option>
          <option value="TIMING">TIMING</option>
          <option value="ERROR">ERROR</option>
          <option value="REFLECTION">REFLECTION</option>
        </select>
      </div>

      {/* Main Content Split (Table + Details Drawer) */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Table View */}
        <div className={`space-y-4 ${selectedObservation ? 'lg:col-span-2' : 'lg:col-span-3'}`}>
          <div className="bg-slate-900/80 rounded-xl border border-slate-800 overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs text-slate-300">
                <thead className="bg-slate-950/60 border-b border-slate-800 text-slate-400 font-medium">
                  <tr>
                    <th className="px-4 py-3">Parameter</th>
                    <th className="px-4 py-3">Endpoint</th>
                    <th className="px-4 py-3">Probe Type</th>
                    <th className="px-4 py-3">Change Type</th>
                    <th className="px-4 py-3">Significance</th>
                    <th className="px-4 py-3 text-center">Status</th>
                    <th className="px-4 py-3 text-right">Delta Bytes</th>
                    <th className="px-4 py-3 text-right">Similarity</th>
                    <th className="px-4 py-3 text-center">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {observations.length === 0 ? (
                    <tr>
                      <td colSpan="9" className="px-4 py-8 text-center text-slate-500">
                        {loading ? 'Evaluating differential telemetry...' : 'No behavioral observations recorded for this target.'}
                      </td>
                    </tr>
                  ) : (
                    observations.map((obs) => (
                      <tr
                        key={obs.observation_id}
                        onClick={() => handleSelectObservation(obs)}
                        className={`hover:bg-slate-800/50 cursor-pointer transition ${selectedObservation?.observation_id === obs.observation_id ? 'bg-indigo-950/30 border-l-2 border-indigo-500' : ''}`}
                      >
                        <td className="px-4 py-3 font-semibold text-white">
                          <div className="flex items-center gap-1.5">
                            <Tag className="w-3.5 h-3.5 text-indigo-400" />
                            {obs.parameter_name}
                            <span className="text-[10px] text-slate-500">({obs.parameter_location})</span>
                          </div>
                        </td>
                        <td className="px-4 py-3 font-mono text-slate-300 truncate max-w-[160px]">
                          {obs.method} {obs.endpoint}
                        </td>
                        <td className="px-4 py-3 text-slate-400">{obs.probe_type}</td>
                        <td className="px-4 py-3">{getChangeTypeBadge(obs.change_type)}</td>
                        <td className="px-4 py-3">{getSignificanceBadge(obs.significance)}</td>
                        <td className="px-4 py-3 text-center font-mono">
                          {obs.evidence.baseline_status} &rarr; {obs.evidence.observed_status}
                        </td>
                        <td className="px-4 py-3 text-right font-mono">
                          <span className={obs.evidence.size_delta > 0 ? 'text-amber-400' : obs.evidence.size_delta < 0 ? 'text-cyan-400' : 'text-slate-500'}>
                            {obs.evidence.size_delta > 0 ? `+${obs.evidence.size_delta}` : obs.evidence.size_delta} B
                          </span>
                        </td>
                        <td className="px-4 py-3 text-right font-mono">
                          {(obs.evidence.text_similarity * 100).toFixed(1)}%
                        </td>
                        <td className="px-4 py-3 text-center">
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              handleSelectObservation(obs);
                            }}
                            className="p-1 hover:bg-slate-700 rounded text-slate-400 hover:text-white"
                          >
                            <ChevronRight className="w-4 h-4" />
                          </button>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        {/* Selected Observation Inspection Drawer */}
        {selectedObservation && (
          <div className="lg:col-span-1 bg-slate-900/90 border border-slate-800 rounded-xl p-5 space-y-5">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div className="flex items-center gap-2">
                <Sliders className="w-5 h-5 text-indigo-400" />
                <h3 className="font-semibold text-white">Differential Evidence</h3>
              </div>
              <button
                onClick={() => setSelectedObservation(null)}
                className="p-1 hover:bg-slate-800 rounded text-slate-400 hover:text-white"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div className="p-3 bg-slate-950 rounded-lg border border-slate-800/80 space-y-1.5 font-mono">
                <div className="text-slate-400">ID: <span className="text-indigo-300">{selectedObservation.observation_id}</span></div>
                <div className="text-slate-400">Endpoint: <span className="text-white">{selectedObservation.method} {selectedObservation.endpoint}</span></div>
                <div className="text-slate-400">Parameter: <span className="text-cyan-300">{selectedObservation.parameter_name}</span> ({selectedObservation.parameter_location})</div>
                <div className="text-slate-400">Probe Value: <span className="text-amber-300">{selectedObservation.probe_value}</span></div>
                <div className="text-slate-400">Auth Context: <span className="text-slate-300">{selectedObservation.auth_context || 'UNAUTHENTICATED'}</span></div>
                <div className="text-slate-400">Confidence: <span className="text-emerald-400 font-semibold">{selectedObservation.confidence} ({(selectedObservation.confidence_score * 100).toFixed(0)}%)</span></div>
              </div>

              {/* Status and Size summary */}
              <div className="grid grid-cols-2 gap-2">
                <div className="p-2.5 bg-slate-950 rounded-lg border border-slate-800">
                  <div className="text-slate-500 text-[10px]">STATUS SHIFT</div>
                  <div className="text-sm font-semibold text-white mt-0.5">
                    {selectedObservation.evidence.baseline_status} &rarr; {selectedObservation.evidence.observed_status}
                  </div>
                </div>
                <div className="p-2.5 bg-slate-950 rounded-lg border border-slate-800">
                  <div className="text-slate-500 text-[10px]">SIZE SHIFT</div>
                  <div className="text-sm font-semibold text-white mt-0.5">
                    {selectedObservation.evidence.size_delta > 0 ? `+${selectedObservation.evidence.size_delta}` : selectedObservation.evidence.size_delta} B
                  </div>
                </div>
              </div>

              {/* Error Signatures */}
              {selectedObservation.evidence.error_signatures && selectedObservation.evidence.error_signatures.length > 0 && (
                <div className="p-3 bg-red-950/40 rounded-lg border border-red-800/60 space-y-1">
                  <div className="text-red-400 font-semibold flex items-center gap-1.5">
                    <AlertTriangle className="w-3.5 h-3.5" />
                    Error / Crash Signatures Detected
                  </div>
                  <div className="text-red-200 text-[11px]">
                    {selectedObservation.evidence.error_signatures.join(', ')}
                  </div>
                </div>
              )}

              {/* Timing Anomaly */}
              {selectedObservation.evidence.timing_delta_ms !== null && selectedObservation.evidence.timing_delta_ms !== undefined && (
                <div className="p-3 bg-indigo-950/40 rounded-lg border border-indigo-800/60 space-y-1">
                  <div className="text-indigo-400 font-semibold flex items-center gap-1.5">
                    <Clock className="w-3.5 h-3.5" />
                    Timing Analysis
                  </div>
                  <div className="text-indigo-200 text-[11px]">
                    Latency Delta: +{selectedObservation.evidence.timing_delta_ms.toFixed(1)} ms (Z-score: {selectedObservation.evidence.timing_zscore})
                  </div>
                </div>
              )}

              {/* Dimension Divergences */}
              <div className="space-y-2">
                <div className="font-semibold text-slate-300">Dimension Divergences</div>
                <div className="space-y-1.5 max-h-48 overflow-y-auto pr-1">
                  {selectedObservation.evidence.dimension_diffs?.map((dim, idx) => (
                    <div key={idx} className="p-2 bg-slate-950/80 rounded border border-slate-800 space-y-1">
                      <div className="flex items-center justify-between">
                        <span className="font-mono text-cyan-400 font-semibold">{dim.dimension}</span>
                        {getSignificanceBadge(dim.significance)}
                      </div>
                      <div className="text-slate-300 text-[11px]">{dim.summary}</div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Unified Diff Excerpt */}
              {selectedObservation.evidence.diff_excerpt && (
                <div className="space-y-2">
                  <div className="font-semibold text-slate-300 flex items-center gap-1.5">
                    <Code2 className="w-3.5 h-3.5 text-slate-400" />
                    Unified Diff Excerpt (Redacted)
                  </div>
                  <pre className="p-2.5 bg-slate-950 rounded-lg border border-slate-800 font-mono text-[11px] text-slate-300 overflow-x-auto max-h-48 leading-relaxed">
                    {selectedObservation.evidence.diff_excerpt}
                  </pre>
                </div>
              )}

              {/* Lifecycle History */}
              {historyRecords.length > 0 && (
                <div className="space-y-2 pt-2 border-t border-slate-800">
                  <div className="font-semibold text-slate-300 flex items-center gap-1.5">
                    <Clock className="w-3.5 h-3.5 text-slate-400" />
                    Observation Lifecycle History
                  </div>
                  <div className="space-y-1.5">
                    {historyRecords.map((h, i) => (
                      <div key={i} className="text-[11px] text-slate-400 flex items-center gap-2">
                        <span className="w-1.5 h-1.5 rounded-full bg-indigo-400"></span>
                        <span className="font-mono text-white">{h.previous_lifecycle} &rarr; {h.new_lifecycle}</span>
                        <span className="text-slate-500">({h.reason})</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
