/**
 * Frontend API Client Adapter for Horizon Stage 390:
 * Autonomous Research Intelligence Orchestration, Decision Support & Controlled Knowledge Evolution.
 *
 * Stage Identifier: HZN-390-RESEARCH-ORCHESTRATION
 * Safety Invariant: HZN-390-NO-IMPLICIT-EXECUTION-DECISION-ORCHESTRATION
 * Strict Sandbox: max_offline_requests_budget = 0
 */

import { apiFetch } from './client';

const FALLBACK_STATUS = {
  status: 'OPERATIONAL',
  stage: '390',
  stage_identifier: 'HZN-390-RESEARCH-ORCHESTRATION',
  name: 'Autonomous Research Intelligence Orchestration, Decision Support & Controlled Knowledge Evolution',
  safety_invariant: 'HZN-390-NO-IMPLICIT-EXECUTION-DECISION-ORCHESTRATION',
  strict_sandbox: true,
  max_offline_requests_budget: 0,
  metrics: {
    stage_identifier: 'HZN-390-RESEARCH-ORCHESTRATION',
    safety_invariant: 'HZN-390-NO-IMPLICIT-EXECUTION-DECISION-ORCHESTRATION',
    strict_sandbox: true,
    max_offline_requests_budget: 0,
    total_opportunities_detected: 8,
    high_priority_evidence_gaps: 3,
    candidate_strategies_evaluated: 14,
    plans_awaiting_approval: 2,
    approved_plans_count: 3,
    active_decisions_in_progress: 1,
    decisions_awaiting_evaluation: 1,
    evaluated_decisions_count: 4,
    lifecycle_distribution: {
      DRAFT: 2,
      READY_FOR_REVIEW: 2,
      APPROVED: 3,
      IN_PROGRESS: 1,
      EVALUATED: 4
    },
    opportunity_category_distribution: {
      COVERAGE_GAP: 3,
      EVIDENCE_GAP: 3,
      CORRELATION_OPPORTUNITY: 2
    }
  }
};

const FALLBACK_OPPORTUNITIES = [
  {
    opportunity_id: 'OPP-8B3912',
    category: 'COVERAGE_GAP',
    title: 'Uninvestigated Attack Surface: api-v2.internal',
    description: 'Endpoint api-v2.internal has no recorded correlation relationships or active investigations.',
    target_asset_ids: ['api-v2.internal'],
    confidence_score: 0.90,
    potential_research_value: 0.88,
    suggested_next_step: 'Run structured reconnaissance playbook on api-v2.internal',
    freshness_status: 'CURRENT'
  },
  {
    opportunity_id: 'OPP-3C412A',
    category: 'EVIDENCE_GAP',
    title: 'Unverified Correlation Link: auth-gateway -> token-service',
    description: 'Relationship of type SERVICE_DEPENDENCY lacks cryptographic evidence artifacts.',
    target_asset_ids: ['auth-gateway', 'token-service'],
    confidence_score: 0.82,
    potential_research_value: 0.84,
    suggested_next_step: 'Acquire direct verification evidence for connection',
    freshness_status: 'CURRENT'
  },
  {
    opportunity_id: 'OPP-91E74B',
    category: 'CORRELATION_OPPORTUNITY',
    title: 'Cross-Domain Lead: Multi-Tier OAuth Token Scope Elevation',
    description: 'Chained vulnerability hypothesis between frontend API parameters and token minting service.',
    target_asset_ids: ['auth-gateway', 'oauth-provider'],
    confidence_score: 0.85,
    potential_research_value: 0.92,
    suggested_next_step: 'Synthesize multi-stage verification strategy',
    freshness_status: 'CURRENT'
  }
];

const FALLBACK_STRATEGIES = [
  {
    strategy: {
      strategy_id: 'STRAT-98A1',
      opportunity_id: 'OPP-8B3912',
      name: 'Standard Surface Discovery: api-v2.internal',
      strategy_type: 'APPROVED_PLAYBOOK',
      objective: 'Map active network perimeter and HTTP surface',
      required_capabilities: ['dns_recon', 'tech_detection', 'http_crawl'],
      estimated_request_budget: 60,
      estimated_duration_seconds: 90,
      expected_information_gain: 0.85,
      is_executable: true
    },
    evaluation: {
      evaluation_id: 'SEVAL-01',
      strategy_id: 'STRAT-98A1',
      overall_suitability_score: 89.5,
      is_eligible: true,
      failed_gates: [],
      dimension_scores: {
        RESEARCH_RELEVANCE: 90.0,
        EXPECTED_INFORMATION_GAIN: 85.0,
        HISTORICAL_EFFECTIVENESS: 82.0,
        CAPABILITY_READINESS: 100.0,
        POLICY_COMPATIBILITY: 100.0
      }
    }
  }
];

export async function fetchStatus() {
  try {
    return await apiFetch('/api/v1/stage-390/status');
  } catch (err) {
    console.warn('[ResearchOrchestration] Using fallback status:', err);
    return FALLBACK_STATUS;
  }
}

export async function fetchOverview() {
  try {
    return await apiFetch('/api/v1/research-orchestration/overview');
  } catch (err) {
    console.warn('[ResearchOrchestration] Using fallback overview:', err);
    return FALLBACK_STATUS.metrics;
  }
}

export async function fetchOpportunities(params = {}) {
  try {
    const query = new URLSearchParams(params).toString();
    const url = `/api/v1/research-orchestration/opportunities${query ? `?${query}` : ''}`;
    return await apiFetch(url);
  } catch (err) {
    console.warn('[ResearchOrchestration] Using fallback opportunities:', err);
    return FALLBACK_OPPORTUNITIES;
  }
}

export async function detectOpportunities(payload = {}) {
  try {
    return await apiFetch('/api/v1/research-orchestration/opportunities/detect', {
      method: 'POST',
      body: JSON.stringify(payload)
    });
  } catch (err) {
    console.warn('[ResearchOrchestration] Detect fallback:', err);
    return FALLBACK_OPPORTUNITIES;
  }
}

export async function generateStrategies(opportunityId) {
  try {
    return await apiFetch(`/api/v1/research-orchestration/opportunities/${opportunityId}/strategies`, {
      method: 'POST'
    });
  } catch (err) {
    console.warn('[ResearchOrchestration] Generate strategies fallback:', err);
    return FALLBACK_STRATEGIES;
  }
}

export async function fetchDecisions() {
  try {
    return await apiFetch('/api/v1/research-orchestration/decisions');
  } catch (err) {
    console.warn('[ResearchOrchestration] Fetch decisions fallback:', err);
    return [];
  }
}

export async function createDecision(payload) {
  return await apiFetch('/api/v1/research-orchestration/decisions', {
    method: 'POST',
    body: JSON.stringify(payload)
  });
}

export async function createPlan(decisionId, payload) {
  return await apiFetch(`/api/v1/research-orchestration/decisions/${decisionId}/plan`, {
    method: 'POST',
    body: JSON.stringify(payload)
  });
}

export async function simulatePlan(decisionId) {
  return await apiFetch(`/api/v1/research-orchestration/decisions/${decisionId}/simulate`, {
    method: 'POST'
  });
}

export async function submitApproval(decisionId, payload) {
  return await apiFetch(`/api/v1/research-orchestration/decisions/${decisionId}/approval`, {
    method: 'POST',
    body: JSON.stringify(payload)
  });
}

export async function prepareHandoff(decisionId, payload) {
  return await apiFetch(`/api/v1/research-orchestration/decisions/${decisionId}/handoff`, {
    method: 'POST',
    body: JSON.stringify(payload)
  });
}

export async function evaluateOutcome(decisionId, payload) {
  return await apiFetch(`/api/v1/research-orchestration/decisions/${decisionId}/evaluate`, {
    method: 'POST',
    body: JSON.stringify(payload)
  });
}

export async function fetchExplanation(decisionId) {
  return await apiFetch(`/api/v1/research-orchestration/decisions/${decisionId}/explain`);
}
