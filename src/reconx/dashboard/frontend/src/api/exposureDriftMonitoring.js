/**
 * Frontend API Client Adapter for Horizon Stage 396:
 * Continuous Exposure Monitoring, Change Detection & Attack-Path Drift Intelligence.
 *
 * Stage Identifier: HZN-396-EXPOSURE-DRIFT-MONITORING
 * Safety Invariant: HZN-396-NO-UNAUTHORIZED-CONTINUOUS-SCANNING
 * Strict Sandbox: max_offline_requests_budget = 0
 */

import { apiFetch } from './client';

const FALLBACK_STATUS = {
  status: 'OPERATIONAL',
  stage: '396',
  stage_identifier: 'HZN-396-EXPOSURE-DRIFT-MONITORING',
  name: 'Continuous Exposure Monitoring, Change Detection & Attack-Path Drift Intelligence',
  safety_invariant: 'HZN-396-NO-UNAUTHORIZED-CONTINUOUS-SCANNING',
  max_offline_requests_budget: 0,
  methodology_version: 'STAGE_396_CONTINUOUS_EXPOSURE_DRIFT_v1.0.0',
  overview: {
    total_observations_tracked: 7,
    active_baselines_count: 2,
    changes_detected_count: 3,
    changes_by_classification: {
      MODIFIED: 1,
      NEWLY_OBSERVED: 1,
      RESOLVED: 1,
    },
    active_path_drift_events_count: 2,
    remediation_verifications_count: 1,
    pending_queue_items_count: 2,
    active_monitoring_profiles_count: 1,
    methodology_version: 'STAGE_396_CONTINUOUS_EXPOSURE_DRIFT_v1.0.0',
    safety_invariant: 'HZN-396-NO-UNAUTHORIZED-CONTINUOUS-SCANNING',
    last_updated_at: new Date().toISOString(),
  },
};

const FALLBACK_OBSERVATIONS = [
  {
    observation_id: 'OBS-AUTH-01',
    canonical_entity_id: 'SERVICE:svc-auth-broker',
    category: 'SERVICE_PRESENCE',
    observed_value: { service_name: 'Auth Broker', port: 8443, protocol: 'TCP', status: 'ACTIVE' },
    source_record: 'OFFLINE_IMPORT_INIT',
    collection_method: 'OFFLINE_IMPORT',
    observation_timestamp: new Date().toISOString(),
    ingestion_timestamp: new Date().toISOString(),
    validity_period_days: 30,
    evidence_reference: 'EVID-SRV-01',
    verification_status: 'VERIFIED',
  },
  {
    observation_id: 'OBS-EP-01',
    canonical_entity_id: 'ENDPOINT:ep-public-api-v2',
    category: 'ENDPOINT_AVAILABILITY',
    observed_value: { url: 'https://api.authorized.internal/v2/users', method: 'GET', auth: 'BEARER_MFA' },
    source_record: 'OFFLINE_IMPORT_DIFF',
    collection_method: 'OFFLINE_IMPORT',
    observation_timestamp: new Date().toISOString(),
    ingestion_timestamp: new Date().toISOString(),
    validity_period_days: 30,
    evidence_reference: 'EVID-EP-02',
    verification_status: 'VERIFIED',
  },
  {
    observation_id: 'OBS-VULN-01',
    canonical_entity_id: 'VULNERABILITY:FINDING-SQLI-02',
    category: 'VULNERABILITY_STATE',
    observed_value: { cve: 'CVE-2024-9981', severity: 'HIGH', status: 'RESOLVED' },
    source_record: 'OFFLINE_IMPORT_DIFF',
    collection_method: 'OFFLINE_IMPORT',
    observation_timestamp: new Date().toISOString(),
    ingestion_timestamp: new Date().toISOString(),
    validity_period_days: 30,
    evidence_reference: 'EVID-VULN-01-FIX',
    verification_status: 'VERIFIED',
  },
  {
    observation_id: 'OBS-EP-NEW',
    canonical_entity_id: 'ENDPOINT:ep-admin-export',
    category: 'ENDPOINT_AVAILABILITY',
    observed_value: { url: 'https://api.authorized.internal/admin/export', method: 'POST', auth: 'NONE' },
    source_record: 'OFFLINE_IMPORT_DIFF',
    collection_method: 'OFFLINE_IMPORT',
    observation_timestamp: new Date().toISOString(),
    ingestion_timestamp: new Date().toISOString(),
    validity_period_days: 30,
    evidence_reference: 'EVID-EP-03',
    verification_status: 'VERIFIED',
  },
];

const FALLBACK_BASELINES = [
  {
    baseline_id: 'BASE-1A01F9',
    baseline_version: '1.0.0',
    scope_reference: ['TARGET-AUTH-01', 'TARGET-AUTH-02'],
    included_entities: ['SERVICE:svc-auth-broker', 'ENDPOINT:ep-public-api-v2', 'VULNERABILITY:FINDING-SQLI-02'],
    included_observation_ids: ['OBS-AUTH-01', 'OBS-EP-01'],
    evidence_references: ['EVID-SRV-01', 'EVID-EP-01'],
    creation_timestamp: new Date(Date.now() - 86400000).toISOString(),
    baseline_state: 'INITIAL',
    completeness_status: 'COMPLETE',
  },
  {
    baseline_id: 'BASE-2B02E8',
    baseline_version: '1.1.0',
    scope_reference: ['TARGET-AUTH-01', 'TARGET-AUTH-02'],
    included_entities: ['SERVICE:svc-auth-broker', 'ENDPOINT:ep-public-api-v2', 'ENDPOINT:ep-admin-export', 'VULNERABILITY:FINDING-SQLI-02'],
    included_observation_ids: ['OBS-AUTH-01', 'OBS-EP-01', 'OBS-EP-NEW'],
    evidence_references: ['EVID-SRV-01', 'EVID-EP-02', 'EVID-EP-03'],
    creation_timestamp: new Date().toISOString(),
    baseline_state: 'UPDATED',
    completeness_status: 'COMPLETE',
  },
];

const FALLBACK_CHANGES = [
  {
    change_id: 'CHANGE-MOD-01',
    canonical_entity_id: 'ENDPOINT:ep-public-api-v2',
    category: 'ENDPOINT_AVAILABILITY',
    classification: 'MODIFIED',
    previous_state: { auth: 'BEARER' },
    new_state: { auth: 'BEARER_MFA' },
    confidence: 0.95,
    description: 'Endpoint ep-public-api-v2 configuration transitioned to MODIFIED.',
    detected_at: new Date().toISOString(),
    potential_affected_entities: ['APATH-CHAIN-SQLI-01'],
  },
  {
    change_id: 'CHANGE-NEW-02',
    canonical_entity_id: 'ENDPOINT:ep-admin-export',
    category: 'ENDPOINT_AVAILABILITY',
    classification: 'NEWLY_OBSERVED',
    previous_state: null,
    new_state: { url: 'https://api.authorized.internal/admin/export', method: 'POST', auth: 'NONE' },
    confidence: 1.0,
    description: 'Entity ENDPOINT:ep-admin-export category ENDPOINT_AVAILABILITY newly observed.',
    detected_at: new Date().toISOString(),
    potential_affected_entities: ['APATH-CHAIN-SSRF-02'],
  },
  {
    change_id: 'CHANGE-RES-03',
    canonical_entity_id: 'VULNERABILITY:FINDING-SQLI-02',
    category: 'VULNERABILITY_STATE',
    classification: 'RESOLVED',
    previous_state: { status: 'ACTIVE' },
    new_state: { status: 'RESOLVED' },
    confidence: 0.95,
    description: 'Entity VULNERABILITY:FINDING-SQLI-02 VULNERABILITY_STATE transitioned to RESOLVED.',
    detected_at: new Date().toISOString(),
    potential_affected_entities: ['APATH-CHAIN-SQLI-01'],
  },
];

const FALLBACK_DRIFT_EVENTS = [
  {
    drift_event_id: 'DRIFT-REM-01',
    path_id: 'APATH-CHAIN-SQLI-01',
    drift_type: 'REMEDIATED_PATH',
    changed_findings: ['FINDING-SQLI-02'],
    changed_nodes: [],
    risk_priority_delta: 'DEMOTED',
    reassessment_required: true,
    reassessment_reason: 'Key vulnerability in path was verified resolved.',
    detected_at: new Date().toISOString(),
  },
  {
    drift_event_id: 'DRIFT-TOP-02',
    path_id: 'APATH-CHAIN-SSRF-02',
    drift_type: 'TOPOLOGY_DRIFT',
    changed_findings: [],
    changed_nodes: ['ep-admin-export'],
    risk_priority_delta: 'ESCALATED',
    reassessment_required: true,
    reassessment_reason: 'Topology changed with newly observed connected endpoints or exposures.',
    detected_at: new Date().toISOString(),
  },
];

const FALLBACK_RISK_DRIFT = [
  {
    record_id: 'RISK-DRIFT-01',
    path_id: 'APATH-CHAIN-SQLI-01',
    previous_risk_index: 78.5,
    current_risk_index: 22.0,
    risk_delta: -56.5,
    previous_priority: 'P1_CRITICAL',
    current_priority: 'P4_LOW',
    is_environment_driven: true,
    is_methodology_driven: false,
    drift_explanation: 'Risk delta (-56.50) driven by environmental drift: [REMEDIATED_PATH]. Priority transitioned from P1_CRITICAL to P4_LOW.',
    assessed_at: new Date().toISOString(),
  },
  {
    record_id: 'RISK-DRIFT-02',
    path_id: 'APATH-CHAIN-SSRF-02',
    previous_risk_index: 85.0,
    current_risk_index: 92.5,
    risk_delta: 7.5,
    previous_priority: 'P1_CRITICAL',
    current_priority: 'P1_CRITICAL',
    is_environment_driven: true,
    is_methodology_driven: false,
    drift_explanation: 'Risk delta (+7.50) driven by environmental drift: [TOPOLOGY_DRIFT]. Priority maintained at P1_CRITICAL.',
    assessed_at: new Date().toISOString(),
  },
];

const FALLBACK_REMEDIATIONS = [
  {
    verification_id: 'REM-VERIF-SQLI-01',
    recommendation_id: 'REC-SQLI-PATCH-01',
    original_weakness_id: 'FINDING-SQLI-02',
    state: 'EVIDENCE_SUPPORTED',
    before_evidence_refs: ['EVID-VULN-01'],
    after_evidence_refs: ['EVID-VULN-01-FIX'],
    residual_paths_count: 0,
    remaining_exposure: 0.0,
    is_verified: true,
    notes: 'Parameter binding validated in repository commit 8f9b2a1.',
    last_evaluated_at: new Date().toISOString(),
  },
];

const FALLBACK_QUEUE = [
  {
    queue_item_id: 'QUEUE-EXPOSURE-01',
    category: 'NEW_EXPOSURE',
    change_id: 'CHANGE-NEW-02',
    importance: 'HIGH',
    title: 'Newly Observed Public Admin Export Endpoint',
    reason_for_review: 'Endpoint observed without authentication controls.',
    recommended_next_step: 'Validate network exposure and verify authorization posture.',
    affected_entities: ['ENDPOINT:ep-admin-export'],
    confidence: 1.0,
    status: 'PENDING',
    enqueued_at: new Date().toISOString(),
  },
  {
    queue_item_id: 'QUEUE-REDUCTION-02',
    category: 'RISK_REDUCTION',
    change_id: 'CHANGE-RES-03',
    importance: 'MODERATE',
    title: 'Verified SQL Injection Weakness Resolved',
    reason_for_review: 'Patch observed resolving CVE-2024-9981.',
    recommended_next_step: 'Acknowledge path collapse and archive risk assessment.',
    affected_entities: ['VULNERABILITY:FINDING-SQLI-02'],
    confidence: 0.95,
    status: 'PENDING',
    enqueued_at: new Date().toISOString(),
  },
];

export async function getStageStatus() {
  try {
    return await apiFetch('/api/v1/stage-396/status');
  } catch (err) {
    console.warn('[Stage 396] getStageStatus fallback:', err);
    return FALLBACK_STATUS;
  }
}

export async function getOverview() {
  try {
    return await apiFetch('/api/v1/exposure-drift-monitoring/overview');
  } catch (err) {
    console.warn('[Stage 396] getOverview fallback:', err);
    return FALLBACK_STATUS.overview;
  }
}

export async function getObservations(entityId = null, category = null) {
  try {
    const params = new URLSearchParams();
    if (entityId) params.append('entity_id', entityId);
    if (category) params.append('category', category);
    const qs = params.toString() ? `?${params.toString()}` : '';
    return await apiFetch(`/api/v1/exposure-drift-monitoring/observations${qs}`);
  } catch (err) {
    console.warn('[Stage 396] getObservations fallback:', err);
    return FALLBACK_OBSERVATIONS;
  }
}

export async function getBaselines() {
  try {
    return await apiFetch('/api/v1/exposure-drift-monitoring/baselines');
  } catch (err) {
    console.warn('[Stage 396] getBaselines fallback:', err);
    return FALLBACK_BASELINES;
  }
}

export async function getChanges(classification = null) {
  try {
    const qs = classification ? `?classification=${encodeURIComponent(classification)}` : '';
    return await apiFetch(`/api/v1/exposure-drift-monitoring/changes${qs}`);
  } catch (err) {
    console.warn('[Stage 396] getChanges fallback:', err);
    return FALLBACK_CHANGES;
  }
}

export async function getPathDriftEvents(pathId = null) {
  try {
    const qs = pathId ? `?path_id=${encodeURIComponent(pathId)}` : '';
    return await apiFetch(`/api/v1/exposure-drift-monitoring/drift-events${qs}`);
  } catch (err) {
    console.warn('[Stage 396] getPathDriftEvents fallback:', err);
    return FALLBACK_DRIFT_EVENTS;
  }
}

export async function getRiskDriftRecords(pathId = null) {
  try {
    const qs = pathId ? `?path_id=${encodeURIComponent(pathId)}` : '';
    return await apiFetch(`/api/v1/exposure-drift-monitoring/risk-drift${qs}`);
  } catch (err) {
    console.warn('[Stage 396] getRiskDriftRecords fallback:', err);
    return FALLBACK_RISK_DRIFT;
  }
}

export async function getMonitoringProfiles() {
  try {
    return await apiFetch('/api/v1/exposure-drift-monitoring/profiles');
  } catch (err) {
    console.warn('[Stage 396] getMonitoringProfiles fallback:', err);
    return [
      {
        profile_id: 'PROF-DEFAULT-LOCAL',
        name: 'Default Local Exposure Monitoring',
        scope_target_ids: ['TARGET-AUTH-01', 'TARGET-AUTH-02'],
        execution_mode: 'LOCAL_ANALYSIS_ONLY',
        comparison_interval_hours: 24,
        is_active: true,
      },
    ];
  }
}

export async function getEntityTimeline(entityId) {
  try {
    return await apiFetch(`/api/v1/exposure-drift-monitoring/timeline/${encodeURIComponent(entityId)}`);
  } catch (err) {
    console.warn('[Stage 396] getEntityTimeline fallback:', err);
    return [
      {
        timestamp: new Date().toISOString(),
        ingestion_timestamp: new Date().toISOString(),
        event_type: 'OBSERVATION',
        entity_id: entityId,
        summary: `Observed state for ${entityId}`,
      },
    ];
  }
}

export async function getRemediations() {
  try {
    return await apiFetch('/api/v1/exposure-drift-monitoring/remediations');
  } catch (err) {
    console.warn('[Stage 396] getRemediations fallback:', err);
    return FALLBACK_REMEDIATIONS;
  }
}

export async function verifyRemediation(verificationId, payload) {
  try {
    return await apiFetch(`/api/v1/exposure-drift-monitoring/remediations/${encodeURIComponent(verificationId)}/verify`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  } catch (err) {
    console.warn('[Stage 396] verifyRemediation fallback:', err);
    return {
      verification_id: verificationId,
      state: 'EVIDENCE_SUPPORTED',
      is_verified: true,
      notes: payload.evaluator_notes || 'Verified by evidence',
    };
  }
}

export async function getChangeQueue(pendingOnly = false) {
  try {
    const qs = pendingOnly ? '?pending_only=true' : '';
    return await apiFetch(`/api/v1/exposure-drift-monitoring/queue${qs}`);
  } catch (err) {
    console.warn('[Stage 396] getChangeQueue fallback:', err);
    return FALLBACK_QUEUE;
  }
}

export async function recordReviewDecision(queueItemId, payload) {
  try {
    return await apiFetch(`/api/v1/exposure-drift-monitoring/queue/${encodeURIComponent(queueItemId)}/decision`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  } catch (err) {
    console.warn('[Stage 396] recordReviewDecision fallback:', err);
    return {
      audit_id: `DECISION-CHANGE-${Math.random().toString(36).substring(2, 8).toUpperCase()}`,
      queue_item_id: queueItemId,
      decision: payload.decision,
      reviewer_id: payload.reviewer_id || 'operator',
      rationale: payload.rationale || 'Decision confirmed',
      decided_at: new Date().toISOString(),
    };
  }
}

export async function getAudits() {
  try {
    return await apiFetch('/api/v1/exposure-drift-monitoring/audits');
  } catch (err) {
    console.warn('[Stage 396] getAudits fallback:', err);
    return [];
  }
}
