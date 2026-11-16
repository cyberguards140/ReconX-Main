/**
 * Frontend API Client Adapter for Horizon Stage 400:
 * Research Campaign Portfolio Intelligence, Strategic Coordination & Cross-Campaign Learning.
 *
 * Stage Identifier: HZN-400-PORTFOLIO-INTELLIGENCE
 * Safety Invariant: HZN-400-PORTFOLIO-INTELLIGENCE-SAFETY
 * Strict Sandbox: max_offline_requests_budget = 0
 */

import { apiFetch } from './client';

const FALLBACK_STATUS = {
  status: 'OPERATIONAL',
  stage_identifier: 'HZN-400-PORTFOLIO-INTELLIGENCE',
  safety_invariant: 'HZN-400-PORTFOLIO-INTELLIGENCE-SAFETY',
  offline_budget: 0,
  methodology_version: 'STAGE_400_PORTFOLIO_INTELLIGENCE_v1.0.0',
  snapshots_total: 1,
  cross_campaign_relationships_total: 0,
  detected_overlaps_count: 0,
  evidence_reuse_opportunities_count: 0,
  cross_campaign_contradictions_count: 0,
  coordination_recommendations_pending: 0,
  learning_records_count: 0,
  simulations_run_count: 0,
};

export async function fetchStage400Status() {
  try {
    return await apiFetch('/api/v1/stage-400/status');
  } catch (err) {
    console.warn('[Stage 400 API] fetchStage400Status fallback:', err);
    return FALLBACK_STATUS;
  }
}

export async function fetchSnapshots() {
  try {
    return await apiFetch('/api/v1/campaign-portfolio-intelligence/snapshots');
  } catch (err) {
    console.warn('[Stage 400 API] fetchSnapshots fallback:', err);
    return [];
  }
}

export async function createSnapshot() {
  try {
    return await apiFetch('/api/v1/campaign-portfolio-intelligence/snapshots', {
      method: 'POST',
      body: JSON.stringify({}),
    });
  } catch (err) {
    console.error('[Stage 400 API] createSnapshot error:', err);
    throw err;
  }
}

export async function fetchRelationships(params = {}) {
  try {
    const query = new URLSearchParams(params).toString();
    const endpoint = query
      ? `/api/v1/campaign-portfolio-intelligence/relationships?${query}`
      : '/api/v1/campaign-portfolio-intelligence/relationships';
    return await apiFetch(endpoint);
  } catch (err) {
    console.warn('[Stage 400 API] fetchRelationships fallback:', err);
    return [];
  }
}

export async function fetchOverlaps() {
  try {
    return await apiFetch('/api/v1/campaign-portfolio-intelligence/overlaps');
  } catch (err) {
    console.warn('[Stage 400 API] fetchOverlaps fallback:', err);
    return [];
  }
}

export async function fetchEvidenceReuse() {
  try {
    return await apiFetch('/api/v1/campaign-portfolio-intelligence/evidence-reuse');
  } catch (err) {
    console.warn('[Stage 400 API] fetchEvidenceReuse fallback:', err);
    return [];
  }
}

export async function reviewEvidenceReuse(reuseId, data) {
  try {
    return await apiFetch(`/api/v1/campaign-portfolio-intelligence/evidence-reuse/${reuseId}/review`, {
      method: 'POST',
      body: JSON.stringify(data),
    });
  } catch (err) {
    console.error('[Stage 400 API] reviewEvidenceReuse error:', err);
    throw err;
  }
}

export async function fetchPriorities() {
  try {
    return await apiFetch('/api/v1/campaign-portfolio-intelligence/priorities');
  } catch (err) {
    console.warn('[Stage 400 API] fetchPriorities fallback:', err);
    return [];
  }
}

export async function fetchSimulations() {
  try {
    return await apiFetch('/api/v1/campaign-portfolio-intelligence/simulations');
  } catch (err) {
    console.warn('[Stage 400 API] fetchSimulations fallback:', err);
    return [];
  }
}

export async function runSimulation(strategy, notes = '') {
  try {
    return await apiFetch('/api/v1/campaign-portfolio-intelligence/simulations', {
      method: 'POST',
      body: JSON.stringify({ strategy, notes }),
    });
  } catch (err) {
    console.error('[Stage 400 API] runSimulation error:', err);
    throw err;
  }
}

export async function fetchContradictions() {
  try {
    return await apiFetch('/api/v1/campaign-portfolio-intelligence/contradictions');
  } catch (err) {
    console.warn('[Stage 400 API] fetchContradictions fallback:', err);
    return [];
  }
}

export async function reviewContradiction(contradictionId, data) {
  try {
    return await apiFetch(`/api/v1/campaign-portfolio-intelligence/contradictions/${contradictionId}/review`, {
      method: 'POST',
      body: JSON.stringify(data),
    });
  } catch (err) {
    console.error('[Stage 400 API] reviewContradiction error:', err);
    throw err;
  }
}

export async function fetchRecommendations() {
  try {
    return await apiFetch('/api/v1/campaign-portfolio-intelligence/recommendations');
  } catch (err) {
    console.warn('[Stage 400 API] fetchRecommendations fallback:', err);
    return [];
  }
}

export async function reviewRecommendation(recommendationId, data) {
  try {
    return await apiFetch(`/api/v1/campaign-portfolio-intelligence/recommendations/${recommendationId}/review`, {
      method: 'POST',
      body: JSON.stringify(data),
    });
  } catch (err) {
    console.error('[Stage 400 API] reviewRecommendation error:', err);
    throw err;
  }
}

export async function fetchLearningRecords() {
  try {
    return await apiFetch('/api/v1/campaign-portfolio-intelligence/learning');
  } catch (err) {
    console.warn('[Stage 400 API] fetchLearningRecords fallback:', err);
    return [];
  }
}

export async function fetchWorkload() {
  try {
    return await apiFetch('/api/v1/campaign-portfolio-intelligence/workload');
  } catch (err) {
    console.warn('[Stage 400 API] fetchWorkload fallback:', err);
    return null;
  }
}

export async function fetchAISummary() {
  try {
    return await apiFetch('/api/v1/campaign-portfolio-intelligence/ai-summary');
  } catch (err) {
    console.warn('[Stage 400 API] fetchAISummary fallback:', err);
    return null;
  }
}

export async function fetchSimulationExplanation(simulationId) {
  try {
    return await apiFetch(`/api/v1/campaign-portfolio-intelligence/simulations/${simulationId}/ai-explanation`);
  } catch (err) {
    console.warn('[Stage 400 API] fetchSimulationExplanation fallback:', err);
    return null;
  }
}
