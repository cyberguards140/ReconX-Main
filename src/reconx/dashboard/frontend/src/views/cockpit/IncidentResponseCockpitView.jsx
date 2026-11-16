import React, { useState, useEffect } from 'react';

export default function IncidentResponseCockpitView() {
  const [activeTab, setActiveTab] = useState('overview');
  const [statusData, setStatusData] = useState(null);
  const [plans, setPlans] = useState([]);
  const [selectedPlan, setSelectedPlan] = useState(null);
  const [playbooks, setPlaybooks] = useState([]);
  const [reportText, setReportText] = useState('');
  const [reportJson, setReportJson] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [filterStatus, setFilterStatus] = useState('');
  const [filterPriority, setFilterPriority] = useState('');

  // Form states
  const [newPlanForm, setNewPlanForm] = useState({
    case_id: 'case-demo-001',
    title: '',
    objective: '',
    priority: 'MEDIUM',
    playbook_id: 'PLAYBOOK-IDENTITY-001',
  });
  const [approvalForm, setApprovalForm] = useState({
    approver: 'secops_lead@corp.local',
    decision: 'APPROVED',
    reason: 'Approved for controlled manual execution in lab scope.',
  });
  const [execForm, setExecForm] = useState({
    action_id: '',
    reported_outcome: 'Executed step according to standard procedure.',
    status: 'OPERATOR_COMPLETED',
  });
  const [verifForm, setVerifForm] = useState({
    original_finding_id: 'find-demo-01',
    procedure_ref: 'PROC-READ-ONLY-PROBE',
    telemetry_coverage_status: 'HEALTHY',
    probe_success: true,
    probe_detail: 'Read-only check passed',
  });
  const [closeForm, setCloseForm] = useState({
    closure_outcome: 'REMEDIATED_VERIFIED',
    closure_rationale: 'All remediation actions completed and verified via read-only check.',
  });

  useEffect(() => {
    fetchStatus();
    fetchPlans();
    fetchPlaybooks();
  }, []);

  const fetchStatus = async () => {
    try {
      setLoading(true);
      const res = await fetch('/api/v1/incident-response/status');
      if (res.ok) {
        const data = await res.json();
        setStatusData(data);
      }
    } catch (err) {
      setError('Failed to connect to incident response API.');
    } finally {
      setLoading(false);
    }
  };

  const fetchPlans = async () => {
    try {
      const res = await fetch('/api/v1/incident-response/plans');
      if (res.ok) {
        const data = await res.json();
        setPlans(data);
        if (data.length > 0 && !selectedPlan) {
          selectPlan(data[0]);
        }
      }
    } catch (err) {
      console.error(err);
    }
  };

  const fetchPlaybooks = async () => {
    try {
      const res = await fetch('/api/v1/incident-response/playbooks');
      if (res.ok) {
        const data = await res.json();
        setPlaybooks(data);
      }
    } catch (err) {
      console.error(err);
    }
  };

  const selectPlan = async (p) => {
    setSelectedPlan(p);
    setReportText('');
    setReportJson(null);
    try {
      const res = await fetch(`/api/v1/incident-response/plans/${p.plan_id}`);
      if (res.ok) {
        const full = await res.json();
        setSelectedPlan(full);
        if (full.actions && full.actions.length > 0) {
          setExecForm((prev) => ({ ...prev, action_id: full.actions[0].action_id }));
        }
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleCreateFromPlaybook = async (e) => {
    e.preventDefault();
    try {
      setLoading(true);
      const res = await fetch('/api/v1/incident-response/plans/from-playbook', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          playbook_id: newPlanForm.playbook_id,
          case_id: newPlanForm.case_id,
          title: newPlanForm.title || undefined,
          priority: newPlanForm.priority,
        }),
      });
      if (res.ok) {
        const data = await res.json();
        await fetchPlans();
        if (data.plan) selectPlan(data.plan);
        setActiveTab('plans');
      }
    } catch (err) {
      setError('Failed to instantiate plan from playbook');
    } finally {
      setLoading(false);
    }
  };

  const handleRecordApproval = async (e) => {
    e.preventDefault();
    if (!selectedPlan) return;
    try {
      setLoading(true);
      const res = await fetch(`/api/v1/incident-response/plans/${selectedPlan.plan_id}/approval`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(approvalForm),
      });
      if (res.ok) {
        await selectPlan(selectedPlan);
        await fetchPlans();
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleRecordExecution = async (e) => {
    e.preventDefault();
    if (!selectedPlan || !execForm.action_id) return;
    try {
      setLoading(true);
      const res = await fetch(
        `/api/v1/incident-response/plans/${selectedPlan.plan_id}/actions/${execForm.action_id}/execution`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            reported_outcome: execForm.reported_outcome,
            status: execForm.status,
            operator_identity: 'cockpit_operator',
          }),
        }
      );
      if (res.ok) {
        await selectPlan(selectedPlan);
        await fetchPlans();
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleRunVerification = async (e) => {
    e.preventDefault();
    if (!selectedPlan) return;
    try {
      setLoading(true);
      const res = await fetch(`/api/v1/incident-response/plans/${selectedPlan.plan_id}/verifications`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(verifForm),
      });
      if (res.ok) {
        await selectPlan(selectedPlan);
        await fetchPlans();
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleClosePlan = async (e) => {
    e.preventDefault();
    if (!selectedPlan) return;
    try {
      setLoading(true);
      const res = await fetch(`/api/v1/incident-response/plans/${selectedPlan.plan_id}/close`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(closeForm),
      });
      if (res.ok) {
        await selectPlan(selectedPlan);
        await fetchPlans();
      } else {
        const errData = await res.json();
        alert(`Closure blocked: ${JSON.stringify(errData.detail)}`);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleLoadReport = async (fmt) => {
    if (!selectedPlan) return;
    try {
      setLoading(true);
      const res = await fetch(`/api/v1/incident-response/plans/${selectedPlan.plan_id}/report?format=${fmt}`);
      if (res.ok) {
        if (fmt === 'json') {
          setReportJson(await res.json());
          setReportText('');
        } else {
          setReportText(await res.text());
          setReportJson(null);
        }
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const filteredPlans = plans.filter((p) => {
    if (filterStatus && p.status !== filterStatus) return false;
    if (filterPriority && p.priority !== filterPriority) return false;
    return true;
  });

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 font-sans">
      {/* Top Banner */}
      <div className="flex items-center justify-between px-6 py-4 bg-slate-900 border-b border-slate-800">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-xl font-bold tracking-tight text-white">
              Incident Response & Containment Cockpit
            </h1>
            <span className="px-2 py-0.5 text-xs font-semibold rounded bg-cyan-950 text-cyan-400 border border-cyan-800">
              Phase 271
            </span>
            <span className="px-2 py-0.5 text-xs font-semibold rounded bg-emerald-950 text-emerald-400 border border-emerald-800">
              HZN-271-SAFE
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Human-in-the-Loop Response Planning, Versioned Approvals & Evidence-Backed Recovery Verification
          </p>
        </div>
        <div className="flex items-center gap-4 text-xs">
          <div className="text-slate-400">
            Total Plans: <span className="font-bold text-white">{statusData?.total_plans || plans.length}</span>
          </div>
          <div className="text-slate-400">
            Completed: <span className="font-bold text-emerald-400">{statusData?.completed_plans || 0}</span>
          </div>
          <button
            onClick={() => {
              fetchStatus();
              fetchPlans();
            }}
            className="px-3 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700"
          >
            Refresh
          </button>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex px-6 bg-slate-900/50 border-b border-slate-800 gap-1">
        {[
          { id: 'overview', label: 'Overview' },
          { id: 'plans', label: 'Response Plans' },
          { id: 'builder', label: 'Plan Builder' },
          { id: 'approvals', label: 'Approval Review' },
          { id: 'actions', label: 'Action Tracking' },
          { id: 'verification', label: 'Recovery Verification' },
          { id: 'closure', label: 'Closure Review' },
          { id: 'reports', label: 'Reports' },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`px-4 py-3 text-xs font-medium border-b-2 transition-colors ${
              activeTab === tab.id
                ? 'border-cyan-500 text-cyan-400 bg-slate-800/40'
                : 'border-transparent text-slate-400 hover:text-slate-200 hover:border-slate-700'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Main Content Area */}
      <div className="flex-1 p-6 overflow-y-auto">
        {/* TAB 1: OVERVIEW */}
        {activeTab === 'overview' && (
          <div className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div className="p-4 rounded-lg bg-slate-900 border border-slate-800">
                <span className="text-xs text-slate-400">Total Response Plans</span>
                <p className="text-2xl font-bold text-white mt-1">{statusData?.total_plans || plans.length}</p>
                <span className="text-[10px] text-cyan-400">Phase 271 Subsystem</span>
              </div>
              <div className="p-4 rounded-lg bg-slate-900 border border-slate-800">
                <span className="text-xs text-slate-400">Open Plans</span>
                <p className="text-2xl font-bold text-amber-400 mt-1">{statusData?.open_plans || 0}</p>
                <span className="text-[10px] text-slate-500">Awaiting execution/review</span>
              </div>
              <div className="p-4 rounded-lg bg-slate-900 border border-slate-800">
                <span className="text-xs text-slate-400">Completed & Verified</span>
                <p className="text-2xl font-bold text-emerald-400 mt-1">{statusData?.completed_plans || 0}</p>
                <span className="text-[10px] text-emerald-500">Defensible recovery sign-off</span>
              </div>
              <div className="p-4 rounded-lg bg-slate-900 border border-slate-800">
                <span className="text-xs text-slate-400">Safety Operating Model</span>
                <p className="text-sm font-semibold text-slate-200 mt-2">No Autonomous Mutations</p>
                <span className="text-[10px] text-emerald-400">Strictly Planning & Verification</span>
              </div>
            </div>

            <div className="p-6 rounded-lg bg-slate-900 border border-slate-800">
              <h2 className="text-sm font-semibold text-white mb-3">Subsystem Architecture & Safety Invariants</h2>
              <ul className="space-y-2 text-xs text-slate-300">
                <li className="flex items-center gap-2">
                  <span className="w-2 h-2 rounded-full bg-cyan-400"></span>
                  <strong>Human-in-the-Loop Execution:</strong> Horizon proposes response plans and evaluates risks; operator actions are executed manually outside Horizon.
                </li>
                <li className="flex items-center gap-2">
                  <span className="w-2 h-2 rounded-full bg-cyan-400"></span>
                  <strong>Version-Bound Approvals:</strong> Material edits bump plan version (e.g. v1 &rarr; v2) and invalidate prior approvals to prevent scope creep.
                </li>
                <li className="flex items-center gap-2">
                  <span className="w-2 h-2 rounded-full bg-cyan-400"></span>
                  <strong>Verification Invariant:</strong> Fix attempted &ne; Fix verified. Degraded telemetry results in INCONCLUSIVE outcomes rather than false PASS.
                </li>
                <li className="flex items-center gap-2">
                  <span className="w-2 h-2 rounded-full bg-cyan-400"></span>
                  <strong>Zero-Persistence Cryptographic Redaction:</strong> Secrets and sensitive tokens are masked and fingerprinted across all exports.
                </li>
              </ul>
            </div>
          </div>
        )}

        {/* TAB 2: RESPONSE PLANS */}
        {activeTab === 'plans' && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-1 space-y-4">
              <div className="flex gap-2">
                <select
                  value={filterStatus}
                  onChange={(e) => setFilterStatus(e.target.value)}
                  className="w-1/2 p-2 rounded bg-slate-900 border border-slate-800 text-xs text-slate-200"
                >
                  <option value="">All Statuses</option>
                  <option value="DRAFT">DRAFT</option>
                  <option value="UNDER_REVIEW">UNDER_REVIEW</option>
                  <option value="APPROVED_FOR_MANUAL_EXECUTION">APPROVED</option>
                  <option value="IN_PROGRESS">IN_PROGRESS</option>
                  <option value="VERIFICATION_REQUIRED">VERIFICATION_REQ</option>
                  <option value="COMPLETED">COMPLETED</option>
                </select>
                <select
                  value={filterPriority}
                  onChange={(e) => setFilterPriority(e.target.value)}
                  className="w-1/2 p-2 rounded bg-slate-900 border border-slate-800 text-xs text-slate-200"
                >
                  <option value="">All Priorities</option>
                  <option value="CRITICAL">CRITICAL</option>
                  <option value="HIGH">HIGH</option>
                  <option value="MEDIUM">MEDIUM</option>
                  <option value="LOW">LOW</option>
                </select>
              </div>

              <div className="space-y-2">
                {filteredPlans.map((p) => (
                  <div
                    key={p.plan_id}
                    onClick={() => selectPlan(p)}
                    className={`p-3 rounded-lg border cursor-pointer transition-all ${
                      selectedPlan?.plan_id === p.plan_id
                        ? 'bg-slate-800/80 border-cyan-500'
                        : 'bg-slate-900 border-slate-800 hover:border-slate-700'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-mono text-cyan-400">{p.plan_id}</span>
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-800 text-slate-300 font-semibold">
                        v{p.version}
                      </span>
                    </div>
                    <p className="text-xs font-semibold text-white mt-1 truncate">{p.title}</p>
                    <div className="flex items-center justify-between mt-2 text-[10px] text-slate-400">
                      <span>Status: <strong className="text-amber-400">{p.status}</strong></span>
                      <span>Priority: <strong className="text-rose-400">{p.priority}</strong></span>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="lg:col-span-2">
              {selectedPlan ? (
                <div className="p-6 rounded-lg bg-slate-900 border border-slate-800 space-y-4">
                  <div className="flex items-start justify-between border-b border-slate-800 pb-4">
                    <div>
                      <h2 className="text-base font-bold text-white">{selectedPlan.title}</h2>
                      <p className="text-xs text-slate-400 mt-1 font-mono">Plan ID: {selectedPlan.plan_id} | Case ID: {selectedPlan.case_id}</p>
                    </div>
                    <span className="px-2.5 py-1 text-xs font-semibold rounded bg-cyan-950 text-cyan-300 border border-cyan-800">
                      {selectedPlan.status}
                    </span>
                  </div>

                  <div className="grid grid-cols-2 gap-4 text-xs">
                    <div>
                      <span className="text-slate-400">Objective:</span>
                      <p className="text-slate-200 mt-0.5">{selectedPlan.objective}</p>
                    </div>
                    <div>
                      <span className="text-slate-400">Scope:</span>
                      <p className="text-slate-200 mt-0.5">{selectedPlan.scope}</p>
                    </div>
                  </div>

                  <div className="border-t border-slate-800 pt-3">
                    <h3 className="text-xs font-semibold text-white mb-2">Actions ({selectedPlan.actions?.length || 0})</h3>
                    <div className="space-y-1.5 max-h-48 overflow-y-auto">
                      {selectedPlan.actions?.map((act) => (
                        <div key={act.action_id} className="p-2 rounded bg-slate-950/60 border border-slate-800/80 flex items-center justify-between text-xs">
                          <div>
                            <span className="font-mono text-cyan-400">{act.action_id}</span>
                            <span className="ml-2 text-slate-300">{act.description}</span>
                          </div>
                          <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-800 text-slate-400">
                            {act.status}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              ) : (
                <div className="p-12 text-center text-slate-500 bg-slate-900 rounded-lg border border-slate-800">
                  Select a response plan from the left list.
                </div>
              )}
            </div>
          </div>
        )}

        {/* TAB 3: PLAN BUILDER */}
        {activeTab === 'builder' && (
          <div className="max-w-2xl mx-auto p-6 rounded-lg bg-slate-900 border border-slate-800 space-y-6">
            <div>
              <h2 className="text-base font-bold text-white">Instantiate New Response Plan</h2>
              <p className="text-xs text-slate-400 mt-1">Select a versioned playbook to generate a complete containment and recovery workflow.</p>
            </div>

            <form onSubmit={handleCreateFromPlaybook} className="space-y-4 text-xs">
              <div>
                <label className="block text-slate-300 mb-1">Response Playbook Template</label>
                <select
                  value={newPlanForm.playbook_id}
                  onChange={(e) => setNewPlanForm({ ...newPlanForm, playbook_id: e.target.value })}
                  className="w-full p-2.5 rounded bg-slate-950 border border-slate-800 text-slate-200"
                >
                  {playbooks.map((pb) => (
                    <option key={pb.playbook_id} value={pb.playbook_id}>
                      {pb.playbook_id} - {pb.name}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-slate-300 mb-1">Target Investigation Case ID</label>
                <input
                  type="text"
                  value={newPlanForm.case_id}
                  onChange={(e) => setNewPlanForm({ ...newPlanForm, case_id: e.target.value })}
                  className="w-full p-2.5 rounded bg-slate-950 border border-slate-800 text-slate-200 font-mono"
                  placeholder="case-270-alpha"
                  required
                />
              </div>

              <div>
                <label className="block text-slate-300 mb-1">Custom Plan Title (Optional)</label>
                <input
                  type="text"
                  value={newPlanForm.title}
                  onChange={(e) => setNewPlanForm({ ...newPlanForm, title: e.target.value })}
                  className="w-full p-2.5 rounded bg-slate-950 border border-slate-800 text-slate-200"
                  placeholder="e.g. Identity Containment Plan for compromised admin"
                />
              </div>

              <div>
                <label className="block text-slate-300 mb-1">Priority</label>
                <select
                  value={newPlanForm.priority}
                  onChange={(e) => setNewPlanForm({ ...newPlanForm, priority: e.target.value })}
                  className="w-full p-2.5 rounded bg-slate-950 border border-slate-800 text-slate-200"
                >
                  <option value="CRITICAL">CRITICAL</option>
                  <option value="HIGH">HIGH</option>
                  <option value="MEDIUM">MEDIUM</option>
                  <option value="LOW">LOW</option>
                </select>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="w-full py-2.5 rounded bg-cyan-600 hover:bg-cyan-500 font-semibold text-white"
              >
                {loading ? 'Instantiating...' : 'Generate Plan from Playbook'}
              </button>
            </form>
          </div>
        )}

        {/* TAB 4: APPROVAL REVIEW */}
        {activeTab === 'approvals' && (
          <div className="space-y-6">
            {selectedPlan ? (
              <div className="p-6 rounded-lg bg-slate-900 border border-slate-800 space-y-6">
                <div>
                  <h2 className="text-base font-bold text-white">Version-Bound Operator Approval</h2>
                  <p className="text-xs text-slate-400 mt-1">
                    Approvals are strictly bound to version <strong>v{selectedPlan.version}</strong>. Any subsequent edits will invalidate this approval.
                  </p>
                </div>

                <div className="space-y-3">
                  <h3 className="text-xs font-semibold text-slate-300">Approval History</h3>
                  {selectedPlan.approvals && selectedPlan.approvals.length > 0 ? (
                    <div className="space-y-2">
                      {selectedPlan.approvals.map((appr) => (
                        <div key={appr.approval_id} className="p-3 rounded bg-slate-950 border border-slate-800 text-xs flex justify-between items-center">
                          <div>
                            <span className="font-mono text-cyan-400">{appr.approval_id}</span>
                            <span className="ml-2 font-bold text-white">{appr.decision}</span>
                            <span className="ml-2 text-slate-400">by {appr.approver} (Plan v{appr.plan_version})</span>
                            <p className="text-slate-300 mt-1">{appr.reason}</p>
                          </div>
                          <span className={`text-[10px] px-2 py-0.5 rounded font-bold ${appr.is_valid ? 'bg-emerald-950 text-emerald-400' : 'bg-rose-950 text-rose-400'}`}>
                            {appr.is_valid ? 'VALID' : 'INVALIDATED'}
                          </span>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="text-xs text-slate-500 italic">No approvals logged for this plan yet.</p>
                  )}
                </div>

                <form onSubmit={handleRecordApproval} className="border-t border-slate-800 pt-4 space-y-3 text-xs max-w-lg">
                  <h3 className="font-semibold text-white">Record Operator Decision</h3>
                  <div>
                    <label className="block text-slate-400 mb-1">Approver Identity</label>
                    <input
                      type="text"
                      value={approvalForm.approver}
                      onChange={(e) => setApprovalForm({ ...approvalForm, approver: e.target.value })}
                      className="w-full p-2 rounded bg-slate-950 border border-slate-800 text-slate-200"
                    />
                  </div>
                  <div>
                    <label className="block text-slate-400 mb-1">Decision</label>
                    <select
                      value={approvalForm.decision}
                      onChange={(e) => setApprovalForm({ ...approvalForm, decision: e.target.value })}
                      className="w-full p-2 rounded bg-slate-950 border border-slate-800 text-slate-200"
                    >
                      <option value="APPROVED">APPROVED</option>
                      <option value="REJECTED">REJECTED</option>
                      <option value="REQUIRES_CHANGES">REQUIRES_CHANGES</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-slate-400 mb-1">Review Rationale</label>
                    <textarea
                      rows={2}
                      value={approvalForm.reason}
                      onChange={(e) => setApprovalForm({ ...approvalForm, reason: e.target.value })}
                      className="w-full p-2 rounded bg-slate-950 border border-slate-800 text-slate-200"
                    />
                  </div>
                  <button type="submit" className="px-4 py-2 rounded bg-cyan-600 hover:bg-cyan-500 text-white font-semibold">
                    Submit Approval Decision
                  </button>
                </form>
              </div>
            ) : (
              <div className="p-12 text-center text-slate-500 bg-slate-900 rounded-lg">Select a plan first.</div>
            )}
          </div>
        )}

        {/* TAB 5: ACTION TRACKING */}
        {activeTab === 'actions' && (
          <div className="space-y-6">
            {selectedPlan ? (
              <div className="p-6 rounded-lg bg-slate-900 border border-slate-800 space-y-6">
                <div>
                  <h2 className="text-base font-bold text-white">Manual Action Tracking</h2>
                  <p className="text-xs text-slate-400 mt-1">
                    Log operator-performed actions conducted outside Horizon with explicit non-autonomous audit disclaimers.
                  </p>
                </div>

                <div className="space-y-3">
                  <h3 className="text-xs font-semibold text-slate-300">Plan Actions</h3>
                  {selectedPlan.actions?.map((a) => (
                    <div key={a.action_id} className="p-3 rounded bg-slate-950 border border-slate-800 text-xs space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="font-mono text-cyan-400 font-bold">{a.action_id} [{a.category}]</span>
                        <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-slate-800 text-slate-300">
                          {a.status}
                        </span>
                      </div>
                      <p className="text-white">{a.description}</p>
                      <div className="p-2 rounded bg-slate-900 text-slate-400 text-[11px]">
                        <strong>Operator Instructions:</strong> {a.manual_execution_instructions || 'Execute manual remediation step.'}
                      </div>
                    </div>
                  ))}
                </div>

                <form onSubmit={handleRecordExecution} className="border-t border-slate-800 pt-4 space-y-3 text-xs max-w-lg">
                  <h3 className="font-semibold text-white">Record Operator Manual Result</h3>
                  <div>
                    <label className="block text-slate-400 mb-1">Target Action</label>
                    <select
                      value={execForm.action_id}
                      onChange={(e) => setExecForm({ ...execForm, action_id: e.target.value })}
                      className="w-full p-2 rounded bg-slate-950 border border-slate-800 text-slate-200"
                    >
                      {selectedPlan.actions?.map((a) => (
                        <option key={a.action_id} value={a.action_id}>
                          {a.action_id} - {a.description.slice(0, 40)}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-slate-400 mb-1">Execution Status</label>
                    <select
                      value={execForm.status}
                      onChange={(e) => setExecForm({ ...execForm, status: e.target.value })}
                      className="w-full p-2 rounded bg-slate-950 border border-slate-800 text-slate-200"
                    >
                      <option value="OPERATOR_COMPLETED">OPERATOR_COMPLETED</option>
                      <option value="OPERATOR_FAILED">OPERATOR_FAILED</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-slate-400 mb-1">Reported Outcome & Verification Notes</label>
                    <textarea
                      rows={2}
                      value={execForm.reported_outcome}
                      onChange={(e) => setExecForm({ ...execForm, reported_outcome: e.target.value })}
                      className="w-full p-2 rounded bg-slate-950 border border-slate-800 text-slate-200"
                    />
                  </div>
                  <button type="submit" className="px-4 py-2 rounded bg-cyan-600 hover:bg-cyan-500 text-white font-semibold">
                    Log Operator Execution Record
                  </button>
                </form>
              </div>
            ) : (
              <div className="p-12 text-center text-slate-500 bg-slate-900 rounded-lg">Select a plan first.</div>
            )}
          </div>
        )}

        {/* TAB 6: RECOVERY VERIFICATION */}
        {activeTab === 'verification' && (
          <div className="space-y-6">
            {selectedPlan ? (
              <div className="p-6 rounded-lg bg-slate-900 border border-slate-800 space-y-6">
                <div>
                  <h2 className="text-base font-bold text-white">Recovery Verification & Telemetry Health</h2>
                  <p className="text-xs text-slate-400 mt-1">
                    Execute harmless read-only verification checks. Invariant: Degraded telemetry yields INCONCLUSIVE outcomes.
                  </p>
                </div>

                <div className="space-y-3">
                  <h3 className="text-xs font-semibold text-slate-300">Logged Verifications</h3>
                  {selectedPlan.verifications && selectedPlan.verifications.length > 0 ? (
                    <div className="space-y-2">
                      {selectedPlan.verifications.map((v) => (
                        <div key={v.verification_id} className="p-3 rounded bg-slate-950 border border-slate-800 text-xs flex justify-between items-center">
                          <div>
                            <span className="font-mono text-cyan-400">{v.verification_id}</span>
                            <span className="ml-2 font-bold text-white">Finding: {v.original_finding_id}</span>
                            <p className="text-slate-400 mt-1">Procedure: {v.procedure_ref} | Telemetry: {v.telemetry_coverage_status}</p>
                          </div>
                          <span className={`text-[10px] px-2 py-0.5 rounded font-bold ${v.result === 'PASS' ? 'bg-emerald-950 text-emerald-400' : 'bg-amber-950 text-amber-400'}`}>
                            {v.result}
                          </span>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="text-xs text-slate-500 italic">No verification records logged yet.</p>
                  )}
                </div>

                <form onSubmit={handleRunVerification} className="border-t border-slate-800 pt-4 space-y-3 text-xs max-w-lg">
                  <h3 className="font-semibold text-white">Execute Read-Only Recovery Probe</h3>
                  <div>
                    <label className="block text-slate-400 mb-1">Target Finding ID</label>
                    <input
                      type="text"
                      value={verifForm.original_finding_id}
                      onChange={(e) => setVerifForm({ ...verifForm, original_finding_id: e.target.value })}
                      className="w-full p-2 rounded bg-slate-950 border border-slate-800 text-slate-200 font-mono"
                    />
                  </div>
                  <div>
                    <label className="block text-slate-400 mb-1">Telemetry Ingestion Status</label>
                    <select
                      value={verifForm.telemetry_coverage_status}
                      onChange={(e) => setVerifForm({ ...verifForm, telemetry_coverage_status: e.target.value })}
                      className="w-full p-2 rounded bg-slate-950 border border-slate-800 text-slate-200"
                    >
                      <option value="HEALTHY">HEALTHY (Normal Coverage)</option>
                      <option value="DEGRADED">DEGRADED (Sensor gap &rarr; Yields INCONCLUSIVE)</option>
                      <option value="GAP">GAP (Missing feed &rarr; Yields INCONCLUSIVE)</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-slate-400 mb-1">Simulated Probe Result</label>
                    <select
                      value={verifForm.probe_success ? 'PASS' : 'FAIL'}
                      onChange={(e) => setVerifForm({ ...verifForm, probe_success: e.target.value === 'PASS' })}
                      className="w-full p-2 rounded bg-slate-950 border border-slate-800 text-slate-200"
                    >
                      <option value="PASS">PASS (Harmless probe confirms fix)</option>
                      <option value="FAIL">FAIL (Probe detects vulnerability)</option>
                    </select>
                  </div>
                  <button type="submit" className="px-4 py-2 rounded bg-cyan-600 hover:bg-cyan-500 text-white font-semibold">
                    Run Verification Check
                  </button>
                </form>
              </div>
            ) : (
              <div className="p-12 text-center text-slate-500 bg-slate-900 rounded-lg">Select a plan first.</div>
            )}
          </div>
        )}

        {/* TAB 7: CLOSURE REVIEW */}
        {activeTab === 'closure' && (
          <div className="space-y-6">
            {selectedPlan ? (
              <div className="p-6 rounded-lg bg-slate-900 border border-slate-800 space-y-6">
                <div>
                  <h2 className="text-base font-bold text-white">Plan Closure & Defensible Verification Gate</h2>
                  <p className="text-xs text-slate-400 mt-1">
                    Closing as REMEDIATED_VERIFIED requires at least one passing recovery verification.
                  </p>
                </div>

                <div className="p-4 rounded bg-slate-950 border border-slate-800 text-xs space-y-2">
                  <div className="flex justify-between">
                    <span className="text-slate-400">Current Plan Status:</span>
                    <strong className="text-amber-400">{selectedPlan.status}</strong>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Passing Verifications:</span>
                    <strong className="text-emerald-400">
                      {selectedPlan.verifications?.filter((v) => v.result === 'PASS').length || 0}
                    </strong>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Closure Outcome:</span>
                    <strong className="text-white">{selectedPlan.closure_outcome || 'NOT CLOSED'}</strong>
                  </div>
                </div>

                <form onSubmit={handleClosePlan} className="space-y-3 text-xs max-w-lg">
                  <div>
                    <label className="block text-slate-400 mb-1">Formal Closure Outcome</label>
                    <select
                      value={closeForm.closure_outcome}
                      onChange={(e) => setCloseForm({ ...closeForm, closure_outcome: e.target.value })}
                      className="w-full p-2 rounded bg-slate-950 border border-slate-800 text-slate-200"
                    >
                      <option value="REMEDIATED_VERIFIED">REMEDIATED_VERIFIED (Requires passing verification)</option>
                      <option value="RISK_ACCEPTED">RISK_ACCEPTED (Documented rationale)</option>
                      <option value="MITIGATED_PARTIALLY">MITIGATED_PARTIALLY</option>
                      <option value="FALSE_POSITIVE_CONFIRMED">FALSE_POSITIVE_CONFIRMED</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-slate-400 mb-1">Closure Rationale & Justification</label>
                    <textarea
                      rows={3}
                      value={closeForm.closure_rationale}
                      onChange={(e) => setCloseForm({ ...closeForm, closure_rationale: e.target.value })}
                      className="w-full p-2 rounded bg-slate-950 border border-slate-800 text-slate-200"
                    />
                  </div>
                  <button type="submit" className="px-4 py-2 rounded bg-emerald-600 hover:bg-emerald-500 text-white font-semibold">
                    Complete Formal Plan Closure
                  </button>
                </form>
              </div>
            ) : (
              <div className="p-12 text-center text-slate-500 bg-slate-900 rounded-lg">Select a plan first.</div>
            )}
          </div>
        )}

        {/* TAB 8: REPORTS */}
        {activeTab === 'reports' && (
          <div className="space-y-4">
            {selectedPlan ? (
              <div className="p-6 rounded-lg bg-slate-900 border border-slate-800 space-y-4">
                <div className="flex items-center justify-between">
                  <div>
                    <h2 className="text-base font-bold text-white">17-Section Incident Response Report</h2>
                    <p className="text-xs text-slate-400 mt-1">Plan: {selectedPlan.plan_id}</p>
                  </div>
                  <div className="flex gap-2">
                    <button
                      onClick={() => handleLoadReport('markdown')}
                      className="px-3 py-1.5 rounded bg-cyan-700 hover:bg-cyan-600 text-xs font-semibold text-white"
                    >
                      Preview Markdown
                    </button>
                    <button
                      onClick={() => handleLoadReport('json')}
                      className="px-3 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-200 border border-slate-700"
                    >
                      Export Workbench JSON
                    </button>
                  </div>
                </div>

                {reportText && (
                  <pre className="p-4 rounded bg-slate-950 border border-slate-800 text-xs text-slate-300 font-mono whitespace-pre-wrap max-h-96 overflow-y-auto">
                    {reportText}
                  </pre>
                )}

                {reportJson && (
                  <pre className="p-4 rounded bg-slate-950 border border-slate-800 text-xs text-cyan-300 font-mono whitespace-pre-wrap max-h-96 overflow-y-auto">
                    {JSON.stringify(reportJson, null, 2)}
                  </pre>
                )}
              </div>
            ) : (
              <div className="p-12 text-center text-slate-500 bg-slate-900 rounded-lg">Select a plan first.</div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
