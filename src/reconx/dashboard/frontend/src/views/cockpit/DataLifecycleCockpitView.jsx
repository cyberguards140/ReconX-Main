import React, { useState, useEffect } from 'react';
import {
  Archive,
  Trash2,
  RefreshCw,
  SlidersHorizontal,
  Play,
  Download,
  FileText,
  AlertTriangle,
  CheckCircle,
  XCircle,
  Activity,
  Zap,
  Clock,
  Database,
  Lock,
  Layers,
  ShieldCheck,
  ShieldAlert,
  HardDrive
} from 'lucide-react';

export default function DataLifecycleCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview');
  const [summaryData, setSummaryData] = useState(null);
  const [inventory, setInventory] = useState(null);
  const [policies, setPolicies] = useState([]);
  const [records, setRecords] = useState([]);
  const [archives, setArchives] = useState([]);
  const [plans, setPlans] = useState([]);
  const [tombstones, setTombstones] = useState([]);
  const [auditReport, setAuditReport] = useState('');
  const [labResults, setLabResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [actionMessage, setActionMessage] = useState(null);
  const [runningLab, setRunningLab] = useState(false);

  const API_BASE = '/api/v1/data-lifecycle';

  const fetchData = async () => {
    setLoading(true);
    try {
      const [sumRes, invRes, polRes, recRes, arcRes, plnRes, tmbRes] = await Promise.all([
        fetch(`${API_BASE}/summary`).then(r => r.ok ? r.json() : null).catch(() => null),
        fetch(`${API_BASE}/inventory`).then(r => r.ok ? r.json() : null).catch(() => null),
        fetch(`${API_BASE}/policies`).then(r => r.ok ? r.json() : []).catch(() => []),
        fetch(`${API_BASE}/records?limit=50`).then(r => r.ok ? r.json() : []).catch(() => []),
        fetch(`${API_BASE}/archives`).then(r => r.ok ? r.json() : []).catch(() => []),
        fetch(`${API_BASE}/plans`).then(r => r.ok ? r.json() : []).catch(() => []),
        fetch(`${API_BASE}/tombstones`).then(r => r.ok ? r.json() : []).catch(() => []),
      ]);
      setSummaryData(sumRes);
      setInventory(invRes);
      setPolicies(polRes || []);
      setRecords(recRes || []);
      setArchives(arcRes || []);
      setPlans(plnRes || []);
      setTombstones(tmbRes || []);
    } catch (err) {
      console.error("Failed to load data lifecycle data:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleRunLab = async () => {
    setRunningLab(true);
    setActionMessage(null);
    try {
      const res = await fetch(`${API_BASE}/lab/run`, { method: 'POST' });
      if (res.ok) {
        const data = await res.json();
        setLabResults(data);
        setActionMessage(data.all_passed ? "All synthetic scenarios passed!" : "Verification warnings detected.");
      } else {
        setActionMessage("Failed to execute synthetic lab.");
      }
    } catch (err) {
      setActionMessage(`Error: ${err.message}`);
    } finally {
      setRunningLab(false);
    }
  };

  const handleFetchReport = async () => {
    try {
      const res = await fetch(`${API_BASE}/report`);
      if (res.ok) {
        const text = await res.text();
        setAuditReport(text);
        setActiveTab('audit');
      }
    } catch (err) {
      setActionMessage(`Failed to fetch audit report: ${err.message}`);
    }
  };

  const handleApprovePlan = async (planId) => {
    try {
      const res = await fetch(`${API_BASE}/plans/${planId}/approve`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ operator: 'operator_ui' }),
      });
      if (res.ok) {
        setActionMessage(`Plan ${planId} approved.`);
        await fetchData();
      }
    } catch (err) {
      setActionMessage(`Approval failed: ${err.message}`);
    }
  };

  const handleExecutePlan = async (planId) => {
    try {
      const res = await fetch(`${API_BASE}/plans/${planId}/execute`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ confirm_deletion: true }),
      });
      if (res.ok) {
        setActionMessage(`Plan ${planId} executed.`);
        await fetchData();
      }
    } catch (err) {
      setActionMessage(`Execution failed: ${err.message}`);
    }
  };

  const metrics = summaryData?.metrics || {};

  return (
    <div className="cockpit-container" style={{ padding: '24px', background: '#0d1117', color: '#c9d1d9', minHeight: '100vh', fontFamily: 'sans-serif' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <HardDrive size={28} color="#58a6ff" />
            <h1 style={{ margin: 0, fontSize: '24px', color: '#f0f6fc' }}>
              Data Lifecycle & Privacy-Preserving Deletion
            </h1>
          </div>
          <p style={{ margin: '4px 0 0', color: '#8b949e', fontSize: '14px' }}>
            Authoritative retention governance, tamper-evident archival, dependency-aware deletion, and provenance preservation (Phase 288 / HZN-288-SAFE)
          </p>
        </div>
        <div style={{ display: 'flex', gap: '10px' }}>
          <button
            onClick={fetchData}
            disabled={loading}
            style={{ display: 'flex', alignItems: 'center', gap: '6px', padding: '8px 14px', background: '#21262d', border: '1px solid #30363d', borderRadius: '6px', color: '#c9d1d9', cursor: 'pointer' }}
          >
            <RefreshCw size={16} className={loading ? 'spin' : ''} /> Refresh
          </button>
          <button
            onClick={handleRunLab}
            disabled={runningLab}
            style={{ display: 'flex', alignItems: 'center', gap: '6px', padding: '8px 14px', background: '#238636', border: 'none', borderRadius: '6px', color: '#fff', cursor: 'pointer' }}
          >
            <Play size={16} /> {runningLab ? 'Running...' : 'Run Lab'}
          </button>
          <button
            onClick={handleFetchReport}
            style={{ display: 'flex', alignItems: 'center', gap: '6px', padding: '8px 14px', background: '#1f6feb', border: 'none', borderRadius: '6px', color: '#fff', cursor: 'pointer' }}
          >
            <FileText size={16} /> Audit Report
          </button>
        </div>
      </div>

      {actionMessage && (
        <div style={{ padding: '10px 14px', background: '#161b22', border: '1px solid #30363d', borderRadius: '6px', marginBottom: '16px', color: '#58a6ff' }}>
          {actionMessage}
        </div>
      )}

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid #30363d', marginBottom: '20px', paddingBottom: '4px' }}>
        {[
          { id: 'overview', label: 'Overview' },
          { id: 'inventory', label: 'Storage Inventory' },
          { id: 'policies', label: 'Retention Policies' },
          { id: 'records', label: 'Tracked Records' },
          { id: 'archives', label: 'Archival Manifests' },
          { id: 'plans', label: 'Deletion Plans' },
          { id: 'tombstones', label: 'Provenance Tombstones' },
          { id: 'audit', label: 'Audit & Lab' }
        ].map(tab => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            style={{
              padding: '8px 16px',
              background: activeTab === tab.id ? '#21262d' : 'transparent',
              border: activeTab === tab.id ? '1px solid #30363d' : 'none',
              borderBottom: activeTab === tab.id ? '2px solid #58a6ff' : 'none',
              borderRadius: '6px 6px 0 0',
              color: activeTab === tab.id ? '#f0f6fc' : '#8b949e',
              cursor: 'pointer',
              fontWeight: activeTab === tab.id ? '600' : 'normal'
            }}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Overview Tab */}
      {activeTab === 'overview' && (
        <div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px', marginBottom: '24px' }}>
            <div style={{ background: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '16px' }}>
              <div style={{ fontSize: '12px', color: '#8b949e', textTransform: 'uppercase' }}>Tracked Records</div>
              <div style={{ fontSize: '28px', fontWeight: 'bold', color: '#58a6ff', marginTop: '4px' }}>
                {metrics.total_records_tracked || 0}
              </div>
              <div style={{ fontSize: '12px', color: '#8b949e', marginTop: '4px' }}>
                Active: {metrics.active_records_count || 0} | Archived: {metrics.archived_records_count || 0}
              </div>
            </div>

            <div style={{ background: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '16px' }}>
              <div style={{ fontSize: '12px', color: '#8b949e', textTransform: 'uppercase' }}>Artifact Storage</div>
              <div style={{ fontSize: '28px', fontWeight: 'bold', color: '#3fb950', marginTop: '4px' }}>
                {(inventory?.total_artifact_bytes || 0).toLocaleString()} <span style={{ fontSize: '14px' }}>bytes</span>
              </div>
              <div style={{ fontSize: '12px', color: '#8b949e', marginTop: '4px' }}>
                Reclaimable: {(inventory?.reclaimable_bytes_estimate || 0).toLocaleString()} bytes
              </div>
            </div>

            <div style={{ background: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '16px' }}>
              <div style={{ fontSize: '12px', color: '#8b949e', textTransform: 'uppercase' }}>Active Holds</div>
              <div style={{ fontSize: '28px', fontWeight: 'bold', color: metrics.active_holds_count > 0 ? '#f0883e' : '#8b949e', marginTop: '4px' }}>
                {metrics.active_holds_count || 0}
              </div>
              <div style={{ fontSize: '12px', color: '#8b949e', marginTop: '4px' }}>
                Expiration Candidates: {inventory?.expiration_candidates_count || 0}
              </div>
            </div>

            <div style={{ background: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '16px' }}>
              <div style={{ fontSize: '12px', color: '#8b949e', textTransform: 'uppercase' }}>Preserved Tombstones</div>
              <div style={{ fontSize: '28px', fontWeight: 'bold', color: '#a371f7', marginTop: '4px' }}>
                {metrics.total_tombstones_maintained || 0}
              </div>
              <div style={{ fontSize: '12px', color: '#8b949e', marginTop: '4px' }}>
                Verified Deletions: {metrics.verified_deletions_count || 0}
              </div>
            </div>
          </div>

          <div style={{ background: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '20px' }}>
            <h3 style={{ margin: '0 0 12px', fontSize: '16px', color: '#f0f6fc' }}>HZN-288-SAFE Policy Invariants</h3>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '12px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <CheckCircle size={18} color="#3fb950" />
                <span>Zero Silent Deletion: Strict audit logging and dependency verification</span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <CheckCircle size={18} color="#3fb950" />
                <span>Evidence Provenance Preservation: Cryptographic tombstoning with secret scrubbing</span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <CheckCircle size={18} color="#3fb950" />
                <span>Untrusted Archive Defense: Decompression bomb and path traversal protection</span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <CheckCircle size={18} color="#3fb950" />
                <span>Dry-Run Planning: Strict non-mutating preview before operator approval</span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Storage Inventory Tab */}
      {activeTab === 'inventory' && (
        <div style={{ background: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '16px' }}>
          <h3 style={{ margin: '0 0 16px', fontSize: '16px', color: '#f0f6fc' }}>16 Canonical Categories Storage Footprint</h3>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '14px' }}>
            <thead>
              <tr style={{ borderBottom: '1px solid #30363d', textAlign: 'left', color: '#8b949e' }}>
                <th style={{ padding: '8px' }}>Category</th>
                <th style={{ padding: '8px', textAlign: 'right' }}>Total Records</th>
                <th style={{ padding: '8px', textAlign: 'right' }}>Active</th>
                <th style={{ padding: '8px', textAlign: 'right' }}>Archived</th>
                <th style={{ padding: '8px', textAlign: 'right' }}>Deleted</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(inventory?.records_by_category || {}).map(([cat, count]) => (
                <tr key={cat} style={{ borderBottom: '1px solid #21262d' }}>
                  <td style={{ padding: '8px', color: '#58a6ff' }}>{cat}</td>
                  <td style={{ padding: '8px', textAlign: 'right' }}>{count}</td>
                  <td style={{ padding: '8px', textAlign: 'right', color: '#3fb950' }}>{inventory?.records_by_state?.ACTIVE || 0}</td>
                  <td style={{ padding: '8px', textAlign: 'right', color: '#a371f7' }}>{inventory?.records_by_state?.ARCHIVED || 0}</td>
                  <td style={{ padding: '8px', textAlign: 'right', color: '#8b949e' }}>{inventory?.records_by_state?.DELETED || 0}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Policies Tab */}
      {activeTab === 'policies' && (
        <div style={{ background: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '16px' }}>
          <h3 style={{ margin: '0 0 16px', fontSize: '16px', color: '#f0f6fc' }}>Versioned Retention Policies</h3>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '14px' }}>
            <thead>
              <tr style={{ borderBottom: '1px solid #30363d', textAlign: 'left', color: '#8b949e' }}>
                <th style={{ padding: '8px' }}>Policy ID</th>
                <th style={{ padding: '8px' }}>Category</th>
                <th style={{ padding: '8px', textAlign: 'right' }}>Retention (Days)</th>
                <th style={{ padding: '8px', textAlign: 'right' }}>Min Preserve (Days)</th>
                <th style={{ padding: '8px', textAlign: 'center' }}>Archival Req</th>
                <th style={{ padding: '8px', textAlign: 'center' }}>Approval Req</th>
              </tr>
            </thead>
            <tbody>
              {policies.map(p => (
                <tr key={p.policy_id} style={{ borderBottom: '1px solid #21262d' }}>
                  <td style={{ padding: '8px', color: '#58a6ff' }}>{p.policy_id}</td>
                  <td style={{ padding: '8px' }}>{p.data_category}</td>
                  <td style={{ padding: '8px', textAlign: 'right' }}>{p.retention_duration_days}</td>
                  <td style={{ padding: '8px', textAlign: 'right' }}>{p.minimum_preservation_days}</td>
                  <td style={{ padding: '8px', textAlign: 'center', color: p.archival_required ? '#3fb950' : '#8b949e' }}>
                    {p.archival_required ? 'YES' : 'NO'}
                  </td>
                  <td style={{ padding: '8px', textAlign: 'center', color: p.deletion_requires_approval ? '#f0883e' : '#8b949e' }}>
                    {p.deletion_requires_approval ? 'YES' : 'NO'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tracked Records Tab */}
      {activeTab === 'records' && (
        <div style={{ background: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '16px' }}>
          <h3 style={{ margin: '0 0 16px', fontSize: '16px', color: '#f0f6fc' }}>Tracked Records</h3>
          {records.length === 0 ? (
            <div style={{ color: '#8b949e', padding: '20px', textAlign: 'center' }}>No tracked records currently registered in ledger.</div>
          ) : (
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '14px' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid #30363d', textAlign: 'left', color: '#8b949e' }}>
                  <th style={{ padding: '8px' }}>Record ID</th>
                  <th style={{ padding: '8px' }}>Category</th>
                  <th style={{ padding: '8px' }}>State</th>
                  <th style={{ padding: '8px', textAlign: 'right' }}>Size (Bytes)</th>
                  <th style={{ padding: '8px', textAlign: 'center' }}>Hold</th>
                </tr>
              </thead>
              <tbody>
                {records.map(r => (
                  <tr key={r.record_id} style={{ borderBottom: '1px solid #21262d' }}>
                    <td style={{ padding: '8px', color: '#58a6ff' }}>{r.record_id}</td>
                    <td style={{ padding: '8px' }}>{r.category}</td>
                    <td style={{ padding: '8px' }}>{r.lifecycle_state}</td>
                    <td style={{ padding: '8px', textAlign: 'right' }}>{(r.size_bytes || 0).toLocaleString()}</td>
                    <td style={{ padding: '8px', textAlign: 'center', color: r.hold_active ? '#f0883e' : '#8b949e' }}>
                      {r.hold_active ? 'HOLD ACTIVE' : 'NO'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {/* Archives Tab */}
      {activeTab === 'archives' && (
        <div style={{ background: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '16px' }}>
          <h3 style={{ margin: '0 0 16px', fontSize: '16px', color: '#f0f6fc' }}>Tamper-Evident Archive Bundles</h3>
          {archives.length === 0 ? (
            <div style={{ color: '#8b949e', padding: '20px', textAlign: 'center' }}>No archive packages created yet.</div>
          ) : (
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '14px' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid #30363d', textAlign: 'left', color: '#8b949e' }}>
                  <th style={{ padding: '8px' }}>Archive ID</th>
                  <th style={{ padding: '8px' }}>Status</th>
                  <th style={{ padding: '8px', textAlign: 'right' }}>Size (Bytes)</th>
                  <th style={{ padding: '8px' }}>SHA-256 Content Seal</th>
                </tr>
              </thead>
              <tbody>
                {archives.map(a => (
                  <tr key={a.archive_id} style={{ borderBottom: '1px solid #21262d' }}>
                    <td style={{ padding: '8px', color: '#58a6ff' }}>{a.archive_id}</td>
                    <td style={{ padding: '8px', color: a.status === 'VERIFIED' ? '#3fb950' : '#8b949e' }}>{a.status}</td>
                    <td style={{ padding: '8px', textAlign: 'right' }}>{a.size_bytes.toLocaleString()}</td>
                    <td style={{ padding: '8px', fontFamily: 'monospace', color: '#a371f7' }}>{a.manifest?.sha256_content_seal?.substring(0, 16)}...</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {/* Deletion Plans Tab */}
      {activeTab === 'plans' && (
        <div style={{ background: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '16px' }}>
          <h3 style={{ margin: '0 0 16px', fontSize: '16px', color: '#f0f6fc' }}>Dependency-Aware Deletion Plans</h3>
          {plans.length === 0 ? (
            <div style={{ color: '#8b949e', padding: '20px', textAlign: 'center' }}>No active deletion plans.</div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {plans.map(p => (
                <div key={p.plan_id} style={{ background: '#0d1117', border: '1px solid #30363d', borderRadius: '6px', padding: '12px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontWeight: 'bold', color: '#58a6ff' }}>Plan {p.plan_id}</span>
                    <span style={{ color: p.status === 'COMPLETED' ? '#3fb950' : '#f0883e' }}>{p.status}</span>
                  </div>
                  <div style={{ fontSize: '13px', color: '#8b949e', marginTop: '6px' }}>
                    Targets: {p.target_record_ids.join(', ')} | Allowed: {p.affected_node_ids.length} | Blocked: {p.retained_node_ids.length}
                  </div>
                  {p.blocking_reasons && p.blocking_reasons.length > 0 && (
                    <div style={{ fontSize: '12px', color: '#f85149', marginTop: '4px' }}>
                      Blockers: {p.blocking_reasons.join('; ')}
                    </div>
                  )}
                  <div style={{ display: 'flex', gap: '8px', marginTop: '10px' }}>
                    {p.status === 'AWAITING_APPROVAL' && (
                      <button
                        onClick={() => handleApprovePlan(p.plan_id)}
                        style={{ padding: '4px 10px', background: '#238636', border: 'none', borderRadius: '4px', color: '#fff', cursor: 'pointer' }}
                      >
                        Approve Plan
                      </button>
                    )}
                    {p.status === 'PLANNED' && (
                      <button
                        onClick={() => handleExecutePlan(p.plan_id)}
                        style={{ padding: '4px 10px', background: '#da3633', border: 'none', borderRadius: '4px', color: '#fff', cursor: 'pointer' }}
                      >
                        Execute Deletion
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Provenance Tombstones Tab */}
      {activeTab === 'tombstones' && (
        <div style={{ background: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '16px' }}>
          <h3 style={{ margin: '0 0 16px', fontSize: '16px', color: '#f0f6fc' }}>Preserved Provenance Tombstones</h3>
          {tombstones.length === 0 ? (
            <div style={{ color: '#8b949e', padding: '20px', textAlign: 'center' }}>No provenance tombstones created yet.</div>
          ) : (
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '14px' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid #30363d', textAlign: 'left', color: '#8b949e' }}>
                  <th style={{ padding: '8px' }}>Tombstone ID</th>
                  <th style={{ padding: '8px' }}>Record ID</th>
                  <th style={{ padding: '8px' }}>Category</th>
                  <th style={{ padding: '8px' }}>Provenance Hash</th>
                  <th style={{ padding: '8px' }}>Policy Version</th>
                </tr>
              </thead>
              <tbody>
                {tombstones.map(t => (
                  <tr key={t.tombstone_id} style={{ borderBottom: '1px solid #21262d' }}>
                    <td style={{ padding: '8px', color: '#58a6ff' }}>{t.tombstone_id}</td>
                    <td style={{ padding: '8px' }}>{t.record_id}</td>
                    <td style={{ padding: '8px' }}>{t.category}</td>
                    <td style={{ padding: '8px', fontFamily: 'monospace', color: '#a371f7' }}>{t.provenance_hash || 'NONE'}</td>
                    <td style={{ padding: '8px' }}>{t.policy_version}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {/* Audit & Lab Tab */}
      {activeTab === 'audit' && (
        <div>
          {labResults && (
            <div style={{ background: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '16px', marginBottom: '20px' }}>
              <h3 style={{ margin: '0 0 12px', fontSize: '16px', color: '#f0f6fc' }}>Synthetic Verification Lab Results</h3>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: '10px' }}>
                {labResults.details.map(d => (
                  <div key={d.scenario} style={{ background: '#0d1117', border: '1px solid #30363d', borderRadius: '6px', padding: '10px', textAlign: 'center' }}>
                    <div style={{ fontSize: '12px', color: '#8b949e' }}>{d.scenario}</div>
                    <div style={{ marginTop: '6px', color: d.passed ? '#3fb950' : '#f85149', fontWeight: 'bold' }}>
                      {d.passed ? 'PASSED' : 'FAILED'}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div style={{ background: '#161b22', border: '1px solid #30363d', borderRadius: '8px', padding: '16px' }}>
            <h3 style={{ margin: '0 0 12px', fontSize: '16px', color: '#f0f6fc' }}>Cryptographic Markdown Audit Report</h3>
            <pre style={{ background: '#0d1117', border: '1px solid #30363d', borderRadius: '6px', padding: '16px', color: '#c9d1d9', fontSize: '12px', overflowX: 'auto', whiteSpace: 'pre-wrap' }}>
              {auditReport || "Click 'Audit Report' button above to generate and inspect report."}
            </pre>
          </div>
        </div>
      )}
    </div>
  );
}
