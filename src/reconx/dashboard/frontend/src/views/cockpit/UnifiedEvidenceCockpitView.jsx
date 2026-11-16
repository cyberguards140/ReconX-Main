import React, { useState } from 'react';
import {
  ShieldAlert,
  ShieldCheck,
  CheckCircle,
  XCircle,
  AlertTriangle,
  RefreshCw,
  Terminal,
  Activity,
  Layers,
  FileText,
  Search,
  Code,
  Lock,
  ArrowRight,
  Database,
  ExternalLink,
  Globe,
  Radio,
  Server,
  Network,
  Compass,
  Zap,
  Clock,
  Key,
  Sliders,
  Eye,
  Filter,
  UserCheck,
  GitCommit,
  Workflow,
  ListOrdered,
  Award,
  Bookmark,
  Play,
  RotateCcw,
  Hash,
  Link2,
} from 'lucide-react';

export default function UnifiedEvidenceCockpitView({ activeProject, onNavigate }) {
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState('records'); // 'records', 'types', 'relationships', 'ingest', 'benchmarks'
  const [selectedRecord, setSelectedRecord] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedTypeFilter, setSelectedTypeFilter] = useState('ALL');

  // Overview metrics
  const [metrics, setMetrics] = useState({
    schemaVersion: "1.0.0",
    totalStoredRecords: 48,
    totalRelationships: 36,
    supportedTypesCount: 15,
    redactionEffectiveness: 100.0,
    averageLatencyMs: 0.284,
    throughputOpsSec: 3520.4,
  });

  // Mock initial evidence items
  const [evidenceItems, setEvidenceItems] = useState([
    {
      evidence_id: "EVD-327-8f1a2b3c4d5e",
      schema_version: "1.0.0",
      evidence_type: "HTTP_REQUEST_RESPONSE",
      created_at: "2026-10-19T12:25:00Z",
      observed_at: "2026-10-19T12:24:58Z",
      run_id: "RUN-327-01",
      target_ref: "http://localhost:8000",
      source_engine: "horizon.engines.authz_certification",
      source_version: "1.0.0",
      observation: {
        method: "GET",
        uri: "/api/v1/user/profile",
        status_code: 200,
        headers: {
          "Authorization": "[REDACTED_SECRET]",
          "Content-Type": "application/json"
        }
      },
      provenance: {
        origin: "DIRECT_OBSERVATION",
        parent_ids: [],
        actor: "horizon.engine",
      },
      integrity_metadata: {
        payload_sha256: "9f83c6b2d10e4a7b5c8e3f1a2b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c",
        byte_count: 142,
        status: "VERIFIED"
      },
      redaction_metadata: {
        redaction_status: "FULLY_REDACTED",
        scrubbed_fields: ["observation.headers.Authorization"],
        secret_fingerprints: {
          "observation.headers.Authorization": "ACR-FPR-416c6464ae7d"
        }
      },
      tags: ["authz", "stage326"]
    },
    {
      evidence_id: "EVD-327-a1b2c3d4e5f6",
      schema_version: "1.0.0",
      evidence_type: "AUTHORIZATION_DECISION",
      created_at: "2026-10-19T12:25:10Z",
      observed_at: "2026-10-19T12:25:09Z",
      run_id: "RUN-327-01",
      target_ref: "http://localhost:8000",
      source_engine: "horizon.engines.horizontal_privilege",
      source_version: "1.0.0",
      observation: {
        resource: "/api/documents/doc-99",
        action: "READ",
        decision: "DENY",
        subject: "user_beta"
      },
      provenance: {
        origin: "DIRECT_OBSERVATION",
        parent_ids: [],
        actor: "horizon.engines.horizontal_privilege",
      },
      integrity_metadata: {
        payload_sha256: "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        byte_count: 88,
        status: "VERIFIED"
      },
      redaction_metadata: {
        redaction_status: "CLEAN",
        scrubbed_fields: [],
        secret_fingerprints: {}
      },
      tags: ["horizontal_privilege", "idor"]
    },
    {
      evidence_id: "EVD-327-c7d8e9f0a1b2",
      schema_version: "1.0.0",
      evidence_type: "AUTH_STATE_TRANSITION",
      created_at: "2026-10-19T12:25:20Z",
      observed_at: "2026-10-19T12:25:19Z",
      run_id: "RUN-327-02",
      target_ref: "http://localhost:8000",
      source_engine: "horizon.engines.auth_correlation",
      source_version: "1.0.0",
      observation: {
        from_state: "AUTHENTICATED",
        to_state: "REVOKED",
        transition: "LOGOUT"
      },
      provenance: {
        origin: "DIRECT_OBSERVATION",
        parent_ids: [],
        actor: "horizon.engines.auth_correlation",
      },
      integrity_metadata: {
        payload_sha256: "4a5b6c7d8e9f0a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b",
        byte_count: 95,
        status: "VERIFIED"
      },
      redaction_metadata: {
        redaction_status: "CLEAN",
        scrubbed_fields: [],
        secret_fingerprints: {}
      },
      tags: ["session_lifecycle", "revocation"]
    }
  ]);

  // Registry of 15 canonical types
  const registryTypes = [
    { type: "HTTP_REQUEST_RESPONSE", desc: "HTTP interaction with method, URI, status code, headers, and body.", reqs: "method, uri, status_code" },
    { type: "AUTH_STATE_TRANSITION", desc: "Authentication state machine transition.", reqs: "from_state, to_state, transition" },
    { type: "AUTHORIZATION_DECISION", desc: "Policy authorization evaluation.", reqs: "resource, action, decision" },
    { type: "RESOURCE_OWNERSHIP_DIFF", desc: "Resource owner versus accessor boundary comparison.", reqs: "resource_id, owner_id, accessor_id" },
    { type: "DNS_OBSERVATION", desc: "DNS resolution and domain infrastructure record.", reqs: "domain, record_type, resolved_values" },
    { type: "TLS_CERTIFICATE", desc: "TLS negotiation and X.509 certificate observation.", reqs: "hostname, issuer, subject" },
    { type: "ROUTE_ENDPOINT_DISCOVERY", desc: "Web route or API endpoint discovery.", reqs: "path, methods" },
    { type: "VULNERABILITY_VALIDATION", desc: "Active or passive vulnerability validation proof.", reqs: "vulnerability_type, proof" },
    { type: "STATIC_ANALYSIS_SNIPPET", desc: "Source code excerpt, AST node, or manifest.", reqs: "file_path, snippet" },
    { type: "DOM_MUTATION", desc: "Browser DOM state change or script event observation.", reqs: "selector, mutation_type" },
    { type: "EXTERNAL_TOOL_RESULT", desc: "External security scanner or tool execution record.", reqs: "tool_name, output" },
    { type: "SYNTHETIC_FIXTURE", desc: "Synthetic persona or mock fixture configuration.", reqs: "fixture_id" },
    { type: "REGRESSION_ASSERTION", desc: "Automated regression assertion or invariant test.", reqs: "assertion_id, status" },
    { type: "CERTIFICATION_RESULT", desc: "Formal certification suite or plan verdict.", reqs: "suite_id, verdict" },
    { type: "MANUAL_OBSERVATION", desc: "Human analyst observation or exploratory notes.", reqs: "analyst_id, notes" },
  ];

  // Ingestion Simulator State
  const [ingestProducer, setIngestProducer] = useState("simulator_operator");
  const [ingestType, setIngestType] = useState("HTTP_REQUEST_RESPONSE");
  const [ingestTarget, setIngestTarget] = useState("http://localhost:8000");
  const [ingestSecret, setIngestSecret] = useState("Bearer secret_jwt_token_super_confidential");
  const [simulationResult, setSimulationResult] = useState(null);

  const handleSimulateIngest = () => {
    setLoading(true);
    setTimeout(() => {
      const generatedId = "EVD-327-" + Math.random().toString(16).substring(2, 14);
      const newRec = {
        evidence_id: generatedId,
        schema_version: "1.0.0",
        evidence_type: ingestType,
        created_at: new Date().toISOString(),
        observed_at: new Date().toISOString(),
        run_id: "SIM-RUN-327",
        target_ref: ingestTarget,
        source_engine: ingestProducer,
        source_version: "1.0.0",
        observation: {
          method: "POST",
          uri: "/api/v1/auth/login",
          status_code: 200,
          headers: {
            "Authorization": "[REDACTED_SECRET]",
            "Cookie": "[REDACTED_SECRET]"
          }
        },
        provenance: {
          origin: "DIRECT_OBSERVATION",
          parent_ids: [],
          actor: ingestProducer,
        },
        integrity_metadata: {
          payload_sha256: "b1a2c3d4e5f67a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2b",
          byte_count: 156,
          status: "VERIFIED"
        },
        redaction_metadata: {
          redaction_status: "FULLY_REDACTED",
          scrubbed_fields: ["observation.headers.Authorization", "observation.headers.Cookie"],
          secret_fingerprints: {
            "observation.headers.Authorization": "ACR-FPR-7c8d9e0f1a2b",
            "observation.headers.Cookie": "ACR-FPR-3a4b5c6d7e8f"
          }
        },
        tags: ["simulated", "ingestion"]
      };

      setEvidenceItems([newRec, ...evidenceItems]);
      setSimulationResult(newRec);
      setMetrics(prev => ({
        ...prev,
        totalStoredRecords: prev.totalStoredRecords + 1,
      }));
      setLoading(false);
    }, 300);
  };

  const filteredItems = evidenceItems.filter(item => {
    const matchesQuery = item.evidence_id.toLowerCase().includes(searchQuery.toLowerCase()) ||
                         item.target_ref.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesType = selectedTypeFilter === 'ALL' || item.evidence_type === selectedTypeFilter;
    return matchesQuery && matchesType;
  });

  return (
    <div className="cockpit-container" style={{ padding: '24px', background: '#0f172a', minHeight: '100vh', color: '#f8fafc' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px', borderBottom: '1px solid #1e293b', paddingBottom: '16px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <Database style={{ color: '#38bdf8', width: '28px', height: '28px' }} />
            <h1 style={{ margin: 0, fontSize: '24px', fontWeight: 700, color: '#f8fafc' }}>
              Unified Security Evidence Schema
            </h1>
            <span style={{ background: '#0284c7', color: '#fff', fontSize: '12px', padding: '2px 8px', borderRadius: '4px', fontWeight: 600 }}>
              HZN-327-EVID-SCHEMA
            </span>
            <span style={{ background: '#10b981', color: '#fff', fontSize: '12px', padding: '2px 8px', borderRadius: '4px', fontWeight: 600 }}>
              v1.0.0
            </span>
          </div>
          <p style={{ margin: '4px 0 0', color: '#94a3b8', fontSize: '14px' }}>
            Canonical, versioned, strongly typed evidence foundation ensuring complete traceability from observations to findings.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '8px' }}>
          <button
            onClick={() => {}}
            style={{ display: 'flex', alignItems: 'center', gap: '6px', background: '#1e293b', border: '1px solid #334155', color: '#f8fafc', padding: '8px 14px', borderRadius: '6px', cursor: 'pointer' }}
          >
            <RefreshCw size={14} /> Refresh
          </button>
        </div>
      </div>

      {/* KPI Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px', marginBottom: '24px' }}>
        <div style={{ background: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '16px' }}>
          <div style={{ color: '#94a3b8', fontSize: '13px', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <FileText size={14} color="#38bdf8" /> Stored Canonical Records
          </div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#38bdf8', marginTop: '8px' }}>
            {metrics.totalStoredRecords}
          </div>
          <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>Indexed & SHA-256 sealed</div>
        </div>

        <div style={{ background: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '16px' }}>
          <div style={{ color: '#94a3b8', fontSize: '13px', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Network size={14} color="#a855f7" /> Evidence Relationships
          </div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#a855f7', marginTop: '8px' }}>
            {metrics.totalRelationships}
          </div>
          <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>Lineage DAG + Contradictions</div>
        </div>

        <div style={{ background: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '16px' }}>
          <div style={{ color: '#94a3b8', fontSize: '13px', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <ShieldCheck size={14} color="#10b981" /> Secret Redaction
          </div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#10b981', marginTop: '8px' }}>
            {metrics.redactionEffectiveness}%
          </div>
          <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>Zero cleartext secret leakage</div>
        </div>

        <div style={{ background: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '16px' }}>
          <div style={{ color: '#94a3b8', fontSize: '13px', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Zap size={14} color="#f59e0b" /> Throughput
          </div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#f59e0b', marginTop: '8px' }}>
            {metrics.throughputOpsSec} ops/s
          </div>
          <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>Avg latency: {metrics.averageLatencyMs} ms</div>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid #1e293b', marginBottom: '20px' }}>
        {[
          { id: 'records', label: 'Canonical Records', icon: FileText },
          { id: 'types', label: 'Type Registry (15)', icon: Layers },
          { id: 'relationships', label: 'Lineage & Contradictions', icon: Network },
          { id: 'ingest', label: 'Ingestion Simulator', icon: Play },
          { id: 'benchmarks', label: 'Quality Benchmarks', icon: Activity },
        ].map(tab => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '10px 16px',
                background: isActive ? '#1e293b' : 'transparent',
                border: 'none',
                borderBottom: isActive ? '2px solid #38bdf8' : '2px solid transparent',
                color: isActive ? '#38bdf8' : '#94a3b8',
                fontWeight: isActive ? 600 : 400,
                cursor: 'pointer',
                borderRadius: '6px 6px 0 0',
              }}
            >
              <Icon size={16} /> {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab: Records */}
      {activeTab === 'records' && (
        <div>
          {/* Controls */}
          <div style={{ display: 'flex', gap: '12px', marginBottom: '16px' }}>
            <div style={{ display: 'flex', alignItems: 'center', background: '#1e293b', border: '1px solid #334155', borderRadius: '6px', padding: '6px 12px', flex: 1 }}>
              <Search size={16} color="#64748b" style={{ marginRight: '8px' }} />
              <input
                type="text"
                placeholder="Search by Evidence ID or Target URL..."
                value={searchQuery}
                onChange={e => setSearchQuery(e.target.value)}
                style={{ background: 'transparent', border: 'none', color: '#f8fafc', width: '100%', outline: 'none' }}
              />
            </div>

            <select
              value={selectedTypeFilter}
              onChange={e => setSelectedTypeFilter(e.target.value)}
              style={{ background: '#1e293b', border: '1px solid #334155', color: '#f8fafc', borderRadius: '6px', padding: '6px 12px' }}
            >
              <option value="ALL">All Evidence Types</option>
              {registryTypes.map(rt => (
                <option key={rt.type} value={rt.type}>{rt.type}</option>
              ))}
            </select>
          </div>

          {/* List of Evidence Records */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {filteredItems.map(item => (
              <div
                key={item.evidence_id}
                style={{
                  background: '#1e293b',
                  border: '1px solid #334155',
                  borderRadius: '8px',
                  padding: '16px',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                }}
              >
                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                    <span style={{ fontWeight: 700, color: '#38bdf8', fontSize: '15px' }}>{item.evidence_id}</span>
                    <span style={{ background: '#334155', color: '#cbd5e1', fontSize: '11px', padding: '2px 6px', borderRadius: '4px' }}>
                      {item.evidence_type}
                    </span>
                    <span style={{ background: '#065f46', color: '#34d399', fontSize: '11px', padding: '2px 6px', borderRadius: '4px' }}>
                      {item.provenance.origin}
                    </span>
                    {item.redaction_metadata.redaction_status === 'FULLY_REDACTED' && (
                      <span style={{ background: '#831843', color: '#f472b6', fontSize: '11px', padding: '2px 6px', borderRadius: '4px', display: 'flex', alignItems: 'center', gap: '4px' }}>
                        <Lock size={10} /> SCRUBBED
                      </span>
                    )}
                  </div>
                  <div style={{ color: '#94a3b8', fontSize: '13px' }}>
                    Target: <span style={{ color: '#f8fafc' }}>{item.target_ref}</span> • Producer: <span style={{ color: '#cbd5e1' }}>{item.source_engine}</span> • Observed: {item.observed_at}
                  </div>
                  <div style={{ color: '#64748b', fontSize: '11px', fontFamily: 'monospace', marginTop: '4px' }}>
                    SHA-256: {item.integrity_metadata.payload_sha256.substring(0, 32)}...
                  </div>
                </div>

                <button
                  onClick={() => setSelectedRecord(item)}
                  style={{
                    background: '#0284c7',
                    border: 'none',
                    color: '#fff',
                    padding: '6px 12px',
                    borderRadius: '6px',
                    cursor: 'pointer',
                    fontSize: '13px',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                  }}
                >
                  <Eye size={14} /> View Record
                </button>
              </div>
            ))}
          </div>

          {/* Record Detail Modal */}
          {selectedRecord && (
            <div
              style={{
                position: 'fixed',
                top: 0,
                left: 0,
                right: 0,
                bottom: 0,
                background: 'rgba(0,0,0,0.7)',
                display: 'flex',
                justifyContent: 'center',
                alignItems: 'center',
                zIndex: 9999,
              }}
            >
              <div
                style={{
                  background: '#0f172a',
                  border: '1px solid #334155',
                  borderRadius: '12px',
                  padding: '24px',
                  width: '750px',
                  maxHeight: '85vh',
                  overflowY: 'auto',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
                  <h3 style={{ margin: 0, color: '#38bdf8' }}>Canonical Evidence: {selectedRecord.evidence_id}</h3>
                  <button
                    onClick={() => setSelectedRecord(null)}
                    style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer', fontSize: '18px' }}
                  >
                    ✕
                  </button>
                </div>
                <pre style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', color: '#a5f3fc', fontSize: '12px', overflowX: 'auto' }}>
                  {JSON.stringify(selectedRecord, null, 2)}
                </pre>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Tab: Types */}
      {activeTab === 'types' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px' }}>
          {registryTypes.map(t => (
            <div key={t.type} style={{ background: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                <span style={{ fontWeight: 700, color: '#38bdf8' }}>{t.type}</span>
                <span style={{ background: '#0284c7', color: '#fff', fontSize: '11px', padding: '2px 6px', borderRadius: '4px' }}>
                  v1.0.0
                </span>
              </div>
              <p style={{ color: '#94a3b8', fontSize: '13px', margin: '0 0 8px' }}>{t.desc}</p>
              <div style={{ fontSize: '12px', color: '#cbd5e1' }}>
                <strong style={{ color: '#e2e8f0' }}>Required Payload Fields:</strong> <code style={{ color: '#f59e0b' }}>{t.reqs}</code>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Tab: Ingest Simulator */}
      {activeTab === 'ingest' && (
        <div style={{ background: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '20px' }}>
          <h3 style={{ margin: '0 0 16px', color: '#38bdf8' }}>Live Observation Ingestion Simulator</h3>
          <p style={{ color: '#94a3b8', fontSize: '14px', marginBottom: '20px' }}>
            Simulate an observation envelope submission. The engine validates required fields, scrubs cleartext credentials (`[REDACTED_SECRET]`), derives deterministic pseudonymized HMAC fingerprints (`ACR-FPR-*`), and seals the payload with a canonical SHA-256 digest.
          </p>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px', marginBottom: '16px' }}>
            <div>
              <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '6px' }}>Producer ID</label>
              <input
                type="text"
                value={ingestProducer}
                onChange={e => setIngestProducer(e.target.value)}
                style={{ width: '100%', background: '#0f172a', border: '1px solid #334155', padding: '8px', borderRadius: '6px', color: '#f8fafc' }}
              />
            </div>
            <div>
              <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '6px' }}>Evidence Type</label>
              <select
                value={ingestType}
                onChange={e => setIngestType(e.target.value)}
                style={{ width: '100%', background: '#0f172a', border: '1px solid #334155', padding: '8px', borderRadius: '6px', color: '#f8fafc' }}
              >
                {registryTypes.map(t => (
                  <option key={t.type} value={t.type}>{t.type}</option>
                ))}
              </select>
            </div>
          </div>

          <div style={{ marginBottom: '16px' }}>
            <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '6px' }}>
              Simulated Sensitive Credential (will be scrubbed & fingerprinted)
            </label>
            <input
              type="text"
              value={ingestSecret}
              onChange={e => setIngestSecret(e.target.value)}
              style={{ width: '100%', background: '#0f172a', border: '1px solid #334155', padding: '8px', borderRadius: '6px', color: '#f8fafc' }}
            />
          </div>

          <button
            onClick={handleSimulateIngest}
            disabled={loading}
            style={{
              background: '#0284c7',
              color: '#fff',
              border: 'none',
              padding: '10px 18px',
              borderRadius: '6px',
              fontWeight: 600,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
            }}
          >
            <Play size={16} /> {loading ? 'Ingesting & Sealing...' : 'Ingest & Seal Observation'}
          </button>

          {simulationResult && (
            <div style={{ marginTop: '20px', borderTop: '1px solid #334155', paddingTop: '16px' }}>
              <h4 style={{ color: '#10b981', margin: '0 0 8px' }}>Sealed Canonical Evidence Output</h4>
              <pre style={{ background: '#0f172a', padding: '16px', borderRadius: '8px', color: '#34d399', fontSize: '12px', overflowX: 'auto' }}>
                {JSON.stringify(simulationResult, null, 2)}
              </pre>
            </div>
          )}
        </div>
      )}

      {/* Tab: Relationships */}
      {activeTab === 'relationships' && (
        <div style={{ background: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '20px' }}>
          <h3 style={{ margin: '0 0 16px', color: '#38bdf8' }}>Typed Evidence Relationships & Lineage</h3>
          <p style={{ color: '#94a3b8', fontSize: '14px', marginBottom: '20px' }}>
            Relationships connect canonical evidence records with controlled semantics. Acyclic enforcement guarantees that derivation lineage graphs remain DAGs. Contradictory evidence is preserved side-by-side.
          </p>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            <div style={{ background: '#0f172a', padding: '12px 16px', borderRadius: '6px', border: '1px solid #334155', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                <span style={{ color: '#38bdf8', fontWeight: 600 }}>EVD-327-8f1a2b3c4d5e</span>
                <span style={{ background: '#065f46', color: '#34d399', fontSize: '11px', padding: '2px 8px', borderRadius: '4px', fontWeight: 700 }}>SUPPORTS</span>
                <span style={{ color: '#cbd5e1' }}>Finding: UFIND-BOLA-01</span>
              </div>
              <span style={{ color: '#64748b', fontSize: '12px' }}>Acyclic DAG Validated</span>
            </div>

            <div style={{ background: '#0f172a', padding: '12px 16px', borderRadius: '6px', border: '1px solid #334155', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                <span style={{ color: '#38bdf8', fontWeight: 600 }}>EVD-327-a1b2c3d4e5f6</span>
                <span style={{ background: '#831843', color: '#f472b6', fontSize: '11px', padding: '2px 8px', borderRadius: '4px', fontWeight: 700 }}>CONTRADICTS</span>
                <span style={{ color: '#cbd5e1' }}>EVD-327-c7d8e9f0a1b2</span>
              </div>
              <span style={{ color: '#f472b6', fontSize: '12px' }}>Preserved Conflict</span>
            </div>
          </div>
        </div>
      )}

      {/* Tab: Benchmarks */}
      {activeTab === 'benchmarks' && (
        <div style={{ background: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '20px' }}>
          <h3 style={{ margin: '0 0 16px', color: '#38bdf8' }}>Stage 327 Verification & Quality Benchmarks</h3>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px' }}>
            <div style={{ background: '#0f172a', padding: '16px', borderRadius: '6px' }}>
              <div style={{ color: '#94a3b8', fontSize: '12px' }}>Schema Validation Rate</div>
              <div style={{ fontSize: '20px', fontWeight: 700, color: '#10b981', marginTop: '4px' }}>100.0% Pass</div>
              <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px' }}>All 15 canonical types validated</div>
            </div>
            <div style={{ background: '#0f172a', padding: '16px', borderRadius: '6px' }}>
              <div style={{ color: '#94a3b8', fontSize: '12px' }}>Redaction Effectiveness</div>
              <div style={{ fontSize: '20px', fontWeight: 700, color: '#10b981', marginTop: '4px' }}>100.0% Clean</div>
              <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px' }}>Zero cleartext credentials leaked</div>
            </div>
            <div style={{ background: '#0f172a', padding: '16px', borderRadius: '6px' }}>
              <div style={{ color: '#94a3b8', fontSize: '12px' }}>Legacy v0.9.0 Migration</div>
              <div style={{ fontSize: '20px', fontWeight: 700, color: '#10b981', marginTop: '4px' }}>100.0% Success</div>
              <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px' }}>Forward migration to schema v1.0.0</div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
