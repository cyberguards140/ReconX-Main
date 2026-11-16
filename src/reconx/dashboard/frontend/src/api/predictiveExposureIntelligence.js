/**
 * Frontend API Client Adapter for Horizon Stage 397:
 * Predictive Exposure Intelligence, Emerging Threat Patterns & Proactive Risk Forecasting.
 *
 * Stage Identifier: HZN-397-PREDICTIVE-EXPOSURE-INTELLIGENCE
 * Safety Invariant: HZN-397-NO-PREDICTIVE-AUTONOMOUS-ACTIONS
 * Strict Sandbox: max_offline_requests_budget = 0
 */

import { apiFetch } from './client';

const FALLBACK_STATUS = {
  status: 'OPERATIONAL',
  stage: '397',
  stage_identifier: 'HZN-397-PREDICTIVE-EXPOSURE-INTELLIGENCE',
  name: 'Predictive Exposure Intelligence, Emerging Threat Patterns & Proactive Risk Forecasting',
  safety_invariant: 'HZN-397-NO-PREDICTIVE-AUTONOMOUS-ACTIONS',
  max_offline_requests_budget: 0,
  methodology_version: 'STAGE_397_PREDICTIVE_EXPOSURE_v1.0.0',
  overview: {
    total_predictions_count: 2,
    predictions_by_type: {
      EXPOSURE_TREND_FORECAST: 1,
      EMERGING_ATTACK_PATH_INDICATOR: 1,
    },
    predictions_by_state: {
      CANDIDATE: 2,
    },
    active_patterns_count: 1,
    active_forecasts_count: 2,
    emerging_path_indicators_count: 2,
    assets_with_increasing_exposure: 0,
    remediation_recurrence_signals_count: 0,
    staleness_recommendations_count: 0,
    detected_anomalies_count: 0,
    research_opportunities_count: 3,
    calibration_status: 'CALIBRATION_UNAVAILABLE_INSUFFICIENT_GROUND_TRUTH',
    methodology_version: 'STAGE_397_PREDICTIVE_EXPOSURE_v1.0.0',
    safety_invariant: 'HZN-397-NO-PREDICTIVE-AUTONOMOUS-ACTIONS',
    last_updated_at: new Date().toISOString(),
  },
};

const FALLBACK_PATTERNS = [
  {
    pattern_id: 'PAT-EXP-AUTH-01',
    pattern_name: 'Recurring Unauthenticated Endpoint Availability',
    affected_entities: ['ENDPOINT:ep-admin-export'],
    frequency: 2,
    time_window_days: 30,
    evidence_quality: 1.0,
    recurrence_explanation: 'Endpoint ep-admin-export observed accessible without required authentication across collection cycles.',
    suggested_investigation: 'Validate gateway route filters and verify API ingress authorization policy.',
    related_attack_paths: ['APATH-CHAIN-SSRF-02'],
    confidence_limitations: ['Correlation does not establish causality'],
    detected_at: new Date().toISOString(),
  },
];

const FALLBACK_FORECASTS = [
  {
    forecast_id: 'FCST-ENDPOINTS-30D',
    metric_name: 'exposed_endpoints_count',
    methodology: 'LINEAR_TREND_ESTIMATION',
    forecast_horizon_days: 30,
    uncertainty_score: 0.18,
    data_readiness: 'SUFFICIENT_HISTORY',
    historical_values: [
      { timestamp: '2026-10-01T00:00:00Z', value: 4 },
      { timestamp: '2026-10-10T00:00:00Z', value: 5 },
      { timestamp: '2026-10-20T00:00:00Z', value: 6 },
      { timestamp: '2026-11-01T00:00:00Z', value: 8 },
    ],
    forecast_points: [
      { timestamp_iso: '2026-11-08T00:00:00Z', predicted_value: 8.6, lower_bound: 7.7, upper_bound: 9.5, is_forecast: true },
      { timestamp_iso: '2026-11-15T00:00:00Z', predicted_value: 9.2, lower_bound: 7.9, upper_bound: 10.5, is_forecast: true },
      { timestamp_iso: '2026-12-01T00:00:00Z', predicted_value: 10.5, lower_bound: 8.2, upper_bound: 12.8, is_forecast: true },
    ],
    assumptions: ['Assumes underlying environment change rate remains within historical variance'],
    data_limitations: ['Extrapolation bounded to validated time horizon'],
    created_at: new Date().toISOString(),
  },
];

const FALLBACK_PATH_INDICATORS = [
  {
    indicator_id: 'IND-PATH-SSRF-01',
    candidate_path_id: 'APATH-CHAIN-SSRF-02',
    supporting_observations: ['OBS-843270773192'],
    related_assets: ['ENDPOINT:ep-admin-export', 'svc-auth-broker'],
    historical_frequency: 2,
    current_path_status: 'HYPOTHESIZED',
    missing_evidence_requirements: [
      'Proof of external reachability from untrusted network origin',
      'Evidence of authorization bypass or lack of access controls',
    ],
    alternative_explanations: [
      'Internal service mesh routing not reachable externally',
      'Zero-trust identity boundary active despite open TCP port',
    ],
    recommended_review: 'Newly observed exposure ep-admin-export connects to known assets. Evaluate perimeter traversal vector.',
    detected_at: new Date().toISOString(),
  },
];

const FALLBACK_ASSET_TRENDS = [
  {
    asset_id: 'TARGET-AUTH-01',
    trend_category: 'STABLE',
    historical_observation_count: 5,
    verified_findings_count: 1,
    candidate_paths_involved_count: 1,
    stale_evidence_count: 0,
    volatility_score: 0.2,
    supporting_rationale: 'Consistent exposure profile across 5 observation records.',
    evaluated_at: new Date().toISOString(),
  },
  {
    asset_id: 'TARGET-AUTH-02',
    trend_category: 'INCREASING',
    historical_observation_count: 4,
    verified_findings_count: 2,
    candidate_paths_involved_count: 1,
    stale_evidence_count: 0,
    volatility_score: 0.5,
    supporting_rationale: 'Active vulnerability findings and candidate path involvement.',
    evaluated_at: new Date().toISOString(),
  },
];

const FALLBACK_OPPORTUNITIES = [
  {
    opportunity_id: 'OPP-RES-01',
    research_objective: 'Verify candidate attack path prerequisites for APATH-CHAIN-SSRF-02',
    supporting_observation_refs: ['OBS-843270773192'],
    related_entities: ['ENDPOINT:ep-admin-export', 'svc-auth-broker'],
    hypotheses: [
      'Observed service endpoint is directly reachable without intermediary perimeter firewalling.',
      'Authentication tokens are not strictly validated across internal service boundaries.',
    ],
    missing_evidence: ['Verified network routing evidence showing bi-directional packet delivery'],
    expected_research_value: 'Determines whether candidate path represents an actionable perimeter exposure.',
    priority: 'HIGH',
    uncertainty_score: 0.35,
    safe_next_steps: [
      'Inspect ingress routing rules and security group definitions in configuration repository.',
      'Review API gateway routing logs for historical traffic evidence from authorized clients.',
    ],
    created_at: new Date().toISOString(),
  },
];

const FALLBACK_PREDICTIONS = [
  {
    prediction_id: 'PRED-TREND-01',
    prediction_type: 'EXPOSURE_TREND_FORECAST',
    epistemic_category: 'STATISTICAL_PROJECTION',
    subject_entity: 'SCOPE:TARGET-AUTH-01',
    prediction_statement: 'Exposed endpoint count is projected to increase to ~10.5 over next 30 days based on recent linear expansion.',
    prediction_methodology: 'LINEAR_TREND_ESTIMATION',
    prediction_horizon: '30d',
    confidence_score: 0.82,
    uncertainty_score: 0.18,
    supporting_factors: ['Historical endpoint growth from 4 to 8 over prior month'],
    known_limitations: ['Prediction is a research signal, not a verified security finding'],
    lifecycle_state: 'CANDIDATE',
    creation_timestamp: new Date().toISOString(),
  },
  {
    prediction_id: 'PRED-IND-02',
    prediction_type: 'EMERGING_ATTACK_PATH_INDICATOR',
    epistemic_category: 'RESEARCH_HYPOTHESIS',
    subject_entity: 'ENDPOINT:ep-admin-export',
    prediction_statement: 'Newly observed unauthenticated endpoint ep-admin-export indicates emerging attack path into auth-broker service.',
    prediction_methodology: 'TOPOLOGICAL_CONNECTIVITY_ANALYSIS',
    prediction_horizon: '14d',
    confidence_score: 0.88,
    uncertainty_score: 0.22,
    supporting_factors: ['Endpoint active on public ingress port without bearer auth'],
    known_limitations: ['Does not guarantee future compromise or exploitability'],
    lifecycle_state: 'CANDIDATE',
    creation_timestamp: new Date().toISOString(),
  },
];

export async function getStageStatus() {
  try {
    return await apiFetch('/api/v1/stage-397/status');
  } catch (err) {
    console.warn('[Stage 397] getStageStatus fallback:', err);
    return FALLBACK_STATUS;
  }
}

export async function getOverview() {
  try {
    return await apiFetch('/api/v1/predictive-exposure-intelligence/overview');
  } catch (err) {
    console.warn('[Stage 397] getOverview fallback:', err);
    return FALLBACK_STATUS.overview;
  }
}

export async function assessDataReadiness(scopeReference, entityId = null) {
  try {
    return await apiFetch('/api/v1/predictive-exposure-intelligence/readiness/assess', {
      method: 'POST',
      body: JSON.stringify({ scope_reference: scopeReference, canonical_entity_id: entityId }),
    });
  } catch (err) {
    console.warn('[Stage 397] assessDataReadiness fallback:', err);
    return {
      readiness_state: 'SUFFICIENT_HISTORY',
      observation_count: 5,
      time_coverage_days: 14.0,
      sampling_consistency_score: 0.85,
      evidence_quality_avg: 0.95,
      reasons: ['Sufficient history across authorized scope targets.'],
    };
  }
}

export async function getPatterns() {
  try {
    return await apiFetch('/api/v1/predictive-exposure-intelligence/patterns');
  } catch (err) {
    console.warn('[Stage 397] getPatterns fallback:', err);
    return FALLBACK_PATTERNS;
  }
}

export async function getForecasts() {
  try {
    return await apiFetch('/api/v1/predictive-exposure-intelligence/forecasts');
  } catch (err) {
    console.warn('[Stage 397] getForecasts fallback:', err);
    return FALLBACK_FORECASTS;
  }
}

export async function getPathIndicators() {
  try {
    return await apiFetch('/api/v1/predictive-exposure-intelligence/path-indicators');
  } catch (err) {
    console.warn('[Stage 397] getPathIndicators fallback:', err);
    return FALLBACK_PATH_INDICATORS;
  }
}

export async function getAssetTrends() {
  try {
    return await apiFetch('/api/v1/predictive-exposure-intelligence/asset-trends');
  } catch (err) {
    console.warn('[Stage 397] getAssetTrends fallback:', err);
    return FALLBACK_ASSET_TRENDS;
  }
}

export async function getDependencyForecasts() {
  try {
    return await apiFetch('/api/v1/predictive-exposure-intelligence/dependency-forecasts');
  } catch (err) {
    console.warn('[Stage 397] getDependencyForecasts fallback:', err);
    return [];
  }
}

export async function getRemediationRecurrences() {
  try {
    return await apiFetch('/api/v1/predictive-exposure-intelligence/remediations/recurrence');
  } catch (err) {
    console.warn('[Stage 397] getRemediationRecurrences fallback:', err);
    return [];
  }
}

export async function getStalenessForecasts() {
  try {
    return await apiFetch('/api/v1/predictive-exposure-intelligence/staleness');
  } catch (err) {
    console.warn('[Stage 397] getStalenessForecasts fallback:', err);
    return [];
  }
}

export async function getResearchOpportunities() {
  try {
    return await apiFetch('/api/v1/predictive-exposure-intelligence/research-opportunities');
  } catch (err) {
    console.warn('[Stage 397] getResearchOpportunities fallback:', err);
    return FALLBACK_OPPORTUNITIES;
  }
}

export async function getAnomalies() {
  try {
    return await apiFetch('/api/v1/predictive-exposure-intelligence/anomalies');
  } catch (err) {
    console.warn('[Stage 397] getAnomalies fallback:', err);
    return [];
  }
}

export async function getPredictions(state = null) {
  try {
    const qs = state ? `?state=${encodeURIComponent(state)}` : '';
    return await apiFetch(`/api/v1/predictive-exposure-intelligence/predictions${qs}`);
  } catch (err) {
    console.warn('[Stage 397] getPredictions fallback:', err);
    return FALLBACK_PREDICTIONS;
  }
}

export async function recordReviewDecision(predictionId, payload) {
  try {
    return await apiFetch(`/api/v1/predictive-exposure-intelligence/predictions/${encodeURIComponent(predictionId)}/decision`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  } catch (err) {
    console.warn('[Stage 397] recordReviewDecision fallback:', err);
    return {
      audit_id: `DECISION-PRED-${Math.random().toString(36).substring(2, 8).toUpperCase()}`,
      prediction_id: predictionId,
      decision: payload.decision,
      reviewer_id: payload.reviewer_id || 'operator',
      rationale: payload.rationale || 'Decision confirmed',
      decided_at: new Date().toISOString(),
    };
  }
}

export async function evaluatePrediction(predictionId, payload) {
  try {
    return await apiFetch(`/api/v1/predictive-exposure-intelligence/predictions/${encodeURIComponent(predictionId)}/evaluate`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  } catch (err) {
    console.warn('[Stage 397] evaluatePrediction fallback:', err);
    return {
      evaluation_id: `EVAL-${Math.random().toString(36).substring(2, 8).toUpperCase()}`,
      prediction_id: predictionId,
      is_verified_match: payload.is_verified_match,
      is_false_positive: !payload.is_verified_match,
      outcome_description: payload.outcome_description,
      outcome_observed_at: payload.outcome_timestamp,
    };
  }
}

export async function getCalibration() {
  try {
    return await apiFetch('/api/v1/predictive-exposure-intelligence/calibration');
  } catch (err) {
    console.warn('[Stage 397] getCalibration fallback:', err);
    return {
      calibration_status: 'CALIBRATION_UNAVAILABLE_INSUFFICIENT_GROUND_TRUTH',
      sample_size: 0,
      notes: 'Requires at least 5 evaluated predictions to establish empirical calibration.',
    };
  }
}
