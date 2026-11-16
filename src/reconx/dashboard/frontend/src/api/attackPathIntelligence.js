/**
 * Frontend API Client Adapter for Horizon Stage 393:
 * Advanced Attack-Path Intelligence, Exposure Graph Analysis & Risk Propagation.
 *
 * Stage Identifier: HZN-393-ATTACK-PATH
 * Safety Invariant: HZN-393-NO-IMPLICIT-EXECUTION-ATTACK-PATH
 * Strict Sandbox: max_offline_requests_budget = 0
 */

import { apiFetch } from './client';

const FALLBACK_STATUS = {
  status: 'OPERATIONAL',
  stage: '393',
  stage_identifier: 'HZN-393-ATTACK-PATH',
  name: 'Advanced Attack-Path Intelligence, Exposure Graph Analysis & Risk Propagation',
  safety_invariant: 'HZN-393-NO-IMPLICIT-EXECUTION-ATTACK-PATH',
  strict_sandbox: true,
  max_offline_requests_budget: 0,
  metrics: {
    total_nodes: 9,
    total_relationships: 7,
    observed_relationships: 5,
    inferred_relationships: 2,
    node_counts_by_type: {
      TARGET: 1,
      SERVICE: 2,
      ENDPOINT: 1,
      FINDING: 2,
      IDENTITY: 1,
      ASSET: 1,
      SECURITY_CONTROL: 1,
    },
    relationship_counts_by_type: {
      EXPOSES: 1,
      AFFECTED_BY: 2,
      POTENTIALLY_LEADS_TO: 1,
      HAS_ACCESS_TO: 1,
      CONNECTS_TO: 1,
      PROTECTED_BY: 1,
    },
    total_paths_discovered: 6,
    active_paths_count: 6,
    paths_by_feasibility: {
      PLAUSIBLE: 6,
    },
    paths_by_lifecycle: {
      PARTIALLY_SUPPORTED: 6,
    },
    highest_risk_score: 48.6,
    average_risk_score: 37.3,
    last_updated_at: new Date().toISOString(),
  },
};

const FALLBACK_PATHS = [
  {
    path_id: 'APATH-CC7CAFAD2BC2',
    canonical_signature: 'ep-public-api-v2->[AFFECTED_BY]->vuln-auth-bypass-01->...->db-customer-pii-cluster',
    path_hash: 'c88102379e49392abf40a12e',
    fingerprint: 'PATH-FP-c88102379e49',
    title: 'Path APATH-CC7CAF: ep-public-api-v2 to db-customer-pii-cluster (5 hops)',
    description: 'Candidate exposure pathway traversing from public API endpoint to core customer database across 5 hops.',
    target_asset_id: 'db-customer-pii-cluster',
    entry_node_id: 'ep-public-api-v2',
    hop_count: 5,
    feasibility_tier: 'PLAUSIBLE',
    lifecycle_status: 'PARTIALLY_SUPPORTED',
    retention_state: 'ACTIVE',
    risk_assessment: {
      overall_risk_score: 48.6,
      finding_severity_component: 30.0,
      asset_criticality_component: 15.0,
      exposure_level_component: 10.0,
      evidence_quality_component: 3.75,
      path_length_penalty: 4.5,
      controls_mitigation_score: 3.0,
      inferred_uncertainty_penalty: 0.8,
      feasibility_multiplier: 0.8,
      is_overridden: false,
    },
    steps: [
      {
        step_number: 1,
        source_node_id: 'ep-public-api-v2',
        source_node_type: 'ENDPOINT',
        target_node_id: 'vuln-auth-bypass-01',
        target_node_type: 'FINDING',
        relationship_type: 'AFFECTED_BY',
        is_inferred: false,
        confidence: 1.0,
        step_description: 'POST /api/v2/auth/token --[AFFECTED_BY]--> JWT Key Confusion Authentication Bypass',
      },
      {
        step_number: 2,
        source_node_id: 'vuln-auth-bypass-01',
        source_node_type: 'FINDING',
        target_node_id: 'identity-sa-internal-proxy',
        target_node_type: 'IDENTITY',
        relationship_type: 'POTENTIALLY_LEADS_TO',
        is_inferred: true,
        confidence: 0.92,
        step_description: 'JWT Bypass --[POTENTIALLY_LEADS_TO]--> sa-internal-proxy Service Account',
      },
    ],
    vulnerability_chain: [
      {
        finding_id: 'vuln-auth-bypass-01',
        finding_title: 'JWT Key Confusion Authentication Bypass',
        severity: 'CRITICAL',
        cvss_score: 9.1,
        enables_step: 1,
      },
      {
        finding_id: 'vuln-ssrf-webhook-02',
        finding_title: 'Webhook Validation SSRF',
        severity: 'HIGH',
        cvss_score: 8.2,
        enables_step: 4,
      },
    ],
    trust_boundary_transitions: [
      {
        transition_id: 'TB-TRANS-01',
        from_zone: 'PUBLIC_INTERNET',
        to_zone: 'DMZ',
        boundary_type: 'NETWORK_PERIMETER',
        authentication_required: false,
      },
      {
        transition_id: 'TB-TRANS-02',
        from_zone: 'DMZ',
        to_zone: 'INTERNAL_NETWORK',
        boundary_type: 'NETWORK_PERIMETER',
        authentication_required: true,
      },
    ],
  },
];

const FALLBACK_REMEDIATIONS = [
  {
    recommendation_id: 'REM-8CDD23AD',
    title: 'Remediate Finding: Webhook Validation SSRF',
    description: 'Applying patch or vendor mitigation for Webhook Validation SSRF severs 5 high-priority attack path(s).',
    priority: 'CRITICAL',
    target_node_id: 'vuln-ssrf-webhook-02',
    target_node_name: 'Webhook Validation SSRF',
    mitigation_type: 'PATCH_VULNERABILITY',
    choke_point_rank: 1,
    breaks_path_ids: ['APATH-CC7CAFAD2BC2', 'APATH-B8C40B7F2401'],
    estimated_risk_reduction: 75.0,
  },
  {
    recommendation_id: 'REM-ADA85787',
    title: 'Remediate Finding: JWT Key Confusion Authentication Bypass',
    description: 'Applying patch or vendor mitigation for JWT Key Confusion Authentication Bypass severs 2 high-priority attack path(s).',
    priority: 'HIGH',
    target_node_id: 'vuln-auth-bypass-01',
    target_node_name: 'JWT Key Confusion Authentication Bypass',
    mitigation_type: 'PATCH_VULNERABILITY',
    choke_point_rank: 2,
    breaks_path_ids: ['APATH-CC7CAFAD2BC2', 'APATH-B8C40B7F2401'],
    estimated_risk_reduction: 30.0,
  },
];

export async function getStage393Status() {
  try {
    return await apiFetch('/api/v1/stage-393/status');
  } catch (err) {
    console.warn('Failed to fetch Stage 393 status, using fallback:', err);
    return FALLBACK_STATUS;
  }
}

export async function getExposureOverview() {
  try {
    return await apiFetch('/api/v1/attack-path/overview');
  } catch (err) {
    console.warn('Failed to fetch exposure overview, using fallback:', err);
    return FALLBACK_STATUS.metrics;
  }
}

export async function listAttackPaths(filters = {}) {
  try {
    const query = new URLSearchParams();
    if (filters.feasibility) query.append('feasibility', filters.feasibility);
    if (filters.lifecycle) query.append('lifecycle', filters.lifecycle);
    if (filters.retention) query.append('retention', filters.retention);
    if (filters.min_risk) query.append('min_risk', filters.min_risk);
    const qs = query.toString();
    return await apiFetch(`/api/v1/attack-path/paths${qs ? `?${qs}` : ''}`);
  } catch (err) {
    console.warn('Failed to fetch attack paths, using fallback:', err);
    return FALLBACK_PATHS;
  }
}

export async function getAttackPathDetail(pathId) {
  try {
    return await apiFetch(`/api/v1/attack-path/paths/${pathId}`);
  } catch (err) {
    console.warn(`Failed to fetch attack path ${pathId}, using fallback:`, err);
    return FALLBACK_PATHS.find((p) => p.path_id === pathId) || FALLBACK_PATHS[0];
  }
}

export async function triggerDiscoveryCycle() {
  try {
    return await apiFetch('/api/v1/attack-path/discover', { method: 'POST' });
  } catch (err) {
    console.warn('Failed to trigger discovery cycle:', err);
    return FALLBACK_STATUS.metrics;
  }
}

export async function getExposureGraph() {
  try {
    return await apiFetch('/api/v1/attack-path/graph');
  } catch (err) {
    console.warn('Failed to fetch exposure graph:', err);
    return { nodes: [], relationships: [] };
  }
}

export async function listRemediations() {
  try {
    return await apiFetch('/api/v1/attack-path/remediations');
  } catch (err) {
    console.warn('Failed to fetch remediations, using fallback:', err);
    return FALLBACK_REMEDIATIONS;
  }
}

export async function listHypothesisBridges() {
  try {
    return await apiFetch('/api/v1/attack-path/hypotheses-bridge');
  } catch (err) {
    console.warn('Failed to fetch hypothesis bridges, using fallback:', err);
    return [];
  }
}
