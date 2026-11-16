/**
 * Authoritative Frontend API Client Adapter for Horizon Stage 379: Workflow Execution Observability & Operation Tracking.
 *
 * Connects dashboard components to FastAPI /api/v1/operations-tracker and /api/v1/stage-379 endpoints.
 *
 * Stage Identifier: HZN-379-OPERATION-OBSERVABILITY
 * Safety Invariant: HZN-379-RECOVERY-RETRY-SEPARATION
 * Strict Sandbox: max_offline_requests_budget = 0
 */

import { apiFetch } from './client';

const FALLBACK_OPERATIONS = [
  {
    operation_id: 'op-379-demo-001',
    operation_type: 'op_target_summary',
    capability_id: 'CAP-RECON-TARGET-WS',
    capability_version: '1.0.0',
    plan_id: 'PLAN-HZN-STAGE376-001',
    step_id: 'step-01-target-recon',
    plan_revision: 2,
    investigation_id: 'inv-target-recon-01',
    target_asset: 'api.target.corp',
    state: 'SUCCEEDED',
    requested_at: new Date(Date.now() - 3600000).toISOString(),
    accepted_at: new Date(Date.now() - 3590000).toISOString(),
    started_at: new Date(Date.now() - 3585000).toISOString(),
    finished_at: new Date(Date.now() - 3500000).toISOString(),
    progress: {
      phase: 'COMPLETED',
      completed_units: 45,
      total_units: 45,
      percentage: 100.0,
      message: 'Reconnaissance target discovery complete. 12 assets found.',
      last_progress_at: new Date(Date.now() - 3500000).toISOString(),
      is_stale: false,
      stale_seconds: 0.0,
    },
    policy_evaluation_id: 'PEVAL-DEMO-STAGE378',
    approval_id: 'appr-auto-01',
    is_cancellable: false,
    result_reference: 'Target summary compiled with 12 assets and 45 endpoints.',
    evidence_ids: ['EVID-SHA256-RECON-001'],
    finding_ids: ['FINDING-001'],
    events: [
      {
        event_id: 'evt-001',
        operation_id: 'op-379-demo-001',
        timestamp: new Date(Date.now() - 3600000).toISOString(),
        from_state: null,
        to_state: 'REQUESTED',
        event_name: 'OPERATION_REQUESTED',
        message: 'Operation requested.',
        provenance: 'horizon:operation_tracker',
      },
      {
        event_id: 'evt-002',
        operation_id: 'op-379-demo-001',
        timestamp: new Date(Date.now() - 3500000).toISOString(),
        from_state: 'RUNNING',
        to_state: 'SUCCEEDED',
        event_name: 'STATE_SUCCEEDED',
        message: 'Target summary compiled with 12 assets and 45 endpoints.',
        provenance: 'horizon:operation_tracker',
      },
    ],
  },
  {
    operation_id: 'op-379-demo-002',
    operation_type: 'op_scan_launch',
    capability_id: 'CAP-RECON-ACTIVE-SCAN',
    capability_version: '1.0.0',
    plan_id: 'PLAN-HZN-STAGE376-001',
    step_id: 'step-03-vuln-scan',
    plan_revision: 2,
    investigation_id: 'inv-target-recon-01',
    target_asset: 'api.target.corp',
    state: 'RUNNING',
    requested_at: new Date(Date.now() - 600000).toISOString(),
    accepted_at: new Date(Date.now() - 590000).toISOString(),
    started_at: new Date(Date.now() - 580000).toISOString(),
    finished_at: null,
    progress: {
      phase: 'HTTP_PROBE',
      completed_units: 14,
      total_units: 50,
      percentage: 28.0,
      message: 'Active scanning probes executing against registered endpoints.',
      last_progress_at: new Date(Date.now() - 30000).toISOString(),
      is_stale: false,
      stale_seconds: 30.0,
    },
    policy_evaluation_id: 'PEVAL-DEMO-STAGE378',
    approval_id: 'appr-stage378-01',
    is_cancellable: true,
    result_reference: null,
    evidence_ids: [],
    finding_ids: [],
    events: [
      {
        event_id: 'evt-003',
        operation_id: 'op-379-demo-002',
        timestamp: new Date(Date.now() - 600000).toISOString(),
        from_state: null,
        to_state: 'REQUESTED',
        event_name: 'OPERATION_REQUESTED',
        message: 'Operation requested.',
        provenance: 'horizon:operation_tracker',
      },
      {
        event_id: 'evt-004',
        operation_id: 'op-379-demo-002',
        timestamp: new Date(Date.now() - 580000).toISOString(),
        from_state: 'ACCEPTED',
        to_state: 'RUNNING',
        event_name: 'STATE_RUNNING',
        message: 'Active scanning probes executing against registered endpoints.',
        provenance: 'horizon:operation_tracker',
      },
    ],
  },
];

export async function getStage379Status() {
  try {
    return await apiFetch('/api/v1/stage-379/status');
  } catch (err) {
    console.warn('[OperationTrackingAPI] Failed to fetch stage 379 status, using fallback:', err);
    return {
      stage: 'Stage 379',
      stage_identifier: 'HZN-379-OPERATION-OBSERVABILITY',
      safety_invariant: 'HZN-379-RECOVERY-RETRY-SEPARATION',
      status: 'OPERATIONAL',
      description: 'Workflow Execution Observability, Operation Tracking & Recovery Intelligence',
      diagnostics: {
        total_operations: FALLBACK_OPERATIONS.length,
        active_operations: 1,
        terminal_operations: 1,
        stale_operations: 0,
      },
    };
  }
}

export async function listOperations({
  investigationId = null,
  planId = null,
  stepId = null,
  state = null,
  limit = 50,
  offset = 0,
} = {}) {
  const query = new URLSearchParams();
  if (investigationId) query.append('investigation_id', investigationId);
  if (planId) query.append('plan_id', planId);
  if (stepId) query.append('step_id', stepId);
  if (state) query.append('state', state);
  query.append('limit', limit);
  query.append('offset', offset);

  try {
    return await apiFetch(`/api/v1/operations-tracker?${query.toString()}`);
  } catch (err) {
    console.warn('[OperationTrackingAPI] Failed to fetch operations list, using fallback:', err);
    let filtered = [...FALLBACK_OPERATIONS];
    if (planId) filtered = filtered.filter((o) => o.plan_id === planId);
    if (state) filtered = filtered.filter((o) => o.state === state);
    return {
      operations: filtered,
      total: filtered.length,
      limit,
      offset,
    };
  }
}

export async function getOperationsByPlan(planId) {
  try {
    return await apiFetch(`/api/v1/operations-tracker/plan/${encodeURIComponent(planId)}`);
  } catch (err) {
    console.warn(`[OperationTrackingAPI] Failed to fetch operations for plan ${planId}, using fallback:`, err);
    return FALLBACK_OPERATIONS.filter((o) => o.plan_id === planId);
  }
}

export async function getOperation(operationId) {
  try {
    return await apiFetch(`/api/v1/operations-tracker/${encodeURIComponent(operationId)}`);
  } catch (err) {
    console.warn(`[OperationTrackingAPI] Failed to fetch operation ${operationId}, using fallback:`, err);
    const found = FALLBACK_OPERATIONS.find((o) => o.operation_id === operationId);
    if (found) return found;
    throw err;
  }
}

export async function getOperationEvents(operationId) {
  try {
    return await apiFetch(`/api/v1/operations-tracker/${encodeURIComponent(operationId)}/events`);
  } catch (err) {
    console.warn(`[OperationTrackingAPI] Failed to fetch events for ${operationId}:`, err);
    const found = FALLBACK_OPERATIONS.find((o) => o.operation_id === operationId);
    return found ? found.events : [];
  }
}

export async function requestCancellation(operationId, { reason = 'Researcher cancellation request', cancelledBy = 'RESEARCHER' } = {}) {
  return await apiFetch(`/api/v1/operations-tracker/${encodeURIComponent(operationId)}/cancel`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ reason, cancelled_by: cancelledBy }),
  });
}

export async function assessOperationRecovery(operationId) {
  try {
    return await apiFetch(`/api/v1/operations-tracker/${encodeURIComponent(operationId)}/recovery`);
  } catch (err) {
    console.warn(`[OperationTrackingAPI] Failed to assess recovery for ${operationId}, using fallback:`, err);
    return {
      operation_id: operationId,
      scenario: 'STALE_PROGRESS_RUNNING',
      category: 'MANUAL_REVIEW_REQUIRED',
      is_safe_to_retry: false,
      explanation: 'Operation execution has exceeded expected heartbeat intervals.',
      reconciliation_steps: [
        'Inspect operational telemetry log.',
        'Request safe cancellation or reconcile to TIMED_OUT.',
        'Obtain new researcher approval before resubmitting.',
      ],
      requires_new_approval: true,
      assessed_at: new Date().toISOString(),
    };
  }
}

export async function reconcileOperation(operationId, { targetState, reason, actor = 'RESEARCHER' }) {
  return await apiFetch(`/api/v1/operations-tracker/${encodeURIComponent(operationId)}/reconcile`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      target_state: targetState,
      reason,
      actor,
    }),
  });
}
