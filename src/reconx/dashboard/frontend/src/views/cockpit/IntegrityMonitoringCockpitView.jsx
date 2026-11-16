import React, { useState } from 'react';
import {
  Activity,
  AlertOctagon,
  AlertTriangle,
  ArrowRight,
  CheckCircle,
  Clock,
  Database,
  ExternalLink,
  Eye,
  FileCheck,
  FileText,
  Filter,
  Fingerprint,
  GitBranch,
  GitCommit,
  Hash,
  HelpCircle,
  Layers,
  Link,
  Lock,
  RefreshCw,
  RotateCcw,
  Scale,
  Search,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Terminal,
  XCircle,
  Zap,
} from 'lucide-react';

export default function IntegrityMonitoringCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('telemetry'); // 'telemetry', 'dimensions', 'audit_chain', 'downstreams', 'repair_bridge'
  const [searchQuery, setSearchQuery] = useState('');
  const [filterSeverity, setFilterSeverity] = useState('all');

  // Stats KPI
  const [stats] = useState({
    investigationId: 'inv-352-trust-01',
    runId: 'run-9f20-4bc1-2e88',
    hypothesis: 'OAuth token redirection race condition in auth service',
    stageId: 'HZN-352-INTEGRITY-MONITORING',
    safetyInvariantId: 'HZN-352-SAFE-MONITOR',
    offlineBudget: 0,
    executionAuthorized: false,
    overallTrustState: 'VERIFIED',
    chainLength: 48,
    checkpointsCount: 4,
    unexplainedMutationsCount: 0,
    monitoredEntitiesCount: 11,
  });

  // 9 Distinguishable Trust Dimensions
  const [trustDimensions] = useState([
    {
      id: 'record_integrity',
      name: 'Record Integrity',
      health: 'nominal',
      score: 1.0,
      description: 'Zero unauthorized or corrupted mutations on immutable/versioned fields.',
      authoritativeSource: 'canonical_evidence_registry',
    },
    {
      id: 'provenance_completeness',
      name: 'Provenance Completeness',
      health: 'nominal',
      score: 0.98,
      description: 'Full origin metadata, execution timestamps, and parent references.',
      authoritativeSource: 'authoritative_event_log',
    },
    {
      id: 'source_authenticity',
      name: 'Source Authenticity',
      health: 'nominal',
      score: 1.0,
      description: 'Records match canonical cryptographic digests from primary subsystems.',
      authoritativeSource: 'epistemic_reasoner',
    },
    {
      id: 'authorization_attribution',
      name: 'Authorization Attribution',
      health: 'nominal',
      score: 1.0,
      description: 'All state modifications strictly correlated with analyst approval tokens.',
      authoritativeSource: 'user_approved_disposition',
    },
    {
      id: 'event_history_completeness',
      name: 'Event History Continuity',
      health: 'nominal',
      score: 1.0,
      description: 'Zero sequence gaps, out-of-order deliveries, or history truncation.',
      authoritativeSource: 'authoritative_event_log',
    },
    {
      id: 'context_compatibility',
      name: 'Context Compatibility',
      health: 'nominal',
      score: 0.96,
      description: 'Conclusions remain consistent with current environment telemetry.',
      authoritativeSource: 'target_scope_declaration',
    },
    {
      id: 'verification_freshness',
      name: 'Verification Freshness',
      health: 'nominal',
      score: 0.94,
      description: 'Active verification checks executed within policy TTL window.',
      authoritativeSource: 'monitoring_daemon',
    },
    {
      id: 'downstream_conclusion_validity',
      name: 'Downstream Conclusion Validity',
      health: 'nominal',
      score: 1.0,
      description: 'Findings and coverage conclusions accurately reflect underlying evidence.',
      authoritativeSource: 'epistemic_reasoner',
    },
    {
      id: 'certification_freshness',
      name: 'Certification Freshness',
      health: 'nominal',
      score: 1.0,
      description: 'Investigation workflow certified under Stage 350 assurance criteria.',
      authoritativeSource: 'stage_350_certification_engine',
    },
  ]);

  // Observations
  const [observations] = useState([
    {
      id: 'obs-001',
      entityType: 'evidence_record',
      entityId: 'ev-auth-oauth-01',
      classification: 'expected_versioned_change',
      severity: 'informational',
      verified: true,
      actor: 'scanner_daemon',
      timestamp: '2 mins ago',
      fingerprint: '3b8f1c42...99aa',
      details: 'Genesis state captured for raw HTTP transaction evidence.',
    },
    {
      id: 'obs-002',
      entityType: 'finding_conclusion',
      entityId: 'finding-oauth-redirect',
      classification: 'expected_versioned_change',
      severity: 'informational',
      verified: true,
      actor: 'lead_analyst',
      timestamp: '4 mins ago',
      fingerprint: '7a19bc04...41de',
      details: 'Transition from not_evaluated to supported with authorization ref auth-ticket-352.',
    },
    {
      id: 'obs-003',
      entityType: 'resource_budget',
      entityId: 'budget-global-ceiling',
      classification: 'derived_state_refresh',
      severity: 'informational',
      verified: true,
      actor: 'telemetry_aggregator',
      timestamp: '6 mins ago',
      fingerprint: '9c55da12...8831',
      details: 'Resource consumption counter refreshed (offline requests: 0).',
    },
    {
      id: 'obs-004',
      entityType: 'scheduled_task',
      entityId: 'task-validate-pkce',
      classification: 'expected_versioned_change',
      severity: 'informational',
      verified: true,
      actor: 'scheduler',
      timestamp: '8 mins ago',
      fingerprint: 'e229aa11...554f',
      details: 'Task transitioned from queued to running under confirmed scheduler contract.',
    },
  ]);

  // Hash-Linked Audit Chain Samples
  const [auditChainEntries] = useState([
    {
      seq: 47,
      subsystem: 'epistemic_reasoner',
      entityType: 'finding_conclusion',
      entityId: 'finding-oauth-redirect',
      action: 'mutation_expected_versioned_change',
      entryHash: 'b4a8e23f1092a1883f3d99e0992384a299182390492839482938492039481928',
      prevHash: 'a192830492839482938492839482938492839482938492839482938492839482',
      verified: true,
    },
    {
      seq: 46,
      subsystem: 'canonical_evidence_registry',
      entityType: 'evidence_record',
      entityId: 'ev-auth-oauth-01',
      action: 'mutation_genesis_creation',
      entryHash: 'a192830492839482938492839482938492839482938492839482938492839482',
      prevHash: 'f829384928394829384928394829384928394829384928394829384928394829',
      verified: true,
    },
    {
      seq: 45,
      subsystem: 'checkpoint_manager',
      entityType: 'audit_chain_checkpoint',
      entityId: 'cp-block-04',
      action: 'checkpoint_anchor',
      entryHash: 'f829384928394829384928394829384928394829384928394829384928394829',
      prevHash: 'c726152438492839482938492839482938492839482938492839482938492839',
      verified: true,
    },
  ]);

  const filteredObservations = observations.filter((obs) => {
    const matchesSearch =
      obs.id.toLowerCase().includes(searchQuery.toLowerCase()) ||
      obs.entityId.toLowerCase().includes(searchQuery.toLowerCase()) ||
      obs.classification.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesSeverity = filterSeverity === 'all' || obs.severity === filterSeverity;
    return matchesSearch && matchesSeverity;
  });

  return (
    <div style={{ padding: '24px', backgroundColor: '#0f172a', minHeight: '100vh', color: '#f8fafc' }}>
      {/* Top Banner & Cockpit Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '24px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '8px' }}>
            <div style={{ padding: '8px', backgroundColor: '#059669', borderRadius: '8px', display: 'flex', alignItems: 'center' }}>
              <ShieldCheck size={24} color="#ffffff" />
            </div>
            <div>
              <h1 style={{ fontSize: '24px', fontWeight: 700, margin: 0, color: '#f8fafc' }}>
                Investigation Integrity Monitoring & Continuous Trust Cockpit
              </h1>
              <p style={{ margin: 0, fontSize: '13px', color: '#94a3b8' }}>
                Stage 352 Continuous Verification, Tamper-Evident Hash Chain & Change Attribution
              </p>
            </div>
          </div>
        </div>

        {/* Safety Badge */}
        <div style={{ display: 'flex', gap: '10px' }}>
          <div style={{ border: '1px solid #059669', backgroundColor: 'rgba(5, 150, 105, 0.1)', padding: '8px 14px', borderRadius: '8px', textAlign: 'right' }}>
            <div style={{ fontSize: '10px', textTransform: 'uppercase', letterSpacing: '0.05em', color: '#34d399', fontWeight: 600 }}>
              Safety Invariant: {stats.safetyInvariantId}
            </div>
            <div style={{ fontSize: '12px', fontWeight: 700, color: '#f8fafc' }}>
              Offline Budget: 0 Requests • Exec: Protected
            </div>
          </div>
          <button
            onClick={() => onNavigate && onNavigate('stage351')}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              backgroundColor: '#1e293b',
              border: '1px solid #334155',
              color: '#38bdf8',
              padding: '8px 14px',
              borderRadius: '8px',
              fontSize: '12px',
              fontWeight: 600,
              cursor: 'pointer',
            }}
          >
            <RotateCcw size={14} />
            Stage 351 Repair Controls
          </button>
        </div>
      </div>

      {/* KPI Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: '16px', marginBottom: '24px' }}>
        <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '10px', padding: '16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', color: '#94a3b8', fontSize: '12px', marginBottom: '6px' }}>
            <span>Overall Trust State</span>
            <ShieldCheck size={16} color="#10b981" />
          </div>
          <div style={{ fontSize: '20px', fontWeight: 700, color: '#10b981' }}>{stats.overallTrustState}</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>All 9 dimensions affirmed</div>
        </div>

        <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '10px', padding: '16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', color: '#94a3b8', fontSize: '12px', marginBottom: '6px' }}>
            <span>Audit Chain Length</span>
            <Link size={16} color="#38bdf8" />
          </div>
          <div style={{ fontSize: '20px', fontWeight: 700, color: '#f8fafc' }}>{stats.chainLength} Entries</div>
          <div style={{ fontSize: '11px', color: '#38bdf8', marginTop: '4px' }}>Continuity 100% verified</div>
        </div>

        <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '10px', padding: '16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', color: '#94a3b8', fontSize: '12px', marginBottom: '6px' }}>
            <span>Verified Checkpoints</span>
            <FileCheck size={16} color="#a855f7" />
          </div>
          <div style={{ fontSize: '20px', fontWeight: 700, color: '#f8fafc' }}>{stats.checkpointsCount} Anchors</div>
          <div style={{ fontSize: '11px', color: '#a855f7', marginTop: '4px' }}>Local sequence protected</div>
        </div>

        <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '10px', padding: '16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', color: '#94a3b8', fontSize: '12px', marginBottom: '6px' }}>
            <span>Unexplained Changes</span>
            <AlertTriangle size={16} color="#10b981" />
          </div>
          <div style={{ fontSize: '20px', fontWeight: 700, color: '#10b981' }}>{stats.unexplainedMutationsCount}</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Zero anomalies detected</div>
        </div>

        <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '10px', padding: '16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', color: '#94a3b8', fontSize: '12px', marginBottom: '6px' }}>
            <span>Monitored Assets</span>
            <Database size={16} color="#f59e0b" />
          </div>
          <div style={{ fontSize: '20px', fontWeight: 700, color: '#f8fafc' }}>{stats.monitoredEntitiesCount} Asset Types</div>
          <div style={{ fontSize: '11px', color: '#f59e0b', marginTop: '4px' }}>Contracts bootstrapped</div>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid #334155', marginBottom: '20px' }}>
        {[
          { id: 'telemetry', label: 'Observations & Attribution', icon: Activity },
          { id: 'dimensions', label: '9 Trust Dimensions', icon: Shield },
          { id: 'audit_chain', label: 'Tamper-Evident Audit Chain', icon: Link },
          { id: 'downstreams', label: 'Downstream Invalidation DAG', icon: GitBranch },
        ].map((tab) => {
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
                border: 'none',
                background: 'none',
                color: isActive ? '#38bdf8' : '#94a3b8',
                fontWeight: isActive ? 600 : 500,
                fontSize: '13px',
                cursor: 'pointer',
                borderBottom: isActive ? '2px solid #38bdf8' : '2px solid transparent',
              }}
            >
              <Icon size={16} />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab: Observations & Attribution */}
      {activeTab === 'telemetry' && (
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
              <div style={{ position: 'relative', width: '280px' }}>
                <Search size={14} style={{ position: 'absolute', left: '10px', top: '10px', color: '#64748b' }} />
                <input
                  type="text"
                  placeholder="Filter observations..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '8px 10px 8px 32px',
                    backgroundColor: '#1e293b',
                    border: '1px solid #334155',
                    borderRadius: '6px',
                    color: '#f8fafc',
                    fontSize: '12px',
                  }}
                />
              </div>
              <select
                value={filterSeverity}
                onChange={(e) => setFilterSeverity(e.target.value)}
                style={{
                  padding: '8px 12px',
                  backgroundColor: '#1e293b',
                  border: '1px solid #334155',
                  borderRadius: '6px',
                  color: '#f8fafc',
                  fontSize: '12px',
                }}
              >
                <option value="all">All Severities</option>
                <option value="informational">Informational</option>
                <option value="moderate">Moderate</option>
                <option value="high">High</option>
                <option value="critical">Critical</option>
              </select>
            </div>
            <div style={{ fontSize: '12px', color: '#94a3b8' }}>
              Showing {filteredObservations.length} of {observations.length} observations
            </div>
          </div>

          <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '10px', overflow: 'hidden' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '12px' }}>
              <thead>
                <tr style={{ backgroundColor: '#0f172a', borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                  <th style={{ padding: '12px 16px' }}>Entity</th>
                  <th style={{ padding: '12px 16px' }}>Classification</th>
                  <th style={{ padding: '12px 16px' }}>Attribution / Actor</th>
                  <th style={{ padding: '12px 16px' }}>Fingerprint</th>
                  <th style={{ padding: '12px 16px' }}>Verification Status</th>
                  <th style={{ padding: '12px 16px' }}>Time</th>
                </tr>
              </thead>
              <tbody>
                {filteredObservations.map((obs) => (
                  <tr key={obs.id} style={{ borderBottom: '1px solid #334155' }}>
                    <td style={{ padding: '12px 16px' }}>
                      <div style={{ fontWeight: 600, color: '#f8fafc' }}>{obs.entityId}</div>
                      <div style={{ fontSize: '11px', color: '#64748b' }}>{obs.entityType}</div>
                    </td>
                    <td style={{ padding: '12px 16px' }}>
                      <span
                        style={{
                          display: 'inline-block',
                          padding: '2px 8px',
                          borderRadius: '4px',
                          backgroundColor: 'rgba(56, 189, 248, 0.1)',
                          color: '#38bdf8',
                          fontSize: '11px',
                          fontWeight: 600,
                        }}
                      >
                        {obs.classification}
                      </span>
                      <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '2px' }}>{obs.details}</div>
                    </td>
                    <td style={{ padding: '12px 16px' }}>
                      <div style={{ color: '#cbd5e1' }}>{obs.actor}</div>
                    </td>
                    <td style={{ padding: '12px 16px', fontFamily: 'monospace', color: '#a855f7' }}>
                      {obs.fingerprint}
                    </td>
                    <td style={{ padding: '12px 16px' }}>
                      <span
                        style={{
                          display: 'inline-flex',
                          alignItems: 'center',
                          gap: '4px',
                          color: obs.verified ? '#10b981' : '#ef4444',
                          fontWeight: 600,
                        }}
                      >
                        {obs.verified ? <CheckCircle size={14} /> : <AlertOctagon size={14} />}
                        {obs.verified ? 'Verified Clean' : 'Failed'}
                      </span>
                    </td>
                    <td style={{ padding: '12px 16px', color: '#64748b' }}>{obs.timestamp}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab: 9 Trust Dimensions */}
      {activeTab === 'dimensions' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px' }}>
          {trustDimensions.map((dim) => (
            <div
              key={dim.id}
              style={{
                backgroundColor: '#1e293b',
                border: '1px solid #334155',
                borderRadius: '10px',
                padding: '16px',
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'space-between',
              }}
            >
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                  <h3 style={{ fontSize: '14px', fontWeight: 600, margin: 0, color: '#f8fafc' }}>{dim.name}</h3>
                  <span
                    style={{
                      padding: '2px 8px',
                      borderRadius: '4px',
                      backgroundColor: 'rgba(16, 185, 129, 0.15)',
                      color: '#10b981',
                      fontSize: '11px',
                      fontWeight: 600,
                    }}
                  >
                    Nominal
                  </span>
                </div>
                <p style={{ fontSize: '12px', color: '#94a3b8', margin: '0 0 12px 0' }}>{dim.description}</p>
              </div>

              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '11px', color: '#64748b', marginBottom: '4px' }}>
                  <span>Confidence Metric</span>
                  <span style={{ fontWeight: 600, color: '#38bdf8' }}>{Math.round(dim.score * 100)}%</span>
                </div>
                <div style={{ width: '100%', height: '6px', backgroundColor: '#334155', borderRadius: '3px', overflow: 'hidden', marginBottom: '8px' }}>
                  <div style={{ width: `${dim.score * 100}%`, height: '100%', backgroundColor: '#10b981' }} />
                </div>
                <div style={{ fontSize: '11px', color: '#64748b' }}>
                  Source: <span style={{ color: '#cbd5e1' }}>{dim.authoritativeSource}</span>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Tab: Tamper-Evident Audit Chain */}
      {activeTab === 'audit_chain' && (
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div>
              <h2 style={{ fontSize: '16px', fontWeight: 600, margin: 0, color: '#f8fafc' }}>
                Cryptographic Hash-Linked Audit Chain
              </h2>
              <p style={{ fontSize: '12px', color: '#94a3b8', margin: '2px 0 0 0' }}>
                Each entry is cryptographically bound to its predecessor via SHA-256 digest link
              </p>
            </div>
            <div style={{ display: 'flex', gap: '8px' }}>
              <button
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  backgroundColor: '#059669',
                  border: 'none',
                  color: '#ffffff',
                  padding: '8px 14px',
                  borderRadius: '6px',
                  fontSize: '12px',
                  fontWeight: 600,
                  cursor: 'pointer',
                }}
              >
                <CheckCircle size={14} />
                Verify Full Chain
              </button>
            </div>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {auditChainEntries.map((entry) => (
              <div
                key={entry.seq}
                style={{
                  backgroundColor: '#1e293b',
                  border: '1px solid #334155',
                  borderRadius: '8px',
                  padding: '14px 16px',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
                  <div
                    style={{
                      width: '32px',
                      height: '32px',
                      borderRadius: '50%',
                      backgroundColor: 'rgba(56, 189, 248, 0.15)',
                      color: '#38bdf8',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      fontWeight: 700,
                      fontSize: '12px',
                    }}
                  >
                    #{entry.seq}
                  </div>
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span style={{ fontWeight: 600, color: '#f8fafc', fontSize: '13px' }}>{entry.entityId}</span>
                      <span style={{ fontSize: '11px', color: '#64748b' }}>({entry.entityType})</span>
                      <span
                        style={{
                          fontSize: '10px',
                          padding: '1px 6px',
                          borderRadius: '4px',
                          backgroundColor: '#334155',
                          color: '#cbd5e1',
                        }}
                      >
                        {entry.action}
                      </span>
                    </div>
                    <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px', fontFamily: 'monospace' }}>
                      Hash: <span style={{ color: '#a855f7' }}>{entry.entryHash.slice(0, 20)}...</span> • Prev:{' '}
                      <span style={{ color: '#64748b' }}>{entry.prevHash.slice(0, 16)}...</span>
                    </div>
                  </div>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <span
                    style={{
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: '4px',
                      color: '#10b981',
                      fontSize: '11px',
                      fontWeight: 600,
                    }}
                  >
                    <CheckCircle size={14} /> Link Valid
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab: Downstream Invalidation DAG */}
      {activeTab === 'downstreams' && (
        <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '10px', padding: '20px' }}>
          <h3 style={{ fontSize: '15px', fontWeight: 600, margin: '0 0 8px 0', color: '#f8fafc' }}>
            Downstream Invalidation & Blast-Radius Engine
          </h3>
          <p style={{ fontSize: '12px', color: '#94a3b8', margin: '0 0 20px 0' }}>
            Bounded DAG traversal cascades upstream corruption alerts to dependent findings, coverage gaps, and workflow certifications.
          </p>

          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '16px', padding: '24px 0' }}>
            <div style={{ backgroundColor: '#0f172a', border: '1px solid #ef4444', borderRadius: '8px', padding: '12px 18px', textAlign: 'center' }}>
              <div style={{ fontSize: '10px', color: '#ef4444', fontWeight: 600, textTransform: 'uppercase' }}>Root Entity</div>
              <div style={{ fontWeight: 700, color: '#f8fafc', fontSize: '13px' }}>evidence_record</div>
              <div style={{ fontSize: '11px', color: '#94a3b8' }}>ev-auth-oauth-01</div>
            </div>

            <ArrowRight size={20} color="#64748b" />

            <div style={{ backgroundColor: '#0f172a', border: '1px solid #f59e0b', borderRadius: '8px', padding: '12px 18px', textAlign: 'center' }}>
              <div style={{ fontSize: '10px', color: '#f59e0b', fontWeight: 600, textTransform: 'uppercase' }}>Invalidated</div>
              <div style={{ fontWeight: 700, color: '#f8fafc', fontSize: '13px' }}>finding_conclusion</div>
              <div style={{ fontSize: '11px', color: '#94a3b8' }}>finding-oauth-redirect</div>
            </div>

            <ArrowRight size={20} color="#64748b" />

            <div style={{ backgroundColor: '#0f172a', border: '1px solid #f59e0b', borderRadius: '8px', padding: '12px 18px', textAlign: 'center' }}>
              <div style={{ fontSize: '10px', color: '#f59e0b', fontWeight: 600, textTransform: 'uppercase' }}>Reopened Gap</div>
              <div style={{ fontWeight: 700, color: '#f8fafc', fontSize: '13px' }}>coverage_snapshot</div>
              <div style={{ fontSize: '11px', color: '#94a3b8' }}>cov-oauth-flow</div>
            </div>

            <ArrowRight size={20} color="#64748b" />

            <div style={{ backgroundColor: '#0f172a', border: '1px solid #ef4444', borderRadius: '8px', padding: '12px 18px', textAlign: 'center' }}>
              <div style={{ fontSize: '10px', color: '#ef4444', fontWeight: 600, textTransform: 'uppercase' }}>Recert Required</div>
              <div style={{ fontWeight: 700, color: '#f8fafc', fontSize: '13px' }}>workflow_certification</div>
              <div style={{ fontSize: '11px', color: '#94a3b8' }}>cert-oauth-stage350</div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
