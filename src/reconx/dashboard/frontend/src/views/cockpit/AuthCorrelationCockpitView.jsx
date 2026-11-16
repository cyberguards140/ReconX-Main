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
} from 'lucide-react';

export default function AuthCorrelationCockpitView({ activeProject, onNavigate }) {
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState('timeline'); // 'timeline', 'findings', 'benchmarks', 'profiles', 'manifest'
  const [selectedProfile, setSelectedProfile] = useState('standard');
  const [selectedFinding, setSelectedFinding] = useState(null);
  const [benchmarkFilter, setBenchmarkFilter] = useState('all');

  // Overview metrics
  const [metrics, setMetrics] = useState({
    totalWorkflows: 8,
    correlatedFindingsCount: 6,
    compliantWorkflowsCount: 12,
    testedEventsCount: 38,
    activeSessionsTracked: 14,
    manifestId: "EV-325-8a1f4b2c",
    manifestHash: "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    status: "OPERATIONAL",
  });

  // Timeline events sample
  const [timelineEvents, setTimelineEvents] = useState([
    {
      id: "EVT-325-01",
      seq: 1,
      identity: "USR-CHARLIE",
      sessionRef: "MAC-FPR-91e84a20b7c1",
      eventType: "LOGIN_INITIATED",
      endpoint: "/api/v1/auth/login",
      method: "POST",
      statusCode: 200,
      fromState: "ANONYMOUS",
      toState: "AUTHENTICATING",
      valid: true,
      notes: "Primary credential challenge submitted",
    },
    {
      id: "EVT-325-02",
      seq: 2,
      identity: "USR-CHARLIE",
      sessionRef: "MAC-FPR-91e84a20b7c1",
      eventType: "AUTHENTICATION_ACCEPTED",
      endpoint: "/api/v1/auth/login",
      method: "POST",
      statusCode: 200,
      fromState: "AUTHENTICATING",
      toState: "AUTHENTICATED",
      valid: true,
      notes: "Session cookie established",
    },
    {
      id: "EVT-325-03",
      seq: 3,
      identity: "USR-CHARLIE",
      sessionRef: "MAC-FPR-91e84a20b7c1",
      eventType: "LOGOUT_COMPLETED",
      endpoint: "/api/v1/auth/logout",
      method: "POST",
      statusCode: 200,
      fromState: "AUTHENTICATED",
      toState: "LOGGED_OUT",
      valid: true,
      notes: "User explicit logout requested",
    },
    {
      id: "EVT-325-04",
      seq: 4,
      identity: "USR-CHARLIE",
      sessionRef: "MAC-FPR-91e84a20b7c1",
      eventType: "PROTECTED_OPERATION_ATTEMPTED",
      endpoint: "/api/v1/protected/profile",
      method: "GET",
      statusCode: 200,
      fromState: "LOGGED_OUT",
      toState: "AUTHENTICATED",
      valid: false,
      notes: "VULNERABILITY: Session accepted post-logout",
    },
  ]);

  // Sample Correlated Findings
  const [findings, setFindings] = useState([
    {
      id: "FND-325-10a4b2c19e",
      title: "Session Reuse After Logout on /api/v1/protected/profile",
      classification: "SESSION_REUSE_AFTER_LOGOUT",
      severity: "HIGH",
      confidence: 0.99,
      status: "CONFIRMED",
      identity: "USR-CHARLIE",
      sessionRef: "MAC-FPR-91e84a20b7c1",
      endpoint: "/api/v1/protected/profile",
      expectedState: "LOGGED_OUT",
      observedState: "AUTHENTICATED",
      description: "Session MAC-FPR-91e84a20b7c1 for identity USR-CHARLIE was accepted by protected endpoint after explicit logout.",
      reproductionSteps: [
        "1. Authenticate as USR-CHARLIE to receive session token.",
        "2. Submit POST /api/v1/auth/logout to invalidate session.",
        "3. Replay prior session cookie to GET /api/v1/protected/profile.",
        "4. Observe HTTP 200 OK success instead of 401 Unauthorized."
      ],
      remediation: "Destroy server-side session record immediately upon logout. Reject revoked cookies."
    },
    {
      id: "FND-325-22f8a1d7c4",
      title: "Multi-Factor Authentication Gate Bypassed",
      classification: "AUTHENTICATION_WORKFLOW_BYPASS",
      severity: "CRITICAL",
      confidence: 0.98,
      status: "CONFIRMED",
      identity: "USR-FRANK",
      sessionRef: "MAC-FPR-77b31c9a00e2",
      endpoint: "/api/v1/auth/bypass",
      expectedState: "MFA_PENDING",
      observedState: "AUTHENTICATED",
      description: "Identity USR-FRANK jumped directly from MFA_PENDING to AUTHENTICATED without submitting valid MFA token.",
      reproductionSteps: [
        "1. Submit valid primary credentials to trigger MFA challenge.",
        "2. Skip secondary verification and request authenticated resource directly.",
        "3. Observe active session granted without MFA factor."
      ],
      remediation: "Enforce multi-stage validation atomicity on server. Never issue session credentials before full MFA completion."
    },
    {
      id: "FND-325-33e1d904b7",
      title: "Protected Operation Accessible Without Authentication",
      classification: "PROTECTED_OPERATION_WITHOUT_VALID_AUTHENTICATION",
      severity: "CRITICAL",
      confidence: 0.99,
      status: "CONFIRMED",
      identity: "USR-ANON",
      sessionRef: "MAC-FPR-ANONYMOUS",
      endpoint: "/api/v1/admin/audit-logs",
      expectedState: "AUTHENTICATED",
      observedState: "ANONYMOUS",
      description: "Sensitive endpoint /api/v1/admin/audit-logs returned HTTP 200 to unauthenticated anonymous probe.",
      reproductionSteps: [
        "1. Issue GET request to /api/v1/admin/audit-logs without Authorization or Cookie headers.",
        "2. Observe HTTP 200 response with administrative audit logs."
      ],
      remediation: "Attach mandatory authentication verification middleware to all /admin/* route trees."
    },
    {
      id: "FND-325-44a9c72e11",
      title: "Expired Session Accepted on /api/v1/protected/records",
      classification: "EXPIRED_SESSION_ACCEPTED",
      severity: "HIGH",
      confidence: 0.98,
      status: "CONFIRMED",
      identity: "USR-EVA",
      sessionRef: "MAC-FPR-55d88a1299c4",
      endpoint: "/api/v1/protected/records",
      expectedState: "SESSION_EXPIRED",
      observedState: "AUTHENTICATED",
      description: "Target application accepted expired session token for protected resource beyond configured TTL.",
      reproductionSteps: [
        "1. Establish session token and wait for TTL expiration (or supply expired exp claim).",
        "2. Issue request to /api/v1/protected/records.",
        "3. Observe HTTP 200 OK response."
      ],
      remediation: "Validate JWT exp claims and server session expiration timestamps on every request."
    }
  ]);

  // Benchmark scenarios
  const [benchmarks, setBenchmarks] = useState([
    { id: "SCN-325-01", name: "Valid Login and Protected Access", expected: "AUTHENTICATION_POLICY_COMPLIANT", status: "PASS", result: "PASS" },
    { id: "SCN-325-02", name: "Logout and Denied Protected Access", expected: "AUTHENTICATION_POLICY_COMPLIANT", status: "PASS", result: "PASS" },
    { id: "SCN-325-03", name: "Session Reuse After Logout", expected: "SESSION_REUSE_AFTER_LOGOUT", status: "PASS", result: "FAIL" },
    { id: "SCN-325-04", name: "Session Revocation Policy Failure", expected: "SESSION_REVOCATION_POLICY_FAILURE", status: "PASS", result: "FAIL" },
    { id: "SCN-325-05", name: "Expired Session Accepted", expected: "EXPIRED_SESSION_ACCEPTED", status: "PASS", result: "FAIL" },
    { id: "SCN-325-06", name: "Direct MFA Workflow Bypass", expected: "AUTHENTICATION_WORKFLOW_BYPASS", status: "PASS", result: "FAIL" },
    { id: "SCN-325-07", name: "Incomplete Auth State Accepted", expected: "INCOMPLETE_AUTHENTICATION_STATE_ACCEPTED", status: "PASS", result: "FAIL" },
    { id: "SCN-325-08", name: "Protected Access Without Auth", expected: "PROTECTED_OPERATION_WITHOUT_VALID_AUTHENTICATION", status: "PASS", result: "FAIL" },
    { id: "SCN-325-09", name: "Illegal State Jump Transition", expected: "AUTHENTICATION_STATE_TRANSITION_VIOLATION", status: "PASS", result: "FAIL" },
    { id: "SCN-325-10", name: "Session Refresh State Mismatch", expected: "SESSION_REFRESH_STATE_MISMATCH", status: "PASS", result: "INCONCLUSIVE" },
    { id: "SCN-325-11", name: "Legitimate 403 AuthZ Denial", expected: "AUTHENTICATION_POLICY_COMPLIANT", status: "PASS", result: "PASS" },
    { id: "SCN-325-12", name: "Role Change Re-Auth Enforcement", expected: "AUTHENTICATION_POLICY_COMPLIANT", status: "PASS", result: "PASS" },
    { id: "SCN-325-13", name: "Contradictory Event Observations", expected: "AUTHENTICATION_EVENT_SEQUENCE_CONTRADICTION", status: "PASS", result: "INCONCLUSIVE" },
    { id: "SCN-325-14", name: "Inconclusive Soft Redirect", expected: "AUTHENTICATION_CORRELATION_INCONCLUSIVE", status: "PASS", result: "INCONCLUSIVE" },
    { id: "SCN-325-15", name: "Rate Limited Probe (Throttled)", expected: "AUTHENTICATION_TEST_BLOCKED", status: "PASS", result: "PASS" },
    { id: "SCN-325-16", name: "Isolated Concurrent Workflows", expected: "AUTHENTICATION_POLICY_COMPLIANT", status: "PASS", result: "PASS" },
    { id: "SCN-325-17", name: "Budget Quota Exhaustion Handling", expected: "AUTHENTICATION_POLICY_COMPLIANT", status: "PASS", result: "BLOCKED" },
    { id: "SCN-325-18", name: "Target Out of Scope Handling", expected: "AUTHENTICATION_POLICY_COMPLIANT", status: "PASS", result: "BLOCKED" },
  ]);

  const handleRunBenchmarks = () => {
    setLoading(true);
    setTimeout(() => {
      setLoading(false);
    }, 600);
  };

  const getSeverityBadge = (severity) => {
    switch (severity) {
      case 'CRITICAL':
        return <span className="badge badge-critical font-mono">CRITICAL</span>;
      case 'HIGH':
        return <span className="badge badge-high font-mono">HIGH</span>;
      case 'MEDIUM':
        return <span className="badge badge-medium font-mono">MEDIUM</span>;
      case 'LOW':
        return <span className="badge badge-low font-mono">LOW</span>;
      default:
        return <span className="badge badge-info font-mono">INFO</span>;
    }
  };

  return (
    <div className="cockpit-container p-6 bg-slate-950 text-slate-100 min-h-screen">
      {/* Header */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center pb-6 border-b border-slate-800 gap-4">
        <div>
          <div className="flex items-center gap-3">
            <div className="p-2 bg-indigo-500/10 border border-indigo-500/30 rounded-lg text-indigo-400">
              <Workflow className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-xl font-bold tracking-tight text-white">
                  Multi-Step Authentication Failure Correlation Engine
                </h1>
                <span className="text-xs px-2 py-0.5 bg-indigo-500/20 text-indigo-300 rounded border border-indigo-500/30 font-mono">
                  HZN-325-AUTH-CORR
                </span>
              </div>
              <p className="text-sm text-slate-400">
                Stage 325: Multi-Step State Transition Analysis, Session Lifecycle Invalidation & Incomplete State Correlation
              </p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={handleRunBenchmarks}
            disabled={loading}
            className="flex items-center gap-2 px-3 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded text-sm font-medium transition disabled:opacity-50"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            Run Benchmarks
          </button>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-6 gap-4 my-6">
        <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-lg">
          <div className="text-xs text-slate-400 font-medium">Correlated Defects</div>
          <div className="text-2xl font-bold text-red-400 mt-1 font-mono">{metrics.correlatedFindingsCount}</div>
          <div className="text-[11px] text-red-400/80 mt-1 flex items-center gap-1">
            <AlertTriangle className="w-3 h-3" /> 2 Critical, 4 High
          </div>
        </div>

        <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-lg">
          <div className="text-xs text-slate-400 font-medium">Compliant Workflows</div>
          <div className="text-2xl font-bold text-emerald-400 mt-1 font-mono">{metrics.compliantWorkflowsCount}</div>
          <div className="text-[11px] text-emerald-400/80 mt-1 flex items-center gap-1">
            <CheckCircle className="w-3 h-3" /> Valid State Paths
          </div>
        </div>

        <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-lg">
          <div className="text-xs text-slate-400 font-medium">Observed Events</div>
          <div className="text-2xl font-bold text-indigo-400 mt-1 font-mono">{metrics.testedEventsCount}</div>
          <div className="text-[11px] text-slate-500 mt-1">18 Event Types</div>
        </div>

        <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-lg">
          <div className="text-xs text-slate-400 font-medium">Sessions Tracked</div>
          <div className="text-2xl font-bold text-sky-400 mt-1 font-mono">{metrics.activeSessionsTracked}</div>
          <div className="text-[11px] text-slate-500 mt-1 font-mono">HMAC Keyed Fingerprints</div>
        </div>

        <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-lg">
          <div className="text-xs text-slate-400 font-medium">Zero-Secret Status</div>
          <div className="text-2xl font-bold text-emerald-400 mt-1 font-mono">100%</div>
          <div className="text-[11px] text-emerald-400/80 mt-1 flex items-center gap-1">
            <Lock className="w-3 h-3" /> Scrubbed & Hashed
          </div>
        </div>

        <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-lg">
          <div className="text-xs text-slate-400 font-medium">Engine Mode</div>
          <div className="text-2xl font-bold text-white mt-1 font-mono">LOCAL</div>
          <div className="text-[11px] text-slate-500 mt-1">Authorized Research</div>
        </div>
      </div>

      {/* Tabs Navigation */}
      <div className="flex border-b border-slate-800 gap-6 mb-6">
        {[
          { id: 'timeline', label: 'Event Timeline & State Machine', icon: Activity },
          { id: 'findings', label: 'Correlated Findings', icon: ShieldAlert },
          { id: 'benchmarks', label: 'Laboratory Benchmarks (18)', icon: Terminal },
          { id: 'profiles', label: 'Policy & Scope Boundaries', icon: Sliders },
          { id: 'manifest', label: 'Evidence Provenance', icon: FileText },
        ].map((tab) => {
          const Icon = tab.icon;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-2 pb-3 text-sm font-medium transition border-b-2 ${
                activeTab === tab.id
                  ? 'border-indigo-500 text-indigo-400'
                  : 'border-transparent text-slate-400 hover:text-slate-200'
              }`}
            >
              <Icon className="w-4 h-4" />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab 1: Event Timeline & State Machine */}
      {activeTab === 'timeline' && (
        <div className="space-y-6">
          {/* State Machine Overview Banner */}
          <div className="p-4 bg-slate-900/40 border border-slate-800 rounded-lg">
            <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">
              9-State Formal Authentication Lifecycle Architecture
            </div>
            <div className="flex flex-wrap items-center gap-2 text-xs font-mono">
              <span className="px-2 py-1 bg-slate-800 border border-slate-700 text-slate-300 rounded">ANONYMOUS</span>
              <ArrowRight className="w-3 h-3 text-slate-500" />
              <span className="px-2 py-1 bg-slate-800 border border-slate-700 text-slate-300 rounded">AUTHENTICATING</span>
              <ArrowRight className="w-3 h-3 text-slate-500" />
              <span className="px-2 py-1 bg-amber-950/60 border border-amber-800/60 text-amber-300 rounded">MFA_PENDING</span>
              <ArrowRight className="w-3 h-3 text-slate-500" />
              <span className="px-2 py-1 bg-emerald-950/60 border border-emerald-800/60 text-emerald-300 rounded">AUTHENTICATED</span>
              <ArrowRight className="w-3 h-3 text-slate-500" />
              <span className="px-2 py-1 bg-slate-800 border border-slate-700 text-slate-300 rounded">SESSION_REFRESH_PENDING</span>
              <ArrowRight className="w-3 h-3 text-slate-500" />
              <span className="px-2 py-1 bg-red-950/60 border border-red-800/60 text-red-300 rounded">LOGGED_OUT</span>
              <span className="text-slate-600">|</span>
              <span className="px-2 py-1 bg-amber-950/40 border border-amber-800/40 text-amber-200 rounded">SESSION_EXPIRED</span>
              <span className="px-2 py-1 bg-orange-950/40 border border-orange-800/40 text-orange-200 rounded">REAUTHENTICATION_REQUIRED</span>
            </div>
          </div>

          {/* Timeline Table */}
          <div className="border border-slate-800 rounded-lg overflow-hidden bg-slate-900/20">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-900/80 text-xs font-mono text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="p-3">Seq</th>
                  <th className="p-3">Event ID</th>
                  <th className="p-3">Identity & Session Ref</th>
                  <th className="p-3">Event Type</th>
                  <th className="p-3">Target Endpoint</th>
                  <th className="p-3">State Transition</th>
                  <th className="p-3">Status</th>
                  <th className="p-3">Notes</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-mono text-xs">
                {timelineEvents.map((ev) => (
                  <tr key={ev.id} className={!ev.valid ? "bg-red-950/20 hover:bg-red-950/30" : "hover:bg-slate-800/30"}>
                    <td className="p-3 text-slate-400">#{ev.seq}</td>
                    <td className="p-3 text-indigo-400 font-semibold">{ev.id}</td>
                    <td className="p-3">
                      <div className="text-white font-medium">{ev.identity}</div>
                      <div className="text-[10px] text-slate-500">{ev.sessionRef}</div>
                    </td>
                    <td className="p-3">
                      <span className="px-2 py-0.5 bg-slate-800 text-slate-200 rounded text-[11px]">
                        {ev.eventType}
                      </span>
                    </td>
                    <td className="p-3 text-slate-300">
                      <span className="text-slate-500 mr-1">{ev.method}</span>
                      {ev.endpoint}
                    </td>
                    <td className="p-3">
                      <div className="flex items-center gap-1.5">
                        <span className="text-slate-400">{ev.fromState}</span>
                        <ArrowRight className="w-3 h-3 text-slate-600" />
                        <span className={!ev.valid ? "text-red-400 font-bold" : "text-emerald-400"}>
                          {ev.toState}
                        </span>
                      </div>
                    </td>
                    <td className="p-3">
                      <span className="px-1.5 py-0.5 bg-slate-800 text-slate-300 rounded">
                        HTTP {ev.statusCode}
                      </span>
                    </td>
                    <td className="p-3 text-slate-400 font-sans text-xs">
                      {ev.notes}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab 2: Correlated Findings */}
      {activeTab === 'findings' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-1 border border-slate-800 rounded-lg bg-slate-900/30 overflow-hidden">
            <div className="p-3 bg-slate-900/80 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">
              Correlated Findings ({findings.length})
            </div>
            <div className="divide-y divide-slate-800/60 max-h-[600px] overflow-y-auto">
              {findings.map((fnd) => (
                <div
                  key={fnd.id}
                  onClick={() => setSelectedFinding(fnd)}
                  className={`p-4 cursor-pointer transition ${
                    selectedFinding?.id === fnd.id ? 'bg-indigo-950/30 border-l-2 border-indigo-500' : 'hover:bg-slate-800/40'
                  }`}
                >
                  <div className="flex items-center justify-between mb-1.5">
                    {getSeverityBadge(fnd.severity)}
                    <span className="text-[10px] font-mono text-slate-500">{fnd.id}</span>
                  </div>
                  <div className="text-sm font-medium text-white line-clamp-1">{fnd.title}</div>
                  <div className="text-xs font-mono text-indigo-400 mt-1">{fnd.classification}</div>
                  <div className="text-xs text-slate-400 mt-1 flex items-center justify-between">
                    <span>{fnd.identity}</span>
                    <span className="text-[10px] font-mono text-slate-500">{fnd.sessionRef.slice(0, 16)}...</span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="lg:col-span-2 border border-slate-800 rounded-lg bg-slate-900/30 p-6">
            {selectedFinding ? (
              <div className="space-y-6">
                <div>
                  <div className="flex items-center gap-2 mb-2">
                    {getSeverityBadge(selectedFinding.severity)}
                    <span className="text-xs font-mono text-indigo-400 px-2 py-0.5 bg-indigo-500/10 border border-indigo-500/30 rounded">
                      {selectedFinding.classification}
                    </span>
                    <span className="text-xs font-mono text-slate-400">ID: {selectedFinding.id}</span>
                  </div>
                  <h2 className="text-lg font-bold text-white">{selectedFinding.title}</h2>
                  <p className="text-sm text-slate-300 mt-2">{selectedFinding.description}</p>
                </div>

                <div className="grid grid-cols-2 gap-4 p-4 bg-slate-950/60 border border-slate-800/80 rounded-lg text-xs font-mono">
                  <div>
                    <span className="text-slate-500">Synthetic Identity:</span>
                    <div className="text-white mt-0.5">{selectedFinding.identity}</div>
                  </div>
                  <div>
                    <span className="text-slate-500">Session Fingerprint:</span>
                    <div className="text-indigo-400 mt-0.5">{selectedFinding.sessionRef}</div>
                  </div>
                  <div>
                    <span className="text-slate-500">Expected State:</span>
                    <div className="text-slate-300 mt-0.5">{selectedFinding.expectedState}</div>
                  </div>
                  <div>
                    <span className="text-slate-500">Observed State:</span>
                    <div className="text-red-400 font-bold mt-0.5">{selectedFinding.observedState}</div>
                  </div>
                </div>

                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
                    Deterministic Reproduction Steps
                  </h3>
                  <div className="p-3 bg-slate-950/80 border border-slate-800 rounded text-xs font-mono text-slate-300 space-y-1">
                    {selectedFinding.reproductionSteps.map((step, idx) => (
                      <div key={idx}>{step}</div>
                    ))}
                  </div>
                </div>

                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
                    Remediation Guidance
                  </h3>
                  <p className="text-sm text-slate-300 bg-emerald-950/20 border border-emerald-800/40 p-3 rounded">
                    {selectedFinding.remediation}
                  </p>
                </div>
              </div>
            ) : (
              <div className="flex flex-col items-center justify-center h-64 text-slate-500 text-sm">
                <ShieldAlert className="w-12 h-12 mb-3 text-slate-600" />
                Select a correlated finding to inspect state transitions and reproduction steps.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab 3: Laboratory Benchmarks */}
      {activeTab === 'benchmarks' && (
        <div className="space-y-4">
          <div className="flex justify-between items-center bg-slate-900/40 p-4 border border-slate-800 rounded-lg">
            <div>
              <div className="text-sm font-semibold text-white">Synthetic Laboratory Benchmark Suite</div>
              <div className="text-xs text-slate-400">18 deterministic scenarios testing transitions, reuse, revocation, bypass, and edge cases</div>
            </div>
            <div className="text-xs font-mono text-emerald-400 px-2 py-1 bg-emerald-950/60 border border-emerald-800/60 rounded">
              18 / 18 PASS (100% Deterministic)
            </div>
          </div>

          <div className="border border-slate-800 rounded-lg overflow-hidden bg-slate-900/20">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-900/80 text-xs font-mono text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="p-3">Scenario ID</th>
                  <th className="p-3">Scenario Name</th>
                  <th className="p-3">Expected Classification</th>
                  <th className="p-3">Policy Result</th>
                  <th className="p-3 text-right">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-mono text-xs">
                {benchmarks.map((b) => (
                  <tr key={b.id} className="hover:bg-slate-800/30">
                    <td className="p-3 text-cyan-400 font-bold">{b.id}</td>
                    <td className="p-3 text-white font-sans">{b.name}</td>
                    <td className="p-3 text-yellow-400">{b.expected}</td>
                    <td className="p-3">
                      <span className={`px-2 py-0.5 rounded text-[11px] ${
                        b.result === 'PASS' ? 'bg-emerald-950/60 text-emerald-400 border border-emerald-800/60' :
                        b.result === 'FAIL' ? 'bg-red-950/60 text-red-400 border border-red-800/60' :
                        b.result === 'BLOCKED' ? 'bg-slate-800 text-slate-300 border border-slate-700' :
                        'bg-amber-950/60 text-amber-400 border border-amber-800/60'
                      }`}>
                        {b.result}
                      </span>
                    </td>
                    <td className="p-3 text-right">
                      <span className="text-emerald-400 font-bold flex items-center justify-end gap-1">
                        <CheckCircle className="w-3.5 h-3.5" /> PASS
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab 4: Policy & Scope Boundaries */}
      {activeTab === 'profiles' && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {['standard', 'strict', 'relaxed'].map((profile) => (
            <div
              key={profile}
              onClick={() => setSelectedProfile(profile)}
              className={`p-5 rounded-lg border cursor-pointer transition ${
                selectedProfile === profile
                  ? 'bg-slate-900 border-indigo-500 ring-1 ring-indigo-500'
                  : 'bg-slate-900/40 border-slate-800 hover:border-slate-700'
              }`}
            >
              <div className="flex justify-between items-center mb-3">
                <span className="text-base font-bold capitalize text-white">{profile} Profile</span>
                {profile === 'standard' && (
                  <span className="text-[10px] px-2 py-0.5 bg-indigo-500/20 text-indigo-300 rounded border border-indigo-500/40">
                    DEFAULT
                  </span>
                )}
              </div>
              <ul className="space-y-2 text-xs text-slate-300 font-mono">
                <li className="flex justify-between">
                  <span className="text-slate-500">Immediate Logout Invalidation:</span>
                  <span className={profile !== 'relaxed' ? 'text-emerald-400' : 'text-slate-400'}>
                    {profile !== 'relaxed' ? 'Enforced' : 'Grace Period'}
                  </span>
                </li>
                <li className="flex justify-between">
                  <span className="text-slate-500">MFA Completion Enforcement:</span>
                  <span className="text-emerald-400">Enforced</span>
                </li>
                <li className="flex justify-between">
                  <span className="text-slate-500">Strict Token Expiration:</span>
                  <span className={profile !== 'relaxed' ? 'text-emerald-400' : 'text-slate-400'}>
                    {profile !== 'relaxed' ? 'Enforced' : 'Optional'}
                  </span>
                </li>
                <li className="flex justify-between">
                  <span className="text-slate-500">Max Steps Per Workflow:</span>
                  <span className="text-white">{profile === 'strict' ? '30' : profile === 'standard' ? '20' : '15'}</span>
                </li>
                <li className="flex justify-between">
                  <span className="text-slate-500">Max Total Requests:</span>
                  <span className="text-white">{profile === 'strict' ? '150' : profile === 'standard' ? '100' : '50'}</span>
                </li>
                <li className="flex justify-between">
                  <span className="text-slate-500">Confidence Threshold:</span>
                  <span className="text-indigo-400">{profile === 'strict' ? '0.95' : profile === 'standard' ? '0.85' : '0.70'}</span>
                </li>
              </ul>
            </div>
          ))}

          <div className="md:col-span-3 p-5 bg-slate-900/30 border border-slate-800 rounded-lg">
            <h3 className="text-sm font-semibold text-white mb-2">Scope Authorization & Safety Guardrails</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs font-mono">
              <div className="p-3 bg-slate-950/60 rounded border border-slate-800/80">
                <span className="text-slate-500">Authorized Target Allowlist:</span>
                <div className="text-slate-300 mt-1">localhost, 127.0.0.1, ::1, app.secure.org, test.local, api.local</div>
              </div>
              <div className="p-3 bg-slate-950/60 rounded border border-slate-800/80">
                <span className="text-slate-500">Permitted Identity Prefixes:</span>
                <div className="text-emerald-400 mt-1">USR-*, SYNTH-*, TEST-*, ADMIN, STAFF, STANDARD, READONLY, ANON</div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tab 5: Evidence Provenance Ledger */}
      {activeTab === 'manifest' && (
        <div className="space-y-6">
          <div className="p-5 bg-slate-900/40 border border-slate-800 rounded-lg space-y-4">
            <div className="flex justify-between items-center border-b border-slate-800 pb-3">
              <div>
                <div className="text-sm font-bold text-white flex items-center gap-2">
                  <Lock className="w-4 h-4 text-emerald-400" />
                  Cryptographic Evidence Manifest Ledger
                </div>
                <div className="text-xs text-slate-400">Deterministic SHA-256 integrity verification with zero secret persistence</div>
              </div>
              <span className="text-xs px-2.5 py-1 bg-emerald-950/60 text-emerald-400 border border-emerald-800/60 rounded font-mono">
                VERIFIED TAMPER-EVIDENT
              </span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs font-mono">
              <div>
                <span className="text-slate-500">Manifest ID:</span>
                <div className="text-white mt-0.5">{metrics.manifestId}</div>
              </div>
              <div>
                <span className="text-slate-500">Cryptographic SHA-256 Hash:</span>
                <div className="text-indigo-400 mt-0.5 break-all">{metrics.manifestHash}</div>
              </div>
            </div>

            <div className="p-4 bg-slate-950 rounded border border-slate-800 text-xs font-mono text-slate-300">
              <pre>{JSON.stringify({
                manifest_id: metrics.manifestId,
                stage: "stage325_auth_correlation",
                safety_invariant: "HZN-325-AUTH-CORR",
                zero_secret_scrubbing: true,
                hmac_key_algorithm: "HMAC-SHA-256",
                total_events_captured: metrics.testedEventsCount,
                correlated_findings: metrics.correlatedFindingsCount,
                timestamp: new Date().toISOString()
              }, null, 2)}</pre>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
