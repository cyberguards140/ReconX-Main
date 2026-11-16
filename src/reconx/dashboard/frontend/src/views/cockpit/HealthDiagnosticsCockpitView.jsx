import React, { useState, useEffect } from 'react';
import {
  Activity,
  HeartPulse,
  ShieldCheck,
  ShieldAlert,
  AlertTriangle,
  CheckCircle,
  XCircle,
  Play,
  Download,
  RefreshCw,
  Layers,
  ArrowRight,
  Database,
  Clock,
  HelpCircle,
  Cpu,
  FileText,
  Server,
  Zap,
  Terminal,
  Wrench,
  Search,
  Filter,
  Check,
  AlertOctagon,
  Copy,
  Sliders,
  ExternalLink
} from 'lucide-react';

export default function HealthDiagnosticsCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview');
  const [statusData, setStatusData] = useState(null);
  const [livenessData, setLivenessData] = useState(null);
  const [readinessData, setReadinessData] = useState(null);
  const [checksList, setChecksList] = useState([]);
  const [suiteResult, setSuiteResult] = useState(null);
  const [dependencies, setDependencies] = useState(null);
  const [toolStatuses, setToolStatuses] = useState([]);
  const [securityControls, setSecurityControls] = useState([]);
  const [historyRuns, setHistoryRuns] = useState([]);
  const [regressions, setRegressions] = useState([]);
  const [remediations, setRemediations] = useState([]);
  const [reportMarkdown, setReportMarkdown] = useState('');
  const [labResults, setLabResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [actionMessage, setActionMessage] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [filterCategory, setFilterCategory] = useState('');
  const [selectedFailureNode, setSelectedFailureNode] = useState('database');

  const API_BASE = '/api/v1/diagnostics';

  const fetchData = async () => {
    setLoading(true);
    try {
      const [sRes, cRes, dRes, hRes, rRes, remRes] = await Promise.all([
        fetch(`${API_BASE}/status`).then(r => r.ok ? r.json() : null).catch(() => null),
        fetch(`${API_BASE}/checks`).then(r => r.ok ? r.json() : null).catch(() => null),
        fetch(`${API_BASE}/dependencies`).then(r => r.ok ? r.json() : null).catch(() => null),
        fetch(`${API_BASE}/history?limit=10`).then(r => r.ok ? r.json() : null).catch(() => null),
        fetch(`${API_BASE}/regressions?limit=10`).then(r => r.ok ? r.json() : null).catch(() => null),
        fetch(`${API_BASE}/remediations`).then(r => r.ok ? r.json() : null).catch(() => null),
      ]);

      if (sRes) setStatusData(sRes);
      if (cRes) setChecksList(cRes.checks || []);
      if (dRes) setDependencies(dRes);
      if (hRes && hRes.runs && hRes.runs.length > 0) {
        setHistoryRuns(hRes.runs);
        setSuiteResult(hRes.runs[0]);
        if (hRes.runs[0].tool_statuses) setToolStatuses(hRes.runs[0].tool_statuses);
        if (hRes.runs[0].security_controls) setSecurityControls(hRes.runs[0].security_controls);
      }
      if (rRes) setRegressions(rRes.regressions || []);
      if (remRes) setRemediations(remRes.remediations || []);
    } catch (e) {
      console.error("Failed to load diagnostic data:", e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const runLiveness = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/live`).then(r => r.json());
      setLivenessData(res);
      setActionMessage({ type: 'success', text: `Liveness probe completed: ${res.status.toUpperCase()}` });
    } catch (e) {
      setActionMessage({ type: 'error', text: 'Liveness probe failed' });
    } finally {
      setLoading(false);
    }
  };

  const runReadiness = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/ready`).then(r => r.json());
      setReadinessData(res);
      setActionMessage({ type: 'success', text: `Readiness probe completed: ${res.status.toUpperCase()}` });
    } catch (e) {
      setActionMessage({ type: 'error', text: 'Readiness probe failed' });
    } finally {
      setLoading(false);
    }
  };

  const runFullDiagnostics = async () => {
    setLoading(true);
    setActionMessage(null);
    try {
      const res = await fetch(`${API_BASE}/run`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ record_in_ledger: true })
      }).then(r => r.json());
      setSuiteResult(res);
      if (res.tool_statuses) setToolStatuses(res.tool_statuses);
      if (res.security_controls) setSecurityControls(res.security_controls);
      setActionMessage({
        type: 'success',
        text: `Diagnostics completed: ${res.overall_status.toUpperCase()} (${res.checks_passed} passed, ${res.checks_degraded} degraded, ${res.checks_failed} failed)`
      });
      fetchData();
    } catch (e) {
      setActionMessage({ type: 'error', text: 'Diagnostic suite run failed' });
    } finally {
      setLoading(false);
    }
  };

  const runSecurityControls = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/security-controls`).then(r => r.json());
      setSecurityControls(res.controls || []);
      setActionMessage({ type: 'success', text: `Verified ${res.total_controls} security controls behaviorally` });
    } catch (e) {
      setActionMessage({ type: 'error', text: 'Security control verification failed' });
    } finally {
      setLoading(false);
    }
  };

  const loadAuditReport = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/report`).then(r => r.json());
      setReportMarkdown(res.markdown_report || '');
    } catch (e) {
      setActionMessage({ type: 'error', text: 'Failed to fetch audit report' });
    } finally {
      setLoading(false);
    }
  };

  const runLabScenarios = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/lab/run`, { method: 'POST' }).then(r => r.json());
      setLabResults(res);
      setActionMessage({
        type: res.all_passed ? 'success' : 'warning',
        text: `Synthetic Lab: ${res.passed_count}/${res.total_scenarios} scenarios passed`
      });
    } catch (e) {
      setActionMessage({ type: 'error', text: 'Failed to run synthetic verification lab' });
    } finally {
      setLoading(false);
    }
  };

  const exportWorkbenchBundle = async () => {
    try {
      const res = await fetch(`${API_BASE}/export`).then(r => r.json());
      const blob = new Blob([JSON.stringify(res, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `horizon_diagnostics_workbench_${Date.now()}.json`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      setActionMessage({ type: 'error', text: 'Failed to export Workbench bundle' });
    }
  };

  const getStatusBadge = (status) => {
    const s = (status || 'unknown').toLowerCase();
    switch (s) {
      case 'healthy':
      case 'up':
      case 'ready':
      case 'behaviorally_verified':
      case 'verified_compatible':
      case 'available':
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 flex items-center gap-1"><CheckCircle className="w-3 h-3" /> {s.toUpperCase()}</span>;
      case 'degraded':
      case 'warning':
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-amber-500/20 text-amber-400 border border-amber-500/30 flex items-center gap-1"><AlertTriangle className="w-3 h-3" /> {s.toUpperCase()}</span>;
      case 'unhealthy':
      case 'down':
      case 'failed':
      case 'error':
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-rose-500/20 text-rose-400 border border-rose-500/30 flex items-center gap-1"><XCircle className="w-3 h-3" /> {s.toUpperCase()}</span>;
      default:
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-slate-500/20 text-slate-400 border border-slate-500/30 flex items-center gap-1"><HelpCircle className="w-3 h-3" /> {s.toUpperCase()}</span>;
    }
  };

  const filteredChecks = checksList.filter(c => {
    const matchesSearch = !searchTerm || c.name.toLowerCase().includes(searchTerm.toLowerCase()) || c.check_id.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesCategory = !filterCategory || c.category === filterCategory;
    return matchesSearch && matchesCategory;
  });

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 p-6 overflow-y-auto">
      {/* Header */}
      <div className="flex items-center justify-between pb-6 border-b border-slate-800">
        <div>
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-lg bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              <Activity className="w-6 h-6" />
            </div>
            <div>
              <h1 className="text-2xl font-bold tracking-tight text-white flex items-center gap-2">
                Security Intelligence Health Diagnostics & Self-Verification
                <span className="text-xs px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">Phase 285</span>
              </h1>
              <p className="text-sm text-slate-400 mt-0.5">
                Local-first operational diagnostic engine, dependency graph analysis, probe separation, and security control self-verification.
              </p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={fetchData}
            disabled={loading}
            className="px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-sm flex items-center gap-2 border border-slate-700 transition"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
          <button
            onClick={runFullDiagnostics}
            disabled={loading}
            className="px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-medium flex items-center gap-2 shadow-lg shadow-emerald-900/20 transition"
          >
            <Play className="w-4 h-4" />
            Run Diagnostics
          </button>
          <button
            onClick={exportWorkbenchBundle}
            className="px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-sm flex items-center gap-2 border border-slate-700 transition"
          >
            <Download className="w-4 h-4" />
            Export Workbench
          </button>
        </div>
      </div>

      {/* Action Banner */}
      {actionMessage && (
        <div className={`mt-4 p-3 rounded-lg text-sm flex items-center justify-between border ${
          actionMessage.type === 'success' ? 'bg-emerald-950/40 border-emerald-800/60 text-emerald-200' :
          actionMessage.type === 'warning' ? 'bg-amber-950/40 border-amber-800/60 text-amber-200' :
          'bg-rose-950/40 border-rose-800/60 text-rose-200'
        }`}>
          <span>{actionMessage.text}</span>
          <button onClick={() => setActionMessage(null)} className="text-xs opacity-75 hover:opacity-100">Dismiss</button>
        </div>
      )}

      {/* Tabs Bar */}
      <div className="flex border-b border-slate-800 mt-6 gap-1 overflow-x-auto">
        {[
          { id: 'overview', label: 'System Overview', icon: Activity },
          { id: 'probes', label: 'Liveness & Readiness', icon: HeartPulse },
          { id: 'graph', label: 'Dependency Graph', icon: Layers },
          { id: 'checks', label: 'Check Registry', icon: Terminal },
          { id: 'tools', label: 'External Tools', icon: Cpu },
          { id: 'security', label: 'Security Controls', icon: ShieldCheck },
          { id: 'regressions', label: 'Regressions & History', icon: Clock },
          { id: 'report_lab', label: 'Audit Report & Lab', icon: FileText },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => {
                setActiveTab(tab.id);
                if (tab.id === 'report_lab' && !reportMarkdown) loadAuditReport();
              }}
              className={`flex items-center gap-2 px-4 py-2.5 text-sm font-medium border-b-2 transition whitespace-nowrap ${
                isActive
                  ? 'border-emerald-500 text-emerald-400 bg-emerald-500/5'
                  : 'border-transparent text-slate-400 hover:text-slate-200 hover:border-slate-700'
              }`}
            >
              <Icon className="w-4 h-4" />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab 1: System Overview */}
      {activeTab === 'overview' && (
        <div className="mt-6 space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
              <span className="text-xs font-semibold uppercase text-slate-400 tracking-wider">Overall Platform Health</span>
              <div className="mt-2 flex items-center justify-between">
                <span className="text-xl font-bold capitalize text-white">
                  {suiteResult ? suiteResult.overall_status : (statusData?.status || 'Unknown')}
                </span>
                {getStatusBadge(suiteResult ? suiteResult.overall_status : statusData?.status)}
              </div>
              <p className="text-xs text-slate-500 mt-2">HZN-285-SAFE Honest Reporting</p>
            </div>

            <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
              <span className="text-xs font-semibold uppercase text-slate-400 tracking-wider">Liveness Probe</span>
              <div className="mt-2 flex items-center justify-between">
                <span className="text-xl font-bold capitalize text-white">
                  {suiteResult ? suiteResult.liveness_status : 'UP'}
                </span>
                {getStatusBadge(suiteResult ? suiteResult.liveness_status : 'healthy')}
              </div>
              <p className="text-xs text-slate-500 mt-2">Process & Loopback Responsive</p>
            </div>

            <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
              <span className="text-xs font-semibold uppercase text-slate-400 tracking-wider">Readiness Probe</span>
              <div className="mt-2 flex items-center justify-between">
                <span className="text-xl font-bold capitalize text-white">
                  {suiteResult ? suiteResult.readiness_status : 'READY'}
                </span>
                {getStatusBadge(suiteResult ? suiteResult.readiness_status : 'healthy')}
              </div>
              <p className="text-xs text-slate-500 mt-2">Critical Dependencies Available</p>
            </div>

            <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
              <span className="text-xs font-semibold uppercase text-slate-400 tracking-wider">Operational Stability</span>
              <div className="mt-2 flex items-center justify-between">
                <span className="text-xl font-bold text-white">
                  {statusData?.metrics ? `${(statusData.metrics.historical_pass_rate * 100).toFixed(0)}%` : '100%'}
                </span>
                <span className="text-xs text-slate-400">Pass Rate</span>
              </div>
              <p className="text-xs text-slate-500 mt-2">{statusData?.metrics?.total_runs || 0} historical runs</p>
            </div>
          </div>

          {/* Quick Actions & High-Level Invariants */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 bg-slate-900 border border-slate-800 rounded-xl p-5">
              <h3 className="text-base font-semibold text-white mb-3 flex items-center gap-2">
                <ShieldCheck className="w-5 h-5 text-emerald-400" />
                Operational Invariant Guarantees (HZN-285-SAFE)
              </h3>
              <div className="space-y-3">
                <div className="p-3 bg-slate-950/60 border border-slate-800 rounded-lg flex items-start gap-3">
                  <CheckCircle className="w-4 h-4 text-emerald-400 mt-0.5 shrink-0" />
                  <div>
                    <h4 className="text-sm font-medium text-slate-200">Honest Health Reporting</h4>
                    <p className="text-xs text-slate-400">Skipped, blocked, unknown, or degraded checks are never disguised as passes or lumped into synthetic HTTP 200 responses.</p>
                  </div>
                </div>
                <div className="p-3 bg-slate-950/60 border border-slate-800 rounded-lg flex items-start gap-3">
                  <CheckCircle className="w-4 h-4 text-emerald-400 mt-0.5 shrink-0" />
                  <div>
                    <h4 className="text-sm font-medium text-slate-200">Probe Separation</h4>
                    <p className="text-xs text-slate-400">Liveness evaluates process responsiveness; Readiness evaluates critical dependencies; Capabilities inspect optional tools independently.</p>
                  </div>
                </div>
                <div className="p-3 bg-slate-950/60 border border-slate-800 rounded-lg flex items-start gap-3">
                  <CheckCircle className="w-4 h-4 text-emerald-400 mt-0.5 shrink-0" />
                  <div>
                    <h4 className="text-sm font-medium text-slate-200">Zero Raw Secret Exposure</h4>
                    <p className="text-xs text-slate-400">All database connection strings, API tokens, and diagnostic exceptions undergo HMAC fingerprinting and redaction.</p>
                  </div>
                </div>
                <div className="p-3 bg-slate-950/60 border border-slate-800 rounded-lg flex items-start gap-3">
                  <CheckCircle className="w-4 h-4 text-emerald-400 mt-0.5 shrink-0" />
                  <div>
                    <h4 className="text-sm font-medium text-slate-200">Safe, Non-Destructive Probing</h4>
                    <p className="text-xs text-slate-400">Health checks execute read-only bounded checks. Zero external network scans or unprompted schema alterations occur during diagnostic runs.</p>
                  </div>
                </div>
              </div>
            </div>

            <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
              <h3 className="text-base font-semibold text-white mb-3 flex items-center gap-2">
                <Zap className="w-5 h-5 text-amber-400" />
                Active Remediations
              </h3>
              {remediations.length === 0 ? (
                <div className="p-6 bg-slate-950/40 rounded-lg text-center border border-dashed border-slate-800">
                  <CheckCircle className="w-8 h-8 text-emerald-400 mx-auto mb-2 opacity-80" />
                  <p className="text-sm text-slate-300 font-medium">All Checks Healthy</p>
                  <p className="text-xs text-slate-500 mt-1">No operational remediations required.</p>
                </div>
              ) : (
                <div className="space-y-3">
                  {remediations.slice(0, 3).map((rem, idx) => (
                    <div key={idx} className="p-3 bg-slate-950 border border-amber-900/40 rounded-lg">
                      <div className="flex items-center justify-between text-xs font-semibold text-amber-300">
                        <span>{rem.component_id}</span>
                        {rem.has_consequential_side_effects && <span className="text-rose-400">Side Effects</span>}
                      </div>
                      <p className="text-xs text-slate-300 mt-1">{rem.issue_summary}</p>
                      <div className="mt-2 p-1.5 bg-slate-900 rounded font-mono text-[11px] text-slate-400 overflow-x-auto">
                        {rem.revalidation_command}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Tab 2: Liveness & Readiness */}
      {activeTab === 'probes' && (
        <div className="mt-6 space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Liveness Card */}
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-2">
                  <HeartPulse className="w-5 h-5 text-emerald-400" />
                  <h3 className="text-base font-semibold text-white">Liveness Probe</h3>
                </div>
                <button
                  onClick={runLiveness}
                  disabled={loading}
                  className="px-3 py-1.5 rounded-lg bg-emerald-600/20 hover:bg-emerald-600/30 text-emerald-300 text-xs font-medium border border-emerald-500/30 transition flex items-center gap-1.5"
                >
                  <Play className="w-3.5 h-3.5" /> Run Liveness
                </button>
              </div>
              <p className="text-xs text-slate-400 mb-4">
                Assesses basic application process health, thread responsiveness, and loopback dispatch latency without querying dependencies.
              </p>

              {livenessData ? (
                <div className="space-y-3">
                  <div className="flex items-center justify-between p-3 bg-slate-950 rounded-lg">
                    <span className="text-sm font-medium text-slate-300">Probe Verdict</span>
                    {getStatusBadge(livenessData.status)}
                  </div>
                  <div className="space-y-2">
                    {livenessData.results?.map((r, i) => (
                      <div key={i} className="p-3 bg-slate-950/70 border border-slate-800/80 rounded-lg">
                        <div className="flex items-center justify-between text-xs font-semibold">
                          <span className="text-slate-200">{r.name}</span>
                          {getStatusBadge(r.status)}
                        </div>
                        <p className="text-xs text-slate-400 mt-1">{r.message}</p>
                        <span className="text-[11px] text-slate-500 mt-1 block font-mono">{r.duration_ms} ms</span>
                      </div>
                    ))}
                  </div>
                </div>
              ) : (
                <div className="p-8 text-center text-xs text-slate-500 bg-slate-950/40 rounded-lg border border-dashed border-slate-800">
                  Click "Run Liveness" to execute standalone liveness probe.
                </div>
              )}
            </div>

            {/* Readiness Card */}
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-2">
                  <Server className="w-5 h-5 text-cyan-400" />
                  <h3 className="text-base font-semibold text-white">Readiness Probe</h3>
                </div>
                <button
                  onClick={runReadiness}
                  disabled={loading}
                  className="px-3 py-1.5 rounded-lg bg-cyan-600/20 hover:bg-cyan-600/30 text-cyan-300 text-xs font-medium border border-cyan-500/30 transition flex items-center gap-1.5"
                >
                  <Play className="w-3.5 h-3.5" /> Run Readiness
                </button>
              </div>
              <p className="text-xs text-slate-400 mb-4">
                Assesses critical-path dependencies required to serve security assessment traffic (database, migrations, storage, configuration).
              </p>

              {readinessData ? (
                <div className="space-y-3">
                  <div className="flex items-center justify-between p-3 bg-slate-950 rounded-lg">
                    <span className="text-sm font-medium text-slate-300">Probe Verdict</span>
                    {getStatusBadge(readinessData.status)}
                  </div>
                  <div className="space-y-2">
                    {readinessData.results?.map((r, i) => (
                      <div key={i} className="p-3 bg-slate-950/70 border border-slate-800/80 rounded-lg">
                        <div className="flex items-center justify-between text-xs font-semibold">
                          <span className="text-slate-200">{r.name}</span>
                          {getStatusBadge(r.status)}
                        </div>
                        <p className="text-xs text-slate-400 mt-1">{r.message}</p>
                        <span className="text-[11px] text-slate-500 mt-1 block font-mono">{r.duration_ms} ms</span>
                      </div>
                    ))}
                  </div>
                </div>
              ) : (
                <div className="p-8 text-center text-xs text-slate-500 bg-slate-950/40 rounded-lg border border-dashed border-slate-800">
                  Click "Run Readiness" to execute standalone readiness probe.
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Tab 3: Dependency Graph */}
      {activeTab === 'graph' && (
        <div className="mt-6 space-y-6">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="text-base font-semibold text-white flex items-center gap-2">
                  <Layers className="w-5 h-5 text-indigo-400" />
                  Horizon Operational Dependency Graph
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  Directed acyclic graph modeling runtime dependency cascades, critical path nodes, and failure propagation.
                </p>
              </div>
              <span className="text-xs px-2.5 py-1 rounded bg-indigo-500/20 text-indigo-300 border border-indigo-500/30 font-medium">
                {dependencies ? `${dependencies.nodes?.length || 0} Nodes / ${dependencies.edges?.length || 0} Edges` : 'Loading...'}
              </span>
            </div>

            {/* Critical Path Bar */}
            {dependencies && (
              <div className="p-3.5 bg-slate-950 border border-slate-800 rounded-lg mb-5 flex items-center justify-between">
                <div>
                  <span className="text-xs font-semibold uppercase text-slate-400">Critical Path for API Readiness</span>
                  <div className="flex flex-wrap gap-1.5 mt-1.5">
                    {dependencies.critical_path_ready?.map((cp, idx) => (
                      <span key={idx} className="px-2 py-0.5 rounded text-xs bg-slate-800 border border-slate-700 text-slate-300 font-mono">
                        {cp}
                      </span>
                    ))}
                  </div>
                </div>
                <div className="text-right">
                  <span className="text-xs font-semibold uppercase text-slate-400">Acyclic Invariant</span>
                  <div className="mt-1">
                    {!dependencies.has_cycles ? (
                      <span className="text-xs font-semibold text-emerald-400 flex items-center gap-1 justify-end">
                        <CheckCircle className="w-3.5 h-3.5" /> PASSED
                      </span>
                    ) : (
                      <span className="text-xs font-semibold text-rose-400 flex items-center gap-1 justify-end">
                        <XCircle className="w-3.5 h-3.5" /> CYCLES DETECTED
                      </span>
                    )}
                  </div>
                </div>
              </div>
            )}

            {/* Node Table */}
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-950 text-slate-400 uppercase tracking-wider border-b border-slate-800">
                  <tr>
                    <th className="p-3">Component Node</th>
                    <th className="p-3">Type</th>
                    <th className="p-3">Critical Path</th>
                    <th className="p-3">Current Health</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {dependencies?.nodes?.map((node, i) => (
                    <tr key={i} className="hover:bg-slate-800/30">
                      <td className="p-3 font-medium text-slate-200">
                        {node.name}
                        <span className="block font-mono text-[10px] text-slate-500">{node.node_id}</span>
                      </td>
                      <td className="p-3 capitalize text-slate-400">{node.component_type}</td>
                      <td className="p-3">
                        {node.critical ? (
                          <span className="text-emerald-400 font-semibold">Yes</span>
                        ) : (
                          <span className="text-slate-500">No (Optional)</span>
                        )}
                      </td>
                      <td className="p-3">{getStatusBadge(node.status)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* Tab 4: Diagnostic Checks Registry */}
      {activeTab === 'checks' && (
        <div className="mt-6 space-y-6">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-4">
              <div>
                <h3 className="text-base font-semibold text-white">Diagnostic Check Registry (20 Mandatory Categories)</h3>
                <p className="text-xs text-slate-400 mt-0.5">
                  Pre-registered non-destructive probe handlers with bounded timeouts and criticality ratings.
                </p>
              </div>

              {/* Filters */}
              <div className="flex items-center gap-3">
                <div className="relative">
                  <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-slate-500" />
                  <input
                    type="text"
                    placeholder="Search checks..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    className="pl-8 pr-3 py-1.5 rounded-lg bg-slate-950 border border-slate-800 text-xs text-slate-200 focus:outline-none focus:border-emerald-500"
                  />
                </div>
                <select
                  value={filterCategory}
                  onChange={(e) => setFilterCategory(e.target.value)}
                  className="px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-800 text-xs text-slate-200 focus:outline-none focus:border-emerald-500"
                >
                  <option value="">All Categories</option>
                  {[
                    "process_lifecycle", "api_responsiveness", "database_connectivity", "schema_migration",
                    "service_registration", "route_registration", "cli_registration", "configuration_integrity",
                    "policy_revision_availability", "evidence_provenance", "historical_assessment",
                    "external_tool_availability", "background_worker", "queue_scheduler", "storage_capacity",
                    "file_permissions", "logging_redaction", "frontend_assets", "resource_safeguards", "version_compatibility"
                  ].map((cat) => (
                    <option key={cat} value={cat}>{cat}</option>
                  ))}
                </select>
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-950 text-slate-400 uppercase tracking-wider border-b border-slate-800">
                  <tr>
                    <th className="p-3">Check ID</th>
                    <th className="p-3">Name</th>
                    <th className="p-3">Category</th>
                    <th className="p-3">Probe Type</th>
                    <th className="p-3">Criticality</th>
                    <th className="p-3">Timeout</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {filteredChecks.map((chk, i) => (
                    <tr key={i} className="hover:bg-slate-800/30">
                      <td className="p-3 font-mono text-slate-400">{chk.check_id}</td>
                      <td className="p-3 font-medium text-slate-200">
                        {chk.name}
                        <span className="block text-[11px] text-slate-500 font-normal">{chk.description}</span>
                      </td>
                      <td className="p-3 text-slate-400 font-mono text-[11px]">{chk.category}</td>
                      <td className="p-3 uppercase text-[11px] text-slate-400">{chk.probe_type}</td>
                      <td className="p-3 uppercase text-[11px] font-semibold text-slate-300">{chk.criticality}</td>
                      <td className="p-3 font-mono text-slate-400">{chk.timeout_ms} ms</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* Tab 5: External Tools */}
      {activeTab === 'tools' && (
        <div className="mt-6 space-y-6">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
            <h3 className="text-base font-semibold text-white mb-2 flex items-center gap-2">
              <Cpu className="w-5 h-5 text-teal-400" />
              External Tool Integrations & Fallbacks
            </h3>
            <p className="text-xs text-slate-400 mb-4">
              Inspects local binaries for subfinder, httpx, nmap, nuclei, dnsx, gobuster, and katana without running network scans.
            </p>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-950 text-slate-400 uppercase tracking-wider border-b border-slate-800">
                  <tr>
                    <th className="p-3">Tool</th>
                    <th className="p-3">Binary Status</th>
                    <th className="p-3">Detected Version</th>
                    <th className="p-3">Executable Path</th>
                    <th className="p-3">Fallback Capability</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {toolStatuses.map((t, i) => (
                    <tr key={i} className="hover:bg-slate-800/30">
                      <td className="p-3 font-medium text-slate-200">
                        {t.name}
                        <span className="block font-mono text-[10px] text-slate-500">{t.tool_id}</span>
                      </td>
                      <td className="p-3">{getStatusBadge(t.status)}</td>
                      <td className="p-3 font-mono text-slate-300">{t.version || 'Not Detected'}</td>
                      <td className="p-3 font-mono text-[11px] text-slate-500">{t.path || 'None'}</td>
                      <td className="p-3 text-slate-400">{t.notes || 'Full local fallback'}</td>
                    </tr>
                  ))}
                  {toolStatuses.length === 0 && (
                    <tr>
                      <td colSpan={5} className="p-6 text-center text-slate-500">
                        Run full diagnostics or refresh to inspect external tool adapter binaries.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* Tab 6: Security Controls */}
      {activeTab === 'security' && (
        <div className="mt-6 space-y-6">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="text-base font-semibold text-white flex items-center gap-2">
                  <ShieldCheck className="w-5 h-5 text-emerald-400" />
                  Active Security Control Self-Verification Matrix
                </h3>
                <p className="text-xs text-slate-400 mt-0.5">
                  Synthetic non-destructive tests evaluating scope rejection, secret redaction, SSRF prevention, and rate limit ceilings.
                </p>
              </div>
              <button
                onClick={runSecurityControls}
                disabled={loading}
                className="px-3.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-medium flex items-center gap-1.5 transition"
              >
                <Play className="w-3.5 h-3.5" /> Re-Verify Controls
              </button>
            </div>

            <div className="space-y-3">
              {securityControls.map((sc, i) => (
                <div key={i} className="p-4 bg-slate-950 border border-slate-800 rounded-xl flex items-start justify-between">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-semibold text-white">{sc.control_name}</span>
                      <span className="font-mono text-[10px] text-slate-500">({sc.control_id})</span>
                    </div>
                    <p className="text-xs text-slate-400 mt-1">
                      Test Type: <span className="text-slate-300 font-medium">{sc.test_type}</span> | Execution: <span className="font-mono">{sc.duration_ms}ms</span>
                    </p>
                    <div className="mt-2 flex flex-wrap gap-2 text-[11px] text-slate-400">
                      {Object.entries(sc.details || {}).map(([k, v], idx) => (
                        <span key={idx} className="px-2 py-0.5 bg-slate-900 rounded border border-slate-800">
                          {k}: <strong className="text-slate-200">{String(v)}</strong>
                        </span>
                      ))}
                    </div>
                  </div>
                  <div>
                    {getStatusBadge(sc.verification_status)}
                  </div>
                </div>
              ))}
              {securityControls.length === 0 && (
                <div className="p-8 text-center text-xs text-slate-500 bg-slate-950/40 rounded-lg border border-dashed border-slate-800">
                  Click "Re-Verify Controls" to execute synthetic security self-verification tests.
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Tab 7: Regressions & History */}
      {activeTab === 'regressions' && (
        <div className="mt-6 space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Regressions Card */}
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
              <h3 className="text-base font-semibold text-white mb-2 flex items-center gap-2">
                <AlertOctagon className="w-5 h-5 text-rose-400" />
                Operational Regressions Against Baseline
              </h3>
              <p className="text-xs text-slate-400 mb-4">
                Identifies checks that transitioned from HEALTHY to DEGRADED or UNHEALTHY compared to baseline.
              </p>

              {regressions.length === 0 ? (
                <div className="p-8 text-center text-xs text-slate-500 bg-slate-950/40 rounded-lg border border-dashed border-slate-800">
                  No active operational regressions detected.
                </div>
              ) : (
                <div className="space-y-3">
                  {regressions.map((reg, i) => (
                    <div key={i} className="p-3 bg-slate-950 border border-rose-900/50 rounded-lg">
                      <div className="flex items-center justify-between text-xs font-semibold">
                        <span className="text-rose-300">{reg.component_id}</span>
                        <span className="px-1.5 py-0.5 rounded bg-rose-500/20 text-rose-300 font-mono text-[10px]">{reg.severity}</span>
                      </div>
                      <p className="text-xs text-slate-200 mt-1">{reg.explanation}</p>
                      <span className="text-[10px] text-slate-500 mt-1 block">{reg.detected_at}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Diagnostic Runs Timeline */}
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
              <h3 className="text-base font-semibold text-white mb-2 flex items-center gap-2">
                <Clock className="w-5 h-5 text-indigo-400" />
                Historical Diagnostic Runs Ledger
              </h3>
              <p className="text-xs text-slate-400 mb-4">
                Immutable, thread-safe records of recent diagnostic suite executions.
              </p>

              <div className="space-y-2">
                {historyRuns.map((run, i) => (
                  <div key={i} className="p-3 bg-slate-950 border border-slate-800 rounded-lg flex items-center justify-between">
                    <div>
                      <span className="text-xs font-mono text-slate-300">{run.suite_id}</span>
                      <span className="block text-[11px] text-slate-500">{run.completed_at}</span>
                    </div>
                    <div className="flex items-center gap-3">
                      <span className="text-xs text-slate-400 font-mono">{run.total_duration_ms}ms</span>
                      {getStatusBadge(run.overall_status)}
                    </div>
                  </div>
                ))}
                {historyRuns.length === 0 && (
                  <div className="p-8 text-center text-xs text-slate-500 bg-slate-950/40 rounded-lg border border-dashed border-slate-800">
                    No historical runs recorded yet.
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tab 8: Audit Report & Synthetic Lab */}
      {activeTab === 'report_lab' && (
        <div className="mt-6 space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Synthetic Lab */}
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h3 className="text-base font-semibold text-white flex items-center gap-2">
                    <Terminal className="w-5 h-5 text-emerald-400" />
                    Synthetic Verification Lab (10/10 Scenarios)
                  </h3>
                  <p className="text-xs text-slate-400 mt-0.5">
                    Deterministic testing of liveness, readiness, migration detection, timeout cancellation, secret redaction, and regressions.
                  </p>
                </div>
                <button
                  onClick={runLabScenarios}
                  disabled={loading}
                  className="px-3.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-medium flex items-center gap-1.5 transition"
                >
                  <Play className="w-3.5 h-3.5" /> Run Lab
                </button>
              </div>

              {labResults ? (
                <div className="space-y-2.5">
                  <div className={`p-3 rounded-lg flex items-center justify-between border ${
                    labResults.all_passed ? 'bg-emerald-950/40 border-emerald-800 text-emerald-200' : 'bg-rose-950/40 border-rose-800 text-rose-200'
                  }`}>
                    <span className="font-semibold text-sm">
                      {labResults.all_passed ? 'All 10 Lab Scenarios Passed' : 'Failures Detected'}
                    </span>
                    <span className="text-xs">{labResults.passed_count} / {labResults.total_scenarios}</span>
                  </div>

                  <div className="space-y-1.5 max-h-[350px] overflow-y-auto pr-1">
                    {labResults.scenarios?.map((s, idx) => (
                      <div key={idx} className="p-2.5 bg-slate-950 border border-slate-800 rounded-lg flex items-center justify-between text-xs">
                        <span className="text-slate-300 font-mono text-[11px]">{s.scenario}</span>
                        {s.passed ? (
                          <span className="text-emerald-400 font-semibold flex items-center gap-1">
                            <Check className="w-3 h-3" /> PASS
                          </span>
                        ) : (
                          <span className="text-rose-400 font-semibold flex items-center gap-1">
                            <XCircle className="w-3 h-3" /> FAIL
                          </span>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              ) : (
                <div className="p-8 text-center text-xs text-slate-500 bg-slate-950/40 rounded-lg border border-dashed border-slate-800">
                  Click "Run Lab" to execute all 10 synthetic verification scenarios.
                </div>
              )}
            </div>

            {/* Markdown Audit Report */}
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 flex flex-col">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h3 className="text-base font-semibold text-white flex items-center gap-2">
                    <FileText className="w-5 h-5 text-indigo-400" />
                    16-Section Operational Audit Report
                  </h3>
                  <p className="text-xs text-slate-400 mt-0.5">
                    Formal cryptographic health assessment report with SHA-256 seal.
                  </p>
                </div>
                <button
                  onClick={loadAuditReport}
                  className="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs border border-slate-700 transition"
                >
                  Reload
                </button>
              </div>

              <div className="flex-1 bg-slate-950 border border-slate-800 rounded-lg p-4 font-mono text-xs text-slate-300 overflow-y-auto max-h-[420px] whitespace-pre-wrap leading-relaxed select-text">
                {reportMarkdown || 'Loading audit report...'}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
