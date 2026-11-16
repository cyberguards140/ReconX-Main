/**
 * Frontend API Client Adapter for Horizon Stage 384:
 * Versioned Research Playbooks, Reusable Workflow Templates & Safe Strategy Governance.
 *
 * Stage Identifier: HZN-384-RESEARCH-PLAYBOOKS
 * Safety Invariant: HZN-384-NO-IMPLICIT-EXECUTION-PLAYBOOK
 * Strict Sandbox: max_offline_requests_budget = 0
 */

import { apiFetch } from './client';

const FALLBACK_PLAYBOOKS = [
  {
    playbook_id: 'PBK-DNS-STANDARD',
    version: '1.0.0',
    revision: 1,
    name: 'DNS Resolution & SPF/DKIM Verification Playbook',
    description: 'Standardized passive DNS reconnaissance procedure with RFC 7208 strict concatenation and SHA-256 evidence validation. Derived from Stage 383 experiment EXP-8F92A10C.',
    category: 'dns_analysis',
    author_id: 'researcher-lead',
    originating_experiment_id: 'EXP-8F92A10C',
    originating_pattern_id: 'PAT-HZN-382-001',
    target_scope: 'IN_SCOPE',
    parameters_schema: [
      {
        name: 'target',
        parameter_type: 'STRING',
        description: 'Target root domain to analyze',
        default_value: 'example.com',
        is_required: true
      },
      {
        name: 'timeout_seconds',
        parameter_type: 'INTEGER',
        description: 'Per-step DNS query timeout in seconds',
        default_value: 15,
        is_required: false
      }
    ],
    steps: {
      'ST-s1': {
        step_template_id: 'ST-s1',
        title: 'Passive DNS Zone Discovery',
        description: 'Query public passive DNS records for nameservers and mail exchangers',
        step_type: 'CAPABILITY_EXECUTION',
        capability_id: 'cap_dns_lookup',
        parameters_template: { target: '${target}', record_types: ['NS', 'MX', 'TXT'] },
        required_evidence_types: ['structured_contract_receipt', 'cryptographic_sha256_hash'],
        verification_postconditions: ['CONTRACT_VALIDATION'],
        risk_gate_profile: 'STANDARD'
      },
      'ST-s2': {
        step_template_id: 'ST-s2',
        title: 'SPF & DKIM Policy Strict Parsing',
        description: 'Parse multi-string TXT records and validate cryptographic signing keys',
        step_type: 'CAPABILITY_EXECUTION',
        capability_id: 'cap_txt_validator',
        parameters_template: { target: '${target}', strict_mode: true },
        required_evidence_types: ['structured_contract_receipt', 'cryptographic_sha256_hash'],
        verification_postconditions: ['CONTRACT_VALIDATION', 'EVIDENCE_INTEGRITY'],
        risk_gate_profile: 'STANDARD'
      }
    },
    dependencies: [
      {
        source_step_template_id: 'ST-s1',
        target_step_template_id: 'ST-s2',
        dependency_type: 'STATE_PREREQUISITE'
      }
    ],
    lifecycle_status: 'ACTIVE',
    content_hash: '9a84f3c881ef0321a4bc58941203923485abcf019348e89d1029348ab123498f',
    approved_by: 'researcher-lead',
    approved_at: '2026-11-01T14:00:00Z',
    review_notes: 'Fully verified against Stage 383 experiment EXP-8F92A10C. Contract validation rate +30%. Approved for active use.',
    tags: ['dns', 'spf', 'dkim', 'stage384'],
    created_at: '2026-11-01T13:45:00Z',
    updated_at: '2026-11-01T14:00:00Z'
  },
  {
    playbook_id: 'PBK-PORT-TLS-SCAN',
    version: '0.9.0',
    revision: 1,
    name: 'Dual-Source TLS Service Fingerprint Playbook',
    description: 'Service enumeration with fallback SNI certificate handshake capture to resolve missing artifact regressions.',
    category: 'service_discovery',
    author_id: 'researcher-local',
    originating_experiment_id: 'EXP-1C49F30E',
    originating_pattern_id: null,
    target_scope: 'IN_SCOPE',
    parameters_schema: [
      {
        name: 'target',
        parameter_type: 'STRING',
        description: 'Target IP or hostname',
        default_value: '192.168.1.1',
        is_required: true
      }
    ],
    steps: {
      'ST-p1': {
        step_template_id: 'ST-p1',
        title: 'Port Discovery Probe',
        description: 'Scan standard HTTPS & management ports (443, 8443, 9443)',
        step_type: 'CAPABILITY_EXECUTION',
        capability_id: 'cap_port_scanner',
        parameters_template: { target: '${target}', ports: [443, 8443, 9443] },
        required_evidence_types: ['tls_handshake_receipt'],
        verification_postconditions: ['CONTRACT_VALIDATION'],
        risk_gate_profile: 'STANDARD'
      }
    },
    dependencies: [],
    lifecycle_status: 'PENDING_REVIEW',
    content_hash: '3bc948a123f8901238495aebc894102948bcae91823901485293481230491823',
    approved_by: null,
    approved_at: null,
    review_notes: 'Submitted for operator review.',
    tags: ['tls', 'port_scan', 'stage384'],
    created_at: '2026-11-01T14:10:00Z',
    updated_at: '2026-11-01T14:15:00Z'
  }
];

export async function getPlaybookDiagnostics() {
  try {
    const res = await apiFetch('/api/v1/playbooks/diagnostics');
    return res;
  } catch (err) {
    try {
      const fallback = await apiFetch('/api/v1/stage-384/status');
      return fallback;
    } catch {
      return {
        stage: 'Stage 384',
        stage_identifier: 'HZN-384-RESEARCH-PLAYBOOKS',
        safety_invariant: 'HZN-384-NO-IMPLICIT-EXECUTION-PLAYBOOK',
        strict_sandbox: true,
        max_offline_requests_budget: 0,
        offline_mode_enforced: true,
        service: 'ResearchPlaybookService (Offline fallback)',
        status: 'OPERATIONAL',
        playbooks_count: FALLBACK_PLAYBOOKS.length,
        status_breakdown: {
          DRAFT: 0,
          PENDING_REVIEW: 1,
          APPROVED: 0,
          ACTIVE: 1,
          DEPRECATED: 0,
          ARCHIVED: 0,
          REVOKED: 0
        },
        timestamp: new Date().toISOString()
      };
    }
  }
}

export async function listPlaybooks(statusFilter = null, category = null, limit = 50) {
  try {
    const params = new URLSearchParams();
    if (statusFilter) params.append('status', statusFilter);
    if (category) params.append('category', category);
    params.append('limit', limit);
    const res = await apiFetch(`/api/v1/playbooks?${params.toString()}`);
    return res.playbooks || [];
  } catch (err) {
    console.warn('[ResearchPlaybook API] listPlaybooks fallback:', err);
    let list = [...FALLBACK_PLAYBOOKS];
    if (statusFilter) list = list.filter(p => p.lifecycle_status === statusFilter);
    if (category) list = list.filter(p => p.category === category);
    return list.slice(0, limit);
  }
}

export async function getPlaybook(playbookId, version = null) {
  try {
    const url = version ? `/api/v1/playbooks/${playbookId}?version=${version}` : `/api/v1/playbooks/${playbookId}`;
    const res = await apiFetch(url);
    return res;
  } catch (err) {
    console.warn(`[ResearchPlaybook API] getPlaybook fallback for ${playbookId}:`, err);
    const found = FALLBACK_PLAYBOOKS.find(p => p.playbook_id === playbookId && (!version || p.version === version));
    if (found) return found;
    throw err;
  }
}

export async function listPlaybookVersions(playbookId) {
  try {
    const res = await apiFetch(`/api/v1/playbooks/${playbookId}/versions`);
    return res.versions || [];
  } catch (err) {
    console.warn(`[ResearchPlaybook API] listPlaybookVersions fallback for ${playbookId}:`, err);
    return FALLBACK_PLAYBOOKS.filter(p => p.playbook_id === playbookId);
  }
}

export async function createPlaybook(payload) {
  return await apiFetch('/api/v1/playbooks', {
    method: 'POST',
    body: JSON.stringify(payload)
  });
}

export async function synthesizeFromExperiment(payload) {
  return await apiFetch('/api/v1/playbooks/synthesize-from-experiment', {
    method: 'POST',
    body: JSON.stringify(payload)
  });
}

export async function diffPlaybooks(baseId, compareId, baseVersion = null, compareVersion = null) {
  return await apiFetch('/api/v1/playbooks/diff', {
    method: 'POST',
    body: JSON.stringify({
      base_id: baseId,
      base_version: baseVersion,
      compare_id: compareId,
      compare_version: compareVersion
    })
  });
}

export async function submitPlaybookForReview(playbookId, version = null) {
  const url = version ? `/api/v1/playbooks/${playbookId}/submit?version=${version}` : `/api/v1/playbooks/${playbookId}/submit`;
  return await apiFetch(url, { method: 'POST' });
}

export async function approvePlaybook(playbookId, { operator_id, version = null, notes = null }) {
  return await apiFetch(`/api/v1/playbooks/${playbookId}/approve`, {
    method: 'POST',
    body: JSON.stringify({ operator_id, version, notes })
  });
}

export async function activatePlaybook(playbookId, version = null) {
  const url = version ? `/api/v1/playbooks/${playbookId}/activate?version=${version}` : `/api/v1/playbooks/${playbookId}/activate`;
  return await apiFetch(url, { method: 'POST' });
}

export async function deprecatePlaybook(playbookId, { reason, version = null }) {
  return await apiFetch(`/api/v1/playbooks/${playbookId}/deprecate`, {
    method: 'POST',
    body: JSON.stringify({ reason, version })
  });
}

export async function revokePlaybook(playbookId, { reason, version = null }) {
  return await apiFetch(`/api/v1/playbooks/${playbookId}/revoke`, {
    method: 'POST',
    body: JSON.stringify({ reason, version })
  });
}

export async function branchPlaybookVersion(playbookId, { bump_type = 'minor', version = null, author_id = 'researcher-local' }) {
  return await apiFetch(`/api/v1/playbooks/${playbookId}/branch`, {
    method: 'POST',
    body: JSON.stringify({ bump_type, version, author_id })
  });
}

export async function instantiatePlaybook(playbookId, payload) {
  return await apiFetch(`/api/v1/playbooks/${playbookId}/instantiate`, {
    method: 'POST',
    body: JSON.stringify(payload)
  });
}

export async function deletePlaybookVersion(playbookId, version) {
  return await apiFetch(`/api/v1/playbooks/${playbookId}?version=${version}`, {
    method: 'DELETE'
  });
}
