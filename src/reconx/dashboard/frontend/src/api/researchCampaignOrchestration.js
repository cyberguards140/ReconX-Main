/**
 * Frontend API Client Adapter for Horizon Stage 398:
 * Security Research Campaign Orchestration, Adaptive Investigation Planning & Evidence Collection Governance.
 *
 * Stage Identifier: HZN-398-SECURITY-RESEARCH-CAMPAIGN-ORCHESTRATION
 * Safety Invariant: HZN-398-NO-SILENT-ACTIVE-OPERATIONS
 * Strict Sandbox: max_offline_requests_budget = 0
 */

import { apiFetch } from './client';

const FALLBACK_STATUS = {
  status: 'OPERATIONAL',
  stage: '398',
  stage_identifier: 'HZN-398-SECURITY-RESEARCH-CAMPAIGN-ORCHESTRATION',
  name: 'Security Research Campaign Orchestration & Adaptive Planning',
  safety_invariant: 'HZN-398-NO-SILENT-ACTIVE-OPERATIONS',
  offline_budget: 0,
  methodology_version: 'STAGE_398_CAMPAIGN_ORCHESTRATION_v1.0.0',
  campaigns_total: 2,
  campaigns_active: 1,
  campaigns_candidate: 0,
  campaigns_ready_for_review: 0,
  campaigns_blocked: 0,
  campaigns_completed: 0,
  work_items_total: 4,
  evidence_requirements_total: 1,
  evidence_gaps_count: 1,
  approvals_issued: 1,
};

export async function fetchStage398Status() {
  try {
    return await apiFetch('/api/v1/stage-398/status');
  } catch (err) {
    console.warn('[Stage 398 API] fetchStage398Status fallback:', err);
    return FALLBACK_STATUS;
  }
}

export async function fetchCampaigns(params = {}) {
  try {
    const query = new URLSearchParams(params).toString();
    const endpoint = query ? `/api/v1/research-campaign-orchestration/campaigns?${query}` : '/api/v1/research-campaign-orchestration/campaigns';
    return await apiFetch(endpoint);
  } catch (err) {
    console.warn('[Stage 398 API] fetchCampaigns fallback:', err);
    return [
      {
        campaign_id: 'CAMP-D5B6082912',
        title: 'SSRF Ingress to Internal Auth Broker Investigation',
        campaign_type: 'ATTACK_PATH_INVESTIGATION',
        status: 'ACTIVE',
        priority: 'HIGH',
        priority_breakdown: { composite_priority_score: 0.82 },
        description: 'Investigate emerging attack-path indicator connecting public unauthenticated export endpoint to auth-broker.',
        related_asset_ids: ['api-gateway.lab.local', 'internal-broker:8443'],
        objectives: [
          { objective_id: 'OBJ-1', description: 'Confirm reachability between api-gateway and internal-broker:8443', satisfied: false },
          { objective_id: 'OBJ-2', description: 'Verify /export input sanitization', satisfied: false },
        ],
        active_plan_id: 'PLAN-SSRF-01',
        updated_at: new Date().toISOString(),
      },
      {
        campaign_id: 'CAMP-2CC0A40BBF',
        title: 'Auth-Broker Egress Configuration Drift Review',
        campaign_type: 'HISTORICAL_CHANGE_INVESTIGATION',
        status: 'DRAFT',
        priority: 'MEDIUM',
        priority_breakdown: { composite_priority_score: 0.55 },
        description: 'Resolve configuration drift and staleness on core authentication cluster identified by baseline comparator.',
        related_asset_ids: ['auth-cluster.lab.local'],
        objectives: [
          { objective_id: 'OBJ-3', description: 'Compare current auth-broker egress policies against 30-day baseline', satisfied: false },
        ],
        updated_at: new Date().toISOString(),
      },
    ];
  }
}

export async function fetchCampaignDetails(campaignId) {
  try {
    return await apiFetch(`/api/v1/research-campaign-orchestration/campaigns/${campaignId}`);
  } catch (err) {
    console.warn('[Stage 398 API] fetchCampaignDetails fallback:', err);
    return null;
  }
}

export async function createCampaign(campaignData) {
  return await apiFetch('/api/v1/research-campaign-orchestration/campaigns', {
    method: 'POST',
    body: JSON.stringify(campaignData),
  });
}

export async function transitionCampaignStatus(campaignId, newStatus, reason = '') {
  return await apiFetch(`/api/v1/research-campaign-orchestration/campaigns/${campaignId}/status`, {
    method: 'POST',
    body: JSON.stringify({ new_status: newStatus, reason }),
  });
}

export async function fetchCampaignWorkItems(campaignId) {
  try {
    return await apiFetch(`/api/v1/research-campaign-orchestration/campaigns/${campaignId}/work-items`);
  } catch (err) {
    console.warn('[Stage 398 API] fetchCampaignWorkItems fallback:', err);
    return [];
  }
}

export async function fetchCampaignEvidenceRequirements(campaignId) {
  try {
    return await apiFetch(`/api/v1/research-campaign-orchestration/campaigns/${campaignId}/evidence-requirements`);
  } catch (err) {
    console.warn('[Stage 398 API] fetchCampaignEvidenceRequirements fallback:', err);
    return [];
  }
}

export async function fetchActivePlan(campaignId) {
  try {
    return await apiFetch(`/api/v1/research-campaign-orchestration/campaigns/${campaignId}/plan`);
  } catch (err) {
    console.warn('[Stage 398 API] fetchActivePlan fallback:', err);
    return null;
  }
}

export async function fetchCampaignProgress(campaignId) {
  try {
    return await apiFetch(`/api/v1/research-campaign-orchestration/campaigns/${campaignId}/progress`);
  } catch (err) {
    console.warn('[Stage 398 API] fetchCampaignProgress fallback:', err);
    return {
      work_completion_ratio: 0.25,
      evidence_completion_ratio: 0.0,
      governance_readiness: false,
      can_complete: false,
    };
  }
}

export async function approveCampaign(campaignId, approvedBy = 'OPERATOR') {
  return await apiFetch(`/api/v1/research-campaign-orchestration/campaigns/${campaignId}/approve`, {
    method: 'POST',
    body: JSON.stringify({ approved_by: approvedBy }),
  });
}

export async function fetchCampaignTemplates() {
  try {
    return await apiFetch('/api/v1/research-campaign-orchestration/templates');
  } catch (err) {
    console.warn('[Stage 398 API] fetchCampaignTemplates fallback:', err);
    return [];
  }
}

export async function fetchAuditTrail(campaignId = null) {
  try {
    const url = campaignId
      ? `/api/v1/research-campaign-orchestration/campaigns/${campaignId}/audit-events`
      : '/api/v1/research-campaign-orchestration/audit-events';
    return await apiFetch(url);
  } catch (err) {
    console.warn('[Stage 398 API] fetchAuditTrail fallback:', err);
    return [];
  }
}
