/**
 * Horizon Unified Capability Parameter Schemas API Client Adapter (Stage 366)
 * Connects frontend dynamic forms to backend parameter schema validation & execution endpoints.
 */

import { apiFetch } from './client';

/**
 * Lists all capability IDs with registered parameter schemas.
 * @returns {Promise<string[]>}
 */
export async function fetchCapabilitiesWithSchemas() {
  const res = await apiFetch('/api/v1/schemas/capabilities');
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: 'Failed to list capability schemas' }));
    throw new Error(errorData.detail || `HTTP Error ${res.status}`);
  }
  return await res.json();
}

/**
 * Fetches all parameter schemas for a capability.
 * @param {string} capabilityId
 * @returns {Promise<Array>}
 */
export async function fetchCapabilitySchemas(capabilityId) {
  const res = await apiFetch(`/api/v1/schemas/capabilities/${encodeURIComponent(capabilityId)}`);
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: `No schemas found for '${capabilityId}'` }));
    throw new Error(errorData.detail || `HTTP Error ${res.status}`);
  }
  return await res.json();
}

/**
 * Fetches authoritative parameter schema for a specific capability operation.
 * @param {string} capabilityId
 * @param {string} operationId
 * @returns {Promise<Object>}
 */
export async function fetchOperationSchema(capabilityId, operationId) {
  const res = await apiFetch(
    `/api/v1/schemas/capabilities/${encodeURIComponent(capabilityId)}/operations/${encodeURIComponent(operationId)}`
  );
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: `Schema for '${operationId}' not found` }));
    throw new Error(errorData.detail || `HTTP Error ${res.status}`);
  }
  return await res.json();
}

/**
 * Validates raw parameters against schema server-side without executing.
 * @param {string} capabilityId
 * @param {string} operationId
 * @param {Object} payload
 * @returns {Promise<{is_valid: boolean, sanitized_parameters: Object, issues: Array, unknown_fields: Array}>}
 */
export async function validateOperationParameters(capabilityId, operationId, payload) {
  const res = await apiFetch(
    `/api/v1/schemas/capabilities/${encodeURIComponent(capabilityId)}/operations/${encodeURIComponent(operationId)}/validate`,
    {
      method: 'POST',
      body: payload,
    }
  );
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: 'Validation endpoint error' }));
    throw new Error(errorData.detail || `HTTP Error ${res.status}`);
  }
  return await res.json();
}

/**
 * Executes a capability operation after server-side parameter validation.
 * @param {string} capabilityId
 * @param {string} operationId
 * @param {Object} payload
 * @param {string} [projectId]
 * @returns {Promise<Object>}
 */
export async function executeOperation(capabilityId, operationId, payload, projectId) {
  const query = projectId ? `?project_id=${encodeURIComponent(projectId)}` : '';
  const res = await apiFetch(
    `/api/v1/schemas/capabilities/${encodeURIComponent(capabilityId)}/operations/${encodeURIComponent(operationId)}/execute${query}`,
    {
      method: 'POST',
      body: payload,
    }
  );
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: 'Execution dispatch failed' }));
    throw new Error(errorData.detail || `HTTP Error ${res.status}`);
  }
  return await res.json();
}

/**
 * Fetches configuration parity report between CLI, API, and Dashboard.
 * @returns {Promise<Object>}
 */
export async function fetchParityReport() {
  const res = await apiFetch('/api/v1/schemas/parity-report');
  if (!res.ok) {
    throw new Error(`Failed to fetch parity report: HTTP ${res.status}`);
  }
  return await res.json();
}

/**
 * Fetches Stage 366 operational status and invariants.
 * @returns {Promise<Object>}
 */
export async function fetchSchemaStatus() {
  const res = await apiFetch('/api/v1/schemas/status');
  if (!res.ok) {
    throw new Error(`Failed to fetch schema status: HTTP ${res.status}`);
  }
  return await res.json();
}
