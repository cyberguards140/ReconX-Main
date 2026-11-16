/**
 * Horizon Unified Operations & Results API Client Adapter (Stage 367)
 * Connects frontend monitors and results workspaces to backend lifecycle tracking endpoints.
 */

import { apiFetch } from './client';

/**
 * Lists active and historical operations with optional filtering.
 * @param {Object} params - { limit, offset, capability_id, status, project_id }
 * @returns {Promise<{total: number, items: Array, limit: number, offset: number}>}
 */
export async function fetchOperations(params = {}) {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== '') {
      query.append(key, value);
    }
  }

  const queryString = query.toString();
  const url = `/api/v1/operations${queryString ? `?${queryString}` : ''}`;
  const res = await apiFetch(url);

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: 'Failed to fetch operations' }));
    throw new Error(errorData.detail || `HTTP Error ${res.status}`);
  }

  return await res.json();
}

/**
 * Fetches complete metadata and current state for a specific operation.
 * @param {string} operationId
 * @returns {Promise<Object>}
 */
export async function fetchOperation(operationId) {
  const res = await apiFetch(`/api/v1/operations/${encodeURIComponent(operationId)}`);
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: `Operation '${operationId}' not found` }));
    throw new Error(errorData.detail || `HTTP Error ${res.status}`);
  }
  return await res.json();
}

/**
 * Fetches real-time execution progress telemetry.
 * @param {string} operationId
 * @returns {Promise<{operation_id: string, status: string, current_stage: string, progress_percentage: number|null, elapsed_seconds: number, message: string}>}
 */
export async function fetchOperationProgress(operationId) {
  const res = await apiFetch(`/api/v1/operations/${encodeURIComponent(operationId)}/status`);
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: 'Progress telemetry unavailable' }));
    throw new Error(errorData.detail || `HTTP Error ${res.status}`);
  }
  return await res.json();
}

/**
 * Fetches authoritative normalized results including findings and evidence.
 * @param {string} operationId
 * @returns {Promise<Object>}
 */
export async function fetchOperationResults(operationId) {
  const res = await apiFetch(`/api/v1/operations/${encodeURIComponent(operationId)}/results`);
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: 'Results not yet available' }));
    throw new Error(errorData.detail || `HTTP Error ${res.status}`);
  }
  return await res.json();
}

/**
 * Fetches chronological event log and stage transitions for an operation.
 * @param {string} operationId
 * @returns {Promise<Array>}
 */
export async function fetchOperationEvents(operationId) {
  const res = await apiFetch(`/api/v1/operations/${encodeURIComponent(operationId)}/events`);
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: 'Event timeline unavailable' }));
    throw new Error(errorData.detail || `HTTP Error ${res.status}`);
  }
  return await res.json();
}

/**
 * Requests cancellation of an active running operation.
 * @param {string} operationId
 * @returns {Promise<{success: boolean, message: string, operation: Object}>}
 */
export async function cancelOperation(operationId) {
  const res = await apiFetch(`/api/v1/operations/${encodeURIComponent(operationId)}/cancel`, {
    method: 'POST',
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: 'Cancellation request failed' }));
    throw new Error(errorData.detail || `HTTP Error ${res.status}`);
  }
  return await res.json();
}

/**
 * Safely re-executes an operation with validated parameters.
 * @param {string} operationId
 * @returns {Promise<{retry_execution_id: string, parent_operation_id: string, status: string, result: Object}>}
 */
export async function retryOperation(operationId) {
  const res = await apiFetch(`/api/v1/operations/${encodeURIComponent(operationId)}/retry`, {
    method: 'POST',
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: 'Retry request failed' }));
    throw new Error(errorData.detail || `HTTP Error ${res.status}`);
  }
  return await res.json();
}

/**
 * Fetches Stage 367 operational status.
 * @returns {Promise<Object>}
 */
export async function fetchOperationsStatus() {
  const res = await apiFetch('/api/v1/operations/status');
  if (!res.ok) {
    throw new Error(`Failed to fetch operations status: HTTP ${res.status}`);
  }
  return await res.json();
}
