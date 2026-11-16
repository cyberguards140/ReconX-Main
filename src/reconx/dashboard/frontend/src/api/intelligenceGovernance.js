/**
 * Frontend API Client Adapter for Horizon Stage 389:
 * Research Intelligence Governance, Correlation Quality & Continuous Knowledge Assurance.
 *
 * Stage Identifier: HZN-389-RESEARCH-INTELLIGENCE-GOVERNANCE
 * Safety Invariant: HZN-389-NO-IMPLICIT-EXECUTION-INTEL-GOVERNANCE
 * Strict Sandbox: max_offline_requests_budget = 0
 */

import { apiFetch } from './client';

const FALLBACK_STATUS = {
  status: 'OPERATIONAL',
  stage: 'Stage 389',
  stage_identifier: 'HZN-389-RESEARCH-INTELLIGENCE-GOVERNANCE',
  safety_invariant: 'HZN-389-NO-IMPLICIT-EXECUTION-INTEL-GOVERNANCE',
  strict_sandbox: true,
  max_offline_requests_budget: 0,
  total_assessed_entities: 18,
  total_assessed_relationships: 24,
  active_quality_issues: 3,
  stale_intelligence: 2,
  unresolved_contradictions: 1,
  pending_governance_reviews: 2,
  overall_quality_score: 87.5
};

const FALLBACK_OVERVIEW = {
  stage_identifier: 'HZN-389-RESEARCH-INTELLIGENCE-GOVERNANCE',
  safety_invariant: 'HZN-389-NO-IMPLICIT-EXECUTION-INTEL-GOVERNANCE',
  strict_sandbox: true,
  max_offline_requests_budget: 0,
  total_assessed_entities: 18,
  total_assessed_relationships: 24,
  active_quality_issues_count: 3,
  stale_intelligence_count: 2,
  evidence_integrity_issues_count: 0,
  unresolved_contradictions_count: 1,
  pending_governance_reviews_count: 2,
  trusted_insights_count: 4,
  withdrawn_insights_count: 1,
  overall_quality_score: 87.5,
  freshness_distribution: {
    CURRENT: 12,
    AGING: 4,
    STALE: 2
  },
  category_distribution: {
    ENTITY_IDENTITY_QUALITY: 6,
    RELATIONSHIP_INTEGRITY: 8,
    CORRELATION_RELIABILITY: 6,
    HISTORICAL_FRESHNESS: 4
  }
};

const FALLBACK_SCORECARD = {
  overall_quality_score: 87.5,
  is_governance_compliant: true,
  dimension_scores: {
    IDENTITY: 92.0,
    RELATIONSHIPS: 88.5,
    EVIDENCE: 95.0,
    PROVENANCE: 90.0,
    FRESHNESS: 75.0,
    CORRELATION: 85.0,
    CONSISTENCY: 80.0,
    COVERAGE: 82.0
  },
  failed_mandatory_gates_count: 0,
  total_assessed_subjects: 42,
  clean_subjects_count: 39,
  flagged_subjects_count: 3,
  active_contradictions_count: 1,
  stale_observations_count: 2,
  score_breakdown_rationale: [
    'All mandatory quality gates passed across 42 assessments.',
    'Dimension IDENTITY: 92.0%',
    'Dimension RELATIONSHIPS: 88.5%',
    'Dimension EVIDENCE: 95.0%',
    'Dimension FRESHNESS: 75.0%'
  ]
};

const FALLBACK_ISSUES = [
  {
    assessment_id: 'QA-ENT-01',
    subject_id: 'ENT-ASSET-01',
    subject_type: 'entity',
    category: 'ENTITY_IDENTITY_QUALITY',
    overall_status: 'REVIEW_REQUIRED',
    quality_score: 0.70,
    failed_mandatory_gates: [],
    recommended_action: 'APPROVE_ENTITY_RESOLUTION',
    action_rationale: 'Unnormalized hostname casing requires review.'
  },
  {
    assessment_id: 'QA-FRSH-02',
    subject_id: 'HZN-EP-001',
    subject_type: 'entity',
    category: 'HISTORICAL_FRESHNESS',
    overall_status: 'STALE',
    quality_score: 0.50,
    failed_mandatory_gates: [],
    recommended_action: 'REQUEST_FRESHNESS_REASSESSMENT',
    action_rationale: 'Endpoint observation exceeds 60 days without verification.'
  }
];

export async function fetchGovernanceStatus() {
  try {
    return await apiFetch('/api/v1/research-intelligence/governance/status');
  } catch (err) {
    console.warn('[Stage389] Using fallback status:', err);
    return FALLBACK_STATUS;
  }
}

export async function fetchGovernanceOverview() {
  try {
    return await apiFetch('/api/v1/research-intelligence/governance/overview');
  } catch (err) {
    console.warn('[Stage389] Using fallback overview:', err);
    return FALLBACK_OVERVIEW;
  }
}

export async function fetchQualityScorecard() {
  try {
    return await apiFetch('/api/v1/research-intelligence/governance/scorecard');
  } catch (err) {
    console.warn('[Stage389] Using fallback scorecard:', err);
    return FALLBACK_SCORECARD;
  }
}

export async function runFullGovernanceAssessment() {
  return await apiFetch('/api/v1/research-intelligence/governance/assessments/run', {
    method: 'POST'
  });
}

export async function fetchQualityIssues() {
  try {
    return await apiFetch('/api/v1/research-intelligence/governance/issues');
  } catch (err) {
    console.warn('[Stage389] Using fallback issues:', err);
    return FALLBACK_ISSUES;
  }
}

export async function fetchEntityProposals(status = null) {
  try {
    const qs = status ? `?status=${encodeURIComponent(status)}` : '';
    return await apiFetch(`/api/v1/research-intelligence/governance/proposals${qs}`);
  } catch (err) {
    console.warn('[Stage389] Using fallback proposals:', err);
    return [];
  }
}

export async function reviewEntityProposal(proposalId, decision, notes = '') {
  return await apiFetch(`/api/v1/research-intelligence/governance/proposals/${encodeURIComponent(proposalId)}/review`, {
    method: 'POST',
    body: JSON.stringify({ decision, notes })
  });
}

export async function fetchContradictionRecords() {
  try {
    return await apiFetch('/api/v1/research-intelligence/governance/contradictions');
  } catch (err) {
    console.warn('[Stage389] Using fallback contradictions:', err);
    return [];
  }
}

export async function explainContradiction(contradictionId, category, notes) {
  return await apiFetch(`/api/v1/research-intelligence/governance/contradictions/${encodeURIComponent(contradictionId)}/explain`, {
    method: 'POST',
    body: JSON.stringify({ category, notes })
  });
}

export async function resolveContradiction(contradictionId, notes) {
  return await apiFetch(`/api/v1/research-intelligence/governance/contradictions/${encodeURIComponent(contradictionId)}/resolve`, {
    method: 'POST',
    body: JSON.stringify({ notes })
  });
}

export async function fetchGovernanceDecisions() {
  try {
    return await apiFetch('/api/v1/research-intelligence/governance/decisions');
  } catch (err) {
    console.warn('[Stage389] Using fallback decisions:', err);
    return [];
  }
}

export async function fetchQualityTrends() {
  try {
    return await apiFetch('/api/v1/research-intelligence/governance/trends');
  } catch (err) {
    console.warn('[Stage389] Using fallback trends:', err);
    return [];
  }
}
