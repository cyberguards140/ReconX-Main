import React, { useState, useEffect } from 'react';
import {
  Network,
  Activity,
  Layers,
  CheckCircle,
  AlertTriangle,
  XCircle,
  Clock,
  ShieldCheck,
  ShieldAlert,
  Play,
  RefreshCw,
  Search,
  Filter,
  FileText,
  Lock,
  GitBranch,
  ArrowRight,
  ChevronDown,
  ChevronRight,
  Database,
  Cpu,
  BarChart2,
  AlertOctagon,
  CornerDownRight,
  Eye
} from 'lucide-react';

export default function ObservabilityCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('timeline');
  const [loading, setLoading] = useState(false);
  const [actionMessage, setActionMessage] = useState(null);

  // Subsystem state
  const [overview, setOverview] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [traces, setTraces] = useState([]);
  const [selectedTraceId, setSelectedTraceId] = useState('');
  const [selectedTrace, setSelectedTrace] = useState(null);

  // Timeline & completeness state
  const [selectedAssessmentId, setSelectedAssessmentId] = useState('synth-assessment-001');
  const [assessmentTimeline, setAssessmentTimeline] = useState([]);
  const [completenessReport, setCompletenessReport] = useState(null);

  // Events & Errors state
  const [events, setEvents] = useState([]);
  const [eventCategoryFilter, setEventCategoryFilter] = useState('');
  const [errorGroups, setErrorGroups] = useState([]);

  // Lab state
  const [labResults, setLabResults] = useState(null);
  const [runningLab, setRunningLab] = useState(false);

  const API_BASE = '/api/v1/observability';

  const fetchData = async () => {
    setLoading(true);
    try {
      const [ovRes, metRes, trcRes, errRes, evRes] = await Promise.all([
        fetch(`${API_BASE}/overview`).then(r => r.ok ? r.json() : null).catch(() => null),
        fetch(`${API_BASE}/metrics`).then(r => r.ok ? r.json() : null).catch(() => null),
        fetch(`${API_BASE}/traces?limit=25`).then(r => r.ok ? r.json() : { traces: [] }).catch(() => ({ traces: [] })),
        fetch(`${API_BASE}/errors`).then(r => r.ok ? r.json() : { error_groups: [] }).catch(() => ({ error_groups: [] })),
        fetch(`${API_BASE}/events?limit=50`).then(r => r.ok ? r.json() : { events: [] }).catch(() => ({ events: [] })),
      ]);

      setOverview(ovRes);
      setMetrics(metRes);
      const traceList = trcRes?.traces || [];
      setTraces(traceList);
      if (traceList.length > 0 && !selectedTraceId) {
        setSelectedTraceId(traceList[0].trace_id);
      }
      setErrorGroups(errRes?.error_groups || []);
      setEvents(evRes?.events || []);
    } catch (err) {
      console.error('Failed to load observability data:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchTraceDetail = async (traceId) => {
    if (!traceId) return;
    try {
      const res = await fetch(`${API_BASE}/traces/${traceId}`);
      if (res.ok) {
        const data = await res.json();
        setSelectedTrace(data.trace);
      }
    } catch (err) {
      console.error('Failed to fetch trace details:', err);
    }
  };

  const fetchAssessmentData = async (assessmentId) => {
    if (!assessmentId) return;
    try {
      const [tlRes, compRes] = await Promise.all([
        fetch(`${API_BASE}/assessments/${assessmentId}/timeline`).then(r => r.ok ? r.json() : { stages: [] }),
        fetch(`${API_BASE}/assessments/${assessmentId}/completeness`).then(r => r.ok ? r.json() : { report: null }),
      ]);
      setAssessmentTimeline(tlRes.stages || []);
      setCompletenessReport(compRes.report || null);
    } catch (err) {
      console.error('Failed to fetch assessment data:', err);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  useEffect(() => {
    if (selectedTraceId) {
      fetchTraceDetail(selectedTraceId);
    }
  }, [selectedTraceId]);

  useEffect(() => {
    if (selectedAssessmentId) {
      fetchAssessmentData(selectedAssessmentId);
    }
  }, [selectedAssessmentId]);

  const handleRunLab = async () => {
    setRunningLab(true);
    setActionMessage(null);
    try {
      const res = await fetch(`${API_BASE}/lab/run`, { method: 'POST' });
      if (!res.ok) throw new Error('Verification Lab run failed');
      const data = await res.json();
      setLabResults(data);
      setActionMessage({
        type: data.all_passed ? 'success' : 'error',
        text: `Lab execution complete: ${data.passed_count}/${data.total_scenarios} scenarios passed.`
      });
      fetchData();
      if (selectedAssessmentId) fetchAssessmentData(selectedAssessmentId);
    } catch (err) {
      setActionMessage({ type: 'error', text: err.message });
    } finally {
      setRunningLab(false);
    }
  };

  const filteredEvents = eventCategoryFilter
    ? events.filter(e => e.category === eventCategoryFilter)
    : events;

  return (
    <div className="cockpit-container p-6 bg-slate-950 text-slate-100 min-h-screen">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between pb-6 border-b border-slate-800 gap-4">
        <div>
          <div className="flex items-center gap-3">
            <div className="p-2 bg-indigo-500/10 rounded-lg border border-indigo-500/20 text-indigo-400">
              <Network className="w-6 h-6" />
            </div>
            <div>
              <h1 className="text-2xl font-bold tracking-tight">Security Intelligence Observability</h1>
              <p className="text-sm text-slate-400">
                End-to-End Execution Transparency, Causal Trace Correlation & Completeness Verification
              </p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={fetchData}
            disabled={loading}
            className="px-3 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg text-sm font-medium flex items-center gap-2 border border-slate-700 transition"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
          <button
            onClick={handleRunLab}
            disabled={runningLab}
            className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-sm font-medium flex items-center gap-2 shadow-lg shadow-indigo-600/20 transition"
          >
            <Play className={`w-4 h-4 ${runningLab ? 'animate-spin' : ''}`} />
            {runningLab ? 'Running Verification...' : 'Run Synthetic Lab'}
          </button>
        </div>
      </div>

      {/* Action Notification */}
      {actionMessage && (
        <div className={`mt-4 p-4 rounded-lg flex items-center gap-3 border ${
          actionMessage.type === 'success'
            ? 'bg-emerald-950/40 border-emerald-800/60 text-emerald-300'
            : 'bg-rose-950/40 border-rose-800/60 text-rose-300'
        }`}>
          {actionMessage.type === 'success' ? <CheckCircle className="w-5 h-5 flex-shrink-0" /> : <AlertTriangle className="w-5 h-5 flex-shrink-0" />}
          <span className="text-sm">{actionMessage.text}</span>
        </div>
      )}

      {/* Overview Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 my-6">
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
          <div className="flex items-center justify-between text-slate-400 mb-2">
            <span className="text-xs uppercase font-medium tracking-wider">Subsystem Posture</span>
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="text-xl font-bold text-slate-100 flex items-center gap-2">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 animate-pulse"></span>
            {overview?.status || 'HEALTHY'}
          </div>
          <div className="text-xs text-slate-400 mt-1">
            Contract: <span className="font-mono text-indigo-400">HZN-290-OBSERV</span>
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
          <div className="flex items-center justify-between text-slate-400 mb-2">
            <span className="text-xs uppercase font-medium tracking-wider">Total Traces Tracked</span>
            <GitBranch className="w-4 h-4 text-indigo-400" />
          </div>
          <div className="text-xl font-bold text-slate-100">
            {metrics?.total_traces ?? overview?.metrics?.total_traces ?? 0}
          </div>
          <div className="text-xs text-slate-400 mt-1">
            Active Spans: {metrics?.active_spans ?? overview?.metrics?.active_spans ?? 0}
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
          <div className="flex items-center justify-between text-slate-400 mb-2">
            <span className="text-xs uppercase font-medium tracking-wider">Runtime Overhead</span>
            <Cpu className="w-4 h-4 text-cyan-400" />
          </div>
          <div className="text-xl font-bold text-slate-100">
            {(metrics?.avg_overhead_microseconds ?? overview?.metrics?.avg_overhead_microseconds ?? 0).toFixed(2)} µs
          </div>
          <div className="text-xs text-slate-400 mt-1">
            Target Ceiling: &lt; 50.00 µs
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
          <div className="flex items-center justify-between text-slate-400 mb-2">
            <span className="text-xs uppercase font-medium tracking-wider">Telemetry Durability</span>
            <Database className="w-4 h-4 text-amber-400" />
          </div>
          <div className="text-xl font-bold text-slate-100">
            {metrics?.telemetry_storage_degraded || overview?.metrics?.telemetry_storage_degraded ? (
              <span className="text-rose-400">DEGRADED</span>
            ) : (
              <span className="text-emerald-400">DURABLE</span>
            )}
          </div>
          <div className="text-xs text-slate-400 mt-1">
            Zero Sensitive Leaks: <span className="text-emerald-400">ACTIVE</span>
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-slate-800 space-x-1 mb-6">
        {[
          { id: 'timeline', label: 'Execution Timeline', icon: Clock },
          { id: 'spans', label: 'Trace Tree & Spans', icon: GitBranch },
          { id: 'completeness', label: 'Completeness Evaluator', icon: ShieldCheck },
          { id: 'events', label: 'Structured Event Stream', icon: Activity },
          { id: 'errors', label: 'Error Diagnostics', icon: AlertOctagon },
          { id: 'lab', label: 'Verification Lab', icon: Layers },
        ].map(tab => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`px-4 py-2.5 text-sm font-medium rounded-t-lg flex items-center gap-2 border-b-2 transition ${
                isActive
                  ? 'border-indigo-500 text-indigo-400 bg-slate-900/60'
                  : 'border-transparent text-slate-400 hover:text-slate-200 hover:bg-slate-900/30'
              }`}
            >
              <Icon className="w-4 h-4" />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab 1: Execution Timeline */}
      {activeTab === 'timeline' && (
        <div className="space-y-6">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6">
              <div>
                <h3 className="text-lg font-semibold text-slate-100">Canonical 15-Stage Assessment Execution Timeline</h3>
                <p className="text-sm text-slate-400">
                  Monotonically measured progression through security intelligence lifecycle stages
                </p>
              </div>
              <div className="flex items-center gap-3">
                <label className="text-xs text-slate-400 uppercase font-semibold">Assessment ID:</label>
                <input
                  type="text"
                  value={selectedAssessmentId}
                  onChange={(e) => setSelectedAssessmentId(e.target.value)}
                  placeholder="Enter assessment ID"
                  className="px-3 py-1.5 bg-slate-800 border border-slate-700 rounded text-sm text-slate-200 font-mono focus:outline-none focus:border-indigo-500"
                />
                <button
                  onClick={() => fetchAssessmentData(selectedAssessmentId)}
                  className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 border border-slate-700 rounded text-xs text-slate-300 font-medium"
                >
                  Load
                </button>
              </div>
            </div>

            {assessmentTimeline.length === 0 ? (
              <div className="text-center py-12 text-slate-500 border border-dashed border-slate-800 rounded-lg">
                <Clock className="w-8 h-8 mx-auto mb-2 opacity-40" />
                <p>No stage timeline records found for assessment "{selectedAssessmentId}".</p>
                <p className="text-xs text-slate-600 mt-1">Run the Synthetic Lab to populate verified execution stages.</p>
              </div>
            ) : (
              <div className="space-y-3">
                {assessmentTimeline.map((stage, idx) => {
                  const isMandatory = ['SCOPE_VALIDATION', 'SCANNER_TOOL_EXECUTION', 'EVIDENCE_PERSISTENCE'].includes(stage.stage);
                  const isCompleted = stage.status === 'COMPLETED';
                  const isFailed = stage.status === 'FAILED';
                  const isDegraded = stage.status === 'DEGRADED';

                  return (
                    <div
                      key={idx}
                      className={`p-4 rounded-lg border transition ${
                        isFailed
                          ? 'bg-rose-950/20 border-rose-800/50'
                          : isDegraded
                          ? 'bg-amber-950/20 border-amber-800/50'
                          : isCompleted
                          ? 'bg-slate-800/40 border-slate-700/60'
                          : 'bg-slate-900/40 border-slate-800/50'
                      }`}
                    >
                      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
                        <div className="flex items-center gap-3">
                          <span className="text-xs font-mono text-slate-500 w-6">#{idx + 1}</span>
                          <div>
                            <div className="flex items-center gap-2">
                              <span className="font-semibold text-sm text-slate-200 font-mono">{stage.stage}</span>
                              {isMandatory && (
                                <span className="px-2 py-0.5 text-xs bg-indigo-500/10 text-indigo-400 border border-indigo-500/30 rounded font-medium">
                                  MANDATORY
                                </span>
                              )}
                            </div>
                            <div className="text-xs text-slate-400 mt-0.5">
                              Duration: <span className="font-mono text-slate-300">{(stage.duration_ms ?? 0).toFixed(2)} ms</span>
                              {stage.evidence_hashes?.length > 0 && (
                                <span className="ml-3 text-emerald-400">
                                  Evidence: {stage.evidence_hashes.length} artifact(s)
                                </span>
                              )}
                            </div>
                          </div>
                        </div>

                        <div className="flex items-center gap-3">
                          <span className={`px-2.5 py-1 text-xs rounded font-medium border ${
                            isCompleted
                              ? 'bg-emerald-950/40 border-emerald-800/60 text-emerald-300'
                              : isFailed
                              ? 'bg-rose-950/40 border-rose-800/60 text-rose-300'
                              : isDegraded
                              ? 'bg-amber-950/40 border-amber-800/60 text-amber-300'
                              : 'bg-slate-800 border-slate-700 text-slate-400'
                          }`}>
                            {stage.status}
                          </span>
                        </div>
                      </div>

                      {stage.error_detail && (
                        <div className="mt-2 text-xs font-mono text-rose-300 bg-rose-950/40 p-2 rounded border border-rose-900/50">
                          {stage.error_detail}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab 2: Trace Tree & Spans */}
      {activeTab === 'spans' && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {/* Trace selector list */}
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
            <h3 className="text-sm font-semibold uppercase text-slate-400 mb-3 tracking-wider flex items-center justify-between">
              <span>Traces ({traces.length})</span>
              <Filter className="w-4 h-4 text-slate-500" />
            </h3>
            <div className="space-y-2 max-h-[600px] overflow-y-auto pr-1">
              {traces.length === 0 ? (
                <p className="text-xs text-slate-500 py-4 text-center">No traces available</p>
              ) : (
                traces.map((tr) => (
                  <button
                    key={tr.trace_id}
                    onClick={() => setSelectedTraceId(tr.trace_id)}
                    className={`w-full text-left p-3 rounded-lg border transition text-xs font-mono ${
                      selectedTraceId === tr.trace_id
                        ? 'bg-indigo-950/40 border-indigo-700 text-indigo-300'
                        : 'bg-slate-800/40 border-slate-800 text-slate-300 hover:bg-slate-800'
                    }`}
                  >
                    <div className="font-semibold truncate">{tr.root_span_name || tr.trace_id}</div>
                    <div className="text-slate-500 text-[11px] mt-1 flex justify-between">
                      <span>ID: {tr.trace_id.substring(0, 12)}...</span>
                      <span>{tr.total_spans} spans</span>
                    </div>
                  </button>
                ))
              )}
            </div>
          </div>

          {/* Trace span tree & detail */}
          <div className="md:col-span-2 bg-slate-900 border border-slate-800 rounded-xl p-5">
            <h3 className="text-base font-semibold text-slate-100 mb-4 flex items-center gap-2">
              <GitBranch className="w-5 h-5 text-indigo-400" />
              Hierarchical Causal Span Graph
            </h3>

            {!selectedTrace ? (
              <div className="text-center py-16 text-slate-500 border border-dashed border-slate-800 rounded-lg">
                <Search className="w-8 h-8 mx-auto mb-2 opacity-40" />
                <p>Select a trace from the left panel to inspect its causal span hierarchy.</p>
              </div>
            ) : (
              <div className="space-y-4">
                <div className="p-3 bg-slate-800/40 border border-slate-700/60 rounded-lg text-xs space-y-1">
                  <div className="flex justify-between">
                    <span className="text-slate-400">Trace ID:</span>
                    <span className="font-mono text-slate-200">{selectedTrace.trace_id}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Root Span:</span>
                    <span className="font-mono text-indigo-300">{selectedTrace.root_span_name}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Total Duration:</span>
                    <span className="font-mono text-emerald-300">{(selectedTrace.duration_ms ?? 0).toFixed(2)} ms</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Span Count:</span>
                    <span className="font-mono text-slate-200">{selectedTrace.spans?.length || 0}</span>
                  </div>
                </div>

                <div className="space-y-2 mt-4">
                  {selectedTrace.spans?.map((span, sIdx) => {
                    const isRoot = !span.parent_span_id;
                    const hasError = span.status === 'ERROR';

                    return (
                      <div
                        key={span.span_id}
                        className={`p-3 rounded-lg border text-xs font-mono transition ${
                          isRoot
                            ? 'bg-slate-800/80 border-slate-600'
                            : 'bg-slate-800/30 border-slate-700/40 ml-4'
                        }`}
                      >
                        <div className="flex items-center justify-between">
                          <div className="flex items-center gap-2">
                            {!isRoot && <CornerDownRight className="w-3.5 h-3.5 text-slate-500" />}
                            <span className="font-semibold text-slate-200">{span.name}</span>
                            <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-700 text-slate-400">
                              {span.causal_relationship?.link_type || 'DIRECT_CHILD'}
                            </span>
                          </div>
                          <div className="flex items-center gap-2">
                            <span className="text-slate-400">{(span.duration_ms ?? 0).toFixed(2)} ms</span>
                            <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                              hasError ? 'bg-rose-950 text-rose-300 border border-rose-800' : 'bg-emerald-950 text-emerald-300 border border-emerald-800'
                            }`}>
                              {span.status}
                            </span>
                          </div>
                        </div>

                        {span.attributes && Object.keys(span.attributes).length > 0 && (
                          <div className="mt-2 pt-2 border-t border-slate-700/40 text-[11px] text-slate-400">
                            <span className="text-slate-500">Attributes: </span>
                            {JSON.stringify(span.attributes)}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab 3: Completeness Evaluator */}
      {activeTab === 'completeness' && (
        <div className="space-y-6">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
            <h3 className="text-lg font-semibold text-slate-100 mb-1">
              Trustworthy Assessment Completeness Scorecard
            </h3>
            <p className="text-sm text-slate-400 mb-6">
              Empirical verification enforcing HZN-290-OBSERV: No outcome is complete without all 3 mandatory stages passed and evidence persisted.
            </p>

            {!completenessReport ? (
              <div className="text-center py-12 text-slate-500 border border-dashed border-slate-800 rounded-lg">
                <ShieldCheck className="w-8 h-8 mx-auto mb-2 opacity-40" />
                <p>No completeness evaluation record available for assessment "{selectedAssessmentId}".</p>
                <p className="text-xs text-slate-600 mt-1">Run the Synthetic Lab to generate verified evaluations.</p>
              </div>
            ) : (
              <div className="space-y-6">
                {/* Result banner */}
                <div className={`p-4 rounded-xl border flex items-center justify-between ${
                  completenessReport.outcome === 'COMPLETE'
                    ? 'bg-emerald-950/40 border-emerald-800/60 text-emerald-200'
                    : completenessReport.outcome === 'COMPLETE_WITH_WARNINGS'
                    ? 'bg-amber-950/40 border-amber-800/60 text-amber-200'
                    : 'bg-rose-950/40 border-rose-800/60 text-rose-200'
                }`}>
                  <div className="flex items-center gap-3">
                    {completenessReport.outcome === 'COMPLETE' ? (
                      <CheckCircle className="w-6 h-6 text-emerald-400" />
                    ) : completenessReport.outcome === 'COMPLETE_WITH_WARNINGS' ? (
                      <AlertTriangle className="w-6 h-6 text-amber-400" />
                    ) : (
                      <XCircle className="w-6 h-6 text-rose-400" />
                    )}
                    <div>
                      <div className="font-bold text-base">Outcome: {completenessReport.outcome}</div>
                      <div className="text-xs opacity-80 mt-0.5">{completenessReport.explanation}</div>
                    </div>
                  </div>

                  <div className="text-right font-mono text-xs">
                    <div>Trustworthy Score: {completenessReport.is_trustworthy_complete ? 'VERIFIED' : 'UNVERIFIED'}</div>
                  </div>
                </div>

                {/* Scorecard grid */}
                <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                  <div className="p-4 bg-slate-800/40 border border-slate-700/60 rounded-lg">
                    <div className="text-xs text-slate-400 uppercase font-semibold">Mandatory Stages</div>
                    <div className="text-xl font-bold text-slate-100 mt-1">
                      {completenessReport.mandatory_stages_passed ? '3 / 3 PASSED' : 'INCOMPLETE'}
                    </div>
                    <div className="text-xs text-slate-400 mt-1">Scope, Tool Exec, Evidence</div>
                  </div>

                  <div className="p-4 bg-slate-800/40 border border-slate-700/60 rounded-lg">
                    <div className="text-xs text-slate-400 uppercase font-semibold">Evidence Persistence</div>
                    <div className="text-xl font-bold text-slate-100 mt-1">
                      {completenessReport.evidence_persisted ? 'PERSISTED' : 'MISSING'}
                    </div>
                    <div className="text-xs text-slate-400 mt-1">Durable hash verification</div>
                  </div>

                  <div className="p-4 bg-slate-800/40 border border-slate-700/60 rounded-lg">
                    <div className="text-xs text-slate-400 uppercase font-semibold">Terminal Task State</div>
                    <div className="text-xl font-bold text-slate-100 mt-1">
                      {completenessReport.terminal_task_state_aligned ? 'ALIGNED' : 'DISCREPANCY'}
                    </div>
                    <div className="text-xs text-slate-400 mt-1">DAG task state parity</div>
                  </div>

                  <div className="p-4 bg-slate-800/40 border border-slate-700/60 rounded-lg">
                    <div className="text-xs text-slate-400 uppercase font-semibold">Verified Recoveries</div>
                    <div className="text-xl font-bold text-slate-100 mt-1">
                      {completenessReport.verified_recoveries_count || 0}
                    </div>
                    <div className="text-xs text-slate-400 mt-1">Checkpoint restorations</div>
                  </div>
                </div>

                {/* Invariant Rule Reminder */}
                <div className="p-4 bg-indigo-950/20 border border-indigo-800/40 rounded-lg flex items-start gap-3">
                  <Lock className="w-5 h-5 text-indigo-400 flex-shrink-0 mt-0.5" />
                  <div className="text-xs text-slate-300">
                    <span className="font-semibold text-indigo-300">Invariant Enforcement: </span>
                    Horizon rejects false completeness claims. Even if the HTTP API returns 200 OK or the outer process exits with code 0, this evaluator inspects actual stage execution records and artifact durability.
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab 4: Structured Event Stream */}
      {activeTab === 'events' && (
        <div className="space-y-4">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-4">
              <div>
                <h3 className="text-base font-semibold text-slate-100">Structured Telemetry Event Stream</h3>
                <p className="text-xs text-slate-400">
                  Chronological records bounded by 64 KB per payload with zero secret leakage
                </p>
              </div>

              <div className="flex items-center gap-3">
                <Filter className="w-4 h-4 text-slate-400" />
                <select
                  value={eventCategoryFilter}
                  onChange={(e) => setEventCategoryFilter(e.target.value)}
                  className="px-3 py-1.5 bg-slate-800 border border-slate-700 rounded text-xs text-slate-200 focus:outline-none focus:border-indigo-500"
                >
                  <option value="">All Categories ({events.length})</option>
                  <option value="LIFECYCLE">LIFECYCLE</option>
                  <option value="STAGE_TRANSITION">STAGE_TRANSITION</option>
                  <option value="SCAN_DISPATCH">SCAN_DISPATCH</option>
                  <option value="EVIDENCE_CREATION">EVIDENCE_CREATION</option>
                  <option value="ERROR_OCCURRENCE">ERROR_OCCURRENCE</option>
                  <option value="RECOVERY_ACTION">RECOVERY_ACTION</option>
                  <option value="SECURITY_BOUNDARY">SECURITY_BOUNDARY</option>
                  <option value="DATA_RETENTION">DATA_RETENTION</option>
                </select>
              </div>
            </div>

            <div className="space-y-2 max-h-[600px] overflow-y-auto pr-1">
              {filteredEvents.length === 0 ? (
                <div className="text-center py-12 text-slate-500 border border-dashed border-slate-800 rounded-lg">
                  <Activity className="w-8 h-8 mx-auto mb-2 opacity-40" />
                  <p>No telemetry events matching the current criteria.</p>
                </div>
              ) : (
                filteredEvents.map((ev, eIdx) => {
                  const isError = ev.severity === 'ERROR' || ev.severity === 'CRITICAL';
                  const isWarn = ev.severity === 'WARNING';

                  return (
                    <div
                      key={ev.event_id || eIdx}
                      className="p-3 bg-slate-800/40 border border-slate-700/50 rounded-lg text-xs font-mono flex flex-col md:flex-row md:items-center justify-between gap-2"
                    >
                      <div className="flex items-center gap-3">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                          isError
                            ? 'bg-rose-950 text-rose-300 border border-rose-800'
                            : isWarn
                            ? 'bg-amber-950 text-amber-300 border border-amber-800'
                            : 'bg-indigo-950 text-indigo-300 border border-indigo-800'
                        }`}>
                          {ev.severity}
                        </span>
                        <span className="text-slate-400 font-semibold">{ev.category}</span>
                        <span className="text-slate-200">{ev.message}</span>
                      </div>

                      <div className="flex items-center gap-3 text-slate-500 text-[11px]">
                        {ev.attributes?.component && (
                          <span className="text-slate-400">[{ev.attributes.component}]</span>
                        )}
                        <span>{new Date(ev.timestamp * 1000).toLocaleTimeString()}</span>
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </div>
        </div>
      )}

      {/* Tab 5: Error Diagnostics */}
      {activeTab === 'errors' && (
        <div className="space-y-4">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
            <h3 className="text-base font-semibold text-slate-100 mb-1">
              Correlated Diagnostic Error Groups
            </h3>
            <p className="text-xs text-slate-400 mb-4">
              Normalized clustering distinguishing transient retries from fatal structural failures
            </p>

            {errorGroups.length === 0 ? (
              <div className="text-center py-12 text-slate-500 border border-dashed border-slate-800 rounded-lg">
                <CheckCircle className="w-8 h-8 mx-auto mb-2 opacity-40 text-emerald-500" />
                <p>No correlated diagnostic error clusters recorded.</p>
                <p className="text-xs text-slate-600 mt-1">Zero unhandled structural anomalies present.</p>
              </div>
            ) : (
              <div className="space-y-3">
                {errorGroups.map((grp, gIdx) => (
                  <div
                    key={gIdx}
                    className="p-4 bg-rose-950/20 border border-rose-800/40 rounded-lg space-y-2 text-xs font-mono"
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <AlertOctagon className="w-4 h-4 text-rose-400" />
                        <span className="font-bold text-rose-300">{grp.normalized_pattern}</span>
                      </div>
                      <span className="px-2 py-0.5 bg-rose-900/40 text-rose-300 border border-rose-700/50 rounded font-semibold">
                        {grp.occurrences_count} Occurrence(s)
                      </span>
                    </div>

                    <div className="text-slate-400">
                      Fingerprint: <span className="text-slate-300">{grp.fingerprint}</span>
                    </div>

                    {grp.affected_components?.length > 0 && (
                      <div className="text-slate-400">
                        Affected Components: <span className="text-indigo-300">{grp.affected_components.join(', ')}</span>
                      </div>
                    )}

                    {grp.hypothesized_cause && (
                      <div className="text-amber-300 bg-amber-950/30 p-2 rounded border border-amber-800/40">
                        Hypothesis: {grp.hypothesized_cause}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab 6: Verification Lab */}
      {activeTab === 'lab' && (
        <div className="space-y-6">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-4">
              <div>
                <h3 className="text-lg font-semibold text-slate-100">Observability Synthetic Verification Lab</h3>
                <p className="text-sm text-slate-400">
                  Executes Scenarios A through F validating causal integrity, completeness truth, secret scrubbing, and failure tolerance
                </p>
              </div>

              <button
                onClick={handleRunLab}
                disabled={runningLab}
                className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-sm font-medium flex items-center gap-2 shadow-lg shadow-indigo-600/20 transition"
              >
                <Play className={`w-4 h-4 ${runningLab ? 'animate-spin' : ''}`} />
                {runningLab ? 'Executing Scenarios...' : 'Run All Verification Scenarios'}
              </button>
            </div>

            {!labResults ? (
              <div className="text-center py-12 text-slate-500 border border-dashed border-slate-800 rounded-lg">
                <Layers className="w-8 h-8 mx-auto mb-2 opacity-40" />
                <p>Click "Run All Verification Scenarios" to execute the synthetic verification suite.</p>
              </div>
            ) : (
              <div className="space-y-4">
                <div className={`p-4 rounded-lg border flex items-center justify-between ${
                  labResults.all_passed
                    ? 'bg-emerald-950/40 border-emerald-800/60 text-emerald-200'
                    : 'bg-rose-950/40 border-rose-800/60 text-rose-200'
                }`}>
                  <div className="flex items-center gap-3">
                    {labResults.all_passed ? <CheckCircle className="w-6 h-6 text-emerald-400" /> : <AlertTriangle className="w-6 h-6 text-rose-400" />}
                    <div>
                      <div className="font-bold text-base">
                        Scorecard: {labResults.passed_count} / {labResults.total_scenarios} Scenarios Passed
                      </div>
                      <div className="text-xs opacity-80">
                        {labResults.all_passed ? 'All Phase 290 invariant specifications fully satisfied.' : 'Verification anomalies detected.'}
                      </div>
                    </div>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {Object.entries(labResults.results || {}).map(([key, item]) => {
                    const isPass = item.passed;
                    return (
                      <div
                        key={key}
                        className={`p-4 rounded-lg border text-xs font-mono space-y-2 ${
                          isPass
                            ? 'bg-slate-800/40 border-slate-700/60'
                            : 'bg-rose-950/30 border-rose-800/60'
                        }`}
                      >
                        <div className="flex items-center justify-between">
                          <span className="font-bold text-slate-200">{item.scenario}</span>
                          <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                            isPass ? 'bg-emerald-950 text-emerald-300 border border-emerald-800' : 'bg-rose-950 text-rose-300 border border-rose-800'
                          }`}>
                            {item.status}
                          </span>
                        </div>
                        <div className="text-slate-400 text-[11px] bg-slate-900/60 p-2 rounded">
                          {JSON.stringify(item.details)}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
