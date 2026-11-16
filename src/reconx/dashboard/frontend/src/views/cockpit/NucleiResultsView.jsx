import React, { useState, useEffect } from 'react';
import {
  Search,
  Filter,
  RefreshCw,
  Eye,
  Layers,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Lock,
  ArrowRight,
  Database,
  Fingerprint,
  Activity,
  Code,
  Globe,
  Clock,
  ChevronRight,
  Copy,
  Server,
  Package,
  CheckCircle,
  AlertTriangle,
  XCircle,
  GitFork,
  GitMerge,
  FileText,
  HelpCircle,
  Check,
  ExternalLink,
  Upload,
  X,
  FileCode,
  Info,
  Sliders,
  Terminal,
  Zap,
  BarChart2
} from 'lucide-react';

const API_BASE = '/api/v1';

export default function NucleiResultsView({ activeProject }) {
  const projectId = activeProject?.id || activeProject?.target || 'default';

  // Core Data States
  const [results, setResults] = useState([]);
  const [totalCount, setTotalCount] = useState(0);
  const [loading, setLoading] = useState(false);
  const [stats, setStats] = useState(null);
  const [adaptivityMatrix, setAdaptivityMatrix] = useState(null);

  // Filters
  const [searchQuery, setSearchQuery] = useState('');
  const [severityFilter, setSeverityFilter] = useState('');
  const [stateFilter, setStateFilter] = useState('');
  const [classificationFilter, setClassificationFilter] = useState('');
  const [page, setPage] = useState(0);
  const limit = 25;

  // Inspector & Drawer States
  const [selectedResult, setSelectedResult] = useState(null);
  const [evidenceData, setEvidenceData] = useState(null);
  const [loadingEvidence, setLoadingEvidence] = useState(false);
  const [relationships, setRelationships] = useState([]);
  const [loadingRelationships, setLoadingRelationships] = useState(false);
  const [inspectorTab, setInspectorTab] = useState('overview'); // 'overview' | 'evidence' | 'relationships' | 'review' | 'adaptivity'
  const [copiedField, setCopiedField] = useState(null);

  // Review Form States
  const [reviewState, setReviewState] = useState('VERIFIED');
  const [reviewNotes, setReviewNotes] = useState('');
  const [horizonSeverity, setHorizonSeverity] = useState('UNASSESSED');
  const [dismissalReason, setDismissalReason] = useState('FALSE_POSITIVE');
  const [submittingReview, setSubmittingReview] = useState(false);

  // Process Job Modal States
  const [showProcessModal, setShowProcessModal] = useState(false);
  const [jobIdInput, setJobIdInput] = useState('');
  const [customArtifactPath, setCustomArtifactPath] = useState('');
  const [processingJob, setProcessingJob] = useState(false);
  const [processSummary, setProcessSummary] = useState(null);
  const [processError, setProcessError] = useState(null);

  // Load Statistics
  const fetchStats = async () => {
    try {
      const res = await fetch(`${API_BASE}/nuclei/results/statistics?project_id=${encodeURIComponent(projectId)}`);
      if (res.ok) {
        const data = await res.json();
        setStats(data);
      }
    } catch (e) {
      console.error('Failed to load stats', e);
    }
  };

  // Load Adaptivity
  const fetchAdaptivity = async (host = '') => {
    try {
      const res = await fetch(`${API_BASE}/nuclei/results/adaptivity?project_id=${encodeURIComponent(projectId)}&target_host=${encodeURIComponent(host)}`);
      if (res.ok) {
        const data = await res.json();
        setAdaptivityMatrix(data);
      }
    } catch (e) {
      console.error('Failed to load adaptivity matrix', e);
    }
  };

  // Load Results List
  const fetchResults = async () => {
    setLoading(true);
    try {
      let url;
      if (searchQuery.trim()) {
        url = `${API_BASE}/nuclei/results/search?project_id=${encodeURIComponent(projectId)}&query=${encodeURIComponent(searchQuery)}&limit=${limit}&offset=${page * limit}`;
      } else {
        const params = new URLSearchParams({
          project_id: projectId,
          limit: limit.toString(),
          offset: (page * limit).toString()
        });
        if (severityFilter) params.append('severity', severityFilter);
        if (stateFilter) params.append('verification_state', stateFilter);
        if (classificationFilter) params.append('classification', classificationFilter);
        url = `${API_BASE}/nuclei/results?${params.toString()}`;
      }

      const res = await fetch(url);
      if (res.ok) {
        const data = await res.json();
        setResults(data.results || []);
        setTotalCount(data.total || 0);
      }
    } catch (e) {
      console.error('Failed to fetch results', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStats();
    fetchAdaptivity();
  }, [projectId]);

  useEffect(() => {
    fetchResults();
  }, [projectId, page, severityFilter, stateFilter, classificationFilter, searchQuery]);

  // Select Result & Fetch Details
  const handleSelectResult = async (resItem) => {
    setSelectedResult(resItem);
    setInspectorTab('overview');
    setReviewState(resItem.verification_state || 'VERIFIED');
    setHorizonSeverity(resItem.horizon_severity || 'UNASSESSED');
    setReviewNotes('');

    // Fetch Evidence
    setLoadingEvidence(true);
    try {
      const eRes = await fetch(`${API_BASE}/nuclei/results/${encodeURIComponent(resItem.result_id)}/evidence?project_id=${encodeURIComponent(projectId)}`);
      if (eRes.ok) {
        const eData = await eRes.json();
        setEvidenceData(eData);
      } else {
        setEvidenceData(null);
      }
    } catch {
      setEvidenceData(null);
    } finally {
      setLoadingEvidence(false);
    }

    // Fetch Relationships
    setLoadingRelationships(true);
    try {
      const rRes = await fetch(`${API_BASE}/nuclei/results/${encodeURIComponent(resItem.result_id)}/relationships?project_id=${encodeURIComponent(projectId)}`);
      if (rRes.ok) {
        const rData = await rRes.json();
        setRelationships(rData || []);
      } else {
        setRelationships([]);
      }
    } catch {
      setRelationships([]);
    } finally {
      setLoadingRelationships(false);
    }
  };

  // Submit Review
  const handleSubmitReview = async () => {
    if (!selectedResult) return;
    setSubmittingReview(true);
    try {
      const payload = {
        reviewed_by: 'researcher',
        new_state: reviewState,
        notes: reviewNotes || undefined,
        horizon_severity: horizonSeverity !== 'UNASSESSED' ? horizonSeverity : undefined,
        dismissal_reason: reviewState === 'DISMISSED' ? dismissalReason : undefined
      };

      const res = await fetch(`${API_BASE}/nuclei/results/${encodeURIComponent(selectedResult.result_id)}/review?project_id=${encodeURIComponent(projectId)}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });

      if (res.ok) {
        const updated = await res.json();
        setSelectedResult(updated);
        // Refresh table and stats
        fetchResults();
        fetchStats();
      }
    } catch (e) {
      console.error('Review failed', e);
    } finally {
      setSubmittingReview(false);
    }
  };

  // Trigger Job Process
  const handleProcessJob = async () => {
    if (!jobIdInput.trim()) return;
    setProcessingJob(true);
    setProcessError(null);
    setProcessSummary(null);
    try {
      const res = await fetch(`${API_BASE}/nuclei/results/process`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          job_id: jobIdInput.trim(),
          project_id: projectId,
          artifact_path: customArtifactPath.trim() || undefined
        })
      });
      if (res.ok) {
        const summary = await res.json();
        setProcessSummary(summary);
        fetchResults();
        fetchStats();
        fetchAdaptivity();
      } else {
        const err = await res.json();
        setProcessError(err.detail || 'Processing failed');
      }
    } catch (e) {
      setProcessError(e.message);
    } finally {
      setProcessingJob(false);
    }
  };

  const copyToClipboard = (text, field) => {
    navigator.clipboard.writeText(text);
    setCopiedField(field);
    setTimeout(() => setCopiedField(null), 1800);
  };

  const getSeverityBadge = (sev) => {
    const s = (sev || 'info').toLowerCase();
    const map = {
      critical: 'bg-purple-950/80 text-purple-400 border-purple-800',
      high: 'bg-red-950/80 text-red-400 border-red-800',
      medium: 'bg-yellow-950/80 text-yellow-400 border-yellow-800',
      low: 'bg-blue-950/80 text-blue-400 border-blue-800',
      info: 'bg-zinc-800 text-zinc-300 border-zinc-700'
    };
    return (
      <span className={`px-2 py-0.5 rounded text-xs font-semibold uppercase tracking-wider border ${map[s] || map.info}`}>
        {sev}
      </span>
    );
  };

  const getStateBadge = (st) => {
    const map = {
      REPORTED: 'bg-zinc-800 text-zinc-300 border-zinc-700',
      CORRELATED: 'bg-cyan-950/80 text-cyan-400 border-cyan-800',
      VERIFIED: 'bg-emerald-950/80 text-emerald-400 border-emerald-800',
      DISMISSED: 'bg-zinc-900 text-zinc-500 border-zinc-800 line-through',
      REVIEW_REQUIRED: 'bg-amber-950/80 text-amber-400 border-amber-800'
    };
    return (
      <span className={`px-2 py-0.5 rounded text-xs font-medium border ${map[st] || map.REPORTED}`}>
        {st}
      </span>
    );
  };

  return (
    <div className="flex flex-col h-full bg-zinc-950 text-zinc-100 overflow-hidden font-sans">
      {/* Top Banner / Header */}
      <div className="px-6 py-4 border-b border-zinc-800 bg-zinc-900/50 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center space-x-3">
          <div className="p-2 bg-cyan-950/60 border border-cyan-700/50 rounded-lg text-cyan-400">
            <Zap className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <h1 className="text-lg font-bold text-zinc-100 tracking-tight">Nuclei Result Intelligence & Correlation</h1>
              <span className="px-2 py-0.5 text-xs font-mono font-medium bg-cyan-950 text-cyan-300 border border-cyan-800 rounded">
                Phase 166
              </span>
            </div>
            <p className="text-xs text-zinc-400 mt-0.5">
              Structured JSONL digestion, deterministic deduplication, and 5-level finding correlation
            </p>
          </div>
        </div>

        <div className="flex items-center space-x-3">
          <div className="flex items-center space-x-1.5 px-3 py-1 bg-amber-950/40 border border-amber-800/60 rounded text-amber-400 text-xs">
            <ShieldAlert className="w-3.5 h-3.5" />
            <span className="font-semibold">INVARIANT:</span>
            <span className="text-zinc-300">REPORTED ≠ VERIFIED</span>
          </div>

          <button
            onClick={() => setShowProcessModal(true)}
            className="flex items-center space-x-2 px-3 py-1.5 bg-cyan-600 hover:bg-cyan-500 text-white rounded text-xs font-medium transition"
          >
            <Upload className="w-3.5 h-3.5" />
            <span>Process Scan Job</span>
          </button>

          <button
            onClick={() => { fetchResults(); fetchStats(); fetchAdaptivity(); }}
            className="p-1.5 bg-zinc-800 hover:bg-zinc-700 text-zinc-300 rounded transition"
            title="Refresh Intelligence Data"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {/* Metrics Ribbon */}
      <div className="grid grid-cols-2 md:grid-cols-6 border-b border-zinc-800 bg-zinc-900/30 text-xs divide-x divide-zinc-800">
        <div className="p-3 flex flex-col">
          <span className="text-zinc-500 uppercase tracking-wider font-semibold">Total Findings</span>
          <span className="text-lg font-bold text-zinc-200 mt-0.5">{stats?.total_results ?? 0}</span>
        </div>
        <div className="p-3 flex flex-col">
          <span className="text-zinc-500 uppercase tracking-wider font-semibold">Total Observations</span>
          <span className="text-lg font-bold text-cyan-400 mt-0.5">{stats?.total_observations ?? 0}</span>
        </div>
        <div className="p-3 flex flex-col">
          <span className="text-zinc-500 uppercase tracking-wider font-semibold">Security Findings</span>
          <span className="text-lg font-bold text-amber-400 mt-0.5">
            {stats?.classification_counts?.POTENTIAL_SECURITY_FINDING ?? 0}
          </span>
        </div>
        <div className="p-3 flex flex-col">
          <span className="text-zinc-500 uppercase tracking-wider font-semibold">Correlated</span>
          <span className="text-lg font-bold text-indigo-400 mt-0.5">{stats?.state_counts?.CORRELATED ?? 0}</span>
        </div>
        <div className="p-3 flex flex-col">
          <span className="text-zinc-500 uppercase tracking-wider font-semibold">Verified</span>
          <span className="text-lg font-bold text-emerald-400 mt-0.5">{stats?.state_counts?.VERIFIED ?? 0}</span>
        </div>
        <div className="p-3 flex flex-col">
          <span className="text-zinc-500 uppercase tracking-wider font-semibold">Dismissed</span>
          <span className="text-lg font-bold text-zinc-500 mt-0.5">{stats?.state_counts?.DISMISSED ?? 0}</span>
        </div>
      </div>

      {/* Filter / Search Bar */}
      <div className="p-3 border-b border-zinc-800 bg-zinc-950 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center space-x-2 flex-1 max-w-md">
          <div className="relative w-full">
            <Search className="w-4 h-4 text-zinc-500 absolute left-3 top-2.5" />
            <input
              type="text"
              placeholder="Search findings, templates, endpoints, tags..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full bg-zinc-900 border border-zinc-800 rounded pl-9 pr-3 py-1.5 text-xs text-zinc-200 placeholder-zinc-500 focus:outline-none focus:border-cyan-600"
            />
          </div>
        </div>

        <div className="flex items-center space-x-2">
          <Filter className="w-3.5 h-3.5 text-zinc-500" />
          <select
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
            className="bg-zinc-900 border border-zinc-800 rounded px-2.5 py-1.5 text-xs text-zinc-300 focus:outline-none focus:border-cyan-600"
          >
            <option value="">All Severities</option>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
            <option value="info">Info</option>
          </select>

          <select
            value={stateFilter}
            onChange={(e) => setStateFilter(e.target.value)}
            className="bg-zinc-900 border border-zinc-800 rounded px-2.5 py-1.5 text-xs text-zinc-300 focus:outline-none focus:border-cyan-600"
          >
            <option value="">All States</option>
            <option value="REPORTED">REPORTED</option>
            <option value="CORRELATED">CORRELATED</option>
            <option value="VERIFIED">VERIFIED</option>
            <option value="REVIEW_REQUIRED">REVIEW_REQUIRED</option>
            <option value="DISMISSED">DISMISSED</option>
          </select>

          <select
            value={classificationFilter}
            onChange={(e) => setClassificationFilter(e.target.value)}
            className="bg-zinc-900 border border-zinc-800 rounded px-2.5 py-1.5 text-xs text-zinc-300 focus:outline-none focus:border-cyan-600"
          >
            <option value="">All Classifications</option>
            <option value="POTENTIAL_SECURITY_FINDING">Security Findings</option>
            <option value="INFORMATIONAL_RESULT">Informational / Noise</option>
            <option value="DUPLICATE_CANDIDATE">Duplicate Candidate</option>
          </select>
        </div>
      </div>

      {/* Main Content Area: Split Table + Drawer */}
      <div className="flex-1 flex overflow-hidden">
        {/* Findings Table */}
        <div className={`flex-1 flex flex-col overflow-hidden border-r border-zinc-800 transition-all duration-200`}>
          <div className="flex-1 overflow-auto">
            {loading ? (
              <div className="p-8 text-center text-zinc-500 flex flex-col items-center justify-center">
                <RefreshCw className="w-6 h-6 animate-spin mb-2" />
                <p>Loading findings intelligence...</p>
              </div>
            ) : results.length === 0 ? (
              <div className="p-12 text-center text-zinc-500">
                <Package className="w-8 h-8 mx-auto mb-2 text-zinc-600" />
                <p className="font-semibold text-zinc-400">No Nuclei Findings Ingested</p>
                <p className="text-xs text-zinc-500 mt-1">Run a scan job or click "Process Scan Job" to normalize JSONL outputs.</p>
              </div>
            ) : (
              <table className="w-full text-left text-xs border-collapse">
                <thead className="bg-zinc-900/80 sticky top-0 border-b border-zinc-800 text-zinc-400 uppercase tracking-wider font-semibold">
                  <tr>
                    <th className="py-2.5 px-4">Severity</th>
                    <th className="py-2.5 px-4">Template</th>
                    <th className="py-2.5 px-4">Target Endpoint</th>
                    <th className="py-2.5 px-4">Classification</th>
                    <th className="py-2.5 px-4">State</th>
                    <th className="py-2.5 px-4 text-center">Obs</th>
                    <th className="py-2.5 px-4 text-center">Edges</th>
                    <th className="py-2.5 px-4 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-zinc-800/60 font-mono">
                  {results.map((r) => {
                    const isSelected = selectedResult?.result_id === r.result_id;
                    return (
                      <tr
                        key={r.result_id}
                        onClick={() => handleSelectResult(r)}
                        className={`cursor-pointer hover:bg-zinc-900/60 transition ${
                          isSelected ? 'bg-zinc-900 border-l-2 border-cyan-500' : ''
                        }`}
                      >
                        <td className="py-2.5 px-4 whitespace-nowrap">
                          {getSeverityBadge(r.nuclei_severity)}
                        </td>
                        <td className="py-2.5 px-4">
                          <div className="font-bold text-zinc-200">{r.template.name}</div>
                          <div className="text-xs text-zinc-500 font-normal">{r.template.template_id}</div>
                        </td>
                        <td className="py-2.5 px-4 text-zinc-300 max-w-xs truncate" title={r.target.normalized_endpoint}>
                          {r.target.normalized_endpoint}
                        </td>
                        <td className="py-2.5 px-4 whitespace-nowrap">
                          <span className="text-[11px] text-zinc-400 font-sans">
                            {r.classification.replace(/_/g, ' ')}
                          </span>
                        </td>
                        <td className="py-2.5 px-4 whitespace-nowrap">
                          {getStateBadge(r.verification_state)}
                        </td>
                        <td className="py-2.5 px-4 text-center font-bold text-cyan-400">
                          {r.observation_count}
                        </td>
                        <td className="py-2.5 px-4 text-center">
                          {r.relationships.length > 0 ? (
                            <span className="px-1.5 py-0.5 rounded text-[10px] bg-indigo-950 text-indigo-300 border border-indigo-800">
                              {r.relationships.length}
                            </span>
                          ) : (
                            <span className="text-zinc-600">-</span>
                          )}
                        </td>
                        <td className="py-2.5 px-4 text-right">
                          <button
                            onClick={(e) => { e.stopPropagation(); handleSelectResult(r); }}
                            className="text-cyan-400 hover:text-cyan-300 font-sans text-xs underline"
                          >
                            Inspect
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            )}
          </div>

          {/* Pagination Footer */}
          <div className="px-4 py-2 border-t border-zinc-800 bg-zinc-900/50 flex items-center justify-between text-xs text-zinc-400 font-sans">
            <div>
              Showing {results.length} of {totalCount} findings
            </div>
            <div className="flex items-center space-x-2">
              <button
                disabled={page === 0}
                onClick={() => setPage(page - 1)}
                className="px-2.5 py-1 bg-zinc-800 disabled:opacity-40 rounded text-zinc-300 hover:bg-zinc-700"
              >
                Previous
              </button>
              <span>Page {page + 1}</span>
              <button
                disabled={(page + 1) * limit >= totalCount}
                onClick={() => setPage(page + 1)}
                className="px-2.5 py-1 bg-zinc-800 disabled:opacity-40 rounded text-zinc-300 hover:bg-zinc-700"
              >
                Next
              </button>
            </div>
          </div>
        </div>

        {/* Detail Inspector Drawer */}
        {selectedResult && (
          <div className="w-[480px] bg-zinc-900/90 flex flex-col border-l border-zinc-800 overflow-hidden font-sans">
            {/* Drawer Header */}
            <div className="p-4 border-b border-zinc-800 flex items-start justify-between bg-zinc-900">
              <div className="flex-1 mr-2">
                <div className="flex items-center space-x-2">
                  {getSeverityBadge(selectedResult.nuclei_severity)}
                  {getStateBadge(selectedResult.verification_state)}
                </div>
                <h2 className="text-sm font-bold text-zinc-100 mt-1.5 leading-snug">
                  {selectedResult.template.name}
                </h2>
                <div className="text-xs text-zinc-400 font-mono mt-0.5">{selectedResult.result_id}</div>
              </div>
              <button
                onClick={() => setSelectedResult(null)}
                className="p-1 hover:bg-zinc-800 rounded text-zinc-400 hover:text-zinc-200"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Inspector Navigation Tabs */}
            <div className="flex border-b border-zinc-800 text-xs bg-zinc-950 font-medium">
              {[
                { id: 'overview', label: 'Overview' },
                { id: 'evidence', label: 'Evidence' },
                { id: 'relationships', label: `Edges (${selectedResult.relationships.length})` },
                { id: 'review', label: 'Review' },
                { id: 'adaptivity', label: 'Adaptivity' }
              ].map((tab) => (
                <button
                  key={tab.id}
                  onClick={() => setInspectorTab(tab.id)}
                  className={`flex-1 py-2 text-center border-b-2 transition ${
                    inspectorTab === tab.id
                      ? 'border-cyan-500 text-cyan-400 bg-zinc-900/50'
                      : 'border-transparent text-zinc-400 hover:text-zinc-200'
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>

            {/* Tab Contents */}
            <div className="flex-1 overflow-auto p-4 text-xs space-y-4">
              {/* TAB 1: OVERVIEW */}
              {inspectorTab === 'overview' && (
                <div className="space-y-4">
                  {/* Target Endpoint Box */}
                  <div className="p-3 bg-zinc-950 border border-zinc-800 rounded space-y-1.5">
                    <span className="text-[10px] uppercase font-bold text-zinc-500">Target Endpoint</span>
                    <div className="text-zinc-200 font-mono break-all text-xs">
                      {selectedResult.target.normalized_endpoint}
                    </div>
                    <div className="flex items-center space-x-3 text-[11px] text-zinc-400 pt-1 border-t border-zinc-800/80 font-mono">
                      <span>Host: {selectedResult.target.host}</span>
                      <span>Port: {selectedResult.target.port}</span>
                      {selectedResult.target.ip && <span>IP: {selectedResult.target.ip}</span>}
                    </div>
                  </div>

                  {/* Template Metadata Box */}
                  <div className="p-3 bg-zinc-950 border border-zinc-800 rounded space-y-2">
                    <span className="text-[10px] uppercase font-bold text-zinc-500">Template Specifications</span>
                    <div className="space-y-1">
                      <div className="flex justify-between">
                        <span className="text-zinc-400">Template ID:</span>
                        <span className="font-mono text-zinc-200">{selectedResult.template.template_id}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-zinc-400">Template Authors:</span>
                        <span className="text-zinc-300">{selectedResult.template.author?.join(', ') || 'N/A'}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-zinc-400">Template Path:</span>
                        <span className="font-mono text-zinc-300 truncate max-w-[240px]" title={selectedResult.template.template_path}>
                          {selectedResult.template.template_path || 'Embedded'}
                        </span>
                      </div>
                    </div>

                    {selectedResult.template.description && (
                      <div className="pt-2 border-t border-zinc-800/80 text-zinc-300 leading-relaxed">
                        {selectedResult.template.description}
                      </div>
                    )}

                    {selectedResult.template.tags?.length > 0 && (
                      <div className="flex flex-wrap gap-1 pt-2">
                        {selectedResult.template.tags.map((t) => (
                          <span key={t} className="px-1.5 py-0.5 bg-zinc-800 text-zinc-300 rounded text-[10px] font-mono">
                            #{t}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>

                  {/* Fingerprint & Provenance */}
                  <div className="p-3 bg-zinc-950 border border-zinc-800 rounded space-y-2">
                    <span className="text-[10px] uppercase font-bold text-zinc-500">Provenance & Integrity</span>
                    <div className="space-y-1 text-zinc-300">
                      <div className="flex items-center justify-between">
                        <span className="text-zinc-400">SHA-256 Fingerprint:</span>
                        <button
                          onClick={() => copyToClipboard(selectedResult.fingerprint, 'fp')}
                          className="font-mono text-[11px] text-cyan-400 hover:underline flex items-center space-x-1"
                        >
                          <span>{selectedResult.fingerprint.slice(0, 16)}...</span>
                          <Copy className="w-3 h-3" />
                        </button>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-zinc-400">Scan Job ID:</span>
                        <span className="font-mono text-zinc-200">{selectedResult.job_id}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-zinc-400">Raw Line Number:</span>
                        <span className="font-mono text-zinc-200">Line {selectedResult.raw_line_number}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-zinc-400">First Observed:</span>
                        <span className="text-zinc-300">{new Date(selectedResult.first_seen).toLocaleString()}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-zinc-400">Last Observed:</span>
                        <span className="text-zinc-300">{new Date(selectedResult.last_seen).toLocaleString()}</span>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* TAB 2: EVIDENCE */}
              {inspectorTab === 'evidence' && (
                <div className="space-y-4">
                  {loadingEvidence ? (
                    <div className="p-6 text-center text-zinc-500">
                      <RefreshCw className="w-5 h-5 animate-spin mx-auto mb-1" />
                      <span>Loading evidence...</span>
                    </div>
                  ) : !evidenceData ? (
                    <div className="p-8 text-center text-zinc-500 border border-dashed border-zinc-800 rounded">
                      <FileCode className="w-6 h-6 mx-auto mb-2 text-zinc-600" />
                      <p>No captured HTTP evidence available for this result.</p>
                    </div>
                  ) : (
                    <div className="space-y-3">
                      {evidenceData.is_partial && (
                        <div className="p-2.5 bg-amber-950/40 border border-amber-800/80 rounded text-amber-300 text-[11px] flex items-center space-x-2">
                          <AlertTriangle className="w-4 h-4 shrink-0" />
                          <span>Partial capture: Evidence exceeded resource guards or was truncated.</span>
                        </div>
                      )}

                      {/* Extracted Values */}
                      {evidenceData.extracted_results?.length > 0 && (
                        <div className="p-3 bg-zinc-950 border border-zinc-800 rounded space-y-1">
                          <span className="text-[10px] uppercase font-bold text-zinc-500">Extracted Matches</span>
                          <div className="flex flex-wrap gap-1 mt-1">
                            {evidenceData.extracted_results.map((val, idx) => (
                              <span key={idx} className="px-2 py-0.5 bg-emerald-950 border border-emerald-800 text-emerald-300 rounded font-mono text-[11px]">
                                {val}
                              </span>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* HTTP Request */}
                      {evidenceData.request && (
                        <div className="border border-zinc-800 rounded overflow-hidden">
                          <div className="px-3 py-1.5 bg-zinc-900 border-b border-zinc-800 flex items-center justify-between text-zinc-400">
                            <span className="font-semibold text-[11px]">HTTP Request Capture</span>
                            <button
                              onClick={() => copyToClipboard(evidenceData.request, 'req')}
                              className="text-xs text-cyan-400 hover:text-cyan-300 flex items-center space-x-1"
                            >
                              <span>{copiedField === 'req' ? 'Copied' : 'Copy'}</span>
                              <Copy className="w-3 h-3" />
                            </button>
                          </div>
                          <pre className="p-3 bg-zinc-950 text-zinc-300 font-mono text-[11px] overflow-x-auto whitespace-pre-wrap max-h-56">
                            {evidenceData.request}
                          </pre>
                        </div>
                      )}

                      {/* HTTP Response */}
                      {evidenceData.response && (
                        <div className="border border-zinc-800 rounded overflow-hidden">
                          <div className="px-3 py-1.5 bg-zinc-900 border-b border-zinc-800 flex items-center justify-between text-zinc-400">
                            <span className="font-semibold text-[11px]">HTTP Response Capture</span>
                            <button
                              onClick={() => copyToClipboard(evidenceData.response, 'resp')}
                              className="text-xs text-cyan-400 hover:text-cyan-300 flex items-center space-x-1"
                            >
                              <span>{copiedField === 'resp' ? 'Copied' : 'Copy'}</span>
                              <Copy className="w-3 h-3" />
                            </button>
                          </div>
                          <pre className="p-3 bg-zinc-950 text-zinc-300 font-mono text-[11px] overflow-x-auto whitespace-pre-wrap max-h-56">
                            {evidenceData.response}
                          </pre>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}

              {/* TAB 3: RELATIONSHIPS */}
              {inspectorTab === 'relationships' && (
                <div className="space-y-3">
                  {loadingRelationships ? (
                    <div className="p-6 text-center text-zinc-500">
                      <RefreshCw className="w-5 h-5 animate-spin mx-auto mb-1" />
                      <span>Loading correlation edges...</span>
                    </div>
                  ) : relationships.length === 0 ? (
                    <div className="p-8 text-center text-zinc-500 border border-dashed border-zinc-800 rounded">
                      <GitFork className="w-6 h-6 mx-auto mb-2 text-zinc-600" />
                      <p>No correlation edges formed.</p>
                      <p className="text-[11px] text-zinc-600 mt-1">Result did not match HTTP history entries or pre-existing findings.</p>
                    </div>
                  ) : (
                    relationships.map((rel) => (
                      <div key={rel.relationship_id} className="p-3 bg-zinc-950 border border-zinc-800 rounded space-y-2">
                        <div className="flex items-center justify-between">
                          <span className="px-2 py-0.5 bg-indigo-950 border border-indigo-800 text-indigo-300 font-bold rounded text-[10px]">
                            {rel.relationship_type}
                          </span>
                          <span className="font-mono text-zinc-400 text-[11px]">
                            Confidence: <b className="text-cyan-400">{(rel.confidence * 100).toFixed(0)}%</b>
                          </span>
                        </div>
                        <div className="text-zinc-300">
                          <span className="text-zinc-500">Target:</span> {rel.target_entity_type} → <span className="font-mono text-zinc-200">{rel.target_entity_id}</span>
                        </div>
                        <div className="p-2 bg-zinc-900 border border-zinc-800/80 rounded text-zinc-300 text-[11px] leading-relaxed">
                          {rel.explanation?.rationale}
                        </div>
                      </div>
                    ))
                  )}
                </div>
              )}

              {/* TAB 4: REVIEW & WORKFLOW */}
              {inspectorTab === 'review' && (
                <div className="space-y-4">
                  <div className="p-3 bg-zinc-950 border border-zinc-800 rounded space-y-3">
                    <span className="text-[10px] uppercase font-bold text-zinc-400">Perform Researcher Review</span>

                    <div className="space-y-1">
                      <label className="text-zinc-400">Verification State</label>
                      <select
                        value={reviewState}
                        onChange={(e) => setReviewState(e.target.value)}
                        className="w-full bg-zinc-900 border border-zinc-800 rounded p-1.5 text-zinc-200"
                      >
                        <option value="VERIFIED">VERIFIED (Confirmed Finding)</option>
                        <option value="REVIEW_REQUIRED">REVIEW_REQUIRED (Needs Deep Inspection)</option>
                        <option value="DISMISSED">DISMISSED (False Positive / Out of Scope)</option>
                      </select>
                    </div>

                    {reviewState === 'DISMISSED' && (
                      <div className="space-y-1">
                        <label className="text-zinc-400">Dismissal Reason</label>
                        <select
                          value={dismissalReason}
                          onChange={(e) => setDismissalReason(e.target.value)}
                          className="w-full bg-zinc-900 border border-zinc-800 rounded p-1.5 text-zinc-200"
                        >
                          <option value="FALSE_POSITIVE">FALSE_POSITIVE</option>
                          <option value="NOT_RELEVANT">NOT_RELEVANT</option>
                          <option value="DUPLICATE">DUPLICATE</option>
                          <option value="EXPECTED_BEHAVIOR">EXPECTED_BEHAVIOR</option>
                          <option value="OUT_OF_SCOPE">OUT_OF_SCOPE</option>
                        </select>
                      </div>
                    )}

                    <div className="space-y-1">
                      <label className="text-zinc-400">Independent Horizon Assessment</label>
                      <select
                        value={horizonSeverity}
                        onChange={(e) => setHorizonSeverity(e.target.value)}
                        className="w-full bg-zinc-900 border border-zinc-800 rounded p-1.5 text-zinc-200"
                      >
                        <option value="UNASSESSED">UNASSESSED</option>
                        <option value="INFORMATIONAL">INFORMATIONAL</option>
                        <option value="LOW">LOW</option>
                        <option value="MEDIUM">MEDIUM</option>
                        <option value="HIGH">HIGH</option>
                        <option value="CRITICAL">CRITICAL</option>
                      </select>
                    </div>

                    <div className="space-y-1">
                      <label className="text-zinc-400">Review Notes & Rationale</label>
                      <textarea
                        rows={3}
                        value={reviewNotes}
                        onChange={(e) => setReviewNotes(e.target.value)}
                        placeholder="Add investigation observations, reproduction steps, or false-positive rationale..."
                        className="w-full bg-zinc-900 border border-zinc-800 rounded p-2 text-zinc-200 placeholder-zinc-600 focus:outline-none focus:border-cyan-600"
                      />
                    </div>

                    <button
                      onClick={handleSubmitReview}
                      disabled={submittingReview}
                      className="w-full py-1.5 bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 text-white rounded font-medium transition"
                    >
                      {submittingReview ? 'Submitting Review...' : 'Save Audit Decision'}
                    </button>
                  </div>

                  {/* Review Audit History */}
                  {selectedResult.reviews?.length > 0 && (
                    <div className="space-y-2">
                      <span className="text-[10px] uppercase font-bold text-zinc-500">Audit History</span>
                      {selectedResult.reviews.map((rev) => (
                        <div key={rev.review_id} className="p-2.5 bg-zinc-950 border border-zinc-800 rounded space-y-1 text-[11px]">
                          <div className="flex justify-between font-mono text-zinc-400">
                            <span>{rev.reviewed_by}</span>
                            <span>{new Date(rev.reviewed_at).toLocaleTimeString()}</span>
                          </div>
                          <div className="text-zinc-200">
                            {rev.previous_state} → <b className="text-cyan-400">{rev.new_state}</b>
                          </div>
                          {rev.notes && <div className="text-zinc-400 italic">"{rev.notes}"</div>}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* TAB 5: ADAPTIVITY */}
              {inspectorTab === 'adaptivity' && (
                <div className="space-y-3">
                  <div className="p-3 bg-zinc-950 border border-zinc-800 rounded space-y-2">
                    <span className="text-[10px] uppercase font-bold text-cyan-400">Phase 167 Adaptivity Matrix</span>
                    <div className="space-y-1 text-zinc-300">
                      <div className="flex justify-between">
                        <span>Target Host:</span>
                        <span className="font-mono text-zinc-200">{adaptivityMatrix?.target_host || selectedResult.target.host}</span>
                      </div>
                      <div className="flex justify-between">
                        <span>Findings Density:</span>
                        <span className="font-mono text-emerald-400">{adaptivityMatrix?.findings_density ?? 0}</span>
                      </div>
                      <div className="flex justify-between">
                        <span>Templates Evaluated:</span>
                        <span className="font-mono text-zinc-200">{adaptivityMatrix?.template_coverage?.length ?? 0}</span>
                      </div>
                      <div className="flex justify-between">
                        <span>High-Yield Templates:</span>
                        <span className="font-mono text-cyan-400">{adaptivityMatrix?.successful_templates?.length ?? 0}</span>
                      </div>
                      <div className="flex justify-between">
                        <span>Total Target Observations:</span>
                        <span className="font-mono text-zinc-200">{adaptivityMatrix?.total_observations ?? 0}</span>
                      </div>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Process Scan Job Modal */}
      {showProcessModal && (
        <div className="fixed inset-0 bg-black/75 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-zinc-900 border border-zinc-800 rounded-lg max-w-md w-full p-5 space-y-4 shadow-xl">
            <div className="flex items-center justify-between pb-3 border-b border-zinc-800">
              <h3 className="font-bold text-zinc-100 flex items-center space-x-2">
                <Upload className="w-4 h-4 text-cyan-400" />
                <span>Process Nuclei Scan Job</span>
              </h3>
              <button onClick={() => setShowProcessModal(false)} className="text-zinc-500 hover:text-zinc-300">
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div className="space-y-1">
                <label className="text-zinc-400 font-medium">Scan Job ID *</label>
                <input
                  type="text"
                  placeholder="e.g. nuc_job_837264a9"
                  value={jobIdInput}
                  onChange={(e) => setJobIdInput(e.target.value)}
                  className="w-full bg-zinc-950 border border-zinc-800 rounded p-2 text-zinc-200 focus:outline-none focus:border-cyan-600 font-mono"
                />
              </div>

              <div className="space-y-1">
                <label className="text-zinc-400 font-medium">Custom Artifact Path (Optional)</label>
                <input
                  type="text"
                  placeholder=".horizon/artifacts/nuclei/.../output.jsonl"
                  value={customArtifactPath}
                  onChange={(e) => setCustomArtifactPath(e.target.value)}
                  className="w-full bg-zinc-950 border border-zinc-800 rounded p-2 text-zinc-200 focus:outline-none focus:border-cyan-600 font-mono"
                />
              </div>

              {processError && (
                <div className="p-2.5 bg-red-950/50 border border-red-800 rounded text-red-300">
                  {processError}
                </div>
              )}

              {processSummary && (
                <div className="p-2.5 bg-emerald-950/50 border border-emerald-800 rounded text-emerald-300 space-y-1">
                  <div className="font-bold">Scan Processed Successfully!</div>
                  <div>Lines Read: {processSummary.total_lines_read} | Valid: {processSummary.valid_records} | Dups: {processSummary.duplicate_records}</div>
                </div>
              )}
            </div>

            <div className="flex items-center justify-end space-x-2 pt-3 border-t border-zinc-800">
              <button
                onClick={() => setShowProcessModal(false)}
                className="px-3 py-1.5 bg-zinc-800 hover:bg-zinc-700 text-zinc-300 rounded text-xs"
              >
                Close
              </button>
              <button
                onClick={handleProcessJob}
                disabled={processingJob || !jobIdInput.trim()}
                className="px-4 py-1.5 bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 text-white rounded text-xs font-medium"
              >
                {processingJob ? 'Processing...' : 'Start Ingestion'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
