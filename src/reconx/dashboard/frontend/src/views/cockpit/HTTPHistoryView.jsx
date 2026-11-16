import React, { useState, useEffect } from 'react';
import {
  History,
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
  GitCommit,
  GitBranch,
  Split,
  FileText,
  Tag
} from 'lucide-react';

const API_BASE = '/api/v1';

export default function HTTPHistoryView({ activeProject }) {
  const projectId = activeProject?.id || activeProject?.target || 'default';

  // Core Data States
  const [historyItems, setHistoryItems] = useState([]);
  const [totalCount, setTotalCount] = useState(0);
  const [loading, setLoading] = useState(false);
  const [stats, setStats] = useState(null);

  // Filter States
  const [searchQuery, setSearchQuery] = useState('');
  const [filterMethod, setFilterMethod] = useState('');
  const [filterStatus, setFilterStatus] = useState('');
  const [filterSource, setFilterSource] = useState('');
  const [filterScope, setFilterScope] = useState('');
  const [filterMinObs, setFilterMinObs] = useState('');

  // Inspector & Detail Drawer States
  const [selectedEntry, setSelectedEntry] = useState(null);
  const [inspectorTab, setInspectorTab] = useState('request'); // 'request' | 'response' | 'timeline' | 'redirects'
  const [timeline, setTimeline] = useState([]);
  const [loadingTimeline, setLoadingTimeline] = useState(false);
  const [redirectChain, setRedirectChain] = useState(null);

  // Comparator Modal States
  const [showComparator, setShowComparator] = useState(false);
  const [compareBaseId, setCompareBaseId] = useState('');
  const [compareTargetId, setCompareTargetId] = useState('');
  const [comparisonResult, setComparisonResult] = useState(null);
  const [comparing, setComparing] = useState(false);

  // Sync state
  const [syncing, setSyncing] = useState(false);
  const [syncMessage, setSyncMessage] = useState(null);

  // Fetch History Entries
  const fetchHistory = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      params.append('project_id', projectId);
      params.append('limit', '100');
      if (filterMethod) params.append('method', filterMethod);
      if (filterSource) params.append('source', filterSource);
      if (filterScope) params.append('scope', filterScope);
      if (searchQuery.trim()) params.append('search_term', searchQuery.trim());
      if (filterMinObs) params.append('min_observations', filterMinObs);

      if (filterStatus) {
        if (filterStatus === '2xx') {
          params.append('status_min', '200');
          params.append('status_max', '299');
        } else if (filterStatus === '3xx') {
          params.append('status_min', '300');
          params.append('status_max', '399');
        } else if (filterStatus === '4xx') {
          params.append('status_min', '400');
          params.append('status_max', '499');
        } else if (filterStatus === '5xx') {
          params.append('status_min', '500');
          params.append('status_max', '599');
        } else {
          params.append('status_min', filterStatus);
          params.append('status_max', filterStatus);
        }
      }

      const res = await fetch(`${API_BASE}/http-history?${params.toString()}`);
      if (res.ok) {
        const data = await res.json();
        setHistoryItems(data.items || []);
        setTotalCount(data.total || 0);
      }
    } catch (err) {
      console.error('Error fetching HTTP history:', err);
    } finally {
      setLoading(false);
    }
  };

  // Fetch Statistics
  const fetchStats = async () => {
    try {
      const res = await fetch(`${API_BASE}/http-history/statistics?project_id=${projectId}`);
      if (res.ok) {
        const data = await res.json();
        setStats(data);
      }
    } catch (err) {
      console.error('Error fetching statistics:', err);
    }
  };

  // Synchronize Burp imports into HTTP History
  const handleSyncBurp = async () => {
    setSyncing(true);
    setSyncMessage(null);
    try {
      const res = await fetch(`${API_BASE}/http-history/sync-burp?project_id=${projectId}`, {
        method: 'POST'
      });
      if (res.ok) {
        const data = await res.json();
        setSyncMessage(`Successfully synchronized ${data.synced_count} transactions into HTTP History.`);
        fetchHistory();
        fetchStats();
      }
    } catch (err) {
      setSyncMessage('Failed to synchronize Burp imports.');
    } finally {
      setSyncing(false);
    }
  };

  // Load Entry Details & Timeline
  const handleSelectEntry = async (entry) => {
    setSelectedEntry(entry);
    setInspectorTab('request');
    setLoadingTimeline(true);
    try {
      const timeRes = await fetch(`${API_BASE}/http-history/${entry.history_id}/timeline?project_id=${projectId}`);
      if (timeRes.ok) {
        const timeData = await timeRes.json();
        setTimeline(timeData.timeline || []);
        if (timeData.timeline && timeData.timeline.length >= 2) {
          setCompareBaseId(timeData.timeline[0].observation_id);
          setCompareTargetId(timeData.timeline[timeData.timeline.length - 1].observation_id);
        } else if (timeData.timeline && timeData.timeline.length === 1) {
          setCompareBaseId(timeData.timeline[0].observation_id);
          setCompareTargetId(timeData.timeline[0].observation_id);
        }
      }

      // Check for redirect chain if 3xx
      if (entry.response_status && entry.response_status >= 300 && entry.response_status < 400) {
        const redRes = await fetch(`${API_BASE}/http-history/${entry.history_id}/redirects?project_id=${projectId}`);
        if (redRes.ok) {
          const redData = await redRes.json();
          setRedirectChain(redData);
        } else {
          setRedirectChain(null);
        }
      } else {
        setRedirectChain(null);
      }
    } catch (err) {
      console.error('Error fetching entry details:', err);
    } finally {
      setLoadingTimeline(false);
    }
  };

  // Execute Observation Comparison
  const handleRunComparison = async () => {
    if (!compareBaseId || !compareTargetId) return;
    setComparing(true);
    try {
      const res = await fetch(
        `${API_BASE}/http-history/compare?base_observation_id=${compareBaseId}&compare_observation_id=${compareTargetId}`
      );
      if (res.ok) {
        const data = await res.json();
        setComparisonResult(data);
      }
    } catch (err) {
      console.error('Error running comparison:', err);
    } finally {
      setComparing(false);
    }
  };

  useEffect(() => {
    fetchHistory();
    fetchStats();
  }, [projectId, filterMethod, filterStatus, filterSource, filterScope, filterMinObs]);

  // Method Badge Styler
  const getMethodBadge = (m) => {
    const methodColors = {
      GET: 'bg-emerald-950 text-emerald-300 border-emerald-800',
      POST: 'bg-blue-950 text-blue-300 border-blue-800',
      PUT: 'bg-amber-950 text-amber-300 border-amber-800',
      DELETE: 'bg-rose-950 text-rose-300 border-rose-800',
      PATCH: 'bg-purple-950 text-purple-300 border-purple-800',
      OPTIONS: 'bg-slate-800 text-slate-300 border-slate-700',
      HEAD: 'bg-slate-800 text-slate-300 border-slate-700'
    };
    const cls = methodColors[m] || 'bg-slate-800 text-slate-300 border-slate-700';
    return (
      <span className={`px-2 py-0.5 text-xs font-mono font-semibold rounded border ${cls}`}>
        {m}
      </span>
    );
  };

  // Status Badge Styler
  const getStatusBadge = (s) => {
    if (!s) return <span className="text-xs text-slate-500 font-mono">-</span>;
    let cls = 'bg-slate-800 text-slate-300 border-slate-700';
    if (s >= 200 && s < 300) cls = 'bg-emerald-950 text-emerald-300 border-emerald-800';
    else if (s >= 300 && s < 400) cls = 'bg-blue-950 text-blue-300 border-blue-800';
    else if (s >= 400 && s < 500) cls = 'bg-amber-950 text-amber-300 border-amber-800';
    else if (s >= 500) cls = 'bg-rose-950 text-rose-300 border-rose-800';

    return (
      <span className={`px-2 py-0.5 text-xs font-mono font-semibold rounded border ${cls}`}>
        {s}
      </span>
    );
  };

  // Safe string copy helper
  const copyToClipboard = (txt) => {
    if (txt) navigator.clipboard.writeText(txt);
  };

  return (
    <div className="space-y-6">
      {/* 1. Header & Strict Epistemic Invariant Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-800 pb-4">
        <div>
          <div className="flex items-center gap-2">
            <History className="h-6 w-6 text-sky-400" />
            <h2 className="text-xl font-bold tracking-tight text-white">HTTP History Intelligence</h2>
            <span className="text-xs px-2 py-0.5 rounded-full bg-sky-950 text-sky-400 border border-sky-800 font-mono">
              Phase 163
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Unified persistent HTTP traffic substrate tracking transaction identity, point-in-time drift, and redirect chains.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={handleSyncBurp}
            disabled={syncing}
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 rounded transition-colors disabled:opacity-50"
            title="Import all captured Burp transactions into HTTP History"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${syncing ? 'animate-spin' : ''}`} />
            <span>{syncing ? 'Syncing...' : 'Sync Burp Imports'}</span>
          </button>
          <button
            onClick={() => { fetchHistory(); fetchStats(); }}
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs bg-sky-600 hover:bg-sky-500 text-white rounded transition-colors"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      {/* Epistemic Invariant Alert */}
      <div className="flex items-start gap-3 p-3 bg-amber-950/40 border border-amber-800/60 rounded text-xs text-amber-200">
        <Lock className="h-4 w-4 text-amber-400 shrink-0 mt-0.5" />
        <div>
          <span className="font-semibold text-amber-300">Epistemic Invariant: DISCOVERED ≠ AUTHORIZED.</span>{' '}
          HTTP History entries represent recorded empirical observations. Storage of external traffic is evidence preservation, never an authorization grant to re-test, replay, or actively probe targets.
        </div>
      </div>

      {syncMessage && (
        <div className="p-3 bg-emerald-950/40 border border-emerald-800/60 rounded text-xs text-emerald-300 flex items-center justify-between">
          <span>{syncMessage}</span>
          <button onClick={() => setSyncMessage(null)} className="text-emerald-400 hover:text-emerald-200">✕</button>
        </div>
      )}

      {/* 2. KPI Summary Tiles */}
      {stats && (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
          <div className="p-3 bg-slate-900 border border-slate-800 rounded">
            <div className="text-[11px] text-slate-400 uppercase font-mono">Unique Endpoints</div>
            <div className="text-xl font-bold text-white mt-1">{stats.total_entries}</div>
            <div className="text-[11px] text-slate-500 mt-0.5">{stats.unique_hosts_count} hosts observed</div>
          </div>
          <div className="p-3 bg-slate-900 border border-slate-800 rounded">
            <div className="text-[11px] text-slate-400 uppercase font-mono">Total Observations</div>
            <div className="text-xl font-bold text-sky-400 mt-1">{stats.total_observations}</div>
            <div className="text-[11px] text-slate-500 mt-0.5">Across all sources</div>
          </div>
          <div className="p-3 bg-slate-900 border border-slate-800 rounded">
            <div className="text-[11px] text-slate-400 uppercase font-mono">Repeat Observations</div>
            <div className="text-xl font-bold text-indigo-400 mt-1">{stats.multi_observation_entries_count}</div>
            <div className="text-[11px] text-slate-500 mt-0.5">Endpoints observed &gt;1 time</div>
          </div>
          <div className="p-3 bg-slate-900 border border-slate-800 rounded">
            <div className="text-[11px] text-slate-400 uppercase font-mono">In-Scope Ratio</div>
            <div className="text-xl font-bold text-emerald-400 mt-1">
              {stats.total_entries > 0 ? Math.round((stats.in_scope_count / stats.total_entries) * 100) : 0}%
            </div>
            <div className="text-[11px] text-slate-500 mt-0.5">{stats.in_scope_count} verified targets</div>
          </div>
          <div className="p-3 bg-slate-900 border border-slate-800 rounded">
            <div className="text-[11px] text-slate-400 uppercase font-mono">Top Status Code</div>
            <div className="text-xl font-bold text-amber-400 mt-1">
              {Object.keys(stats.status_codes_distribution).length > 0
                ? Object.entries(stats.status_codes_distribution).sort((a,b) => b[1] - a[1])[0][0]
                : '-'}
            </div>
            <div className="text-[11px] text-slate-500 mt-0.5">Most common response</div>
          </div>
        </div>
      )}

      {/* 3. Compound Filter Bar */}
      <div className="p-3 bg-slate-900 border border-slate-800 rounded space-y-3">
        <div className="flex flex-wrap items-center gap-3">
          {/* Free-text search */}
          <div className="flex-1 min-w-[220px] relative">
            <Search className="h-4 w-4 absolute left-3 top-2.5 text-slate-400" />
            <input
              type="text"
              placeholder="Search url, path, headers, bodies, tags..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && fetchHistory()}
              className="w-full pl-9 pr-3 py-1.5 text-xs bg-slate-950 border border-slate-800 rounded text-slate-200 placeholder-slate-500 focus:outline-none focus:border-sky-500"
            />
          </div>

          {/* Method Filter */}
          <select
            value={filterMethod}
            onChange={(e) => setFilterMethod(e.target.value)}
            className="px-2.5 py-1.5 text-xs bg-slate-950 border border-slate-800 rounded text-slate-300 focus:outline-none focus:border-sky-500"
          >
            <option value="">All Methods</option>
            <option value="GET">GET</option>
            <option value="POST">POST</option>
            <option value="PUT">PUT</option>
            <option value="DELETE">DELETE</option>
            <option value="PATCH">PATCH</option>
            <option value="OPTIONS">OPTIONS</option>
            <option value="HEAD">HEAD</option>
          </select>

          {/* Status Range */}
          <select
            value={filterStatus}
            onChange={(e) => setFilterStatus(e.target.value)}
            className="px-2.5 py-1.5 text-xs bg-slate-950 border border-slate-800 rounded text-slate-300 focus:outline-none focus:border-sky-500"
          >
            <option value="">All Statuses</option>
            <option value="2xx">2xx Success</option>
            <option value="3xx">3xx Redirect</option>
            <option value="4xx">4xx Client Error</option>
            <option value="5xx">5xx Server Error</option>
            <option value="200">200 OK</option>
            <option value="302">302 Found</option>
            <option value="401">401 Unauthorized</option>
            <option value="403">403 Forbidden</option>
            <option value="404">404 Not Found</option>
            <option value="500">500 Server Error</option>
          </select>

          {/* Source Filter */}
          <select
            value={filterSource}
            onChange={(e) => setFilterSource(e.target.value)}
            className="px-2.5 py-1.5 text-xs bg-slate-950 border border-slate-800 rounded text-slate-300 focus:outline-none focus:border-sky-500"
          >
            <option value="">All Sources</option>
            <option value="BURP">Burp Suite</option>
            <option value="RECON">Reconnaissance</option>
            <option value="MANUAL">Manual Testing</option>
            <option value="EXTERNAL_TOOL">External Tools</option>
          </select>

          {/* Scope Filter */}
          <select
            value={filterScope}
            onChange={(e) => setFilterScope(e.target.value)}
            className="px-2.5 py-1.5 text-xs bg-slate-950 border border-slate-800 rounded text-slate-300 focus:outline-none focus:border-sky-500"
          >
            <option value="">All Scopes</option>
            <option value="IN_SCOPE">In Scope</option>
            <option value="OUT_OF_SCOPE">Out of Scope</option>
          </select>

          {/* Min Observations */}
          <select
            value={filterMinObs}
            onChange={(e) => setFilterMinObs(e.target.value)}
            className="px-2.5 py-1.5 text-xs bg-slate-950 border border-slate-800 rounded text-slate-300 focus:outline-none focus:border-sky-500"
          >
            <option value="">Any Observations</option>
            <option value="2">&gt;= 2 Observations (Repeated)</option>
            <option value="5">&gt;= 5 Observations</option>
          </select>

          {(filterMethod || filterStatus || filterSource || filterScope || filterMinObs || searchQuery) && (
            <button
              onClick={() => {
                setFilterMethod('');
                setFilterStatus('');
                setFilterSource('');
                setFilterScope('');
                setFilterMinObs('');
                setSearchQuery('');
              }}
              className="text-xs text-sky-400 hover:text-sky-300 underline"
            >
              Reset Filters
            </button>
          )}
        </div>
      </div>

      {/* 4. History Entries Table */}
      <div className="bg-slate-900 border border-slate-800 rounded overflow-hidden">
        <div className="px-4 py-3 border-b border-slate-800 flex items-center justify-between">
          <div className="text-xs font-semibold text-slate-200">
            Recorded HTTP History Entries ({historyItems.length} of {totalCount})
          </div>
          <div className="text-[11px] text-slate-400">
            Click any row to inspect canonical request/response and observation timeline
          </div>
        </div>

        {loading ? (
          <div className="p-8 text-center text-xs text-slate-400 flex items-center justify-center gap-2">
            <RefreshCw className="h-4 w-4 animate-spin text-sky-400" />
            Loading persistent history entries...
          </div>
        ) : historyItems.length === 0 ? (
          <div className="p-8 text-center text-xs text-slate-400">
            No HTTP History entries found. Ingest a Burp export or sync existing transactions to populate history.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-950 text-slate-400 uppercase font-mono text-[11px] border-b border-slate-800">
                <tr>
                  <th className="py-2.5 px-3">Method</th>
                  <th className="py-2.5 px-3">Host & Path</th>
                  <th className="py-2.5 px-3 text-center">Status</th>
                  <th className="py-2.5 px-3 text-center">Obs</th>
                  <th className="py-2.5 px-3">Source</th>
                  <th className="py-2.5 px-3">Scope</th>
                  <th className="py-2.5 px-3">Last Seen</th>
                  <th className="py-2.5 px-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {historyItems.map((entry) => {
                  const isSelected = selectedEntry?.history_id === entry.history_id;
                  const isMultiObs = entry.observation_count > 1;

                  return (
                    <tr
                      key={entry.history_id}
                      onClick={() => handleSelectEntry(entry)}
                      className={`cursor-pointer transition-colors ${
                        isSelected ? 'bg-sky-950/40 hover:bg-sky-950/60' : 'hover:bg-slate-800/50'
                      }`}
                    >
                      <td className="py-2 px-3 whitespace-nowrap">
                        {getMethodBadge(entry.method)}
                      </td>
                      <td className="py-2 px-3 max-w-[340px]">
                        <div className="font-mono text-white truncate" title={entry.url}>
                          {entry.host}
                          <span className="text-sky-300">{entry.path}</span>
                          {entry.query_string && (
                            <span className="text-amber-400/80">?{entry.query_string}</span>
                          )}
                        </div>
                      </td>
                      <td className="py-2 px-3 text-center whitespace-nowrap">
                        {getStatusBadge(entry.response_status)}
                      </td>
                      <td className="py-2 px-3 text-center whitespace-nowrap">
                        <span
                          className={`px-1.5 py-0.5 rounded text-[11px] font-mono ${
                            isMultiObs
                              ? 'bg-indigo-950 text-indigo-300 border border-indigo-800 font-bold'
                              : 'bg-slate-800 text-slate-400'
                          }`}
                        >
                          {entry.observation_count}x
                        </span>
                      </td>
                      <td className="py-2 px-3 whitespace-nowrap">
                        <span className="px-2 py-0.5 rounded text-[10px] bg-slate-800 text-slate-300 font-mono">
                          {entry.primary_source}
                        </span>
                      </td>
                      <td className="py-2 px-3 whitespace-nowrap">
                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-mono ${
                            entry.scope_state === 'IN_SCOPE'
                              ? 'bg-emerald-950 text-emerald-300 border border-emerald-800'
                              : 'bg-rose-950 text-rose-300 border border-rose-800'
                          }`}
                        >
                          {entry.scope_state}
                        </span>
                      </td>
                      <td className="py-2 px-3 whitespace-nowrap text-slate-400 font-mono text-[11px]">
                        {new Date(entry.last_seen).toLocaleTimeString([], {
                          hour: '2-digit',
                          minute: '2-digit',
                          second: '2-digit'
                        })}
                      </td>
                      <td className="py-2 px-3 text-right whitespace-nowrap">
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            handleSelectEntry(entry);
                          }}
                          className="px-2 py-1 text-[11px] bg-slate-800 hover:bg-slate-700 text-sky-400 rounded transition-colors inline-flex items-center gap-1"
                        >
                          <Eye className="h-3 w-3" />
                          <span>Inspect</span>
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* 5. Detail Inspector Drawer */}
      {selectedEntry && (
        <div className="bg-slate-900 border border-slate-800 rounded p-4 space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-3 border-b border-slate-800 gap-2">
            <div className="flex items-center gap-2">
              {getMethodBadge(selectedEntry.method)}
              <span className="font-mono text-sm font-semibold text-white break-all">
                {selectedEntry.url}
              </span>
              <button
                onClick={() => copyToClipboard(selectedEntry.url)}
                className="text-slate-400 hover:text-white p-1"
                title="Copy URL"
              >
                <Copy className="h-3.5 w-3.5" />
              </button>
            </div>
            <div className="flex items-center gap-2">
              {selectedEntry.observation_count > 1 && (
                <button
                  onClick={() => setShowComparator(true)}
                  className="px-2.5 py-1 text-xs bg-indigo-600 hover:bg-indigo-500 text-white rounded transition-colors flex items-center gap-1.5"
                >
                  <Split className="h-3.5 w-3.5" />
                  <span>Compare Observations</span>
                </button>
              )}
              <button
                onClick={() => setSelectedEntry(null)}
                className="text-slate-400 hover:text-white text-xs px-2 py-1 bg-slate-800 rounded"
              >
                Close Drawer
              </button>
            </div>
          </div>

          {/* Sub-tab Navigation */}
          <div className="flex items-center gap-2 border-b border-slate-800 pb-2 text-xs">
            <button
              onClick={() => setInspectorTab('request')}
              className={`px-3 py-1 rounded transition-colors ${
                inspectorTab === 'request' ? 'bg-sky-600 text-white' : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              Request Details
            </button>
            <button
              onClick={() => setInspectorTab('response')}
              className={`px-3 py-1 rounded transition-colors ${
                inspectorTab === 'response' ? 'bg-sky-600 text-white' : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              Response Snapshot
            </button>
            <button
              onClick={() => setInspectorTab('timeline')}
              className={`px-3 py-1 rounded transition-colors flex items-center gap-1 ${
                inspectorTab === 'timeline' ? 'bg-sky-600 text-white' : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <Clock className="h-3 w-3" />
              <span>Observation Timeline ({selectedEntry.observation_count})</span>
            </button>
            {redirectChain && (
              <button
                onClick={() => setInspectorTab('redirects')}
                className={`px-3 py-1 rounded transition-colors flex items-center gap-1 ${
                  inspectorTab === 'redirects' ? 'bg-sky-600 text-white' : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                <GitBranch className="h-3 w-3" />
                <span>Redirect Chain ({redirectChain.total_hops} hops)</span>
              </button>
            )}
          </div>

          {/* Tab 1: Request Details */}
          {inspectorTab === 'request' && (
            <div className="space-y-3 text-xs">
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 p-2 bg-slate-950 rounded font-mono text-[11px]">
                <div>
                  <span className="text-slate-500">Scheme:</span> {selectedEntry.scheme}
                </div>
                <div>
                  <span className="text-slate-500">Host:</span> {selectedEntry.host}
                </div>
                <div>
                  <span className="text-slate-500">Port:</span> {selectedEntry.port}
                </div>
                <div>
                  <span className="text-slate-500">Body Length:</span> {selectedEntry.request_length} B
                </div>
              </div>

              {/* Request Headers */}
              <div>
                <div className="font-semibold text-slate-300 mb-1.5">Request Headers ({selectedEntry.request_headers?.length || 0})</div>
                <div className="bg-slate-950 p-2.5 rounded max-h-48 overflow-y-auto font-mono text-[11px] text-slate-300 divide-y divide-slate-800/50">
                  {selectedEntry.request_headers?.map((h, i) => (
                    <div key={i} className="py-1 flex items-start gap-2">
                      <span className="text-sky-400 shrink-0">{h.name}:</span>
                      <span className="text-slate-300 break-all">{h.value}</span>
                    </div>
                  ))}
                  {(!selectedEntry.request_headers || selectedEntry.request_headers.length === 0) && (
                    <div className="text-slate-500">No request headers recorded</div>
                  )}
                </div>
              </div>

              {/* Request Body */}
              {selectedEntry.request_body && (
                <div>
                  <div className="font-semibold text-slate-300 mb-1.5">Request Body</div>
                  {/* Safe rendering: preformatted string, no active script execution */}
                  <pre className="bg-slate-950 p-2.5 rounded max-h-48 overflow-y-auto font-mono text-[11px] text-slate-200 whitespace-pre-wrap break-all">
                    {selectedEntry.request_body}
                  </pre>
                </div>
              )}
            </div>
          )}

          {/* Tab 2: Response Snapshot */}
          {inspectorTab === 'response' && (
            <div className="space-y-3 text-xs">
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 p-2 bg-slate-950 rounded font-mono text-[11px]">
                <div>
                  <span className="text-slate-500">Status:</span> {selectedEntry.response_status} {selectedEntry.response_status_text}
                </div>
                <div>
                  <span className="text-slate-500">Content-Type:</span> {selectedEntry.content_type || 'none'}
                </div>
                <div>
                  <span className="text-slate-500">Response Size:</span> {selectedEntry.response_length} B
                </div>
                <div>
                  <span className="text-slate-500">Authorized:</span>{' '}
                  <span className="text-rose-400 font-bold">{selectedEntry.authorization_state}</span>
                </div>
              </div>

              {/* Response Headers */}
              <div>
                <div className="font-semibold text-slate-300 mb-1.5">Response Headers ({selectedEntry.response_headers?.length || 0})</div>
                <div className="bg-slate-950 p-2.5 rounded max-h-48 overflow-y-auto font-mono text-[11px] text-slate-300 divide-y divide-slate-800/50">
                  {selectedEntry.response_headers?.map((h, i) => (
                    <div key={i} className="py-1 flex items-start gap-2">
                      <span className="text-emerald-400 shrink-0">{h.name}:</span>
                      <span className="text-slate-300 break-all">{h.value}</span>
                    </div>
                  ))}
                  {(!selectedEntry.response_headers || selectedEntry.response_headers.length === 0) && (
                    <div className="text-slate-500">No response headers recorded</div>
                  )}
                </div>
              </div>

              {/* Response Body - Escaped Safe Rendering */}
              <div>
                <div className="font-semibold text-slate-300 mb-1.5">Response Payload (Safe Plain Text)</div>
                <pre className="bg-slate-950 p-2.5 rounded max-h-56 overflow-y-auto font-mono text-[11px] text-slate-200 whitespace-pre-wrap break-all">
                  {selectedEntry.response_body || '[Empty or Binary Response]'}
                </pre>
              </div>
            </div>
          )}

          {/* Tab 3: Observation Timeline */}
          {inspectorTab === 'timeline' && (
            <div className="space-y-3 text-xs">
              <div className="text-slate-400 text-[11px]">
                Chronological observation history across all tools and capture sessions.
              </div>

              {loadingTimeline ? (
                <div className="p-4 text-center text-slate-500">Loading timeline...</div>
              ) : timeline.length === 0 ? (
                <div className="p-4 text-center text-slate-500">No observation records found</div>
              ) : (
                <div className="space-y-2">
                  {timeline.map((obs, idx) => (
                    <div
                      key={obs.observation_id}
                      className="p-3 bg-slate-950 border border-slate-800 rounded flex flex-col md:flex-row md:items-center justify-between gap-2"
                    >
                      <div className="flex items-center gap-3">
                        <span className="text-slate-500 font-mono text-[11px]">#{idx + 1}</span>
                        <div>
                          <div className="font-mono text-xs text-white flex items-center gap-2">
                            <span>{obs.observation_id}</span>
                            <span className="px-1.5 py-0.2 text-[10px] bg-sky-950 text-sky-400 border border-sky-800 rounded">
                              {obs.source}
                            </span>
                          </div>
                          <div className="text-[11px] text-slate-500 mt-0.5">
                            Observed: {new Date(obs.observed_at).toLocaleString()}
                          </div>
                        </div>
                      </div>

                      <div className="flex items-center gap-3">
                        {getStatusBadge(obs.response_status)}
                        <span className="text-slate-400 font-mono text-[11px]">{obs.response_size} B</span>

                        {/* Diff Flags */}
                        <div className="flex items-center gap-1">
                          {obs.diff_flags?.map((f, i) => (
                            <span
                              key={i}
                              className={`px-1.5 py-0.5 text-[10px] font-mono rounded ${
                                f === 'IDENTICAL'
                                  ? 'bg-slate-800 text-slate-400'
                                  : 'bg-amber-950 text-amber-300 border border-amber-800'
                              }`}
                            >
                              {f}
                            </span>
                          ))}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Tab 4: Redirect Chain */}
          {inspectorTab === 'redirects' && redirectChain && (
            <div className="space-y-3 text-xs">
              <div className="flex items-center gap-2">
                <span className="text-slate-400 font-mono text-[11px]">Chain ID: {redirectChain.chain_id}</span>
                {redirectChain.is_loop && (
                  <span className="px-2 py-0.5 bg-rose-950 text-rose-300 border border-rose-800 rounded text-[10px] font-mono">
                    REDIRECT LOOP DETECTED
                  </span>
                )}
              </div>

              <div className="space-y-2">
                {redirectChain.hops?.map((hop) => (
                  <div
                    key={hop.hop_number}
                    className="p-3 bg-slate-950 border border-slate-800 rounded flex items-center gap-3 text-xs"
                  >
                    <span className="px-2 py-0.5 bg-sky-950 text-sky-400 border border-sky-800 rounded font-mono font-bold">
                      Hop {hop.hop_number}
                    </span>
                    {getStatusBadge(hop.status_code)}
                    <div className="flex-1 font-mono text-white truncate">
                      <span className="text-slate-500">Location:</span> {hop.location}
                    </div>
                    {hop.target_history_id ? (
                      <span className="text-[10px] text-emerald-400 font-mono">Linked in History ✓</span>
                    ) : (
                      <span className="text-[10px] text-slate-500 font-mono">Unobserved Destination</span>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* 6. Observation Comparator Modal */}
      {showComparator && (
        <div className="fixed inset-0 z-50 bg-black/80 flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-lg max-w-4xl w-full max-h-[90vh] overflow-y-auto p-6 space-y-5">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div className="flex items-center gap-2">
                <Split className="h-5 w-5 text-indigo-400" />
                <h3 className="text-lg font-bold text-white">Observation Delta Comparator</h3>
              </div>
              <button
                onClick={() => {
                  setShowComparator(false);
                  setComparisonResult(null);
                }}
                className="text-slate-400 hover:text-white"
              >
                ✕
              </button>
            </div>

            {/* Selectors */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">
                  Base Observation
                </label>
                <select
                  value={compareBaseId}
                  onChange={(e) => setCompareBaseId(e.target.value)}
                  className="w-full px-3 py-1.5 text-xs bg-slate-950 border border-slate-800 rounded text-slate-200 focus:outline-none focus:border-indigo-500"
                >
                  {timeline.map((o) => (
                    <option key={o.observation_id} value={o.observation_id}>
                      {o.observation_id} ({new Date(o.observed_at).toLocaleTimeString()}) - Status: {o.response_status}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">
                  Compare Observation
                </label>
                <select
                  value={compareTargetId}
                  onChange={(e) => setCompareTargetId(e.target.value)}
                  className="w-full px-3 py-1.5 text-xs bg-slate-950 border border-slate-800 rounded text-slate-200 focus:outline-none focus:border-indigo-500"
                >
                  {timeline.map((o) => (
                    <option key={o.observation_id} value={o.observation_id}>
                      {o.observation_id} ({new Date(o.observed_at).toLocaleTimeString()}) - Status: {o.response_status}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="flex justify-end">
              <button
                onClick={handleRunComparison}
                disabled={comparing || !compareBaseId || !compareTargetId}
                className="px-4 py-1.5 text-xs bg-indigo-600 hover:bg-indigo-500 text-white rounded transition-colors disabled:opacity-50 flex items-center gap-1.5"
              >
                <Split className={`h-3.5 w-3.5 ${comparing ? 'animate-spin' : ''}`} />
                <span>{comparing ? 'Comparing...' : 'Run Deterministic Comparison'}</span>
              </button>
            </div>

            {/* Comparison Results */}
            {comparisonResult && (
              <div className="space-y-4 pt-3 border-t border-slate-800 text-xs">
                {/* Status Badges */}
                <div className="flex items-center gap-2">
                  <span className="font-semibold text-slate-300">Diff Flags:</span>
                  {comparisonResult.diff_flags?.map((f, i) => (
                    <span
                      key={i}
                      className={`px-2 py-0.5 text-xs font-mono rounded ${
                        f === 'IDENTICAL'
                          ? 'bg-emerald-950 text-emerald-300 border border-emerald-800'
                          : 'bg-amber-950 text-amber-300 border border-amber-800'
                      }`}
                    >
                      {f}
                    </span>
                  ))}
                </div>

                {/* Summary Table */}
                <table className="w-full text-left font-mono text-[11px] bg-slate-950 rounded border border-slate-800">
                  <thead className="text-slate-400 border-b border-slate-800">
                    <tr>
                      <th className="p-2">Property</th>
                      <th className="p-2">Base Observation</th>
                      <th className="p-2">Compare Observation</th>
                      <th className="p-2">Drift State</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800">
                    <tr>
                      <td className="p-2 text-slate-400">Response Status</td>
                      <td className="p-2 text-white">{comparisonResult.base_status}</td>
                      <td className="p-2 text-white">{comparisonResult.compare_status}</td>
                      <td className="p-2">
                        {comparisonResult.status_changed ? (
                          <span className="text-amber-400 font-bold">CHANGED</span>
                        ) : (
                          <span className="text-emerald-400">IDENTICAL</span>
                        )}
                      </td>
                    </tr>
                    <tr>
                      <td className="p-2 text-slate-400">Content-Type</td>
                      <td className="p-2 text-white">{comparisonResult.base_content_type || 'none'}</td>
                      <td className="p-2 text-white">{comparisonResult.compare_content_type || 'none'}</td>
                      <td className="p-2">
                        {comparisonResult.content_type_changed ? (
                          <span className="text-amber-400 font-bold">CHANGED</span>
                        ) : (
                          <span className="text-emerald-400">IDENTICAL</span>
                        )}
                      </td>
                    </tr>
                    <tr>
                      <td className="p-2 text-slate-400">Body Size Delta</td>
                      <td className="p-2 text-white">-</td>
                      <td className="p-2 text-white">{comparisonResult.body_size_diff} B</td>
                      <td className="p-2">
                        {comparisonResult.body_size_diff !== 0 ? (
                          <span className="text-amber-400 font-bold">MUTATED</span>
                        ) : (
                          <span className="text-emerald-400">SAME SIZE</span>
                        )}
                      </td>
                    </tr>
                  </tbody>
                </table>

                {/* Headers Delta */}
                {comparisonResult.headers_added?.length > 0 && (
                  <div>
                    <div className="font-semibold text-emerald-400 mb-1">Headers Added in Compare</div>
                    <div className="bg-slate-950 p-2 rounded font-mono text-[11px] text-emerald-300">
                      {comparisonResult.headers_added.map((h, i) => (
                        <div key={i}>+ {h.name}: {h.value}</div>
                      ))}
                    </div>
                  </div>
                )}

                {comparisonResult.headers_removed?.length > 0 && (
                  <div>
                    <div className="font-semibold text-rose-400 mb-1">Headers Removed in Compare</div>
                    <div className="bg-slate-950 p-2 rounded font-mono text-[11px] text-rose-300">
                      {comparisonResult.headers_removed.map((h, i) => (
                        <div key={i}>- {h.name}: {h.value}</div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Unified Diff Snippet */}
                {comparisonResult.body_diff_snippet && (
                  <div>
                    <div className="font-semibold text-slate-300 mb-1">Unified Body Diff</div>
                    <pre className="bg-slate-950 p-3 rounded font-mono text-[11px] text-amber-200 whitespace-pre-wrap max-h-60 overflow-y-auto">
                      {comparisonResult.body_diff_snippet}
                    </pre>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
