import React, { useState, useEffect } from 'react';
import {
  Database,
  Search,
  Sparkles,
  GitCompare,
  AlertCircle,
  CheckCircle,
  Layers,
  RefreshCw,
  Plus,
  Shield,
  Clock,
  ArrowRight,
  Filter,
  Activity,
  Bot
} from 'lucide-react';
import { apiFetch } from '../api/client';

export default function KnowledgeCenterView({ activeProject }) {
  const [activeTab, setActiveTab] = useState('explorer');
  const [loading, setLoading] = useState(false);
  const [overview, setOverview] = useState(null);

  // Explorer Tab State
  const [objects, setObjects] = useState([]);
  const [typeFilter, setTypeFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [showAddModal, setShowAddModal] = useState(false);
  const [newSubj, setNewSubj] = useState('');
  const [newPred, setNewPred] = useState('requires_auth');
  const [newVal, setNewVal] = useState('');
  const [newType, setNewType] = useState('SECURITY');
  const [newConf, setNewConf] = useState('MEDIUM');

  // Patterns Tab State
  const [patterns, setPatterns] = useState([]);
  const [analyzingPatterns, setAnalyzingPatterns] = useState(false);

  // Conflicts Tab State
  const [conflicts, setConflicts] = useState([]);
  const [detectingConflicts, setDetectingConflicts] = useState(false);

  // Snapshots Tab State
  const [snapshots, setSnapshots] = useState([]);
  const [newSnapshotName, setNewSnapshotName] = useState('');
  const [diffSnapA, setDiffSnapA] = useState('');
  const [diffSnapB, setDiffSnapB] = useState('');
  const [diffResult, setDiffResult] = useState(null);

  // Quality Tab State
  const [qualityReport, setQualityReport] = useState(null);

  // Assistant Tab State
  const [assistantQuery, setAssistantQuery] = useState('');
  const [assistantResponse, setAssistantResponse] = useState(null);
  const [assistantLoading, setAssistantLoading] = useState(false);

  const fetchOverview = async () => {
    if (!activeProject?.id) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/knowledge/overview`);
      if (res.ok) {
        setOverview(await res.json());
      }
    } catch (e) {
      console.error('Failed fetching knowledge overview', e);
    }
  };

  const fetchTabContent = async () => {
    if (!activeProject?.id) return;
    setLoading(true);
    try {
      if (activeTab === 'explorer') {
        let url = `/api/v1/projects/${activeProject.id}/knowledge/objects?limit=50`;
        if (typeFilter) url += `&knowledge_type=${typeFilter}`;
        if (statusFilter) url += `&status=${statusFilter}`;
        if (searchQuery) url += `&subject=${encodeURIComponent(searchQuery)}`;
        const res = await apiFetch(url);
        if (res.ok) setObjects(await res.json());
      } else if (activeTab === 'patterns') {
        const res = await apiFetch(`/api/v1/projects/${activeProject.id}/knowledge/patterns`);
        if (res.ok) setPatterns(await res.json());
      } else if (activeTab === 'conflicts') {
        const res = await apiFetch(`/api/v1/projects/${activeProject.id}/knowledge/conflicts`);
        if (res.ok) setConflicts(await res.json());
      } else if (activeTab === 'snapshots') {
        const res = await apiFetch(`/api/v1/projects/${activeProject.id}/knowledge/snapshots`);
        if (res.ok) {
          const snaps = await res.json();
          setSnapshots(snaps);
          if (snaps.length >= 2 && !diffSnapA && !diffSnapB) {
            setDiffSnapA(snaps[1].id);
            setDiffSnapB(snaps[0].id);
          }
        }
      } else if (activeTab === 'quality') {
        const res = await apiFetch(`/api/v1/projects/${activeProject.id}/knowledge/quality`);
        if (res.ok) setQualityReport(await res.json());
      }
    } catch (e) {
      console.error('Failed fetching tab content', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchOverview();
    fetchTabContent();
  }, [activeProject?.id, activeTab, typeFilter, statusFilter]);

  const handleAddObject = async (e) => {
    e.preventDefault();
    if (!newSubj || !newPred || !newVal) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/knowledge/objects`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          knowledge_type: newType,
          subject: newSubj,
          predicate: newPred,
          object: newVal,
          confidence: newConf,
          source: 'ANALYST_INPUT',
        }),
      });
      if (res.ok) {
        setShowAddModal(false);
        setNewSubj('');
        setNewVal('');
        fetchOverview();
        fetchTabContent();
      }
    } catch (e) {
      console.error('Failed adding knowledge claim', e);
    }
  };

  const handleAnalyzePatterns = async () => {
    setAnalyzingPatterns(true);
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/knowledge/patterns/analyze`, { method: 'POST' });
      if (res.ok) {
        setPatterns(await res.json());
        fetchOverview();
      }
    } finally {
      setAnalyzingPatterns(false);
    }
  };

  const handleDetectConflicts = async () => {
    setDetectingConflicts(true);
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/knowledge/conflicts/detect`, { method: 'POST' });
      if (res.ok) {
        setConflicts(await res.json());
        fetchOverview();
      }
    } finally {
      setDetectingConflicts(false);
    }
  };

  const handleResolveConflict = async (conflictId, action) => {
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/knowledge/conflicts/${conflictId}/resolve`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ resolution_action: action, reason: `Resolved via UI ${action}` }),
      });
      if (res.ok) {
        fetchTabContent();
        fetchOverview();
      }
    } catch (e) {
      console.error('Failed resolving conflict', e);
    }
  };

  const handleCreateSnapshot = async () => {
    if (!newSnapshotName) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/knowledge/snapshots`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: newSnapshotName, snapshot_type: 'MANUAL' }),
      });
      if (res.ok) {
        setNewSnapshotName('');
        fetchTabContent();
        fetchOverview();
      }
    } catch (e) {
      console.error('Failed creating snapshot', e);
    }
  };

  const handleDiffSnapshots = async () => {
    if (!diffSnapA || !diffSnapB) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/knowledge/snapshots/diff`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ snapshot_a_id: diffSnapA, snapshot_b_id: diffSnapB }),
      });
      if (res.ok) {
        setDiffResult(await res.json());
      }
    } catch (e) {
      console.error('Failed diffing snapshots', e);
    }
  };

  const handleQueryAssistant = async (e) => {
    e.preventDefault();
    if (!assistantQuery) return;
    setAssistantLoading(true);
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/knowledge/assistant/query`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: assistantQuery, include_evidence: true }),
      });
      if (res.ok) {
        setAssistantResponse(await res.json());
      }
    } finally {
      setAssistantLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-full bg-[#0a0a0f] text-slate-200 overflow-y-auto">
      {/* Top Header */}
      <div className="border-b border-slate-800/80 bg-[#0f111a]/80 backdrop-blur px-6 py-4">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <Database className="w-5 h-5 text-indigo-400" />
              <h1 className="text-xl font-bold tracking-tight text-white">Security Knowledge Center</h1>
              <span className="text-xs bg-indigo-900/50 text-indigo-300 border border-indigo-700/50 px-2 py-0.5 rounded font-mono">
                Phase 11
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-1">
              Persistent security knowledge graph, cross-asset patterns, contradictions, and temporal posture.
            </p>
          </div>

          {/* Quick Metrics */}
          {overview && (
            <div className="flex items-center gap-3 text-xs">
              <div className="bg-slate-900/60 border border-slate-800 rounded px-3 py-1.5 text-center">
                <span className="text-slate-400 block">Total Claims</span>
                <span className="font-semibold text-white text-sm">{overview.total_knowledge_objects}</span>
              </div>
              <div className="bg-slate-900/60 border border-slate-800 rounded px-3 py-1.5 text-center">
                <span className="text-slate-400 block">Patterns</span>
                <span className="font-semibold text-emerald-400 text-sm">{overview.active_patterns_count}</span>
              </div>
              <div className="bg-slate-900/60 border border-slate-800 rounded px-3 py-1.5 text-center">
                <span className="text-slate-400 block">Conflicts</span>
                <span className={`font-semibold text-sm ${overview.unresolved_conflicts_count > 0 ? 'text-amber-400' : 'text-slate-400'}`}>
                  {overview.unresolved_conflicts_count}
                </span>
              </div>
              <div className="bg-slate-900/60 border border-slate-800 rounded px-3 py-1.5 text-center">
                <span className="text-slate-400 block">Snapshots</span>
                <span className="font-semibold text-cyan-400 text-sm">{overview.snapshots_count}</span>
              </div>
            </div>
          )}
        </div>

        {/* Tab Navigation */}
        <div className="flex items-center gap-2 mt-4 border-b border-slate-800/60 -mb-4">
          {[
            { id: 'explorer', label: 'Knowledge Claims', icon: Layers },
            { id: 'patterns', label: 'Security Patterns', icon: Sparkles },
            { id: 'conflicts', label: 'Contradictions', icon: AlertCircle },
            { id: 'snapshots', label: 'Snapshots & Diff', icon: GitCompare },
            { id: 'quality', label: 'Quality & Health', icon: Shield },
            { id: 'assistant', label: 'Knowledge Assistant', icon: Bot },
          ].map((tab) => {
            const Icon = tab.icon;
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`flex items-center gap-2 px-4 py-2.5 text-xs font-medium border-b-2 transition-colors ${
                  isActive
                    ? 'border-indigo-500 text-white bg-indigo-500/10'
                    : 'border-transparent text-slate-400 hover:text-slate-200 hover:border-slate-700'
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                {tab.label}
              </button>
            );
          })}
        </div>
      </div>

      {/* Main Tab Content */}
      <div className="p-6 flex-1">
        {activeTab === 'explorer' && (
          <div className="space-y-4">
            {/* Filter and Action Bar */}
            <div className="flex flex-wrap items-center justify-between gap-3 bg-[#0f111a] p-3 rounded-lg border border-slate-800">
              <div className="flex items-center gap-2 flex-1 min-w-[240px]">
                <Search className="w-4 h-4 text-slate-500" />
                <input
                  type="text"
                  placeholder="Filter by subject or endpoint..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="bg-slate-900 border border-slate-800 text-xs rounded px-2.5 py-1.5 w-full text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div className="flex items-center gap-2 text-xs">
                <select
                  value={typeFilter}
                  onChange={(e) => setTypeFilter(e.target.value)}
                  className="bg-slate-900 border border-slate-800 rounded px-2.5 py-1.5 text-slate-300 focus:outline-none focus:border-indigo-500"
                >
                  <option value="">All Types</option>
                  <option value="SECURITY">Security</option>
                  <option value="ENDPOINT">Endpoint</option>
                  <option value="TECHNOLOGY">Technology</option>
                  <option value="BEHAVIORAL">Behavioral</option>
                  <option value="ASSET">Asset</option>
                </select>

                <select
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value)}
                  className="bg-slate-900 border border-slate-800 rounded px-2.5 py-1.5 text-slate-300 focus:outline-none focus:border-indigo-500"
                >
                  <option value="">All Statuses</option>
                  <option value="ACTIVE">Active</option>
                  <option value="STALE">Stale</option>
                  <option value="HISTORICAL">Historical</option>
                </select>

                <button
                  onClick={() => setShowAddModal(true)}
                  className="flex items-center gap-1.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded px-3 py-1.5 font-medium transition"
                >
                  <Plus className="w-3.5 h-3.5" />
                  Add Claim
                </button>
              </div>
            </div>

            {/* Claims Table */}
            <div className="bg-[#0f111a] rounded-lg border border-slate-800 overflow-hidden">
              <table className="w-full text-left text-xs text-slate-300">
                <thead className="bg-slate-900/80 text-slate-400 font-semibold border-b border-slate-800">
                  <tr>
                    <th className="p-3">Subject</th>
                    <th className="p-3">Predicate</th>
                    <th className="p-3">Object Value</th>
                    <th className="p-3">Type</th>
                    <th className="p-3">Confidence</th>
                    <th className="p-3">Status</th>
                    <th className="p-3">Seen</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {objects.length === 0 ? (
                    <tr>
                      <td colSpan="7" className="p-6 text-center text-slate-500">
                        {loading ? 'Loading knowledge claims...' : 'No knowledge claims found for this project.'}
                      </td>
                    </tr>
                  ) : (
                    objects.map((o) => (
                      <tr key={o.id} className="hover:bg-slate-900/40 transition">
                        <td className="p-3 font-mono text-indigo-300 max-w-[200px] truncate" title={o.subject}>
                          {o.subject}
                        </td>
                        <td className="p-3 text-purple-400 font-medium">{o.predicate}</td>
                        <td className="p-3 text-slate-200 max-w-[200px] truncate" title={o.object}>
                          {o.object}
                        </td>
                        <td className="p-3">
                          <span className="px-2 py-0.5 rounded text-[10px] font-medium bg-slate-800 text-slate-300">
                            {o.knowledge_type}
                          </span>
                        </td>
                        <td className="p-3">
                          <span className={`px-2 py-0.5 rounded text-[10px] font-semibold ${
                            o.confidence === 'CONFIRMED' || o.confidence === 'HIGH'
                              ? 'bg-emerald-950 text-emerald-300 border border-emerald-800'
                              : o.confidence === 'MEDIUM'
                              ? 'bg-amber-950 text-amber-300 border border-amber-800'
                              : 'bg-slate-800 text-slate-400'
                          }`}>
                            {o.confidence}
                          </span>
                        </td>
                        <td className="p-3">
                          <span className={`px-2 py-0.5 rounded text-[10px] ${
                            o.status === 'ACTIVE' ? 'text-emerald-400' : 'text-slate-500'
                          }`}>
                            {o.status}
                          </span>
                        </td>
                        <td className="p-3 text-slate-500">{o.observation_count}x</td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {activeTab === 'patterns' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between bg-[#0f111a] p-3 rounded-lg border border-slate-800">
              <div>
                <h3 className="text-sm font-semibold text-white">Cross-Asset & Architectural Security Patterns</h3>
                <p className="text-xs text-slate-400">Recurring patterns detected across endpoints, parameters, and technologies.</p>
              </div>
              <button
                onClick={handleAnalyzePatterns}
                disabled={analyzingPatterns}
                className="flex items-center gap-1.5 bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white rounded px-3 py-1.5 text-xs font-medium transition"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${analyzingPatterns ? 'animate-spin' : ''}`} />
                {analyzingPatterns ? 'Analyzing...' : 'Run Pattern Analysis'}
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {patterns.length === 0 ? (
                <div className="col-span-2 bg-[#0f111a] p-8 text-center text-slate-500 border border-slate-800 rounded-lg">
                  No patterns detected yet. Click "Run Pattern Analysis" to discover correlations.
                </div>
              ) : (
                patterns.map((p) => (
                  <div key={p.id} className="bg-[#0f111a] border border-slate-800 rounded-lg p-4 space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-mono px-2 py-0.5 rounded bg-emerald-950 text-emerald-300 border border-emerald-800">
                        {p.pattern_type}
                      </span>
                      <span className="text-xs text-slate-400">
                        {p.occurrences_count} occurrences • {p.confidence}
                      </span>
                    </div>
                    <h4 className="text-sm font-bold text-white">{p.name}</h4>
                    <p className="text-xs text-slate-300">{p.description}</p>
                    {p.affected_entities && p.affected_entities.length > 0 && (
                      <div className="text-[11px] text-slate-400">
                        <span className="font-medium text-slate-300">Entities: </span>
                        {p.affected_entities.slice(0, 3).join(', ')}
                        {p.affected_entities.length > 3 && ` +${p.affected_entities.length - 3} more`}
                      </div>
                    )}
                  </div>
                ))
              )}
            </div>
          </div>
        )}

        {activeTab === 'conflicts' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between bg-[#0f111a] p-3 rounded-lg border border-slate-800">
              <div>
                <h3 className="text-sm font-semibold text-white">Contradiction Detection & Reconciliation</h3>
                <p className="text-xs text-slate-400">Identifies and reconciles conflicting claims regarding authentication and security state.</p>
              </div>
              <button
                onClick={handleDetectConflicts}
                disabled={detectingConflicts}
                className="flex items-center gap-1.5 bg-amber-600 hover:bg-amber-500 disabled:opacity-50 text-white rounded px-3 py-1.5 text-xs font-medium transition"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${detectingConflicts ? 'animate-spin' : ''}`} />
                {detectingConflicts ? 'Scanning...' : 'Scan Contradictions'}
              </button>
            </div>

            <div className="space-y-3">
              {conflicts.length === 0 ? (
                <div className="bg-[#0f111a] p-8 text-center text-slate-500 border border-slate-800 rounded-lg">
                  <CheckCircle className="w-8 h-8 text-emerald-500 mx-auto mb-2 opacity-60" />
                  No contradictory claims detected. Security knowledge state is logically consistent.
                </div>
              ) : (
                conflicts.map((c) => (
                  <div key={c.id} className="bg-[#0f111a] border border-amber-800/40 rounded-lg p-4 flex flex-col md:flex-row md:items-center justify-between gap-4">
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <AlertCircle className="w-4 h-4 text-amber-400" />
                        <span className="text-xs font-bold text-amber-300">{c.conflict_type}</span>
                        <span className="text-xs text-slate-500">[{c.status}]</span>
                      </div>
                      <p className="text-xs text-slate-200">{c.description}</p>
                    </div>
                    {c.status === 'DETECTED' && (
                      <div className="flex items-center gap-2 text-xs">
                        <button
                          onClick={() => handleResolveConflict(c.id, 'ACCEPT_A')}
                          className="bg-slate-800 hover:bg-slate-700 text-slate-200 px-2.5 py-1.5 rounded"
                        >
                          Accept Claim A
                        </button>
                        <button
                          onClick={() => handleResolveConflict(c.id, 'ACCEPT_B')}
                          className="bg-slate-800 hover:bg-slate-700 text-slate-200 px-2.5 py-1.5 rounded"
                        >
                          Accept Claim B
                        </button>
                        <button
                          onClick={() => handleResolveConflict(c.id, 'DISMISS')}
                          className="bg-slate-900 hover:bg-slate-800 text-slate-400 px-2.5 py-1.5 rounded"
                        >
                          Dismiss
                        </button>
                      </div>
                    )}
                  </div>
                ))
              )}
            </div>
          </div>
        )}

        {activeTab === 'snapshots' && (
          <div className="space-y-6">
            {/* Capture Snapshot */}
            <div className="flex items-center justify-between bg-[#0f111a] p-3 rounded-lg border border-slate-800">
              <div className="flex items-center gap-2 flex-1 max-w-md">
                <input
                  type="text"
                  placeholder="Snapshot name (e.g. Post-Release S1)..."
                  value={newSnapshotName}
                  onChange={(e) => setNewSnapshotName(e.target.value)}
                  className="bg-slate-900 border border-slate-800 rounded px-2.5 py-1.5 text-xs text-white placeholder-slate-500 w-full focus:outline-none focus:border-indigo-500"
                />
                <button
                  onClick={handleCreateSnapshot}
                  className="bg-indigo-600 hover:bg-indigo-500 text-white rounded px-3 py-1.5 text-xs font-medium whitespace-nowrap"
                >
                  Capture Snapshot
                </button>
              </div>

              {snapshots.length >= 2 && (
                <div className="flex items-center gap-2 text-xs">
                  <span className="text-slate-400">Diff:</span>
                  <select
                    value={diffSnapA}
                    onChange={(e) => setDiffSnapA(e.target.value)}
                    className="bg-slate-900 border border-slate-800 rounded px-2 py-1 text-slate-300"
                  >
                    {snapshots.map((s) => (
                      <option key={s.id} value={s.id}>{s.name}</option>
                    ))}
                  </select>
                  <ArrowRight className="w-3.5 h-3.5 text-slate-500" />
                  <select
                    value={diffSnapB}
                    onChange={(e) => setDiffSnapB(e.target.value)}
                    className="bg-slate-900 border border-slate-800 rounded px-2 py-1 text-slate-300"
                  >
                    {snapshots.map((s) => (
                      <option key={s.id} value={s.id}>{s.name}</option>
                    ))}
                  </select>
                  <button
                    onClick={handleDiffSnapshots}
                    className="bg-purple-600 hover:bg-purple-500 text-white rounded px-2.5 py-1 text-xs"
                  >
                    Compare
                  </button>
                </div>
              )}
            </div>

            {/* Diff Result Card */}
            {diffResult && (
              <div className="bg-[#0f111a] border border-purple-800/40 rounded-lg p-4 space-y-2">
                <h4 className="text-xs font-bold text-purple-300 uppercase tracking-wide">Snapshot Delta</h4>
                <p className="text-xs text-white font-medium">{diffResult.summary}</p>
                <div className="grid grid-cols-4 gap-2 pt-2 text-xs">
                  <div className="bg-slate-900 p-2 rounded text-center">
                    <span className="text-slate-400 block">Added Entities</span>
                    <span className="text-emerald-400 font-bold">+{diffResult.added_entities_count}</span>
                  </div>
                  <div className="bg-slate-900 p-2 rounded text-center">
                    <span className="text-slate-400 block">Removed Entities</span>
                    <span className="text-rose-400 font-bold">-{diffResult.removed_entities_count}</span>
                  </div>
                  <div className="bg-slate-900 p-2 rounded text-center">
                    <span className="text-slate-400 block">Added Findings</span>
                    <span className="text-amber-400 font-bold">+{diffResult.added_findings_count}</span>
                  </div>
                  <div className="bg-slate-900 p-2 rounded text-center">
                    <span className="text-slate-400 block">Removed Findings</span>
                    <span className="text-emerald-400 font-bold">-{diffResult.removed_findings_count}</span>
                  </div>
                </div>
              </div>
            )}

            {/* Snapshots Grid */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              {snapshots.map((s) => (
                <div key={s.id} className="bg-[#0f111a] border border-slate-800 rounded-lg p-3 space-y-1">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-bold text-white">{s.name}</span>
                    <span className="text-[10px] text-slate-500">{new Date(s.created_at).toLocaleDateString()}</span>
                  </div>
                  <div className="text-[11px] text-slate-400 space-y-0.5 pt-1">
                    <div>Entities: {s.entities_count}</div>
                    <div>Claims: {s.relationships_count}</div>
                    <div>Findings: {s.findings_count}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === 'quality' && (
          <div className="space-y-4">
            {qualityReport && (
              <div className="bg-[#0f111a] border border-slate-800 rounded-lg p-6 space-y-6">
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="text-base font-bold text-white">Knowledge Quality & Integrity Score</h3>
                    <p className="text-xs text-slate-400">Evaluates provenance, unsupported claims, stale facts, and logical contradictions.</p>
                  </div>
                  <div className={`text-2xl font-black px-4 py-2 rounded-lg border ${
                    qualityReport.health_score >= 80
                      ? 'bg-emerald-950 text-emerald-300 border-emerald-800'
                      : 'bg-amber-950 text-amber-300 border-amber-800'
                  }`}>
                    {qualityReport.health_score}%
                  </div>
                </div>

                <div className="grid grid-cols-2 md:grid-cols-5 gap-3 text-xs">
                  <div className="bg-slate-900/80 p-3 rounded border border-slate-800 text-center">
                    <span className="text-slate-400 block">Unsupported</span>
                    <span className="text-base font-bold text-white">{qualityReport.unsupported_claims_count}</span>
                  </div>
                  <div className="bg-slate-900/80 p-3 rounded border border-slate-800 text-center">
                    <span className="text-slate-400 block">Contradictions</span>
                    <span className="text-base font-bold text-amber-400">{qualityReport.contradictions_count}</span>
                  </div>
                  <div className="bg-slate-900/80 p-3 rounded border border-slate-800 text-center">
                    <span className="text-slate-400 block">Stale Claims</span>
                    <span className="text-base font-bold text-white">{qualityReport.stale_objects_count}</span>
                  </div>
                  <div className="bg-slate-900/80 p-3 rounded border border-slate-800 text-center">
                    <span className="text-slate-400 block">Missing Provenance</span>
                    <span className="text-base font-bold text-white">{qualityReport.missing_provenance_count}</span>
                  </div>
                  <div className="bg-slate-900/80 p-3 rounded border border-slate-800 text-center">
                    <span className="text-slate-400 block">Duplicates</span>
                    <span className="text-base font-bold text-white">{qualityReport.duplicate_objects_count}</span>
                  </div>
                </div>

                <div className="space-y-2">
                  <h4 className="text-xs font-semibold text-slate-300 uppercase tracking-wide">Audit Diagnostics</h4>
                  <ul className="space-y-1 text-xs text-slate-400">
                    {qualityReport.details.map((d, i) => (
                      <li key={i} className="flex items-center gap-2">
                        <span className="w-1.5 h-1.5 rounded-full bg-indigo-500" />
                        {d}
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            )}
          </div>
        )}

        {activeTab === 'assistant' && (
          <div className="space-y-4 max-w-3xl mx-auto">
            <div className="bg-[#0f111a] border border-slate-800 rounded-lg p-4 space-y-4">
              <div>
                <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                  <Bot className="w-4 h-4 text-indigo-400" />
                  Horizon Knowledge Assistant
                </h3>
                <p className="text-xs text-slate-400 mt-0.5">
                  Retrieval-augmented semantic questions over authorized project security facts.
                </p>
              </div>

              <form onSubmit={handleQueryAssistant} className="flex gap-2">
                <input
                  type="text"
                  placeholder="e.g. What changed since the last assessment? Why is /api/v1/auth prioritized?"
                  value={assistantQuery}
                  onChange={(e) => setAssistantQuery(e.target.value)}
                  className="flex-1 bg-slate-900 border border-slate-800 rounded px-3 py-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500"
                />
                <button
                  type="submit"
                  disabled={assistantLoading || !assistantQuery}
                  className="bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded px-4 py-2 text-xs font-medium transition"
                >
                  {assistantLoading ? 'Thinking...' : 'Ask'}
                </button>
              </form>

              {assistantResponse && (
                <div className="bg-slate-900/60 border border-slate-800 rounded p-4 space-y-3">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-semibold text-indigo-300">Answer</span>
                    <span className="text-[10px] text-slate-500">Confidence: {assistantResponse.confidence}</span>
                  </div>
                  <div className="text-xs text-slate-200 whitespace-pre-line leading-relaxed">
                    {assistantResponse.answer}
                  </div>
                  {assistantResponse.citations && assistantResponse.citations.length > 0 && (
                    <div className="pt-2 border-t border-slate-800 text-[11px] text-slate-400">
                      <span className="font-medium text-slate-300 block mb-1">Citations:</span>
                      <ul className="space-y-0.5 font-mono">
                        {assistantResponse.citations.map((c, idx) => (
                          <li key={idx} className="text-slate-500">
                            [{idx + 1}] {c.subject} ({c.predicate})
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Add Knowledge Claim Modal */}
      {showAddModal && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-[#0f111a] border border-slate-800 rounded-lg max-w-md w-full p-6 space-y-4">
            <h3 className="text-sm font-bold text-white">Add Security Knowledge Claim</h3>
            <form onSubmit={handleAddObject} className="space-y-3 text-xs">
              <div>
                <label className="block text-slate-400 mb-1">Subject (Target / Endpoint / Asset)</label>
                <input
                  type="text"
                  required
                  placeholder="https://api.example.com/v1/auth"
                  value={newSubj}
                  onChange={(e) => setNewSubj(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-800 rounded px-2.5 py-1.5 text-white"
                />
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Predicate</label>
                <input
                  type="text"
                  required
                  placeholder="requires_auth"
                  value={newPred}
                  onChange={(e) => setNewPred(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-800 rounded px-2.5 py-1.5 text-white"
                />
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Object Value</label>
                <input
                  type="text"
                  required
                  placeholder="true"
                  value={newVal}
                  onChange={(e) => setNewVal(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-800 rounded px-2.5 py-1.5 text-white"
                />
              </div>
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="block text-slate-400 mb-1">Type</label>
                  <select
                    value={newType}
                    onChange={(e) => setNewType(e.target.value)}
                    className="w-full bg-slate-900 border border-slate-800 rounded px-2 py-1.5 text-white"
                  >
                    <option value="SECURITY">Security</option>
                    <option value="ENDPOINT">Endpoint</option>
                    <option value="TECHNOLOGY">Technology</option>
                    <option value="BEHAVIORAL">Behavioral</option>
                  </select>
                </div>
                <div>
                  <label className="block text-slate-400 mb-1">Confidence</label>
                  <select
                    value={newConf}
                    onChange={(e) => setNewConf(e.target.value)}
                    className="w-full bg-slate-900 border border-slate-800 rounded px-2 py-1.5 text-white"
                  >
                    <option value="LOW">Low</option>
                    <option value="MEDIUM">Medium</option>
                    <option value="HIGH">High</option>
                    <option value="CONFIRMED">Confirmed</option>
                  </select>
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="px-3 py-1.5 rounded bg-slate-800 text-slate-300 hover:bg-slate-700"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-3 py-1.5 rounded bg-indigo-600 text-white hover:bg-indigo-500 font-medium"
                >
                  Save Claim
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
