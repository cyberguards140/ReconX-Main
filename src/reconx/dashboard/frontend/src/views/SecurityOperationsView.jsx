import React, { useState, useEffect } from 'react';
import {
  ShieldAlert,
  ShieldCheck,
  Clock,
  Users,
  AlertTriangle,
  CheckCircle2,
  AlertOctagon,
  RefreshCw,
  Plus,
  Filter,
  ArrowRight,
  GitBranch,
  Layers,
  MessageSquare,
  Pause,
  Play,
  Check,
  X,
  TrendingDown,
  TrendingUp,
  FileText,
  Activity,
} from 'lucide-react';
import { apiFetch } from '../api/client';

export default function SecurityOperationsView({ activeProject }) {
  const [activeTab, setActiveTab] = useState('overview');
  const [loading, setLoading] = useState(false);

  // Overview data
  const [overview, setOverview] = useState(null);
  const [debtReport, setDebtReport] = useState(null);
  const [velocityReport, setVelocityReport] = useState(null);
  const [postureReport, setPostureReport] = useState(null);

  // Issues Ledger data
  const [issues, setIssues] = useState([]);
  const [selectedIssue, setSelectedIssue] = useState(null);
  const [statusFilter, setStatusFilter] = useState('');
  const [priorityFilter, setPriorityFilter] = useState('');
  const [severityFilter, setSeverityFilter] = useState('');

  // Remediation Tasks data
  const [tasks, setTasks] = useState([]);
  const [showNewTaskModal, setShowNewTaskModal] = useState(false);
  const [newTaskTitle, setNewTaskTitle] = useState('');
  const [newTaskIssueId, setNewTaskIssueId] = useState('');
  const [newTaskAssignee, setNewTaskAssignee] = useState('');

  // Exceptions data
  const [exceptions, setExceptions] = useState([]);
  const [showExceptionModal, setShowExceptionModal] = useState(false);
  const [reqIssueId, setReqIssueId] = useState('');
  const [reqType, setReqType] = useState('RISK_ACCEPTED');
  const [reqJustification, setReqJustification] = useState('');
  const [reqControls, setReqControls] = useState('');

  // Issue Drawer / Action modals
  const [showAssignModal, setShowAssignModal] = useState(false);
  const [assigneeTarget, setAssigneeTarget] = useState('');
  const [assignTeam, setAssignTeam] = useState('');
  const [newComment, setNewComment] = useState('');

  const projectId = activeProject?.id;

  const fetchOverviewData = async () => {
    if (!projectId) return;
    setLoading(true);
    try {
      const [ovRes, debtRes, velRes, posRes] = await Promise.all([
        apiFetch(`/api/v1/projects/${projectId}/operations/overview`),
        apiFetch(`/api/v1/projects/${projectId}/operations/reports/security-debt`),
        apiFetch(`/api/v1/projects/${projectId}/operations/reports/velocity`),
        apiFetch(`/api/v1/projects/${projectId}/operations/reports/posture`),
      ]);
      if (ovRes.ok) setOverview(await ovRes.json());
      if (debtRes.ok) setDebtReport(await debtRes.json());
      if (velRes.ok) setVelocityReport(await velRes.json());
      if (posRes.ok) setPostureReport(await posRes.json());
    } catch (err) {
      console.error('Failed to load operations metrics', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchIssues = async () => {
    if (!projectId) return;
    try {
      let query = `/api/v1/projects/${projectId}/operations/issues?limit=100`;
      if (statusFilter) query += `&status=${statusFilter}`;
      if (priorityFilter) query += `&priority=${priorityFilter}`;
      if (severityFilter) query += `&severity=${severityFilter}`;
      const res = await apiFetch(query);
      if (res.ok) {
        setIssues(await res.json());
      }
    } catch (err) {
      console.error('Failed to load issues', err);
    }
  };

  const fetchTasks = async () => {
    if (!projectId) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${projectId}/operations/tasks`);
      if (res.ok) setTasks(await res.json());
    } catch (err) {
      console.error('Failed to load remediation tasks', err);
    }
  };

  const fetchExceptions = async () => {
    if (!projectId) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${projectId}/operations/exceptions`);
      if (res.ok) setExceptions(await res.json());
    } catch (err) {
      console.error('Failed to load exceptions', err);
    }
  };

  useEffect(() => {
    if (projectId) {
      fetchOverviewData();
      fetchIssues();
      fetchTasks();
      fetchExceptions();
    }
  }, [projectId, statusFilter, priorityFilter, severityFilter]);

  const handleRetestIssue = async (issueId) => {
    try {
      const res = await apiFetch(`/api/v1/projects/${projectId}/operations/issues/${issueId}/retest`, {
        method: 'POST',
        body: JSON.stringify({ actor: 'dashboard-analyst', is_automated: true }),
      });
      if (res.ok) {
        const outcome = await res.json();
        alert(`Retest Complete: ${outcome.outcome} (Status: ${outcome.new_status})`);
        fetchIssues();
        fetchOverviewData();
      }
    } catch (err) {
      alert(`Retest failed: ${err.message}`);
    }
  };

  const handleResolveIssue = async (issueId) => {
    if (!confirm('Mark this issue as verified RESOLVED? Strict verifier authority will be asserted.')) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${projectId}/operations/issues/${issueId}/resolve`, {
        method: 'POST',
        body: JSON.stringify({ actor: 'lead-verifier', reason: 'Verified resolution confirmed via console.' }),
      });
      if (res.ok) {
        alert('Issue marked RESOLVED.');
        fetchIssues();
        fetchOverviewData();
      }
    } catch (err) {
      alert(`Resolution rejected: ${err.message}`);
    }
  };

  const handleAssignSubmit = async (e) => {
    e.preventDefault();
    if (!selectedIssue || !assigneeTarget) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${projectId}/operations/issues/${selectedIssue.id}/assign`, {
        method: 'POST',
        body: JSON.stringify({
          assigned_to: assigneeTarget,
          owner_type: 'INDIVIDUAL',
          assigned_team: assignTeam || null,
          actor: 'dashboard-lead',
          assignment_reason: 'Direct assignment via Operations console',
        }),
      });
      if (res.ok) {
        setShowAssignModal(false);
        setAssigneeTarget('');
        setAssignTeam('');
        fetchIssues();
      }
    } catch (err) {
      alert(`Assignment failed: ${err.message}`);
    }
  };

  const handleCreateTask = async (e) => {
    e.preventDefault();
    if (!newTaskTitle || !newTaskIssueId) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${projectId}/operations/tasks`, {
        method: 'POST',
        body: JSON.stringify({
          issue_id: newTaskIssueId,
          title: newTaskTitle,
          assigned_to: newTaskAssignee || null,
          blocking_task_ids: [],
        }),
      });
      if (res.ok) {
        setShowNewTaskModal(false);
        setNewTaskTitle('');
        setNewTaskIssueId('');
        setNewTaskAssignee('');
        fetchTasks();
      }
    } catch (err) {
      alert(`Failed to create task: ${err.message}`);
    }
  };

  const handleRequestException = async (e) => {
    e.preventDefault();
    if (!reqIssueId || !reqJustification) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${projectId}/operations/exceptions`, {
        method: 'POST',
        body: JSON.stringify({
          issue_id: reqIssueId,
          exception_type: reqType,
          justification: reqJustification,
          compensating_controls: reqControls || null,
          requester: 'dashboard-user',
        }),
      });
      if (res.ok) {
        setShowExceptionModal(false);
        setReqIssueId('');
        setReqJustification('');
        setReqControls('');
        fetchExceptions();
      }
    } catch (err) {
      alert(`Failed to request exception: ${err.message}`);
    }
  };

  const handleDecideException = async (excId, decision) => {
    const notes = prompt(`Enter ${decision} rationale for exception:`);
    if (!notes) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${projectId}/operations/exceptions/${excId}/decide`, {
        method: 'POST',
        body: JSON.stringify({
          decision,
          approver: 'security-director',
          decision_notes: notes,
        }),
      });
      if (res.ok) {
        fetchExceptions();
        fetchIssues();
      }
    } catch (err) {
      alert(`Exception decision failed: ${err.message}`);
    }
  };

  const handleAddComment = async (e) => {
    e.preventDefault();
    if (!selectedIssue || !newComment.trim()) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${projectId}/operations/issues/${selectedIssue.id}/comments`, {
        method: 'POST',
        body: JSON.stringify({
          author: 'security-analyst',
          comment_text: newComment,
          comment_type: 'COLLABORATION',
        }),
      });
      if (res.ok) {
        setNewComment('');
        const updated = await apiFetch(`/api/v1/projects/${projectId}/operations/issues/${selectedIssue.id}`);
        if (updated.ok) setSelectedIssue(await updated.json());
      }
    } catch (err) {
      alert(`Failed to add comment: ${err.message}`);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', background: '#0b0f19', color: '#e2e8f0' }}>
      {/* Header Bar */}
      <div style={{
        padding: '16px 24px',
        borderBottom: '1px solid rgba(255,255,255,0.08)',
        background: '#0d1322',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <ShieldAlert size={24} color="#f59e0b" />
          <div>
            <h1 style={{ fontSize: '1.25rem', fontWeight: 'bold', margin: 0, color: 'white' }}>
              Security Operations & Remediation Intelligence
            </h1>
            <p style={{ margin: 0, fontSize: '0.8rem', color: '#94a3b8' }}>
              Full-lifecycle vulnerability tracking, SLA governance, developer remediation, and verified retesting
            </p>
          </div>
        </div>

        <div style={{ display: 'flex', gap: '8px' }}>
          <button
            onClick={() => { fetchOverviewData(); fetchIssues(); fetchTasks(); fetchExceptions(); }}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '6px 12px',
              background: '#1e293b',
              border: '1px solid rgba(255,255,255,0.1)',
              borderRadius: '6px',
              color: '#94a3b8',
              cursor: 'pointer',
              fontSize: '0.8rem',
            }}
          >
            <RefreshCw size={14} /> Refresh
          </button>
        </div>
      </div>

      {/* Subnavigation Tabs */}
      <div style={{
        display: 'flex',
        padding: '0 24px',
        background: '#0f172a',
        borderBottom: '1px solid rgba(255,255,255,0.08)',
        gap: '4px',
      }}>
        {[
          { id: 'overview', label: 'Operations Overview', icon: Activity },
          { id: 'issues', label: 'Security Issues', icon: ShieldAlert },
          { id: 'tasks', label: 'Remediation Tasks', icon: GitBranch },
          { id: 'exceptions', label: 'Exceptions & Risk Acceptance', icon: AlertOctagon },
          { id: 'debt', label: 'Security Debt & Velocity', icon: TrendingDown },
          { id: 'posture', label: 'Program Posture & Governance', icon: ShieldCheck },
        ].map((t) => {
          const Icon = t.icon;
          const isActive = activeTab === t.id;
          return (
            <button
              key={t.id}
              onClick={() => setActiveTab(t.id)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '10px 16px',
                background: isActive ? 'rgba(59, 130, 246, 0.15)' : 'transparent',
                color: isActive ? '#60a5fa' : '#94a3b8',
                border: 'none',
                borderBottom: isActive ? '2px solid #3b82f6' : '2px solid transparent',
                fontSize: '0.85rem',
                fontWeight: 500,
                cursor: 'pointer',
              }}
            >
              <Icon size={16} />
              {t.label}
            </button>
          );
        })}
      </div>

      {/* Content Area */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '24px' }}>
        {/* TAB 1: OPERATIONS OVERVIEW */}
        {activeTab === 'overview' && (
          <div>
            {/* KPI Cards Grid */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px', marginBottom: '24px' }}>
              <div style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.05)' }}>
                <span style={{ fontSize: '0.75rem', color: '#94a3b8', textTransform: 'uppercase' }}>Total Tracked Issues</span>
                <div style={{ fontSize: '1.8rem', fontWeight: 'bold', color: 'white', marginTop: '4px' }}>
                  {overview?.total_issues ?? 0}
                </div>
                <span style={{ fontSize: '0.75rem', color: '#64748b' }}>Active in portfolio</span>
              </div>

              <div style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid rgba(239,68,68,0.2)' }}>
                <span style={{ fontSize: '0.75rem', color: '#f87171', textTransform: 'uppercase' }}>Open / Active</span>
                <div style={{ fontSize: '1.8rem', fontWeight: 'bold', color: '#ef4444', marginTop: '4px' }}>
                  {overview?.open_issues ?? 0}
                </div>
                <span style={{ fontSize: '0.75rem', color: '#94a3b8' }}>{overview?.in_progress_issues ?? 0} in progress</span>
              </div>

              <div style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid rgba(234,179,8,0.2)' }}>
                <span style={{ fontSize: '0.75rem', color: '#facc15', textTransform: 'uppercase' }}>Ready for Retest</span>
                <div style={{ fontSize: '1.8rem', fontWeight: 'bold', color: '#eab308', marginTop: '4px' }}>
                  {overview?.ready_for_retest_issues ?? 0}
                </div>
                <span style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Awaiting verification gate</span>
              </div>

              <div style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid rgba(34,197,94,0.2)' }}>
                <span style={{ fontSize: '0.75rem', color: '#4ade80', textTransform: 'uppercase' }}>Verified Resolved</span>
                <div style={{ fontSize: '1.8rem', fontWeight: 'bold', color: '#22c55e', marginTop: '4px' }}>
                  {overview?.resolved_issues ?? 0}
                </div>
                <span style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Confirmed via retest</span>
              </div>

              <div style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid rgba(239,68,68,0.3)' }}>
                <span style={{ fontSize: '0.75rem', color: '#f87171', textTransform: 'uppercase' }}>SLA Breaches</span>
                <div style={{ fontSize: '1.8rem', fontWeight: 'bold', color: '#ef4444', marginTop: '4px' }}>
                  {overview?.sla_breaches ?? 0}
                </div>
                <span style={{ fontSize: '0.75rem', color: '#f59e0b' }}>{overview?.sla_nearing_breach ?? 0} nearing breach</span>
              </div>

              <div style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid rgba(168,85,247,0.2)' }}>
                <span style={{ fontSize: '0.75rem', color: '#c084fc', textTransform: 'uppercase' }}>Security Debt Index</span>
                <div style={{ fontSize: '1.8rem', fontWeight: 'bold', color: '#a855f7', marginTop: '4px' }}>
                  {debtReport?.security_debt_index?.toFixed(1) ?? '0.0'}
                </div>
                <span style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Trend: {debtReport?.debt_trend ?? 'STABLE'}</span>
              </div>
            </div>

            {/* Velocity & Posture Summary Cards */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
              <div style={{ background: '#1e293b', padding: '20px', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.05)' }}>
                <h3 style={{ margin: '0 0 16px 0', fontSize: '1rem', color: 'white', display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <Clock size={18} color="#60a5fa" /> Remediation Velocity Benchmark
                </h3>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid rgba(255,255,255,0.05)', paddingBottom: '8px' }}>
                    <span style={{ color: '#94a3b8' }}>Mean Time to Remediation (MTTR)</span>
                    <span style={{ fontWeight: 'bold', color: 'white' }}>{velocityReport?.mean_time_to_remediate_days?.toFixed(1) ?? '0.0'} days</span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid rgba(255,255,255,0.05)', paddingBottom: '8px' }}>
                    <span style={{ color: '#94a3b8' }}>Mean Time to Verification (MTTV)</span>
                    <span style={{ fontWeight: 'bold', color: 'white' }}>{velocityReport?.mean_time_to_verify_days?.toFixed(1) ?? '0.0'} days</span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid rgba(255,255,255,0.05)', paddingBottom: '8px' }}>
                    <span style={{ color: '#94a3b8' }}>Verification Pass Rate</span>
                    <span style={{ fontWeight: 'bold', color: '#22c55e' }}>{((velocityReport?.verification_success_rate ?? 0) * 100).toFixed(1)}%</span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: '#94a3b8' }}>Vulnerability Reopen Rate</span>
                    <span style={{ fontWeight: 'bold', color: '#f59e0b' }}>{((velocityReport?.reopen_rate ?? 0) * 100).toFixed(1)}%</span>
                  </div>
                </div>
              </div>

              <div style={{ background: '#1e293b', padding: '20px', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.05)' }}>
                <h3 style={{ margin: '0 0 16px 0', fontSize: '1rem', color: 'white', display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <ShieldCheck size={18} color="#22c55e" /> Program Posture & Governance
                </h3>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid rgba(255,255,255,0.05)', paddingBottom: '8px' }}>
                    <span style={{ color: '#94a3b8' }}>Overall Posture Rating</span>
                    <span style={{ fontWeight: 'bold', color: postureReport?.posture_rating === 'STRONG' ? '#22c55e' : '#f59e0b' }}>
                      {postureReport?.posture_rating ?? 'ASSESSING'} ({postureReport?.posture_score?.toFixed(1) ?? '0.0'}/100)
                    </span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid rgba(255,255,255,0.05)', paddingBottom: '8px' }}>
                    <span style={{ color: '#94a3b8' }}>Attack Surface Coverage</span>
                    <span style={{ fontWeight: 'bold', color: 'white' }}>{postureReport?.attack_surface_coverage_pct?.toFixed(1) ?? '0.0'}%</span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid rgba(255,255,255,0.05)', paddingBottom: '8px' }}>
                    <span style={{ color: '#94a3b8' }}>SLA Compliance Rate</span>
                    <span style={{ fontWeight: 'bold', color: '#22c55e' }}>{postureReport?.sla_compliance_pct?.toFixed(1) ?? '0.0'}%</span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: '#94a3b8' }}>Active Formal Exceptions</span>
                    <span style={{ fontWeight: 'bold', color: '#60a5fa' }}>{postureReport?.active_exceptions_count ?? 0}</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* TAB 2: SECURITY ISSUES LEDGER */}
        {activeTab === 'issues' && (
          <div>
            {/* Filters bar */}
            <div style={{ display: 'flex', gap: '12px', marginBottom: '16px', alignItems: 'center' }}>
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                style={{ padding: '6px 12px', background: '#1e293b', border: '1px solid rgba(255,255,255,0.1)', color: 'white', borderRadius: '4px' }}
              >
                <option value="">All Statuses</option>
                <option value="OPEN">Open</option>
                <option value="TRIAGED">Triaged</option>
                <option value="IN_PROGRESS">In Progress</option>
                <option value="READY_FOR_RETEST">Ready for Retest</option>
                <option value="RESOLVED">Resolved</option>
                <option value="REGRESSED">Regressed</option>
              </select>

              <select
                value={priorityFilter}
                onChange={(e) => setPriorityFilter(e.target.value)}
                style={{ padding: '6px 12px', background: '#1e293b', border: '1px solid rgba(255,255,255,0.1)', color: 'white', borderRadius: '4px' }}
              >
                <option value="">All Priorities</option>
                <option value="P0">P0 (Immediate)</option>
                <option value="P1">P1 (High)</option>
                <option value="P2">P2 (Medium)</option>
                <option value="P3">P3 (Low)</option>
              </select>

              <select
                value={severityFilter}
                onChange={(e) => setSeverityFilter(e.target.value)}
                style={{ padding: '6px 12px', background: '#1e293b', border: '1px solid rgba(255,255,255,0.1)', color: 'white', borderRadius: '4px' }}
              >
                <option value="">All Severities</option>
                <option value="CRITICAL">Critical</option>
                <option value="HIGH">High</option>
                <option value="MEDIUM">Medium</option>
                <option value="LOW">Low</option>
              </select>
            </div>

            {/* Issues Table */}
            <div style={{ background: '#1e293b', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.05)', overflow: 'hidden' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.85rem' }}>
                <thead>
                  <tr style={{ background: '#0f172a', borderBottom: '1px solid rgba(255,255,255,0.08)', color: '#94a3b8' }}>
                    <th style={{ padding: '12px 16px' }}>Issue</th>
                    <th style={{ padding: '12px 16px' }}>Severity</th>
                    <th style={{ padding: '12px 16px' }}>Priority</th>
                    <th style={{ padding: '12px 16px' }}>Score</th>
                    <th style={{ padding: '12px 16px' }}>Status</th>
                    <th style={{ padding: '12px 16px' }}>Assignee</th>
                    <th style={{ padding: '12px 16px' }}>SLA Status</th>
                    <th style={{ padding: '12px 16px', textAlign: 'right' }}>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {issues.length === 0 ? (
                    <tr>
                      <td colSpan={8} style={{ padding: '32px', textAlign: 'center', color: '#64748b' }}>
                        No security issues match active filter.
                      </td>
                    </tr>
                  ) : (
                    issues.map((iss) => {
                      const sevColor = {
                        CRITICAL: '#ef4444',
                        HIGH: '#f87171',
                        MEDIUM: '#f59e0b',
                        LOW: '#3b82f6',
                        INFO: '#94a3b8',
                      }[iss.severity] || '#94a3b8';

                      const slaColor = {
                        OK: '#22c55e',
                        NEARING_BREACH: '#f59e0b',
                        BREACHED: '#ef4444',
                        PAUSED: '#38bdf8',
                        COMPLETED: '#64748b',
                      }[iss.sla_status] || '#94a3b8';

                      return (
                        <tr
                          key={iss.id}
                          style={{
                            borderBottom: '1px solid rgba(255,255,255,0.03)',
                            cursor: 'pointer',
                            background: selectedIssue?.id === iss.id ? 'rgba(59, 130, 246, 0.08)' : 'transparent',
                          }}
                          onClick={() => setSelectedIssue(iss)}
                        >
                          <td style={{ padding: '12px 16px' }}>
                            <div style={{ fontWeight: 600, color: 'white' }}>{iss.title}</div>
                            <div style={{ fontSize: '0.75rem', color: '#64748b' }}>{iss.category} • {iss.affected_target || 'N/A'}</div>
                          </td>
                          <td style={{ padding: '12px 16px' }}>
                            <span style={{ color: sevColor, fontWeight: 'bold' }}>{iss.severity}</span>
                          </td>
                          <td style={{ padding: '12px 16px' }}>
                            <span style={{
                              padding: '2px 6px',
                              borderRadius: '4px',
                              background: iss.priority === 'P0' ? 'rgba(239,68,68,0.2)' : 'rgba(255,255,255,0.05)',
                              color: iss.priority === 'P0' ? '#f87171' : 'white',
                              fontWeight: 'bold',
                            }}>
                              {iss.priority}
                            </span>
                          </td>
                          <td style={{ padding: '12px 16px', fontWeight: 'bold' }}>
                            {iss.priority_score.toFixed(1)}
                          </td>
                          <td style={{ padding: '12px 16px' }}>
                            <span style={{
                              padding: '3px 8px',
                              borderRadius: '4px',
                              fontSize: '0.75rem',
                              background: 'rgba(255,255,255,0.05)',
                              color: iss.status === 'RESOLVED' ? '#4ade80' : (iss.status === 'READY_FOR_RETEST' ? '#facc15' : 'white'),
                            }}>
                              {iss.status}
                            </span>
                          </td>
                          <td style={{ padding: '12px 16px', color: '#cbd5e1' }}>
                            {iss.assigned_to || <span style={{ color: '#64748b' }}>Unassigned</span>}
                          </td>
                          <td style={{ padding: '12px 16px' }}>
                            <span style={{ color: slaColor, fontWeight: 500 }}>{iss.sla_status}</span>
                          </td>
                          <td style={{ padding: '12px 16px', textAlign: 'right' }}>
                            <div style={{ display: 'flex', gap: '6px', justifyContent: 'flex-end' }}>
                              <button
                                onClick={(e) => { e.stopPropagation(); setSelectedIssue(iss); setShowAssignModal(true); }}
                                style={{ padding: '4px 8px', background: '#334155', border: 'none', borderRadius: '4px', color: 'white', cursor: 'pointer', fontSize: '0.75rem' }}
                              >
                                Assign
                              </button>
                              <button
                                onClick={(e) => { e.stopPropagation(); handleRetestIssue(iss.id); }}
                                style={{ padding: '4px 8px', background: '#1d4ed8', border: 'none', borderRadius: '4px', color: 'white', cursor: 'pointer', fontSize: '0.75rem' }}
                              >
                                Retest
                              </button>
                              {iss.status === 'READY_FOR_RETEST' && (
                                <button
                                  onClick={(e) => { e.stopPropagation(); handleResolveIssue(iss.id); }}
                                  style={{ padding: '4px 8px', background: '#15803d', border: 'none', borderRadius: '4px', color: 'white', cursor: 'pointer', fontSize: '0.75rem' }}
                                >
                                  Resolve
                                </button>
                              )}
                            </div>
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>

            {/* Selected Issue Drawer */}
            {selectedIssue && (
              <div style={{ marginTop: '24px', background: '#1e293b', borderRadius: '8px', padding: '20px', border: '1px solid rgba(255,255,255,0.08)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '16px' }}>
                  <div>
                    <h2 style={{ margin: '0 0 4px 0', fontSize: '1.15rem', color: 'white' }}>
                      {selectedIssue.title}
                    </h2>
                    <span style={{ fontSize: '0.8rem', color: '#94a3b8' }}>
                      Issue ID: {selectedIssue.id} • Root Cause Cluster: {selectedIssue.root_cause_cluster_id || 'None'}
                    </span>
                  </div>
                  <button
                    onClick={() => setSelectedIssue(null)}
                    style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
                  >
                    <X size={18} />
                  </button>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '20px' }}>
                  <div>
                    <h4 style={{ color: '#94a3b8', marginBottom: '6px' }}>Vulnerability Description</h4>
                    <p style={{ background: '#0f172a', padding: '12px', borderRadius: '6px', fontSize: '0.85rem', lineHeight: '1.5' }}>
                      {selectedIssue.description || 'No description provided.'}
                    </p>

                    <h4 style={{ color: '#94a3b8', marginBottom: '6px' }}>Remediation Guidance</h4>
                    <div style={{ background: '#0f172a', padding: '12px', borderRadius: '6px', fontSize: '0.85rem' }}>
                      <p style={{ margin: '0 0 8px 0' }}>{selectedIssue.remediation_summary || 'Standard vendor security guidelines apply.'}</p>
                    </div>

                    <h4 style={{ color: '#94a3b8', marginTop: '16px', marginBottom: '8px' }}>Collaboration & Notes</h4>
                    <form onSubmit={handleAddComment} style={{ display: 'flex', gap: '8px', marginBottom: '12px' }}>
                      <input
                        type="text"
                        placeholder="Add engineer note or retest observation..."
                        value={newComment}
                        onChange={(e) => setNewComment(e.target.value)}
                        style={{ flex: 1, padding: '8px 12px', background: '#0f172a', border: '1px solid rgba(255,255,255,0.1)', color: 'white', borderRadius: '4px' }}
                      />
                      <button
                        type="submit"
                        style={{ padding: '8px 16px', background: '#3b82f6', border: 'none', borderRadius: '4px', color: 'white', cursor: 'pointer' }}
                      >
                        Comment
                      </button>
                    </form>
                  </div>

                  <div style={{ background: '#0f172a', padding: '16px', borderRadius: '6px', fontSize: '0.85rem' }}>
                    <h4 style={{ color: '#94a3b8', marginTop: 0, marginBottom: '12px' }}>Operational Properties</h4>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                      <div>
                        <span style={{ color: '#64748b' }}>Assigned Owner:</span>
                        <div style={{ fontWeight: 600, color: 'white' }}>{selectedIssue.assigned_to || 'Unassigned'}</div>
                      </div>
                      <div>
                        <span style={{ color: '#64748b' }}>Owning Team:</span>
                        <div style={{ fontWeight: 600, color: 'white' }}>{selectedIssue.assigned_team || 'General Security'}</div>
                      </div>
                      <div>
                        <span style={{ color: '#64748b' }}>Target Environment:</span>
                        <div style={{ fontWeight: 600, color: 'white' }}>{selectedIssue.environment_tier}</div>
                      </div>
                      <div>
                        <span style={{ color: '#64748b' }}>SLA Breach Deadline:</span>
                        <div style={{ fontWeight: 600, color: '#f87171' }}>
                          {selectedIssue.sla_breach_at ? new Date(selectedIssue.sla_breach_at).toLocaleString() : 'N/A'}
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 3: REMEDIATION TASKS */}
        {activeTab === 'tasks' && (
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <h2 style={{ margin: 0, fontSize: '1.1rem', color: 'white' }}>Developer Remediation Tasks & DAG</h2>
              <button
                onClick={() => setShowNewTaskModal(true)}
                style={{ display: 'flex', alignItems: 'center', gap: '6px', padding: '6px 14px', background: '#3b82f6', border: 'none', borderRadius: '4px', color: 'white', cursor: 'pointer' }}
              >
                <Plus size={16} /> New Remediation Task
              </button>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: '16px' }}>
              {tasks.map((t) => (
                <div key={t.id} style={{ background: '#1e293b', borderRadius: '8px', padding: '16px', border: '1px solid rgba(255,255,255,0.05)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                    <span style={{ fontSize: '0.75rem', color: '#64748b' }}>Task ID: {t.id.slice(0, 8)}</span>
                    <span style={{
                      padding: '2px 6px',
                      borderRadius: '4px',
                      fontSize: '0.7rem',
                      background: t.status === 'COMPLETED' ? 'rgba(34,197,94,0.1)' : 'rgba(59,130,246,0.1)',
                      color: t.status === 'COMPLETED' ? '#4ade80' : '#60a5fa',
                      fontWeight: 'bold',
                    }}>
                      {t.status}
                    </span>
                  </div>
                  <h4 style={{ margin: '0 0 6px 0', color: 'white' }}>{t.title}</h4>
                  <p style={{ margin: '0 0 12px 0', fontSize: '0.8rem', color: '#94a3b8' }}>
                    Linked Issue: {t.issue_id.slice(0, 8)} • Assignee: {t.assigned_to || 'Unassigned'}
                  </p>
                  {t.blocking_task_ids && t.blocking_task_ids.length > 0 && (
                    <div style={{ fontSize: '0.75rem', color: '#f59e0b' }}>
                      Blocked by: {t.blocking_task_ids.map(id => id.slice(0, 8)).join(', ')}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* TAB 4: SECURITY EXCEPTIONS */}
        {activeTab === 'exceptions' && (
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <h2 style={{ margin: 0, fontSize: '1.1rem', color: 'white' }}>Security Exceptions & Formal Risk Acceptance</h2>
              <button
                onClick={() => setShowExceptionModal(true)}
                style={{ display: 'flex', alignItems: 'center', gap: '6px', padding: '6px 14px', background: '#d97706', border: 'none', borderRadius: '4px', color: 'white', cursor: 'pointer' }}
              >
                <Plus size={16} /> Request Exception
              </button>
            </div>

            <div style={{ background: '#1e293b', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.05)', overflow: 'hidden' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.85rem' }}>
                <thead>
                  <tr style={{ background: '#0f172a', borderBottom: '1px solid rgba(255,255,255,0.08)', color: '#94a3b8' }}>
                    <th style={{ padding: '12px 16px' }}>Exception ID</th>
                    <th style={{ padding: '12px 16px' }}>Issue ID</th>
                    <th style={{ padding: '12px 16px' }}>Type</th>
                    <th style={{ padding: '12px 16px' }}>Status</th>
                    <th style={{ padding: '12px 16px' }}>Requester</th>
                    <th style={{ padding: '12px 16px' }}>Approver</th>
                    <th style={{ padding: '12px 16px', textAlign: 'right' }}>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {exceptions.length === 0 ? (
                    <tr>
                      <td colSpan={7} style={{ padding: '32px', textAlign: 'center', color: '#64748b' }}>
                        No formal exceptions filed.
                      </td>
                    </tr>
                  ) : (
                    exceptions.map((ex) => (
                      <tr key={ex.id} style={{ borderBottom: '1px solid rgba(255,255,255,0.03)' }}>
                        <td style={{ padding: '12px 16px', color: '#60a5fa' }}>{ex.id.slice(0, 8)}</td>
                        <td style={{ padding: '12px 16px' }}>{ex.issue_id.slice(0, 8)}</td>
                        <td style={{ padding: '12px 16px', fontWeight: 500 }}>{ex.exception_type}</td>
                        <td style={{ padding: '12px 16px' }}>
                          <span style={{
                            padding: '2px 8px',
                            borderRadius: '4px',
                            fontSize: '0.75rem',
                            background: ex.status === 'APPROVED' ? 'rgba(34,197,94,0.1)' : (ex.status === 'PENDING' ? 'rgba(234,179,8,0.1)' : 'rgba(239,68,68,0.1)'),
                            color: ex.status === 'APPROVED' ? '#4ade80' : (ex.status === 'PENDING' ? '#facc15' : '#f87171'),
                            fontWeight: 'bold',
                          }}>
                            {ex.status}
                          </span>
                        </td>
                        <td style={{ padding: '12px 16px' }}>{ex.requester}</td>
                        <td style={{ padding: '12px 16px' }}>{ex.approver || '-'}</td>
                        <td style={{ padding: '12px 16px', textAlign: 'right' }}>
                          {ex.status === 'PENDING' && (
                            <div style={{ display: 'flex', gap: '6px', justifyContent: 'flex-end' }}>
                              <button
                                onClick={() => handleDecideException(ex.id, 'APPROVE')}
                                style={{ padding: '4px 8px', background: '#15803d', border: 'none', borderRadius: '4px', color: 'white', cursor: 'pointer', fontSize: '0.75rem' }}
                              >
                                Approve
                              </button>
                              <button
                                onClick={() => handleDecideException(ex.id, 'REJECT')}
                                style={{ padding: '4px 8px', background: '#b91c1c', border: 'none', borderRadius: '4px', color: 'white', cursor: 'pointer', fontSize: '0.75rem' }}
                              >
                                Reject
                              </button>
                            </div>
                          )}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* TAB 5: SECURITY DEBT & VELOCITY */}
        {activeTab === 'debt' && (
          <div>
            <div style={{ background: '#1e293b', padding: '24px', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.05)', marginBottom: '24px' }}>
              <h2 style={{ margin: '0 0 16px 0', fontSize: '1.2rem', color: 'white' }}>Security Debt Aging Breakdown</h2>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: '16px' }}>
                {Object.entries(debtReport?.aging_distribution || { '0-7d': 0, '8-30d': 0, '31-90d': 0, '91-180d': 0, '180+d': 0 }).map(([bucket, count]) => (
                  <div key={bucket} style={{ background: '#0f172a', padding: '16px', borderRadius: '6px', textAlign: 'center' }}>
                    <span style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Age: {bucket}</span>
                    <div style={{ fontSize: '1.6rem', fontWeight: 'bold', color: bucket === '180+d' ? '#ef4444' : 'white', marginTop: '4px' }}>
                      {count}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div style={{ background: '#1e293b', padding: '24px', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.05)' }}>
              <h2 style={{ margin: '0 0 16px 0', fontSize: '1.2rem', color: 'white' }}>Remediation Velocity Breakdown</h2>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '16px' }}>
                <div style={{ background: '#0f172a', padding: '16px', borderRadius: '6px' }}>
                  <span style={{ color: '#94a3b8', fontSize: '0.8rem' }}>Mean Time to Remediate (MTTR)</span>
                  <div style={{ fontSize: '1.5rem', fontWeight: 'bold', color: 'white', marginTop: '6px' }}>
                    {velocityReport?.mean_time_to_remediate_days?.toFixed(1) ?? '0.0'} days
                  </div>
                </div>
                <div style={{ background: '#0f172a', padding: '16px', borderRadius: '6px' }}>
                  <span style={{ color: '#94a3b8', fontSize: '0.8rem' }}>Mean Time to Verify (MTTV)</span>
                  <div style={{ fontSize: '1.5rem', fontWeight: 'bold', color: 'white', marginTop: '6px' }}>
                    {velocityReport?.mean_time_to_verify_days?.toFixed(1) ?? '0.0'} days
                  </div>
                </div>
                <div style={{ background: '#0f172a', padding: '16px', borderRadius: '6px' }}>
                  <span style={{ color: '#94a3b8', fontSize: '0.8rem' }}>Mean Time to Acknowledge (MTTA)</span>
                  <div style={{ fontSize: '1.5rem', fontWeight: 'bold', color: 'white', marginTop: '6px' }}>
                    {velocityReport?.mean_time_to_acknowledge_days?.toFixed(1) ?? '0.0'} days
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* TAB 6: PROGRAM POSTURE & GOVERNANCE */}
        {activeTab === 'posture' && (
          <div>
            <div style={{ background: '#1e293b', padding: '24px', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.05)', marginBottom: '24px' }}>
              <h2 style={{ margin: '0 0 16px 0', fontSize: '1.2rem', color: 'white' }}>Strategic Governance Recommendations</h2>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {(postureReport?.key_recommendations || ['Maintain proactive continuous discovery and timely SLA verification.']).map((rec, i) => (
                  <div key={i} style={{ display: 'flex', alignItems: 'center', gap: '10px', background: '#0f172a', padding: '12px 16px', borderRadius: '6px' }}>
                    <CheckCircle2 size={16} color="#22c55e" />
                    <span style={{ fontSize: '0.85rem', color: '#cbd5e1' }}>{rec}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Assign Modal */}
      {showAssignModal && selectedIssue && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.7)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 100 }}>
          <div style={{ background: '#1e293b', padding: '24px', borderRadius: '8px', width: '400px', border: '1px solid rgba(255,255,255,0.1)' }}>
            <h3 style={{ margin: '0 0 16px 0', color: 'white' }}>Assign Issue</h3>
            <form onSubmit={handleAssignSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <input
                type="text"
                placeholder="Assignee (e.g. alice@acme.corp)"
                value={assigneeTarget}
                onChange={(e) => setAssigneeTarget(e.target.value)}
                required
                style={{ padding: '8px 12px', background: '#0f172a', border: '1px solid rgba(255,255,255,0.1)', color: 'white', borderRadius: '4px' }}
              />
              <input
                type="text"
                placeholder="Team Name (e.g. Identity & Auth)"
                value={assignTeam}
                onChange={(e) => setAssignTeam(e.target.value)}
                style={{ padding: '8px 12px', background: '#0f172a', border: '1px solid rgba(255,255,255,0.1)', color: 'white', borderRadius: '4px' }}
              />
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px', marginTop: '8px' }}>
                <button
                  type="button"
                  onClick={() => setShowAssignModal(false)}
                  style={{ padding: '6px 12px', background: 'transparent', border: '1px solid rgba(255,255,255,0.1)', color: 'white', borderRadius: '4px', cursor: 'pointer' }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  style={{ padding: '6px 16px', background: '#3b82f6', border: 'none', color: 'white', borderRadius: '4px', cursor: 'pointer' }}
                >
                  Assign
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* New Task Modal */}
      {showNewTaskModal && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.7)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 100 }}>
          <div style={{ background: '#1e293b', padding: '24px', borderRadius: '8px', width: '450px', border: '1px solid rgba(255,255,255,0.1)' }}>
            <h3 style={{ margin: '0 0 16px 0', color: 'white' }}>Create Remediation Task</h3>
            <form onSubmit={handleCreateTask} style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <input
                type="text"
                placeholder="Linked Issue ID"
                value={newTaskIssueId}
                onChange={(e) => setNewTaskIssueId(e.target.value)}
                required
                style={{ padding: '8px 12px', background: '#0f172a', border: '1px solid rgba(255,255,255,0.1)', color: 'white', borderRadius: '4px' }}
              />
              <input
                type="text"
                placeholder="Task Title (e.g. Patch JWT Verification Routine)"
                value={newTaskTitle}
                onChange={(e) => setNewTaskTitle(e.target.value)}
                required
                style={{ padding: '8px 12px', background: '#0f172a', border: '1px solid rgba(255,255,255,0.1)', color: 'white', borderRadius: '4px' }}
              />
              <input
                type="text"
                placeholder="Assignee Engineer"
                value={newTaskAssignee}
                onChange={(e) => setNewTaskAssignee(e.target.value)}
                style={{ padding: '8px 12px', background: '#0f172a', border: '1px solid rgba(255,255,255,0.1)', color: 'white', borderRadius: '4px' }}
              />
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px', marginTop: '8px' }}>
                <button
                  type="button"
                  onClick={() => setShowNewTaskModal(false)}
                  style={{ padding: '6px 12px', background: 'transparent', border: '1px solid rgba(255,255,255,0.1)', color: 'white', borderRadius: '4px', cursor: 'pointer' }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  style={{ padding: '6px 16px', background: '#3b82f6', border: 'none', color: 'white', borderRadius: '4px', cursor: 'pointer' }}
                >
                  Create Task
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Exception Request Modal */}
      {showExceptionModal && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.7)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 100 }}>
          <div style={{ background: '#1e293b', padding: '24px', borderRadius: '8px', width: '500px', border: '1px solid rgba(255,255,255,0.1)' }}>
            <h3 style={{ margin: '0 0 16px 0', color: 'white' }}>Request Security Exception</h3>
            <form onSubmit={handleRequestException} style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <input
                type="text"
                placeholder="Security Issue ID"
                value={reqIssueId}
                onChange={(e) => setReqIssueId(e.target.value)}
                required
                style={{ padding: '8px 12px', background: '#0f172a', border: '1px solid rgba(255,255,255,0.1)', color: 'white', borderRadius: '4px' }}
              />
              <select
                value={reqType}
                onChange={(e) => setReqType(e.target.value)}
                style={{ padding: '8px 12px', background: '#0f172a', border: '1px solid rgba(255,255,255,0.1)', color: 'white', borderRadius: '4px' }}
              >
                <option value="RISK_ACCEPTED">Risk Accepted</option>
                <option value="COMPENSATING_CONTROL">Compensating Control in Place</option>
                <option value="FALSE_POSITIVE">False Positive Assertion</option>
                <option value="THIRD_PARTY_DEPENDENCY">Third-Party Upstream Dependency</option>
              </select>
              <textarea
                placeholder="Business justification and rationale..."
                value={reqJustification}
                onChange={(e) => setReqJustification(e.target.value)}
                required
                rows={3}
                style={{ padding: '8px 12px', background: '#0f172a', border: '1px solid rgba(255,255,255,0.1)', color: 'white', borderRadius: '4px' }}
              />
              <textarea
                placeholder="Compensating security controls (e.g. WAF rules, IP restriction)..."
                value={reqControls}
                onChange={(e) => setReqControls(e.target.value)}
                rows={2}
                style={{ padding: '8px 12px', background: '#0f172a', border: '1px solid rgba(255,255,255,0.1)', color: 'white', borderRadius: '4px' }}
              />
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px', marginTop: '8px' }}>
                <button
                  type="button"
                  onClick={() => setShowExceptionModal(false)}
                  style={{ padding: '6px 12px', background: 'transparent', border: '1px solid rgba(255,255,255,0.1)', color: 'white', borderRadius: '4px', cursor: 'pointer' }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  style={{ padding: '6px 16px', background: '#d97706', border: 'none', color: 'white', borderRadius: '4px', cursor: 'pointer' }}
                >
                  Submit Request
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
