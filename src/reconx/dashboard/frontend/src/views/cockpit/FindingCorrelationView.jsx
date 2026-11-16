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
  Info
} from 'lucide-react';

const API_BASE = '/api/v1';

export default function FindingCorrelationView({ activeProject }) {
  const projectId = activeProject?.id || activeProject?.target || 'default';

  // Core Data States
  const [findings, setFindings] = useState([]);
  const [totalCount, setTotalCount] = useState(0);
  const [loading, setLoading] = useState(false);
  const [stats, setStats] = useState(null);

  // Filters
  const [searchQuery, setSearchQuery] = useState('');
  const [filterState, setFilterState] = useState('');
  const [filterSeverity, setFilterSeverity] = useState('');
  const [page, setPage] = useState(0);
  const limit = 25;

  // Inspector & Detail States
  const [selectedFinding, setSelectedFinding] = useState(null);
  const [selectedRelationship, setSelectedRelationship] = useState(null);
  const [explanation, setExplanation] = useState(null);
  const [loadingExplanation, setLoadingExplanation] = useState(false);
  const [evidenceData, setEvidenceData] = useState(null);
  const [loadingEvidence, setLoadingEvidence] = useState(false);
  const [inspectorTab, setInspectorTab] = useState('relationships'); // 'relationships' | 'evidence' | 'provenance'
  const [copiedField, setCopiedField] = useState(null);

  // Import Modal States
  const [showImportModal, setShowImportModal] = useState(false);
  const [importFile, setImportFile] = useState(null);
  const [importRawText, setImportRawText] = useState('');
  const [isRawMode, setIsRawMode] = useState(false);
  const [importing, setImporting] = useState(false);
  const [importResult, setImportResult] = useState(null);
  const [importError, setImportError] = useState(null);

  // Fetch Correlation Statistics
  const fetchStats = async () => {
    try {
      const res = await fetch(`${API_BASE}/correlation/statistics?project_id=${encodeURIComponent(projectId)}`);
      if (res.ok) {
        const data = await res.json();
        setStats(data);
      }
    } catch (err) {
      console.error('Failed to fetch correlation stats:', err);
    }
  };

  // Fetch Correlated Findings List
  const fetchFindings = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      params.append('project_id', projectId);
      params.append('limit', limit.toString());
      params.append('offset', (page * limit).toString());
      if (filterState) params.append('duplicate_state', filterState);
      if (filterSeverity) params.append('severity', filterSeverity);
      if (searchQuery.trim()) params.append('search_term', searchQuery.trim());

      const res = await fetch(`${API_BASE}/findings/correlated?${params.toString()}`);
      if (res.ok) {
        const data = await res.json();
        setFindings(data.items || []);
        setTotalCount(data.total || 0);
      } else {
        setFindings([]);
        setTotalCount(0);
      }
    } catch (err) {
      console.error('Failed to fetch correlated findings:', err);
      setFindings([]);
    } finally {
      setLoading(false);
    }
  };

  // Fetch Finding Evidence
  const fetchEvidence = async (findingId) => {
    setLoadingEvidence(true);
    try {
      const res = await fetch(`${API_BASE}/findings/${encodeURIComponent(findingId)}/evidence?project_id=${encodeURIComponent(projectId)}`);
      if (res.ok) {
        const data = await res.json();
        setEvidenceData(data);
      } else {
        setEvidenceData(null);
      }
    } catch (err) {
      console.error('Failed to fetch evidence:', err);
      setEvidenceData(null);
    } finally {
      setLoadingEvidence(false);
    }
  };

  // Fetch Explanation for a Relationship
  const fetchRelationshipExplanation = async (relId) => {
    setLoadingExplanation(true);
    setExplanation(null);
    try {
      const res = await fetch(`${API_BASE}/correlation/relationships/${encodeURIComponent(relId)}/explanation`);
      if (res.ok) {
        const data = await res.json();
        setExplanation(data);
      }
    } catch (err) {
      console.error('Failed to fetch explanation:', err);
    } finally {
      setLoadingExplanation(false);
    }
  };

  // Handle Finding Selection
  const handleSelectFinding = (item) => {
    setSelectedFinding(item);
    setSelectedRelationship(null);
    setExplanation(null);
    setInspectorTab('relationships');
    fetchEvidence(item.finding.finding_id);
  };

  // Handle Relationship Select
  const handleSelectRelationship = (rel) => {
    setSelectedRelationship(rel);
    fetchRelationshipExplanation(rel.relationship_id);
  };

  // Handle Burp Report Upload
  const handleImportSubmit = async (e) => {
    e.preventDefault();
    setImporting(true);
    setImportError(null);
    setImportResult(null);

    try {
      let res;
      if (isRawMode) {
        if (!importRawText.trim()) {
          setImportError('Please enter XML or JSON finding text');
          setImporting(false);
          return;
        }
        res = await fetch(`${API_BASE}/correlation/burp`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            content: importRawText,
            project_id: projectId,
            source_id: 'manual_gui_paste',
          }),
        });
      } else {
        if (!importFile) {
          setImportError('Please select a file to upload');
          setImporting(false);
          return;
        }
        const formData = new FormData();
        formData.append('file', importFile);
        formData.append('project_id', projectId);
        res = await fetch(`${API_BASE}/correlation/burp`, {
          method: 'POST',
          body: formData,
        });
      }

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || `Upload failed with status ${res.status}`);
      }

      const result = await res.json();
      setImportResult(result);
      // Refresh list & stats
      fetchStats();
      fetchFindings();
    } catch (err) {
      setImportError(err.message || 'Import failed');
    } finally {
      setImporting(false);
    }
  };

  const copyToClipboard = (text, fieldName) => {
    navigator.clipboard.writeText(text);
    setCopiedField(fieldName);
    setTimeout(() => setCopiedField(null), 2000);
  };

  // Effects
  useEffect(() => {
    fetchStats();
    fetchFindings();
  }, [projectId, filterState, filterSeverity, page]);

  // Duplicate state badge colors
  const getDuplicateStateBadge = (state) => {
    switch (state) {
      case 'DUPLICATE_CANDIDATE':
        return <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-semibold bg-amber-500/10 text-amber-400 border border-amber-500/30"><AlertTriangle className="w-3 h-3" /> Duplicate Candidate</span>;
      case 'UNIQUE':
        return <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/30"><CheckCircle className="w-3 h-3" /> Unique</span>;
      case 'CORRELATED':
        return <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-semibold bg-blue-500/10 text-blue-400 border border-blue-500/30"><GitMerge className="w-3 h-3" /> Correlated</span>;
      case 'RELATED':
        return <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-semibold bg-indigo-500/10 text-indigo-400 border border-indigo-500/30"><GitFork className="w-3 h-3" /> Related</span>;
      default:
        return <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-semibold bg-slate-500/10 text-slate-400 border border-slate-500/30"><HelpCircle className="w-3 h-3" /> Unresolved</span>;
    }
  };

  // Severity badge colors
  const getSeverityBadge = (sev) => {
    switch (sev) {
      case 'HIGH':
        return <span className="px-2 py-0.5 rounded text-xs font-bold bg-red-500/20 text-red-400 border border-red-500/40">HIGH</span>;
      case 'MEDIUM':
        return <span className="px-2 py-0.5 rounded text-xs font-bold bg-amber-500/20 text-amber-400 border border-amber-500/40">MED</span>;
      case 'LOW':
        return <span className="px-2 py-0.5 rounded text-xs font-bold bg-blue-500/20 text-blue-400 border border-blue-500/40">LOW</span>;
      case 'INFORMATION':
      default:
        return <span className="px-2 py-0.5 rounded text-xs font-bold bg-slate-500/20 text-slate-400 border border-slate-500/40">INFO</span>;
    }
  };

  return (
    <div className="space-y-6">
      {/* Top Banner & Epistemic Invariant Guarantee */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-sm">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <GitMerge className="w-6 h-6 text-indigo-400" />
              <h1 className="text-xl font-bold text-white tracking-tight">
                Burp / Horizon Finding Correlation
              </h1>
              <span className="px-2 py-0.5 rounded-full text-[10px] font-mono font-bold bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
                Phase 164
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-1 max-w-2xl">
              Deterministic 5-level correlation linking external Burp Suite findings to Horizon HTTP History observations, endpoints, parameters, and existing internal findings without synthesizing false positives.
            </p>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={() => { setShowImportModal(true); setImportResult(null); setImportError(null); }}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-semibold shadow-sm transition"
            >
              <Upload className="w-3.5 h-3.5" />
              Import Burp Findings
            </button>
            <button
              onClick={() => { fetchStats(); fetchFindings(); }}
              disabled={loading}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-lg text-xs font-semibold border border-slate-700 transition"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
              Refresh
            </button>
          </div>
        </div>

        {/* Epistemic Invariant Badge */}
        <div className="mt-4 pt-3 border-t border-slate-800/80 flex flex-wrap items-center gap-4 text-xs text-slate-300">
          <div className="inline-flex items-center gap-1.5 font-mono text-[11px] text-amber-400 bg-amber-950/40 px-2.5 py-1 rounded border border-amber-800/50">
            <ShieldAlert className="w-3.5 h-3.5" />
            <span>Epistemic Invariant: <strong>DISCOVERED ≠ AUTHORIZED</strong></span>
          </div>
          <span className="text-slate-400">
            External findings remain unverified candidate observations until explicitly promoted through validation.
          </span>
        </div>
      </div>

      {/* KPI Metrics Cards */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
          <div className="text-[11px] text-slate-400 uppercase font-semibold flex items-center gap-1.5">
            <Layers className="w-3.5 h-3.5 text-slate-400" />
            External Findings
          </div>
          <div className="text-2xl font-bold text-white mt-1">
            {stats ? stats.total_external_findings : '—'}
          </div>
          <div className="text-[10px] text-slate-400 mt-1">Burp ingested issues</div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
          <div className="text-[11px] text-slate-400 uppercase font-semibold flex items-center gap-1.5">
            <GitMerge className="w-3.5 h-3.5 text-blue-400" />
            Correlated Findings
          </div>
          <div className="text-2xl font-bold text-blue-400 mt-1">
            {stats ? stats.total_correlated_findings : '—'}
          </div>
          <div className="text-[10px] text-slate-400 mt-1">
            {stats && stats.total_external_findings > 0
              ? `${Math.round((stats.total_correlated_findings / stats.total_external_findings) * 100)}% correlation rate`
              : 'Matched to history'}
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
          <div className="text-[11px] text-slate-400 uppercase font-semibold flex items-center gap-1.5">
            <AlertTriangle className="w-3.5 h-3.5 text-amber-400" />
            Duplicate Candidates
          </div>
          <div className="text-2xl font-bold text-amber-400 mt-1">
            {stats ? stats.duplicate_candidates_count : '—'}
          </div>
          <div className="text-[10px] text-slate-400 mt-1">Non-destructive detection</div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
          <div className="text-[11px] text-slate-400 uppercase font-semibold flex items-center gap-1.5">
            <CheckCircle className="w-3.5 h-3.5 text-emerald-400" />
            Unique Findings
          </div>
          <div className="text-2xl font-bold text-emerald-400 mt-1">
            {stats ? stats.unique_findings_count : '—'}
          </div>
          <div className="text-[10px] text-slate-400 mt-1">Novel attack surfaces</div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
          <div className="text-[11px] text-slate-400 uppercase font-semibold flex items-center gap-1.5">
            <GitFork className="w-3.5 h-3.5 text-indigo-400" />
            Relationship Edges
          </div>
          <div className="text-2xl font-bold text-indigo-400 mt-1">
            {stats ? stats.total_relationships : '—'}
          </div>
          <div className="text-[10px] text-slate-400 mt-1">5-level evidence links</div>
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2 flex-1">
          <div className="relative min-w-[220px] flex-1">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              placeholder="Search by title, path, parameter, or fingerprint..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              onKeyDown={(e) => { if (e.key === 'Enter') { setPage(0); fetchFindings(); } }}
              className="w-full bg-slate-950 border border-slate-800 rounded-lg pl-9 pr-3 py-1.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500"
            />
          </div>

          <select
            value={filterState}
            onChange={(e) => { setFilterState(e.target.value); setPage(0); }}
            className="bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1.5 text-xs text-slate-300 focus:outline-none focus:border-indigo-500"
          >
            <option value="">All Duplicate States</option>
            <option value="DUPLICATE_CANDIDATE">Duplicate Candidate</option>
            <option value="UNIQUE">Unique</option>
            <option value="CORRELATED">Correlated</option>
            <option value="RELATED">Related</option>
            <option value="UNRESOLVED">Unresolved</option>
          </select>

          <select
            value={filterSeverity}
            onChange={(e) => { setFilterSeverity(e.target.value); setPage(0); }}
            className="bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1.5 text-xs text-slate-300 focus:outline-none focus:border-indigo-500"
          >
            <option value="">All Severities</option>
            <option value="HIGH">High</option>
            <option value="MEDIUM">Medium</option>
            <option value="LOW">Low</option>
            <option value="INFORMATION">Information</option>
          </select>

          <button
            onClick={() => { setSearchQuery(''); setFilterState(''); setFilterSeverity(''); setPage(0); }}
            className="text-xs text-slate-400 hover:text-slate-200 px-2 py-1 transition"
          >
            Clear
          </button>
        </div>

        <div className="text-xs text-slate-400">
          Showing {findings.length} of {totalCount} findings
        </div>
      </div>

      {/* Main Content: Table + Side Inspector Flyout */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Findings Table */}
        <div className={`space-y-4 ${selectedFinding ? 'lg:col-span-7' : 'lg:col-span-12'}`}>
          <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-sm">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs text-slate-200">
                <thead className="bg-slate-950/80 text-slate-400 uppercase font-mono text-[10px] border-b border-slate-800">
                  <tr>
                    <th className="py-2.5 px-3">Finding</th>
                    <th className="py-2.5 px-3">Endpoint & Target</th>
                    <th className="py-2.5 px-3">Param</th>
                    <th className="py-2.5 px-3 text-center">Burp Sev</th>
                    <th className="py-2.5 px-3 text-center">State</th>
                    <th className="py-2.5 px-3 text-center">Rels</th>
                    <th className="py-2.5 px-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {findings.length === 0 ? (
                    <tr>
                      <td colSpan="7" className="py-8 text-center text-slate-500">
                        {loading ? 'Loading correlated findings...' : 'No correlated findings found. Ingest a Burp report to begin.'}
                      </td>
                    </tr>
                  ) : (
                    findings.map((cf) => {
                      const f = cf.finding;
                      const isSelected = selectedFinding?.finding.finding_id === f.finding_id;
                      return (
                        <tr
                          key={f.finding_id}
                          onClick={() => handleSelectFinding(cf)}
                          className={`cursor-pointer transition hover:bg-slate-800/40 ${
                            isSelected ? 'bg-indigo-950/30 border-l-2 border-indigo-500' : ''
                          }`}
                        >
                          <td className="py-2.5 px-3 max-w-[200px]">
                            <div className="font-semibold text-white truncate" title={f.title}>
                              {f.title}
                            </div>
                            <div className="font-mono text-[10px] text-slate-500 truncate">
                              {f.finding_id}
                            </div>
                          </td>

                          <td className="py-2.5 px-3 max-w-[180px]">
                            <div className="flex items-center gap-1 font-mono text-[11px] text-slate-300 truncate" title={`${f.method} ${f.path}`}>
                              <span className="font-bold text-indigo-400">{f.method}</span>
                              <span className="truncate">{f.path}</span>
                            </div>
                            <div className="text-[10px] text-slate-500 truncate" title={f.url}>
                              {f.host}
                            </div>
                          </td>

                          <td className="py-2.5 px-3 font-mono text-[11px] text-slate-300">
                            {f.affected_parameter ? (
                              <span className="inline-flex items-center px-1.5 py-0.5 rounded bg-slate-800 text-amber-300 text-[10px]">
                                {f.affected_parameter}
                              </span>
                            ) : (
                              <span className="text-slate-600">—</span>
                            )}
                          </td>

                          <td className="py-2.5 px-3 text-center">
                            {getSeverityBadge(f.burp_severity)}
                          </td>

                          <td className="py-2.5 px-3 text-center">
                            {getDuplicateStateBadge(cf.duplicate_state)}
                          </td>

                          <td className="py-2.5 px-3 text-center font-mono">
                            <span className="px-1.5 py-0.5 rounded-full bg-slate-800 text-slate-300 text-[10px] font-bold">
                              {cf.relationships ? cf.relationships.length : 0}
                            </span>
                          </td>

                          <td className="py-2.5 px-3 text-right">
                            <button
                              onClick={(e) => { e.stopPropagation(); handleSelectFinding(cf); }}
                              className="px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 text-[11px] font-medium transition"
                            >
                              Inspect
                            </button>
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>

            {/* Pagination footer */}
            <div className="p-3 bg-slate-950/60 border-t border-slate-800 flex items-center justify-between text-xs text-slate-400">
              <div>
                Showing Page {page + 1} ({Math.min(totalCount, (page + 1) * limit)} of {totalCount})
              </div>
              <div className="flex gap-2">
                <button
                  disabled={page === 0}
                  onClick={() => setPage(page - 1)}
                  className="px-2.5 py-1 rounded bg-slate-800 text-slate-300 disabled:opacity-40 disabled:cursor-not-allowed hover:bg-slate-700 text-xs"
                >
                  Previous
                </button>
                <button
                  disabled={(page + 1) * limit >= totalCount}
                  onClick={() => setPage(page + 1)}
                  className="px-2.5 py-1 rounded bg-slate-800 text-slate-300 disabled:opacity-40 disabled:cursor-not-allowed hover:bg-slate-700 text-xs"
                >
                  Next
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* Detail Inspector Drawer */}
        {selectedFinding && (
          <div className="lg:col-span-5 bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-4 shadow-lg sticky top-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-800">
              <div className="flex items-center gap-2">
                <Eye className="w-4 h-4 text-indigo-400" />
                <h3 className="text-sm font-bold text-white">Correlation Inspector</h3>
              </div>
              <button
                onClick={() => setSelectedFinding(null)}
                className="p-1 rounded hover:bg-slate-800 text-slate-400 hover:text-white transition"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Finding Header Card */}
            <div className="bg-slate-950 border border-slate-800 rounded-lg p-3 space-y-2">
              <div className="flex items-start justify-between gap-2">
                <h4 className="text-xs font-bold text-white leading-tight">
                  {selectedFinding.finding.title}
                </h4>
                {getSeverityBadge(selectedFinding.finding.burp_severity)}
              </div>

              <div className="font-mono text-[11px] text-slate-300 break-all">
                <span className="font-bold text-indigo-400 mr-1.5">{selectedFinding.finding.method}</span>
                {selectedFinding.finding.url}
              </div>

              <div className="grid grid-cols-2 gap-2 pt-2 border-t border-slate-800/80 text-[11px]">
                <div>
                  <span className="text-slate-500">Duplicate State: </span>
                  <span className="font-semibold text-slate-300">{selectedFinding.duplicate_state}</span>
                </div>
                <div>
                  <span className="text-slate-500">Confidence: </span>
                  <span className="font-semibold text-slate-300">{selectedFinding.finding.burp_confidence}</span>
                </div>
                <div>
                  <span className="text-slate-500">Parameter: </span>
                  <span className="font-mono text-amber-300">{selectedFinding.finding.affected_parameter || 'None'}</span>
                </div>
                <div>
                  <span className="text-slate-500">Location: </span>
                  <span className="text-slate-300">{selectedFinding.finding.parameter_location || 'N/A'}</span>
                </div>
              </div>

              {/* Provenance and Epistemic Invariant confirmation */}
              <div className="pt-2 border-t border-slate-800/80 flex items-center justify-between text-[10px]">
                <span className="text-slate-500 font-mono">
                  ID: {selectedFinding.finding.finding_id}
                </span>
                <span className="px-2 py-0.5 rounded bg-amber-950/60 text-amber-400 border border-amber-800/40 font-mono">
                  NOT_AUTHORIZED
                </span>
              </div>
            </div>

            {/* Inspector Tab Bar */}
            <div className="flex border-b border-slate-800 text-xs">
              <button
                onClick={() => setInspectorTab('relationships')}
                className={`px-3 py-1.5 font-medium transition border-b-2 ${
                  inspectorTab === 'relationships'
                    ? 'border-indigo-500 text-indigo-400 font-bold'
                    : 'border-transparent text-slate-400 hover:text-slate-200'
                }`}
              >
                Relationships ({selectedFinding.relationships ? selectedFinding.relationships.length : 0})
              </button>
              <button
                onClick={() => setInspectorTab('evidence')}
                className={`px-3 py-1.5 font-medium transition border-b-2 ${
                  inspectorTab === 'evidence'
                    ? 'border-indigo-500 text-indigo-400 font-bold'
                    : 'border-transparent text-slate-400 hover:text-slate-200'
                }`}
              >
                Evidence
              </button>
              <button
                onClick={() => setInspectorTab('provenance')}
                className={`px-3 py-1.5 font-medium transition border-b-2 ${
                  inspectorTab === 'provenance'
                    ? 'border-indigo-500 text-indigo-400 font-bold'
                    : 'border-transparent text-slate-400 hover:text-slate-200'
                }`}
              >
                Provenance
              </button>
            </div>

            {/* Tab 1: Relationships */}
            {inspectorTab === 'relationships' && (
              <div className="space-y-3">
                {selectedFinding.matched_history_id && (
                  <div className="bg-slate-950 border border-blue-900/50 rounded-lg p-2.5 text-xs space-y-1">
                    <div className="flex items-center gap-1.5 text-blue-400 font-semibold">
                      <CheckCircle className="w-3.5 h-3.5" />
                      Matched HTTP History Entry
                    </div>
                    <div className="font-mono text-[11px] text-slate-300 break-all">
                      {selectedFinding.matched_history_id}
                    </div>
                  </div>
                )}

                <div className="space-y-2">
                  <h5 className="text-[11px] uppercase font-mono text-slate-400">
                    Correlation Graph Edges
                  </h5>
                  {(!selectedFinding.relationships || selectedFinding.relationships.length === 0) ? (
                    <div className="p-3 bg-slate-950 rounded text-slate-500 text-xs text-center">
                      No correlation edges formed for this finding.
                    </div>
                  ) : (
                    selectedFinding.relationships.map((rel) => {
                      const isRelSelected = selectedRelationship?.relationship_id === rel.relationship_id;
                      return (
                        <div
                          key={rel.relationship_id}
                          onClick={() => handleSelectRelationship(rel)}
                          className={`p-2.5 rounded-lg border cursor-pointer transition text-xs space-y-1.5 ${
                            isRelSelected
                              ? 'bg-indigo-950/40 border-indigo-500'
                              : 'bg-slate-950 border-slate-800 hover:border-slate-700'
                          }`}
                        >
                          <div className="flex items-center justify-between">
                            <span className="font-semibold text-white flex items-center gap-1">
                              <GitFork className="w-3 h-3 text-indigo-400" />
                              {rel.relationship_type}
                            </span>
                            <span className="font-mono text-[10px] text-emerald-400 font-bold">
                              {Math.round(rel.confidence_score * 100)}% match
                            </span>
                          </div>

                          <div className="font-mono text-[10px] text-slate-400 break-all">
                            Target ({rel.target_entity_type}): <span className="text-slate-200">{rel.target_entity_id}</span>
                          </div>

                          <div className="flex flex-wrap gap-1 mt-1">
                            {rel.rules_triggered.map((rule, idx) => (
                              <span
                                key={idx}
                                className="px-1.5 py-0.5 bg-slate-800 text-slate-300 rounded text-[9px] font-mono"
                              >
                                {rule}
                              </span>
                            ))}
                          </div>
                        </div>
                      );
                    })
                  )}
                </div>

                {/* Explanation Panel if an edge is selected */}
                {selectedRelationship && (
                  <div className="mt-3 p-3 bg-slate-950 border border-indigo-900/60 rounded-lg space-y-2 text-xs">
                    <div className="flex items-center gap-1.5 text-indigo-300 font-semibold">
                      <Info className="w-3.5 h-3.5" />
                      Signal Explanation: {selectedRelationship.relationship_id}
                    </div>

                    {loadingExplanation ? (
                      <div className="text-slate-500 text-xs">Loading auditable explanation...</div>
                    ) : explanation ? (
                      <div className="space-y-2">
                        <p className="text-slate-300 text-[11px] leading-relaxed">
                          {explanation.summary}
                        </p>
                        {explanation.signals_matched && explanation.signals_matched.length > 0 && (
                          <div className="space-y-1">
                            <span className="text-[10px] text-slate-500 uppercase font-mono">Signals Matched:</span>
                            <ul className="list-disc list-inside text-[10px] text-slate-400 space-y-0.5">
                              {explanation.signals_matched.map((sig, idx) => (
                                <li key={idx}>{sig}</li>
                              ))}
                            </ul>
                          </div>
                        )}
                      </div>
                    ) : (
                      <div className="text-slate-500 text-xs">No explanation available.</div>
                    )}
                  </div>
                )}
              </div>
            )}

            {/* Tab 2: Raw Issue Evidence */}
            {inspectorTab === 'evidence' && (
              <div className="space-y-3">
                {loadingEvidence ? (
                  <div className="text-slate-500 text-xs">Loading evidence data...</div>
                ) : evidenceData ? (
                  <div className="space-y-3">
                    {evidenceData.evidence_text && (
                      <div>
                        <span className="text-[10px] uppercase font-mono text-slate-400">Evidence Snippet</span>
                        <pre className="mt-1 p-2 bg-slate-950 border border-slate-800 rounded font-mono text-[10px] text-amber-300 overflow-x-auto whitespace-pre-wrap">
                          {evidenceData.evidence_text}
                        </pre>
                      </div>
                    )}

                    {evidenceData.request_raw && (
                      <div>
                        <span className="text-[10px] uppercase font-mono text-slate-400">Captured Request</span>
                        <pre className="mt-1 p-2 bg-slate-950 border border-slate-800 rounded font-mono text-[10px] text-slate-300 overflow-x-auto max-h-40 whitespace-pre-wrap">
                          {evidenceData.request_raw}
                        </pre>
                      </div>
                    )}

                    {evidenceData.response_raw && (
                      <div>
                        <span className="text-[10px] uppercase font-mono text-slate-400">Captured Response</span>
                        <pre className="mt-1 p-2 bg-slate-950 border border-slate-800 rounded font-mono text-[10px] text-slate-300 overflow-x-auto max-h-40 whitespace-pre-wrap">
                          {evidenceData.response_raw}
                        </pre>
                      </div>
                    )}

                    {!evidenceData.evidence_text && !evidenceData.request_raw && !evidenceData.response_raw && (
                      <div className="text-slate-500 text-xs">No raw request/response captured for this finding.</div>
                    )}
                  </div>
                ) : (
                  <div className="text-slate-500 text-xs">Evidence details unavailable.</div>
                )}
              </div>
            )}

            {/* Tab 3: Provenance */}
            {inspectorTab === 'provenance' && (
              <div className="space-y-2 text-xs">
                <div className="p-2.5 bg-slate-950 rounded-lg border border-slate-800 space-y-1.5 font-mono text-[10px]">
                  <div>
                    <span className="text-slate-500">Source Type: </span>
                    <span className="text-indigo-400">{selectedFinding.finding.source_type}</span>
                  </div>
                  <div>
                    <span className="text-slate-500">Source ID: </span>
                    <span className="text-slate-300">{selectedFinding.finding.source_id || 'N/A'}</span>
                  </div>
                  <div>
                    <span className="text-slate-500">Observed At: </span>
                    <span className="text-slate-300">{selectedFinding.finding.observed_at}</span>
                  </div>
                  <div>
                    <span className="text-slate-500">Project: </span>
                    <span className="text-slate-300">{selectedFinding.finding.project_id}</span>
                  </div>
                  <div className="break-all">
                    <span className="text-slate-500">Deterministic Fingerprint: </span>
                    <span className="text-slate-400">{selectedFinding.finding.fingerprint}</span>
                  </div>
                </div>

                <div className="p-2.5 bg-amber-950/20 border border-amber-900/40 rounded-lg text-[11px] text-amber-300">
                  <strong>Provenance Note:</strong> This finding was supplied by an external scanner. It has not undergone autonomous verification or authorization boundary proofs in Horizon.
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Import Modal */}
      {showImportModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-xl max-w-lg w-full p-5 space-y-4 shadow-2xl">
            <div className="flex items-center justify-between pb-3 border-b border-slate-800">
              <div className="flex items-center gap-2">
                <Upload className="w-5 h-5 text-indigo-400" />
                <h3 className="text-sm font-bold text-white">Import Burp Findings</h3>
              </div>
              <button
                onClick={() => setShowImportModal(false)}
                className="p-1 rounded hover:bg-slate-800 text-slate-400 hover:text-white transition"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleImportSubmit} className="space-y-4">
              <div className="flex items-center gap-4 text-xs">
                <label className="flex items-center gap-1.5 cursor-pointer">
                  <input
                    type="radio"
                    checked={!isRawMode}
                    onChange={() => setIsRawMode(false)}
                    className="text-indigo-600 focus:ring-0"
                  />
                  <span className="text-slate-200">XML/JSON File Upload</span>
                </label>
                <label className="flex items-center gap-1.5 cursor-pointer">
                  <input
                    type="radio"
                    checked={isRawMode}
                    onChange={() => setIsRawMode(true)}
                    className="text-indigo-600 focus:ring-0"
                  />
                  <span className="text-slate-200">Paste Raw Text</span>
                </label>
              </div>

              {!isRawMode ? (
                <div>
                  <label className="block text-xs text-slate-400 mb-1">
                    Burp Export File (.xml or .json)
                  </label>
                  <input
                    type="file"
                    accept=".xml,.json,.txt"
                    onChange={(e) => setImportFile(e.target.files[0])}
                    className="w-full text-xs text-slate-300 file:mr-3 file:py-1.5 file:px-3 file:rounded file:border-0 file:text-xs file:font-semibold file:bg-slate-800 file:text-indigo-400 hover:file:bg-slate-700 bg-slate-950 border border-slate-800 rounded-lg p-2"
                  />
                </div>
              ) : (
                <div>
                  <label className="block text-xs text-slate-400 mb-1">
                    Raw Finding XML / JSON Content
                  </label>
                  <textarea
                    rows={6}
                    placeholder="Paste <issues> XML or JSON findings report..."
                    value={importRawText}
                    onChange={(e) => setImportRawText(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 font-mono text-xs text-white placeholder-slate-600 focus:outline-none focus:border-indigo-500"
                  />
                </div>
              )}

              {importError && (
                <div className="p-2.5 rounded bg-red-950/40 border border-red-800 text-red-300 text-xs">
                  {importError}
                </div>
              )}

              {importResult && (
                <div className="p-2.5 rounded bg-emerald-950/40 border border-emerald-800 text-emerald-300 text-xs space-y-1">
                  <div className="font-bold">Import and Correlation Succeeded!</div>
                  <div>Imported {importResult.imported_count} external findings into project '{importResult.project_id}'.</div>
                </div>
              )}

              <div className="flex items-center justify-end gap-2 pt-2 border-t border-slate-800">
                <button
                  type="button"
                  onClick={() => setShowImportModal(false)}
                  className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold transition"
                >
                  Close
                </button>
                <button
                  type="submit"
                  disabled={importing}
                  className="px-4 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold shadow transition disabled:opacity-50"
                >
                  {importing ? 'Processing...' : 'Start Ingest & Correlate'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
