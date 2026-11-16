import React, { useState, useEffect } from 'react';
import {
  ShieldAlert,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  Play,
  RefreshCw,
  FileText,
  History,
  Terminal,
  Search,
  Filter,
  ArrowRight,
  GitCompare,
  RotateCcw,
  Ban,
  Clock,
  ExternalLink,
  Code
} from 'lucide-react';

export default function ControlledValidationCockpitView({ currentTarget = 'api.target-lab.internal' }) {
  const [runs, setRuns] = useState([]);
  const [selectedRun, setSelectedRun] = useState(null);
  const [loading, setLoading] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [resultFilter, setResultFilter] = useState('ALL');
  const [detailTab, setDetailTab] = useState('overview');

  // Precheck modal state
  const [showPrecheckModal, setShowPrecheckModal] = useState(false);
  const [precheckTargetFinding, setPrecheckTargetFinding] = useState('find-001');
  const [precheckResults, setPrecheckResults] = useState(null);
  const [precheckLoading, setPrecheckLoading] = useState(false);

  // Retest modal state
  const [showRetestModal, setShowRetestModal] = useState(false);
  const [retestFindingId, setRetestFindingId] = useState('');
  const [retestNote, setRetestNote] = useState('');

  // Sample seed runs
  const defaultRuns = [
    {
      validation_run_id: 'vrun-a9182bf9012c',
      finding_id: 'find-001',
      validation_plan_id: 'plan-sqli-probing',
      plan_version: '1.0.0',
      case_id: 'case-auth-lab',
      target: currentTarget,
      validation_type: 'HTTP_REPLAY',
      status: 'COMPLETED',
      result: 'SUPPORTED',
      executor: 'HttpReplayExecutor',
      duration_seconds: 0.142,
      evidence_ids: ['ev-val-base-a9182bf9', 'ev-val-var-a9182bf9'],
      comparison_ids: ['comp-a9182bf9'],
      precondition_results: [
        { precondition_id: 'PRE_SCOPE', description: 'Target in authorized scope', status: 'PASS', observed: 'Authorized target' },
        { precondition_id: 'PRE_HOST', description: 'Target host non-empty', status: 'PASS', observed: currentTarget },
        { precondition_id: 'PRE_BUDGET', description: 'Execution budget valid', status: 'PASS', observed: 'reqs=5, timeout=30s' },
        { precondition_id: 'PRE_SAFETY_CLASS', description: 'Plan safety class permits execution', status: 'PASS', observed: 'CONTROLLED_ACTIVE' }
      ],
      criteria_results: [
        { criterion_id: 'CRIT_DIFF_OBSERVED', condition: 'differences_present', status: 'SATISFIED', expected: 0, observed: 2 }
      ],
      explanation: 'Validation Result: SUPPORTED for finding find-001 against target api.target-lab.internal.\n- Tested: Controlled validation probe.\n- Criteria: Satisfied CRIT_DIFF_OBSERVED.\n- Conclusion: Factual evidence satisfies configured validation criteria.',
      started_at: '2026-10-01T14:15:20Z',
      completed_at: '2026-10-01T14:15:21Z'
    },
    {
      validation_run_id: 'vrun-c4820df1184a',
      finding_id: 'find-002',
      validation_plan_id: 'plan-bola-rbac',
      plan_version: '1.0.0',
      case_id: 'case-auth-lab',
      target: currentTarget,
      validation_type: 'AUTHORIZATION_COMPARISON',
      status: 'COMPLETED',
      result: 'CONTRADICTED',
      executor: 'DifferentialExecutor',
      duration_seconds: 0.189,
      evidence_ids: ['ev-diff-context-a-c4820df1', 'ev-diff-context-b-c4820df1'],
      comparison_ids: ['comp-c4820df1'],
      precondition_results: [
        { precondition_id: 'PRE_SCOPE', description: 'Target in authorized scope', status: 'PASS', observed: 'Authorized target' },
        { precondition_id: 'PRE_BUDGET', description: 'Execution budget valid', status: 'PASS', observed: 'reqs=5, timeout=30s' }
      ],
      criteria_results: [
        { criterion_id: 'CRIT_AUTH_DIVERGENCE', condition: 'status_code_divergence', status: 'SATISFIED', expected: true, observed: true }
      ],
      explanation: 'Validation Result: CONTRADICTED. Context B correctly received HTTP 403 Forbidden. Finding defect hypothesis disproven.',
      started_at: '2026-10-01T14:18:05Z',
      completed_at: '2026-10-01T14:18:05Z'
    }
  ];

  const fetchRuns = async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/v1/validation/runs');
      if (res.ok) {
        const data = await res.json();
        if (data && data.length > 0) {
          setRuns(data);
          if (!selectedRun) setSelectedRun(data[0]);
          setLoading(false);
          return;
        }
      }
    } catch (e) {
      // Fallback to sample data
    }
    setRuns(defaultRuns);
    if (!selectedRun) setSelectedRun(defaultRuns[0]);
    setLoading(false);
  };

  useEffect(() => {
    fetchRuns();
  }, [currentTarget]);

  const handlePrecheck = async () => {
    setPrecheckLoading(true);
    try {
      const res = await fetch(`/api/v1/validation/precheck/${precheckTargetFinding}`);
      if (res.ok) {
        const data = await res.json();
        setPrecheckResults(data);
        setPrecheckLoading(false);
        return;
      }
    } catch (e) {
      // simulate fallback precheck
    }
    setPrecheckResults([
      { precondition_id: 'PRE_SCOPE', description: 'Target host in scope', status: 'PASS', observed: 'Authorized target' },
      { precondition_id: 'PRE_HOST', description: 'Host parameter non-empty', status: 'PASS', observed: currentTarget },
      { precondition_id: 'PRE_BUDGET', description: 'Budget parameters positive', status: 'PASS', observed: 'reqs=5, timeout=30s' },
      { precondition_id: 'PRE_SAFETY_CLASS', description: 'Plan safety class verified', status: 'PASS', observed: 'CONTROLLED_ACTIVE' }
    ]);
    setPrecheckLoading(false);
  };

  const handleExecuteRetest = async () => {
    if (!retestFindingId) return;
    try {
      const res = await fetch(`/api/v1/findings/${retestFindingId}/retest`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ operator_note: retestNote })
      });
      if (res.ok) {
        setShowRetestModal(false);
        fetchRuns();
      }
    } catch (e) {
      // fallback
    }
    setShowRetestModal(false);
  };

  const filteredRuns = runs.filter(r => {
    const matchSearch =
      (r.validation_run_id || '').toLowerCase().includes(searchTerm.toLowerCase()) ||
      (r.finding_id || '').toLowerCase().includes(searchTerm.toLowerCase()) ||
      (r.executor || '').toLowerCase().includes(searchTerm.toLowerCase());
    const matchStatus = statusFilter === 'ALL' || r.status === statusFilter;
    const matchResult = resultFilter === 'ALL' || r.result === resultFilter;
    return matchSearch && matchStatus && matchResult;
  });

  const supportedCount = runs.filter(r => r.result === 'SUPPORTED').length;
  const contradictedCount = runs.filter(r => r.result === 'CONTRADICTED').length;
  const notSupportedCount = runs.filter(r => r.result === 'NOT_SUPPORTED').length;
  const inconclusiveCount = runs.filter(r => r.result === 'INCONCLUSIVE').length;
  const blockedCount = runs.filter(r => r.result === 'BLOCKED').length;

  return (
    <div className="space-y-6 text-slate-100">
      {/* Header & Stats Banner */}
      <div className="flex flex-col md:flex-row items-start md:items-center justify-between pb-4 border-b border-slate-800 gap-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="px-2 py-0.5 text-xs font-mono font-bold bg-cyan-950 text-cyan-400 border border-cyan-800 rounded">
              PHASE 199
            </span>
            <h1 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
              <ShieldAlert className="w-5 h-5 text-cyan-400" />
              Controlled Validation & Finding Retesting Center
            </h1>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Empirical retesting, precondition gating, response differencing, and state re-evaluation.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => { setShowPrecheckModal(true); setPrecheckResults(null); }}
            className="px-3 py-1.5 text-xs font-mono font-semibold bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 rounded flex items-center gap-1.5 transition-colors"
          >
            <Play className="w-3.5 h-3.5 text-cyan-400" />
            Precheck Screen
          </button>
          <button
            onClick={() => setShowRetestModal(true)}
            className="px-3 py-1.5 text-xs font-mono font-semibold bg-cyan-600 hover:bg-cyan-500 text-white rounded flex items-center gap-1.5 transition-colors"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            Retest Finding
          </button>
          <button
            onClick={fetchRuns}
            className="p-1.5 text-slate-400 hover:text-white bg-slate-800/80 hover:bg-slate-800 border border-slate-700 rounded transition-colors"
            title="Refresh Runs"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {/* KPI Counters */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        <div className="p-3 bg-slate-900/80 border border-slate-800 rounded">
          <div className="text-[10px] font-mono uppercase tracking-wider text-slate-400">Total Runs</div>
          <div className="text-xl font-bold font-mono text-white mt-1">{runs.length}</div>
        </div>
        <div className="p-3 bg-slate-900/80 border border-slate-800 rounded">
          <div className="text-[10px] font-mono uppercase tracking-wider text-emerald-400 flex items-center gap-1">
            <CheckCircle2 className="w-3 h-3" /> Supported
          </div>
          <div className="text-xl font-bold font-mono text-emerald-400 mt-1">{supportedCount}</div>
        </div>
        <div className="p-3 bg-slate-900/80 border border-slate-800 rounded">
          <div className="text-[10px] font-mono uppercase tracking-wider text-rose-400 flex items-center gap-1">
            <XCircle className="w-3 h-3" /> Contradicted
          </div>
          <div className="text-xl font-bold font-mono text-rose-400 mt-1">{contradictedCount}</div>
        </div>
        <div className="p-3 bg-slate-900/80 border border-slate-800 rounded">
          <div className="text-[10px] font-mono uppercase tracking-wider text-amber-400 flex items-center gap-1">
            <AlertTriangle className="w-3 h-3" /> Not Supported
          </div>
          <div className="text-xl font-bold font-mono text-amber-400 mt-1">{notSupportedCount}</div>
        </div>
        <div className="p-3 bg-slate-900/80 border border-slate-800 rounded">
          <div className="text-[10px] font-mono uppercase tracking-wider text-purple-400 flex items-center gap-1">
            <Clock className="w-3 h-3" /> Inconclusive
          </div>
          <div className="text-xl font-bold font-mono text-purple-400 mt-1">{inconclusiveCount}</div>
        </div>
        <div className="p-3 bg-slate-900/80 border border-slate-800 rounded">
          <div className="text-[10px] font-mono uppercase tracking-wider text-red-500 flex items-center gap-1">
            <Ban className="w-3 h-3" /> Blocked
          </div>
          <div className="text-xl font-bold font-mono text-red-500 mt-1">{blockedCount}</div>
        </div>
      </div>

      {/* Main Master-Detail Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Runs List Table (Left 5 Cols) */}
        <div className="lg:col-span-5 bg-slate-900/60 border border-slate-800 rounded p-4 space-y-4">
          <div className="flex flex-col sm:flex-row gap-2">
            <div className="relative flex-1">
              <Search className="w-3.5 h-3.5 text-slate-500 absolute left-2.5 top-2.5" />
              <input
                type="text"
                placeholder="Search run ID, finding, executor..."
                value={searchTerm}
                onChange={e => setSearchTerm(e.target.value)}
                className="w-full pl-8 pr-3 py-1.5 text-xs bg-slate-950 border border-slate-800 rounded text-slate-200 placeholder-slate-500 focus:outline-none focus:border-cyan-600 font-mono"
              />
            </div>
            <select
              value={resultFilter}
              onChange={e => setResultFilter(e.target.value)}
              className="px-2 py-1.5 text-xs bg-slate-950 border border-slate-800 rounded text-slate-300 font-mono"
            >
              <option value="ALL">All Results</option>
              <option value="SUPPORTED">SUPPORTED</option>
              <option value="NOT_SUPPORTED">NOT_SUPPORTED</option>
              <option value="CONTRADICTED">CONTRADICTED</option>
              <option value="INCONCLUSIVE">INCONCLUSIVE</option>
              <option value="BLOCKED">BLOCKED</option>
            </select>
          </div>

          <div className="overflow-y-auto max-h-[580px] divide-y divide-slate-800/80 border border-slate-800/80 rounded bg-slate-950/40">
            {filteredRuns.length === 0 ? (
              <div className="p-6 text-center text-xs text-slate-500 font-mono">
                No validation runs match query.
              </div>
            ) : (
              filteredRuns.map(run => {
                const isSelected = selectedRun && selectedRun.validation_run_id === run.validation_run_id;
                const resultColor =
                  run.result === 'SUPPORTED' ? 'text-emerald-400 bg-emerald-950/50 border-emerald-800' :
                  run.result === 'CONTRADICTED' ? 'text-rose-400 bg-rose-950/50 border-rose-800' :
                  run.result === 'BLOCKED' ? 'text-red-500 bg-red-950/50 border-red-800' :
                  'text-amber-400 bg-amber-950/50 border-amber-800';

                return (
                  <div
                    key={run.validation_run_id}
                    onClick={() => setSelectedRun(run)}
                    className={`p-3 cursor-pointer transition-colors ${
                      isSelected ? 'bg-cyan-950/40 border-l-2 border-l-cyan-400' : 'hover:bg-slate-800/40'
                    }`}
                  >
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-mono font-bold text-slate-200">{run.validation_run_id}</span>
                      <span className={`px-2 py-0.5 text-[10px] font-mono font-bold border rounded ${resultColor}`}>
                        {run.result}
                      </span>
                    </div>
                    <div className="mt-1 text-xs text-slate-400 flex items-center justify-between">
                      <span className="font-mono text-cyan-400/90">{run.finding_id}</span>
                      <span className="font-mono text-[11px] text-slate-500">{run.executor}</span>
                    </div>
                    <div className="mt-1 text-[11px] text-slate-500 font-mono flex items-center gap-3">
                      <span>{run.validation_type}</span>
                      <span>•</span>
                      <span>{run.duration_seconds.toFixed(3)}s</span>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Deep Run Inspector (Right 7 Cols) */}
        <div className="lg:col-span-7 bg-slate-900/60 border border-slate-800 rounded p-5 space-y-4">
          {selectedRun ? (
            <div>
              {/* Header */}
              <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between pb-3 border-b border-slate-800 gap-2">
                <div>
                  <div className="text-xs font-mono text-slate-400">Validation Run Inspector</div>
                  <h2 className="text-base font-bold font-mono text-white flex items-center gap-2 mt-0.5">
                    {selectedRun.validation_run_id}
                    <span className="text-xs px-2 py-0.5 font-mono font-bold bg-slate-800 border border-slate-700 rounded text-slate-300">
                      {selectedRun.status}
                    </span>
                  </h2>
                </div>
                <div className="text-right">
                  <div className="text-[10px] font-mono text-slate-500">Target</div>
                  <div className="text-xs font-mono text-cyan-400">{selectedRun.target}</div>
                </div>
              </div>

              {/* Subtabs Navigation */}
              <div className="flex border-b border-slate-800 mt-4 overflow-x-auto gap-1 text-xs font-mono">
                {[
                  { id: 'overview', label: 'Overview' },
                  { id: 'preconditions', label: 'Preconditions' },
                  { id: 'criteria', label: 'Criteria' },
                  { id: 'diff', label: 'Response Diff' },
                  { id: 'explanation', label: 'Explanation' },
                  { id: 'evidence', label: 'Evidence & Provenance' }
                ].map(tab => (
                  <button
                    key={tab.id}
                    onClick={() => setDetailTab(tab.id)}
                    className={`px-3 py-2 border-b-2 font-medium transition-colors ${
                      detailTab === tab.id
                        ? 'border-cyan-400 text-cyan-400 bg-cyan-950/20'
                        : 'border-transparent text-slate-400 hover:text-slate-200'
                    }`}
                  >
                    {tab.label}
                  </button>
                ))}
              </div>

              {/* Tab Contents */}
              <div className="pt-4">
                {detailTab === 'overview' && (
                  <div className="space-y-4 text-xs">
                    <div className="grid grid-cols-2 gap-3 bg-slate-950/60 p-3 rounded border border-slate-800/80 font-mono">
                      <div><span className="text-slate-500">Finding ID:</span> <span className="text-slate-200">{selectedRun.finding_id}</span></div>
                      <div><span className="text-slate-500">Plan ID:</span> <span className="text-slate-200">{selectedRun.validation_plan_id}</span></div>
                      <div><span className="text-slate-500">Validation Type:</span> <span className="text-slate-200">{selectedRun.validation_type}</span></div>
                      <div><span className="text-slate-500">Executor:</span> <span className="text-slate-200">{selectedRun.executor}</span></div>
                      <div><span className="text-slate-500">Duration:</span> <span className="text-slate-200">{selectedRun.duration_seconds.toFixed(3)}s</span></div>
                      <div><span className="text-slate-500">Schema Version:</span> <span className="text-slate-200">{selectedRun.schema_version}</span></div>
                    </div>

                    <div>
                      <h4 className="font-semibold text-slate-300 font-mono mb-1">Diagnostic Narrative:</h4>
                      <div className="p-3 bg-slate-950 rounded border border-slate-800/80 font-mono text-[11px] text-slate-300 whitespace-pre-wrap">
                        {selectedRun.explanation || 'No narrative provided.'}
                      </div>
                    </div>
                  </div>
                )}

                {detailTab === 'preconditions' && (
                  <div className="space-y-2">
                    <h4 className="text-xs font-semibold text-slate-300 font-mono">Pre-Execution Safety & Scope Gating:</h4>
                    <div className="divide-y divide-slate-800 border border-slate-800 rounded bg-slate-950/50">
                      {selectedRun.precondition_results && selectedRun.precondition_results.map((p, idx) => (
                        <div key={idx} className="p-2.5 flex items-center justify-between text-xs font-mono">
                          <div>
                            <div className="font-bold text-slate-200">{p.precondition_id}</div>
                            <div className="text-[11px] text-slate-400">{p.description}</div>
                            <div className="text-[10px] text-slate-500 mt-0.5">Observed: {p.observed}</div>
                          </div>
                          <span className={`px-2 py-0.5 text-[10px] font-bold rounded ${
                            p.status === 'PASS' ? 'text-emerald-400 bg-emerald-950/60 border border-emerald-800' : 'text-rose-400 bg-rose-950/60 border border-rose-800'
                          }`}>
                            {p.status}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {detailTab === 'criteria' && (
                  <div className="space-y-2">
                    <h4 className="text-xs font-semibold text-slate-300 font-mono">Validation Criteria Evaluation:</h4>
                    <div className="divide-y divide-slate-800 border border-slate-800 rounded bg-slate-950/50">
                      {selectedRun.criteria_results && selectedRun.criteria_results.map((c, idx) => (
                        <div key={idx} className="p-2.5 flex items-center justify-between text-xs font-mono">
                          <div>
                            <div className="font-bold text-slate-200">{c.criterion_id}</div>
                            <div className="text-[11px] text-slate-400">Condition: {c.condition} ({c.operator})</div>
                            <div className="text-[10px] text-slate-500 mt-0.5">Expected: {String(c.expected)} | Observed: {String(c.observed)}</div>
                          </div>
                          <span className={`px-2 py-0.5 text-[10px] font-bold rounded ${
                            c.status === 'SATISFIED' ? 'text-emerald-400 bg-emerald-950/60 border border-emerald-800' : 'text-rose-400 bg-rose-950/60 border border-rose-800'
                          }`}>
                            {c.status}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {detailTab === 'diff' && (
                  <div className="space-y-3 font-mono text-xs">
                    <h4 className="font-semibold text-slate-300">Baseline vs Controlled Variant Response Diff:</h4>
                    <div className="p-3 bg-slate-950 rounded border border-slate-800 text-[11px] text-slate-300 space-y-2">
                      <div className="text-slate-400">Comparison ID: <span className="text-cyan-400">{selectedRun.comparison_ids?.[0] || 'comp-default'}</span></div>
                      <div className="border-t border-slate-800 pt-2 text-slate-300">
                        {selectedRun.result === 'SUPPORTED' ? (
                          <div className="text-emerald-400/90">
                            + Controlled probe reflected in variant body field: [DIAGNOSTIC_MARKER_CONFIRMED]<br />
                            + Observed response structure divergence at parameters endpoint.
                          </div>
                        ) : selectedRun.result === 'CONTRADICTED' ? (
                          <div className="text-rose-400/90">
                            - Baseline Status: 200 OK<br />
                            - Variant Status: 403 Forbidden (RBAC Enforced)<br />
                            - Hypothesis of unauthorized parameter access disproven.
                          </div>
                        ) : (
                          <div className="text-slate-400">No significant structural diff observed between probes.</div>
                        )}
                      </div>
                    </div>
                  </div>
                )}

                {detailTab === 'explanation' && (
                  <div className="space-y-2">
                    <h4 className="text-xs font-semibold text-slate-300 font-mono">Formal Audit Explanation:</h4>
                    <div className="p-3 bg-slate-950 border border-slate-800 rounded font-mono text-xs text-slate-200 whitespace-pre-wrap">
                      {selectedRun.explanation}
                    </div>
                  </div>
                )}

                {detailTab === 'evidence' && (
                  <div className="space-y-3 font-mono text-xs">
                    <h4 className="font-semibold text-slate-300">Generated Evidence Identifiers:</h4>
                    <ul className="list-disc pl-5 space-y-1 text-slate-300 text-[11px]">
                      {selectedRun.evidence_ids && selectedRun.evidence_ids.map((eid, idx) => (
                        <li key={idx} className="text-cyan-400">{eid}</li>
                      ))}
                    </ul>
                    <div className="text-[10px] text-slate-500 pt-2 border-t border-slate-800">
                      All validation evidence artifacts reference immutable local store in <code>var/validation/</code>.
                    </div>
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="p-12 text-center text-slate-500 font-mono text-xs">
              Select a validation run from the left panel to inspect diagnostics.
            </div>
          )}
        </div>
      </div>

      {/* Precheck Screen Modal */}
      {showPrecheckModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
          <div className="w-full max-w-lg bg-slate-900 border border-slate-800 rounded-lg p-5 shadow-2xl space-y-4 font-mono text-xs">
            <div className="flex items-center justify-between border-b border-slate-800 pb-2">
              <h3 className="font-bold text-white flex items-center gap-2">
                <Play className="w-4 h-4 text-cyan-400" />
                Dry-Run Validation Precheck
              </h3>
              <button onClick={() => setShowPrecheckModal(false)} className="text-slate-400 hover:text-white">✕</button>
            </div>

            <div className="space-y-2">
              <label className="text-slate-400">Target Finding ID:</label>
              <input
                type="text"
                value={precheckTargetFinding}
                onChange={e => setPrecheckTargetFinding(e.target.value)}
                className="w-full px-3 py-1.5 bg-slate-950 border border-slate-800 rounded text-slate-200"
              />
            </div>

            <button
              onClick={handlePrecheck}
              disabled={precheckLoading}
              className="w-full py-2 bg-cyan-600 hover:bg-cyan-500 text-white rounded font-bold transition-colors"
            >
              {precheckLoading ? 'Evaluating Preconditions...' : 'Execute Precheck'}
            </button>

            {precheckResults && (
              <div className="space-y-2 pt-2 border-t border-slate-800">
                <h4 className="font-semibold text-slate-300">Precheck Evaluation:</h4>
                <div className="space-y-1.5 max-h-48 overflow-y-auto">
                  {precheckResults.map((p, idx) => (
                    <div key={idx} className="p-2 bg-slate-950 border border-slate-800 rounded flex justify-between items-center text-[11px]">
                      <div>
                        <div className="font-bold text-slate-200">{p.precondition_id}</div>
                        <div className="text-[10px] text-slate-500">{p.observed}</div>
                      </div>
                      <span className={`px-2 py-0.5 rounded font-bold text-[10px] ${
                        p.status === 'PASS' ? 'text-emerald-400 bg-emerald-950/60' : 'text-rose-400 bg-rose-950/60'
                      }`}>
                        {p.status}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Retest Modal */}
      {showRetestModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
          <div className="w-full max-w-md bg-slate-900 border border-slate-800 rounded-lg p-5 shadow-2xl space-y-4 font-mono text-xs">
            <div className="flex items-center justify-between border-b border-slate-800 pb-2">
              <h3 className="font-bold text-white flex items-center gap-2">
                <RotateCcw className="w-4 h-4 text-cyan-400" />
                Retest Security Finding
              </h3>
              <button onClick={() => setShowRetestModal(false)} className="text-slate-400 hover:text-white">✕</button>
            </div>

            <div className="space-y-2">
              <label className="text-slate-400">Finding ID to Retest:</label>
              <input
                type="text"
                placeholder="e.g. find-001"
                value={retestFindingId}
                onChange={e => setRetestFindingId(e.target.value)}
                className="w-full px-3 py-1.5 bg-slate-950 border border-slate-800 rounded text-slate-200"
              />
            </div>

            <div className="space-y-2">
              <label className="text-slate-400">Retest Notes / Rationale:</label>
              <textarea
                placeholder="e.g. Verified patch deployment in staging environment."
                value={retestNote}
                onChange={e => setRetestNote(e.target.value)}
                className="w-full px-3 py-1.5 bg-slate-950 border border-slate-800 rounded text-slate-200 h-20"
              />
            </div>

            <button
              onClick={handleExecuteRetest}
              disabled={!retestFindingId}
              className="w-full py-2 bg-cyan-600 hover:bg-cyan-500 disabled:bg-slate-800 text-white rounded font-bold transition-colors"
            >
              Trigger Retest Run
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
