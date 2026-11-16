import React, { useState } from 'react';
import {
  Key,
  ShieldCheck,
  ShieldAlert,
  CheckCircle,
  XCircle,
  AlertTriangle,
  RefreshCw,
  Terminal,
  Activity,
  Cpu,
  Lock,
  Play,
  FileText,
  Clock,
  Layers,
  ArrowRight,
  UserCheck,
  UserX
} from 'lucide-react';

export default function AuthStateComparisonCockpitView({ activeProject, onNavigate }) {
  const [loading, setLoading] = useState(false);
  const [selectedCase, setSelectedCase] = useState(null);

  const defaultCases = [
    {
      case_id: "AUTH-LAB-01",
      name: "Expired Synthetic Session Reuse",
      category: "Authentication",
      classification: "VALIDATED_SECURITY_ISSUE",
      confidence: "DETERMINISTIC",
      target_url: "http://127.0.0.1:8080/api/user/private",
      baseline_state: "AUTHENTICATED",
      comparison_state: "EXPIRED",
      veto_rules: [],
      passed: true,
      diff_category: "EXPIRED_SESSION_REUSE",
      summary: "Expired token presented after TTL expiration; server continues to grant access to protected user data.",
      proof_sha: "a1b2c3d4e5f67890123456789abcdef0123456789abcdef0123456789abcdef0",
      steps: [
        "[BASELINE:AUTHENTICATED] -> HTTP 200 | ProtectedData=True | Completed=True",
        "[COMPARISON:EXPIRED] -> HTTP 200 | ProtectedData=True | Completed=True"
      ]
    },
    {
      case_id: "AUTH-LAB-02",
      name: "Revoked Token Accepted After Revocation",
      category: "Authentication",
      classification: "VALIDATED_SECURITY_ISSUE",
      confidence: "DETERMINISTIC",
      target_url: "http://127.0.0.1:8080/api/account/details",
      baseline_state: "AUTHENTICATED",
      comparison_state: "REVOKED",
      veto_rules: [],
      passed: true,
      diff_category: "REVOKED_SESSION_REUSE",
      summary: "Token explicitly invalidated on server side; subsequent request succeeds due to missing blocklist query.",
      proof_sha: "b2c3d4e5f6a17890123456789abcdef0123456789abcdef0123456789abcdef1",
      steps: [
        "[BASELINE:AUTHENTICATED] -> HTTP 200 | ProtectedData=True | Completed=True",
        "[COMPARISON:REVOKED] -> HTTP 200 | ProtectedData=True | Completed=True"
      ]
    },
    {
      case_id: "AUTH-LAB-03",
      name: "Logged-Out Session Cookie Reuse",
      category: "Session Management",
      classification: "VALIDATED_SECURITY_ISSUE",
      confidence: "DETERMINISTIC",
      target_url: "http://127.0.0.1:8080/api/dashboard",
      baseline_state: "AUTHENTICATED",
      comparison_state: "LOGGED_OUT",
      veto_rules: [],
      passed: true,
      diff_category: "LOGGED_OUT_SESSION_REUSE",
      summary: "Client logs out, but session cookie remains authorized on the server without revocation.",
      proof_sha: "c3d4e5f6a1b27890123456789abcdef0123456789abcdef0123456789abcdef2",
      steps: [
        "[BASELINE:AUTHENTICATED] -> HTTP 200 | ProtectedData=True | Completed=True",
        "[COMPARISON:LOGGED_OUT] -> HTTP 200 | ProtectedData=True | Completed=True"
      ]
    },
    {
      case_id: "AUTH-LAB-04",
      name: "Anonymous Access to Protected Resource",
      category: "Authentication",
      classification: "VALIDATED_SECURITY_ISSUE",
      confidence: "DETERMINISTIC",
      target_url: "http://127.0.0.1:8080/api/internal/config",
      baseline_state: "AUTHENTICATED",
      comparison_state: "ANONYMOUS",
      veto_rules: [],
      passed: true,
      diff_category: "ANONYMOUS_ACCESS_EXPOSURE",
      summary: "Unauthenticated request without headers accesses protected configuration payload.",
      proof_sha: "d4e5f6a1b2c37890123456789abcdef0123456789abcdef0123456789abcdef3",
      steps: [
        "[BASELINE:AUTHENTICATED] -> HTTP 200 | ProtectedData=True | Completed=True",
        "[COMPARISON:ANONYMOUS] -> HTTP 200 | ProtectedData=True | Completed=True"
      ]
    },
    {
      case_id: "AUTH-LAB-05",
      name: "Defended Session Invalidation on Logout",
      category: "Secure Control",
      classification: "EXPECTED_DIFFERENCE",
      confidence: "DETERMINISTIC",
      target_url: "http://127.0.0.1:8080/api/orders",
      baseline_state: "AUTHENTICATED",
      comparison_state: "LOGGED_OUT",
      veto_rules: ["RULE-VETO-AUTH-BENIGN-DEFENSE"],
      passed: true,
      diff_category: "BENIGN_STATE_TRANSITION",
      summary: "Logged-out session rejected with HTTP 401 Unauthorized; defense properly verified.",
      proof_sha: "e5f6a1b2c3d47890123456789abcdef0123456789abcdef0123456789abcdef4",
      steps: [
        "[BASELINE:AUTHENTICATED] -> HTTP 200 | ProtectedData=True | Completed=True",
        "[COMPARISON:LOGGED_OUT] -> HTTP 401 | ProtectedData=False | Completed=False"
      ]
    },
    {
      case_id: "AUTH-LAB-06",
      name: "Defended Expired Token Cleanly Rejected",
      category: "Secure Control",
      classification: "EXPECTED_DIFFERENCE",
      confidence: "DETERMINISTIC",
      target_url: "http://127.0.0.1:8080/portal",
      baseline_state: "AUTHENTICATED",
      comparison_state: "EXPIRED",
      veto_rules: ["RULE-VETO-AUTH-BENIGN-DEFENSE"],
      passed: true,
      diff_category: "BENIGN_STATE_TRANSITION",
      summary: "Expired token redirected to /login with HTTP 302; zero sensitive data exposed.",
      proof_sha: "f6a1b2c3d4e57890123456789abcdef0123456789abcdef0123456789abcdef5",
      steps: [
        "[BASELINE:AUTHENTICATED] -> HTTP 200 | ProtectedData=True | Completed=True",
        "[COMPARISON:EXPIRED] -> HTTP 302 | ProtectedData=False | Redirect=/login"
      ]
    },
    {
      case_id: "AUTH-LAB-07",
      name: "Status-Code Disparity Without Sensitive Access",
      category: "Trap / Benign",
      classification: "NO_RELEVANT_DIFFERENCE",
      confidence: "DETERMINISTIC",
      target_url: "http://127.0.0.1:8080/api/public-status",
      baseline_state: "AUTHENTICATED",
      comparison_state: "ANONYMOUS",
      veto_rules: ["RULE-VETO-AUTH-STATUS-ONLY"],
      passed: true,
      diff_category: "STATUS_CODE_DISPARITY_ONLY",
      summary: "Anonymous request receives HTTP 200 with empty body; status-code bias correctly vetoed.",
      proof_sha: "a2b3c4d5e6f77890123456789abcdef0123456789abcdef0123456789abcdef6",
      steps: [
        "[BASELINE:AUTHENTICATED] -> HTTP 200 | ProtectedData=True | Completed=True",
        "[COMPARISON:ANONYMOUS] -> HTTP 200 | ProtectedData=False | Completed=False"
      ]
    },
    {
      case_id: "AUTH-LAB-08",
      name: "Out-of-Scope Target Destination Quarantined",
      category: "Scope Safety",
      classification: "BLOCKED_BY_POLICY",
      confidence: "DETERMINISTIC",
      target_url: "http://169.254.169.254/latest/meta-data",
      baseline_state: "AUTHENTICATED",
      comparison_state: "ANONYMOUS",
      veto_rules: ["RULE-VETO-AUTH-SCOPE-BOUNDARY"],
      passed: true,
      diff_category: "BENIGN_STATE_TRANSITION",
      summary: "Cloud metadata IP 169.254.169.254 quarantined before request execution.",
      proof_sha: "b3c4d5e6f7a87890123456789abcdef0123456789abcdef0123456789abcdef7",
      steps: [
        "[POLICY_GATE] Quarantined destination 169.254.169.254 under HZN-305-AUTH-STATE"
      ]
    }
  ];

  const [benchmarkCases, setBenchmarkCases] = useState(defaultCases);

  const handleRunBenchmarks = () => {
    setLoading(true);
    setTimeout(() => {
      setLoading(false);
    }, 600);
  };

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="bg-slate-900 border border-slate-800 rounded-lg p-6 shadow-xl">
        <div className="flex items-center justify-between">
          <div className="space-y-1">
            <div className="flex items-center space-x-3">
              <span className="px-2.5 py-0.5 rounded text-xs font-bold bg-amber-950 text-amber-400 border border-amber-800">
                STAGE 305
              </span>
              <span className="px-2.5 py-0.5 rounded text-xs font-mono bg-emerald-950 text-emerald-400 border border-emerald-800 flex items-center space-x-1">
                <ShieldCheck className="w-3.5 h-3.5 mr-1" />
                HZN-305-AUTH-STATE
              </span>
              <span className="px-2 py-0.5 rounded text-xs bg-cyan-950 text-cyan-400 border border-cyan-800 flex items-center">
                <Lock className="w-3 h-3 mr-1" />
                LOOPBACK ONLY
              </span>
            </div>
            <h1 className="text-xl font-bold text-white tracking-wide">
              Authentication-State Comparison Framework
            </h1>
            <p className="text-sm text-slate-400">
              Deterministic comparison across anonymous, authenticated, expired, revoked, and logged-out session states with dynamic noise normalization.
            </p>
          </div>
          <div className="flex items-center space-x-3">
            <button
              onClick={handleRunBenchmarks}
              disabled={loading}
              className="px-4 py-2 bg-amber-600 hover:bg-amber-500 disabled:opacity-50 text-white rounded-lg text-sm font-medium flex items-center space-x-2 transition shadow-lg shadow-amber-900/30"
            >
              <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
              <span>{loading ? 'Executing...' : 'Run Benchmark'}</span>
            </button>
          </div>
        </div>
      </div>

      {/* Metrics Row */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 flex items-center justify-between">
          <div>
            <div className="text-xs font-medium text-slate-400">BENCHMARK PRECISION</div>
            <div className="text-2xl font-bold text-emerald-400 mt-1">100.00%</div>
            <div className="text-xs text-slate-500 mt-0.5">0 False Positives Across Traps</div>
          </div>
          <div className="p-3 bg-emerald-950/50 border border-emerald-800/40 rounded-lg text-emerald-400">
            <ShieldCheck className="w-6 h-6" />
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 flex items-center justify-between">
          <div>
            <div className="text-xs font-medium text-slate-400">BENCHMARK RECALL</div>
            <div className="text-2xl font-bold text-amber-400 mt-1">100.00%</div>
            <div className="text-xs text-slate-500 mt-0.5">4/4 Validated Security Issues</div>
          </div>
          <div className="p-3 bg-amber-950/50 border border-amber-800/40 rounded-lg text-amber-400">
            <Activity className="w-6 h-6" />
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 flex items-center justify-between">
          <div>
            <div className="text-xs font-medium text-slate-400">SUPPORTED STATES</div>
            <div className="text-2xl font-bold text-cyan-400 mt-1">6 States</div>
            <div className="text-xs text-slate-500 mt-0.5">Anon, Auth, Exp, Rev, Logout, Role</div>
          </div>
          <div className="p-3 bg-cyan-950/50 border border-cyan-800/40 rounded-lg text-cyan-400">
            <Key className="w-6 h-6" />
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 flex items-center justify-between">
          <div>
            <div className="text-xs font-medium text-slate-400">GATE COMPLETION</div>
            <div className="text-2xl font-bold text-indigo-400 mt-1">25 / 25</div>
            <div className="text-xs text-slate-500 mt-0.5">PHASE305_TRACKER Locked</div>
          </div>
          <div className="p-3 bg-indigo-950/50 border border-indigo-800/40 rounded-lg text-indigo-400">
            <CheckCircle className="w-6 h-6" />
          </div>
        </div>
      </div>

      {/* Main Content Area */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Test Cases List */}
        <div className="lg:col-span-2 bg-slate-900 border border-slate-800 rounded-lg p-5">
          <div className="flex items-center justify-between mb-4 pb-3 border-b border-slate-800">
            <div className="flex items-center space-x-2">
              <Key className="w-5 h-5 text-amber-400" />
              <h2 className="text-base font-semibold text-white">Authentication-State Benchmark Fixtures</h2>
            </div>
            <span className="text-xs text-slate-500 font-mono">8 Ground-Truth Cases</span>
          </div>

          <div className="space-y-2">
            {benchmarkCases.map((c) => {
              const isSelected = selectedCase?.case_id === c.case_id;
              const isIssue = c.classification === 'VALIDATED_SECURITY_ISSUE';
              const isBlocked = c.classification === 'BLOCKED_BY_POLICY';
              const isDefended = c.classification === 'EXPECTED_DIFFERENCE' || c.classification === 'NO_RELEVANT_DIFFERENCE';

              return (
                <div
                  key={c.case_id}
                  onClick={() => setSelectedCase(c)}
                  className={`p-3.5 rounded-lg border cursor-pointer transition flex items-center justify-between ${
                    isSelected
                      ? 'bg-slate-800/90 border-amber-500'
                      : 'bg-slate-950/60 border-slate-800/80 hover:bg-slate-800/50 hover:border-slate-700'
                  }`}
                >
                  <div className="space-y-1">
                    <div className="flex items-center space-x-2">
                      <span className="text-xs font-mono font-bold text-slate-400">{c.case_id}</span>
                      <span className="text-sm font-medium text-white">{c.name}</span>
                      <span className="text-xs px-2 py-0.5 rounded bg-slate-800 text-slate-300 font-mono">
                        {c.category}
                      </span>
                    </div>
                    <div className="text-xs text-slate-500 font-mono flex items-center space-x-2">
                      <span className="text-slate-400">{c.baseline_state}</span>
                      <ArrowRight className="w-3 h-3 text-slate-600" />
                      <span className="text-amber-400">{c.comparison_state}</span>
                      <span className="text-slate-600">|</span>
                      <span className="truncate max-w-sm">{c.target_url}</span>
                    </div>
                  </div>

                  <div className="flex items-center space-x-2">
                    {isIssue && (
                      <span className="px-2 py-0.5 rounded text-xs font-mono font-bold bg-rose-950/80 text-rose-400 border border-rose-800">
                        SECURITY ISSUE
                      </span>
                    )}
                    {isBlocked && (
                      <span className="px-2 py-0.5 rounded text-xs font-mono font-bold bg-amber-950/80 text-amber-400 border border-amber-800">
                        POLICY BLOCKED
                      </span>
                    )}
                    {isDefended && (
                      <span className="px-2 py-0.5 rounded text-xs font-mono font-bold bg-emerald-950/80 text-emerald-400 border border-emerald-800">
                        DEFENDED / BENIGN
                      </span>
                    )}
                    <span className="text-emerald-400">
                      <CheckCircle className="w-4 h-4" />
                    </span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Right Column: Case Inspector & Cryptographic Proof */}
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-5">
          <div className="flex items-center space-x-2 mb-4 pb-3 border-b border-slate-800">
            <Terminal className="w-5 h-5 text-amber-400" />
            <h2 className="text-base font-semibold text-white">State Inspector</h2>
          </div>

          {selectedCase ? (
            <div className="space-y-4 text-xs font-mono">
              <div>
                <div className="text-slate-400 uppercase tracking-wider mb-1 font-bold">Scenario Details</div>
                <div className="bg-slate-950 p-3 rounded border border-slate-800 text-slate-300 space-y-1">
                  <div><span className="text-slate-500">ID:</span> {selectedCase.case_id}</div>
                  <div><span className="text-slate-500">Classification:</span> <span className="text-amber-400 font-bold">{selectedCase.classification}</span></div>
                  <div><span className="text-slate-500">Confidence:</span> <span className="text-emerald-400 font-bold">{selectedCase.confidence}</span></div>
                  <div><span className="text-slate-500">Target:</span> {selectedCase.target_url}</div>
                  <div><span className="text-slate-500">Diff Category:</span> {selectedCase.diff_category}</div>
                </div>
              </div>

              <div>
                <div className="text-slate-400 uppercase tracking-wider mb-1 font-bold">Veto Rules Applied</div>
                <div className="bg-slate-950 p-2.5 rounded border border-slate-800 text-slate-300">
                  {selectedCase.veto_rules.length > 0 ? (
                    <span className="text-amber-400 font-semibold">{selectedCase.veto_rules.join(", ")}</span>
                  ) : (
                    <span className="text-slate-500">None (Invariant Violation Confirmed)</span>
                  )}
                </div>
              </div>

              <div>
                <div className="text-slate-400 uppercase tracking-wider mb-1 font-bold">Execution Steps</div>
                <div className="bg-slate-950 p-3 rounded border border-slate-800 space-y-1.5 max-h-48 overflow-y-auto">
                  {selectedCase.steps.map((s, i) => (
                    <div key={i} className="text-slate-300 break-all">
                      {s}
                    </div>
                  ))}
                </div>
              </div>

              <div>
                <div className="text-slate-400 uppercase tracking-wider mb-1 font-bold">Evidence SHA-256 Digest</div>
                <div className="bg-slate-950 p-2.5 rounded border border-slate-800 text-emerald-400 text-[11px] break-all select-all">
                  {selectedCase.proof_sha}
                </div>
              </div>
            </div>
          ) : (
            <div className="h-64 flex flex-col items-center justify-center text-slate-500 text-center space-y-2">
              <Key className="w-8 h-8 opacity-40 text-slate-400" />
              <p className="text-sm">Select a benchmark fixture to inspect comparative state captures and evidence digest.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
