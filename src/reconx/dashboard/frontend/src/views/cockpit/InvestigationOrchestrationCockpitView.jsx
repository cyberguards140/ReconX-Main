import React, { useState, useEffect } from 'react';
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
  GitCommit,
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
  TrendingUp,
  XCircle,
  Zap,
} from 'lucide-react';

export default function InvestigationOrchestrationCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview'); // 'overview', 'plans', 'replanning', 'graph', 'uncertainty'
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedPlanId, setSelectedPlanId] = useState('PLAN-4a9f1b2c');
  const [allowNetworkAuth, setAllowNetworkAuth] = useState(false);
  const [executingStep, setExecutingStep] = useState(false);

  // Engine Summary State
  const [summary, setSummary] = useState({
    stageId: "HZN-337-ORCHESTRATION",
    safetyInvariant: "HZN-337-EVIDENTIARY-ORCHESTRATION",
    engineStatus: "OPERATIONAL",
    targetId: activeProject?.name || "api.target.local",
    totalPlans: 3,
    activePlansCount: 1,
    completedPlansCount: 1,
    inconclusivePlansCount: 1,
    totalTasksProposed: 14,
    totalTasksCompleted: 9,
    offlineTasksCount: 12,
    networkTasksCount: 2,
    networkRequestsUsed: 1,
    replanEventsCount: 4,
    lastUpdated: new Date().toISOString(),
  });

  // Sample Plans
  const [plans, setPlans] = useState([
    {
      plan_id: "PLAN-4a9f1b2c",
      target_id: activeProject?.name || "api.target.local",
      objective: "Discriminate checkout privilege escalation vs scanner normalization artifact",
      status: "ACTIVE",
      approval_state: "APPROVED",
      stopping_reason: null,
      requests_used: 1,
      max_request_budget: 2,
      created_at: "2026-10-20T04:15:00Z",
      updated_at: "2026-10-20T04:30:00Z",
      hypotheses: [
        { id: "HYP-APP-REGRESSION", title: "Checkout role enforcement regression", confidence: 0.72 },
        { id: "HYP-SCANNER-ARTIFACT", title: "Scanner normalization parameter dropped", confidence: 0.28 },
      ],
      tasks: [
        {
          task_id: "TASK-81f01",
          task_type: "OFFLINE_EVIDENCE_INSPECTION",
          objective: "Inspect raw response headers for role metadata in EV-001",
          execution_mode: "OFFLINE_ANALYSIS",
          priority_score: 560,
          status: "COMPLETED",
          request_budget: 0,
          information_value: 0.60,
        },
        {
          task_id: "TASK-81f02",
          task_type: "PARSER_NORMALIZER_REANALYSIS",
          objective: "Re-parse role parameter across raw traces using standard AST normalizer",
          execution_mode: "OFFLINE_ANALYSIS",
          priority_score: 470,
          status: "COMPLETED",
          request_budget: 0,
          information_value: 0.70,
        },
        {
          task_id: "TASK-81f03",
          task_type: "WORKFLOW_INVARIANT_EVALUATION",
          objective: "Evaluate AUTH_BOUNDARY invariant on checkout workflow transitions",
          execution_mode: "OFFLINE_ANALYSIS",
          priority_score: 280,
          status: "COMPLETED",
          request_budget: 0,
          information_value: 0.80,
        },
        {
          task_id: "TASK-81f04",
          task_type: "HYPOTHESIS_DISCRIMINATION_EVAL",
          objective: "Run Stage 336 discrimination matrix on regression vs artifact",
          execution_mode: "DELEGATED_ANALYSIS",
          priority_score: 235,
          status: "COMPLETED",
          request_budget: 0,
          information_value: 0.85,
        },
        {
          task_id: "TASK-81f05",
          task_type: "AUTHORIZED_BOUNDED_NETWORK_VALIDATION",
          objective: "Execute authorized read-only GET probe against /api/v1/checkout/verify",
          execution_mode: "BOUNDED_NETWORK_VALIDATION",
          priority_score: 140,
          status: "READY",
          request_budget: 1,
          information_value: 0.90,
          requires_authorization: true,
          is_authorized: false,
        },
      ],
      revisions: [
        {
          revision_id: "REV-101",
          trigger_event: "TASK_SUCCEEDED",
          trigger_reason: "Evidence inspection verified authorization header mismatch",
          previous_task_count: 4,
          new_task_count: 5,
          timestamp: "2026-10-20T04:20:00Z",
        },
        {
          revision_id: "REV-102",
          trigger_event: "HYPOTHESIS_CONFIRMED",
          trigger_reason: "Parser reanalysis ruled out normalization discrepancy",
          previous_task_count: 5,
          new_task_count: 5,
          timestamp: "2026-10-20T04:28:00Z",
        },
      ],
      unresolved_questions: [
        "Does the target reject forged session tokens under live TLS renegotiation?",
      ],
      limitations: [
        "Network probe budget capped at <= 2 read-only requests under local-first policy.",
      ],
    },
    {
      plan_id: "PLAN-99b3c4d5",
      target_id: activeProject?.name || "api.target.local",
      objective: "Evaluate session lifecycle invariant violation in OAuth redirect",
      status: "COMPLETED",
      approval_state: "APPROVED",
      stopping_reason: "DECISIVE_HYPOTHESIS_DISCRIMINATED",
      requests_used: 0,
      max_request_budget: 2,
      created_at: "2026-10-19T21:00:00Z",
      updated_at: "2026-10-19T21:40:00Z",
      hypotheses: [
        { id: "HYP-STATE-LEAK", title: "OAuth state parameter leakage in referrer", confidence: 0.92 },
      ],
      tasks: [],
      revisions: [],
      unresolved_questions: [],
      limitations: [],
    },
    {
      plan_id: "PLAN-12c8e9f0",
      target_id: activeProject?.name || "api.target.local",
      objective: "Historical regression comparison on legacy telemetry",
      status: "INCONCLUSIVE",
      approval_state: "APPROVED",
      stopping_reason: "INCONCLUSIVE_PERSISTENT_AMBIGUITY",
      requests_used: 0,
      max_request_budget: 2,
      created_at: "2026-10-19T18:00:00Z",
      updated_at: "2026-10-19T18:30:00Z",
      hypotheses: [
        { id: "HYP-CONF-1", title: "Candidate A", confidence: 0.51 },
        { id: "HYP-CONF-2", title: "Candidate B", confidence: 0.49 },
      ],
      tasks: [],
      revisions: [],
      unresolved_questions: ["Offline evidence saturated; live probe ungranted."],
      limitations: ["No further evidence could be gathered offline."],
    },
  ]);

  const selectedPlan = plans.find((p) => p.plan_id === selectedPlanId) || plans[0];

  const handleStepNext = () => {
    if (!selectedPlan) return;
    setExecutingStep(true);
    setTimeout(() => {
      setPlans((prev) =>
        prev.map((p) => {
          if (p.plan_id !== selectedPlan.plan_id) return p;
          const updatedTasks = p.tasks.map((t) => {
            if (t.status === 'READY') {
              return { ...t, status: 'COMPLETED' };
            }
            return t;
          });
          return {
            ...p,
            tasks: updatedTasks,
            status: 'COMPLETED',
            stopping_reason: 'DECISIVE_HYPOTHESIS_DISCRIMINATED',
            revisions: [
              ...p.revisions,
              {
                revision_id: `REV-${Date.now().toString(16).slice(-4)}`,
                trigger_event: 'TASK_SUCCEEDED',
                trigger_reason: 'Bounded validation executed; decisive evidence acquired',
                previous_task_count: p.tasks.length,
                new_task_count: p.tasks.length,
                timestamp: new Date().toISOString(),
              },
            ],
          };
        })
      );
      setExecutingStep(false);
    }, 400);
  };

  const handleToggleNetworkAuth = () => {
    setAllowNetworkAuth(!allowNetworkAuth);
    if (!selectedPlan) return;
    setPlans((prev) =>
      prev.map((p) => {
        if (p.plan_id !== selectedPlan.plan_id) return p;
        return {
          ...p,
          tasks: p.tasks.map((t) =>
            t.execution_mode === 'BOUNDED_NETWORK_VALIDATION'
              ? { ...t, is_authorized: !allowNetworkAuth }
              : t
          ),
        };
      })
    );
  };

  return (
    <div style={{ padding: '24px', backgroundColor: '#0d1117', minHeight: '100vh', color: '#c9d1d9', fontFamily: 'system-ui, -apple-system, sans-serif' }}>
      {/* Top Banner */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px', borderBottom: '1px solid #30363d', paddingBottom: '16px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <h1 style={{ margin: 0, fontSize: '24px', fontWeight: 600, color: '#58a6ff' }}>
              Investigation Orchestration & Planning Engine
            </h1>
            <span style={{ fontSize: '11px', padding: '3px 8px', borderRadius: '12px', backgroundColor: '#1f6feb22', color: '#58a6ff', border: '1px solid #1f6feb55', fontWeight: 600 }}>
              {summary.stageId}
            </span>
            <span style={{ fontSize: '11px', padding: '3px 8px', borderRadius: '12px', backgroundColor: '#23863622', color: '#3fb950', border: '1px solid #23863655', fontWeight: 600 }}>
              {summary.safetyInvariant}
            </span>
          </div>
          <p style={{ margin: '6px 0 0', fontSize: '13px', color: '#8b949e' }}>
            Local-first, evidence-guided adaptive planning. Preserves uncertainty, enforces strict budget limits (≤ 2 requests), and orders investigation tasks by information value.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
          <button
            onClick={() => window.location.reload()}
            style={{ display: 'flex', alignItems: 'center', gap: '6px', padding: '6px 12px', backgroundColor: '#21262d', color: '#c9d1d9', border: '1px solid #30363d', borderRadius: '6px', fontSize: '12px', cursor: 'pointer' }}
          >
            <RefreshCw size={14} /> Refresh
          </button>
        </div>
      </div>

      {/* Metrics Row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '16px', marginBottom: '24px' }}>
        <div style={{ backgroundColor: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#8b949e', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Compass size={14} /> Total Plans
          </div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#f0f6fc', marginTop: '6px' }}>{summary.totalPlans}</div>
          <div style={{ fontSize: '11px', color: '#3fb950', marginTop: '4px' }}>{summary.activePlansCount} Active</div>
        </div>

        <div style={{ backgroundColor: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#8b949e', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <CheckCircle size={14} /> Tasks Completed
          </div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#f0f6fc', marginTop: '6px' }}>{summary.totalTasksCompleted} / {summary.totalTasksProposed}</div>
          <div style={{ fontSize: '11px', color: '#8b949e', marginTop: '4px' }}>{summary.offlineTasksCount} Offline Tasks</div>
        </div>

        <div style={{ backgroundColor: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#8b949e', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Lock size={14} /> Network Budget
          </div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#f0f6fc', marginTop: '6px' }}>{summary.networkRequestsUsed} / 2</div>
          <div style={{ fontSize: '11px', color: '#d29922', marginTop: '4px' }}>Strict Capped (≤ 2 reqs)</div>
        </div>

        <div style={{ backgroundColor: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#8b949e', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <GitCommit size={14} /> Re-plan Events
          </div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#f0f6fc', marginTop: '6px' }}>{summary.replanEventsCount}</div>
          <div style={{ fontSize: '11px', color: '#58a6ff', marginTop: '4px' }}>Audit Ledger Intact</div>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', borderBottom: '1px solid #30363d', gap: '16px', marginBottom: '20px' }}>
        {[
          { id: 'overview', label: 'Plan Cockpit & Tasks', icon: Layers },
          { id: 'replanning', label: 'Adaptive Revision Ledger', icon: GitCommit },
          { id: 'uncertainty', label: 'Uncertainty & Preserved Ambiguity', icon: Scale },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '10px 4px',
                background: 'none',
                border: 'none',
                borderBottom: isActive ? '2px solid #58a6ff' : '2px solid transparent',
                color: isActive ? '#f0f6fc' : '#8b949e',
                fontWeight: isActive ? 600 : 400,
                fontSize: '13px',
                cursor: 'pointer',
              }}
            >
              <Icon size={16} /> {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab 1: Overview & Active Plan Details */}
      {activeTab === 'overview' && (
        <div style={{ display: 'grid', gridTemplateColumns: '320px 1fr', gap: '24px' }}>
          {/* Plan Selector Sidebar */}
          <div style={{ backgroundColor: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '16px' }}>
            <div style={{ fontSize: '13px', fontWeight: 600, color: '#f0f6fc', marginBottom: '12px' }}>Investigation Plans</div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {plans.map((p) => (
                <div
                  key={p.plan_id}
                  onClick={() => setSelectedPlanId(p.plan_id)}
                  style={{
                    padding: '10px',
                    borderRadius: '6px',
                    backgroundColor: selectedPlan?.plan_id === p.plan_id ? '#21262d' : '#0d1117',
                    border: selectedPlan?.plan_id === p.plan_id ? '1px solid #58a6ff' : '1px solid #30363d',
                    cursor: 'pointer',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontSize: '12px', fontWeight: 600, color: '#58a6ff' }}>{p.plan_id}</span>
                    <span style={{ fontSize: '10px', padding: '2px 6px', borderRadius: '10px', backgroundColor: p.status === 'COMPLETED' ? '#23863622' : (p.status === 'ACTIVE' ? '#1f6feb22' : '#d2992222'), color: p.status === 'COMPLETED' ? '#3fb950' : (p.status === 'ACTIVE' ? '#58a6ff' : '#d29922') }}>
                      {p.status}
                    </span>
                  </div>
                  <div style={{ fontSize: '12px', color: '#c9d1d9', marginTop: '6px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {p.objective}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Active Plan Tasks & Orchestration Panel */}
          <div style={{ backgroundColor: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '20px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '16px' }}>
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <h2 style={{ margin: 0, fontSize: '18px', fontWeight: 600, color: '#f0f6fc' }}>{selectedPlan.plan_id}</h2>
                  <span style={{ fontSize: '11px', padding: '2px 8px', borderRadius: '10px', backgroundColor: '#30363d', color: '#c9d1d9' }}>
                    Approval: {selectedPlan.approval_state}
                  </span>
                  {selectedPlan.stopping_reason && (
                    <span style={{ fontSize: '11px', padding: '2px 8px', borderRadius: '10px', backgroundColor: '#23863622', color: '#3fb950' }}>
                      Stopped: {selectedPlan.stopping_reason}
                    </span>
                  )}
                </div>
                <div style={{ fontSize: '13px', color: '#8b949e', marginTop: '4px' }}>
                  Objective: {selectedPlan.objective}
                </div>
              </div>

              {/* Action Buttons */}
              <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
                <label style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '12px', color: '#c9d1d9', cursor: 'pointer' }}>
                  <input
                    type="checkbox"
                    checked={allowNetworkAuth}
                    onChange={handleToggleNetworkAuth}
                    style={{ cursor: 'pointer' }}
                  />
                  Authorize Network Probe
                </label>
                <button
                  onClick={handleStepNext}
                  disabled={executingStep || selectedPlan.status !== 'ACTIVE'}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    padding: '6px 14px',
                    backgroundColor: selectedPlan.status === 'ACTIVE' ? '#238636' : '#21262d',
                    color: '#ffffff',
                    border: 'none',
                    borderRadius: '6px',
                    fontSize: '12px',
                    fontWeight: 600,
                    cursor: selectedPlan.status === 'ACTIVE' ? 'pointer' : 'not-allowed',
                  }}
                >
                  <Play size={14} /> {executingStep ? 'Executing...' : 'Step Next Task'}
                </button>
              </div>
            </div>

            {/* Hypotheses Confidence Pool */}
            <div style={{ backgroundColor: '#0d1117', border: '1px solid #30363d', borderRadius: '6px', padding: '12px', marginBottom: '20px' }}>
              <div style={{ fontSize: '12px', fontWeight: 600, color: '#8b949e', marginBottom: '8px' }}>Active Hypotheses Pool</div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                {selectedPlan.hypotheses.map((h) => (
                  <div key={h.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '8px', backgroundColor: '#161b22', borderRadius: '4px' }}>
                    <div style={{ fontSize: '12px', color: '#f0f6fc' }}>{h.title}</div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <div style={{ width: '60px', height: '6px', backgroundColor: '#30363d', borderRadius: '3px', overflow: 'hidden' }}>
                        <div style={{ width: `${Math.round(h.confidence * 100)}%`, height: '100%', backgroundColor: h.confidence > 0.6 ? '#238636' : '#58a6ff' }} />
                      </div>
                      <span style={{ fontSize: '11px', fontWeight: 600, color: '#c9d1d9' }}>{(h.confidence * 100).toFixed(0)}%</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Task Table */}
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '12px' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid #30363d', color: '#8b949e', textAlign: 'left' }}>
                  <th style={{ padding: '8px' }}>Priority</th>
                  <th style={{ padding: '8px' }}>Task ID</th>
                  <th style={{ padding: '8px' }}>Task Type</th>
                  <th style={{ padding: '8px' }}>Objective</th>
                  <th style={{ padding: '8px' }}>Mode</th>
                  <th style={{ padding: '8px' }}>Status</th>
                </tr>
              </thead>
              <tbody>
                {selectedPlan.tasks.map((task) => (
                  <tr key={task.task_id} style={{ borderBottom: '1px solid #21262d' }}>
                    <td style={{ padding: '10px 8px', fontWeight: 600, color: '#d29922' }}>{task.priority_score}</td>
                    <td style={{ padding: '10px 8px', color: '#58a6ff' }}>{task.task_id}</td>
                    <td style={{ padding: '10px 8px', color: '#8b949e' }}>{task.task_type}</td>
                    <td style={{ padding: '10px 8px', color: '#f0f6fc', maxWidth: '300px' }}>{task.objective}</td>
                    <td style={{ padding: '10px 8px' }}>
                      <span style={{ fontSize: '10px', padding: '2px 6px', borderRadius: '10px', backgroundColor: task.execution_mode === 'BOUNDED_NETWORK_VALIDATION' ? '#d2992222' : '#21262d', color: task.execution_mode === 'BOUNDED_NETWORK_VALIDATION' ? '#d29922' : '#c9d1d9' }}>
                        {task.execution_mode}
                      </span>
                    </td>
                    <td style={{ padding: '10px 8px' }}>
                      <span style={{ fontSize: '10px', padding: '2px 6px', borderRadius: '10px', backgroundColor: task.status === 'COMPLETED' ? '#23863622' : (task.status === 'READY' ? '#1f6feb22' : '#21262d'), color: task.status === 'COMPLETED' ? '#3fb950' : (task.status === 'READY' ? '#58a6ff' : '#8b949e') }}>
                        {task.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab 2: Adaptive Revision Ledger */}
      {activeTab === 'replanning' && (
        <div style={{ backgroundColor: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '20px' }}>
          <h3 style={{ margin: '0 0 16px', fontSize: '15px', color: '#f0f6fc' }}>Adaptive Re-planning Audit Ledger ({selectedPlan.plan_id})</h3>
          <p style={{ fontSize: '13px', color: '#8b949e', marginBottom: '16px' }}>
            Append-only record of all dynamic re-planning events triggered by task execution results, new evidence discoveries, or safety stops.
          </p>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {selectedPlan.revisions.map((rev) => (
              <div key={rev.revision_id} style={{ display: 'flex', alignItems: 'flex-start', gap: '16px', padding: '12px', backgroundColor: '#0d1117', border: '1px solid #30363d', borderRadius: '6px' }}>
                <div style={{ padding: '6px', borderRadius: '6px', backgroundColor: '#1f6feb22', color: '#58a6ff' }}>
                  <GitCommit size={16} />
                </div>
                <div style={{ flex: 1 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontSize: '13px', fontWeight: 600, color: '#f0f6fc' }}>{rev.trigger_event}</span>
                    <span style={{ fontSize: '11px', color: '#8b949e' }}>{rev.timestamp}</span>
                  </div>
                  <div style={{ fontSize: '12px', color: '#c9d1d9', marginTop: '4px' }}>{rev.trigger_reason}</div>
                  <div style={{ fontSize: '11px', color: '#8b949e', marginTop: '6px' }}>
                    Tasks Adjusted: {rev.previous_task_count} → {rev.new_task_count}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab 3: Preserved Uncertainty & Limitations */}
      {activeTab === 'uncertainty' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
          <div style={{ backgroundColor: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '20px' }}>
            <h3 style={{ margin: '0 0 12px', fontSize: '15px', color: '#f0f6fc', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Scale size={16} color="#d29922" /> Unresolved Security Questions
            </h3>
            <p style={{ fontSize: '12px', color: '#8b949e', marginBottom: '16px' }}>
              Questions that remain open without active speculation or manufactured certainty.
            </p>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {selectedPlan.unresolved_questions.length > 0 ? (
                selectedPlan.unresolved_questions.map((q, idx) => (
                  <div key={idx} style={{ padding: '10px', backgroundColor: '#0d1117', border: '1px solid #30363d', borderRadius: '6px', fontSize: '12px', color: '#c9d1d9' }}>
                    {q}
                  </div>
                ))
              ) : (
                <div style={{ fontSize: '12px', color: '#3fb950' }}>No unresolved questions; plan achieved decisive discrimination.</div>
              )}
            </div>
          </div>

          <div style={{ backgroundColor: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '20px' }}>
            <h3 style={{ margin: '0 0 12px', fontSize: '15px', color: '#f0f6fc', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Shield size={16} color="#58a6ff" /> Operational Limitations & Guardrails
            </h3>
            <p style={{ fontSize: '12px', color: '#8b949e', marginBottom: '16px' }}>
              Boundary conditions enforced during this investigation plan.
            </p>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {selectedPlan.limitations.map((limit, idx) => (
                <div key={idx} style={{ padding: '10px', backgroundColor: '#0d1117', border: '1px solid #30363d', borderRadius: '6px', fontSize: '12px', color: '#c9d1d9' }}>
                  {limit}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
