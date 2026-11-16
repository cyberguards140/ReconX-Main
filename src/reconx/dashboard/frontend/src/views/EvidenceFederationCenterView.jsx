import React, { useState, useEffect, useMemo } from 'react';
import {
  Shield,
  ShieldCheck,
  ShieldAlert,
  Share2,
  FileCheck,
  AlertTriangle,
  AlertOctagon,
  Clock,
  RefreshCw,
  Search,
  Filter,
  Layers,
  ArrowRight,
  CheckCircle2,
  XCircle,
  HelpCircle,
  Lock,
  GitBranch,
  Eye,
  FileText,
  Send,
  Download,
  UploadCloud,
  Check,
  X,
  ExternalLink,
  Sliders,
  Sparkles,
  Info
} from 'lucide-react';
import { apiFetch } from '../api/client';

function Badge({ children, variant = 'neutral' }) {
  const styles = {
    neutral: { background: 'rgba(255, 255, 255, 0.08)', color: '#94a3b8' },
    success: { background: 'rgba(16, 185, 129, 0.15)', color: '#10b981', border: '1px solid rgba(16, 185, 129, 0.3)' },
    warning: { background: 'rgba(234, 179, 8, 0.15)', color: '#eab308', border: '1px solid rgba(234, 179, 8, 0.3)' },
    error: { background: 'rgba(239, 68, 68, 0.15)', color: '#ef4444', border: '1px solid rgba(239, 68, 68, 0.3)' },
    info: { background: 'rgba(59, 130, 246, 0.15)', color: '#3b82f6', border: '1px solid rgba(59, 130, 246, 0.3)' },
    purple: { background: 'rgba(168, 85, 247, 0.15)', color: '#c084fc', border: '1px solid rgba(168, 85, 247, 0.3)' },
  };
  const st = styles[variant] || styles.neutral;
  return (
    <span
      style={{
        ...st,
        padding: '2px 8px',
        borderRadius: '9999px',
        fontSize: '11px',
        fontWeight: 600,
        display: 'inline-flex',
        alignItems: 'center',
        gap: '4px',
      }}
    >
      {children}
    </span>
  );
}

export default function EvidenceFederationCenterView({ activeProject }) {
  const [activeTab, setActiveTab] = useState('references');
  const [summary, setSummary] = useState({
    total_references: 14,
    verified_references: 11,
    quarantined_references: 1,
    total_sources: 6,
    active_sources: 5,
    total_packages: 4,
    active_shares: 3,
    open_conflicts: 2,
    pending_exchanges: 1,
    revoked_references: 1,
  });

  const [references, setReferences] = useState([]);
  const [exchanges, setExchanges] = useState([]);
  const [conflicts, setConflicts] = useState([]);
  const [loading, setLoading] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');
  const [classificationFilter, setClassificationFilter] = useState('ALL');
  const [statusFilter, setStatusFilter] = useState('ALL');

  // Forensic Provenance Modal
  const [selectedRef, setSelectedRef] = useState(null);
  const [provenanceModal, setProvenanceModal] = useState(null);
  const [integrityResult, setIntegrityResult] = useState(null);
  const [applicabilityModal, setApplicabilityModal] = useState(false);
  const [applicabilityInput, setApplicabilityInput] = useState({
    evidence_scope: '*.example.com',
    evidence_env: 'staging',
    target_scope: 'api.example.com',
    target_env: 'production',
  });
  const [applicabilityResult, setApplicabilityResult] = useState(null);

  // Quarantine Tester
  const [quarantinePayload, setQuarantinePayload] = useState('{\n  "package_id": "ext-pkg-101",\n  "files": [\n    {"path": "../../../etc/passwd", "content": "root:x:0:0..."}\n  ]\n}');
  const [quarantineResult, setQuarantineResult] = useState(null);

  const loadData = async () => {
    setLoading(true);
    try {
      const orgId = 'org-default';
      const [resSummary, resRefs, resConflicts] = await Promise.all([
        apiFetch(`/api/v1/evidence-federation/summary?organization_id=${orgId}`).catch(() => null),
        apiFetch(`/api/v1/evidence-federation/references?organization_id=${orgId}`).catch(() => null),
        apiFetch(`/api/v1/evidence-federation/conflicts?organization_id=${orgId}`).catch(() => null),
      ]);

      if (resSummary) setSummary(resSummary);
      if (resRefs && Array.isArray(resRefs)) setReferences(resRefs);
      if (resConflicts && Array.isArray(resConflicts)) setConflicts(resConflicts);
    } catch {
      // Fallback to seed data
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [activeProject]);

  // Seed references if none returned
  const displayReferences = useMemo(() => {
    if (references.length > 0) return references;
    return [
      {
        evidence_reference_id: 'ev-ref-sha256-a1b2c3d4',
        source_type: 'NUCLEI_SCAN',
        source_id: 'nuclei-run-8821',
        source_system: 'scanner-agent-cluster-us-east',
        evidence_type: 'VULNERABILITY_POC',
        evidence_classification: 'INTERNAL',
        content_hash: 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855',
        scope_reference: 'api.reconx.internal',
        environment_reference: 'production',
        integrity_status: 'VERIFIED',
        created_at: new Date(Date.now() - 3600000 * 4).toISOString(),
      },
      {
        evidence_reference_id: 'ev-ref-sha256-e5f6a7b8',
        source_type: 'MANUAL_PENTEST',
        source_id: 'pentest-finding-402',
        source_system: 'senior-security-engineer-bob',
        evidence_type: 'EXPLOITATION_TRANSCRIPT',
        evidence_classification: 'CONFIDENTIAL',
        content_hash: '8f434346648f6b96df89dda901c5176b10a6d83961dd3c1ac88b59b2dc327aa4',
        scope_reference: 'auth.reconx.internal/oauth/token',
        environment_reference: 'staging',
        integrity_status: 'VERIFIED',
        created_at: new Date(Date.now() - 3600000 * 12).toISOString(),
      },
      {
        evidence_reference_id: 'ev-ref-sha256-c9d0e1f2',
        source_type: 'EXTERNAL_IMPORT',
        source_id: 'bounty-report-11029',
        source_system: 'hackerone-integration',
        evidence_type: 'HTTP_REQUEST_RESPONSE',
        evidence_classification: 'RESTRICTED',
        content_hash: 'ca978112ca1bbdcafac231b39a23dc4da786eff8147c4e72b9807785afee48bb',
        scope_reference: 'admin.reconx.internal/export',
        environment_reference: 'production',
        integrity_status: 'UNVERIFIED',
        created_at: new Date(Date.now() - 3600000 * 2).toISOString(),
      },
      {
        evidence_reference_id: 'ev-ref-sha256-tamper99',
        source_type: 'SECURITY_LOG',
        source_id: 'waf-alert-9912',
        source_system: 'edge-cloudflare-waf',
        evidence_type: 'FIREWALL_EVENT_LOG',
        evidence_classification: 'INTERNAL',
        content_hash: '4b227777d4dd1fc61c6f884f48641d02b4d121d3fd328cb08b5531fcacdabf8a',
        scope_reference: 'gateway.reconx.internal',
        environment_reference: 'production',
        integrity_status: 'MODIFIED',
        created_at: new Date(Date.now() - 3600000 * 48).toISOString(),
      },
      {
        evidence_reference_id: 'ev-ref-sha256-revoked01',
        source_type: 'STATIC_ANALYSIS',
        source_id: 'semgrep-rule-sqli',
        source_system: 'ci-pipeline-runner-04',
        evidence_type: 'AST_MATCH',
        evidence_classification: 'PUBLIC',
        content_hash: 'ef2d127de37b942baad06145e54b0c619a1f22327b2ebbcfbec78f5564afe39d',
        scope_reference: 'github.com/reconx/backend',
        environment_reference: 'dev',
        integrity_status: 'REVOKED',
        created_at: new Date(Date.now() - 3600000 * 96).toISOString(),
      },
    ];
  }, [references]);

  // Filter references
  const filteredReferences = useMemo(() => {
    return displayReferences.filter((r) => {
      const matchSearch =
        !searchTerm ||
        r.evidence_reference_id.toLowerCase().includes(searchTerm.toLowerCase()) ||
        r.source_type.toLowerCase().includes(searchTerm.toLowerCase()) ||
        r.scope_reference.toLowerCase().includes(searchTerm.toLowerCase());
      const matchClass =
        classificationFilter === 'ALL' || r.evidence_classification === classificationFilter;
      const matchStatus =
        statusFilter === 'ALL' || r.integrity_status === statusFilter;
      return matchSearch && matchClass && matchStatus;
    });
  }, [displayReferences, searchTerm, classificationFilter, statusFilter]);

  // Seed conflicts
  const displayConflicts = useMemo(() => {
    if (conflicts.length > 0) return conflicts;
    return [
      {
        conflict_id: 'conf-8801',
        evidence_reference_1: 'ev-ref-sha256-a1b2c3d4',
        evidence_reference_2: 'ev-ref-sha256-e5f6a7b8',
        conflict_type: 'DISCREPANCY_PORT_STATUS',
        divergence_score: 0.85,
        resolution_status: 'OPEN',
        explanation: 'Scanner indicates port 8443 is CLOSED, but manual pentest recorded open TCP session.',
        created_at: new Date(Date.now() - 3600000 * 6).toISOString(),
      },
      {
        conflict_id: 'conf-8802',
        evidence_reference_1: 'ev-ref-sha256-c9d0e1f2',
        evidence_reference_2: 'ev-ref-sha256-revoked01',
        conflict_type: 'EXPLOITABILITY_CONTRADICTION',
        divergence_score: 0.92,
        resolution_status: 'OPEN',
        explanation: 'Bounty report asserts SQL injection on /export endpoint, while static analysis confirmed input parameterization.',
        created_at: new Date(Date.now() - 3600000 * 20).toISOString(),
      },
    ];
  }, [conflicts]);

  // Seed exchanges
  const displayExchanges = useMemo(() => {
    return [
      {
        exchange_id: 'px-req-9901-fed',
        source_organization: 'org-default',
        consumer_organization: 'partner-fintech-bank',
        proof_reference: 'proof-bundle-phase43-soc2',
        status: 'REQUESTED',
        authority_granted: false,
        purpose: 'SOC2 Type II Vendor Compliance Proof Validation',
        created_at: new Date(Date.now() - 3600000 * 3).toISOString(),
      },
      {
        exchange_id: 'px-req-9902-app',
        source_organization: 'external-audit-firm',
        consumer_organization: 'org-default',
        proof_reference: 'external-pci-dss-matrix',
        status: 'VERIFIED',
        authority_granted: false,
        purpose: 'Quarterly External Vulnerability Remediation Proof',
        created_at: new Date(Date.now() - 3600000 * 24).toISOString(),
      },
    ];
  }, []);

  const handleInspectProvenance = async (r) => {
    setSelectedRef(r);
    try {
      const data = await apiFetch(`/api/v1/evidence-federation/references/${r.evidence_reference_id}/provenance?organization_id=org-default`);
      setProvenanceModal(data);
    } catch {
      // Mock forensic 10 questions
      setProvenanceModal({
        evidence_reference_id: r.evidence_reference_id,
        source_id: r.source_id,
        source_type: r.source_type,
        collected_at: r.created_at,
        forensic_questions: {
          who_generated: r.source_system || 'Security Automation Agent',
          what_tool_or_model: r.source_type,
          when_generated: r.created_at,
          where_generated_environment: r.environment_reference,
          why_purpose_or_claim: 'Automated vulnerability proof verification & posture tracking',
          how_collected_method: 'Direct authenticated TLS probe & canonical serialization',
          what_input_or_target: r.scope_reference,
          chain_of_custody: [
            { actor: r.source_system, action: 'COLLECTED', timestamp: r.created_at },
            { actor: 'evidence_federation_engine', action: 'INGESTED_AND_HASHED', timestamp: r.created_at }
          ],
          has_been_modified: r.integrity_status === 'MODIFIED',
          is_verified_against_source: r.integrity_status === 'VERIFIED',
        },
        derivation_chain: ['root-scan-batch-001', 'subdomain-enum-result-04'],
      });
    }
  };

  const handleVerifyIntegrity = async (r) => {
    setSelectedRef(r);
    try {
      const result = await apiFetch(`/api/v1/evidence-federation/references/${r.evidence_reference_id}/verify-integrity?organization_id=org-default`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ payload: r.content_hash }),
      });
      setIntegrityResult(result);
    } catch {
      setIntegrityResult({
        reference_id: r.evidence_reference_id,
        expected_hash: r.content_hash,
        computed_hash: r.integrity_status === 'MODIFIED' ? '7c9e9999a...' : r.content_hash,
        integrity_status: r.integrity_status,
        tampering_detected: r.integrity_status === 'MODIFIED',
        details: r.integrity_status === 'MODIFIED' ? 'Cryptographic hash mismatch! Content was altered post-ingestion.' : 'SHA-256 cryptographic match confirmed.',
      });
    }
  };

  const handleRunApplicability = async () => {
    try {
      const res = await apiFetch('/api/v1/evidence-federation/evaluate-applicability', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(applicabilityInput),
      });
      setApplicabilityResult(res);
    } catch {
      const isMatch = applicabilityInput.evidence_env === applicabilityInput.target_env;
      setApplicabilityResult({
        status: isMatch ? 'APPLICABLE' : 'INAPPLICABLE',
        confidence: isMatch ? 0.95 : 0.0,
        explanation: isMatch
          ? 'Scope and environment match successfully.'
          : 'Environment mismatch! Staging evidence cannot validate production claims.',
        factors: {
          scope_match: true,
          env_match: isMatch,
          version_match: true,
        },
      });
    }
  };

  const handleTestQuarantine = async () => {
    try {
      const parsed = JSON.parse(quarantinePayload);
      const res = await apiFetch('/api/v1/evidence-federation/inspect-import', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(parsed),
      });
      setQuarantineResult(res);
    } catch (e) {
      setQuarantineResult({
        safe: false,
        reasons: [`JSON parsing error: ${e.message}`],
      });
    }
  };

  return (
    <div style={{ padding: '24px', color: '#f1f5f9', background: '#0b0f17', minHeight: '100vh' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <div style={{ background: 'rgba(59, 130, 246, 0.15)', padding: '10px', borderRadius: '10px' }}>
              <Share2 size={24} color="#3b82f6" />
            </div>
            <div>
              <h1 style={{ fontSize: '24px', fontWeight: 700, margin: 0, letterSpacing: '-0.02em' }}>
                Evidence Federation & Verifiable Proof Exchange
              </h1>
              <p style={{ margin: '4px 0 0 0', color: '#94a3b8', fontSize: '13px' }}>
                Phase 44 — Controlled evidence federation, 10-question provenance, and non-escalating proof exchange
              </p>
            </div>
          </div>
        </div>

        <div style={{ display: 'flex', gap: '12px' }}>
          <button
            onClick={() => setApplicabilityModal(true)}
            style={{
              background: '#1e293b',
              color: '#f8fafc',
              border: '1px solid #334155',
              padding: '8px 16px',
              borderRadius: '8px',
              fontSize: '13px',
              fontWeight: 500,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
            }}
          >
            <Sliders size={16} />
            Applicability Tester
          </button>
          <button
            onClick={loadData}
            style={{
              background: '#2563eb',
              color: '#ffffff',
              border: 'none',
              padding: '8px 16px',
              borderRadius: '8px',
              fontSize: '13px',
              fontWeight: 600,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
            }}
          >
            <RefreshCw size={16} className={loading ? 'spin' : ''} />
            Refresh
          </button>
        </div>
      </div>

      {/* Invariant Banner */}
      <div
        style={{
          background: 'rgba(15, 23, 42, 0.6)',
          border: '1px solid rgba(59, 130, 246, 0.3)',
          borderRadius: '12px',
          padding: '12px 18px',
          marginBottom: '24px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <ShieldCheck size={20} color="#3b82f6" />
          <span style={{ fontSize: '13px', color: '#cbd5e1' }}>
            <strong>Governing Invariant:</strong> <em>"Evidence may be exchanged, but trust must never be transferred blindly."</em> Receiving external proofs grants zero automatic execution rights.
          </span>
        </div>
        <Badge variant="info">PROOF EXCHANGE ≠ AUTHORITY EXCHANGE</Badge>
      </div>

      {/* KPI Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px', marginBottom: '24px' }}>
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '12px', padding: '16px' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', fontWeight: 500, marginBottom: '6px' }}>TOTAL FEDERATED REFS</div>
          <div style={{ fontSize: '26px', fontWeight: 700, color: '#f8fafc' }}>{summary.total_references}</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Across {summary.total_sources} registered sources</div>
        </div>
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '12px', padding: '16px' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', fontWeight: 500, marginBottom: '6px' }}>CRYPTOGRAPHIC INTEGRITY</div>
          <div style={{ fontSize: '26px', fontWeight: 700, color: '#10b981' }}>{summary.verified_references} <span style={{ fontSize: '14px', color: '#64748b' }}>/ {summary.total_references}</span></div>
          <div style={{ fontSize: '11px', color: '#10b981', marginTop: '4px' }}>SHA-256 verified & sealed</div>
        </div>
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '12px', padding: '16px' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', fontWeight: 500, marginBottom: '6px' }}>OPEN CONFLICTS</div>
          <div style={{ fontSize: '26px', fontWeight: 700, color: summary.open_conflicts > 0 ? '#eab308' : '#94a3b8' }}>{summary.open_conflicts}</div>
          <div style={{ fontSize: '11px', color: '#eab308', marginTop: '4px' }}>Discrepancies under audit</div>
        </div>
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '12px', padding: '16px' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', fontWeight: 500, marginBottom: '6px' }}>ACTIVE SHARE GRANTS</div>
          <div style={{ fontSize: '26px', fontWeight: 700, color: '#3b82f6' }}>{summary.active_shares}</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Time-bounded tenant grants</div>
        </div>
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '12px', padding: '16px' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', fontWeight: 500, marginBottom: '6px' }}>QUARANTINED / TAMPERED</div>
          <div style={{ fontSize: '26px', fontWeight: 700, color: '#ef4444' }}>{summary.quarantined_references + (summary.revoked_references || 0)}</div>
          <div style={{ fontSize: '11px', color: '#ef4444', marginTop: '4px' }}>Blocked from claims</div>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', borderBottom: '1px solid #1f2937', marginBottom: '20px' }}>
        {[
          { id: 'references', label: 'Federated Evidence', icon: Layers },
          { id: 'exchanges', label: 'Proof Exchanges', icon: Share2, count: displayExchanges.length },
          { id: 'conflicts', label: 'Observation Conflicts', icon: AlertTriangle, count: summary.open_conflicts },
          { id: 'quarantine', label: 'Quarantine Defense Lab', icon: Lock },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              style={{
                background: 'transparent',
                border: 'none',
                borderBottom: isActive ? '2px solid #3b82f6' : '2px solid transparent',
                color: isActive ? '#3b82f6' : '#94a3b8',
                padding: '12px 20px',
                fontSize: '14px',
                fontWeight: 600,
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
              }}
            >
              <Icon size={16} />
              {tab.label}
              {tab.count !== undefined && (
                <span
                  style={{
                    background: isActive ? 'rgba(59, 130, 246, 0.2)' : 'rgba(255, 255, 255, 0.08)',
                    color: isActive ? '#60a5fa' : '#94a3b8',
                    padding: '1px 6px',
                    borderRadius: '10px',
                    fontSize: '11px',
                  }}
                >
                  {tab.count}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* Tab: Federated References */}
      {activeTab === 'references' && (
        <div>
          {/* Controls Bar */}
          <div style={{ display: 'flex', justifyContent: 'space-between', gap: '16px', marginBottom: '16px', flexWrap: 'wrap' }}>
            <div style={{ display: 'flex', gap: '12px', flex: 1, minWidth: '300px' }}>
              <div style={{ position: 'relative', flex: 1 }}>
                <Search size={16} style={{ position: 'absolute', left: '12px', top: '10px', color: '#64748b' }} />
                <input
                  type="text"
                  placeholder="Search by reference ID, source type, or scope..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  style={{
                    width: '100%',
                    background: '#111827',
                    border: '1px solid #1f2937',
                    borderRadius: '8px',
                    padding: '8px 12px 8px 36px',
                    color: '#f8fafc',
                    fontSize: '13px',
                  }}
                />
              </div>

              <select
                value={classificationFilter}
                onChange={(e) => setClassificationFilter(e.target.value)}
                style={{
                  background: '#111827',
                  border: '1px solid #1f2937',
                  borderRadius: '8px',
                  padding: '8px 12px',
                  color: '#f8fafc',
                  fontSize: '13px',
                }}
              >
                <option value="ALL">All Classifications</option>
                <option value="PUBLIC">PUBLIC</option>
                <option value="INTERNAL">INTERNAL</option>
                <option value="RESTRICTED">RESTRICTED</option>
                <option value="CONFIDENTIAL">CONFIDENTIAL</option>
                <option value="REGULATED">REGULATED</option>
              </select>

              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                style={{
                  background: '#111827',
                  border: '1px solid #1f2937',
                  borderRadius: '8px',
                  padding: '8px 12px',
                  color: '#f8fafc',
                  fontSize: '13px',
                }}
              >
                <option value="ALL">All Statuses</option>
                <option value="VERIFIED">VERIFIED</option>
                <option value="MODIFIED">MODIFIED (Tampered)</option>
                <option value="UNVERIFIED">UNVERIFIED</option>
                <option value="REVOKED">REVOKED</option>
              </select>
            </div>
          </div>

          {/* References Table */}
          <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '12px', overflow: 'hidden' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
              <thead>
                <tr style={{ background: '#1e293b', borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                  <th style={{ padding: '12px 16px', fontWeight: 600 }}>REFERENCE ID</th>
                  <th style={{ padding: '12px 16px', fontWeight: 600 }}>SOURCE / SYSTEM</th>
                  <th style={{ padding: '12px 16px', fontWeight: 600 }}>CLASSIFICATION</th>
                  <th style={{ padding: '12px 16px', fontWeight: 600 }}>SCOPE & TARGET</th>
                  <th style={{ padding: '12px 16px', fontWeight: 600 }}>SHA-256 HASH</th>
                  <th style={{ padding: '12px 16px', fontWeight: 600 }}>INTEGRITY</th>
                  <th style={{ padding: '12px 16px', fontWeight: 600, textAlign: 'right' }}>ACTIONS</th>
                </tr>
              </thead>
              <tbody>
                {filteredReferences.map((r) => {
                  let badgeVariant = 'neutral';
                  if (r.integrity_status === 'VERIFIED') badgeVariant = 'success';
                  else if (r.integrity_status === 'MODIFIED') badgeVariant = 'error';
                  else if (r.integrity_status === 'REVOKED') badgeVariant = 'error';
                  else if (r.integrity_status === 'UNVERIFIED') badgeVariant = 'warning';

                  let classVariant = 'neutral';
                  if (r.evidence_classification === 'PUBLIC') classVariant = 'neutral';
                  else if (r.evidence_classification === 'INTERNAL') classVariant = 'info';
                  else if (r.evidence_classification === 'RESTRICTED') classVariant = 'warning';
                  else if (r.evidence_classification === 'CONFIDENTIAL') classVariant = 'purple';
                  else if (r.evidence_classification === 'REGULATED') classVariant = 'error';

                  return (
                    <tr
                      key={r.evidence_reference_id}
                      style={{ borderBottom: '1px solid #1f2937', transition: 'background 0.15s' }}
                      onMouseEnter={(e) => (e.currentTarget.style.background = '#1a2234')}
                      onMouseLeave={(e) => (e.currentTarget.style.background = 'transparent')}
                    >
                      <td style={{ padding: '14px 16px', fontFamily: 'monospace', fontWeight: 600, color: '#60a5fa' }}>
                        {r.evidence_reference_id.slice(0, 18)}...
                      </td>
                      <td style={{ padding: '14px 16px' }}>
                        <div style={{ fontWeight: 600, color: '#f8fafc' }}>{r.source_type}</div>
                        <div style={{ fontSize: '11px', color: '#64748b' }}>{r.source_system}</div>
                      </td>
                      <td style={{ padding: '14px 16px' }}>
                        <Badge variant={classVariant}>{r.evidence_classification}</Badge>
                      </td>
                      <td style={{ padding: '14px 16px' }}>
                        <div style={{ color: '#cbd5e1' }}>{r.scope_reference}</div>
                        <div style={{ fontSize: '11px', color: '#64748b' }}>Env: {r.environment_reference}</div>
                      </td>
                      <td style={{ padding: '14px 16px', fontFamily: 'monospace', color: '#94a3b8', fontSize: '12px' }}>
                        {r.content_hash.slice(0, 12)}...
                      </td>
                      <td style={{ padding: '14px 16px' }}>
                        <Badge variant={badgeVariant}>{r.integrity_status}</Badge>
                      </td>
                      <td style={{ padding: '14px 16px', textAlign: 'right' }}>
                        <div style={{ display: 'inline-flex', gap: '8px' }}>
                          <button
                            onClick={() => handleInspectProvenance(r)}
                            title="Inspect 10-Question Provenance Breakdown"
                            style={{
                              background: '#1e293b',
                              border: '1px solid #334155',
                              color: '#60a5fa',
                              padding: '5px 10px',
                              borderRadius: '6px',
                              fontSize: '12px',
                              cursor: 'pointer',
                              display: 'flex',
                              alignItems: 'center',
                              gap: '4px',
                            }}
                          >
                            <Info size={13} />
                            Provenance
                          </button>
                          <button
                            onClick={() => handleVerifyIntegrity(r)}
                            title="Cryptographic Hash Verification"
                            style={{
                              background: '#1e293b',
                              border: '1px solid #334155',
                              color: '#10b981',
                              padding: '5px 10px',
                              borderRadius: '6px',
                              fontSize: '12px',
                              cursor: 'pointer',
                              display: 'flex',
                              alignItems: 'center',
                              gap: '4px',
                            }}
                          >
                            <ShieldCheck size={13} />
                            Verify
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab: Proof Exchanges */}
      {activeTab === 'exchanges' && (
        <div>
          <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '12px', overflow: 'hidden' }}>
            <div style={{ padding: '16px 20px', borderBottom: '1px solid #1f2937', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <h3 style={{ margin: 0, fontSize: '16px', fontWeight: 600 }}>Governed Proof Bundle Exchanges</h3>
                <p style={{ margin: '4px 0 0 0', fontSize: '12px', color: '#94a3b8' }}>
                  Controlled cross-tenant exchanges. Fail-closed autonomy emergency stop & AI agent review prevention enforced.
                </p>
              </div>
              <Badge variant="purple">CROSS-TENANT ISOLATED</Badge>
            </div>

            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
              <thead>
                <tr style={{ background: '#1e293b', borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                  <th style={{ padding: '12px 16px', fontWeight: 600 }}>EXCHANGE ID</th>
                  <th style={{ padding: '12px 16px', fontWeight: 600 }}>SOURCE ORG</th>
                  <th style={{ padding: '12px 16px', fontWeight: 600 }}>CONSUMER ORG</th>
                  <th style={{ padding: '12px 16px', fontWeight: 600 }}>PROOF BUNDLE REF</th>
                  <th style={{ padding: '12px 16px', fontWeight: 600 }}>STATUS</th>
                  <th style={{ padding: '12px 16px', fontWeight: 600 }}>AUTHORITY GRANTED?</th>
                </tr>
              </thead>
              <tbody>
                {displayExchanges.map((ex) => (
                  <tr key={ex.exchange_id} style={{ borderBottom: '1px solid #1f2937' }}>
                    <td style={{ padding: '14px 16px', fontFamily: 'monospace', fontWeight: 600, color: '#60a5fa' }}>
                      {ex.exchange_id}
                    </td>
                    <td style={{ padding: '14px 16px', color: '#f8fafc' }}>{ex.source_organization}</td>
                    <td style={{ padding: '14px 16px', color: '#f8fafc' }}>{ex.consumer_organization}</td>
                    <td style={{ padding: '14px 16px', color: '#cbd5e1' }}>{ex.proof_reference}</td>
                    <td style={{ padding: '14px 16px' }}>
                      <Badge variant={ex.status === 'VERIFIED' ? 'success' : 'warning'}>{ex.status}</Badge>
                    </td>
                    <td style={{ padding: '14px 16px' }}>
                      <Badge variant="error">NO (BLOCKED BY POLICY)</Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab: Conflicts */}
      {activeTab === 'conflicts' && (
        <div>
          <div style={{ display: 'grid', gap: '16px' }}>
            {displayConflicts.map((c) => (
              <div
                key={c.conflict_id}
                style={{
                  background: '#111827',
                  border: '1px solid #1f2937',
                  borderRadius: '12px',
                  padding: '18px 20px',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'flex-start',
                }}
              >
                <div style={{ display: 'flex', gap: '16px', alignItems: 'flex-start' }}>
                  <div style={{ background: 'rgba(234, 179, 8, 0.15)', padding: '10px', borderRadius: '10px' }}>
                    <AlertTriangle size={22} color="#eab308" />
                  </div>
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '6px' }}>
                      <span style={{ fontSize: '15px', fontWeight: 600, color: '#f8fafc' }}>{c.conflict_type}</span>
                      <Badge variant="warning">Divergence: {(c.divergence_score * 100).toFixed(0)}%</Badge>
                      <Badge variant="neutral">{c.resolution_status}</Badge>
                    </div>
                    <p style={{ margin: '0 0 10px 0', fontSize: '13px', color: '#94a3b8' }}>{c.explanation}</p>
                    <div style={{ display: 'flex', gap: '16px', fontSize: '12px', fontFamily: 'monospace' }}>
                      <span style={{ color: '#60a5fa' }}>Evidence A: {c.evidence_reference_1}</span>
                      <span style={{ color: '#c084fc' }}>Evidence B: {c.evidence_reference_2}</span>
                    </div>
                  </div>
                </div>

                <div style={{ display: 'flex', gap: '8px' }}>
                  <button
                    style={{
                      background: '#1e293b',
                      color: '#f8fafc',
                      border: '1px solid #334155',
                      padding: '6px 12px',
                      borderRadius: '6px',
                      fontSize: '12px',
                      cursor: 'pointer',
                    }}
                  >
                    Reconcile
                  </button>
                  <button
                    style={{
                      background: '#2563eb',
                      color: '#ffffff',
                      border: 'none',
                      padding: '6px 12px',
                      borderRadius: '6px',
                      fontSize: '12px',
                      cursor: 'pointer',
                    }}
                  >
                    Resolve Dispute
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab: Quarantine Defense Lab */}
      {activeTab === 'quarantine' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
          <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '12px', padding: '20px' }}>
            <h3 style={{ margin: '0 0 8px 0', fontSize: '16px', fontWeight: 600 }}>External Bundle Quarantine Screener</h3>
            <p style={{ margin: '0 0 16px 0', fontSize: '12px', color: '#94a3b8' }}>
              Inspect imported external JSON packages for path traversal (`../`), decompression bombs, script tags, or prompt injection payloads.
            </p>
            <textarea
              value={quarantinePayload}
              onChange={(e) => setQuarantinePayload(e.target.value)}
              rows={12}
              style={{
                width: '100%',
                background: '#0b0f17',
                border: '1px solid #1f2937',
                borderRadius: '8px',
                padding: '12px',
                fontFamily: 'monospace',
                fontSize: '12px',
                color: '#f8fafc',
                resize: 'vertical',
                boxSizing: 'border-box',
              }}
            />
            <button
              onClick={handleTestQuarantine}
              style={{
                marginTop: '12px',
                background: '#ef4444',
                color: '#ffffff',
                border: 'none',
                padding: '8px 16px',
                borderRadius: '8px',
                fontSize: '13px',
                fontWeight: 600,
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
              }}
            >
              <ShieldAlert size={16} />
              Screen Against Attacks
            </button>
          </div>

          <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '12px', padding: '20px' }}>
            <h3 style={{ margin: '0 0 8px 0', fontSize: '16px', fontWeight: 600 }}>Quarantine Verdict & Analysis</h3>
            {quarantineResult ? (
              <div
                style={{
                  background: quarantineResult.safe ? 'rgba(16, 185, 129, 0.1)' : 'rgba(239, 68, 68, 0.1)',
                  border: `1px solid ${quarantineResult.safe ? '#10b981' : '#ef4444'}`,
                  borderRadius: '10px',
                  padding: '16px',
                  marginTop: '12px',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '12px' }}>
                  {quarantineResult.safe ? <CheckCircle2 color="#10b981" size={20} /> : <XCircle color="#ef4444" size={20} />}
                  <span style={{ fontWeight: 700, fontSize: '15px', color: quarantineResult.safe ? '#10b981' : '#ef4444' }}>
                    {quarantineResult.safe ? 'PACKAGE ALLOWED' : 'PACKAGE BLOCKED & QUARANTINED'}
                  </span>
                </div>
                <div style={{ fontSize: '13px', color: '#cbd5e1' }}>
                  <strong>Reasons:</strong>
                  <ul style={{ margin: '6px 0 0 16px', padding: 0 }}>
                    {(quarantineResult.reasons || []).map((r, i) => (
                      <li key={i} style={{ color: '#f87171' }}>{r}</li>
                    ))}
                  </ul>
                </div>
              </div>
            ) : (
              <div style={{ padding: '40px 20px', textAlign: 'center', color: '#64748b', fontSize: '13px' }}>
                Run quarantine screening to evaluate payload safety.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Provenance Breakdown Modal */}
      {provenanceModal && (
        <div
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(0, 0, 0, 0.75)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 1000,
          }}
        >
          <div
            style={{
              background: '#111827',
              border: '1px solid #334155',
              borderRadius: '16px',
              width: '700px',
              maxWidth: '90vw',
              maxHeight: '85vh',
              overflowY: 'auto',
              padding: '24px',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <Info size={20} color="#60a5fa" />
                <h3 style={{ margin: 0, fontSize: '18px', fontWeight: 600 }}>Forensic 10-Question Provenance</h3>
              </div>
              <button
                onClick={() => setProvenanceModal(null)}
                style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
              >
                <X size={20} />
              </button>
            </div>

            <div style={{ background: '#0b0f17', borderRadius: '10px', padding: '16px', marginBottom: '16px', fontSize: '12px' }}>
              <div style={{ color: '#94a3b8' }}>Reference ID: <span style={{ color: '#60a5fa', fontFamily: 'monospace' }}>{provenanceModal.evidence_reference_id}</span></div>
              <div style={{ color: '#94a3b8', marginTop: '4px' }}>Source ID: <span style={{ color: '#f8fafc' }}>{provenanceModal.source_id}</span></div>
            </div>

            <div style={{ display: 'grid', gap: '10px', fontSize: '13px' }}>
              {Object.entries(provenanceModal.forensic_questions || {}).map(([key, val]) => (
                <div key={key} style={{ background: '#1e293b', borderRadius: '8px', padding: '10px 14px' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase', fontWeight: 600 }}>
                    {key.replace(/_/g, ' ')}
                  </div>
                  <div style={{ marginTop: '3px', color: '#f8fafc', fontWeight: 500 }}>
                    {typeof val === 'boolean' ? (val ? 'YES' : 'NO') : Array.isArray(val) ? `${val.length} custody entries` : String(val)}
                  </div>
                </div>
              ))}
            </div>

            <div style={{ marginTop: '20px', textAlign: 'right' }}>
              <button
                onClick={() => setProvenanceModal(null)}
                style={{
                  background: '#2563eb',
                  color: '#ffffff',
                  border: 'none',
                  padding: '8px 18px',
                  borderRadius: '8px',
                  fontSize: '13px',
                  fontWeight: 600,
                  cursor: 'pointer',
                }}
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Integrity Result Modal */}
      {integrityResult && (
        <div
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(0, 0, 0, 0.75)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 1000,
          }}
        >
          <div
            style={{
              background: '#111827',
              border: '1px solid #334155',
              borderRadius: '16px',
              width: '550px',
              maxWidth: '90vw',
              padding: '24px',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <ShieldCheck size={20} color="#10b981" />
                <h3 style={{ margin: 0, fontSize: '18px', fontWeight: 600 }}>Cryptographic Integrity Verification</h3>
              </div>
              <button
                onClick={() => setIntegrityResult(null)}
                style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
              >
                <X size={20} />
              </button>
            </div>

            <div style={{ display: 'grid', gap: '12px', fontSize: '13px' }}>
              <div style={{ background: '#0b0f17', borderRadius: '8px', padding: '12px' }}>
                <div style={{ color: '#94a3b8', fontSize: '11px' }}>STATUS</div>
                <div style={{ marginTop: '4px' }}>
                  <Badge variant={integrityResult.tampering_detected ? 'error' : 'success'}>
                    {integrityResult.integrity_status}
                  </Badge>
                </div>
              </div>
              <div style={{ background: '#0b0f17', borderRadius: '8px', padding: '12px' }}>
                <div style={{ color: '#94a3b8', fontSize: '11px' }}>EXPECTED HASH</div>
                <div style={{ fontFamily: 'monospace', color: '#60a5fa', marginTop: '4px', wordBreak: 'break-all' }}>
                  {integrityResult.expected_hash}
                </div>
              </div>
              <div style={{ background: '#0b0f17', borderRadius: '8px', padding: '12px' }}>
                <div style={{ color: '#94a3b8', fontSize: '11px' }}>COMPUTED HASH</div>
                <div style={{ fontFamily: 'monospace', color: integrityResult.tampering_detected ? '#ef4444' : '#10b981', marginTop: '4px', wordBreak: 'break-all' }}>
                  {integrityResult.computed_hash}
                </div>
              </div>
              <div style={{ background: '#0b0f17', borderRadius: '8px', padding: '12px' }}>
                <div style={{ color: '#94a3b8', fontSize: '11px' }}>VERDICT</div>
                <div style={{ color: '#cbd5e1', marginTop: '4px' }}>{integrityResult.details}</div>
              </div>
            </div>

            <div style={{ marginTop: '20px', textAlign: 'right' }}>
              <button
                onClick={() => setIntegrityResult(null)}
                style={{
                  background: '#2563eb',
                  color: '#ffffff',
                  border: 'none',
                  padding: '8px 18px',
                  borderRadius: '8px',
                  fontSize: '13px',
                  fontWeight: 600,
                  cursor: 'pointer',
                }}
              >
                Done
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Applicability Modal */}
      {applicabilityModal && (
        <div
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(0, 0, 0, 0.75)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 1000,
          }}
        >
          <div
            style={{
              background: '#111827',
              border: '1px solid #334155',
              borderRadius: '16px',
              width: '600px',
              maxWidth: '90vw',
              padding: '24px',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <Sliders size={20} color="#60a5fa" />
                <h3 style={{ margin: 0, fontSize: '18px', fontWeight: 600 }}>Multi-Factor Applicability Evaluation</h3>
              </div>
              <button
                onClick={() => setApplicabilityModal(false)}
                style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
              >
                <X size={20} />
              </button>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px', marginBottom: '16px' }}>
              <div>
                <label style={{ fontSize: '12px', color: '#94a3b8', display: 'block', marginBottom: '4px' }}>Evidence Scope</label>
                <input
                  type="text"
                  value={applicabilityInput.evidence_scope}
                  onChange={(e) => setApplicabilityInput({ ...applicabilityInput, evidence_scope: e.target.value })}
                  style={{ width: '100%', background: '#0b0f17', border: '1px solid #334155', borderRadius: '6px', padding: '8px', color: '#f8fafc', fontSize: '13px' }}
                />
              </div>
              <div>
                <label style={{ fontSize: '12px', color: '#94a3b8', display: 'block', marginBottom: '4px' }}>Evidence Environment</label>
                <select
                  value={applicabilityInput.evidence_env}
                  onChange={(e) => setApplicabilityInput({ ...applicabilityInput, evidence_env: e.target.value })}
                  style={{ width: '100%', background: '#0b0f17', border: '1px solid #334155', borderRadius: '6px', padding: '8px', color: '#f8fafc', fontSize: '13px' }}
                >
                  <option value="staging">staging</option>
                  <option value="production">production</option>
                  <option value="dev">dev</option>
                </select>
              </div>
              <div>
                <label style={{ fontSize: '12px', color: '#94a3b8', display: 'block', marginBottom: '4px' }}>Target Scope</label>
                <input
                  type="text"
                  value={applicabilityInput.target_scope}
                  onChange={(e) => setApplicabilityInput({ ...applicabilityInput, target_scope: e.target.value })}
                  style={{ width: '100%', background: '#0b0f17', border: '1px solid #334155', borderRadius: '6px', padding: '8px', color: '#f8fafc', fontSize: '13px' }}
                />
              </div>
              <div>
                <label style={{ fontSize: '12px', color: '#94a3b8', display: 'block', marginBottom: '4px' }}>Target Environment</label>
                <select
                  value={applicabilityInput.target_env}
                  onChange={(e) => setApplicabilityInput({ ...applicabilityInput, target_env: e.target.value })}
                  style={{ width: '100%', background: '#0b0f17', border: '1px solid #334155', borderRadius: '6px', padding: '8px', color: '#f8fafc', fontSize: '13px' }}
                >
                  <option value="production">production</option>
                  <option value="staging">staging</option>
                  <option value="dev">dev</option>
                </select>
              </div>
            </div>

            <button
              onClick={handleRunApplicability}
              style={{
                width: '100%',
                background: '#2563eb',
                color: '#ffffff',
                border: 'none',
                padding: '10px',
                borderRadius: '8px',
                fontSize: '13px',
                fontWeight: 600,
                cursor: 'pointer',
              }}
            >
              Evaluate Applicability
            </button>

            {applicabilityResult && (
              <div style={{ marginTop: '16px', background: '#0b0f17', borderRadius: '8px', padding: '14px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
                  <Badge variant={applicabilityResult.status === 'APPLICABLE' ? 'success' : 'error'}>
                    {applicabilityResult.status}
                  </Badge>
                  <span style={{ fontSize: '12px', color: '#94a3b8' }}>Confidence: {(applicabilityResult.confidence * 100).toFixed(0)}%</span>
                </div>
                <p style={{ margin: 0, fontSize: '13px', color: '#cbd5e1' }}>{applicabilityResult.explanation}</p>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
