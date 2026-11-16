/**
 * Horizon Unified Capability Registry API Client Adapter (Stage 362)
 * Consumes read-only capability discovery endpoints using existing apiFetch client.
 */

import { apiFetch } from './client';

/**
 * Fetches filtered and paginated list of registered capabilities.
 * @param {Object} params - Query parameters (category, search, limit, offset, has_dashboard, etc.)
 * @returns {Promise<{total: number, items: Array, limit: number, offset: number}>}
 */
export async function fetchCapabilities(params = {}) {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== '') {
      query.append(key, value);
    }
  }

  const queryString = query.toString();
  const url = `/api/v1/capabilities${queryString ? `?${queryString}` : ''}`;
  const res = await apiFetch(url);

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: 'Failed to fetch capabilities' }));
    throw new Error(errorData.detail || `HTTP Error ${res.status}`);
  }

  return await res.json();
}

/**
 * Fetches a single capability descriptor by its unique ID.
 * @param {string} capabilityId - Stable capability identifier e.g. CAP-RECON-TARGET-WS
 * @returns {Promise<Object>}
 */
export async function fetchCapabilityById(capabilityId) {
  const res = await apiFetch(`/api/v1/capabilities/${encodeURIComponent(capabilityId)}`);
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: `Capability '${capabilityId}' not found` }));
    throw new Error(errorData.detail || `HTTP Error ${res.status}`);
  }
  return await res.json();
}

/**
 * Fetches domain categories breakdown with total and exposed counts.
 * @returns {Promise<Array>}
 */
export async function fetchCapabilityCategories() {
  const res = await apiFetch('/api/v1/capabilities/categories');
  if (!res.ok) {
    throw new Error(`Failed to fetch categories: HTTP ${res.status}`);
  }
  return await res.json();
}

/**
 * Fetches operational diagnostics, dependency health, and unexposed capabilities.
 * @returns {Promise<Object>}
 */
export async function fetchCapabilityDiagnostics() {
  const res = await apiFetch('/api/v1/capabilities/diagnostics');
  if (!res.ok) {
    throw new Error(`Failed to fetch capability diagnostics: HTTP ${res.status}`);
  }
  return await res.json();
}
