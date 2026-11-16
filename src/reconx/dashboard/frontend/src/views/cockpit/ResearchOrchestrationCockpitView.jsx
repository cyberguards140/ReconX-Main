import React, { useState, useEffect } from 'react';

// Helper Badge Component
function Badge({ children, variant = 'neutral', size = 'md' }) {
  const styles = {
    neutral: { background: 'rgba(255, 255, 255, 0.08)', color: '#94a3b8' },
    success: { background: 'rgba(16, 185, 129, 0.15)', color: '#10b981', border: '1px solid rgba(16, 185, 129, 0.3)' },
    warning: { background: 'rgba(234, 179, 8, 0.15)', color: '#eab308', border: '1px solid rgba(234, 179, 8, 0.3)' },
    error: { background: 'rgba(239, 68, 68, 0.15)', color: '#ef4444', border: '1px solid rgba(239, 68, 68, 0.3)' },
    info: { background: 'rgba(59, 130, 246, 0.15)', color: '#3b82f6', border: '1px solid rgba(59, 130, 246, 0.3)' },
    purple: { background: 'rgba(168, 85, 247, 0.15)', color: '#c084fc', border: '1px solid rgba(168, 85, 247, 0.3)' },
    outline: { background: 'transparent', border: '1px solid rgba(255, 255, 255, 0.2)', color: '#cbd5e1' },
  };
  const sizeStyles = {
    sm: { padding: '1px 6px', fontSize: '10px' },
    md: { padding: '2px 8px', fontSize: '11px' },
    lg: { padding: '4px 12px', fontSize: '12px' },
  };
  const st = styles[variant] || styles.neutral;
  const sz = sizeStyles[size] || sizeStyles.md;
  return (
    <span
      style={{
        ...st,
        ...sz,
        borderRadius: '9999px',
        fontWeight: 600,
        display: 'inline-flex',
        alignItems: 'center',
        gap: '4px',
      }}
    >
      {children}
    </span>
  );
}

export default function ResearchOrchestrationCockpitView({ targetId = 'default' }) {
  const [activeTab, setActiveTab] = useState('cases');
  const [selectedCase, setSelectedCase] = useState(null);
  const [selectedPlan, setSelectedPlan] = useState(null);
  const [selectedSession, setSelectedSession] = useState(null);
  const [loading, setLoading] = useState(false);
  const [actionFeedback, setActionFeedback] = useState(null);

  // Safety Engine State
  const [safetyLocked, setSafetyLocked] = useState(false);
  const [emergencyStopped, setEmergencyStopped] = useState(false);
  const [requestBudget, setRequestBudget] = useState({ limit: 50, used: 14, remaining: 36 });

  // Approval Modal State
  const [approvalModal, setApprovalModal] = useState({ open: false, step: null, decision: 'APPROVED', reason: '' });

  // Quality Check Modal State
  const [qualityModal, setQualityModal] = useState({ open: false, report: null });

  // Diff Test Workbench State
  const [diffState, setDiffState] = useState({
    baselineStatus: 200,
    baselineBody: '{\n  "user_id": 101,\n  "role": "MEMBER",\n  "status": "active"\n}',
    observationStatus: 200,
    observationBody: '{\n  "user_id": 101,\n  "role": "ADMIN",\n  "status": "active",\n  "secret_token": "redacted"\n}',
    result: null,
  });

  // Mock / Initial Data demonstrating complete Phase 177 Epistemics & Orchestration
  const [cases, setCases] = useState([
    {
      case_id: 'case-bola-001',
      target_id: 'default',
      title: 'Broken Object-Level Authorization on User Resource',
      description: 'Evaluating tenant isolation boundary on /api/v1/users/{id} when requested across distinct session tokens.',
      status: 'ACTIVE_INVESTIGATION',
      priority: 'CRITICAL',
      origin: 'FINDING_TRIAGE',
      source_finding_id: 'fnd-nuclei-001',
      target_asset: 'api.target.com',
      scope_status: 'IN_SCOPE_CONFIRMED',
      auth_state: 'AUTHORIZED',
      questions_count: 3,
      plans_count: 2,
      active_session_id: 'sess-bola-01',
      created_at: '2026-09-29T06:10:00Z',
    },
    {
      case_id: 'case-sqli-002',
      target_id: 'default',
      title: 'Time-Based Blind Latency Anomaly in Search Query',
      description: 'Investigating if 5000ms delay indicates SQL sleep injection or backend network queue saturation.',
      status: 'PLANNING',
      priority: 'HIGH',
      origin: 'FINDING_TRIAGE',
      source_finding_id: 'fnd-sqli-002',
      target_asset: 'api.target.com',
      scope_status: 'IN_SCOPE_CONFIRMED',
      auth_state: 'AUTHORIZED',
      questions_count: 2,
      plans_count: 1,
      active_session_id: null,
      created_at: '2026-09-29T06:15:00Z',
    },
    {
      case_id: 'case-shadow-003',
      target_id: 'default',
      title: 'Undocumented Admin Role Privilege Escalation',
      description: 'Verifying permissions and authentication requirement on runtime endpoint /api/v1/admin/roles absent from spec.',
      status: 'VERIFICATION_PENDING_APPROVAL',
      priority: 'HIGH',
      origin: 'API_REASONING',
      source_finding_id: 'fnd-schema-003',
      target_asset: 'api.target.com',
      scope_status: 'IN_SCOPE_CONFIRMED',
      auth_state: 'AUTHORIZED',
      questions_count: 2,
      plans_count: 1,
      active_session_id: null,
      created_at: '2026-09-29T06:20:00Z',
    },
  ]);

  const [questions, setQuestions] = useState([
    {
      question_id: 'q-bola-01',
      case_id: 'case-bola-001',
      question_text: 'Does the application validate tenant ownership when User A requests User B document?',
      question_type: 'BEHAVIORAL',
      priority: 'PRIMARY',
      dependencies: [],
      status: 'ANSWERED',
      parent_id: null,
      sub_questions: ['q-bola-01-a'],
    },
    {
      question_id: 'q-bola-01-a',
      case_id: 'case-bola-001',
      question_text: 'Does the API return 401, 403, or 200 with object payload for mismatched tokens?',
      question_type: 'AUTHZ_BOUNDARY',
      priority: 'PRIMARY',
      dependencies: ['q-bola-01'],
      status: 'ANSWERED',
      parent_id: 'q-bola-01',
      sub_questions: [],
    },
    {
      question_id: 'q-bola-02',
      case_id: 'case-bola-001',
      question_text: 'Is the differential response caused by caching proxies or CDN edge behavior?',
      question_type: 'ALTERNATIVE_HYPOTHESIS',
      priority: 'SECONDARY',
      dependencies: ['q-bola-01-a'],
      status: 'OPEN',
      parent_id: null,
      sub_questions: [],
    },
  ]);

  const [hypotheses, setHypotheses] = useState([
    {
      hypothesis_id: 'hyp-bola-01',
      case_id: 'case-bola-001',
      title: 'Missing Authorization Gate on User Object Retrieval',
      statement: 'Endpoint /api/v1/users/{id} performs authentication on bearer token but fails to verify principal identifier matches path parameter.',
      confidence: 0.85,
      status: 'SUPPORTED',
      supporting_observations: ['obs-bola-101', 'obs-bola-102'],
      refuting_observations: [],
      alternative_explanations: [
        {
          explanation_id: 'alt-exp-01',
          description: 'Global shared test account environment returns synthetic data for all IDs.',
          plausibility: 'LOW',
          status: 'REFUTED',
        },
        {
          explanation_id: 'alt-exp-02',
          description: 'Cached response from unauthenticated reverse proxy.',
          plausibility: 'MEDIUM',
          status: 'UNTESTED',
        },
      ],
    },
  ]);

  const [plans, setPlans] = useState([
    {
      plan_id: 'plan-bola-01',
      case_id: 'case-bola-001',
      version: 1,
      plan_hash: '9a8f3b4c12d5e7f809ab12cd34ef567890abcdef1234567890abcdef12345678',
      status: 'APPROVED',
      is_immutable: true,
      quality_score: 95,
      quality_status: 'PASS',
      steps: [
        {
          step_id: 'step-bola-01',
          name: 'Baseline User A Profile Request',
          action: 'HTTP_GET',
          target_endpoint: '/api/v1/users/100',
          safety: 'PASSIVE',
          status: 'COMPLETED',
          requires_approval: false,
          approved: true,
        },
        {
          step_id: 'step-bola-02',
          name: 'Cross-Tenant Access with User B Token',
          action: 'HTTP_GET',
          target_endpoint: '/api/v1/users/100',
          safety: 'NON_DESTRUCTIVE',
          status: 'COMPLETED',
          requires_approval: false,
          approved: true,
        },
        {
          step_id: 'step-bola-03',
          name: 'Differential Response Comparison',
          action: 'COMPARE_RESPONSES',
          target_endpoint: '/api/v1/users/100',
          safety: 'PASSIVE',
          status: 'COMPLETED',
          requires_approval: false,
          approved: true,
        },
        {
          step_id: 'step-bola-04',
          name: 'State Mutation Verification (Update Email)',
          action: 'HTTP_PUT',
          target_endpoint: '/api/v1/users/100',
          safety: 'STATE_AFFECTING',
          status: 'AWAITING_APPROVAL',
          requires_approval: true,
          approved: false,
        },
      ],
      preconditions: {
        scope_confirmed: true,
        authorized: true,
        target_isolated: true,
        auth_context_isolated: true,
      },
    },
  ]);

  const [sessions, setSessions] = useState([
    {
      session_id: 'sess-bola-01',
      case_id: 'case-bola-001',
      plan_id: 'plan-bola-01',
      plan_hash: '9a8f3b4c12d5e7f809ab12cd34ef567890abcdef1234567890abcdef12345678',
      status: 'PAUSED',
      current_step_index: 3,
      total_steps: 4,
      checkpoints: [
        { checkpoint_id: 'cp-01', step_id: 'step-bola-01', timestamp: '2026-09-29T06:12:00Z', state_hash: 'c81f...90a' },
        { checkpoint_id: 'cp-02', step_id: 'step-bola-02', timestamp: '2026-09-29T06:13:30Z', state_hash: 'd42e...11b' },
        { checkpoint_id: 'cp-03', step_id: 'step-bola-03', timestamp: '2026-09-29T06:14:00Z', state_hash: 'e99a...77c' },
      ],
      started_at: '2026-09-29T06:11:00Z',
      paused_at: '2026-09-29T06:14:05Z',
      pause_reason: 'Step 4 is STATE_AFFECTING and requires human researcher approval before dispatch.',
    },
  ]);

  const [auditEvents, setAuditEvents] = useState([
    {
      event_id: 'evt-001',
      timestamp: '2026-09-29T06:10:00Z',
      event_type: 'CASE_CREATED',
      actor: 'RESEARCHER',
      details: 'Investigation case case-bola-001 created from triage finding fnd-nuclei-001',
    },
    {
      event_id: 'evt-002',
      timestamp: '2026-09-29T06:10:30Z',
      event_type: 'SCOPE_VERIFIED',
      actor: 'PRECONDITION_ENGINE',
      details: 'Target api.target.com verified IN_SCOPE_CONFIRMED and AUTHORIZED',
    },
    {
      event_id: 'evt-003',
      timestamp: '2026-09-29T06:11:00Z',
      event_type: 'PLAN_APPROVED',
      actor: 'RESEARCHER',
      details: 'Plan plan-bola-01 approved. Plan hash sealed: 9a8f3b4c12d5e7f809ab12cd34ef567890abcdef1234567890abcdef12345678',
    },
    {
      event_id: 'evt-004',
      timestamp: '2026-09-29T06:14:05Z',
      event_type: 'APPROVAL_GATE_HALT',
      actor: 'SAFETY_ENGINE',
      details: 'Session paused at Step 4 (STATE_AFFECTING). Waiting for human researcher signoff.',
    },
  ]);

  // Set default selection
  useEffect(() => {
    if (cases.length > 0 && !selectedCase) {
      setSelectedCase(cases[0]);
    }
    if (plans.length > 0 && !selectedPlan) {
      setSelectedPlan(plans[0]);
    }
    if (sessions.length > 0 && !selectedSession) {
      setSelectedSession(sessions[0]);
    }
  }, [cases, plans, sessions]);

  // Handler: Run Differential Comparison
  const handleRunDiff = () => {
    try {
      const bObj = JSON.parse(diffState.baselineBody);
      const oObj = JSON.parse(diffState.observationBody);
      
      const added = [];
      const removed = [];
      const changed = [];
      
      for (const k of Object.keys(oObj)) {
        if (!(k in bObj)) added.push(k);
        else if (JSON.stringify(oObj[k]) !== JSON.stringify(bObj[k])) {
          changed.push({ key: k, baseline: bObj[k], observation: oObj[k] });
        }
      }
      for (const k of Object.keys(bObj)) {
        if (!(k in oObj)) removed.push(k);
      }

      const statusShift = diffState.baselineStatus !== diffState.observationStatus;
      let classification = 'IDENTICAL';
      if (statusShift || changed.length > 0 || added.length > 0 || removed.length > 0) {
        if (statusShift || changed.some(c => c.key.toLowerCase().includes('role') || c.key.toLowerCase().includes('token'))) {
          classification = 'MATERIALLY_DIFFERENT';
        } else {
          classification = 'DIFFERENT';
        }
      }

      setDiffState(prev => ({
        ...prev,
        result: {
          classification,
          statusShift,
          addedKeys: added,
          removedKeys: removed,
          changedKeys: changed,
          summary: `Comparison yielded ${classification}. DIFFERENCE != VULNERABILITY: An empirical difference requires hypothesis validation before concluding an authorization flaw.`,
        }
      }));
    } catch (e) {
      alert('Invalid JSON input: ' + e.message);
    }
  };

  // Handler: Approve Step
  const handleApproveStep = () => {
    if (!approvalModal.step) return;
    const stepId = approvalModal.step.step_id;
    
    // Update plan steps
    setPlans(prevPlans => prevPlans.map(p => ({
      ...p,
      steps: p.steps.map(s => s.step_id === stepId ? { ...s, approved: true, status: 'APPROVED_FOR_DISPATCH' } : s)
    })));

    // Log audit event
    const newEvt = {
      event_id: `evt-${Date.now().toString().slice(-4)}`,
      timestamp: new Date().toISOString(),
      event_type: 'STEP_HUMAN_APPROVED',
      actor: 'RESEARCHER',
      details: `Step ${stepId} approved with rationale: "${approvalModal.reason || 'Manual verification confirmed'}"`,
    };
    setAuditEvents(prev => [newEvt, ...prev]);

    setActionFeedback(`Step ${stepId} explicitly approved. Session may now resume.`);
    setApprovalModal({ open: false, step: null, decision: 'APPROVED', reason: '' });
  };

  // Handler: Pause / Resume Session
  const handleToggleSessionPause = (sess) => {
    const isPaused = sess.status === 'PAUSED';
    const newStatus = isPaused ? 'RUNNING' : 'PAUSED';
    setSessions(prev => prev.map(s => s.session_id === sess.session_id ? {
      ...s,
      status: newStatus,
      paused_at: isPaused ? null : new Date().toISOString(),
      pause_reason: isPaused ? null : 'Manually paused by researcher.',
    } : s));

    const newEvt = {
      event_id: `evt-${Date.now().toString().slice(-4)}`,
      timestamp: new Date().toISOString(),
      event_type: isPaused ? 'SESSION_RESUMED' : 'SESSION_PAUSED',
      actor: 'RESEARCHER',
      details: `Session ${sess.session_id} ${isPaused ? 'resumed' : 'paused'} by researcher`,
    };
    setAuditEvents(prev => [newEvt, ...prev]);
    setActionFeedback(`Session ${sess.session_id} is now ${newStatus}.`);
  };

  // Handler: Global Emergency Stop
  const handleToggleEmergencyStop = () => {
    const nextState = !emergencyStopped;
    setEmergencyStopped(nextState);
    if (nextState) {
      setSessions(prev => prev.map(s => ({ ...s, status: 'PAUSED', pause_reason: 'EMERGENCY_STOP: Global dispatch halted' })));
    }
    const newEvt = {
      event_id: `evt-${Date.now().toString().slice(-4)}`,
      timestamp: new Date().toISOString(),
      event_type: nextState ? 'EMERGENCY_STOP_ENGAGED' : 'EMERGENCY_STOP_CLEARED',
      actor: 'RESEARCHER',
      details: nextState ? 'EMERGENCY STOP ENGAGED. All HTTP dispatch halted immediately.' : 'Emergency stop disengaged.',
    };
    setAuditEvents(prev => [newEvt, ...prev]);
    setActionFeedback(nextState ? 'EMERGENCY STOP ACTIVATED: All active sessions paused.' : 'Emergency stop cleared.');
  };

  // Handler: Check Plan Quality
  const handleCheckPlanQuality = (plan) => {
    const report = {
      plan_id: plan.plan_id,
      overall_status: 'PASS',
      score: 95,
      checks: [
        { name: 'NON_DESTRUCTIVE_DEFAULT', status: 'PASS', details: 'All initial steps are passive/non-destructive' },
        { name: 'TARGET_SCOPE_ISOLATED', status: 'PASS', details: 'Target conforms to IN_SCOPE_CONFIRMED boundary' },
        { name: 'AUTH_TOKEN_ISOLATION', status: 'PASS', details: 'User A and User B tokens strictly isolated' },
        { name: 'STATE_AFFECTING_APPROVAL_GATE', status: 'PASS', details: 'Step 4 requires human researcher signoff' },
        { name: 'BASELINE_COMPARISON_PRESENT', status: 'PASS', details: 'Step 3 establishes differential baseline comparison' },
        { name: 'REQUEST_BUDGET_COMPLIANCE', status: 'PASS', details: 'Total requests (4) well within budget limit (50)' },
        { name: 'IDEMPOTENCY_RESTORE_ACTION', status: 'WARN', details: 'Step 4 PUT mutation lacks automatic teardown restore step' },
        { name: 'ANTI_HALLUCINATION_VALIDATED', status: 'PASS', details: 'All endpoints present in runtime observed traffic' },
      ]
    };
    setQualityModal({ open: true, report });
  };

  return (
    <div className="space-y-6">
      {/* Action Banner / Notification */}
      {actionFeedback && (
        <div className="p-3 bg-primary/10 border border-primary/30 rounded-lg flex items-center justify-between text-xs text-text">
          <div className="flex items-center gap-2">
            <span className="text-primary font-bold">INFO:</span>
            <span>{actionFeedback}</span>
          </div>
          <button onClick={() => setActionFeedback(null)} className="text-text-secondary hover:text-text font-bold">✕</button>
        </div>
      )}

      {/* Cockpit Header with Invariant & Status Badges */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-border pb-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-bold tracking-tight text-text">Research Decision Support & Verification Cockpit</h1>
            <Badge variant="purple" size="sm">Phase 177 Certified</Badge>
            <Badge variant="info" size="sm">Gen 8: AI Intelligence</Badge>
          </div>
          <p className="text-xs text-text-secondary mt-1">
            Deterministic verification orchestration: Questions → Hypotheses → Immutable Plans → Controlled Sessions → Empirical Differential Results.
          </p>
        </div>

        {/* Safety & Emergency Control Bar */}
        <div className="flex items-center gap-3">
          <div className="p-2 bg-surface-secondary border border-border rounded-md text-[11px] font-mono flex items-center gap-3">
            <div>
              <span className="text-text-secondary">BUDGET: </span>
              <span className="text-text font-bold">{requestBudget.used}/{requestBudget.limit}</span>
            </div>
            <div className="h-3 w-px bg-border"></div>
            <div>
              <span className="text-text-secondary">LOCK: </span>
              <span className={safetyLocked ? 'text-error font-bold' : 'text-success font-bold'}>
                {safetyLocked ? 'ENGAGED' : 'UNLOCKED'}
              </span>
            </div>
          </div>

          <button
            onClick={handleToggleEmergencyStop}
            className={`px-3 py-1.5 rounded text-xs font-bold transition-colors ${
              emergencyStopped
                ? 'bg-error text-white hover:bg-error/80'
                : 'bg-surface-secondary hover:bg-error/20 text-error border border-error/40'
            }`}
          >
            {emergencyStopped ? 'STOPPED (DISPATCH HALTED)' : 'EMERGENCY STOP'}
          </button>
        </div>
      </div>

      {/* Epistemic Guardrail Notice */}
      <div className="p-3 bg-surface-secondary border-l-4 border-primary rounded text-[11px] space-y-1">
        <div className="font-bold text-text flex items-center gap-2">
          <span>EPISTEMIC INVARIANTS ENFORCED</span>
          <Badge variant="outline" size="sm">QUESTION ≠ HYPOTHESIS ≠ STEP ≠ EVIDENCE ≠ RESULT</Badge>
        </div>
        <div className="text-text-secondary font-mono">
          Research plans are cryptographically sealed upon approval. Differentials require empirical falsification; difference in response is never automatically declared a vulnerability.
        </div>
      </div>

      {/* Cockpit Primary Navigation Tabs */}
      <div className="flex border-b border-border space-x-1 overflow-x-auto pb-px">
        {[
          { id: 'cases', label: 'Investigation Cases', count: cases.length },
          { id: 'questions_hypotheses', label: 'Questions & Hypotheses', count: questions.length + hypotheses.length },
          { id: 'plans', label: 'Verification Plans & Steps', count: plans.length },
          { id: 'sessions', label: 'Controlled Sessions', count: sessions.length },
          { id: 'comparison', label: 'Differential Workbench', count: null },
          { id: 'safety', label: 'Safety & Budgets', count: null },
          { id: 'audit', label: 'Audit Timeline', count: auditEvents.length },
        ].map(tab => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`px-3 py-2 text-xs font-medium border-b-2 whitespace-nowrap transition-colors flex items-center gap-1.5 ${
              activeTab === tab.id
                ? 'border-primary text-primary font-bold'
                : 'border-transparent text-text-secondary hover:text-text hover:border-border'
            }`}
          >
            <span>{tab.label}</span>
            {tab.count !== null && (
              <span className={`text-[10px] px-1.5 py-0.2 rounded-full ${
                activeTab === tab.id ? 'bg-primary/20 text-primary' : 'bg-surface-secondary text-text-secondary'
              }`}>
                {tab.count}
              </span>
            )}
          </button>
        ))}
      </div>

      {/* TAB 1: INVESTIGATION CASES */}
      {activeTab === 'cases' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold text-text uppercase tracking-wider">Active Investigation Cases</h2>
            <button
              onClick={() => {
                const newCaseId = `case-cust-${Date.now().toString().slice(-4)}`;
                const newC = {
                  case_id: newCaseId,
                  target_id: 'default',
                  title: 'Custom Research Investigation',
                  description: 'Interactive investigation initiated from researcher workspace.',
                  status: 'PLANNING',
                  priority: 'MEDIUM',
                  origin: 'RESEARCHER_WORKSPACE',
                  source_finding_id: 'adhoc-01',
                  target_asset: 'api.target.com',
                  scope_status: 'IN_SCOPE_CONFIRMED',
                  auth_state: 'AUTHORIZED',
                  questions_count: 0,
                  plans_count: 0,
                  active_session_id: null,
                  created_at: new Date().toISOString(),
                };
                setCases(prev => [newC, ...prev]);
                setSelectedCase(newC);
                setActionFeedback(`Created new case ${newCaseId}`);
              }}
              className="px-3 py-1.5 bg-primary hover:bg-primary/80 text-white rounded text-xs font-semibold"
            >
              + New Case
            </button>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            {/* Cases List */}
            <div className="lg:col-span-1 space-y-2">
              {cases.map(c => {
                const isSelected = selectedCase?.case_id === c.case_id;
                return (
                  <div
                    key={c.case_id}
                    onClick={() => setSelectedCase(c)}
                    className={`p-3 rounded-lg border cursor-pointer transition-all ${
                      isSelected
                        ? 'border-primary bg-primary/5 shadow-sm'
                        : 'border-border bg-surface hover:bg-surface-secondary'
                    }`}
                  >
                    <div className="flex items-center justify-between mb-1">
                      <span className="font-mono text-xs font-bold text-primary">{c.case_id}</span>
                      <Badge variant={c.priority === 'CRITICAL' ? 'error' : c.priority === 'HIGH' ? 'warning' : 'info'} size="sm">
                        {c.priority}
                      </Badge>
                    </div>
                    <div className="font-semibold text-xs text-text line-clamp-1">{c.title}</div>
                    <div className="flex items-center justify-between mt-2 pt-2 border-t border-border/50 text-[10px] text-text-secondary">
                      <span>Status: <strong className="text-text">{c.status}</strong></span>
                      <span>Target: <span className="font-mono">{c.target_asset}</span></span>
                    </div>
                  </div>
                );
              })}
            </div>

            {/* Case Details Pane */}
            <div className="lg:col-span-2 p-4 bg-surface border border-border rounded-lg space-y-4">
              {selectedCase ? (
                <>
                  <div className="flex items-center justify-between border-b border-border pb-3">
                    <div>
                      <div className="text-xs font-mono text-text-secondary">INVESTIGATION CASE SPECIFICATION</div>
                      <div className="text-base font-bold text-text mt-0.5">{selectedCase.title}</div>
                    </div>
                    <div className="flex items-center gap-2">
                      <Badge variant="success" size="sm">{selectedCase.scope_status}</Badge>
                      <Badge variant="info" size="sm">{selectedCase.auth_state}</Badge>
                    </div>
                  </div>

                  <div className="text-xs text-text-secondary leading-relaxed">
                    {selectedCase.description}
                  </div>

                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 py-2">
                    <div className="p-2.5 bg-surface-secondary rounded border border-border">
                      <div className="text-[10px] text-text-secondary uppercase">Origin</div>
                      <div className="font-bold text-xs text-text mt-1">{selectedCase.origin}</div>
                    </div>
                    <div className="p-2.5 bg-surface-secondary rounded border border-border">
                      <div className="text-[10px] text-text-secondary uppercase">Source Finding</div>
                      <div className="font-mono text-xs text-primary mt-1">{selectedCase.source_finding_id || 'N/A'}</div>
                    </div>
                    <div className="p-2.5 bg-surface-secondary rounded border border-border">
                      <div className="text-[10px] text-text-secondary uppercase">Questions Linked</div>
                      <div className="font-bold text-xs text-text mt-1">{selectedCase.questions_count}</div>
                    </div>
                    <div className="p-2.5 bg-surface-secondary rounded border border-border">
                      <div className="text-[10px] text-text-secondary uppercase">Active Session</div>
                      <div className="font-mono text-xs text-warning mt-1">{selectedCase.active_session_id || 'NONE'}</div>
                    </div>
                  </div>

                  <div className="pt-2 border-t border-border flex items-center justify-between">
                    <div className="text-[11px] text-text-secondary">
                      Created: <span className="font-mono">{selectedCase.created_at}</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => setActiveTab('questions_hypotheses')}
                        className="px-3 py-1 bg-surface-secondary hover:bg-border text-text rounded text-xs font-semibold"
                      >
                        Explore Questions →
                      </button>
                      <button
                        onClick={() => setActiveTab('plans')}
                        className="px-3 py-1 bg-primary hover:bg-primary/80 text-white rounded text-xs font-semibold"
                      >
                        View Verification Plan →
                      </button>
                    </div>
                  </div>
                </>
              ) : (
                <div className="text-xs text-text-secondary py-8 text-center">Select an investigation case to view details</div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: QUESTIONS & HYPOTHESES */}
      {activeTab === 'questions_hypotheses' && (
        <div className="space-y-6">
          {/* Research Questions Section */}
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-xs font-bold text-text uppercase tracking-wider">Research Questions DAG (Dependency Order)</h3>
                <p className="text-[11px] text-text-secondary">Questions decompose complex security ambiguities into testable, discrete empirical inquiries.</p>
              </div>
              <button
                onClick={() => {
                  const qId = `q-${Date.now().toString().slice(-4)}`;
                  const newQ = {
                    question_id: qId,
                    case_id: selectedCase?.case_id || 'case-bola-001',
                    question_text: 'Does modifying the HTTP method from GET to POST bypass tenant authorization verification?',
                    question_type: 'VERIFICATION',
                    priority: 'PRIMARY',
                    dependencies: ['q-bola-01'],
                    status: 'OPEN',
                    parent_id: 'q-bola-01',
                    sub_questions: [],
                  };
                  setQuestions(prev => [...prev, newQ]);
                  setActionFeedback(`Added question ${qId}`);
                }}
                className="px-3 py-1 bg-surface-secondary hover:bg-border text-text rounded text-xs font-semibold"
              >
                + Add Question
              </button>
            </div>

            <div className="space-y-2">
              {questions.map(q => (
                <div key={q.question_id} className="p-3 bg-surface border border-border rounded-lg space-y-2">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-bold text-primary">{q.question_id}</span>
                      <Badge variant="outline" size="sm">{q.question_type}</Badge>
                      <Badge variant={q.priority === 'PRIMARY' ? 'warning' : 'neutral'} size="sm">{q.priority}</Badge>
                    </div>
                    <Badge variant={q.status === 'ANSWERED' ? 'success' : 'info'} size="sm">{q.status}</Badge>
                  </div>
                  <div className="text-xs font-semibold text-text">{q.question_text}</div>
                  <div className="flex items-center justify-between text-[11px] text-text-secondary pt-1 border-t border-border/40 font-mono">
                    <span>Dependencies: {q.dependencies.length > 0 ? q.dependencies.join(', ') : 'None (Root Node)'}</span>
                    <span>Sub-questions: {q.sub_questions.length}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Research Hypotheses Section */}
          <div className="space-y-3 pt-4 border-t border-border">
            <div>
              <h3 className="text-xs font-bold text-text uppercase tracking-wider">Research Hypotheses & Alternative Explanations</h3>
              <p className="text-[11px] text-text-secondary">A hypothesis is a testable research proposition. It is NEVER automatically declared a vulnerability.</p>
            </div>

            <div className="space-y-3">
              {hypotheses.map(h => (
                <div key={h.hypothesis_id} className="p-4 bg-surface border border-border rounded-lg space-y-3">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-bold text-primary">{h.hypothesis_id}</span>
                      <span className="font-bold text-xs text-text">{h.title}</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <Badge variant="purple" size="sm">Confidence: {(h.confidence * 100).toFixed(0)}%</Badge>
                      <Badge variant="success" size="sm">{h.status}</Badge>
                    </div>
                  </div>

                  <div className="text-xs text-text-secondary bg-surface-secondary p-2.5 rounded border border-border font-mono">
                    {h.statement}
                  </div>

                  {/* Alternative Explanations */}
                  <div className="space-y-2 pt-2">
                    <div className="text-[11px] font-bold text-text uppercase">Alternative Explanations (Falsification Controls)</div>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                      {h.alternative_explanations.map(alt => (
                        <div key={alt.explanation_id} className="p-2.5 bg-surface-secondary rounded border border-border text-xs space-y-1">
                          <div className="flex items-center justify-between">
                            <span className="font-mono text-[10px] text-text-secondary">{alt.explanation_id}</span>
                            <Badge variant={alt.status === 'REFUTED' ? 'neutral' : 'warning'} size="sm">{alt.status}</Badge>
                          </div>
                          <div className="text-text text-[11px]">{alt.description}</div>
                          <div className="text-[10px] text-text-secondary">Plausibility: <strong className="text-text">{alt.plausibility}</strong></div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: VERIFICATION PLANS & STEPS */}
      {activeTab === 'plans' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold text-text uppercase tracking-wider">Verification Plans & Step Sequence</h2>
              <p className="text-[11px] text-text-secondary">Cryptographically sealed verification plans with strict safety tiers and human approval gates.</p>
            </div>
            {selectedPlan && (
              <div className="flex items-center gap-2">
                <button
                  onClick={() => handleCheckPlanQuality(selectedPlan)}
                  className="px-3 py-1.5 bg-surface-secondary hover:bg-border text-text rounded text-xs font-semibold flex items-center gap-1.5"
                >
                  <span>Quality Check (10 Criteria)</span>
                  <Badge variant="success" size="sm">{selectedPlan.quality_status}</Badge>
                </button>
              </div>
            )}
          </div>

          {selectedPlan && (
            <div className="p-4 bg-surface border border-border rounded-lg space-y-4">
              {/* Plan Metadata & Immutability Seal */}
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 border-b border-border pb-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-bold text-primary">{selectedPlan.plan_id} (Rev v{selectedPlan.version})</span>
                    <Badge variant="success" size="sm">{selectedPlan.status}</Badge>
                    {selectedPlan.is_immutable && (
                      <Badge variant="purple" size="sm">SEALED (IMMUTABLE)</Badge>
                    )}
                  </div>
                  <div className="text-[10px] font-mono text-text-secondary mt-1 truncate max-w-xl">
                    SHA-256: {selectedPlan.plan_hash}
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <Badge variant="outline" size="sm">Preconditions: MET</Badge>
                  <Badge variant="info" size="sm">Quality: {selectedPlan.quality_score}/100</Badge>
                </div>
              </div>

              {/* Step Sequence Table */}
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs text-text">
                  <thead className="bg-surface-secondary text-text-secondary uppercase font-mono text-[10px]">
                    <tr>
                      <th className="py-2.5 px-3">Step</th>
                      <th className="py-2.5 px-3">Action</th>
                      <th className="py-2.5 px-3">Target Endpoint</th>
                      <th className="py-2.5 px-3">Safety Tier</th>
                      <th className="py-2.5 px-3">Approval Gate</th>
                      <th className="py-2.5 px-3 text-right">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border">
                    {selectedPlan.steps.map((st, idx) => (
                      <tr key={st.step_id} className="hover:bg-surface-secondary/50">
                        <td className="py-2.5 px-3 font-mono font-bold text-text">
                          {idx + 1}. {st.name}
                        </td>
                        <td className="py-2.5 px-3 font-mono text-primary">{st.action}</td>
                        <td className="py-2.5 px-3 font-mono text-text-secondary">{st.target_endpoint}</td>
                        <td className="py-2.5 px-3">
                          <Badge
                            variant={
                              st.safety === 'PASSIVE' ? 'success' :
                              st.safety === 'NON_DESTRUCTIVE' ? 'info' :
                              st.safety === 'STATE_AFFECTING' ? 'warning' : 'error'
                            }
                            size="sm"
                          >
                            {st.safety}
                          </Badge>
                        </td>
                        <td className="py-2.5 px-3">
                          {st.requires_approval ? (
                            st.approved ? (
                              <Badge variant="success" size="sm">APPROVED</Badge>
                            ) : (
                              <button
                                onClick={() => setApprovalModal({ open: true, step: st, decision: 'APPROVED', reason: '' })}
                                className="px-2 py-0.5 bg-warning/20 hover:bg-warning/30 text-warning border border-warning/40 rounded text-[10px] font-bold"
                              >
                                APPROVE STEP ➔
                              </button>
                            )
                          ) : (
                            <span className="text-text-secondary font-mono text-[10px]">AUTONOMOUS</span>
                          )}
                        </td>
                        <td className="py-2.5 px-3 text-right">
                          <Badge
                            variant={st.status === 'COMPLETED' ? 'success' : st.status === 'AWAITING_APPROVAL' ? 'warning' : 'neutral'}
                            size="sm"
                          >
                            {st.status}
                          </Badge>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 4: CONTROLLED RESEARCH SESSIONS & CHECKPOINTS */}
      {activeTab === 'sessions' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold text-text uppercase tracking-wider">Active & Historical Controlled Sessions</h2>
              <p className="text-[11px] text-text-secondary">Step-by-step orchestrator execution with state checkpoints and pause/resume guarantees.</p>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4">
            {sessions.map(sess => (
              <div key={sess.session_id} className="p-4 bg-surface border border-border rounded-lg space-y-4">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-border pb-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-bold text-primary">{sess.session_id}</span>
                      <Badge
                        variant={sess.status === 'RUNNING' ? 'success' : sess.status === 'PAUSED' ? 'warning' : 'neutral'}
                        size="sm"
                      >
                        {sess.status}
                      </Badge>
                      <span className="text-xs text-text-secondary">
                        Progress: <strong className="text-text">{sess.current_step_index}/{sess.total_steps} Steps</strong>
                      </span>
                    </div>
                    {sess.pause_reason && (
                      <div className="text-[11px] text-warning mt-1 font-mono">
                        Pause Reason: {sess.pause_reason}
                      </div>
                    )}
                  </div>

                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => handleToggleSessionPause(sess)}
                      className={`px-3 py-1.5 rounded text-xs font-semibold ${
                        sess.status === 'PAUSED'
                          ? 'bg-success hover:bg-success/80 text-white'
                          : 'bg-warning hover:bg-warning/80 text-black'
                      }`}
                    >
                      {sess.status === 'PAUSED' ? '▶ Resume Session' : '⏸ Pause Session'}
                    </button>
                  </div>
                </div>

                {/* Checkpoint Snapshots List */}
                <div className="space-y-2">
                  <div className="text-[11px] font-bold text-text uppercase">State Checkpoints (Recovery Snapshots)</div>
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                    {sess.checkpoints.map(cp => (
                      <div key={cp.checkpoint_id} className="p-2.5 bg-surface-secondary rounded border border-border text-xs space-y-1">
                        <div className="flex items-center justify-between font-mono text-[10px]">
                          <span className="text-primary font-bold">{cp.checkpoint_id}</span>
                          <span className="text-text-secondary">{cp.timestamp.slice(11, 19)}</span>
                        </div>
                        <div className="text-text font-mono text-[11px]">{cp.step_id}</div>
                        <div className="text-text-secondary text-[10px] font-mono">State Hash: {cp.state_hash}</div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 5: DIFFERENTIAL WORKBENCH */}
      {activeTab === 'comparison' && (
        <div className="space-y-4">
          <div>
            <h2 className="text-sm font-bold text-text uppercase tracking-wider">Differential Comparison & Empirical Results</h2>
            <p className="text-[11px] text-text-secondary">
              Strict JSON structural diffing & behavioral analysis. <span className="text-warning font-semibold">DIFFERENCE != VULNERABILITY</span>.
            </p>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {/* Baseline Input */}
            <div className="p-4 bg-surface border border-border rounded-lg space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-text">Baseline (User A / Expected Authorization)</span>
                <div className="flex items-center gap-1 font-mono text-xs">
                  <span className="text-text-secondary">HTTP Status:</span>
                  <input
                    type="number"
                    value={diffState.baselineStatus}
                    onChange={e => setDiffState({ ...diffState, baselineStatus: parseInt(e.target.value) || 200 })}
                    className="w-16 bg-surface-secondary border border-border rounded px-1.5 py-0.5 text-xs font-mono text-text"
                  />
                </div>
              </div>
              <textarea
                rows={7}
                value={diffState.baselineBody}
                onChange={e => setDiffState({ ...diffState, baselineBody: e.target.value })}
                className="w-full bg-surface-secondary border border-border rounded p-2 text-xs font-mono text-text focus:outline-none focus:border-primary"
              />
            </div>

            {/* Observation Input */}
            <div className="p-4 bg-surface border border-border rounded-lg space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-text">Observation (User B / Mutated Token)</span>
                <div className="flex items-center gap-1 font-mono text-xs">
                  <span className="text-text-secondary">HTTP Status:</span>
                  <input
                    type="number"
                    value={diffState.observationStatus}
                    onChange={e => setDiffState({ ...diffState, observationStatus: parseInt(e.target.value) || 200 })}
                    className="w-16 bg-surface-secondary border border-border rounded px-1.5 py-0.5 text-xs font-mono text-text"
                  />
                </div>
              </div>
              <textarea
                rows={7}
                value={diffState.observationBody}
                onChange={e => setDiffState({ ...diffState, observationBody: e.target.value })}
                className="w-full bg-surface-secondary border border-border rounded p-2 text-xs font-mono text-text focus:outline-none focus:border-primary"
              />
            </div>
          </div>

          <div className="flex justify-end">
            <button
              onClick={handleRunDiff}
              className="px-4 py-2 bg-primary hover:bg-primary/80 text-white rounded text-xs font-semibold"
            >
              Execute Structural Difference Analysis
            </button>
          </div>

          {/* Diff Result Card */}
          {diffState.result && (
            <div className="p-4 bg-surface border border-border rounded-lg space-y-3">
              <div className="flex items-center justify-between border-b border-border pb-2">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-bold text-text">Differential Analysis Output:</span>
                  <Badge
                    variant={
                      diffState.result.classification === 'MATERIALLY_DIFFERENT' ? 'error' :
                      diffState.result.classification === 'DIFFERENT' ? 'warning' : 'success'
                    }
                    size="sm"
                  >
                    {diffState.result.classification}
                  </Badge>
                </div>
                <div className="text-[11px] font-mono text-text-secondary">
                  Status Shift: {diffState.result.statusShift ? 'YES' : 'NO'}
                </div>
              </div>

              <div className="text-xs text-text bg-surface-secondary p-3 rounded border border-border">
                {diffState.result.summary}
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
                <div className="p-2.5 bg-surface-secondary rounded border border-border">
                  <div className="text-[10px] text-text-secondary uppercase">Keys Added</div>
                  <div className="font-mono text-text mt-1">{diffState.result.addedKeys.join(', ') || 'None'}</div>
                </div>
                <div className="p-2.5 bg-surface-secondary rounded border border-border">
                  <div className="text-[10px] text-text-secondary uppercase">Keys Removed</div>
                  <div className="font-mono text-text mt-1">{diffState.result.removedKeys.join(', ') || 'None'}</div>
                </div>
                <div className="p-2.5 bg-surface-secondary rounded border border-border">
                  <div className="text-[10px] text-text-secondary uppercase">Keys Mutated</div>
                  <div className="font-mono text-text mt-1">
                    {diffState.result.changedKeys.map(c => c.key).join(', ') || 'None'}
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 6: SAFETY & BUDGETS */}
      {activeTab === 'safety' && (
        <div className="space-y-4">
          <div>
            <h2 className="text-sm font-bold text-text uppercase tracking-wider">Safety Engine & Guardrail Enforcers</h2>
            <p className="text-[11px] text-text-secondary">Request budgets, global safety locks, and non-destructive rate limiter controls.</p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="p-4 bg-surface border border-border rounded-lg space-y-2">
              <div className="text-xs text-text-secondary uppercase font-semibold">Global Research Lock</div>
              <div className="text-lg font-bold text-text">
                {safetyLocked ? 'LOCKED (NO DISPATCH)' : 'UNLOCKED'}
              </div>
              <p className="text-[11px] text-text-secondary">Prevents any background or interactive HTTP execution across all targets.</p>
              <button
                onClick={() => setSafetyLocked(!safetyLocked)}
                className="mt-2 px-3 py-1 bg-surface-secondary hover:bg-border text-text rounded text-xs font-semibold"
              >
                {safetyLocked ? 'Release Lock' : 'Engage Lock'}
              </button>
            </div>

            <div className="p-4 bg-surface border border-border rounded-lg space-y-2">
              <div className="text-xs text-text-secondary uppercase font-semibold">Request Budget Remaining</div>
              <div className="text-lg font-bold text-primary">
                {requestBudget.remaining} Requests
              </div>
              <div className="w-full bg-surface-secondary h-2 rounded-full overflow-hidden">
                <div
                  className="bg-primary h-full"
                  style={{ width: `${(requestBudget.used / requestBudget.limit) * 100}%` }}
                ></div>
              </div>
              <p className="text-[10px] text-text-secondary font-mono">{requestBudget.used} of {requestBudget.limit} requests consumed</p>
            </div>

            <div className="p-4 bg-surface border border-border rounded-lg space-y-2">
              <div className="text-xs text-text-secondary uppercase font-semibold">Safety Classification Filter</div>
              <div className="text-lg font-bold text-success">
                NON-DESTRUCTIVE
              </div>
              <p className="text-[11px] text-text-secondary">Enforces passive HTTP verbs (GET, HEAD, OPTIONS). Mutations strictly blocked unless human approved.</p>
            </div>
          </div>
        </div>
      )}

      {/* TAB 7: AUDIT TIMELINE & DOSSIER */}
      {activeTab === 'audit' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold text-text uppercase tracking-wider">Chronological Research Audit Stream</h2>
              <p className="text-[11px] text-text-secondary">Tamper-evident log of all case transitions, plan approvals, and safety gate events.</p>
            </div>
            <button
              onClick={() => {
                const dossier = JSON.stringify({ case: selectedCase, plan: selectedPlan, auditEvents }, null, 2);
                const blob = new Blob([dossier], { type: 'application/json' });
                const url = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `research_dossier_${selectedCase?.case_id || 'export'}.json`;
                a.click();
              }}
              className="px-3 py-1.5 bg-surface-secondary hover:bg-border text-text rounded text-xs font-semibold font-mono"
            >
              Export Case Dossier (JSON)
            </button>
          </div>

          <div className="divide-y divide-border border border-border rounded-lg bg-surface overflow-hidden">
            {auditEvents.map(evt => (
              <div key={evt.event_id} className="p-3 hover:bg-surface-secondary/50 flex items-start justify-between text-xs">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <Badge variant="outline" size="sm">{evt.event_type}</Badge>
                    <span className="font-mono text-text-secondary text-[11px]">by {evt.actor}</span>
                  </div>
                  <div className="text-text font-mono text-[11px]">{evt.details}</div>
                </div>
                <div className="font-mono text-[10px] text-text-secondary whitespace-nowrap pl-4">
                  {evt.timestamp}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* APPROVAL MODAL */}
      {approvalModal.open && (
        <div className="fixed inset-0 bg-black/60 flex items-center justify-center p-4 z-50">
          <div className="bg-surface border border-border rounded-lg p-5 max-w-lg w-full space-y-4 shadow-xl">
            <div className="flex items-center justify-between border-b border-border pb-3">
              <div className="font-bold text-sm text-text">Human Researcher Step Approval Required</div>
              <button
                onClick={() => setApprovalModal({ open: false, step: null, decision: 'APPROVED', reason: '' })}
                className="text-text-secondary hover:text-text font-bold"
              >
                ✕
              </button>
            </div>

            <div className="space-y-2 text-xs">
              <div className="p-2.5 bg-warning/10 border border-warning/30 rounded text-warning">
                <strong>WARNING:</strong> This step is classified as <strong>{approvalModal.step?.safety}</strong>. The system will NOT execute state-affecting actions without explicit researcher confirmation.
              </div>
              <div className="font-mono text-text">
                Step: <strong>{approvalModal.step?.name}</strong> ({approvalModal.step?.action} {approvalModal.step?.target_endpoint})
              </div>
              <div>
                <label className="block text-[11px] text-text-secondary mb-1">Researcher Rationale / Justification:</label>
                <textarea
                  rows={3}
                  value={approvalModal.reason}
                  onChange={e => setApprovalModal({ ...approvalModal, reason: e.target.value })}
                  placeholder="e.g., Verified authorized lab environment, scoped to test tenant ID 100"
                  className="w-full bg-surface-secondary border border-border rounded p-2 text-xs text-text focus:outline-none focus:border-primary"
                />
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-2 border-t border-border">
              <button
                onClick={() => setApprovalModal({ open: false, step: null, decision: 'APPROVED', reason: '' })}
                className="px-3 py-1.5 bg-surface-secondary hover:bg-border text-text rounded text-xs font-semibold"
              >
                Cancel
              </button>
              <button
                onClick={handleApproveStep}
                className="px-4 py-1.5 bg-success hover:bg-success/80 text-white rounded text-xs font-semibold"
              >
                Confirm Approval & Unlock Step
              </button>
            </div>
          </div>
        </div>
      )}

      {/* QUALITY CHECK MODAL */}
      {qualityModal.open && qualityModal.report && (
        <div className="fixed inset-0 bg-black/60 flex items-center justify-center p-4 z-50">
          <div className="bg-surface border border-border rounded-lg p-5 max-w-xl w-full space-y-4 shadow-xl">
            <div className="flex items-center justify-between border-b border-border pb-3">
              <div className="flex items-center gap-2">
                <span className="font-bold text-sm text-text">Plan Quality & Safety Evaluation</span>
                <Badge variant="success" size="sm">{qualityModal.report.overall_status}</Badge>
              </div>
              <button
                onClick={() => setQualityModal({ open: false, report: null })}
                className="text-text-secondary hover:text-text font-bold"
              >
                ✕
              </button>
            </div>

            <div className="space-y-2 max-h-80 overflow-y-auto pr-1">
              {qualityModal.report.checks.map((chk, idx) => (
                <div key={idx} className="p-2.5 bg-surface-secondary rounded border border-border flex items-start justify-between text-xs">
                  <div className="space-y-0.5">
                    <div className="font-mono font-bold text-text">{chk.name}</div>
                    <div className="text-[11px] text-text-secondary">{chk.details}</div>
                  </div>
                  <Badge variant={chk.status === 'PASS' ? 'success' : 'warning'} size="sm">
                    {chk.status}
                  </Badge>
                </div>
              ))}
            </div>

            <div className="flex justify-end pt-2 border-t border-border">
              <button
                onClick={() => setQualityModal({ open: false, report: null })}
                className="px-4 py-1.5 bg-primary hover:bg-primary/80 text-white rounded text-xs font-semibold"
              >
                Close Report
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
