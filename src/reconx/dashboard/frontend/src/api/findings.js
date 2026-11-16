/**
 * Findings API Client Adapter for Stage 368: Unified Finding Intelligence & Vulnerability Lifecycle
 *
 * Connects frontend views and investigation workspaces to authoritative backend finding APIs,
 * lifecycle state transitions, cryptographic evidence records, and historical comparisons.
 */

import { apiFetch } from './client';

/**
 * Fetch paginated canonical findings with multi-dimensional filtering.
 */
export async function fetchFindings({
  projectId = null,
  severity = 'ALL',
  confidence = 'ALL',
  lifecycleStatus = 'ALL',
  validationStatus = 'ALL',
  target = '',
  search = '',
  limit = 100,
  offset = 0,
} = {}) {
  const query = new URLSearchParams();
  if (projectId) query.append('project_id', projectId);
  if (severity && severity !== 'ALL') query.append('severity', severity);
  if (confidence && confidence !== 'ALL') query.append('confidence', confidence);
  if (lifecycleStatus && lifecycleStatus !== 'ALL') query.append('lifecycle_status', lifecycleStatus);
  if (validationStatus && validationStatus !== 'ALL') query.append('validation_status', validationStatus);
  if (target && target.trim()) query.append('target', target.trim());
  if (search && search.trim()) query.append('search', search.trim());
  query.append('limit', String(limit));
  query.append('offset', String(offset));

  const res = await apiFetch(`/api/v1/findings?${query.toString()}`);
  if (!res.ok) {
    throw new Error(`Failed to fetch canonical findings: HTTP ${res.status}`);
  }
  return await res.json();
}

/**
 * Fetch full canonical finding detail.
 */
export async function fetchFinding(findingId) {
  if (!findingId) return null;
  const res = await apiFetch(`/api/v1/findings/${encodeURIComponent(findingId)}`);
  if (!res.ok) {
    throw new Error(`Failed to fetch finding '${findingId}': HTTP ${res.status}`);
  }
  return await res.json();
}

/**
 * Fetch cryptographic evidence hashes and references for a finding.
 */
export async function fetchFindingEvidence(findingId) {
  if (!findingId) return { evidence_refs: [], observation_refs: [] };
  const res = await apiFetch(`/api/v1/findings/${encodeURIComponent(findingId)}/evidence`);
  if (!res.ok) {
    throw new Error(`Failed to fetch evidence for '${findingId}': HTTP ${res.status}`);
  }
  return await res.json();
}

/**
 * Fetch topological relationships for a finding.
 */
export async function fetchFindingRelationships(findingId) {
  if (!findingId) return [];
  const res = await apiFetch(`/api/v1/findings/${encodeURIComponent(findingId)}/relationships`);
  if (!res.ok) {
    throw new Error(`Failed to fetch relationships for '${findingId}': HTTP ${res.status}`);
  }
  return await res.json();
}

/**
 * Fetch lifecycle state transition audit history for a finding.
 */
export async function fetchFindingHistory(findingId) {
  if (!findingId) return [];
  const res = await apiFetch(`/api/v1/findings/${encodeURIComponent(findingId)}/history`);
  if (!res.ok) {
    throw new Error(`Failed to fetch history for '${findingId}': HTTP ${res.status}`);
  }
  return await res.json();
}

/**
 * Request a validated lifecycle state transition.
 */
export async function transitionFindingState(findingId, {
  toState,
  reason,
  actor = 'analyst',
  evidenceRefs = [],
  validationOutcome = null,
}) {
  const res = await apiFetch(`/api/v1/findings/${encodeURIComponent(findingId)}/transition`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      to_state: toState,
      reason,
      actor,
      evidence_refs: evidenceRefs,
      validation_outcome: validationOutcome,
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Transition failed: HTTP ${res.status}`);
  }
  return await res.json();
}

/**
 * Trigger offline vulnerability validation.
 */
export async function validateFinding(findingId, validationMode = 'safe_replay') {
  const res = await apiFetch(`/api/v1/findings/${encodeURIComponent(findingId)}/validate?validation_mode=${encodeURIComponent(validationMode)}`, {
    method: 'POST',
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Validation invocation failed: HTTP ${res.status}`);
  }
  return await res.json();
}

/**
 * Compare finding populations between two operations.
 */
export async function compareOperations(earlierOpId, laterOpId) {
  const res = await apiFetch('/api/v1/findings/compare', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      earlier_operation_id: earlierOpId,
      later_operation_id: laterOpId,
    }),
  });
  if (!res.ok) {
    throw new Error(`Operation comparison failed: HTTP ${res.status}`);
  }
  return await res.json();
}

/**
 * Execute manual non-destructive merge of two findings.
 */
export async function mergeFindings(primaryFindingId, secondaryFindingId, reason, actor = 'analyst') {
  const res = await apiFetch('/api/v1/findings/merge', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      primary_finding_id: primaryFindingId,
      secondary_finding_id: secondaryFindingId,
      reason,
      actor,
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Merge failed: HTTP ${res.status}`);
  }
  return await res.json();
}

/**
 * Split finding partition into independent records.
 */
export async function splitFinding(findingId, partitionParameter, reason, actor = 'analyst') {
  const res = await apiFetch(`/api/v1/findings/${encodeURIComponent(findingId)}/split`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      partition_parameter: partitionParameter,
      reason,
      actor,
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Split failed: HTTP ${res.status}`);
  }
  return await res.json();
}

/**
 * Fetch stage status and safety metrics.
 */
export async function fetchFindingsStatus() {
  const res = await apiFetch('/api/v1/findings/status');
  if (!res.ok) {
    throw new Error(`Failed to fetch findings status: HTTP ${res.status}`);
  }
  return await res.json();
}
