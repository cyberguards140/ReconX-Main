import React, { useState, useEffect } from 'react';
import {
  ShieldAlert,
  ShieldCheck,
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
  CheckSquare
} from 'lucide-react';

export default function ResilienceCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview');
  const [summaryData, setSummaryData] = useState(null);
  const [breakers, setBreakers] = useState([]);
  const [policies, setPolicies] = useState([]);
  const [checkpoints, setCheckpoints] = useState([]);
  const [interruptedJobs, setInterruptedJobs] = useState([]);
  const [recoveryPlans, setRecoveryPlans] = useState([]);
  const [executions, setExecutions] = useState([]);
  const [verifications, setVerifications] = useState([]);
  const [auditReport, setAuditReport] = useState('');
  const [labResults, setLabResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [actionMessage, setActionMessage] = useState(null);
  const [runningLab, setRunningLab] = useState(false);

  const API_BASE = '/api/v1/resilience';

  const fetchData = async () => {
    setLoading(true);
    try {
      const [sumRes, bRes, polRes, cpRes, jRes, pRes, exRes, vRes] = await Promise.all([
        fetch(`${API_BASE}/summary`).then(r => r.ok ? r.json() : null).catch(() => null),
        fetch(`${API_BASE}/circuit-breakers`).then(r => r.ok ? r.json() : []).catch(() => []),
        fetch(`${API_BASE}/policies`).then(r => r.ok ? r.json() : []).catch(() => []),
        fetch(`${API_BASE}/checkpoints`).then(r => r.ok ? r.json() : []).catch(() => []),
        fetch(`${API_BASE}/interrupted-jobs`).then(r => r.ok ? r.json() : []).catch(() => []),
        fetch(`${API_BASE}/recovery/plans`).then(r => r.ok ? r.json() : []).catch(() => []),
        fetch(`${API_BASE}/recovery/executions`).then(r => r.ok ? r.json() : []).catch(() => []),
        fetch(`${API_BASE}/recovery/verifications`).then(r => r.ok ? r.json() : []).catch(() => []),
      ]);
      setSummaryData(sumRes);
      setBreakers(bRes || []);
      setPolicies(polRes || []);
      setCheckpoints(cpRes || []);
      setInterruptedJobs(jRes || []);
      setRecoveryPlans(pRes || []);
      setExecutions(exRes || []);
      setVerifications(vRes || []);
    } catch (err) {
      console.error("Failed to load resilience data:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleTripBreaker = async (depId) => {
    try {
      const res = await fetch(`${API_BASE}/circuit-breakers/${depId}/trip`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reason: 'Manual operator trip from cockpit' })
      });
      if (res.ok) {
        setActionMessage(`Circuit breaker '${depId}' tripped to OPEN.`);
        await fetchData();
      }
    } catch (err) {
      setActionMessage(`Failed to trip breaker: ${err.message}`);
    }
  };

  const handleResetBreaker = async (depId) => {
    try {
      const res = await fetch(`${API_BASE}/circuit-breakers/${depId}/reset`, { method: 'POST' });
      if (res.ok) {
        setActionMessage(`Circuit breaker '${depId}' reset to CLOSED.`);
        await fetchData();
      }
    } catch (err) {
      setActionMessage(`Failed to reset breaker: ${err.message}`);
    }
  };

  const handleFormulatePlan = async (jobId) => {
    try {
      const res = await fetch(`${API_BASE}/recovery/plan`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ job_id: jobId })
      });
      if (res.ok) {
        const data = await res.json();
        setActionMessage(`Recovery plan '${data.plan.plan_id}' formulated.`);
        await fetchData();
        setActiveTab('plans');
      }
    } catch (err) {
      setActionMessage(`Error formulating plan: ${err.message}`);
    }
  };

  const handleApprovePlan = async (planId) => {
    try {
      const res = await fetch(`${API_BASE}/recovery/approve/${planId}`, { method: 'POST' });
      if (res.ok) {
        setActionMessage(`Plan '${planId}' APPROVED.`);
        await fetchData();
      }
    } catch (err) {
      setActionMessage(`Error approving plan: ${err.message}`);
    }
  };

  const handleExecutePlan = async (planId, requiresApproval) => {
    try {
      const res = await fetch(`${API_BASE}/recovery/execute`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ plan_id: planId, operator_approved: true })
      });
      if (res.ok) {
        const data = await res.json();
        setActionMessage(`Plan executed: outcome ${data.record.outcome}, verification: ${data.record.verification_status}`);
        await fetchData();
        setActiveTab('history');
      }
    } catch (err) {
      setActionMessage(`Execution failed: ${err.message}`);
    }
  };

  const handleRunLab = async (scenarioId = null) => {
    setRunningLab(true);
    setActionMessage(scenarioId ? `Running scenario ${scenarioId}...` : 'Running all 10 fault injection scenarios...');
    try {
      const url = scenarioId ? `${API_BASE}/lab/run-scenario/${scenarioId}` : `${API_BASE}/lab/run-all`;
      const res = await fetch(url, { method: 'POST' });
      if (res.ok) {
        const data = await res.json();
        setLabResults(data);
        setActionMessage(scenarioId ? `Scenario ${scenarioId} complete!` : `Lab complete: ${data.passed_count}/${data.total_scenarios} passed`);
        await fetchData();
      }
    } catch (err) {
      setActionMessage(`Lab execution error: ${err.message}`);
    } finally {
      setRunningLab(false);
    }
  };

  const handleLoadReport = async () => {
    try {
      const res = await fetch(`${API_BASE}/audit-report`);
      if (res.ok) {
        const text = await res.text();
        setAuditReport(text);
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleDownloadExport = async () => {
    try {
      const res = await fetch(`${API_BASE}/export`);
      if (res.ok) {
        const data = await res.json();
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `horizon_resilience_workbench_${Date.now()}.json`;
        a.click();
      }
    } catch (err) {
      console.error(err);
    }
  };

  const metrics = summaryData?.metrics || {};
  const isHealthy = summaryData?.status === 'HEALTHY';

  return (
    <div style={{ padding: '24px', color: '#e2e8f0', fontFamily: 'sans-serif', maxWidth: '1400px', margin: '0 auto' }}>
      {/* Header Banner */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px', borderBottom: '1px solid #334155', paddingBottom: '16px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <ShieldAlert size={28} color="#ef4444" />
            <h1 style={{ fontSize: '24px', fontWeight: 'bold', margin: 0 }}>Security Intelligence Resilience & Fault Isolation</h1>
            <span style={{
              background: isHealthy ? '#064e3b' : '#7f1d1d',
              color: isHealthy ? '#34d399' : '#f87171',
              padding: '4px 10px',
              borderRadius: '9999px',
              fontSize: '12px',
              fontWeight: 600
            }}>
              {summaryData?.status || 'INITIALIZING'}
            </span>
          </div>
          <p style={{ margin: '6px 0 0', color: '#94a3b8', fontSize: '13px' }}>
            Phase 287 · Bounded Retries · Circuit Breakers · Durable Checkpoints · Safe Workflow Reconciliation & Post-Recovery Verification (HZN-287-SAFE)
          </p>
        </div>
        <div style={{ display: 'flex', gap: '10px' }}>
          <button
            onClick={fetchData}
            disabled={loading}
            style={{ display: 'flex', alignItems: 'center', gap: '6px', background: '#1e293b', border: '1px solid #475569', color: '#f8fafc', padding: '8px 14px', borderRadius: '6px', cursor: 'pointer' }}
          >
            <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
            Refresh
          </button>
          <button
            onClick={handleDownloadExport}
            style={{ display: 'flex', alignItems: 'center', gap: '6px', background: '#3b82f6', border: 'none', color: '#ffffff', padding: '8px 14px', borderRadius: '6px', cursor: 'pointer', fontWeight: 600 }}
          >
            <Download size={14} />
            Export Workbench
          </button>
        </div>
      </div>

      {actionMessage && (
        <div style={{ background: '#1e293b', borderLeft: '4px solid #3b82f6', padding: '12px 16px', marginBottom: '20px', borderRadius: '4px', fontSize: '13px', display: 'flex', justifyContent: 'space-between' }}>
          <span>{actionMessage}</span>
          <button onClick={() => setActionMessage(null)} style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer' }}>×</button>
        </div>
      )}

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '4px', borderBottom: '1px solid #334155', marginBottom: '20px', overflowX: 'auto' }}>
        {[
          { id: 'overview', label: 'Overview', icon: Activity },
          { id: 'breakers', label: `Circuit Breakers (${breakers.length})`, icon: Zap },
          { id: 'checkpoints', label: `Checkpoints (${checkpoints.length})`, icon: Database },
          { id: 'interrupted', label: `Interrupted Jobs (${interruptedJobs.length})`, icon: AlertTriangle },
          { id: 'plans', label: `Recovery Plans (${recoveryPlans.length})`, icon: SlidersHorizontal },
          { id: 'history', label: `History (${executions.length})`, icon: Clock },
          { id: 'verification', label: `Verification (${verifications.length})`, icon: ShieldCheck },
          { id: 'audit_lab', label: 'Audit & Lab', icon: FileText },
        ].map(tab => {
          const Icon = tab.icon;
          const active = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => {
                setActiveTab(tab.id);
                if (tab.id === 'audit_lab') handleLoadReport();
              }}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '10px 16px',
                background: active ? '#1e293b' : 'transparent',
                border: 'none',
                borderBottom: active ? '2px solid #3b82f6' : '2px solid transparent',
                color: active ? '#60a5fa' : '#94a3b8',
                fontWeight: active ? 600 : 400,
                cursor: 'pointer',
                whiteSpace: 'nowrap'
              }}
            >
              <Icon size={16} />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab: Overview */}
      {activeTab === 'overview' && (
        <div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '16px', marginBottom: '24px' }}>
            <div style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
              <div style={{ color: '#94a3b8', fontSize: '12px', textTransform: 'uppercase' }}>Failures Captured</div>
              <div style={{ fontSize: '24px', fontWeight: 'bold', marginTop: '6px', color: '#f8fafc' }}>{metrics.total_failures_captured || 0}</div>
            </div>
            <div style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
              <div style={{ color: '#94a3b8', fontSize: '12px', textTransform: 'uppercase' }}>Open Circuit Breakers</div>
              <div style={{ fontSize: '24px', fontWeight: 'bold', marginTop: '6px', color: metrics.active_circuit_breakers_open > 0 ? '#ef4444' : '#10b981' }}>
                {metrics.active_circuit_breakers_open || 0}
              </div>
            </div>
            <div style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
              <div style={{ color: '#94a3b8', fontSize: '12px', textTransform: 'uppercase' }}>Interrupted Workflows</div>
              <div style={{ fontSize: '24px', fontWeight: 'bold', marginTop: '6px', color: interruptedJobs.length > 0 ? '#f59e0b' : '#10b981' }}>
                {interruptedJobs.length}
              </div>
            </div>
            <div style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
              <div style={{ color: '#94a3b8', fontSize: '12px', textTransform: 'uppercase' }}>Verified Recoveries</div>
              <div style={{ fontSize: '24px', fontWeight: 'bold', marginTop: '6px', color: '#10b981' }}>{metrics.verified_recoveries_count || 0}</div>
            </div>
            <div style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
              <div style={{ color: '#94a3b8', fontSize: '12px', textTransform: 'uppercase' }}>Integrity Failures</div>
              <div style={{ fontSize: '24px', fontWeight: 'bold', marginTop: '6px', color: metrics.integrity_failures_count > 0 ? '#ef4444' : '#10b981' }}>
                {metrics.integrity_failures_count || 0}
              </div>
            </div>
            <div style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
              <div style={{ color: '#94a3b8', fontSize: '12px', textTransform: 'uppercase' }}>Core Lane Isolation</div>
              <div style={{ fontSize: '24px', fontWeight: 'bold', marginTop: '6px', color: summaryData?.lane_isolation_intact ? '#10b981' : '#ef4444' }}>
                {summaryData?.lane_isolation_intact ? 'INTACT' : 'DEGRADED'}
              </div>
            </div>
          </div>

          <div style={{ background: '#1e293b', padding: '20px', borderRadius: '8px', border: '1px solid #334155', marginBottom: '24px' }}>
            <h3 style={{ fontSize: '16px', fontWeight: 'bold', margin: '0 0 12px', color: '#f8fafc' }}>Non-Negotiable Safety Invariants (HZN-287-SAFE)</h3>
            <ul style={{ color: '#cbd5e1', fontSize: '13px', lineHeight: '1.7', margin: 0, paddingLeft: '20px' }}>
              <li><strong>Independent Post-Recovery Verification:</strong> A recovery is never labelled "verified" merely because it finished without throwing an exception.</li>
              <li><strong>Evidence Integrity Preservation:</strong> Historical evidence and provenance hash chains are strictly immutable and never rewritten.</li>
              <li><strong>Zero Active Target Retries:</strong> Resilience retries and circuit breaker trial probes apply strictly to internal engines; zero automated scanning replays against targets.</li>
              <li><strong>Strict Secret Scrubbing:</strong> Bearer tokens, GitHub PATs, passwords, and sensitive URLs are scrubbed prior to persistence.</li>
            </ul>
          </div>
        </div>
      )}

      {/* Tab: Circuit Breakers */}
      {activeTab === 'breakers' && (
        <div style={{ background: '#1e293b', borderRadius: '8px', border: '1px solid #334155', overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
            <thead>
              <tr style={{ background: '#0f172a', borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                <th style={{ padding: '12px 16px' }}>Dependency ID</th>
                <th style={{ padding: '12px 16px' }}>Lane</th>
                <th style={{ padding: '12px 16px' }}>State</th>
                <th style={{ padding: '12px 16px' }}>Failures</th>
                <th style={{ padding: '12px 16px' }}>Threshold</th>
                <th style={{ padding: '12px 16px' }}>Window</th>
                <th style={{ padding: '12px 16px' }}>Trips</th>
                <th style={{ padding: '12px 16px', textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {breakers.map(b => (
                <tr key={b.dependency_id} style={{ borderBottom: '1px solid #334155' }}>
                  <td style={{ padding: '12px 16px', fontWeight: 600, color: '#f8fafc' }}>{b.dependency_id}</td>
                  <td style={{ padding: '12px 16px', color: '#94a3b8' }}>{b.lane}</td>
                  <td style={{ padding: '12px 16px' }}>
                    <span style={{
                      padding: '2px 8px',
                      borderRadius: '4px',
                      fontSize: '11px',
                      fontWeight: 600,
                      background: b.state === 'CLOSED' ? '#064e3b' : b.state === 'OPEN' ? '#7f1d1d' : '#78350f',
                      color: b.state === 'CLOSED' ? '#34d399' : b.state === 'OPEN' ? '#f87171' : '#fbbf24',
                    }}>
                      {b.state}
                    </span>
                  </td>
                  <td style={{ padding: '12px 16px' }}>{b.consecutive_failures}</td>
                  <td style={{ padding: '12px 16px' }}>{b.failure_threshold}</td>
                  <td style={{ padding: '12px 16px' }}>{b.recovery_window_sec}s</td>
                  <td style={{ padding: '12px 16px' }}>{b.total_trips}</td>
                  <td style={{ padding: '12px 16px', textAlign: 'right' }}>
                    {b.state === 'CLOSED' ? (
                      <button
                        onClick={() => handleTripBreaker(b.dependency_id)}
                        style={{ background: '#7f1d1d', border: 'none', color: '#fca5a5', padding: '4px 10px', borderRadius: '4px', fontSize: '11px', cursor: 'pointer' }}
                      >
                        Trip
                      </button>
                    ) : (
                      <button
                        onClick={() => handleResetBreaker(b.dependency_id)}
                        style={{ background: '#064e3b', border: 'none', color: '#6ee7b7', padding: '4px 10px', borderRadius: '4px', fontSize: '11px', cursor: 'pointer' }}
                      >
                        Reset
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab: Checkpoints */}
      {activeTab === 'checkpoints' && (
        <div style={{ background: '#1e293b', borderRadius: '8px', border: '1px solid #334155', overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
            <thead>
              <tr style={{ background: '#0f172a', borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                <th style={{ padding: '12px 16px' }}>Checkpoint ID</th>
                <th style={{ padding: '12px 16px' }}>Job ID</th>
                <th style={{ padding: '12px 16px' }}>Last Boundary</th>
                <th style={{ padding: '12px 16px' }}>Completed Units</th>
                <th style={{ padding: '12px 16px' }}>Pending Units</th>
                <th style={{ padding: '12px 16px' }}>SHA-256 Hash</th>
              </tr>
            </thead>
            <tbody>
              {checkpoints.length === 0 ? (
                <tr>
                  <td colSpan="6" style={{ padding: '24px', textAlign: 'center', color: '#94a3b8' }}>No durable checkpoints recorded yet.</td>
                </tr>
              ) : checkpoints.map(cp => (
                <tr key={cp.checkpoint_id} style={{ borderBottom: '1px solid #334155' }}>
                  <td style={{ padding: '12px 16px', fontFamily: 'monospace', color: '#60a5fa' }}>{cp.checkpoint_id}</td>
                  <td style={{ padding: '12px 16px', fontWeight: 600 }}>{cp.job_id}</td>
                  <td style={{ padding: '12px 16px', color: '#94a3b8' }}>{cp.last_committed_boundary}</td>
                  <td style={{ padding: '12px 16px' }}>{cp.completed_units?.length || 0}</td>
                  <td style={{ padding: '12px 16px' }}>{cp.pending_units?.length || 0}</td>
                  <td style={{ padding: '12px 16px', fontFamily: 'monospace', color: '#d946ef' }}>
                    {cp.integrity_hash ? `${cp.integrity_hash.substring(0, 12)}...` : 'N/A'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab: Interrupted Jobs */}
      {activeTab === 'interrupted' && (
        <div style={{ background: '#1e293b', borderRadius: '8px', border: '1px solid #334155', overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
            <thead>
              <tr style={{ background: '#0f172a', borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                <th style={{ padding: '12px 16px' }}>Job ID</th>
                <th style={{ padding: '12px 16px' }}>Workflow</th>
                <th style={{ padding: '12px 16px' }}>State</th>
                <th style={{ padding: '12px 16px' }}>Reason</th>
                <th style={{ padding: '12px 16px' }}>Checkpoint ID</th>
                <th style={{ padding: '12px 16px', textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {interruptedJobs.length === 0 ? (
                <tr>
                  <td colSpan="6" style={{ padding: '24px', textAlign: 'center', color: '#94a3b8' }}>No interrupted workflows in backlog.</td>
                </tr>
              ) : interruptedJobs.map(j => (
                <tr key={j.job_id} style={{ borderBottom: '1px solid #334155' }}>
                  <td style={{ padding: '12px 16px', fontWeight: 600, color: '#f8fafc' }}>{j.job_id}</td>
                  <td style={{ padding: '12px 16px', color: '#94a3b8' }}>{j.workflow_id}</td>
                  <td style={{ padding: '12px 16px' }}>
                    <span style={{ background: '#78350f', color: '#fbbf24', padding: '2px 8px', borderRadius: '4px', fontSize: '11px', fontWeight: 600 }}>
                      {j.last_known_state}
                    </span>
                  </td>
                  <td style={{ padding: '12px 16px' }}>{j.reason}</td>
                  <td style={{ padding: '12px 16px', fontFamily: 'monospace', color: '#94a3b8' }}>{j.latest_checkpoint_id || 'None'}</td>
                  <td style={{ padding: '12px 16px', textAlign: 'right' }}>
                    <button
                      onClick={() => handleFormulatePlan(j.job_id)}
                      style={{ background: '#3b82f6', border: 'none', color: '#ffffff', padding: '4px 10px', borderRadius: '4px', fontSize: '11px', cursor: 'pointer', fontWeight: 600 }}
                    >
                      Formulate Plan
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab: Recovery Plans */}
      {activeTab === 'plans' && (
        <div style={{ background: '#1e293b', borderRadius: '8px', border: '1px solid #334155', overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
            <thead>
              <tr style={{ background: '#0f172a', borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                <th style={{ padding: '12px 16px' }}>Plan ID</th>
                <th style={{ padding: '12px 16px' }}>Job ID</th>
                <th style={{ padding: '12px 16px' }}>Proposed Action</th>
                <th style={{ padding: '12px 16px' }}>Approval Required</th>
                <th style={{ padding: '12px 16px' }}>Status</th>
                <th style={{ padding: '12px 16px', textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {recoveryPlans.length === 0 ? (
                <tr>
                  <td colSpan="6" style={{ padding: '24px', textAlign: 'center', color: '#94a3b8' }}>No recovery plans formulated yet.</td>
                </tr>
              ) : recoveryPlans.map(p => (
                <tr key={p.plan_id} style={{ borderBottom: '1px solid #334155' }}>
                  <td style={{ padding: '12px 16px', fontFamily: 'monospace', color: '#60a5fa' }}>{p.plan_id}</td>
                  <td style={{ padding: '12px 16px', fontWeight: 600 }}>{p.job_id}</td>
                  <td style={{ padding: '12px 16px', color: '#d946ef', fontWeight: 600 }}>{p.proposed_action}</td>
                  <td style={{ padding: '12px 16px' }}>
                    {p.requires_operator_approval ? (
                      <span style={{ color: '#fbbf24', fontWeight: 600 }}>YES</span>
                    ) : (
                      <span style={{ color: '#34d399' }}>NO</span>
                    )}
                  </td>
                  <td style={{ padding: '12px 16px' }}>
                    <span style={{
                      padding: '2px 8px',
                      borderRadius: '4px',
                      fontSize: '11px',
                      fontWeight: 600,
                      background: p.status === 'COMPLETED' ? '#064e3b' : p.status === 'PROPOSED' ? '#78350f' : '#1e3a8a',
                      color: p.status === 'COMPLETED' ? '#34d399' : p.status === 'PROPOSED' ? '#fbbf24' : '#93c5fd',
                    }}>
                      {p.status}
                    </span>
                  </td>
                  <td style={{ padding: '12px 16px', textAlign: 'right' }}>
                    {p.status === 'PROPOSED' && (
                      <div style={{ display: 'flex', gap: '6px', justifyContent: 'flex-end' }}>
                        {p.requires_operator_approval && (
                          <button
                            onClick={() => handleApprovePlan(p.plan_id)}
                            style={{ background: '#10b981', border: 'none', color: '#ffffff', padding: '4px 10px', borderRadius: '4px', fontSize: '11px', cursor: 'pointer', fontWeight: 600 }}
                          >
                            Approve
                          </button>
                        )}
                        <button
                          onClick={() => handleExecutePlan(p.plan_id, p.requires_operator_approval)}
                          style={{ background: '#3b82f6', border: 'none', color: '#ffffff', padding: '4px 10px', borderRadius: '4px', fontSize: '11px', cursor: 'pointer', fontWeight: 600 }}
                        >
                          Execute
                        </button>
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab: History */}
      {activeTab === 'history' && (
        <div style={{ background: '#1e293b', borderRadius: '8px', border: '1px solid #334155', overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
            <thead>
              <tr style={{ background: '#0f172a', borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                <th style={{ padding: '12px 16px' }}>Execution ID</th>
                <th style={{ padding: '12px 16px' }}>Job ID</th>
                <th style={{ padding: '12px 16px' }}>Action Taken</th>
                <th style={{ padding: '12px 16px' }}>Outcome</th>
                <th style={{ padding: '12px 16px' }}>Verification Status</th>
                <th style={{ padding: '12px 16px' }}>Post Assertions</th>
              </tr>
            </thead>
            <tbody>
              {executions.length === 0 ? (
                <tr>
                  <td colSpan="6" style={{ padding: '24px', textAlign: 'center', color: '#94a3b8' }}>No recovery executions recorded yet.</td>
                </tr>
              ) : executions.map(ex => (
                <tr key={ex.execution_id} style={{ borderBottom: '1px solid #334155' }}>
                  <td style={{ padding: '12px 16px', fontFamily: 'monospace', color: '#60a5fa' }}>{ex.execution_id}</td>
                  <td style={{ padding: '12px 16px', fontWeight: 600 }}>{ex.job_id}</td>
                  <td style={{ padding: '12px 16px' }}>{ex.action_taken}</td>
                  <td style={{ padding: '12px 16px', fontWeight: 600, color: ex.outcome === 'RESUMED' || ex.outcome === 'COMPLETED' ? '#34d399' : '#f87171' }}>
                    {ex.outcome}
                  </td>
                  <td style={{ padding: '12px 16px' }}>
                    <span style={{
                      padding: '2px 8px',
                      borderRadius: '4px',
                      fontSize: '11px',
                      fontWeight: 600,
                      background: ex.verification_status === 'INTEGRITY_VERIFIED' ? '#064e3b' : '#7f1d1d',
                      color: ex.verification_status === 'INTEGRITY_VERIFIED' ? '#34d399' : '#f87171',
                    }}>
                      {ex.verification_status}
                    </span>
                  </td>
                  <td style={{ padding: '12px 16px' }}>
                    {ex.post_assertions_passed ? (
                      <span style={{ color: '#34d399', fontWeight: 600 }}>PASSED</span>
                    ) : (
                      <span style={{ color: '#f87171', fontWeight: 600 }}>FAILED / UNRUN</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab: Verification */}
      {activeTab === 'verification' && (
        <div style={{ background: '#1e293b', borderRadius: '8px', border: '1px solid #334155', overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
            <thead>
              <tr style={{ background: '#0f172a', borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                <th style={{ padding: '12px 16px' }}>Verification ID</th>
                <th style={{ padding: '12px 16px' }}>Job ID</th>
                <th style={{ padding: '12px 16px' }}>Status</th>
                <th style={{ padding: '12px 16px' }}>Assertions</th>
              </tr>
            </thead>
            <tbody>
              {verifications.length === 0 ? (
                <tr>
                  <td colSpan="4" style={{ padding: '24px', textAlign: 'center', color: '#94a3b8' }}>No post-recovery verification reports available.</td>
                </tr>
              ) : verifications.map(v => (
                <tr key={v.verification_id} style={{ borderBottom: '1px solid #334155' }}>
                  <td style={{ padding: '12px 16px', fontFamily: 'monospace', color: '#60a5fa' }}>{v.verification_id}</td>
                  <td style={{ padding: '12px 16px', fontWeight: 600 }}>{v.job_id}</td>
                  <td style={{ padding: '12px 16px' }}>
                    <span style={{
                      padding: '2px 8px',
                      borderRadius: '4px',
                      fontSize: '11px',
                      fontWeight: 600,
                      background: v.overall_status === 'INTEGRITY_VERIFIED' ? '#064e3b' : '#7f1d1d',
                      color: v.overall_status === 'INTEGRITY_VERIFIED' ? '#34d399' : '#f87171',
                    }}>
                      {v.overall_status}
                    </span>
                  </td>
                  <td style={{ padding: '12px 16px' }}>
                    {v.assertions?.map((a, idx) => (
                      <div key={idx} style={{ fontSize: '12px', color: a.passed ? '#34d399' : '#f87171', margin: '2px 0' }}>
                        • {a.assertion_name}: {a.passed ? 'PASSED' : 'FAILED'} ({a.reason})
                      </div>
                    ))}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab: Audit & Lab */}
      {activeTab === 'audit_lab' && (
        <div>
          {/* Lab Control Bar */}
          <div style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155', marginBottom: '20px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div>
              <h3 style={{ fontSize: '15px', fontWeight: 'bold', margin: '0 0 4px', color: '#f8fafc' }}>Fault Injection & Verification Lab</h3>
              <p style={{ margin: 0, color: '#94a3b8', fontSize: '13px' }}>10 deterministic scenarios evaluating checkpoints, ambiguous commits, lane isolation, and secret scrubbing.</p>
            </div>
            <button
              onClick={() => handleRunLab()}
              disabled={runningLab}
              style={{ display: 'flex', alignItems: 'center', gap: '6px', background: '#10b981', border: 'none', color: '#ffffff', padding: '8px 16px', borderRadius: '6px', cursor: 'pointer', fontWeight: 600 }}
            >
              <Play size={14} className={runningLab ? 'animate-spin' : ''} />
              Run All & Certify
            </button>
          </div>

          {labResults && (
            <div style={{ background: '#0f172a', padding: '16px', borderRadius: '8px', border: '1px solid #334155', marginBottom: '20px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '12px', alignItems: 'center' }}>
                <span style={{ fontWeight: 600, color: '#f8fafc' }}>Certification Results: {labResults.passed_count}/{labResults.total_scenarios} Passed</span>
                <span style={{ color: labResults.all_passed ? '#34d399' : '#f87171', fontWeight: 'bold' }}>
                  {labResults.all_passed ? 'ALL SCENARIOS VERIFIED' : 'FAILURES DETECTED'}
                </span>
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '10px' }}>
                {labResults.results?.map((r, i) => (
                  <div key={i} style={{ background: '#1e293b', padding: '10px 14px', borderRadius: '6px', border: '1px solid #334155', fontSize: '12px' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontWeight: 600 }}>
                      <span style={{ color: '#60a5fa' }}>{r.scenario}</span>
                      <span style={{ color: r.passed ? '#34d399' : '#f87171' }}>{r.passed ? 'PASSED' : 'FAILED'}</span>
                    </div>
                    <div style={{ color: '#94a3b8', marginTop: '4px' }}>{r.name}</div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Audit Report */}
          <div style={{ background: '#1e293b', padding: '20px', borderRadius: '8px', border: '1px solid #334155' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <h3 style={{ fontSize: '15px', fontWeight: 'bold', margin: 0, color: '#f8fafc' }}>Authoritative 16-Section Resilience Audit Report</h3>
              <button
                onClick={handleLoadReport}
                style={{ background: '#0f172a', border: '1px solid #475569', color: '#f8fafc', padding: '6px 12px', borderRadius: '4px', fontSize: '12px', cursor: 'pointer' }}
              >
                Reload Report
              </button>
            </div>
            <pre style={{
              background: '#0f172a',
              color: '#cbd5e1',
              padding: '16px',
              borderRadius: '6px',
              overflowX: 'auto',
              fontSize: '12px',
              fontFamily: 'monospace',
              maxHeight: '500px',
              lineHeight: '1.5'
            }}>
              {auditReport || 'Loading report...'}
            </pre>
          </div>
        </div>
      )}
    </div>
  );
}
