/**
 * Frontend API Client Adapter for Horizon Stage 388:
 * Unified Research Intelligence, Cross-Domain Correlation & Knowledge-Driven Discovery.
 *
 * Stage Identifier: HZN-388-RESEARCH-INTELLIGENCE
 * Safety Invariant: HZN-388-NO-IMPLICIT-EXECUTION-RESEARCH-INTEL
 * Strict Sandbox: max_offline_requests_budget = 0
 */

import { apiFetch } from './client';

const FALLBACK_STATUS = {
  status: 'OPERATIONAL',
  stage: 'Stage 388',
  stage_identifier: 'HZN-388-RESEARCH-INTELLIGENCE',
  safety_invariant: 'HZN-388-NO-IMPLICIT-EXECUTION-RESEARCH-INTEL',
  strict_sandbox: true,
  max_offline_requests_budget: 0,
  total_indexed_entities: 18,
  total_relationships: 24,
  verified_relationships: 16,
  vulnerability_chains: 3,
  open_contradictions: 2,
  research_insights: 5
};

const FALLBACK_OVERVIEW = {
  total_indexed_entities: 18,
  total_relationships: 24,
  verified_relationships_count: 16,
  pending_correlation_reviews_count: 4,
  vulnerability_chains_count: 3,
  research_insights_count: 5,
  open_contradictions_count: 2,
  relevant_historical_investigations_count: 6,
  entity_counts_by_type: {
    asset: 4,
    service: 5,
    technology: 3,
    vulnerability: 4,
    evidence: 2
  },
  relationship_counts_by_type: {
    runs_service: 5,
    uses_technology: 4,
    exhibits_vulnerability: 4,
    affects_asset: 4,
    subdomain_of: 3,
    supported_by_evidence: 4
  },
  evaluated_at: new Date().toISOString()
};

const FALLBACK_ENTITIES = [
  {
    entity_id: 'ENT-ASSET-01',
    entity_type: 'asset',
    canonical_name: 'api.target-lab.internal',
    native_id: 'AST-001',
    aliases: ['target-api-prod', '10.0.0.15'],
    domain_attributes: { environment: 'production', ip: '10.0.0.15' }
  },
  {
    entity_id: 'ENT-SERVICE-01',
    entity_type: 'service',
    canonical_name: 'HTTPS:443 (nginx/1.24)',
    native_id: 'SRV-001',
    aliases: ['nginx-ssl'],
    domain_attributes: { port: 443, protocol: 'tcp', service: 'https' }
  },
  {
    entity_id: 'ENT-VULN-01',
    entity_type: 'vulnerability',
    canonical_name: 'CVE-2023-44487 HTTP/2 Rapid Reset',
    native_id: 'VULN-001',
    aliases: ['HTTP/2 Rapid Reset DoS'],
    domain_attributes: { cve: 'CVE-2023-44487', cvss: 7.5 }
  }
];

const FALLBACK_CHAINS = [
  {
    chain_id: 'CHN-01',
    title: 'Exposed Management Interface to Unauthenticated Path Traversal',
    severity: 'critical',
    composite_impact: 'Arbitrary local file read leading to API secret disclosure',
    confidence_score: 0.92,
    verification_status: 'PARTIALLY_VERIFIED',
    steps: [
      {
        step_number: 1,
        source_entity: { entity_id: 'ENT-ASSET-01', canonical_name: 'api.target-lab.internal', entity_type: 'asset' },
        target_entity: { entity_id: 'ENT-SERVICE-01', canonical_name: 'HTTPS:443 (nginx)', entity_type: 'service' },
        description: 'Exposed API endpoint routes to internal administration panel'
      },
      {
        step_number: 2,
        source_entity: { entity_id: 'ENT-SERVICE-01', canonical_name: 'HTTPS:443 (nginx)', entity_type: 'service' },
        target_entity: { entity_id: 'ENT-VULN-01', canonical_name: 'Path Traversal in /debug', entity_type: 'vulnerability' },
        description: 'Debug endpoint vulnerable to unauthenticated path traversal'
      }
    ],
    recommended_investigation_playbook: 'PBK-PATH-TRAVERSAL-VALIDATION'
  }
];

const FALLBACK_CONTRADICTIONS = [
  {
    contradiction_id: 'CTD-01',
    severity: 'MEDIUM',
    status: 'OPEN',
    description: 'Port 8443 reported CLOSED by TCP probe but OPEN in active TLS certificate dump',
    entity_refs: [
      { entity_id: 'ENT-ASSET-01', canonical_name: 'api.target-lab.internal', entity_type: 'asset' }
    ],
    divergent_observations: [
      { source: 'TCP Port Probe', status: 'CLOSED', timestamp: '2026-10-30T10:00:00Z' },
      { source: 'TLS Cert Telemetry', status: 'OPEN', timestamp: '2026-10-31T14:00:00Z' }
    ],
    recommended_resolution: 'Perform targeted banner check or re-probe TCP with SNI header'
  }
];

const FALLBACK_INSIGHTS = [
  {
    insight_id: 'INS-01',
    category: 'VULNERABILITY_CHAIN',
    title: 'Composite Attack Surface on Authentication Boundary',
    summary: 'Correlated path traversal and exposed debug interface suggest authorization bypass opportunity.',
    confidence_score: 0.88,
    status: 'ACTIONABLE',
    affected_entities: [
      { entity_id: 'ENT-ASSET-01', canonical_name: 'api.target-lab.internal', entity_type: 'asset' }
    ],
    suggested_actions: ['Execute controlled reproduction with PBK-PATH-TRAVERSAL-VALIDATION in isolated environment']
  }
];

export async function fetchResearchIntelligenceStatus() {
  try {
    return await apiFetch('/api/v1/research-intelligence/status');
  } catch (err) {
    console.warn('[Stage388] Using fallback status:', err);
    return FALLBACK_STATUS;
  }
}

export async function fetchResearchIntelligenceOverview() {
  try {
    return await apiFetch('/api/v1/research-intelligence/overview');
  } catch (err) {
    console.warn('[Stage388] Using fallback overview:', err);
    return FALLBACK_OVERVIEW;
  }
}

export async function fetchResolvedEntities(type = null, search = null) {
  try {
    const params = new URLSearchParams();
    if (type) params.append('entity_type', type);
    if (search) params.append('search', search);
    const qs = params.toString() ? `?${params.toString()}` : '';
    return await apiFetch(`/api/v1/research-intelligence/entities${qs}`);
  } catch (err) {
    console.warn('[Stage388] Using fallback entities:', err);
    return FALLBACK_ENTITIES;
  }
}

export async function fetchResolutionCandidates() {
  try {
    return await apiFetch('/api/v1/research-intelligence/candidates');
  } catch (err) {
    console.warn('[Stage388] Using fallback candidates:', err);
    return [];
  }
}

export async function reviewResolutionCandidate(candidateId, decision, notes = '') {
  return await apiFetch(`/api/v1/research-intelligence/candidates/${encodeURIComponent(candidateId)}/review`, {
    method: 'POST',
    body: JSON.stringify({ decision, notes })
  });
}

export async function fetchCrossDomainRelationships(entityId = null, type = null, status = null) {
  try {
    const params = new URLSearchParams();
    if (entityId) params.append('entity_id', entityId);
    if (type) params.append('relationship_type', type);
    if (status) params.append('status', status);
    const qs = params.toString() ? `?${params.toString()}` : '';
    return await apiFetch(`/api/v1/research-intelligence/relationships${qs}`);
  } catch (err) {
    console.warn('[Stage388] Using fallback relationships:', err);
    return [];
  }
}

export async function fetchBoundedNeighborhood(query) {
  return await apiFetch('/api/v1/research-intelligence/neighborhood', {
    method: 'POST',
    body: JSON.stringify(query)
  });
}

export async function fetchVulnerabilityChains(severity = null, status = null) {
  try {
    const params = new URLSearchParams();
    if (severity) params.append('severity', severity);
    if (status) params.append('status', status);
    const qs = params.toString() ? `?${params.toString()}` : '';
    return await apiFetch(`/api/v1/research-intelligence/chains${qs}`);
  } catch (err) {
    console.warn('[Stage388] Using fallback chains:', err);
    return FALLBACK_CHAINS;
  }
}

export async function fetchContradictions(severity = null, status = null) {
  try {
    const params = new URLSearchParams();
    if (severity) params.append('severity', severity);
    if (status) params.append('status', status);
    const qs = params.toString() ? `?${params.toString()}` : '';
    return await apiFetch(`/api/v1/research-intelligence/contradictions${qs}`);
  } catch (err) {
    console.warn('[Stage388] Using fallback contradictions:', err);
    return FALLBACK_CONTRADICTIONS;
  }
}

export async function reviewContradiction(contradictionId, status, notes = '') {
  return await apiFetch(`/api/v1/research-intelligence/contradictions/${encodeURIComponent(contradictionId)}/review`, {
    method: 'POST',
    body: JSON.stringify({ status, notes })
  });
}

export async function fetchResearchInsights(category = null, status = null) {
  try {
    const params = new URLSearchParams();
    if (category) params.append('category', category);
    if (status) params.append('status', status);
    const qs = params.toString() ? `?${params.toString()}` : '';
    return await apiFetch(`/api/v1/research-intelligence/insights${qs}`);
  } catch (err) {
    console.warn('[Stage388] Using fallback insights:', err);
    return FALLBACK_INSIGHTS;
  }
}

export async function reviewResearchInsight(insightId, decision, notes = '') {
  return await apiFetch(`/api/v1/research-intelligence/insights/${encodeURIComponent(insightId)}/review`, {
    method: 'POST',
    body: JSON.stringify({ decision, notes })
  });
}

export async function queryHistoricalResearch(params = {}) {
  try {
    const urlParams = new URLSearchParams();
    if (params.asset) urlParams.append('asset', params.asset);
    if (params.technology) urlParams.append('technology', params.technology);
    if (params.category) urlParams.append('category', params.category);
    if (params.fingerprint) urlParams.append('fingerprint', params.fingerprint);
    const qs = urlParams.toString() ? `?${urlParams.toString()}` : '';
    return await apiFetch(`/api/v1/research-intelligence/history/query${qs}`);
  } catch (err) {
    console.warn('[Stage388] Using fallback history:', err);
    return [];
  }
}
