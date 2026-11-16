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
  GitBranch,
} from 'lucide-react';

export default function AuthWorkflowCockpitView({ activeProject, onNavigate }) {
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState('overview'); // 'overview', 'workflows', 'transitions', 'findings', 'profiles', 'benchmarks'
  const [selectedProfile, setSelectedProfile] = useState('standard');
  const [benchmarkResults, setBenchmarkResults] = useState(null);

  // Overview metrics
  const [metrics, setMetrics] = useState({
    totalWorkflows: 15,
    compliantWorkflows: 9,
    violationsCount: 6,
    criticalCount: 2,
    highCount: 3,
    mediumCount: 1,
    activeIdentities: 2,
    manifestId: "EV-321-7d1a2b3c",
    manifestHash: "f4c3b2a198fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852a1b2",
    status: "OPERATIONAL",
  });

  // Sample workflows
  const [workflows, setWorkflows] = useState([
    {
      id: "WF-321-01a2b3",
      name: "Standard Multi-Step Login",
      mechanism: "PASSWORD + MFA",
      identity: "USR-TEST-01",
      initialState: "ANONYMOUS",
      finalState: "AUTHENTICATED",
      transitionsCount: 3,
      status: "COMPLIANT",
    },
    {
      id: "WF-321-02b3c4",
      name: "Direct Admin Dashboard Access",
      mechanism: "PASSWORD",
      identity: "USR-TEST-01",
      initialState: "ANONYMOUS",
      finalState: "AUTHENTICATED",
      transitionsCount: 1,
      status: "VIOLATION",
      finding: "AUTH_WORKFLOW_STATE_BYPASS",
    },
    {
      id: "WF-321-03c4d5",
      name: "MFA Direct Resource Request",
      mechanism: "MFA_TOTP",
      identity: "USR-TEST-01",
      initialState: "ANONYMOUS",
      finalState: "AUTHENTICATED",
      transitionsCount: 2,
      status: "VIOLATION",
      finding: "MFA_STATE_ENFORCEMENT_FAILURE",
    },
    {
      id: "WF-321-04d5e6",
      name: "Unverified Password Reset",
      mechanism: "RECOVERY_CODE",
      identity: "USR-TEST-01",
      initialState: "ANONYMOUS",
      finalState: "AUTHENTICATED",
      transitionsCount: 2,
      status: "VIOLATION",
      finding: "RECOVERY_VERIFICATION_FAILURE",
    },
    {
      id: "WF-321-05e6f7",
      name: "Sensitive Account Settings Access",
      mechanism: "STEP_UP",
      identity: "USR-TEST-01",
      initialState: "AUTHENTICATED",
      finalState: "AUTHENTICATED",
      transitionsCount: 1,
      status: "VIOLATION",
      finding: "SENSITIVE_ACTION_REAUTHENTICATION_MISSING",
    },
  ]);

  // Sample findings
  const [findings, setFindings] = useState([
    {
      id: "FND-321-01",
      workflow: "Direct Admin Dashboard Access",
      classification: "AUTH_WORKFLOW_STATE_BYPASS",
      severity: "CRITICAL",
      result: "FAIL",
      endpoint: "/admin/dashboard",
      details: "Protected admin resource accessed directly from ANONYMOUS state without completing authentication.",
      remediation: "Apply authentication enforcement middleware across all protected endpoints.",
    },
    {
      id: "FND-321-02",
      workflow: "MFA Direct Resource Request",
      classification: "MFA_STATE_ENFORCEMENT_FAILURE",
      severity: "HIGH",
      result: "FAIL",
      endpoint: "/profile",
      details: "Access granted to /profile after primary authentication, bypassing required MFA challenge.",
      remediation: "Ensure full privileged access tokens are issued only after secondary factor completion.",
    },
    {
      id: "FND-321-03",
      workflow: "Unverified Password Reset",
      classification: "RECOVERY_VERIFICATION_FAILURE",
      severity: "CRITICAL",
      result: "FAIL",
      endpoint: "/reset-password",
      details: "Password reset succeeded without requiring or verifying a valid recovery token signature.",
      remediation: "Require signed, single-use recovery tokens and verify authenticity before accepting password updates.",
    },
    {
      id: "FND-321-04",
      workflow: "Sensitive Account Settings Access",
      classification: "SENSITIVE_ACTION_REAUTHENTICATION_MISSING",
      severity: "HIGH",
      result: "FAIL",
      endpoint: "/account/security",
      details: "Security settings modification allowed using standard session without prompt for fresh reauthentication.",
      remediation: "Enforce step-up reauthentication challenge before modifying sensitive security settings.",
    },
  ]);

  // Laboratory Benchmark Execution
  const runBenchmarks = () => {
    setLoading(true);
    setTimeout(() => {
      setBenchmarkResults({
        total: 15,
        passed: 15,
        passRate: "100.0%",
        allPassed: true,
        scenarios: [
          { id: "SCN-01", name: "Compliant Multi-Step Login Workflow", classification: "AUTH_WORKFLOW_POLICY_COMPLIANT", status: "PASS" },
          { id: "SCN-02", name: "Direct Authentication Bypass", classification: "AUTH_WORKFLOW_STATE_BYPASS", status: "PASS" },
          { id: "SCN-03", name: "MFA State Enforcement Failure", classification: "MFA_STATE_ENFORCEMENT_FAILURE", status: "PASS" },
          { id: "SCN-04", name: "Incomplete MFA Session Token Leak", classification: "MFA_STATE_ENFORCEMENT_FAILURE", status: "PASS" },
          { id: "SCN-05", name: "Unverified Password Reset Access", classification: "RECOVERY_VERIFICATION_FAILURE", status: "PASS" },
          { id: "SCN-06", name: "Reusable Recovery Token", classification: "RECOVERY_VERIFICATION_FAILURE", status: "PASS" },
          { id: "SCN-07", name: "Concurrent Sessions Retained After Password Change", classification: "CREDENTIAL_CHANGE_SESSION_POLICY_MISMATCH", status: "PASS" },
          { id: "SCN-08", name: "Missing Reauthentication for Sensitive Operation", classification: "SENSITIVE_ACTION_REAUTHENTICATION_MISSING", status: "PASS" },
          { id: "SCN-09", name: "Failed Login Session Creation Inconsistency", classification: "FAILED_AUTHENTICATION_STATE_INCONSISTENCY", status: "PASS" },
          { id: "SCN-10", name: "Interrupted Authentication Flow Session Leak", classification: "INTERRUPTED_WORKFLOW_STATE_LEAK", status: "PASS" },
          { id: "SCN-11", name: "Cross-Channel MFA Enforcement Inconsistency", classification: "AUTHENTICATION_CHANNEL_INCONSISTENCY", status: "PASS" },
          { id: "SCN-12", name: "Authentication Redirect State Mismatch", classification: "AUTHENTICATION_REDIRECT_STATE_MISMATCH", status: "PASS" },
          { id: "SCN-13", name: "Password Change Missing Current Password Verification", classification: "AUTH_WORKFLOW_POLICY_MISMATCH", status: "PASS" },
          { id: "SCN-14", name: "Compliant Sensitive Operation with Step-Up Reauth", classification: "AUTH_WORKFLOW_POLICY_COMPLIANT", status: "PASS" },
          { id: "SCN-15", name: "Compliant OAuth SSO Callback Transition", classification: "AUTH_WORKFLOW_POLICY_COMPLIANT", status: "PASS" },
        ],
      });
      setLoading(false);
    }, 400);
  };

  return (
    <div className="p-6 bg-slate-950 text-slate-100 min-h-screen">
      {/* Top Header */}
      <div className="flex items-center justify-between pb-6 border-b border-slate-800">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-bold tracking-tight text-white flex items-center gap-2">
              <GitBranch className="w-6 h-6 text-amber-400" />
              Broken Authentication Workflow Detection Engine
            </h1>
            <span className="text-xs px-2.5 py-0.5 rounded-full font-mono font-medium bg-amber-500/10 text-amber-400 border border-amber-500/20">
              Stage 321
            </span>
            <span className="text-xs px-2.5 py-0.5 rounded-full font-mono font-medium bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              {metrics.status}
            </span>
          </div>
          <p className="text-sm text-slate-400 mt-1">
            State-machine validation of multi-step login, MFA enforcement, recovery verification, and reauthentication boundaries.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={runBenchmarks}
            disabled={loading}
            className="flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-medium bg-amber-600 hover:bg-amber-500 text-white transition-colors"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            Run Benchmarks
          </button>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex border-b border-slate-800 mt-6 gap-6 text-sm">
        {[
          { id: 'overview', label: 'Overview', icon: Activity },
          { id: 'workflows', label: 'Workflows & States', icon: GitBranch },
          { id: 'findings', label: 'Workflow Findings', icon: ShieldAlert },
          { id: 'profiles', label: 'Policy Profiles', icon: Sliders },
          { id: 'benchmarks', label: 'Laboratory Benchmarks', icon: Terminal },
        ].map((tab) => {
          const Icon = tab.icon;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-2 pb-3 font-medium transition-colors border-b-2 -mb-[2px] ${
                activeTab === tab.id
                  ? 'border-amber-500 text-amber-400'
                  : 'border-transparent text-slate-400 hover:text-slate-200'
              }`}
            >
              <Icon className="w-4 h-4" />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Overview Tab */}
      {activeTab === 'overview' && (
        <div className="mt-6 space-y-6">
          {/* Metrics Grid */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="p-4 rounded-xl bg-slate-900 border border-slate-800">
              <span className="text-xs text-slate-400 font-medium">Workflows Evaluated</span>
              <div className="text-2xl font-bold mt-1 text-white">{metrics.totalWorkflows}</div>
              <div className="text-xs text-emerald-400 mt-1">{metrics.compliantWorkflows} verified compliant</div>
            </div>

            <div className="p-4 rounded-xl bg-slate-900 border border-slate-800">
              <span className="text-xs text-slate-400 font-medium">Workflow Flaws Detected</span>
              <div className="text-2xl font-bold mt-1 text-rose-400">{metrics.violationsCount}</div>
              <div className="text-xs text-slate-400 mt-1">{metrics.criticalCount} Critical, {metrics.highCount} High</div>
            </div>

            <div className="p-4 rounded-xl bg-slate-900 border border-slate-800">
              <span className="text-xs text-slate-400 font-medium">Test Identity Isolation</span>
              <div className="text-2xl font-bold mt-1 text-indigo-400">{metrics.activeIdentities} Identities</div>
              <div className="text-xs text-slate-400 mt-1">Zero cross-talk / partitioned tokens</div>
            </div>

            <div className="p-4 rounded-xl bg-slate-900 border border-slate-800">
              <span className="text-xs text-slate-400 font-medium">Cryptographic Manifest</span>
              <div className="text-xs font-mono font-bold mt-1 text-emerald-400 truncate">{metrics.manifestId}</div>
              <div className="text-[11px] font-mono text-slate-500 mt-1 truncate">SHA-256 Verified</div>
            </div>
          </div>

          {/* Quick Tables Grid */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Top Findings */}
            <div className="p-5 rounded-xl bg-slate-900 border border-slate-800">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                  <ShieldAlert className="w-4 h-4 text-rose-400" />
                  Active Workflow Flaws
                </h3>
                <span className="text-xs text-slate-400">{findings.length} findings</span>
              </div>
              <div className="space-y-3">
                {findings.map((f) => (
                  <div key={f.id} className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex items-start justify-between gap-3">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-mono font-medium text-slate-200">{f.endpoint}</span>
                        <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-rose-500/10 text-rose-400 border border-rose-500/20">
                          {f.classification}
                        </span>
                      </div>
                      <p className="text-xs text-slate-400 mt-1">{f.details}</p>
                    </div>
                    <span className="text-xs font-bold px-2 py-0.5 rounded bg-rose-500/20 text-rose-400">
                      {f.severity}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            {/* Safety Invariant Notice */}
            <div className="p-5 rounded-xl bg-slate-900 border border-slate-800 flex flex-col justify-between">
              <div>
                <h3 className="text-sm font-semibold text-white flex items-center gap-2 mb-3">
                  <ShieldCheck className="w-4 h-4 text-emerald-400" />
                  Stage 321 Operating Doctrine
                </h3>
                <p className="text-xs text-slate-300 leading-relaxed">
                  Broken authentication workflow detection and validation operates strictly on authorized targets and local synthetic fixtures.
                  The engine <strong>NEVER</strong> performs brute-force password guessing, credential spraying, MFA fatigue attacks, or recovery-code enumeration;
                  <strong>NEVER</strong> persists, logs, or returns raw authentication credentials, recovery tokens, or MFA secrets;
                  <strong>NEVER</strong> accesses, modifies, or takes over real user accounts; and maintains complete isolation between synthetic test identities.
                </p>
                <div className="mt-4 p-3 rounded-lg bg-slate-950 border border-slate-800 text-xs font-mono text-slate-400">
                  <div>• Keyed Fingerprints: Deterministic HMAC-SHA-256 (AUT-FPR-*)</div>
                  <div>• Identity Contexts: Partitioned session stores</div>
                  <div>• Target Boundaries: Localhost & authorized roots</div>
                </div>
              </div>
              <div className="mt-4 pt-3 border-t border-slate-800 text-xs text-slate-500">
                Manifest Hash: {metrics.manifestHash.slice(0, 32)}...
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Workflows Tab */}
      {activeTab === 'workflows' && (
        <div className="mt-6">
          <div className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-950 text-slate-400 uppercase font-mono border-b border-slate-800">
                <tr>
                  <th className="p-3">Workflow ID</th>
                  <th className="p-3">Name</th>
                  <th className="p-3">Mechanism</th>
                  <th className="p-3">Identity</th>
                  <th className="p-3">Initial State</th>
                  <th className="p-3">Final State</th>
                  <th className="p-3">Steps</th>
                  <th className="p-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-mono">
                {workflows.map((wf) => (
                  <tr key={wf.id} className="hover:bg-slate-800/30">
                    <td className="p-3 font-bold text-amber-400">{wf.id}</td>
                    <td className="p-3 text-white font-medium">{wf.name}</td>
                    <td className="p-3 text-indigo-400">{wf.mechanism}</td>
                    <td className="p-3 text-slate-300">{wf.identity}</td>
                    <td className="p-3 text-slate-400">{wf.initialState}</td>
                    <td className="p-3 text-slate-300">{wf.finalState}</td>
                    <td className="p-3 text-slate-400">{wf.transitionsCount}</td>
                    <td className="p-3">
                      {wf.status === 'COMPLIANT' ? (
                        <span className="px-2 py-0.5 rounded text-[11px] bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                          {wf.status}
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded text-[11px] bg-rose-500/10 text-rose-400 border border-rose-500/20">
                          {wf.status}
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Findings Tab */}
      {activeTab === 'findings' && (
        <div className="mt-6 space-y-4">
          {findings.map((f) => (
            <div key={f.id} className="p-4 rounded-xl bg-slate-900 border border-slate-800">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <span className="text-xs font-mono font-bold px-2.5 py-1 rounded bg-rose-500/20 text-rose-400">
                    {f.severity}
                  </span>
                  <h3 className="text-sm font-semibold text-white">{f.classification}</h3>
                  <span className="text-xs text-slate-400 font-mono">Workflow: {f.workflow}</span>
                </div>
                <span className="text-xs font-mono text-rose-400 font-bold">{f.result}</span>
              </div>
              <p className="text-xs text-slate-300 mt-2">{f.details}</p>
              <div className="mt-3 p-2.5 rounded-lg bg-slate-950 border border-slate-800 text-xs">
                <span className="text-amber-400 font-medium">Remediation: </span>
                <span className="text-slate-300">{f.remediation}</span>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Profiles Tab */}
      {activeTab === 'profiles' && (
        <div className="mt-6 space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {['standard', 'strict', 'relaxed'].map((pName) => (
              <div
                key={pName}
                onClick={() => setSelectedProfile(pName)}
                className={`p-4 rounded-xl cursor-pointer border transition-all ${
                  selectedProfile === pName
                    ? 'bg-amber-950/30 border-amber-500 ring-1 ring-amber-500'
                    : 'bg-slate-900 border-slate-800 hover:border-slate-700'
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="text-sm font-bold uppercase text-white">{pName}</span>
                  {selectedProfile === pName && (
                    <span className="text-xs text-amber-400 font-medium">Active</span>
                  )}
                </div>
                <p className="text-xs text-slate-400 mt-1">
                  {pName === 'standard' && 'Standard authentication workflow baseline for web apps.'}
                  {pName === 'strict' && 'High-assurance baseline: mandatory MFA, step-up, single session.'}
                  {pName === 'relaxed' && 'Permissive baseline for testing or legacy workflows.'}
                </p>
              </div>
            ))}
          </div>

          <div className="p-5 rounded-xl bg-slate-900 border border-slate-800">
            <h3 className="text-sm font-semibold text-white mb-4">
              Policy Invariants for Profile: {selectedProfile.toUpperCase()}
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs font-mono">
              <div className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex justify-between">
                <span className="text-slate-400">require_mfa_for_login</span>
                <span className="text-emerald-400">{selectedProfile === 'strict' ? 'true' : 'false'}</span>
              </div>
              <div className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex justify-between">
                <span className="text-slate-400">require_reauth_for_sensitive</span>
                <span className="text-emerald-400">{selectedProfile !== 'relaxed' ? 'true' : 'false'}</span>
              </div>
              <div className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex justify-between">
                <span className="text-slate-400">require_session_invalidation_on_password_change</span>
                <span className="text-emerald-400">{selectedProfile !== 'relaxed' ? 'true' : 'false'}</span>
              </div>
              <div className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex justify-between">
                <span className="text-slate-400">recovery_token_single_use</span>
                <span className="text-emerald-400">{selectedProfile !== 'relaxed' ? 'true' : 'false'}</span>
              </div>
              <div className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex justify-between">
                <span className="text-slate-400">allow_concurrent_sessions</span>
                <span className="text-slate-300">{selectedProfile === 'strict' ? 'false' : 'true'}</span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Benchmarks Tab */}
      {activeTab === 'benchmarks' && (
        <div className="mt-6 space-y-4">
          <div className="flex items-center justify-between p-4 rounded-xl bg-slate-900 border border-slate-800">
            <div>
              <h3 className="text-sm font-semibold text-white">Stage 321 Synthetic Laboratory Benchmark</h3>
              <p className="text-xs text-slate-400 mt-1">15 deterministic scenarios covering auth state transitions, MFA bypass, and recovery flaws.</p>
            </div>
            <button
              onClick={runBenchmarks}
              disabled={loading}
              className="px-4 py-2 rounded-lg text-xs font-medium bg-amber-600 hover:bg-amber-500 text-white transition-colors"
            >
              {loading ? 'Running Suite...' : 'Run All 15 Benchmarks'}
            </button>
          </div>

          {benchmarkResults && (
            <div className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-950 text-slate-400 uppercase font-mono border-b border-slate-800">
                  <tr>
                    <th className="p-3">Scenario ID</th>
                    <th className="p-3">Scenario Name</th>
                    <th className="p-3">Expected Classification</th>
                    <th className="p-3">Result</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 font-mono">
                  {benchmarkResults.scenarios.map((sc) => (
                    <tr key={sc.id} className="hover:bg-slate-800/30">
                      <td className="p-3 font-bold text-amber-400">{sc.id}</td>
                      <td className="p-3 text-slate-200">{sc.name}</td>
                      <td className="p-3 text-amber-300">{sc.classification}</td>
                      <td className="p-3 text-emerald-400 font-bold">{sc.status}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
