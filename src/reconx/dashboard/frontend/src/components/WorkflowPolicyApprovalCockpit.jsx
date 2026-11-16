import React, { useState, useEffect } from 'react';
import {
  Shield,
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  CheckCircle,
  XCircle,
  RotateCcw,
  RefreshCw,
  Lock,
  Unlock,
  UserCheck,
  FileCheck,
  Info,
  ChevronDown,
  ChevronRight,
  Play,
  Clock,
  Layers,
} from 'lucide-react';
import {
  evaluateWorkflowPlan,
  getLatestPlanEvaluation,
  listPolicyRules,
  grantStepApproval,
  revokeApproval,
  listApprovalsForPlan,
  runPreExecutionGateCheck,
} from '../api/workflowPolicy';

export default function WorkflowPolicyApprovalCockpit({ planId, currentPlan, onPolicyUpdated }) {
  const [evaluation, setEvaluation] = useState(null);
  const [approvals, setApprovals] = useState([]);
  const [rules, setRules] = useState([]);
  const [loading, setLoading] = useState(true);
  const [evaluating, setEvaluating] = useState(false);
  const [activeTab, setActiveTab] = useState('rules'); // 'rules', 'violations', 'approvals', 'gate'
  const [approvingStepId, setApprovingStepId] = useState(null);
  const [approverName, setApproverName] = useState('RESEARCHER');
  const [approvalNotes, setApprovalNotes] = useState('');
  const [gateCheckStep, setGateCheckStep] = useState('');
  const [gateCheckResult, setGateCheckResult] = useState(null);
  const [checkingGate, setCheckingGate] = useState(false);

  useEffect(() => {
    if (planId) {
      loadPolicyData();
    }
  }, [planId]);

  const loadPolicyData = async () => {
    setLoading(true);
    try {
      const [evalRes, appRes, rulesRes] = await Promise.all([
        getLatestPlanEvaluation(planId),
        listApprovalsForPlan(planId),
        listPolicyRules(),
      ]);
      setEvaluation(evalRes);
      setApprovals(appRes || []);
      setRules(rulesRes || []);
      if (currentPlan?.steps && Object.keys(currentPlan.steps).length > 0) {
        setGateCheckStep(Object.keys(currentPlan.steps)[0]);
      }
    } catch (err) {
      console.error('Failed to load policy data:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleReevaluate = async () => {
    setEvaluating(true);
    try {
      const newEval = await evaluateWorkflowPlan(planId);
      setEvaluation(newEval);
      const updatedApprovals = await listApprovalsForPlan(planId);
      setApprovals(updatedApprovals || []);
      if (onPolicyUpdated) {
        onPolicyUpdated(newEval);
      }
    } catch (err) {
      console.error('Re-evaluation error:', err);
    } finally {
      setEvaluating(false);
    }
  };

  const handleGrantApproval = async (stepId) => {
    try {
      await grantStepApproval(planId, stepId, {
        approver: approverName,
        approvalNotes: approvalNotes || 'Approved via Policy Cockpit',
      });
      setApprovingStepId(null);
      setApprovalNotes('');
      await handleReevaluate();
    } catch (err) {
      alert(`Approval failed: ${err.message || err}`);
    }
  };

  const handleRevokeApproval = async (approvalId) => {
    if (!confirm('Are you sure you want to revoke this approval? Downstream execution will be blocked.')) {
      return;
    }
    try {
      await revokeApproval(approvalId, 'Revoked by researcher via cockpit');
      await handleReevaluate();
    } catch (err) {
      alert(`Revocation failed: ${err.message || err}`);
    }
  };

  const handleRunGateCheck = async () => {
    if (!gateCheckStep) return;
    setCheckingGate(true);
    const stepObj = currentPlan?.steps?.[gateCheckStep];
    try {
      const res = await runPreExecutionGateCheck({
        step_id: gateCheckStep,
        capability_id: stepObj?.capability_id || 'manual',
        plan_id: planId,
        plan_revision: currentPlan?.plan_revision || evaluation?.plan_revision || 1,
        target_asset: stepObj?.target_asset || null,
        parameters: stepObj?.parameters || {},
      });
      setGateCheckResult(res);
    } catch (err) {
      console.error('Gate check failed:', err);
      setGateCheckResult({
        allowed_to_dispatch: false,
        rejection_reasons: [err.message || 'Gate check request error'],
        warnings: [],
      });
    } finally {
      setCheckingGate(false);
    }
  };

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center p-12 text-slate-400">
        <RefreshCw className="w-8 h-8 animate-spin text-cyan-400 mb-3" />
        <p className="text-sm">Evaluating workflow safety policies & approval integrity...</p>
      </div>
    );
  }

  const outcomeColors = {
    PASS: 'text-emerald-400 bg-emerald-950/60 border-emerald-500/50',
    PASS_WITH_WARNINGS: 'text-amber-400 bg-amber-950/60 border-amber-500/50',
    REQUIRES_REVIEW: 'text-amber-400 bg-amber-950/60 border-amber-500/50',
    BLOCKED: 'text-rose-400 bg-rose-950/60 border-rose-500/50',
    INVALID: 'text-rose-400 bg-rose-950/60 border-rose-500/50',
    STALE: 'text-purple-400 bg-purple-950/60 border-purple-500/50',
    ERROR: 'text-rose-400 bg-rose-950/60 border-rose-500/50',
  };

  const outcomeBadge = evaluation?.outcome || 'UNKNOWN';

  return (
    <div className="space-y-6">
      {/* Top Banner & Control Header */}
      <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-5 shadow-lg relative overflow-hidden">
        <div className="absolute top-0 right-0 w-64 h-64 bg-cyan-500/5 rounded-full blur-3xl -z-10 pointer-events-none" />

        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="p-3 bg-slate-800/80 rounded-lg border border-slate-700/60">
              {outcomeBadge.startsWith('PASS') ? (
                <ShieldCheck className="w-6 h-6 text-emerald-400" />
              ) : outcomeBadge === 'REQUIRES_REVIEW' ? (
                <ShieldAlert className="w-6 h-6 text-amber-400" />
              ) : (
                <ShieldAlert className="w-6 h-6 text-rose-400" />
              )}
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 className="text-lg font-bold text-slate-100">Workflow Policy & Approval Risk Gate</h3>
                <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-800 text-cyan-400 border border-slate-700">
                  HZN-378-POLICY-APPROVAL-SEPARATION
                </span>
              </div>
              <p className="text-xs text-slate-400 mt-0.5">
                Evaluates target scope, capabilities, budgets, side-effects, evidence, and researcher sign-off before dispatch.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className={`px-3 py-1.5 rounded-lg border font-mono font-bold text-xs flex items-center gap-2 ${outcomeColors[outcomeBadge] || 'text-slate-300 bg-slate-800 border-slate-700'}`}>
              <Shield className="w-4 h-4" />
              <span>VERDICT: {outcomeBadge}</span>
            </div>

            <button
              onClick={handleReevaluate}
              disabled={evaluating}
              className="flex items-center gap-2 px-3 py-1.5 bg-cyan-600 hover:bg-cyan-500 text-slate-950 font-bold text-xs rounded-lg transition disabled:opacity-50"
            >
              <RotateCcw className={`w-3.5 h-3.5 ${evaluating ? 'animate-spin' : ''}`} />
              <span>{evaluating ? 'Evaluating...' : 'Re-Evaluate Policy'}</span>
            </button>
          </div>
        </div>

        {/* Stale Warning Banner */}
        {evaluation?.is_stale && (
          <div className="mt-4 p-3 bg-purple-950/40 border border-purple-800/60 rounded-lg flex items-center gap-3 text-purple-300 text-xs">
            <Clock className="w-4 h-4 text-purple-400 flex-shrink-0" />
            <div>
              <span className="font-bold">Policy Evaluation Stale: </span>
              {evaluation.stale_reasons?.join(', ') || 'Plan revision advanced since last policy evaluation.'}
            </div>
          </div>
        )}

        {/* Quick Metrics Bar */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-4 pt-4 border-t border-slate-800/80">
          <div className="bg-slate-950/40 p-2.5 rounded border border-slate-800/50">
            <span className="text-[11px] text-slate-400 block">Evaluation Fingerprint</span>
            <span className="text-xs font-mono text-cyan-300 font-semibold truncate block" title={evaluation?.policy_fingerprint}>
              {evaluation?.policy_fingerprint?.substring(0, 16)}...
            </span>
          </div>
          <div className="bg-slate-950/40 p-2.5 rounded border border-slate-800/50">
            <span className="text-[11px] text-slate-400 block">Plan Revision</span>
            <span className="text-xs font-mono text-slate-200 font-semibold">
              Rev {evaluation?.plan_revision ?? 1}
            </span>
          </div>
          <div className="bg-slate-950/40 p-2.5 rounded border border-slate-800/50">
            <span className="text-[11px] text-slate-400 block">Active Blockers</span>
            <span className={`text-xs font-mono font-semibold ${evaluation?.blockers?.length > 0 ? 'text-rose-400' : 'text-emerald-400'}`}>
              {evaluation?.blockers?.length ?? 0} Critical
            </span>
          </div>
          <div className="bg-slate-950/40 p-2.5 rounded border border-slate-800/50">
            <span className="text-[11px] text-slate-400 block">Active Approvals</span>
            <span className="text-xs font-mono text-amber-400 font-semibold">
              {approvals.filter((a) => a.status === 'APPROVED').length} Steps Approved
            </span>
          </div>
        </div>
      </div>

      {/* Tabs Navigation */}
      <div className="flex border-b border-slate-800 gap-1">
        <button
          onClick={() => setActiveTab('rules')}
          className={`px-4 py-2 text-xs font-semibold rounded-t-lg transition flex items-center gap-2 border-t border-x ${
            activeTab === 'rules'
              ? 'bg-slate-800 text-cyan-400 border-slate-700'
              : 'text-slate-400 hover:text-slate-200 border-transparent hover:bg-slate-900/50'
          }`}
        >
          <Layers className="w-3.5 h-3.5" />
          <span>Policy Rules ({rules.length})</span>
        </button>

        <button
          onClick={() => setActiveTab('violations')}
          className={`px-4 py-2 text-xs font-semibold rounded-t-lg transition flex items-center gap-2 border-t border-x ${
            activeTab === 'violations'
              ? 'bg-slate-800 text-cyan-400 border-slate-700'
              : 'text-slate-400 hover:text-slate-200 border-transparent hover:bg-slate-900/50'
          }`}
        >
          <AlertTriangle className="w-3.5 h-3.5" />
          <span>
            Violations & Warnings ({evaluation?.violations?.length ?? 0})
          </span>
        </button>

        <button
          onClick={() => setActiveTab('approvals')}
          className={`px-4 py-2 text-xs font-semibold rounded-t-lg transition flex items-center gap-2 border-t border-x ${
            activeTab === 'approvals'
              ? 'bg-slate-800 text-cyan-400 border-slate-700'
              : 'text-slate-400 hover:text-slate-200 border-transparent hover:bg-slate-900/50'
          }`}
        >
          <UserCheck className="w-3.5 h-3.5" />
          <span>Step Approvals ({approvals.length})</span>
        </button>

        <button
          onClick={() => setActiveTab('gate')}
          className={`px-4 py-2 text-xs font-semibold rounded-t-lg transition flex items-center gap-2 border-t border-x ${
            activeTab === 'gate'
              ? 'bg-slate-800 text-cyan-400 border-slate-700'
              : 'text-slate-400 hover:text-slate-200 border-transparent hover:bg-slate-900/50'
          }`}
        >
          <Shield className="w-3.5 h-3.5" />
          <span>Execution Boundary Gate Check</span>
        </button>
      </div>

      {/* Tab 1: Rules Breakdown */}
      {activeTab === 'rules' && (
        <div className="space-y-3">
          {evaluation?.rule_results?.map((res) => {
            const ruleDef = rules.find((r) => r.rule_id === res.rule_id);
            const passed = res.passed;
            return (
              <div
                key={res.rule_id}
                className="bg-slate-900/70 border border-slate-800 rounded-lg p-4 flex flex-col gap-2 hover:border-slate-700 transition"
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2.5">
                    {passed ? (
                      <CheckCircle className="w-4 h-4 text-emerald-400 flex-shrink-0" />
                    ) : (
                      <XCircle className="w-4 h-4 text-amber-400 flex-shrink-0" />
                    )}
                    <span className="font-mono text-xs font-bold text-cyan-400">{res.rule_id}</span>
                    <span className="text-sm font-semibold text-slate-200">{res.rule_name}</span>
                  </div>
                  <span
                    className={`text-[10px] font-mono px-2 py-0.5 rounded font-bold ${
                      passed
                        ? 'bg-emerald-950 text-emerald-400 border border-emerald-800'
                        : 'bg-amber-950 text-amber-400 border border-amber-800'
                    }`}
                  >
                    {res.status}
                  </span>
                </div>

                <p className="text-xs text-slate-300 ml-6">{res.explanation}</p>

                {ruleDef && (
                  <div className="ml-6 flex items-center gap-3 text-[11px] text-slate-500 pt-1 border-t border-slate-800/60">
                    <span>Category: <span className="text-slate-400">{ruleDef.category}</span></span>
                    <span>•</span>
                    <span>Severity: <span className="text-slate-400">{ruleDef.default_severity}</span></span>
                    <span>•</span>
                    <span>Hint: <span className="text-slate-400">{ruleDef.remediation_hint}</span></span>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      {/* Tab 2: Violations & Warnings */}
      {activeTab === 'violations' && (
        <div className="space-y-3">
          {(!evaluation?.violations || evaluation.violations.length === 0) ? (
            <div className="p-8 text-center bg-slate-900/50 border border-slate-800 rounded-lg text-slate-400 text-sm">
              <CheckCircle className="w-8 h-8 text-emerald-400 mx-auto mb-2" />
              <p className="font-semibold text-slate-200">Zero Policy Violations Detected</p>
              <p className="text-xs text-slate-500 mt-1">This workflow plan complies fully with all authoritative security constraints.</p>
            </div>
          ) : (
            evaluation.violations.map((v, idx) => {
              const isBlocker = v.severity === 'BLOCKER';
              return (
                <div
                  key={idx}
                  className={`p-4 rounded-lg border flex flex-col gap-2 ${
                    isBlocker
                      ? 'bg-rose-950/30 border-rose-800/60 text-rose-200'
                      : 'bg-amber-950/30 border-amber-800/60 text-amber-200'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <AlertTriangle className={`w-4 h-4 ${isBlocker ? 'text-rose-400' : 'text-amber-400'}`} />
                      <span className="font-mono text-xs font-bold">{v.rule_id}</span>
                      <span className="text-xs font-semibold">{v.rule_name}</span>
                      {v.affected_step_id && (
                        <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-800 text-cyan-300 font-mono">
                          {v.affected_step_id}
                        </span>
                      )}
                    </div>
                    <span className="text-[10px] font-mono px-2 py-0.5 rounded uppercase font-bold bg-slate-900/80">
                      {v.severity}
                    </span>
                  </div>
                  <p className="text-xs text-slate-300">{v.explanation}</p>
                  <div className="text-[11px] text-slate-400 flex items-center gap-1.5 mt-1">
                    <Info className="w-3.5 h-3.5 text-cyan-400 flex-shrink-0" />
                    <span>Remediation: {v.remediation}</span>
                  </div>
                </div>
              );
            })
          )}
        </div>
      )}

      {/* Tab 3: Step Approvals */}
      {activeTab === 'approvals' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between bg-slate-900/80 p-3 rounded-lg border border-slate-800 text-xs">
            <span className="text-slate-300">
              Steps with active network probing or mutations require explicit human sign-off.
            </span>
            <span className="text-[11px] font-mono text-cyan-400">
              Approvals invalidate immediately upon plan revision or scope change.
            </span>
          </div>

          {/* List of Steps in the Plan */}
          <div className="bg-slate-900/60 border border-slate-800 rounded-lg overflow-hidden">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-800/60 text-slate-400 font-mono border-b border-slate-800">
                <tr>
                  <th className="p-3">Step ID</th>
                  <th className="p-3">Title</th>
                  <th className="p-3">Type / Cap</th>
                  <th className="p-3">Approval Req.</th>
                  <th className="p-3">Status</th>
                  <th className="p-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {currentPlan?.steps &&
                  Object.values(currentPlan.steps).map((step) => {
                    const stepApproval = approvals.find(
                      (a) => a.step_id === step.step_id && a.status === 'APPROVED' && a.plan_revision === currentPlan.plan_revision
                    );
                    const isApproved = Boolean(stepApproval);
                    return (
                      <tr key={step.step_id} className="hover:bg-slate-800/30">
                        <td className="p-3 font-mono font-bold text-cyan-400">{step.step_id}</td>
                        <td className="p-3 text-slate-200 font-medium">{step.title}</td>
                        <td className="p-3 text-slate-400 font-mono text-[11px]">
                          {step.capability_id || step.step_type}
                        </td>
                        <td className="p-3">
                          <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                            {step.approval_level || 'NONE'}
                          </span>
                        </td>
                        <td className="p-3">
                          {isApproved ? (
                            <span className="inline-flex items-center gap-1 text-[10px] font-mono px-2 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-800">
                              <CheckCircle className="w-3 h-3" /> APPROVED
                            </span>
                          ) : (
                            <span className="inline-flex items-center gap-1 text-[10px] font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-400 border border-slate-700">
                              <Lock className="w-3 h-3" /> PENDING
                            </span>
                          )}
                        </td>
                        <td className="p-3 text-right">
                          {isApproved ? (
                            <button
                              onClick={() => handleRevokeApproval(stepApproval.approval_id)}
                              className="px-2.5 py-1 text-[11px] font-semibold text-rose-400 hover:bg-rose-950/60 border border-rose-800/60 rounded transition"
                            >
                              Revoke
                            </button>
                          ) : (
                            <button
                              onClick={() => setApprovingStepId(step.step_id)}
                              className="px-2.5 py-1 text-[11px] font-semibold text-cyan-400 hover:bg-cyan-950/60 border border-cyan-800/60 rounded transition"
                            >
                              Approve Step
                            </button>
                          )}
                        </td>
                      </tr>
                    );
                  })}
              </tbody>
            </table>
          </div>

          {/* Modal / Form to Grant Approval */}
          {approvingStepId && (
            <div className="bg-slate-900 border border-cyan-500/50 rounded-xl p-4 shadow-xl space-y-3">
              <div className="flex items-center justify-between">
                <h4 className="text-sm font-bold text-slate-100 flex items-center gap-2">
                  <UserCheck className="w-4 h-4 text-cyan-400" />
                  Grant Human Researcher Sign-Off: <span className="text-cyan-300 font-mono">{approvingStepId}</span>
                </h4>
                <button
                  onClick={() => setApprovingStepId(null)}
                  className="text-slate-400 hover:text-slate-200 text-xs"
                >
                  Cancel
                </button>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                <div>
                  <label className="text-slate-400 block mb-1">Approver Identity</label>
                  <input
                    type="text"
                    value={approverName}
                    onChange={(e) => setApproverName(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-slate-200 font-mono text-xs"
                  />
                </div>
                <div>
                  <label className="text-slate-400 block mb-1">Analytical Notes / Justification</label>
                  <input
                    type="text"
                    value={approvalNotes}
                    placeholder="e.g. Verified target authorization and rate-limiting bounds"
                    onChange={(e) => setApprovalNotes(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-slate-200 text-xs"
                  />
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  onClick={() => setApprovingStepId(null)}
                  className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs rounded"
                >
                  Cancel
                </button>
                <button
                  onClick={() => handleGrantApproval(approvingStepId)}
                  className="px-3 py-1.5 bg-cyan-600 hover:bg-cyan-500 text-slate-950 font-bold text-xs rounded"
                >
                  Confirm Sign-Off
                </button>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Tab 4: Execution Boundary Gate Check */}
      {activeTab === 'gate' && (
        <div className="bg-slate-900/70 border border-slate-800 rounded-xl p-5 space-y-4">
          <div>
            <h4 className="text-sm font-bold text-slate-100 flex items-center gap-2">
              <Shield className="w-4 h-4 text-cyan-400" />
              Authoritative Pre-Execution Gate Simulator
            </h4>
            <p className="text-xs text-slate-400 mt-1">
              Test whether Horizon's backend <span className="font-mono text-slate-300">OperationDispatcher.dispatch</span> would permit or block an operation under current policy and approval states.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <select
              value={gateCheckStep}
              onChange={(e) => setGateCheckStep(e.target.value)}
              className="bg-slate-950 border border-slate-800 rounded px-3 py-2 text-xs text-slate-200 font-mono"
            >
              {currentPlan?.steps &&
                Object.values(currentPlan.steps).map((s) => (
                  <option key={s.step_id} value={s.step_id}>
                    {s.step_id}: {s.title} ({s.capability_id || s.step_type})
                  </option>
                ))}
            </select>

            <button
              onClick={handleRunGateCheck}
              disabled={checkingGate || !gateCheckStep}
              className="flex items-center gap-2 px-4 py-2 bg-cyan-600 hover:bg-cyan-500 text-slate-950 font-bold text-xs rounded transition disabled:opacity-50"
            >
              <Play className="w-3.5 h-3.5 fill-current" />
              <span>{checkingGate ? 'Testing Boundary...' : 'Run Gate Check'}</span>
            </button>
          </div>

          {gateCheckResult && (
            <div
              className={`p-4 rounded-lg border text-xs space-y-2 ${
                gateCheckResult.allowed_to_dispatch
                  ? 'bg-emerald-950/40 border-emerald-700/60 text-emerald-300'
                  : 'bg-rose-950/40 border-rose-700/60 text-rose-300'
              }`}
            >
              <div className="flex items-center justify-between font-bold text-sm">
                <span>
                  Dispatch Verdict: {gateCheckResult.allowed_to_dispatch ? 'ALLOWED TO DISPATCH' : 'BLOCKED AT BOUNDARY'}
                </span>
                <span className="font-mono text-xs">
                  Outcome: {gateCheckResult.decision_outcome}
                </span>
              </div>

              {gateCheckResult.rejection_reasons?.length > 0 && (
                <div className="space-y-1 pt-2 border-t border-rose-800/40">
                  <span className="font-semibold text-rose-200 block">Rejection Reasons:</span>
                  {gateCheckResult.rejection_reasons.map((r, i) => (
                    <div key={i} className="flex items-start gap-1.5 text-rose-300 text-xs">
                      <span>•</span>
                      <span>{r}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
