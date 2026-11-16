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

export default function RootCauseCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview'); // 'overview', 'investigations', 'timeline', 'hypotheses', 'differential', 'recommendations'
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedInvestigation, setSelectedInvestigation] = useState(null);

  // Engine status
  const [status, setStatus] = useState({
    stageId: "HZN-335-ROOT-CAUSE",
    safetyInvariant: "HZN-335-CAUSAL-INTEGRITY",
    engineStatus: "OPERATIONAL",
    targetId: activeProject?.name || "target-api.corp.local",
    totalInvestigations: 3,
    rootCauseSupported: 1,
    candidateCausesIdentified: 1,
    inconclusiveCount: 1,
    totalHypotheses: 8,
    totalRecommendations: 6,
    lastUpdated: new Date().toISOString(),
  });

  // Mock Root-Cause Investigations
  const [investigations, setInvestigations] = useState([
    {
      investigation_id: "INV-RC-9812a01d",
      regression_id: "REG-334-001",
      invariant_id: "INVAR-WORKFLOW-PREREQUISITE-CHECKOUT",
      target_id: "target-api.corp.local",
      baseline_scan_id: "scan_20261015_01",
      candidate_scan_id: "scan_20261020_02",
      status: "ROOT_CAUSE_SUPPORTED",
      claim_level: "STRONGLY_SUPPORTED",
      summary: "Root cause supported (STRONGLY_SUPPORTED): Workflow Precondition Bypass — Order confirmation endpoint /api/order/confirm was invoked directly without required payment validation step.",
      primary_root_cause_hypothesis_id: "HYP-7f12bc09",
      timeline_event_count: 5,
      hypothesis_count: 3,
      recommendation_count: 2,
    },
    {
      investigation_id: "INV-RC-44bc91e2",
      regression_id: "REG-334-002",
      invariant_id: "INVAR-SESSION-POST-LOGOUT-REVOKED",
      target_id: "target-api.corp.local",
      baseline_scan_id: "scan_20261015_01",
      candidate_scan_id: "scan_20261020_02",
      status: "CANDIDATE_CAUSES_IDENTIFIED",
      claim_level: "CONSISTENT_WITH",
      summary: "Candidate explanations identified (CONSISTENT_WITH): Application Authorization Logic Change vs Incomplete Cache Eviction on /api/account/profile.",
      primary_root_cause_hypothesis_id: null,
      timeline_event_count: 4,
      hypothesis_count: 3,
      recommendation_count: 2,
    },
    {
      investigation_id: "INV-RC-11ef88ab",
      regression_id: "REG-334-004",
      invariant_id: "INVAR-PARAM-VALIDATION-INTEGRITY",
      target_id: "target-api.corp.local",
      baseline_scan_id: "scan_20261010_01",
      candidate_scan_id: "scan_20261020_02",
      status: "INCONCLUSIVE",
      claim_level: "ASSOCIATED_WITH",
      summary: "Investigation inconclusive: Multi-variable drift detected. Application build, scanner version, and role context all changed simultaneously between scans.",
      primary_root_cause_hypothesis_id: null,
      timeline_event_count: 6,
      hypothesis_count: 2,
      recommendation_count: 2,
    },
  ]);

  // Selected or Active Timeline Events
  const [timelineEvents, setTimelineEvents] = useState([
    {
      event_id: "TL-EVT-01",
      event_type: "INVARIANT_EVALUATION",
      timestamp: "2026-10-15T10:00:00Z",
      title: "Baseline Scan Invariant Satisfied",
      description: "INVAR-WORKFLOW-PREREQUISITE-CHECKOUT evaluated SATISFIED in scan_20261015_01.",
      source_stage: "stage334",
      source_record_id: "EVAL-scan1-order",
      clock_skew_flag: false,
      is_ambiguous_order: false,
    },
    {
      event_id: "TL-EVT-02",
      event_type: "APP_VERSION_CHANGE",
      timestamp: "2026-10-18T14:30:00Z",
      title: "Application Build Deploy (v2.4.1 -> v2.5.0)",
      description: "Checkout routing and middleware updated in application deployment v2.5.0.",
      source_stage: "deployment_telemetry",
      source_record_id: "deploy:v2.5.0",
      clock_skew_flag: false,
      is_ambiguous_order: false,
    },
    {
      event_id: "TL-EVT-03",
      event_type: "WORKFLOW_GRAPH_CHANGE",
      timestamp: "2026-10-20T08:15:00Z",
      title: "Workflow Sequence Bypass Observed",
      description: "Direct sequence explored from /api/products/search directly to /api/order/confirm.",
      source_stage: "stage333",
      source_record_id: "WSEQ-ORDER-BYPASS",
      clock_skew_flag: false,
      is_ambiguous_order: false,
    },
    {
      event_id: "TL-EVT-04",
      event_type: "INVARIANT_EVALUATION",
      timestamp: "2026-10-20T08:20:00Z",
      title: "Invariant Violated in Candidate Run",
      description: "Order confirmation completed without preceding payment verification step.",
      source_stage: "stage334",
      source_record_id: "EVAL-scan2-order",
      clock_skew_flag: false,
      is_ambiguous_order: false,
    },
    {
      event_id: "TL-EVT-05",
      event_type: "SECURITY_REGRESSION",
      timestamp: "2026-10-20T08:22:00Z",
      title: "Security Regression Confirmed (REG-334-001)",
      description: "Transition from SATISFIED in baseline to VIOLATED in comparison scan.",
      source_stage: "stage334",
      source_record_id: "REG-334-001",
      clock_skew_flag: false,
      is_ambiguous_order: false,
    },
  ]);

  // Competing Hypotheses for active investigation
  const [hypotheses, setHypotheses] = useState([
    {
      hypothesis_id: "HYP-7f12bc09",
      category: "APPLICATION_BEHAVIOR",
      explanation: "Workflow Sequence Precondition Bypass: Backend route /api/order/confirm omitted session state validation requiring prior payment confirmation.",
      disposition: "SUPPORTED",
      claim_level: "STRONGLY_SUPPORTED",
      confidence: 0.88,
      supporting_evidence: ["WSEQ-ORDER-BYPASS", "REG-334-001", "EVAL-scan2-order"],
      contradicting_evidence: [],
      missing_evidence: [],
    },
    {
      hypothesis_id: "HYP-99ca4412",
      category: "CONFIGURATION_DEPLOYMENT",
      explanation: "Application Build v2.5.0 Deployment: Release inadvertently dropped authorization filter middleware on checkout endpoints.",
      disposition: "PLAUSIBLE",
      claim_level: "CONSISTENT_WITH",
      confidence: 0.60,
      supporting_evidence: ["deploy:v2.5.0"],
      contradicting_evidence: [],
      missing_evidence: ["release_commit_log"],
    },
    {
      hypothesis_id: "HYP-11db55aa",
      category: "ANALYSIS_PIPELINE",
      explanation: "Scanner Crawl Path Artifact: Scanner explored a synthetic edge not reachable by human users.",
      disposition: "REJECTED",
      claim_level: "ASSOCIATED_WITH",
      confidence: 0.0,
      supporting_evidence: [],
      contradicting_evidence: ["reproduced_manual_trace_200"],
      rejection_reason: "Contradicted by direct observation: server returned 200 OK to standard browser request.",
    },
  ]);

  // Differential Comparison Variables
  const [differentialVars, setDifferentialVars] = useState([
    { variable: "target_scope", baseline: "target-api.corp.local", candidate: "target-api.corp.local", status: "COMPARABLE_IDENTICAL" },
    { variable: "endpoint_path", baseline: "/api/order/confirm", candidate: "/api/order/confirm", status: "COMPARABLE_IDENTICAL" },
    { variable: "http_method", baseline: "POST", candidate: "POST", status: "COMPARABLE_IDENTICAL" },
    { variable: "role_context", baseline: "customer", candidate: "customer", status: "COMPARABLE_IDENTICAL" },
    { variable: "app_version", baseline: "v2.4.1", candidate: "v2.5.0", status: "VARIABLE_CHANGED" },
    { variable: "scanner_version", baseline: "1.0.0", candidate: "1.0.0", status: "COMPARABLE_IDENTICAL" },
    { variable: "status_code", baseline: "200 (post-payment)", candidate: "200 (no-payment)", status: "VARIABLE_CHANGED" },
    { variable: "preceding_endpoints", baseline: "['/cart', '/payment']", candidate: "['/search']", status: "VARIABLE_CHANGED" },
  ]);

  // Safe Follow-Up Recommendations
  const [recommendations, setRecommendations] = useState([
    {
      id: "REC-001",
      title: "Inspect Stored Raw HTTP Trace for Order Confirmation",
      action_type: "INSPECT_STORED_SCAN",
      rationale: "Confirm whether payment token header was completely absent in candidate scan request.",
      budget: "0 (Offline)",
      is_offline: true,
      expected: "Verification that request headers contained no authorization or payment receipt hashes.",
    },
    {
      id: "REC-002",
      title: "Controlled Non-Destructive Session Replay",
      action_type: "AUTH_CONTEXT_REPLAY",
      rationale: "Verify whether unauthenticated requests receive 401 while un-paid requests receive 200.",
      budget: "2 Requests",
      is_offline: false,
      expected: "Differential response status confirming that authentication holds but payment check is skipped.",
    },
  ]);

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 p-6 overflow-y-auto">
      {/* Top Banner / Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-6 border-b border-slate-800">
        <div>
          <div className="flex items-center gap-3">
            <div className="p-2 bg-indigo-950/80 border border-indigo-700/60 rounded-lg text-indigo-400">
              <Compass className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-2xl font-bold tracking-tight text-white">
                  Security Regression Root-Cause Analysis
                </h1>
                <span className="px-2 py-0.5 text-xs font-semibold rounded bg-indigo-900/60 border border-indigo-500/40 text-indigo-300">
                  STAGE 335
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
            onClick={() => onNavigate && onNavigate('workflow_invariants')}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-medium bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-300 transition-colors"
          >
            <Scale className="w-3.5 h-3.5" />
            Stage 334 Workflow Invariants
          </button>
          <button
            onClick={() => {
              setStatus(prev => ({ ...prev, lastUpdated: new Date().toISOString() }));
            }}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-medium bg-indigo-600 hover:bg-indigo-500 text-white transition-colors"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Re-Analyze Regressions
          </button>
        </div>
      </div>

      {/* Metric Cards */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-3 my-6">
        <div className="bg-slate-900/90 border border-slate-800 rounded-lg p-3">
          <div className="text-xs text-slate-400 font-medium">Total Investigations</div>
          <div className="text-2xl font-bold text-white mt-1">{status.totalInvestigations}</div>
          <div className="text-[11px] text-slate-500 mt-0.5 font-mono">From Stage 334 Regressions</div>
        </div>

        <div className="bg-slate-900/90 border border-emerald-950/40 rounded-lg p-3 bg-emerald-950/10">
          <div className="text-xs text-emerald-300 font-medium">Root Cause Supported</div>
          <div className="text-2xl font-bold text-emerald-400 mt-1">{status.rootCauseSupported}</div>
          <div className="text-[11px] text-emerald-300/70 mt-0.5 font-mono">Strong Evidence</div>
        </div>

        <div className="bg-slate-900/90 border border-indigo-950/40 rounded-lg p-3 bg-indigo-950/10">
          <div className="text-xs text-indigo-300 font-medium">Active Hypotheses</div>
          <div className="text-2xl font-bold text-indigo-400 mt-1">{status.totalHypotheses}</div>
          <div className="text-[11px] text-indigo-300/70 mt-0.5 font-mono">Competing Explanations</div>
        </div>

        <div className="bg-slate-900/90 border border-amber-950/40 rounded-lg p-3 bg-amber-950/10">
          <div className="text-xs text-amber-300 font-medium">Inconclusive Rate</div>
          <div className="text-2xl font-bold text-amber-400 mt-1">33.3%</div>
          <div className="text-[11px] text-amber-300/70 mt-0.5 font-mono">Multi-Variable Guard</div>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-lg p-3">
          <div className="text-xs text-slate-400 font-medium">Safe Recommendations</div>
          <div className="text-2xl font-bold text-slate-300 mt-1">{status.totalRecommendations}</div>
          <div className="text-[11px] text-slate-500 mt-0.5 font-mono">Offline-First Followups</div>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex border-b border-slate-800 gap-1 mb-6">
        {[
          { id: 'overview', label: 'Investigation Overview', icon: Compass },
          { id: 'timeline', label: 'Event Timeline', icon: Clock },
          { id: 'hypotheses', label: 'Competing Hypotheses', icon: GitBranch },
          { id: 'differential', label: 'Controlled Differential', icon: GitCompare },
          { id: 'recommendations', label: 'Safe Follow-ups', icon: ShieldCheck },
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
          {/* Active Investigations */}
          <div className="bg-slate-900 border border-slate-800 rounded-lg p-4">
            <h2 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <ShieldAlert className="w-4 h-4 text-indigo-400" />
              Active Regression Investigations
            </h2>

            <div className="space-y-3">
              {investigations.map(inv => (
                <div
                  key={inv.investigation_id}
                  className="bg-slate-950 border border-slate-800 rounded-lg p-4 hover:border-indigo-600/50 transition-colors"
                >
                  <div className="flex items-start justify-between">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-xs font-bold text-indigo-400">{inv.investigation_id}</span>
                        <span className="text-xs text-slate-300 font-semibold">{inv.invariant_id}</span>
                        <span className={`px-1.5 py-0.2 rounded text-[10px] font-mono border ${
                          inv.status === 'ROOT_CAUSE_SUPPORTED'
                            ? 'bg-emerald-950 text-emerald-400 border-emerald-800'
                            : inv.status === 'INCONCLUSIVE'
                            ? 'bg-amber-950 text-amber-400 border-amber-800'
                            : 'bg-indigo-950 text-indigo-400 border-indigo-800'
                        }`}>
                          {inv.status}
                        </span>
                        <span className="px-1.5 py-0.2 rounded text-[10px] font-mono bg-slate-900 text-slate-400 border border-slate-800">
                          {inv.claim_level}
                        </span>
                      </div>

                      <p className="text-xs text-slate-300 mt-2 leading-relaxed">{inv.summary}</p>

                      <div className="flex items-center gap-4 mt-3 text-[11px] text-slate-500 font-mono">
                        <span>Regression Ref: {inv.regression_id}</span>
                        <span>Scan Window: {inv.baseline_scan_id} → {inv.candidate_scan_id}</span>
                        <span>Timeline: {inv.timeline_event_count} events</span>
                        <span>Hypotheses: {inv.hypothesis_count}</span>
                      </div>
                    </div>

                    <button
                      onClick={() => {
                        setSelectedInvestigation(inv);
                        setActiveTab('hypotheses');
                      }}
                      className="px-3 py-1.5 text-xs font-medium rounded bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition-colors"
                    >
                      Inspect Evidence
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Epistemic Discipline Mandate */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-4">
              <div className="flex items-center gap-2 text-indigo-400 text-xs font-bold mb-2">
                <CheckCircle className="w-4 h-4" />
                CORRELATION != CAUSATION MANDATE
              </div>
              <p className="text-xs text-slate-300 leading-relaxed">
                The engine distinguishes observed temporal sequences from causal mechanisms. A candidate cause is never declared 
                <span className="text-emerald-400 font-mono"> CONFIRMED</span> merely because it followed a change chronologically. Competing hypotheses are explicitly evaluated and preserved.
              </p>
            </div>

            <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-4">
              <div className="flex items-center gap-2 text-amber-400 text-xs font-bold mb-2">
                <AlertTriangle className="w-4 h-4" />
                MULTI-VARIABLE DRIFT SAFEGUARD
              </div>
              <p className="text-xs text-slate-300 leading-relaxed">
                When three or more independent variables shift simultaneously between scans (e.g. app build, scanner version, and role context), 
                the differential comparison is strictly marked <span className="text-amber-400 font-mono">INCONCLUSIVE</span> to avoid arbitrary attribution.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Tab: Timeline */}
      {activeTab === 'timeline' && (
        <div className="space-y-4">
          <div className="bg-slate-900 border border-slate-800 rounded-lg p-4">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="text-sm font-semibold text-white">Regression Event Chronology</h3>
                <p className="text-xs text-slate-400 mt-0.5">
                  Ordered sequence of events surrounding regression INV-RC-9812a01d.
                </p>
              </div>
              <span className="text-xs font-mono text-slate-400">{timelineEvents.length} chronological events</span>
            </div>

            <div className="relative pl-6 space-y-6 before:absolute before:left-2.5 before:top-2 before:bottom-2 before:w-0.5 before:bg-slate-800">
              {timelineEvents.map((evt, idx) => (
                <div key={evt.event_id} className="relative">
                  <div className="absolute -left-6 top-1 w-3 h-3 rounded-full bg-indigo-500 border-2 border-slate-950" />
                  <div className="bg-slate-950 border border-slate-800 rounded-lg p-3">
                    <div className="flex items-center justify-between mb-1">
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-bold text-white">{evt.title}</span>
                        <span className="px-1.5 py-0.2 rounded text-[10px] font-mono bg-slate-900 text-indigo-400 border border-indigo-900/60">
                          {evt.event_type}
                        </span>
                      </div>
                      <span className="text-[11px] font-mono text-slate-500">{evt.timestamp}</span>
                    </div>
                    <p className="text-xs text-slate-300">{evt.description}</p>
                    <div className="mt-2 text-[10px] font-mono text-slate-500">
                      Source: {evt.source_stage} ({evt.source_record_id})
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Tab: Hypotheses */}
      {activeTab === 'hypotheses' && (
        <div className="space-y-4">
          <div className="bg-slate-900 border border-slate-800 rounded-lg p-4">
            <h3 className="text-sm font-semibold text-white mb-1">Competing-Hypothesis Matrix</h3>
            <p className="text-xs text-slate-400 mb-4">
              Evaluated explanations for regression REG-334-001 (Payment Precondition Bypass).
            </p>

            <div className="space-y-3">
              {hypotheses.map(h => (
                <div key={h.hypothesis_id} className="bg-slate-950 border border-slate-800 rounded-lg p-4">
                  <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-bold text-indigo-400">{h.hypothesis_id}</span>
                      <span className="px-1.5 py-0.2 rounded text-[10px] font-mono bg-slate-900 text-slate-300 border border-slate-800">
                        {h.category}
                      </span>
                      <span className={`px-2 py-0.5 rounded text-xs font-mono font-bold ${
                        h.disposition === 'SUPPORTED'
                          ? 'bg-emerald-950 text-emerald-400 border border-emerald-800'
                          : h.disposition === 'REJECTED'
                          ? 'bg-rose-950 text-rose-400 border border-rose-800'
                          : 'bg-amber-950 text-amber-400 border border-amber-800'
                      }`}>
                        {h.disposition}
                      </span>
                    </div>
                    <span className="text-xs font-mono text-slate-400">
                      Confidence: {(h.confidence * 100).toFixed(0)}% ({h.claim_level})
                    </span>
                  </div>

                  <p className="text-xs text-slate-200 mb-3 leading-relaxed">{h.explanation}</p>

                  {h.rejection_reason && (
                    <div className="p-2 bg-rose-950/20 border border-rose-900/40 rounded text-xs text-rose-300 mb-3 font-mono">
                      {h.rejection_reason}
                    </div>
                  )}

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-[11px] font-mono bg-slate-900 p-2.5 rounded border border-slate-800/80">
                    <div>
                      <div className="text-slate-500 mb-1">Supporting Observations:</div>
                      <div className="text-emerald-400">
                        {h.supporting_evidence.length > 0 ? h.supporting_evidence.join(', ') : 'None'}
                      </div>
                    </div>
                    <div>
                      <div className="text-slate-500 mb-1">Contradicting Observations:</div>
                      <div className="text-rose-400">
                        {h.contradicting_evidence.length > 0 ? h.contradicting_evidence.join(', ') : 'None'}
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Tab: Differential */}
      {activeTab === 'differential' && (
        <div className="space-y-4">
          <div className="bg-slate-900 border border-slate-800 rounded-lg p-4">
            <h3 className="text-sm font-semibold text-white mb-1">Controlled-Variable Comparison Grid</h3>
            <p className="text-xs text-slate-400 mb-4">
              Differential breakdown between scan_20261015_01 (Baseline) and scan_20261020_02 (Candidate).
            </p>

            <table className="w-full text-left text-xs">
              <thead className="bg-slate-950/80 text-slate-400 font-mono border-b border-slate-800">
                <tr>
                  <th className="py-2.5 px-3">Variable Name</th>
                  <th className="py-2.5 px-3">Baseline Run</th>
                  <th className="py-2.5 px-3">Candidate Run</th>
                  <th className="py-2.5 px-3">Comparison Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {differentialVars.map(v => (
                  <tr key={v.variable} className="hover:bg-slate-800/40">
                    <td className="py-2.5 px-3 font-mono font-semibold text-slate-200">{v.variable}</td>
                    <td className="py-2.5 px-3 font-mono text-slate-400">{v.baseline}</td>
                    <td className="py-2.5 px-3 font-mono text-slate-300">{v.candidate}</td>
                    <td className="py-2.5 px-3">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-mono font-semibold ${
                        v.status === 'COMPARABLE_IDENTICAL'
                          ? 'bg-emerald-950 text-emerald-400 border border-emerald-800'
                          : v.status === 'VARIABLE_CHANGED'
                          ? 'bg-indigo-950 text-indigo-400 border border-indigo-800'
                          : 'bg-amber-950 text-amber-400 border border-amber-800'
                      }`}>
                        {v.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab: Recommendations */}
      {activeTab === 'recommendations' && (
        <div className="space-y-4">
          <div className="bg-slate-900 border border-slate-800 rounded-lg p-4">
            <h3 className="text-sm font-semibold text-white mb-1">Safe Follow-Up Investigation Steps</h3>
            <p className="text-xs text-slate-400 mb-4">
              Prioritizes offline analysis of stored telemetry within authorized request budgets.
            </p>

            <div className="space-y-3">
              {recommendations.map(r => (
                <div key={r.id} className="bg-slate-950 border border-slate-800 rounded-lg p-4">
                  <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-bold text-indigo-400">{r.id}</span>
                      <span className="text-xs font-semibold text-white">{r.title}</span>
                    </div>
                    <span className="px-2 py-0.5 rounded text-xs font-mono bg-slate-900 text-slate-300 border border-slate-800">
                      Budget: {r.budget}
                    </span>
                  </div>

                  <p className="text-xs text-slate-300 mb-2">{r.rationale}</p>
                  <div className="text-[11px] font-mono text-indigo-300 bg-slate-900 p-2 rounded border border-slate-800">
                    Expected Discriminating Observation: {r.expected}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
