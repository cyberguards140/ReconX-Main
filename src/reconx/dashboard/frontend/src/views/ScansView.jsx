import React, { useState, useEffect } from 'react';
import {
  Play,
  Square,
  Terminal,
  RefreshCw,
  AlertCircle,
  CheckCircle,
  Clock,
  Copy,
  GitCompare,
  History,
  ShieldCheck,
  ShieldAlert,
  FileText,
  Layers,
  Lock,
  X,
  ChevronRight,
} from 'lucide-react';
import { apiFetch } from '../api/client';

export default function ScansView({ activeProjectId, onOpenTerminal }) {
  const [scans, setScans] = useState([]);
  const [targets, setTargets] = useState([]);
  const [selectedTargetId, setSelectedTargetId] = useState('');
  const [customTarget, setCustomTarget] = useState('');
  const [enterCustomTarget, setEnterCustomTarget] = useState(false);
  const [profile, setProfile] = useState('basic');
  const [loading, setLoading] = useState(false);

  // Stage 400.7: Scan Detail & Reproducibility State
  const [selectedScanId, setSelectedScanId] = useState(null);
  const [scanConfig, setScanConfig] = useState(null);
  const [reproReadiness, setReproReadiness] = useState(null);
  const [provenance, setProvenance] = useState(null);
  const [auditTrail, setAuditTrail] = useState(null);
  const [detailTab, setDetailTab] = useState('config'); // 'config' | 'readiness' | 'provenance' | 'audit'
  const [reproducing, setReproducing] = useState(false);
  const [reproduceResult, setReproduceResult] = useState(null);

  // Stage 400.7: Scan Comparison State
  const [compareModalOpen, setCompareModalOpen] = useState(false);
  const [compareScanA, setCompareScanA] = useState('');
  const [compareScanB, setCompareScanB] = useState('');
  const [compareDiff, setCompareDiff] = useState(null);
  const [compareLoading, setCompareLoading] = useState(false);

  const fetchScans = async () => {
    try {
      const res = await apiFetch('/api/v1/scans');
      if (res.ok) {
        const data = await res.json();
        const filtered = activeProjectId ? data.filter((s) => s.project_id === activeProjectId) : data;
        setScans(filtered);
      }
    } catch (e) {
      console.error('Failed to fetch scans', e);
    }
  };

  const fetchTargets = async () => {
    if (!activeProjectId) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProjectId}/targets`);
      if (res.ok) {
        const data = await res.json();
        setTargets(data);
        if (data.length > 0 && !selectedTargetId) {
          setSelectedTargetId(data[0].id);
        }
      }
    } catch (e) {
      console.error('Failed to fetch targets', e);
    }
  };

  useEffect(() => {
    fetchScans();
    fetchTargets();
    const interval = setInterval(fetchScans, 4000);
    return () => clearInterval(interval);
  }, [activeProjectId]);

  // Load Scan Details when inspector opens
  useEffect(() => {
    if (!selectedScanId) return;

    const loadScanDetails = async () => {
      try {
        const [cfgRes, readyRes, provRes, auditRes] = await Promise.all([
          apiFetch(`/api/v1/scans/${selectedScanId}/configuration`),
          apiFetch(`/api/v1/scans/${selectedScanId}/reproduction-readiness`),
          apiFetch(`/api/v1/scans/${selectedScanId}/provenance`),
          apiFetch(`/api/v1/scans/${selectedScanId}/audit-trail`),
        ]);

        if (cfgRes.ok) setScanConfig(await cfgRes.json());
        if (readyRes.ok) setReproReadiness(await readyRes.json());
        if (provRes.ok) setProvenance(await provRes.json());
        if (auditRes.ok) setAuditTrail(await auditRes.json());
      } catch (err) {
        console.error('Failed to load scan details', err);
      }
    };

    loadScanDetails();
  }, [selectedScanId]);

  const handleLaunch = async (e) => {
    e.preventDefault();
    if (!activeProjectId) {
      alert('Please ensure an assessment project is selected.');
      return;
    }

    setLoading(true);
    try {
      let targetIdToScan = selectedTargetId;

      if (enterCustomTarget || targets.length === 0 || !selectedTargetId) {
        const targetValue = customTarget.trim();
        if (!targetValue) {
          alert('Please enter a valid target domain, URL, or IP address.');
          setLoading(false);
          return;
        }

        const targetType = targetValue.includes('://')
          ? 'url'
          : /^\d+\.\d+\.\d+\.\d+$/.test(targetValue)
          ? 'ip'
          : 'domain';

        const targetRes = await apiFetch(`/api/v1/projects/${activeProjectId}/targets`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            target: targetValue,
            value: targetValue,
            target_type: targetType,
            in_scope: true,
            is_scope_rule: false,
          }),
        });

        if (!targetRes.ok) {
          const err = await targetRes.json().catch(() => ({ detail: 'Failed to ingest target' }));
          alert(err.detail || 'Target ingestion failed (check SSRF / scope constraints)');
          setLoading(false);
          return;
        }

        const targetData = await targetRes.json();
        targetIdToScan = targetData.id;
        await fetchTargets();
      }

      const res = await apiFetch('/api/v1/scans', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          project_id: activeProjectId,
          target_ids: [targetIdToScan],
          profile: profile,
        }),
      });

      if (res.ok) {
        const scan = await res.json();
        await fetchScans();
        if (onOpenTerminal) {
          onOpenTerminal(scan.id);
        }
      } else {
        const err = await res.json();
        alert(err.detail?.error?.message || err.detail || 'Failed to start scan');
      }
    } catch (e) {
      alert('Error starting scan: ' + e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleCancel = async (scanId) => {
    try {
      const res = await apiFetch(`/api/v1/scans/${scanId}/cancel`, { method: 'POST' });
      if (res.ok) {
        fetchScans();
      }
    } catch (e) {
      alert('Error cancelling scan: ' + e.message);
    }
  };

  const handleReproduce = async () => {
    if (!selectedScanId || !activeProjectId) return;
    if (!confirm('Reproducing this scan will create a NEW scan with FRESH authorization and scope checks. Continue?')) {
      return;
    }

    setReproducing(true);
    setReproduceResult(null);
    try {
      const res = await apiFetch(`/api/v1/scans/${selectedScanId}/reproduce`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ project_id: activeProjectId }),
      });

      if (res.ok) {
        const data = await res.json();
        setReproduceResult(data);
        await fetchScans();
      } else {
        const err = await res.json();
        alert(err.detail || 'Reproduction failed. Verify scope and tool availability.');
      }
    } catch (e) {
      alert('Reproduction error: ' + e.message);
    } finally {
      setReproducing(false);
    }
  };

  const handleRunComparison = async () => {
    if (!compareScanA || !compareScanB) {
      alert('Please select two scans to compare.');
      return;
    }
    setCompareLoading(true);
    setCompareDiff(null);
    try {
      const res = await apiFetch('/api/v1/scans/compare', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ scan_id_a: compareScanA, scan_id_b: compareScanB }),
      });
      if (res.ok) {
        setCompareDiff(await res.json());
      } else {
        const err = await res.json();
        alert(err.detail || 'Failed to compare scans');
      }
    } catch (e) {
      alert('Comparison error: ' + e.message);
    } finally {
      setCompareLoading(false);
    }
  };

  const getStatusBadge = (status) => {
    switch (status) {
      case 'completed':
        return (
          <span className="badge badge-success">
            <CheckCircle size={12} style={{ marginRight: 4 }} /> Completed
          </span>
        );
      case 'running':
        return (
          <span className="badge badge-warning">
            <RefreshCw size={12} className="spin" style={{ marginRight: 4 }} /> Running
          </span>
        );
      case 'queued':
        return (
          <span className="badge badge-info">
            <Clock size={12} style={{ marginRight: 4 }} /> Queued
          </span>
        );
      case 'cancelled':
        return <span className="badge badge-secondary">Cancelled</span>;
      default:
        return (
          <span className="badge badge-danger">
            <AlertCircle size={12} style={{ marginRight: 4 }} /> {status}
          </span>
        );
    }
  };

  const getReadinessBadge = (status) => {
    switch (status) {
      case 'READY':
        return <span className="badge badge-success">READY (100% Match)</span>;
      case 'MODIFIED':
        return <span className="badge badge-warning">MODIFIED (Compatible)</span>;
      case 'DEPENDENCY_MISSING':
        return <span className="badge badge-danger">DEPENDENCY MISSING</span>;
      case 'LEGACY_METADATA_ONLY':
        return <span className="badge badge-secondary">LEGACY METADATA</span>;
      default:
        return <span className="badge badge-info">{status}</span>;
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <div>
        <h2>Reconnaissance & Scan Reproducibility Cockpit</h2>
        <p className="text-sm">
          Stage 400.7: Immutable scan configuration snapshots, execution provenance, cryptographic audit trail, and safe reproducibility.
        </p>
      </div>

      {/* Scan Launcher Card */}
      <div className="glass-panel" style={{ padding: '20px' }}>
        <h3 style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '16px' }}>
          <Play size={20} color="#3b82f6" /> Launch Reconnaissance Workflow
        </h3>
        <form
          onSubmit={handleLaunch}
          style={{ display: 'grid', gridTemplateColumns: '2fr 1fr 1fr auto', gap: '16px', alignItems: 'end' }}
        >
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
              <label className="text-sm">Target Scope</label>
              {targets.length > 0 && (
                <button
                  type="button"
                  onClick={() => setEnterCustomTarget(!enterCustomTarget)}
                  style={{
                    background: 'none',
                    border: 'none',
                    color: '#38bdf8',
                    cursor: 'pointer',
                    fontSize: '0.75rem',
                    textDecoration: 'underline',
                  }}
                >
                  {enterCustomTarget ? 'Select Existing Target' : '+ Enter Custom Target'}
                </button>
              )}
            </div>

            {targets.length > 0 && !enterCustomTarget ? (
              <select
                className="input-field"
                style={{ width: '100%' }}
                value={selectedTargetId}
                onChange={(e) => setSelectedTargetId(e.target.value)}
              >
                {targets.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.value} ({t.target_type})
                  </option>
                ))}
              </select>
            ) : (
              <input
                className="input-field"
                style={{ width: '100%' }}
                placeholder="e.g. example.com or 192.0.2.1"
                value={customTarget}
                onChange={(e) => setCustomTarget(e.target.value)}
                required={targets.length === 0 || enterCustomTarget}
              />
            )}
          </div>

          <div>
            <label className="text-sm" style={{ display: 'block', marginBottom: '6px' }}>
              Recon Profile
            </label>
            <select
              className="input-field"
              style={{ width: '100%' }}
              value={profile}
              onChange={(e) => setProfile(e.target.value)}
            >
              <option value="basic">Basic (Subfinder, dnsx, httpx)</option>
              <option value="medium">Medium (+ Nmap Port Scan)</option>
              <option value="deep">Deep (+ Katana, Gobuster, Nuclei)</option>
              <option value="passive">Passive (Zero Active Probes)</option>
              <option value="web">Web Surface (httpx, katana)</option>
              <option value="custom">Custom (Subfinder, httpx, nmap)</option>
            </select>
          </div>

          <div>
            <div className="text-xs" style={{ color: '#94a3b8', marginBottom: '6px' }}>
              Chaining: Subdomains ➔ DNS ➔ HTTP ➔ Ports ➔ Crawling ➔ Vulns
            </div>
          </div>

          <button type="submit" className="btn btn-primary" disabled={loading} style={{ height: '40px' }}>
            <Play size={16} /> {loading ? 'Launching...' : 'Start Recon'}
          </button>
        </form>
      </div>

      {/* Scans List */}
      <div className="glass-panel" style={{ padding: '20px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <h3>Scan Executions ({scans.length})</h3>
            <button
              className="btn btn-secondary"
              onClick={() => {
                if (scans.length >= 2) {
                  setCompareScanA(scans[0].id);
                  setCompareScanB(scans[1].id);
                }
                setCompareModalOpen(true);
              }}
              style={{ padding: '4px 10px', fontSize: '0.8rem' }}
            >
              <GitCompare size={14} /> Compare Two Scans
            </button>
          </div>
          <button className="btn btn-secondary" onClick={fetchScans} style={{ padding: '6px 12px' }}>
            <RefreshCw size={14} /> Refresh
          </button>
        </div>

        {scans.length === 0 ? (
          <p className="text-sm">No scans initiated yet. Launch your first reconnaissance scan above.</p>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>Scan ID</th>
                <th>Profile</th>
                <th>Status</th>
                <th>Execution Mode</th>
                <th>Started</th>
                <th>Completed</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {scans.map((s) => (
                <tr key={s.id} style={{ cursor: 'pointer' }} onClick={() => setSelectedScanId(s.id)}>
                  <td style={{ fontFamily: 'monospace', fontWeight: 'bold' }}>{s.id.slice(0, 8)}...</td>
                  <td>
                    <span className="badge badge-info">{s.profile}</span>
                  </td>
                  <td>{getStatusBadge(s.status)}</td>
                  <td>
                    {s.execution_mode === 'fallback' ? (
                      <span className="badge badge-warning" title={s.fallback_reason || 'Degraded capability'}>
                        Fallback (Reduced)
                      </span>
                    ) : s.execution_mode === 'unavailable' ? (
                      <span className="badge badge-danger" title={s.fallback_reason || 'Tool unavailable'}>
                        Unavailable
                      </span>
                    ) : (
                      <span className="badge badge-success">Native (Full)</span>
                    )}
                  </td>
                  <td className="text-sm">{s.started_at ? s.started_at.slice(11, 19) : '—'}</td>
                  <td className="text-sm">{s.completed_at ? s.completed_at.slice(11, 19) : '—'}</td>
                  <td>
                    <div style={{ display: 'flex', gap: '6px' }} onClick={(e) => e.stopPropagation()}>
                      <button
                        className="btn btn-secondary"
                        style={{ padding: '4px 8px', fontSize: '0.75rem' }}
                        onClick={() => setSelectedScanId(s.id)}
                        title="Inspect Configuration, Provenance & Audit Trail"
                      >
                        <History size={14} color="#a855f7" /> Config & Audit
                      </button>
                      <button
                        className="btn btn-secondary"
                        style={{ padding: '4px 8px', fontSize: '0.75rem' }}
                        onClick={() => onOpenTerminal(s.id)}
                        title="Open live telemetry console"
                      >
                        <Terminal size={14} color="#38bdf8" /> Console
                      </button>
                      {['queued', 'starting', 'running'].includes(s.status) && (
                        <button
                          className="btn btn-danger"
                          style={{ padding: '4px 8px', fontSize: '0.75rem' }}
                          onClick={() => handleCancel(s.id)}
                          title="Cancel scan"
                        >
                          <Square size={12} /> Cancel
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* ========================================================================= */}
      {/* Stage 400.7: Scan Detail & Reproducibility Cockpit Drawer / Modal */}
      {/* ========================================================================= */}
      {selectedScanId && (
        <div
          style={{
            position: 'fixed',
            inset: 0,
            backgroundColor: 'rgba(0, 0, 0, 0.75)',
            display: 'flex',
            justifyContent: 'flex-end',
            zIndex: 1000,
          }}
          onClick={() => setSelectedScanId(null)}
        >
          <div
            style={{
              width: '800px',
              maxWidth: '90vw',
              height: '100vh',
              backgroundColor: '#0f172a',
              borderLeft: '1px solid #334155',
              padding: '24px',
              overflowY: 'auto',
              display: 'flex',
              flexDirection: 'column',
              gap: '18px',
            }}
            onClick={(e) => e.stopPropagation()}
          >
            {/* Drawer Header */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <History size={22} color="#a855f7" />
                  <h3 style={{ margin: 0 }}>Scan Configuration & Audit Cockpit</h3>
                </div>
                <div style={{ fontSize: '0.8rem', fontFamily: 'monospace', color: '#94a3b8', marginTop: 4 }}>
                  Scan ID: {selectedScanId}
                </div>
              </div>
              <button
                onClick={() => setSelectedScanId(null)}
                style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
              >
                <X size={20} />
              </button>
            </div>

            {/* Fingerprint Banner */}
            {scanConfig && (
              <div
                style={{
                  backgroundColor: '#1e293b',
                  border: '1px solid #334155',
                  borderRadius: '6px',
                  padding: '12px',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                }}
              >
                <div>
                  <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Deterministic Configuration Fingerprint</div>
                  <div style={{ fontFamily: 'monospace', fontSize: '0.85rem', color: '#38bdf8', wordBreak: 'break-all' }}>
                    {scanConfig.fingerprint_sha256}
                  </div>
                </div>
                <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
                  {scanConfig.is_legacy ? (
                    <span className="badge badge-secondary">Legacy 0.9</span>
                  ) : (
                    <span className="badge badge-success">
                      <Lock size={12} style={{ marginRight: 4 }} /> Immutable v{scanConfig.schema_version}
                    </span>
                  )}
                </div>
              </div>
            )}

            {/* Cockpit Sub-Tabs */}
            <div style={{ display: 'flex', borderBottom: '1px solid #334155', gap: '8px' }}>
              <button
                className={`btn ${detailTab === 'config' ? 'btn-primary' : 'btn-secondary'}`}
                style={{ padding: '6px 12px', fontSize: '0.8rem' }}
                onClick={() => setDetailTab('config')}
              >
                <Layers size={14} /> Configuration Snapshot
              </button>
              <button
                className={`btn ${detailTab === 'readiness' ? 'btn-primary' : 'btn-secondary'}`}
                style={{ padding: '6px 12px', fontSize: '0.8rem' }}
                onClick={() => setDetailTab('readiness')}
              >
                <GitCompare size={14} /> Reproduction Readiness
              </button>
              <button
                className={`btn ${detailTab === 'provenance' ? 'btn-primary' : 'btn-secondary'}`}
                style={{ padding: '6px 12px', fontSize: '0.8rem' }}
                onClick={() => setDetailTab('provenance')}
              >
                <FileText size={14} /> Execution Provenance
              </button>
              <button
                className={`btn ${detailTab === 'audit' ? 'btn-primary' : 'btn-secondary'}`}
                style={{ padding: '6px 12px', fontSize: '0.8rem' }}
                onClick={() => setDetailTab('audit')}
              >
                <ShieldCheck size={14} /> Audit Trail & Chaining
              </button>
            </div>

            {/* TAB 1: Configuration Snapshot */}
            {detailTab === 'config' && scanConfig && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                  <div style={{ backgroundColor: '#1e293b', padding: '12px', borderRadius: '6px' }}>
                    <div className="text-xs" style={{ color: '#94a3b8' }}>Target & Scope</div>
                    <div style={{ fontSize: '0.9rem', fontWeight: 'bold', marginTop: 4 }}>
                      {scanConfig.target_scope?.primary_target || scanConfig.target}
                    </div>
                    <div style={{ fontSize: '0.75rem', color: '#64748b', marginTop: 4 }}>
                      In-Scope Rules: {scanConfig.target_scope?.in_scope_patterns?.length || 0}
                    </div>
                    <div style={{ fontSize: '0.75rem', color: '#64748b' }}>
                      Excluded Paths: {scanConfig.target_scope?.excluded_paths?.join(', ') || 'None'}
                    </div>
                  </div>

                  <div style={{ backgroundColor: '#1e293b', padding: '12px', borderRadius: '6px' }}>
                    <div className="text-xs" style={{ color: '#94a3b8' }}>Resource & Safety Limits</div>
                    <div style={{ fontSize: '0.8rem', marginTop: 4 }}>
                      Timeout: {scanConfig.limits_and_concurrency?.timeout_seconds || 300}s | RPS: {scanConfig.limits_and_concurrency?.rate_limit_rps || 150}
                    </div>
                    <div style={{ fontSize: '0.8rem', color: '#10b981', marginTop: 2 }}>
                      Offline Budget: max_offline_requests = 0
                    </div>
                    <div style={{ fontSize: '0.8rem', color: '#38bdf8' }}>
                      Memory Heap Cap: 10 MB (Unclipped raw logs to disk)
                    </div>
                  </div>
                </div>

                {/* Tool Versions Table */}
                <div>
                  <h4 style={{ margin: '0 0 8px 0', fontSize: '0.85rem' }}>Active Tools & Versions</h4>
                  <div style={{ backgroundColor: '#1e293b', borderRadius: '6px', overflow: 'hidden' }}>
                    <table style={{ width: '100%', fontSize: '0.8rem', textAlign: 'left', borderCollapse: 'collapse' }}>
                      <thead>
                        <tr style={{ borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                          <th style={{ padding: '8px 12px' }}>Tool ID</th>
                          <th style={{ padding: '8px 12px' }}>Version</th>
                          <th style={{ padding: '8px 12px' }}>Execution Mode</th>
                          <th style={{ padding: '8px 12px' }}>Risk Level</th>
                        </tr>
                      </thead>
                      <tbody>
                        {Object.entries(scanConfig.tools_inventory || {}).map(([toolId, info]) => (
                          <tr key={toolId} style={{ borderBottom: '1px solid #1e293b' }}>
                            <td style={{ padding: '6px 12px', fontFamily: 'monospace' }}>{toolId}</td>
                            <td style={{ padding: '6px 12px' }}>{info.version || 'unknown'}</td>
                            <td style={{ padding: '6px 12px' }}>
                              <span className={`badge badge-${info.execution_mode === 'native' ? 'success' : 'warning'}`}>
                                {info.execution_mode}
                              </span>
                            </td>
                            <td style={{ padding: '6px 12px' }}>{info.risk_level || 'low'}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>

                {/* Nuclei & Wordlist Metadata */}
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                  <div style={{ backgroundColor: '#1e293b', padding: '12px', borderRadius: '6px' }}>
                    <div className="text-xs" style={{ color: '#94a3b8' }}>Nuclei Offline Intelligence</div>
                    <div style={{ fontSize: '0.8rem', marginTop: 4 }}>
                      Templates: {scanConfig.nuclei_metadata?.template_count || 'N/A'} (Valid: {scanConfig.nuclei_metadata?.valid_templates || 'N/A'})
                    </div>
                    <div style={{ fontSize: '0.75rem', fontFamily: 'monospace', color: '#38bdf8' }}>
                      Inventory Hash: {scanConfig.nuclei_metadata?.version_hash || 'none'}
                    </div>
                    <div style={{ fontSize: '0.75rem', color: '#10b981' }}>
                      Offline Flags: -duc, -ni (Interactsh Disabled)
                    </div>
                  </div>

                  <div style={{ backgroundColor: '#1e293b', padding: '12px', borderRadius: '6px' }}>
                    <div className="text-xs" style={{ color: '#94a3b8' }}>Wordlist Provenance</div>
                    <div style={{ fontSize: '0.8rem', marginTop: 4 }}>
                      Wordlist: {scanConfig.wordlist_metadata?.identity || 'default_common'}
                    </div>
                    <div style={{ fontSize: '0.75rem', fontFamily: 'monospace', color: '#38bdf8', wordBreak: 'break-all' }}>
                      SHA-256: {scanConfig.wordlist_metadata?.sha256?.slice(0, 24)}...
                    </div>
                    <div style={{ fontSize: '0.75rem', color: '#64748b' }}>
                      Line Count: {scanConfig.wordlist_metadata?.lines || 0}
                    </div>
                  </div>
                </div>
              </div>
            )}

            {/* TAB 2: Reproduction Readiness & Reproduce Trigger */}
            {detailTab === 'readiness' && reproReadiness && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                <div
                  style={{
                    backgroundColor: '#1e293b',
                    padding: '16px',
                    borderRadius: '8px',
                    border: '1px solid #334155',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                  }}
                >
                  <div>
                    <div style={{ fontSize: '0.8rem', color: '#94a3b8' }}>Current Reproduction Assessment</div>
                    <div style={{ marginTop: 4 }}>{getReadinessBadge(reproReadiness.readiness_status)}</div>
                  </div>

                  <button
                    className="btn btn-primary"
                    disabled={!reproReadiness.can_reproduce || reproducing}
                    onClick={handleReproduce}
                    style={{ padding: '8px 16px', fontSize: '0.85rem' }}
                  >
                    <RefreshCw size={14} className={reproducing ? 'spin' : ''} />
                    {reproducing ? 'Validating Scope & Replaying...' : 'Reproduce Scan (Fresh Authorization)'}
                  </button>
                </div>

                {/* Reproduction Notice */}
                <div style={{ padding: '12px', backgroundColor: '#0284c715', border: '1px solid #0284c740', borderRadius: '6px', fontSize: '0.8rem', color: '#38bdf8' }}>
                  <strong>Safety Invariant:</strong> Reproduction creates an entirely <strong>NEW</strong> scan record. Historical authorization is <em>never</em> reused; target boundaries are strictly re-verified against current project scope rules.
                </div>

                {/* Reproduction Success Result */}
                {reproduceResult && (
                  <div style={{ padding: '12px', backgroundColor: '#10b98115', border: '1px solid #10b98140', borderRadius: '6px', fontSize: '0.8rem', color: '#34d399' }}>
                    <div><strong>Scan Successfully Reproduced!</strong></div>
                    <div style={{ marginTop: 4 }}>New Scan ID: <code style={{ color: '#fff' }}>{reproduceResult.new_scan_id}</code></div>
                    <div>Jobs Enqueued: {reproduceResult.jobs_enqueued} | Fresh Scope Verified</div>
                  </div>
                )}

                {/* Limitations / Discrepancies */}
                <div>
                  <h4 style={{ margin: '0 0 8px 0', fontSize: '0.85rem' }}>Identified Limitations & Drift</h4>
                  {reproReadiness.limitations?.length === 0 ? (
                    <div style={{ fontSize: '0.8rem', color: '#10b981' }}>
                      <CheckCircle size={14} style={{ display: 'inline', marginRight: 4 }} />
                      Zero environment discrepancies. All tools, templates, and wordlists match the snapshot.
                    </div>
                  ) : (
                    <ul style={{ margin: 0, paddingLeft: '20px', fontSize: '0.8rem', color: '#f59e0b' }}>
                      {reproReadiness.limitations?.map((lim, idx) => (
                        <li key={idx} style={{ marginBottom: 4 }}>{lim}</li>
                      ))}
                    </ul>
                  )}
                </div>
              </div>
            )}

            {/* TAB 3: Execution Provenance */}
            {detailTab === 'provenance' && provenance && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '12px' }}>
                  <div style={{ backgroundColor: '#1e293b', padding: '12px', borderRadius: '6px' }}>
                    <div className="text-xs" style={{ color: '#94a3b8' }}>Total Executed Jobs</div>
                    <div style={{ fontSize: '1.2rem', fontWeight: 'bold', marginTop: 4 }}>{provenance.total_jobs}</div>
                  </div>
                  <div style={{ backgroundColor: '#1e293b', padding: '12px', borderRadius: '6px' }}>
                    <div className="text-xs" style={{ color: '#94a3b8' }}>Completed vs Failed</div>
                    <div style={{ fontSize: '1.2rem', fontWeight: 'bold', marginTop: 4, color: '#10b981' }}>
                      {provenance.completed_jobs} <span style={{ color: '#ef4444', fontSize: '0.9rem' }}>({provenance.failed_jobs} failed)</span>
                    </div>
                  </div>
                  <div style={{ backgroundColor: '#1e293b', padding: '12px', borderRadius: '6px' }}>
                    <div className="text-xs" style={{ color: '#94a3b8' }}>Raw Evidence Preserved</div>
                    <div style={{ fontSize: '1.2rem', fontWeight: 'bold', marginTop: 4 }}>
                      {Math.round(provenance.total_evidence_bytes / 1024)} KB
                    </div>
                  </div>
                </div>

                <div style={{ backgroundColor: '#1e293b', borderRadius: '6px', overflow: 'hidden' }}>
                  <table style={{ width: '100%', fontSize: '0.8rem', textAlign: 'left', borderCollapse: 'collapse' }}>
                    <thead>
                      <tr style={{ borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                        <th style={{ padding: '8px 12px' }}>Tool</th>
                        <th style={{ padding: '8px 12px' }}>Version</th>
                        <th style={{ padding: '8px 12px' }}>Status</th>
                        <th style={{ padding: '8px 12px' }}>Duration</th>
                        <th style={{ padding: '8px 12px' }}>Raw Log SHA-256</th>
                      </tr>
                    </thead>
                    <tbody>
                      {provenance.jobs_execution_provenance?.map((jp) => (
                        <tr key={jp.job_id} style={{ borderBottom: '1px solid #1e293b' }}>
                          <td style={{ padding: '6px 12px', fontFamily: 'monospace' }}>{jp.tool_id}</td>
                          <td style={{ padding: '6px 12px' }}>{jp.tool_version || 'native'}</td>
                          <td style={{ padding: '6px 12px' }}>
                            <span className={`badge badge-${jp.status === 'COMPLETED' ? 'success' : 'danger'}`}>
                              {jp.status}
                            </span>
                          </td>
                          <td style={{ padding: '6px 12px' }}>{jp.duration_seconds ? `${jp.duration_seconds}s` : '—'}</td>
                          <td style={{ padding: '6px 12px', fontFamily: 'monospace', fontSize: '0.75rem', color: '#38bdf8' }}>
                            {jp.raw_output_sha256 ? `${jp.raw_output_sha256.slice(0, 16)}...` : 'N/A'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {/* TAB 4: Audit Trail & Chaining */}
            {detailTab === 'audit' && auditTrail && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
                {/* Cryptographic Integrity Verification Banner */}
                <div
                  style={{
                    backgroundColor: auditTrail.integrity?.is_valid ? '#10b98115' : '#ef444415',
                    border: `1px solid ${auditTrail.integrity?.is_valid ? '#10b98150' : '#ef444450'}`,
                    borderRadius: '6px',
                    padding: '12px',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '12px',
                  }}
                >
                  {auditTrail.integrity?.is_valid ? (
                    <ShieldCheck size={24} color="#10b981" />
                  ) : (
                    <ShieldAlert size={24} color="#ef4444" />
                  )}
                  <div>
                    <div style={{ fontWeight: 'bold', fontSize: '0.85rem' }}>
                      {auditTrail.integrity?.is_valid ? 'Cryptographic Audit Trail Verified' : 'Audit Trail Tampering Detected!'}
                    </div>
                    <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>
                      {auditTrail.integrity?.message || 'Hash chain validated.'}
                    </div>
                  </div>
                </div>

                {/* Audit Event Chronology */}
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  {auditTrail.events?.map((ev, idx) => (
                    <div
                      key={ev.id}
                      style={{
                        backgroundColor: '#1e293b',
                        padding: '10px 14px',
                        borderRadius: '6px',
                        borderLeft: '3px solid #a855f7',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: '4px',
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <span style={{ fontWeight: 'bold', fontSize: '0.8rem', color: '#e2e8f0' }}>{ev.event_type}</span>
                        <span style={{ fontSize: '0.75rem', color: '#64748b' }}>{ev.created_at.slice(0, 19)}</span>
                      </div>
                      <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>
                        Actor: <code style={{ color: '#cbd5e1' }}>{ev.actor}</code> | Target: <code style={{ color: '#cbd5e1' }}>{ev.target_object_id}</code>
                      </div>
                      <div style={{ fontSize: '0.7rem', fontFamily: 'monospace', color: '#64748b', wordBreak: 'break-all' }}>
                        Hash: {ev.event_hash} | Prev: {ev.previous_event_hash?.slice(0, 16)}...
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* ========================================================================= */}
      {/* Stage 400.7: Scan Comparison Modal */}
      {/* ========================================================================= */}
      {compareModalOpen && (
        <div
          style={{
            position: 'fixed',
            inset: 0,
            backgroundColor: 'rgba(0, 0, 0, 0.75)',
            display: 'flex',
            justifyContent: 'center',
            alignItems: 'center',
            zIndex: 1000,
          }}
          onClick={() => setCompareModalOpen(false)}
        >
          <div
            style={{
              width: '900px',
              maxWidth: '92vw',
              maxHeight: '85vh',
              backgroundColor: '#0f172a',
              borderRadius: '8px',
              border: '1px solid #334155',
              padding: '24px',
              overflowY: 'auto',
              display: 'flex',
              flexDirection: 'column',
              gap: '16px',
            }}
            onClick={(e) => e.stopPropagation()}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <GitCompare size={20} color="#38bdf8" />
                <h3 style={{ margin: 0 }}>Scan Configuration Drift Comparator</h3>
              </div>
              <button
                onClick={() => setCompareModalOpen(false)}
                style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
              >
                <X size={20} />
              </button>
            </div>

            {/* Selectors */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr auto', gap: '12px', alignItems: 'end' }}>
              <div>
                <label className="text-xs" style={{ display: 'block', marginBottom: 4 }}>Scan A (Baseline)</label>
                <select
                  className="input-field"
                  style={{ width: '100%', fontSize: '0.8rem' }}
                  value={compareScanA}
                  onChange={(e) => setCompareScanA(e.target.value)}
                >
                  {scans.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.id.slice(0, 8)} ({s.profile}) - {s.status}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="text-xs" style={{ display: 'block', marginBottom: 4 }}>Scan B (Comparison)</label>
                <select
                  className="input-field"
                  style={{ width: '100%', fontSize: '0.8rem' }}
                  value={compareScanB}
                  onChange={(e) => setCompareScanB(e.target.value)}
                >
                  {scans.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.id.slice(0, 8)} ({s.profile}) - {s.status}
                    </option>
                  ))}
                </select>
              </div>

              <button
                className="btn btn-primary"
                onClick={handleRunComparison}
                disabled={compareLoading}
                style={{ height: '36px' }}
              >
                <GitCompare size={14} /> {compareLoading ? 'Comparing...' : 'Compare Scans'}
              </button>
            </div>

            {/* Diff Results */}
            {compareDiff && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '14px', marginTop: 8 }}>
                {/* Fingerprint Match Banner */}
                <div
                  style={{
                    backgroundColor: compareDiff.identical_fingerprint ? '#10b98115' : '#f59e0b15',
                    border: `1px solid ${compareDiff.identical_fingerprint ? '#10b98150' : '#f59e0b50'}`,
                    padding: '12px',
                    borderRadius: '6px',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                  }}
                >
                  <div>
                    <div style={{ fontWeight: 'bold', fontSize: '0.85rem' }}>
                      {compareDiff.identical_fingerprint
                        ? 'Identical Configuration Fingerprints'
                        : `Configuration Drift Detected (${compareDiff.changed_settings_count} Settings Changed)`}
                    </div>
                    <div style={{ fontSize: '0.75rem', fontFamily: 'monospace', color: '#94a3b8' }}>
                      A: {compareDiff.fingerprint_a.slice(0, 20)}... | B: {compareDiff.fingerprint_b.slice(0, 20)}...
                    </div>
                  </div>
                </div>

                {/* Changed Settings Table */}
                {compareDiff.changed_settings?.length > 0 && (
                  <div>
                    <h4 style={{ margin: '0 0 6px 0', fontSize: '0.85rem' }}>Setting Differences</h4>
                    <div style={{ backgroundColor: '#1e293b', borderRadius: '6px', overflow: 'hidden' }}>
                      <table style={{ width: '100%', fontSize: '0.8rem', textAlign: 'left', borderCollapse: 'collapse' }}>
                        <thead>
                          <tr style={{ borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                            <th style={{ padding: '8px 12px' }}>Setting</th>
                            <th style={{ padding: '8px 12px' }}>Scan A (Baseline)</th>
                            <th style={{ padding: '8px 12px' }}>Scan B (Comparison)</th>
                          </tr>
                        </thead>
                        <tbody>
                          {compareDiff.changed_settings.map((cs, idx) => (
                            <tr key={idx} style={{ borderBottom: '1px solid #1e293b' }}>
                              <td style={{ padding: '6px 12px', fontWeight: 'bold' }}>{cs.setting}</td>
                              <td style={{ padding: '6px 12px', color: '#94a3b8' }}>
                                {typeof cs.scan_a_value === 'object' ? JSON.stringify(cs.scan_a_value) : String(cs.scan_a_value)}
                              </td>
                              <td style={{ padding: '6px 12px', color: '#38bdf8' }}>
                                {typeof cs.scan_b_value === 'object' ? JSON.stringify(cs.scan_b_value) : String(cs.scan_b_value)}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}

                {/* Tool Version Differences */}
                {Object.keys(compareDiff.tool_version_differences || {}).length > 0 && (
                  <div>
                    <h4 style={{ margin: '0 0 6px 0', fontSize: '0.85rem' }}>Tool Version Drift</h4>
                    <div style={{ backgroundColor: '#1e293b', borderRadius: '6px', overflow: 'hidden' }}>
                      <table style={{ width: '100%', fontSize: '0.8rem', textAlign: 'left', borderCollapse: 'collapse' }}>
                        <thead>
                          <tr style={{ borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                            <th style={{ padding: '8px 12px' }}>Tool</th>
                            <th style={{ padding: '8px 12px' }}>Scan A Version</th>
                            <th style={{ padding: '8px 12px' }}>Scan B Version</th>
                          </tr>
                        </thead>
                        <tbody>
                          {Object.entries(compareDiff.tool_version_differences).map(([tool, diff]) => (
                            <tr key={tool} style={{ borderBottom: '1px solid #1e293b' }}>
                              <td style={{ padding: '6px 12px', fontFamily: 'monospace' }}>{tool}</td>
                              <td style={{ padding: '6px 12px' }}>{diff.scan_a}</td>
                              <td style={{ padding: '6px 12px', color: '#f59e0b' }}>{diff.scan_b}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
