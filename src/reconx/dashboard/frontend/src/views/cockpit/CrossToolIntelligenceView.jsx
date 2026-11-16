import React, { useState, useEffect } from 'react';
import {
  Activity,
  AlertOctagon,
  AlertTriangle,
  ArrowRight,
  Check,
  CheckCircle,
  ChevronDown,
  ChevronRight,
  Clock,
  Code,
  Copy,
  Cpu,
  Database,
  Eye,
  FileText,
  Filter,
  Fingerprint,
  GitBranch,
  GitCommit,
  Globe,
  Info,
  Layers,
  Link,
  Lock,
  Package,
  Play,
  RefreshCw,
  Search,
  Server,
  Share2,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Sliders,
  Sparkles,
  StopCircle,
  Tag,
  Target,
  Terminal,
  Upload,
  X,
  XCircle,
  Zap,
} from 'lucide-react';

const API_BASE = '/api/v1';

export default function CrossToolIntelligenceView({ activeProject }) {
  const projectId = activeProject?.id || activeProject?.target || 'default';

  // Sub-tabs: 'entities' | 'observations' | 'evidence' | 'conflicts' | 'timeline' | 'graph' | 'ingest'
  const [subTab, setSubTab] = useState('entities');

  // Stats
  const [stats, setStats] = useState(null);
  const [loadingStats, setLoadingStats] = useState(false);

  // Entities
  const [entities, setEntities] = useState([]);
  const [loadingEntities, setLoadingEntities] = useState(false);
  const [entityTypeFilter, setEntityTypeFilter] = useState('');
  const [toolFilter, setToolFilter] = useState('');
  const [searchEntity, setSearchEntity] = useState('');
  const [selectedEntity, setSelectedEntity] = useState(null);
  const [entityDetails, setEntityDetails] = useState(null);
  const [loadingEntityDetails, setLoadingEntityDetails] = useState(false);

  // Observations
  const [observations, setObservations] = useState([]);
  const [loadingObservations, setLoadingObservations] = useState(false);
  const [obsToolFilter, setObsToolFilter] = useState('');

  // Conflicts
  const [conflicts, setConflicts] = useState([]);
  const [loadingConflicts, setLoadingConflicts] = useState(false);
  const [conflictStatusFilter, setConflictStatusFilter] = useState('OPEN');
  const [selectedConflict, setSelectedConflict] = useState(null);
  const [conflictResolutionStrategy, setConflictResolutionStrategy] = useState('ACCEPT_A');
  const [conflictNotes, setConflictNotes] = useState('');
  const [resolvingConflict, setResolvingConflict] = useState(false);

  // Timeline
  const [timeline, setTimeline] = useState([]);
  const [loadingTimeline, setLoadingTimeline] = useState(false);

  // Graph
  const [graphData, setGraphData] = useState(null);
  const [loadingGraph, setLoadingGraph] = useState(false);

  // Quick Ingestion
  const [ingestPayload, setIngestPayload] = useState('');
  const [ingestTool, setIngestTool] = useState('nuclei');
  const [ingestExecId, setIngestExecId] = useState('');
  const [ingesting, setIngesting] = useState(false);
  const [ingestResult, setIngestResult] = useState(null);
  const [ingestError, setIngestError] = useState(null);

  // Merge / Action Modals
  const [showMergeModal, setShowMergeModal] = useState(false);
  const [mergePrimaryId, setMergePrimaryId] = useState('');
  const [mergeSecondaryId, setMergeSecondaryId] = useState('');
  const [mergeRationale, setMergeRationale] = useState('');
  const [merging, setMerging] = useState(false);

  // Notification Toast
  const [toastMsg, setToastMsg] = useState(null);

  const showToast = (msg) => {
    setToastMsg(msg);
    setTimeout(() => setToastMsg(null), 3500);
  };

  // -------------------------------------------------------------
  // Data Fetching
  // -------------------------------------------------------------
  const fetchStats = async () => {
    setLoadingStats(true);
    try {
      const res = await fetch(`${API_BASE}/cross-tool/statistics?project_id=${encodeURIComponent(projectId)}`);
      if (res.ok) {
        const data = await res.json();
        setStats(data);
      }
    } catch (e) {
      console.error('Failed fetching stats:', e);
    } finally {
      setLoadingStats(false);
    }
  };

  const fetchEntities = async () => {
    setLoadingEntities(true);
    try {
      let url = `${API_BASE}/cross-tool/entities?project_id=${encodeURIComponent(projectId)}&limit=100`;
      if (entityTypeFilter) url += `&entity_type=${encodeURIComponent(entityTypeFilter)}`;
      if (toolFilter) url += `&tool=${encodeURIComponent(toolFilter)}`;
      const res = await fetch(url);
      if (res.ok) {
        const data = await res.json();
        setEntities(data);
      }
    } catch (e) {
      console.error('Failed fetching entities:', e);
    } finally {
      setLoadingEntities(false);
    }
  };

  const fetchEntityDetails = async (id) => {
    setLoadingEntityDetails(true);
    try {
      const res = await fetch(`${API_BASE}/cross-tool/entities/${encodeURIComponent(id)}`);
      if (res.ok) {
        const data = await res.json();
        setEntityDetails(data);
      }
    } catch (e) {
      console.error('Failed fetching entity details:', e);
    } finally {
      setLoadingEntityDetails(false);
    }
  };

  const fetchObservations = async () => {
    setLoadingObservations(true);
    try {
      let url = `${API_BASE}/cross-tool/observations?project_id=${encodeURIComponent(projectId)}&limit=200`;
      if (obsToolFilter) url += `&tool=${encodeURIComponent(obsToolFilter)}`;
      const res = await fetch(url);
      if (res.ok) {
        const data = await res.json();
        setObservations(data);
      }
    } catch (e) {
      console.error('Failed fetching observations:', e);
    } finally {
      setLoadingObservations(false);
    }
  };

  const fetchConflicts = async () => {
    setLoadingConflicts(true);
    try {
      let url = `${API_BASE}/cross-tool/conflicts?project_id=${encodeURIComponent(projectId)}&limit=100`;
      if (conflictStatusFilter) url += `&status=${encodeURIComponent(conflictStatusFilter)}`;
      const res = await fetch(url);
      if (res.ok) {
        const data = await res.json();
        setConflicts(data);
      }
    } catch (e) {
      console.error('Failed fetching conflicts:', e);
    } finally {
      setLoadingConflicts(false);
    }
  };

  const fetchTimeline = async () => {
    setLoadingTimeline(true);
    try {
      const res = await fetch(`${API_BASE}/cross-tool/timeline?project_id=${encodeURIComponent(projectId)}&limit=100`);
      if (res.ok) {
        const data = await res.json();
        setTimeline(data);
      }
    } catch (e) {
      console.error('Failed fetching timeline:', e);
    } finally {
      setLoadingTimeline(false);
    }
  };

  const fetchGraph = async () => {
    setLoadingGraph(true);
    try {
      const res = await fetch(`${API_BASE}/cross-tool/graph?project_id=${encodeURIComponent(projectId)}`);
      if (res.ok) {
        const data = await res.json();
        setGraphData(data);
      }
    } catch (e) {
      console.error('Failed fetching graph:', e);
    } finally {
      setLoadingGraph(false);
    }
  };

  useEffect(() => {
    fetchStats();
    if (subTab === 'entities') fetchEntities();
    if (subTab === 'observations') fetchObservations();
    if (subTab === 'conflicts') fetchConflicts();
    if (subTab === 'timeline') fetchTimeline();
    if (subTab === 'graph') fetchGraph();
  }, [projectId, subTab, entityTypeFilter, toolFilter, obsToolFilter, conflictStatusFilter]);

  // Ingest Handler
  const handleIngest = async () => {
    if (!ingestPayload.trim()) return;
    setIngesting(true);
    setIngestError(null);
    setIngestResult(null);

    let parsedData = ingestPayload;
    try {
      parsedData = JSON.parse(ingestPayload);
    } catch (e) {
      parsedData = ingestPayload;
    }

    try {
      const res = await fetch(`${API_BASE}/cross-tool/ingest`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          raw_data: parsedData,
          hint_tool: ingestTool,
          execution_id: ingestExecId || undefined,
          project_id: projectId,
        }),
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Ingestion failed');
      }

      const data = await res.json();
      setIngestResult(data);
      showToast(`Ingestion completed: ${data.observations_created} observations created`);
      fetchStats();
      fetchEntities();
    } catch (err) {
      setIngestError(err.message);
    } finally {
      setIngesting(false);
    }
  };

  // Conflict Resolution Handler
  const handleResolveConflict = async () => {
    if (!selectedConflict) return;
    setResolvingConflict(true);
    try {
      const res = await fetch(`${API_BASE}/cross-tool/conflicts/${encodeURIComponent(selectedConflict.conflict_id)}/resolve`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          strategy: conflictResolutionStrategy,
          resolved_by: 'researcher',
          notes: conflictNotes,
        }),
      });

      if (res.ok) {
        showToast(`Conflict ${selectedConflict.conflict_id} resolved!`);
        setSelectedConflict(null);
        fetchConflicts();
        fetchStats();
      }
    } catch (e) {
      console.error('Failed to resolve conflict:', e);
    } finally {
      setResolvingConflict(false);
    }
  };

  // Merge Handler
  const handleMergeEntities = async () => {
    if (!mergePrimaryId || !mergeSecondaryId || !mergeRationale) return;
    setMerging(true);
    try {
      const res = await fetch(`${API_BASE}/cross-tool/corrections/merge`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          primary_id: mergePrimaryId,
          secondary_id: mergeSecondaryId,
          rationale: mergeRationale,
          performed_by: 'researcher',
        }),
      });

      if (res.ok) {
        showToast('Entities successfully merged!');
        setShowMergeModal(false);
        setMergePrimaryId('');
        setMergeSecondaryId('');
        setMergeRationale('');
        fetchEntities();
        fetchStats();
      }
    } catch (e) {
      console.error('Merge failed:', e);
    } finally {
      setMerging(false);
    }
  };

  // Confirm Entity Handler
  const handleConfirmEntity = async (entityId) => {
    try {
      const res = await fetch(`${API_BASE}/cross-tool/corrections/confirm`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          entity_id: entityId,
          rationale: 'Confirmed by researcher via Cockpit',
          performed_by: 'researcher',
        }),
      });
      if (res.ok) {
        showToast(`Entity ${entityId} verified!`);
        fetchEntities();
        if (selectedEntity) fetchEntityDetails(selectedEntity.entity_id);
      }
    } catch (e) {
      console.error('Confirm failed:', e);
    }
  };

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 overflow-y-auto">
      {/* Toast Notification */}
      {toastMsg && (
        <div className="fixed bottom-6 right-6 z-50 bg-emerald-600 text-white px-4 py-3 rounded-lg shadow-xl flex items-center space-x-2 border border-emerald-400">
          <CheckCircle className="w-5 h-5" />
          <span className="text-sm font-medium">{toastMsg}</span>
        </div>
      )}

      {/* Header Banner */}
      <div className="border-b border-slate-800 bg-slate-900/60 p-6">
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
          <div>
            <div className="flex items-center space-x-3">
              <div className="p-2 bg-indigo-500/10 rounded-lg border border-indigo-500/30">
                <Share2 className="w-6 h-6 text-indigo-400" />
              </div>
              <div>
                <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-2">
                  Cross-Tool Intelligence & Unification
                  <span className="text-xs px-2 py-0.5 rounded-full bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
                    Phase 168
                  </span>
                </h1>
                <p className="text-sm text-slate-400 mt-1">
                  Harmonizing Nuclei, Burp Suite, httpx, Katana, Nmap, Subfinder, and FFUF into a unified research graph.
                </p>
              </div>
            </div>
          </div>

          {/* Epistemic Invariant Alert Badge */}
          <div className="flex items-center bg-amber-950/40 border border-amber-600/40 rounded-lg px-4 py-2 text-xs text-amber-300">
            <ShieldAlert className="w-4 h-4 mr-2 text-amber-400 flex-shrink-0" />
            <span>
              <strong>Epistemic Invariant:</strong> DISCOVERED ≠ AUTHORIZED. External tool ingestion never silently expands target authorization.
            </span>
          </div>
        </div>

        {/* KPI Summary Cards */}
        {stats && (
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4 mt-6">
            <div className="bg-slate-800/40 border border-slate-700/60 rounded-lg p-3">
              <span className="text-xs text-slate-400 font-medium">Canonical Entities</span>
              <div className="text-xl font-bold text-white mt-1">{stats.total_entities || 0}</div>
            </div>
            <div className="bg-slate-800/40 border border-slate-700/60 rounded-lg p-3">
              <span className="text-xs text-slate-400 font-medium">Tool Observations</span>
              <div className="text-xl font-bold text-sky-400 mt-1">{stats.total_observations || 0}</div>
            </div>
            <div className="bg-slate-800/40 border border-slate-700/60 rounded-lg p-3">
              <span className="text-xs text-slate-400 font-medium">Correlations</span>
              <div className="text-xl font-bold text-indigo-400 mt-1">{stats.total_correlations || 0}</div>
            </div>
            <div className="bg-slate-800/40 border border-slate-700/60 rounded-lg p-3">
              <span className="text-xs text-slate-400 font-medium">Contradictions</span>
              <div className="text-xl font-bold text-rose-400 mt-1 flex items-center gap-1.5">
                {stats.open_conflicts || 0}
                <span className="text-xs text-slate-400 font-normal">open</span>
              </div>
            </div>
            <div className="bg-slate-800/40 border border-slate-700/60 rounded-lg p-3">
              <span className="text-xs text-slate-400 font-medium">Active Tools</span>
              <div className="text-xl font-bold text-emerald-400 mt-1">
                {stats.tools_active?.length || 0}
              </div>
            </div>
            <div className="bg-slate-800/40 border border-slate-700/60 rounded-lg p-3">
              <span className="text-xs text-slate-400 font-medium">Scope Status</span>
              <div className="text-xs font-semibold text-amber-400 mt-1.5">
                {stats.scope_authorization?.authorized_entities || 0} auth / {stats.scope_authorization?.unauthorized_entities || 0} unauth
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Navigation Sub-Tabs */}
      <div className="border-b border-slate-800 bg-slate-900/30 px-6 flex space-x-1">
        {[
          { id: 'entities', label: 'Canonical Entities', icon: Database },
          { id: 'observations', label: 'Observations', icon: Eye },
          { id: 'conflicts', label: 'Contradictions & Conflicts', icon: AlertTriangle },
          { id: 'timeline', label: 'Research Timeline', icon: Clock },
          { id: 'graph', label: 'Topological Graph', icon: Share2 },
          { id: 'ingest', label: 'Ingest Studio', icon: Upload },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = subTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setSubTab(tab.id)}
              className={`flex items-center space-x-2 py-3 px-4 text-sm font-medium border-b-2 transition-colors ${
                isActive
                  ? 'border-indigo-500 text-indigo-400 bg-indigo-500/10'
                  : 'border-transparent text-slate-400 hover:text-slate-200 hover:bg-slate-800/40'
              }`}
            >
              <Icon className="w-4 h-4" />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* Tab Contents */}
      <div className="flex-1 p-6">
        {/* ------------------------------------------------------------- */}
        {/* 1. CANONICAL ENTITIES TAB */}
        {/* ------------------------------------------------------------- */}
        {subTab === 'entities' && (
          <div className="space-y-4">
            {/* Filter Bar */}
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 bg-slate-900/50 p-4 rounded-lg border border-slate-800">
              <div className="flex flex-wrap items-center gap-3">
                <div className="relative">
                  <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                  <input
                    type="text"
                    placeholder="Search canonical entities..."
                    value={searchEntity}
                    onChange={(e) => setSearchEntity(e.target.value)}
                    className="bg-slate-800 text-sm rounded-lg pl-9 pr-3 py-1.5 border border-slate-700 text-white placeholder-slate-400 focus:outline-none focus:border-indigo-500 w-64"
                  />
                </div>
                <select
                  value={entityTypeFilter}
                  onChange={(e) => setEntityTypeFilter(e.target.value)}
                  className="bg-slate-800 text-sm rounded-lg px-3 py-1.5 border border-slate-700 text-white focus:outline-none focus:border-indigo-500"
                >
                  <option value="">All Entity Types</option>
                  <option value="HOST">Host</option>
                  <option value="ENDPOINT">Endpoint</option>
                  <option value="PARAMETER">Parameter</option>
                  <option value="PORT">Port</option>
                  <option value="TECHNOLOGY">Technology</option>
                  <option value="FINDING">Finding</option>
                </select>
                <select
                  value={toolFilter}
                  onChange={(e) => setToolFilter(e.target.value)}
                  className="bg-slate-800 text-sm rounded-lg px-3 py-1.5 border border-slate-700 text-white focus:outline-none focus:border-indigo-500"
                >
                  <option value="">All Provenance Tools</option>
                  <option value="nuclei">Nuclei</option>
                  <option value="burp">Burp Suite</option>
                  <option value="httpx">httpx</option>
                  <option value="katana">Katana</option>
                  <option value="nmap">Nmap</option>
                  <option value="subfinder">Subfinder / DNSx</option>
                  <option value="ffuf">FFUF</option>
                </select>
              </div>

              <div className="flex items-center gap-2">
                <button
                  onClick={() => setShowMergeModal(true)}
                  className="flex items-center space-x-1.5 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 border border-slate-700 rounded-lg text-xs font-medium text-slate-200"
                >
                  <GitBranch className="w-3.5 h-3.5 text-indigo-400" />
                  <span>Manual Merge</span>
                </button>
                <button
                  onClick={fetchEntities}
                  className="p-1.5 bg-slate-800 hover:bg-slate-700 border border-slate-700 rounded-lg text-slate-300"
                  title="Refresh"
                >
                  <RefreshCw className={`w-4 h-4 ${loadingEntities ? 'animate-spin' : ''}`} />
                </button>
              </div>
            </div>

            {/* Entities Table */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <div className="lg:col-span-2 bg-slate-900/40 rounded-lg border border-slate-800 overflow-hidden">
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm text-slate-300">
                    <thead className="bg-slate-800/60 text-xs font-semibold uppercase text-slate-400 border-b border-slate-700">
                      <tr>
                        <th className="px-4 py-3">Type</th>
                        <th className="px-4 py-3">Display Name</th>
                        <th className="px-4 py-3">Provenance Tools</th>
                        <th className="px-4 py-3">Auth / Scope</th>
                        <th className="px-4 py-3 text-right">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800">
                      {entities
                        .filter((e) =>
                          searchEntity
                            ? e.display_name.toLowerCase().includes(searchEntity.toLowerCase()) ||
                              e.canonical_key.toLowerCase().includes(searchEntity.toLowerCase())
                            : true
                        )
                        .map((ent) => {
                          const isSelected = selectedEntity?.entity_id === ent.entity_id;
                          return (
                            <tr
                              key={ent.entity_id}
                              onClick={() => {
                                setSelectedEntity(ent);
                                fetchEntityDetails(ent.entity_id);
                              }}
                              className={`cursor-pointer transition-colors ${
                                isSelected ? 'bg-indigo-950/30' : 'hover:bg-slate-800/30'
                              }`}
                            >
                              <td className="px-4 py-3 font-mono text-xs text-indigo-400">
                                {ent.entity_type}
                              </td>
                              <td className="px-4 py-3">
                                <div className="font-medium text-white">{ent.display_name}</div>
                                <div className="text-xs text-slate-400 truncate max-w-xs">{ent.canonical_key}</div>
                              </td>
                              <td className="px-4 py-3">
                                <div className="flex flex-wrap gap-1">
                                  {ent.provenance_tools.map((t) => (
                                    <span
                                      key={t}
                                      className="px-1.5 py-0.5 rounded bg-slate-800 border border-slate-700 text-xs text-slate-300 font-mono"
                                    >
                                      {t}
                                    </span>
                                  ))}
                                </div>
                              </td>
                              <td className="px-4 py-3">
                                <span
                                  className={`inline-block px-2 py-0.5 rounded text-xs font-medium border ${
                                    ent.is_authorized
                                      ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30'
                                      : 'bg-amber-500/10 text-amber-400 border-amber-500/30'
                                  }`}
                                >
                                  {ent.is_authorized ? 'Authorized' : 'Unauth (Discovered)'}
                                </span>
                              </td>
                              <td className="px-4 py-3 text-right">
                                <button
                                  onClick={(ev) => {
                                    ev.stopPropagation();
                                    handleConfirmEntity(ent.entity_id);
                                  }}
                                  className="text-xs text-indigo-400 hover:text-indigo-300 font-medium"
                                >
                                  Verify
                                </button>
                              </td>
                            </tr>
                          );
                        })}
                      {entities.length === 0 && !loadingEntities && (
                        <tr>
                          <td colSpan={5} className="text-center py-8 text-slate-400">
                            No canonical entities found. Try ingesting tool outputs.
                          </td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Entity Detail Drawer */}
              <div className="bg-slate-900/60 rounded-lg border border-slate-800 p-5 space-y-4">
                {selectedEntity ? (
                  <>
                    <div className="border-b border-slate-800 pb-3">
                      <div className="text-xs font-semibold uppercase text-indigo-400">{selectedEntity.entity_type}</div>
                      <h3 className="text-lg font-bold text-white mt-1">{selectedEntity.display_name}</h3>
                      <p className="text-xs font-mono text-slate-400 mt-1 break-all">{selectedEntity.canonical_key}</p>
                    </div>

                    <div className="space-y-3 text-xs">
                      <div>
                        <span className="text-slate-400 font-medium">Status:</span>{' '}
                        <span className="font-semibold text-emerald-400">{selectedEntity.status}</span>
                      </div>
                      <div>
                        <span className="text-slate-400 font-medium">Authorization:</span>{' '}
                        <span className={selectedEntity.is_authorized ? 'text-emerald-400' : 'text-amber-400'}>
                          {selectedEntity.is_authorized ? 'AUTHORIZED' : 'UNAUTHORIZED (DISCOVERED != AUTHORIZED)'}
                        </span>
                      </div>
                      <div>
                        <span className="text-slate-400 font-medium">First Seen:</span>{' '}
                        <span className="text-slate-300">{selectedEntity.first_seen}</span>
                      </div>
                      <div>
                        <span className="text-slate-400 font-medium">Provenance Tools:</span>{' '}
                        <span className="text-slate-300">{selectedEntity.provenance_tools.join(', ')}</span>
                      </div>
                      {selectedEntity.aliases?.length > 0 && (
                        <div>
                          <span className="text-slate-400 font-medium">Aliases:</span>{' '}
                          <div className="mt-1 space-y-1">
                            {selectedEntity.aliases.map((al, idx) => (
                              <div key={idx} className="p-1 rounded bg-slate-800 font-mono text-[11px] text-slate-300">
                                {al}
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>

                    {/* Evidence Bundle */}
                    {entityDetails?.evidence_bundle && (
                      <div className="mt-4 pt-3 border-t border-slate-800">
                        <div className="text-xs font-semibold text-white flex items-center justify-between">
                          <span>Evidence Bundle</span>
                          <span className="text-indigo-400">
                            {entityDetails.evidence_bundle.source_count} independent sources
                          </span>
                        </div>
                        <div className="mt-2 p-2 bg-slate-800/60 rounded border border-slate-700/60 text-[11px] space-y-1 font-mono text-slate-400">
                          <div>Hash: {entityDetails.evidence_bundle.integrity_hash?.slice(0, 16)}...</div>
                          <div>Confidence: {entityDetails.evidence_bundle.confidence}</div>
                          <div>Items: {entityDetails.evidence_bundle.evidence_items?.length || 0}</div>
                        </div>
                      </div>
                    )}

                    {/* Observations count */}
                    {entityDetails?.observations && (
                      <div className="mt-4 pt-3 border-t border-slate-800">
                        <div className="text-xs font-semibold text-white mb-2">
                          Linked Observations ({entityDetails.observations.length})
                        </div>
                        <div className="max-h-48 overflow-y-auto space-y-1.5">
                          {entityDetails.observations.map((obs) => (
                            <div key={obs.observation_id} className="p-2 bg-slate-800/40 rounded border border-slate-800 text-[11px]">
                              <div className="flex justify-between text-indigo-400 font-semibold">
                                <span>{obs.source_tool}</span>
                                <span>{obs.observation_type}</span>
                              </div>
                              <div className="text-slate-400 mt-0.5 truncate">{obs.observation_id}</div>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </>
                ) : (
                  <div className="text-center py-16 text-slate-500 text-xs">
                    Select a canonical entity to inspect its detailed evidence, observations, and relationships.
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* ------------------------------------------------------------- */}
        {/* 2. OBSERVATIONS TAB */}
        {/* ------------------------------------------------------------- */}
        {subTab === 'observations' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between bg-slate-900/50 p-4 rounded-lg border border-slate-800">
              <div className="flex items-center gap-3">
                <select
                  value={obsToolFilter}
                  onChange={(e) => setObsToolFilter(e.target.value)}
                  className="bg-slate-800 text-sm rounded-lg px-3 py-1.5 border border-slate-700 text-white focus:outline-none focus:border-indigo-500"
                >
                  <option value="">All Tools</option>
                  <option value="nuclei">Nuclei</option>
                  <option value="burp">Burp Suite</option>
                  <option value="httpx">httpx</option>
                  <option value="katana">Katana</option>
                  <option value="nmap">Nmap</option>
                  <option value="subfinder">Subfinder</option>
                  <option value="ffuf">FFUF</option>
                </select>
              </div>
              <button
                onClick={fetchObservations}
                className="p-1.5 bg-slate-800 hover:bg-slate-700 border border-slate-700 rounded-lg text-slate-300"
              >
                <RefreshCw className={`w-4 h-4 ${loadingObservations ? 'animate-spin' : ''}`} />
              </button>
            </div>

            <div className="bg-slate-900/40 rounded-lg border border-slate-800 overflow-x-auto">
              <table className="w-full text-left text-sm text-slate-300">
                <thead className="bg-slate-800/60 text-xs font-semibold uppercase text-slate-400 border-b border-slate-700">
                  <tr>
                    <th className="px-4 py-3">Tool</th>
                    <th className="px-4 py-3">Type</th>
                    <th className="px-4 py-3">Value / Detail</th>
                    <th className="px-4 py-3">Execution ID</th>
                    <th className="px-4 py-3">Observed At</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {observations.map((o) => (
                    <tr key={o.observation_id} className="hover:bg-slate-800/30">
                      <td className="px-4 py-3 font-semibold text-xs text-indigo-400 font-mono">
                        {o.source_tool}
                      </td>
                      <td className="px-4 py-3 text-xs font-medium text-slate-200">
                        {o.observation_type}
                      </td>
                      <td className="px-4 py-3 text-xs font-mono text-slate-300 max-w-md truncate">
                        {typeof o.value === 'object' ? JSON.stringify(o.value) : String(o.value)}
                      </td>
                      <td className="px-4 py-3 text-xs font-mono text-slate-400">
                        {o.source_execution_id}
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-400">
                        {new Date(o.observed_at).toLocaleString()}
                      </td>
                    </tr>
                  ))}
                  {observations.length === 0 && !loadingObservations && (
                    <tr>
                      <td colSpan={5} className="text-center py-8 text-slate-400">
                        No observations found.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* ------------------------------------------------------------- */}
        {/* 3. CONFLICTS & CONTRADICTIONS TAB */}
        {/* ------------------------------------------------------------- */}
        {subTab === 'conflicts' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between bg-slate-900/50 p-4 rounded-lg border border-slate-800">
              <div className="flex items-center gap-3">
                <select
                  value={conflictStatusFilter}
                  onChange={(e) => setConflictStatusFilter(e.target.value)}
                  className="bg-slate-800 text-sm rounded-lg px-3 py-1.5 border border-slate-700 text-white focus:outline-none focus:border-indigo-500"
                >
                  <option value="OPEN">Open Conflicts</option>
                  <option value="RESOLVED">Resolved</option>
                  <option value="DISMISSED">Dismissed</option>
                  <option value="">All</option>
                </select>
              </div>
              <button
                onClick={fetchConflicts}
                className="p-1.5 bg-slate-800 hover:bg-slate-700 border border-slate-700 rounded-lg text-slate-300"
              >
                <RefreshCw className={`w-4 h-4 ${loadingConflicts ? 'animate-spin' : ''}`} />
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {conflicts.map((conf) => (
                <div
                  key={conf.conflict_id}
                  className="p-4 bg-slate-900/60 rounded-lg border border-rose-900/40 hover:border-rose-700/60 transition-colors space-y-3"
                >
                  <div className="flex items-start justify-between">
                    <div>
                      <span className="text-xs font-semibold px-2 py-0.5 rounded bg-rose-950 text-rose-300 border border-rose-800">
                        {conf.conflict_type}
                      </span>
                      <h4 className="text-sm font-bold text-white mt-2">{conf.description}</h4>
                    </div>
                    <span
                      className={`text-xs font-bold px-2 py-0.5 rounded ${
                        conf.status === 'OPEN' ? 'bg-amber-500/20 text-amber-300' : 'bg-emerald-500/20 text-emerald-300'
                      }`}
                    >
                      {conf.status}
                    </span>
                  </div>

                  <div className="text-xs text-slate-400 flex items-center justify-between">
                    <span>
                      Tools: <strong className="text-slate-200">{conf.tool_a}</strong> vs{' '}
                      <strong className="text-slate-200">{conf.tool_b}</strong>
                    </span>
                    <span>Entity: {conf.entity_id}</span>
                  </div>

                  {conf.status === 'OPEN' && (
                    <div className="pt-2 border-t border-slate-800 flex items-center justify-end gap-2">
                      <button
                        onClick={() => setSelectedConflict(conf)}
                        className="px-3 py-1 bg-indigo-600 hover:bg-indigo-500 text-white rounded text-xs font-medium"
                      >
                        Resolve Contradiction
                      </button>
                    </div>
                  )}
                  {conf.status === 'RESOLVED' && (
                    <div className="text-xs text-emerald-400 bg-emerald-950/20 p-2 rounded border border-emerald-900/40">
                      Resolved via <strong>{conf.resolution}</strong> by {conf.resolved_by}: {conf.resolution_notes}
                    </div>
                  )}
                </div>
              ))}
              {conflicts.length === 0 && !loadingConflicts && (
                <div className="col-span-2 text-center py-12 text-slate-400">
                  No observation contradictions detected.
                </div>
              )}
            </div>
          </div>
        )}

        {/* ------------------------------------------------------------- */}
        {/* 4. RESEARCH TIMELINE TAB */}
        {/* ------------------------------------------------------------- */}
        {subTab === 'timeline' && (
          <div className="space-y-4">
            <div className="flex justify-between items-center bg-slate-900/50 p-4 rounded-lg border border-slate-800">
              <span className="text-sm text-slate-400">
                Chronological sequence of discoveries across external security tools.
              </span>
              <button
                onClick={fetchTimeline}
                className="p-1.5 bg-slate-800 hover:bg-slate-700 border border-slate-700 rounded-lg text-slate-300"
              >
                <RefreshCw className={`w-4 h-4 ${loadingTimeline ? 'animate-spin' : ''}`} />
              </button>
            </div>

            <div className="relative pl-6 space-y-6 before:absolute before:left-2 before:top-2 before:bottom-2 before:w-0.5 before:bg-slate-800">
              {timeline.map((evt) => (
                <div key={evt.event_id} className="relative group">
                  <div className="absolute -left-6 top-1 w-3 h-3 rounded-full bg-indigo-500 border-2 border-slate-950" />
                  <div className="bg-slate-900/60 p-4 rounded-lg border border-slate-800 hover:border-slate-700 transition-colors">
                    <div className="flex items-center justify-between text-xs text-slate-400">
                      <span className="font-semibold text-indigo-400 uppercase font-mono">{evt.source_tool}</span>
                      <span>{new Date(evt.timestamp).toLocaleString()}</span>
                    </div>
                    <div className="text-sm font-medium text-white mt-1">{evt.description}</div>
                    <div className="text-xs text-slate-500 mt-1 font-mono">Event: {evt.event_type}</div>
                  </div>
                </div>
              ))}
              {timeline.length === 0 && !loadingTimeline && (
                <div className="text-center py-12 text-slate-400">No timeline events recorded yet.</div>
              )}
            </div>
          </div>
        )}

        {/* ------------------------------------------------------------- */}
        {/* 5. TOPOLOGICAL GRAPH TAB */}
        {/* ------------------------------------------------------------- */}
        {subTab === 'graph' && (
          <div className="space-y-4">
            <div className="flex justify-between items-center bg-slate-900/50 p-4 rounded-lg border border-slate-800">
              <span className="text-sm text-slate-400">
                Directed topological graph connecting Targets, Hosts, Ports, Endpoints, and Findings.
              </span>
              <button
                onClick={fetchGraph}
                className="p-1.5 bg-slate-800 hover:bg-slate-700 border border-slate-700 rounded-lg text-slate-300"
              >
                <RefreshCw className={`w-4 h-4 ${loadingGraph ? 'animate-spin' : ''}`} />
              </button>
            </div>

            {graphData && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Node Summary */}
                <div className="bg-slate-900/40 p-4 rounded-lg border border-slate-800 space-y-3">
                  <h4 className="text-sm font-bold text-white flex items-center gap-2">
                    <Database className="w-4 h-4 text-indigo-400" />
                    Graph Nodes ({graphData.total_nodes})
                  </h4>
                  <div className="max-h-96 overflow-y-auto space-y-2">
                    {graphData.nodes?.map((node) => (
                      <div key={node.id} className="p-2.5 bg-slate-800/40 rounded border border-slate-800 text-xs flex justify-between items-center">
                        <div>
                          <div className="font-semibold text-white">{node.label}</div>
                          <div className="text-[11px] text-slate-400 font-mono">{node.type}</div>
                        </div>
                        <div className="flex gap-1">
                          {node.tools?.map((t) => (
                            <span key={t} className="px-1.5 py-0.5 rounded bg-slate-800 text-[10px] text-slate-300 font-mono">
                              {t}
                            </span>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Edges Summary */}
                <div className="bg-slate-900/40 p-4 rounded-lg border border-slate-800 space-y-3">
                  <h4 className="text-sm font-bold text-white flex items-center gap-2">
                    <Share2 className="w-4 h-4 text-emerald-400" />
                    Directed Edges ({graphData.total_edges})
                  </h4>
                  <div className="max-h-96 overflow-y-auto space-y-2">
                    {graphData.links?.map((link) => (
                      <div key={link.id} className="p-2.5 bg-slate-800/40 rounded border border-slate-800 text-xs space-y-1">
                        <div className="flex items-center justify-between font-mono text-[11px] text-emerald-400">
                          <span>{link.type}</span>
                          <span className="text-slate-400">{link.tool}</span>
                        </div>
                        <div className="flex items-center gap-2 text-slate-300 font-mono text-[11px]">
                          <span className="truncate max-w-[120px]">{link.source}</span>
                          <ArrowRight className="w-3 h-3 text-slate-500" />
                          <span className="truncate max-w-[120px]">{link.target}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* ------------------------------------------------------------- */}
        {/* 6. INGEST STUDIO TAB */}
        {/* ------------------------------------------------------------- */}
        {subTab === 'ingest' && (
          <div className="max-w-4xl mx-auto space-y-6">
            <div className="bg-slate-900/60 p-6 rounded-lg border border-slate-800 space-y-4">
              <div>
                <h3 className="text-base font-bold text-white flex items-center gap-2">
                  <Upload className="w-5 h-5 text-indigo-400" />
                  Direct External Tool Result Ingestion
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  Paste raw output or export JSON/JSONL/XML from any supported security tool to automatically normalize, resolve entities, detect conflicts, and synthesize evidence.
                </p>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Source Tool Hint</label>
                  <select
                    value={ingestTool}
                    onChange={(e) => setIngestTool(e.target.value)}
                    className="w-full bg-slate-800 text-sm rounded-lg px-3 py-2 border border-slate-700 text-white focus:outline-none focus:border-indigo-500"
                  >
                    <option value="nuclei">Nuclei (-jsonl output)</option>
                    <option value="burp">Burp Suite (XML / JSON export)</option>
                    <option value="httpx">httpx (-json output)</option>
                    <option value="katana">Katana (-jsonl output)</option>
                    <option value="nmap">Nmap (XML / Greppable)</option>
                    <option value="subfinder">Subfinder / DNSx (JSONL or host list)</option>
                    <option value="ffuf">FFUF (-o json output)</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Execution / Scan ID (Optional)</label>
                  <input
                    type="text"
                    placeholder="e.g. exec_scan_2026_09_27"
                    value={ingestExecId}
                    onChange={(e) => setIngestExecId(e.target.value)}
                    className="w-full bg-slate-800 text-sm rounded-lg px-3 py-2 border border-slate-700 text-white focus:outline-none focus:border-indigo-500 placeholder-slate-500"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">Raw Payload Content</label>
                <textarea
                  rows={10}
                  value={ingestPayload}
                  onChange={(e) => setIngestPayload(e.target.value)}
                  placeholder="Paste raw output JSON lines, XML export, or target list..."
                  className="w-full bg-slate-950 font-mono text-xs rounded-lg p-3 border border-slate-800 text-slate-200 focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div className="flex justify-end">
                <button
                  onClick={handleIngest}
                  disabled={ingesting || !ingestPayload.trim()}
                  className="flex items-center space-x-2 px-5 py-2.5 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded-lg text-sm font-semibold transition-colors"
                >
                  {ingesting ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
                  <span>{ingesting ? 'Harmonizing & Ingesting...' : 'Ingest & Unify Intelligence'}</span>
                </button>
              </div>

              {ingestResult && (
                <div className="p-4 bg-emerald-950/30 border border-emerald-500/40 rounded-lg text-xs space-y-2">
                  <div className="font-bold text-emerald-400 flex items-center gap-1.5">
                    <CheckCircle className="w-4 h-4" />
                    Ingestion Run Completed: {ingestResult.run_id}
                  </div>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-2 text-slate-300">
                    <div>Records Parsed: <strong>{ingestResult.records_parsed}</strong></div>
                    <div>Entities Created: <strong>{ingestResult.entities_created}</strong></div>
                    <div>Entities Matched: <strong>{ingestResult.entities_matched}</strong></div>
                    <div>Observations: <strong>{ingestResult.observations_created}</strong></div>
                  </div>
                </div>
              )}

              {ingestError && (
                <div className="p-4 bg-rose-950/30 border border-rose-500/40 rounded-lg text-xs text-rose-300 flex items-center gap-2">
                  <AlertOctagon className="w-4 h-4 text-rose-400" />
                  <span>{ingestError}</span>
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* ------------------------------------------------------------- */}
      {/* Resolve Conflict Modal */}
      {/* ------------------------------------------------------------- */}
      {selectedConflict && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-xl max-w-lg w-full p-6 space-y-4 shadow-2xl">
            <div className="flex justify-between items-start">
              <div>
                <span className="text-xs font-semibold px-2 py-0.5 rounded bg-rose-950 text-rose-300 border border-rose-800">
                  {selectedConflict.conflict_type}
                </span>
                <h3 className="text-lg font-bold text-white mt-2">Resolve Contradiction</h3>
              </div>
              <button
                onClick={() => setSelectedConflict(null)}
                className="text-slate-400 hover:text-white"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <p className="text-sm text-slate-300">{selectedConflict.description}</p>

            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">Resolution Strategy</label>
              <select
                value={conflictResolutionStrategy}
                onChange={(e) => setConflictResolutionStrategy(e.target.value)}
                className="w-full bg-slate-800 text-sm rounded-lg px-3 py-2 border border-slate-700 text-white focus:outline-none focus:border-indigo-500"
              >
                <option value="ACCEPT_A">Accept {selectedConflict.tool_a} Observation</option>
                <option value="ACCEPT_B">Accept {selectedConflict.tool_b} Observation</option>
                <option value="CONSENSUS">Consensus / Hybrid Resolution</option>
                <option value="RESCAN_REQUIRED">Flag for Rescan / Targeted Verification</option>
                <option value="FALSE_POSITIVE">Mark as False Positive</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">Researcher Justification</label>
              <textarea
                rows={3}
                value={conflictNotes}
                onChange={(e) => setConflictNotes(e.target.value)}
                placeholder="Explain the technical basis for this resolution decision..."
                className="w-full bg-slate-950 text-xs rounded-lg p-2.5 border border-slate-800 text-slate-200 focus:outline-none focus:border-indigo-500"
              />
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <button
                onClick={() => setSelectedConflict(null)}
                className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg text-xs font-medium"
              >
                Cancel
              </button>
              <button
                onClick={handleResolveConflict}
                disabled={resolvingConflict}
                className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded-lg text-xs font-semibold"
              >
                {resolvingConflict ? 'Resolving...' : 'Commit Resolution'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ------------------------------------------------------------- */}
      {/* Merge Entities Modal */}
      {/* ------------------------------------------------------------- */}
      {showMergeModal && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-xl max-w-lg w-full p-6 space-y-4 shadow-2xl">
            <div className="flex justify-between items-start">
              <h3 className="text-lg font-bold text-white">Merge Research Entities</h3>
              <button
                onClick={() => setShowMergeModal(false)}
                className="text-slate-400 hover:text-white"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">Primary Entity ID (To Retain)</label>
              <input
                type="text"
                placeholder="e.g. ent_host_abc123"
                value={mergePrimaryId}
                onChange={(e) => setMergePrimaryId(e.target.value)}
                className="w-full bg-slate-800 text-sm rounded-lg px-3 py-2 border border-slate-700 text-white focus:outline-none focus:border-indigo-500"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">Secondary Entity ID (To Merge & Invalidate)</label>
              <input
                type="text"
                placeholder="e.g. ent_host_def456"
                value={mergeSecondaryId}
                onChange={(e) => setMergeSecondaryId(e.target.value)}
                className="w-full bg-slate-800 text-sm rounded-lg px-3 py-2 border border-slate-700 text-white focus:outline-none focus:border-indigo-500"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">Audit Rationale</label>
              <textarea
                rows={3}
                value={mergeRationale}
                onChange={(e) => setMergeRationale(e.target.value)}
                placeholder="Technical justification for merging these entities..."
                className="w-full bg-slate-950 text-xs rounded-lg p-2.5 border border-slate-800 text-slate-200 focus:outline-none focus:border-indigo-500"
              />
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <button
                onClick={() => setShowMergeModal(false)}
                className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg text-xs font-medium"
              >
                Cancel
              </button>
              <button
                onClick={handleMergeEntities}
                disabled={merging || !mergePrimaryId || !mergeSecondaryId || !mergeRationale}
                className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded-lg text-xs font-semibold"
              >
                {merging ? 'Merging...' : 'Execute Merge'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
