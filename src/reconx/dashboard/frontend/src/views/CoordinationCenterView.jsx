import React, { useState, useEffect, useMemo } from 'react';
import {
  Network,
  Users,
  CheckCircle2,
  AlertTriangle,
  Clock,
  RefreshCw,
  Layers,
  Shield,
  Activity,
  ArrowRight,
  Check,
  X,
  Zap,
  GitCompare,
  FileText,
  AlertCircle,
  Play,
  Pause,
  Square,
  BarChart2,
  Cpu,
  Target,
  ChevronRight,
  UserCheck,
  Send,
  MessageSquare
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
  return (
    <span style={{
      display: 'inline-flex',
      alignItems: 'center',
      gap: '4px',
      padding: '2px 8px',
      borderRadius: '4px',
      fontSize: '11px',
      fontWeight: 600,
      textTransform: 'uppercase',
      letterSpacing: '0.04em',
      ...(styles[variant] || styles.neutral)
    }}>
      {children}
    </span>
  );
}

export default function CoordinationCenterView({ activeProject }) {
  const [activeTab, setActiveTab] = useState('sessions');
  const [loading, setLoading] = useState(false);
  const [sessions, setSessions] = useState([]);
  const [selectedSessionId, setSelectedSessionId] = useState(null);
  const [workItems, setWorkItems] = useState([]);
  const [participants, setParticipants] = useState([]);
  const [conflicts, setConflicts] = useState([]);
  const [handoffs, setHandoffs] = useState([]);
  const [healthData, setHealthData] = useState(null);
  const [metrics, setMetrics] = useState({
    total_sessions: 0,
    active_sessions: 0,
    total_work_items: 0,
    completed_work_items: 0,
    active_participants: 0,
    total_conflicts_resolved: 0,
    total_handoffs_completed: 0,
    deduplication_rate: 0,
    system_coordination_status: 'OPERATIONAL'
  });

  const loadMetrics = async () => {
    try {
      const res = await apiFetch('/api/v1/coordination/metrics');
      if (res) setMetrics(res);
    } catch (e) {
      console.error('Failed to load coordination metrics', e);
    }
  };

  const loadSessions = async () => {
    setLoading(true);
    try {
      const res = await apiFetch('/api/v1/coordination/sessions');
      if (Array.isArray(res)) {
        setSessions(res);
        if (res.length > 0 && !selectedSessionId) {
          setSelectedSessionId(res[0].session_id);
        }
      }
    } catch (e) {
      console.error('Failed to load coordination sessions', e);
    } finally {
      setLoading(false);
    }
  };

  const loadSessionDetails = async (sessionId) => {
    if (!sessionId) return;
    try {
      const [itemsRes, partsRes, confsRes, handsRes, hlthRes] = await Promise.all([
        apiFetch(`/api/v1/coordination/sessions/${sessionId}/work-items`),
        apiFetch(`/api/v1/coordination/sessions/${sessionId}/participants`),
        apiFetch(`/api/v1/coordination/sessions/${sessionId}/conflicts`),
        apiFetch(`/api/v1/coordination/sessions/${sessionId}/handoffs`),
        apiFetch(`/api/v1/coordination/sessions/${sessionId}/health`).catch(() => null)
      ]);
      if (Array.isArray(itemsRes)) setWorkItems(itemsRes);
      if (Array.isArray(partsRes)) setParticipants(partsRes);
      if (Array.isArray(confsRes)) setConflicts(confsRes);
      if (Array.isArray(handsRes)) setHandoffs(handsRes);
      if (hlthRes) setHealthData(hlthRes);
    } catch (e) {
      console.error('Failed to load session details', e);
    }
  };

  useEffect(() => {
    loadMetrics();
    loadSessions();
  }, [activeProject]);

  useEffect(() => {
    if (selectedSessionId) {
      loadSessionDetails(selectedSessionId);
    }
  }, [selectedSessionId]);

  const handleActivateSession = async (sessionId) => {
    try {
      await apiFetch(`/api/v1/coordination/sessions/${sessionId}/activate`, { method: 'POST' });
      loadSessions();
      loadMetrics();
    } catch (e) {
      console.error('Failed to activate session', e);
    }
  };

  const handlePauseSession = async (sessionId) => {
    try {
      await apiFetch(`/api/v1/coordination/sessions/${sessionId}/pause`, { method: 'POST' });
      loadSessions();
      loadMetrics();
    } catch (e) {
      console.error('Failed to pause session', e);
    }
  };

  const handleAbortSession = async (sessionId) => {
    try {
      await apiFetch(`/api/v1/coordination/sessions/${sessionId}/abort`, { method: 'POST' });
      loadSessions();
      loadMetrics();
    } catch (e) {
      console.error('Failed to abort session', e);
    }
  };

  const handleResolveConflict = async (conflictId, strategy) => {
    try {
      await apiFetch(`/api/v1/coordination/conflicts/${conflictId}/resolve`, {
        method: 'POST',
        body: JSON.stringify({ resolution_strategy: strategy, resolved_by: 'analyst_ui' })
      });
      if (selectedSessionId) loadSessionDetails(selectedSessionId);
      loadMetrics();
    } catch (e) {
      console.error('Failed to resolve conflict', e);
    }
  };

  return (
    <div style={{ padding: '24px', background: '#0a0d14', color: '#f8fafc', minHeight: '100vh' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <div>
          <h1 style={{ fontSize: '24px', fontWeight: 700, margin: 0, display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Network color="#38bdf8" size={28} />
            Unified Security Coordination Center
          </h1>
          <p style={{ margin: '4px 0 0 0', color: '#94a3b8', fontSize: '13px' }}>
            Multi-Agent Collaboration, Governed Collective Workflows & Zero-Authority-Inheritance Handoffs (Phase 41)
          </p>
        </div>
        <div style={{ display: 'flex', gap: '12px' }}>
          <button
            onClick={() => { loadMetrics(); loadSessions(); if (selectedSessionId) loadSessionDetails(selectedSessionId); }}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '8px 14px',
              background: '#1e293b',
              border: '1px solid #334155',
              borderRadius: '6px',
              color: '#f8fafc',
              cursor: 'pointer',
              fontSize: '13px'
            }}
          >
            <RefreshCw size={14} className={loading ? 'spin' : ''} />
            Refresh
          </button>
        </div>
      </div>

      {/* KPI Metric Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '16px', marginBottom: '24px' }}>
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', marginBottom: '4px' }}>Active Sessions</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#38bdf8' }}>{metrics.active_sessions} / {metrics.total_sessions}</div>
        </div>
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', marginBottom: '4px' }}>Work Items Completed</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#10b981' }}>{metrics.completed_work_items} / {metrics.total_work_items}</div>
        </div>
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', marginBottom: '4px' }}>Active Participants</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#c084fc' }}>{metrics.active_participants}</div>
        </div>
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', marginBottom: '4px' }}>Conflicts Resolved</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#f59e0b' }}>{metrics.total_conflicts_resolved}</div>
        </div>
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', marginBottom: '4px' }}>Deduplication Rate</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#a78bfa' }}>{(metrics.deduplication_rate * 100).toFixed(1)}%</div>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', borderBottom: '1px solid #1f2937', marginBottom: '20px', gap: '8px' }}>
        {[
          { id: 'sessions', label: 'Sessions', icon: Layers },
          { id: 'work_items', label: 'Work Items DAG', icon: Activity },
          { id: 'participants', label: 'Participants', icon: Users },
          { id: 'conflicts', label: 'Conflicts & Deadlocks', icon: AlertTriangle },
          { id: 'handoffs', label: 'Handoff Queue', icon: UserCheck },
          { id: 'health', label: 'Health & Diagnostics', icon: BarChart2 }
        ].map(tab => {
          const Icon = tab.icon;
          const active = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '10px 16px',
                background: 'none',
                border: 'none',
                borderBottom: active ? '2px solid #38bdf8' : '2px solid transparent',
                color: active ? '#38bdf8' : '#94a3b8',
                fontWeight: active ? 600 : 400,
                cursor: 'pointer',
                fontSize: '14px'
              }}
            >
              <Icon size={16} />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* TAB 1: Sessions */}
      {activeTab === 'sessions' && (
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
            <thead>
              <tr style={{ background: '#1e293b', borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                <th style={{ padding: '12px 16px' }}>Session ID</th>
                <th style={{ padding: '12px 16px' }}>Objective</th>
                <th style={{ padding: '12px 16px' }}>Type</th>
                <th style={{ padding: '12px 16px' }}>Mode</th>
                <th style={{ padding: '12px 16px' }}>State</th>
                <th style={{ padding: '12px 16px' }}>Timeout</th>
                <th style={{ padding: '12px 16px', textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {sessions.length === 0 ? (
                <tr>
                  <td colSpan="7" style={{ padding: '24px', textAlign: 'center', color: '#64748b' }}>
                    No coordination sessions registered. Create one via CLI or API.
                  </td>
                </tr>
              ) : (
                sessions.map(s => (
                  <tr
                    key={s.session_id}
                    onClick={() => setSelectedSessionId(s.session_id)}
                    style={{
                      borderBottom: '1px solid #1f2937',
                      background: selectedSessionId === s.session_id ? 'rgba(56, 189, 248, 0.08)' : 'transparent',
                      cursor: 'pointer'
                    }}
                  >
                    <td style={{ padding: '12px 16px', fontWeight: 600, color: '#38bdf8' }}>{s.session_id}</td>
                    <td style={{ padding: '12px 16px' }}>{s.objective_id}</td>
                    <td style={{ padding: '12px 16px', color: '#94a3b8' }}>{s.objective_type}</td>
                    <td style={{ padding: '12px 16px' }}>
                      <Badge variant="purple">{s.mode}</Badge>
                    </td>
                    <td style={{ padding: '12px 16px' }}>
                      <Badge variant={s.state === 'ACTIVE' ? 'success' : s.state === 'PAUSED' ? 'warning' : s.state === 'ABORTED' ? 'error' : 'info'}>
                        {s.state}
                      </Badge>
                    </td>
                    <td style={{ padding: '12px 16px', color: '#64748b' }}>{s.timeout_minutes}m</td>
                    <td style={{ padding: '12px 16px', textAlign: 'right' }}>
                      {s.state === 'INITIALIZING' || s.state === 'PAUSED' ? (
                        <button
                          onClick={(e) => { e.stopPropagation(); handleActivateSession(s.session_id); }}
                          style={{ background: '#059669', color: '#fff', border: 'none', borderRadius: '4px', padding: '4px 8px', cursor: 'pointer', marginRight: '6px' }}
                        >
                          <Play size={12} style={{ verticalAlign: 'middle' }} /> Activate
                        </button>
                      ) : null}
                      {s.state === 'ACTIVE' ? (
                        <button
                          onClick={(e) => { e.stopPropagation(); handlePauseSession(s.session_id); }}
                          style={{ background: '#d97706', color: '#fff', border: 'none', borderRadius: '4px', padding: '4px 8px', cursor: 'pointer', marginRight: '6px' }}
                        >
                          <Pause size={12} style={{ verticalAlign: 'middle' }} /> Pause
                        </button>
                      ) : null}
                      {s.state !== 'ABORTED' && s.state !== 'COMPLETED' ? (
                        <button
                          onClick={(e) => { e.stopPropagation(); handleAbortSession(s.session_id); }}
                          style={{ background: '#dc2626', color: '#fff', border: 'none', borderRadius: '4px', padding: '4px 8px', cursor: 'pointer' }}
                        >
                          <Square size={12} style={{ verticalAlign: 'middle' }} /> Abort
                        </button>
                      ) : null}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}

      {/* TAB 2: Work Items */}
      {activeTab === 'work_items' && (
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', overflow: 'hidden', padding: '16px' }}>
          <div style={{ marginBottom: '16px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <h3 style={{ margin: 0, fontSize: '15px' }}>Work Items in Session {selectedSessionId || '(None Selected)'}</h3>
            <span style={{ fontSize: '12px', color: '#94a3b8' }}>{workItems.length} items total</span>
          </div>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
            <thead>
              <tr style={{ background: '#1e293b', borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                <th style={{ padding: '10px 12px' }}>Item ID</th>
                <th style={{ padding: '10px 12px' }}>Title</th>
                <th style={{ padding: '10px 12px' }}>Work Type</th>
                <th style={{ padding: '10px 12px' }}>State</th>
                <th style={{ padding: '10px 12px' }}>Priority</th>
                <th style={{ padding: '10px 12px' }}>Assigned To</th>
                <th style={{ padding: '10px 12px' }}>Scope</th>
              </tr>
            </thead>
            <tbody>
              {workItems.length === 0 ? (
                <tr>
                  <td colSpan="7" style={{ padding: '24px', textAlign: 'center', color: '#64748b' }}>
                    No work items found in this session.
                  </td>
                </tr>
              ) : (
                workItems.map(it => (
                  <tr key={it.work_item_id} style={{ borderBottom: '1px solid #1f2937' }}>
                    <td style={{ padding: '10px 12px', color: '#38bdf8' }}>{it.work_item_id}</td>
                    <td style={{ padding: '10px 12px', fontWeight: 600 }}>{it.title}</td>
                    <td style={{ padding: '10px 12px' }}><Badge variant="info">{it.work_type}</Badge></td>
                    <td style={{ padding: '10px 12px' }}>
                      <Badge variant={it.state === 'COMPLETED' ? 'success' : it.state === 'RUNNING' || it.state === 'CLAIMED' ? 'warning' : it.state === 'DEDUPLICATED' ? 'purple' : 'neutral'}>
                        {it.state}
                      </Badge>
                    </td>
                    <td style={{ padding: '10px 12px' }}>{it.priority}</td>
                    <td style={{ padding: '10px 12px', color: '#94a3b8' }}>{it.assigned_to || 'Unassigned'}</td>
                    <td style={{ padding: '10px 12px', color: '#64748b' }}>{it.target_scope || '-'}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}

      {/* TAB 3: Participants */}
      {activeTab === 'participants' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: '16px' }}>
          {participants.length === 0 ? (
            <div style={{ gridColumn: '1 / -1', padding: '32px', textAlign: 'center', color: '#64748b' }}>
              No participants registered in session {selectedSessionId || '(None Selected)'}.
            </div>
          ) : (
            participants.map(p => (
              <div key={p.participant_id} style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                  <span style={{ fontWeight: 700, fontSize: '15px' }}>{p.identity}</span>
                  <Badge variant={p.participant_type === 'HUMAN' ? 'success' : 'purple'}>{p.participant_type}</Badge>
                </div>
                <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '8px' }}>
                  Role: <strong style={{ color: '#f8fafc' }}>{p.role}</strong>
                </div>
                <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '8px' }}>
                  Autonomy Level: <Badge variant="info">Level {p.autonomy_level}</Badge>
                </div>
                <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '8px' }}>
                  Trust Score: <strong style={{ color: '#10b981' }}>{p.trust_score.toFixed(2)}</strong>
                </div>
                <div style={{ fontSize: '12px', color: '#94a3b8' }}>
                  Active Tasks: {p.assigned_work_items_count} | Completed: {p.completed_work_items_count}
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {/* TAB 4: Conflicts */}
      {activeTab === 'conflicts' && (
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
          <h3 style={{ margin: '0 0 16px 0', fontSize: '15px' }}>Operational Conflicts</h3>
          {conflicts.length === 0 ? (
            <div style={{ padding: '24px', textAlign: 'center', color: '#10b981' }}>
              ✓ No active conflicts detected in session {selectedSessionId}.
            </div>
          ) : (
            conflicts.map(c => (
              <div key={c.conflict_id} style={{ background: '#1e293b', border: '1px solid #334155', borderRadius: '6px', padding: '14px', marginBottom: '12px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                  <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                    <Badge variant={c.severity === 'HIGH' ? 'error' : 'warning'}>{c.conflict_type}</Badge>
                    <span style={{ fontWeight: 600 }}>{c.conflict_id}</span>
                  </div>
                  <Badge variant={c.status === 'RESOLVED' ? 'success' : 'warning'}>{c.status}</Badge>
                </div>
                <p style={{ margin: '4px 0 12px 0', fontSize: '13px', color: '#cbd5e1' }}>{c.description}</p>
                {c.status === 'DETECTED' && (
                  <div style={{ display: 'flex', gap: '8px' }}>
                    <button
                      onClick={() => handleResolveConflict(c.conflict_id, 'SERIALIZE')}
                      style={{ background: '#3b82f6', color: '#fff', border: 'none', borderRadius: '4px', padding: '4px 10px', fontSize: '12px', cursor: 'pointer' }}
                    >
                      Serialize Tasks
                    </button>
                    <button
                      onClick={() => handleResolveConflict(c.conflict_id, 'DROP_DUPLICATE')}
                      style={{ background: '#8b5cf6', color: '#fff', border: 'none', borderRadius: '4px', padding: '4px 10px', fontSize: '12px', cursor: 'pointer' }}
                    >
                      Drop Duplicate
                    </button>
                    <button
                      onClick={() => handleResolveConflict(c.conflict_id, 'ESCALATE_HUMAN')}
                      style={{ background: '#f59e0b', color: '#fff', border: 'none', borderRadius: '4px', padding: '4px 10px', fontSize: '12px', cursor: 'pointer' }}
                    >
                      Escalate to Human
                    </button>
                  </div>
                )}
              </div>
            ))
          )}
        </div>
      )}

      {/* TAB 5: Handoffs */}
      {activeTab === 'handoffs' && (
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
          <h3 style={{ margin: '0 0 16px 0', fontSize: '15px' }}>Structured Handoff Queue</h3>
          {handoffs.length === 0 ? (
            <div style={{ padding: '24px', textAlign: 'center', color: '#64748b' }}>
              No handoffs recorded in this session.
            </div>
          ) : (
            handoffs.map(h => (
              <div key={h.handoff_id} style={{ background: '#1e293b', border: '1px solid #334155', borderRadius: '6px', padding: '14px', marginBottom: '12px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px' }}>
                  <span style={{ fontWeight: 600 }}>{h.handoff_id}</span>
                  <Badge variant={h.status === 'ACCEPTED' ? 'success' : h.status === 'REJECTED' ? 'error' : 'warning'}>{h.status}</Badge>
                </div>
                <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '4px' }}>
                  {h.source_participant_id} ➔ {h.target_participant_id} (Task: {h.work_item_id})
                </div>
                <div style={{ fontSize: '13px', color: '#cbd5e1' }}>{h.reason}</div>
              </div>
            ))
          )}
        </div>
      )}

      {/* TAB 6: Health */}
      {activeTab === 'health' && (
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '20px' }}>
          <h3 style={{ margin: '0 0 16px 0', fontSize: '15px' }}>Session Health & Diagnostics</h3>
          {healthData ? (
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '16px' }}>
                <span style={{ fontSize: '14px', color: '#94a3b8' }}>Health Status:</span>
                <Badge variant={healthData.health_status === 'HEALTHY' ? 'success' : 'error'}>{healthData.health_status}</Badge>
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px', marginBottom: '20px' }}>
                <div style={{ background: '#1e293b', padding: '12px', borderRadius: '6px' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>Throughput</div>
                  <div style={{ fontSize: '18px', fontWeight: 700 }}>{healthData.throughput_items_per_hour} items/hr</div>
                </div>
                <div style={{ background: '#1e293b', padding: '12px', borderRadius: '6px' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>Active Work Items</div>
                  <div style={{ fontSize: '18px', fontWeight: 700 }}>{healthData.active_work_items_count}</div>
                </div>
                <div style={{ background: '#1e293b', padding: '12px', borderRadius: '6px' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>Blocked Work Items</div>
                  <div style={{ fontSize: '18px', fontWeight: 700 }}>{healthData.blocked_work_items_count}</div>
                </div>
              </div>
              <div>
                <h4 style={{ fontSize: '13px', color: '#94a3b8', marginBottom: '8px' }}>Bottleneck Diagnosis</h4>
                {JSON.parse(healthData.bottleneck_diagnosis_json || '[]').length === 0 ? (
                  <div style={{ color: '#10b981', fontSize: '13px' }}>✓ Zero operational bottlenecks detected.</div>
                ) : (
                  JSON.parse(healthData.bottleneck_diagnosis_json || '[]').map((b, idx) => (
                    <div key={idx} style={{ color: '#f87171', fontSize: '13px', marginBottom: '4px' }}>• {b}</div>
                  ))
                )}
              </div>
            </div>
          ) : (
            <div style={{ textAlign: 'center', color: '#64748b' }}>
              Select an active session to view health and bottleneck diagnostics.
            </div>
          )}
        </div>
      )}
    </div>
  );
}
