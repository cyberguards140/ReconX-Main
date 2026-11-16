import React, { useState, useEffect } from 'react';
import {
  RotateCcw,
  Shield,
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  FileText,
  Search,
  Filter,
  CheckCircle,
  XCircle,
  Play,
  Download,
  Activity,
  RefreshCw,
  Layers,
  ArrowRight,
  GitCommit,
  GitPullRequest,
  Check,
  Zap,
  Code
} from 'lucide-react';

const STAGES = [
  'REMEDIATION_PROPOSED',
  'OPERATOR_REPORTED_FIX',
  'SOURCE_CHANGE_OBSERVED',
  'CONTROL_REEVALUATED',
  'GENERIC_TEST_PASSED',
  'VULNERABILITY_VALIDATION_CLEAN',
  'INDEPENDENT_EVIDENCE_CONFIRMED',
  'CONTINUOUS_EFFECTIVENESS_VERIFIED'
];

export default function SecurityRegressionCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview');
  const [metrics, setMetrics] = useState(null);
  const [snapshots, setSnapshots] = useState([]);
  const [regressions, setRegressions] = useState([]);
  const [remediations, setRemediations] = useState([]);
  const [reportMarkdown, setReportMarkdown] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [labResults, setLabResults] = useState(null);
  const [runningLab, setRunningLab] = useState(false);

  // Revalidation probe state
  const [verifyTarget, setVerifyTarget] = useState('https://example.com/api/v1/search');
  const [verifyFp, setVerifyFp] = useState('fngfp:a1b2c3d4e5f67890');
  const [verifyCat, setVerifyCat] = useState('SQL_INJECTION');
  const [verifyParam, setVerifyParam] = useState('q');
  const [verifyResult, setVerifyResult] = useState(null);
  const [verifying, setVerifying] = useState(false);

  // Filters
  const [categoryFilter, setCategoryFilter] = useState('');
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    fetchInitialData();
  }, [activeProject]);

  const fetchInitialData = async () => {
    setLoading(true);
    setError(null);
    try {
      // 1. Metrics
      const metricsRes = await fetch('/api/v1/security-regression/metrics');
      if (metricsRes.ok) {
        const m = await metricsRes.json();
        setMetrics(m);
      }

      // 2. Snapshots
      const snapRes = await fetch('/api/v1/security-regression/snapshots');
      if (snapRes.ok) {
        const snaps = await snapRes.json();
        setSnapshots(snaps);
      }

      // 3. Regressions
      const regRes = await fetch('/api/v1/security-regression/regressions');
      if (regRes.ok) {
        const regs = await regRes.json();
        setRegressions(regs);
      }
    } catch (err) {
      console.error('Failed to load security regression data:', err);
      setError(err.message || 'Error loading regression data');
    } finally {
      setLoading(false);
    }
  };

  const runLabScenarios = async () => {
    setRunningLab(true);
    try {
      const res = await fetch('/api/v1/security-regression/lab/run', { method: 'POST' });
      if (res.ok) {
        const data = await res.json();
        setLabResults(data);
        fetchInitialData();
      }
    } catch (err) {
      setError('Failed to run regression lab');
    } finally {
      setRunningLab(false);
    }
  };

  const handleRunVerifyProbe = async (e) => {
    e.preventDefault();
    setVerifying(true);
    setVerifyResult(null);
    try {
      const res = await fetch('/api/v1/security-regression/revalidation/verify', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          target_url: verifyTarget,
          finding_fingerprint: verifyFp,
          category: verifyCat,
          parameter: verifyParam,
          test_payload: 'hzn_regression_probe_78'
        })
      });
      if (res.ok) {
        const data = await res.json();
        setVerifyResult(data);
        fetchInitialData();
      } else {
        const errData = await res.json();
        setVerifyResult({ status: 'ERROR', reason: errData.detail || 'Request failed' });
      }
    } catch (err) {
      setVerifyResult({ status: 'ERROR', reason: err.message });
    } finally {
      setVerifying(false);
    }
  };

  const fetchReport = async () => {
    try {
      const res = await fetch('/api/v1/security-regression/report/latest');
      if (res.ok) {
        const text = await res.text();
        setReportMarkdown(text);
      }
    } catch (err) {
      console.error(err);
    }
  };

  const filteredRegressions = regressions.filter((r) => {
    const matchesCat = categoryFilter ? r.category === categoryFilter : true;
    const matchesSearch = searchQuery
      ? (r.affected_target && r.affected_target.toLowerCase().includes(searchQuery.toLowerCase())) ||
        (r.finding_fingerprint && r.finding_fingerprint.toLowerCase().includes(searchQuery.toLowerCase())) ||
        (r.category && r.category.toLowerCase().includes(searchQuery.toLowerCase()))
      : true;
    return matchesCat && matchesSearch;
  });

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 overflow-y-auto">
      {/* Header */}
      <header className="border-b border-slate-800 bg-slate-900/60 backdrop-blur px-6 py-4 flex items-center justify-between">
        <div className="flex items-center space-x-3">
          <div className="p-2 bg-rose-500/10 border border-rose-500/20 rounded-lg text-rose-400">
            <RotateCcw className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-xl font-bold flex items-center gap-2">
              Security Regression Intelligence
              <span className="text-xs px-2 py-0.5 rounded bg-rose-500/20 text-rose-300 font-mono">
                Phase 278
              </span>
            </h1>
            <p className="text-xs text-slate-400">
              Differential Verification, Vulnerability Reintroduction & 8-Stage Remediation Continuity
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={runLabScenarios}
            disabled={runningLab}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-medium bg-rose-600 hover:bg-rose-500 text-white transition disabled:opacity-50"
          >
            <Play className={`w-3.5 h-3.5 ${runningLab ? 'animate-spin' : ''}`} />
            {runningLab ? 'Running Lab...' : 'Run Regression Lab (10/10)'}
          </button>
          <button
            onClick={fetchInitialData}
            disabled={loading}
            className="p-2 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 transition"
            title="Refresh Data"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </header>

      {/* Navigation Tabs */}
      <nav className="flex border-b border-slate-800 bg-slate-900/40 px-6 gap-2 text-xs font-medium">
        {[
          { id: 'overview', label: 'Overview & KPIs', icon: Activity },
          { id: 'snapshots', label: 'Snapshots & Continuity', icon: Layers },
          { id: 'regressions', label: 'Regressions & Risk', icon: ShieldAlert },
          { id: 'lifecycle', label: '8-Stage Remediation', icon: GitPullRequest },
          { id: 'lab', label: 'Synthetic Lab (10/10)', icon: Play },
          { id: 'report', label: '17-Section Audit Report', icon: FileText }
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => {
                setActiveTab(tab.id);
                if (tab.id === 'report') fetchReport();
              }}
              className={`flex items-center gap-2 py-3 px-3 border-b-2 font-medium transition ${
                isActive
                  ? 'border-rose-500 text-rose-400 bg-rose-500/5'
                  : 'border-transparent text-slate-400 hover:text-slate-200'
              }`}
            >
              <Icon className="w-4 h-4" />
              {tab.label}
            </button>
          );
        })}
      </nav>

      {/* Main View Body */}
      <main className="p-6 flex-1 space-y-6">
        {error && (
          <div className="p-3 bg-red-950/50 border border-red-800 text-red-200 rounded text-xs flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 flex-shrink-0 text-red-400" />
            <span>{error}</span>
          </div>
        )}

        {/* Tab 1: Overview */}
        {activeTab === 'overview' && (
          <div className="space-y-6">
            <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-4">
              <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-4">
                <div className="text-slate-400 text-xs font-medium">Historical Snapshots</div>
                <div className="text-2xl font-bold mt-1 text-slate-100 font-mono">
                  {metrics?.total_snapshots || snapshots.length || 0}
                </div>
              </div>
              <div className="bg-slate-900/80 border border-rose-900/40 rounded-lg p-4">
                <div className="text-rose-400 text-xs font-medium">Vulnerabilities Reintroduced</div>
                <div className="text-2xl font-bold mt-1 text-rose-300 font-mono">
                  {metrics?.vulnerabilities_reintroduced || 0}
                </div>
              </div>
              <div className="bg-slate-900/80 border border-amber-900/40 rounded-lg p-4">
                <div className="text-amber-400 text-xs font-medium">Control Regressions</div>
                <div className="text-2xl font-bold mt-1 text-amber-300 font-mono">
                  {metrics?.control_regressions || 0}
                </div>
              </div>
              <div className="bg-slate-900/80 border border-purple-900/40 rounded-lg p-4">
                <div className="text-purple-400 text-xs font-medium">Dependency Regressions</div>
                <div className="text-2xl font-bold mt-1 text-purple-300 font-mono">
                  {metrics?.dependency_regressions || 0}
                </div>
              </div>
              <div className="bg-slate-900/80 border border-red-900/40 rounded-lg p-4">
                <div className="text-red-400 text-xs font-medium">Secret Resurfacings</div>
                <div className="text-2xl font-bold mt-1 text-red-300 font-mono">
                  {metrics?.secret_regressions || 0}
                </div>
              </div>
              <div className="bg-slate-900/80 border border-emerald-900/40 rounded-lg p-4">
                <div className="text-emerald-400 text-xs font-medium">Verified Clean Remediations</div>
                <div className="text-2xl font-bold mt-1 text-emerald-300 font-mono">
                  {metrics?.verified_remediations_intact || 0}
                </div>
              </div>
            </div>

            {/* Quick Summary Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-5 space-y-4">
                <h3 className="text-sm font-semibold flex items-center gap-2 text-rose-400">
                  <ShieldAlert className="w-4 h-4" />
                  Posture Change & Reintroduction Risk
                </h3>
                <p className="text-xs text-slate-300 leading-relaxed">
                  Phase 278 protects against false resolution and silent regression by comparing
                  point-in-time assessment snapshots using line-number-independent fingerprints
                  (<code className="text-rose-300">fngfp:&lt;hash&gt;</code>) and testing with
                  controlled, non-destructive differential probes.
                </p>
                <div className="flex gap-2">
                  <button
                    onClick={() => setActiveTab('regressions')}
                    className="px-3 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-xs font-medium text-slate-200 transition"
                  >
                    View All Regressions ({regressions.length})
                  </button>
                  <button
                    onClick={() => setActiveTab('lifecycle')}
                    className="px-3 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-xs font-medium text-slate-200 transition"
                  >
                    Manage 8-Stage Remediations
                  </button>
                </div>
              </div>

              <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-5 space-y-4">
                <h3 className="text-sm font-semibold flex items-center gap-2 text-emerald-400">
                  <CheckCircle className="w-4 h-4" />
                  HZN-278-SAFE Operational Integrity
                </h3>
                <ul className="text-xs text-slate-300 space-y-1.5">
                  <li className="flex items-center gap-1.5">
                    <Check className="w-3.5 h-3.5 text-emerald-400" />
                    <span>Never marks issues FIXED without verified multi-stage evidence.</span>
                  </li>
                  <li className="flex items-center gap-1.5">
                    <Check className="w-3.5 h-3.5 text-emerald-400" />
                    <span>Prevents SSRF and scope escapes using central ValidationScopeGuard.</span>
                  </li>
                  <li className="flex items-center gap-1.5">
                    <Check className="w-3.5 h-3.5 text-emerald-400" />
                    <span>Zero raw secret disclosure: HMAC token fingerprints (<code className="text-emerald-300">secfp:...</code>).</span>
                  </li>
                </ul>
              </div>
            </div>
          </div>
        )}

        {/* Tab 2: Snapshots */}
        {activeTab === 'snapshots' && (
          <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-5 space-y-4">
            <h3 className="text-sm font-semibold flex items-center gap-2">
              <Layers className="w-4 h-4 text-rose-400" />
              Historical Assessment Snapshots ({snapshots.length})
            </h3>
            {snapshots.length === 0 ? (
              <div className="text-xs text-slate-400 py-8 text-center">
                No snapshots stored yet. Click "Run Regression Lab" above to generate synthetic snapshots.
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs border-collapse">
                  <thead>
                    <tr className="border-b border-slate-800 text-slate-400 font-mono">
                      <th className="py-2.5 px-3">Snapshot ID</th>
                      <th className="py-2.5 px-3">Target Scope</th>
                      <th className="py-2.5 px-3">Revision</th>
                      <th className="py-2.5 px-3">Findings</th>
                      <th className="py-2.5 px-3">Controls Monitored</th>
                      <th className="py-2.5 px-3">Endpoints Covered</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60 font-mono">
                    {snapshots.map((s) => (
                      <tr key={s.snapshot_id} className="hover:bg-slate-800/30">
                        <td className="py-2.5 px-3 text-rose-400 font-bold">{s.snapshot_id}</td>
                        <td className="py-2.5 px-3 text-slate-200">{s.target_scope || 'Global'}</td>
                        <td className="py-2.5 px-3 text-emerald-400">{s.source_revision}</td>
                        <td className="py-2.5 px-3 text-yellow-300">{s.findings?.length || 0}</td>
                        <td className="py-2.5 px-3 text-purple-300">{Object.keys(s.security_controls_state || {}).length}</td>
                        <td className="py-2.5 px-3 text-slate-400">{s.endpoints_covered?.length || 0}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {/* Tab 3: Regressions */}
        {activeTab === 'regressions' && (
          <div className="space-y-4">
            <div className="flex gap-3 items-center">
              <div className="relative flex-1">
                <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-500" />
                <input
                  type="text"
                  placeholder="Search regressions by target, category, fingerprint..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-800 rounded px-9 py-2 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-rose-500"
                />
              </div>
            </div>

            <div className="space-y-3">
              {filteredRegressions.length === 0 ? (
                <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-8 text-center text-xs text-slate-400">
                  No security regressions matched filter criteria.
                </div>
              ) : (
                filteredRegressions.map((r) => (
                  <div
                    key={r.regression_id}
                    className="bg-slate-900/80 border border-slate-800 hover:border-slate-700 rounded-lg p-4 space-y-2 transition"
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-xs px-2 py-0.5 rounded bg-rose-500/20 text-rose-300 border border-rose-500/30">
                          {r.category}
                        </span>
                        <span className="text-xs text-slate-400 font-mono">{r.finding_fingerprint}</span>
                      </div>
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-mono text-amber-400">Priority: {r.priority_score}</span>
                        <span className="text-xs px-2 py-0.5 rounded bg-slate-800 text-slate-300 font-mono">
                          {r.confidence}
                        </span>
                      </div>
                    </div>

                    <div className="text-sm font-semibold text-slate-200">{r.affected_target}</div>

                    <div className="text-xs text-slate-400 flex items-center gap-2 font-mono">
                      <span className="text-emerald-400">{r.previous_state}</span>
                      <ArrowRight className="w-3.5 h-3.5 text-slate-500" />
                      <span className="text-rose-400">{r.current_state}</span>
                    </div>

                    {r.supporting_evidence?.length > 0 && (
                      <div className="text-xs text-slate-400 space-y-1 bg-slate-950/40 p-2.5 rounded border border-slate-800/60">
                        <div className="text-slate-300 font-medium">Supporting Evidence:</div>
                        {r.supporting_evidence.map((ev, i) => (
                          <div key={i} className="text-slate-400 pl-2 border-l border-slate-700">
                            {ev}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                ))
              )}
            </div>
          </div>
        )}

        {/* Tab 4: 8-Stage Lifecycle & Probe */}
        {activeTab === 'lifecycle' && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Visual 8-Stage Tracker */}
            <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-5 space-y-4">
              <h3 className="text-sm font-semibold flex items-center gap-2 text-rose-400">
                <GitPullRequest className="w-4 h-4" />
                8-Stage Remediation Verification Lifecycle
              </h3>
              <p className="text-xs text-slate-400">
                A finding is not considered truly resolved until empirical revalidation clean evidence is captured.
              </p>
              <div className="space-y-2">
                {STAGES.map((st, idx) => (
                  <div
                    key={st}
                    className="flex items-center gap-3 p-2.5 rounded bg-slate-950/60 border border-slate-800/80 text-xs"
                  >
                    <span className="font-mono text-slate-500 w-5 text-right">{idx + 1}.</span>
                    <span className="font-mono font-medium text-slate-200 flex-1">{st}</span>
                    <span className="text-[10px] px-2 py-0.5 rounded bg-slate-800 text-slate-400">
                      {idx >= 5 ? 'Clean Verification' : 'In-Progress'}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            {/* Differential Revalidation Probe Tester */}
            <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-5 space-y-4">
              <h3 className="text-sm font-semibold flex items-center gap-2 text-emerald-400">
                <Zap className="w-4 h-4" />
                Differential Revalidation Probe
              </h3>
              <form onSubmit={handleRunVerifyProbe} className="space-y-3 text-xs">
                <div>
                  <label className="text-slate-400 block mb-1">Target Endpoint URL</label>
                  <input
                    type="text"
                    value={verifyTarget}
                    onChange={(e) => setVerifyTarget(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 rounded px-3 py-1.5 font-mono text-slate-200"
                  />
                </div>
                <div>
                  <label className="text-slate-400 block mb-1">Finding Fingerprint</label>
                  <input
                    type="text"
                    value={verifyFp}
                    onChange={(e) => setVerifyFp(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 rounded px-3 py-1.5 font-mono text-slate-200"
                  />
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="text-slate-400 block mb-1">Category</label>
                    <input
                      type="text"
                      value={verifyCat}
                      onChange={(e) => setVerifyCat(e.target.value)}
                      className="w-full bg-slate-950 border border-slate-800 rounded px-3 py-1.5 font-mono text-slate-200"
                    />
                  </div>
                  <div>
                    <label className="text-slate-400 block mb-1">Parameter</label>
                    <input
                      type="text"
                      value={verifyParam}
                      onChange={(e) => setVerifyParam(e.target.value)}
                      className="w-full bg-slate-950 border border-slate-800 rounded px-3 py-1.5 font-mono text-slate-200"
                    />
                  </div>
                </div>

                <button
                  type="submit"
                  disabled={verifying}
                  className="w-full py-2 bg-emerald-600 hover:bg-emerald-500 text-white font-medium rounded transition disabled:opacity-50"
                >
                  {verifying ? 'Executing Probe...' : 'Execute Controlled Revalidation Probe'}
                </button>
              </form>

              {verifyResult && (
                <div
                  className={`p-3 rounded border text-xs space-y-1 font-mono ${
                    verifyResult.is_clean
                      ? 'bg-emerald-950/40 border-emerald-800 text-emerald-200'
                      : 'bg-rose-950/40 border-rose-800 text-rose-200'
                  }`}
                >
                  <div className="font-bold flex items-center justify-between">
                    <span>Status: {verifyResult.status}</span>
                    <span>HTTP {verifyResult.http_status || 0}</span>
                  </div>
                  <div>Is Clean: {String(verifyResult.is_clean)}</div>
                  <div>Is Regression: {String(verifyResult.is_regression)}</div>
                  {verifyResult.reason && <div>Reason: {verifyResult.reason}</div>}
                </div>
              )}
            </div>
          </div>
        )}

        {/* Tab 5: Synthetic Lab */}
        {activeTab === 'lab' && (
          <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-5 space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-sm font-semibold flex items-center gap-2">
                  <Play className="w-4 h-4 text-rose-400" />
                  Deterministic Synthetic Regression Lab (10 Scenarios)
                </h3>
                <p className="text-xs text-slate-400 mt-0.5">
                  Offline reproducible validation suite for reintroductions, control failures, dependency downgrades, and secret leaks.
                </p>
              </div>
              <button
                onClick={runLabScenarios}
                disabled={runningLab}
                className="px-3 py-1.5 rounded text-xs font-medium bg-rose-600 hover:bg-rose-500 text-white transition disabled:opacity-50"
              >
                {runningLab ? 'Running...' : 'Run All 10 Scenarios'}
              </button>
            </div>

            {labResults && (
              <div className="space-y-3">
                <div className="p-3 bg-slate-950 rounded border border-slate-800 text-xs flex justify-between items-center font-mono">
                  <span>Total Scenarios: {labResults.total_scenarios}</span>
                  <span className="text-emerald-400 font-bold">Passed: {labResults.passed_count}</span>
                  <span className={labResults.failed_count > 0 ? 'text-rose-400 font-bold' : 'text-slate-400'}>
                    Failed: {labResults.failed_count}
                  </span>
                </div>

                <div className="space-y-2">
                  {labResults.results.map((r, i) => (
                    <div
                      key={i}
                      className="p-3 bg-slate-950/60 rounded border border-slate-800/80 flex items-center justify-between text-xs"
                    >
                      <div className="space-y-1">
                        <div className="font-semibold text-slate-200">{r.name}</div>
                        <div className="text-slate-400 font-mono text-[11px]">{r.details}</div>
                      </div>
                      <span
                        className={`px-2 py-0.5 rounded font-mono text-[11px] ${
                          r.passed
                            ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30'
                            : 'bg-rose-500/20 text-rose-300 border border-rose-500/30'
                        }`}
                      >
                        {r.passed ? 'PASSED' : 'FAILED'}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Tab 6: 17-Section Audit Report */}
        {activeTab === 'report' && (
          <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold flex items-center gap-2">
                <FileText className="w-4 h-4 text-rose-400" />
                17-Section Security Regression Audit Report
              </h3>
              <button
                onClick={fetchReport}
                className="px-3 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-xs font-medium text-slate-200 transition"
              >
                Reload Report
              </button>
            </div>
            <pre className="p-4 bg-slate-950 text-slate-300 rounded border border-slate-800 text-xs font-mono overflow-x-auto whitespace-pre-wrap max-h-[600px] leading-relaxed">
              {reportMarkdown || 'Loading report...'}
            </pre>
          </div>
        )}
      </main>
    </div>
  );
}
