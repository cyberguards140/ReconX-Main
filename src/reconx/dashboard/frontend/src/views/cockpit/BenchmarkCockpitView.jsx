import React, { useState, useEffect } from 'react';

export default function BenchmarkCockpitView({ currentTarget }) {
  const [activeSubTab, setActiveSubTab] = useState('runs');
  const [runs, setRuns] = useState([]);
  const [selectedRun, setSelectedRun] = useState(null);
  const [cases, setCases] = useState([]);
  const [selectedCase, setSelectedCase] = useState(null);
  const [comparison, setComparison] = useState(null);
  const [reportContent, setReportContent] = useState('');
  const [reportFormat, setReportFormat] = useState('markdown');
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState(null);
  const [successMsg, setSuccessMsg] = useState(null);

  // Filters
  const [outcomeFilter, setOutcomeFilter] = useState('');
  const [caseTypeFilter, setCaseTypeFilter] = useState('');
  const [searchFilter, setSearchFilter] = useState('');

  // Comparison inputs
  const [compareRunA, setCompareRunA] = useState('');
  const [compareRunB, setCompareRunB] = useState('');

  // Launcher & Preflight state
  const [launchDetectorId, setLaunchDetectorId] = useState('horizon.web.header_anomaly');
  const [launchDetectorVersion, setLaunchDetectorVersion] = useState('1.0.0');
  const [launchDatasetId, setLaunchDatasetId] = useState('authorization-detector-demo');
  const [launchDatasetVersion, setLaunchDatasetVersion] = useState('1.0.0');
  const [launchMode, setLaunchMode] = useState('FULL');
  const [launchPolicy, setLaunchPolicy] = useState('EXACT_MATCH');
  const [launchTimeout, setLaunchTimeout] = useState(5.0);
  const [preflightReport, setPreflightReport] = useState(null);

  const fetchRuns = async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await fetch('/api/v1/benchmarks/runs');
      if (res.ok) {
        const data = await res.json();
        setRuns(data.runs || []);
        if (data.runs && data.runs.length > 0 && !selectedRun) {
          setSelectedRun(data.runs[0]);
          fetchCaseResults(data.runs[0].benchmark_id);
          if (data.runs.length >= 2) {
            setCompareRunA(data.runs[1].benchmark_id);
            setCompareRunB(data.runs[0].benchmark_id);
          }
        }
      }
    } catch (e) {
      console.warn("Could not fetch benchmark runs:", e);
    } finally {
      setLoading(false);
    }
  };

  const fetchCaseResults = async (benchmarkId) => {
    try {
      const res = await fetch(`/api/v1/benchmarks/runs/${benchmarkId}/cases?limit=200`);
      if (res.ok) {
        const data = await res.json();
        setCases(data.cases || []);
      }
    } catch (e) {
      console.warn("Could not fetch case results:", e);
    }
  };

  const fetchReport = async (benchmarkId, fmt) => {
    try {
      const res = await fetch(`/api/v1/benchmarks/runs/${benchmarkId}/report?format=${fmt}`);
      if (res.ok) {
        if (fmt === 'json') {
          const data = await res.json();
          setReportContent(JSON.stringify(data, null, 2));
        } else {
          const data = await res.json();
          setReportContent(data.report || '');
        }
      }
    } catch (e) {
      console.warn("Could not fetch report:", e);
    }
  };

  const runPreflightDryRun = async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await fetch('/api/v1/benchmarks/dry-run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          detector_id: launchDetectorId,
          detector_version: launchDetectorVersion,
          dataset_id: launchDatasetId,
          dataset_version: launchDatasetVersion,
          mode: launchMode,
          comparison_policy: launchPolicy,
          timeout_seconds: parseFloat(launchTimeout),
        }),
      });
      const data = await res.json();
      if (res.ok) {
        setPreflightReport(data.report);
        setSuccessMsg(data.passed ? "Preflight check passed! All criteria verified." : "Preflight failed checks.");
      } else {
        setErrorMsg(data.detail || "Preflight check failed.");
      }
    } catch (e) {
      setErrorMsg(String(e));
    } finally {
      setLoading(false);
    }
  };

  const executeBenchmark = async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      // 1. Create run
      const createRes = await fetch('/api/v1/benchmarks/runs', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          detector_id: launchDetectorId,
          detector_version: launchDetectorVersion,
          dataset_id: launchDatasetId,
          dataset_version: launchDatasetVersion,
          mode: launchMode,
          comparison_policy: launchPolicy,
          timeout_seconds: parseFloat(launchTimeout),
        }),
      });
      if (!createRes.ok) {
        const err = await createRes.json();
        throw new Error(err.detail || "Failed to create benchmark run.");
      }
      const createData = await createRes.json();
      const bId = createData.benchmark_id;

      // 2. Execute run
      const execRes = await fetch(`/api/v1/benchmarks/runs/${bId}/execute`, { method: 'POST' });
      if (!execRes.ok) {
        const err = await execRes.json();
        throw new Error(err.detail || "Execution failed.");
      }
      const execData = await execRes.json();
      setSuccessMsg(`Benchmark ${bId} executed successfully!`);
      await fetchRuns();
      setSelectedRun(execData.run);
      fetchCaseResults(bId);
      setActiveSubTab('runs');
    } catch (e) {
      setErrorMsg(String(e));
    } finally {
      setLoading(false);
    }
  };

  const handleCompare = async () => {
    if (!compareRunA || !compareRunB) {
      setErrorMsg("Select both Run A and Run B to compare.");
      return;
    }
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await fetch('/api/v1/benchmarks/compare', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ benchmark_a_id: compareRunA, benchmark_b_id: compareRunB }),
      });
      if (res.ok) {
        const data = await res.json();
        setComparison(data.comparison);
      } else {
        const err = await res.json();
        setErrorMsg(err.detail || "Failed to compare benchmark runs.");
      }
    } catch (e) {
      setErrorMsg(String(e));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRuns();
  }, []);

  useEffect(() => {
    if (selectedRun) {
      fetchCaseResults(selectedRun.benchmark_id);
      fetchReport(selectedRun.benchmark_id, reportFormat);
    }
  }, [selectedRun, reportFormat]);

  const filteredCases = cases.filter(c => {
    if (outcomeFilter && c.outcome !== outcomeFilter) return false;
    if (caseTypeFilter && c.case_type !== caseTypeFilter) return false;
    if (searchFilter && !c.case_id.toLowerCase().includes(searchFilter.toLowerCase())) return false;
    return true;
  });

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="bg-surface border border-border p-5 rounded-lg flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-bold text-text flex items-center gap-2">
              <span className="p-1.5 rounded bg-primary/10 text-primary font-mono text-sm">P194</span>
              Automated Detection Benchmark
            </h1>
            <span className="text-[10px] bg-secondary/10 text-secondary border border-secondary/20 px-2 py-0.5 rounded font-mono">
              Generation 10: Research Lab
            </span>
          </div>
          <p className="text-xs text-text-secondary mt-1">
            Reproducible offline detector evaluation, precision/recall verification, version regression matrices, and blind execution.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setActiveSubTab('preflight')}
            className="px-3 py-1.5 bg-primary hover:bg-primary/90 text-primary-contrast text-xs font-semibold rounded shadow transition flex items-center gap-1.5"
          >
            <span>+</span> Launch Benchmark
          </button>
          <button
            onClick={fetchRuns}
            className="px-3 py-1.5 bg-surface-secondary hover:bg-surface-secondary/80 text-text text-xs rounded border border-border transition"
          >
            Refresh
          </button>
        </div>
      </div>

      {/* Notifications */}
      {errorMsg && (
        <div className="p-3 bg-error/10 border border-error/30 text-error text-xs rounded flex justify-between items-center">
          <span>{errorMsg}</span>
          <button onClick={() => setErrorMsg(null)} className="text-error font-bold ml-2">×</button>
        </div>
      )}
      {successMsg && (
        <div className="p-3 bg-success/10 border border-success/30 text-success text-xs rounded flex justify-between items-center">
          <span>{successMsg}</span>
          <button onClick={() => setSuccessMsg(null)} className="text-success font-bold ml-2">×</button>
        </div>
      )}

      {/* Navigation Subtabs */}
      <div className="flex border-b border-border space-x-1 overflow-x-auto text-xs font-medium">
        {[
          { id: 'runs', label: 'Runs Dashboard' },
          { id: 'explorer', label: 'Case Results Explorer' },
          { id: 'metrics', label: 'Metrics & Confusion Matrix' },
          { id: 'compare', label: 'Comparison & Regression' },
          { id: 'preflight', label: 'Pre-flight & Launcher' },
          { id: 'reports', label: 'Reports & Export' },
        ].map(tab => (
          <button
            key={tab.id}
            onClick={() => setActiveSubTab(tab.id)}
            className={`px-4 py-2 border-b-2 font-medium transition whitespace-nowrap ${
              activeSubTab === tab.id
                ? 'border-primary text-primary font-bold'
                : 'border-transparent text-text-secondary hover:text-text'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab 1: Runs Dashboard */}
      {activeSubTab === 'runs' && (
        <div className="space-y-4">
          <div className="bg-surface border border-border rounded-lg overflow-hidden">
            <div className="p-3 bg-surface-secondary border-b border-border flex justify-between items-center text-xs">
              <span className="font-semibold text-text">Recorded Benchmark Executions ({runs.length})</span>
              <span className="text-text-secondary text-[11px]">Strict Epistemic Isolation: Observation ≠ Label ≠ Truth</span>
            </div>
            {runs.length === 0 ? (
              <div className="p-8 text-center text-text-secondary text-xs">
                No benchmark runs found. Go to <b>Pre-flight & Launcher</b> to run your first benchmark.
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-surface-secondary text-text-secondary text-[10px] uppercase font-mono border-b border-border">
                    <tr>
                      <th className="py-2.5 px-3">Benchmark ID</th>
                      <th className="py-2.5 px-3">Detector</th>
                      <th className="py-2.5 px-3">Dataset Snapshot</th>
                      <th className="py-2.5 px-3">Status</th>
                      <th className="py-2.5 px-3 text-right">Precision</th>
                      <th className="py-2.5 px-3 text-right">Recall</th>
                      <th className="py-2.5 px-3 text-right">F1 Score</th>
                      <th className="py-2.5 px-3 text-right">TP / FP / FN</th>
                      <th className="py-2.5 px-3 text-right">Duration</th>
                      <th className="py-2.5 px-3 text-center">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border font-mono">
                    {runs.map(r => {
                      const s = r.summary;
                      const isSel = selectedRun && selectedRun.benchmark_id === r.benchmark_id;
                      return (
                        <tr
                          key={r.benchmark_id}
                          onClick={() => { setSelectedRun(r); }}
                          className={`hover:bg-surface-hover cursor-pointer transition ${isSel ? 'bg-primary/5' : ''}`}
                        >
                          <td className="py-2 px-3 font-bold text-primary">{r.benchmark_id}</td>
                          <td className="py-2 px-3 text-text">{r.detector_id}@{r.detector_version}</td>
                          <td className="py-2 px-3 text-text-secondary">{r.dataset_id}@{r.dataset_version}</td>
                          <td className="py-2 px-3">
                            <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                              r.status === 'COMPLETED' ? 'bg-success/20 text-success' :
                              r.status === 'RUNNING' ? 'bg-warning/20 text-warning animate-pulse' :
                              'bg-error/20 text-error'
                            }`}>
                              {r.status}
                            </span>
                          </td>
                          <td className="py-2 px-3 text-right font-semibold text-text">
                            {s && s.precision !== null ? `${(s.precision * 100).toFixed(1)}%` : 'N/A'}
                          </td>
                          <td className="py-2 px-3 text-right font-semibold text-text">
                            {s && s.recall !== null ? `${(s.recall * 100).toFixed(1)}%` : 'N/A'}
                          </td>
                          <td className="py-2 px-3 text-right font-semibold text-text">
                            {s && s.f1 !== null ? `${(s.f1 * 100).toFixed(1)}%` : 'N/A'}
                          </td>
                          <td className="py-2 px-3 text-right text-text-secondary text-[11px]">
                            {s ? `${s.tp} / ${s.fp} / ${s.fn}` : '-'}
                          </td>
                          <td className="py-2 px-3 text-right text-text-secondary">
                            {s ? `${s.duration_seconds}s` : '-'}
                          </td>
                          <td className="py-2 px-3 text-center">
                            <button
                              onClick={(e) => { e.stopPropagation(); setSelectedRun(r); setActiveSubTab('explorer'); }}
                              className="px-2 py-0.5 bg-surface-secondary hover:bg-surface-secondary/80 text-[10px] rounded border border-border"
                            >
                              Explore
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
        </div>
      )}

      {/* Tab 2: Case Results Explorer */}
      {activeSubTab === 'explorer' && (
        <div className="space-y-4">
          {selectedRun ? (
            <>
              {/* Active Run Banner */}
              <div className="bg-surface border border-border p-4 rounded-lg flex flex-col md:flex-row justify-between items-start md:items-center gap-3 text-xs">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-sm text-text">Benchmark: {selectedRun.benchmark_id}</span>
                    <span className="px-2 py-0.5 rounded text-[10px] bg-primary/10 text-primary font-mono">{selectedRun.status}</span>
                  </div>
                  <div className="text-text-secondary mt-1 font-mono text-[11px]">
                    Detector: {selectedRun.detector_id}@{selectedRun.detector_version} | Snapshot: {selectedRun.snapshot_id}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <select
                    value={outcomeFilter}
                    onChange={(e) => setOutcomeFilter(e.target.value)}
                    className="bg-surface-secondary border border-border rounded px-2 py-1 text-xs text-text"
                  >
                    <option value="">All Outcomes</option>
                    <option value="TRUE_POSITIVE">TRUE_POSITIVE</option>
                    <option value="TRUE_NEGATIVE">TRUE_NEGATIVE</option>
                    <option value="FALSE_POSITIVE">FALSE_POSITIVE</option>
                    <option value="FALSE_NEGATIVE">FALSE_NEGATIVE</option>
                    <option value="INCONCLUSIVE">INCONCLUSIVE</option>
                  </select>
                  <input
                    type="text"
                    placeholder="Search case ID..."
                    value={searchFilter}
                    onChange={(e) => setSearchFilter(e.target.value)}
                    className="bg-surface-secondary border border-border rounded px-2 py-1 text-xs text-text placeholder-text-secondary/50 font-mono"
                  />
                </div>
              </div>

              {/* Case Results Table */}
              <div className="bg-surface border border-border rounded-lg overflow-hidden">
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs font-mono">
                    <thead className="bg-surface-secondary text-text-secondary text-[10px] uppercase border-b border-border">
                      <tr>
                        <th className="py-2.5 px-3">Case ID</th>
                        <th className="py-2.5 px-3">Type</th>
                        <th className="py-2.5 px-3 text-center">Expected Trigger</th>
                        <th className="py-2.5 px-3 text-center">Observed Trigger</th>
                        <th className="py-2.5 px-3">Observed Classification</th>
                        <th className="py-2.5 px-3">Outcome</th>
                        <th className="py-2.5 px-3">Status</th>
                        <th className="py-2.5 px-3 text-right">Latency</th>
                        <th className="py-2.5 px-3 text-center">Detail</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-border">
                      {filteredCases.map(c => {
                        const isTP = c.outcome === 'TRUE_POSITIVE';
                        const isTN = c.outcome === 'TRUE_NEGATIVE';
                        const isFP = c.outcome === 'FALSE_POSITIVE';
                        const isFN = c.outcome === 'FALSE_NEGATIVE';
                        const outcomeColor = isTP ? 'text-success bg-success/10' :
                                             isTN ? 'text-primary bg-primary/10' :
                                             (isFP || isFN) ? 'text-error bg-error/10' : 'text-warning bg-warning/10';

                        return (
                          <tr key={c.case_id} className="hover:bg-surface-hover transition">
                            <td className="py-2 px-3 font-bold text-text">{c.case_id}</td>
                            <td className="py-2 px-3 text-text-secondary">{c.case_type}</td>
                            <td className="py-2 px-3 text-center">
                              {c.expected_trigger ? <span className="text-success font-bold">YES</span> : <span className="text-text-secondary">NO</span>}
                            </td>
                            <td className="py-2 px-3 text-center">
                              {c.observed_trigger ? <span className="text-warning font-bold">YES</span> : <span className="text-text-secondary">NO</span>}
                            </td>
                            <td className="py-2 px-3 text-text">{c.observed_classification || '-'}</td>
                            <td className="py-2 px-3">
                              <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${outcomeColor}`}>
                                {c.outcome}
                              </span>
                            </td>
                            <td className="py-2 px-3 text-text-secondary">{c.execution_status}</td>
                            <td className="py-2 px-3 text-right text-text-secondary">{c.execution_time_ms} ms</td>
                            <td className="py-2 px-3 text-center">
                              <button
                                onClick={() => setSelectedCase(c)}
                                className="px-2 py-0.5 bg-surface-secondary hover:bg-surface-secondary/80 text-[10px] rounded border border-border"
                              >
                                View
                              </button>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Case Detail Modal */}
              {selectedCase && (
                <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4 z-50">
                  <div className="bg-surface border border-border rounded-lg max-w-2xl w-full p-5 space-y-4 shadow-xl">
                    <div className="flex justify-between items-center border-b border-border pb-3">
                      <div>
                        <h3 className="font-bold text-sm text-text font-mono">Case Result: {selectedCase.case_id}</h3>
                        <span className="text-xs text-text-secondary">Execution ID: {selectedCase.execution_id}</span>
                      </div>
                      <button
                        onClick={() => setSelectedCase(null)}
                        className="text-text-secondary hover:text-text text-sm font-bold"
                      >
                        ✕
                      </button>
                    </div>

                    <div className="grid grid-cols-2 gap-3 text-xs">
                      <div className="p-3 bg-surface-secondary border border-border rounded">
                        <span className="font-bold text-text-secondary uppercase text-[10px]">Expected Ground Truth</span>
                        <div className="mt-1 font-mono">Trigger: <b>{selectedCase.expected_trigger ? 'YES' : 'NO'}</b></div>
                        <div className="font-mono">Class: <b>{selectedCase.expected_classification || 'None'}</b></div>
                        <div className="font-mono">Confidence: <b>{selectedCase.expected_confidence || 'N/A'}</b></div>
                      </div>
                      <div className="p-3 bg-surface-secondary border border-border rounded">
                        <span className="font-bold text-text-secondary uppercase text-[10px]">Observed Detector Output</span>
                        <div className="mt-1 font-mono">Trigger: <b>{selectedCase.observed_trigger ? 'YES' : 'NO'}</b></div>
                        <div className="font-mono">Class: <b>{selectedCase.observed_classification || 'None'}</b></div>
                        <div className="font-mono">Confidence: <b>{selectedCase.observed_confidence || 'N/A'}</b></div>
                      </div>
                    </div>

                    {selectedCase.comparison && (
                      <div className="p-3 bg-surface-secondary border border-border rounded text-xs space-y-1">
                        <span className="font-bold text-text-secondary uppercase text-[10px]">Comparison Evaluator Analysis</span>
                        <div className="text-text font-semibold">Outcome: <span className="text-primary font-mono">{selectedCase.outcome}</span></div>
                        <div className="text-text-secondary">{selectedCase.comparison.reason}</div>
                      </div>
                    )}

                    {selectedCase.error_message && (
                      <div className="p-3 bg-error/10 border border-error/30 text-error rounded text-xs font-mono">
                        Error: {selectedCase.error_message}
                      </div>
                    )}

                    <div className="flex justify-end">
                      <button
                        onClick={() => setSelectedCase(null)}
                        className="px-4 py-1.5 bg-surface-secondary hover:bg-surface-secondary/80 text-text text-xs rounded border border-border"
                      >
                        Close
                      </button>
                    </div>
                  </div>
                </div>
              )}
            </>
          ) : (
            <div className="p-8 text-center text-text-secondary text-xs">
              Select a benchmark run from the <b>Runs Dashboard</b> to view its case-level results.
            </div>
          )}
        </div>
      )}

      {/* Tab 3: Metrics & Confusion Matrix */}
      {activeSubTab === 'metrics' && (
        <div className="space-y-6">
          {selectedRun && selectedRun.summary ? (
            <>
              {/* Scorecard Grid */}
              <div className="grid grid-cols-2 md:grid-cols-6 gap-3">
                {[
                  { label: 'Precision (PPV)', value: selectedRun.summary.precision !== null ? `${(selectedRun.summary.precision * 100).toFixed(1)}%` : 'N/A', sub: `TP=${selectedRun.summary.tp}, FP=${selectedRun.summary.fp}` },
                  { label: 'Recall (Sens)', value: selectedRun.summary.recall !== null ? `${(selectedRun.summary.recall * 100).toFixed(1)}%` : 'N/A', sub: `TP=${selectedRun.summary.tp}, FN=${selectedRun.summary.fn}` },
                  { label: 'F1 Score', value: selectedRun.summary.f1 !== null ? `${(selectedRun.summary.f1 * 100).toFixed(1)}%` : 'N/A', sub: 'Harmonic Mean' },
                  { label: 'Accuracy', value: selectedRun.summary.accuracy !== null ? `${(selectedRun.summary.accuracy * 100).toFixed(1)}%` : 'N/A', sub: `Tot=${selectedRun.summary.total_cases}` },
                  { label: 'Specificity', value: selectedRun.summary.specificity !== null ? `${(selectedRun.summary.specificity * 100).toFixed(1)}%` : 'N/A', sub: `TN=${selectedRun.summary.tn}, FP=${selectedRun.summary.fp}` },
                  { label: 'Throughput', value: `${selectedRun.summary.cases_per_sec}`, sub: 'Cases / Second' },
                ].map((m, i) => (
                  <div key={i} className="p-4 bg-surface border border-border rounded-lg text-center">
                    <div className="text-xl font-bold text-primary font-mono">{m.value}</div>
                    <div className="text-[10px] text-text-secondary font-semibold uppercase mt-1">{m.label}</div>
                    <div className="text-[10px] text-text-secondary/70 font-mono mt-0.5">{m.sub}</div>
                  </div>
                ))}
              </div>

              {/* Confusion Matrix Section */}
              {selectedRun.summary.metrics && selectedRun.summary.metrics.confusion_matrix && (
                <div className="bg-surface border border-border p-5 rounded-lg space-y-3">
                  <div className="flex justify-between items-center">
                    <h3 className="text-xs font-bold text-text uppercase tracking-wider font-mono">
                      Structured Confusion Matrix
                    </h3>
                    <span className="text-[11px] text-text-secondary">Rows: True Label | Columns: Predicted Label</span>
                  </div>

                  <div className="overflow-x-auto">
                    <table className="w-full text-center text-xs font-mono border border-border">
                      <thead className="bg-surface-secondary text-text-secondary text-[10px]">
                        <tr>
                          <th className="p-2 border border-border text-left">True \ Pred</th>
                          {selectedRun.summary.metrics.confusion_matrix.labels.map(l => (
                            <th key={l} className="p-2 border border-border font-bold text-primary">{l}</th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {selectedRun.summary.metrics.confusion_matrix.labels.map((rowLbl, rIdx) => (
                          <tr key={rowLbl}>
                            <td className="p-2 border border-border font-bold text-left bg-surface-secondary/50 text-text">{rowLbl}</td>
                            {selectedRun.summary.metrics.confusion_matrix.labels.map((colLbl, cIdx) => {
                              const val = selectedRun.summary.metrics.confusion_matrix.matrix[rIdx][cIdx];
                              const isDiagonal = rIdx === cIdx;
                              return (
                                <td
                                  key={colLbl}
                                  className={`p-2 border border-border font-bold ${
                                    isDiagonal ? 'bg-success/15 text-success' : val > 0 ? 'bg-error/15 text-error' : 'text-text-secondary'
                                  }`}
                                >
                                  {val}
                                </td>
                              );
                            })}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              {/* Latency Distribution */}
              {selectedRun.summary.metrics && selectedRun.summary.metrics.latency && (
                <div className="bg-surface border border-border p-5 rounded-lg space-y-3">
                  <h3 className="text-xs font-bold text-text uppercase tracking-wider font-mono">
                    Detector Execution Latency Telemetry
                  </h3>
                  <div className="grid grid-cols-2 md:grid-cols-6 gap-3 text-center text-xs font-mono">
                    <div className="p-2 bg-surface-secondary border border-border rounded">
                      <div className="font-bold text-text">{selectedRun.summary.metrics.latency.mean_ms} ms</div>
                      <div className="text-[10px] text-text-secondary uppercase">Mean</div>
                    </div>
                    <div className="p-2 bg-surface-secondary border border-border rounded">
                      <div className="font-bold text-text">{selectedRun.summary.metrics.latency.median_ms} ms</div>
                      <div className="text-[10px] text-text-secondary uppercase">Median</div>
                    </div>
                    <div className="p-2 bg-surface-secondary border border-border rounded">
                      <div className="font-bold text-text">{selectedRun.summary.metrics.latency.min_ms} ms</div>
                      <div className="text-[10px] text-text-secondary uppercase">Min</div>
                    </div>
                    <div className="p-2 bg-surface-secondary border border-border rounded">
                      <div className="font-bold text-text">{selectedRun.summary.metrics.latency.max_ms} ms</div>
                      <div className="text-[10px] text-text-secondary uppercase">Max</div>
                    </div>
                    <div className="p-2 bg-surface-secondary border border-border rounded">
                      <div className="font-bold text-text">{selectedRun.summary.metrics.latency.p95_ms} ms</div>
                      <div className="text-[10px] text-text-secondary uppercase">p95</div>
                    </div>
                    <div className="p-2 bg-surface-secondary border border-border rounded">
                      <div className="font-bold text-text">{selectedRun.summary.metrics.latency.p99_ms} ms</div>
                      <div className="text-[10px] text-text-secondary uppercase">p99</div>
                    </div>
                  </div>
                </div>
              )}
            </>
          ) : (
            <div className="p-8 text-center text-text-secondary text-xs">
              Select a completed benchmark run to inspect its detailed performance metrics.
            </div>
          )}
        </div>
      )}

      {/* Tab 4: Comparison & Regression */}
      {activeSubTab === 'compare' && (
        <div className="space-y-6">
          <div className="bg-surface border border-border p-5 rounded-lg space-y-4">
            <h3 className="text-xs font-bold text-text uppercase tracking-wider font-mono">
              Compare Two Benchmark Executions
            </h3>
            <p className="text-xs text-text-secondary">
              Compare baseline detector performance against candidate improvements on the exact same dataset snapshot.
            </p>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-[11px] text-text-secondary mb-1">Baseline Run A:</label>
                <select
                  value={compareRunA}
                  onChange={(e) => setCompareRunA(e.target.value)}
                  className="w-full bg-surface-secondary border border-border rounded p-2 text-xs text-text font-mono"
                >
                  <option value="">Select Baseline Run...</option>
                  {runs.map(r => (
                    <option key={r.benchmark_id} value={r.benchmark_id}>
                      {r.benchmark_id} ({r.detector_id}@{r.detector_version})
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-[11px] text-text-secondary mb-1">Candidate Run B:</label>
                <select
                  value={compareRunB}
                  onChange={(e) => setCompareRunB(e.target.value)}
                  className="w-full bg-surface-secondary border border-border rounded p-2 text-xs text-text font-mono"
                >
                  <option value="">Select Candidate Run...</option>
                  {runs.map(r => (
                    <option key={r.benchmark_id} value={r.benchmark_id}>
                      {r.benchmark_id} ({r.detector_id}@{r.detector_version})
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <button
              onClick={handleCompare}
              disabled={loading || !compareRunA || !compareRunB}
              className="px-4 py-2 bg-primary hover:bg-primary/90 text-primary-contrast text-xs font-semibold rounded shadow transition"
            >
              Compute Regression & Deltas
            </button>
          </div>

          {comparison && (
            <div className="bg-surface border border-border p-5 rounded-lg space-y-5">
              <div className="flex justify-between items-center border-b border-border pb-3">
                <div>
                  <h3 className="font-bold text-sm text-text font-mono">
                    Comparison: {comparison.benchmark_a_id} vs {comparison.benchmark_b_id}
                  </h3>
                  <div className="text-xs text-text-secondary mt-0.5">
                    Snapshot: <span className="font-mono">{comparison.snapshot_id}</span>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <span className={`px-2.5 py-1 rounded text-xs font-bold font-mono ${
                    comparison.overall_behavior === 'IMPROVED' ? 'bg-success/20 text-success' :
                    comparison.overall_behavior === 'REGRESSED' ? 'bg-error/20 text-error' : 'bg-warning/20 text-warning'
                  }`}>
                    {comparison.overall_behavior}
                  </span>
                  <span className="px-2.5 py-1 rounded text-xs font-mono bg-surface-secondary text-text border border-border">
                    {comparison.reproducibility_status}
                  </span>
                </div>
              </div>

              {/* Metric Deltas Grid */}
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                {Object.entries(comparison.metric_deltas).map(([k, v]) => (
                  <div key={k} className="p-3 bg-surface-secondary border border-border rounded text-center">
                    <div className={`text-base font-bold font-mono ${
                      v > 0 && !k.includes('fp') && !k.includes('fn') && !k.includes('error') ? 'text-success' :
                      v < 0 ? 'text-error' : 'text-text'
                    }`}>
                      {v !== null ? (v > 0 ? `+${v}` : v) : 'N/A'}
                    </div>
                    <div className="text-[10px] text-text-secondary uppercase mt-1 font-mono">{k}</div>
                  </div>
                ))}
              </div>

              {/* Case Regressions Table */}
              {comparison.case_regressions && comparison.case_regressions.length > 0 && (
                <div className="space-y-2">
                  <h4 className="text-xs font-bold text-text uppercase font-mono">Case-Level Behavioral Shifts</h4>
                  <div className="overflow-x-auto max-h-60 border border-border rounded">
                    <table className="w-full text-left text-xs font-mono">
                      <thead className="bg-surface-secondary text-text-secondary text-[10px] uppercase sticky top-0">
                        <tr>
                          <th className="py-2 px-3">Case ID</th>
                          <th className="py-2 px-3">Baseline Outcome</th>
                          <th className="py-2 px-3">Candidate Outcome</th>
                          <th className="py-2 px-3">Behavior Transition</th>
                          <th className="py-2 px-3">Reason</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-border">
                        {comparison.case_regressions.map(cr => (
                          <tr key={cr.case_id} className="hover:bg-surface-hover">
                            <td className="py-1.5 px-3 font-bold text-text">{cr.case_id}</td>
                            <td className="py-1.5 px-3 text-text-secondary">{cr.run_a_outcome}</td>
                            <td className="py-1.5 px-3 text-text">{cr.run_b_outcome}</td>
                            <td className="py-1.5 px-3">
                              <span className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${
                                cr.behavior_change === 'IMPROVED' ? 'bg-success/20 text-success' :
                                cr.behavior_change === 'REGRESSED' ? 'bg-error/20 text-error' : 'bg-surface-secondary text-text-secondary'
                              }`}>
                                {cr.behavior_change}
                              </span>
                            </td>
                            <td className="py-1.5 px-3 text-text-secondary text-[11px]">{cr.reason}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* Tab 5: Pre-flight & Launcher */}
      {activeSubTab === 'preflight' && (
        <div className="space-y-6">
          <div className="bg-surface border border-border p-5 rounded-lg space-y-4">
            <h3 className="text-xs font-bold text-text uppercase tracking-wider font-mono">
              Benchmark Launcher Configuration
            </h3>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
              <div>
                <label className="block text-text-secondary mb-1">Detector ID:</label>
                <input
                  type="text"
                  value={launchDetectorId}
                  onChange={(e) => setLaunchDetectorId(e.target.value)}
                  className="w-full bg-surface-secondary border border-border rounded p-2 text-text font-mono"
                />
              </div>
              <div>
                <label className="block text-text-secondary mb-1">Detector Version:</label>
                <input
                  type="text"
                  value={launchDetectorVersion}
                  onChange={(e) => setLaunchDetectorVersion(e.target.value)}
                  className="w-full bg-surface-secondary border border-border rounded p-2 text-text font-mono"
                />
              </div>
              <div>
                <label className="block text-text-secondary mb-1">Dataset ID:</label>
                <input
                  type="text"
                  value={launchDatasetId}
                  onChange={(e) => setLaunchDatasetId(e.target.value)}
                  className="w-full bg-surface-secondary border border-border rounded p-2 text-text font-mono"
                />
              </div>
              <div>
                <label className="block text-text-secondary mb-1">Dataset Version:</label>
                <input
                  type="text"
                  value={launchDatasetVersion}
                  onChange={(e) => setLaunchDatasetVersion(e.target.value)}
                  className="w-full bg-surface-secondary border border-border rounded p-2 text-text font-mono"
                />
              </div>
              <div>
                <label className="block text-text-secondary mb-1">Operating Mode:</label>
                <select
                  value={launchMode}
                  onChange={(e) => setLaunchMode(e.target.value)}
                  className="w-full bg-surface-secondary border border-border rounded p-2 text-text font-mono"
                >
                  <option value="FULL">FULL (All cases)</option>
                  <option value="SMOKE">SMOKE (Fast 5 cases)</option>
                  <option value="REGRESSION">REGRESSION (Only regression cases)</option>
                  <option value="HOLDOUT">HOLDOUT (Protected split)</option>
                </select>
              </div>
              <div>
                <label className="block text-text-secondary mb-1">Comparison Policy:</label>
                <select
                  value={launchPolicy}
                  onChange={(e) => setLaunchPolicy(e.target.value)}
                  className="w-full bg-surface-secondary border border-border rounded p-2 text-text font-mono"
                >
                  <option value="EXACT_MATCH">EXACT_MATCH (Exact vulnerability classification)</option>
                  <option value="CATEGORY_MATCH">CATEGORY_MATCH (Hierarchical category match)</option>
                  <option value="TRIGGER_ONLY">TRIGGER_ONLY (Trigger state only)</option>
                </select>
              </div>
            </div>

            <div className="flex items-center gap-3 pt-2">
              <button
                onClick={runPreflightDryRun}
                disabled={loading}
                className="px-4 py-2 bg-surface-secondary hover:bg-surface-secondary/80 text-text text-xs rounded border border-border font-semibold transition"
              >
                Pre-flight Check (Dry Run)
              </button>
              <button
                onClick={executeBenchmark}
                disabled={loading}
                className="px-4 py-2 bg-primary hover:bg-primary/90 text-primary-contrast text-xs font-semibold rounded shadow transition"
              >
                Execute Benchmark
              </button>
            </div>
          </div>

          {/* Preflight Report Card */}
          {preflightReport && (
            <div className="bg-surface border border-border p-5 rounded-lg space-y-4">
              <div className="flex justify-between items-center border-b border-border pb-3">
                <h3 className="font-bold text-sm text-text font-mono">
                  Pre-flight Dry Run Verification
                </h3>
                <span className={`px-2.5 py-1 rounded text-xs font-bold font-mono ${
                  preflightReport.passed ? 'bg-success/20 text-success' : 'bg-error/20 text-error'
                }`}>
                  {preflightReport.passed ? 'PRE-FLIGHT PASSED' : 'PRE-FLIGHT FAILED'}
                </span>
              </div>

              <div className="space-y-2 text-xs">
                {preflightReport.checks.map((chk, i) => (
                  <div key={i} className="p-2.5 bg-surface-secondary border border-border rounded flex items-center justify-between">
                    <span className="font-mono text-text">{chk.check_name}</span>
                    <span className={chk.passed ? 'text-success font-semibold' : 'text-error font-semibold'}>
                      {chk.passed ? '✓ ' : '✗ '} {chk.message}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Tab 6: Reports & Export */}
      {activeSubTab === 'reports' && (
        <div className="space-y-4">
          {selectedRun ? (
            <div className="bg-surface border border-border p-5 rounded-lg space-y-4">
              <div className="flex justify-between items-center">
                <div>
                  <h3 className="text-xs font-bold text-text uppercase tracking-wider font-mono">
                    Benchmark Report: {selectedRun.benchmark_id}
                  </h3>
                  <span className="text-[11px] text-text-secondary font-mono">Pre-persistence secret redaction enforced</span>
                </div>
                <div className="flex items-center gap-2">
                  {['markdown', 'json', 'html'].map(fmt => (
                    <button
                      key={fmt}
                      onClick={() => setReportFormat(fmt)}
                      className={`px-3 py-1 text-xs rounded uppercase font-mono ${
                        reportFormat === fmt ? 'bg-primary text-primary-contrast font-bold' : 'bg-surface-secondary text-text-secondary border border-border'
                      }`}
                    >
                      {fmt}
                    </button>
                  ))}
                </div>
              </div>

              <div className="bg-surface-secondary border border-border rounded p-4 overflow-x-auto max-h-[500px]">
                <pre className="text-xs font-mono text-text whitespace-pre-wrap">
                  {reportContent || 'Loading report...'}
                </pre>
              </div>
            </div>
          ) : (
            <div className="p-8 text-center text-text-secondary text-xs">
              Select a benchmark run to view its formatted report.
            </div>
          )}
        </div>
      )}
    </div>
  );
}
