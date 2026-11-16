/**
 * Frontend API Client Adapter for Horizon Stage 386:
 * Intelligent Playbook Maintenance, Lifecycle Governance & Controlled Evolution.
 *
 * Stage Identifier: HZN-386-PLAYBOOK-MAINTENANCE
 * Safety Invariant: HZN-386-NO-IMPLICIT-EXECUTION-MAINTENANCE
 * Strict Sandbox: max_offline_requests_budget = 0
 */

import { apiFetch } from './client';

const FALLBACK_STATUS = {
  status: 'OPERATIONAL',
  stage: 'Stage 386',
  stage_identifier: 'HZN-386-PLAYBOOK-MAINTENANCE',
  safety_invariant: 'HZN-386-NO-IMPLICIT-EXECUTION-MAINTENANCE',
  strict_sandbox: true,
  max_offline_requests_budget: 0,
  total_records_count: 2,
  open_records_count: 2,
  total_signals_count: 3
};

const FALLBACK_RECORDS = [
  {
    maintenance_id: 'MAINT-A101',
    playbook_id: 'PBK-PORT-SCAN-ACTIVE',
    current_version: '1.0.0',
    proposed_version: '1.1.0',
    category: 'DEPENDENCY_INCOMPATIBILITY',
    status: 'PENDING_REVIEW',
    severity: 'MAINTENANCE_REQUIRED',
    signals: [
      {
        signal_id: 'SIG-DEP-01',
        playbook_id: 'PBK-PORT-SCAN-ACTIVE',
        version: '1.0.0',
        category: 'DEPENDENCY_INCOMPATIBILITY',
        severity: 'MAINTENANCE_REQUIRED',
        source_type: 'DEPENDENCY',
        source_reference: 'cap_port_scanner:OUTDATED',
        summary: "Dependency health alert for capability 'cap_port_scanner': status OUTDATED",
        timestamp: new Date().toISOString()
      }
    ],
    correlated_signal_ids: ['SIG-DEP-01'],
    impact_report: {
      playbook_id: 'PBK-PORT-SCAN-ACTIVE',
      current_version: '1.0.0',
      impact_classification: 'WORKFLOW_BEHAVIOR',
      affected_steps: ['step_port_discovery'],
      changed_capability_contracts: ['cap_port_scanner'],
      changed_parameters: ['target_ports'],
      affected_evidence_requirements: ['raw_port_socket_evidence'],
      dependent_playbook_ids: ['PBK-SERVICE-FINGERPRINT'],
      security_controls_requiring_revalidation: ['operator_scope_boundary_check'],
      what_changed: "Updated port scanner interface contract from v1 to v2 payload specification.",
      what_could_break: "Legacy socket evidence parser may fail if port payloads omit socket flags.",
      human_review_required: true
    },
    revision_proposal: {
      proposal_id: 'PROP-REV-01',
      playbook_id: 'PBK-PORT-SCAN-ACTIVE',
      parent_version: '1.0.0',
      proposed_version: '1.1.0',
      bump_type: 'minor',
      change_summary: "Proposed MINOR version bump: 1.0.0 -> 1.1.0\nUpdated cap_port_scanner contract parameters.",
      security_impact_summary: "Security boundaries retained. Target scope remains IN_SCOPE.",
      created_at: new Date().toISOString()
    },
    simulation_report: {
      is_valid: true,
      workflow_structure_diff: {
        steps_added: [],
        steps_removed: [],
        steps_modified: ['step_port_discovery']
      },
      capability_compatibility: true,
      estimated_duration_delta: 0.0,
      estimated_requests_delta: 0,
      potential_failure_paths: []
    },
    validation_gate_results: {
      gate_a: { gate_name: 'Gate A: Structural Integrity', passed: true, errors: [], warnings: [] },
      gate_b: { gate_name: 'Gate B: Capability Compatibility', passed: true, errors: [], warnings: [] },
      gate_c: { gate_name: 'Gate C: Evidence Integrity', passed: true, errors: [], warnings: [] },
      gate_d: { gate_name: 'Gate D: Security Integrity', passed: true, errors: [], warnings: [] },
      gate_e: { gate_name: 'Gate E: Quality Integrity', passed: true, errors: [], warnings: [] },
      gate_f: { gate_name: 'Gate F: Human Review Readiness', passed: true, errors: [], warnings: [] }
    },
    all_validation_gates_passed: true,
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString()
  },
  {
    maintenance_id: 'MAINT-B202',
    playbook_id: 'PBK-DNS-STANDARD',
    current_version: '1.0.0',
    proposed_version: null,
    category: 'SCHEDULED_FRESHNESS_REVIEW',
    status: 'DETECTED',
    severity: 'REVIEW_RECOMMENDED',
    signals: [
      {
        signal_id: 'SIG-FRESH-01',
        playbook_id: 'PBK-DNS-STANDARD',
        version: '1.0.0',
        category: 'SCHEDULED_FRESHNESS_REVIEW',
        severity: 'REVIEW_RECOMMENDED',
        source_type: 'SCHEDULED_FRESHNESS',
        source_reference: 'FRESHNESS-65D',
        summary: 'Playbook review due: 65 days since last review.',
        timestamp: new Date().toISOString()
      }
    ],
    correlated_signal_ids: ['SIG-FRESH-01'],
    all_validation_gates_passed: false,
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString()
  }
];

export async function fetchStage386Status() {
  try {
    return await apiFetch('/api/v1/stage-386/status');
  } catch (err) {
    console.warn('[Stage386] Using fallback status:', err);
    return FALLBACK_STATUS;
  }
}

export async function fetchMaintenanceRecords(playbookId = null, status = null) {
  try {
    const params = new URLSearchParams();
    if (playbookId) params.append('playbook_id', playbookId);
    if (status) params.append('status', status);
    const qs = params.toString() ? `?${params.toString()}` : '';
    return await apiFetch(`/api/v1/playbooks/maintenance/records${qs}`);
  } catch (err) {
    console.warn('[Stage386] Using fallback records:', err);
    return FALLBACK_RECORDS;
  }
}

export async function fetchMaintenanceRecord(maintenanceId) {
  try {
    return await apiFetch(`/api/v1/playbooks/maintenance/records/${encodeURIComponent(maintenanceId)}`);
  } catch (err) {
    console.warn(`[Stage386] Using fallback record for ${maintenanceId}:`, err);
    return FALLBACK_RECORDS.find(r => r.maintenance_id === maintenanceId) || FALLBACK_RECORDS[0];
  }
}

export async function fetchMaintenanceSignals(playbookId = null) {
  try {
    const qs = playbookId ? `?playbook_id=${encodeURIComponent(playbookId)}` : '';
    return await apiFetch(`/api/v1/playbooks/maintenance/signals${qs}`);
  } catch (err) {
    console.warn('[Stage386] Using fallback signals:', err);
    return FALLBACK_RECORDS.flatMap(r => r.signals);
  }
}

export async function submitManualSignal(data) {
  return await apiFetch('/api/v1/playbooks/maintenance/signals/manual', {
    method: 'POST',
    body: JSON.stringify(data)
  });
}

export async function startInvestigation(maintenanceId, operatorId = 'operator-local', reason = 'Operator commenced investigation.') {
  const qs = new URLSearchParams({ operator_id: operatorId, reason }).toString();
  return await apiFetch(`/api/v1/playbooks/maintenance/records/${encodeURIComponent(maintenanceId)}/investigate?${qs}`, {
    method: 'POST'
  });
}

export async function runImpactAnalysis(maintenanceId, operatorId = 'operator-local') {
  const qs = new URLSearchParams({ operator_id: operatorId }).toString();
  return await apiFetch(`/api/v1/playbooks/maintenance/records/${encodeURIComponent(maintenanceId)}/impact?${qs}`, {
    method: 'POST'
  });
}

export async function proposeRevision(maintenanceId, payload) {
  return await apiFetch(`/api/v1/playbooks/maintenance/records/${encodeURIComponent(maintenanceId)}/propose`, {
    method: 'POST',
    body: JSON.stringify(payload)
  });
}

export async function validateProposal(maintenanceId, operatorId = 'operator-local') {
  const qs = new URLSearchParams({ operator_id: operatorId }).toString();
  return await apiFetch(`/api/v1/playbooks/maintenance/records/${encodeURIComponent(maintenanceId)}/validate?${qs}`, {
    method: 'POST'
  });
}

export async function submitReviewDecision(maintenanceId, decision, notes = '', operatorId = 'operator-local') {
  return await apiFetch(`/api/v1/playbooks/maintenance/records/${encodeURIComponent(maintenanceId)}/review`, {
    method: 'POST',
    body: JSON.stringify({
      decision,
      operator_id: operatorId,
      notes
    })
  });
}

export async function fetchPlaybookFreshness(playbookId) {
  return await apiFetch(`/api/v1/playbooks/maintenance/freshness/${encodeURIComponent(playbookId)}`);
}

export async function scanFreshness() {
  return await apiFetch('/api/v1/playbooks/maintenance/freshness/scan', {
    method: 'POST'
  });
}
