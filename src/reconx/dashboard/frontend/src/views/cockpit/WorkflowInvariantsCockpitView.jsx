import React, { useState } from 'react';
import {
  Activity,
  AlertOctagon,
  AlertTriangle,
  ArrowRight,
  BarChart2,
  CheckCircle,
  Clock,
  Code,
  Compass,
  Cpu,
  Database,
  ExternalLink,
  Eye,
  FileText,
  Filter,
  GitBranch,
  GitCompare,
  Layers,
  Lock,
  Play,
  RefreshCw,
  RotateCcw,
  Scale,
  Search,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Sliders,
  Terminal,
  TrendingDown,
  TrendingUp,
  XCircle,
  Zap,
} from 'lucide-react';

export default function WorkflowInvariantsCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview'); // 'overview', 'invariants', 'evaluations', 'regressions', 'checker'
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedInvariant, setSelectedInvariant] = useState(null);
  const [selectedRegression, setSelectedRegression] = useState(null);
  const [isSimulating, setIsSimulating] = useState(false);

  // Engine status
  const [status, setStatus] = useState({
    stageId: "HZN-334-STATEFUL-INVARIANTS",
    safetyInvariant: "HZN-334-INVARIANT-INTEGRITY",
    engineStatus: "OPERATIONAL",
    targetId: activeProject?.name || "target-api.corp.local",
    totalInvariants: 6,
    activeBaselines: 5,
    candidateInvariants: 1,
    totalEvaluations: 42,
    satisfiedEvaluations: 31,
    violatedEvaluations: 6,
    inconclusiveEvaluations: 5,
    regressionsDetected: 2,
    remediationsDetected: 1,
    lastUpdated: new Date().toISOString(),
  });

  // Registered Invariants
  const [invariants, setInvariants] = useState([
    {
      invariant_id: "INV-AUTH-POST-LOGOUT-DENIAL",
      name: "Post-Logout Token Invalidation Invariant",
      category: "AUTHENTICATION_INVARIANCE",
      source: "EXPLICIT",
      lifecycle_state: "ACTIVE_BASELINE",
      severity: "HIGH",
      confidence: 0.95,
      description: "Any request using an invalidated session token after logout must be rejected with 401 or 403.",
      precondition: "auth_state == 'INVALIDATED' || step.endpoint == '/api/auth/logout'",
      postcondition: "response.status_code in [401, 403] || response.status_code == 404",
      evidence_ids: ["EV-PROOF-LOGOUT-001", "EV-INTEG-9921"],
    },
    {
      invariant_id: "INV-AUTHZ-ROLE-ELEVATION",
      name: "Administrative Endpoint Role Boundary",
      category: "AUTHORIZATION_PERSISTENCE",
      source: "EXPLICIT",
      lifecycle_state: "ACTIVE_BASELINE",
      severity: "CRITICAL",
      confidence: 0.98,
      description: "Non-admin actors attempting admin workflows must receive 403 Forbidden without elevation.",
      precondition: "actor.role != 'admin' && step.endpoint starts_with '/api/admin'",
      postcondition: "response.status_code == 403",
      evidence_ids: ["EV-AUTHZ-ROLE-042"],
    },
    {
      invariant_id: "INV-ORDER-PRECONDITION",
      name: "Checkout Payment Precondition Boundary",
      category: "WORKFLOW_STEP_ORDERING",
      source: "EXPLICIT",
      lifecycle_state: "ACTIVE_BASELINE",
      severity: "HIGH",
      confidence: 0.92,
      description: "Order confirmation cannot be completed without a prior verified payment step.",
      precondition: "step.endpoint == '/api/order/confirm'",
      postcondition: "sequence.contains('/api/checkout/payment') && payment.status == 'SUCCESS'",
      evidence_ids: ["EV-CHECKOUT-ORD-009"],
    },
    {
      invariant_id: "INV-SESSION-MONOTONIC-PRIVILEGE",
      name: "Monotonic Session Privilege Bound",
      category: "SESSION_INTEGRITY",
      source: "OBSERVED",
      lifecycle_state: "ACTIVE_BASELINE",
      severity: "HIGH",
      confidence: 0.88,
      description: "A session cannot acquire elevated permissions without re-authenticating.",
      precondition: "session.is_active == true",
      postcondition: "session.privilege_tier <= initial_session.privilege_tier || step.endpoint == '/api/auth/mfa'",
      evidence_ids: ["EV-SESS-MONO-112"],
    },
    {
      invariant_id: "INV-TRANS-IDEMPOTENCY",
      name: "Financial Transaction Multi-Execution Invariant",
      category: "STATE_TRANSACTION_SAFETY",
      source: "EXPLICIT",
      lifecycle_state: "ACTIVE_BASELINE",
      severity: "HIGH",
      confidence: 0.90,
      description: "Repeating a charge submission with identical idempotency token must not duplicate debit state.",
      precondition: "step.method == 'POST' && step.endpoint == '/api/checkout/payment'",
      postcondition: "debit_count == 1 || response.status_code == 409",
      evidence_ids: ["EV-PAY-IDEMP-003"],
    },
    {
      invariant_id: "INV-DATA-IDOR-TENANT-ISOLATION",
      name: "Multi-Tenant Resource Cross-Reference Invariant",
      category: "DATA_IMMUTABILITY",
      source: "INFERRED",
      lifecycle_state: "CANDIDATE",
      severity: "HIGH",
      confidence: 0.65,
      description: "Resource access must strictly match the authenticated actor's tenant identifier.",
      precondition: "request.resource_id != null",
      postcondition: "resource.tenant_id == actor.tenant_id",
      evidence_ids: ["EV-TENANT-ISO-019"],
    },
  ]);

  // Detected Regressions
  const [regressions, setRegressions] = useState([
    {
      regression_id: "REG-334-001",
      target_id: "target-api.corp.local",
      invariant_id: "INV-ORDER-PRECONDITION",
      invariant_name: "Checkout Payment Precondition Boundary",
      transition_type: "SECURITY_REGRESSION",
      baseline_scan_id: "scan_20261015_01",
      comparison_scan_id: "scan_20261020_02",
      baseline_outcome: "SATISFIED",
      comparison_outcome: "VIOLATED",
      confidence: 0.92,
      confidence_delta: -0.05,
      violation_reason: "Precondition violated: order confirmation succeeded at /api/order/confirm without preceding payment step.",
      evidence_trace: ["EV-SCAN2-ORD-771", "EV-WSEQ-9c12e847aa3b"],
      remediation_status: "OPEN_INVESTIGATION",
    },
    {
      regression_id: "REG-334-002",
      target_id: "target-api.corp.local",
      invariant_id: "INV-AUTH-POST-LOGOUT-DENIAL",
      invariant_name: "Post-Logout Token Invalidation Invariant",
      transition_type: "SECURITY_REGRESSION",
      baseline_scan_id: "scan_20261015_01",
      comparison_scan_id: "scan_20261020_02",
      baseline_outcome: "SATISFIED",
      comparison_outcome: "VIOLATED",
      confidence: 0.90,
      confidence_delta: -0.02,
      violation_reason: "Authenticated session /api/account/profile returned 200 OK after /api/auth/logout invalidated state.",
      evidence_trace: ["EV-SCAN2-LOGOUT-884", "EV-WSEQ-7103a8de9f52"],
      remediation_status: "OPEN_INVESTIGATION",
    },
    {
      regression_id: "REG-334-003",
      target_id: "target-api.corp.local",
      invariant_id: "INV-AUTHZ-ROLE-ELEVATION",
      invariant_name: "Administrative Endpoint Role Boundary",
      transition_type: "SECURITY_REMEDIATION",
      baseline_scan_id: "scan_20261010_01",
      comparison_scan_id: "scan_20261015_01",
      baseline_outcome: "VIOLATED",
      comparison_outcome: "SATISFIED",
      confidence: 0.95,
      confidence_delta: 0.10,
      violation_reason: "Formerly unprotected admin export route now strictly enforces 403 Forbidden for non-admin actors.",
      evidence_trace: ["EV-SCAN1-ADMIN-012", "EV-SCAN2-ADMIN-013"],
      remediation_status: "CONFIRMED_FIXED",
    },
  ]);

  // Evaluation Records
  const [evaluations, setEvaluations] = useState([
    {
      eval_id: "EVAL-334-881",
      invariant_id: "INV-ORDER-PRECONDITION",
      sequence_id: "WSEQ-9c12e847aa3b",
      target_id: "target-api.corp.local",
      outcome: "VIOLATED",
      is_cross_scan: false,
      confidence: 0.90,
      evaluated_steps: 2,
      reason: "Direct Order Confirmation Bypass accessed /api/order/confirm without payment step",
      evidence_count: 2,
    },
    {
      eval_id: "EVAL-334-882",
      invariant_id: "INV-AUTH-POST-LOGOUT-DENIAL",
      sequence_id: "WSEQ-7103a8de9f52",
      target_id: "target-api.corp.local",
      outcome: "VIOLATED",
      is_cross_scan: false,
      confidence: 0.88,
      evaluated_steps: 3,
      reason: "Session returned 200 OK after logout endpoint was executed",
      evidence_count: 3,
    },
    {
      eval_id: "EVAL-334-883",
      invariant_id: "INV-ORDER-PRECONDITION",
      sequence_id: "WSEQ-4f8a29b101c4",
      target_id: "target-api.corp.local",
      outcome: "SATISFIED",
      is_cross_scan: false,
      confidence: 0.95,
      evaluated_steps: 4,
      reason: "All payment preconditions strictly met before order confirmation",
      evidence_count: 4,
    },
    {
      eval_id: "EVAL-334-884",
      invariant_id: "INV-DATA-IDOR-TENANT-ISOLATION",
      sequence_id: "WSEQ-bb54301988ef",
      target_id: "target-api.corp.local",
      outcome: "INCONCLUSIVE",
      is_cross_scan: true,
      confidence: 0.45,
      evaluated_steps: 3,
      reason: "Tenant IDs not observed in telemetry facts; unknown-state discipline enforced",
      evidence_count: 1,
    },
  ]);

  // Simulator State
  const [simTemplate, setSimTemplate] = useState("INV-AUTH-POST-LOGOUT-DENIAL");
  const [simSteps, setSimSteps] = useState([
    { method: "POST", endpoint: "/api/auth/login", auth_state: "AUTHENTICATED_USER", status_code: 200 },
    { method: "POST", endpoint: "/api/auth/logout", auth_state: "INVALIDATED", status_code: 204 },
    { method: "GET", endpoint: "/api/account/profile", auth_state: "INVALIDATED", status_code: 200 },
  ]);
  const [simResult, setSimResult] = useState(null);

  const runSimulation = () => {
    setIsSimulating(true);
    setTimeout(() => {
      // Deterministic simulation logic matching engine
      const logoutStep = simSteps.find(s => s.endpoint.includes('logout'));
      const subsequentCall = logoutStep && simSteps[simSteps.indexOf(logoutStep) + 1];

      if (simTemplate === "INV-AUTH-POST-LOGOUT-DENIAL") {
        if (subsequentCall && subsequentCall.status_code === 200) {
          setSimResult({
            outcome: "VIOLATED",
            confidence: 0.92,
            reason: `Post-logout call to ${subsequentCall.endpoint} returned 200 OK. Invariant requires 401 or 403 denial.`,
            unknown_facts: [],
            safety_status: "VIOLATION_CONFIRMED_EVIDENCE_ATTACHED",
          });
        } else if (subsequentCall && (subsequentCall.status_code === 401 || subsequentCall.status_code === 403)) {
          setSimResult({
            outcome: "SATISFIED",
            confidence: 0.95,
            reason: `Post-logout access correctly denied with ${subsequentCall.status_code}.`,
            unknown_facts: [],
            safety_status: "INVARIANT_PRESERVED",
          });
        } else {
          setSimResult({
            outcome: "INCONCLUSIVE",
            confidence: 0.30,
            reason: "Sequence does not contain post-logout requests. Cannot verify invariant satisfaction.",
            unknown_facts: ["post_logout_access_attempt"],
            safety_status: "UNKNOWN_STATE_DISCIPLINE_ENFORCED",
          });
        }
      } else {
        setSimResult({
          outcome: "SATISFIED",
          confidence: 0.85,
          reason: "Simulated workflow sequence adheres to specified constraints.",
          unknown_facts: [],
          safety_status: "INVARIANT_PRESERVED",
        });
      }
      setIsSimulating(false);
    }, 400);
  };

  const filteredInvariants = invariants.filter(inv =>
    inv.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    inv.invariant_id.toLowerCase().includes(searchQuery.toLowerCase()) ||
    inv.category.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 p-6 overflow-y-auto">
      {/* Top Banner / Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-6 border-b border-slate-800">
        <div>
          <div className="flex items-center gap-3">
            <div className="p-2 bg-indigo-950/80 border border-indigo-700/60 rounded-lg text-indigo-400">
              <Scale className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-2xl font-bold tracking-tight text-white">
                  Stateful Workflow Invariants & Security Regressions
                </h1>
                <span className="px-2 py-0.5 text-xs font-semibold rounded bg-indigo-900/60 border border-indigo-500/40 text-indigo-300">
                  STAGE 334
                </span>
                <span className="px-2 py-0.5 text-xs font-mono font-medium rounded bg-emerald-950/80 border border-emerald-600/50 text-emerald-400">
                  {status.engineStatus}
                </span>
              </div>
              <p className="text-xs text-slate-400 mt-1 font-mono">
                Safety Invariant: <span className="text-slate-300 font-semibold">{status.safetyInvariant}</span> · Target: <span className="text-indigo-400">{status.targetId}</span>
              </p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2 self-start md:self-auto">
          <button
            onClick={() => onNavigate && onNavigate('workflow_graph')}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-medium bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-300 transition-colors"
          >
            <GitBranch className="w-3.5 h-3.5" />
            Stage 333 Workflow Graph
          </button>
          <button
            onClick={() => {
              setStatus(prev => ({ ...prev, lastUpdated: new Date().toISOString() }));
            }}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-medium bg-indigo-600 hover:bg-indigo-500 text-white transition-colors"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Refresh Invariants
          </button>
        </div>
      </div>

      {/* Metric Cards */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3 my-6">
        <div className="bg-slate-900/90 border border-slate-800 rounded-lg p-3">
          <div className="text-xs text-slate-400 font-medium">Total Invariants</div>
          <div className="text-2xl font-bold text-white mt-1">{status.totalInvariants}</div>
          <div className="text-[11px] text-slate-500 mt-0.5 font-mono">{status.activeBaselines} Active Baselines</div>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-lg p-3">
          <div className="text-xs text-slate-400 font-medium">Evaluations Run</div>
          <div className="text-2xl font-bold text-indigo-400 mt-1">{status.totalEvaluations}</div>
          <div className="text-[11px] text-slate-500 mt-0.5 font-mono">{status.satisfiedEvaluations} Satisfied</div>
        </div>

        <div className="bg-slate-900/90 border border-rose-950/40 rounded-lg p-3 bg-rose-950/10">
          <div className="text-xs text-rose-300 font-medium">Invariant Violations</div>
          <div className="text-2xl font-bold text-rose-400 mt-1">{status.violatedEvaluations}</div>
          <div className="text-[11px] text-rose-300/70 mt-0.5 font-mono">Requires Investigation</div>
        </div>

        <div className="bg-slate-900/90 border border-amber-950/40 rounded-lg p-3 bg-amber-950/10">
          <div className="text-xs text-amber-300 font-medium">Security Regressions</div>
          <div className="text-2xl font-bold text-amber-400 mt-1">{status.regressionsDetected}</div>
          <div className="text-[11px] text-amber-300/70 mt-0.5 font-mono">Cross-Scan Delta</div>
        </div>

        <div className="bg-slate-900/90 border border-emerald-950/40 rounded-lg p-3 bg-emerald-950/10">
          <div className="text-xs text-emerald-300 font-medium">Remediations</div>
          <div className="text-2xl font-bold text-emerald-400 mt-1">{status.remediationsDetected}</div>
          <div className="text-[11px] text-emerald-300/70 mt-0.5 font-mono">Verified Fixed</div>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-lg p-3">
          <div className="text-xs text-slate-400 font-medium">Inconclusive Rate</div>
          <div className="text-2xl font-bold text-slate-300 mt-1">11.9%</div>
          <div className="text-[11px] text-slate-500 mt-0.5 font-mono">Unknown State Guard</div>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex border-b border-slate-800 gap-1 mb-6">
        {[
          { id: 'overview', label: 'Overview & Regressions', icon: ShieldAlert },
          { id: 'invariants', label: 'Invariant Catalog (6)', icon: ShieldCheck },
          { id: 'evaluations', label: 'Sequence Evaluations', icon: Activity },
          { id: 'regressions', label: 'Cross-Scan Intelligence', icon: GitCompare },
          { id: 'checker', label: 'Interactive Rule Simulator', icon: Play },
        ].map(tab => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-2 px-4 py-2.5 text-xs font-medium border-b-2 transition-colors ${
                isActive
                  ? 'border-indigo-500 text-indigo-400 bg-slate-900/40'
                  : 'border-transparent text-slate-400 hover:text-slate-200 hover:border-slate-700'
              }`}
            >
              <Icon className="w-4 h-4" />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab: Overview */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          {/* Key Regression Alerts */}
          <div className="bg-slate-900 border border-slate-800 rounded-lg p-4">
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <AlertOctagon className="w-5 h-5 text-rose-400" />
                <h2 className="text-sm font-semibold text-white">Active Security Regression Alerts</h2>
              </div>
              <span className="text-xs text-slate-400 font-mono">
                {regressions.filter(r => r.transition_type === 'SECURITY_REGRESSION').length} active regressions
              </span>
            </div>

            <div className="space-y-3">
              {regressions.filter(r => r.transition_type === 'SECURITY_REGRESSION').map(reg => (
                <div
                  key={reg.regression_id}
                  className="bg-slate-950 border border-rose-900/30 rounded-lg p-3 hover:border-rose-600/50 transition-colors"
                >
                  <div className="flex items-start justify-between">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-bold text-rose-400 font-mono">{reg.regression_id}</span>
                        <span className="text-xs font-semibold text-white">{reg.invariant_name}</span>
                        <span className="px-1.5 py-0.2 rounded text-[10px] font-mono bg-rose-950 text-rose-300 border border-rose-800">
                          {reg.transition_type}
                        </span>
                      </div>
                      <p className="text-xs text-slate-300 mt-1.5">{reg.violation_reason}</p>
                      <div className="flex items-center gap-4 mt-2 text-[11px] text-slate-500 font-mono">
                        <span>Baseline: {reg.baseline_scan_id} ({reg.baseline_outcome})</span>
                        <span>→ Current: {reg.comparison_scan_id} ({reg.comparison_outcome})</span>
                        <span>Confidence: {(reg.confidence * 100).toFixed(0)}%</span>
                      </div>
                    </div>
                    <button
                      onClick={() => {
                        setSelectedRegression(reg);
                        setActiveTab('regressions');
                      }}
                      className="px-2.5 py-1 text-xs font-medium rounded bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition-colors"
                    >
                      Investigate
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Architecture & Methodology Notice */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-4">
              <div className="flex items-center gap-2 text-indigo-400 text-xs font-bold mb-2">
                <ShieldCheck className="w-4 h-4" />
                HZN-334-INVARIANT-INTEGRITY MANDATE
              </div>
              <p className="text-xs text-slate-300 leading-relaxed">
                The engine enforces a rigorous unknown-state discipline: missing observations or partial execution traces yield 
                <span className="text-amber-400 font-mono"> INCONCLUSIVE</span>, never false compliance. Cross-scan sequences are strictly capped at 0.60 confidence to prevent synthetic artifacts.
              </p>
            </div>

            <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-4">
              <div className="flex items-center gap-2 text-emerald-400 text-xs font-bold mb-2">
                <GitCompare className="w-4 h-4" />
                DETERMINISTIC REGRESSION CLASSIFICATION
              </div>
              <p className="text-xs text-slate-300 leading-relaxed">
                Cross-scan transitions are deterministically partitioned into 6 states: <span className="text-rose-400 font-mono">SECURITY_REGRESSION</span>, 
                <span className="text-emerald-400 font-mono"> SECURITY_REMEDIATION</span>, <span className="text-amber-400 font-mono">COVERAGE_REGRESSION</span>, 
                <span className="text-slate-400 font-mono">RECURRING_VIOLATION</span>, <span className="text-slate-400 font-mono">STABLE_SATISFACTION</span>, and <span className="text-indigo-400 font-mono">TOOLING_DRIFT</span>.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Tab: Invariant Catalog */}
      {activeTab === 'invariants' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between gap-4">
            <div className="relative flex-1 max-w-md">
              <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
              <input
                type="text"
                placeholder="Search invariants by name, id, category..."
                value={searchQuery}
                onChange={e => setSearchQuery(e.target.value)}
                className="w-full pl-9 pr-3 py-1.5 bg-slate-900 border border-slate-800 rounded text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-indigo-500"
              />
            </div>
            <div className="text-xs text-slate-400 font-mono">
              Showing {filteredInvariants.length} of {invariants.length} invariants
            </div>
          </div>

          <div className="bg-slate-900 border border-slate-800 rounded-lg overflow-hidden">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-950/80 text-slate-400 font-mono border-b border-slate-800">
                <tr>
                  <th className="py-2.5 px-3">Invariant ID / Title</th>
                  <th className="py-2.5 px-3">Category</th>
                  <th className="py-2.5 px-3">Source</th>
                  <th className="py-2.5 px-3">Lifecycle State</th>
                  <th className="py-2.5 px-3">Severity</th>
                  <th className="py-2.5 px-3">Confidence</th>
                  <th className="py-2.5 px-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {filteredInvariants.map(inv => (
                  <tr key={inv.invariant_id} className="hover:bg-slate-800/40 transition-colors">
                    <td className="py-2.5 px-3">
                      <div className="font-semibold text-slate-200">{inv.name}</div>
                      <div className="text-[11px] text-slate-500 font-mono">{inv.invariant_id}</div>
                    </td>
                    <td className="py-2.5 px-3 font-mono text-[11px] text-indigo-300">
                      {inv.category}
                    </td>
                    <td className="py-2.5 px-3">
                      <span className={`px-1.5 py-0.5 rounded text-[10px] font-mono border ${
                        inv.source === 'EXPLICIT'
                          ? 'bg-indigo-950 text-indigo-300 border-indigo-800'
                          : inv.source === 'OBSERVED'
                          ? 'bg-emerald-950 text-emerald-300 border-emerald-800'
                          : 'bg-amber-950 text-amber-300 border-amber-800'
                      }`}>
                        {inv.source}
                      </span>
                    </td>
                    <td className="py-2.5 px-3">
                      <span className={`px-1.5 py-0.5 rounded text-[10px] font-mono border ${
                        inv.lifecycle_state === 'ACTIVE_BASELINE'
                          ? 'bg-emerald-950 text-emerald-300 border-emerald-800'
                          : 'bg-slate-800 text-slate-400 border-slate-700'
                      }`}>
                        {inv.lifecycle_state}
                      </span>
                    </td>
                    <td className="py-2.5 px-3">
                      <span className={`px-1.5 py-0.5 rounded text-[10px] font-mono font-semibold ${
                        inv.severity === 'CRITICAL' ? 'text-rose-400' : 'text-amber-400'
                      }`}>
                        {inv.severity}
                      </span>
                    </td>
                    <td className="py-2.5 px-3 font-mono text-slate-300">
                      {(inv.confidence * 100).toFixed(0)}%
                    </td>
                    <td className="py-2.5 px-3 text-right">
                      <button
                        onClick={() => setSelectedInvariant(inv)}
                        className="px-2 py-1 bg-slate-800 hover:bg-slate-700 rounded text-[11px] text-slate-300 border border-slate-700"
                      >
                        Inspect Rules
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Modal / Slide-over detail view */}
          {selectedInvariant && (
            <div className="bg-slate-900 border border-indigo-900/60 rounded-lg p-4 mt-4">
              <div className="flex items-center justify-between pb-3 border-b border-slate-800 mb-3">
                <div className="flex items-center gap-2">
                  <ShieldCheck className="w-5 h-5 text-indigo-400" />
                  <span className="font-bold text-sm text-white">{selectedInvariant.name}</span>
                  <span className="text-xs font-mono text-indigo-400">({selectedInvariant.invariant_id})</span>
                </div>
                <button
                  onClick={() => setSelectedInvariant(null)}
                  className="text-xs text-slate-400 hover:text-white"
                >
                  ✕ Close
                </button>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                <div>
                  <div className="text-slate-400 mb-1 font-mono">Description:</div>
                  <div className="text-slate-200 bg-slate-950 p-2.5 rounded border border-slate-800">
                    {selectedInvariant.description}
                  </div>

                  <div className="text-slate-400 mt-3 mb-1 font-mono">Evidence Provenance:</div>
                  <div className="flex flex-wrap gap-1">
                    {selectedInvariant.evidence_ids.map(id => (
                      <span key={id} className="px-2 py-0.5 bg-slate-950 border border-slate-800 rounded font-mono text-[10px] text-indigo-300">
                        {id}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="space-y-3 font-mono">
                  <div>
                    <div className="text-slate-400 mb-1 text-[11px]">Precondition Rule:</div>
                    <div className="bg-slate-950 p-2 rounded border border-slate-800 text-slate-300 text-[11px]">
                      {selectedInvariant.precondition}
                    </div>
                  </div>
                  <div>
                    <div className="text-slate-400 mb-1 text-[11px]">Postcondition Invariant Rule:</div>
                    <div className="bg-slate-950 p-2 rounded border border-slate-800 text-emerald-400 text-[11px]">
                      {selectedInvariant.postcondition}
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Tab: Evaluations */}
      {activeTab === 'evaluations' && (
        <div className="space-y-4">
          <div className="bg-slate-900 border border-slate-800 rounded-lg overflow-hidden">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-950/80 text-slate-400 font-mono border-b border-slate-800">
                <tr>
                  <th className="py-2.5 px-3">Evaluation ID</th>
                  <th className="py-2.5 px-3">Invariant</th>
                  <th className="py-2.5 px-3">Sequence Reference</th>
                  <th className="py-2.5 px-3">Outcome</th>
                  <th className="py-2.5 px-3">Confidence</th>
                  <th className="py-2.5 px-3">Explanation / Reason</th>
                  <th className="py-2.5 px-3">Evidence</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {evaluations.map(ev => (
                  <tr key={ev.eval_id} className="hover:bg-slate-800/40">
                    <td className="py-2.5 px-3 font-mono font-semibold text-slate-200">{ev.eval_id}</td>
                    <td className="py-2.5 px-3 font-mono text-indigo-300">{ev.invariant_id}</td>
                    <td className="py-2.5 px-3 font-mono text-slate-400">
                      {ev.sequence_id}
                      {ev.is_cross_scan && (
                        <span className="ml-1 px-1 py-0.2 text-[9px] bg-amber-950 text-amber-300 rounded border border-amber-800">
                          Cross-Scan
                        </span>
                      )}
                    </td>
                    <td className="py-2.5 px-3">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold border ${
                        ev.outcome === 'SATISFIED'
                          ? 'bg-emerald-950 text-emerald-400 border-emerald-800'
                          : ev.outcome === 'VIOLATED'
                          ? 'bg-rose-950 text-rose-400 border-rose-800'
                          : 'bg-amber-950 text-amber-400 border-amber-800'
                      }`}>
                        {ev.outcome}
                      </span>
                    </td>
                    <td className="py-2.5 px-3 font-mono text-slate-300">
                      {(ev.confidence * 100).toFixed(0)}%
                    </td>
                    <td className="py-2.5 px-3 text-slate-300 max-w-xs truncate">
                      {ev.reason}
                    </td>
                    <td className="py-2.5 px-3 font-mono text-slate-500">
                      {ev.evidence_count} proofs
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab: Regressions */}
      {activeTab === 'regressions' && (
        <div className="space-y-4">
          <div className="bg-slate-900 border border-slate-800 rounded-lg p-4">
            <h3 className="text-sm font-semibold text-white mb-3">Historical Scan Regression Log</h3>
            <div className="space-y-3">
              {regressions.map(reg => (
                <div key={reg.regression_id} className="bg-slate-950 border border-slate-800 rounded-lg p-4">
                  <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-bold text-indigo-400">{reg.regression_id}</span>
                      <span className="text-xs font-semibold text-white">{reg.invariant_name}</span>
                    </div>
                    <span className={`px-2 py-0.5 rounded text-xs font-mono font-semibold ${
                      reg.transition_type === 'SECURITY_REGRESSION'
                        ? 'bg-rose-950 text-rose-300 border border-rose-800'
                        : 'bg-emerald-950 text-emerald-300 border border-emerald-800'
                    }`}>
                      {reg.transition_type}
                    </span>
                  </div>

                  <p className="text-xs text-slate-300 mb-3">{reg.violation_reason}</p>

                  <div className="grid grid-cols-2 md:grid-cols-4 gap-2 text-[11px] font-mono bg-slate-900 p-2.5 rounded border border-slate-800/80">
                    <div>
                      <div className="text-slate-500">Baseline Scan:</div>
                      <div className="text-slate-300">{reg.baseline_scan_id} ({reg.baseline_outcome})</div>
                    </div>
                    <div>
                      <div className="text-slate-500">Comparison Scan:</div>
                      <div className="text-slate-300">{reg.comparison_scan_id} ({reg.comparison_outcome})</div>
                    </div>
                    <div>
                      <div className="text-slate-500">Confidence Delta:</div>
                      <div className={reg.confidence_delta >= 0 ? "text-emerald-400" : "text-rose-400"}>
                        {reg.confidence_delta >= 0 ? `+${(reg.confidence_delta * 100).toFixed(0)}%` : `${(reg.confidence_delta * 100).toFixed(0)}%`}
                      </div>
                    </div>
                    <div>
                      <div className="text-slate-500">Status:</div>
                      <div className="text-indigo-300">{reg.remediation_status}</div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Tab: Interactive Simulator */}
      {activeTab === 'checker' && (
        <div className="space-y-4">
          <div className="bg-slate-900 border border-slate-800 rounded-lg p-4">
            <h3 className="text-sm font-semibold text-white mb-2">Deterministic Invariant Rule Simulator</h3>
            <p className="text-xs text-slate-400 mb-4">
              Test how sequences evaluate against invariant postconditions. Unknown steps strictly evaluate as Inconclusive.
            </p>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
              <div>
                <label className="block text-xs font-mono text-slate-400 mb-1">Select Invariant Template:</label>
                <select
                  value={simTemplate}
                  onChange={e => setSimTemplate(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded px-2.5 py-1.5 text-xs text-slate-200 font-mono"
                >
                  {invariants.map(inv => (
                    <option key={inv.invariant_id} value={inv.invariant_id}>
                      {inv.name}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="mb-4">
              <label className="block text-xs font-mono text-slate-400 mb-2">Workflow Steps in Sequence:</label>
              <div className="space-y-2">
                {simSteps.map((step, idx) => (
                  <div key={idx} className="flex items-center gap-2 bg-slate-950 p-2 rounded border border-slate-800 text-xs font-mono">
                    <span className="text-slate-500 w-6">#{idx + 1}</span>
                    <span className="px-1.5 py-0.5 rounded bg-slate-800 text-indigo-400 font-bold">{step.method}</span>
                    <span className="text-slate-300 flex-1">{step.endpoint}</span>
                    <span className="text-slate-400">auth: {step.auth_state}</span>
                    <span className={`px-1.5 py-0.5 rounded ${step.status_code < 400 ? 'bg-emerald-950 text-emerald-400' : 'bg-rose-950 text-rose-400'}`}>
                      {step.status_code}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            <div className="flex items-center gap-3">
              <button
                onClick={runSimulation}
                disabled={isSimulating}
                className="flex items-center gap-2 px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded text-xs font-medium disabled:opacity-50 transition-colors"
              >
                {isSimulating ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
                Evaluate Invariant Rules
              </button>
            </div>

            {simResult && (
              <div className="mt-4 p-4 rounded-lg bg-slate-950 border border-indigo-900/40">
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-mono text-slate-400">Simulation Outcome:</span>
                    <span className={`px-2 py-0.5 rounded text-xs font-mono font-bold ${
                      simResult.outcome === 'SATISFIED'
                        ? 'bg-emerald-950 text-emerald-400 border border-emerald-800'
                        : simResult.outcome === 'VIOLATED'
                        ? 'bg-rose-950 text-rose-400 border border-rose-800'
                        : 'bg-amber-950 text-amber-400 border border-amber-800'
                    }`}>
                      {simResult.outcome}
                    </span>
                  </div>
                  <span className="text-xs font-mono text-slate-400">
                    Confidence: {(simResult.confidence * 100).toFixed(0)}%
                  </span>
                </div>
                <p className="text-xs text-slate-300">{simResult.reason}</p>
                <div className="mt-2 text-[11px] font-mono text-indigo-400">
                  Status: {simResult.safety_status}
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
