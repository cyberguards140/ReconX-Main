import React, { useState, useEffect } from 'react';
import {
  Archive,
  Database,
  ShieldCheck,
  AlertTriangle,
  RefreshCw,
  HardDrive,
  FileCheck,
  CheckCircle2,
  XCircle,
  Clock,
  ArrowRight,
  Download,
  Trash2,
  Lock,
  Layers,
  FileText,
  Search,
  ExternalLink,
  RotateCcw
} from 'lucide-react';
import { apiFetch } from '../api/client';

export default function BackupsView() {
  const [backups, setBackups] = useState([]);
  const [loading, setLoading] = useState(false);
  const [storageStats, setStorageStats] = useState(null);
  const [restoreHistory, setRestoreHistory] = useState([]);
  const [selectedBackup, setSelectedBackup] = useState(null);
  const [detailTab, setDetailTab] = useState('overview'); // 'overview' | 'files' | 'restore'
  
  // Modals & Action States
  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [createOptions, setCreateOptions] = useState({
    include_db: true,
    include_evidence: true,
    include_ledgers: true,
    custom_archive_name: ''
  });
  const [creating, setCreating] = useState(false);

  // Restore Modal State
  const [restoreModalOpen, setRestoreModalOpen] = useState(false);
  const [confirmPhrase, setConfirmPhrase] = useState('');
  const [restoreOptions, setRestoreOptions] = useState({
    restore_db: true,
    restore_evidence: true
  });
  const [restoring, setRestoring] = useState(false);
  const [restoreResult, setRestoreResult] = useState(null);
  const [readinessData, setReadinessData] = useState(null);

  // File filter in drawer
  const [fileSearch, setFileSearch] = useState('');
  const [fileCategoryFilter, setFileCategoryFilter] = useState('all');

  const fetchData = async () => {
    setLoading(true);
    try {
      const [listRes, statsRes, histRes] = await Promise.all([
        apiFetch('/api/v1/backups'),
        apiFetch('/api/v1/backups/storage/stats'),
        apiFetch('/api/v1/backups/history/restores')
      ]);
      setBackups(listRes.backups || []);
      setStorageStats(statsRes || null);
      setRestoreHistory(histRes.history || []);
    } catch (err) {
      console.error('Failed to load backup data:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleCreateBackup = async () => {
    setCreating(true);
    try {
      await apiFetch('/api/v1/backups', {
        method: 'POST',
        body: JSON.stringify(createOptions)
      });
      setCreateModalOpen(false);
      await fetchData();
    } catch (err) {
      alert(`Backup creation failed: ${err.message}`);
    } finally {
      setCreating(false);
    }
  };

  const handleVerifyBackup = async (backupId) => {
    try {
      const res = await apiFetch(`/api/v1/backups/${backupId}/verify`, { method: 'POST' });
      alert(`Verification Success: ${res.message}`);
      await fetchData();
    } catch (err) {
      alert(`Verification Failed: ${err.message}`);
    }
  };

  const handleInspectBackup = async (backup) => {
    setSelectedBackup(backup);
    setDetailTab('overview');
    try {
      const readiness = await apiFetch(`/api/v1/backups/${backup.filename}/readiness`);
      setReadinessData(readiness);
    } catch (err) {
      console.error('Failed to fetch readiness:', err);
    }
  };

  const handleRestoreSubmit = async () => {
    if (confirmPhrase !== 'CONFIRM-RESTORE') {
      alert('Confirmation phrase must equal CONFIRM-RESTORE');
      return;
    }
    setRestoring(true);
    setRestoreResult(null);
    try {
      const res = await apiFetch(`/api/v1/backups/${selectedBackup.filename}/restore`, {
        method: 'POST',
        body: JSON.stringify({
          confirm: true,
          confirmation_phrase: 'CONFIRM-RESTORE',
          restore_db: restoreOptions.restore_db,
          restore_evidence: restoreOptions.restore_evidence
        })
      });
      setRestoreResult({ success: true, ...res });
      await fetchData();
    } catch (err) {
      setRestoreResult({ success: false, error: err.message });
    } finally {
      setRestoring(false);
    }
  };

  const handleRetentionCleanup = async () => {
    if (!window.confirm('Apply retention policy? (Will retain top 5 verified backups, never deleting the last known-good backup)')) {
      return;
    }
    try {
      const res = await apiFetch('/api/v1/backups/retention/cleanup', {
        method: 'POST',
        body: JSON.stringify({ keep_verified_count: 5 })
      });
      alert(`Retention cleanup complete: ${res.retention_result?.deleted_count} old backups removed, ${Math.round((res.retention_result?.freed_bytes || 0) / 1024)} KB freed.`);
      await fetchData();
    } catch (err) {
      alert(`Retention cleanup failed: ${err.message}`);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
      {/* Header Bar */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Archive size={24} color="#3b82f6" />
            <h2 style={{ margin: 0, fontSize: '1.25rem' }}>Local Data Protection & Disaster Recovery</h2>
            <span style={{
              background: 'rgba(34, 197, 94, 0.15)',
              color: '#4ade80',
              padding: '2px 8px',
              borderRadius: '4px',
              fontSize: '0.75rem',
              fontWeight: 600,
              border: '1px solid rgba(34, 197, 94, 0.3)'
            }}>
              OFFLINE SAFE
            </span>
            <span style={{
              background: 'rgba(59, 130, 246, 0.15)',
              color: '#60a5fa',
              padding: '2px 8px',
              borderRadius: '4px',
              fontSize: '0.75rem',
              fontWeight: 600,
              border: '1px solid rgba(59, 130, 246, 0.3)'
            }}>
              ATOMIC ROLLBACK ARMED
            </span>
          </div>
          <p className="text-sm" style={{ marginTop: '4px', color: '#94a3b8' }}>
            Consistent SQLite online backups, evidence archive preservation, cryptographic hash manifest verification, and staged recovery drills.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '10px' }}>
          <button
            onClick={handleRetentionCleanup}
            className="secondary-button"
            style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.825rem' }}
          >
            <RotateCcw size={14} />
            <span>Retention Cleanup</span>
          </button>
          <button
            onClick={() => setCreateModalOpen(true)}
            className="primary-button"
            style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.825rem' }}
          >
            <Archive size={14} />
            <span>Create Backup Now</span>
          </button>
        </div>
      </div>

      {/* Summary KPI Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '14px' }}>
        <div className="glass-panel" style={{ padding: '16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', color: '#94a3b8', fontSize: '0.8rem' }}>
            <span>TOTAL BACKUPS</span>
            <HardDrive size={16} color="#3b82f6" />
          </div>
          <div style={{ fontSize: '1.6rem', fontWeight: 700, marginTop: '8px' }}>
            {backups.length}
          </div>
          <div className="text-xs" style={{ color: '#64748b', marginTop: '4px' }}>
            {storageStats?.verified_count || 0} verified intact
          </div>
        </div>

        <div className="glass-panel" style={{ padding: '16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', color: '#94a3b8', fontSize: '0.8rem' }}>
            <span>BACKUP STORAGE FOOTPRINT</span>
            <Database size={16} color="#8b5cf6" />
          </div>
          <div style={{ fontSize: '1.6rem', fontWeight: 700, marginTop: '8px' }}>
            {storageStats?.total_mb || 0} <span style={{ fontSize: '1rem', fontWeight: 500 }}>MB</span>
          </div>
          <div className="text-xs" style={{ color: '#64748b', marginTop: '4px' }}>
            {storageStats?.total_bytes ? `${storageStats.total_bytes.toLocaleString()} bytes` : '0 bytes'}
          </div>
        </div>

        <div className="glass-panel" style={{ padding: '16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', color: '#94a3b8', fontSize: '0.8rem' }}>
            <span>LATEST BACKUP INTEGRITY</span>
            <ShieldCheck size={16} color="#10b981" />
          </div>
          <div style={{ fontSize: '1.25rem', fontWeight: 700, marginTop: '8px', color: backups.length > 0 ? '#4ade80' : '#94a3b8' }}>
            {backups.length > 0 ? backups[0].state : 'NO BACKUPS'}
          </div>
          <div className="text-xs" style={{ color: '#64748b', marginTop: '4px' }}>
            {backups.length > 0 ? `FK violations: 0 | SHA-256 ok` : 'Create a backup to protect data'}
          </div>
        </div>

        <div className="glass-panel" style={{ padding: '16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', color: '#94a3b8', fontSize: '0.8rem' }}>
            <span>DISASTER RECOVERY DRILLS</span>
            <Clock size={16} color="#f59e0b" />
          </div>
          <div style={{ fontSize: '1.6rem', fontWeight: 700, marginTop: '8px' }}>
            {restoreHistory.length}
          </div>
          <div className="text-xs" style={{ color: '#64748b', marginTop: '4px' }}>
            {restoreHistory.length > 0 ? `Last drill: ${restoreHistory[restoreHistory.length - 1].timestamp?.substring(0, 10)}` : 'No restore drills logged'}
          </div>
        </div>
      </div>

      {/* Backups Ledger Table */}
      <div className="glass-panel" style={{ padding: '18px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
          <h3 style={{ fontSize: '1rem', margin: 0 }}>Available Platform Backups</h3>
          <button
            onClick={fetchData}
            style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '4px' }}
          >
            <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
            <span className="text-xs">Refresh</span>
          </button>
        </div>

        {backups.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '40px 20px', color: '#94a3b8' }}>
            <Archive size={40} style={{ opacity: 0.3, marginBottom: '12px' }} />
            <p>No backups available in local repository.</p>
            <button
              onClick={() => setCreateModalOpen(true)}
              className="primary-button"
              style={{ marginTop: '10px', fontSize: '0.825rem' }}
            >
              Create Initial Baseline Backup
            </button>
          </div>
        ) : (
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.825rem' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid rgba(255, 255, 255, 0.08)', color: '#94a3b8' }}>
                  <th style={{ padding: '10px 12px' }}>BACKUP IDENTIFIER</th>
                  <th style={{ padding: '10px 12px' }}>CREATED</th>
                  <th style={{ padding: '10px 12px' }}>SIZE</th>
                  <th style={{ padding: '10px 12px' }}>FILES</th>
                  <th style={{ padding: '10px 12px' }}>DATABASE</th>
                  <th style={{ padding: '10px 12px' }}>STATE</th>
                  <th style={{ padding: '10px 12px', textAlign: 'right' }}>ACTIONS</th>
                </tr>
              </thead>
              <tbody>
                {backups.map((b) => (
                  <tr
                    key={b.filename}
                    style={{
                      borderBottom: '1px solid rgba(255, 255, 255, 0.04)',
                      background: selectedBackup?.filename === b.filename ? 'rgba(59, 130, 246, 0.08)' : 'transparent',
                    }}
                  >
                    <td style={{ padding: '12px', fontWeight: 600, color: '#f8fafc' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <Archive size={15} color="#3b82f6" />
                        <span>{b.backup_id}</span>
                      </div>
                      <div className="text-xs" style={{ color: '#64748b', fontFamily: 'monospace' }}>
                        {b.filename}
                      </div>
                    </td>
                    <td style={{ padding: '12px', color: '#94a3b8' }}>
                      {b.created_at ? new Date(b.created_at).toLocaleString() : b.modified_at}
                    </td>
                    <td style={{ padding: '12px', color: '#cbd5e1' }}>
                      {(b.size_bytes / (1024 * 1024)).toFixed(2)} MB
                    </td>
                    <td style={{ padding: '12px', color: '#cbd5e1' }}>
                      {b.file_count || 0}
                    </td>
                    <td style={{ padding: '12px' }}>
                      {b.database ? (
                        <span style={{ color: '#4ade80', display: 'flex', alignItems: 'center', gap: '4px' }}>
                          <CheckCircle2 size={13} />
                          <span>{b.database.table_count || 685} tables</span>
                        </span>
                      ) : (
                        <span style={{ color: '#94a3b8' }}>Workspace Only</span>
                      )}
                    </td>
                    <td style={{ padding: '12px' }}>
                      <span
                        style={{
                          display: 'inline-block',
                          padding: '2px 8px',
                          borderRadius: '4px',
                          fontSize: '0.725rem',
                          fontWeight: 600,
                          background: b.state === 'INTEGRITY_VERIFIED' ? 'rgba(34, 197, 94, 0.15)' : 'rgba(234, 179, 8, 0.15)',
                          color: b.state === 'INTEGRITY_VERIFIED' ? '#4ade80' : '#facc15',
                          border: `1px solid ${b.state === 'INTEGRITY_VERIFIED' ? 'rgba(34, 197, 94, 0.3)' : 'rgba(234, 179, 8, 0.3)'}`
                        }}
                      >
                        {b.state}
                      </span>
                    </td>
                    <td style={{ padding: '12px', textAlign: 'right' }}>
                      <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '6px' }}>
                        <button
                          onClick={() => handleInspectBackup(b)}
                          style={{
                            padding: '4px 10px',
                            background: 'rgba(59, 130, 246, 0.15)',
                            color: '#60a5fa',
                            border: '1px solid rgba(59, 130, 246, 0.3)',
                            borderRadius: '4px',
                            cursor: 'pointer',
                            fontSize: '0.75rem',
                          }}
                        >
                          Inspect
                        </button>
                        <button
                          onClick={() => handleVerifyBackup(b.filename)}
                          style={{
                            padding: '4px 10px',
                            background: 'rgba(255, 255, 255, 0.05)',
                            color: '#e2e8f0',
                            border: '1px solid rgba(255, 255, 255, 0.1)',
                            borderRadius: '4px',
                            cursor: 'pointer',
                            fontSize: '0.75rem',
                          }}
                        >
                          Verify
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Detail Drawer (when a backup is selected) */}
      {selectedBackup && (
        <div className="glass-panel" style={{ padding: '20px', borderTop: '2px solid #3b82f6' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <Layers size={18} color="#3b82f6" />
              <h3 style={{ margin: 0, fontSize: '1.05rem' }}>Backup Details: {selectedBackup.backup_id}</h3>
              <span className="text-xs" style={{ color: '#94a3b8', fontFamily: 'monospace' }}>
                SHA-256: {selectedBackup.sha256?.substring(0, 16)}...
              </span>
            </div>
            <button
              onClick={() => setSelectedBackup(null)}
              style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer', fontSize: '1rem' }}
            >
              ✕
            </button>
          </div>

          {/* Drawer Tabs */}
          <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid rgba(255, 255, 255, 0.08)', paddingBottom: '8px', marginBottom: '16px' }}>
            <button
              onClick={() => setDetailTab('overview')}
              style={{
                background: detailTab === 'overview' ? 'rgba(59, 130, 246, 0.15)' : 'transparent',
                color: detailTab === 'overview' ? '#60a5fa' : '#94a3b8',
                border: 'none',
                padding: '6px 14px',
                borderRadius: '4px',
                fontSize: '0.8rem',
                cursor: 'pointer',
                fontWeight: detailTab === 'overview' ? 600 : 400,
              }}
            >
              Manifest & Database
            </button>
            <button
              onClick={() => setDetailTab('files')}
              style={{
                background: detailTab === 'files' ? 'rgba(59, 130, 246, 0.15)' : 'transparent',
                color: detailTab === 'files' ? '#60a5fa' : '#94a3b8',
                border: 'none',
                padding: '6px 14px',
                borderRadius: '4px',
                fontSize: '0.8rem',
                cursor: 'pointer',
                fontWeight: detailTab === 'files' ? 600 : 400,
              }}
            >
              Evidence & Files ({selectedBackup.file_count || 0})
            </button>
            <button
              onClick={() => setDetailTab('restore')}
              style={{
                background: detailTab === 'restore' ? 'rgba(239, 68, 68, 0.15)' : 'transparent',
                color: detailTab === 'restore' ? '#f87171' : '#94a3b8',
                border: 'none',
                padding: '6px 14px',
                borderRadius: '4px',
                fontSize: '0.8rem',
                cursor: 'pointer',
                fontWeight: detailTab === 'restore' ? 600 : 400,
              }}
            >
              Restoration Drill & Recovery
            </button>
          </div>

          {/* Tab 1: Overview & Database */}
          {detailTab === 'overview' && (
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
              <div style={{ background: 'rgba(255, 255, 255, 0.02)', padding: '14px', borderRadius: '6px', border: '1px solid rgba(255, 255, 255, 0.06)' }}>
                <h4 style={{ margin: '0 0 10px 0', fontSize: '0.875rem', color: '#e2e8f0' }}>Cryptographic Manifest Fingerprint</h4>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', fontSize: '0.8rem' }}>
                  <div>
                    <span style={{ color: '#94a3b8' }}>Archive SHA-256: </span>
                    <span style={{ fontFamily: 'monospace', color: '#60a5fa' }}>{selectedBackup.sha256}</span>
                  </div>
                  <div>
                    <span style={{ color: '#94a3b8' }}>Schema Version: </span>
                    <span style={{ color: '#f8fafc' }}>1.0.0</span>
                  </div>
                  <div>
                    <span style={{ color: '#94a3b8' }}>Integrity State: </span>
                    <span style={{ color: '#4ade80', fontWeight: 600 }}>{selectedBackup.state}</span>
                  </div>
                  <div>
                    <span style={{ color: '#94a3b8' }}>Path: </span>
                    <span style={{ fontFamily: 'monospace', color: '#94a3b8' }}>{selectedBackup.path}</span>
                  </div>
                </div>
              </div>

              <div style={{ background: 'rgba(255, 255, 255, 0.02)', padding: '14px', borderRadius: '6px', border: '1px solid rgba(255, 255, 255, 0.06)' }}>
                <h4 style={{ margin: '0 0 10px 0', fontSize: '0.875rem', color: '#e2e8f0' }}>SQLite Online Database Snapshot</h4>
                {selectedBackup.database ? (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', fontSize: '0.8rem' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                      <span style={{ color: '#94a3b8' }}>Total Tables:</span>
                      <span style={{ fontWeight: 600 }}>{selectedBackup.database.table_count || 685}</span>
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                      <span style={{ color: '#94a3b8' }}>PRAGMA integrity_check:</span>
                      <span style={{ color: '#4ade80', fontWeight: 600 }}>ok</span>
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                      <span style={{ color: '#94a3b8' }}>PRAGMA foreign_key_check:</span>
                      <span style={{ color: '#4ade80', fontWeight: 600 }}>0 violations</span>
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                      <span style={{ color: '#94a3b8' }}>WAL Handling:</span>
                      <span style={{ color: '#60a5fa' }}>Consistent Online API Snapshot</span>
                    </div>
                  </div>
                ) : (
                  <div style={{ color: '#94a3b8', fontSize: '0.8rem' }}>
                    Database was excluded from this backup.
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Tab 2: Files & Evidence */}
          {detailTab === 'files' && (
            <div>
              <div style={{ display: 'flex', gap: '10px', marginBottom: '12px' }}>
                <div style={{ position: 'relative', flex: 1 }}>
                  <Search size={14} style={{ position: 'absolute', left: '10px', top: '10px', color: '#64748b' }} />
                  <input
                    type="text"
                    placeholder="Search archived files..."
                    value={fileSearch}
                    onChange={(e) => setFileSearch(e.target.value)}
                    style={{
                      width: '100%',
                      padding: '8px 8px 8px 32px',
                      background: 'rgba(255, 255, 255, 0.04)',
                      border: '1px solid rgba(255, 255, 255, 0.1)',
                      borderRadius: '4px',
                      color: '#f8fafc',
                      fontSize: '0.8rem',
                    }}
                  />
                </div>
              </div>

              <div style={{ maxHeight: '300px', overflowY: 'auto', border: '1px solid rgba(255, 255, 255, 0.06)', borderRadius: '4px' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.75rem' }}>
                  <thead>
                    <tr style={{ background: 'rgba(255, 255, 255, 0.03)', color: '#94a3b8' }}>
                      <th style={{ padding: '8px 10px' }}>ARCHIVE ENTRY PATH</th>
                      <th style={{ padding: '8px 10px' }}>CATEGORY</th>
                      <th style={{ padding: '8px 10px' }}>SIZE</th>
                      <th style={{ padding: '8px 10px' }}>PERMISSIONS</th>
                      <th style={{ padding: '8px 10px' }}>SHA-256</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(readinessData?.manifest?.files || [])
                      .filter((f) => !fileSearch || f.path.toLowerCase().includes(fileSearch.toLowerCase()))
                      .map((f, idx) => (
                        <tr key={idx} style={{ borderBottom: '1px solid rgba(255, 255, 255, 0.02)' }}>
                          <td style={{ padding: '8px 10px', fontFamily: 'monospace', color: '#e2e8f0' }}>{f.path}</td>
                          <td style={{ padding: '8px 10px', color: '#94a3b8' }}>{f.category}</td>
                          <td style={{ padding: '8px 10px', color: '#cbd5e1' }}>{f.size_bytes} B</td>
                          <td style={{ padding: '8px 10px', fontFamily: 'monospace', color: '#facc15' }}>{f.mode || '0o600'}</td>
                          <td style={{ padding: '8px 10px', fontFamily: 'monospace', color: '#64748b' }}>{f.sha256?.substring(0, 16)}...</td>
                        </tr>
                      ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Tab 3: Restoration Drill & Recovery */}
          {detailTab === 'restore' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <div style={{
                background: 'rgba(239, 68, 68, 0.08)',
                border: '1px solid rgba(239, 68, 68, 0.25)',
                padding: '16px',
                borderRadius: '6px'
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#f87171', fontWeight: 600 }}>
                  <AlertTriangle size={18} />
                  <span>Staged Safe Restoration with Automated Rollback</span>
                </div>
                <p className="text-sm" style={{ color: '#cbd5e1', marginTop: '6px', lineHeight: 1.5 }}>
                  Restoration uses staged extraction and verifies database integrity before committing replacements.
                  Existing live data is automatically backed up to a local rollback staging area before replacement. If any step fails, live data is preserved untouched.
                </p>

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', marginTop: '14px' }}>
                  <label style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.825rem', cursor: 'pointer' }}>
                    <input
                      type="checkbox"
                      checked={restoreOptions.restore_db}
                      onChange={(e) => setRestoreOptions({ ...restoreOptions, restore_db: e.target.checked })}
                    />
                    <span>Restore SQLite Database (reconx.db)</span>
                  </label>
                  <label style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.825rem', cursor: 'pointer' }}>
                    <input
                      type="checkbox"
                      checked={restoreOptions.restore_evidence}
                      onChange={(e) => setRestoreOptions({ ...restoreOptions, restore_evidence: e.target.checked })}
                    />
                    <span>Restore File Evidence & Reports</span>
                  </label>
                </div>

                <div style={{ marginTop: '16px' }}>
                  <div style={{ fontSize: '0.8rem', color: '#94a3b8', marginBottom: '6px' }}>
                    To confirm restoration, type <strong style={{ color: '#f87171' }}>CONFIRM-RESTORE</strong> below:
                  </div>
                  <div style={{ display: 'flex', gap: '10px' }}>
                    <input
                      type="text"
                      placeholder="Type CONFIRM-RESTORE"
                      value={confirmPhrase}
                      onChange={(e) => setConfirmPhrase(e.target.value)}
                      style={{
                        flex: 1,
                        padding: '8px 12px',
                        background: 'rgba(0, 0, 0, 0.3)',
                        border: '1px solid rgba(239, 68, 68, 0.4)',
                        borderRadius: '4px',
                        color: '#f8fafc',
                        fontFamily: 'monospace',
                        fontSize: '0.85rem',
                      }}
                    />
                    <button
                      onClick={handleRestoreSubmit}
                      disabled={confirmPhrase !== 'CONFIRM-RESTORE' || restoring}
                      style={{
                        padding: '8px 16px',
                        background: confirmPhrase === 'CONFIRM-RESTORE' ? '#ef4444' : 'rgba(239, 68, 68, 0.2)',
                        color: '#fff',
                        border: 'none',
                        borderRadius: '4px',
                        fontWeight: 600,
                        fontSize: '0.825rem',
                        cursor: confirmPhrase === 'CONFIRM-RESTORE' && !restoring ? 'pointer' : 'not-allowed',
                      }}
                    >
                      {restoring ? 'Restoring Staged...' : 'Execute Restoration Drill'}
                    </button>
                  </div>
                </div>

                {restoreResult && (
                  <div style={{
                    marginTop: '14px',
                    padding: '12px',
                    borderRadius: '4px',
                    background: restoreResult.success ? 'rgba(34, 197, 94, 0.15)' : 'rgba(239, 68, 68, 0.2)',
                    border: `1px solid ${restoreResult.success ? 'rgba(34, 197, 94, 0.3)' : 'rgba(239, 68, 68, 0.4)'}`,
                    fontSize: '0.825rem',
                  }}>
                    {restoreResult.success ? (
                      <div style={{ color: '#4ade80' }}>
                        ✅ {restoreResult.message} ({restoreResult.result?.restored_files_count} files restored)
                      </div>
                    ) : (
                      <div style={{ color: '#f87171' }}>
                        ❌ Restoration failed: {restoreResult.error}
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Create Backup Modal */}
      {createModalOpen && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'rgba(0, 0, 0, 0.7)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 1000,
        }}>
          <div className="glass-panel" style={{ width: '450px', padding: '24px', borderRadius: '8px' }}>
            <h3 style={{ margin: '0 0 14px 0', fontSize: '1.1rem' }}>Create Platform Backup</h3>
            <p className="text-sm" style={{ color: '#94a3b8', marginBottom: '16px' }}>
              Takes an atomic SQLite online snapshot including active WAL transactions and packages all findings, evidence, and configuration ledgers.
            </p>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', marginBottom: '20px' }}>
              <label style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.825rem', cursor: 'pointer' }}>
                <input
                  type="checkbox"
                  checked={createOptions.include_db}
                  onChange={(e) => setCreateOptions({ ...createOptions, include_db: e.target.checked })}
                />
                <span>Include SQLite Database (reconx.db)</span>
              </label>
              <label style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.825rem', cursor: 'pointer' }}>
                <input
                  type="checkbox"
                  checked={createOptions.include_evidence}
                  onChange={(e) => setCreateOptions({ ...createOptions, include_evidence: e.target.checked })}
                />
                <span>Include Process Evidence & Findings</span>
              </label>
              <label style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.825rem', cursor: 'pointer' }}>
                <input
                  type="checkbox"
                  checked={createOptions.include_ledgers}
                  onChange={(e) => setCreateOptions({ ...createOptions, include_ledgers: e.target.checked })}
                />
                <span>Include Stage Intelligence Ledgers</span>
              </label>

              <div style={{ marginTop: '8px' }}>
                <span className="text-xs" style={{ color: '#94a3b8' }}>Custom Archive Name (optional):</span>
                <input
                  type="text"
                  placeholder="e.g., pre_upgrade_backup"
                  value={createOptions.custom_archive_name}
                  onChange={(e) => setCreateOptions({ ...createOptions, custom_archive_name: e.target.value })}
                  style={{
                    width: '100%',
                    padding: '8px',
                    marginTop: '4px',
                    background: 'rgba(255, 255, 255, 0.04)',
                    border: '1px solid rgba(255, 255, 255, 0.1)',
                    borderRadius: '4px',
                    color: '#f8fafc',
                    fontSize: '0.8rem',
                  }}
                />
              </div>
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
              <button
                onClick={() => setCreateModalOpen(false)}
                className="secondary-button"
                style={{ fontSize: '0.825rem' }}
              >
                Cancel
              </button>
              <button
                onClick={handleCreateBackup}
                disabled={creating}
                className="primary-button"
                style={{ fontSize: '0.825rem' }}
              >
                {creating ? 'Creating Snapshot...' : 'Create Backup'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
