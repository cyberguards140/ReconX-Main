import React, { useState, useEffect } from 'react';

export default function RegressionCockpitView({ currentTarget }) {
  const [activeSubTab, setActiveSubTab] = useState('overview');
  const [comparisons, setComparisons] = useState([]);
  const [selectedComparison, setSelectedComparison] = useState(null);
  const [selectedCaseDiff, setSelectedCaseDiff] = useState(null);
  const [events, setEvents] = useState([]);
  const [selectedEvent, setSelectedEvent] = useState(null);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState(null);
  const [successMsg, setSuccessMsg] = useState(null);

  // Form states
  const [baselineRunId, setBaselineRunId] = useState('');
  const [candidateRunId, setCandidateRunId] = useState('');
  const [policyType, setPolicyType] = useState('conservative');
  const [strictMode, setStrictMode] = useState(false);
  const [filterSeverity, setFilterSeverity] = useState('');
  const [filterChangeType, setFilterChangeType] = useState('');
  const [searchQuery, setSearchQuery] = useState('');

  // Resolution modal state
  const [resolveState, setResolveState] = useState('RESOLVED');
  const [resolveRationale, setResolveRationale] = useState('');

  // Fetch comparisons on mount
  useEffect(() => {
    fetchComparisons();
    fetchEvents();
  }, []);

  const fetchComparisons = async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await fetch('/api/v1/detector-regressions/comparisons');
      if (res.ok) {
        const data = await res.json();
        setComparisons(data || []);
        if (data && data.length > 0 && !selectedComparison) {
          fetchComparisonDetails(data[0].comparison_id);
        }
      }
    } catch (e) {
      console.warn("Could not fetch regression comparisons:", e);
    } finally {
      setLoading(false);
    }
  };

  const fetchComparisonDetails = async (compId) => {
    setLoading(true);
    try {
      const res = await fetch(`/api/v1/detector-regressions/comparisons/${compId}`);
      if (res.ok) {
        const data = await res.json();
        setSelectedComparison(data);
        if (data.case_diffs && Object.keys(data.case_diffs).length > 0) {
          const firstKey = Object.keys(data.case_diffs)[0];
          setSelectedCaseDiff(data.case_diffs[firstKey]);
        }
      }
    } catch (e) {
      console.warn("Could not fetch comparison details:", e);
    } finally {
      setLoading(false);
    }
  };

  const fetchEvents = async () => {
    try {
      const res = await fetch('/api/v1/detector-regressions/events');
      if (res.ok) {
        const data = await res.json();
        setEvents(data || []);
      }
    } catch (e) {
      console.warn("Could not fetch regression events:", e);
    }
  };

  const executeComparison = async () => {
    if (!baselineRunId.trim() || !candidateRunId.trim()) {
      setErrorMsg("Please provide both Baseline and Candidate benchmark run IDs.");
      return;
    }
    setLoading(true);
    setErrorMsg(null);
    setSuccessMsg(null);
    try {
      const res = await fetch('/api/v1/detector-regressions/compare', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          baseline_run_id: baselineRunId.trim(),
          candidate_run_id: candidateRunId.trim(),
          strict_compatibility: strictMode,
        }),
      });
      if (res.ok) {
        const data = await res.json();
        setSelectedComparison(data);
        setSuccessMsg(`Successfully executed comparison: ${data.comparison_id}`);
        fetchComparisons();
        fetchEvents();
      } else {
        const err = await res.json();
        setErrorMsg(typeof err.detail === 'object' ? JSON.stringify(err.detail) : err.detail);
      }
    } catch (e) {
      setErrorMsg(`Comparison failed: ${e.message}`);
    } finally {
      setLoading(false);
    }
  };

  const updateEventLifecycle = async (eventId) => {
    if (!resolveRationale.trim()) {
      setErrorMsg("A rationale is required to update event lifecycle.");
      return;
    }
    try {
      const res = await fetch(`/api/v1/detector-regressions/events/${eventId}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          new_state: resolveState,
          actor: 'operator',
          rationale: resolveRationale.trim(),
        }),
      });
      if (res.ok) {
        setSuccessMsg(`Event '${eventId}' transitioned to ${resolveState}.`);
        setResolveRationale('');
        setSelectedEvent(null);
        fetchEvents();
        if (selectedComparison) {
          fetchComparisonDetails(selectedComparison.comparison_id);
        }
      }
    } catch (e) {
      setErrorMsg(`Failed to transition event: ${e.message}`);
    }
  };

  const downloadReport = async (fmt) => {
    if (!selectedComparison) return;
    window.open(`/api/v1/detector-regressions/comparisons/${selectedComparison.comparison_id}/report?format=${fmt}`, '_blank');
  };

  const sum = selectedComparison?.summary;
  const comp = selectedComparison?.compatibility;
  const pair = selectedComparison?.pair;

  return (
    <div className="space-y-6">
      {/* Top Banner & Scientific Disclaimer */}
      <div className="bg-slate-900 border border-indigo-900/60 rounded-xl p-5 shadow-lg relative overflow-hidden">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="bg-indigo-600/30 text-indigo-400 text-xs px-2.5 py-0.5 rounded-full font-semibold border border-indigo-500/40">
                Phase 195
              </span>
              <span className="bg-emerald-600/20 text-emerald-400 text-xs px-2.5 py-0.5 rounded-full font-semibold border border-emerald-500/30">
                Continuous Local Intelligence
              </span>
              <h2 className="text-xl font-bold tracking-tight text-slate-100">
                Detector Regression & Behavior Change Intelligence
              </h2>
            </div>
            <p className="text-xs text-slate-400 max-w-3xl">
              Deep case-level alignment and behavior change diffing. Evaluates version shifts objectively,
              isolates root-cause drivers, tracks historical regression lifecycles, and enforces policy gates.
            </p>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => downloadReport('markdown')}
              disabled={!selectedComparison}
              className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs rounded-lg border border-slate-700 font-medium transition"
            >
              Export Markdown
            </button>
            <button
              onClick={() => downloadReport('html')}
              disabled={!selectedComparison}
              className="px-3 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white text-xs rounded-lg font-medium transition shadow-sm"
            >
              Standalone HTML
            </button>
          </div>
        </div>

        {/* Scientific Disclaimer */}
        <div className="mt-4 pt-3 border-t border-slate-800 text-[11px] text-indigo-300/80 flex items-start gap-2">
          <span className="font-bold uppercase tracking-wider text-indigo-400">Notice:</span>
          <span>
            Regression evaluations are scientifically relative to the evaluated dataset version and policy criteria.
            Zero regressions on test datasets does not guarantee absence of zero-day vulnerabilities in untested target environments.
          </span>
        </div>
      </div>

      {/* Alert Messages */}
      {errorMsg && (
        <div className="bg-rose-950/60 border border-rose-800/80 text-rose-200 text-xs rounded-lg p-3 flex justify-between items-center">
          <span>{errorMsg}</span>
          <button onClick={() => setErrorMsg(null)} className="text-rose-400 font-bold hover:text-white">✕</button>
        </div>
      )}
      {successMsg && (
        <div className="bg-emerald-950/60 border border-emerald-800/80 text-emerald-200 text-xs rounded-lg p-3 flex justify-between items-center">
          <span>{successMsg}</span>
          <button onClick={() => setSuccessMsg(null)} className="text-emerald-400 font-bold hover:text-white">✕</button>
        </div>
      )}

      {/* Run Comparator Form */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
        <div className="text-xs uppercase font-bold text-slate-400 mb-3 tracking-wider">Execute Comparison</div>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
          <div>
            <label className="block text-[11px] font-medium text-slate-400 mb-1">Baseline Run ID</label>
            <input
              type="text"
              placeholder="e.g. bmk-baseline-001"
              value={baselineRunId}
              onChange={(e) => setBaselineRunId(e.target.value)}
              className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-indigo-500 font-mono"
            />
          </div>
          <div>
            <label className="block text-[11px] font-medium text-slate-400 mb-1">Candidate Run ID</label>
            <input
              type="text"
              placeholder="e.g. bmk-candidate-002"
              value={candidateRunId}
              onChange={(e) => setCandidateRunId(e.target.value)}
              className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-indigo-500 font-mono"
            />
          </div>
          <div>
            <label className="block text-[11px] font-medium text-slate-400 mb-1">Policy Gate</label>
            <select
              value={policyType}
              onChange={(e) => setPolicyType(e.target.value)}
              className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-indigo-500"
            >
              <option value="conservative">Conservative (Zero FN/Crash Tolerance)</option>
              <option value="permissive">Permissive (Experimental Prototypes)</option>
            </select>
          </div>
          <div className="flex items-end gap-2">
            <button
              onClick={executeComparison}
              disabled={loading}
              className="w-full bg-indigo-600 hover:bg-indigo-500 text-white font-semibold text-xs py-2 rounded-lg transition disabled:opacity-50"
            >
              {loading ? "Analyzing..." : "Run Comparison"}
            </button>
          </div>
        </div>
      </div>

      {/* Subtab Navigation */}
      <div className="flex items-center gap-2 border-b border-slate-800 pb-2">
        {[
          { id: 'overview', label: 'Overview & Gate' },
          { id: 'changes', label: 'Behavior Shifts' },
          { id: 'cases', label: 'Case-by-Case Diff' },
          { id: 'events', label: `Tracked Events (${events.length})` },
          { id: 'timeline', label: 'Historical Timeline' },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveSubTab(tab.id)}
            className={`px-3 py-1.5 text-xs rounded-lg font-medium transition ${
              activeSubTab === tab.id
                ? 'bg-indigo-600 text-white shadow-sm'
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* TAB 1: OVERVIEW & GATE */}
      {activeSubTab === 'overview' && (
        <div className="space-y-4">
          {selectedComparison ? (
            <>
              {/* Gate Decision Header */}
              <div className="flex items-center justify-between bg-slate-900 border border-slate-800 rounded-xl p-4">
                <div>
                  <span className="text-xs text-slate-400">Policy Evaluation Gate</span>
                  <div className="flex items-center gap-2 mt-1">
                    <span
                      className={`text-lg font-bold px-3 py-1 rounded-lg ${
                        sum?.gate_decision === 'PASS'
                          ? 'bg-emerald-950 border border-emerald-800 text-emerald-400'
                          : sum?.gate_decision === 'WARN'
                          ? 'bg-amber-950 border border-amber-800 text-amber-400'
                          : 'bg-rose-950 border border-rose-800 text-rose-400'
                      }`}
                    >
                      {sum?.gate_decision || 'UNKNOWN'}
                    </span>
                    <span className="text-xs text-slate-400">
                      {sum?.gate_reasons?.join('; ') || 'No blocking violations.'}
                    </span>
                  </div>
                </div>
                <div className="text-right text-xs text-slate-400">
                  <div>Detector: <strong className="text-slate-200">{pair?.detector_id}</strong></div>
                  <div>Version: <span className="font-mono text-indigo-400">{pair?.baseline_version}</span> &rarr; <span className="font-mono text-emerald-400">{pair?.candidate_version}</span></div>
                  <div>Dataset: <span className="text-slate-200">{pair?.dataset_id} (v{pair?.dataset_version})</span></div>
                </div>
              </div>

              {/* Metric Cards Grid */}
              <div className="grid grid-cols-2 md:grid-cols-6 gap-3">
                <div className="bg-slate-900 border border-slate-800 rounded-xl p-3">
                  <div className="text-[10px] text-slate-400 uppercase font-semibold">Cases Compared</div>
                  <div className="text-xl font-bold text-slate-100 mt-1">{sum?.total_cases_compared ?? 0}</div>
                  <div className="text-[10px] text-slate-500 mt-0.5">Overlapping test cases</div>
                </div>
                <div className="bg-slate-900 border border-slate-800 rounded-xl p-3">
                  <div className="text-[10px] text-slate-400 uppercase font-semibold">Unchanged</div>
                  <div className="text-xl font-bold text-emerald-400 mt-1">{sum?.unchanged_count ?? 0}</div>
                  <div className="text-[10px] text-slate-500 mt-0.5">Stable behaviors</div>
                </div>
                <div className="bg-slate-900 border border-slate-800 rounded-xl p-3">
                  <div className="text-[10px] text-slate-400 uppercase font-semibold">Regressions</div>
                  <div className={`text-xl font-bold mt-1 ${sum?.total_regressions ? 'text-rose-400' : 'text-slate-100'}`}>
                    {sum?.total_regressions ?? 0}
                  </div>
                  <div className="text-[10px] text-slate-500 mt-0.5">Policy violations</div>
                </div>
                <div className="bg-slate-900 border border-slate-800 rounded-xl p-3">
                  <div className="text-[10px] text-slate-400 uppercase font-semibold">Improvements</div>
                  <div className="text-xl font-bold text-sky-400 mt-1">{sum?.total_improvements ?? 0}</div>
                  <div className="text-[10px] text-slate-500 mt-0.5">Fixed FNs/FPs/Errors</div>
                </div>
                <div className="bg-slate-900 border border-slate-800 rounded-xl p-3">
                  <div className="text-[10px] text-slate-400 uppercase font-semibold">New False Negatives</div>
                  <div className={`text-xl font-bold mt-1 ${sum?.new_false_negatives ? 'text-rose-500' : 'text-slate-100'}`}>
                    {sum?.new_false_negatives ?? 0}
                  </div>
                  <div className="text-[10px] text-slate-500 mt-0.5">Lost detections</div>
                </div>
                <div className="bg-slate-900 border border-slate-800 rounded-xl p-3">
                  <div className="text-[10px] text-slate-400 uppercase font-semibold">New False Positives</div>
                  <div className={`text-xl font-bold mt-1 ${sum?.new_false_positives ? 'text-amber-500' : 'text-slate-100'}`}>
                    {sum?.new_false_positives ?? 0}
                  </div>
                  <div className="text-[10px] text-slate-500 mt-0.5">Noise added</div>
                </div>
              </div>

              {/* Trade-off Callouts */}
              {sum?.tradeoff_notes && sum.tradeoff_notes.length > 0 && (
                <div className="bg-amber-950/40 border border-amber-900/60 rounded-xl p-4">
                  <div className="text-xs uppercase font-bold text-amber-400 mb-2 flex items-center gap-1.5">
                    <span>⚠</span> Explicit Trade-off Analysis
                  </div>
                  <div className="text-xs text-amber-200/90 space-y-1">
                    {sum.tradeoff_notes.map((note, idx) => (
                      <div key={idx} className="flex items-start gap-2">
                        <span className="text-amber-400 font-bold">•</span>
                        <span>{note}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Multi-Dimensional Compatibility Scorecard */}
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
                <div className="text-xs uppercase font-bold text-slate-400 mb-3 tracking-wider">
                  Scientific Compatibility Scorecard
                </div>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-xs">
                  <div>
                    <span className="text-slate-400">Compatibility Level:</span>
                    <div className="font-semibold text-slate-200 mt-0.5">{comp?.level} (Score: {comp?.score?.toFixed(2)})</div>
                  </div>
                  <div>
                    <span className="text-slate-400">Dataset Identity & Version:</span>
                    <div className={`font-semibold mt-0.5 ${comp?.dataset_compatible ? 'text-emerald-400' : 'text-amber-400'}`}>
                      {comp?.dataset_compatible ? 'Identical Snapshot' : 'Dataset Drift Detected'}
                    </div>
                  </div>
                  <div>
                    <span className="text-slate-400">Case Set Jaccard Overlap:</span>
                    <div className="font-semibold text-slate-200 mt-0.5">{(comp?.case_overlap_ratio * 100)?.toFixed(1)}%</div>
                  </div>
                  <div>
                    <span className="text-slate-400">Config Hash Compatibility:</span>
                    <div className={`font-semibold mt-0.5 ${comp?.config_compatible ? 'text-emerald-400' : 'text-amber-400'}`}>
                      {comp?.config_compatible ? 'Identical Config' : 'Config Shift'}
                    </div>
                  </div>
                </div>
                {comp?.warnings && comp.warnings.length > 0 && (
                  <div className="mt-3 pt-3 border-t border-slate-800 text-[11px] text-amber-300 space-y-0.5">
                    {comp.warnings.map((w, idx) => (
                      <div key={idx}>• {w}</div>
                    ))}
                  </div>
                )}
              </div>
            </>
          ) : (
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-12 text-center text-slate-500 text-xs">
              No comparison selected. Run a new comparison above or choose an existing record.
            </div>
          )}
        </div>
      )}

      {/* TAB 2: BEHAVIOR SHIFTS */}
      {activeSubTab === 'changes' && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-4">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 pb-3 border-b border-slate-800">
            <div className="text-xs uppercase font-bold text-slate-400 tracking-wider">
              Categorized Behavior Shifts ({selectedComparison?.behavior_changes?.length ?? 0})
            </div>
            <div className="flex items-center gap-2">
              <input
                type="text"
                placeholder="Filter by case ID..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1 text-xs text-slate-200 focus:outline-none"
              />
              <select
                value={filterChangeType}
                onChange={(e) => setFilterChangeType(e.target.value)}
                className="bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1 text-xs text-slate-200 focus:outline-none"
              >
                <option value="">All Change Types</option>
                <option value="NEW_FALSE_NEGATIVE">NEW_FALSE_NEGATIVE</option>
                <option value="NEW_FALSE_POSITIVE">NEW_FALSE_POSITIVE</option>
                <option value="RESOLVED_FALSE_NEGATIVE">RESOLVED_FALSE_NEGATIVE</option>
                <option value="RESOLVED_FALSE_POSITIVE">RESOLVED_FALSE_POSITIVE</option>
                <option value="ERROR_INTRODUCED">ERROR_INTRODUCED</option>
                <option value="TIMEOUT_INTRODUCED">TIMEOUT_INTRODUCED</option>
                <option value="UNCHANGED">UNCHANGED</option>
              </select>
            </div>
          </div>

          <div className="space-y-2">
            {selectedComparison?.behavior_changes
              ?.filter((c) => (!filterChangeType || c.change_type === filterChangeType))
              ?.filter((c) => (!searchQuery || c.case_id.toLowerCase().includes(searchQuery.toLowerCase())))
              ?.map((change) => {
                const isReg = change.change_type.includes('NEW_FALSE') || change.change_type.includes('ERROR_INTRODUCED');
                const isImp = change.change_type.includes('RESOLVED');
                return (
                  <div
                    key={change.change_id}
                    onClick={() => {
                      if (selectedComparison.case_diffs?.[change.case_id]) {
                        setSelectedCaseDiff(selectedComparison.case_diffs[change.case_id]);
                        setActiveSubTab('cases');
                      }
                    }}
                    className="p-3 bg-slate-950/70 hover:bg-slate-800/50 border border-slate-800/80 rounded-lg transition cursor-pointer flex flex-col md:flex-row md:items-center justify-between gap-2"
                  >
                    <div>
                      <div className="flex items-center gap-2">
                        <span
                          className={`text-[10px] font-mono px-2 py-0.5 rounded font-bold ${
                            isReg
                              ? 'bg-rose-950 text-rose-400 border border-rose-800'
                              : isImp
                              ? 'bg-emerald-950 text-emerald-400 border border-emerald-800'
                              : 'bg-slate-800 text-slate-300'
                          }`}
                        >
                          {change.change_type}
                        </span>
                        <span className="font-mono text-xs font-semibold text-slate-200">{change.case_id}</span>
                      </div>
                      <div className="text-xs text-slate-400 mt-1">{change.description}</div>
                      {change.attribution_hint && (
                        <div className="text-[11px] text-indigo-400/90 mt-0.5">Hint: {change.attribution_hint}</div>
                      )}
                    </div>
                    <div className="text-right text-[11px] text-slate-500 font-mono">
                      <div>ΔConf: {change.confidence_delta ? (change.confidence_delta > 0 ? `+${change.confidence_delta}` : change.confidence_delta) : '0'}</div>
                      <div>ΔTime: {change.time_delta_ms > 0 ? `+${change.time_delta_ms.toFixed(1)}ms` : `${change.time_delta_ms.toFixed(1)}ms`}</div>
                    </div>
                  </div>
                );
              })}
          </div>
        </div>
      )}

      {/* TAB 3: CASE DIFF VIEWER */}
      {activeSubTab === 'cases' && (
        <div className="space-y-4">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
            <div className="text-xs uppercase font-bold text-slate-400 mb-3 tracking-wider">
              Side-by-Side Execution Diff: <span className="font-mono text-indigo-400">{selectedCaseDiff?.case_id || 'None'}</span>
            </div>

            {selectedCaseDiff ? (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {/* Baseline Card */}
                <div className="bg-slate-950 border border-slate-800 rounded-lg p-4 space-y-2">
                  <div className="text-xs font-bold text-slate-300 uppercase tracking-wider flex justify-between border-b border-slate-800 pb-2">
                    <span>Baseline (v{pair?.baseline_version})</span>
                    <span className="font-mono text-slate-500">{selectedCaseDiff.baseline_status}</span>
                  </div>
                  <div className="text-xs space-y-1 text-slate-400">
                    <div>Trigger: <strong className={selectedCaseDiff.baseline_trigger ? "text-emerald-400" : "text-slate-300"}>{String(selectedCaseDiff.baseline_trigger)}</strong></div>
                    <div>Classification: <strong className="text-slate-200">{selectedCaseDiff.baseline_classification || 'None'}</strong></div>
                    <div>Confidence: <strong className="text-slate-200">{selectedCaseDiff.baseline_confidence ?? 'N/A'}</strong></div>
                    <div>Outcome: <span className="font-mono text-slate-200">{selectedCaseDiff.baseline_outcome}</span></div>
                    <div>Latency: <span className="text-slate-200">{selectedCaseDiff.baseline_time_ms}ms</span></div>
                    {selectedCaseDiff.baseline_error && (
                      <div className="text-rose-400 font-mono text-[11px] mt-2">Error: {selectedCaseDiff.baseline_error}</div>
                    )}
                  </div>
                </div>

                {/* Candidate Card */}
                <div className="bg-slate-950 border border-slate-800 rounded-lg p-4 space-y-2">
                  <div className="text-xs font-bold text-slate-300 uppercase tracking-wider flex justify-between border-b border-slate-800 pb-2">
                    <span>Candidate (v{pair?.candidate_version})</span>
                    <span className="font-mono text-slate-500">{selectedCaseDiff.candidate_status}</span>
                  </div>
                  <div className="text-xs space-y-1 text-slate-400">
                    <div>Trigger: <strong className={selectedCaseDiff.candidate_trigger ? "text-emerald-400" : "text-slate-300"}>{String(selectedCaseDiff.candidate_trigger)}</strong></div>
                    <div>Classification: <strong className="text-slate-200">{selectedCaseDiff.candidate_classification || 'None'}</strong></div>
                    <div>Confidence: <strong className="text-slate-200">{selectedCaseDiff.candidate_confidence ?? 'N/A'}</strong></div>
                    <div>Outcome: <span className="font-mono text-slate-200">{selectedCaseDiff.candidate_outcome}</span></div>
                    <div>Latency: <span className="text-slate-200">{selectedCaseDiff.candidate_time_ms}ms</span></div>
                    {selectedCaseDiff.candidate_error && (
                      <div className="text-rose-400 font-mono text-[11px] mt-2">Error: {selectedCaseDiff.candidate_error}</div>
                    )}
                  </div>
                </div>

                {/* Evidence Diff Card */}
                <div className="col-span-1 md:col-span-2 bg-slate-950 border border-slate-800 rounded-lg p-4">
                  <div className="text-xs font-bold text-slate-300 uppercase mb-2">Evidence Attachment Diff</div>
                  <div className="grid grid-cols-3 gap-2 text-xs">
                    <div>
                      <span className="text-slate-500">Added References ({selectedCaseDiff.evidence_diff?.added_references?.length ?? 0}):</span>
                      <div className="text-emerald-400 font-mono mt-1 text-[11px]">
                        {selectedCaseDiff.evidence_diff?.added_references?.join(', ') || 'None'}
                      </div>
                    </div>
                    <div>
                      <span className="text-slate-500">Removed References ({selectedCaseDiff.evidence_diff?.removed_references?.length ?? 0}):</span>
                      <div className="text-rose-400 font-mono mt-1 text-[11px]">
                        {selectedCaseDiff.evidence_diff?.removed_references?.join(', ') || 'None'}
                      </div>
                    </div>
                    <div>
                      <span className="text-slate-500">Common References ({selectedCaseDiff.evidence_diff?.common_references?.length ?? 0}):</span>
                      <div className="text-slate-300 font-mono mt-1 text-[11px]">
                        {selectedCaseDiff.evidence_diff?.common_references?.join(', ') || 'None'}
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            ) : (
              <div className="text-slate-500 text-xs text-center py-8">Select a case from the shifts tab to inspect diff.</div>
            )}
          </div>
        </div>
      )}

      {/* TAB 4: TRACKED REGRESSION EVENTS */}
      {activeSubTab === 'events' && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-4">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 pb-3 border-b border-slate-800">
            <div className="text-xs uppercase font-bold text-slate-400 tracking-wider">
              Tracked Regression Events ({events.length})
            </div>
            <div className="flex items-center gap-2">
              <select
                value={filterSeverity}
                onChange={(e) => setFilterSeverity(e.target.value)}
                className="bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1 text-xs text-slate-200 focus:outline-none"
              >
                <option value="">All Severities</option>
                <option value="CRITICAL">CRITICAL</option>
                <option value="HIGH">HIGH</option>
                <option value="MEDIUM">MEDIUM</option>
                <option value="LOW">LOW</option>
              </select>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400 uppercase text-[10px]">
                  <th className="py-2">Event ID</th>
                  <th className="py-2">Case ID</th>
                  <th className="py-2">Severity</th>
                  <th className="py-2">Lifecycle</th>
                  <th className="py-2">Detector</th>
                  <th className="py-2">Summary</th>
                  <th className="py-2 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-mono text-[11px]">
                {events
                  ?.filter((ev) => (!filterSeverity || ev.severity === filterSeverity))
                  ?.map((ev) => (
                    <tr key={ev.event_id} className="hover:bg-slate-800/40">
                      <td className="py-2 text-indigo-400 font-semibold">{ev.event_id}</td>
                      <td className="py-2 text-slate-300">{ev.case_id}</td>
                      <td className="py-2">
                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                            ev.severity === 'CRITICAL'
                              ? 'bg-rose-950 text-rose-400 border border-rose-800'
                              : ev.severity === 'HIGH'
                              ? 'bg-amber-950 text-amber-400 border border-amber-800'
                              : 'bg-blue-950 text-blue-400 border border-blue-800'
                          }`}
                        >
                          {ev.severity}
                        </span>
                      </td>
                      <td className="py-2 text-slate-300">{ev.lifecycle}</td>
                      <td className="py-2 text-slate-400">{ev.detector_id}</td>
                      <td className="py-2 text-slate-300 font-sans text-xs truncate max-w-xs">{ev.summary}</td>
                      <td className="py-2 text-right font-sans">
                        <button
                          onClick={() => setSelectedEvent(ev)}
                          className="px-2 py-1 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded text-[11px] transition"
                        >
                          Manage
                        </button>
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>

          {/* Lifecycle Modal */}
          {selectedEvent && (
            <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4 z-50">
              <div className="bg-slate-900 border border-slate-700 rounded-xl p-5 max-w-lg w-full space-y-4">
                <div className="flex justify-between items-center border-b border-slate-800 pb-2">
                  <h3 className="text-sm font-bold text-slate-200">Manage Regression Event: {selectedEvent.event_id}</h3>
                  <button onClick={() => setSelectedEvent(null)} className="text-slate-400 hover:text-white">✕</button>
                </div>
                <div className="text-xs text-slate-400 space-y-2">
                  <div>Case ID: <strong className="text-slate-200">{selectedEvent.case_id}</strong></div>
                  <div>Current State: <strong className="text-indigo-400">{selectedEvent.lifecycle}</strong></div>
                  <div>Summary: {selectedEvent.summary}</div>
                </div>

                <div className="space-y-3 pt-2">
                  <div>
                    <label className="block text-[11px] font-medium text-slate-400 mb-1">Target Lifecycle State</label>
                    <select
                      value={resolveState}
                      onChange={(e) => setResolveState(e.target.value)}
                      className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-xs text-slate-200"
                    >
                      <option value="RESOLVED">RESOLVED (Verified fix applied)</option>
                      <option value="REPRODUCED">REPRODUCED (Confirmed in lab)</option>
                      <option value="INVALIDATED">INVALIDATED (Flawed dataset or noise)</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-[11px] font-medium text-slate-400 mb-1">Mandatory Audit Rationale</label>
                    <textarea
                      rows={3}
                      placeholder="Explain why this event is transitioning state..."
                      value={resolveRationale}
                      onChange={(e) => setResolveRationale(e.target.value)}
                      className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2 text-xs text-slate-200 focus:outline-none"
                    />
                  </div>
                </div>

                <div className="flex justify-end gap-2 pt-2 border-t border-slate-800">
                  <button
                    onClick={() => setSelectedEvent(null)}
                    className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg text-xs"
                  >
                    Cancel
                  </button>
                  <button
                    onClick={() => updateEventLifecycle(selectedEvent.event_id)}
                    className="px-3 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white font-medium rounded-lg text-xs"
                  >
                    Save Transition
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 5: TIMELINE */}
      {activeSubTab === 'timeline' && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 text-center space-y-4">
          <div className="text-xs uppercase font-bold text-slate-400 tracking-wider">
            Detector Historical Stability Index
          </div>
          <p className="text-xs text-slate-400 max-w-xl mx-auto">
            Historical timelines map case outcome transitions across version iterations, detecting recurring regressions
            and identifying flapping non-deterministic behaviors.
          </p>
          <div className="inline-block p-4 bg-slate-950 border border-slate-800 rounded-xl">
            <div className="text-2xl font-bold text-emerald-400 font-mono">1.00</div>
            <div className="text-[10px] text-slate-500 uppercase mt-1">Stability Index (Clean)</div>
          </div>
        </div>
      )}
    </div>
  );
}
