import React, { useState, useEffect } from 'react';
import {
  Gauge,
  Zap,
  TrendingUp,
  TrendingDown,
  Layers,
  Database,
  Cpu,
  Clock,
  ShieldCheck,
  ShieldAlert,
  Play,
  RefreshCw,
  Download,
  FileText,
  AlertTriangle,
  CheckCircle,
  XCircle,
  Sliders,
  Terminal,
  Activity,
  Award
} from 'lucide-react';

export default function PerformanceGovernanceCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview');
  const [summaryData, setSummaryData] = useState(null);
  const [budgets, setBudgets] = useState([]);
  const [workloads, setWorkloads] = useState([]);
  const [historyRuns, setHistoryRuns] = useState([]);
  const [regressions, setRegressions] = useState([]);
  const [cacheStats, setCacheStats] = useState([]);
  const [recommendations, setRecommendations] = useState([]);
  const [reportMarkdown, setReportMarkdown] = useState('');
  const [labResults, setLabResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [actionMessage, setActionMessage] = useState(null);
  const [runningBenchmark, setRunningBenchmark] = useState(null);

  const API_BASE = '/api/v1/performance';

  const fetchData = async () => {
    setLoading(true);
    try {
      const [sumRes, bRes, benchRes, regRes, cRes, recRes] = await Promise.all([
        fetch(`${API_BASE}/summary`).then(r => r.ok ? r.json() : null).catch(() => null),
        fetch(`${API_BASE}/budgets`).then(r => r.ok ? r.json() : []).catch(() => []),
        fetch(`${API_BASE}/benchmarks`).then(r => r.ok ? r.json() : { workloads: [], history: [] }).catch(() => ({ workloads: [], history: [] })),
        fetch(`${API_BASE}/regressions`).then(r => r.ok ? r.json() : []).catch(() => []),
        fetch(`${API_BASE}/cache`).then(r => r.ok ? r.json() : []).catch(() => []),
        fetch(`${API_BASE}/recommendations`).then(r => r.ok ? r.json() : []).catch(() => []),
      ]);
      setSummaryData(sumRes);
      setBudgets(bRes || []);
      setWorkloads(benchRes.workloads || []);
      setHistoryRuns(benchRes.history || []);
      setRegressions(regRes || []);
      setCacheStats(cRes || []);
      setRecommendations(recRes || []);
    } catch (err) {
      console.error("Failed to load performance data:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleRunBenchmark = async (workloadId) => {
    setRunningBenchmark(workloadId);
    setActionMessage(`Executing benchmark '${workloadId}'...`);
    try {
      const res = await fetch(`${API_BASE}/benchmarks/run`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ workload_id: workloadId })
      });
      if (res.ok) {
        const data = await res.json();
        setActionMessage(`Benchmark completed! Median: ${data.median_latency_ms} ms | Throughput: ${data.throughput_ops_sec} ops/s`);
        await fetchData();
      } else {
        setActionMessage(`Benchmark execution failed.`);
      }
    } catch (err) {
      setActionMessage(`Error: ${err.message}`);
    } finally {
      setRunningBenchmark(null);
    }
  };

  const handleRunLab = async (scenarioIndex = null) => {
    setActionMessage('Running synthetic verification lab...');
    try {
      const url = scenarioIndex ? `${API_BASE}/lab/run?scenario=${scenarioIndex}` : `${API_BASE}/lab/run`;
      const res = await fetch(url, { method: 'POST' });
      if (res.ok) {
        const data = await res.json();
        setLabResults(data.scenarios);
        setActionMessage(`Lab executed ${data.scenarios.length} scenarios successfully!`);
      }
    } catch (err) {
      setActionMessage(`Lab execution error: ${err.message}`);
    }
  };

  const handleFetchReport = async () => {
    try {
      const res = await fetch(`${API_BASE}/report`);
      if (res.ok) {
        const text = await res.text();
        setReportMarkdown(text);
      }
    } catch (err) {
      console.error(err);
    }
  };

  const metrics = summaryData?.metrics || {};

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 overflow-hidden font-sans">
      {/* Top Header */}
      <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800 bg-slate-900/80 backdrop-blur">
        <div className="flex items-center space-x-3">
          <div className="p-2 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-400">
            <Gauge className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
              Security Intelligence Performance & Resource Governance
              <span className="text-xs px-2 py-0.5 rounded-full font-mono bg-emerald-950/80 border border-emerald-700/50 text-emerald-300">
                Phase 286 · HZN-286-SAFE
              </span>
            </h1>
            <p className="text-xs text-slate-400">
              Deterministic Benchmarks, Bounded Budgets, Adaptive Concurrency & Verified Semantic Equivalence
            </p>
          </div>
        </div>

        <div className="flex items-center space-x-3">
          {actionMessage && (
            <span className="text-xs px-3 py-1 bg-slate-800 rounded-md border border-slate-700 text-emerald-400 animate-pulse">
              {actionMessage}
            </span>
          )}
          <button
            onClick={fetchData}
            disabled={loading}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-md bg-slate-800 hover:bg-slate-700 text-xs font-medium border border-slate-700 transition"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin text-emerald-400' : ''}`} />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex border-b border-slate-800 bg-slate-900/40 px-6 space-x-2 overflow-x-auto">
        {[
          { id: 'overview', label: 'Overview & Telemetry', icon: Activity },
          { id: 'budgets', label: 'Resource Budgets', icon: Sliders },
          { id: 'benchmarks', label: 'Synthetic Benchmarks', icon: Play },
          { id: 'history', label: 'Benchmark History', icon: Clock },
          { id: 'regressions', label: 'Regressions & Drift', icon: TrendingDown },
          { id: 'cache', label: 'Scoped Caches', icon: Layers },
          { id: 'recommendations', label: 'Optimizations', icon: Zap },
          { id: 'report_lab', label: 'Audit & Lab', icon: FileText },
        ].map(tab => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => {
                setActiveTab(tab.id);
                if (tab.id === 'report_lab' && !reportMarkdown) handleFetchReport();
              }}
              className={`flex items-center space-x-2 py-3 px-3 text-xs font-medium border-b-2 transition whitespace-nowrap ${
                isActive
                  ? 'border-emerald-500 text-emerald-400 bg-emerald-500/5'
                  : 'border-transparent text-slate-400 hover:text-slate-200 hover:border-slate-700'
              }`}
            >
              <Icon className="w-4 h-4" />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* Main Workspace Area */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        {activeTab === 'overview' && (
          <div className="space-y-6">
            {/* Top Metric Cards */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-4">
                <div className="text-xs font-medium text-slate-400">Total Benchmarks Run</div>
                <div className="text-2xl font-bold text-white mt-1">{metrics.total_benchmarks_run || 0}</div>
                <div className="text-xs text-slate-500 mt-1">Deterministic local runs</div>
              </div>
              <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-4">
                <div className="text-xs font-medium text-slate-400">Active Resource Budgets</div>
                <div className="text-2xl font-bold text-emerald-400 mt-1">{metrics.active_budgets_enforced || 12}</div>
                <div className="text-xs text-slate-500 mt-1">Enforced at boundary</div>
              </div>
              <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-4">
                <div className="text-xs font-medium text-slate-400">Active Concurrency</div>
                <div className="text-2xl font-bold text-cyan-400 mt-1">
                  {metrics.active_concurrency || 0} <span className="text-sm font-normal text-slate-500">/ {summaryData?.active_concurrency_ceiling || 4}</span>
                </div>
                <div className="text-xs text-slate-500 mt-1">Queue Depth: {metrics.queue_depth || 0}</div>
              </div>
              <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-4">
                <div className="text-xs font-medium text-slate-400">Cache Hit Ratio</div>
                <div className="text-2xl font-bold text-purple-400 mt-1">
                  {((metrics.cache_hit_ratio_avg || 0) * 100).toFixed(1)}%
                </div>
                <div className="text-xs text-slate-500 mt-1">Version-scoped memoization</div>
              </div>
            </div>

            {/* Invariant & Governance Panel */}
            <div className="bg-slate-900/40 border border-slate-800 rounded-lg p-5">
              <h3 className="text-sm font-semibold text-white mb-2 flex items-center gap-2">
                <ShieldCheck className="w-4 h-4 text-emerald-400" />
                HZN-286-SAFE Operating Invariants
              </h3>
              <p className="text-xs text-slate-300 leading-relaxed">
                Performance optimizations strictly adhere to zero scope expansion, zero authorization caching,
                monotonic elapsed timing, bounded ring-buffer memory, and cryptographic output semantic equivalence.
                No checks or evidence records are bypassed for latency gains.
              </p>
            </div>
          </div>
        )}

        {activeTab === 'budgets' && (
          <div className="space-y-4">
            <h3 className="text-sm font-semibold text-white">Governed Resource Budget Dimensions</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {budgets.map((b, idx) => (
                <div key={idx} className="bg-slate-900/60 border border-slate-800 rounded-lg p-4 space-y-2">
                  <div className="flex justify-between items-center">
                    <span className="text-xs font-mono font-medium text-cyan-300">{b.limit_type}</span>
                    <span className={`text-xs px-2 py-0.5 rounded font-mono ${b.is_exhausted ? 'bg-red-500/20 text-red-400 border border-red-500/40' : 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40'}`}>
                      {b.is_exhausted ? 'EXHAUSTED' : 'NORMAL'}
                    </span>
                  </div>
                  <div className="flex justify-between text-xs text-slate-400">
                    <span>Usage: {b.current_value.toFixed(1)}</span>
                    <span>Ceiling: {b.max_value.toFixed(1)}</span>
                  </div>
                  <div className="w-full bg-slate-800 rounded-full h-2 overflow-hidden">
                    <div
                      className={`h-2 rounded-full ${b.percent_used > 80 ? 'bg-red-500' : (b.percent_used > 50 ? 'bg-yellow-500' : 'bg-emerald-500')}`}
                      style={{ width: `${Math.min(100, b.percent_used)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === 'benchmarks' && (
          <div className="space-y-4">
            <h3 className="text-sm font-semibold text-white">Available Synthetic Benchmarks</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {workloads.map((w, idx) => (
                <div key={idx} className="bg-slate-900/60 border border-slate-800 rounded-lg p-4 space-y-3">
                  <div className="flex justify-between items-start">
                    <div>
                      <h4 className="text-xs font-bold text-white">{w.name}</h4>
                      <p className="text-xs text-slate-400 mt-0.5">{w.description}</p>
                    </div>
                    <span className="text-xs font-mono text-slate-500">v{w.version}</span>
                  </div>
                  <div className="flex items-center justify-between pt-2 border-t border-slate-800">
                    <span className="text-xs text-slate-500">Repetitions: {w.repetition_count} (warmup {w.warmup_count})</span>
                    <button
                      onClick={() => handleRunBenchmark(w.workload_id)}
                      disabled={runningBenchmark !== null}
                      className="px-3 py-1 bg-emerald-600 hover:bg-emerald-500 text-white rounded text-xs font-medium transition disabled:opacity-50"
                    >
                      {runningBenchmark === w.workload_id ? 'Running...' : 'Run Benchmark'}
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === 'history' && (
          <div className="space-y-4">
            <h3 className="text-sm font-semibold text-white">Historical Benchmark Execution Runs</h3>
            <div className="border border-slate-800 rounded-lg overflow-hidden">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-900 border-b border-slate-800 text-slate-400">
                  <tr>
                    <th className="p-3">Workload</th>
                    <th className="p-3">Median (ms)</th>
                    <th className="p-3">p90 (ms)</th>
                    <th className="p-3">Throughput (ops/s)</th>
                    <th className="p-3">Peak Memory</th>
                    <th className="p-3">Correctness Hash</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {historyRuns.map((r, idx) => (
                    <tr key={idx} className="hover:bg-slate-900/40">
                      <td className="p-3 font-mono text-cyan-300">{r.workload_id}</td>
                      <td className="p-3 font-mono">{r.median_latency_ms.toFixed(2)}</td>
                      <td className="p-3 font-mono">{r.p90_latency_ms.toFixed(2)}</td>
                      <td className="p-3 font-mono text-emerald-400">{r.throughput_ops_sec.toFixed(1)}</td>
                      <td className="p-3 font-mono">{r.memory_peak_mb.toFixed(2)} MB</td>
                      <td className="p-3 font-mono text-slate-400">{r.correctness_hash}</td>
                    </tr>
                  ))}
                  {historyRuns.length === 0 && (
                    <tr>
                      <td colSpan="6" className="p-4 text-center text-slate-500">No benchmark runs recorded yet.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {activeTab === 'regressions' && (
          <div className="space-y-4">
            <h3 className="text-sm font-semibold text-white">Performance Regression Analyses</h3>
            <div className="space-y-3">
              {regressions.map((r, idx) => (
                <div key={idx} className="bg-slate-900/60 border border-slate-800 rounded-lg p-4 space-y-2">
                  <div className="flex justify-between items-center">
                    <span className="text-xs font-mono font-bold text-white">{r.workload_id}</span>
                    <span className={`text-xs px-2 py-0.5 rounded font-mono ${r.severity === 'NONE' || r.severity === 'NEGLIGIBLE' ? 'bg-emerald-500/20 text-emerald-400' : 'bg-red-500/20 text-red-400'}`}>
                      {r.severity}
                    </span>
                  </div>
                  <div className="text-xs text-slate-400 flex gap-4">
                    <span>Latency Delta: <b className={r.latency_delta_pct > 0 ? 'text-red-400' : 'text-emerald-400'}>{r.latency_delta_pct > 0 ? '+' : ''}{r.latency_delta_pct.toFixed(1)}%</b></span>
                    <span>Throughput Delta: <b className="text-cyan-400">{r.throughput_delta_pct.toFixed(1)}%</b></span>
                    <span>Correctness Preserved: <b>{r.correctness_preserved ? 'YES' : 'NO'}</b></span>
                  </div>
                </div>
              ))}
              {regressions.length === 0 && (
                <p className="text-xs text-slate-500">No comparative regressions flagged.</p>
              )}
            </div>
          </div>
        )}

        {activeTab === 'cache' && (
          <div className="space-y-4">
            <h3 className="text-sm font-semibold text-white">Scoped Performance Caches</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {cacheStats.map((c, idx) => (
                <div key={idx} className="bg-slate-900/60 border border-slate-800 rounded-lg p-4 space-y-2">
                  <div className="flex justify-between items-center">
                    <span className="text-xs font-bold text-cyan-300">{c.cache_name}</span>
                    <span className="text-xs font-mono text-emerald-400 font-bold">{(c.hit_ratio * 100).toFixed(1)}% Hit Ratio</span>
                  </div>
                  <div className="grid grid-cols-3 gap-2 text-xs text-slate-400 pt-2 border-t border-slate-800">
                    <div>Hits: <b className="text-white">{c.hits}</b></div>
                    <div>Misses: <b className="text-white">{c.misses}</b></div>
                    <div>Evictions: <b className="text-white">{c.evictions}</b></div>
                  </div>
                  <div className="text-xs text-slate-500">Size: {c.current_size} / {c.max_size} | Invalidations: {c.invalidations_count}</div>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === 'recommendations' && (
          <div className="space-y-4">
            <h3 className="text-sm font-semibold text-white">Verified Optimization Recommendations</h3>
            <div className="space-y-3">
              {recommendations.map((rec, idx) => (
                <div key={idx} className="bg-slate-900/60 border border-slate-800 rounded-lg p-4 space-y-2">
                  <div className="flex justify-between items-start">
                    <div>
                      <h4 className="text-xs font-bold text-white">{rec.component}: {rec.proposed_action}</h4>
                      <p className="text-xs text-slate-400 mt-1">Bottleneck: {rec.observed_bottleneck}</p>
                    </div>
                    <span className="text-xs px-2 py-0.5 rounded bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 font-mono">
                      +{rec.estimated_gain_pct}% Gain
                    </span>
                  </div>
                  <p className="text-xs text-slate-500 italic">Safety: {rec.safety_validation}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === 'report_lab' && (
          <div className="space-y-6">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-white">16-Section Sealed Audit Report & Lab Scenarios</h3>
              <div className="flex gap-2">
                <button
                  onClick={() => handleRunLab()}
                  className="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-500 text-white rounded text-xs font-medium transition"
                >
                  Run 10 Lab Scenarios
                </button>
              </div>
            </div>

            {labResults && (
              <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-4">
                <h4 className="text-xs font-bold text-white mb-3">Synthetic Verification Lab Results</h4>
                <div className="grid grid-cols-2 md:grid-cols-5 gap-2">
                  {labResults.map((s, idx) => (
                    <div key={idx} className="p-2 rounded bg-slate-850 border border-slate-800 text-center">
                      <div className="text-xs font-mono text-slate-400">Scenario {s.scenario}</div>
                      <div className={`text-xs font-bold mt-1 ${s.passed ? 'text-emerald-400' : 'text-red-400'}`}>
                        {s.passed ? 'PASS' : 'FAIL'}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 font-mono text-xs text-slate-300 max-h-96 overflow-y-auto whitespace-pre-wrap">
              {reportMarkdown || 'Loading report...'}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
