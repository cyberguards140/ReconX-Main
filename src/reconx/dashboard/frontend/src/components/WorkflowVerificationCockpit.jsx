import React, { useState, useEffect } from 'react';
import {
  CheckCircle,
  XCircle,
  AlertTriangle,
  Clock,
  RefreshCw,
  Search,
  Shield,
  FileText,
  Key,
  Layers,
  Check,
  Ban,
  HelpCircle,
  Hash,
  ChevronRight,
  ChevronDown,
  Lock,
  ArrowRight,
} from 'lucide-react';
import {
  fetchStage380Status,
  fetchWorkflowAssessment,
  verifyWorkflow,
  reverifyWorkflow,
  fetchWorkflowFreshness,
  verifyStep,
  listStepVerifications,
  reconcileEvidence,
} from '../api/workflowVerification';

export default function WorkflowVerificationCockpit({ planId = 'PLAN-HZN-STAGE376-001', investigationId }) {
  const [assessment, setAssessment] = useState(null);
  const [loading, setLoading] = useState(true);
  const [verifying, setVerifying] = useState(false);
  const [stageDiagnostics, setStageDiagnostics] = useState(null);
  const [selectedStepId, setSelectedStepId] = useState(null);
  const [freshnessInfo, setFreshnessInfo] = useState(null);
  const [activeTab, setActiveTab] = useState('steps'); // 'steps' | 'evidence' | 'diagnostics'
  const [evidenceInput, setEvidenceInput] = useState('');
  const [reconcilingEvidence, setReconcilingEvidence] = useState(false);
  const [reconciledResult, setReconciledResult] = useState(null);

  useEffect(() => {
    loadData();
  }, [planId]);

  async function loadData() {
    setLoading(true);
    try {
      const [diag, assess, fresh] = await Promise.all([
        fetchStage380Status(),
        fetchWorkflowAssessment(planId),
        fetchWorkflowFreshness(planId),
      ]);
      setStageDiagnostics(diag);
      setAssessment(assess);
      setFreshnessInfo(fresh);

      if (assess && assess.step_verifications) {
        const stepKeys = Object.keys(assess.step_verifications);
        if (stepKeys.length > 0 && !selectedStepId) {
          setSelectedStepId(stepKeys[0]);
        }
      }
    } catch (err) {
      console.error('[WorkflowVerificationCockpit] Error loading data:', err);
    } finally {
      setLoading(false);
    }
  }

  async function handleVerify(force = false) {
    setVerifying(true);
    try {
      const updated = force
        ? await reverifyWorkflow(planId, { investigationId })
        : await verifyWorkflow(planId, { force: false, investigationId });
      setAssessment(updated);
      const fresh = await fetchWorkflowFreshness(planId);
      setFreshnessInfo(fresh);
    } catch (err) {
      console.error('[WorkflowVerificationCockpit] Verify error:', err);
    } finally {
      setVerifying(false);
    }
  }

  async function handleVerifyStep(stepId) {
    setVerifying(true);
    try {
      await verifyStep(planId, stepId, { investigation_id: investigationId });
      await handleVerify(false);
    } catch (err) {
      console.error('[WorkflowVerificationCockpit] Verify step error:', err);
    } finally {
      setVerifying(false);
    }
  }

  async function handleManualEvidenceReconciliation(e) {
    e.preventDefault();
    if (!evidenceInput.trim()) return;
    setReconcilingEvidence(true);
    try {
      const res = await reconcileEvidence({
        evidenceId: evidenceInput.trim(),
        stepId: selectedStepId,
        isRequired: true,
      });
      setReconciledResult(res);
    } catch (err) {
      console.error('Evidence reconciliation error:', err);
    } finally {
      setReconcilingEvidence(false);
    }
  }

  const getStatusBadge = (status) => {
    switch (status) {
      case 'WORKFLOW_VERIFIED':
      case 'VERIFIED':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
            <CheckCircle className="w-3.5 h-3.5" /> {status}
          </span>
        );
      case 'WORKFLOW_COMPLETED_WITH_WARNINGS':
      case 'VERIFIED_WITH_WARNINGS':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-amber-500/20 text-amber-400 border border-amber-500/30">
            <AlertTriangle className="w-3.5 h-3.5" /> {status}
          </span>
        );
      case 'FAILED':
      case 'WORKFLOW_INCOMPLETE':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-rose-500/20 text-rose-400 border border-rose-500/30">
            <XCircle className="w-3.5 h-3.5" /> {status}
          </span>
        );
      case 'BLOCKED':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-purple-500/20 text-purple-400 border border-purple-500/30">
            <Ban className="w-3.5 h-3.5" /> {status}
          </span>
        );
      case 'WORKFLOW_STALE':
      case 'STALE':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-orange-500/20 text-orange-400 border border-orange-500/30">
            <Clock className="w-3.5 h-3.5" /> STALE
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-slate-500/20 text-slate-400 border border-slate-500/30">
            <HelpCircle className="w-3.5 h-3.5" /> {status || 'UNKNOWN'}
          </span>
        );
    }
  };

  const selectedStepRecord = assessment?.step_verifications?.[selectedStepId];

  return (
    <div className="space-y-6 text-slate-100">
      {/* Top Banner */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-lg relative overflow-hidden">
        <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
          <div className="space-y-1">
            <div className="flex items-center gap-3">
              <span className="px-2.5 py-0.5 rounded text-xs font-bold uppercase tracking-wider bg-cyan-950 text-cyan-400 border border-cyan-800">
                Stage 380
              </span>
              <h2 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
                <Shield className="w-5 h-5 text-cyan-400" /> Operation Result Verification & Workflow Completion
              </h2>
            </div>
            <p className="text-sm text-slate-400">
              Deterministic result contract checks, SHA-256 evidence reconciliation, and DAG-wide completion integrity.
            </p>
          </div>

          <div className="flex items-center gap-2">
            <div className="flex items-center gap-2 px-3 py-1.5 bg-slate-800/80 rounded-lg border border-slate-700 text-xs">
              <Lock className="w-3.5 h-3.5 text-amber-400" />
              <span className="text-slate-400">Invariant:</span>
              <span className="font-mono text-amber-300">NO-IMPLICIT-EXEC</span>
            </div>
            <button
              onClick={() => handleVerify(false)}
              disabled={verifying}
              className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold shadow transition-colors disabled:opacity-50"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${verifying ? 'animate-spin' : ''}`} />
              Verify Completion
            </button>
            <button
              onClick={() => handleVerify(true)}
              disabled={verifying}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-medium border border-slate-700 transition-colors disabled:opacity-50"
            >
              Force Re-Verify
            </button>
          </div>
        </div>

        {/* Plan Assessment Overview Card */}
        {assessment && (
          <div className="mt-5 pt-4 border-t border-slate-800 grid grid-cols-2 md:grid-cols-6 gap-3">
            <div className="bg-slate-950/60 p-3 rounded-lg border border-slate-800">
              <span className="text-xs text-slate-400 block mb-1">Completion Status</span>
              {getStatusBadge(assessment.status)}
            </div>
            <div className="bg-slate-950/60 p-3 rounded-lg border border-slate-800">
              <span className="text-xs text-slate-400 block mb-1">Required Steps</span>
              <span className="text-lg font-bold text-white">
                {assessment.required_steps_verified} / {assessment.required_steps_total}
              </span>
            </div>
            <div className="bg-slate-950/60 p-3 rounded-lg border border-slate-800">
              <span className="text-xs text-slate-400 block mb-1">Total DAG Steps</span>
              <span className="text-lg font-bold text-slate-300">{assessment.total_steps}</span>
            </div>
            <div className="bg-slate-950/60 p-3 rounded-lg border border-slate-800">
              <span className="text-xs text-slate-400 block mb-1">Unresolved / Blocked</span>
              <span className="text-lg font-bold text-purple-400">
                {assessment.unresolved_steps?.length || 0} / {assessment.blocked_steps?.length || 0}
              </span>
            </div>
            <div className="bg-slate-950/60 p-3 rounded-lg border border-slate-800">
              <span className="text-xs text-slate-400 block mb-1">Execution Succeeded</span>
              <span className={`text-sm font-semibold ${assessment.execution_succeeded ? 'text-emerald-400' : 'text-slate-400'}`}>
                {assessment.execution_succeeded ? 'YES (All Exited 0)' : 'NO / Partial'}
              </span>
            </div>
            <div className="bg-slate-950/60 p-3 rounded-lg border border-slate-800">
              <span className="text-xs text-slate-400 block mb-1">Freshness</span>
              <span className={`text-xs font-semibold ${freshnessInfo?.is_stale ? 'text-amber-400' : 'text-emerald-400'}`}>
                {freshnessInfo?.is_stale ? 'STALE DRIFT' : 'CURRENT (Rev ' + assessment.plan_revision + ')'}
              </span>
            </div>
          </div>
        )}
      </div>

      {/* Navigation Tabs */}
      <div className="flex border-b border-slate-800 gap-4 text-sm font-medium">
        <button
          onClick={() => setActiveTab('steps')}
          className={`pb-2.5 px-1 border-b-2 flex items-center gap-2 transition-colors ${
            activeTab === 'steps' ? 'border-cyan-500 text-cyan-400' : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Layers className="w-4 h-4" /> Step Results & Contracts
        </button>
        <button
          onClick={() => setActiveTab('evidence')}
          className={`pb-2.5 px-1 border-b-2 flex items-center gap-2 transition-colors ${
            activeTab === 'evidence' ? 'border-cyan-500 text-cyan-400' : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Hash className="w-4 h-4" /> Cryptographic Evidence & Postconditions
        </button>
        <button
          onClick={() => setActiveTab('diagnostics')}
          className={`pb-2.5 px-1 border-b-2 flex items-center gap-2 transition-colors ${
            activeTab === 'diagnostics' ? 'border-cyan-500 text-cyan-400' : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Shield className="w-4 h-4" /> Invariant & Telemetry
        </button>
      </div>

      {/* Tab 1: Steps & Contracts */}
      {activeTab === 'steps' && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {/* Steps List */}
          <div className="space-y-3">
            <h3 className="text-sm font-semibold uppercase tracking-wider text-slate-400">Workflow Steps</h3>
            {assessment && assessment.step_verifications ? (
              Object.entries(assessment.step_verifications).map(([sId, record]) => (
                <div
                  key={sId}
                  onClick={() => setSelectedStepId(sId)}
                  className={`p-3.5 rounded-lg border cursor-pointer transition-all ${
                    selectedStepId === sId
                      ? 'bg-slate-800/90 border-cyan-500 shadow-md'
                      : 'bg-slate-900 border-slate-800 hover:border-slate-700'
                  }`}
                >
                  <div className="flex justify-between items-start mb-2">
                    <span className="font-mono text-xs font-bold text-slate-200">{sId}</span>
                    {getStatusBadge(record.verification_status)}
                  </div>
                  <div className="text-xs text-slate-400 space-y-0.5">
                    <div>Capability: <span className="font-mono text-cyan-300">{record.capability_id}</span></div>
                    <div>Contract: <span className="text-slate-300 font-semibold">{record.result_classification}</span></div>
                    {record.operation_id && <div>Op: <span className="font-mono text-slate-400">{record.operation_id}</span></div>}
                  </div>
                </div>
              ))
            ) : (
              <div className="p-4 bg-slate-900 rounded-lg text-xs text-slate-500">No steps evaluated yet.</div>
            )}
          </div>

          {/* Selected Step Verification Details */}
          <div className="md:col-span-2 space-y-4">
            {selectedStepRecord ? (
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
                <div className="flex justify-between items-start">
                  <div>
                    <h3 className="text-base font-bold text-white flex items-center gap-2">
                      <FileText className="w-4 h-4 text-cyan-400" /> Step Verification: {selectedStepRecord.step_id}
                    </h3>
                    <span className="text-xs font-mono text-slate-400">
                      ID: {selectedStepRecord.verification_id} (Rev {selectedStepRecord.plan_revision})
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    {getStatusBadge(selectedStepRecord.verification_status)}
                    <button
                      onClick={() => handleVerifyStep(selectedStepRecord.step_id)}
                      disabled={verifying}
                      className="text-xs bg-slate-800 hover:bg-slate-700 px-2.5 py-1 rounded border border-slate-700 text-slate-300"
                    >
                      Re-verify Step
                    </button>
                  </div>
                </div>

                {/* Contract Classification Banner */}
                <div className="p-3 bg-slate-950/70 border border-slate-800 rounded-lg flex items-center justify-between text-xs">
                  <div>
                    <span className="text-slate-400 block">Result Contract Classification:</span>
                    <span className="font-semibold text-cyan-300">{selectedStepRecord.result_classification}</span>
                  </div>
                  <div className="text-right">
                    <span className="text-slate-400 block">Verified Timestamp:</span>
                    <span className="font-mono text-slate-300">{selectedStepRecord.verified_at?.slice(0, 19)}</span>
                  </div>
                </div>

                {/* Failures or Blockers */}
                {selectedStepRecord.failure_reasons?.length > 0 && (
                  <div className="p-3 bg-rose-950/30 border border-rose-800/50 rounded-lg space-y-1">
                    <span className="text-xs font-bold text-rose-400 flex items-center gap-1.5">
                      <XCircle className="w-3.5 h-3.5" /> Verification Blockers / Contract Failures:
                    </span>
                    {selectedStepRecord.failure_reasons.map((f, i) => (
                      <p key={i} className="text-xs text-rose-300 pl-5">• {f}</p>
                    ))}
                  </div>
                )}

                {/* Warnings */}
                {selectedStepRecord.warnings?.length > 0 && (
                  <div className="p-3 bg-amber-950/30 border border-amber-800/50 rounded-lg space-y-1">
                    <span className="text-xs font-bold text-amber-400 flex items-center gap-1.5">
                      <AlertTriangle className="w-3.5 h-3.5" /> Non-Blocking Warnings:
                    </span>
                    {selectedStepRecord.warnings.map((w, i) => (
                      <p key={i} className="text-xs text-amber-300 pl-5">• {w}</p>
                    ))}
                  </div>
                )}

                {/* Postcondition Summary */}
                <div className="space-y-2">
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                    Evaluated Postconditions ({selectedStepRecord.postcondition_evaluations?.length || 0})
                  </h4>
                  <div className="space-y-2">
                    {selectedStepRecord.postcondition_evaluations?.map((pc) => (
                      <div key={pc.postcondition_id} className="p-3 bg-slate-950/50 border border-slate-800/80 rounded-lg text-xs space-y-1">
                        <div className="flex justify-between items-center">
                          <span className="font-mono font-bold text-slate-300">{pc.postcondition_id}: {pc.postcondition_type}</span>
                          <span className={`px-2 py-0.5 rounded font-bold text-[10px] ${pc.outcome === 'PASS' ? 'bg-emerald-500/20 text-emerald-300' : 'bg-rose-500/20 text-rose-300'}`}>
                            {pc.outcome}
                          </span>
                        </div>
                        <p className="text-slate-400"><span className="text-slate-500">Expect:</span> {pc.expected_condition}</p>
                        <p className="text-slate-300 font-mono text-[11px]"><span className="text-slate-500 font-sans">Observed:</span> {pc.actual_value}</p>
                        <p className="text-slate-400 italic text-[11px]">{pc.explanation}</p>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            ) : (
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-8 text-center text-slate-500 text-sm">
                Select a step to inspect result contract and postcondition outcomes.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab 2: Evidence & Reconciliation */}
      {activeTab === 'evidence' && (
        <div className="space-y-6">
          {/* Quick Evidence Reconciliation Tool */}
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
            <h3 className="text-sm font-bold text-white flex items-center gap-2">
              <Key className="w-4 h-4 text-cyan-400" /> Cryptographic Evidence Reconciliation Audit
            </h3>
            <p className="text-xs text-slate-400">
              Performs real-time SHA-256 byte integrity checks and provenance verification against stored evidence.
            </p>
            <form onSubmit={handleManualEvidenceReconciliation} className="flex gap-2">
              <input
                type="text"
                placeholder="Enter Evidence ID (e.g. EVID-SHA256-RECON-001)"
                value={evidenceInput}
                onChange={(e) => setEvidenceInput(e.target.value)}
                className="flex-1 bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-xs font-mono text-white placeholder-slate-500 focus:outline-none focus:border-cyan-500"
              />
              <button
                type="submit"
                disabled={reconcilingEvidence || !evidenceInput.trim()}
                className="px-4 py-1.5 bg-cyan-600 hover:bg-cyan-500 text-white rounded-lg text-xs font-semibold shadow disabled:opacity-50"
              >
                {reconcilingEvidence ? 'Auditing...' : 'Reconcile Evidence'}
              </button>
            </form>

            {reconciledResult && (
              <div className="mt-3 p-3 bg-slate-950 border border-slate-800 rounded-lg text-xs space-y-1.5">
                <div className="flex justify-between items-center">
                  <span className="font-mono font-bold text-white">{reconciledResult.evidence_id}</span>
                  <span className={`px-2 py-0.5 rounded font-bold text-[10px] ${reconciledResult.cryptographic_verified ? 'bg-emerald-500/20 text-emerald-300' : 'bg-rose-500/20 text-rose-300'}`}>
                    {reconciledResult.outcome}
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-2 text-[11px] font-mono text-slate-300">
                  <div>SHA-256 Verified: <span className={reconciledResult.cryptographic_verified ? 'text-emerald-400' : 'text-rose-400'}>{reconciledResult.cryptographic_verified ? 'VALID' : 'MISMATCH'}</span></div>
                  <div>Provenance Matched: <span className={reconciledResult.provenance_matched ? 'text-emerald-400' : 'text-rose-400'}>{reconciledResult.provenance_matched ? 'VALID' : 'UNMATCHED'}</span></div>
                  {reconciledResult.computed_digest && (
                    <div className="col-span-2 text-slate-400 break-all">Digest: {reconciledResult.computed_digest}</div>
                  )}
                </div>
                <p className="text-slate-400 italic text-[11px]">{reconciledResult.explanation}</p>
              </div>
            )}
          </div>

          {/* Step Evidence Records */}
          {selectedStepRecord && (
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
              <h3 className="text-sm font-bold text-white">
                Evidence Outcomes for Step: <span className="text-cyan-400">{selectedStepRecord.step_id}</span>
              </h3>
              {selectedStepRecord.evidence_outcomes?.length > 0 ? (
                <div className="space-y-3">
                  {selectedStepRecord.evidence_outcomes.map((ev) => (
                    <div key={ev.evidence_id} className="p-3.5 bg-slate-950/60 border border-slate-800 rounded-lg space-y-2 text-xs">
                      <div className="flex justify-between items-center">
                        <span className="font-mono font-bold text-slate-200">{ev.evidence_id}</span>
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${ev.cryptographic_verified ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' : 'bg-rose-500/20 text-rose-400 border border-rose-500/30'}`}>
                          {ev.outcome}
                        </span>
                      </div>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-2 font-mono text-[11px] text-slate-400">
                        <div>Required: <span className="text-slate-200">{ev.is_required ? 'YES' : 'OPTIONAL'}</span></div>
                        <div>Provenance Matched: <span className={ev.provenance_matched ? 'text-emerald-400' : 'text-rose-400'}>{ev.provenance_matched ? 'TRUE' : 'FALSE'}</span></div>
                        {ev.computed_digest && <div className="col-span-2 break-all text-slate-500">SHA-256: {ev.computed_digest}</div>}
                      </div>
                      <p className="text-slate-300 italic text-[11px]">{ev.explanation}</p>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-slate-500">No evidence items reconciled for this step.</p>
              )}
            </div>
          )}
        </div>
      )}

      {/* Tab 3: Invariant & Diagnostics */}
      {activeTab === 'diagnostics' && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4 text-xs">
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <Shield className="w-4 h-4 text-cyan-400" /> Stage 380 Safety Invariant & System Telemetry
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="p-3 bg-slate-950 rounded-lg border border-slate-800 space-y-1">
              <span className="text-slate-400">Safety Invariant ID:</span>
              <p className="font-mono font-bold text-amber-300">HZN-380-NO-IMPLICIT-EXECUTION-VERIFICATION</p>
              <p className="text-slate-500 text-[11px] mt-1">
                Verifying a result or postcondition never triggers active network scans, probes, or shell replays.
              </p>
            </div>
            <div className="p-3 bg-slate-950 rounded-lg border border-slate-800 space-y-1">
              <span className="text-slate-400">Offline Request Budget:</span>
              <p className="font-mono font-bold text-emerald-400">0 Requests Allowed</p>
              <p className="text-slate-500 text-[11px] mt-1">
                Strict local-first personal sandbox verification.
              </p>
            </div>
          </div>
          {stageDiagnostics && (
            <div className="p-3 bg-slate-950 rounded-lg border border-slate-800 space-y-1 font-mono text-[11px]">
              <div>Service Status: <span className="text-emerald-400">{stageDiagnostics.status}</span></div>
              <div>Persisted Steps: {stageDiagnostics.diagnostics?.total_step_verifications_persisted || 0}</div>
              <div>Persisted Assessments: {stageDiagnostics.diagnostics?.total_workflow_assessments_persisted || 0}</div>
              <div>Persistence Root: {stageDiagnostics.diagnostics?.persistence_path || 'var/verifications'}</div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
