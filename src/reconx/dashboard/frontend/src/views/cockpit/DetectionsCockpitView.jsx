import React, { useState, useEffect } from 'react';
import {
  ShieldAlert,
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
  X,
  Lock,
  Compass
} from 'lucide-react';

const API_BASE = '/api/v1/detections';

export default function DetectionsCockpitView({ activeProject, onNavigate }) {
  const targetId = activeProject?.id || activeProject?.target || 'default';

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Data states
  const [detections, setDetections] = useState([]);
  const [totalCount, setTotalCount] = useState(0);
  const [selectedDetection, setSelectedDetection] = useState(null);
  const [explanationData, setExplanationData] = useState(null);
  const [evidenceData, setEvidenceData] = useState([]);
  const [priorityRankings, setPriorityRankings] = useState([]);
  const [activeTab, setActiveTab] = useState('overview');

  // Filters
  const [searchTerm, setSearchTerm] = useState('');
  const [stateFilter, setStateFilter] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [includeRejected, setIncludeRejected] = useState(false);

  // Fetch detections
  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      if (stateFilter) params.append('state', stateFilter);
      if (categoryFilter) params.append('category', categoryFilter);
      if (includeRejected) params.append('include_rejected', 'true');

      const res = await fetch(`${API_BASE}/${targetId}/list?${params.toString()}`);
      if (!res.ok) throw new Error(`HTTP error ${res.status}`);
      const data = await res.json();
      setDetections(data.detections || []);
      setTotalCount(data.count || 0);

      // Fetch Priority rankings
      const rankRes = await fetch(`${API_BASE}/${targetId}/priority-ranking`);
      if (rankRes.ok) {
        const rankData = await rankRes.json();
        setPriorityRankings(rankData.rankings || []);
      }
    } catch (err) {
      console.error('Failed to load detections:', err);
      setError(err.message || 'Failed to load detections telemetry');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [targetId, stateFilter, categoryFilter, includeRejected]);

  // Load explanation and evidence when a detection is selected
  const handleSelectDetection = async (det) => {
    setSelectedDetection(det);
    setExplanationData(null);
    setEvidenceData([]);
    setActiveTab('overview');

    try {
      const [expRes, evRes] = await Promise.all([
        fetch(`${API_BASE}/${targetId}/detection/${det.detection_id}/explain`),
        fetch(`${API_BASE}/${targetId}/detection/${det.detection_id}/evidence`),
      ]);
      if (expRes.ok) {
        const exp = await expRes.json();
        setExplanationData(exp);
      }
      if (evRes.ok) {
        const ev = await evRes.json();
        setEvidenceData(ev.evidence || []);
      }
    } catch (err) {
      console.error('Error fetching detection details:', err);
    }
  };

  // Filtered detections in memory
  const filteredDetections = detections.filter(d => {
    if (!searchTerm) return true;
    const term = searchTerm.toLowerCase();
    return (
      d.detection_id?.toLowerCase().includes(term) ||
      d.detection_type?.toLowerCase().includes(term) ||
      d.endpoint_url?.toLowerCase().includes(term) ||
      (d.parameter_name && d.parameter_name.toLowerCase().includes(term)) ||
      d.title?.toLowerCase().includes(term)
    );
  });

  // Calculate metrics
  const highSigCount = detections.filter(d => d.significance === 'HIGH' || d.significance === 'CRITICAL').length;
  const correlatedCount = detections.filter(d => d.state === 'CORRELATED').length;
  const matchedCount = detections.filter(d => d.state === 'MATCHED').length;
  const rejectedCount = detections.filter(d => d.state === 'REJECTED').length;

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 overflow-hidden font-sans">
      {/* Top Epistemic Guardrail Banner */}
      <div className="bg-slate-900 border-b border-slate-800 px-6 py-3 flex items-center justify-between shadow-sm">
        <div className="flex items-center space-x-3">
          <div className="p-2 bg-indigo-500/10 border border-indigo-500/20 rounded-lg text-indigo-400">
            <ShieldAlert className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <h1 className="text-base font-semibold text-white tracking-wide">
                Horizon Detection Framework 2.0
              </h1>
              <span className="text-xs bg-indigo-950 text-indigo-300 border border-indigo-800 px-2 py-0.5 rounded-full font-mono">
                Layer 6: Parameter & Vulnerability Intelligence
              </span>
            </div>
            <p className="text-xs text-slate-400">
              Deterministic, evidence-backed security conditions • <span className="text-amber-400 font-medium">MATCHED ≠ VALIDATED ≠ FINDING</span>
            </p>
          </div>
        </div>

        <div className="flex items-center space-x-3">
          <button
            onClick={fetchData}
            disabled={loading}
            className="flex items-center space-x-1.5 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 border border-slate-700 rounded-md text-xs font-medium text-slate-200 transition"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      {/* KPI Summary Cards */}
      <div className="grid grid-cols-5 gap-4 p-6 border-b border-slate-800 bg-slate-900/40">
        <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-4 flex flex-col justify-between">
          <span className="text-xs text-slate-400 font-medium uppercase tracking-wider">Total Detections</span>
          <div className="text-2xl font-bold text-white mt-1">{totalCount}</div>
          <span className="text-[11px] text-slate-500 mt-2 font-mono">Target: {targetId}</span>
        </div>

        <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-4 flex flex-col justify-between">
          <span className="text-xs text-amber-400 font-medium uppercase tracking-wider">High / Critical</span>
          <div className="text-2xl font-bold text-amber-400 mt-1">{highSigCount}</div>
          <span className="text-[11px] text-slate-500 mt-2">Elevated investigation priority</span>
        </div>

        <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-4 flex flex-col justify-between">
          <span className="text-xs text-purple-400 font-medium uppercase tracking-wider">Correlated</span>
          <div className="text-2xl font-bold text-purple-400 mt-1">{correlatedCount}</div>
          <span className="text-[11px] text-slate-500 mt-2">Multi-signal convergence</span>
        </div>

        <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-4 flex flex-col justify-between">
          <span className="text-xs text-blue-400 font-medium uppercase tracking-wider">Matched</span>
          <div className="text-2xl font-bold text-blue-400 mt-1">{matchedCount}</div>
          <span className="text-[11px] text-slate-500 mt-2">Satisfies formal condition</span>
        </div>

        <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-4 flex flex-col justify-between">
          <span className="text-xs text-rose-400 font-medium uppercase tracking-wider">Negative Vetoed</span>
          <div className="text-2xl font-bold text-rose-400 mt-1">{rejectedCount}</div>
          <span className="text-[11px] text-slate-500 mt-2">Suppressed false-positives</span>
        </div>
      </div>

      {/* Main Content Area */}
      <div className="flex-1 flex overflow-hidden">
        {/* Table & Filter Left Pane */}
        <div className={`flex-1 flex flex-col border-r border-slate-800 overflow-hidden ${selectedDetection ? 'w-7/12' : 'w-full'}`}>
          {/* Filter Bar */}
          <div className="p-4 bg-slate-900/60 border-b border-slate-800 flex items-center space-x-3">
            <div className="relative flex-1">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
              <input
                type="text"
                value={searchTerm}
                onChange={e => setSearchTerm(e.target.value)}
                placeholder="Search by ID, type, endpoint, or parameter..."
                className="w-full bg-slate-950 border border-slate-800 rounded-lg pl-9 pr-3 py-1.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500 transition"
              />
            </div>

            <select
              value={stateFilter}
              onChange={e => setStateFilter(e.target.value)}
              className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-xs text-slate-300 focus:outline-none focus:border-indigo-500"
            >
              <option value="">All States</option>
              <option value="MATCHED">MATCHED</option>
              <option value="CORRELATED">CORRELATED</option>
              <option value="NEEDS_VALIDATION">NEEDS_VALIDATION</option>
              <option value="VALIDATED">VALIDATED</option>
              <option value="REJECTED">REJECTED</option>
            </select>

            <select
              value={categoryFilter}
              onChange={e => setCategoryFilter(e.target.value)}
              className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-xs text-slate-300 focus:outline-none focus:border-indigo-500"
            >
              <option value="">All Categories</option>
              <option value="INJECTION_REFLECTION">INJECTION_REFLECTION</option>
              <option value="ERROR_BEHAVIOR">ERROR_BEHAVIOR</option>
              <option value="BEHAVIOR_DIFFERENTIAL">BEHAVIOR_DIFFERENTIAL</option>
              <option value="AUTH_SESSION">AUTH_SESSION</option>
              <option value="AUTHORIZATION">AUTHORIZATION</option>
              <option value="API_GRAPHQL">API_GRAPHQL</option>
              <option value="INFO_DISCLOSURE">INFO_DISCLOSURE</option>
              <option value="CONFIGURATION">CONFIGURATION</option>
            </select>

            <label className="flex items-center space-x-1.5 text-xs text-slate-400 cursor-pointer select-none">
              <input
                type="checkbox"
                checked={includeRejected}
                onChange={e => setIncludeRejected(e.target.checked)}
                className="rounded border-slate-800 bg-slate-950 text-indigo-600 focus:ring-0"
              />
              <span>Include Rejected</span>
            </label>
          </div>

          {/* Table */}
          <div className="flex-1 overflow-auto">
            {error && (
              <div className="p-4 bg-rose-950/30 border border-rose-800 text-rose-300 text-xs m-4 rounded-lg flex items-center space-x-2">
                <AlertTriangle className="w-4 h-4 text-rose-400" />
                <span>{error}</span>
              </div>
            )}

            {filteredDetections.length === 0 && !loading ? (
              <div className="flex flex-col items-center justify-center h-64 text-slate-500 text-xs">
                <ShieldCheck className="w-8 h-8 mb-2 text-slate-600" />
                <span>No security detections match the selected criteria.</span>
              </div>
            ) : (
              <table className="w-full text-left text-xs border-collapse">
                <thead className="bg-slate-900/80 text-slate-400 sticky top-0 border-b border-slate-800">
                  <tr>
                    <th className="py-2.5 px-4 font-medium">Type</th>
                    <th className="py-2.5 px-4 font-medium">State</th>
                    <th className="py-2.5 px-4 font-medium">Significance</th>
                    <th className="py-2.5 px-4 font-medium">Confidence</th>
                    <th className="py-2.5 px-4 font-medium">Location</th>
                    <th className="py-2.5 px-4 font-medium">Evidence</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 font-mono">
                  {filteredDetections.map(det => {
                    const isSelected = selectedDetection?.detection_id === det.detection_id;
                    const stateColor =
                      det.state === 'CORRELATED' ? 'text-purple-400 bg-purple-950/40 border-purple-800' :
                      det.state === 'MATCHED' ? 'text-blue-400 bg-blue-950/40 border-blue-800' :
                      det.state === 'VALIDATED' ? 'text-emerald-400 bg-emerald-950/40 border-emerald-800' :
                      det.state === 'REJECTED' ? 'text-rose-400 bg-rose-950/40 border-rose-800' :
                      'text-slate-400 bg-slate-800 border-slate-700';

                    return (
                      <tr
                        key={det.detection_id}
                        onClick={() => handleSelectDetection(det)}
                        className={`hover:bg-slate-900/60 cursor-pointer transition ${isSelected ? 'bg-indigo-950/30 border-l-2 border-indigo-500' : ''}`}
                      >
                        <td className="py-3 px-4">
                          <div className="font-semibold text-white truncate max-w-[200px]">
                            {det.detection_type}
                          </div>
                          <span className="text-[10px] text-slate-500">{det.category}</span>
                        </td>
                        <td className="py-3 px-4">
                          <span className={`px-2 py-0.5 rounded text-[10px] border ${stateColor}`}>
                            {det.state}
                          </span>
                        </td>
                        <td className="py-3 px-4">
                          <span className={`text-[11px] font-semibold ${
                            det.significance === 'CRITICAL' ? 'text-red-400' :
                            det.significance === 'HIGH' ? 'text-amber-400' :
                            det.significance === 'MEDIUM' ? 'text-yellow-400' : 'text-slate-400'
                          }`}>
                            {det.significance}
                          </span>
                        </td>
                        <td className="py-3 px-4 text-slate-300">
                          {det.confidence?.score?.toFixed(2)}
                          <span className="text-[10px] text-slate-500 ml-1">({det.confidence?.level})</span>
                        </td>
                        <td className="py-3 px-4 text-slate-300">
                          <div className="truncate max-w-[220px]">
                            <span className="text-slate-500 mr-1">{det.http_method}</span>
                            {det.endpoint_url}
                          </div>
                          {det.parameter_name && (
                            <span className="text-[10px] text-indigo-400">param: {det.parameter_name}</span>
                          )}
                        </td>
                        <td className="py-3 px-4 text-slate-400">
                          <span className="bg-slate-800 px-1.5 py-0.5 rounded text-[10px] text-slate-300">
                            {det.evidence_refs?.length || 0} refs
                          </span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            )}
          </div>
        </div>

        {/* Detail Inspection Right Pane */}
        {selectedDetection && (
          <div className="w-5/12 flex flex-col bg-slate-900/30 overflow-hidden">
            {/* Header */}
            <div className="p-4 border-b border-slate-800 flex items-center justify-between bg-slate-900/70">
              <div>
                <div className="flex items-center space-x-2">
                  <span className="text-xs font-mono text-indigo-400">{selectedDetection.detection_id}</span>
                  <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-800 text-slate-400">
                    {selectedDetection.detector_id}@{selectedDetection.detector_version}
                  </span>
                </div>
                <h3 className="text-sm font-semibold text-white mt-1">
                  {selectedDetection.title || selectedDetection.detection_type}
                </h3>
              </div>
              <button
                onClick={() => setSelectedDetection(null)}
                className="text-slate-500 hover:text-white p-1 rounded-md transition"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Tabs */}
            <div className="flex border-b border-slate-800 px-4 bg-slate-900/40 text-xs">
              <button
                onClick={() => setActiveTab('overview')}
                className={`py-2 px-3 border-b-2 font-medium transition ${activeTab === 'overview' ? 'border-indigo-500 text-white' : 'border-transparent text-slate-400 hover:text-slate-200'}`}
              >
                Overview
              </button>
              <button
                onClick={() => setActiveTab('explain')}
                className={`py-2 px-3 border-b-2 font-medium transition ${activeTab === 'explain' ? 'border-indigo-500 text-white' : 'border-transparent text-slate-400 hover:text-slate-200'}`}
              >
                Explainability
              </button>
              <button
                onClick={() => setActiveTab('evidence')}
                className={`py-2 px-3 border-b-2 font-medium transition ${activeTab === 'evidence' ? 'border-indigo-500 text-white' : 'border-transparent text-slate-400 hover:text-slate-200'}`}
              >
                Evidence ({evidenceData.length})
              </button>
              <button
                onClick={() => setActiveTab('raw')}
                className={`py-2 px-3 border-b-2 font-medium transition ${activeTab === 'raw' ? 'border-indigo-500 text-white' : 'border-transparent text-slate-400 hover:text-slate-200'}`}
              >
                Raw JSON
              </button>
            </div>

            {/* Tab Content */}
            <div className="flex-1 overflow-auto p-4 space-y-4 text-xs font-sans">
              {activeTab === 'overview' && (
                <div className="space-y-4">
                  <div className="bg-slate-900 border border-slate-800 rounded-lg p-3">
                    <span className="text-slate-400 text-[11px] block font-medium uppercase">Summary</span>
                    <p className="text-slate-200 text-xs mt-1 leading-relaxed">
                      {selectedDetection.summary}
                    </p>
                  </div>

                  <div className="bg-slate-900 border border-slate-800 rounded-lg p-3 space-y-2">
                    <span className="text-slate-400 text-[11px] block font-medium uppercase">Observation Scope</span>
                    <div className="grid grid-cols-2 gap-2 text-xs font-mono">
                      <div>
                        <span className="text-slate-500 block">Endpoint</span>
                        <span className="text-slate-200">{selectedDetection.http_method} {selectedDetection.endpoint_url}</span>
                      </div>
                      <div>
                        <span className="text-slate-500 block">Parameter</span>
                        <span className="text-slate-200">{selectedDetection.parameter_name || 'N/A'}</span>
                      </div>
                      <div>
                        <span className="text-slate-500 block">Fingerprint</span>
                        <span className="text-slate-400 truncate block">{selectedDetection.fingerprint?.slice(0, 16)}...</span>
                      </div>
                      <div>
                        <span className="text-slate-500 block">First Observed</span>
                        <span className="text-slate-300">{new Date(selectedDetection.first_observed_at).toLocaleTimeString()}</span>
                      </div>
                    </div>
                  </div>

                  <div className="bg-slate-900 border border-slate-800 rounded-lg p-3">
                    <span className="text-slate-400 text-[11px] block font-medium uppercase mb-2">Conditions Matched</span>
                    <ul className="space-y-1 font-mono text-[11px] text-emerald-400">
                      {selectedDetection.conditions_matched?.map((c, i) => (
                        <li key={i} className="flex items-center space-x-1.5">
                          <CheckCircle className="w-3.5 h-3.5 text-emerald-500" />
                          <span>{c}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              )}

              {activeTab === 'explain' && (
                <div className="space-y-4 font-mono text-xs">
                  {explanationData?.markdown ? (
                    <div className="bg-slate-950 p-4 rounded-lg border border-slate-800 whitespace-pre-wrap text-slate-300 leading-relaxed font-sans text-xs">
                      {explanationData.markdown}
                    </div>
                  ) : (
                    <div className="text-slate-500 text-center py-6 font-sans">
                      Loading explanation...
                    </div>
                  )}
                </div>
              )}

              {activeTab === 'evidence' && (
                <div className="space-y-3 font-mono text-xs">
                  {evidenceData.length === 0 ? (
                    <div className="text-slate-500 text-center py-6 font-sans">No evidence items recorded.</div>
                  ) : (
                    evidenceData.map((ev, i) => (
                      <div key={i} className="bg-slate-900 border border-slate-800 rounded-lg p-3 space-y-1.5">
                        <div className="flex items-center justify-between">
                          <span className="font-semibold text-indigo-400">{ev.evidence_type}</span>
                          <span className="text-[10px] text-slate-500 font-mono">Phase {ev.source_phase} • {ev.role}</span>
                        </div>
                        <p className="text-slate-300 font-sans text-xs">{ev.summary}</p>
                        <div className="text-[10px] text-slate-500 break-all">
                          SHA256: <span className="text-slate-400">{ev.sha256}</span>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              )}

              {activeTab === 'raw' && (
                <pre className="bg-slate-950 p-3 rounded-lg border border-slate-800 text-[11px] font-mono text-slate-300 overflow-auto">
                  {JSON.stringify(selectedDetection, null, 2)}
                </pre>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
