import React, { useState, useEffect, useMemo } from 'react';
import {
  FileText,
  Shield,
  Layers,
  Search,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Ban,
  Clock,
  RotateCcw,
  ExternalLink,
  Code2,
  Hash,
  Activity,
  ArrowRight,
  Filter,
  RefreshCw,
  Terminal,
  Database
} from 'lucide-react';
import {
  fetchOperations,
  fetchOperation,
  fetchOperationResults,
  fetchOperationEvents,
  retryOperation,
} from '../api/operations';

/**
 * OperationResultsWorkspaceView - Unified Results Presentation & Traceability (Stage 367)
 *
 * Provides deep inspection across Operation summaries, normalized findings, cryptographic
 * evidence artifacts, observations, and chronological execution timelines.
 */
export default function OperationResultsWorkspaceView({
  selectedOperationId = null,
  onSelectOperation = null,
  onNavigate = null,
}) {
  const [operations, setOperations] = useState([]);
  const [activeOpId, setActiveOpId] = useState(selectedOperationId);
  const [activeOperation, setActiveOperation] = useState(null);
  const [results, setResults] = useState(null);
  const [events, setEvents] = useState([]);
  const [loadingList, setLoadingList] = useState(true);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [activeCategoryTab, setActiveCategoryTab] = useState('overview'); // overview, findings, evidence, observations, timeline, raw

  // Load operation list
  const loadOperations = async () => {
    setLoadingList(true);
    try {
      const res = await fetchOperations({ limit: 100 });
      setOperations(res.items || []);
      if (!activeOpId && res.items && res.items.length > 0) {
        setActiveOpId(res.items[0].operation_id);
      }
    } catch (err) {
      console.error('Failed to load operations list:', err);
    } finally {
      setLoadingList(false);
    }
  };

  useEffect(() => {
    loadOperations();
  }, []);

  // Sync prop changes
  useEffect(() => {
    if (selectedOperationId) {
      setActiveOpId(selectedOperationId);
    }
  }, [selectedOperationId]);

  // Load active operation detail, results, and events
  useEffect(() => {
    if (!activeOpId) {
      setActiveOperation(null);
      setResults(null);
      setEvents([]);
      return;
    }

    setLoadingDetail(true);
    Promise.all([
      fetchOperation(activeOpId).catch(() => null),
      fetchOperationResults(activeOpId).catch(() => null),
      fetchOperationEvents(activeOpId).catch(() => []),
    ])
      .then(([opData, resData, evtsData]) => {
        setActiveOperation(opData);
        setResults(resData);
        setEvents(evtsData || []);
      })
      .finally(() => {
        setLoadingDetail(false);
      });
  }, [activeOpId]);

  const handleSelectOp = (id) => {
    setActiveOpId(id);
    if (onSelectOperation) {
      onSelectOperation(id);
    }
  };

  // Filtered list
  const filteredOperations = useMemo(() => {
    return operations.filter((op) => {
      if (statusFilter !== 'ALL' && op.status !== statusFilter) return false;
      if (searchQuery) {
        const q = searchQuery.toLowerCase();
        const matchId = op.operation_id?.toLowerCase().includes(q);
        const matchCap = op.capability_id?.toLowerCase().includes(q);
        const matchAct = op.action_id?.toLowerCase().includes(q);
        const matchTarget = op.target?.toLowerCase().includes(q);
        if (!matchId && !matchCap && !matchAct && !matchTarget) return false;
      }
      return true;
    });
  }, [operations, statusFilter, searchQuery]);

  const renderStatusBadge = (st) => {
    if (st === 'COMPLETED_SUCCESS') {
      return (
        <span className="bg-emerald-950 text-emerald-300 border border-emerald-800 px-2 py-0.5 rounded text-[10px] font-bold">
          COMPLETED
        </span>
      );
    }
    if (st === 'COMPLETED_WITH_WARNINGS') {
      return (
        <span className="bg-yellow-950 text-yellow-300 border border-yellow-800 px-2 py-0.5 rounded text-[10px] font-bold">
          WARNINGS
        </span>
      );
    }
    if (st === 'FAILED') {
      return (
        <span className="bg-red-950 text-red-300 border border-red-800 px-2 py-0.5 rounded text-[10px] font-bold">
          FAILED
        </span>
      );
    }
    if (st === 'CANCELLED') {
      return (
        <span className="bg-gray-800 text-gray-400 border border-gray-700 px-2 py-0.5 rounded text-[10px] font-bold">
          CANCELLED
        </span>
      );
    }
    return (
      <span className="bg-cyan-950 text-cyan-300 border border-cyan-800 px-2 py-0.5 rounded text-[10px] font-bold">
        {st}
      </span>
    );
  };

  return (
    <div className="flex h-[calc(100vh-112px)] overflow-hidden bg-gray-950 text-gray-200">
      {/* Left Sidebar: Operations Directory */}
      <div className="w-80 border-r border-gray-800 flex flex-col bg-gray-900/60 shrink-0">
        <div className="p-3 border-b border-gray-800 space-y-2">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-1.5">
              <Activity size={16} className="text-cyan-400" />
              <h2 className="text-xs font-bold text-gray-200 uppercase tracking-wider">
                Operation Runs ({operations.length})
              </h2>
            </div>
            <button
              onClick={loadOperations}
              className="text-gray-400 hover:text-cyan-400 p-1"
              title="Refresh runs"
            >
              <RefreshCw size={13} className={loadingList ? 'animate-spin' : ''} />
            </button>
          </div>

          {/* Search box */}
          <div className="relative">
            <Search size={12} className="absolute left-2.5 top-2.5 text-gray-500" />
            <input
              type="text"
              placeholder="Search operation, target, action..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full bg-gray-950 border border-gray-800 rounded pl-7 pr-2 py-1.5 text-xs text-gray-200 focus:outline-none focus:ring-1 focus:ring-cyan-500"
            />
          </div>

          {/* Status Filter */}
          <div className="flex gap-1 overflow-x-auto pb-1 text-[10px]">
            {['ALL', 'COMPLETED_SUCCESS', 'FAILED', 'RUNNING'].map((st) => (
              <button
                key={st}
                onClick={() => setStatusFilter(st)}
                className={`px-2 py-0.5 rounded transition ${
                  statusFilter === st
                    ? 'bg-cyan-950 text-cyan-300 font-bold border border-cyan-800'
                    : 'bg-gray-900 text-gray-400 hover:text-gray-200'
                }`}
              >
                {st === 'ALL' ? 'All' : st.replace('COMPLETED_', '')}
              </button>
            ))}
          </div>
        </div>

        {/* List of operations */}
        <div className="flex-1 overflow-y-auto divide-y divide-gray-800/60">
          {filteredOperations.length > 0 ? (
            filteredOperations.map((op) => {
              const isSelected = op.operation_id === activeOpId;
              return (
                <div
                  key={op.operation_id}
                  onClick={() => handleSelectOp(op.operation_id)}
                  className={`p-3 cursor-pointer transition flex flex-col gap-1 ${
                    isSelected
                      ? 'bg-cyan-950/40 border-l-2 border-cyan-400'
                      : 'hover:bg-gray-800/40'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-xs font-semibold text-gray-200">
                      {op.operation_id}
                    </span>
                    {renderStatusBadge(op.status)}
                  </div>

                  <div className="text-xs text-gray-300 font-medium truncate">
                    {op.action_id}
                  </div>

                  <div className="flex items-center justify-between text-[11px] text-gray-500">
                    <span className="truncate max-w-[150px] font-mono text-cyan-400">
                      {op.target || op.capability_id}
                    </span>
                    <span>{op.created_at ? op.created_at.slice(11, 19) : ''}</span>
                  </div>
                </div>
              );
            })
          ) : (
            <div className="p-6 text-center text-xs text-gray-500">
              No matching operations found
            </div>
          )}
        </div>
      </div>

      {/* Right Content Area: Results Workspace */}
      <div className="flex-1 flex flex-col overflow-y-auto">
        {loadingDetail && !activeOperation ? (
          <div className="flex-1 flex items-center justify-center text-gray-400 space-y-2 flex-col">
            <RefreshCw size={24} className="animate-spin text-cyan-400" />
            <span className="text-xs">Loading operational results...</span>
          </div>
        ) : activeOperation ? (
          <div className="p-6 space-y-6 max-w-6xl w-full mx-auto">
            {/* Header Card */}
            <div className="bg-gray-900 border border-gray-800 rounded-lg p-5 space-y-4">
              <div className="flex items-start justify-between">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-sm font-bold text-cyan-400">
                      {activeOperation.operation_id}
                    </span>
                    {renderStatusBadge(activeOperation.status)}
                    <span className="text-xs font-mono text-purple-400 bg-purple-950/60 border border-purple-900/60 px-2 py-0.5 rounded">
                      {activeOperation.capability_id}
                    </span>
                  </div>
                  <h1 className="text-lg font-bold text-gray-100 mt-1">
                    {activeOperation.action_id}
                  </h1>
                </div>

                <div className="text-right text-xs space-y-1">
                  <div className="flex items-center gap-1.5 text-gray-400 justify-end">
                    <Clock size={12} />
                    <span>Duration: {results ? `${results.duration_ms.toFixed(1)}ms` : '-'}</span>
                  </div>
                  <div className="text-[11px] text-gray-500">
                    Started: {activeOperation.started_at ? activeOperation.started_at.slice(0, 19).replace('T', ' ') : '-'}
                  </div>
                </div>
              </div>

              {/* Summary Banner */}
              {results?.summary && (
                <div className="p-3 bg-gray-950 border border-gray-800/80 rounded text-xs text-gray-300 leading-relaxed">
                  {results.summary}
                </div>
              )}

              {/* Warnings and Errors */}
              {results?.errors && results.errors.length > 0 && (
                <div className="p-3 bg-red-950/60 border border-red-800 rounded text-xs text-red-200 space-y-1">
                  <div className="font-bold flex items-center gap-1.5 text-red-400">
                    <XCircle size={14} /> Execution Errors
                  </div>
                  <ul className="list-disc list-inside space-y-0.5">
                    {results.errors.map((err, i) => (
                      <li key={i}>{err}</li>
                    ))}
                  </ul>
                </div>
              )}

              {results?.warnings && results.warnings.length > 0 && (
                <div className="p-3 bg-yellow-950/60 border border-yellow-800 rounded text-xs text-yellow-200 space-y-1">
                  <div className="font-bold flex items-center gap-1.5 text-yellow-400">
                    <AlertTriangle size={14} /> Warnings & Non-fatal Exceptions
                  </div>
                  <ul className="list-disc list-inside space-y-0.5">
                    {results.warnings.map((w, i) => (
                      <li key={i}>{w}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>

            {/* Category Navigation Tabs */}
            <div className="flex border-b border-gray-800 gap-4 text-xs font-semibold">
              {[
                { id: 'overview', label: 'Overview & Metrics', icon: Activity, count: null },
                { id: 'findings', label: 'Findings', icon: Shield, count: results?.findings?.length || 0 },
                { id: 'evidence', label: 'Evidence Artifacts', icon: Database, count: results?.evidence?.length || 0 },
                { id: 'observations', label: 'Observations', icon: Layers, count: results?.observations?.length || 0 },
                { id: 'timeline', label: 'Audit Timeline', icon: Clock, count: events.length },
                { id: 'raw', label: 'Technical Details', icon: Code2, count: null },
              ].map((tab) => {
                const Icon = tab.icon;
                const isSelected = activeCategoryTab === tab.id;
                return (
                  <button
                    key={tab.id}
                    onClick={() => setActiveCategoryTab(tab.id)}
                    className={`pb-2.5 flex items-center gap-1.5 border-b-2 transition ${
                      isSelected
                        ? 'border-cyan-500 text-cyan-400'
                        : 'border-transparent text-gray-400 hover:text-gray-200'
                    }`}
                  >
                    <Icon size={14} />
                    <span>{tab.label}</span>
                    {tab.count !== null && (
                      <span className={`text-[10px] px-1.5 py-0.2 rounded font-mono ${
                        tab.count > 0 ? 'bg-cyan-950 text-cyan-300' : 'bg-gray-800 text-gray-500'
                      }`}>
                        {tab.count}
                      </span>
                    )}
                  </button>
                );
              })}
            </div>

            {/* TAB CONTENT */}

            {/* 1. OVERVIEW & METRICS */}
            {activeCategoryTab === 'overview' && (
              <div className="space-y-4">
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  <div className="bg-gray-900 border border-gray-800 p-4 rounded-lg">
                    <span className="text-[11px] text-gray-500 uppercase tracking-wider font-semibold">Findings Detected</span>
                    <div className="text-2xl font-bold text-gray-100 mt-1">{results?.findings?.length || 0}</div>
                  </div>
                  <div className="bg-gray-900 border border-gray-800 p-4 rounded-lg">
                    <span className="text-[11px] text-gray-500 uppercase tracking-wider font-semibold">Evidence Traces</span>
                    <div className="text-2xl font-bold text-cyan-400 mt-1">{results?.evidence?.length || 0}</div>
                  </div>
                  <div className="bg-gray-900 border border-gray-800 p-4 rounded-lg">
                    <span className="text-[11px] text-gray-500 uppercase tracking-wider font-semibold">Observations</span>
                    <div className="text-2xl font-bold text-purple-400 mt-1">{results?.observations?.length || 0}</div>
                  </div>
                  <div className="bg-gray-900 border border-gray-800 p-4 rounded-lg">
                    <span className="text-[11px] text-gray-500 uppercase tracking-wider font-semibold">Execution Latency</span>
                    <div className="text-2xl font-bold text-emerald-400 mt-1">
                      {results ? `${results.duration_ms.toFixed(0)}ms` : '-'}
                    </div>
                  </div>
                </div>

                {/* Applied Parameters & Provenance */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="bg-gray-900 border border-gray-800 p-4 rounded-lg space-y-2">
                    <h3 className="text-xs font-bold text-gray-300 uppercase tracking-wider">Applied Parameters</h3>
                    <pre className="text-xs font-mono text-gray-300 bg-gray-950 p-3 rounded overflow-x-auto max-h-56">
                      {JSON.stringify(activeOperation.parameters, null, 2)}
                    </pre>
                  </div>

                  <div className="bg-gray-900 border border-gray-800 p-4 rounded-lg space-y-2">
                    <h3 className="text-xs font-bold text-gray-300 uppercase tracking-wider">Lineage & Provenance</h3>
                    <div className="space-y-1.5 text-xs text-gray-400">
                      <div><strong className="text-gray-300">Target:</strong> {activeOperation.target || 'N/A'}</div>
                      <div><strong className="text-gray-300">Project Context:</strong> {activeOperation.project_id || 'Global'}</div>
                      <div><strong className="text-gray-300">Safety Boundary:</strong> {results?.provenance?.boundary || 'OFFLINE_ONLY'}</div>
                      <div><strong className="text-gray-300">Engine Source:</strong> {results?.provenance?.engine || 'src/horizon/engines'}</div>
                      <div><strong className="text-gray-300">Parent Operation:</strong> {activeOperation.parent_operation_id || 'None (Initial Run)'}</div>
                    </div>
                  </div>
                </div>
              </div>
            )}

            {/* 2. FINDINGS TABLE */}
            {activeCategoryTab === 'findings' && (
              <div className="bg-gray-900 border border-gray-800 rounded-lg overflow-hidden">
                {results?.findings?.length > 0 ? (
                  <table className="w-full text-left text-xs text-gray-300">
                    <thead className="bg-gray-950 text-[11px] text-gray-400 uppercase tracking-wider border-b border-gray-800">
                      <tr>
                        <th className="py-2.5 px-3">Finding ID</th>
                        <th className="py-2.5 px-3">Title</th>
                        <th className="py-2.5 px-3">Severity</th>
                        <th className="py-2.5 px-3">Confidence</th>
                        <th className="py-2.5 px-3">Affected Endpoint</th>
                        <th className="py-2.5 px-3">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-800/60 font-mono">
                      {results.findings.map((f) => (
                        <tr key={f.finding_id} className="hover:bg-gray-800/40">
                          <td className="py-2 px-3 text-cyan-400 font-bold">{f.finding_id}</td>
                          <td className="py-2 px-3 font-sans text-gray-200">{f.title}</td>
                          <td className="py-2 px-3">
                            <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                              f.severity === 'CRITICAL' || f.severity === 'HIGH'
                                ? 'bg-red-950 text-red-300 border border-red-800'
                                : 'bg-yellow-950 text-yellow-300 border border-yellow-800'
                            }`}>
                              {f.severity}
                            </span>
                          </td>
                          <td className="py-2 px-3 text-gray-300">{(f.confidence * 100).toFixed(0)}%</td>
                          <td className="py-2 px-3 text-gray-400">{f.affected_endpoint || '-'}</td>
                          <td className="py-2 px-3 capitalize font-sans">{f.status}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                ) : (
                  <div className="p-8 text-center text-xs text-gray-500">
                    No security findings produced by this operation.
                  </div>
                )}
              </div>
            )}

            {/* 3. EVIDENCE ARTIFACTS */}
            {activeCategoryTab === 'evidence' && (
              <div className="space-y-3">
                {results?.evidence?.length > 0 ? (
                  results.evidence.map((ev) => (
                    <div key={ev.evidence_id} className="bg-gray-900 border border-gray-800 p-4 rounded-lg space-y-2">
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-2">
                          <span className="font-mono text-xs font-bold text-cyan-400">{ev.evidence_id}</span>
                          <span className="text-[11px] font-mono text-purple-400 bg-purple-950/60 border border-purple-900/60 px-1.5 py-0.2 rounded">
                            {ev.mime_type}
                          </span>
                        </div>
                        <span className="text-xs text-gray-500">{ev.byte_size} bytes</span>
                      </div>
                      <p className="text-xs text-gray-300">{ev.description}</p>
                      <div className="p-2 bg-gray-950 border border-gray-800 rounded font-mono text-[11px] text-gray-400 flex items-center gap-2">
                        <Hash size={13} className="text-cyan-400 shrink-0" />
                        <span className="truncate">SHA-256: {ev.hash_sha256}</span>
                      </div>
                      <div className="text-[10px] text-gray-500">
                        Provenance: <span className="font-mono text-gray-400">{ev.provenance}</span>
                      </div>
                    </div>
                  ))
                ) : (
                  <div className="p-8 bg-gray-900 border border-gray-800 rounded-lg text-center text-xs text-gray-500">
                    No cryptographic evidence artifacts recorded for this operation.
                  </div>
                )}
              </div>
            )}

            {/* 4. OBSERVATIONS */}
            {activeCategoryTab === 'observations' && (
              <div className="bg-gray-900 border border-gray-800 rounded-lg overflow-hidden">
                {results?.observations?.length > 0 ? (
                  <table className="w-full text-left text-xs text-gray-300">
                    <thead className="bg-gray-950 text-[11px] text-gray-400 uppercase tracking-wider border-b border-gray-800">
                      <tr>
                        <th className="py-2.5 px-3">Observation ID</th>
                        <th className="py-2.5 px-3">Category</th>
                        <th className="py-2.5 px-3">Subject</th>
                        <th className="py-2.5 px-3">Details</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-800/60 font-mono">
                      {results.observations.map((obs) => (
                        <tr key={obs.observation_id} className="hover:bg-gray-800/40">
                          <td className="py-2 px-3 text-cyan-400 font-bold">{obs.observation_id}</td>
                          <td className="py-2 px-3 text-purple-400 font-bold">{obs.category}</td>
                          <td className="py-2 px-3 text-gray-200">{obs.subject}</td>
                          <td className="py-2 px-3 text-gray-400 truncate max-w-xs">
                            {JSON.stringify(obs.details)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                ) : (
                  <div className="p-8 text-center text-xs text-gray-500">
                    No reconnaissance observations logged.
                  </div>
                )}
              </div>
            )}

            {/* 5. AUDIT TIMELINE */}
            {activeCategoryTab === 'timeline' && (
              <div className="bg-gray-900 border border-gray-800 rounded-lg p-4 space-y-3">
                <h3 className="text-xs font-bold text-gray-200 uppercase tracking-wider">Chronological Event Timeline</h3>
                {events.length > 0 ? (
                  <div className="space-y-2">
                    {events.map((evt) => (
                      <div key={evt.event_id} className="p-2.5 bg-gray-950 border border-gray-850 rounded flex items-start gap-3 text-xs">
                        <span className="font-mono text-gray-500 text-[11px] shrink-0 pt-0.5">
                          {evt.timestamp ? evt.timestamp.slice(11, 19) : ''}
                        </span>
                        <span className="font-mono text-cyan-400 font-bold text-[11px] shrink-0 pt-0.5">
                          [{evt.stage}]
                        </span>
                        <div className="flex-1 text-gray-300">
                          {evt.message}
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="p-4 text-center text-xs text-gray-500">No events recorded</div>
                )}
              </div>
            )}

            {/* 6. RAW TECHNICAL DETAILS */}
            {activeCategoryTab === 'raw' && (
              <div className="bg-gray-900 border border-gray-800 p-4 rounded-lg space-y-2">
                <h3 className="text-xs font-bold text-gray-200 uppercase tracking-wider">Raw Result Output</h3>
                <pre className="text-xs font-mono text-gray-300 bg-gray-950 p-4 rounded overflow-x-auto max-h-96">
                  {JSON.stringify(results?.raw_details || activeOperation.result || activeOperation, null, 2)}
                </pre>
              </div>
            )}
          </div>
        ) : (
          <div className="flex-1 flex items-center justify-center text-gray-500 text-xs">
            Select an operation from the directory to inspect results
          </div>
        )}
      </div>
    </div>
  );
}
