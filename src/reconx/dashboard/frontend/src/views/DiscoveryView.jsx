import React, { useState, useEffect } from 'react';
import { 
  Globe, 
  Play, 
  Eye, 
  Ban, 
  RefreshCw, 
  CheckCircle2, 
  AlertTriangle, 
  XCircle, 
  Clock, 
  Activity, 
  ShieldAlert, 
  Layers, 
  Radio, 
  Server, 
  Filter, 
  Compass, 
  ChevronRight,
  TrendingUp,
  TrendingDown,
  Info
} from 'lucide-react';
import { apiFetch } from '../api/client';

export default function DiscoveryView({ activeProjectId }) {
  const [discoveries, setDiscoveries] = useState([]);
  const [loading, setLoading] = useState(false);
  const [selectedDiscovery, setSelectedDiscovery] = useState(null);
  const [tasks, setTasks] = useState([]);
  const [events, setEvents] = useState([]);
  const [delta, setDelta] = useState(null);
  const [loadingDetails, setLoadingDetails] = useState(false);

  // Launcher state
  const [targetInput, setTargetInput] = useState('');
  const [profile, setProfile] = useState('BASIC');
  const [isDryRun, setIsDryRun] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [launchError, setLaunchError] = useState('');
  const [dryRunResult, setDryRunResult] = useState(null);

  // Provider Catalog & Doctor state
  const [showProvidersModal, setShowProvidersModal] = useState(false);
  const [providers, setProviders] = useState([]);
  const [loadingProviders, setLoadingProviders] = useState(false);

  const fetchDiscoveries = async () => {
    if (!activeProjectId) return;
    setLoading(true);
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProjectId}/discoveries`);
      if (res.ok) {
        const data = await res.json();
        setDiscoveries(data || []);
        if (data && data.length > 0 && !selectedDiscovery) {
          loadDiscoveryDetails(data[0]);
        }
      }
    } catch (e) {
      console.error("Failed to load discoveries", e);
    } finally {
      setLoading(false);
    }
  };

  const loadDiscoveryDetails = async (disc) => {
    setSelectedDiscovery(disc);
    setLoadingDetails(true);
    try {
      const [tasksRes, eventsRes, deltaRes] = await Promise.all([
        apiFetch(`/api/v1/projects/${activeProjectId}/discoveries/${disc.id}/tasks`),
        apiFetch(`/api/v1/projects/${activeProjectId}/discoveries/${disc.id}/events`),
        apiFetch(`/api/v1/projects/${activeProjectId}/discoveries/${disc.id}/delta`),
      ]);

      if (tasksRes.ok) setTasks(await tasksRes.json());
      if (eventsRes.ok) setEvents(await eventsRes.json());
      if (deltaRes.ok) setDelta(await deltaRes.json());
    } catch (e) {
      console.error("Failed to load discovery details", e);
    } finally {
      setLoadingDetails(false);
    }
  };

  const fetchProviders = async () => {
    setLoadingProviders(true);
    try {
      const res = await apiFetch('/api/v1/discoveries/providers');
      if (res.ok) {
        setProviders(await res.json());
      }
    } catch (e) {
      console.error("Failed to load providers", e);
    } finally {
      setLoadingProviders(false);
    }
  };

  useEffect(() => {
    fetchDiscoveries();
  }, [activeProjectId]);

  const handleLaunch = async (e) => {
    e.preventDefault();
    if (!targetInput.trim() || !activeProjectId) return;
    setLaunchError('');
    setDryRunResult(null);
    setSubmitting(true);

    try {
      const res = await apiFetch(`/api/v1/projects/${activeProjectId}/discoveries`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          target: targetInput.trim(),
          profile: profile,
          dry_run: isDryRun,
        }),
      });

      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.error?.message || data.detail || 'Discovery launch failed');
      }

      if (isDryRun) {
        setDryRunResult(data);
      } else {
        setTargetInput('');
      }
      await fetchDiscoveries();
      if (data.id) {
        await loadDiscoveryDetails(data);
      }
    } catch (err) {
      setLaunchError(err.message || 'Execution failed');
    } finally {
      setSubmitting(false);
    }
  };

  const handleCancel = async (discoveryId) => {
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProjectId}/discoveries/${discoveryId}/cancel`, {
        method: 'POST',
      });
      if (res.ok) {
        await fetchDiscoveries();
        if (selectedDiscovery && selectedDiscovery.id === discoveryId) {
          const updated = await res.json();
          setSelectedDiscovery(updated);
        }
      }
    } catch (e) {
      console.error("Failed to cancel discovery", e);
    }
  };

  const renderStatusBadge = (status) => {
    switch (status) {
      case 'COMPLETED':
        return <span className="badge badge-success" style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}><CheckCircle2 size={12} /> Completed</span>;
      case 'RUNNING':
        return <span className="badge badge-info" style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}><Activity size={12} className="animate-spin" /> Running</span>;
      case 'QUEUED':
        return <span className="badge badge-warning" style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}><Clock size={12} /> Queued</span>;
      case 'PARTIAL':
        return <span className="badge badge-warning" style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}><AlertTriangle size={12} /> Partial</span>;
      case 'CANCELLED':
        return <span className="badge" style={{ background: 'rgba(100, 116, 139, 0.2)', color: '#94a3b8', display: 'inline-flex', alignItems: 'center', gap: '4px' }}><Ban size={12} /> Cancelled</span>;
      case 'FAILED':
      default:
        return <span className="badge badge-danger" style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}><XCircle size={12} /> Failed</span>;
    }
  };

  return (
    <div style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '20px', height: '100%', boxSizing: 'border-box' }}>
      {/* View Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <h2 style={{ margin: 0, display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Compass size={24} color="#3b82f6" />
            Attack Surface Discovery & Intelligence
          </h2>
          <p style={{ margin: '4px 0 0 0', color: '#64748b', fontSize: '0.85rem' }}>
            Controlled, multi-stage reconnaissance engine with strict default-deny authorization boundaries.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '10px' }}>
          <button
            className="btn btn-secondary"
            onClick={() => {
              setShowProvidersModal(true);
              fetchProviders();
            }}
            style={{ display: 'flex', alignItems: 'center', gap: '6px' }}
          >
            <Server size={14} /> Provider Catalog & Health
          </button>
          <button
            className="btn btn-secondary"
            onClick={fetchDiscoveries}
            disabled={loading}
            style={{ display: 'flex', alignItems: 'center', gap: '6px' }}
          >
            <RefreshCw size={14} className={loading ? "animate-spin" : ""} /> Refresh
          </button>
        </div>
      </div>

      {/* Main Grid: Launcher + History and Details */}
      <div style={{ display: 'grid', gridTemplateColumns: '400px 1fr', gap: '20px', flex: 1, minHeight: 0 }}>
        
        {/* Left Column: Launcher & Recent Runs */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px', overflowY: 'auto' }}>
          
          {/* Launcher Panel */}
          <div className="card" style={{ padding: '18px' }}>
            <h4 style={{ margin: '0 0 14px 0', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Play size={16} color="#10b981" /> Launch Discovery Job
            </h4>

            {launchError && (
              <div style={{
                background: 'rgba(239, 68, 68, 0.15)',
                border: '1px solid rgba(239, 68, 68, 0.3)',
                color: '#f87171',
                padding: '10px',
                borderRadius: '6px',
                fontSize: '0.8rem',
                marginBottom: '14px',
                display: 'flex',
                gap: '8px',
                alignItems: 'flex-start'
              }}>
                <ShieldAlert size={16} style={{ flexShrink: 0, marginTop: '2px' }} />
                <span>{launchError}</span>
              </div>
            )}

            <form onSubmit={handleLaunch} style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <div>
                <label className="text-xs" style={{ color: '#94a3b8', display: 'block', marginBottom: '4px' }}>
                  TARGET SPECIFICATION
                </label>
                <input
                  type="text"
                  className="input-field"
                  placeholder="e.g. example.com or api.example.com"
                  value={targetInput}
                  onChange={(e) => setTargetInput(e.target.value)}
                  style={{ width: '100%', boxSizing: 'border-box' }}
                  required
                />
              </div>

              <div>
                <label className="text-xs" style={{ color: '#94a3b8', display: 'block', marginBottom: '4px' }}>
                  DISCOVERY PROFILE
                </label>
                <select
                  className="input-field"
                  value={profile}
                  onChange={(e) => setProfile(e.target.value)}
                  style={{ width: '100%', boxSizing: 'border-box' }}
                >
                  <option value="PASSIVE">PASSIVE (Certificates, CT, Wayback - Zero Active Packets)</option>
                  <option value="BASIC">BASIC (DNS Enumeration + HTTP Probing)</option>
                  <option value="STANDARD">STANDARD (Historical Crawling + Deep DNS)</option>
                  <option value="DEEP">DEEP (Controlled Port & Service Discovery)</option>
                </select>
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', margin: '4px 0' }}>
                <input
                  type="checkbox"
                  id="dry_run_toggle"
                  checked={isDryRun}
                  onChange={(e) => setIsDryRun(e.target.checked)}
                />
                <label htmlFor="dry_run_toggle" className="text-xs" style={{ color: '#cbd5e1', cursor: 'pointer' }}>
                  Dry-Run Mode (Preview stages & scope without sending network requests)
                </label>
              </div>

              <button
                type="submit"
                className={`btn ${isDryRun ? 'btn-secondary' : 'btn-primary'}`}
                disabled={submitting || !targetInput.trim()}
                style={{ width: '100%', display: 'flex', justifyContent: 'center', alignItems: 'center', gap: '6px', marginTop: '6px' }}
              >
                {submitting ? (
                  <RefreshCw size={14} className="animate-spin" />
                ) : isDryRun ? (
                  <Eye size={14} />
                ) : (
                  <Play size={14} />
                )}
                {isDryRun ? 'Preview Plan (Dry Run)' : 'Start Authorized Discovery'}
              </button>
            </form>
          </div>

          {/* Discovery Runs List */}
          <div className="card" style={{ padding: '18px', flex: 1, display: 'flex', flexDirection: 'column' }}>
            <h4 style={{ margin: '0 0 12px 0', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Layers size={16} color="#3b82f6" /> Discovery Runs
            </h4>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', overflowY: 'auto' }}>
              {discoveries.length === 0 ? (
                <div style={{ color: '#64748b', fontSize: '0.85rem', textAlign: 'center', padding: '24px 0' }}>
                  No discovery runs recorded for this project yet.
                </div>
              ) : (
                discoveries.map((d) => {
                  const isSelected = selectedDiscovery && selectedDiscovery.id === d.id;
                  return (
                    <div
                      key={d.id}
                      onClick={() => loadDiscoveryDetails(d)}
                      style={{
                        padding: '12px',
                        background: isSelected ? 'rgba(59, 130, 246, 0.15)' : 'rgba(255, 255, 255, 0.03)',
                        border: isSelected ? '1px solid #3b82f6' : '1px solid rgba(255, 255, 255, 0.06)',
                        borderRadius: '6px',
                        cursor: 'pointer',
                        transition: 'all 0.15s ease',
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                        <span className="badge badge-info" style={{ fontSize: '0.7rem' }}>{d.profile}</span>
                        {renderStatusBadge(d.status)}
                      </div>

                      <div style={{ fontSize: '0.75rem', color: '#94a3b8', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <span>{new Date(d.created_at).toLocaleString()}</span>
                        {d.dry_run && <span style={{ color: '#eab308', fontWeight: 600 }}>DRY RUN</span>}
                      </div>

                      {d.error && (
                        <div style={{ color: '#f87171', fontSize: '0.75rem', marginTop: '4px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                          {d.error}
                        </div>
                      )}
                    </div>
                  );
                })
              )}
            </div>
          </div>
        </div>

        {/* Right Column: Active Discovery Details & Delta Inspector */}
        <div className="card" style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '16px', overflowY: 'auto' }}>
          {loadingDetails ? (
            <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%', color: '#64748b' }}>
              <RefreshCw size={24} className="animate-spin" />
            </div>
          ) : selectedDiscovery ? (
            <>
              {/* Header Overview Card */}
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', borderBottom: '1px solid rgba(255,255,255,0.08)', paddingBottom: '14px' }}>
                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                    <h3 style={{ margin: 0 }}>Discovery Run</h3>
                    {renderStatusBadge(selectedDiscovery.status)}
                    <span className="badge badge-info">{selectedDiscovery.profile}</span>
                    {selectedDiscovery.dry_run && <span className="badge badge-warning">DRY RUN</span>}
                  </div>
                  <div style={{ color: '#64748b', fontSize: '0.8rem', marginTop: '6px' }}>
                    ID: {selectedDiscovery.id} | Created: {new Date(selectedDiscovery.created_at).toLocaleString()}
                  </div>
                </div>

                {['RUNNING', 'QUEUED'].includes(selectedDiscovery.status) && (
                  <button
                    className="btn btn-secondary"
                    onClick={() => handleCancel(selectedDiscovery.id)}
                    style={{ display: 'flex', alignItems: 'center', gap: '6px', color: '#f87171' }}
                  >
                    <Ban size={14} /> Cancel Run
                  </button>
                )}
              </div>

              {/* Attack Surface Delta Cards */}
              {delta && (
                <div>
                  <h4 style={{ margin: '0 0 10px 0', fontSize: '0.9rem', color: '#cbd5e1' }}>Attack Surface Delta Analysis</h4>
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '12px' }}>
                    <div style={{ background: 'rgba(16, 185, 129, 0.1)', border: '1px solid rgba(16, 185, 129, 0.3)', borderRadius: '8px', padding: '12px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: '#34d399', fontSize: '0.75rem', fontWeight: 600 }}>
                        <TrendingUp size={14} /> NEW ASSETS
                      </div>
                      <div style={{ fontSize: '1.4rem', fontWeight: 700, color: '#10b981', marginTop: '4px' }}>
                        {delta.new_assets?.length || 0}
                      </div>
                    </div>

                    <div style={{ background: 'rgba(59, 130, 246, 0.1)', border: '1px solid rgba(59, 130, 246, 0.3)', borderRadius: '8px', padding: '12px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: '#60a5fa', fontSize: '0.75rem', fontWeight: 600 }}>
                        <Activity size={14} /> UNCHANGED
                      </div>
                      <div style={{ fontSize: '1.4rem', fontWeight: 700, color: '#3b82f6', marginTop: '4px' }}>
                        {delta.unchanged_assets?.length || 0}
                      </div>
                    </div>

                    <div style={{ background: 'rgba(234, 179, 8, 0.1)', border: '1px solid rgba(234, 179, 8, 0.3)', borderRadius: '8px', padding: '12px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: '#facc15', fontSize: '0.75rem', fontWeight: 600 }}>
                        <RefreshCw size={14} /> CHANGED
                      </div>
                      <div style={{ fontSize: '1.4rem', fontWeight: 700, color: '#eab308', marginTop: '4px' }}>
                        {delta.changed_assets?.length || 0}
                      </div>
                    </div>

                    <div style={{ background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.3)', borderRadius: '8px', padding: '12px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: '#f87171', fontSize: '0.75rem', fontWeight: 600 }}>
                        <TrendingDown size={14} /> MISSING / REMOVED
                      </div>
                      <div style={{ fontSize: '1.4rem', fontWeight: 700, color: '#ef4444', marginTop: '4px' }}>
                        {delta.missing_assets?.length || 0}
                      </div>
                    </div>
                  </div>

                  {delta.new_assets && delta.new_assets.length > 0 && (
                    <div style={{ marginTop: '10px', padding: '10px', background: 'rgba(16, 185, 129, 0.05)', borderRadius: '6px', border: '1px solid rgba(16, 185, 129, 0.15)' }}>
                      <span style={{ fontSize: '0.75rem', fontWeight: 600, color: '#34d399' }}>Newly Discovered Entities:</span>
                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginTop: '6px' }}>
                        {delta.new_assets.map((assetVal, idx) => (
                          <span key={idx} className="badge" style={{ background: 'rgba(16, 185, 129, 0.2)', color: '#6ee7b7', fontSize: '0.75rem' }}>
                            {assetVal}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* Tasks Breakdown Table */}
              <div>
                <h4 style={{ margin: '0 0 10px 0', fontSize: '0.9rem', color: '#cbd5e1' }}>Provider Execution Tasks</h4>
                <div style={{ overflowX: 'auto' }}>
                  <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.8rem' }}>
                    <thead>
                      <tr style={{ borderBottom: '1px solid rgba(255,255,255,0.1)', textAlign: 'left', color: '#94a3b8' }}>
                        <th style={{ padding: '8px' }}>PROVIDER</th>
                        <th style={{ padding: '8px' }}>STAGE</th>
                        <th style={{ padding: '8px' }}>STATUS</th>
                        <th style={{ padding: '8px' }}>DURATION</th>
                        <th style={{ padding: '8px' }}>DETAILS / ERROR</th>
                      </tr>
                    </thead>
                    <tbody>
                      {tasks.length === 0 ? (
                        <tr>
                          <td colSpan="5" style={{ textAlign: 'center', padding: '16px', color: '#64748b' }}>
                            No granular tasks recorded for this job.
                          </td>
                        </tr>
                      ) : (
                        tasks.map((t) => (
                          <tr key={t.id} style={{ borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                            <td style={{ padding: '8px', fontWeight: 600, color: '#e2e8f0' }}>{t.provider_name}</td>
                            <td style={{ padding: '8px', color: '#a855f7' }}>{t.stage}</td>
                            <td style={{ padding: '8px' }}>{renderStatusBadge(t.status)}</td>
                            <td style={{ padding: '8px', color: '#94a3b8' }}>
                              {t.started_at && t.completed_at
                                ? `${((new Date(t.completed_at) - new Date(t.started_at)) / 1000).toFixed(2)}s`
                                : '-'}
                            </td>
                            <td style={{ padding: '8px', color: t.error ? '#f87171' : '#64748b' }}>
                              {t.error || (t.stats_json ? 'Completed successfully' : '-')}
                            </td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Execution Audit Events Timeline */}
              <div>
                <h4 style={{ margin: '0 0 10px 0', fontSize: '0.9rem', color: '#cbd5e1' }}>Audit Event Log</h4>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', maxHeight: '180px', overflowY: 'auto' }}>
                  {events.length === 0 ? (
                    <div style={{ color: '#64748b', fontSize: '0.8rem' }}>No events recorded.</div>
                  ) : (
                    events.map((ev) => (
                      <div
                        key={ev.id}
                        style={{
                          display: 'flex',
                          alignItems: 'center',
                          gap: '12px',
                          padding: '6px 10px',
                          background: 'rgba(255,255,255,0.02)',
                          borderRadius: '4px',
                          fontSize: '0.75rem',
                        }}
                      >
                        <span style={{ color: '#64748b', whiteSpace: 'nowrap' }}>
                          {new Date(ev.timestamp).toLocaleTimeString()}
                        </span>
                        <span className="badge badge-info" style={{ fontSize: '0.65rem' }}>{ev.event_type}</span>
                        <span style={{ color: '#cbd5e1', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                          {ev.payload_json}
                        </span>
                      </div>
                    ))
                  )}
                </div>
              </div>
            </>
          ) : (
            <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%', color: '#64748b' }}>
              Select a discovery run to inspect execution tasks, events, and attack surface delta.
            </div>
          )}
        </div>
      </div>

      {/* Provider Catalog & Health Modal */}
      {showProvidersModal && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'rgba(0, 0, 0, 0.8)',
          backdropFilter: 'blur(6px)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 1000,
        }}>
          <div className="card" style={{ width: '800px', maxHeight: '85vh', padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <h3 style={{ margin: 0, display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Server size={20} color="#3b82f6" /> Registered Discovery Providers & Health
              </h3>
              <button className="btn btn-secondary" onClick={() => setShowProvidersModal(false)}>Close</button>
            </div>

            <div style={{ overflowY: 'auto', flex: 1 }}>
              {loadingProviders ? (
                <div style={{ textAlign: 'center', padding: '40px', color: '#64748b' }}>
                  <RefreshCw size={24} className="animate-spin" />
                </div>
              ) : (
                <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.8rem' }}>
                  <thead>
                    <tr style={{ borderBottom: '1px solid rgba(255,255,255,0.1)', textAlign: 'left', color: '#94a3b8' }}>
                      <th style={{ padding: '8px' }}>PROVIDER</th>
                      <th style={{ padding: '8px' }}>CATEGORY</th>
                      <th style={{ padding: '8px' }}>STAGE</th>
                      <th style={{ padding: '8px' }}>MIN PROFILE</th>
                      <th style={{ padding: '8px' }}>NETWORK</th>
                      <th style={{ padding: '8px' }}>HEALTH</th>
                    </tr>
                  </thead>
                  <tbody>
                    {providers.map((p) => {
                      const isPass = p.health?.status === 'PASS' || p.health?.status === 'AVAILABLE';
                      return (
                        <tr key={p.name} style={{ borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                          <td style={{ padding: '8px', fontWeight: 600, color: '#e2e8f0' }}>{p.name}</td>
                          <td style={{ padding: '8px', color: '#eab308' }}>{p.category}</td>
                          <td style={{ padding: '8px', color: '#a855f7' }}>{p.stage}</td>
                          <td style={{ padding: '8px', color: '#38bdf8' }}>{p.min_profile}</td>
                          <td style={{ padding: '8px' }}>
                            {p.is_active_network ? (
                              <span style={{ color: '#f87171' }}>ACTIVE</span>
                            ) : (
                              <span style={{ color: '#34d399' }}>PASSIVE</span>
                            )}
                          </td>
                          <td style={{ padding: '8px' }}>
                            <span className={`badge ${isPass ? 'badge-success' : 'badge-warning'}`}>
                              {p.health?.status || 'UNKNOWN'}
                            </span>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
