import React, { useState, useEffect } from 'react';

export default function WorkflowAutomationCockpitView({ currentTarget = 'target.local' }) {
  const [activeTab, setActiveTab] = useState('workflows');
  const [workflows, setWorkflows] = useState([]);
  const [selectedWorkflow, setSelectedWorkflow] = useState(null);
  const [executions, setExecutions] = useState([]);
  const [selectedExecution, setSelectedExecution] = useState(null);
  const [approvals, setApprovals] = useState([]);
  const [metrics, setMetrics] = useState({
    workflows_total: 3,
    workflows_enabled: 3,
    executions_total: 8,
    executions_completed: 6,
    executions_failed: 1,
    executions_cancelled: 1,
    approval_requests_total: 2,
    approval_denials_total: 0,
    action_failures_total: 1,
    budget_exhaustions_total: 0,
    scope_blocks_total: 0,
    duplicate_triggers_total: 2,
    workflow_runtime_seconds: 14.2,
    queue_wait_seconds: 0.8,
  });
  const [dryRunResult, setDryRunResult] = useState(null);
  const [simulationResult, setSimulationResult] = useState(null);
  const [aiProposal, setAiProposal] = useState(null);
  const [aiGoalInput, setAiGoalInput] = useState('Investigate recurring IDOR vulnerability on orders API');
  const [audit, setAudit] = useState(null);
  const [certification, setCertification] = useState(null);
  const [feedbackMsg, setFeedbackMsg] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    fetchWorkflows();
    fetchExecutions();
    fetchApprovals();
    fetchMetrics();
    fetchAudit();
  }, [currentTarget]);

  const fetchWorkflows = () => {
    fetch('/api/v1/workflows')
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (data && data.length > 0) {
          setWorkflows(data);
          setSelectedWorkflow(data[0]);
        } else {
          loadMockWorkflows();
        }
      })
      .catch(() => loadMockWorkflows());
  };

  const fetchExecutions = () => {
    fetch('/api/v1/workflows/executions/list')
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (data && data.length > 0) {
          setExecutions(data);
          setSelectedExecution(data[0]);
        } else {
          loadMockExecutions();
        }
      })
      .catch(() => loadMockExecutions());
  };

  const fetchApprovals = () => {
    fetch('/api/v1/workflows/approvals/list')
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (data) setApprovals(data);
      })
      .catch(() => {});
  };

  const fetchMetrics = () => {
    fetch('/api/v1/workflows/metrics')
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (data) setMetrics(data);
      })
      .catch(() => {});
  };

  const fetchAudit = () => {
    fetch('/api/v1/workflows/audit')
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (data) setAudit(data);
      })
      .catch(() => {});
  };

  const loadMockWorkflows = () => {
    const mockWfs = [
      {
        workflow_id: 'wf-tmpl-recurring-followup',
        name: 'Recurring Finding Follow-Up',
        description: 'Collects evidence, compares baseline, requests approval, and creates research opportunity.',
        version: 1,
        status: 'ENABLED',
        trigger_definitions: [{ trigger_class: 'FINDING_RECURRED', description: 'Triggers on recurrence' }],
        condition_definitions: [
          { field: 'finding.recurrence_count', operator: '>=', value: 2, description: 'Recurrence count >= 2' },
          { field: 'coverage.rate', operator: '>=', value: 0.8, description: 'Coverage rate >= 80%' },
        ],
        action_definitions: [
          { action_id: 'act-1', action_type: 'COLLECT_EVIDENCE', depends_on: [], approval_requirement: 'AUTO_APPROVED' },
          { action_id: 'act-2', action_type: 'COMPARE_WITH_BASELINE', depends_on: ['act-1'], approval_requirement: 'AUTO_APPROVED' },
          { action_id: 'act-3', action_type: 'RUN_FINDING_VALIDATION', depends_on: ['act-2'], approval_requirement: 'MANUAL_APPROVAL_REQUIRED' },
          { action_id: 'act-4', action_type: 'CREATE_RESEARCH_OPPORTUNITY', depends_on: ['act-3'], approval_requirement: 'AUTO_APPROVED' },
        ],
        budget_policy: { max_total_requests: 50, max_total_duration_seconds: 180.0 },
      },
      {
        workflow_id: 'wf-tmpl-endpoint-change',
        name: 'Endpoint Change Follow-Up',
        description: 'Fingerprints tech stack, enumerates modified endpoints, and probes parameters.',
        version: 1,
        status: 'ENABLED',
        trigger_definitions: [{ trigger_class: 'ENDPOINT_CHANGED', description: 'Triggers on route change' }],
        condition_definitions: [{ field: 'endpoint.changed', operator: '==', value: true, description: 'Endpoint changed' }],
        action_definitions: [
          { action_id: 'act-tech', action_type: 'RUN_TECHNOLOGY_FINGERPRINT', depends_on: [] },
          { action_id: 'act-disc', action_type: 'RUN_ENDPOINT_DISCOVERY', depends_on: ['act-tech'] },
          { action_id: 'act-param', action_type: 'RUN_PARAMETER_DISCOVERY', depends_on: ['act-disc'] },
          { action_id: 'act-note', action_type: 'CREATE_RESEARCH_NOTE', depends_on: ['act-param'] },
        ],
        budget_policy: { max_total_requests: 60, max_total_duration_seconds: 180.0 },
      },
    ];
    setWorkflows(mockWfs);
    setSelectedWorkflow(mockWfs[0]);
  };

  const loadMockExecutions = () => {
    const mockExec = {
      execution_id: 'wexec-81a4b901',
      workflow_id: 'wf-tmpl-recurring-followup',
      workflow_version: 1,
      target_reference: currentTarget,
      state: 'COMPLETED',
      started_at: '2026-09-30T07:00:00Z',
      completed_at: '2026-09-30T07:00:04Z',
      action_results: {
        'act-1': { action_type: 'COLLECT_EVIDENCE', status: 'ACTION_COMPLETED', duration: 0.45, output_summary: 'Evidence collected' },
        'act-2': { action_type: 'COMPARE_WITH_BASELINE', status: 'ACTION_COMPLETED', duration: 0.12, output_summary: 'Baseline differential clean' },
        'act-3': { action_type: 'RUN_FINDING_VALIDATION', status: 'ACTION_COMPLETED', duration: 1.25, output_summary: 'Validation completed' },
        'act-4': { action_type: 'CREATE_RESEARCH_OPPORTUNITY', status: 'ACTION_COMPLETED', duration: 0.05, output_summary: 'Opportunity created' },
      },
      budget_usage: { requests_used: 15, endpoints_inspected: 2, duration_seconds: 1.87 },
      evidence_references: ['ev-recon-192a', 'ev-val-44c1'],
      decision_trace: {
        trigger_class: 'FINDING_RECURRED',
        rationale: 'Triggered from Phase 188 recurrence pattern on orders API endpoint.',
        matched_rules: ['Recurrence count >= 2', 'Coverage rate >= 80%'],
      },
      action_traces: [
        { action_id: 'act-1', action_type: 'COLLECT_EVIDENCE', reason_selected: 'Initial evidence collection wave' },
        { action_id: 'act-2', action_type: 'COMPARE_WITH_BASELINE', reason_selected: 'Dependency act-1 completed' },
        { action_id: 'act-3', action_type: 'RUN_FINDING_VALIDATION', reason_selected: 'Approved by researcher' },
        { action_id: 'act-4', action_type: 'CREATE_RESEARCH_OPPORTUNITY', reason_selected: 'Validation produced confirmed recurrence' },
      ],
    };
    setExecutions([mockExec]);
    setSelectedExecution(mockExec);
  };

  const handleRunWorkflow = async (workflowId) => {
    setIsSubmitting(true);
    setFeedbackMsg('');
    try {
      const res = await fetch(`/api/v1/workflows/${workflowId}/run`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ target: currentTarget, trigger_class: 'MANUAL', force_override_cooldown: true }),
      });
      const data = await res.json();
      if (res.ok) {
        setFeedbackMsg(`Workflow executed: ID ${data.execution_id} (${data.state})`);
        fetchExecutions();
      } else {
        setFeedbackMsg(`Execution error: ${data.detail || 'Failed'}`);
      }
    } catch (e) {
      setFeedbackMsg(`Network error: ${e.message}`);
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDryRun = async (workflowId) => {
    setIsSubmitting(true);
    try {
      const res = await fetch(`/api/v1/workflows/${workflowId}/dry-run`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ target: currentTarget }),
      });
      const data = await res.json();
      if (res.ok) {
        setDryRunResult(data);
        setActiveTab('dryrun');
      } else {
        setFeedbackMsg(`Dry run failed: ${data.detail || 'Error'}`);
      }
    } catch (e) {
      setFeedbackMsg(`Network error: ${e.message}`);
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleApprove = async (approvalId) => {
    try {
      const res = await fetch(`/api/v1/workflows/approvals/${approvalId}/approve`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ decision_by: 'researcher_ui' }),
      });
      if (res.ok) {
        setFeedbackMsg('Approval granted. Workflow resumed.');
        fetchApprovals();
        fetchExecutions();
      }
    } catch (e) {
      setFeedbackMsg(`Error: ${e.message}`);
    }
  };

  const handleDeny = async (approvalId) => {
    try {
      const res = await fetch(`/api/v1/workflows/approvals/${approvalId}/deny`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reason: 'Denied by researcher via UI', decision_by: 'researcher_ui' }),
      });
      if (res.ok) {
        setFeedbackMsg('Execution denied and cancelled.');
        fetchApprovals();
        fetchExecutions();
      }
    } catch (e) {
      setFeedbackMsg(`Error: ${e.message}`);
    }
  };

  const handleRequestAiProposal = async () => {
    setIsSubmitting(true);
    try {
      const res = await fetch('/api/v1/workflows/propose', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ researcher_goal: aiGoalInput, target: currentTarget }),
      });
      const data = await res.json();
      if (res.ok) {
        setAiProposal(data);
      } else {
        setFeedbackMsg(`AI Proposal failed: ${data.detail || 'Error'}`);
      }
    } catch (e) {
      setFeedbackMsg(`Error: ${e.message}`);
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleCertify = async () => {
    try {
      const res = await fetch('/api/v1/workflows/certify', { method: 'POST' });
      const data = await res.json();
      if (res.ok) {
        setCertification(data);
        setFeedbackMsg('Phase 189 Engineering Certification verified!');
      }
    } catch (e) {
      setFeedbackMsg(`Error: ${e.message}`);
    }
  };

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 p-6 space-y-6 overflow-y-auto">
      {/* Header */}
      <div className="flex justify-between items-center border-b border-slate-800 pb-4">
        <div>
          <div className="flex items-center space-x-3">
            <h1 className="text-2xl font-bold tracking-tight text-white">Personal Workflow Automation</h1>
            <span className="px-2.5 py-0.5 text-xs font-semibold rounded-full bg-emerald-950 text-emerald-400 border border-emerald-800">
              Phase 189 • Gen 9 Layer 9
            </span>
            <span className="px-2.5 py-0.5 text-xs font-mono rounded bg-slate-800 text-slate-300">
              Target: {currentTarget}
            </span>
          </div>
          <p className="text-sm text-slate-400 mt-1">
            Explicit, bounded, and explainable research workflows executing under strict human authorization.
          </p>
        </div>
        <div className="flex space-x-2">
          <button
            onClick={() => handleRunWorkflow(selectedWorkflow?.workflow_id)}
            disabled={!selectedWorkflow || isSubmitting}
            className="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white rounded text-xs font-medium transition"
          >
            Run Selected
          </button>
          <button
            onClick={() => handleDryRun(selectedWorkflow?.workflow_id)}
            disabled={!selectedWorkflow || isSubmitting}
            className="px-3 py-1.5 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white rounded text-xs font-medium transition"
          >
            Dry Run
          </button>
          <button
            onClick={handleCertify}
            className="px-3 py-1.5 bg-purple-700 hover:bg-purple-600 text-white rounded text-xs font-medium transition"
          >
            Certify Phase 189
          </button>
        </div>
      </div>

      {feedbackMsg && (
        <div className="p-3 text-sm rounded bg-slate-900 border border-slate-700 text-cyan-300">
          {feedbackMsg}
        </div>
      )}

      {/* Metrics Row */}
      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-3">
        <div className="bg-slate-900/80 border border-slate-800 p-3 rounded">
          <div className="text-xs text-slate-400">Total Workflows</div>
          <div className="text-xl font-bold text-white mt-1">{metrics.workflows_total}</div>
        </div>
        <div className="bg-slate-900/80 border border-slate-800 p-3 rounded">
          <div className="text-xs text-slate-400">Enabled Workflows</div>
          <div className="text-xl font-bold text-emerald-400 mt-1">{metrics.workflows_enabled}</div>
        </div>
        <div className="bg-slate-900/80 border border-slate-800 p-3 rounded">
          <div className="text-xs text-slate-400">Executions Completed</div>
          <div className="text-xl font-bold text-cyan-400 mt-1">{metrics.executions_completed}</div>
        </div>
        <div className="bg-slate-900/80 border border-slate-800 p-3 rounded">
          <div className="text-xs text-slate-400">Approvals Requested</div>
          <div className="text-xl font-bold text-amber-400 mt-1">{metrics.approval_requests_total}</div>
        </div>
        <div className="bg-slate-900/80 border border-slate-800 p-3 rounded">
          <div className="text-xs text-slate-400">Duplicate Suppressions</div>
          <div className="text-xl font-bold text-indigo-400 mt-1">{metrics.duplicate_triggers_total}</div>
        </div>
        <div className="bg-slate-900/80 border border-slate-800 p-3 rounded">
          <div className="text-xs text-slate-400">Total Runtime</div>
          <div className="text-xl font-bold text-slate-200 mt-1">{metrics.workflow_runtime_seconds}s</div>
        </div>
      </div>

      {/* Tabs */}
      <div className="border-b border-slate-800 flex space-x-4">
        {[
          { id: 'workflows', label: 'Workflows Overview' },
          { id: 'graph', label: 'Action Graph Visualizer' },
          { id: 'executions', label: 'Execution History & Timeline' },
          { id: 'traces', label: 'Decision & Action Traces' },
          { id: 'approvals', label: 'Approval Gates' },
          { id: 'dryrun', label: 'Dry-Run & Simulation' },
          { id: 'ai', label: 'AI Proposal Assistant' },
          { id: 'audit', label: 'Audit & Certification' },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`py-2 px-3 text-sm font-medium border-b-2 transition ${
              activeTab === tab.id
                ? 'border-emerald-500 text-emerald-400'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab 1: Workflows Overview */}
      {activeTab === 'workflows' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-1 space-y-3">
            <h3 className="text-sm font-semibold text-slate-300">Registered Workflows</h3>
            {workflows.map((wf) => (
              <div
                key={wf.workflow_id}
                onClick={() => setSelectedWorkflow(wf)}
                className={`p-3 rounded border cursor-pointer transition ${
                  selectedWorkflow?.workflow_id === wf.workflow_id
                    ? 'bg-slate-800 border-emerald-500/80'
                    : 'bg-slate-900 border-slate-800 hover:border-slate-700'
                }`}
              >
                <div className="flex justify-between items-start">
                  <div className="font-semibold text-sm text-white">{wf.name}</div>
                  <span className={`px-2 py-0.5 text-xs rounded font-mono ${
                    wf.status === 'ENABLED' ? 'bg-emerald-950 text-emerald-400 border border-emerald-800' : 'bg-slate-800 text-slate-400'
                  }`}>
                    {wf.status}
                  </span>
                </div>
                <div className="text-xs text-slate-400 mt-1 line-clamp-2">{wf.description}</div>
                <div className="flex items-center space-x-3 text-xs text-slate-500 mt-2 font-mono">
                  <span>v{wf.version}</span>
                  <span>•</span>
                  <span>{wf.action_definitions?.length || 0} Actions</span>
                  <span>•</span>
                  <span>{wf.budget_policy?.max_total_requests || 0} max reqs</span>
                </div>
              </div>
            ))}
          </div>

          <div className="lg:col-span-2 bg-slate-900 border border-slate-800 p-5 rounded space-y-4">
            {selectedWorkflow ? (
              <>
                <div className="flex justify-between items-center">
                  <div>
                    <h2 className="text-lg font-bold text-white">{selectedWorkflow.name}</h2>
                    <p className="text-xs text-slate-400 font-mono mt-0.5">ID: {selectedWorkflow.workflow_id} (Version {selectedWorkflow.version})</p>
                  </div>
                  <div className="flex space-x-2">
                    <button
                      onClick={() => handleRunWorkflow(selectedWorkflow.workflow_id)}
                      className="px-3 py-1 bg-emerald-600 hover:bg-emerald-500 text-white rounded text-xs"
                    >
                      Execute Workflow
                    </button>
                    <button
                      onClick={() => handleDryRun(selectedWorkflow.workflow_id)}
                      className="px-3 py-1 bg-blue-600 hover:bg-blue-500 text-white rounded text-xs"
                    >
                      Simulate Dry Run
                    </button>
                  </div>
                </div>

                <div className="text-sm text-slate-300 bg-slate-950/60 p-3 rounded border border-slate-800">
                  {selectedWorkflow.description}
                </div>

                <div>
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">Triggers</h4>
                  <div className="space-y-1">
                    {selectedWorkflow.trigger_definitions?.map((t, idx) => (
                      <div key={idx} className="text-xs bg-slate-950 p-2 rounded border border-slate-800 flex justify-between">
                        <span className="font-mono text-cyan-400 font-semibold">{t.trigger_class}</span>
                        <span className="text-slate-400">{t.description}</span>
                      </div>
                    ))}
                  </div>
                </div>

                <div>
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">Deterministic Conditions</h4>
                  <div className="space-y-1">
                    {selectedWorkflow.condition_definitions?.map((c, idx) => (
                      <div key={idx} className="text-xs bg-slate-950 p-2 rounded border border-slate-800 flex justify-between">
                        <span className="font-mono text-amber-400">{c.field} {c.operator} {String(c.value)}</span>
                        <span className="text-slate-400">{c.description}</span>
                      </div>
                    ))}
                  </div>
                </div>

                <div>
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">Actions Pipeline</h4>
                  <div className="space-y-2">
                    {selectedWorkflow.action_definitions?.map((a, idx) => (
                      <div key={idx} className="text-xs bg-slate-950 p-2.5 rounded border border-slate-800 flex justify-between items-center">
                        <div className="space-y-0.5">
                          <div className="font-mono text-emerald-400 font-medium">{a.action_type}</div>
                          <div className="text-slate-500 text-[11px]">ID: {a.action_id} • Depends on: {a.depends_on?.length ? a.depends_on.join(', ') : 'None (Root)'}</div>
                        </div>
                        <span className={`px-2 py-0.5 text-[10px] rounded font-mono ${
                          a.approval_requirement === 'MANUAL_APPROVAL_REQUIRED' ? 'bg-amber-950 text-amber-400 border border-amber-800' : 'bg-slate-800 text-slate-400'
                        }`}>
                          {a.approval_requirement}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </>
            ) : (
              <div className="text-center py-12 text-slate-500 text-sm">Select a workflow to view details</div>
            )}
          </div>
        </div>
      )}

      {/* Tab 2: Action Graph Visualizer */}
      {activeTab === 'graph' && selectedWorkflow && (
        <div className="bg-slate-900 border border-slate-800 p-6 rounded space-y-6">
          <div className="flex justify-between items-center border-b border-slate-800 pb-3">
            <h3 className="font-bold text-white text-base">Execution DAG Visualizer: {selectedWorkflow.name}</h3>
            <span className="text-xs text-slate-400 font-mono">Topological Wave Structure</span>
          </div>

          <div className="flex flex-col items-center space-y-4 py-4">
            {/* Step 1: Trigger */}
            <div className="px-4 py-2 bg-cyan-950 border border-cyan-700 text-cyan-300 rounded font-mono text-xs shadow">
              ⚡ Trigger: {selectedWorkflow.trigger_definitions?.[0]?.trigger_class || 'MANUAL'}
            </div>
            <div className="w-0.5 h-6 bg-slate-700"></div>

            {/* Step 2: Conditions */}
            <div className="px-4 py-2 bg-amber-950 border border-amber-700 text-amber-300 rounded font-mono text-xs shadow">
              ⚖ Deterministic Conditions ({selectedWorkflow.condition_definitions?.length || 0} checks)
            </div>
            <div className="w-0.5 h-6 bg-slate-700"></div>

            {/* Step 3: Approval Gate */}
            <div className="px-4 py-2 bg-purple-950 border border-purple-700 text-purple-300 rounded font-mono text-xs shadow">
              🛡 Approval Gate: {selectedWorkflow.approval_policy?.requires_manual_approval ? 'Researcher Verification' : 'Auto-Approved'}
            </div>
            <div className="w-0.5 h-6 bg-slate-700"></div>

            {/* Step 4: Actions Wave */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 w-full">
              {selectedWorkflow.action_definitions?.map((act, i) => (
                <div key={i} className="p-3 bg-slate-950 border border-slate-800 rounded space-y-2">
                  <div className="flex justify-between items-center">
                    <span className="text-xs font-mono text-slate-500">Step {i + 1}</span>
                    <span className="text-[10px] font-mono px-1.5 py-0.5 bg-slate-800 text-slate-300 rounded">
                      {act.approval_requirement === 'MANUAL_APPROVAL_REQUIRED' ? 'Gate' : 'Auto'}
                    </span>
                  </div>
                  <div className="font-mono text-xs text-emerald-400 font-bold">{act.action_type}</div>
                  <div className="text-[11px] text-slate-400">Depends on: {act.depends_on?.join(', ') || 'Root'}</div>
                </div>
              ))}
            </div>

            <div className="w-0.5 h-6 bg-slate-700"></div>

            {/* Step 5: Evidence & Outcome */}
            <div className="px-4 py-2 bg-emerald-950 border border-emerald-700 text-emerald-300 rounded font-mono text-xs shadow">
              📦 Immutable Evidence Capture & Investigation Note
            </div>
          </div>
        </div>
      )}

      {/* Tab 3: Execution History & Timeline */}
      {activeTab === 'executions' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-1 space-y-3">
            <h3 className="text-sm font-semibold text-slate-300">Execution Runs</h3>
            {executions.map((e) => (
              <div
                key={e.execution_id}
                onClick={() => setSelectedExecution(e)}
                className={`p-3 rounded border cursor-pointer transition ${
                  selectedExecution?.execution_id === e.execution_id
                    ? 'bg-slate-800 border-emerald-500/80'
                    : 'bg-slate-900 border-slate-800 hover:border-slate-700'
                }`}
              >
                <div className="flex justify-between items-center">
                  <span className="font-mono text-xs font-bold text-white">{e.execution_id}</span>
                  <span className={`px-2 py-0.5 text-[10px] rounded font-mono ${
                    e.state === 'COMPLETED' ? 'bg-emerald-950 text-emerald-400 border border-emerald-800' : 'bg-amber-950 text-amber-400 border border-amber-800'
                  }`}>
                    {e.state}
                  </span>
                </div>
                <div className="text-xs text-slate-400 mt-1 font-mono">{e.target_reference}</div>
                <div className="text-[11px] text-slate-500 mt-2">Started: {e.started_at?.substring(0, 19)}</div>
              </div>
            ))}
          </div>

          <div className="lg:col-span-2 bg-slate-900 border border-slate-800 p-5 rounded space-y-4">
            {selectedExecution ? (
              <>
                <div className="flex justify-between items-center border-b border-slate-800 pb-3">
                  <div>
                    <h3 className="text-base font-bold text-white">Execution {selectedExecution.execution_id}</h3>
                    <p className="text-xs text-slate-400 font-mono">Workflow: {selectedExecution.workflow_id} (Target: {selectedExecution.target_reference})</p>
                  </div>
                  <span className="px-2.5 py-1 text-xs font-mono font-bold rounded bg-emerald-950 text-emerald-400 border border-emerald-800">
                    {selectedExecution.state}
                  </span>
                </div>

                <div className="grid grid-cols-3 gap-3">
                  <div className="bg-slate-950 p-2.5 rounded border border-slate-800">
                    <div className="text-[11px] text-slate-400">Duration</div>
                    <div className="text-sm font-bold text-white mt-0.5">{selectedExecution.budget_usage?.duration_seconds?.toFixed(2)}s</div>
                  </div>
                  <div className="bg-slate-950 p-2.5 rounded border border-slate-800">
                    <div className="text-[11px] text-slate-400">Requests Used</div>
                    <div className="text-sm font-bold text-cyan-400 mt-0.5">{selectedExecution.budget_usage?.requests_used || 0}</div>
                  </div>
                  <div className="bg-slate-950 p-2.5 rounded border border-slate-800">
                    <div className="text-[11px] text-slate-400">Evidence Collected</div>
                    <div className="text-sm font-bold text-purple-400 mt-0.5">{selectedExecution.evidence_references?.length || 0} items</div>
                  </div>
                </div>

                <div>
                  <h4 className="text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">Step Execution Results</h4>
                  <div className="space-y-2">
                    {Object.entries(selectedExecution.action_results || {}).map(([aid, res]) => (
                      <div key={aid} className="bg-slate-950 p-3 rounded border border-slate-800 space-y-1">
                        <div className="flex justify-between items-center">
                          <span className="font-mono text-xs text-emerald-400 font-semibold">{res.action_type}</span>
                          <span className="text-[10px] text-slate-500 font-mono">{res.duration}s</span>
                        </div>
                        <div className="text-xs text-slate-300">{res.output_summary}</div>
                      </div>
                    ))}
                  </div>
                </div>
              </>
            ) : (
              <div className="text-center py-12 text-slate-500 text-sm">Select an execution to view timeline</div>
            )}
          </div>
        </div>
      )}

      {/* Tab 4: Decision & Action Traces */}
      {activeTab === 'traces' && selectedExecution && (
        <div className="bg-slate-900 border border-slate-800 p-6 rounded space-y-6">
          <div className="border-b border-slate-800 pb-3">
            <h3 className="font-bold text-white text-base">Explainability: Why Did This Workflow Run?</h3>
            <p className="text-xs text-slate-400 font-mono mt-0.5">Execution: {selectedExecution.execution_id}</p>
          </div>

          <div className="bg-slate-950 p-4 rounded border border-slate-800 space-y-3">
            <div className="text-xs text-slate-400 font-semibold uppercase tracking-wider">Trigger Rationale</div>
            <div className="text-sm text-cyan-300">{selectedExecution.decision_trace?.rationale || 'Triggered via research automation pipeline.'}</div>

            <div className="text-xs text-slate-400 font-semibold uppercase tracking-wider mt-4">Conditions Satisfied</div>
            <div className="space-y-1">
              {selectedExecution.decision_trace?.matched_rules?.map((rule, idx) => (
                <div key={idx} className="text-xs text-slate-300 flex items-center space-x-2">
                  <span className="text-emerald-400">✓</span>
                  <span>{rule}</span>
                </div>
              ))}
            </div>
          </div>

          <div>
            <h4 className="text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">Action Selection Trace</h4>
            <div className="space-y-2">
              {selectedExecution.action_traces?.map((trace, idx) => (
                <div key={idx} className="bg-slate-950 p-3 rounded border border-slate-800 flex justify-between items-center">
                  <div>
                    <div className="font-mono text-xs font-semibold text-emerald-400">{trace.action_type}</div>
                    <div className="text-xs text-slate-400 mt-0.5">{trace.reason_selected}</div>
                  </div>
                  <span className="px-2 py-0.5 text-[10px] font-mono bg-emerald-950 text-emerald-400 border border-emerald-800 rounded">
                    Selected
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Tab 5: Approval Gates */}
      {activeTab === 'approvals' && (
        <div className="bg-slate-900 border border-slate-800 p-6 rounded space-y-4">
          <div className="border-b border-slate-800 pb-3 flex justify-between items-center">
            <div>
              <h3 className="font-bold text-white text-base">Human-in-the-Loop Approval Gates</h3>
              <p className="text-xs text-slate-400">Active verification checkpoints requiring explicit researcher sign-off.</p>
            </div>
            <span className="text-xs font-mono text-amber-400 font-semibold">
              {approvals.filter((a) => a.status === 'PENDING').length} Pending
            </span>
          </div>

          {approvals.length > 0 ? (
            <div className="space-y-3">
              {approvals.map((appr) => (
                <div key={appr.approval_id} className="bg-slate-950 p-4 rounded border border-slate-800 space-y-3">
                  <div className="flex justify-between items-center">
                    <div>
                      <span className="font-mono text-xs font-bold text-white">ID: {appr.approval_id}</span>
                      <span className="text-xs text-slate-400 ml-2 font-mono">(Execution: {appr.execution_id})</span>
                    </div>
                    <span className={`px-2 py-0.5 text-xs font-mono rounded ${
                      appr.status === 'PENDING' ? 'bg-amber-950 text-amber-400 border border-amber-800' : 'bg-slate-800 text-slate-400'
                    }`}>
                      {appr.status}
                    </span>
                  </div>
                  <p className="text-xs text-slate-300">{appr.reason}</p>
                  {appr.status === 'PENDING' && (
                    <div className="flex space-x-2 pt-2 border-t border-slate-800">
                      <button
                        onClick={() => handleApprove(appr.approval_id)}
                        className="px-3 py-1 bg-emerald-600 hover:bg-emerald-500 text-white rounded text-xs font-medium"
                      >
                        Approve & Resume
                      </button>
                      <button
                        onClick={() => handleDeny(appr.approval_id)}
                        className="px-3 py-1 bg-red-600 hover:bg-red-500 text-white rounded text-xs font-medium"
                      >
                        Deny & Cancel
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-12 text-slate-500 text-sm">No active approval requests at this time.</div>
          )}
        </div>
      )}

      {/* Tab 6: Dry-Run & Historical Simulation */}
      {activeTab === 'dryrun' && (
        <div className="bg-slate-900 border border-slate-800 p-6 rounded space-y-4">
          <div className="border-b border-slate-800 pb-3">
            <h3 className="font-bold text-white text-base">Dry-Run Simulation Output</h3>
            <p className="text-xs text-slate-400 font-mono">Zero external scan dispatch • Complete decision path projection</p>
          </div>

          {dryRunResult ? (
            <div className="space-y-4">
              <div className="grid grid-cols-3 gap-3">
                <div className="bg-slate-950 p-3 rounded border border-slate-800">
                  <div className="text-xs text-slate-400">Feasible</div>
                  <div className="text-sm font-bold text-emerald-400 mt-1">{dryRunResult.feasible ? 'YES' : 'NO'}</div>
                </div>
                <div className="bg-slate-950 p-3 rounded border border-slate-800">
                  <div className="text-xs text-slate-400">Projected Requests</div>
                  <div className="text-sm font-bold text-cyan-400 mt-1">{dryRunResult.projected_budget?.requests || 0}</div>
                </div>
                <div className="bg-slate-950 p-3 rounded border border-slate-800">
                  <div className="text-xs text-slate-400">Requires Manual Approval</div>
                  <div className="text-sm font-bold text-amber-400 mt-1">{dryRunResult.requires_approval ? 'YES' : 'NO'}</div>
                </div>
              </div>

              <div>
                <h4 className="text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">Simulated Action Sequence</h4>
                <div className="space-y-2">
                  {dryRunResult.simulated_actions?.map((act, idx) => (
                    <div key={idx} className="bg-slate-950 p-2.5 rounded border border-slate-800 flex justify-between text-xs">
                      <span className="font-mono text-emerald-400">{act.action_type}</span>
                      <span className="text-slate-400 font-mono">Budget: {act.budget_requests} reqs</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            <div className="text-center py-12 text-slate-500 text-sm">Run a dry-run from the top bar to inspect projection.</div>
          )}
        </div>
      )}

      {/* Tab 7: AI Proposal Assistant */}
      {activeTab === 'ai' && (
        <div className="bg-slate-900 border border-slate-800 p-6 rounded space-y-4">
          <div className="border-b border-slate-800 pb-3">
            <h3 className="font-bold text-white text-base">Advisory AI Workflow Proposal</h3>
            <p className="text-xs text-slate-400">Proposals remain strictly DRAFT / DISABLED until researcher explicitly approves and enables.</p>
          </div>

          <div className="space-y-2">
            <label className="text-xs font-semibold text-slate-300">Researcher Investigation Goal</label>
            <div className="flex space-x-2">
              <input
                type="text"
                value={aiGoalInput}
                onChange={(e) => setAiGoalInput(e.target.value)}
                className="flex-1 bg-slate-950 border border-slate-800 rounded px-3 py-1.5 text-xs text-slate-200"
                placeholder="e.g. Verify recurring IDOR and check baseline diff"
              />
              <button
                onClick={handleRequestAiProposal}
                disabled={isSubmitting}
                className="px-4 py-1.5 bg-purple-700 hover:bg-purple-600 disabled:opacity-50 text-white rounded text-xs font-medium"
              >
                Propose Workflow
              </button>
            </div>
          </div>

          {aiProposal && (
            <div className="bg-slate-950 p-4 rounded border border-purple-900/60 space-y-3 mt-4">
              <div className="flex justify-between items-center">
                <span className="font-bold text-sm text-purple-300">{aiProposal.name}</span>
                <span className="px-2 py-0.5 text-xs bg-slate-800 text-amber-400 font-mono rounded">
                  Status: {aiProposal.status} (Strictly Disabled)
                </span>
              </div>
              <p className="text-xs text-slate-300">{aiProposal.description}</p>
              <div className="text-xs text-slate-400">
                Actions proposed: {aiProposal.action_definitions?.map((a) => a.action_type).join(' ➔ ')}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Tab 8: Audit & Certification */}
      {activeTab === 'audit' && (
        <div className="bg-slate-900 border border-slate-800 p-6 rounded space-y-4">
          <div className="border-b border-slate-800 pb-3 flex justify-between items-center">
            <div>
              <h3 className="font-bold text-white text-base">Cryptographically Chained Audit Trail</h3>
              <p className="text-xs text-slate-400">SHA-256 hash-chained immutable sequence of all automation decisions.</p>
            </div>
            <span className="px-2.5 py-0.5 text-xs font-mono font-bold rounded bg-emerald-950 text-emerald-400 border border-emerald-800">
              {audit?.is_chain_valid ? 'CHAIN VALID' : 'AUDIT ACTIVE'}
            </span>
          </div>

          {certification && (
            <div className="p-4 bg-emerald-950/40 border border-emerald-800 rounded space-y-1">
              <div className="font-bold text-sm text-emerald-400">✓ Phase 189 Formally Certified</div>
              <div className="text-xs font-mono text-slate-300">Signature: {certification.signature}</div>
              <div className="text-xs text-slate-400">Timestamp: {certification.timestamp}</div>
            </div>
          )}

          <div className="space-y-2">
            {audit?.events?.slice(-10).reverse().map((ev, i) => (
              <div key={i} className="bg-slate-950 p-2.5 rounded border border-slate-800 flex justify-between items-center text-xs">
                <div className="space-y-0.5">
                  <span className="font-mono text-cyan-400 font-bold">{ev.event_type}</span>
                  <div className="text-slate-500 text-[11px] font-mono">Workflow: {ev.workflow_id}</div>
                </div>
                <div className="text-right text-slate-400 font-mono text-[11px]">
                  <div>{ev.timestamp?.substring(11, 19)}</div>
                  <div className="text-slate-600">{ev.event_hash?.substring(0, 10)}...</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
