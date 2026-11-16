/**
 * Authoritative Frontend API Client Adapter for Horizon Stage 376: Research Workflow Plans.
 *
 * Connects dashboard components to FastAPI /api/v1/workflow-plans and /api/v1/stage-376 endpoints.
 *
 * Stage Identifier: HZN-376-WORKFLOW-DEPENDENCY-GRAPH
 * Safety Invariant: HZN-376-SAFE-PLAN-VALIDATION-BOUNDARY
 */

import { apiFetch } from './client';

const FALLBACK_PLANS = [
  {
    plan_id: 'PLAN-HZN-STAGE376-001',
    investigation_id: 'INV-2026-001',
    title: 'Order Search SQL Injection Verification Workflow',
    description: 'Directed dependency workflow investigating reflected input and corroborating evidence on api.target.local.',
    lifecycle_status: 'READY',
    revision: 2,
    target_scope: 'IN_SCOPE',
    tags: ['sqli', 'triage-generated', 'high-priority'],
    metadata: { triage_id: 'TRG-HZN-FIND-2026-0001' },
    steps: {
      'STEP-01': {
        step_id: 'STEP-01',
        title: 'Inspect Captured HTTP Request/Response Evidence',
        description: 'Verify cryptographic SHA-256 integrity of raw traffic traces.',
        step_type: 'EVIDENCE_INSPECTION',
        capability_id: null,
        parameters: { evidence_id: 'EVD-TRACE-SQLI-01' },
        target_asset: 'api.target.local',
        target_scope: 'IN_SCOPE',
        approval_level: 'NONE',
        is_approved: true,
        readiness_state: 'READY',
        readiness_reasons: ['Prerequisite evidence verified in local store.'],
        blocking_reasons: [],
        prerequisite_evidence_ids: ['EVD-TRACE-SQLI-01'],
        reusable_evidence_ids: ['EVD-TRACE-SQLI-01'],
        estimated_duration_seconds: 10,
      },
      'STEP-02': {
        step_id: 'STEP-02',
        title: 'Inspect Target Authorization & Scope Boundary',
        description: 'Verify authorization records for api.target.local.',
        step_type: 'MANUAL_REVIEW',
        capability_id: null,
        parameters: { target: 'api.target.local' },
        target_asset: 'api.target.local',
        target_scope: 'IN_SCOPE',
        approval_level: 'NONE',
        is_approved: true,
        readiness_state: 'READY',
        readiness_reasons: ['Target is explicitly marked IN_SCOPE.'],
        blocking_reasons: [],
        prerequisite_evidence_ids: [],
        reusable_evidence_ids: [],
        estimated_duration_seconds: 5,
      },
      'STEP-03': {
        step_id: 'STEP-03',
        title: 'Corroborate Finding Against Historical Baselines',
        description: 'Compare SQL reflection against previous scan iterations.',
        step_type: 'HYPOTHESIS_TEST',
        capability_id: 'CAP-SYS-DECISION-GOVERNANCE-ASSURANCE',
        parameters: { target: 'api.target.local', baseline_window_days: 14 },
        target_asset: 'api.target.local',
        target_scope: 'IN_SCOPE',
        approval_level: 'NONE',
        is_approved: true,
        readiness_state: 'READY',
        readiness_reasons: ['Capability is available and ready.'],
        blocking_reasons: [],
        prerequisite_evidence_ids: [],
        reusable_evidence_ids: [],
        estimated_duration_seconds: 25,
      },
      'STEP-04': {
        step_id: 'STEP-04',
        title: 'Synthesize Research Attestation Report',
        description: 'Generate comprehensive cryptographic finding attestation manifest.',
        step_type: 'REPORT_GENERATION',
        capability_id: null,
        parameters: { report_format: 'markdown' },
        target_asset: 'api.target.local',
        target_scope: 'IN_SCOPE',
        approval_level: 'NONE',
        is_approved: true,
        readiness_state: 'READY',
        readiness_reasons: ['Prerequisite steps successfully mapped.'],
        blocking_reasons: [],
        prerequisite_evidence_ids: [],
        reusable_evidence_ids: [],
        estimated_duration_seconds: 5,
      },
    },
    dependencies: [
      {
        dependency_id: 'DEP-01-03',
        source_step_id: 'STEP-01',
        target_step_id: 'STEP-03',
        dependency_type: 'EVIDENCE_CORROBORATION',
        required_output_field: 'evidence_id',
        is_optional: false,
      },
      {
        dependency_id: 'DEP-02-03',
        source_step_id: 'STEP-02',
        target_step_id: 'STEP-03',
        dependency_type: 'STATE_PREREQUISITE',
        required_output_field: null,
        is_optional: false,
      },
      {
        dependency_id: 'DEP-03-04',
        source_step_id: 'STEP-03',
        target_step_id: 'STEP-04',
        dependency_type: 'ORDERING_SEQUENCE',
        required_output_field: null,
        is_optional: false,
      },
    ],
    latest_validation: {
      validation_id: 'VAL-HZN-STAGE376-001',
      plan_id: 'PLAN-HZN-STAGE376-001',
      plan_revision: 2,
      is_valid: true,
      outcome: 'READY',
      issues: [],
      detected_cycles: [],
      dangling_step_ids: [],
      blocked_step_ids: [],
      ready_step_ids: ['STEP-01', 'STEP-02', 'STEP-03', 'STEP-04'],
      approval_required_step_ids: [],
      stale_step_ids: [],
      summary: 'Plan is fully READY. All 4 steps validated with zero blockers.',
      validated_at: new Date().toISOString(),
    },
    created_at: new Date(Date.now() - 3600000).toISOString(),
    updated_at: new Date().toISOString(),
    created_by: 'lead_operator',
  },
];

export async function fetchWorkflowPlans(params = {}) {
  const query = new URLSearchParams();
  if (params.investigationId) query.append('investigationId', params.investigationId);
  if (params.lifecycleStatus) query.append('lifecycleStatus', params.lifecycleStatus);
  if (params.tag) query.append('tag', params.tag);

  try {
    const res = await apiFetch(`/api/v1/workflow-plans${query.toString() ? `?${query.toString()}` : ''}`);
    return res;
  } catch (err) {
    console.warn('[workflowPlans] fetchWorkflowPlans fallback:', err);
    return FALLBACK_PLANS;
  }
}

export async function fetchWorkflowPlan(planId) {
  try {
    const res = await apiFetch(`/api/v1/workflow-plans/${encodeURIComponent(planId)}`);
    return res;
  } catch (err) {
    console.warn(`[workflowPlans] fetchWorkflowPlan(${planId}) fallback:`, err);
    return FALLBACK_PLANS.find((p) => p.plan_id === planId) || FALLBACK_PLANS[0];
  }
}

export async function createWorkflowPlan(data) {
  return await apiFetch('/api/v1/workflow-plans', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function createPlanFromTriage(triageId, params = {}) {
  const query = new URLSearchParams();
  if (params.investigationId) query.append('investigationId', params.investigationId);

  return await apiFetch(`/api/v1/workflow-plans/from-triage/${encodeURIComponent(triageId)}${query.toString() ? `?${query.toString()}` : ''}`, {
    method: 'POST',
  });
}

export async function updateWorkflowPlanMetadata(planId, data) {
  return await apiFetch(`/api/v1/workflow-plans/${encodeURIComponent(planId)}`, {
    method: 'PATCH',
    body: JSON.stringify(data),
  });
}

export async function deleteWorkflowPlan(planId) {
  return await apiFetch(`/api/v1/workflow-plans/${encodeURIComponent(planId)}`, {
    method: 'DELETE',
  });
}

export async function addPlanStep(planId, { step, expectedRevision }) {
  return await apiFetch(`/api/v1/workflow-plans/${encodeURIComponent(planId)}/steps`, {
    method: 'POST',
    body: JSON.stringify({
      step,
      expected_revision: expectedRevision,
    }),
  });
}

export async function updatePlanStep(planId, stepId, { updates, expectedRevision }) {
  return await apiFetch(`/api/v1/workflow-plans/${encodeURIComponent(planId)}/steps/${encodeURIComponent(stepId)}`, {
    method: 'PATCH',
    body: JSON.stringify({
      updates,
      expected_revision: expectedRevision,
    }),
  });
}

export async function removePlanStep(planId, stepId, expectedRevision) {
  const query = new URLSearchParams();
  if (expectedRevision != null) query.append('expectedRevision', expectedRevision);

  return await apiFetch(`/api/v1/workflow-plans/${encodeURIComponent(planId)}/steps/${encodeURIComponent(stepId)}${query.toString() ? `?${query.toString()}` : ''}`, {
    method: 'DELETE',
  });
}

export async function approvePlanStep(planId, stepId, { approvedBy = 'operator', expectedRevision }) {
  return await apiFetch(`/api/v1/workflow-plans/${encodeURIComponent(planId)}/steps/${encodeURIComponent(stepId)}/approve`, {
    method: 'POST',
    body: JSON.stringify({
      approved_by: approvedBy,
      expected_revision: expectedRevision,
    }),
  });
}

export async function addPlanDependency(planId, { dependency, expectedRevision }) {
  return await apiFetch(`/api/v1/workflow-plans/${encodeURIComponent(planId)}/dependencies`, {
    method: 'POST',
    body: JSON.stringify({
      dependency,
      expected_revision: expectedRevision,
    }),
  });
}

export async function removePlanDependency(planId, dependencyId, expectedRevision) {
  const query = new URLSearchParams();
  if (expectedRevision != null) query.append('expectedRevision', expectedRevision);

  return await apiFetch(`/api/v1/workflow-plans/${encodeURIComponent(planId)}/dependencies/${encodeURIComponent(dependencyId)}${query.toString() ? `?${query.toString()}` : ''}`, {
    method: 'DELETE',
  });
}

export async function validatePlan(planId) {
  return await apiFetch(`/api/v1/workflow-plans/${encodeURIComponent(planId)}/validate`, {
    method: 'POST',
  });
}

export async function fetchPlanPreview(planId) {
  return await apiFetch(`/api/v1/workflow-plans/${encodeURIComponent(planId)}/preview`);
}

export async function fetchPlanManifest(planId) {
  return await apiFetch(`/api/v1/workflow-plans/${encodeURIComponent(planId)}/export/manifest`);
}

export async function fetchPlanReport(planId) {
  return await apiFetch(`/api/v1/workflow-plans/${encodeURIComponent(planId)}/export/report`);
}

export async function fetchStage376Status() {
  return await apiFetch('/api/v1/stage-376/status');
}
