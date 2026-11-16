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

export default function ResearchCampaignCockpitView({ currentCampaignId = 'camp-phase181-lead' }) {
  const [activeTab, setActiveTab] = useState('overview');
  const [researcherId, setResearcherId] = useState('jai-lead');
  const [closureJustification, setClosureJustification] = useState('All constituent cases completed and peer-verified under authorized testing bounds.');
  const [actionFeedback, setActionFeedback] = useState(null);

  // State: Campaign metadata
  const [campaign, setCampaign] = useState({
    campaign_id: currentCampaignId,
    name: 'Multi-Tenant Auth & API Gateway Security Campaign',
    objective: 'Systematically assess authentication isolation, sub-resource routing, and tenant separation boundaries.',
    status: 'ACTIVE',
    created_by: 'RESEARCHER',
    created_at: '2026-09-29T08:00:00Z',
    scope_reference: {
      target_identifiers: ['api.target-lab.internal', 'gw.target-lab.internal'],
      environments: ['lab-isolated', 'staging-cluster-01'],
      description: 'Authorized lab test environment for multi-tenant gateway research.',
    },
    authorization_reference: {
      expected_auth_types: ['JWT_BEARER', 'MTLS_INTERNAL'],
      expected_roles: ['tenant-admin', 'member', 'guest'],
    },
    case_ids: ['case-101', 'case-102', 'case-103', 'case-104'],
    thread_ids: ['th-auth-01', 'th-routing-02'],
  });

  // State: Health
  const [health, setHealth] = useState({
    status: 'HEALTHY',
    health_score: 0.92,
    active_cases_count: 2,
    blocked_cases_count: 0,
    unresolved_gaps_count: 1,
    unresolved_contradictions_count: 0,
    recommendations: ['Prioritize closing gap on GraphQL schema pagination.'],
  });

  // State: Threads
  const [threads, setThreads] = useState([
    {
      thread_id: 'th-auth-01',
      name: 'Tenant Token Validation Thread',
      status: 'ACTIVE',
      lead_case_id: 'case-101',
      case_ids: ['case-101', 'case-103'],
      initial_question: 'Does edge gateway forward unvalidated tenant claims to microservices?',
      conclusion: null,
    },
    {
      thread_id: 'th-routing-02',
      name: 'Differential Routing & WebSocket Handshake',
      status: 'RESOLVED',
      lead_case_id: 'case-102',
      case_ids: ['case-102'],
      initial_question: 'Does WebSocket session terminate on bearer token expiration?',
      conclusion: 'Handshake only validates token at connect time; subsequent frames inherit session.',
    },
  ]);

  // State: Dependency Graph
  const [relationships, setRelationships] = useState([
    {
      relationship_id: 'rel-01',
      source_case_id: 'case-102',
      target_case_id: 'case-101',
      relationship_type: 'DEPENDS_ON',
      rationale: 'WebSocket tests rely on baseline JWT auth endpoints mapped in Case 101.',
    },
    {
      relationship_id: 'rel-02',
      source_case_id: 'case-103',
      target_case_id: 'case-101',
      relationship_type: 'FOLLOWS',
      rationale: 'Privilege escalation verification follows tenant isolation testing.',
    },
    {
      relationship_id: 'rel-03',
      source_case_id: 'case-104',
      target_case_id: 'case-103',
      relationship_type: 'RELATED_TO',
      rationale: 'Cross-tenant query parameter fuzzing shares schema definitions.',
    },
  ]);

  // State: Work Queue & Tasks
  const [tasks, setTasks] = useState([
    {
      task_id: 'task-01',
      case_id: 'case-101',
      title: 'Verify Tenant ID Parameter Immutability',
      status: 'READY',
      type: 'VERIFICATION_EXECUTION',
      approval_state: 'APPROVED',
      is_execution_task: true,
      blocking_reasons: [],
    },
    {
      task_id: 'task-02',
      case_id: 'case-102',
      title: 'Analyze WebSocket Invalidation on Session Revocation',
      status: 'BLOCKED',
      type: 'HYPOTHESIS_TESTING',
      approval_state: 'PENDING_APPROVAL',
      is_execution_task: true,
      blocking_reasons: ['Prerequisite task-01 must verify token refresh mechanics.'],
    },
    {
      task_id: 'task-03',
      case_id: 'case-103',
      title: 'Document Boundary Findings in Campaign Synthesis',
      status: 'PENDING',
      type: 'RESEARCH_PLANNING',
      approval_state: 'NOT_REQUIRED',
      is_execution_task: false,
      blocking_reasons: [],
    },
  ]);

  // State: Gaps
  const [gaps, setGaps] = useState([
    {
      gap_id: 'gap-101',
      title: 'GraphQL Nested Mutation Pagination Boundary',
      scope: 'CAMPAIGN',
      severity: 'MEDIUM',
      is_resolved: false,
      description: 'GraphQL depth limiting is unenforced for cursor-based pagination.',
    },
    {
      gap_id: 'gap-102',
      title: 'mTLS Client Certificate Revocation List Timing',
      scope: 'THREAD',
      severity: 'LOW',
      is_resolved: true,
      description: 'CRL caching window measured at 60 seconds.',
    },
  ]);

  // State: Snapshots
  const [snapshots, setSnapshots] = useState([
    {
      snapshot_id: 'snap-8a101f',
      timestamp: '2026-09-29T08:30:00Z',
      trigger_reason: 'MILESTONE_CHECKPOINT',
      health_score: 0.88,
      state_hash: 'd41d8cd98f00b204e9800998ecf8427e0123456789abcdef0123456789abcdef',
    },
    {
      snapshot_id: 'snap-9c204b',
      timestamp: '2026-09-29T10:15:00Z',
      trigger_reason: 'PRE_CLOSURE_ASSESSMENT',
      health_score: 0.92,
      state_hash: '5e884898da28047151d0e56f8dc6292773603d0d6aabbdd62a11ef721d1542d8',
    },
  ]);

  // State: AI Suggestions
  const [aiSuggestions, setAiSuggestions] = useState([
    {
      suggestion_id: 'sug-401',
      source_case_id: 'case-104',
      target_case_id: 'case-101',
      suggested_relationship: 'DEPENDS_ON',
      confidence: 0.84,
      rationale: 'Case 104 tests parameter injection on sub-routes discovered in Case 101.',
      status: 'SUGGESTED',
    },
  ]);

  // Handlers
  const handleApproveTask = (taskId) => {
    setTasks((prev) =>
      prev.map((t) =>
        t.task_id === taskId
          ? { ...t, approval_state: 'APPROVED', status: 'READY', blocking_reasons: [] }
          : t
      )
    );
    setActionFeedback(`Task ${taskId} approved for manual researcher execution.`);
  };

  const handleCompleteTask = (taskId) => {
    setTasks((prev) =>
      prev.map((t) => (t.task_id === taskId ? { ...t, status: 'COMPLETED' } : t))
    );
    setActionFeedback(`Task ${taskId} marked as COMPLETED.`);
  };

  const handleResolveThread = (threadId) => {
    const concl = prompt('Enter documented thread conclusion:');
    if (!concl) return;
    setThreads((prev) =>
      prev.map((th) =>
        th.thread_id === threadId
          ? { ...th, status: 'RESOLVED', conclusion: concl }
          : th
      )
    );
    setActionFeedback(`Thread ${threadId} resolved.`);
  };

  const handleCaptureSnapshot = () => {
    const snapId = `snap-${Math.random().toString(16).slice(2, 8)}`;
    const newSnap = {
      snapshot_id: snapId,
      timestamp: new Date().toISOString(),
      trigger_reason: 'MANUAL_COCKPIT_CHECKPOINT',
      health_score: health.health_score,
      state_hash: `${Math.random().toString(16).slice(2)}${Math.random().toString(16).slice(2)}`,
    };
    setSnapshots([newSnap, ...snapshots]);
    setActionFeedback(`Snapshot ${snapId} captured and sealed.`);
  };

  const handleAcceptSuggestion = (sugId) => {
    setAiSuggestions((prev) =>
      prev.map((s) => (s.suggestion_id === sugId ? { ...s, status: 'ACCEPTED' } : s))
    );
    setActionFeedback(`AI recommendation ${sugId} accepted into campaign dependencies.`);
  };

  return (
    <div className="space-y-6">
      {/* Header Panel */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 p-5 bg-surface-secondary border border-border rounded-xl">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-bold text-text tracking-tight">{campaign.name}</h1>
            <Badge variant="purple" size="sm">Phase 181</Badge>
            <Badge variant="success" size="sm">{campaign.status}</Badge>
          </div>
          <p className="text-xs text-text-secondary font-mono">{campaign.campaign_id} • Lead: {campaign.created_by}</p>
          <p className="text-xs text-text max-w-2xl mt-1">{campaign.objective}</p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="px-3 py-2 bg-surface rounded-lg border border-border text-center">
            <div className="text-[10px] uppercase font-mono text-text-secondary">Health Score</div>
            <div className="text-base font-bold text-success">{(health.health_score * 100).toFixed(0)}%</div>
          </div>
          <div className="px-3 py-2 bg-surface rounded-lg border border-border text-center">
            <div className="text-[10px] uppercase font-mono text-text-secondary">Active Cases</div>
            <div className="text-base font-bold text-primary">{campaign.case_ids.length}</div>
          </div>
          <div className="px-3 py-2 bg-surface rounded-lg border border-border text-center">
            <div className="text-[10px] uppercase font-mono text-text-secondary">Threads</div>
            <div className="text-base font-bold text-purple">{threads.length}</div>
          </div>
          <button
            onClick={handleCaptureSnapshot}
            className="px-3 py-2 bg-primary hover:bg-primary-hover text-white rounded-lg text-xs font-semibold"
          >
            Capture Snapshot
          </button>
        </div>
      </div>

      {/* Epistemic Boundary Alert Banner */}
      <div className="p-3 bg-amber-500/10 border border-amber-500/30 rounded-lg text-xs text-amber-300 flex items-center justify-between">
        <div>
          <span className="font-bold">EPISTEMIC BOUNDARY: </span>
          Campaign membership organizes research inquiries; it NEVER confers execution authorization or alters target scope. Each case independently resolves its own target scope and permissions.
        </div>
        <Badge variant="warning" size="sm">NON-AUTONOMOUS</Badge>
      </div>

      {actionFeedback && (
        <div className="p-3 bg-primary/10 border border-primary/30 rounded-lg text-xs text-primary flex justify-between items-center">
          <span>{actionFeedback}</span>
          <button onClick={() => setActionFeedback(null)} className="text-xs underline ml-4">Dismiss</button>
        </div>
      )}

      {/* Navigation Tabs */}
      <div className="flex border-b border-border space-x-2 text-xs font-medium">
        {[
          { id: 'overview', label: 'Campaign Overview & State' },
          { id: 'dag', label: 'Multi-Case Dependency Graph' },
          { id: 'threads', label: 'Research Threads' },
          { id: 'queue', label: 'Work Queue & Task Readiness' },
          { id: 'gaps', label: 'Gaps & Contradictions' },
          { id: 'snapshots', label: 'Archival Snapshots' },
          { id: 'ai', label: 'AI Advisory & Suggestions' },
          { id: 'closure', label: 'Closure Assessment' },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`pb-2 px-3 transition-colors ${
              activeTab === tab.id
                ? 'border-b-2 border-primary text-primary font-semibold'
                : 'text-text-secondary hover:text-text'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* TAB 1: OVERVIEW */}
      {activeTab === 'overview' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          <div className="p-4 bg-surface-secondary border border-border rounded-xl space-y-3">
            <h3 className="text-sm font-semibold text-text">Descriptive Scope Reference</h3>
            <div className="space-y-1 text-xs font-mono">
              <div className="text-text-secondary">Targets:</div>
              <div className="text-primary font-bold">{campaign.scope_reference.target_identifiers.join(', ')}</div>
              <div className="text-text-secondary mt-2">Environments:</div>
              <div className="text-text">{campaign.scope_reference.environments.join(', ')}</div>
            </div>
            <p className="text-xs text-text-secondary mt-2">
              {campaign.scope_reference.description}
            </p>
          </div>

          <div className="p-4 bg-surface-secondary border border-border rounded-xl space-y-3">
            <h3 className="text-sm font-semibold text-text">Descriptive Authorization Reference</h3>
            <div className="space-y-1 text-xs font-mono">
              <div className="text-text-secondary">Expected Auth Schemes:</div>
              <div className="text-purple font-bold">{campaign.authorization_reference.expected_auth_types.join(', ')}</div>
              <div className="text-text-secondary mt-2">Expected Roles:</div>
              <div className="text-text">{campaign.authorization_reference.expected_roles.join(', ')}</div>
            </div>
            <p className="text-xs text-text-secondary mt-2">
              Campaign membership never authorizes action. Execution tasks must verify independent active credentials.
            </p>
          </div>

          <div className="md:col-span-2 p-4 bg-surface-secondary border border-border rounded-xl space-y-3">
            <h3 className="text-sm font-semibold text-text">Constituent Research Cases</h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-3">
              {campaign.case_ids.map((cid, i) => (
                <div key={cid} className="p-3 bg-surface border border-border rounded-lg space-y-1">
                  <div className="flex justify-between items-center">
                    <span className="text-xs font-mono font-bold text-primary">{cid}</span>
                    <Badge variant={i % 2 === 0 ? 'success' : 'info'} size="sm">
                      {i % 2 === 0 ? 'COMPLETED' : 'ACTIVE'}
                    </Badge>
                  </div>
                  <div className="text-[11px] text-text-secondary">Constituent Case {i + 1}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: MULTI-CASE DEPENDENCY GRAPH (DAG) */}
      {activeTab === 'dag' && (
        <div className="space-y-4">
          <div className="flex justify-between items-center">
            <h3 className="text-sm font-semibold text-text">Constituent Case Dependency Topology</h3>
            <Badge variant="success" size="sm">DAG Valid: 0 Cycles Detected</Badge>
          </div>

          <div className="p-4 bg-surface-secondary border border-border rounded-xl space-y-3">
            <div className="text-xs text-text-secondary mb-2 font-mono">
              Topological Research Sequencing: case-101 → case-102 → case-103 → case-104
            </div>
            <div className="space-y-2">
              {relationships.map((r) => (
                <div key={r.relationship_id} className="p-3 bg-surface border border-border rounded-lg flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <span className="font-mono text-xs font-bold text-primary">{r.source_case_id}</span>
                    <Badge variant="warning" size="sm">{r.relationship_type}</Badge>
                    <span className="font-mono text-xs font-bold text-purple">{r.target_case_id}</span>
                  </div>
                  <div className="text-xs text-text-secondary max-w-md text-right">
                    {r.rationale}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: THREADS */}
      {activeTab === 'threads' && (
        <div className="space-y-4">
          <div className="flex justify-between items-center">
            <h3 className="text-sm font-semibold text-text">Research Threads</h3>
            <span className="text-xs text-text-secondary">{threads.length} Threads registered</span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {threads.map((th) => (
              <div key={th.thread_id} className="p-4 bg-surface-secondary border border-border rounded-xl space-y-3">
                <div className="flex justify-between items-start">
                  <div>
                    <h4 className="text-sm font-bold text-text">{th.name}</h4>
                    <span className="text-xs text-text-secondary font-mono">{th.thread_id}</span>
                  </div>
                  <Badge variant={th.status === 'RESOLVED' ? 'success' : 'info'} size="sm">
                    {th.status}
                  </Badge>
                </div>
                <div className="text-xs text-text bg-surface p-2 rounded border border-border">
                  <span className="font-semibold text-text-secondary">Core Question: </span>
                  {th.initial_question}
                </div>
                {th.conclusion && (
                  <div className="text-xs text-success bg-success/5 p-2 rounded border border-success/20">
                    <span className="font-semibold">Documented Conclusion: </span>
                    {th.conclusion}
                  </div>
                )}
                <div className="flex justify-between items-center pt-2">
                  <span className="text-xs text-text-secondary">Attached Cases: {th.case_ids.join(', ')}</span>
                  {th.status === 'ACTIVE' && (
                    <button
                      onClick={() => handleResolveThread(th.thread_id)}
                      className="px-2 py-1 bg-surface-hover hover:bg-border text-text rounded text-xs"
                    >
                      Resolve Thread
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 4: WORK QUEUE & TASKS */}
      {activeTab === 'queue' && (
        <div className="space-y-4">
          <div className="flex justify-between items-center">
            <h3 className="text-sm font-semibold text-text">Explainable Researcher Work Queue</h3>
            <span className="text-xs text-text-secondary">Human-in-the-Loop Execution Gates</span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-text">
              <thead className="bg-surface-secondary text-text-secondary uppercase font-mono text-[10px]">
                <tr>
                  <th className="py-2 px-3">Task ID</th>
                  <th className="py-2 px-3">Title</th>
                  <th className="py-2 px-3">Type</th>
                  <th className="py-2 px-3">Case</th>
                  <th className="py-2 px-3">Status</th>
                  <th className="py-2 px-3">Approval Gate</th>
                  <th className="py-2 px-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {tasks.map((t) => (
                  <tr key={t.task_id} className="hover:bg-surface-hover">
                    <td className="py-2 px-3 font-mono text-primary font-bold">{t.task_id}</td>
                    <td className="py-2 px-3 font-medium">{t.title}</td>
                    <td className="py-2 px-3"><Badge variant="neutral" size="sm">{t.type}</Badge></td>
                    <td className="py-2 px-3 font-mono text-text-secondary">{t.case_id}</td>
                    <td className="py-2 px-3">
                      <Badge variant={t.status === 'READY' ? 'success' : t.status === 'BLOCKED' ? 'error' : 'neutral'} size="sm">
                        {t.status}
                      </Badge>
                    </td>
                    <td className="py-2 px-3">
                      <Badge variant={t.approval_state === 'APPROVED' ? 'success' : 'warning'} size="sm">
                        {t.approval_state}
                      </Badge>
                    </td>
                    <td className="py-2 px-3 text-right space-x-2">
                      {t.approval_state === 'PENDING_APPROVAL' && (
                        <button
                          onClick={() => handleApproveTask(t.task_id)}
                          className="px-2 py-1 bg-primary text-white rounded text-[11px] font-semibold"
                        >
                          Approve
                        </button>
                      )}
                      {t.status === 'READY' && (
                        <button
                          onClick={() => handleCompleteTask(t.task_id)}
                          className="px-2 py-1 bg-surface-hover hover:bg-border text-text rounded text-[11px]"
                        >
                          Complete
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 5: GAPS & CONTRADICTIONS */}
      {activeTab === 'gaps' && (
        <div className="space-y-4">
          <h3 className="text-sm font-semibold text-text">Documented Research Gaps</h3>
          <div className="space-y-3">
            {gaps.map((g) => (
              <div key={g.gap_id} className="p-3 bg-surface-secondary border border-border rounded-lg flex justify-between items-start">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-xs text-text">{g.title}</span>
                    <Badge variant={g.severity === 'MEDIUM' ? 'warning' : 'neutral'} size="sm">{g.severity}</Badge>
                    <Badge variant={g.is_resolved ? 'success' : 'outline'} size="sm">
                      {g.is_resolved ? 'RESOLVED' : 'OPEN'}
                    </Badge>
                  </div>
                  <p className="text-xs text-text-secondary">{g.description}</p>
                </div>
                <span className="text-[10px] font-mono text-text-secondary">{g.scope}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 6: ARCHIVAL SNAPSHOTS */}
      {activeTab === 'snapshots' && (
        <div className="space-y-4">
          <div className="flex justify-between items-center">
            <h3 className="text-sm font-semibold text-text">Immutable State Snapshots</h3>
            <button
              onClick={handleCaptureSnapshot}
              className="px-3 py-1 bg-primary text-white rounded text-xs font-semibold"
            >
              Take Checkpoint Snapshot
            </button>
          </div>
          <div className="space-y-3">
            {snapshots.map((s) => (
              <div key={s.snapshot_id} className="p-3 bg-surface-secondary border border-border rounded-lg flex justify-between items-center">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-bold text-primary">{s.snapshot_id}</span>
                    <Badge variant="purple" size="sm">{s.trigger_reason}</Badge>
                    <span className="text-xs text-text-secondary">Health: {(s.health_score * 100).toFixed(0)}%</span>
                  </div>
                  <div className="text-[10px] font-mono text-text-secondary">Hash: {s.state_hash}</div>
                </div>
                <span className="text-xs text-text-secondary">{s.timestamp}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 7: AI ADVISORY & SUGGESTIONS */}
      {activeTab === 'ai' && (
        <div className="space-y-4">
          <div className="p-3 bg-purple-500/10 border border-purple-500/30 rounded-lg text-xs text-purple-300">
            <span className="font-bold">AI ADVISORY NOTICE: </span>
            AI suggestions are strictly advisory and require explicit researcher confirmation before adopting dependencies or modifying execution sequencing.
          </div>

          <div className="space-y-3">
            {aiSuggestions.map((s) => (
              <div key={s.suggestion_id} className="p-4 bg-surface-secondary border border-border rounded-xl space-y-2">
                <div className="flex justify-between items-center">
                  <div className="flex items-center gap-2 font-mono text-xs font-bold">
                    <span className="text-primary">{s.source_case_id}</span>
                    <span className="text-text-secondary">→</span>
                    <span className="text-purple">{s.target_case_id}</span>
                    <Badge variant="warning" size="sm">{s.suggested_relationship}</Badge>
                    <span className="text-xs text-text-secondary">Confidence: {(s.confidence * 100).toFixed(0)}%</span>
                  </div>
                  <Badge variant={s.status === 'ACCEPTED' ? 'success' : 'neutral'} size="sm">{s.status}</Badge>
                </div>
                <p className="text-xs text-text">{s.rationale}</p>
                {s.status === 'SUGGESTED' && (
                  <div className="flex justify-end gap-2 pt-2">
                    <button
                      onClick={() => handleAcceptSuggestion(s.suggestion_id)}
                      className="px-3 py-1 bg-primary text-white rounded text-xs font-semibold"
                    >
                      Accept Dependency
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 8: CLOSURE ASSESSMENT */}
      {activeTab === 'closure' && (
        <div className="space-y-4 p-5 bg-surface-secondary border border-border rounded-xl">
          <div className="space-y-1">
            <h3 className="text-base font-bold text-text">Formal Research Campaign Closure</h3>
            <p className="text-xs text-text-secondary">
              Closure attests that the organized research inquiry has completed. It NEVER implies or declares that the target is secure.
            </p>
          </div>

          <div className="space-y-3 pt-2">
            <div>
              <label className="text-xs font-semibold text-text-secondary block mb-1">Authenticated Researcher ID</label>
              <input
                type="text"
                value={researcherId}
                onChange={(e) => setResearcherId(e.target.value)}
                className="w-full md:w-64 bg-surface border border-border rounded p-2 text-xs font-mono text-text"
              />
            </div>

            <div>
              <label className="text-xs font-semibold text-text-secondary block mb-1">Substantive Closure Justification</label>
              <textarea
                rows={3}
                value={closureJustification}
                onChange={(e) => setClosureJustification(e.target.value)}
                className="w-full bg-surface border border-border rounded p-2 text-xs text-text"
              />
            </div>

            <button
              onClick={() => {
                setCampaign({ ...campaign, status: 'COMPLETED' });
                setActionFeedback(`Campaign ${campaign.campaign_id} formally closed by ${researcherId}.`);
              }}
              className="px-4 py-2 bg-success text-white rounded-lg text-xs font-bold hover:bg-success/90"
            >
              Sign-Off & Complete Campaign
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
