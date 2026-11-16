import React, { useState } from 'react';
import {
  Activity,
  AlertOctagon,
  AlertTriangle,
  ArrowRight,
  BarChart2,
  CheckCircle,
  Clock,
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

export default function HypothesisTestingCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview'); // 'overview', 'hypotheses', 'plans', 'controlled_comparison', 'results', 'inconclusive'
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedInvestigationId, setSelectedInvestigationId] = useState('DISC-9812a01d');

  // Engine Status
  const [status, setStatus] = useState({
    stageId: "HZN-336-DISCRIMINATION",
    safetyInvariant: "HZN-336-EVIDENTIARY-DISCRIMINATION",
    engineStatus: "OPERATIONAL",
    targetId: activeProject?.name || "target-api.corp.local",
    totalInvestigations: 3,
    totalHypothesesEvaluated: 9,
    totalTestsPlanned: 12,
    totalTestsExecuted: 6,
    offlineTestsCount: 5,
    networkTestsCount: 1,
    resolvedCount: 1,
    inconclusiveCount: 1,
    activeCount: 1,
    lastUpdated: new Date().toISOString(),
  });

  // Mock Investigations
  const [investigations, setInvestigations] = useState([
    {
      discrimination_id: "DISC-9812a01d",
      parent_investigation_id: "INV-RC-9812a01d",
      regression_id: "REG-334-001",
      target_id: "target-api.corp.local",
      status: "RESOLVED",
      is_concluded: true,
      stopping_reason: "KEY_AMBIGUITY_RESOLVED",
      primary_supported_hypothesis_id: "HYP-01",
      hypothesis_count: 3,
      tests_planned_count: 4,
      tests_executed_count: 3,
      network_requests_used: 1,
      anti_double_counting_validated: true,
      concluded_at: "2026-10-20T08:35:00Z",
    },
    {
      discrimination_id: "DISC-44bc91e2",
      parent_investigation_id: "INV-RC-44bc91e2",
      regression_id: "REG-334-002",
      target_id: "target-api.corp.local",
      status: "IN_PROGRESS",
      is_concluded: false,
      stopping_reason: null,
      primary_supported_hypothesis_id: null,
      hypothesis_count: 3,
      tests_planned_count: 4,
      tests_executed_count: 2,
      network_requests_used: 0,
      anti_double_counting_validated: true,
      concluded_at: null,
    },
    {
      discrimination_id: "DISC-11ef88ab",
      parent_investigation_id: "INV-RC-11ef88ab",
      regression_id: "REG-334-004",
      target_id: "target-api.corp.local",
      status: "INCONCLUSIVE",
      is_concluded: true,
      stopping_reason: "CONFOUNDED_OBSERVATION_DRIFT",
      primary_supported_hypothesis_id: null,
      hypothesis_count: 3,
      tests_planned_count: 4,
      tests_executed_count: 1,
      network_requests_used: 0,
      anti_double_counting_validated: true,
      concluded_at: "2026-10-20T09:15:00Z",
    },
  ]);

  // Mock Hypotheses with Predictions
  const [hypotheses, setHypotheses] = useState([
    {
      hypothesis_id: "HYP-01",
      category: "APPLICATION_REGRESSION",
      description: "Application code deployed with auth check bypassed on /api/order/confirm",
      disposition: "SUPPORTED",
      confidence_score: 0.88,
      supporting_evidence_ids: ["OBS-01", "OBS-02"],
      contradicting_evidence_ids: [],
      confounding_variables: [],
      predictions: [
        {
          prediction_id: "PRED-01",
          description: "Candidate endpoint executes state change even with unauthenticated session",
          expected_observation_if_true: "POST /api/order/confirm returns 200/201 and order status 'CREATED'",
          expected_observation_if_false: "POST /api/order/confirm returns 401/403 or redirect to /login",
          differential_diagnostic_weight: 0.95,
        },
      ],
    },
    {
      hypothesis_id: "HYP-02",
      category: "SCANNER_NORMALIZER_ARTIFACT",
      description: "Scanner omitted auth cookie header in candidate scan run",
      disposition: "DISPROVED",
      confidence_score: 0.05,
      supporting_evidence_ids: [],
      contradicting_evidence_ids: ["RES-DIFF-01"],
      confounding_variables: [],
      predictions: [
        {
          prediction_id: "PRED-02",
          description: "Raw HTTP request log in scan-02 shows missing Cookie header compared to scan-01",
          expected_observation_if_true: "Request telemetry confirms Cookie header absent in candidate scan",
          expected_observation_if_false: "Cookie header present with valid authenticated session token in both scans",
          differential_diagnostic_weight: 0.90,
        },
      ],
    },
    {
      hypothesis_id: "HYP-03",
      category: "TRANSIENT_ENVIRONMENTAL",
      description: "WAF/Gateway temporary degradation permitted unauthenticated pass-through",
      disposition: "WEAKENED",
      confidence_score: 0.15,
      supporting_evidence_ids: [],
      contradicting_evidence_ids: ["RES-OFFLINE-02"],
      confounding_variables: ["env_jitter"],
      predictions: [
        {
          prediction_id: "PRED-03",
          description: "Gateway error log or latency spike at regression timestamp",
          expected_observation_if_true: "Gateway reports 502/504 or fail-open bypass event in server telemetry",
          expected_observation_if_false: "Gateway telemetry normal; downstream application handled request directly",
          differential_diagnostic_weight: 0.70,
        },
      ],
    },
  ]);

  // Mock Prioritized Test Plans
  const [testPlans, setTestPlans] = useState([
    {
      plan_id: "TEST-PLAN-01",
      execution_mode: "OFFLINE_EXISTING_EVIDENCE",
      readiness: "READY",
      request_budget: 0,
      priority_score: 95,
      question: "Did raw HTTP telemetry in candidate scan contain the authenticated session header?",
      preconditions: { source_telemetry_available: true },
      scope_boundary: "local_scan_telemetry",
      timeout_seconds: 5,
      status: "EXECUTED",
    },
    {
      plan_id: "TEST-PLAN-02",
      execution_mode: "RULE_NORMALIZER_REEVALUATION",
      readiness: "READY",
      request_budget: 0,
      priority_score: 85,
      question: "Does re-parsing raw response headers with strict normalization eliminate the regression?",
      preconditions: { raw_responses_present: true },
      scope_boundary: "local_rules_engine",
      timeout_seconds: 5,
      status: "EXECUTED",
    },
    {
      plan_id: "TEST-PLAN-03",
      execution_mode: "AUTHORIZED_BOUNDED_NETWORK",
      readiness: "READY_WITH_LIMITATIONS",
      request_budget: 1,
      priority_score: 70,
      question: "Confirm /api/order/confirm returns 200 without session cookie under bounded validation",
      preconditions: { target_authorized: true, bounded_cap: "<= 2" },
      scope_boundary: "target-api.corp.local",
      timeout_seconds: 15,
      status: "EXECUTED",
    },
    {
      plan_id: "TEST-PLAN-04",
      execution_mode: "SAFE_WORKFLOW_REPLAY",
      readiness: "BLOCKED_BY_POLICY",
      request_budget: 0,
      priority_score: -1000,
      question: "Replay multi-step checkout workflow with synthetic test account in sandboxed environment",
      preconditions: { sandbox_available: false },
      scope_boundary: "sandbox_environment_only",
      timeout_seconds: 30,
      status: "PENDING",
    },
  ]);

  // Mock Controlled Comparison Variables
  const [controlledVariables, setControlledVariables] = useState([
    { variable: "target_id", baseline: "target-api.corp.local", candidate: "target-api.corp.local", status: "MATCH", isConfounder: false },
    { variable: "endpoint", baseline: "/api/order/confirm", candidate: "/api/order/confirm", status: "MATCH", isConfounder: false },
    { variable: "http_method", baseline: "POST", candidate: "POST", status: "MATCH", isConfounder: false },
    { variable: "auth_role", baseline: "anonymous", candidate: "anonymous", status: "MATCH", isConfounder: false },
    { variable: "scanner_version", baseline: "v3.1.0", candidate: "v3.1.0", status: "MATCH", isConfounder: false },
    { variable: "application_build", baseline: "build-412", candidate: "build-419", status: "CHANGED", isConfounder: false },
    { variable: "network_path", baseline: "direct_ingress", candidate: "direct_ingress", status: "MATCH", isConfounder: false },
    { variable: "timing_window", baseline: "08:00 UTC", candidate: "08:15 UTC", status: "CHANGED", isConfounder: false },
  ]);

  // Mock Executed Test Results
  const [testResults, setTestResults] = useState([
    {
      result_id: "TEST-RES-01",
      plan_id: "TEST-PLAN-01",
      execution_mode: "OFFLINE_EXISTING_EVIDENCE",
      outcome_category: "CONTRADICTS_HYPOTHESIS",
      impacted_hypotheses: { "HYP-02": "CONTRADICTS_HYPOTHESIS" },
      discriminated: true,
      was_network_executed: false,
      request_count: 0,
      notes: "Inspection of raw HTTP request logs proved Cookie header was present with valid token in candidate scan.",
      source_evidence_hashes: ["sha256-obs-01-req-telemetry"],
      executed_at: "2026-10-20T08:20:00Z",
    },
    {
      result_id: "TEST-RES-02",
      plan_id: "TEST-PLAN-02",
      execution_mode: "RULE_NORMALIZER_REEVALUATION",
      outcome_category: "CONTRADICTS_HYPOTHESIS",
      impacted_hypotheses: { "HYP-03": "WEAKENS_HYPOTHESIS" },
      discriminated: true,
      was_network_executed: false,
      request_count: 0,
      notes: "Rule reevaluation confirmed HTTP 200 payload returned JSON order schema directly from backend app.",
      source_evidence_hashes: ["sha256-obs-02-resp-payload"],
      executed_at: "2026-10-20T08:25:00Z",
    },
    {
      result_id: "TEST-RES-03",
      plan_id: "TEST-PLAN-03",
      execution_mode: "AUTHORIZED_BOUNDED_NETWORK",
      outcome_category: "SUPPORTS_HYPOTHESIS",
      impacted_hypotheses: { "HYP-01": "SUPPORTS_HYPOTHESIS" },
      discriminated: true,
      was_network_executed: true,
      request_count: 1,
      notes: "Controlled single-request validation confirmed /api/order/confirm returns HTTP 200 without authentication cookie.",
      source_evidence_hashes: ["sha256-bounded-net-validation-01"],
      executed_at: "2026-10-20T08:30:00Z",
    },
  ]);

  // Mock Inconclusive Report
  const [inconclusiveReport, setInconclusiveReport] = useState({
    investigation_id: "INV-RC-11ef88ab",
    stopping_reason: "CONFOUNDED_OBSERVATION_DRIFT",
    what_is_known: [
      "Endpoint /api/v1/config returned HTTP 200 with debug flags enabled in candidate scan.",
      "Baseline scan did not observe debug flags in response payload.",
    ],
    what_remains_uncertain: [
      "Whether debug flags exposure is caused by application deployment change, crawler authentication token variance, or scanner profile update.",
    ],
    plausible_hypotheses: [
      "APPLICATION_REGRESSION: Debug environment configuration leaked into staging build",
      "AUTH_CONTEXT_MISMATCH: Candidate scan crawler inadvertently ran with administrative bearer token",
      "SCANNER_NORMALIZER_ARTIFACT: Scanner parameter fuzzer enabled internal diagnostic header",
    ],
    required_continuation_evidence: [
      "Single-variable test isolating administrative token vs anonymous session under fixed scanner configuration",
      "Server-side environment configuration audit for build-419",
    ],
    generated_at: "2026-10-20T09:15:00Z",
  });

  const selectedInv = investigations.find(i => i.discrimination_id === selectedInvestigationId) || investigations[0];

  const getReadinessBadge = (readiness) => {
    switch (readiness) {
      case 'READY':
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-green-900/60 text-green-300 border border-green-700/50">READY</span>;
      case 'READY_WITH_LIMITATIONS':
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-yellow-900/60 text-yellow-300 border border-yellow-700/50">READY W/ LIMITS</span>;
      case 'BLOCKED_BY_POLICY':
      case 'BLOCKED_BY_SCOPE':
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-red-900/60 text-red-300 border border-red-700/50">BLOCKED</span>;
      default:
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-gray-800 text-gray-300 border border-gray-700">{readiness}</span>;
    }
  };

  const getDispositionBadge = (disp) => {
    switch (disp) {
      case 'SUPPORTED':
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-emerald-900/60 text-emerald-300 border border-emerald-700/50"><ShieldCheck className="w-3 h-3 mr-1" /> SUPPORTED</span>;
      case 'DISPROVED':
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-red-900/60 text-red-300 border border-red-700/50"><XCircle className="w-3 h-3 mr-1" /> DISPROVED</span>;
      case 'WEAKENED':
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-orange-900/60 text-orange-300 border border-orange-700/50"><TrendingDown className="w-3 h-3 mr-1" /> WEAKENED</span>;
      case 'SUSPENDED_BY_CONFOUNDER':
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-purple-900/60 text-purple-300 border border-purple-700/50"><AlertTriangle className="w-3 h-3 mr-1" /> CONFOUNDED</span>;
      default:
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-blue-900/60 text-blue-300 border border-blue-700/50"><Clock className="w-3 h-3 mr-1" /> OPEN</span>;
    }
  };

  return (
    <div className="flex flex-col h-full bg-gray-950 text-gray-100 p-6 overflow-y-auto space-y-6">
      {/* Top Banner / Engine Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between pb-4 border-b border-gray-800 gap-4">
        <div>
          <div className="flex items-center space-x-3">
            <span className="p-2 bg-indigo-950/80 border border-indigo-700/60 rounded-lg text-indigo-400">
              <Scale className="w-6 h-6" />
            </span>
            <div>
              <h1 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
                Hypothesis Testing & Evidence Discrimination Engine
                <span className="text-xs px-2 py-0.5 rounded bg-indigo-900/50 text-indigo-300 border border-indigo-700/50 font-mono">
                  {status.stageId}
                </span>
              </h1>
              <p className="text-sm text-gray-400">
                Safety Invariant: <code className="text-indigo-300 text-xs">{status.safetyInvariant}</code> — Non-equivalence of test result and proof, offline-first prioritization, bounded network cap (≤2), anti-double-counting guard.
              </p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <div className="flex items-center bg-gray-900 border border-gray-800 rounded-md px-3 py-1.5 text-xs text-gray-300">
            <span className="w-2 h-2 rounded-full bg-emerald-500 mr-2 animate-pulse" />
            <span>OPERATIONAL (Local Cockpit)</span>
          </div>
          <button
            onClick={() => {}}
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium bg-gray-800 hover:bg-gray-700 text-gray-200 rounded border border-gray-700 transition-colors"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Refresh
          </button>
        </div>
      </div>

      {/* Metric Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-3">
        <div className="bg-gray-900/80 border border-gray-800 p-3 rounded-lg">
          <div className="text-xs text-gray-400 font-medium">Investigations</div>
          <div className="text-xl font-bold text-white mt-1">{status.totalInvestigations}</div>
          <div className="text-[11px] text-gray-500 mt-0.5">{status.activeCount} active, {status.resolvedCount} resolved</div>
        </div>
        <div className="bg-gray-900/80 border border-gray-800 p-3 rounded-lg">
          <div className="text-xs text-gray-400 font-medium">Hypotheses</div>
          <div className="text-xl font-bold text-white mt-1">{status.totalHypothesesEvaluated}</div>
          <div className="text-[11px] text-emerald-400 mt-0.5">1 Supported, 1 Disproved</div>
        </div>
        <div className="bg-gray-900/80 border border-gray-800 p-3 rounded-lg">
          <div className="text-xs text-gray-400 font-medium">Tests Planned</div>
          <div className="text-xl font-bold text-white mt-1">{status.totalTestsPlanned}</div>
          <div className="text-[11px] text-gray-500 mt-0.5">Ranked by discrimination score</div>
        </div>
        <div className="bg-gray-900/80 border border-gray-800 p-3 rounded-lg">
          <div className="text-xs text-gray-400 font-medium">Tests Executed</div>
          <div className="text-xl font-bold text-white mt-1">{status.totalTestsExecuted}</div>
          <div className="text-[11px] text-blue-400 mt-0.5">{status.offlineTestsCount} Offline / {status.networkTestsCount} Network</div>
        </div>
        <div className="bg-gray-900/80 border border-gray-800 p-3 rounded-lg">
          <div className="text-xs text-gray-400 font-medium">Inconclusive Reports</div>
          <div className="text-xl font-bold text-yellow-400 mt-1">{status.inconclusiveCount}</div>
          <div className="text-[11px] text-gray-500 mt-0.5">Defensible stopping</div>
        </div>
        <div className="bg-gray-900/80 border border-gray-800 p-3 rounded-lg">
          <div className="text-xs text-gray-400 font-medium">Network Cap Status</div>
          <div className="text-xl font-bold text-emerald-400 mt-1">1 / 2 req</div>
          <div className="text-[11px] text-emerald-500 mt-0.5">Enforcing ≤2 requests</div>
        </div>
      </div>

      {/* Investigation Selector & Navigation Tabs */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-gray-800 pb-2">
        <div className="flex items-center gap-2 overflow-x-auto pb-1 md:pb-0">
          {[
            { id: 'overview', label: 'Overview', icon: BarChart2 },
            { id: 'hypotheses', label: 'Hypotheses & Predictions', icon: GitBranch },
            { id: 'plans', label: 'Prioritized Test Plans', icon: Sliders },
            { id: 'controlled_comparison', label: 'Controlled Comparison', icon: Scale },
            { id: 'results', label: 'Executed Tests & Ledger', icon: Layers },
            { id: 'inconclusive', label: 'Inconclusive Stopping Report', icon: AlertOctagon },
          ].map(tab => {
            const Icon = tab.icon;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`flex items-center gap-2 px-3 py-1.5 text-xs font-medium rounded-md transition-colors whitespace-nowrap ${
                  activeTab === tab.id
                    ? 'bg-indigo-950 text-indigo-300 border border-indigo-700/60 shadow-sm'
                    : 'text-gray-400 hover:text-gray-200 hover:bg-gray-900'
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                {tab.label}
              </button>
            );
          })}
        </div>

        <div className="flex items-center gap-2">
          <span className="text-xs text-gray-500 whitespace-nowrap">Active Investigation:</span>
          <select
            value={selectedInvestigationId}
            onChange={(e) => setSelectedInvestigationId(e.target.value)}
            className="bg-gray-900 border border-gray-800 text-xs text-gray-200 rounded px-2.5 py-1 focus:outline-none focus:border-indigo-600 font-mono"
          >
            {investigations.map(inv => (
              <option key={inv.discrimination_id} value={inv.discrimination_id}>
                {inv.discrimination_id} ({inv.status}) - {inv.regression_id}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Tab 1: Overview */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Investigation Summary Card */}
            <div className="lg:col-span-2 bg-gray-900/60 border border-gray-800 rounded-lg p-5 space-y-4">
              <div className="flex items-center justify-between border-b border-gray-800 pb-3">
                <div className="flex items-center gap-2">
                  <Activity className="w-4 h-4 text-indigo-400" />
                  <h3 className="font-semibold text-sm text-white">Investigation Status: {selectedInv.discrimination_id}</h3>
                </div>
                <div className="flex items-center gap-2">
                  <span className={`text-xs px-2 py-0.5 rounded font-mono font-medium ${
                    selectedInv.status === 'RESOLVED' ? 'bg-emerald-900/60 text-emerald-300 border border-emerald-700/50' :
                    selectedInv.status === 'INCONCLUSIVE' ? 'bg-yellow-900/60 text-yellow-300 border border-yellow-700/50' :
                    'bg-blue-900/60 text-blue-300 border border-blue-700/50'
                  }`}>
                    {selectedInv.status}
                  </span>
                  {selectedInv.anti_double_counting_validated && (
                    <span className="text-xs px-2 py-0.5 rounded bg-purple-900/60 text-purple-300 border border-purple-700/50 flex items-center gap-1">
                      <ShieldCheck className="w-3 h-3" /> Anti-Double-Counting Guard Active
                    </span>
                  )}
                </div>
              </div>

              <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-xs">
                <div>
                  <span className="text-gray-500 block">Parent Root-Cause ID:</span>
                  <span className="font-mono text-gray-200 mt-0.5 block">{selectedInv.parent_investigation_id}</span>
                </div>
                <div>
                  <span className="text-gray-500 block">Security Regression:</span>
                  <span className="font-mono text-indigo-300 mt-0.5 block">{selectedInv.regression_id}</span>
                </div>
                <div>
                  <span className="text-gray-500 block">Stopping Reason:</span>
                  <span className="font-semibold text-gray-200 mt-0.5 block">{selectedInv.stopping_reason || "ACTIVE EXECUTION"}</span>
                </div>
                <div>
                  <span className="text-gray-500 block">Primary Supported Cause:</span>
                  <span className="font-mono text-emerald-400 mt-0.5 block">{selectedInv.primary_supported_hypothesis_id || "Unresolved (Competing)"}</span>
                </div>
              </div>

              <div className="bg-gray-950/70 border border-gray-800 rounded p-3 text-xs space-y-2">
                <div className="font-semibold text-gray-300 flex items-center gap-1.5">
                  <Compass className="w-3.5 h-3.5 text-indigo-400" />
                  Controlled Evidence Discrimination Principle
                </div>
                <p className="text-gray-400 leading-relaxed">
                  Stage 336 strictly enforces that a failed verification test does not disprove a vulnerability (e.g. rate limits or network hiccups can cause false negatives), and a successful test does not automatically prove an exploit. Competing hypotheses are systematically discriminated using an ordinal hierarchy: offline telemetry → rule re-evaluations → historical diffs → sandboxed workflow replays → bounded network validations (≤ 2 requests).
                </p>
              </div>

              {/* Action Banner */}
              <div className="flex items-center justify-between pt-2">
                <div className="text-xs text-gray-400">
                  <span>{selectedInv.tests_executed_count} of {selectedInv.tests_planned_count} test plans executed</span>
                  <span className="mx-2">•</span>
                  <span>Network budget used: {selectedInv.network_requests_used}/2 requests</span>
                </div>
                <button
                  onClick={() => {}}
                  disabled={selectedInv.is_concluded}
                  className={`flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded transition-colors ${
                    selectedInv.is_concluded
                      ? 'bg-gray-800 text-gray-500 cursor-not-allowed border border-gray-700/50'
                      : 'bg-indigo-600 hover:bg-indigo-500 text-white shadow-sm'
                  }`}
                >
                  <Play className="w-3.5 h-3.5" />
                  Execute Next Prioritized Test
                </button>
              </div>
            </div>

            {/* Quick Readiness Summary */}
            <div className="bg-gray-900/60 border border-gray-800 rounded-lg p-5 space-y-4">
              <h3 className="font-semibold text-sm text-white flex items-center gap-2">
                <Sliders className="w-4 h-4 text-indigo-400" />
                Test Readiness & Hierarchy
              </h3>
              <p className="text-xs text-gray-400">
                Evaluation modes ordered by preference:
              </p>
              <div className="space-y-2 text-xs">
                {[
                  { mode: "1. Offline Existing Evidence", budget: "0 requests", badge: "Preferred" },
                  { mode: "2. Rule & Normalizer Re-eval", budget: "0 requests", badge: "High Value" },
                  { mode: "3. Historical Observation Diff", budget: "0 requests", badge: "Non-Intrusive" },
                  { mode: "4. Safe Workflow Replay", budget: "0 requests", badge: "Sandboxed" },
                  { mode: "5. Authorized Bounded Network", budget: "≤ 2 requests", badge: "Strict Cap" },
                ].map((item, idx) => (
                  <div key={idx} className="flex items-center justify-between bg-gray-950/60 border border-gray-800/80 px-2.5 py-1.5 rounded">
                    <span className="font-medium text-gray-300">{item.mode}</span>
                    <div className="flex items-center gap-2">
                      <span className="text-[10px] text-gray-500">{item.budget}</span>
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-gray-800 text-gray-300">{item.badge}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tab 2: Hypotheses & Predictions */}
      {activeTab === 'hypotheses' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <GitBranch className="w-4 h-4 text-indigo-400" />
              Competing Hypotheses & Falsifiable Predictions
            </h3>
            <span className="text-xs text-gray-400">{hypotheses.length} hypotheses under evaluation</span>
          </div>

          <div className="space-y-4">
            {hypotheses.map(hyp => (
              <div key={hyp.hypothesis_id} className="bg-gray-900/60 border border-gray-800 rounded-lg p-4 space-y-3">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-gray-800 pb-2">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-sm font-bold text-indigo-300">{hyp.hypothesis_id}</span>
                    <span className="text-xs px-2 py-0.5 rounded bg-gray-800 text-gray-300 font-mono">
                      {hyp.category}
                    </span>
                    {getDispositionBadge(hyp.disposition)}
                  </div>
                  <div className="flex items-center gap-2 text-xs">
                    <span className="text-gray-400">Confidence:</span>
                    <span className="font-semibold text-white">{(hyp.confidence_score * 100).toFixed(0)}%</span>
                    <div className="w-16 bg-gray-800 rounded-full h-1.5 overflow-hidden">
                      <div
                        className={`h-full ${hyp.confidence_score > 0.7 ? 'bg-emerald-500' : hyp.confidence_score > 0.3 ? 'bg-yellow-500' : 'bg-red-500'}`}
                        style={{ width: `${hyp.confidence_score * 100}%` }}
                      />
                    </div>
                  </div>
                </div>

                <p className="text-xs text-gray-300">{hyp.description}</p>

                {/* Predictions Table */}
                <div className="mt-3">
                  <div className="text-[11px] font-semibold text-gray-400 uppercase tracking-wider mb-1.5">
                    Falsifiable Predictions ({hyp.predictions.length})
                  </div>
                  <div className="space-y-2">
                    {hyp.predictions.map(pred => (
                      <div key={pred.prediction_id} className="bg-gray-950/80 border border-gray-800/80 rounded p-3 text-xs space-y-1.5">
                        <div className="flex items-center justify-between">
                          <span className="font-mono text-indigo-400 font-medium">{pred.prediction_id}</span>
                          <span className="text-[10px] text-gray-500">Diagnostic Weight: {pred.differential_diagnostic_weight}</span>
                        </div>
                        <div className="text-gray-200">{pred.description}</div>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-2 pt-1 text-[11px]">
                          <div className="bg-emerald-950/30 border border-emerald-900/40 p-2 rounded text-emerald-300">
                            <span className="font-semibold block text-emerald-400">Expected if True:</span>
                            {pred.expected_observation_if_true}
                          </div>
                          <div className="bg-red-950/30 border border-red-900/40 p-2 rounded text-red-300">
                            <span className="font-semibold block text-red-400">Expected if False:</span>
                            {pred.expected_observation_if_false}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab 3: Prioritized Test Plans */}
      {activeTab === 'plans' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <Sliders className="w-4 h-4 text-indigo-400" />
              Prioritized Discrimination Test Plans
            </h3>
            <span className="text-xs text-gray-400">Ordered by Discrimination Utility & Safety Hierarchy</span>
          </div>

          <div className="overflow-x-auto bg-gray-900/60 border border-gray-800 rounded-lg">
            <table className="w-full text-left text-xs text-gray-300">
              <thead className="bg-gray-900 text-gray-400 uppercase text-[10px] font-semibold border-b border-gray-800">
                <tr>
                  <th className="px-4 py-3">Priority</th>
                  <th className="px-4 py-3">Plan ID</th>
                  <th className="px-4 py-3">Execution Mode</th>
                  <th className="px-4 py-3">Readiness</th>
                  <th className="px-4 py-3">Budget</th>
                  <th className="px-4 py-3">Discrimination Question</th>
                  <th className="px-4 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-800">
                {testPlans.map(plan => (
                  <tr key={plan.plan_id} className="hover:bg-gray-850/50">
                    <td className="px-4 py-3 font-semibold text-indigo-400">{plan.priority_score}</td>
                    <td className="px-4 py-3 font-mono text-gray-200">{plan.plan_id}</td>
                    <td className="px-4 py-3 font-mono text-[11px] text-gray-300">{plan.execution_mode}</td>
                    <td className="px-4 py-3">{getReadinessBadge(plan.readiness)}</td>
                    <td className="px-4 py-3 font-mono">{plan.request_budget} req</td>
                    <td className="px-4 py-3 max-w-xs truncate text-gray-200" title={plan.question}>{plan.question}</td>
                    <td className="px-4 py-3">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-medium ${
                        plan.status === 'EXECUTED' ? 'bg-emerald-950 text-emerald-300 border border-emerald-800' :
                        'bg-gray-800 text-gray-400 border border-gray-700'
                      }`}>
                        {plan.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab 4: Controlled Comparison & Confounders */}
      {activeTab === 'controlled_comparison' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <Scale className="w-4 h-4 text-indigo-400" />
              Controlled Comparison & Confounder Management
            </h3>
            <span className="text-xs text-gray-400">Multi-Variable Drift Guard: Confounded if ≥3 variables change simultaneously</span>
          </div>

          <div className="bg-gray-900/60 border border-gray-800 rounded-lg p-4 space-y-4">
            <div className="text-xs text-gray-400">
              Valid causal comparison requires isolating variables between baseline and candidate scans. If multiple variables change simultaneously without controls, the investigation must stop inconclusively rather than manufacturing a false causal link.
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs text-gray-300">
                <thead className="bg-gray-900 text-gray-400 uppercase text-[10px] font-semibold border-b border-gray-800">
                  <tr>
                    <th className="px-4 py-2.5">Variable</th>
                    <th className="px-4 py-2.5">Baseline Scan</th>
                    <th className="px-4 py-2.5">Candidate Scan</th>
                    <th className="px-4 py-2.5">Status</th>
                    <th className="px-4 py-2.5">Confounder Risk</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-800">
                  {controlledVariables.map((v, idx) => (
                    <tr key={idx} className="hover:bg-gray-850/50">
                      <td className="px-4 py-2.5 font-mono text-indigo-300 font-medium">{v.variable}</td>
                      <td className="px-4 py-2.5 font-mono text-gray-400">{v.baseline}</td>
                      <td className="px-4 py-2.5 font-mono text-gray-200">{v.candidate}</td>
                      <td className="px-4 py-2.5">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-medium ${
                          v.status === 'MATCH' ? 'bg-emerald-950 text-emerald-300 border border-emerald-800' :
                          'bg-amber-950 text-amber-300 border border-amber-800'
                        }`}>
                          {v.status}
                        </span>
                      </td>
                      <td className="px-4 py-2.5 text-[11px] text-gray-400">
                        {v.isConfounder ? (
                          <span className="text-red-400 font-semibold flex items-center gap-1">
                            <AlertTriangle className="w-3 h-3" /> ACTIVE CONFOUNDER
                          </span>
                        ) : 'Controlled'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* Tab 5: Executed Tests & Evidence Ledger */}
      {activeTab === 'results' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <Layers className="w-4 h-4 text-indigo-400" />
              Executed Tests & Anti-Double-Counting Ledger
            </h3>
            <span className="text-xs text-gray-400">{testResults.length} test results recorded</span>
          </div>

          <div className="space-y-3">
            {testResults.map(res => (
              <div key={res.result_id} className="bg-gray-900/60 border border-gray-800 rounded-lg p-4 space-y-3">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-gray-800 pb-2">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-sm font-bold text-indigo-300">{res.result_id}</span>
                    <span className="text-xs px-2 py-0.5 rounded bg-gray-800 text-gray-300 font-mono">
                      {res.plan_id}
                    </span>
                    <span className={`text-xs px-2 py-0.5 rounded font-mono font-medium ${
                      res.outcome_category === 'SUPPORTS_HYPOTHESIS' ? 'bg-emerald-900/60 text-emerald-300 border border-emerald-700/50' :
                      res.outcome_category === 'CONTRADICTS_HYPOTHESIS' ? 'bg-red-900/60 text-red-300 border border-red-700/50' :
                      'bg-yellow-900/60 text-yellow-300 border border-yellow-700/50'
                    }`}>
                      {res.outcome_category}
                    </span>
                  </div>
                  <div className="text-xs text-gray-400">
                    Executed at: <span className="text-gray-300">{res.executed_at}</span>
                  </div>
                </div>

                <p className="text-xs text-gray-300">{res.notes}</p>

                <div className="flex flex-wrap items-center justify-between text-xs text-gray-400 pt-1 gap-2">
                  <div className="flex items-center gap-3">
                    <span>Mode: <code className="text-indigo-300 text-[11px]">{res.execution_mode}</code></span>
                    <span>Network: <code className="text-gray-300">{res.was_network_executed ? `YES (${res.request_count} req)` : 'NO (Offline)'}</code></span>
                  </div>
                  <div className="flex items-center gap-1.5 text-[11px] text-gray-500">
                    <ShieldCheck className="w-3.5 h-3.5 text-purple-400" />
                    <span>Evidence Hash: <code className="text-gray-400">{res.source_evidence_hashes[0]}</code></span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab 6: Inconclusive Stopping Report */}
      {activeTab === 'inconclusive' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <AlertOctagon className="w-4 h-4 text-yellow-400" />
              Structured Inconclusive Report
            </h3>
            <span className="text-xs px-2 py-0.5 rounded bg-yellow-900/50 text-yellow-300 border border-yellow-700/50 font-mono">
              {inconclusiveReport.stopping_reason}
            </span>
          </div>

          <div className="bg-gray-900/60 border border-gray-800 rounded-lg p-5 space-y-5">
            <div className="border-b border-gray-800 pb-3">
              <span className="text-xs text-gray-500 block">Stopping Evaluation Rationale:</span>
              <p className="text-xs text-gray-300 mt-1">
                Investigation for <code className="text-indigo-300">{inconclusiveReport.investigation_id}</code> terminated defensively because multi-variable drift was detected between scan runs. Rather than manufacturing a single root cause, Horizon transparently documents the boundaries of current knowledge.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="bg-gray-950/70 border border-gray-800 rounded p-4 space-y-2">
                <h4 className="text-xs font-semibold text-emerald-400 flex items-center gap-1.5">
                  <CheckCircle className="w-3.5 h-3.5" /> What Is Known (Empirically Observed Facts)
                </h4>
                <ul className="list-disc list-inside space-y-1 text-xs text-gray-300">
                  {inconclusiveReport.what_is_known.map((fact, idx) => (
                    <li key={idx}>{fact}</li>
                  ))}
                </ul>
              </div>

              <div className="bg-gray-950/70 border border-gray-800 rounded p-4 space-y-2">
                <h4 className="text-xs font-semibold text-amber-400 flex items-center gap-1.5">
                  <AlertTriangle className="w-3.5 h-3.5" /> What Remains Uncertain (Unresolved Ambiguity)
                </h4>
                <ul className="list-disc list-inside space-y-1 text-xs text-gray-300">
                  {inconclusiveReport.what_remains_uncertain.map((unc, idx) => (
                    <li key={idx}>{unc}</li>
                  ))}
                </ul>
              </div>
            </div>

            <div className="space-y-2">
              <h4 className="text-xs font-semibold text-indigo-300 flex items-center gap-1.5">
                <GitBranch className="w-3.5 h-3.5" /> Plausible Remaining Hypotheses
              </h4>
              <div className="space-y-1.5">
                {inconclusiveReport.plausible_hypotheses.map((hyp, idx) => (
                  <div key={idx} className="bg-gray-950/50 border border-gray-800/80 px-3 py-2 rounded text-xs text-gray-300">
                    {hyp}
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-indigo-950/30 border border-indigo-900/50 rounded p-4 space-y-2">
              <h4 className="text-xs font-semibold text-indigo-400 flex items-center gap-1.5">
                <ArrowRight className="w-3.5 h-3.5" /> Required Continuation Evidence
              </h4>
              <p className="text-xs text-gray-300">
                To resolve this investigation, an operator or subsequent scan must provide:
              </p>
              <ul className="list-disc list-inside space-y-1 text-xs text-indigo-200">
                {inconclusiveReport.required_continuation_evidence.map((req, idx) => (
                  <li key={idx}>{req}</li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
