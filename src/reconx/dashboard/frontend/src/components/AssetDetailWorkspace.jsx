import React, { useState, useEffect } from 'react';
import {
  Database,
  Globe,
  Server,
  Network,
  ShieldCheck,
  ShieldAlert,
  AlertTriangle,
  HelpCircle,
  Copy,
  Check,
  ExternalLink,
  Layers,
  Clock,
  Activity,
  FileText,
  Lock,
  Unlock,
  Play,
  RotateCcw,
  Sparkles,
  GitFork,
  XCircle,
  X
} from 'lucide-react';
import { fetchAssetRelationships, fetchAssetFindings, fetchAssetHistory } from '../api/assets';

/**
 * AssetDetailWorkspace - Authoritative Asset Intelligence & Scope Cockpit (Stage 369)
 *
 * Provides in-depth inspection of canonical assets, server-authoritative scope status,
 * attack-surface relationship topology, linked Stage 368 findings, and safe follow-up actions.
 */
export default function AssetDetailWorkspace({
  asset,
  onAssetUpdated = null,
  onOpenFinding = null,
  onClose = null,
}) {
  const [activeTab, setActiveTab] = useState('overview'); // overview, relationships, findings, history, actions
  const [copiedField, setCopiedField] = useState(null);

  // Subgraph & Relationships state
  const [relData, setRelData] = useState({ direct_relationships: [], subgraph_nodes: [], subgraph_edges: [] });
  const [relLoading, setRelLoading] = useState(false);

  // Linked findings state
  const [findings, setFindings] = useState([]);
  const [findingsLoading, setFindingsLoading] = useState(false);

  // Observation history state
  const [history, setHistory] = useState({ observations: [] });
  const [historyLoading, setHistoryLoading] = useState(false);

  const assetId = asset?.asset_id;

  const copyToClipboard = (text, fieldName) => {
    navigator.clipboard.writeText(text);
    setCopiedField(fieldName);
    setTimeout(() => setCopiedField(null), 2000);
  };

  useEffect(() => {
    if (!assetId) return;

    if (activeTab === 'relationships') {
      setRelLoading(true);
      fetchAssetRelationships(assetId, { maxDepth: 2, maxNodes: 30 })
        .then(setRelData)
        .catch(err => console.error('Failed to load relationships', err))
        .finally(() => setRelLoading(false));
    } else if (activeTab === 'findings') {
      setFindingsLoading(true);
      fetchAssetFindings(assetId)
        .then(setFindings)
        .catch(err => console.error('Failed to load findings', err))
        .finally(() => setFindingsLoading(false));
    } else if (activeTab === 'history') {
      setHistoryLoading(true);
      fetchAssetHistory(assetId)
        .then(setHistory)
        .catch(err => console.error('Failed to load history', err))
        .finally(() => setHistoryLoading(false));
    }
  }, [assetId, activeTab]);

  if (!asset) {
    return (
      <div className="glass-panel" style={{ padding: '32px', textAlign: 'center', color: '#64748b' }}>
        <Database size={36} style={{ margin: '0 auto 12px auto', color: '#475569' }} />
        <p>Select an asset from the inventory to inspect its attack-surface profile, scope boundary, and relationships.</p>
      </div>
    );
  }

  const getScopeBadge = (status) => {
    switch (status) {
      case 'IN_SCOPE':
        return (
          <span className="badge badge-success" style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
            <ShieldCheck size={12} /> IN SCOPE
          </span>
        );
      case 'OUT_OF_SCOPE':
        return (
          <span className="badge badge-danger" style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
            <ShieldAlert size={12} /> OUT OF SCOPE
          </span>
        );
      case 'EVALUATION_FAILED':
        return (
          <span className="badge badge-danger" style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', background: 'rgba(239, 68, 68, 0.2)' }}>
            <XCircle size={12} /> EVALUATION FAILED (BLOCKED)
          </span>
        );
      default:
        return (
          <span className="badge badge-warning" style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', background: 'rgba(234, 179, 8, 0.2)', color: '#facc15' }}>
            <HelpCircle size={12} /> UNKNOWN (BLOCKED)
          </span>
        );
    }
  };

  return (
    <div className="glass-panel" style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
      {/* Header Bar */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '10px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
            <span className="badge badge-info" style={{ fontFamily: 'monospace', fontSize: '0.75rem' }}>
              {asset.asset_id}
            </span>
            <button
              type="button"
              onClick={() => copyToClipboard(asset.asset_id, 'asset_id')}
              style={{ background: 'transparent', border: 'none', color: '#64748b', cursor: 'pointer', padding: 0 }}
              title="Copy Asset ID"
            >
              {copiedField === 'asset_id' ? <Check size={12} color="#22c55e" /> : <Copy size={12} />}
            </button>
            <span className="badge badge-secondary" style={{ fontSize: '0.725rem' }}>
              {asset.asset_type}
            </span>
            {getScopeBadge(asset.scope_status)}
          </div>
          <h3 style={{ margin: '8px 0 0 0', fontSize: '1.25rem', color: '#f8fafc', wordBreak: 'break-all' }}>
            {asset.canonical_value}
          </h3>
          <div className="text-xs" style={{ color: '#94a3b8', marginTop: '4px' }}>
            Identity Key: <code>{asset.identity_key}</code>
          </div>
        </div>

        <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
          {asset.can_execute_active_probes ? (
            <span className="badge badge-success" style={{ fontSize: '0.7rem' }}>
              Active Probes Permitted
            </span>
          ) : (
            <span className="badge badge-secondary" style={{ fontSize: '0.7rem', color: '#f87171' }}>
              Active Probes Blocked
            </span>
          )}
          {onClose && (
            <button
              className="btn btn-secondary"
              style={{ padding: '4px 8px' }}
              onClick={onClose}
              title="Close Workspace"
            >
              <X size={14} />
            </button>
          )}
        </div>
      </div>

      {/* Scope Rationale Callout */}
      <div style={{
        background: asset.can_execute_active_probes ? 'rgba(34, 197, 94, 0.08)' : 'rgba(239, 68, 68, 0.08)',
        borderLeft: `3px solid ${asset.can_execute_active_probes ? '#22c55e' : '#ef4444'}`,
        padding: '10px 14px',
        borderRadius: '0 6px 6px 0',
        fontSize: '0.8rem',
        color: asset.can_execute_active_probes ? '#bbf7d0' : '#fca5a5',
      }}>
        <strong>Server Scope Policy:</strong> {asset.scope_rationale}
      </div>

      {/* Quality Flags Banner if present */}
      {asset.data_quality_flags && asset.data_quality_flags.length > 0 && (
        <div style={{
          background: 'rgba(234, 179, 8, 0.08)',
          borderLeft: '3px solid #eab308',
          padding: '8px 12px',
          borderRadius: '0 6px 6px 0',
          fontSize: '0.75rem',
          color: '#fef08a',
          display: 'flex',
          gap: '6px',
          alignItems: 'center',
          flexWrap: 'wrap',
        }}>
          <AlertTriangle size={14} />
          <strong>Data Quality Notices:</strong>
          {asset.data_quality_flags.map((flag, idx) => (
            <span key={idx} className="badge badge-warning" style={{ fontSize: '0.675rem' }}>
              {flag}
            </span>
          ))}
        </div>
      )}

      {/* Tab Navigation */}
      <div style={{
        display: 'flex',
        borderBottom: '1px solid rgba(255, 255, 255, 0.1)',
        gap: '6px',
        overflowX: 'auto',
      }}>
        {[
          { id: 'overview', label: '1. Overview & Attributes' },
          { id: 'relationships', label: `2. Attack Surface (${asset.relationships?.length || 0})` },
          { id: 'findings', label: `3. Linked Findings (${asset.associated_finding_ids?.length || 0})` },
          { id: 'history', label: `4. Observations (${asset.observations?.length || 1})` },
          { id: 'actions', label: '5. Supported Actions' },
        ].map((t) => (
          <button
            key={t.id}
            onClick={() => setActiveTab(t.id)}
            style={{
              padding: '8px 12px',
              background: 'transparent',
              border: 'none',
              borderBottom: activeTab === t.id ? '2px solid #3b82f6' : '2px solid transparent',
              color: activeTab === t.id ? '#60a5fa' : '#94a3b8',
              fontSize: '0.8rem',
              fontWeight: activeTab === t.id ? 600 : 500,
              cursor: 'pointer',
              whiteSpace: 'nowrap',
            }}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* Tab 1: Overview */}
      {activeTab === 'overview' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
            <div style={{ background: 'rgba(0, 0, 0, 0.25)', padding: '12px', borderRadius: '6px' }}>
              <div className="text-xs" style={{ color: '#94a3b8' }}>FIRST OBSERVED</div>
              <div style={{ fontSize: '0.825rem', color: '#e2e8f0', marginTop: '2px' }}>{asset.first_observed_at}</div>
            </div>
            <div style={{ background: 'rgba(0, 0, 0, 0.25)', padding: '12px', borderRadius: '6px' }}>
              <div className="text-xs" style={{ color: '#94a3b8' }}>LAST OBSERVED</div>
              <div style={{ fontSize: '0.825rem', color: '#e2e8f0', marginTop: '2px' }}>{asset.last_observed_at}</div>
            </div>
          </div>

          {/* Technologies */}
          <div style={{ background: 'rgba(0, 0, 0, 0.25)', padding: '12px', borderRadius: '6px' }}>
            <div className="text-xs" style={{ color: '#94a3b8', marginBottom: '6px' }}>OBSERVED TECHNOLOGIES</div>
            {asset.technologies && asset.technologies.length > 0 ? (
              <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                {asset.technologies.map((tech, idx) => (
                  <span key={idx} className="badge badge-info" style={{ fontSize: '0.725rem' }}>
                    {tech}
                  </span>
                ))}
              </div>
            ) : (
              <span className="text-xs" style={{ color: '#64748b' }}>No specific software fingerprints detected.</span>
            )}
          </div>

          {/* Services & Ports */}
          <div style={{ background: 'rgba(0, 0, 0, 0.25)', padding: '12px', borderRadius: '6px' }}>
            <div className="text-xs" style={{ color: '#94a3b8', marginBottom: '6px' }}>EXPOSED NETWORK SERVICES</div>
            {asset.services && asset.services.length > 0 ? (
              <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                {asset.services.map((svc, idx) => (
                  <span key={idx} className="badge badge-secondary" style={{ fontSize: '0.725rem', fontFamily: 'monospace' }}>
                    {svc}
                  </span>
                ))}
              </div>
            ) : (
              <span className="text-xs" style={{ color: '#64748b' }}>No network services bound directly to this asset.</span>
            )}
          </div>

          {/* Endpoints */}
          {asset.endpoints && asset.endpoints.length > 0 && (
            <div style={{ background: 'rgba(0, 0, 0, 0.25)', padding: '12px', borderRadius: '6px' }}>
              <div className="text-xs" style={{ color: '#94a3b8', marginBottom: '6px' }}>CONTAINED ENDPOINTS ({asset.endpoints.length})</div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', maxHeight: '120px', overflowY: 'auto' }}>
                {asset.endpoints.map((ep, idx) => (
                  <div key={idx} style={{ fontFamily: 'monospace', fontSize: '0.75rem', color: '#60a5fa' }}>
                    {ep}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Tab 2: Relationships */}
      {activeTab === 'relationships' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span className="text-xs" style={{ color: '#94a3b8' }}>
              Bounded Attack Surface Subgraph (Max Depth: 2, Bounded Nodes)
            </span>
            <span className="text-xs" style={{ color: '#60a5fa' }}>
              {relData.subgraph_nodes?.length || 0} Connected Assets, {relData.subgraph_edges?.length || 0} Edges
            </span>
          </div>

          {relLoading ? (
            <p className="text-sm" style={{ padding: '20px', textAlign: 'center' }}>Loading relationship topology...</p>
          ) : !relData.direct_relationships || relData.direct_relationships.length === 0 ? (
            <div style={{ padding: '24px', textAlign: 'center', color: '#64748b' }}>
              <GitFork size={28} style={{ margin: '0 auto 8px auto', color: '#475569' }} />
              <p className="text-xs">No direct attack-surface relationships connected to this asset.</p>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
              {relData.direct_relationships.map((rel, idx) => (
                <div
                  key={idx}
                  style={{
                    padding: '8px 12px',
                    borderRadius: '6px',
                    background: 'rgba(255, 255, 255, 0.02)',
                    border: '1px solid rgba(255, 255, 255, 0.05)',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    fontSize: '0.775rem',
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <span className="badge badge-info" style={{ fontSize: '0.675rem' }}>
                      {rel.relationship_type}
                    </span>
                    <span style={{ fontFamily: 'monospace', color: '#cbd5e1' }}>
                      {rel.source_asset_id === asset.asset_id ? `→ ${rel.target_asset_id}` : `← ${rel.source_asset_id}`}
                    </span>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                    {rel.is_inferred ? (
                      <span className="badge badge-warning" style={{ fontSize: '0.65rem' }}>
                        Inferred
                      </span>
                    ) : (
                      <span className="badge badge-secondary" style={{ fontSize: '0.65rem' }}>
                        Observed
                      </span>
                    )}
                    <span className="text-xs" style={{ color: '#94a3b8' }}>
                      {int(rel.confidence * 100)}%
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab 3: Findings */}
      {activeTab === 'findings' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          <div className="text-xs" style={{ color: '#94a3b8' }}>
            Vulnerabilities and findings linked specifically to this asset or its endpoints:
          </div>

          {findingsLoading ? (
            <p className="text-sm" style={{ padding: '20px', textAlign: 'center' }}>Loading linked findings...</p>
          ) : findings.length === 0 ? (
            <div style={{ padding: '24px', textAlign: 'center', color: '#64748b' }}>
              <ShieldCheck size={28} style={{ margin: '0 auto 8px auto', color: '#22c55e' }} />
              <p className="text-xs">No vulnerabilities recorded against this asset.</p>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {findings.map((f) => (
                <div
                  key={f.finding_id}
                  style={{
                    padding: '10px 12px',
                    borderRadius: '6px',
                    background: 'rgba(255, 255, 255, 0.02)',
                    border: '1px solid rgba(255, 255, 255, 0.08)',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '4px',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span className="badge badge-danger" style={{ fontSize: '0.675rem' }}>
                      {f.severity}
                    </span>
                    <span className="badge badge-secondary" style={{ fontSize: '0.675rem' }}>
                      {f.lifecycle_status}
                    </span>
                  </div>

                  <div style={{ fontWeight: 600, color: '#f8fafc', fontSize: '0.85rem' }}>
                    {f.title}
                  </div>

                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '2px' }}>
                    <span className="text-xs" style={{ fontFamily: 'monospace', color: '#64748b' }}>
                      {f.affected_endpoint || 'Host Root'}
                    </span>
                    {onOpenFinding && (
                      <button
                        className="btn btn-secondary"
                        style={{ padding: '2px 6px', fontSize: '0.7rem' }}
                        onClick={() => onOpenFinding(f)}
                      >
                        Inspect Finding
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab 4: History */}
      {activeTab === 'history' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
          <div className="text-xs" style={{ color: '#94a3b8' }}>
            Observation lineage recorded by discovery capabilities:
          </div>

          {historyLoading ? (
            <p className="text-sm" style={{ padding: '20px', textAlign: 'center' }}>Loading observation history...</p>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {(history.observations || asset.observations || []).map((obs, idx) => (
                <div
                  key={idx}
                  style={{
                    padding: '10px 12px',
                    borderRadius: '6px',
                    background: 'rgba(255, 255, 255, 0.02)',
                    border: '1px solid rgba(255, 255, 255, 0.06)',
                    fontSize: '0.775rem',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', color: '#94a3b8' }}>
                    <span>Source: <strong style={{ color: '#38bdf8' }}>{obs.source_capability}</strong></span>
                    <span>{obs.observed_at}</span>
                  </div>
                  <div style={{ marginTop: '4px', fontFamily: 'monospace', color: '#e2e8f0' }}>
                    Raw Value: {obs.raw_value}
                  </div>
                  {obs.conflicting && (
                    <div style={{ color: '#facc15', marginTop: '4px' }}>
                      ⚠️ Conflicting attributes recorded by this observation.
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab 5: Supported Actions */}
      {activeTab === 'actions' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          <div className="text-xs" style={{ color: '#94a3b8' }}>
            Supported security research follow-up actions for this asset:
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            <div style={{
              padding: '12px',
              borderRadius: '6px',
              background: 'rgba(255, 255, 255, 0.02)',
              border: '1px solid rgba(255, 255, 255, 0.06)',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
            }}>
              <div>
                <div style={{ fontWeight: 600, color: '#f8fafc' }}>Server Scope Re-evaluation</div>
                <div className="text-xs" style={{ color: '#94a3b8' }}>Re-evaluate target against updated workspace boundary rules.</div>
              </div>
              <button className="btn btn-secondary" style={{ fontSize: '0.75rem', padding: '5px 10px' }}>
                <RotateCcw size={12} /> Evaluate
              </button>
            </div>

            <div style={{
              padding: '12px',
              borderRadius: '6px',
              background: 'rgba(255, 255, 255, 0.02)',
              border: '1px solid rgba(255, 255, 255, 0.06)',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
            }}>
              <div>
                <div style={{ fontWeight: 600, color: '#f8fafc' }}>Authorized Vulnerability Scan</div>
                <div className="text-xs" style={{ color: '#94a3b8' }}>
                  {asset.can_execute_active_probes
                    ? "Launch authorized active probes within offline research boundary."
                    : "BLOCKED: Active probing forbidden for out-of-scope or unverified assets."}
                </div>
              </div>
              <button
                className="btn btn-primary"
                style={{ fontSize: '0.75rem', padding: '5px 10px' }}
                disabled={!asset.can_execute_active_probes}
              >
                <Play size={12} /> Launch Scan
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function int(val) {
  return Math.round(val);
}
