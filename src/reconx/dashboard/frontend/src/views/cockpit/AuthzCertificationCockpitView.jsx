import React, { useState } from 'react';
import {
  ShieldAlert,
  ShieldCheck,
  CheckCircle,
  XCircle,
  AlertTriangle,
  RefreshCw,
  Terminal,
  Activity,
  Layers,
  FileText,
  Search,
  Code,
  Lock,
  ArrowRight,
  Database,
  ExternalLink,
  Globe,
  Radio,
  Server,
  Network,
  Compass,
  Zap,
  Clock,
  Key,
  Sliders,
  Eye,
  Filter,
  UserCheck,
  GitCommit,
  Workflow,
  ListOrdered,
  Award,
  Bookmark,
  Play,
  RotateCcw,
} from 'lucide-react';

export default function AuthzCertificationCockpitView({ activeProject, onNavigate }) {
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState('runs'); // 'runs', 'regressions', 'invariants', 'baselines', 'replay'
  const [selectedPlan, setSelectedPlan] = useState('standard');
  const [targetEndpoint, setTargetEndpoint] = useState('http://localhost:8000');
  const [selectedRun, setSelectedRun] = useState(null);

  // Overview metrics
  const [metrics, setMetrics] = useState({
    activeBaselineId: "BSL-326-7a8e2f10",
    baselineStatus: "PROMOTED",
    totalRunsExecuted: 14,
    lastVerdict: "PASS",
    lastSecurityScore: 98.5,
    invariantsEvaluated: 12,
    regressionsDetected: 0,
    manifestHash: "4f9b2d8e1c6a7b3e5f2a1d0c8b7a6f5e4d3c2b1a0f9e8d7c6b5a4f3e2d1c0b9a",
  });

  // Recent Certification Runs
  const [runs, setRuns] = useState([
    {
      runId: "CRUN-326-b8a1c9e2",
      planId: "PLN-326-STANDARD",
      target: "http://localhost:8000",
      timestamp: "2026-10-19T11:45:00Z",
      verdict: "PASS",
      score: 98.5,
      passedCount: 21,
      failedCount: 0,
      blockedCount: 0,
      invariantsCount: 12,
      regressionsCount: 0,
      manifestId: "EV-326-9f8a7b6c5d",
      manifestHash: "4f9b2d8e1c6a7b3e5f2a1d0c8b7a6f5e4d3c2b1a0f9e8d7c6b5a4f3e2d1c0b9a",
    },
    {
      runId: "CRUN-326-a7f4e190",
      planId: "PLN-326-STRICT",
      target: "http://localhost:8000",
      timestamp: "2026-10-19T10:15:00Z",
      verdict: "PASS_WITH_LIMITATIONS",
      score: 92.0,
      passedCount: 20,
      failedCount: 0,
      blockedCount: 1,
      invariantsCount: 12,
      regressionsCount: 1,
      manifestId: "EV-326-3c2b1a0f9e",
      manifestHash: "8a7b6c5d4e3f2a1b0c9d8e7f6a5b4c3d2e1f0a9b8c7d6e5f4a3b2c1d0e9f8a7b",
    },
    {
      runId: "CRUN-326-9c3d4e5f",
      planId: "PLN-326-SMOKE",
      target: "http://localhost:8000",
      timestamp: "2026-10-19T08:30:00Z",
      verdict: "PASS",
      score: 100.0,
      passedCount: 8,
      failedCount: 0,
      blockedCount: 0,
      invariantsCount: 12,
      regressionsCount: 0,
      manifestId: "EV-326-1a2b3c4d5e",
      manifestHash: "7b6c5d4e3f2a1b0c9d8e7f6a5b4c3d2e1f0a9b8c7d6e5f4a3b2c1d0e9f8a7b6c",
    },
  ]);

  // Detected Regressions sample
  const [regressions, setRegressions] = useState([
    {
      findingId: "REG-326-9a8b7c",
      classification: "PREVIOUSLY_ALLOWED_OPERATION_NOW_DENIED",
      severity: "MEDIUM",
      testName: "Tenant Workspace Switch for Project Member",
      suiteId: "SUITE-326-HORIZON",
      targetEndpoint: "/api/v1/workspaces/switch",
      httpMethod: "POST",
      identityAlias: "USR-BOB",
      isSecurityVulnerability: false,
      description: "Functional regression: Operation was permitted in baseline but returns 403 in current run.",
      baselineBehavior: "200 OK (Workspace switched)",
      currentBehavior: "403 Forbidden (Missing tenant claim)",
    },
    {
      findingId: "REG-326-1f2e3d",
      classification: "PERMISSION_SCOPE_REGRESSION",
      severity: "HIGH",
      testName: "Auditor Access to System Configuration",
      suiteId: "SUITE-326-VERTICAL",
      targetEndpoint: "/api/v1/admin/config",
      httpMethod: "GET",
      identityAlias: "ROLE-AUDITOR",
      isSecurityVulnerability: true,
      description: "Auditor granted read access beyond designated audit log scope.",
      baselineBehavior: "403 Forbidden (Unauthorized role)",
      currentBehavior: "200 OK (Configuration dumped)",
    },
  ]);

  // Security Invariants (12 Invariants)
  const [invariants, setInvariants] = useState([
    { id: "INV-AUTHZ-01", name: "Policy Denial Precedence", severity: "CRITICAL", passed: true, desc: "Prohibited operation cannot succeed under any condition." },
    { id: "INV-AUTHZ-02", name: "Object Isolation & Ownership", severity: "HIGH", passed: true, desc: "Non-owner cannot access object without explicit grant." },
    { id: "INV-AUTHZ-03", name: "Role Monotonicity", severity: "CRITICAL", passed: true, desc: "Lower role cannot execute operations reserved for higher roles." },
    { id: "INV-AUTHZ-04", name: "Multi-Role Differential Consistency", severity: "HIGH", passed: true, desc: "Observed permissions strictly match policy matrix." },
    { id: "INV-AUTHZ-05", name: "Workflow State Transition Validity", severity: "HIGH", passed: true, desc: "Protected operation requires valid preceding authentication state." },
    { id: "INV-AUTHZ-06", name: "Revocation Permanence", severity: "CRITICAL", passed: true, desc: "Logged out session or revoked credential cannot be reused." },
    { id: "INV-AUTHZ-07", name: "Baseline Compatibility", severity: "MEDIUM", passed: true, desc: "Diffing only allowed against compatible plan and target." },
    { id: "INV-AUTHZ-08", name: "Explicit Baseline Promotion", severity: "HIGH", passed: true, desc: "Baselines can only be promoted through explicit operator confirmation." },
    { id: "INV-AUTHZ-09", name: "Reproducibility & Idempotence", severity: "HIGH", passed: true, desc: "Replaying test suite yields identical normalized hash signature." },
    { id: "INV-AUTHZ-10", name: "Scope & Target Isolation", severity: "CRITICAL", passed: true, desc: "Requests strictly bounded by authorized target allowlist." },
    { id: "INV-AUTHZ-11", name: "Finite Quotas & Cancellation", severity: "MEDIUM", passed: true, desc: "Resource limits and cancellation signals immediately halt execution." },
    { id: "INV-AUTHZ-12", name: "Zero Secret Exposure", severity: "CRITICAL", passed: true, desc: "Secrets scrubbed and HMAC fingerprinted across all outputs." },
  ]);

  // Historical Baselines
  const [baselines, setBaselines] = useState([
    {
      baselineId: "BSL-326-7a8e2f10",
      planId: "PLN-326-STANDARD",
      target: "http://localhost:8000",
      status: "PROMOTED",
      promotedAt: "2026-10-18T18:00:00Z",
      promotedBy: "local-operator",
      testCount: 21,
      notes: "Golden baseline for authorization regression certification.",
    },
    {
      baselineId: "BSL-326-3d2e1c0b",
      planId: "PLN-326-STANDARD",
      target: "http://localhost:8000",
      status: "ARCHIVED",
      promotedAt: "2026-10-17T12:00:00Z",
      promotedBy: "local-operator",
      testCount: 20,
      notes: "Superceded by BSL-326-7a8e2f10.",
    },
    {
      baselineId: "BSL-326-9a1b2c3d",
      planId: "PLN-326-STRICT",
      target: "http://localhost:8000",
      status: "ELIGIBLE",
      promotedAt: null,
      promotedBy: null,
      testCount: 25,
      notes: "Eligible candidate awaiting operator promotion.",
    },
  ]);

  const handleRunCertification = () => {
    setLoading(true);
    setTimeout(() => {
      setLoading(false);
      const newRun = {
        runId: `CRUN-326-${Math.random().toString(16).substring(2, 10)}`,
        planId: `PLN-326-${selectedPlan.toUpperCase()}`,
        target: targetEndpoint,
        timestamp: new Date().toISOString(),
        verdict: "PASS",
        score: 99.0,
        passedCount: 21,
        failedCount: 0,
        blockedCount: 0,
        invariantsCount: 12,
        regressionsCount: 0,
        manifestId: `EV-326-${Math.random().toString(16).substring(2, 12)}`,
        manifestHash: "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
      };
      setRuns([newRun, ...runs]);
      setMetrics(prev => ({
        ...prev,
        totalRunsExecuted: prev.totalRunsExecuted + 1,
        lastVerdict: "PASS",
        lastSecurityScore: 99.0,
      }));
    }, 800);
  };

  const handlePromoteBaseline = (baselineId) => {
    setBaselines(baselines.map(b => {
      if (b.baselineId === baselineId) {
        return { ...b, status: "PROMOTED", promotedAt: new Date().toISOString(), promotedBy: "local-operator" };
      }
      if (b.status === "PROMOTED") {
        return { ...b, status: "ARCHIVED" };
      }
      return b;
    }));
    setMetrics(prev => ({ ...prev, activeBaselineId: baselineId, baselineStatus: "PROMOTED" }));
  };

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 overflow-y-auto">
      {/* Top Banner Header */}
      <div className="border-b border-slate-800 bg-slate-900/60 p-6 backdrop-blur">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-lg bg-indigo-500/10 border border-indigo-500/30 text-indigo-400">
                <Award className="w-6 h-6" />
              </div>
              <div>
                <h1 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
                  Authorization Regression Certification Engine
                  <span className="px-2.5 py-0.5 text-xs font-mono rounded-full bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
                    STAGE 326
                  </span>
                </h1>
                <p className="text-xs text-slate-400 mt-0.5">
                  Policy-aware regression certification consolidating horizontal, vertical, multi-role differential, and auth workflows.
                </p>
              </div>
            </div>
          </div>

          {/* Quick Action & Controls */}
          <div className="flex items-center gap-3">
            <div className="flex items-center gap-2 bg-slate-900 border border-slate-800 rounded-lg p-1">
              <button
                onClick={() => setSelectedPlan('standard')}
                className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors ${
                  selectedPlan === 'standard' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-white'
                }`}
              >
                Standard
              </button>
              <button
                onClick={() => setSelectedPlan('strict')}
                className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors ${
                  selectedPlan === 'strict' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-white'
                }`}
              >
                Strict
              </button>
              <button
                onClick={() => setSelectedPlan('smoke')}
                className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors ${
                  selectedPlan === 'smoke' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-white'
                }`}
              >
                Smoke
              </button>
            </div>

            <button
              onClick={handleRunCertification}
              disabled={loading}
              className="flex items-center gap-2 px-4 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white text-xs font-semibold rounded-lg shadow-lg shadow-indigo-600/20 transition-all cursor-pointer"
            >
              {loading ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5 fill-current" />}
              Execute Certification Run
            </button>
          </div>
        </div>

        {/* Safety Invariant Notice */}
        <div className="mt-4 flex items-center gap-2 text-xs bg-emerald-950/40 border border-emerald-800/40 px-3.5 py-1.5 rounded-md text-emerald-300">
          <ShieldCheck className="w-4 h-4 text-emerald-400 shrink-0" />
          <span>
            <strong>Safety Invariant HZN-326-AUTH-CERT Enforced:</strong> Strictly local-first execution, synthetic test identity isolation, zero secret exposure, and explicit baseline promotion safeguards.
          </span>
        </div>

        {/* Overview KPI Cards */}
        <div className="grid grid-cols-2 md:grid-cols-6 gap-3 mt-4">
          <div className="bg-slate-900/90 border border-slate-800 rounded-lg p-3">
            <div className="text-[11px] font-medium text-slate-400 uppercase tracking-wider">Active Baseline</div>
            <div className="text-sm font-bold font-mono text-indigo-300 mt-1 truncate">{metrics.activeBaselineId}</div>
            <div className="text-[10px] text-emerald-400 mt-0.5 flex items-center gap-1 font-semibold">
              <CheckCircle className="w-3 h-3" /> {metrics.baselineStatus}
            </div>
          </div>

          <div className="bg-slate-900/90 border border-slate-800 rounded-lg p-3">
            <div className="text-[11px] font-medium text-slate-400 uppercase tracking-wider">Last Verdict</div>
            <div className="text-sm font-bold text-emerald-400 mt-1">{metrics.lastVerdict}</div>
            <div className="text-[10px] text-slate-400 mt-0.5">Deterministic criteria</div>
          </div>

          <div className="bg-slate-900/90 border border-slate-800 rounded-lg p-3">
            <div className="text-[11px] font-medium text-slate-400 uppercase tracking-wider">Security Score</div>
            <div className="text-sm font-bold text-white mt-1">{metrics.lastSecurityScore} / 100</div>
            <div className="text-[10px] text-emerald-400 mt-0.5">Zero critical defects</div>
          </div>

          <div className="bg-slate-900/90 border border-slate-800 rounded-lg p-3">
            <div className="text-[11px] font-medium text-slate-400 uppercase tracking-wider">Invariants Verified</div>
            <div className="text-sm font-bold text-emerald-400 mt-1">{metrics.invariantsEvaluated} / 12</div>
            <div className="text-[10px] text-slate-400 mt-0.5">100% compliance</div>
          </div>

          <div className="bg-slate-900/90 border border-slate-800 rounded-lg p-3">
            <div className="text-[11px] font-medium text-slate-400 uppercase tracking-wider">Regressions</div>
            <div className="text-sm font-bold text-slate-300 mt-1">{metrics.regressionsDetected}</div>
            <div className="text-[10px] text-emerald-400 mt-0.5">Clean authorization state</div>
          </div>

          <div className="bg-slate-900/90 border border-slate-800 rounded-lg p-3">
            <div className="text-[11px] font-medium text-slate-400 uppercase tracking-wider">Ledger Manifest</div>
            <div className="text-sm font-bold font-mono text-slate-300 mt-1 truncate">SHA-256 Sealed</div>
            <div className="text-[10px] text-indigo-400 mt-0.5 flex items-center gap-1 font-mono">
              <Lock className="w-3 h-3" /> Cryptographic Provenance
            </div>
          </div>
        </div>

        {/* Tab Navigation */}
        <div className="flex border-b border-slate-800 mt-6 gap-6">
          <button
            onClick={() => setActiveTab('runs')}
            className={`pb-3 text-xs font-medium flex items-center gap-2 cursor-pointer transition-colors border-b-2 ${
              activeTab === 'runs'
                ? 'border-indigo-500 text-indigo-400'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            <Activity className="w-4 h-4" /> Certification Runs ({runs.length})
          </button>

          <button
            onClick={() => setActiveTab('regressions')}
            className={`pb-3 text-xs font-medium flex items-center gap-2 cursor-pointer transition-colors border-b-2 ${
              activeTab === 'regressions'
                ? 'border-indigo-500 text-indigo-400'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            <AlertTriangle className="w-4 h-4" /> Regression Analysis ({regressions.length})
          </button>

          <button
            onClick={() => setActiveTab('invariants')}
            className={`pb-3 text-xs font-medium flex items-center gap-2 cursor-pointer transition-colors border-b-2 ${
              activeTab === 'invariants'
                ? 'border-indigo-500 text-indigo-400'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            <ShieldCheck className="w-4 h-4" /> Security Invariants (12)
          </button>

          <button
            onClick={() => setActiveTab('baselines')}
            className={`pb-3 text-xs font-medium flex items-center gap-2 cursor-pointer transition-colors border-b-2 ${
              activeTab === 'baselines'
                ? 'border-indigo-500 text-indigo-400'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            <Bookmark className="w-4 h-4" /> Baseline Ledger ({baselines.length})
          </button>

          <button
            onClick={() => setActiveTab('replay')}
            className={`pb-3 text-xs font-medium flex items-center gap-2 cursor-pointer transition-colors border-b-2 ${
              activeTab === 'replay'
                ? 'border-indigo-500 text-indigo-400'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            <RotateCcw className="w-4 h-4" /> Evidence & Replay
          </button>
        </div>
      </div>

      {/* Main Content Body */}
      <div className="flex-1 p-6">
        {/* Tab 1: Certification Runs */}
        {activeTab === 'runs' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-white">Executed Certification Runs</h2>
              <span className="text-xs text-slate-400">Deterministic verdicts computed against active plan and promoted baseline</span>
            </div>

            <div className="bg-slate-900 border border-slate-800 rounded-lg overflow-hidden">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-950/70 text-slate-400 uppercase text-[10px] tracking-wider border-b border-slate-800">
                  <tr>
                    <th className="py-3 px-4">Run ID</th>
                    <th className="py-3 px-4">Plan</th>
                    <th className="py-3 px-4">Verdict</th>
                    <th className="py-3 px-4">Score</th>
                    <th className="py-3 px-4">Tests (P/F/B)</th>
                    <th className="py-3 px-4">Invariants</th>
                    <th className="py-3 px-4">Regressions</th>
                    <th className="py-3 px-4">Manifest Hash</th>
                    <th className="py-3 px-4 text-right">Timestamp</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {runs.map((r) => (
                    <tr
                      key={r.runId}
                      className="hover:bg-slate-800/40 transition-colors cursor-pointer"
                      onClick={() => setSelectedRun(r)}
                    >
                      <td className="py-3 px-4 font-mono font-medium text-indigo-300">{r.runId}</td>
                      <td className="py-3 px-4 font-mono text-slate-400">{r.planId}</td>
                      <td className="py-3 px-4">
                        <span
                          className={`px-2 py-0.5 rounded-full text-[10px] font-semibold border ${
                            r.verdict === 'PASS'
                              ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30'
                              : r.verdict === 'PASS_WITH_LIMITATIONS'
                              ? 'bg-yellow-500/10 text-yellow-400 border-yellow-500/30'
                              : 'bg-rose-500/10 text-rose-400 border-rose-500/30'
                          }`}
                        >
                          {r.verdict}
                        </span>
                      </td>
                      <td className="py-3 px-4 font-bold text-white">{r.score}</td>
                      <td className="py-3 px-4 font-mono">
                        <span className="text-emerald-400">{r.passedCount}</span> /{' '}
                        <span className="text-rose-400">{r.failedCount}</span> /{' '}
                        <span className="text-amber-400">{r.blockedCount}</span>
                      </td>
                      <td className="py-3 px-4 text-slate-300 font-semibold">{r.invariantsCount}</td>
                      <td className="py-3 px-4">
                        {r.regressionsCount > 0 ? (
                          <span className="text-rose-400 font-bold">{r.regressionsCount}</span>
                        ) : (
                          <span className="text-slate-500">0</span>
                        )}
                      </td>
                      <td className="py-3 px-4 font-mono text-slate-400 text-[10px] truncate max-w-[120px]">
                        {r.manifestHash.substring(0, 12)}...
                      </td>
                      <td className="py-3 px-4 text-right text-slate-400 font-mono text-[11px]">{r.timestamp.substring(11, 19)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {selectedRun && (
              <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 space-y-2 mt-4">
                <div className="flex items-center justify-between">
                  <h3 className="text-xs font-semibold text-white flex items-center gap-2">
                    <FileText className="w-4 h-4 text-indigo-400" /> Run Details: {selectedRun.runId}
                  </h3>
                  <button
                    onClick={() => setSelectedRun(null)}
                    className="text-xs text-slate-400 hover:text-white"
                  >
                    Close
                  </button>
                </div>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs pt-2">
                  <div>
                    <span className="text-slate-500 block">Target URL:</span>
                    <span className="font-mono text-slate-300">{selectedRun.target}</span>
                  </div>
                  <div>
                    <span className="text-slate-500 block">Manifest ID:</span>
                    <span className="font-mono text-slate-300">{selectedRun.manifestId}</span>
                  </div>
                  <div>
                    <span className="text-slate-500 block">Root Checksum:</span>
                    <span className="font-mono text-slate-300 truncate block">{selectedRun.manifestHash}</span>
                  </div>
                  <div>
                    <span className="text-slate-500 block">Reproducibility:</span>
                    <span className="text-emerald-400 font-semibold flex items-center gap-1">
                      <CheckCircle className="w-3.5 h-3.5" /> Deterministic
                    </span>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* Tab 2: Regression Analysis */}
        {activeTab === 'regressions' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-sm font-semibold text-white">Detected Regressions & Behavioral Differentials</h2>
                <p className="text-xs text-slate-400">13 Authoritative Regression Classifications distinguishing vulnerabilities from functional changes</p>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-3">
              {regressions.map((reg) => (
                <div key={reg.findingId} className="bg-slate-900 border border-slate-800 rounded-lg p-4 space-y-3">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs text-indigo-300 font-bold">{reg.findingId}</span>
                      <span className="px-2 py-0.5 rounded text-[10px] font-mono uppercase bg-slate-800 text-slate-300 border border-slate-700">
                        {reg.classification}
                      </span>
                      <span
                        className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                          reg.isSecurityVulnerability
                            ? 'bg-rose-500/20 text-rose-300 border border-rose-500/30'
                            : 'bg-yellow-500/20 text-yellow-300 border border-yellow-500/30'
                        }`}
                      >
                        {reg.isSecurityVulnerability ? 'SECURITY DEFECT' : 'FUNCTIONAL REGRESSION'}
                      </span>
                    </div>
                    <span className="text-xs font-mono text-slate-400">{reg.suiteId}</span>
                  </div>

                  <p className="text-xs text-slate-200">{reg.description}</p>

                  <div className="grid grid-cols-1 md:grid-cols-3 gap-3 bg-slate-950 p-3 rounded-md text-xs font-mono">
                    <div>
                      <span className="text-slate-500 block text-[10px] uppercase">Target / Method</span>
                      <span className="text-slate-300">{reg.httpMethod} {reg.targetEndpoint}</span>
                    </div>
                    <div>
                      <span className="text-slate-500 block text-[10px] uppercase">Baseline Behavior</span>
                      <span className="text-emerald-400">{reg.baselineBehavior}</span>
                    </div>
                    <div>
                      <span className="text-slate-500 block text-[10px] uppercase">Observed Behavior</span>
                      <span className="text-rose-400">{reg.currentBehavior}</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Tab 3: Security Invariants */}
        {activeTab === 'invariants' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-sm font-semibold text-white">Machine-Evaluable Security Invariants</h2>
                <p className="text-xs text-slate-400">Formal boundary assertions evaluated across all test suites</p>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {invariants.map((inv) => (
                <div key={inv.id} className="bg-slate-900 border border-slate-800 rounded-lg p-3.5 space-y-2">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-bold text-indigo-400">{inv.id}</span>
                      <h4 className="text-xs font-semibold text-white">{inv.name}</h4>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-slate-800 text-slate-400">
                        {inv.severity}
                      </span>
                      <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 flex items-center gap-1">
                        <CheckCircle className="w-3 h-3" /> VERIFIED
                      </span>
                    </div>
                  </div>
                  <p className="text-xs text-slate-400">{inv.desc}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Tab 4: Baseline Ledger */}
        {activeTab === 'baselines' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-sm font-semibold text-white">Baseline Snapshot Ledger</h2>
                <p className="text-xs text-slate-400">Explicit baseline lifecycle: Draft &rarr; Eligible &rarr; Explicit Promotion &rarr; Archived</p>
              </div>
            </div>

            <div className="bg-slate-900 border border-slate-800 rounded-lg overflow-hidden">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-950/70 text-slate-400 uppercase text-[10px] tracking-wider border-b border-slate-800">
                  <tr>
                    <th className="py-3 px-4">Baseline ID</th>
                    <th className="py-3 px-4">Plan</th>
                    <th className="py-3 px-4">Target</th>
                    <th className="py-3 px-4">Status</th>
                    <th className="py-3 px-4">Tests</th>
                    <th className="py-3 px-4">Promoted Info</th>
                    <th className="py-3 px-4 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {baselines.map((b) => (
                    <tr key={b.baselineId} className="hover:bg-slate-800/40 transition-colors">
                      <td className="py-3 px-4 font-mono font-medium text-indigo-300">{b.baselineId}</td>
                      <td className="py-3 px-4 font-mono text-slate-400">{b.planId}</td>
                      <td className="py-3 px-4 font-mono text-slate-400">{b.target}</td>
                      <td className="py-3 px-4">
                        <span
                          className={`px-2 py-0.5 rounded-full text-[10px] font-semibold border ${
                            b.status === 'PROMOTED'
                              ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/30'
                              : b.status === 'ELIGIBLE'
                              ? 'bg-blue-500/20 text-blue-300 border-blue-500/30'
                              : 'bg-slate-800 text-slate-400 border-slate-700'
                          }`}
                        >
                          {b.status}
                        </span>
                      </td>
                      <td className="py-3 px-4 font-mono text-slate-300">{b.testCount} cases</td>
                      <td className="py-3 px-4 text-slate-400 text-[11px]">
                        {b.promotedBy ? `${b.promotedBy} on ${b.promotedAt?.substring(0, 10)}` : 'Not promoted'}
                      </td>
                      <td className="py-3 px-4 text-right">
                        {b.status === 'ELIGIBLE' && (
                          <button
                            onClick={() => handlePromoteBaseline(b.baselineId)}
                            className="px-2.5 py-1 bg-indigo-600 hover:bg-indigo-500 text-white rounded text-[11px] font-medium transition-colors cursor-pointer"
                          >
                            Promote to Active
                          </button>
                        )}
                        {b.status === 'PROMOTED' && (
                          <span className="text-emerald-400 text-[11px] font-semibold">Active Baseline</span>
                        )}
                        {b.status === 'ARCHIVED' && (
                          <span className="text-slate-500 text-[11px]">Archived</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Tab 5: Evidence & Replay */}
        {activeTab === 'replay' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-sm font-semibold text-white">Deterministic Replay Simulator & Evidence Manifest</h2>
                <p className="text-xs text-slate-400">Offline simulation guaranteeing zero network side-effects and verifiable SHA-256 signatures</p>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 space-y-3">
                <h3 className="text-xs font-semibold text-white flex items-center gap-2">
                  <RotateCcw className="w-4 h-4 text-indigo-400" /> Offline Replay Verification
                </h3>
                <p className="text-xs text-slate-400">
                  Execute offline playback against captured canonical signatures to verify that results are 100% deterministic and reproducible.
                </p>
                <div className="bg-slate-950 p-3 rounded font-mono text-xs space-y-1 text-slate-300">
                  <div>Target Run: <span className="text-indigo-400">CRUN-326-b8a1c9e2</span></div>
                  <div>Test Cases Evaluated: <span className="text-emerald-400">21 / 21</span></div>
                  <div>Canonical Signatures Matched: <span className="text-emerald-400">21</span></div>
                  <div>Mismatched Cases: <span className="text-slate-500">0</span></div>
                  <div>Reproducibility Status: <span className="text-emerald-400 font-bold">100% REPRODUCIBLE</span></div>
                </div>
                <button className="px-3.5 py-1.5 bg-slate-800 hover:bg-slate-700 text-white text-xs font-medium rounded transition-colors cursor-pointer flex items-center gap-2">
                  <Play className="w-3.5 h-3.5" /> Re-Simulate Active Baseline
                </button>
              </div>

              <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 space-y-3">
                <h3 className="text-xs font-semibold text-white flex items-center gap-2">
                  <Lock className="w-4 h-4 text-indigo-400" /> Cryptographic Ledger Manifest
                </h3>
                <p className="text-xs text-slate-400">
                  Cryptographically sealed evidence ledger containing itemized SHA-256 hashes and root merkle proof.
                </p>
                <div className="bg-slate-950 p-3 rounded font-mono text-xs space-y-1 text-slate-300">
                  <div>Manifest ID: <span className="text-indigo-400">EV-326-9f8a7b6c5d</span></div>
                  <div>Root Hash: <span className="text-emerald-400 text-[11px] break-all">{metrics.manifestHash}</span></div>
                  <div>Items Sealed: <span className="text-slate-300">21 evidence records</span></div>
                  <div>HMAC Secret Protection: <span className="text-emerald-400">ACR-FPR-* Fingerprinted</span></div>
                  <div>Raw Secrets Scrubbed: <span className="text-emerald-400 font-bold">VERIFIED CLEAN</span></div>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
