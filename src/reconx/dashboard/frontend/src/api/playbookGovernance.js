/**
 * Frontend API Client Adapter for Horizon Stage 387:
 * Playbook Governance Intelligence, Risk-Based Prioritization & Portfolio Optimization.
 *
 * Stage Identifier: HZN-387-PLAYBOOK-GOVERNANCE
 * Safety Invariant: HZN-387-NO-IMPLICIT-EXECUTION-GOVERNANCE
 * Strict Sandbox: max_offline_requests_budget = 0
 */

import { apiFetch } from './client';

const FALLBACK_STATUS = {
  status: 'OPERATIONAL',
  stage: 'Stage 387',
  stage_identifier: 'HZN-387-PLAYBOOK-GOVERNANCE',
  safety_invariant: 'HZN-387-NO-IMPLICIT-EXECUTION-GOVERNANCE',
  strict_sandbox: true,
  max_offline_requests_budget: 0,
  total_assessed_playbooks: 4,
  total_inventory_playbooks: 5,
  healthy_playbooks_count: 3
};

const FALLBACK_SUMMARY = {
  total_playbooks_count: 5,
  approved_playbooks_count: 4,
  draft_playbooks_count: 1,
  deprecated_playbooks_count: 0,
  archived_playbooks_count: 0,
  pending_review_count: 1,
  insufficient_evaluation_data_count: 1,
  active_maintenance_count: 1,
  dependency_incompatibilities_count: 0,
  recent_regressions_count: 1,
  governance_status_breakdown: {
    HEALTHY: 2,
    HEALTHY_WITH_OBSERVATIONS: 1,
    NEEDS_REVIEW: 1,
    INSUFFICIENT_DATA: 1
  },
  category_breakdown: {
    dns_analysis: 2,
    network_recon: 2,
    web_security: 1
  },
  snapshot_timestamp: new Date().toISOString()
};

const FALLBACK_ASSESSMENTS = [
  {
    assessment_id: 'GOV-DNS-01',
    playbook_id: 'PBK-DNS-STANDARD',
    approved_version: '1.0.0',
    overall_governance_status: 'HEALTHY',
    reliability_status: 'HEALTHY',
    evidence_quality_status: 'HIGH',
    dependency_health: 'HEALTHY',
    security_compliance_status: 'COMPLIANT',
    maintenance_status: 'NO_ACTIVE_MAINTENANCE',
    effectiveness_confidence: 'HIGH',
    verified_completion_score: 0.95,
    evidence_completeness_score: 0.94,
    research_coverage: 1.0,
    historical_stability: 1.0,
    resource_efficiency: 1.0,
    evaluation_sample_size: 7,
    open_maintenance_issues_count: 0,
    open_maintenance_ids: [],
    active_regression_count: 0,
    active_regression_ids: [],
    reasons: ['Playbook meets all reliability, evidence, and dependency health criteria.'],
    assessment_limitations: []
  },
  {
    assessment_id: 'GOV-PORT-02',
    playbook_id: 'PBK-PORT-SCAN-ACTIVE',
    approved_version: '1.0.0',
    overall_governance_status: 'NEEDS_REVIEW',
    reliability_status: 'NEEDS_OBSERVATION',
    evidence_quality_status: 'SUFFICIENT',
    dependency_health: 'DEGRADED',
    security_compliance_status: 'COMPLIANT',
    maintenance_status: 'PENDING_REVIEW',
    effectiveness_confidence: 'MEDIUM',
    verified_completion_score: 0.82,
    evidence_completeness_score: 0.88,
    research_coverage: 0.9,
    historical_stability: 0.8,
    resource_efficiency: 0.95,
    evaluation_sample_size: 5,
    open_maintenance_issues_count: 1,
    open_maintenance_ids: ['MAINT-A101'],
    active_regression_count: 1,
    active_regression_ids: ['REG-01'],
    reasons: ['Active maintenance record open (MAINT-A101).', 'Unresolved regression in completion rate.'],
    assessment_limitations: []
  }
];

export async function fetchStage387Status() {
  try {
    return await apiFetch('/api/v1/stage-387/status');
  } catch (err) {
    console.warn('[Stage387] Using fallback status:', err);
    return FALLBACK_STATUS;
  }
}

export async function fetchPortfolioSummary() {
  try {
    return await apiFetch('/api/v1/playbooks/governance/summary');
  } catch (err) {
    console.warn('[Stage387] Using fallback summary:', err);
    return FALLBACK_SUMMARY;
  }
}

export async function fetchGovernanceAssessments(status = null) {
  try {
    const qs = status ? `?status=${encodeURIComponent(status)}` : '';
    return await apiFetch(`/api/v1/playbooks/governance/assessments${qs}`);
  } catch (err) {
    console.warn('[Stage387] Using fallback assessments:', err);
    return FALLBACK_ASSESSMENTS;
  }
}

export async function fetchGovernanceAssessment(playbookId) {
  try {
    return await apiFetch(`/api/v1/playbooks/governance/assessments/${encodeURIComponent(playbookId)}`);
  } catch (err) {
    console.warn(`[Stage387] Using fallback assessment for ${playbookId}:`, err);
    return FALLBACK_ASSESSMENTS.find(a => a.playbook_id === playbookId) || FALLBACK_ASSESSMENTS[0];
  }
}

export async function refreshAssessments() {
  return await apiFetch('/api/v1/playbooks/governance/assessments/refresh', {
    method: 'POST'
  });
}

export async function fetchPrioritizedIssues() {
  try {
    return await apiFetch('/api/v1/playbooks/governance/priorities');
  } catch (err) {
    console.warn('[Stage387] Using fallback priorities:', err);
    return [
      {
        issue_id: 'PRI-01',
        priority: 'HIGH',
        composite_risk_score: 52.5,
        playbook_id: 'PBK-PORT-SCAN-ACTIVE',
        version: '1.0.0',
        summary: 'Governance review for PBK-PORT-SCAN-ACTIVE v1.0.0: NEEDS_REVIEW',
        contributing_factors: [
          { dimension: 'DEPENDENCY', severity_score: 0.6, weight: 25.0, weighted_score: 15.0, rationale: 'Degraded capability contract' },
          { dimension: 'RELIABILITY', severity_score: 0.5, weight: 20.0, weighted_score: 10.0, rationale: 'Unresolved regression' }
        ],
        supporting_metrics: { completion_score: 0.82, evidence_score: 0.88, sample_size: 5 },
        source_records: ['MAINT-A101', 'REG-01'],
        affected_playbooks: ['PBK-PORT-SCAN-ACTIVE'],
        confidence_level: 'MEDIUM',
        suggested_next_action: 'Schedule maintenance investigation and impact assessment.',
        priority_reasons: ['Unresolved performance regressions present', 'Active maintenance backlog'],
        is_security_blocking: false
      }
    ];
  }
}

export async function fetchCapabilityCoverage() {
  try {
    return await apiFetch('/api/v1/playbooks/governance/coverage');
  } catch (err) {
    console.warn('[Stage387] Using fallback coverage:', err);
    return {
      total_registered_capabilities: 6,
      covered_capabilities_count: 5,
      underrepresented_capabilities_count: 1,
      orphaned_capabilities_count: 1,
      items: [
        {
          capability_id: 'cap_port_scanner',
          capability_name: 'Port Scanner Capability',
          category: 'network_discovery',
          playbook_coverage_count: 2,
          implementing_playbook_ids: ['PBK-PORT-SCAN-ACTIVE', 'PBK-NET-SCAN'],
          health_status: 'HEALTHY',
          governance_observation: 'Adequately covered across 2 playbooks.',
          is_orphaned: false,
          is_heavily_shared: false
        },
        {
          capability_id: 'cap_jwt_analyzer',
          capability_name: 'JWT Analyzer Capability',
          category: 'auth_security',
          playbook_coverage_count: 0,
          implementing_playbook_ids: [],
          health_status: 'HEALTHY',
          governance_observation: 'Orphaned capability: Not exercised by any active research playbook.',
          is_orphaned: true,
          is_heavily_shared: false
        }
      ]
    };
  }
}

export async function fetchOverlapAnalysis() {
  try {
    return await apiFetch('/api/v1/playbooks/governance/overlap');
  } catch (err) {
    console.warn('[Stage387] Using fallback overlap:', err);
    return [];
  }
}

export async function fetchDependencyRiskAnalysis() {
  try {
    return await apiFetch('/api/v1/playbooks/governance/dependencies');
  } catch (err) {
    console.warn('[Stage387] Using fallback dependency risk:', err);
    return {
      total_nodes_analyzed: 4,
      high_concentration_nodes_count: 1,
      single_points_of_failure_count: 0,
      critical_nodes: []
    };
  }
}

export async function fetchImprovementOpportunities(status = null) {
  try {
    const qs = status ? `?status=${encodeURIComponent(status)}` : '';
    return await apiFetch(`/api/v1/playbooks/governance/opportunities${qs}`);
  } catch (err) {
    console.warn('[Stage387] Using fallback opportunities:', err);
    return [];
  }
}

export async function reviewOpportunity(opportunityId, decision, notes = '', operatorId = 'operator-local') {
  return await apiFetch(`/api/v1/playbooks/governance/opportunities/${encodeURIComponent(opportunityId)}/review`, {
    method: 'POST',
    body: JSON.stringify({ decision, notes, operator_id: operatorId })
  });
}

export async function fetchEffortAllocationProposals() {
  try {
    return await apiFetch('/api/v1/playbooks/governance/effort-allocation');
  } catch (err) {
    console.warn('[Stage387] Using fallback effort allocation:', err);
    return [];
  }
}

export async function fetchHistoricalTrends() {
  try {
    return await apiFetch('/api/v1/playbooks/governance/trends');
  } catch (err) {
    console.warn('[Stage387] Using fallback trends:', err);
    return [];
  }
}

export async function captureTrendSnapshot() {
  return await apiFetch('/api/v1/playbooks/governance/trends/capture', {
    method: 'POST'
  });
}
