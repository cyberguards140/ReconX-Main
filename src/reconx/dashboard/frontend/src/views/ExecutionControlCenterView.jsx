import React, { useState, useEffect } from 'react';
import {
  Activity,
  Play,
  Pause,
  RotateCcw,
  XCircle,
  Shield,
  Server,
  Layers,
  AlertTriangle,
  Clock,
  Cpu,
  Database,
  CheckCircle2,
  Filter,
  RefreshCw,
} from 'lucide-react';

function Badge({ children, variant = 'neutral' }) {
  const styles = {
    neutral: { background: 'rgba(255, 255, 255, 0.08)', color: '#94a3b8' },
    success: { background: 'rgba(16, 185, 129, 0.15)', color: '#10b981' },
    warning: { background: 'rgba(234, 179, 8, 0.15)', color: '#eab308' },
    error: { background: 'rgba(239, 68, 68, 0.15)', color: '#ef4444' },
    info: { background: 'rgba(59, 130, 246, 0.15)', color: '#3b82f6' },
    purple: { background: 'rgba(168, 85, 247, 0.15)', color: '#c084fc' },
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

export default function ExecutionControlCenterView({ activeProject }) {
  const [activeTab, setActiveTab] = useState('overview');
  const [loading, setLoading] = useState(false);
  const [selectedWorkload, setSelectedWorkload] = useState(null);

  // Metrics State
  const [metrics, setMetrics] = useState({
    workloads_total: 142,
    workloads_active: 6,
    workloads_queued: 12,
    workloads_completed: 118,
    workloads_failed: 4,
    workloads_cancelled: 2,
    workers_total: 8,
    workers_ready: 5,
    workers_busy: 3,
    workers_unhealthy: 0,
    fencing_violations_prevented: 14,
    dead_letter_count: 2,
  });

  // Workloads State
  const [workloads, setWorkloads] = useState([
    {
      id: 'wkl_auth_matrix',
      workload_type: 'RESEARCH',
      priority: 'CRITICAL',
      status: 'RUNNING',
      resource_class: 'RESEARCH',
      fencing_token: 4,
      attempts: '1/3',
      worker: 'worker-node-01',
      target: 'api.internal.target.corp',
      created_at: '10 mins ago',
    },
    {
      id: 'wkl_diff_fuzz',
      workload_type: 'EXPERIMENT',
      priority: 'HIGH',
      status: 'RUNNING',
      resource_class: 'STANDARD',
      fencing_token: 2,
      attempts: '1/3',
      worker: 'worker-node-03',
      target: 'payment.target.corp',
      created_at: '25 mins ago',
    },
    {
      id: 'wkl_recon_dns',
      workload_type: 'RECON',
      priority: 'NORMAL',
      status: 'QUEUED',
      resource_class: 'LIGHT',
      fencing_token: 1,
      attempts: '0/3',
      worker: 'Pending assignment',
      target: '*.target.corp',
      created_at: '4 mins ago',
    },
    {
      id: 'wkl_api_spec',
      workload_type: 'DISCOVERY',
      priority: 'NORMAL',
      status: 'PAUSED',
      resource_class: 'STANDARD',
      fencing_token: 3,
      attempts: '1/3',
      worker: 'worker-node-02',
      target: 'graphql.target.corp',
      created_at: '1 hour ago',
    },
    {
      id: 'wkl_retest_992',
      workload_type: 'VALIDATION',
      priority: 'HIGH',
      status: 'COMPLETED',
      resource_class: 'STANDARD',
      fencing_token: 1,
      attempts: '1/3',
      worker: 'worker-node-04',
      target: 'auth.target.corp/v1/oauth',
      created_at: '2 hours ago',
    },
  ]);

  // Workers Fleet State
  const [workers, setWorkers] = useState([
    {
      id: 'worker-node-01',
      hostname: 'exec-prod-us-east-1a',
      version: '1.28.0',
      status: 'BUSY',
      health: 'HEALTHY',
      active_jobs: 1,
      cpu_usage: '42%',
      memory_usage: '1.2 GB',
      capabilities: ['RESEARCH', 'SCAN', 'EXPERIMENT'],
      heartbeat: '3s ago',
    },
    {
      id: 'worker-node-02',
      hostname: 'exec-prod-us-east-1b',
      version: '1.28.0',
      status: 'READY',
      health: 'HEALTHY',
      active_jobs: 0,
      cpu_usage: '12%',
      memory_usage: '840 MB',
      capabilities: ['ALL'],
      heartbeat: '1s ago',
    },
    {
      id: 'worker-node-03',
      hostname: 'exec-prod-us-west-2a',
      version: '1.28.0',
      status: 'BUSY',
      health: 'HEALTHY',
      active_jobs: 1,
      cpu_usage: '68%',
      memory_usage: '2.1 GB',
      capabilities: ['EXPERIMENT', 'VALIDATION'],
      heartbeat: '4s ago',
    },
    {
      id: 'worker-node-04',
      hostname: 'exec-prod-eu-west-1a',
      version: '1.28.0',
      status: 'DRAINING',
      health: 'HEALTHY',
      active_jobs: 0,
      cpu_usage: '5%',
      memory_usage: '512 MB',
      capabilities: ['RECON', 'DISCOVERY'],
      heartbeat: '2s ago',
    },
  ]);

  // Dead Letter Queue State
  const [deadLetters, setDeadLetters] = useState([
    {
      id: 'dlq_984a1',
      workload_id: 'wkl_ssrf_active',
      error_type: 'POLICY_DENIAL',
      attempts: 1,
      last_error: 'Disallowed IP range (127.0.0.1/8) in SSRF validation plan. Blocked by policy.',
      created_at: '45 mins ago',
      status: 'DEAD',
    },
    {
      id: 'dlq_772b2',
      workload_id: 'wkl_legacy_ldap',
      error_type: 'AUTHORIZATION_FAILURE',
      attempts: 1,
      last_error: 'Customer OAuth token expired during batch introspection. Permanent 401.',
      created_at: '3 hours ago',
      status: 'DEAD',
    },
  ]);

  const handlePause = (id) => {
    setWorkloads(prev =>
      prev.map(w => w.id === id ? { ...w, status: 'PAUSED' } : w)
    );
  };

  const handleResume = (id) => {
    setWorkloads(prev =>
      prev.map(w => w.id === id ? { ...w, status: 'RUNNING' } : w)
    );
  };

  const handleCancel = (id) => {
    setWorkloads(prev =>
      prev.map(w => w.id === id ? { ...w, status: 'CANCELLED' } : w)
    );
  };

  const handleDrain = (id) => {
    setWorkers(prev =>
      prev.map(w => w.id === id ? { ...w, status: 'DRAINING' } : w)
    );
  };

  const handleQuarantine = (id) => {
    setWorkers(prev =>
      prev.map(w => w.id === id ? { ...w, status: 'QUARANTINED', health: 'UNHEALTHY' } : w)
    );
  };

  return (
    <div style={{ padding: '24px', maxWidth: '1400px', margin: '0 auto', color: '#e2e8f0' }}>
      {/* Top Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Activity size={28} color="#38bdf8" />
            <h1 style={{ fontSize: '1.6rem', fontWeight: 700, margin: 0 }}>Execution Control Center</h1>
          </div>
          <p style={{ color: '#94a3b8', margin: '4px 0 0', fontSize: '0.9rem' }}>
            Production distributed control plane: scheduling, monotonic fencing, worker leases, and crash recovery.
          </p>
        </div>
        <div style={{ display: 'flex', gap: '10px' }}>
          <button className="btn btn-secondary" style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <RefreshCw size={14} /> Refresh Cluster
          </button>
        </div>
      </div>

      {/* Primary Navigation Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid rgba(255, 255, 255, 0.1)', marginBottom: '24px' }}>
        {[
          { id: 'overview', label: 'Overview & Telemetry', icon: Activity },
          { id: 'workloads', label: `Workloads (${workloads.length})`, icon: Layers },
          { id: 'workers', label: `Worker Fleet (${workers.length})`, icon: Server },
          { id: 'dead_letter', label: `Dead-Letter Queue (${deadLetters.length})`, icon: AlertTriangle },
          { id: 'quotas', label: 'Quotas & Schedules', icon: Database },
        ].map(tab => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              style={{
                background: 'transparent',
                border: 'none',
                borderBottom: isActive ? '2px solid #38bdf8' : '2px solid transparent',
                color: isActive ? '#38bdf8' : '#94a3b8',
                padding: '10px 16px',
                cursor: 'pointer',
                fontWeight: isActive ? 600 : 500,
                fontSize: '0.9rem',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
              }}
            >
              <Icon size={16} /> {tab.label}
            </button>
          );
        })}
      </div>

      {/* TAB 1: OVERVIEW */}
      {activeTab === 'overview' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
          {/* Top KPI Cards */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px' }}>
            <div className="glass-panel" style={{ padding: '18px', borderRadius: '10px' }}>
              <div style={{ color: '#94a3b8', fontSize: '0.8rem', fontWeight: 600 }}>ACTIVE WORKLOADS</div>
              <div style={{ fontSize: '1.8rem', fontWeight: 700, color: '#38bdf8', marginTop: '4px' }}>
                {metrics.workloads_active}
              </div>
              <div style={{ fontSize: '0.75rem', color: '#64748b', marginTop: '4px' }}>
                {metrics.workloads_queued} queued | {metrics.workloads_completed} completed
              </div>
            </div>

            <div className="glass-panel" style={{ padding: '18px', borderRadius: '10px' }}>
              <div style={{ color: '#94a3b8', fontSize: '0.8rem', fontWeight: 600 }}>WORKER FLEET</div>
              <div style={{ fontSize: '1.8rem', fontWeight: 700, color: '#10b981', marginTop: '4px' }}>
                {metrics.workers_ready} / {metrics.workers_total}
              </div>
              <div style={{ fontSize: '0.75rem', color: '#64748b', marginTop: '4px' }}>
                {metrics.workers_busy} busy executing | 0 degraded
              </div>
            </div>

            <div className="glass-panel" style={{ padding: '18px', borderRadius: '10px' }}>
              <div style={{ color: '#94a3b8', fontSize: '0.8rem', fontWeight: 600 }}>FENCING VIOLATIONS PREVENTED</div>
              <div style={{ fontSize: '1.8rem', fontWeight: 700, color: '#c084fc', marginTop: '4px' }}>
                {metrics.fencing_violations_prevented}
              </div>
              <div style={{ fontSize: '0.75rem', color: '#64748b', marginTop: '4px' }}>
                Zero split-brain commits allowed
              </div>
            </div>

            <div className="glass-panel" style={{ padding: '18px', borderRadius: '10px' }}>
              <div style={{ color: '#94a3b8', fontSize: '0.8rem', fontWeight: 600 }}>DEAD-LETTER TRIAGE</div>
              <div style={{ fontSize: '1.8rem', fontWeight: 700, color: '#ef4444', marginTop: '4px' }}>
                {metrics.dead_letter_count}
              </div>
              <div style={{ fontSize: '0.75rem', color: '#64748b', marginTop: '4px' }}>
                Non-retryable policy or auth errors
              </div>
            </div>
          </div>

          {/* Architecture Verification Banner */}
          <div className="glass-panel" style={{ padding: '20px', borderRadius: '10px', borderLeft: '4px solid #38bdf8' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <Shield size={20} color="#38bdf8" />
              <h3 style={{ margin: 0, fontSize: '1rem', fontWeight: 600 }}>One Authoritative Control Plane</h3>
            </div>
            <p style={{ margin: '8px 0 0', fontSize: '0.85rem', color: '#cbd5e1', lineHeight: '1.5' }}>
              All 15 workload types (Recon, Discovery, Scan, Research, Experiment, Validation, Retest, Campaign, Agent, Plugin, Integration, Report, Import, Export) execute through this unified scheduler. Workers never decide scope, policy, or budgets.
            </p>
          </div>
        </div>
      )}

      {/* TAB 2: WORKLOADS */}
      {activeTab === 'workloads' && (
        <div className="glass-panel" style={{ padding: '20px', borderRadius: '10px' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.85rem' }}>
            <thead>
              <tr style={{ borderBottom: '1px solid rgba(255, 255, 255, 0.1)', color: '#94a3b8' }}>
                <th style={{ padding: '10px 12px' }}>WORKLOAD ID</th>
                <th style={{ padding: '10px 12px' }}>TYPE</th>
                <th style={{ padding: '10px 12px' }}>TARGET</th>
                <th style={{ padding: '10px 12px' }}>PRIORITY</th>
                <th style={{ padding: '10px 12px' }}>STATUS</th>
                <th style={{ padding: '10px 12px' }}>FENCING TOKEN</th>
                <th style={{ padding: '10px 12px' }}>WORKER</th>
                <th style={{ padding: '10px 12px', textAlign: 'right' }}>ACTIONS</th>
              </tr>
            </thead>
            <tbody>
              {workloads.map(w => (
                <tr key={w.id} style={{ borderBottom: '1px solid rgba(255, 255, 255, 0.05)' }}>
                  <td style={{ padding: '12px', fontFamily: 'monospace', color: '#38bdf8' }}>{w.id}</td>
                  <td style={{ padding: '12px' }}>
                    <Badge variant="info">{w.workload_type}</Badge>
                  </td>
                  <td style={{ padding: '12px', color: '#cbd5e1' }}>{w.target}</td>
                  <td style={{ padding: '12px' }}>
                    <Badge variant={w.priority === 'CRITICAL' ? 'error' : (w.priority === 'HIGH' ? 'warning' : 'neutral')}>
                      {w.priority}
                    </Badge>
                  </td>
                  <td style={{ padding: '12px' }}>
                    <Badge variant={w.status === 'RUNNING' ? 'success' : (w.status === 'PAUSED' ? 'warning' : (w.status === 'COMPLETED' ? 'neutral' : 'info'))}>
                      {w.status}
                    </Badge>
                  </td>
                  <td style={{ padding: '12px', fontFamily: 'monospace' }}>#{w.fencing_token}</td>
                  <td style={{ padding: '12px', color: '#94a3b8' }}>{w.worker}</td>
                  <td style={{ padding: '12px', textAlign: 'right' }}>
                    <div style={{ display: 'flex', gap: '6px', justifyContent: 'flex-end' }}>
                      {w.status === 'RUNNING' && (
                        <button
                          onClick={() => handlePause(w.id)}
                          style={{ background: 'rgba(234, 179, 8, 0.15)', border: 'none', color: '#eab308', padding: '4px 8px', borderRadius: '4px', cursor: 'pointer', fontSize: '0.75rem' }}
                        >
                          Pause
                        </button>
                      )}
                      {w.status === 'PAUSED' && (
                        <button
                          onClick={() => handleResume(w.id)}
                          style={{ background: 'rgba(16, 185, 129, 0.15)', border: 'none', color: '#10b981', padding: '4px 8px', borderRadius: '4px', cursor: 'pointer', fontSize: '0.75rem' }}
                        >
                          Resume
                        </button>
                      )}
                      {w.status !== 'CANCELLED' && w.status !== 'COMPLETED' && (
                        <button
                          onClick={() => handleCancel(w.id)}
                          style={{ background: 'rgba(239, 68, 68, 0.15)', border: 'none', color: '#ef4444', padding: '4px 8px', borderRadius: '4px', cursor: 'pointer', fontSize: '0.75rem' }}
                        >
                          Cancel
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* TAB 3: WORKER FLEET */}
      {activeTab === 'workers' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px' }}>
          {workers.map(w => (
            <div key={w.id} className="glass-panel" style={{ padding: '20px', borderRadius: '10px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <Server size={18} color="#38bdf8" />
                  <span style={{ fontWeight: 600, fontSize: '0.95rem' }}>{w.id}</span>
                </div>
                <Badge variant={w.status === 'READY' ? 'success' : (w.status === 'BUSY' ? 'info' : 'warning')}>
                  {w.status}
                </Badge>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '10px', fontSize: '0.8rem', marginBottom: '16px' }}>
                <div>
                  <div style={{ color: '#64748b' }}>CPU</div>
                  <div style={{ fontWeight: 600, color: '#cbd5e1' }}>{w.cpu_usage}</div>
                </div>
                <div>
                  <div style={{ color: '#64748b' }}>Memory</div>
                  <div style={{ fontWeight: 600, color: '#cbd5e1' }}>{w.memory_usage}</div>
                </div>
                <div>
                  <div style={{ color: '#64748b' }}>Heartbeat</div>
                  <div style={{ fontWeight: 600, color: '#cbd5e1' }}>{w.heartbeat}</div>
                </div>
              </div>

              <div style={{ marginBottom: '16px' }}>
                <div style={{ color: '#64748b', fontSize: '0.75rem', marginBottom: '6px' }}>CAPABILITIES</div>
                <div style={{ display: 'flex', gap: '4px', flexWrap: 'wrap' }}>
                  {w.capabilities.map(cap => (
                    <Badge key={cap} variant="neutral">{cap}</Badge>
                  ))}
                </div>
              </div>

              <div style={{ display: 'flex', gap: '8px', justifyContent: 'flex-end', borderTop: '1px solid rgba(255, 255, 255, 0.05)', paddingTop: '12px' }}>
                <button
                  onClick={() => handleDrain(w.id)}
                  className="btn btn-secondary"
                  style={{ fontSize: '0.75rem', padding: '4px 10px' }}
                >
                  Drain Worker
                </button>
                <button
                  onClick={() => handleQuarantine(w.id)}
                  style={{ background: 'rgba(239, 68, 68, 0.15)', border: '1px solid rgba(239, 68, 68, 0.3)', color: '#ef4444', fontSize: '0.75rem', padding: '4px 10px', borderRadius: '4px', cursor: 'pointer' }}
                >
                  Quarantine
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* TAB 4: DEAD-LETTER QUEUE */}
      {activeTab === 'dead_letter' && (
        <div className="glass-panel" style={{ padding: '20px', borderRadius: '10px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <h3 style={{ margin: 0, fontSize: '1rem', fontWeight: 600 }}>Exhausted & Fatal Workloads</h3>
            <span style={{ fontSize: '0.8rem', color: '#94a3b8' }}>Requires operator re-validation before retry</span>
          </div>

          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.85rem' }}>
            <thead>
              <tr style={{ borderBottom: '1px solid rgba(255, 255, 255, 0.1)', color: '#94a3b8' }}>
                <th style={{ padding: '10px 12px' }}>DLQ ID</th>
                <th style={{ padding: '10px 12px' }}>WORKLOAD ID</th>
                <th style={{ padding: '10px 12px' }}>ERROR CATEGORY</th>
                <th style={{ padding: '10px 12px' }}>DETAILS</th>
                <th style={{ padding: '10px 12px' }}>TIMESTAMP</th>
                <th style={{ padding: '10px 12px', textAlign: 'right' }}>ACTIONS</th>
              </tr>
            </thead>
            <tbody>
              {deadLetters.map(dl => (
                <tr key={dl.id} style={{ borderBottom: '1px solid rgba(255, 255, 255, 0.05)' }}>
                  <td style={{ padding: '12px', fontFamily: 'monospace', color: '#ef4444' }}>{dl.id}</td>
                  <td style={{ padding: '12px', fontFamily: 'monospace', color: '#cbd5e1' }}>{dl.workload_id}</td>
                  <td style={{ padding: '12px' }}>
                    <Badge variant="error">{dl.error_type}</Badge>
                  </td>
                  <td style={{ padding: '12px', color: '#94a3b8', maxWidth: '380px' }}>{dl.last_error}</td>
                  <td style={{ padding: '12px', color: '#64748b' }}>{dl.created_at}</td>
                  <td style={{ padding: '12px', textAlign: 'right' }}>
                    <button
                      className="btn btn-secondary"
                      style={{ fontSize: '0.75rem', padding: '4px 8px' }}
                    >
                      Revalidate & Retry
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* TAB 5: QUOTAS & SCHEDULES */}
      {activeTab === 'quotas' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '20px' }}>
          <div className="glass-panel" style={{ padding: '20px', borderRadius: '10px' }}>
            <h3 style={{ margin: '0 0 16px', fontSize: '1rem', fontWeight: 600 }}>Hierarchical Concurrency Quotas</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '14px', fontSize: '0.85rem' }}>
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                  <span>Global Concurrency</span>
                  <span style={{ fontWeight: 600 }}>6 / 100 slots</span>
                </div>
                <div style={{ width: '100%', height: '6px', background: 'rgba(255, 255, 255, 0.08)', borderRadius: '3px', overflow: 'hidden' }}>
                  <div style={{ width: '6%', height: '100%', background: '#38bdf8' }} />
                </div>
              </div>

              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                  <span>Project Concurrency ({activeProject?.name || 'Default Project'})</span>
                  <span style={{ fontWeight: 600 }}>3 / 20 slots</span>
                </div>
                <div style={{ width: '100%', height: '6px', background: 'rgba(255, 255, 255, 0.08)', borderRadius: '3px', overflow: 'hidden' }}>
                  <div style={{ width: '15%', height: '100%', background: '#10b981' }} />
                </div>
              </div>

              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                  <span>Target Rate Limiting (Single Target Concurrency)</span>
                  <span style={{ fontWeight: 600 }}>Max 3 concurrent</span>
                </div>
                <div style={{ width: '100%', height: '6px', background: 'rgba(255, 255, 255, 0.08)', borderRadius: '3px', overflow: 'hidden' }}>
                  <div style={{ width: '30%', height: '100%', background: '#c084fc' }} />
                </div>
              </div>
            </div>
          </div>

          <div className="glass-panel" style={{ padding: '20px', borderRadius: '10px' }}>
            <h3 style={{ margin: '0 0 16px', fontSize: '1rem', fontWeight: 600 }}>Automated Recurring Schedules</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', fontSize: '0.85rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', padding: '10px', background: 'rgba(255, 255, 255, 0.03)', borderRadius: '6px' }}>
                <div>
                  <div style={{ fontWeight: 600 }}>Daily Attack Surface Differential</div>
                  <div style={{ color: '#64748b', fontSize: '0.75rem' }}>0 2 * * * (02:00 UTC)</div>
                </div>
                <Badge variant="success">Active</Badge>
              </div>

              <div style={{ display: 'flex', justifyContent: 'space-between', padding: '10px', background: 'rgba(255, 255, 255, 0.03)', borderRadius: '6px' }}>
                <div>
                  <div style={{ fontWeight: 600 }}>Weekly Regression Assurance Retest</div>
                  <div style={{ color: '#64748b', fontSize: '0.75rem' }}>0 4 * * 0 (Sun 04:00 UTC)</div>
                </div>
                <Badge variant="success">Active</Badge>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
