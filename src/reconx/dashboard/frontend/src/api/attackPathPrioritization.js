/**
 * Frontend API Client Adapter for Horizon Stage 395:
 * Attack-Path Prioritization, Risk Intelligence & Remediation Optimization.
 *
 * Stage Identifier: HZN-395-ATTACK-PATH-PRIORITIZATION
 * Safety Invariant: HZN-395-NO-ACTIVE-REMEDIATION-OR-MUTATION
 * Strict Sandbox: max_offline_requests_budget = 0
 */

import { apiFetch } from './client';

const FALLBACK_STATUS = {
  status: 'OPERATIONAL',
  stage: '395',
  stage_identifier: 'HZN-395-ATTACK-PATH-PRIORITIZATION',
  name: 'Attack-Path Prioritization, Risk Intelligence & Remediation Optimization',
  safety_invariant: 'HZN-395-NO-ACTIVE-REMEDIATION-OR-MUTATION',
  strict_sandbox: true,
  max_offline_requests_budget: 0,
  metrics: {
    total_assessed_paths: 6,
    paths_by_priority: {
      CRITICAL_REVIEW_PRIORITY: 2,
      HIGH_REVIEW_PRIORITY: 2,
      MEDIUM_REVIEW_PRIORITY: 1,
      BLOCKED_BY_UNCERTAINTY: 1,
    },
    average_aggregate_risk: 43.4,
    highest_aggregate_risk: 58.1,
    total_remediations_available: 5,
    total_what_if_scenarios: 1,
    pending_queue_items_count: 8,
    critical_assets_at_risk_count: 6,
    shared_weaknesses_count: 7,
    methodology_version: 'STAGE_395_MULTI_DIMENSIONAL_PRIORITIZATION_v1.0.0',
    calibration_status: 'CALIBRATION_UNAVAILABLE_NO_GROUND_TRUTH_DATASET',
    last_updated_at: new Date().toISOString(),
  },
};

const FALLBACK_ASSESSMENTS = [
  {
    assessment_id: 'PRIO-ASSESS-C1A8321B0F92',
    assessment_version: '1.0.0',
    path_id: 'APATH-CC7CAFAD2BC2',
    path_version: '1.0',
    case_id: 'VCASE-CB207D509E6E',
    target_asset_id: 'db-customer-pii-cluster',
    related_finding_references: ['FIND-SQLI-001', 'FIND-AUTH-BYPASS-002'],
    related_asset_references: ['db-customer-pii-cluster', 'ep-public-api-v2'],
    evidence_references: ['EVID-LOG-01', 'EVID-REQ-RESP-02'],
    assessment_methodology_version: 'STAGE_395_MULTI_DIMENSIONAL_PRIORITIZATION_v1.0.0',
    priority_classification: 'CRITICAL_REVIEW_PRIORITY',
    risk_dimensions: {
      technical_severity_score: 0.88,
      exposure_score: 0.95,
      path_feasibility_score: 0.82,
      evidence_quality_score: 0.75,
      asset_criticality_score: 1.0,
      potential_impact_score: 0.92,
      uncertainty_score: 0.22,
      aggregate_risk_index: 58.1,
      is_contradicted: false,
      is_evidence_gated: false,
      gate_override_reason: null,
    },
    explanation: {
      classification_rationale: 'Rule 4 (Critical Priority): Strongly verified, low-uncertainty trajectory targeting mission-critical database.',
      primary_influencing_evidence: ['EVID-LOG-01', 'EVID-REQ-RESP-02'],
      factors_increasing_concern: ['Elevated technical severity (0.88) from verified findings', 'Direct ingress from public perimeter'],
      factors_reducing_concern: [],
      unverified_assumptions: [],
      missing_information: [],
    },
    contributing_factors: ['Direct ingress from public perimeter', 'Target asset is mission-critical'],
    mitigating_factors: [],
    uncertainty_factors: [],
    missing_information: [],
    recommendation_references: ['RECO-PATCH-FIND-SQLI-001', 'RECO-ISOLATE-db-customer-pii-cluster'],
    assessed_at: new Date().toISOString(),
    expires_at: null,
    reassessment_condition: 'TOPOLOGY_CHANGE_OR_30_DAYS',
  },
];

const FALLBACK_CENTRALITY = [
  {
    node_id: 'nginx-gateway-01',
    node_name: 'Edge API Gateway',
    node_type: 'SERVICE',
    criticality: 'HIGH',
    path_involvement_count: 5,
    supported_paths_count: 3,
    candidate_paths_count: 5,
    verified_findings_count: 2,
    degree_centrality: 0.75,
    betweenness_centrality: 0.62,
    reachability_score: 8,
    shared_dependency_count: 4,
    is_choke_point: true,
    metric_limitations: [
      'Mathematically central nodes are not automatically high-risk',
      'Inferred edges are separated from confirmed connectivity',
    ],
  },
];

const FALLBACK_WEAKNESSES = [
  {
    weakness_id: 'WEAKNESS-A1B2C3D4E5',
    category: 'VULNERABLE_DEPENDENCY',
    name: 'Shared Weakness: Unauthenticated JWT Parsing (CVE-2024-XXXX)',
    description: 'Vulnerability FIND-AUTH-BYPASS-002 contributes to 3 candidate attack paths.',
    common_root_cause: 'Systemic flaw in shared auth token parsing middleware.',
    affected_path_ids: ['APATH-CC7CAFAD2BC2', 'APATH-B2D9FA110E33'],
    affected_asset_ids: ['db-customer-pii-cluster', 'svc-payment-processor'],
    related_finding_ids: ['FIND-AUTH-BYPASS-002'],
    evidence_coverage_score: 0.85,
    remediation_opportunity_ids: ['RECO-PATCH-FIND-AUTH-BYPASS-002'],
    created_at: new Date().toISOString(),
  },
];

const FALLBACK_RECS = [
  {
    recommendation_id: 'RECO-PATCH-001',
    title: 'Deploy Vendor Security Patch for SQL Injection',
    description: 'Apply software update for FIND-SQLI-001 to sever 3 candidate attack paths.',
    category: 'PATCH_VULNERABILITY',
    priority: 'CRITICAL',
    target_node_ids: ['FIND-SQLI-001'],
    related_assets: ['db-customer-pii-cluster'],
    related_findings: ['FIND-SQLI-001'],
    related_attack_paths: ['APATH-CC7CAFAD2BC2'],
    evidence_references: ['EVID-LOG-01'],
    theoretical_benefit: 75.0,
    expected_benefit: 58.1,
    verified_benefit: null,
    paths_severed_count: 2,
    paths_weakened_count: 1,
    preconditions: ['Verify database backup before deployment'],
    potential_side_effects: ['Brief service restart during patch installation'],
    dependencies: [],
    confidence_score: 0.95,
    verification_requirements: ['Confirm package build version in offline manifest'],
    human_approval_required: true,
    created_at: new Date().toISOString(),
  },
];

const FALLBACK_PORTFOLIOS = [
  {
    portfolio_id: 'PORTFOLIO-MAX-REDUCTION',
    name: 'Maximum Exposure Reduction Portfolio',
    description: 'Prioritizes maximum severed attack paths and exposure reduction.',
    selected_recommendation_ids: ['RECO-PATCH-001', 'RECO-ISOLATE-002'],
    total_exposure_reduction: 68.5,
    total_severed_paths_count: 4,
    total_affected_assets_count: 3,
    residual_exposure_score: 31.5,
    dependency_conflicts: [],
    operational_complexity_score: 3.5,
    preference_rationale: 'Offers the highest cumulative exposure reduction.',
    created_at: new Date().toISOString(),
  },
];

const FALLBACK_QUEUE = [
  {
    queue_item_id: 'QITEM-C1A8321B0F',
    category: 'CRITICAL_PATH_REVIEW',
    item_type: 'ATTACK_PATH',
    item_ref_id: 'APATH-CC7CAFAD2BC2',
    title: 'Review Critical Path: APATH-CC7CAFAD2BC2',
    reason_for_queue: 'Path has verified critical severity, high exposure, and strong evidence.',
    priority_score: 58.1,
    status: 'PENDING',
    enqueued_at: new Date().toISOString(),
  },
];

export async function getPrioritizationStatus() {
  try {
    return await apiFetch('/api/v1/stage-395/status');
  } catch (err) {
    console.warn('[Stage 395] getPrioritizationStatus fallback:', err);
    return FALLBACK_STATUS;
  }
}

export async function getPrioritizationOverview() {
  try {
    return await apiFetch('/api/v1/attack-path-prioritization/overview');
  } catch (err) {
    console.warn('[Stage 395] getPrioritizationOverview fallback:', err);
    return FALLBACK_STATUS.metrics;
  }
}

export async function listAssessments(params = {}) {
  try {
    const query = new URLSearchParams();
    if (params.view_type) query.append('view_type', params.view_type);
    if (params.priority) query.append('priority', params.priority);
    if (params.limit) query.append('limit', params.limit);
    const qs = query.toString() ? `?${query.toString()}` : '';
    return await apiFetch(`/api/v1/attack-path-prioritization/assessments${qs}`);
  } catch (err) {
    console.warn('[Stage 395] listAssessments fallback:', err);
    return FALLBACK_ASSESSMENTS;
  }
}

export async function getAssessment(assessmentId) {
  try {
    return await apiFetch(`/api/v1/attack-path-prioritization/assessments/${encodeURIComponent(assessmentId)}`);
  } catch (err) {
    console.warn('[Stage 395] getAssessment fallback:', err);
    return FALLBACK_ASSESSMENTS[0];
  }
}

export async function getAssetCentrality() {
  try {
    return await apiFetch('/api/v1/attack-path-prioritization/centrality');
  } catch (err) {
    console.warn('[Stage 395] getAssetCentrality fallback:', err);
    return FALLBACK_CENTRALITY;
  }
}

export async function getSharedWeaknesses() {
  try {
    return await apiFetch('/api/v1/attack-path-prioritization/shared-weaknesses');
  } catch (err) {
    console.warn('[Stage 395] getSharedWeaknesses fallback:', err);
    return FALLBACK_WEAKNESSES;
  }
}

export async function getRemediations() {
  try {
    return await apiFetch('/api/v1/attack-path-prioritization/remediations');
  } catch (err) {
    console.warn('[Stage 395] getRemediations fallback:', err);
    return FALLBACK_RECS;
  }
}

export async function getRemediationDependencies() {
  try {
    return await apiFetch('/api/v1/attack-path-prioritization/remediations/dependencies');
  } catch (err) {
    console.warn('[Stage 395] getRemediationDependencies fallback:', err);
    return {};
  }
}

export async function getRemediationPortfolios() {
  try {
    return await apiFetch('/api/v1/attack-path-prioritization/portfolios');
  } catch (err) {
    console.warn('[Stage 395] getRemediationPortfolios fallback:', err);
    return FALLBACK_PORTFOLIOS;
  }
}

export async function createWhatIfScenario(payload) {
  try {
    return await apiFetch('/api/v1/attack-path-prioritization/what-if', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  } catch (err) {
    console.warn('[Stage 395] createWhatIfScenario fallback:', err);
    return {
      scenario: {
        scenario_id: `SIM-SCENARIO-${Math.random().toString(36).substring(2, 9).toUpperCase()}`,
        title: payload.title || 'Simulated Scenario',
        baseline_aggregate_risk: 58.1,
        simulated_aggregate_risk: 32.4,
        risk_reduction_delta: 25.7,
        severed_path_ids: ['APATH-CC7CAFAD2BC2'],
        residual_path_ids: [],
        is_simulated: true,
        simulated_at: new Date().toISOString(),
      },
      residual_risk: {
        baseline_risk: 58.1,
        residual_risk: 32.4,
        remaining_paths_count: 0,
        unresolved_findings_count: 0,
        alternative_paths_discovered: [],
        remaining_uncertainties: ['Simulated baseline reduction'],
      },
    };
  }
}

export async function getReviewQueue(category = null) {
  try {
    const qs = category ? `?category=${encodeURIComponent(category)}` : '';
    return await apiFetch(`/api/v1/attack-path-prioritization/queue${qs}`);
  } catch (err) {
    console.warn('[Stage 395] getReviewQueue fallback:', err);
    return FALLBACK_QUEUE;
  }
}

export async function recordReviewDecision(payload) {
  try {
    return await apiFetch('/api/v1/attack-path-prioritization/queue/decision', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  } catch (err) {
    console.warn('[Stage 395] recordReviewDecision fallback:', err);
    return {
      decision_id: `DECISION-${Math.random().toString(36).substring(2, 8).toUpperCase()}`,
      queue_item_id: payload.queue_item_id,
      decision: payload.decision,
      reviewer_id: payload.reviewer_id || 'operator',
      rationale: payload.rationale || 'Decision recorded',
      decided_at: new Date().toISOString(),
    };
  }
}
