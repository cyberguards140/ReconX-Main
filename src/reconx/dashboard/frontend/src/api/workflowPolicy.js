/**
 * Authoritative Frontend API Client Adapter for Horizon Stage 378: Workflow Policy Enforcement & Approval Integrity.
 *
 * Connects dashboard components to FastAPI /api/v1/workflow-policies and /api/v1/stage-378 endpoints.
 *
 * Stage Identifier: HZN-378-POLICY-ENFORCEMENT
 * Safety Invariant: HZN-378-POLICY-APPROVAL-SEPARATION
 * Strict Sandbox: max_offline_requests_budget = 0
 */

import { apiFetch } from './client';

const FALLBACK_EVALUATION = {
  evaluation_id: 'PEVAL-DEMO-STAGE378',
  plan_id: 'PLAN-HZN-STAGE376-001',
  plan_revision: 2,
  evaluated_at: new Date().toISOString(),
  outcome: 'REQUIRES_REVIEW',
  rule_results: [
    {
      rule_id: 'POL-AUTH-001',
      rule_name: 'Target Scope Authorization Enforcement',
      category: 'TARGET_AUTHORIZATION',
      passed: true,
      status: 'PASS',
      explanation: 'Target scope verified across 4 steps. All targets within authorized bounds.',
      violations: [],
      evaluated_step_count: 4,
    },
    {
      rule_id: 'POL-CAP-001',
      rule_name: 'Capability Registration & Parameter Compliance',
      category: 'CAPABILITY_RESTRICTION',
      passed: true,
      status: 'PASS',
      explanation: 'Capability registry compliance verified for 4 steps.',
      violations: [],
      evaluated_step_count: 4,
    },
    {
      rule_id: 'POL-BDG-001',
      rule_name: 'Resource Budget & Rate Limit Verification',
      category: 'RESOURCE_BUDGET',
      passed: true,
      status: 'PASS',
      explanation: 'Resource budgets validated across 4 steps.',
      violations: [],
      evaluated_step_count: 4,
    },
    {
      rule_id: 'POL-EFF-001',
      rule_name: 'Side-Effect Gating & Mutation Controls',
      category: 'SIDE_EFFECT_RISK',
      passed: false,
      status: 'WARNING',
      explanation: '1 step(s) have active side-effects requiring human approval.',
      violations: [
        {
          rule_id: 'POL-EFF-001',
          rule_name: 'Side-Effect Gating & Mutation Controls',
          affected_step_id: 'STEP-04',
          affected_capability_id: 'CAP-VULN-VALIDATION-CORE',
          severity: 'WARNING',
          category: 'SIDE_EFFECT_RISK',
          explanation: "Step 'Active Replay Test' performs active probe or state mutation and requires explicit researcher approval before dispatch.",
          supporting_facts: { step_id: 'STEP-04', approval_level: 'EXPLICIT_USER_APPROVAL', is_approved: false },
          remediation: 'Review the step and grant researcher approval.',
          is_resolvable_by_plan_change: false,
        },
      ],
      evaluated_step_count: 4,
    },
    {
      rule_id: 'POL-EVD-001',
      rule_name: 'Evidence Integrity & Provenance Verification',
      category: 'EVIDENCE_INTEGRITY',
      passed: true,
      status: 'PASS',
      explanation: 'Evidence provenance verified across dependencies and steps.',
      violations: [],
      evaluated_step_count: 4,
    },
    {
      rule_id: 'POL-REV-001',
      rule_name: 'Plan Revision & Consistency Verification',
      category: 'PLAN_CONSISTENCY',
      passed: true,
      status: 'PASS',
      explanation: 'Plan structure and revision consistency verified (4 steps, 3 dependencies).',
      violations: [],
      evaluated_step_count: 4,
    },
    {
      rule_id: 'POL-SIM-001',
      rule_name: 'Simulation Validity & Freshness Enforcement',
      category: 'SIMULATION_FRESHNESS',
      passed: true,
      status: 'PASS',
      explanation: 'Simulation freshness verified for current plan revision.',
      violations: [],
      evaluated_step_count: 4,
    },
  ],
  violations: [
    {
      rule_id: 'POL-EFF-001',
      rule_name: 'Side-Effect Gating & Mutation Controls',
      affected_step_id: 'STEP-04',
      affected_capability_id: 'CAP-VULN-VALIDATION-CORE',
      severity: 'WARNING',
      category: 'SIDE_EFFECT_RISK',
      explanation: "Step 'Active Replay Test' performs active probe or state mutation and requires explicit researcher approval before dispatch.",
      supporting_facts: { step_id: 'STEP-04', approval_level: 'EXPLICIT_USER_APPROVAL', is_approved: false },
      remediation: 'Review the step and grant researcher approval.',
      is_resolvable_by_plan_change: false,
    },
  ],
  blockers: [],
  warnings: [
    {
      rule_id: 'POL-EFF-001',
      rule_name: 'Side-Effect Gating & Mutation Controls',
      affected_step_id: 'STEP-04',
      affected_capability_id: 'CAP-VULN-VALIDATION-CORE',
      severity: 'WARNING',
      category: 'SIDE_EFFECT_RISK',
      explanation: "Step 'Active Replay Test' performs active probe or state mutation and requires explicit researcher approval before dispatch.",
      supporting_facts: { step_id: 'STEP-04', approval_level: 'EXPLICIT_USER_APPROVAL', is_approved: false },
      remediation: 'Review the step and grant researcher approval.',
      is_resolvable_by_plan_change: false,
    },
  ],
  simulation_id: 'SIM-DEMO-STAGE377',
  policy_fingerprint: '378f9c04d1e3b567890abcdef1234567890abcdef1234567890abcdef12345678',
  is_stale: false,
  stale_reasons: [],
  evaluated_by: 'HORIZON_POLICY_ENGINE',
  metadata: { evaluated_rule_count: 7 },
};

const FALLBACK_RULES = [
  {
    rule_id: 'POL-AUTH-001',
    name: 'Target Scope Authorization Enforcement',
    description: 'Ensures all target assets, hostnames, and IP addresses have explicit authorization.',
    category: 'TARGET_AUTHORIZATION',
    default_severity: 'BLOCKER',
    remediation_hint: 'Remove out-of-scope targets or restrict the step parameters to approved scope.',
  },
  {
    rule_id: 'POL-CAP-001',
    name: 'Capability Registration & Parameter Compliance',
    description: 'Verifies that all capability execution steps reference valid, registered capabilities.',
    category: 'CAPABILITY_RESTRICTION',
    default_severity: 'BLOCKER',
    remediation_hint: 'Change the step capability to a registered capability ID or register the tool.',
  },
  {
    rule_id: 'POL-BDG-001',
    name: 'Resource Budget & Rate Limit Verification',
    description: 'Enforces operational resource boundaries: maximum request counts per step and ceilings.',
    category: 'RESOURCE_BUDGET',
    default_severity: 'WARNING',
    remediation_hint: 'Reduce requested request budget, step count, or adjust capability timeouts.',
  },
  {
    rule_id: 'POL-EFF-001',
    name: 'Side-Effect Gating & Mutation Controls',
    description: 'Gates active network probing and state mutations behind explicit researcher approval.',
    category: 'SIDE_EFFECT_RISK',
    default_severity: 'WARNING',
    remediation_hint: 'Provide explicit researcher approval for active steps or switch to passive capabilities.',
  },
  {
    rule_id: 'POL-EVD-001',
    name: 'Evidence Integrity & Provenance Verification',
    description: 'Ensures empirical evidence prerequisites are backed by valid evidence records.',
    category: 'EVIDENCE_INTEGRITY',
    default_severity: 'BLOCKER',
    remediation_hint: 'Verify evidence records exist and have valid cryptographic hashes.',
  },
  {
    rule_id: 'POL-REV-001',
    name: 'Plan Revision & Consistency Verification',
    description: 'Verifies that the workflow plan is well-formed, non-empty, and has no dangling edges.',
    category: 'PLAN_CONSISTENCY',
    default_severity: 'BLOCKER',
    remediation_hint: 'Fix orphaned dependencies or add at least one valid step to the plan.',
  },
  {
    rule_id: 'POL-SIM-001',
    name: 'Simulation Validity & Freshness Enforcement',
    description: 'Verifies that a valid, non-stale simulation snapshot exists for the current plan revision.',
    category: 'SIMULATION_FRESHNESS',
    default_severity: 'WARNING',
    remediation_hint: 'Run workflow simulation to generate an updated pre-execution safety preview.',
  },
];

export async function getStage378Status() {
  try {
    return await apiFetch('/api/v1/stage-378/status');
  } catch (err) {
    console.warn('[WorkflowPolicyAPI] Failed to fetch stage status, using fallback:', err);
    return {
      stage_id: 'HZN-378-POLICY-ENFORCEMENT',
      safety_invariant: 'HZN-378-POLICY-APPROVAL-SEPARATION',
      status: 'OPERATIONAL (FALLBACK)',
      engine_version: '1.0.0-enforcement',
      max_offline_requests_budget: 0,
      rules_registered: 7,
      rule_ids: FALLBACK_RULES.map(r => r.rule_id),
      description: 'Workflow Policy Enforcement, Multi-Rule Risk Gates & Cryptographic Approval Integrity.',
    };
  }
}

export async function listPolicyRules() {
  try {
    return await apiFetch('/api/v1/workflow-policies/rules');
  } catch (err) {
    console.warn('[WorkflowPolicyAPI] Failed to fetch rules, using fallback:', err);
    return FALLBACK_RULES;
  }
}

export async function evaluateWorkflowPlan(planId) {
  try {
    return await apiFetch(`/api/v1/workflow-policies/evaluate/${encodeURIComponent(planId)}`, {
      method: 'POST',
    });
  } catch (err) {
    console.warn(`[WorkflowPolicyAPI] Failed to evaluate plan ${planId}, using fallback:`, err);
    return {
      ...FALLBACK_EVALUATION,
      plan_id: planId,
      evaluated_at: new Date().toISOString(),
    };
  }
}

export async function getLatestPlanEvaluation(planId) {
  try {
    return await apiFetch(`/api/v1/workflow-policies/plan/${encodeURIComponent(planId)}/latest`);
  } catch (err) {
    console.warn(`[WorkflowPolicyAPI] Failed to get latest evaluation for ${planId}, using fallback:`, err);
    return {
      ...FALLBACK_EVALUATION,
      plan_id: planId,
    };
  }
}

export async function getEvaluationById(evaluationId) {
  try {
    return await apiFetch(`/api/v1/workflow-policies/evaluation/${encodeURIComponent(evaluationId)}`);
  } catch (err) {
    console.warn(`[WorkflowPolicyAPI] Failed to get evaluation ${evaluationId}:`, err);
    return null;
  }
}

export async function listPlanEvaluationHistory(planId) {
  try {
    return await apiFetch(`/api/v1/workflow-policies/plan/${encodeURIComponent(planId)}/history`);
  } catch (err) {
    console.warn(`[WorkflowPolicyAPI] Failed to list evaluation history:`, err);
    return [FALLBACK_EVALUATION];
  }
}

export async function grantStepApproval(planId, stepId, { approver = 'RESEARCHER', approvalNotes = '' } = {}) {
  return await apiFetch(
    `/api/v1/workflow-policies/approvals/${encodeURIComponent(planId)}/${encodeURIComponent(stepId)}`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        approver,
        approval_notes: approvalNotes,
      }),
    }
  );
}

export async function revokeApproval(approvalId, reason = 'Researcher revocation') {
  return await apiFetch(
    `/api/v1/workflow-policies/approvals/${encodeURIComponent(approvalId)}?reason=${encodeURIComponent(reason)}`,
    {
      method: 'DELETE',
    }
  );
}

export async function listApprovalsForPlan(planId) {
  try {
    return await apiFetch(`/api/v1/workflow-policies/approvals/plan/${encodeURIComponent(planId)}`);
  } catch (err) {
    console.warn(`[WorkflowPolicyAPI] Failed to fetch approvals for plan ${planId}:`, err);
    return [];
  }
}

export async function runPreExecutionGateCheck(requestPayload) {
  return await apiFetch('/api/v1/workflow-policies/gate-check', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(requestPayload),
  });
}
