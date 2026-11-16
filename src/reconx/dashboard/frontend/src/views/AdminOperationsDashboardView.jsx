import React, { useState, useEffect } from 'react';
import {
  Server,
  Cpu,
  AlertTriangle,
  CheckCircle2,
  RefreshCw,
  Search,
  ShieldAlert,
  Clock,
  Database,
  Inbox,
  RotateCcw,
  Sliders,
  Layers,
  Power,
  Shield
} from 'lucide-react';
import { apiFetch } from '../api/client';

export default function AdminOperationsDashboardView({ activeProject }) {
  const [activeTab, setActiveTab] = useState('workers'); // 'workers', 'queues', 'health', 'incidents', 'search'
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');

  // Workers
  const [workers, setWorkers] = useState([]);

  // Queues & DLQ
  const [queueMetrics, setQueueMetrics] = useState({ active_leases: 0, dlq_count: 0 });
  const [dlqTasks, setDlqTasks] = useState([]);

  // Health
  const [healthData, setHealthData] = useState(null);

  // Incidents
  const [incidents, setIncidents] = useState([]);

  // Search
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [searchLoading, setSearchLoading] = useState(false);

  const fetchOverview = async () => {
    setLoading(true);
    setErrorMsg('');
    try {
      // 1. Fetch Workers
      const wRes = await apiFetch('/api/v1/workers');
      if (wRes.ok) {
        const wData = await wRes.json();
        setWorkers(wData);
      }

      // 2. Fetch Queues / DLQ
      const qRes = await apiFetch('/api/v1/queues/default/dlq');
      if (qRes.ok) {
        const qData = await qRes.json();
        setDlqTasks(qData);
        setQueueMetrics(prev => ({ ...prev, dlq_count: qData.length }));
      }

      // 3. Fetch Health Dependencies
      const hRes = await apiFetch('/api/v1/health/dependencies');
      if (hRes.ok) {
        const hData = await hRes.json();
        setHealthData(hData);
      }

      // 4. Fetch Incidents
      const incRes = await apiFetch('/api/v1/admin/incidents');
      if (incRes.ok) {
        const incData = await incRes.json();
        setIncidents(incData);
      }
    } catch (err) {
      console.error('Failed to load platform data:', err);
      setErrorMsg('Failed to synchronize platform metrics.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchOverview();
    const interval = setInterval(fetchOverview, 15000);
    return () => clearInterval(interval);
  }, []);

  const handleDrainWorker = async (workerId) => {
    try {
      const res = await apiFetch(`/api/v1/workers/${workerId}/drain`, { method: 'POST' });
      if (res.ok) {
        fetchOverview();
      }
    } catch (e) {
      console.error('Failed to drain worker', e);
    }
  };

  const handleDeregisterWorker = async (workerId) => {
    try {
      const res = await apiFetch(`/api/v1/workers/${workerId}`, { method: 'DELETE' });
      if (res.ok) {
        fetchOverview();
      }
    } catch (e) {
      console.error('Failed to deregister worker', e);
    }
  };

  const handleRequeueDlq = async (dlqId) => {
    try {
      const res = await apiFetch(`/api/v1/queues/default/dlq/${dlqId}/requeue`, { method: 'POST' });
      if (res.ok) {
        fetchOverview();
      }
    } catch (e) {
      console.error('Failed to requeue task', e);
    }
  };

  const handleResolveIncident = async (incidentId) => {
    try {
      const res = await apiFetch(`/api/v1/admin/incidents/${incidentId}/resolve`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ resolution: 'Resolved from operations dashboard.' }),
      });
      if (res.ok) {
        fetchOverview();
      }
    } catch (e) {
      console.error('Failed to resolve incident', e);
    }
  };

  const handleExecuteSearch = async (e) => {
    e.preventDefault();
    if (!searchQuery.trim()) return;
    setSearchLoading(true);
    try {
      const projParam = activeProject?.id ? `&project_id=${activeProject.id}` : '';
      const res = await apiFetch(`/api/v1/search?q=${encodeURIComponent(searchQuery)}${projParam}`);
      if (res.ok) {
        const data = await res.json();
        setSearchResults(data);
      }
    } catch (err) {
      console.error('Search failed:', err);
    } finally {
      setSearchLoading(false);
    }
  };

  return (
    <div style={{ padding: '24px', maxWidth: '1400px', margin: '0 auto', color: '#e2e8f0' }}>
      {/* Top Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <div>
          <h1 style={{ fontSize: '1.75rem', fontWeight: 'bold', display: 'flex', alignItems: 'center', gap: '12px', color: '#fff' }}>
            <Server color="#3b82f6" size={28} />
            Distributed Platform Operations & Scale
          </h1>
          <p style={{ color: '#94a3b8', fontSize: '0.9rem', marginTop: '4px' }}>
            Multi-node worker fleet orchestration, selective DLQ routing, rate limiting, and incident response.
          </p>
        </div>

        <button
          onClick={fetchOverview}
          className="btn btn-secondary"
          style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '8px 16px', background: '#1e293b', border: '1px solid #334155', borderRadius: '6px', color: '#cbd5e1', cursor: 'pointer' }}
        >
          <RefreshCw size={16} className={loading ? 'animate-spin' : ''} />
          Sync Platform
        </button>
      </div>

      {errorMsg && (
        <div style={{ background: '#7f1d1d', border: '1px solid #991b1b', color: '#fecaca', padding: '12px 16px', borderRadius: '6px', marginBottom: '20px' }}>
          {errorMsg}
        </div>
      )}

      {/* KPI Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px', marginBottom: '24px' }}>
        <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', color: '#94a3b8', fontSize: '0.85rem' }}>
            <span>Active Worker Fleet</span>
            <Cpu size={18} color="#38bdf8" />
          </div>
          <div style={{ fontSize: '1.8rem', fontWeight: 'bold', color: '#fff', marginTop: '8px' }}>
            {workers.filter(w => w.status === 'IDLE' || w.status === 'BUSY').length}
            <span style={{ fontSize: '0.9rem', color: '#64748b', fontWeight: 'normal' }}> / {workers.length} nodes</span>
          </div>
        </div>

        <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', color: '#94a3b8', fontSize: '0.85rem' }}>
            <span>Platform Health</span>
            <CheckCircle2 size={18} color="#22c55e" />
          </div>
          <div style={{ fontSize: '1.8rem', fontWeight: 'bold', color: healthData?.overall_status === 'HEALTHY' ? '#4ade80' : '#facc15', marginTop: '8px' }}>
            {healthData?.overall_status || 'HEALTHY'}
          </div>
        </div>

        <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', color: '#94a3b8', fontSize: '0.85rem' }}>
            <span>Dead-Letter Tasks (DLQ)</span>
            <Inbox size={18} color="#f87171" />
          </div>
          <div style={{ fontSize: '1.8rem', fontWeight: 'bold', color: dlqTasks.length > 0 ? '#f87171' : '#fff', marginTop: '8px' }}>
            {dlqTasks.length}
          </div>
        </div>

        <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', color: '#94a3b8', fontSize: '0.85rem' }}>
            <span>Open Security Incidents</span>
            <ShieldAlert size={18} color="#f97316" />
          </div>
          <div style={{ fontSize: '1.8rem', fontWeight: 'bold', color: incidents.filter(i => i.status === 'OPEN').length > 0 ? '#fb923c' : '#4ade80', marginTop: '8px' }}>
            {incidents.filter(i => i.status === 'OPEN').length}
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid #1e293b', paddingBottom: '8px', marginBottom: '20px' }}>
        {[
          { id: 'workers', label: 'Worker Fleet', icon: Cpu },
          { id: 'queues', label: 'Queues & DLQ', icon: Inbox },
          { id: 'health', label: 'Health & Probes', icon: CheckCircle2 },
          { id: 'incidents', label: 'Security Incidents', icon: ShieldAlert },
          { id: 'search', label: 'Unified Search', icon: Search },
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
                padding: '8px 16px',
                background: isActive ? '#1e293b' : 'transparent',
                border: 'none',
                borderRadius: '6px',
                color: isActive ? '#38bdf8' : '#94a3b8',
                fontWeight: isActive ? '600' : 'normal',
                cursor: 'pointer',
              }}
            >
              <Icon size={16} />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab: Workers */}
      {activeTab === 'workers' && (
        <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', overflow: 'hidden' }}>
          <div style={{ padding: '16px 20px', borderBottom: '1px solid #1e293b', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <h3 style={{ fontSize: '1.1rem', fontWeight: '600', color: '#fff' }}>Distributed Worker Fleet</h3>
            <span style={{ fontSize: '0.8rem', color: '#94a3b8' }}>Heartbeat Window: 15s • Lease TTL: 300s</span>
          </div>

          {workers.length === 0 ? (
            <div style={{ padding: '40px', textAlign: 'center', color: '#64748b' }}>
              No registered workers currently connected to the cluster. Start a worker via CLI: <code style={{ color: '#38bdf8' }}>horizon worker run</code>
            </div>
          ) : (
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.875rem' }}>
              <thead>
                <tr style={{ background: '#0f172a', color: '#94a3b8', borderBottom: '1px solid #1e293b' }}>
                  <th style={{ padding: '12px 16px' }}>Worker ID</th>
                  <th style={{ padding: '12px 16px' }}>Hostname</th>
                  <th style={{ padding: '12px 16px' }}>Status</th>
                  <th style={{ padding: '12px 16px' }}>Capabilities</th>
                  <th style={{ padding: '12px 16px' }}>Current Task</th>
                  <th style={{ padding: '12px 16px' }}>Last Heartbeat</th>
                  <th style={{ padding: '12px 16px', textAlign: 'right' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {workers.map(w => (
                  <tr key={w.id} style={{ borderBottom: '1px solid #1e293b' }}>
                    <td style={{ padding: '12px 16px', fontFamily: 'monospace', color: '#38bdf8' }}>{w.id.slice(0, 12)}...</td>
                    <td style={{ padding: '12px 16px', color: '#fff' }}>{w.hostname}</td>
                    <td style={{ padding: '12px 16px' }}>
                      <span style={{
                        padding: '2px 8px',
                        borderRadius: '4px',
                        fontSize: '0.75rem',
                        fontWeight: '600',
                        background: w.status === 'IDLE' ? '#064e3b' : (w.status === 'BUSY' ? '#1e3a8a' : (w.status === 'DRAINING' ? '#78350f' : '#7f1d1d')),
                        color: w.status === 'IDLE' ? '#34d399' : (w.status === 'BUSY' ? '#60a5fa' : (w.status === 'DRAINING' ? '#fde047' : '#f87171'))
                      }}>
                        {w.status}
                      </span>
                    </td>
                    <td style={{ padding: '12px 16px', color: '#94a3b8' }}>
                      {Array.isArray(w.capabilities) ? w.capabilities.join(', ') : '-'}
                    </td>
                    <td style={{ padding: '12px 16px', color: '#cbd5e1', fontFamily: 'monospace' }}>
                      {w.current_task_id ? `${w.current_task_id.slice(0, 8)}...` : '-'}
                    </td>
                    <td style={{ padding: '12px 16px', color: '#94a3b8' }}>
                      {w.last_heartbeat ? new Date(w.last_heartbeat).toLocaleTimeString() : '-'}
                    </td>
                    <td style={{ padding: '12px 16px', textAlign: 'right' }}>
                      {w.status !== 'DRAINING' && (
                        <button
                          onClick={() => handleDrainWorker(w.id)}
                          style={{ background: '#854d0e', border: 'none', color: '#fff', padding: '4px 10px', borderRadius: '4px', fontSize: '0.75rem', marginRight: '8px', cursor: 'pointer' }}
                        >
                          Drain
                        </button>
                      )}
                      <button
                        onClick={() => handleDeregisterWorker(w.id)}
                        style={{ background: '#991b1b', border: 'none', color: '#fff', padding: '4px 10px', borderRadius: '4px', fontSize: '0.75rem', cursor: 'pointer' }}
                      >
                        Remove
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {/* Tab: Queues & DLQ */}
      {activeTab === 'queues' && (
        <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', overflow: 'hidden' }}>
          <div style={{ padding: '16px 20px', borderBottom: '1px solid #1e293b', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <h3 style={{ fontSize: '1.1rem', fontWeight: '600', color: '#fff' }}>Dead-Letter Queue (DLQ)</h3>
            <span style={{ fontSize: '0.8rem', color: '#94a3b8' }}>Selective Retries: Permanent & Policy Failures Routed Immediately</span>
          </div>

          {dlqTasks.length === 0 ? (
            <div style={{ padding: '40px', textAlign: 'center', color: '#4ade80' }}>
              <CheckCircle2 size={32} style={{ margin: '0 auto 12px' }} />
              Dead-letter queue is completely empty. No tasks currently failing!
            </div>
          ) : (
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.875rem' }}>
              <thead>
                <tr style={{ background: '#0f172a', color: '#94a3b8', borderBottom: '1px solid #1e293b' }}>
                  <th style={{ padding: '12px 16px' }}>DLQ ID</th>
                  <th style={{ padding: '12px 16px' }}>Task Type</th>
                  <th style={{ padding: '12px 16px' }}>Error Type</th>
                  <th style={{ padding: '12px 16px' }}>Attempts</th>
                  <th style={{ padding: '12px 16px' }}>Reason / Error</th>
                  <th style={{ padding: '12px 16px', textAlign: 'right' }}>Action</th>
                </tr>
              </thead>
              <tbody>
                {dlqTasks.map(t => (
                  <tr key={t.id} style={{ borderBottom: '1px solid #1e293b' }}>
                    <td style={{ padding: '12px 16px', fontFamily: 'monospace', color: '#f87171' }}>{t.id.slice(0, 10)}...</td>
                    <td style={{ padding: '12px 16px', color: '#fff' }}>{t.task_type || 'GENERAL'}</td>
                    <td style={{ padding: '12px 16px' }}>
                      <span style={{
                        padding: '2px 8px',
                        borderRadius: '4px',
                        fontSize: '0.75rem',
                        fontWeight: '600',
                        background: t.error_type === 'POLICY_BLOCKED' ? '#7f1d1d' : '#374151',
                        color: t.error_type === 'POLICY_BLOCKED' ? '#fca5a5' : '#e5e7eb'
                      }}>
                        {t.error_type || 'PERMANENT'}
                      </span>
                    </td>
                    <td style={{ padding: '12px 16px', color: '#cbd5e1' }}>{t.attempts}</td>
                    <td style={{ padding: '12px 16px', color: '#94a3b8', maxWidth: '350px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {t.last_error || t.failure_reason}
                    </td>
                    <td style={{ padding: '12px 16px', textAlign: 'right' }}>
                      <button
                        onClick={() => handleRequeueDlq(t.id)}
                        disabled={t.error_type === 'POLICY_BLOCKED'}
                        title={t.error_type === 'POLICY_BLOCKED' ? 'Cannot requeue: Task was blocked by security policy.' : 'Requeue task'}
                        style={{
                          background: t.error_type === 'POLICY_BLOCKED' ? '#374151' : '#2563eb',
                          color: '#fff',
                          border: 'none',
                          padding: '4px 10px',
                          borderRadius: '4px',
                          fontSize: '0.75rem',
                          cursor: t.error_type === 'POLICY_BLOCKED' ? 'not-allowed' : 'pointer'
                        }}
                      >
                        <RotateCcw size={12} style={{ display: 'inline', marginRight: '4px' }} />
                        Requeue
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {/* Tab: Health */}
      {activeTab === 'health' && (
        <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '24px' }}>
          <h3 style={{ fontSize: '1.1rem', fontWeight: '600', color: '#fff', marginBottom: '16px' }}>Dependency Diagnostic Probes</h3>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px' }}>
            {healthData?.dependencies && Object.entries(healthData.dependencies).map(([k, v]) => (
              <div key={k} style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '6px', padding: '16px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div>
                  <div style={{ fontWeight: '600', textTransform: 'capitalize', color: '#fff' }}>{k.replace('_', ' ')}</div>
                  <div style={{ fontSize: '0.8rem', color: '#64748b' }}>Critical: {v.critical ? 'Yes (Blocker)' : 'No (Degraded Mode)'}</div>
                </div>
                <span style={{
                  padding: '4px 12px',
                  borderRadius: '4px',
                  fontSize: '0.8rem',
                  fontWeight: '600',
                  background: v.status === 'HEALTHY' ? '#064e3b' : (v.status === 'DEGRADED' ? '#78350f' : '#7f1d1d'),
                  color: v.status === 'HEALTHY' ? '#34d399' : (v.status === 'DEGRADED' ? '#fde047' : '#f87171')
                }}>
                  {v.status}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab: Incidents */}
      {activeTab === 'incidents' && (
        <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', overflow: 'hidden' }}>
          <div style={{ padding: '16px 20px', borderBottom: '1px solid #1e293b', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <h3 style={{ fontSize: '1.1rem', fontWeight: '600', color: '#fff' }}>Security Incidents & Violations</h3>
            <span style={{ fontSize: '0.8rem', color: '#94a3b8' }}>Operational Telemetry: Scope Violations, Abuse, Worker Failures</span>
          </div>

          {incidents.length === 0 ? (
            <div style={{ padding: '40px', textAlign: 'center', color: '#4ade80' }}>
              <CheckCircle2 size={32} style={{ margin: '0 auto 12px' }} />
              No security incidents recorded. All operations nominal.
            </div>
          ) : (
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.875rem' }}>
              <thead>
                <tr style={{ background: '#0f172a', color: '#94a3b8', borderBottom: '1px solid #1e293b' }}>
                  <th style={{ padding: '12px 16px' }}>Incident ID</th>
                  <th style={{ padding: '12px 16px' }}>Type</th>
                  <th style={{ padding: '12px 16px' }}>Severity</th>
                  <th style={{ padding: '12px 16px' }}>Status</th>
                  <th style={{ padding: '12px 16px' }}>Reported At</th>
                  <th style={{ padding: '12px 16px', textAlign: 'right' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {incidents.map(inc => (
                  <tr key={inc.id} style={{ borderBottom: '1px solid #1e293b' }}>
                    <td style={{ padding: '12px 16px', fontFamily: 'monospace', color: '#f87171' }}>{inc.id.slice(0, 10)}...</td>
                    <td style={{ padding: '12px 16px', color: '#fff', fontWeight: '500' }}>{inc.incident_type}</td>
                    <td style={{ padding: '12px 16px' }}>
                      <span style={{
                        padding: '2px 8px',
                        borderRadius: '4px',
                        fontSize: '0.75rem',
                        fontWeight: '600',
                        background: inc.severity === 'CRITICAL' ? '#7f1d1d' : (inc.severity === 'HIGH' ? '#831843' : '#78350f'),
                        color: inc.severity === 'CRITICAL' ? '#fca5a5' : (inc.severity === 'HIGH' ? '#f472b6' : '#fde047')
                      }}>
                        {inc.severity}
                      </span>
                    </td>
                    <td style={{ padding: '12px 16px', color: inc.status === 'OPEN' ? '#fb923c' : '#4ade80' }}>{inc.status}</td>
                    <td style={{ padding: '12px 16px', color: '#94a3b8' }}>{new Date(inc.reported_at).toLocaleString()}</td>
                    <td style={{ padding: '12px 16px', textAlign: 'right' }}>
                      {inc.status === 'OPEN' && (
                        <button
                          onClick={() => handleResolveIncident(inc.id)}
                          style={{ background: '#059669', color: '#fff', border: 'none', padding: '4px 10px', borderRadius: '4px', fontSize: '0.75rem', cursor: 'pointer' }}
                        >
                          Resolve
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {/* Tab: Search */}
      {activeTab === 'search' && (
        <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '24px' }}>
          <h3 style={{ fontSize: '1.1rem', fontWeight: '600', color: '#fff', marginBottom: '16px' }}>Secure Unified Cross-Entity Search</h3>

          <form onSubmit={handleExecuteSearch} style={{ display: 'flex', gap: '12px', marginBottom: '24px' }}>
            <input
              type="text"
              placeholder="Search findings, assets, hosts, and vulnerabilities..."
              value={searchQuery}
              onChange={e => setSearchQuery(e.target.value)}
              style={{ flex: 1, padding: '10px 14px', background: '#0f172a', border: '1px solid #334155', borderRadius: '6px', color: '#fff', fontSize: '0.9rem' }}
            />
            <button
              type="submit"
              disabled={searchLoading}
              style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '10px 20px', background: '#2563eb', color: '#fff', border: 'none', borderRadius: '6px', cursor: 'pointer', fontWeight: '600' }}
            >
              <Search size={16} />
              {searchLoading ? 'Searching...' : 'Search'}
            </button>
          </form>

          {searchResults.length > 0 && (
            <div style={{ border: '1px solid #1e293b', borderRadius: '6px', overflow: 'hidden' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.875rem' }}>
                <thead>
                  <tr style={{ background: '#0f172a', color: '#94a3b8', borderBottom: '1px solid #1e293b' }}>
                    <th style={{ padding: '12px 16px' }}>Type</th>
                    <th style={{ padding: '12px 16px' }}>Title / Name</th>
                    <th style={{ padding: '12px 16px' }}>Category</th>
                    <th style={{ padding: '12px 16px' }}>Severity</th>
                    <th style={{ padding: '12px 16px' }}>Target</th>
                  </tr>
                </thead>
                <tbody>
                  {searchResults.map((r, idx) => (
                    <tr key={idx} style={{ borderBottom: '1px solid #1e293b' }}>
                      <td style={{ padding: '12px 16px', color: '#38bdf8' }}>{r.entity_type}</td>
                      <td style={{ padding: '12px 16px', color: '#fff', fontWeight: '500' }}>{r.title || r.name}</td>
                      <td style={{ padding: '12px 16px', color: '#94a3b8' }}>{r.category || '-'}</td>
                      <td style={{ padding: '12px 16px', color: '#f87171' }}>{r.severity || '-'}</td>
                      <td style={{ padding: '12px 16px', color: '#cbd5e1', fontFamily: 'monospace' }}>{r.target || '-'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
