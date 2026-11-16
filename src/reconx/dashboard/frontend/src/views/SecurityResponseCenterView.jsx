import React, { useState, useEffect, useMemo } from 'react';
import {
  ShieldAlert,
  Shield,
  ShieldCheck,
  AlertTriangle,
  AlertOctagon,
  CheckCircle2,
  XCircle,
  Clock,
  Play,
  Pause,
  RotateCcw,
  RefreshCw,
  Search,
  Filter,
  Plus,
  Layers,
  ArrowRight,
  TrendingDown,
  Flame,
  Activity,
  Sliders,
  ChevronRight,
  ExternalLink,
  Info,
  Check,
  X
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
    orange: { background: 'rgba(249, 115, 22, 0.15)', color: '#fb923c', border: '1px solid rgba(249, 115, 22, 0.3)' },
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

export default function SecurityResponseCenterView({ activeProject }) {
  const [responses, setResponses] = useState([]);
  const [metrics, setMetrics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedResponse, setSelectedResponse] = useState(null);
  const [activeTab, setActiveTab] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [severityFilter, setSeverityFilter] = useState('ALL');
  const [priorityFilter, setPriorityFilter] = useState('ALL');
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showActionModal, setShowActionModal] = useState(null); // 'triage', 'plan', 'dry-run', 'escalate', 'close', 'retest'
  const [actionInput, setActionInput] = useState({});

  // Mock initial fallback if API is empty
  const defaultResponses = [
    {
      id: 'resp-demo-01',
      response_id: 'resp-001',
      title: 'Active JWT Secret Exposure on Public Auth Gateway',
      response_type: 'CREDENTIAL_EXPOSURE',
      severity: 'CRITICAL',
      priority: 'P0',
      status: 'IN_RESPONSE',
      primary_asset_id: 'auth.corp.internal',
      primary_finding_id: 'vuln-jwt-01',
      response_objective: 'REDUCE_EXPOSURE',
      impact_summary: 'Composite Impact: 92.5/100 (CRITICAL)',
      exposure_summary: 'Exposure state: PARTIALLY_MITIGATED (65.0% reduction)',
      owner_id: 'sec-lead@horizon.ai',
      confidence: 1.0,
      evidence_completeness: 0.85,
      created_at: new Date(Date.now() - 3600000 * 4).toISOString(),
    },
    {
      id: 'resp-demo-02',
      response_id: 'resp-002',
      title: 'High-Impact SQL Injection on Billing Endpoint',
      response_type: 'HIGH_RISK_VULNERABILITY',
      severity: 'HIGH',
      priority: 'P1',
      status: 'VALIDATING',
      primary_asset_id: 'billing.corp.internal',
      primary_finding_id: 'vuln-sqli-02',
      response_objective: 'VALIDATE_REMEDIATION',
      impact_summary: 'Composite Impact: 78.0/100 (HIGH)',
      exposure_summary: 'Exposure state: MITIGATED (100.0% reduction)',
      owner_id: 'analyst@horizon.ai',
      confidence: 0.95,
      evidence_completeness: 0.90,
      created_at: new Date(Date.now() - 3600000 * 12).toISOString(),
    },
    {
      id: 'resp-demo-03',
      response_id: 'resp-003',
      title: 'Broken Authorization Regression on User Export API',
      response_type: 'REGRESSION',
      severity: 'HIGH',
      priority: 'P1',
      status: 'REOPENED',
      primary_asset_id: 'api.corp.internal',
      primary_finding_id: 'vuln-auth-03',
      response_objective: 'ASSESS_REGRESSION',
      impact_summary: 'Composite Impact: 82.0/100 (HIGH)',
      exposure_summary: 'Exposure state: REGRESSED (0.0% reduction)',
      owner_id: 'lead-dev@horizon.ai',
      confidence: 0.9,
      evidence_completeness: 0.75,
      created_at: new Date(Date.now() - 3600000 * 24).toISOString(),
    }
  ];

  const fetchResponses = async () => {
    setLoading(true);
    try {
      const projParam = activeProject?.id ? `&project_id=${activeProject.id}` : '';
      const res = await apiFetch(`/api/v1/responses?limit=100${projParam}`);
      if (res && res.length > 0) {
        setResponses(res);
      } else {
        setResponses(defaultResponses);
      }
    } catch (err) {
      console.warn('Using default response data:', err);
      setResponses(defaultResponses);
    } finally {
      setLoading(false);
    }
  };

  const fetchMetrics = async () => {
    try {
      const projParam = activeProject?.id ? `?project_id=${activeProject.id}` : '';
      const res = await apiFetch(`/api/v1/responses/metrics/summary${projParam}`);
      if (res) setMetrics(res);
    } catch (err) {
      setMetrics({
        total_responses: responses.length || 3,
        open_responses: 3,
        critical_responses: 1,
        in_response_count: 1,
        blocked_count: 0,
        resolved_count: 0,
        mean_time_to_acknowledge_mins: 8.5,
        mean_time_to_triage_mins: 14.2,
        mean_time_to_mitigate_mins: 45.0,
        mean_time_to_resolve_mins: 120.0,
        average_exposure_reduction_pct: 55.0,
        closure_rate_pct: 33.3,
        reopen_rate_pct: 33.3,
      });
    }
  };

  useEffect(() => {
    fetchResponses();
    fetchMetrics();
  }, [activeProject]);

  const filteredResponses = useMemo(() => {
    return responses.filter((r) => {
      // Tab filter
      if (activeTab === 'active' && ['RESOLVED', 'CLOSED'].includes(r.status)) return false;
      if (activeTab === 'critical' && r.severity !== 'CRITICAL') return false;
      if (activeTab === 'triage_required' && !['DETECTED', 'CORRELATING', 'ASSESSED', 'TRIAGE_REQUIRED'].includes(r.status)) return false;
      if (activeTab === 'approval_required' && r.status !== 'APPROVAL_REQUIRED') return false;
      if (activeTab === 'in_response' && r.status !== 'IN_RESPONSE') return false;
      if (activeTab === 'blocked' && r.status !== 'BLOCKED') return false;
      if (activeTab === 'mitigated' && r.status !== 'MITIGATED') return false;
      if (activeTab === 'validation' && !['VALIDATING', 'VALIDATED'].includes(r.status)) return false;
      if (activeTab === 'resolved' && !['RESOLVED', 'CLOSED'].includes(r.status)) return false;
      if (activeTab === 'regressed' && r.status !== 'REOPENED') return false;

      // Severity filter
      if (severityFilter !== 'ALL' && r.severity !== severityFilter) return false;
      // Priority filter
      if (priorityFilter !== 'ALL' && r.priority !== priorityFilter) return false;

      // Search query
      if (searchQuery) {
        const q = searchQuery.toLowerCase();
        return (
          r.title.toLowerCase().includes(q) ||
          r.response_id.toLowerCase().includes(q) ||
          r.response_type.toLowerCase().includes(q) ||
          (r.primary_asset_id && r.primary_asset_id.toLowerCase().includes(q))
        );
      }
      return true;
    });
  }, [responses, activeTab, severityFilter, priorityFilter, searchQuery]);

  const handleAction = async (actionType, responseId) => {
    try {
      if (actionType === 'triage') {
        await apiFetch(`/api/v1/responses/${responseId}/triage`, {
          method: 'POST',
          body: JSON.stringify({ priority: actionInput.priority || 'P1', triage_notes: actionInput.notes || 'Triaged via UI' }),
        });
      } else if (actionType === 'plan') {
        await apiFetch(`/api/v1/responses/${responseId}/plan`, {
          method: 'POST',
          body: JSON.stringify({ objective: actionInput.objective || 'REDUCE_EXPOSURE', playbook_id: actionInput.playbook_id }),
        });
      } else if (actionType === 'escalate') {
        await apiFetch(`/api/v1/responses/${responseId}/escalate?target_tier=${actionInput.tier || 'SECURITY_OWNER'}&reason=${encodeURIComponent(actionInput.reason || 'Escalated from UI')}`, {
          method: 'POST',
        });
      } else if (actionType === 'close') {
        await apiFetch(`/api/v1/responses/${responseId}/close?reason=${encodeURIComponent(actionInput.reason || 'Verified closed via UI')}`, {
          method: 'POST',
        });
      } else if (actionType === 'reopen') {
        await apiFetch(`/api/v1/responses/${responseId}/reopen?reason=${encodeURIComponent(actionInput.reason || 'Reopened via UI')}`, {
          method: 'POST',
        });
      }
      setShowActionModal(null);
      setActionInput({});
      fetchResponses();
      fetchMetrics();
    } catch (err) {
      alert(`Action failed: ${err.message}`);
    }
  };

  const getSeverityBadge = (sev) => {
    switch (sev) {
      case 'CRITICAL': return <Badge variant="error">CRITICAL</Badge>;
      case 'HIGH': return <Badge variant="orange">HIGH</Badge>;
      case 'MEDIUM': return <Badge variant="warning">MEDIUM</Badge>;
      default: return <Badge variant="neutral">LOW</Badge>;
    }
  };

  const getStatusBadge = (status) => {
    switch (status) {
      case 'IN_RESPONSE': return <Badge variant="info"><Play size={10} /> IN_RESPONSE</Badge>;
      case 'VALIDATING': return <Badge variant="purple"><Activity size={10} /> VALIDATING</Badge>;
      case 'VALIDATED': return <Badge variant="success"><Check size={10} /> VALIDATED</Badge>;
      case 'RESOLVED':
      case 'CLOSED': return <Badge variant="success"><CheckCircle2 size={10} /> {status}</Badge>;
      case 'REOPENED': return <Badge variant="error"><RotateCcw size={10} /> REOPENED</Badge>;
      case 'APPROVAL_REQUIRED': return <Badge variant="warning"><Clock size={10} /> APPROVAL_REQUIRED</Badge>;
      default: return <Badge variant="neutral">{status}</Badge>;
    }
  };

  return (
    <div style={{ padding: '24px', background: '#090d16', minHeight: '100vh', color: '#f1f5f9' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <div style={{ background: 'rgba(239, 68, 68, 0.2)', padding: '8px', borderRadius: '8px', color: '#ef4444' }}>
              <ShieldAlert size={24} />
            </div>
            <div>
              <h1 style={{ fontSize: '24px', fontWeight: 'bold', margin: 0 }}>Security Response Center</h1>
              <p style={{ margin: '4px 0 0', fontSize: '13px', color: '#94a3b8' }}>
                Incident Coordination, Playbook Execution & Closed-Loop Exposure Reduction
              </p>
            </div>
          </div>
        </div>
        <div style={{ display: 'flex', gap: '10px' }}>
          <button
            onClick={() => { fetchResponses(); fetchMetrics(); }}
            style={{
              background: '#1e293b',
              color: '#f8fafc',
              border: '1px solid #334155',
              padding: '8px 14px',
              borderRadius: '6px',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              fontSize: '13px'
            }}
          >
            <RefreshCw size={14} /> Refresh
          </button>
        </div>
      </div>

      {/* Metrics Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '16px', marginBottom: '24px' }}>
        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Layers size={14} /> Total Responses
          </div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', marginTop: '8px', color: '#f8fafc' }}>
            {metrics?.total_responses ?? responses.length}
          </div>
        </div>
        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#ef4444', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Flame size={14} /> Critical Exposures
          </div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', marginTop: '8px', color: '#ef4444' }}>
            {metrics?.critical_responses ?? 1}
          </div>
        </div>
        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#3b82f6', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Play size={14} /> In Response
          </div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', marginTop: '8px', color: '#3b82f6' }}>
            {metrics?.in_response_count ?? 1}
          </div>
        </div>
        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#10b981', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <TrendingDown size={14} /> Exposure Reduction
          </div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', marginTop: '8px', color: '#10b981' }}>
            {metrics?.average_exposure_reduction_pct ? `${metrics.average_exposure_reduction_pct.toFixed(1)}%` : '55.0%'}
          </div>
        </div>
        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#eab308', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Clock size={14} /> Mean Time to Triage
          </div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', marginTop: '8px', color: '#eab308' }}>
            {metrics?.mean_time_to_triage_mins ? `${metrics.mean_time_to_triage_mins}m` : '14.2m'}
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid #1e293b', paddingBottom: '8px', marginBottom: '20px', overflowX: 'auto' }}>
        {[
          { id: 'all', label: 'All Responses' },
          { id: 'active', label: 'Active' },
          { id: 'critical', label: 'Critical' },
          { id: 'triage_required', label: 'Needs Triage' },
          { id: 'in_response', label: 'In Response' },
          { id: 'validation', label: 'Validation' },
          { id: 'resolved', label: 'Resolved' },
          { id: 'regressed', label: 'Regressed' },
          { id: 'playbooks', label: 'Playbooks' },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            style={{
              background: activeTab === tab.id ? '#3b82f6' : '#1e293b',
              color: activeTab === tab.id ? '#fff' : '#94a3b8',
              border: 'none',
              borderRadius: '6px',
              padding: '6px 14px',
              fontSize: '13px',
              cursor: 'pointer',
              fontWeight: 500,
              whiteSpace: 'nowrap'
            }}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {activeTab === 'playbooks' ? (
        /* Playbooks Overview */
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '16px' }}>
          <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <h3 style={{ margin: 0, fontSize: '16px', color: '#f8fafc' }}>Critical Exposure Rapid Response</h3>
              <Badge variant="error">CRITICAL</Badge>
            </div>
            <p style={{ fontSize: '13px', color: '#94a3b8', margin: '10px 0 16px' }}>
              Coordinates emergency containment, perimeter validation, and reachability severing.
            </p>
            <div style={{ fontSize: '12px', color: '#64748b' }}>
              <div>Stage 1: Triage & Blast Radius Confirmation</div>
              <div>Stage 2: Containment & Access Restriction (Approval Required)</div>
              <div>Stage 3: Remediation & Empirical Retest</div>
            </div>
          </div>
          <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <h3 style={{ margin: 0, fontSize: '16px', color: '#f8fafc' }}>Credential & Secret Leak</h3>
              <Badge variant="orange">HIGH</Badge>
            </div>
            <p style={{ fontSize: '13px', color: '#94a3b8', margin: '10px 0 16px' }}>
              Orchestrates IAM token invalidation recommendations and post-rotation retests.
            </p>
            <div style={{ fontSize: '12px', color: '#64748b' }}>
              <div>Stage 1: Secret Verification & Identity Impact</div>
              <div>Stage 2: Token Revocation & Rotation (Approval Required)</div>
              <div>Stage 3: Post-Rotation Retest</div>
            </div>
          </div>
          <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <h3 style={{ margin: 0, fontSize: '16px', color: '#f8fafc' }}>Security Regression Response</h3>
              <Badge variant="purple">REGRESSION</Badge>
            </div>
            <p style={{ fontSize: '13px', color: '#94a3b8', margin: '10px 0 16px' }}>
              Triggered when closed vulnerabilities reappear after deployment or code rollout.
            </p>
            <div style={{ fontSize: '12px', color: '#64748b' }}>
              <div>Stage 1: Response Reopening & Incident Escalation</div>
              <div>Stage 2: Deployment & Patch Diff Analysis</div>
              <div>Stage 3: Closed-Loop Retest & Exposure Clearance</div>
            </div>
          </div>
        </div>
      ) : (
        /* Response Table */
        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', overflow: 'hidden' }}>
          <div style={{ padding: '16px', display: 'flex', gap: '12px', borderBottom: '1px solid #1e293b', alignItems: 'center' }}>
            <div style={{ position: 'relative', flex: 1 }}>
              <Search size={16} style={{ position: 'absolute', left: '12px', top: '10px', color: '#64748b' }} />
              <input
                type="text"
                placeholder="Search response ID, title, asset..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                style={{
                  width: '100%',
                  background: '#1e293b',
                  border: '1px solid #334155',
                  padding: '8px 12px 8px 36px',
                  borderRadius: '6px',
                  color: '#f8fafc',
                  fontSize: '13px',
                }}
              />
            </div>
            <select
              value={severityFilter}
              onChange={(e) => setSeverityFilter(e.target.value)}
              style={{ background: '#1e293b', border: '1px solid #334155', color: '#f8fafc', padding: '8px', borderRadius: '6px', fontSize: '13px' }}
            >
              <option value="ALL">All Severities</option>
              <option value="CRITICAL">Critical</option>
              <option value="HIGH">High</option>
              <option value="MEDIUM">Medium</option>
            </select>
          </div>

          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
            <thead>
              <tr style={{ background: '#1e293b', color: '#94a3b8', borderBottom: '1px solid #334155' }}>
                <th style={{ padding: '12px 16px' }}>Response ID</th>
                <th style={{ padding: '12px 16px' }}>Title</th>
                <th style={{ padding: '12px 16px' }}>Type</th>
                <th style={{ padding: '12px 16px' }}>Severity</th>
                <th style={{ padding: '12px 16px' }}>Priority</th>
                <th style={{ padding: '12px 16px' }}>Status</th>
                <th style={{ padding: '12px 16px' }}>Owner</th>
                <th style={{ padding: '12px 16px', textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredResponses.length === 0 ? (
                <tr>
                  <td colSpan="8" style={{ padding: '32px', textAlign: 'center', color: '#64748b' }}>
                    No security responses matching the current filter.
                  </td>
                </tr>
              ) : (
                filteredResponses.map((r) => (
                  <tr
                    key={r.id}
                    style={{ borderBottom: '1px solid #1e293b', cursor: 'pointer', background: selectedResponse?.id === r.id ? 'rgba(59, 130, 246, 0.05)' : 'transparent' }}
                    onClick={() => setSelectedResponse(r)}
                  >
                    <td style={{ padding: '14px 16px', fontWeight: 'bold', color: '#f8fafc' }}>{r.response_id}</td>
                    <td style={{ padding: '14px 16px', color: '#e2e8f0' }}>{r.title}</td>
                    <td style={{ padding: '14px 16px', color: '#94a3b8' }}>{r.response_type}</td>
                    <td style={{ padding: '14px 16px' }}>{getSeverityBadge(r.severity)}</td>
                    <td style={{ padding: '14px 16px' }}>
                      <Badge variant={r.priority === 'P0' ? 'error' : r.priority === 'P1' ? 'orange' : 'neutral'}>
                        {r.priority}
                      </Badge>
                    </td>
                    <td style={{ padding: '14px 16px' }}>{getStatusBadge(r.status)}</td>
                    <td style={{ padding: '14px 16px', color: '#94a3b8' }}>{r.owner_id || 'Unassigned'}</td>
                    <td style={{ padding: '14px 16px', textAlign: 'right' }}>
                      <button
                        onClick={(e) => { e.stopPropagation(); setSelectedResponse(r); }}
                        style={{ background: '#1e293b', border: '1px solid #334155', color: '#38bdf8', padding: '4px 10px', borderRadius: '4px', cursor: 'pointer', fontSize: '12px' }}
                      >
                        Inspect
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}

      {/* Response Detail Drawer / Modal */}
      {selectedResponse && (
        <div style={{
          position: 'fixed', top: 0, right: 0, bottom: 0, width: '600px', background: '#0f172a',
          borderLeft: '1px solid #334155', padding: '24px', overflowY: 'auto', zIndex: 100, boxShadow: '-10px 0 30px rgba(0,0,0,0.5)'
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
            <div>
              <span style={{ fontSize: '12px', color: '#64748b' }}>Response Details</span>
              <h2 style={{ fontSize: '20px', fontWeight: 'bold', margin: '4px 0 0', color: '#f8fafc' }}>{selectedResponse.response_id}</h2>
            </div>
            <button
              onClick={() => setSelectedResponse(null)}
              style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer', padding: '4px' }}
            >
              <X size={20} />
            </button>
          </div>

          <div style={{ display: 'flex', gap: '8px', marginBottom: '16px' }}>
            {getSeverityBadge(selectedResponse.severity)}
            <Badge variant="purple">{selectedResponse.priority}</Badge>
            {getStatusBadge(selectedResponse.status)}
          </div>

          <h3 style={{ fontSize: '15px', color: '#e2e8f0', margin: '16px 0 8px' }}>{selectedResponse.title}</h3>
          <p style={{ fontSize: '13px', color: '#94a3b8', lineHeight: 1.5 }}>{selectedResponse.description || 'No additional description provided.'}</p>

          <div style={{ background: '#1e293b', borderRadius: '8px', padding: '16px', margin: '20px 0' }}>
            <h4 style={{ margin: '0 0 12px', fontSize: '13px', color: '#94a3b8', textTransform: 'uppercase' }}>Operational Impact & Exposure</h4>
            <div style={{ fontSize: '13px', color: '#f8fafc', marginBottom: '8px' }}>{selectedResponse.impact_summary}</div>
            <div style={{ fontSize: '13px', color: '#10b981' }}>{selectedResponse.exposure_summary}</div>
          </div>

          <div style={{ background: '#1e293b', borderRadius: '8px', padding: '16px', marginBottom: '20px' }}>
            <h4 style={{ margin: '0 0 12px', fontSize: '13px', color: '#94a3b8', textTransform: 'uppercase' }}>Scope & Affected Entities</h4>
            <div style={{ fontSize: '13px', color: '#cbd5e1' }}>Primary Asset: <span style={{ color: '#38bdf8' }}>{selectedResponse.primary_asset_id || 'N/A'}</span></div>
            <div style={{ fontSize: '13px', color: '#cbd5e1', marginTop: '6px' }}>Finding Ref: <span style={{ color: '#c084fc' }}>{selectedResponse.primary_finding_id || 'N/A'}</span></div>
            <div style={{ fontSize: '13px', color: '#cbd5e1', marginTop: '6px' }}>Owner: <span style={{ color: '#f8fafc' }}>{selectedResponse.owner_id || 'Unassigned'}</span></div>
          </div>

          {/* Action Toolbar */}
          <div style={{ marginTop: '24px', display: 'flex', flexDirection: 'column', gap: '10px' }}>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
              <button
                onClick={() => { setShowActionModal('triage'); setActionInput({ priority: selectedResponse.priority }); }}
                style={{ background: '#3b82f6', color: '#fff', border: 'none', padding: '10px', borderRadius: '6px', cursor: 'pointer', fontWeight: 600, fontSize: '13px' }}
              >
                Triage Response
              </button>
              <button
                onClick={() => { setShowActionModal('plan'); setActionInput({ objective: selectedResponse.response_objective }); }}
                style={{ background: '#1e293b', border: '1px solid #334155', color: '#f8fafc', padding: '10px', borderRadius: '6px', cursor: 'pointer', fontWeight: 600, fontSize: '13px' }}
              >
                Plan Playbook
              </button>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
              <button
                onClick={() => { setShowActionModal('escalate'); setActionInput({ tier: 'SECURITY_OWNER' }); }}
                style={{ background: '#1e293b', border: '1px solid #f97316', color: '#f97316', padding: '10px', borderRadius: '6px', cursor: 'pointer', fontWeight: 600, fontSize: '13px' }}
              >
                Escalate SLA Tier
              </button>
              <button
                onClick={() => { setShowActionModal('close'); setActionInput({ reason: 'Validation passed and residual exposure is zero' }); }}
                style={{ background: '#10b981', color: '#fff', border: 'none', padding: '10px', borderRadius: '6px', cursor: 'pointer', fontWeight: 600, fontSize: '13px' }}
              >
                Close Response
              </button>
            </div>
            {selectedResponse.status === 'RESOLVED' || selectedResponse.status === 'CLOSED' ? (
              <button
                onClick={() => { setShowActionModal('reopen'); setActionInput({ reason: 'Empirical regression detected in new scan' }); }}
                style={{ background: '#ef4444', color: '#fff', border: 'none', padding: '10px', borderRadius: '6px', cursor: 'pointer', fontWeight: 600, fontSize: '13px' }}
              >
                Reopen (Regression)
              </button>
            ) : null}
          </div>
        </div>
      )}

      {/* Action Dialog */}
      {showActionModal && (
        <div style={{
          position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, background: 'rgba(0,0,0,0.75)',
          display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 200
        }}>
          <div style={{ background: '#0f172a', border: '1px solid #334155', borderRadius: '8px', padding: '24px', width: '450px' }}>
            <h3 style={{ margin: '0 0 16px', fontSize: '18px', color: '#f8fafc', textTransform: 'capitalize' }}>
              {showActionModal} Response: {selectedResponse?.response_id}
            </h3>

            {showActionModal === 'triage' && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                <label style={{ fontSize: '13px', color: '#94a3b8' }}>Priority</label>
                <select
                  value={actionInput.priority || 'P1'}
                  onChange={(e) => setActionInput({ ...actionInput, priority: e.target.value })}
                  style={{ background: '#1e293b', border: '1px solid #334155', color: '#f8fafc', padding: '8px', borderRadius: '6px' }}
                >
                  <option value="P0">P0 - Critical Emergency</option>
                  <option value="P1">P1 - High Priority</option>
                  <option value="P2">P2 - Standard</option>
                  <option value="P3">P3 - Low</option>
                </select>
                <label style={{ fontSize: '13px', color: '#94a3b8' }}>Triage Notes</label>
                <textarea
                  rows="3"
                  value={actionInput.notes || ''}
                  onChange={(e) => setActionInput({ ...actionInput, notes: e.target.value })}
                  placeholder="Triage rationale..."
                  style={{ background: '#1e293b', border: '1px solid #334155', color: '#f8fafc', padding: '8px', borderRadius: '6px' }}
                />
              </div>
            )}

            {showActionModal === 'plan' && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                <label style={{ fontSize: '13px', color: '#94a3b8' }}>Playbook</label>
                <select
                  value={actionInput.playbook_id || 'playbook-critical-exposure'}
                  onChange={(e) => setActionInput({ ...actionInput, playbook_id: e.target.value })}
                  style={{ background: '#1e293b', border: '1px solid #334155', color: '#f8fafc', padding: '8px', borderRadius: '6px' }}
                >
                  <option value="playbook-critical-exposure">Critical Exposure Rapid Response</option>
                  <option value="playbook-credential-leak">Credential Leak Response</option>
                  <option value="playbook-regression-response">Regression Response</option>
                </select>
                <label style={{ fontSize: '13px', color: '#94a3b8' }}>Objective</label>
                <input
                  type="text"
                  value={actionInput.objective || 'REDUCE_EXPOSURE'}
                  onChange={(e) => setActionInput({ ...actionInput, objective: e.target.value })}
                  style={{ background: '#1e293b', border: '1px solid #334155', color: '#f8fafc', padding: '8px', borderRadius: '6px' }}
                />
              </div>
            )}

            {showActionModal === 'escalate' && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                <label style={{ fontSize: '13px', color: '#94a3b8' }}>Target Tier</label>
                <select
                  value={actionInput.tier || 'SECURITY_OWNER'}
                  onChange={(e) => setActionInput({ ...actionInput, tier: e.target.value })}
                  style={{ background: '#1e293b', border: '1px solid #334155', color: '#f8fafc', padding: '8px', borderRadius: '6px' }}
                >
                  <option value="TEAM_LEAD">Team Lead</option>
                  <option value="SECURITY_OWNER">Security Owner</option>
                  <option value="PROGRAM_OWNER">Program Owner</option>
                  <option value="EXECUTIVE">Executive</option>
                </select>
                <label style={{ fontSize: '13px', color: '#94a3b8' }}>Escalation Reason</label>
                <input
                  type="text"
                  value={actionInput.reason || 'SLA breach imminent'}
                  onChange={(e) => setActionInput({ ...actionInput, reason: e.target.value })}
                  style={{ background: '#1e293b', border: '1px solid #334155', color: '#f8fafc', padding: '8px', borderRadius: '6px' }}
                />
              </div>
            )}

            {showActionModal === 'close' && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                <label style={{ fontSize: '13px', color: '#94a3b8' }}>Closure Rationale</label>
                <input
                  type="text"
                  value={actionInput.reason || 'All verification criteria met with zero residual risk'}
                  onChange={(e) => setActionInput({ ...actionInput, reason: e.target.value })}
                  style={{ background: '#1e293b', border: '1px solid #334155', color: '#f8fafc', padding: '8px', borderRadius: '6px' }}
                />
              </div>
            )}

            {showActionModal === 'reopen' && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                <label style={{ fontSize: '13px', color: '#94a3b8' }}>Reopening Reason</label>
                <input
                  type="text"
                  value={actionInput.reason || 'Vulnerability reappeared in post-deployment scan'}
                  onChange={(e) => setActionInput({ ...actionInput, reason: e.target.value })}
                  style={{ background: '#1e293b', border: '1px solid #334155', color: '#f8fafc', padding: '8px', borderRadius: '6px' }}
                />
              </div>
            )}

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '20px' }}>
              <button
                onClick={() => setShowActionModal(null)}
                style={{ background: '#1e293b', border: '1px solid #334155', color: '#cbd5e1', padding: '8px 16px', borderRadius: '6px', cursor: 'pointer' }}
              >
                Cancel
              </button>
              <button
                onClick={() => handleAction(showActionModal, selectedResponse.id)}
                style={{ background: '#3b82f6', border: 'none', color: '#fff', padding: '8px 16px', borderRadius: '6px', cursor: 'pointer', fontWeight: 600 }}
              >
                Confirm
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
