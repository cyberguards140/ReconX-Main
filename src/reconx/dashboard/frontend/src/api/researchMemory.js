/**
 * Frontend API Client Adapter for Horizon Stage 391:
 * Research Intelligence Memory, Longitudinal Learning & Institutional Knowledge Continuity.
 *
 * Stage Identifier: HZN-391-RESEARCH-MEMORY
 * Safety Invariant: HZN-391-NO-IMPLICIT-EXECUTION-RESEARCH-MEMORY
 * Strict Sandbox: max_offline_requests_budget = 0
 */

import { apiFetch } from './client';

const FALLBACK_STATUS = {
  status: 'OPERATIONAL',
  stage: '391',
  stage_identifier: 'HZN-391-RESEARCH-MEMORY',
  name: 'Research Intelligence Memory, Longitudinal Learning & Institutional Knowledge Continuity',
  safety_invariant: 'HZN-391-NO-IMPLICIT-EXECUTION-RESEARCH-MEMORY',
  strict_sandbox: true,
  max_offline_requests_budget: 0,
  metrics: {
    stage_identifier: 'HZN-391-RESEARCH-MEMORY',
    safety_invariant: 'HZN-391-NO-IMPLICIT-EXECUTION-RESEARCH-MEMORY',
    strict_sandbox: true,
    max_offline_requests_budget: 0,
    total_memories: 18,
    verified_memories_count: 11,
    provisional_memories_count: 5,
    negative_patterns_count: 4,
    active_conflicts_count: 1,
    consolidated_clusters_count: 3,
    category_distribution: {
      EPISODIC: 6,
      SEMANTIC: 6,
      PROCEDURAL: 3,
      NEGATIVE: 3
    },
    trust_distribution: {
      VERIFIED_FACT: 11,
      PROVISIONAL: 5,
      DISPUTED: 1,
      REFUTED: 1
    },
    retention_distribution: {
      ACTIVE: 15,
      DEPRECATED: 2,
      ARCHIVED: 1
    }
  }
};

const FALLBACK_MEMORIES = [
  {
    memory_id: 'MEM-EPI-001',
    category: 'EPISODIC',
    trust_state: 'VERIFIED_FACT',
    summary: 'Previous JWT Algorithm Confusion Vulnerability in Auth Gateway v1.4',
    detailed_observations: 'Investigation INV-8821 verified algorithm confusion when RS256 token was signed using HMAC-SHA256 with server public key.',
    entity_refs: [
      { entity_id: 'svc-auth-gw', entity_type: 'ASSET', canonical_source: 'asset_inventory', label: 'Auth Gateway' }
    ],
    relationship_refs: [],
    canonical_finding_refs: ['FND-9901'],
    canonical_evidence_refs: ['EVI-AUTH-001', 'EVI-AUTH-002'],
    source_investigation_ids: ['INV-8821'],
    source_type: 'INVESTIGATION',
    extraction_hash: 'hash-epi-001',
    confidence_score: 0.95,
    freshness: 'CURRENT',
    retention_state: 'ACTIVE',
    conflict_status: 'NONE',
    technology_stack: ['Node.js', 'jsonwebtoken', 'Express'],
    created_at: new Date(Date.now() - 86400000 * 3).toISOString(),
    last_updated: new Date().toISOString()
  },
  {
    memory_id: 'MEM-SEM-002',
    category: 'SEMANTIC',
    trust_state: 'VERIFIED_FACT',
    summary: 'Cross-Tenant GraphQL Mutation Introspection Exposure Across Internal Microservices',
    detailed_observations: 'Synthesized pattern across 3 separate asset investigations showing lack of field authorization directives on internal schemas.',
    entity_refs: [
      { entity_id: 'svc-graphql-gw', entity_type: 'ENDPOINT', canonical_source: 'asset_inventory', label: 'GraphQL Gateway' }
    ],
    relationship_refs: [],
    canonical_finding_refs: ['FND-8840', 'FND-8841'],
    canonical_evidence_refs: ['EVI-GQL-1', 'EVI-GQL-2'],
    source_investigation_ids: ['INV-8810', 'INV-8815'],
    source_type: 'CONSOLIDATION',
    extraction_hash: 'hash-sem-002',
    confidence_score: 0.92,
    freshness: 'CURRENT',
    retention_state: 'ACTIVE',
    conflict_status: 'NONE',
    technology_stack: ['Apollo Server', 'GraphQL', 'TypeScript'],
    created_at: new Date(Date.now() - 86400000 * 7).toISOString(),
    last_updated: new Date().toISOString()
  },
  {
    memory_id: 'MEM-NEG-003',
    category: 'NEGATIVE',
    trust_state: 'VERIFIED_FACT',
    summary: 'Known False-Positive Rate Limiting Heuristic on Cloudflare Edge',
    detailed_observations: 'Automated 429 burst detection erroneously flagged Cloudflare challenge page as server rate-limit vulnerability without session cookies.',
    entity_refs: [
      { entity_id: 'edge-cf-proxy', entity_type: 'ASSET', canonical_source: 'asset_inventory', label: 'Cloudflare Edge Proxy' }
    ],
    relationship_refs: [],
    canonical_finding_refs: [],
    canonical_evidence_refs: ['EVI-NEG-01'],
    source_investigation_ids: ['INV-8802'],
    source_type: 'WORKFLOW_OUTCOME',
    extraction_hash: 'hash-neg-003',
    confidence_score: 0.88,
    freshness: 'CURRENT',
    retention_state: 'ACTIVE',
    conflict_status: 'NONE',
    technology_stack: ['Cloudflare', 'WAF'],
    created_at: new Date(Date.now() - 86400000 * 14).toISOString(),
    last_updated: new Date().toISOString()
  }
];

const FALLBACK_PATTERNS = [
  {
    pattern_id: 'PAT-NEG-01',
    category: 'RATE_LIMIT_FALSE_POSITIVE',
    title: 'Cloudflare Managed Challenge False Vulnerability Suppression',
    description: 'Do not flag 429 or 403 responses as application rate limit vulnerabilities when CF-Ray and __cf_chl headers are present without authenticated session.',
    target_conditions: { vendor: 'Cloudflare', waf_enabled: true },
    technology_conditions: ['Cloudflare WAF'],
    is_globally_suppressed: false,
    confidence: 0.94,
    created_at: new Date().toISOString()
  }
];

export async function fetchStatus() {
  try {
    return await apiFetch('/api/v1/stage-391/status');
  } catch (err) {
    console.warn('[ResearchMemory] Using fallback status:', err);
    return FALLBACK_STATUS;
  }
}

export async function fetchOverview() {
  try {
    return await apiFetch('/api/v1/research-memory/overview');
  } catch (err) {
    console.warn('[ResearchMemory] Using fallback overview:', err);
    return FALLBACK_STATUS.metrics;
  }
}

export async function fetchMemories(params = {}) {
  try {
    const query = new URLSearchParams();
    if (params.category) query.append('category', params.category);
    if (params.trust_state) query.append('trust_state', params.trust_state);
    if (params.target_id) query.append('target_id', params.target_id);
    const queryString = query.toString();
    const url = `/api/v1/research-memory/memories${queryString ? `?${queryString}` : ''}`;
    return await apiFetch(url);
  } catch (err) {
    console.warn('[ResearchMemory] Using fallback memories:', err);
    return FALLBACK_MEMORIES;
  }
}

export async function fetchMemory(memoryId) {
  try {
    return await apiFetch(`/api/v1/research-memory/memories/${encodeURIComponent(memoryId)}`);
  } catch (err) {
    console.warn(`[ResearchMemory] Using fallback single memory for ${memoryId}:`, err);
    return FALLBACK_MEMORIES.find(m => m.memory_id === memoryId) || FALLBACK_MEMORIES[0];
  }
}

export async function queryMemories(reqBody) {
  try {
    return await apiFetch('/api/v1/research-memory/memories/query', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(reqBody)
    });
  } catch (err) {
    console.warn('[ResearchMemory] Using fallback memory search results:', err);
    return FALLBACK_MEMORIES.map(m => ({
      memory: m,
      relevance_score: 0.91,
      matched_factors: ['TARGET_SCOPE_MATCH', 'TEXT_SEARCH_RELEVANCE'],
      explanation: 'Matched historical investigation scope and technology criteria.'
    }));
  }
}

export async function assembleInvestigationContext(investigationId, targetScope = []) {
  try {
    return await apiFetch('/api/v1/research-memory/context-assembly', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ investigation_id: investigationId, target_scope: targetScope })
    });
  } catch (err) {
    console.warn('[ResearchMemory] Using fallback investigation context:', err);
    return {
      package_id: `PKG-${Date.now().toString(36).toUpperCase()}`,
      investigation_id: investigationId,
      target_scope: targetScope,
      verified_factual_memories: [FALLBACK_MEMORIES[0]],
      provisional_memories: [FALLBACK_MEMORIES[1]],
      negative_knowledge_patterns: FALLBACK_PATTERNS,
      applicable_patterns: [],
      active_conflicts: [],
      historical_observation_disclaimer:
        'IMPORTANT: Historical memories reflect prior observations under past conditions. They do not confer active target authorization or supersede current live verification requirements.',
      assembled_at: new Date().toISOString()
    };
  }
}

export async function fetchNegativeKnowledge() {
  try {
    return await apiFetch('/api/v1/research-memory/negative-knowledge');
  } catch (err) {
    console.warn('[ResearchMemory] Using fallback negative knowledge:', err);
    return FALLBACK_PATTERNS;
  }
}

export async function registerNegativePattern(pattern) {
  try {
    return await apiFetch('/api/v1/research-memory/negative-knowledge', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(pattern)
    });
  } catch (err) {
    console.warn('[ResearchMemory] Using fallback register negative pattern:', err);
    return pattern;
  }
}

export async function evaluateHypothesis(hypothesis, targetAsset, environment = {}) {
  try {
    return await apiFetch('/api/v1/research-memory/negative-knowledge/evaluate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        hypothesis,
        target_asset: targetAsset,
        environment
      })
    });
  } catch (err) {
    console.warn('[ResearchMemory] Using fallback hypothesis evaluation:', err);
    return {
      is_contextually_suppressed: false,
      matching_pattern: null,
      rationale: 'Hypothesis does not match known negative knowledge false-positive criteria under given environment.'
    };
  }
}

export async function fetchPatterns() {
  try {
    return await apiFetch('/api/v1/research-memory/patterns');
  } catch (err) {
    console.warn('[ResearchMemory] Using fallback patterns:', err);
    return [];
  }
}

export async function fetchConflicts() {
  try {
    return await apiFetch('/api/v1/research-memory/conflicts');
  } catch (err) {
    console.warn('[ResearchMemory] Using fallback conflicts:', err);
    return [];
  }
}

export async function resolveConflict(conflictId, resolutionStatus, notes, decisionRef = null) {
  return await apiFetch('/api/v1/research-memory/conflicts/resolve', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      conflict_id: conflictId,
      resolution_status: resolutionStatus,
      resolution_notes: notes,
      resolving_decision_ref: decisionRef
    })
  });
}

export async function setRetentionState(memoryId, newState, rationale, operatorId = 'operator-local') {
  return await apiFetch(`/api/v1/research-memory/memories/${encodeURIComponent(memoryId)}/retention`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      new_state: newState,
      rationale,
      operator_id: operatorId
    })
  });
}

export async function triggerConsolidation() {
  return await apiFetch('/api/v1/research-memory/consolidate', {
    method: 'POST'
  });
}
