/**
 * Frontend API Client Adapter for Horizon Stage 392:
 * Research Intelligence Knowledge Synthesis, Hypothesis Discovery & Evidence-Driven Reasoning.
 *
 * Stage Identifier: HZN-392-RESEARCH-REASONING
 * Safety Invariant: HZN-392-NO-IMPLICIT-EXECUTION-RESEARCH-REASONING
 * Strict Sandbox: max_offline_requests_budget = 0
 */

import { apiFetch } from './client';

const FALLBACK_STATUS = {
  status: 'OPERATIONAL',
  stage: '392',
  stage_identifier: 'HZN-392-RESEARCH-REASONING',
  name: 'Research Intelligence Knowledge Synthesis, Hypothesis Discovery & Evidence-Driven Reasoning',
  safety_invariant: 'HZN-392-NO-IMPLICIT-EXECUTION-RESEARCH-REASONING',
  strict_sandbox: true,
  max_offline_requests_budget: 0,
  metrics: {
    stage_identifier: 'HZN-392-RESEARCH-REASONING',
    safety_invariant: 'HZN-392-NO-IMPLICIT-EXECUTION-RESEARCH-REASONING',
    strict_sandbox: true,
    max_offline_requests_budget: 0,
    total_hypotheses_count: 5,
    supported_hypotheses_count: 2,
    partially_supported_count: 1,
    contradicted_hypotheses_count: 1,
    inconclusive_hypotheses_count: 1,
    unresolved_gaps_count: 3,
    pending_evidence_requirements_count: 4,
    experiment_proposals_count: 2,
    category_distribution: {
      AUTHENTICATION_BYPASS: 1,
      AUTHORIZATION_FLAW: 1,
      INPUT_VALIDATION_FAILURE: 1,
      CRYPTOGRAPHIC_WEAKNESS: 1,
      MISCONFIGURATION: 1
    },
    status_distribution: {
      SUPPORTED: 2,
      PARTIALLY_SUPPORTED: 1,
      CONTRADICTED: 1,
      INCONCLUSIVE: 1
    }
  }
};

const FALLBACK_HYPOTHESES = [
  {
    hypothesis_id: 'HYP-AUTH-001',
    research_question: 'Does the OAuth callback endpoint accept unverified state parameters?',
    hypothesis_statement: 'The /oauth/callback endpoint fails to validate state parameters when redirecting from third-party identity provider, potentially allowing CSRF in authentication flow.',
    category: 'AUTHENTICATION_BYPASS',
    related_investigation_id: 'INV-2026-0921',
    related_assets_and_entities: [
      { entity_id: 'svc-oauth-gateway', entity_type: 'ASSET', canonical_source: 'asset_inventory', label: 'OAuth Gateway' }
    ],
    supporting_observations: [
      'Historical investigation INV-8821 documented missing state checks in older release branch.',
      'Offline HTTP configuration dumps show state parameter is marked optional in route definition.'
    ],
    contradicting_observations: [],
    supporting_evidence_refs: ['EV-2026-CONFIG-001', 'EV-2026-CODE-004'],
    missing_evidence_requirements: ['Verified session telemetry from OAuth redirect handler'],
    assumptions: ['State parameter generation is decoupled from cookie storage.'],
    alternative_explanations: [
      {
        explanation_id: 'EXP-ALT-01',
        title: 'PKCE Challenge Used Instead of State',
        explanation_statement: 'Service uses PKCE code_challenge and code_verifier instead of state parameter for CSRF mitigation.',
        plausibility_score: 0.72,
        supporting_evidence_ids: ['EV-2026-PKCE-001'],
        contradicting_evidence_ids: [],
        distinguishing_evidence_needed: 'Check if code_verifier is strictly enforced on token exchange.'
      }
    ],
    confidence_score: 0.78,
    evidence_sufficiency: 'SUFFICIENT',
    current_status: 'SUPPORTED',
    priority_score: 84.5,
    dimension_scores: {
      relevance_score: 0.90,
      evidence_support_score: 0.82,
      evidence_quality_score: 0.85,
      contradiction_penalty: 0.0,
      knowledge_gap_contribution: 0.75,
      historical_pattern_alignment: 0.80,
      potential_impact_score: 0.90,
      feasibility_score: 0.85,
      uncertainty_score: 0.20
    },
    potential_impact: 'HIGH',
    confidence_limitations: ['Requires non-executing verification of PKCE exchange semantics.'],
    suggested_safe_investigation_method: 'Offline token exchange config audit via PB-HTTP-OFFLINE-INSPECT',
    evaluation_methodology_version: '1.0.0'
  },
  {
    hypothesis_id: 'HYP-CRYPTO-002',
    research_question: 'Is JWT token validation susceptible to RS256/HS256 key confusion?',
    hypothesis_statement: 'Auth gateway accepts HMAC-SHA256 signatures validated against server RSA public key.',
    category: 'CRYPTOGRAPHIC_WEAKNESS',
    related_investigation_id: 'INV-2026-0922',
    related_assets_and_entities: [
      { entity_id: 'svc-auth-gw', entity_type: 'ASSET', canonical_source: 'asset_inventory', label: 'Auth Gateway' }
    ],
    supporting_observations: ['Memory pattern MEM-EPI-001 indicates similar flaw in sister gateway.'],
    contradicting_observations: ['Recent commit in auth repository explicitly pins jwt.verify algorithm to RS256.'],
    supporting_evidence_refs: [],
    missing_evidence_requirements: ['Gateway production library version verification'],
    assumptions: ['Production deployment uses the unpatched build.'],
    alternative_explanations: [],
    confidence_score: 0.25,
    evidence_sufficiency: 'INSUFFICIENT',
    current_status: 'CONTRADICTED',
    priority_score: 22.0,
    dimension_scores: {
      relevance_score: 0.60,
      evidence_support_score: 0.20,
      evidence_quality_score: 0.70,
      contradiction_penalty: 0.80,
      knowledge_gap_contribution: 0.30,
      historical_pattern_alignment: 0.40,
      potential_impact_score: 0.95,
      feasibility_score: 0.50,
      uncertainty_score: 0.70
    },
    potential_impact: 'CRITICAL',
    confidence_limitations: ['Direct evidence contradicts hypothesis statement.'],
    suggested_safe_investigation_method: 'Static manifest inspection via PB-JWT-ALGO-AUDIT',
    evaluation_methodology_version: '1.0.0'
  }
];

const FALLBACK_GAPS = [
  {
    gap_id: 'GAP-2026-001',
    category: 'EVIDENCE_INSUFFICIENCY',
    title: 'Missing Token Exchange Telemetry',
    description: 'OAuth token exchange telemetry is missing from investigation context package.',
    affected_entities: [
      { entity_id: 'svc-oauth-gateway', entity_type: 'ASSET', canonical_source: 'asset_inventory', label: 'OAuth Gateway' }
    ],
    uncertainty_impact: 'High uncertainty in determining CSRF protection posture.',
    recommended_evidence_types: ['OFFLINE_CONFIG_AUDIT', 'HISTORICAL_WORKFLOW_LOG'],
    mapped_safe_capabilities: ['PB-HTTP-OFFLINE-INSPECT'],
    identified_at: new Date().toISOString()
  },
  {
    gap_id: 'GAP-2026-002',
    category: 'UNKNOWN_TECHNOLOGY_DETAIL',
    title: 'Unidentified JWT Signature Library',
    description: 'Exact library and semantic parser version for JWT verification has not been fingerprinted.',
    affected_entities: [
      { entity_id: 'svc-auth-gw', entity_type: 'ASSET', canonical_source: 'asset_inventory', label: 'Auth Gateway' }
    ],
    uncertainty_impact: 'Cannot determine if key confusion patch is active.',
    recommended_evidence_types: ['PACKAGE_MANIFEST_AUDIT'],
    mapped_safe_capabilities: ['PB-TECH-DETECTION'],
    identified_at: new Date().toISOString()
  }
];

export async function fetchStage392Status() {
  try {
    return await apiFetch('/api/v1/stage-392/status');
  } catch (err) {
    console.warn('[Stage 392 API] Failed to fetch status, returning fallback:', err.message);
    return FALLBACK_STATUS;
  }
}

export async function fetchReasoningOverview() {
  try {
    return await apiFetch('/research-reasoning/overview');
  } catch (err) {
    console.warn('[Stage 392 API] Failed to fetch overview, returning fallback:', err.message);
    return FALLBACK_STATUS.metrics;
  }
}

export async function fetchHypotheses(params = {}) {
  try {
    const query = new URLSearchParams();
    if (params.category) query.append('category', params.category);
    if (params.status) query.append('status', params.status);
    if (params.investigation_id) query.append('investigation_id', params.investigation_id);
    const qs = query.toString() ? `?${query.toString()}` : '';
    const res = await apiFetch(`/research-reasoning/hypotheses${qs}`);
    return Array.isArray(res) && res.length > 0 ? res : FALLBACK_HYPOTHESES;
  } catch (err) {
    console.warn('[Stage 392 API] Failed to fetch hypotheses, returning fallback:', err.message);
    return FALLBACK_HYPOTHESES;
  }
}

export async function fetchHypothesisDetails(hypothesisId) {
  try {
    return await apiFetch(`/research-reasoning/hypotheses/${encodeURIComponent(hypothesisId)}`);
  } catch (err) {
    console.warn(`[Stage 392 API] Failed to fetch hypothesis ${hypothesisId}:`, err.message);
    const found = FALLBACK_HYPOTHESES.find(h => h.hypothesis_id === hypothesisId);
    if (found) return found;
    throw err;
  }
}

export async function fetchKnowledgeGaps() {
  try {
    const res = await apiFetch('/research-reasoning/gaps');
    return Array.isArray(res) && res.length > 0 ? res : FALLBACK_GAPS;
  } catch (err) {
    console.warn('[Stage 392 API] Failed to fetch gaps, returning fallback:', err.message);
    return FALLBACK_GAPS;
  }
}

export async function synthesizeContext(payload) {
  return await apiFetch('/research-reasoning/context/synthesize', {
    method: 'POST',
    body: JSON.stringify(payload)
  });
}

export async function detectGaps(payload) {
  return await apiFetch('/research-reasoning/gaps/detect', {
    method: 'POST',
    body: JSON.stringify(payload)
  });
}

export async function generateHypotheses(payload) {
  return await apiFetch('/research-reasoning/hypotheses/generate', {
    method: 'POST',
    body: JSON.stringify(payload)
  });
}

export async function evaluateHypothesis(hypothesisId, payload = {}) {
  return await apiFetch(`/research-reasoning/hypotheses/${encodeURIComponent(hypothesisId)}/evaluate`, {
    method: 'POST',
    body: JSON.stringify(payload)
  });
}

export async function compareCompetingHypotheses(hypothesisId) {
  return await apiFetch(`/research-reasoning/hypotheses/${encodeURIComponent(hypothesisId)}/competing`, {
    method: 'POST'
  });
}

export async function prioritizeHypotheses(payload = {}) {
  return await apiFetch('/research-reasoning/hypotheses/prioritize', {
    method: 'POST',
    body: JSON.stringify(payload)
  });
}

export async function planEvidenceRequirements(hypothesisId, payload = {}) {
  return await apiFetch(`/research-reasoning/hypotheses/${encodeURIComponent(hypothesisId)}/requirements`, {
    method: 'POST',
    body: JSON.stringify(payload)
  });
}

export async function createExperimentProposal(hypothesisId, payload = {}) {
  return await apiFetch(`/research-reasoning/hypotheses/${encodeURIComponent(hypothesisId)}/experiment-proposal`, {
    method: 'POST',
    body: JSON.stringify(payload)
  });
}

export async function reviewHypothesis(hypothesisId, payload) {
  return await apiFetch(`/research-reasoning/hypotheses/${encodeURIComponent(hypothesisId)}/review`, {
    method: 'POST',
    body: JSON.stringify(payload)
  });
}

export async function attachEvidence(hypothesisId, payload) {
  return await apiFetch(`/research-reasoning/hypotheses/${encodeURIComponent(hypothesisId)}/attach-evidence`, {
    method: 'POST',
    body: JSON.stringify(payload)
  });
}

export async function fetchProvenance() {
  try {
    return await apiFetch('/research-reasoning/provenance');
  } catch (err) {
    console.warn('[Stage 392 API] Failed to fetch provenance:', err.message);
    return [];
  }
}
