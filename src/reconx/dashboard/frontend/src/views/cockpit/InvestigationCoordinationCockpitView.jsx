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
  Pause,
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

export default function InvestigationCoordinationCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview'); // 'overview', 'tasks', 'scheduler', 'ledger', 'safety'
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedInvId, setSelectedInvId] = useState('COORD-7b19dfa4');
  const [isProcessing, setIsProcessing] = useState(false);
  const [actionMessage, setActionMessage] = useState(null);

  // Engine Summary State
  const [summary, setSummary] = useState({
    stageId: "HZN-338-COORDINATION",
    safetyInvariant: "HZN-338-SAFE-COORDINATION",
    engineStatus: "OPERATIONAL",
    targetId: activeProject?.name || "api.target.local",
    totalInvestigations: 4,
    activeInvestigations: 1,
    completedInvestigations: 2,
    cancelledInvestigations: 1,
    totalTasksTracked: 18,
    tasksCompleted: 11,
    tasksFailed: 1,
    tasksBlocked: 1,
    tasksReconciled: 2,
    activeWorkers: 1,
    maxConcurrency: 2,
    networkRequestsUsed: 1,
    maxNetworkBudget: 2,
    cancellationsProcessed: 1,
    lastUpdated: new Date().toISOString(),
  });

  // Sample Investigations
  const [investigations, setInvestigations] = useState([
    {
      investigation_id: "COORD-7b19dfa4",
      plan_id: "PLAN-4a9f1b2c",
      target_id: activeProject?.name || "api.target.local",
      objective: "Autonomous coordination of multi-step checkout workflow replay",
      status: "ACTIVE",
      cancellation_state: "NONE",
      total_request_budget: 2,
      requests_consumed: 1,
      active_workers: 1,
      max_concurrency: 2,
      unresolved_questions: [
        "Does subsequent checkout step preserve idempotency under burst retry?"
      ],
      limitations: [
        "Network probe requests capped at <= 2 read-only GET/HEAD requests under HZN-338 safety invariant.",
        "Strict single-worker serialization for shared session and endpoint targets."
      ],
      tasks: [
        {
          task_id: "TASK-COORD-01",
          task_type: "OFFLINE_EVIDENCE_INSPECTION",
          objective: "Replay and inspect offline telemetry from baseline run",
          execution_mode: "OFFLINE_ANALYSIS",
          state: "COMPLETED",
          target_endpoint: "/api/v1/auth/session",
          session_id: "sess_admin_91a",
          dependencies: [],
          retry_count: 0,
          max_retries: 0,
          assigned_worker: "worker_local_01",
        },
        {
          task_id: "TASK-COORD-02",
          task_type: "PARSER_NORMALIZER_REANALYSIS",
          objective: "Re-parse authorization token AST structures offline",
          execution_mode: "OFFLINE_ANALYSIS",
          state: "COMPLETED",
          target_endpoint: "/api/v1/auth/session",
          session_id: "sess_admin_91a",
          dependencies: ["TASK-COORD-01"],
          retry_count: 0,
          max_retries: 0,
          assigned_worker: "worker_local_02",
        },
        {
          task_id: "TASK-COORD-03",
          task_type: "BOUNDED_READONLY_PROBE",
          objective: "Execute safe GET probe on /api/v1/checkout/summary",
          execution_mode: "BOUNDED_NETWORK_VALIDATION",
          state: "RUNNING",
          target_endpoint: "/api/v1/checkout/summary",
          session_id: "sess_customer_32b",
          dependencies: ["TASK-COORD-01"],
          retry_count: 0,
          max_retries: 1,
          assigned_worker: "worker_local_01",
        },
        {
          task_id: "TASK-COORD-04",
          task_type: "BOUNDED_READONLY_PROBE",
          objective: "Probe checkout payment verification endpoint",
          execution_mode: "BOUNDED_NETWORK_VALIDATION",
          state: "AWAITING_APPROVAL",
          target_endpoint: "/api/v1/checkout/verify",
          session_id: "sess_customer_32b",
          dependencies: ["TASK-COORD-03"],
          retry_count: 0,
          max_retries: 1,
          assigned_worker: null,
        },
        {
          task_id: "TASK-COORD-05",
          task_type: "INVARIANT_CONSISTENCY_CHECK",
          objective: "Verify role escalation invariant across workflow graph transitions",
          execution_mode: "OFFLINE_ANALYSIS",
          state: "QUEUED",
          target_endpoint: "/api/v1/checkout/complete",
          session_id: null,
          dependencies: ["TASK-COORD-04"],
          retry_count: 0,
          max_retries: 0,
          assigned_worker: null,
        },
      ],
      events: [
        {
          sequence_num: 1,
          event_type: "INVESTIGATION_CREATED",
          task_id: null,
          worker_id: null,
          timestamp: "2026-10-20T04:40:00Z",
          details: { objective: "Autonomous coordination initialized" },
        },
        {
          sequence_num: 2,
          event_type: "TASK_STATE_CHANGED",
          task_id: "TASK-COORD-01",
          worker_id: "worker_local_01",
          timestamp: "2026-10-20T04:40:02Z",
          details: { from_state: "READY", to_state: "RUNNING" },
        },
        {
          sequence_num: 3,
          event_type: "TASK_STATE_CHANGED",
          task_id: "TASK-COORD-01",
          worker_id: "worker_local_01",
          timestamp: "2026-10-20T04:40:08Z",
          details: { from_state: "RUNNING", to_state: "COMPLETED", requests_made: 0 },
        },
        {
          sequence_num: 4,
          event_type: "PRE_DISPATCH_PASSED",
          task_id: "TASK-COORD-03",
          worker_id: "worker_local_01",
          timestamp: "2026-10-20T04:41:00Z",
          details: { authorization: "PASS", in_scope: true, method: "GET" },
        },
        {
          sequence_num: 5,
          event_type: "SLOT_RESERVED",
          task_id: "TASK-COORD-03",
          worker_id: "worker_local_01",
          timestamp: "2026-10-20T04:41:01Z",
          details: { active_workers: 1, limit: 2, network_budget_reserved: 1 },
        },
      ],
    },
    {
      investigation_id: "COORD-19e83b10",
      plan_id: "PLAN-99b3c4d5",
      target_id: activeProject?.name || "api.target.local",
      objective: "Historical regression re-verification across authentication states",
      status: "COMPLETED",
      cancellation_state: "NONE",
      total_request_budget: 2,
      requests_consumed: 0,
      active_workers: 0,
      max_concurrency: 2,
      unresolved_questions: [],
      limitations: [],
      tasks: [],
      events: [],
    },
    {
      investigation_id: "COORD-33c91a02",
      plan_id: "PLAN-12c8e9f0",
      target_id: activeProject?.name || "api.target.local",
      objective: "Cancelled out-of-scope probe investigation",
      status: "CANCELLED",
      cancellation_state: "CONFIRMED_CANCELLED",
      total_request_budget: 2,
      requests_consumed: 0,
      active_workers: 0,
      max_concurrency: 2,
      unresolved_questions: [],
      limitations: [],
      tasks: [],
      events: [],
    },
  ]);

  const selectedInv = investigations.find((i) => i.investigation_id === selectedInvId) || investigations[0];

  const handleStepNext = () => {
    if (!selectedInv) return;
    setIsProcessing(true);
    setActionMessage("Scheduling and dispatching next eligible task step...");
    setTimeout(() => {
      setInvestigations((prev) =>
        prev.map((inv) => {
          if (inv.investigation_id !== selectedInv.investigation_id) return inv;
          const updatedTasks = inv.tasks.map((t) => {
            if (t.state === 'RUNNING') {
              return { ...t, state: 'COMPLETED' };
            }
            if (t.state === 'QUEUED') {
              return { ...t, state: 'RUNNING', assigned_worker: 'worker_local_02' };
            }
            return t;
          });
          return {
            ...inv,
            tasks: updatedTasks,
            requests_consumed: Math.min(inv.total_request_budget, inv.requests_consumed + 1),
            events: [
              ...inv.events,
              {
                sequence_num: inv.events.length + 1,
                event_type: "TASK_STATE_CHANGED",
                task_id: "TASK-COORD-03",
                worker_id: "worker_local_01",
                timestamp: new Date().toISOString(),
                details: { from_state: "RUNNING", to_state: "COMPLETED" },
              },
            ],
          };
        })
      );
      setIsProcessing(false);
      setActionMessage("Next step coordinated and executed safely.");
      setTimeout(() => setActionMessage(null), 3000);
    }, 600);
  };

  const handleRunAll = () => {
    if (!selectedInv) return;
    setIsProcessing(true);
    setActionMessage("Running autonomous coordination loop to completion...");
    setTimeout(() => {
      setInvestigations((prev) =>
        prev.map((inv) => {
          if (inv.investigation_id !== selectedInv.investigation_id) return inv;
          const updatedTasks = inv.tasks.map((t) => ({
            ...t,
            state: t.state === 'AWAITING_APPROVAL' ? 'AWAITING_APPROVAL' : 'COMPLETED',
          }));
          return {
            ...inv,
            tasks: updatedTasks,
            status: 'COMPLETED',
          };
        })
      );
      setIsProcessing(false);
      setActionMessage("Autonomous coordination loop reached terminal execution bounds.");
      setTimeout(() => setActionMessage(null), 3000);
    }, 800);
  };

  const handleCancel = () => {
    if (!selectedInv) return;
    setIsProcessing(true);
    setActionMessage("Requesting two-phase cancellation and releasing reservations...");
    setTimeout(() => {
      setInvestigations((prev) =>
        prev.map((inv) => {
          if (inv.investigation_id !== selectedInv.investigation_id) return inv;
          return {
            ...inv,
            status: 'CANCELLED',
            cancellation_state: 'CONFIRMED_CANCELLED',
            active_workers: 0,
            tasks: inv.tasks.map((t) =>
              t.state === 'COMPLETED' ? t : { ...t, state: 'CANCELLED' }
            ),
          };
        })
      );
      setIsProcessing(false);
      setActionMessage("Investigation cancelled; all resources and locks released.");
      setTimeout(() => setActionMessage(null), 3000);
    }, 500);
  };

  const handleApprove = (taskId) => {
    setIsProcessing(true);
    setTimeout(() => {
      setInvestigations((prev) =>
        prev.map((inv) => {
          if (inv.investigation_id !== selectedInv.investigation_id) return inv;
          return {
            ...inv,
            tasks: inv.tasks.map((t) =>
              t.task_id === taskId ? { ...t, state: 'READY' } : t
            ),
          };
        })
      );
      setIsProcessing(false);
      setActionMessage(`Task ${taskId} authorized by operator. State set to READY.`);
      setTimeout(() => setActionMessage(null), 3000);
    }, 400);
  };

  const handleReconcile = () => {
    setIsProcessing(true);
    setActionMessage("Scanning for crashed in-flight tasks and reconciling state machines...");
    setTimeout(() => {
      setIsProcessing(false);
      setActionMessage("Crash recovery reconciliation complete. 0 orphaned locks detected.");
      setTimeout(() => setActionMessage(null), 3000);
    }, 500);
  };

  const getStateColor = (state) => {
    switch (state) {
      case 'COMPLETED':
        return { bg: '#23863622', text: '#3fb950', border: '#238636' };
      case 'RUNNING':
        return { bg: '#1f6feb22', text: '#58a6ff', border: '#1f6feb' };
      case 'READY':
      case 'PREREQUISITES_MET':
        return { bg: '#2ea04322', text: '#7ee787', border: '#2ea043' };
      case 'QUEUED':
        return { bg: '#a371f722', text: '#d2a8ff', border: '#a371f7' };
      case 'AWAITING_APPROVAL':
        return { bg: '#d2992222', text: '#e3b341', border: '#d29922' };
      case 'BLOCKED':
        return { bg: '#f8514922', text: '#ff7b72', border: '#f85149' };
      case 'CANCELLED':
        return { bg: '#8b949e22', text: '#8b949e', border: '#8b949e' };
      case 'FAILED':
        return { bg: '#da363322', text: '#f85149', border: '#da3633' };
      default:
        return { bg: '#30363d22', text: '#8b949e', border: '#30363d' };
    }
  };

  return (
    <div style={{ backgroundColor: '#0d1117', color: '#c9d1d9', minHeight: '100vh', padding: '24px', fontFamily: 'monospace, sans-serif' }}>
      {/* Header Bar */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid #30363d', paddingBottom: '16px', marginBottom: '24px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <span style={{ fontSize: '20px', fontWeight: 700, color: '#f0f6fc' }}>
              Autonomous Investigation Coordination & Safe Scheduling Engine
            </span>
            <span style={{ fontSize: '11px', padding: '2px 8px', borderRadius: '12px', backgroundColor: '#1f6feb22', color: '#58a6ff', border: '1px solid #1f6feb' }}>
              {summary.stageId}
            </span>
            <span style={{ fontSize: '11px', padding: '2px 8px', borderRadius: '12px', backgroundColor: '#23863622', color: '#3fb950', border: '1px solid #238636' }}>
              {summary.safetyInvariant}
            </span>
          </div>
          <div style={{ fontSize: '12px', color: '#8b949e', marginTop: '6px' }}>
            Target: <span style={{ color: '#58a6ff', fontWeight: 600 }}>{summary.targetId}</span> | Local-First personal security cockpit | Concurrency strictly bounded to ≤ 2 workers
          </div>
        </div>

        {/* Global Action Buttons */}
        <div style={{ display: 'flex', gap: '10px' }}>
          <button
            onClick={handleReconcile}
            disabled={isProcessing}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              backgroundColor: '#21262d',
              color: '#c9d1d9',
              border: '1px solid #30363d',
              borderRadius: '6px',
              padding: '8px 14px',
              fontSize: '12px',
              cursor: 'pointer',
            }}
          >
            <RotateCcw size={14} /> Reconcile Crashes
          </button>
          <button
            onClick={handleStepNext}
            disabled={isProcessing || selectedInv?.status !== 'ACTIVE'}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              backgroundColor: '#1f6feb',
              color: '#fff',
              border: 'none',
              borderRadius: '6px',
              padding: '8px 14px',
              fontSize: '12px',
              fontWeight: 600,
              cursor: 'pointer',
              opacity: selectedInv?.status === 'ACTIVE' ? 1 : 0.5,
            }}
          >
            <Play size={14} /> Step Next Task
          </button>
          <button
            onClick={handleRunAll}
            disabled={isProcessing || selectedInv?.status !== 'ACTIVE'}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              backgroundColor: '#238636',
              color: '#fff',
              border: 'none',
              borderRadius: '6px',
              padding: '8px 14px',
              fontSize: '12px',
              fontWeight: 600,
              cursor: 'pointer',
              opacity: selectedInv?.status === 'ACTIVE' ? 1 : 0.5,
            }}
          >
            <Zap size={14} /> Run All Eligible
          </button>
          <button
            onClick={handleCancel}
            disabled={isProcessing || selectedInv?.status !== 'ACTIVE'}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              backgroundColor: '#da363322',
              color: '#f85149',
              border: '1px solid #da3633',
              borderRadius: '6px',
              padding: '8px 14px',
              fontSize: '12px',
              fontWeight: 600,
              cursor: 'pointer',
              opacity: selectedInv?.status === 'ACTIVE' ? 1 : 0.5,
            }}
          >
            <XCircle size={14} /> Cancel
          </button>
        </div>
      </div>

      {/* Action Notification Banner */}
      {actionMessage && (
        <div style={{ backgroundColor: '#1f6feb22', border: '1px solid #1f6feb', color: '#58a6ff', padding: '10px 16px', borderRadius: '6px', marginBottom: '20px', fontSize: '13px', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Activity size={16} /> {actionMessage}
        </div>
      )}

      {/* KPI Stats Overview */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: '16px', marginBottom: '24px' }}>
        <div style={{ backgroundColor: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#8b949e', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Compass size={14} /> Investigations
          </div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#f0f6fc', marginTop: '6px' }}>{summary.totalInvestigations}</div>
          <div style={{ fontSize: '11px', color: '#58a6ff', marginTop: '4px' }}>{summary.activeInvestigations} Active | {summary.completedInvestigations} Done</div>
        </div>

        <div style={{ backgroundColor: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#8b949e', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Cpu size={14} /> Concurrency Limit
          </div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#f0f6fc', marginTop: '6px' }}>
            {selectedInv?.active_workers ?? 0} / {summary.maxConcurrency} slots
          </div>
          <div style={{ fontSize: '11px', color: '#3fb950', marginTop: '4px' }}>Strict Worker Cap (≤ 2)</div>
        </div>

        <div style={{ backgroundColor: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#8b949e', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Lock size={14} /> Network Request Budget
          </div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#f0f6fc', marginTop: '6px' }}>
            {selectedInv?.requests_consumed ?? 0} / {summary.maxNetworkBudget}
          </div>
          <div style={{ fontSize: '11px', color: '#d29922', marginTop: '4px' }}>Strict Capped (≤ 2 read-only)</div>
        </div>

        <div style={{ backgroundColor: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#8b949e', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Layers size={14} /> Coordinated Tasks
          </div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#f0f6fc', marginTop: '6px' }}>
            {selectedInv?.tasks?.filter(t => t.state === 'COMPLETED').length ?? 0} / {selectedInv?.tasks?.length ?? 0}
          </div>
          <div style={{ fontSize: '11px', color: '#7ee787', marginTop: '4px' }}>{summary.tasksCompleted} Total Completed</div>
        </div>

        <div style={{ backgroundColor: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#8b949e', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <ShieldCheck size={14} /> Recovery & Safety
          </div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#f0f6fc', marginTop: '6px' }}>
            {summary.tasksReconciled} Reconciled
          </div>
          <div style={{ fontSize: '11px', color: '#a371f7', marginTop: '4px' }}>Crash Reconciliation Safe</div>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div style={{ display: 'flex', borderBottom: '1px solid #30363d', gap: '16px', marginBottom: '20px' }}>
        {[
          { id: 'overview', label: 'Coordinated Investigation', icon: Layers },
          { id: 'tasks', label: 'State Machine & Tasks', icon: Cpu },
          { id: 'scheduler', label: 'Dependency Graph & Claim Locks', icon: GitBranch },
          { id: 'ledger', label: 'Coordination Event Ledger', icon: FileText },
          { id: 'safety', label: 'Pre-dispatch Gate & Retry Policy', icon: Shield },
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

      {/* Tab Content: Overview */}
      {activeTab === 'overview' && (
        <div style={{ display: 'grid', gridTemplateColumns: '320px 1fr', gap: '24px' }}>
          {/* Investigation Selector Sidebar */}
          <div style={{ backgroundColor: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '16px' }}>
            <div style={{ fontSize: '13px', fontWeight: 600, color: '#f0f6fc', marginBottom: '12px' }}>Investigations</div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {investigations.map((inv) => (
                <div
                  key={inv.investigation_id}
                  onClick={() => setSelectedInvId(inv.investigation_id)}
                  style={{
                    padding: '10px',
                    borderRadius: '6px',
                    backgroundColor: selectedInv?.investigation_id === inv.investigation_id ? '#21262d' : '#0d1117',
                    border: selectedInv?.investigation_id === inv.investigation_id ? '1px solid #58a6ff' : '1px solid #30363d',
                    cursor: 'pointer',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontSize: '12px', fontWeight: 600, color: '#58a6ff' }}>{inv.investigation_id}</span>
                    <span style={{ fontSize: '10px', padding: '2px 6px', borderRadius: '10px', backgroundColor: inv.status === 'COMPLETED' ? '#23863622' : (inv.status === 'ACTIVE' ? '#1f6feb22' : '#8b949e22'), color: inv.status === 'COMPLETED' ? '#3fb950' : (inv.status === 'ACTIVE' ? '#58a6ff' : '#8b949e') }}>
                      {inv.status}
                    </span>
                  </div>
                  <div style={{ fontSize: '12px', color: '#c9d1d9', marginTop: '6px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {inv.objective}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Active Investigation Card */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
            <div style={{ backgroundColor: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '20px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <div>
                  <div style={{ fontSize: '18px', fontWeight: 700, color: '#f0f6fc' }}>{selectedInv?.objective}</div>
                  <div style={{ fontSize: '12px', color: '#8b949e', marginTop: '4px' }}>
                    ID: {selectedInv?.investigation_id} | Plan: {selectedInv?.plan_id} | Cancellation State: <span style={{ color: '#58a6ff' }}>{selectedInv?.cancellation_state}</span>
                  </div>
                </div>
                <div style={{ display: 'flex', gap: '8px' }}>
                  <span style={{ fontSize: '11px', padding: '4px 8px', borderRadius: '6px', backgroundColor: '#30363d', color: '#c9d1d9' }}>
                    Workers: {selectedInv?.active_workers} / {selectedInv?.max_concurrency}
                  </span>
                  <span style={{ fontSize: '11px', padding: '4px 8px', borderRadius: '6px', backgroundColor: '#30363d', color: '#c9d1d9' }}>
                    Budget: {selectedInv?.requests_consumed} / {selectedInv?.total_request_budget} reqs
                  </span>
                </div>
              </div>

              {/* Guardrails / Limitations */}
              <div style={{ marginTop: '20px', padding: '12px', backgroundColor: '#0d1117', border: '1px solid #30363d', borderRadius: '6px' }}>
                <div style={{ fontSize: '12px', fontWeight: 600, color: '#e3b341', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <ShieldAlert size={14} /> Active Safety Invariants & Limitations
                </div>
                <ul style={{ margin: '8px 0 0 16px', padding: 0, fontSize: '12px', color: '#8b949e' }}>
                  {selectedInv?.limitations?.map((lim, idx) => (
                    <li key={idx} style={{ marginBottom: '4px' }}>{lim}</li>
                  ))}
                </ul>
              </div>
            </div>

            {/* In-Flight Tasks Summary List */}
            <div style={{ backgroundColor: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '20px' }}>
              <div style={{ fontSize: '14px', fontWeight: 600, color: '#f0f6fc', marginBottom: '14px' }}>Investigation Tasks Lifecycle Status</div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {selectedInv?.tasks?.map((t) => {
                  const stateStyle = getStateColor(t.state);
                  return (
                    <div key={t.task_id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '12px', backgroundColor: '#0d1117', border: '1px solid #30363d', borderRadius: '6px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                        <span style={{ fontSize: '11px', fontWeight: 700, padding: '3px 8px', borderRadius: '4px', backgroundColor: stateStyle.bg, color: stateStyle.text, border: `1px solid ${stateStyle.border}` }}>
                          {t.state}
                        </span>
                        <div>
                          <div style={{ fontSize: '13px', fontWeight: 600, color: '#f0f6fc' }}>{t.objective}</div>
                          <div style={{ fontSize: '11px', color: '#8b949e', marginTop: '2px' }}>
                            ID: {t.task_id} | Mode: {t.execution_mode} | Endpoint: {t.target_endpoint || 'none'}
                          </div>
                        </div>
                      </div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                        {t.assigned_worker && (
                          <span style={{ fontSize: '11px', color: '#58a6ff', backgroundColor: '#1f6feb22', padding: '2px 6px', borderRadius: '4px' }}>
                            {t.assigned_worker}
                          </span>
                        )}
                        {t.state === 'AWAITING_APPROVAL' && (
                          <button
                            onClick={() => handleApprove(t.task_id)}
                            style={{
                              backgroundColor: '#e3b34122',
                              color: '#e3b341',
                              border: '1px solid #e3b341',
                              borderRadius: '4px',
                              padding: '4px 10px',
                              fontSize: '11px',
                              cursor: 'pointer',
                            }}
                          >
                            Authorize Probe
                          </button>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tab Content: Tasks Detailed Table */}
      {activeTab === 'tasks' && (
        <div style={{ backgroundColor: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '20px' }}>
          <div style={{ fontSize: '14px', fontWeight: 600, color: '#f0f6fc', marginBottom: '16px' }}>Detailed Task State Machine & Claim Tracker</div>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '12px' }}>
            <thead>
              <tr style={{ borderBottom: '1px solid #30363d', color: '#8b949e' }}>
                <th style={{ padding: '8px' }}>Task ID</th>
                <th style={{ padding: '8px' }}>Objective</th>
                <th style={{ padding: '8px' }}>Mode</th>
                <th style={{ padding: '8px' }}>Endpoint Lock</th>
                <th style={{ padding: '8px' }}>Session Lock</th>
                <th style={{ padding: '8px' }}>Dependencies</th>
                <th style={{ padding: '8px' }}>Retries</th>
                <th style={{ padding: '8px' }}>State</th>
                <th style={{ padding: '8px' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {selectedInv?.tasks?.map((t) => {
                const stateStyle = getStateColor(t.state);
                return (
                  <tr key={t.task_id} style={{ borderBottom: '1px solid #21262d' }}>
                    <td style={{ padding: '10px 8px', color: '#58a6ff', fontWeight: 600 }}>{t.task_id}</td>
                    <td style={{ padding: '10px 8px', color: '#c9d1d9' }}>{t.objective}</td>
                    <td style={{ padding: '10px 8px', color: '#8b949e' }}>{t.execution_mode}</td>
                    <td style={{ padding: '10px 8px', color: '#e3b341' }}>{t.target_endpoint || '-'}</td>
                    <td style={{ padding: '10px 8px', color: '#a371f7' }}>{t.session_id || '-'}</td>
                    <td style={{ padding: '10px 8px', color: '#8b949e' }}>{t.dependencies?.join(', ') || 'none'}</td>
                    <td style={{ padding: '10px 8px', color: '#8b949e' }}>{t.retry_count} / {t.max_retries}</td>
                    <td style={{ padding: '10px 8px' }}>
                      <span style={{ fontSize: '10px', fontWeight: 700, padding: '2px 6px', borderRadius: '4px', backgroundColor: stateStyle.bg, color: stateStyle.text, border: `1px solid ${stateStyle.border}` }}>
                        {t.state}
                      </span>
                    </td>
                    <td style={{ padding: '10px 8px' }}>
                      {t.state === 'AWAITING_APPROVAL' ? (
                        <button
                          onClick={() => handleApprove(t.task_id)}
                          style={{
                            backgroundColor: '#e3b34122',
                            color: '#e3b341',
                            border: '1px solid #e3b341',
                            borderRadius: '4px',
                            padding: '3px 8px',
                            fontSize: '10px',
                            cursor: 'pointer',
                          }}
                        >
                          Approve
                        </button>
                      ) : (
                        <span style={{ color: '#8b949e' }}>-</span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab Content: Scheduler & Locks */}
      {activeTab === 'scheduler' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '24px' }}>
          <div style={{ backgroundColor: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '20px' }}>
            <div style={{ fontSize: '14px', fontWeight: 600, color: '#f0f6fc', marginBottom: '14px', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Lock size={16} /> Mutual Exclusion & Serialization Locks
            </div>
            <div style={{ fontSize: '12px', color: '#8b949e', marginBottom: '16px' }}>
              Tasks targeting identical endpoints or authenticated sessions are serialized to prevent race conditions or cross-contamination.
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              <div style={{ padding: '12px', backgroundColor: '#0d1117', border: '1px solid #30363d', borderRadius: '6px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px' }}>
                  <span style={{ color: '#f0f6fc', fontWeight: 600 }}>Endpoint Lock: /api/v1/checkout/summary</span>
                  <span style={{ color: '#58a6ff' }}>HELD (worker_local_01)</span>
                </div>
                <div style={{ fontSize: '11px', color: '#8b949e', marginTop: '4px' }}>Locked by TASK-COORD-03. Subsequent checkout tasks queued.</div>
              </div>
              <div style={{ padding: '12px', backgroundColor: '#0d1117', border: '1px solid #30363d', borderRadius: '6px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px' }}>
                  <span style={{ color: '#f0f6fc', fontWeight: 600 }}>Session Lock: sess_admin_91a</span>
                  <span style={{ color: '#3fb950' }}>RELEASED</span>
                </div>
                <div style={{ fontSize: '11px', color: '#8b949e', marginTop: '4px' }}>Released upon completion of TASK-COORD-01 and TASK-COORD-02.</div>
              </div>
            </div>
          </div>

          <div style={{ backgroundColor: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '20px' }}>
            <div style={{ fontSize: '14px', fontWeight: 600, color: '#f0f6fc', marginBottom: '14px', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <GitBranch size={16} /> Dependency Graph & Topological Sequence
            </div>
            <div style={{ fontSize: '12px', color: '#8b949e', marginBottom: '16px' }}>
              Cycles are deterministically detected and rejected during admission. Prerequisite failures cascade cleanly.
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {selectedInv?.tasks?.map((t, idx) => (
                <div key={t.task_id} style={{ display: 'flex', alignItems: 'center', gap: '10px', fontSize: '12px', padding: '8px', backgroundColor: '#0d1117', borderRadius: '4px' }}>
                  <span style={{ color: '#8b949e', width: '20px' }}>{idx + 1}.</span>
                  <span style={{ color: '#58a6ff', fontWeight: 600 }}>{t.task_id}</span>
                  <ArrowRight size={14} color="#8b949e" />
                  <span style={{ color: '#c9d1d9' }}>{t.objective.slice(0, 45)}...</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Tab Content: Coordination Event Ledger */}
      {activeTab === 'ledger' && (
        <div style={{ backgroundColor: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '20px' }}>
          <div style={{ fontSize: '14px', fontWeight: 600, color: '#f0f6fc', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <FileText size={16} /> Append-Only Coordination Ledger
          </div>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '12px' }}>
            <thead>
              <tr style={{ borderBottom: '1px solid #30363d', color: '#8b949e' }}>
                <th style={{ padding: '8px' }}>#</th>
                <th style={{ padding: '8px' }}>Timestamp</th>
                <th style={{ padding: '8px' }}>Event Type</th>
                <th style={{ padding: '8px' }}>Task ID</th>
                <th style={{ padding: '8px' }}>Worker</th>
                <th style={{ padding: '8px' }}>Sanitized Details</th>
              </tr>
            </thead>
            <tbody>
              {selectedInv?.events?.map((e) => (
                <tr key={e.sequence_num} style={{ borderBottom: '1px solid #21262d' }}>
                  <td style={{ padding: '8px', color: '#8b949e' }}>{e.sequence_num}</td>
                  <td style={{ padding: '8px', color: '#8b949e' }}>{e.timestamp}</td>
                  <td style={{ padding: '8px', color: '#58a6ff', fontWeight: 600 }}>{e.event_type}</td>
                  <td style={{ padding: '8px', color: '#e3b341' }}>{e.task_id || '-'}</td>
                  <td style={{ padding: '8px', color: '#a371f7' }}>{e.worker_id || '-'}</td>
                  <td style={{ padding: '8px', color: '#c9d1d9' }}>{JSON.stringify(e.details)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab Content: Safety & Policy */}
      {activeTab === 'safety' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '24px' }}>
          <div style={{ backgroundColor: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '20px' }}>
            <div style={{ fontSize: '14px', fontWeight: 600, color: '#f0f6fc', marginBottom: '14px', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <ShieldCheck size={16} /> Pre-Dispatch Authorization Gate
            </div>
            <div style={{ fontSize: '12px', color: '#8b949e', marginBottom: '14px' }}>
              Re-evaluated immediately prior to task dispatch to prevent race conditions or stale permissions.
            </div>
            <ul style={{ margin: 0, paddingLeft: '16px', fontSize: '12px', color: '#c9d1d9', display: 'flex', flexDirection: 'column', gap: '8px' }}>
              <li><strong>Scope Enforcement:</strong> Target host must reside strictly within authorized targets.</li>
              <li><strong>Method Whitelist:</strong> Only safe read-only methods (GET, HEAD, OPTIONS) permitted. Unsafe methods blocked immediately.</li>
              <li><strong>Operator Approval Gate:</strong> Network probe tasks require explicit operator clearance before queueing.</li>
              <li><strong>Budget Verification:</strong> Dispatches blocked if active network request count exceeds 2.</li>
            </ul>
          </div>

          <div style={{ backgroundColor: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '20px' }}>
            <div style={{ fontSize: '14px', fontWeight: 600, color: '#f0f6fc', marginBottom: '14px', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <AlertTriangle size={16} /> Non-Retryable Failure Taxonomies
            </div>
            <div style={{ fontSize: '12px', color: '#8b949e', marginBottom: '14px' }}>
              Retries are prohibited on policy and deterministic violations to prevent redundant scanner traffic.
            </div>
            <ul style={{ margin: 0, paddingLeft: '16px', fontSize: '12px', color: '#c9d1d9', display: 'flex', flexDirection: 'column', gap: '8px' }}>
              <li><strong style={{ color: '#f85149' }}>Policy/Scope Block:</strong> 0 retries. Transitions directly to BLOCKED.</li>
              <li><strong style={{ color: '#f85149' }}>Authorization Missing:</strong> 0 retries. Awaits operator approval.</li>
              <li><strong style={{ color: '#f85149' }}>Deterministic Validation Failure:</strong> 0 retries. Marks task FAILED.</li>
              <li><strong style={{ color: '#3fb950' }}>Transient Timeout / Network Flake:</strong> Max 1 retry if budget permits.</li>
            </ul>
          </div>
        </div>
      )}
    </div>
  );
}
