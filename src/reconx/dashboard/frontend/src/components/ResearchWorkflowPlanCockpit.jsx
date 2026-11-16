import React, { useState, useEffect } from 'react';
import {
  GitBranch,
  Shield,
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  CheckCircle,
  Clock,
  Layers,
  Play,
  RotateCcw,
  FileText,
  Download,
  Plus,
  Trash2,
  Check,
  ExternalLink,
  Info,
  HelpCircle,
  Filter,
  Eye,
  RefreshCw
} from 'lucide-react';
import {
  fetchWorkflowPlans,
  fetchWorkflowPlan,
  createWorkflowPlan,
  addPlanStep,
  updatePlanStep,
  removePlanStep,
  approvePlanStep,
  addPlanDependency,
  validatePlan,
  fetchPlanPreview,
  fetchPlanManifest,
  fetchPlanReport,
  fetchStage376Status
} from '../api/workflowPlans';
import WorkflowSimulationCockpit from './WorkflowSimulationCockpit';
import WorkflowPolicyApprovalCockpit from './WorkflowPolicyApprovalCockpit';
import OperationTrackingCockpit from './OperationTrackingCockpit';
import WorkflowVerificationCockpit from './WorkflowVerificationCockpit';
import WorkflowQualityCockpit from './WorkflowQualityCockpit';
import CrossWorkflowIntelligenceCockpit from './CrossWorkflowIntelligenceCockpit';
import ResearchExperimentCockpit from './ResearchExperimentCockpit';
import ResearchPlaybookCockpit from './ResearchPlaybookCockpit';
import PlaybookIntelligenceCockpit from './PlaybookIntelligenceCockpit';
import PlaybookMaintenanceCockpit from './PlaybookMaintenanceCockpit';
import PlaybookGovernanceCockpit from './PlaybookGovernanceCockpit';
import UnifiedResearchIntelligenceCockpit from './UnifiedResearchIntelligenceCockpit';
import ResearchIntelligenceGovernanceCockpit from './ResearchIntelligenceGovernanceCockpit';
import ResearchOrchestrationCockpit from './ResearchOrchestrationCockpit';
import ResearchMemoryCockpit from './ResearchMemoryCockpit';
import ResearchReasoningCockpit from './ResearchReasoningCockpit';
import AttackPathIntelligenceCockpit from './AttackPathIntelligenceCockpit';
import AttackPathValidationCockpit from './AttackPathValidationCockpit';
import AttackPathPrioritizationCockpit from './AttackPathPrioritizationCockpit';

export default function ResearchWorkflowPlanCockpit({ investigationId, projectId }) {
  const [plans, setPlans] = useState([]);
  const [selectedPlanId, setSelectedPlanId] = useState(null);
  const [currentPlan, setCurrentPlan] = useState(null);
  const [validationResult, setValidationResult] = useState(null);
  const [previewResult, setPreviewResult] = useState(null);
  const [selectedStepId, setSelectedStepId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [activeView, setActiveView] = useState('graph'); // 'graph', 'table', 'waves', 'validation'

  // Modals
  const [showNewPlanModal, setShowNewPlanModal] = useState(false);
  const [newPlanTitle, setNewPlanTitle] = useState('');
  const [newPlanDesc, setNewPlanDesc] = useState('');
  const [showAddStepModal, setShowAddStepModal] = useState(false);
  const [newStepTitle, setNewStepTitle] = useState('');
  const [newStepType, setNewStepType] = useState('CAPABILITY_EXECUTION');
  const [newStepCap, setNewStepCap] = useState('CAP-SYS-DECISION-GOVERNANCE-ASSURANCE');
  const [newStepTarget, setNewStepTarget] = useState('api.target.local');
  const [reportModal, setReportModal] = useState({ open: false, title: '', content: '' });

  // Load plans
  const loadPlans = async () => {
    setLoading(true);
    try {
      const data = await fetchWorkflowPlans({ investigationId });
      setPlans(data || []);
      if (data && data.length > 0) {
        const targetId = selectedPlanId || data[0].plan_id;
        setSelectedPlanId(targetId);
        await loadPlanDetails(targetId);
      }
    } catch (err) {
      console.error('[workflow-cockpit] load error:', err);
    } finally {
      setLoading(false);
    }
  };

  const loadPlanDetails = async (planId) => {
    try {
      const plan = await fetchWorkflowPlan(planId);
      setCurrentPlan(plan);
      if (plan?.latest_validation) {
        setValidationResult(plan.latest_validation);
      }
      try {
        const prev = await fetchPlanPreview(planId);
        setPreviewResult(prev);
      } catch (err) {
        setPreviewResult(null);
      }
      const stepKeys = Object.keys(plan?.steps || {});
      if (stepKeys.length > 0 && !selectedStepId) {
        setSelectedStepId(stepKeys[0]);
      }
    } catch (err) {
      console.error(`[workflow-cockpit] loadPlanDetails error:`, err);
    }
  };

  useEffect(() => {
    loadPlans();
  }, [investigationId]);

  const handleSelectPlan = async (e) => {
    const pId = e.target.value;
    setSelectedPlanId(pId);
    setSelectedStepId(null);
    await loadPlanDetails(pId);
  };

  const handleValidate = async () => {
    if (!selectedPlanId) return;
    try {
      const res = await validatePlan(selectedPlanId);
      setValidationResult(res);
      await loadPlanDetails(selectedPlanId);
    } catch (err) {
      alert(`Validation error: ${err.message}`);
    }
  };

  const handlePreview = async () => {
    if (!selectedPlanId) return;
    try {
      const res = await fetchPlanPreview(selectedPlanId);
      setPreviewResult(res);
      setActiveView('waves');
    } catch (err) {
      alert(`Preview calculation error: ${err.message}`);
    }
  };

  const handleApproveStep = async (stepId) => {
    if (!selectedPlanId) return;
    try {
      await approvePlanStep(selectedPlanId, stepId, { approvedBy: 'lead_operator' });
      await loadPlanDetails(selectedPlanId);
    } catch (err) {
      alert(`Approval error: ${err.message}`);
    }
  };

  const handleExportManifest = async () => {
    if (!selectedPlanId) return;
    try {
      const res = await fetchPlanManifest(selectedPlanId);
      setReportModal({
        open: true,
        title: `Cryptographic Attestation Manifest (${selectedPlanId})`,
        content: JSON.stringify(res, null, 2),
      });
    } catch (err) {
      alert(`Export manifest error: ${err.message}`);
    }
  };

  const handleExportReport = async () => {
    if (!selectedPlanId) return;
    try {
      const res = await fetchPlanReport(selectedPlanId);
      setReportModal({
        open: true,
        title: `Markdown Research Report (${selectedPlanId})`,
        content: res.markdown || '',
      });
    } catch (err) {
      alert(`Export report error: ${err.message}`);
    }
  };

  const handleCreatePlanSubmit = async (e) => {
    e.preventDefault();
    try {
      const created = await createWorkflowPlan({
        title: newPlanTitle,
        description: newPlanDesc,
        investigation_id: investigationId || null,
        target_scope: 'IN_SCOPE',
        tags: ['user-created'],
      });
      setShowNewPlanModal(false);
      setNewPlanTitle('');
      setNewPlanDesc('');
      await loadPlans();
      setSelectedPlanId(created.plan_id);
      await loadPlanDetails(created.plan_id);
    } catch (err) {
      alert(`Failed to create plan: ${err.message}`);
    }
  };

  const handleAddStepSubmit = async (e) => {
    e.preventDefault();
    if (!selectedPlanId) return;
    try {
      const newStep = {
        title: newStepTitle,
        step_type: newStepType,
        capability_id: newStepType === 'CAPABILITY_EXECUTION' ? newStepCap : null,
        target_asset: newStepTarget,
        target_scope: 'IN_SCOPE',
        approval_level: newStepType === 'CAPABILITY_EXECUTION' ? 'EXPLICIT_USER_APPROVAL' : 'NONE',
        parameters: { target: newStepTarget },
        estimated_duration_seconds: 15,
      };
      await addPlanStep(selectedPlanId, { step: newStep });
      setShowAddStepModal(false);
      setNewStepTitle('');
      await loadPlanDetails(selectedPlanId);
    } catch (err) {
      alert(`Failed to add step: ${err.message}`);
    }
  };

  const handleDeleteStep = async (stepId) => {
    if (!selectedPlanId || !confirm(`Delete step ${stepId}?`)) return;
    try {
      await removePlanStep(selectedPlanId, stepId);
      if (selectedStepId === stepId) setSelectedStepId(null);
      await loadPlanDetails(selectedPlanId);
    } catch (err) {
      alert(`Failed to delete step: ${err.message}`);
    }
  };

  const selectedStep = currentPlan?.steps ? currentPlan.steps[selectedStepId] : null;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '16px', color: '#e2e8f0', minHeight: '600px' }}>
      {/* Top Banner / Invariant Bar */}
      <div style={{
        background: 'linear-gradient(135deg, rgba(30, 41, 59, 0.7), rgba(15, 23, 42, 0.8))',
        border: '1px solid rgba(59, 130, 246, 0.25)',
        borderRadius: '8px',
        padding: '12px 16px',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        flexWrap: 'wrap',
        gap: '12px'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <div style={{
            background: 'rgba(59, 130, 246, 0.2)',
            padding: '8px',
            borderRadius: '6px',
            color: '#60a5fa'
          }}>
            <GitBranch size={20} />
          </div>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span style={{ fontWeight: 600, fontSize: '1rem', color: '#f8fafc' }}>
                Research Workflow Dependency Graph & Execution Readiness
              </span>
              <span style={{
                fontSize: '0.7rem',
                padding: '2px 6px',
                borderRadius: '4px',
                background: 'rgba(59, 130, 246, 0.2)',
                color: '#93c5fd',
                border: '1px solid rgba(59, 130, 246, 0.3)'
              }}>
                HZN-376
              </span>
            </div>
            <div style={{ fontSize: '0.75rem', color: '#94a3b8', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <ShieldCheck size={12} style={{ color: '#10b981' }} />
              <span>Boundary: Static DAG & Readiness Analysis Only. Zero Capabilities Executed. Budget: 0</span>
            </div>
          </div>
        </div>

        {/* Global Action Toolbar */}
        <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
          <button
            onClick={() => setShowNewPlanModal(true)}
            className="btn btn-secondary btn-sm"
            style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '0.8rem', padding: '6px 10px' }}
          >
            <Plus size={14} /> New Plan
          </button>
          <button
            onClick={handleValidate}
            className="btn btn-primary btn-sm"
            style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '0.8rem', padding: '6px 10px' }}
          >
            <ShieldCheck size={14} /> Validate Plan
          </button>
          <button
            onClick={handlePreview}
            className="btn btn-secondary btn-sm"
            style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '0.8rem', padding: '6px 10px' }}
          >
            <Play size={14} /> Preview Waves
          </button>
          <button
            onClick={handleExportManifest}
            className="btn btn-secondary btn-sm"
            style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '0.8rem', padding: '6px 10px' }}
          >
            <Download size={14} /> Manifest
          </button>
          <button
            onClick={handleExportReport}
            className="btn btn-secondary btn-sm"
            style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '0.8rem', padding: '6px 10px' }}
          >
            <FileText size={14} /> Report
          </button>
        </div>
      </div>

      {/* Plan Selector & Quick Status Bar */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        background: 'rgba(15, 23, 42, 0.6)',
        padding: '10px 14px',
        borderRadius: '6px',
        border: '1px solid rgba(255, 255, 255, 0.08)',
        flexWrap: 'wrap',
        gap: '12px'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <span style={{ fontSize: '0.85rem', color: '#94a3b8' }}>Select Plan:</span>
          <select
            value={selectedPlanId || ''}
            onChange={handleSelectPlan}
            style={{
              background: '#1e293b',
              color: '#f8fafc',
              border: '1px solid rgba(255, 255, 255, 0.15)',
              borderRadius: '4px',
              padding: '6px 12px',
              fontSize: '0.85rem',
              minWidth: '240px'
            }}
          >
            {plans.map((p) => (
              <option key={p.plan_id} value={p.plan_id}>
                {p.title} ({p.plan_id})
              </option>
            ))}
          </select>

          {currentPlan && (
            <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
              <span style={{
                fontSize: '0.75rem',
                padding: '2px 8px',
                borderRadius: '4px',
                background: currentPlan.lifecycle_status === 'READY' ? 'rgba(16, 185, 129, 0.2)' : (currentPlan.lifecycle_status === 'BLOCKED' ? 'rgba(239, 68, 68, 0.2)' : 'rgba(234, 179, 8, 0.2)'),
                color: currentPlan.lifecycle_status === 'READY' ? '#34d399' : (currentPlan.lifecycle_status === 'BLOCKED' ? '#f87171' : '#facc15'),
                fontWeight: 600
              }}>
                {currentPlan.lifecycle_status}
              </span>
              <span style={{ fontSize: '0.75rem', color: '#64748b' }}>Rev {currentPlan.revision}</span>
              <span style={{ fontSize: '0.75rem', color: '#64748b' }}>•</span>
              <span style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Scope: {currentPlan.target_scope}</span>
              <span style={{ fontSize: '0.75rem', color: '#64748b' }}>•</span>
              <span style={{ fontSize: '0.75rem', color: '#94a3b8' }}>{Object.keys(currentPlan.steps || {}).length} Steps</span>
            </div>
          )}
        </div>

        {/* View Switcher Tabs */}
        <div style={{ display: 'flex', background: '#0f172a', padding: '2px', borderRadius: '6px', border: '1px solid rgba(255, 255, 255, 0.08)' }}>
          {[
            { id: 'graph', label: 'DAG Graph' },
            { id: 'table', label: 'Steps Table' },
            { id: 'waves', label: 'Execution Waves' },
            { id: 'validation', label: 'Validation Issues' },
            { id: 'simulation', label: 'Simulation & Safety Preview' },
            { id: 'policy', label: 'Policy & Risk Gates' },
            { id: 'operations', label: 'Operations & Tracking' },
            { id: 'verification', label: 'Completion & Verification' },
            { id: 'quality', label: 'Quality & Assurance' },
            { id: 'cross_intelligence', label: 'Cross-Workflow Intelligence' },
            { id: 'experiments', label: 'Optimization & Experiments' },
            { id: 'playbooks', label: 'Research Playbooks' },
            { id: 'playbook_intelligence', label: 'Playbook Intelligence' },
            { id: 'playbook_maintenance', label: 'Playbook Maintenance' },
            { id: 'playbook_governance', label: 'Playbook Governance' },
            { id: 'research_intelligence', label: 'Research Intelligence' },
            { id: 'intelligence_governance', label: 'Intelligence Governance' },
            { id: 'research_orchestration', label: 'Research Orchestration' },
            { id: 'research_memory', label: 'Research Memory (391)' },
            { id: 'research_reasoning', label: 'Research Reasoning (392)' },
            { id: 'attack_path_intelligence', label: 'Attack Paths (393)' },
            { id: 'attack_path_validation', label: 'Path Validation (394)' },
            { id: 'attack_path_prioritization', label: 'Risk Prioritization (395)' },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveView(tab.id)}
              style={{
                background: activeView === tab.id ? '#3b82f6' : 'transparent',
                color: activeView === tab.id ? '#ffffff' : '#94a3b8',
                border: 'none',
                borderRadius: '4px',
                padding: '5px 12px',
                fontSize: '0.75rem',
                cursor: 'pointer',
                fontWeight: activeView === tab.id ? 600 : 400
              }}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {/* Main Content Area */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 340px', gap: '16px' }}>
        {/* Left Side: Active View */}
        <div style={{
          background: 'rgba(15, 23, 42, 0.5)',
          border: '1px solid rgba(255, 255, 255, 0.08)',
          borderRadius: '8px',
          padding: '16px',
          minHeight: '480px'
        }}>
          {activeView === 'graph' && (
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                <h4 style={{ margin: 0, fontSize: '0.9rem', color: '#f8fafc' }}>Directed Dependency Graph (DAG)</h4>
                <button
                  onClick={() => setShowAddStepModal(true)}
                  className="btn btn-secondary btn-sm"
                  style={{ fontSize: '0.75rem', display: 'flex', alignItems: 'center', gap: '4px' }}
                >
                  <Plus size={12} /> Add Step
                </button>
              </div>

              {/* Graphical Step Node Flow */}
              {currentPlan?.steps && Object.keys(currentPlan.steps).length > 0 ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
                  {Object.values(currentPlan.steps).map((step, idx) => {
                    const isSelected = selectedStepId === step.step_id;
                    const isReady = step.readiness_state === 'READY';
                    const isBlocked = step.readiness_state === 'BLOCKED';
                    const isApproval = step.readiness_state === 'REQUIRES_APPROVAL';
                    const isStale = step.readiness_state === 'STALE';

                    let badgeColor = '#34d399';
                    let borderColor = 'rgba(52, 211, 153, 0.3)';
                    if (isBlocked) {
                      badgeColor = '#f87171';
                      borderColor = 'rgba(239, 68, 68, 0.3)';
                    } else if (isApproval) {
                      badgeColor = '#facc15';
                      borderColor = 'rgba(234, 179, 8, 0.3)';
                    } else if (isStale) {
                      badgeColor = '#fb923c';
                      borderColor = 'rgba(251, 146, 60, 0.3)';
                    }

                    return (
                      <div
                        key={step.step_id}
                        onClick={() => setSelectedStepId(step.step_id)}
                        style={{
                          background: isSelected ? 'rgba(59, 130, 246, 0.15)' : 'rgba(30, 41, 59, 0.5)',
                          border: isSelected ? '1px solid #3b82f6' : `1px solid ${borderColor}`,
                          borderRadius: '6px',
                          padding: '12px 14px',
                          cursor: 'pointer',
                          transition: 'all 0.15s ease'
                        }}
                      >
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                          <span style={{ fontWeight: 600, fontSize: '0.85rem', color: isSelected ? '#60a5fa' : '#f8fafc' }}>
                            {step.title}
                          </span>
                          <span style={{
                            fontSize: '0.7rem',
                            padding: '2px 6px',
                            borderRadius: '4px',
                            background: `${badgeColor}22`,
                            color: badgeColor,
                            fontWeight: 600
                          }}>
                            {step.readiness_state}
                          </span>
                        </div>
                        <div style={{ fontSize: '0.75rem', color: '#94a3b8', display: 'flex', gap: '12px' }}>
                          <span>ID: {step.step_id}</span>
                          <span>•</span>
                          <span>Type: {step.step_type}</span>
                          <span>•</span>
                          <span>Target: {step.target_asset || 'N/A'}</span>
                          {step.estimated_duration_seconds && (
                            <>
                              <span>•</span>
                              <span>Est: {step.estimated_duration_seconds}s</span>
                            </>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>
              ) : (
                <div style={{ textAlign: 'center', padding: '40px', color: '#64748b' }}>
                  No steps defined in this plan yet. Click "Add Step" to begin.
                </div>
              )}
            </div>
          )}

          {activeView === 'table' && (
            <div>
              <h4 style={{ margin: '0 0 12px 0', fontSize: '0.9rem', color: '#f8fafc' }}>Workflow Steps Specification</h4>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.8rem', textAlign: 'left' }}>
                <thead>
                  <tr style={{ borderBottom: '1px solid rgba(255, 255, 255, 0.1)', color: '#94a3b8' }}>
                    <th style={{ padding: '8px' }}>Step ID</th>
                    <th style={{ padding: '8px' }}>Title</th>
                    <th style={{ padding: '8px' }}>Type</th>
                    <th style={{ padding: '8px' }}>Readiness</th>
                    <th style={{ padding: '8px' }}>Approval</th>
                    <th style={{ padding: '8px' }}>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {currentPlan?.steps && Object.values(currentPlan.steps).map((s) => (
                    <tr
                      key={s.step_id}
                      onClick={() => setSelectedStepId(s.step_id)}
                      style={{
                        borderBottom: '1px solid rgba(255, 255, 255, 0.05)',
                        background: selectedStepId === s.step_id ? 'rgba(59, 130, 246, 0.1)' : 'transparent',
                        cursor: 'pointer'
                      }}
                    >
                      <td style={{ padding: '8px', fontFamily: 'monospace', color: '#60a5fa' }}>{s.step_id}</td>
                      <td style={{ padding: '8px', color: '#f8fafc' }}>{s.title}</td>
                      <td style={{ padding: '8px', color: '#cbd5e1' }}>{s.step_type}</td>
                      <td style={{ padding: '8px' }}>
                        <span style={{
                          padding: '2px 6px',
                          borderRadius: '4px',
                          fontSize: '0.7rem',
                          background: s.readiness_state === 'READY' ? 'rgba(16, 185, 129, 0.2)' : 'rgba(239, 68, 68, 0.2)',
                          color: s.readiness_state === 'READY' ? '#34d399' : '#f87171'
                        }}>
                          {s.readiness_state}
                        </span>
                      </td>
                      <td style={{ padding: '8px', color: s.is_approved ? '#34d399' : '#facc15' }}>
                        {s.approval_level === 'NONE' ? '-' : (s.is_approved ? 'Approved' : 'Pending')}
                      </td>
                      <td style={{ padding: '8px' }}>
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            handleDeleteStep(s.step_id);
                          }}
                          style={{ background: 'transparent', border: 'none', color: '#f87171', cursor: 'pointer' }}
                          title="Delete step"
                        >
                          <Trash2 size={14} />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {activeView === 'waves' && (
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                <h4 style={{ margin: 0, fontSize: '0.9rem', color: '#f8fafc' }}>Deterministic Execution Waves</h4>
                {previewResult && (
                  <span style={{ fontSize: '0.75rem', color: '#94a3b8' }}>
                    Critical Path Est: {previewResult.estimated_total_duration_seconds}s
                  </span>
                )}
              </div>

              {previewResult?.execution_waves && previewResult.execution_waves.length > 0 ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                  {previewResult.execution_waves.map((wave) => (
                    <div
                      key={wave.stage_index}
                      style={{
                        background: 'rgba(30, 41, 59, 0.6)',
                        border: '1px solid rgba(59, 130, 246, 0.2)',
                        borderRadius: '6px',
                        padding: '12px'
                      }}
                    >
                      <div style={{ fontWeight: 600, fontSize: '0.85rem', color: '#60a5fa', marginBottom: '6px' }}>
                        Wave {wave.stage_index + 1}: {wave.description}
                      </div>
                      <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                        {wave.parallel_step_ids.map((sId) => {
                          const step = currentPlan?.steps ? currentPlan.steps[sId] : null;
                          return (
                            <div
                              key={sId}
                              onClick={() => setSelectedStepId(sId)}
                              style={{
                                background: '#0f172a',
                                border: '1px solid rgba(255, 255, 255, 0.1)',
                                borderRadius: '4px',
                                padding: '6px 10px',
                                fontSize: '0.75rem',
                                cursor: 'pointer'
                              }}
                            >
                              <span style={{ fontWeight: 600, color: '#f8fafc' }}>{sId}</span>: {step?.title || sId}
                            </div>
                          );
                        })}
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div style={{ textAlign: 'center', padding: '40px', color: '#64748b' }}>
                  Click "Preview Waves" to calculate topological execution ordering.
                </div>
              )}
            </div>
          )}

          {activeView === 'validation' && (
            <div>
              <h4 style={{ margin: '0 0 12px 0', fontSize: '0.9rem', color: '#f8fafc' }}>Validation Issues & Blockers</h4>
              {validationResult?.issues && validationResult.issues.length > 0 ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  {validationResult.issues.map((issue, idx) => (
                    <div
                      key={idx}
                      style={{
                        background: issue.severity === 'ERROR' ? 'rgba(239, 68, 68, 0.1)' : 'rgba(234, 179, 8, 0.1)',
                        border: `1px solid ${issue.severity === 'ERROR' ? 'rgba(239, 68, 68, 0.3)' : 'rgba(234, 179, 8, 0.3)'}`,
                        borderRadius: '6px',
                        padding: '10px 12px'
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', fontWeight: 600, marginBottom: '4px' }}>
                        <span style={{ color: issue.severity === 'ERROR' ? '#f87171' : '#facc15' }}>
                          [{issue.severity}] {issue.issue_type}
                        </span>
                        {issue.step_id && <span style={{ color: '#94a3b8' }}>Step: {issue.step_id}</span>}
                      </div>
                      <div style={{ fontSize: '0.75rem', color: '#cbd5e1', marginBottom: '4px' }}>
                        {issue.message}
                      </div>
                      {issue.remediation_suggestion && (
                        <div style={{ fontSize: '0.75rem', color: '#34d399' }}>
                          💡 Remediation: {issue.remediation_suggestion}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              ) : (
                <div style={{ textAlign: 'center', padding: '40px', color: '#34d399' }}>
                  ✓ Zero validation blockers or warnings detected.
                </div>
              )}
            </div>
          )}

          {activeView === 'simulation' && (
            <div>
              <WorkflowSimulationCockpit
                planId={selectedPlanId}
                currentPlan={currentPlan}
              />
            </div>
          )}

          {activeView === 'policy' && (
            <div>
              <WorkflowPolicyApprovalCockpit
                planId={selectedPlanId}
                currentPlan={currentPlan}
              />
            </div>
          )}

          {activeView === 'operations' && (
            <div>
              <OperationTrackingCockpit
                planId={selectedPlanId}
                investigationId={investigationId}
                onOperationUpdated={() => {
                  fetchWorkflowPlan(selectedPlanId).then(setCurrentPlan);
                }}
              />
            </div>
          )}

          {activeView === 'verification' && (
            <div>
              <WorkflowVerificationCockpit
                planId={selectedPlanId}
                investigationId={investigationId}
              />
            </div>
          )}

          {activeView === 'quality' && (
            <div>
              <WorkflowQualityCockpit
                planId={selectedPlanId}
                investigationId={investigationId}
              />
            </div>
          )}

          {activeView === 'cross_intelligence' && (
            <div>
              <CrossWorkflowIntelligenceCockpit
                activeWorkflowId={selectedPlanId}
              />
            </div>
          )}

          {activeView === 'experiments' && (
            <div>
              <ResearchExperimentCockpit
                activeWorkflowId={selectedPlanId}
              />
            </div>
          )}

          {activeView === 'playbooks' && (
            <div>
              <ResearchPlaybookCockpit
                activeWorkflowId={selectedPlanId}
              />
            </div>
          )}

          {activeView === 'playbook_intelligence' && (
            <div>
              <PlaybookIntelligenceCockpit />
            </div>
          )}

          {activeView === 'playbook_maintenance' && (
            <div>
              <PlaybookMaintenanceCockpit />
            </div>
          )}

          {activeView === 'playbook_governance' && (
            <div>
              <PlaybookGovernanceCockpit />
            </div>
          )}

          {activeView === 'research_intelligence' && (
            <div>
              <UnifiedResearchIntelligenceCockpit />
            </div>
          )}

          {activeView === 'intelligence_governance' && (
            <div>
              <ResearchIntelligenceGovernanceCockpit />
            </div>
          )}

          {activeView === 'research_orchestration' && (
            <div>
              <ResearchOrchestrationCockpit />
            </div>
          )}

          {activeView === 'research_memory' && (
            <div>
              <ResearchMemoryCockpit />
            </div>
          )}

          {activeView === 'research_reasoning' && (
            <div>
              <ResearchReasoningCockpit />
            </div>
          )}

          {activeView === 'attack_path_intelligence' && (
            <div>
              <AttackPathIntelligenceCockpit />
            </div>
          )}

          {activeView === 'attack_path_validation' && (
            <div>
              <AttackPathValidationCockpit />
            </div>
          )}

          {activeView === 'attack_path_prioritization' && (
            <div>
              <AttackPathPrioritizationCockpit />
            </div>
          )}
        </div>

        {/* Right Side: Step Inspector Drawer */}
        <div style={{
          background: 'rgba(15, 23, 42, 0.7)',
          border: '1px solid rgba(255, 255, 255, 0.08)',
          borderRadius: '8px',
          padding: '16px',
          display: 'flex',
          flexDirection: 'column',
          gap: '12px'
        }}>
          <h4 style={{ margin: 0, fontSize: '0.9rem', color: '#f8fafc', borderBottom: '1px solid rgba(255, 255, 255, 0.08)', paddingBottom: '8px' }}>
            Step Inspector
          </h4>

          {selectedStep ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', fontSize: '0.8rem' }}>
              <div>
                <span style={{ color: '#94a3b8', fontSize: '0.75rem' }}>Step Title:</span>
                <div style={{ fontWeight: 600, color: '#f8fafc' }}>{selectedStep.title}</div>
              </div>

              <div>
                <span style={{ color: '#94a3b8', fontSize: '0.75rem' }}>Readiness State:</span>
                <div style={{
                  color: selectedStep.readiness_state === 'READY' ? '#34d399' : (selectedStep.readiness_state === 'BLOCKED' ? '#f87171' : '#facc15'),
                  fontWeight: 600
                }}>
                  {selectedStep.readiness_state}
                </div>
              </div>

              {selectedStep.capability_id && (
                <div>
                  <span style={{ color: '#94a3b8', fontSize: '0.75rem' }}>Capability:</span>
                  <div style={{ fontFamily: 'monospace', color: '#60a5fa' }}>{selectedStep.capability_id}</div>
                </div>
              )}

              {selectedStep.target_asset && (
                <div>
                  <span style={{ color: '#94a3b8', fontSize: '0.75rem' }}>Target Asset:</span>
                  <div style={{ color: '#cbd5e1' }}>{selectedStep.target_asset} ({selectedStep.target_scope})</div>
                </div>
              )}

              {selectedStep.approval_level !== 'NONE' && (
                <div>
                  <span style={{ color: '#94a3b8', fontSize: '0.75rem' }}>Approval Requirement:</span>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '4px' }}>
                    <span style={{ color: selectedStep.is_approved ? '#34d399' : '#facc15' }}>
                      {selectedStep.approval_level} ({selectedStep.is_approved ? 'Approved' : 'Pending'})
                    </span>
                    {!selectedStep.is_approved && (
                      <button
                        onClick={() => handleApproveStep(selectedStep.step_id)}
                        className="btn btn-primary btn-sm"
                        style={{ fontSize: '0.7rem', padding: '3px 8px' }}
                      >
                        Approve
                      </button>
                    )}
                  </div>
                </div>
              )}

              {selectedStep.readiness_reasons?.length > 0 && (
                <div>
                  <span style={{ color: '#34d399', fontSize: '0.75rem', fontWeight: 600 }}>Readiness Confirmations:</span>
                  <ul style={{ margin: '4px 0 0 16px', padding: 0, color: '#cbd5e1', fontSize: '0.75rem' }}>
                    {selectedStep.readiness_reasons.map((r, i) => (
                      <li key={i}>{r}</li>
                    ))}
                  </ul>
                </div>
              )}

              {selectedStep.blocking_reasons?.length > 0 && (
                <div>
                  <span style={{ color: '#f87171', fontSize: '0.75rem', fontWeight: 600 }}>Blocking Reasons:</span>
                  <ul style={{ margin: '4px 0 0 16px', padding: 0, color: '#fca5a5', fontSize: '0.75rem' }}>
                    {selectedStep.blocking_reasons.map((b, i) => (
                      <li key={i}>{b}</li>
                    ))}
                  </ul>
                </div>
              )}

              {selectedStep.parameters && Object.keys(selectedStep.parameters).length > 0 && (
                <div>
                  <span style={{ color: '#94a3b8', fontSize: '0.75rem' }}>Parameters:</span>
                  <pre style={{
                    background: '#0f172a',
                    padding: '8px',
                    borderRadius: '4px',
                    fontSize: '0.7rem',
                    overflowX: 'auto',
                    margin: '4px 0 0 0'
                  }}>
                    {JSON.stringify(selectedStep.parameters, null, 2)}
                  </pre>
                </div>
              )}
            </div>
          ) : (
            <div style={{ color: '#64748b', fontSize: '0.8rem', textAlign: 'center', padding: '20px' }}>
              Select a step to inspect contracts and readiness details.
            </div>
          )}
        </div>
      </div>

      {/* New Plan Modal */}
      {showNewPlanModal && (
        <div style={{
          position: 'fixed',
          top: 0, left: 0, right: 0, bottom: 0,
          background: 'rgba(0, 0, 0, 0.7)',
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          zIndex: 1000
        }}>
          <div style={{
            background: '#1e293b',
            border: '1px solid rgba(255, 255, 255, 0.15)',
            borderRadius: '8px',
            padding: '20px',
            width: '420px',
            display: 'flex',
            flexDirection: 'column',
            gap: '12px'
          }}>
            <h3 style={{ margin: 0, fontSize: '1rem', color: '#f8fafc' }}>Create Research Workflow Plan</h3>
            <form onSubmit={handleCreatePlanSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              <div>
                <label style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Plan Title</label>
                <input
                  type="text"
                  required
                  value={newPlanTitle}
                  onChange={(e) => setNewPlanTitle(e.target.value)}
                  placeholder="e.g. CSRF Token Differential Analysis"
                  style={{ width: '100%', padding: '6px', borderRadius: '4px', background: '#0f172a', border: '1px solid #334155', color: '#fff' }}
                />
              </div>
              <div>
                <label style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Objective / Description</label>
                <textarea
                  rows={3}
                  value={newPlanDesc}
                  onChange={(e) => setNewPlanDesc(e.target.value)}
                  placeholder="Research hypothesis and scope..."
                  style={{ width: '100%', padding: '6px', borderRadius: '4px', background: '#0f172a', border: '1px solid #334155', color: '#fff' }}
                />
              </div>
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px', marginTop: '10px' }}>
                <button type="button" onClick={() => setShowNewPlanModal(false)} className="btn btn-secondary btn-sm">Cancel</button>
                <button type="submit" className="btn btn-primary btn-sm">Create</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Add Step Modal */}
      {showAddStepModal && (
        <div style={{
          position: 'fixed',
          top: 0, left: 0, right: 0, bottom: 0,
          background: 'rgba(0, 0, 0, 0.7)',
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          zIndex: 1000
        }}>
          <div style={{
            background: '#1e293b',
            border: '1px solid rgba(255, 255, 255, 0.15)',
            borderRadius: '8px',
            padding: '20px',
            width: '460px',
            display: 'flex',
            flexDirection: 'column',
            gap: '12px'
          }}>
            <h3 style={{ margin: 0, fontSize: '1rem', color: '#f8fafc' }}>Add Workflow Step</h3>
            <form onSubmit={handleAddStepSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              <div>
                <label style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Step Title</label>
                <input
                  type="text"
                  required
                  value={newStepTitle}
                  onChange={(e) => setNewStepTitle(e.target.value)}
                  placeholder="e.g. Inspect Reflected Parameters"
                  style={{ width: '100%', padding: '6px', borderRadius: '4px', background: '#0f172a', border: '1px solid #334155', color: '#fff' }}
                />
              </div>
              <div>
                <label style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Step Type</label>
                <select
                  value={newStepType}
                  onChange={(e) => setNewStepType(e.target.value)}
                  style={{ width: '100%', padding: '6px', borderRadius: '4px', background: '#0f172a', border: '1px solid #334155', color: '#fff' }}
                >
                  <option value="CAPABILITY_EXECUTION">CAPABILITY_EXECUTION</option>
                  <option value="EVIDENCE_INSPECTION">EVIDENCE_INSPECTION</option>
                  <option value="MANUAL_REVIEW">MANUAL_REVIEW</option>
                  <option value="REPORT_GENERATION">REPORT_GENERATION</option>
                  <option value="HYPOTHESIS_TEST">HYPOTHESIS_TEST</option>
                </select>
              </div>
              {newStepType === 'CAPABILITY_EXECUTION' && (
                <div>
                  <label style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Registered Capability</label>
                  <input
                    type="text"
                    value={newStepCap}
                    onChange={(e) => setNewStepCap(e.target.value)}
                    style={{ width: '100%', padding: '6px', borderRadius: '4px', background: '#0f172a', border: '1px solid #334155', color: '#fff' }}
                  />
                </div>
              )}
              <div>
                <label style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Target Asset</label>
                <input
                  type="text"
                  value={newStepTarget}
                  onChange={(e) => setNewStepTarget(e.target.value)}
                  style={{ width: '100%', padding: '6px', borderRadius: '4px', background: '#0f172a', border: '1px solid #334155', color: '#fff' }}
                />
              </div>
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px', marginTop: '10px' }}>
                <button type="button" onClick={() => setShowAddStepModal(false)} className="btn btn-secondary btn-sm">Cancel</button>
                <button type="submit" className="btn btn-primary btn-sm">Add Step</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Report / Manifest Modal */}
      {reportModal.open && (
        <div style={{
          position: 'fixed',
          top: 0, left: 0, right: 0, bottom: 0,
          background: 'rgba(0, 0, 0, 0.75)',
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          zIndex: 1100
        }}>
          <div style={{
            background: '#1e293b',
            border: '1px solid rgba(255, 255, 255, 0.15)',
            borderRadius: '8px',
            padding: '20px',
            width: '680px',
            maxHeight: '80vh',
            display: 'flex',
            flexDirection: 'column',
            gap: '12px'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <h3 style={{ margin: 0, fontSize: '0.95rem', color: '#f8fafc' }}>{reportModal.title}</h3>
              <button
                onClick={() => setReportModal({ open: false, title: '', content: '' })}
                style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
              >
                ✕
              </button>
            </div>
            <pre style={{
              flex: 1,
              background: '#0f172a',
              border: '1px solid rgba(255, 255, 255, 0.08)',
              borderRadius: '6px',
              padding: '12px',
              fontSize: '0.75rem',
              overflowY: 'auto',
              color: '#e2e8f0',
              fontFamily: 'monospace'
            }}>
              {reportModal.content}
            </pre>
            <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
              <button
                onClick={() => {
                  navigator.clipboard.writeText(reportModal.content);
                  alert('Copied to clipboard!');
                }}
                className="btn btn-primary btn-sm"
              >
                Copy to Clipboard
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
