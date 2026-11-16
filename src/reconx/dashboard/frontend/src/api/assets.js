/**
 * Asset Intelligence API Client Adapter for Stage 369.
 *
 * Connects dashboard views to authoritative Stage 369 endpoints:
 * asset queries, scope-gated details, graph relationships, Stage 368 finding links,
 * and data quality diagnostics.
 */

import { apiFetch } from './client';

/**
 * Fetch paginated canonical assets with multi-dimensional filtering.
 */
export async function fetchAssets({
  projectId = null,
  type = '',
  scopeStatus = '',
  search = '',
  limit = 50,
  offset = 0,
} = {}) {
  const query = new URLSearchParams();
  if (projectId) query.append('project_id', projectId);
  if (type && type !== 'ALL') query.append('type', type);
  if (scopeStatus && scopeStatus !== 'ALL') query.append('scope_status', scopeStatus);
  if (search && search.trim()) query.append('search', search.trim());
  query.append('limit', String(limit));
  query.append('offset', String(offset));

  const res = await apiFetch(`/api/v1/assets?${query.toString()}`);
  if (!res.ok) {
    throw new Error(`Failed to fetch canonical assets: HTTP ${res.status}`);
  }
  return await res.json();
}

/**
 * Fetch full canonical asset profile.
 */
export async function fetchAsset(assetId) {
  if (!assetId) return null;
  const res = await apiFetch(`/api/v1/assets/${encodeURIComponent(assetId)}`);
  if (!res.ok) {
    throw new Error(`Failed to fetch asset '${assetId}': HTTP ${res.status}`);
  }
  return await res.json();
}

/**
 * Fetch bounded attack-surface relationships and subgraph for an asset.
 */
export async function fetchAssetRelationships(assetId, { direction = 'ALL', maxDepth = 2, maxNodes = 30 } = {}) {
  if (!assetId) return { direct_relationships: [], subgraph_nodes: [], subgraph_edges: [] };
  const query = new URLSearchParams({
    direction,
    max_depth: String(maxDepth),
    max_nodes: String(maxNodes),
  });
  const res = await apiFetch(`/api/v1/assets/${encodeURIComponent(assetId)}/relationships?${query.toString()}`);
  if (!res.ok) {
    throw new Error(`Failed to fetch relationships for '${assetId}': HTTP ${res.status}`);
  }
  return await res.json();
}

/**
 * Fetch Stage 368 findings linked specifically to this asset.
 */
export async function fetchAssetFindings(assetId) {
  if (!assetId) return [];
  const res = await apiFetch(`/api/v1/assets/${encodeURIComponent(assetId)}/findings`);
  if (!res.ok) {
    throw new Error(`Failed to fetch findings for '${assetId}': HTTP ${res.status}`);
  }
  return await res.json();
}

/**
 * Fetch empirical observation history for an asset.
 */
export async function fetchAssetHistory(assetId) {
  if (!assetId) return { observations: [] };
  const res = await apiFetch(`/api/v1/assets/${encodeURIComponent(assetId)}/history`);
  if (!res.ok) {
    throw new Error(`Failed to fetch history for '${assetId}': HTTP ${res.status}`);
  }
  return await res.json();
}

/**
 * Fetch inventory-wide data quality and freshness diagnostics.
 */
export async function fetchQualityDiagnostics(projectId = null) {
  const query = projectId ? `?project_id=${encodeURIComponent(projectId)}` : '';
  const res = await apiFetch(`/api/v1/assets/diagnostics/quality${query}`);
  if (!res.ok) {
    throw new Error(`Failed to fetch quality diagnostics: HTTP ${res.status}`);
  }
  return await res.json();
}

/**
 * Compare asset populations between two discovery operations.
 */
export async function compareOperationAssets(earlierOpId, laterOpId) {
  const res = await apiFetch('/api/v1/assets/compare', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      earlier_operation_id: earlierOpId,
      later_operation_id: laterOpId,
    }),
  });
  if (!res.ok) {
    throw new Error(`Failed to compare operations: HTTP ${res.status}`);
  }
  return await res.json();
}

/**
 * Fetch Stage 369 operational health and invariant verification.
 */
export async function fetchAssetStatus() {
  const res = await apiFetch('/api/v1/assets/status');
  if (!res.ok) {
    throw new Error(`Failed to fetch asset status: HTTP ${res.status}`);
  }
  return await res.json();
}
