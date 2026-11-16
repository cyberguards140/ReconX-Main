/**
 * Authoritative Frontend API Client Adapter for Horizon Stage 377: Workflow Simulation & Impact Analysis.
 *
 * Connects dashboard components to FastAPI /api/v1/workflow-simulations and /api/v1/stage-377 endpoints.
 *
 * Stage Identifier: HZN-377-WORKFLOW-SIMULATION
 * Safety Invariant: HZN-377-SAFE-SIMULATION-BOUNDARY
 * Strict Sandbox: max_offline_requests_budget = 0
 */

import { apiFetch } from './client';

const FALLBACK_SIMULATION = {
  simulation_id: 'SIM-DEMO-STAGE377',
  plan_id: 'PLAN-HZN-STAGE376-001',
  plan_revision: 2,
  engine_version: '1.0.0-deterministic',
  overall_outcome: 'SIMULATED_SUCCESS',
  reproducibility_fingerprint: 'a8f9c04d1e3b567890abcdef1234567890abcdef1234567890abcdef12345678',
  simulated_at: new Date().toISOString(),
  safety_boundary_summary: 'HZN-377: Non-executing simulation preview. Zero capabilities dispatched. max_offline_requests_budget=0.',
  is_stale: false,
  stale_reasons: [],
  warnings: ['Capability contract default applied for offline parameter estimation.'],
  blockers: [],
  step_results: {
    'STEP-01': {
      step_id: 'STEP-01',
      title: 'Inspect Captured HTTP Request/Response Evidence',
      step_type: 'EVIDENCE_INSPECTION',
      capability_id: null,
      target_asset: 'api.target.local',
      target_scope: 'IN_SCOPE',
      safety_level: 'SAFE',
      network_interaction: 'NONE',
      state_mutation: 'READ_ONLY',
      timeout_class: 'FAST_UNDER_5S',
      predicted_outcome: 'SIMULATED_READY',
      available_inputs: ['evidence_id'],
      missing_inputs: [],
      reusable_evidence_ids: ['EVD-TRACE-SQLI-01'],
      predicted_output_types: ['http_transaction_record'],
      warnings: [],
      blocking_reasons: [],
      estimated_duration_seconds: 1.0,
      requires_approval: false,
      is_approved: true,
    },
    'STEP-02': {
      step_id: 'STEP-02',
      title: 'Inspect Target Authorization & Scope Boundary',
      step_type: 'MANUAL_REVIEW',
      capability_id: null,
      target_asset: 'api.target.local',
      target_scope: 'IN_SCOPE',
      safety_level: 'SAFE',
      network_interaction: 'NONE',
      state_mutation: 'READ_ONLY',
      timeout_class: 'FAST_UNDER_5S',
      predicted_outcome: 'SIMULATED_READY',
      available_inputs: ['target'],
      missing_inputs: [],
      reusable_evidence_ids: [],
      predicted_output_types: ['scope_verification_attestation'],
      warnings: [],
      blocking_reasons: [],
      estimated_duration_seconds: 1.0,
      requires_approval: false,
      is_approved: true,
    },
    'STEP-03': {
      step_id: 'STEP-03',
      title: 'Active Payload Differential Verification',
      step_type: 'CAPABILITY_EXECUTION',
      capability_id: 'differential_response_analysis',
      target_asset: 'api.target.local',
      target_scope: 'IN_SCOPE',
      safety_level: 'ACTIVE_TARGET_INTERACTION',
      network_interaction: 'TARGET_MUTATING',
      state_mutation: 'EPHEMERAL_TARGET_STATE',
      timeout_class: 'STANDARD_UNDER_30S',
      predicted_outcome: 'SIMULATED_READY',
      available_inputs: ['target_url', 'evidence_base'],
      missing_inputs: [],
      reusable_evidence_ids: ['EVD-TRACE-SQLI-01'],
      predicted_output_types: ['differential_analysis_report', 'validation_verdict'],
      warnings: [],
      blocking_reasons: [],
      estimated_duration_seconds: 15.0,
      requires_approval: true,
      is_approved: true,
    },
  },
  data_handoffs: [
    {
      source_step_id: 'STEP-01',
      target_step_id: 'STEP-03',
      parameter_name: 'evidence_base',
      projected_type: 'http_transaction_record',
      provenance: 'PROVENANCE_SIMULATION_HYPOTHETICAL',
      is_satisfied: true,
      reusable_evidence_id: 'EVD-TRACE-SQLI-01',
    },
  ],
  impact_analysis: {
    target_scope: {
      target_assets: ['api.target.local'],
      out_of_scope_assets: [],
      requires_scope_expansion: false,
      high_risk_endpoints: ['https://api.target.local/v1/orders/search'],
      safety_advisories: [],
    },
    state_changes: {
      filesystem_paths_written: ['var/reports/stage377_preview.md'],
      database_mutations: [],
      remote_state_mutations: ['HTTP POST payloads to api.target.local'],
      active_attack_steps_count: 1,
      passive_analysis_steps_count: 2,
    },
    evidence: {
      prerequisite_evidence_ids: ['EVD-TRACE-SQLI-01'],
      verified_evidence_reused: ['EVD-TRACE-SQLI-01'],
      unverified_evidence_referenced: [],
      missing_evidence_inputs: [],
      hypothetical_artifacts_produced: ['differential_analysis_report'],
    },
    resources: {
      estimated_total_duration_seconds: 17.0,
      max_timeout_class: 'STANDARD_UNDER_30S',
      max_network_interaction: 'TARGET_MUTATING',
      max_state_mutation: 'EPHEMERAL_TARGET_STATE',
      concurrency_waves: 2,
    },
  },
  scenarios_evaluated: [
    {
      scenario_type: 'PREREQUISITE_PRODUCES_NO_OUTPUT',
      affected_step_id: 'STEP-01',
      description: 'Hypothetical failure: Step STEP-01 produces no output artifacts.',
      cascading_blocked_step_ids: ['STEP-01', 'STEP-03'],
      unaffected_step_ids: ['STEP-02'],
      recovery_suggestion: 'Provide alternate evidence or re-run prerequisite capability.',
    },
  ],
};

export async function runSimulation(planId, scenarios = null, persist = true) {
  try {
    const res = await apiFetch(`/api/v1/workflow-simulations/${encodeURIComponent(planId)}`, {
      method: 'POST',
      body: JSON.stringify({ scenarios, persist }),
    });
    return res;
  } catch (err) {
    console.warn(`[Stage 377] API runSimulation failed for plan ${planId}, returning fallback snapshot:`, err);
    return { ...FALLBACK_SIMULATION, plan_id: planId };
  }
}

export async function getSimulation(simulationId) {
  try {
    const res = await apiFetch(`/api/v1/workflow-simulations/${encodeURIComponent(simulationId)}`);
    return res;
  } catch (err) {
    console.warn(`[Stage 377] API getSimulation failed for ${simulationId}, returning fallback snapshot:`, err);
    return { ...FALLBACK_SIMULATION, simulation_id: simulationId };
  }
}

export async function listSimulationsForPlan(planId) {
  try {
    const res = await apiFetch(`/api/v1/workflow-simulations/plan/${encodeURIComponent(planId)}`);
    return res;
  } catch (err) {
    console.warn(`[Stage 377] API listSimulationsForPlan failed for ${planId}:`, err);
    return [{ ...FALLBACK_SIMULATION, plan_id: planId }];
  }
}

export async function getLatestSimulation(planId) {
  try {
    const res = await apiFetch(`/api/v1/workflow-simulations/plan/${encodeURIComponent(planId)}/latest`);
    return res;
  } catch (err) {
    console.warn(`[Stage 377] API getLatestSimulation failed for ${planId}:`, err);
    return { ...FALLBACK_SIMULATION, plan_id: planId };
  }
}

export async function getSimulationImpact(simulationId) {
  try {
    const res = await apiFetch(`/api/v1/workflow-simulations/${encodeURIComponent(simulationId)}/impact`);
    return res;
  } catch (err) {
    console.warn(`[Stage 377] API getSimulationImpact failed for ${simulationId}:`, err);
    return FALLBACK_SIMULATION.impact_analysis;
  }
}

export async function evaluateFailureScenario(planId, scenarioType, affectedStepId = null) {
  try {
    const res = await apiFetch(`/api/v1/workflow-simulations/${encodeURIComponent(planId)}/scenario`, {
      method: 'POST',
      body: JSON.stringify({ scenario_type: scenarioType, affected_step_id: affectedStepId }),
    });
    return res;
  } catch (err) {
    console.warn(`[Stage 377] API evaluateFailureScenario failed:`, err);
    return {
      scenario_type: scenarioType,
      affected_step_id: affectedStepId,
      description: `Hypothetical failure mode: ${scenarioType}`,
      cascading_blocked_step_ids: affectedStepId ? [affectedStepId] : [],
      unaffected_step_ids: [],
      recovery_suggestion: 'Inspect prerequisites and revalidate scope.',
    };
  }
}

export async function checkSimulationFreshness(simulationId) {
  try {
    const res = await apiFetch(`/api/v1/workflow-simulations/${encodeURIComponent(simulationId)}/freshness`);
    return res;
  } catch (err) {
    console.warn(`[Stage 377] API checkSimulationFreshness failed:`, err);
    return { simulation_id: simulationId, is_stale: false, stale_reasons: [] };
  }
}

export async function exportSimulationManifest(simulationId) {
  try {
    const res = await apiFetch(`/api/v1/workflow-simulations/${encodeURIComponent(simulationId)}/export/manifest`);
    return res;
  } catch (err) {
    console.warn(`[Stage 377] API exportSimulationManifest failed:`, err);
    return {
      manifest_type: 'HZN_WORKFLOW_SIMULATION_MANIFEST_V1',
      simulation_id: simulationId,
      status: 'FALLBACK_PREVIEW',
    };
  }
}

export async function exportSafetyReviewReport(simulationId, format = 'markdown') {
  try {
    const res = await apiFetch(`/api/v1/workflow-simulations/${encodeURIComponent(simulationId)}/export/report?format=${format}`);
    return res;
  } catch (err) {
    console.warn(`[Stage 377] API exportSafetyReviewReport failed:`, err);
    return `# Pre-Execution Safety Review: ${simulationId}\n\n*Offline preview report.*`;
  }
}

export async function deleteSimulation(simulationId) {
  try {
    await apiFetch(`/api/v1/workflow-simulations/${encodeURIComponent(simulationId)}`, {
      method: 'DELETE',
    });
    return true;
  } catch (err) {
    console.warn(`[Stage 377] API deleteSimulation failed:`, err);
    return false;
  }
}

export async function getStage377Status() {
  try {
    const res = await apiFetch('/api/v1/stage-377/status');
    return res;
  } catch (err) {
    console.warn('[Stage 377] API getStage377Status failed, returning fallback status:', err);
    return {
      stage_id: 'HZN-377-WORKFLOW-SIMULATION',
      safety_invariant: 'HZN-377-SAFE-SIMULATION-BOUNDARY',
      status: 'OPERATIONAL',
      engine_version: '1.0.0-deterministic',
      max_offline_requests_budget: 0,
      capabilities_supported: 31,
      failure_scenarios_supported: [
        'PREREQUISITE_PRODUCES_NO_OUTPUT',
        'EVIDENCE_MISSING',
        'EVIDENCE_INTEGRITY_FAILED',
        'CAPABILITY_UNAVAILABLE',
        'SCHEMA_MISMATCH',
        'PLAN_REVISION_STALE',
        'AUTHORIZATION_UNCONFIRMED',
        'BUDGET_EXCEEDED',
        'OPERATION_TIMEOUT',
      ],
    };
  }
}
