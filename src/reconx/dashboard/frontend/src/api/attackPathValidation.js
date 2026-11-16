/**
 * Frontend API Client Adapter for Horizon Stage 394:
 * Attack-Path Validation, Evidence Verification & Exploitability Confidence.
 *
 * Stage Identifier: HZN-394-ATTACK-PATH-VALIDATION
 * Safety Invariant: HZN-394-NO-IMPLICIT-EXECUTION-PATH-VALIDATION
 * Strict Sandbox: max_offline_requests_budget = 0
 */

import { apiFetch } from './client';

const FALLBACK_STATUS = {
  status: 'OPERATIONAL',
  stage: '394',
  stage_identifier: 'HZN-394-ATTACK-PATH-VALIDATION',
  name: 'Attack-Path Validation, Evidence Verification & Exploitability Confidence',
  safety_invariant: 'HZN-394-NO-IMPLICIT-EXECUTION-PATH-VALIDATION',
  strict_sandbox: true,
  max_offline_requests_budget: 0,
  metrics: {
    total_cases: 3,
    cases_by_status: {
      READY_FOR_REVIEW: 3,
    },
    total_assumptions_count: 35,
    verified_assumptions_count: 0,
    pending_evidence_requirements_count: 0,
    revalidation_recommendations_count: 0,
    average_confidence_score: 0.58,
    highest_confidence_score: 0.60,
    last_updated_at: new Date().toISOString(),
  },
};

const FALLBACK_CASES = [
  {
    case_id: 'VCASE-CB207D509E6E',
    path_id: 'APATH-CC7CAFAD2BC2',
    path_version: '1.0',
    path_hash: '5522f7ca286dbb602405ba1b9e68ac0d',
    target_id: 'db-customer-pii-cluster',
    scope_boundary: ['ep-public-api-v2', 'db-customer-pii-cluster'],
    validation_objective: 'Independent evidence validation of candidate API trajectory',
    status: 'READY_FOR_REVIEW',
    assumptions: [
      {
        assumption_id: 'ASSUMP-01',
        category: 'SOURCE_ASSET_EXISTS',
        statement: "Source entry entity 'ep-public-api-v2' exists and is reachable within authorized research scope.",
        evidence_status: 'PARTIALLY_SUPPORTED',
        confidence: 0.85,
        required_evidence_type: 'ASSET_IDENTITY',
      },
      {
        assumption_id: 'ASSUMP-02',
        category: 'VULNERABILITY_AFFECTS_COMPONENT',
        statement: "Finding 'vuln-auth-bypass-01' accurately targets the active software component version.",
        evidence_status: 'PARTIALLY_SUPPORTED',
        confidence: 0.90,
        required_evidence_type: 'VULNERABILITY_CONFIRMATION',
      },
    ],
    prerequisites: [
      {
        prerequisite_id: 'PREREQ-01',
        name: 'Network Ingress Accessibility',
        category: 'NETWORK_EXPOSURE',
        state: 'VERIFIED_PRESENT',
      },
      {
        prerequisite_id: 'PREREQ-02',
        name: 'Vulnerable Software Version',
        category: 'SOFTWARE_VERSION',
        state: 'PARTIALLY_SUPPORTED',
      },
    ],
    confidence_assessment: {
      overall_confidence: 0.60,
      relationship_confidence: 0.85,
      evidence_quality: 0.75,
      prerequisite_completeness: 0.50,
      temporal_freshness: 0.90,
      feasibility_factor: 0.80,
      validation_coverage: 0.65,
      is_capped: false,
    },
    competing_explanations: [
      {
        explanation_id: 'ALT-EXP-01',
        hypothesis_text: 'Active WAF inspection rules drop exploit patterns before reaching backend microservice.',
        plausibility_score: 0.65,
        current_status: 'PLAUSIBLE',
      },
    ],
    audit_history: [
      {
        audit_id: 'AUDIT-01',
        action: 'CASE_CREATED',
        to_status: 'DRAFT',
        performed_by: 'system',
        timestamp: new Date().toISOString(),
      },
    ],
  },
];

export async function getStage394Status() {
  try {
    return await apiFetch('/api/v1/stage-394/status');
  } catch (err) {
    console.warn('Failed to fetch Stage 394 status, using fallback:', err);
    return FALLBACK_STATUS;
  }
}

export async function getValidationOverview() {
  try {
    return await apiFetch('/api/v1/attack-path-validation/overview');
  } catch (err) {
    console.warn('Failed to fetch validation overview, using fallback:', err);
    return FALLBACK_STATUS.metrics;
  }
}

export async function listValidationCases(filters = {}) {
  try {
    const query = new URLSearchParams();
    if (filters.status) query.append('status', filters.status);
    if (filters.path_id) query.append('path_id', filters.path_id);
    if (filters.min_confidence) query.append('min_confidence', filters.min_confidence);
    const qs = query.toString();
    return await apiFetch(`/api/v1/attack-path-validation/cases${qs ? `?${qs}` : ''}`);
  } catch (err) {
    console.warn('Failed to list validation cases, using fallback:', err);
    return FALLBACK_CASES;
  }
}

export async function getValidationCaseDetail(caseId) {
  try {
    return await apiFetch(`/api/v1/attack-path-validation/cases/${caseId}`);
  } catch (err) {
    console.warn(`Failed to fetch validation case ${caseId}, using fallback:`, err);
    return FALLBACK_CASES.find((c) => c.case_id === caseId) || FALLBACK_CASES[0];
  }
}

export async function runCaseAssessment(caseId) {
  try {
    return await apiFetch(`/api/v1/attack-path-validation/cases/${caseId}/assess`, {
      method: 'POST',
    });
  } catch (err) {
    console.warn(`Failed to run assessment on case ${caseId}:`, err);
    return FALLBACK_CASES[0];
  }
}

export async function transitionCaseStatus(caseId, targetStatus, operatorId = 'operator', rationale = '') {
  try {
    return await apiFetch(`/api/v1/attack-path-validation/cases/${caseId}/transition`, {
      method: 'POST',
      body: JSON.stringify({
        target_status: targetStatus,
        operator_id: operatorId,
        rationale: rationale,
      }),
    });
  } catch (err) {
    console.error(`Failed to transition case ${caseId}:`, err);
    throw err;
  }
}

export async function simulateValidationPlan(caseId) {
  try {
    return await apiFetch(`/api/v1/attack-path-validation/cases/${caseId}/simulate`, {
      method: 'POST',
    });
  } catch (err) {
    console.warn(`Failed to simulate plan for case ${caseId}:`, err);
    return {
      simulation_mode: 'STRICT_OFFLINE_SANDBOX',
      simulation_verdict: 'SIMULATION_FALLBACK',
      simulated_supported_steps: 1,
      total_steps: 2,
      max_requests_emitted: 0,
    };
  }
}

export async function authorizeValidationCase(caseId, approverIdentity) {
  try {
    return await apiFetch(`/api/v1/attack-path-validation/cases/${caseId}/authorize`, {
      method: 'POST',
      body: JSON.stringify({
        approver_identity: approverIdentity,
      }),
    });
  } catch (err) {
    console.error(`Failed to authorize case ${caseId}:`, err);
    throw err;
  }
}

export async function listRevalidations() {
  try {
    return await apiFetch('/api/v1/attack-path-validation/revalidations');
  } catch (err) {
    console.warn('Failed to fetch revalidations, using fallback:', err);
    return [];
  }
}
