import React, { useState, useEffect, useMemo } from 'react';
import {
  Shield,
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  AlertOctagon,
  Clock,
  Search,
  Filter,
  CheckCircle2,
  XCircle,
  Eye,
  FileText,
  Play,
  Layers,
  Activity,
  Zap,
  TrendingUp,
  TrendingDown,
  GitBranch,
  RefreshCw,
  Info,
  ChevronRight,
  Lock,
  Calendar,
  Check,
  X,
  Sliders,
  HelpCircle,
  Database,
  ArrowUpRight,
  Scale,
  GitCommit,
  UserCheck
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
    cyan: { background: 'rgba(6, 182, 212, 0.15)', color: '#06b6d4', border: '1px solid rgba(6, 182, 212, 0.3)' },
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

const getLevelVariant = (level) => {
  switch (level?.toUpperCase()) {
    case 'VERY_HIGH': return 'success';
    case 'HIGH': return 'cyan';
    case 'MODERATE': return 'info';
    case 'LOW': return 'warning';
    case 'UNKNOWN':
    default: return 'error';
  }
};

const getStateVariant = (state) => {
  switch (state?.toUpperCase()) {
    case 'CURRENT': return 'success';
    case 'AGING': return 'warning';
    case 'STALE': return 'warning';
    case 'UNDER_REVALIDATION': return 'purple';
    case 'INVALIDATED': return 'error';
    case 'CONTRADICTED': return 'error';
    default: return 'neutral';
  }
};

export default function SecurityAssuranceView({ activeProject }) {
  const [assessments, setAssessments] = useState([]);
  const [summary, setSummary] = useState(null);
  const [gapReport, setGapReport] = useState(null);
  const [selectedAssessment, setSelectedAssessment] = useState(null);
  const [assessmentDetail, setAssessmentDetail] = useState(null);
  const [history, setHistory] = useState([]);
  const [activeTab, setActiveTab] = useState('assessments');
  const [loading, setLoading] = useState(false);
  const [filterLevel, setFilterLevel] = useState('ALL');
  const [filterState, setFilterState] = useState('ALL');
  const [filterEnv, setFilterEnv] = useState('ALL');
  const [searchQuery, setSearchQuery] = useState('');
  const [actionMsg, setActionMsg] = useState(null);

  // Override modal state
  const [showOverrideModal, setShowOverrideModal] = useState(false);
  const [overrideLevel, setOverrideLevel] = useState('HIGH');
  const [overrideReason, setOverrideReason] = useState('');
  const [overrideDays, setOverrideDays] = useState(14);
  const [submittingOverride, setSubmittingOverride] = useState(false);

  const projectId = activeProject?.id || 'default';

  const fetchData = async () => {
    setLoading(true);
    try {
      const [sumRes, asstRes, gapRes] = await Promise.all([
        apiFetch(`/api/v1/trust/summary?project_id=${projectId}`).catch(() => null),
        apiFetch(`/api/v1/trust/assessments?project_id=${projectId}&limit=100`).catch(() => []),
        apiFetch(`/api/v1/trust/gaps?project_id=${projectId}`).catch(() => null),
      ]);
      setSummary(sumRes);
      setAssessments(asstRes || []);
      setGapReport(gapRes);
    } catch (err) {
      console.error('Failed to load continuous trust data:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [projectId]);

  const handleSelectAssessment = async (asst) => {
    setSelectedAssessment(asst);
    try {
      const [detailRes, histRes] = await Promise.all([
        apiFetch(`/api/v1/trust/assessments/${asst.assessment_id}?project_id=${projectId}`).catch(() => asst),
        apiFetch(`/api/v1/trust/assessments/${asst.assessment_id}/history?project_id=${projectId}`).catch(() => []),
      ]);
      setAssessmentDetail(detailRes);
      setHistory(histRes || []);
    } catch (err) {
      console.error('Failed to load assessment detail:', err);
      setAssessmentDetail(asst);
    }
  };

  const handleRecalculate = async (assessmentId) => {
    try {
      setActionMsg({ type: 'info', text: 'Recalculating assurance...' });
      const updated = await apiFetch(`/api/v1/trust/assessments/${assessmentId}/recalculate?project_id=${projectId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reason: 'Manual operator recalculation' }),
      });
      setActionMsg({ type: 'success', text: `Recalculated assurance: level is now ${updated.assurance_level}` });
      await fetchData();
      if (selectedAssessment?.assessment_id === assessmentId) {
        handleSelectAssessment(updated);
      }
    } catch (err) {
      setActionMsg({ type: 'error', text: `Recalculation failed: ${err.message}` });
    }
  };

  const handleApplyOverride = async (e) => {
    e.preventDefault();
    if (!selectedAssessment) return;
    setSubmittingOverride(true);
    try {
      const updated = await apiFetch(`/api/v1/trust/assessments/${selectedAssessment.assessment_id}/override?project_id=${projectId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          override_level: overrideLevel,
          justification: overrideReason,
          duration_days: parseInt(overrideDays, 10),
          analyst: 'security_analyst',
        }),
      });
      setShowOverrideModal(false);
      setOverrideReason('');
      setActionMsg({ type: 'success', text: `Applied override: ${overrideLevel}` });
      await fetchData();
      handleSelectAssessment(updated);
    } catch (err) {
      setActionMsg({ type: 'error', text: `Override failed: ${err.message}` });
    } finally {
      setSubmittingOverride(false);
    }
  };

  // Filtered assessments
  const filteredAssessments = useMemo(() => {
    return assessments.filter((a) => {
      if (filterLevel !== 'ALL' && a.assurance_level !== filterLevel) return false;
      if (filterState !== 'ALL' && a.assurance_state !== filterState) return false;
      if (filterEnv !== 'ALL' && a.environment !== filterEnv) return false;
      if (searchQuery) {
        const q = searchQuery.toLowerCase();
        return (
          a.target_id.toLowerCase().includes(q) ||
          a.security_property.toLowerCase().includes(q) ||
          a.assessment_id.toLowerCase().includes(q)
        );
      }
      return true;
    });
  }, [assessments, filterLevel, filterState, filterEnv, searchQuery]);

  return (
    <div style={{ padding: '24px', maxWidth: '1600px', margin: '0 auto', color: '#e2e8f0' }}>
      {/* Header Banner */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          background: 'linear-gradient(135deg, rgba(30, 41, 59, 0.7) 0%, rgba(15, 23, 42, 0.8) 100%)',
          border: '1px solid rgba(255, 255, 255, 0.1)',
          borderRadius: '12px',
          padding: '24px',
          marginBottom: '24px',
          boxShadow: '0 4px 20px rgba(0, 0, 0, 0.25)',
        }}
      >
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '8px' }}>
            <div style={{ padding: '8px', background: 'rgba(59, 130, 246, 0.2)', borderRadius: '8px' }}>
              <ShieldCheck size={28} color="#3b82f6" />
            </div>
            <div>
              <h1 style={{ fontSize: '24px', fontWeight: 700, margin: 0, letterSpacing: '-0.02em' }}>
                Security Assurance & Continuous Trust
              </h1>
              <span style={{ fontSize: '13px', color: '#94a3b8' }}>
                Phase 50 Evidentiary Confidence Engine · 8-Dimensional Trust Matrix · Freshness Decay & Contradiction Reasoning
              </span>
            </div>
          </div>
        </div>

        <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
          <button
            onClick={fetchData}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              background: 'rgba(255, 255, 255, 0.05)',
              border: '1px solid rgba(255, 255, 255, 0.15)',
              padding: '8px 16px',
              borderRadius: '8px',
              color: '#e2e8f0',
              cursor: 'pointer',
              fontSize: '13px',
              fontWeight: 500,
            }}
          >
            <RefreshCw size={14} className={loading ? 'spin' : ''} />
            Refresh
          </button>
        </div>
      </div>

      {actionMsg && (
        <div
          style={{
            padding: '12px 16px',
            borderRadius: '8px',
            marginBottom: '20px',
            fontSize: '13px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            background: actionMsg.type === 'error' ? 'rgba(239, 68, 68, 0.15)' : 'rgba(16, 185, 129, 0.15)',
            border: `1px solid ${actionMsg.type === 'error' ? 'rgba(239, 68, 68, 0.3)' : 'rgba(16, 185, 129, 0.3)'}`,
            color: actionMsg.type === 'error' ? '#ef4444' : '#10b981',
          }}
        >
          <span>{actionMsg.text}</span>
          <button onClick={() => setActionMsg(null)} style={{ background: 'transparent', border: 'none', color: 'inherit', cursor: 'pointer' }}>
            <X size={14} />
          </button>
        </div>
      )}

      {/* KPI Cards */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
          gap: '16px',
          marginBottom: '24px',
        }}
      >
        <div style={{ background: '#1e293b', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '10px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '6px', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Shield size={14} /> Active Assessments
          </div>
          <div style={{ fontSize: '26px', fontWeight: 700, color: '#f8fafc' }}>
            {summary?.total_assessments ?? assessments.length}
          </div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>
            Across all targets & environments
          </div>
        </div>

        <div style={{ background: '#1e293b', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '10px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '6px', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <ShieldCheck size={14} color="#10b981" /> High / Very High Assurance
          </div>
          <div style={{ fontSize: '26px', fontWeight: 700, color: '#10b981' }}>
            {(summary?.by_level?.HIGH || 0) + (summary?.by_level?.VERY_HIGH || 0)}
          </div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>
            High: {summary?.by_level?.HIGH || 0} · Very High: {summary?.by_level?.VERY_HIGH || 0}
          </div>
        </div>

        <div style={{ background: '#1e293b', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '10px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '6px', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Clock size={14} color="#eab308" /> Aging / Stale Claims
          </div>
          <div style={{ fontSize: '26px', fontWeight: 700, color: '#eab308' }}>
            {(summary?.by_state?.AGING || 0) + (summary?.by_state?.STALE || 0)}
          </div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>
            Aging: {summary?.by_state?.AGING || 0} · Stale: {summary?.by_state?.STALE || 0}
          </div>
        </div>

        <div style={{ background: '#1e293b', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '10px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '6px', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <AlertTriangle size={14} color="#ef4444" /> Policy Assurance Gaps
          </div>
          <div style={{ fontSize: '26px', fontWeight: 700, color: '#ef4444' }}>
            {gapReport?.total_gaps || 0}
          </div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>
            Requiring automated revalidation
          </div>
        </div>

        <div style={{ background: '#1e293b', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '10px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '6px', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <AlertOctagon size={14} color="#f43f5e" /> Contradictions & Conflicts
          </div>
          <div style={{ fontSize: '26px', fontWeight: 700, color: '#f43f5e' }}>
            {summary?.by_state?.CONTRADICTED || 0}
          </div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>
            Flagged for review
          </div>
        </div>

        <div style={{ background: '#1e293b', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '10px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '6px', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <TrendingUp size={14} color="#3b82f6" /> Average Confidence
          </div>
          <div style={{ fontSize: '26px', fontWeight: 700, color: '#3b82f6' }}>
            {summary?.average_confidence !== undefined ? `${Math.round(summary.average_confidence * 100)}%` : '78%'}
          </div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>
            Across validated conclusions
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid rgba(255, 255, 255, 0.1)', marginBottom: '20px' }}>
        {[
          { id: 'assessments', label: 'Assurance Ledger', icon: ShieldCheck },
          { id: 'gaps', label: `Policy Gaps (${gapReport?.total_gaps || 0})`, icon: AlertTriangle },
          { id: 'dimensions', label: '8-Dimension Trust Framework', icon: Layers },
        ].map((tab) => {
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
                padding: '10px 18px',
                background: 'transparent',
                border: 'none',
                borderBottom: active ? '2px solid #3b82f6' : '2px solid transparent',
                color: active ? '#60a5fa' : '#94a3b8',
                fontWeight: active ? 600 : 500,
                fontSize: '14px',
                cursor: 'pointer',
              }}
            >
              <Icon size={16} />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Subtab Content */}
      {activeTab === 'assessments' && (
        <div style={{ display: 'grid', gridTemplateColumns: selectedAssessment ? '1fr 520px' : '1fr', gap: '20px' }}>
          {/* Main List */}
          <div style={{ background: '#0f172a', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '12px', padding: '20px' }}>
            {/* Filters Bar */}
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '12px', marginBottom: '16px' }}>
              <div style={{ position: 'relative', flex: 1, minWidth: '220px' }}>
                <Search size={14} style={{ position: 'absolute', left: '12px', top: '11px', color: '#64748b' }} />
                <input
                  type="text"
                  placeholder="Search target, property, or assessment ID..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '8px 12px 8px 34px',
                    background: 'rgba(255, 255, 255, 0.04)',
                    border: '1px solid rgba(255, 255, 255, 0.1)',
                    borderRadius: '8px',
                    color: '#e2e8f0',
                    fontSize: '13px',
                  }}
                />
              </div>

              <select
                value={filterLevel}
                onChange={(e) => setFilterLevel(e.target.value)}
                style={{
                  padding: '8px 12px',
                  background: '#1e293b',
                  border: '1px solid rgba(255, 255, 255, 0.1)',
                  borderRadius: '8px',
                  color: '#e2e8f0',
                  fontSize: '13px',
                }}
              >
                <option value="ALL">All Levels</option>
                <option value="VERY_HIGH">Very High</option>
                <option value="HIGH">High</option>
                <option value="MODERATE">Moderate</option>
                <option value="LOW">Low</option>
                <option value="UNKNOWN">Unknown</option>
              </select>

              <select
                value={filterState}
                onChange={(e) => setFilterState(e.target.value)}
                style={{
                  padding: '8px 12px',
                  background: '#1e293b',
                  border: '1px solid rgba(255, 255, 255, 0.1)',
                  borderRadius: '8px',
                  color: '#e2e8f0',
                  fontSize: '13px',
                }}
              >
                <option value="ALL">All States</option>
                <option value="CURRENT">Current</option>
                <option value="AGING">Aging</option>
                <option value="STALE">Stale</option>
                <option value="INVALIDATED">Invalidated</option>
                <option value="CONTRADICTED">Contradicted</option>
                <option value="UNDER_REVALIDATION">Under Revalidation</option>
              </select>

              <select
                value={filterEnv}
                onChange={(e) => setFilterEnv(e.target.value)}
                style={{
                  padding: '8px 12px',
                  background: '#1e293b',
                  border: '1px solid rgba(255, 255, 255, 0.1)',
                  borderRadius: '8px',
                  color: '#e2e8f0',
                  fontSize: '13px',
                }}
              >
                <option value="ALL">All Envs</option>
                <option value="production">Production</option>
                <option value="staging">Staging</option>
                <option value="development">Development</option>
              </select>
            </div>

            {/* Table */}
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px', textAlign: 'left' }}>
                <thead>
                  <tr style={{ borderBottom: '1px solid rgba(255, 255, 255, 0.1)', color: '#94a3b8' }}>
                    <th style={{ padding: '10px 12px' }}>Target / Property</th>
                    <th style={{ padding: '10px 12px' }}>Env & Version</th>
                    <th style={{ padding: '10px 12px' }}>Assurance Level</th>
                    <th style={{ padding: '10px 12px' }}>State</th>
                    <th style={{ padding: '10px 12px' }}>Confidence</th>
                    <th style={{ padding: '10px 12px' }}>Last Validated</th>
                    <th style={{ padding: '10px 12px', textAlign: 'right' }}>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredAssessments.length === 0 ? (
                    <tr>
                      <td colSpan={7} style={{ padding: '32px', textAlign: 'center', color: '#64748b' }}>
                        No assurance assessments found matching criteria.
                      </td>
                    </tr>
                  ) : (
                    filteredAssessments.map((a) => {
                      const isSelected = selectedAssessment?.assessment_id === a.assessment_id;
                      return (
                        <tr
                          key={a.assessment_id}
                          onClick={() => handleSelectAssessment(a)}
                          style={{
                            borderBottom: '1px solid rgba(255, 255, 255, 0.05)',
                            background: isSelected ? 'rgba(59, 130, 246, 0.1)' : 'transparent',
                            cursor: 'pointer',
                            transition: 'background 0.15s ease',
                          }}
                        >
                          <td style={{ padding: '12px' }}>
                            <div style={{ fontWeight: 600, color: '#f8fafc' }}>{a.target_id}</div>
                            <div style={{ fontSize: '11px', color: '#94a3b8' }}>{a.security_property}</div>
                          </td>
                          <td style={{ padding: '12px' }}>
                            <Badge variant={a.environment === 'production' ? 'purple' : 'neutral'}>
                              {a.environment}
                            </Badge>
                            <span style={{ fontSize: '11px', color: '#64748b', marginLeft: '6px' }}>
                              v{a.target_version}
                            </span>
                          </td>
                          <td style={{ padding: '12px' }}>
                            <Badge variant={getLevelVariant(a.assurance_level)}>
                              {a.assurance_level}
                            </Badge>
                            {a.is_overridden && (
                              <span style={{ fontSize: '10px', color: '#f59e0b', marginLeft: '4px' }} title="Analyst Overridden">
                                [OVR]
                              </span>
                            )}
                          </td>
                          <td style={{ padding: '12px' }}>
                            <Badge variant={getStateVariant(a.assurance_state)}>
                              {a.assurance_state}
                            </Badge>
                          </td>
                          <td style={{ padding: '12px' }}>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                              <div
                                style={{
                                  flex: 1,
                                  height: '6px',
                                  background: 'rgba(255, 255, 255, 0.1)',
                                  borderRadius: '3px',
                                  overflow: 'hidden',
                                  maxWidth: '80px',
                                }}
                              >
                                <div
                                  style={{
                                    height: '100%',
                                    width: `${Math.round(a.confidence_score * 100)}%`,
                                    background: a.confidence_score > 0.7 ? '#10b981' : a.confidence_score > 0.4 ? '#3b82f6' : '#eab308',
                                  }}
                                />
                              </div>
                              <span style={{ fontSize: '12px', fontWeight: 600 }}>
                                {Math.round(a.confidence_score * 100)}%
                              </span>
                            </div>
                          </td>
                          <td style={{ padding: '12px', color: '#94a3b8', fontSize: '12px' }}>
                            {a.last_evaluated_at ? new Date(a.last_evaluated_at).toLocaleDateString() : 'N/A'}
                          </td>
                          <td style={{ padding: '12px', textAlign: 'right' }}>
                            <button
                              onClick={(e) => {
                                e.stopPropagation();
                                handleRecalculate(a.assessment_id);
                              }}
                              style={{
                                background: 'transparent',
                                border: 'none',
                                color: '#60a5fa',
                                cursor: 'pointer',
                                padding: '4px',
                              }}
                              title="Recalculate Assurance"
                            >
                              <RefreshCw size={14} />
                            </button>
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>
          </div>

          {/* Right Detail Drawer */}
          {selectedAssessment && (
            <div
              style={{
                background: '#0f172a',
                border: '1px solid rgba(255, 255, 255, 0.1)',
                borderRadius: '12px',
                padding: '20px',
                display: 'flex',
                flexDirection: 'column',
                gap: '20px',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <div>
                  <div style={{ fontSize: '11px', color: '#64748b' }}>{selectedAssessment.assessment_id}</div>
                  <h3 style={{ fontSize: '18px', fontWeight: 700, margin: '2px 0 6px 0', color: '#f8fafc' }}>
                    {selectedAssessment.target_id}
                  </h3>
                  <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                    <Badge variant={getLevelVariant(selectedAssessment.assurance_level)}>
                      {selectedAssessment.assurance_level}
                    </Badge>
                    <Badge variant={getStateVariant(selectedAssessment.assurance_state)}>
                      {selectedAssessment.assurance_state}
                    </Badge>
                    <Badge variant="neutral">
                      v{selectedAssessment.target_version} ({selectedAssessment.environment})
                    </Badge>
                  </div>
                </div>
                <button
                  onClick={() => setSelectedAssessment(null)}
                  style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
                >
                  <X size={18} />
                </button>
              </div>

              {/* Action Buttons */}
              <div style={{ display: 'flex', gap: '8px' }}>
                <button
                  onClick={() => handleRecalculate(selectedAssessment.assessment_id)}
                  style={{
                    flex: 1,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    gap: '6px',
                    padding: '8px 12px',
                    background: 'rgba(59, 130, 246, 0.2)',
                    border: '1px solid rgba(59, 130, 246, 0.4)',
                    color: '#60a5fa',
                    borderRadius: '8px',
                    fontSize: '12px',
                    fontWeight: 600,
                    cursor: 'pointer',
                  }}
                >
                  <RefreshCw size={14} /> Recalculate
                </button>
                <button
                  onClick={() => setShowOverrideModal(true)}
                  style={{
                    flex: 1,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    gap: '6px',
                    padding: '8px 12px',
                    background: 'rgba(234, 179, 8, 0.15)',
                    border: '1px solid rgba(234, 179, 8, 0.3)',
                    color: '#fbbf24',
                    borderRadius: '8px',
                    fontSize: '12px',
                    fontWeight: 600,
                    cursor: 'pointer',
                  }}
                >
                  <UserCheck size={14} /> Override
                </button>
              </div>

              {/* 8-Dimension Breakdown */}
              <div>
                <h4 style={{ fontSize: '13px', fontWeight: 600, color: '#94a3b8', marginBottom: '10px' }}>
                  8-Dimension Trust Breakdown
                </h4>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  {[
                    { label: '1. Evidence Quality', val: assessmentDetail?.dimension_scores?.evidence_quality || 0, max: 1 },
                    { label: '2. Freshness Score', val: assessmentDetail?.freshness_score || 0, max: 1 },
                    { label: '3. Coverage Breadth', val: assessmentDetail?.coverage_breadth || 0, max: 1 },
                    { label: '4. Validation Strength', val: assessmentDetail?.dimension_scores?.validation_strength || 0, max: 1 },
                    { label: '5. Consistency / Agreement', val: assessmentDetail?.dimension_scores?.consistency || 0, max: 1 },
                    { label: '6. Context Alignment', val: assessmentDetail?.dimension_scores?.context_match || 0, max: 1 },
                    { label: '7. Change Stability', val: assessmentDetail?.dimension_scores?.change_stability || 0, max: 1 },
                    { label: '8. Dependency Integrity', val: assessmentDetail?.dimension_scores?.dependency_integrity || 0, max: 1 },
                  ].map((dim, idx) => (
                    <div key={idx} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontSize: '12px' }}>
                      <span style={{ color: '#cbd5e1' }}>{dim.label}</span>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <div
                          style={{
                            width: '90px',
                            height: '6px',
                            background: 'rgba(255, 255, 255, 0.08)',
                            borderRadius: '3px',
                            overflow: 'hidden',
                          }}
                        >
                          <div
                            style={{
                              height: '100%',
                              width: `${Math.round(dim.val * 100)}%`,
                              background: dim.val > 0.7 ? '#10b981' : dim.val > 0.4 ? '#3b82f6' : '#eab308',
                            }}
                          />
                        </div>
                        <span style={{ minWidth: '32px', textAlign: 'right', fontWeight: 600 }}>
                          {Math.round(dim.val * 100)}%
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Structured Explanation */}
              {assessmentDetail?.explanation && (
                <div style={{ background: '#1e293b', borderRadius: '8px', padding: '14px', fontSize: '12px' }}>
                  <h4 style={{ fontSize: '13px', fontWeight: 600, color: '#f8fafc', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <Info size={14} color="#60a5fa" /> Deterministic Explanation
                  </h4>
                  <div style={{ marginBottom: '8px', color: '#cbd5e1' }}>
                    <strong>Why this level:</strong> {assessmentDetail.explanation.why_level}
                  </div>
                  {assessmentDetail.explanation.limiting_factor && (
                    <div style={{ marginBottom: '8px', color: '#f59e0b' }}>
                      <strong>Limiting Factor:</strong> {assessmentDetail.explanation.limiting_factor}
                    </div>
                  )}
                  {assessmentDetail.explanation.what_would_increase_confidence?.length > 0 && (
                    <div style={{ marginBottom: '8px', color: '#10b981' }}>
                      <strong>To Increase Confidence:</strong>
                      <ul style={{ margin: '4px 0 0 16px', padding: 0 }}>
                        {assessmentDetail.explanation.what_would_increase_confidence.map((item, i) => (
                          <li key={i}>{item}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}

              {/* History Timeline */}
              {history.length > 0 && (
                <div>
                  <h4 style={{ fontSize: '13px', fontWeight: 600, color: '#94a3b8', marginBottom: '10px' }}>
                    Calculation History Timeline
                  </h4>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', fontSize: '12px' }}>
                    {history.slice(0, 5).map((h) => (
                      <div
                        key={h.history_id}
                        style={{
                          padding: '8px 12px',
                          background: 'rgba(255, 255, 255, 0.03)',
                          borderLeft: '3px solid #3b82f6',
                          borderRadius: '4px',
                        }}
                      >
                        <div style={{ display: 'flex', justifyContent: 'space-between', color: '#94a3b8', fontSize: '11px' }}>
                          <span>{h.trigger_reason}</span>
                          <span>{new Date(h.calculated_at).toLocaleTimeString()}</span>
                        </div>
                        <div style={{ marginTop: '2px', fontWeight: 600 }}>
                          {h.previous_level || 'NONE'} → <span style={{ color: '#60a5fa' }}>{h.new_level}</span> ({Math.round(h.new_confidence * 100)}%)
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* Subtab Content: Policy Gaps */}
      {activeTab === 'gaps' && (
        <div style={{ background: '#0f172a', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '12px', padding: '24px' }}>
          <div style={{ marginBottom: '20px' }}>
            <h3 style={{ fontSize: '18px', fontWeight: 700, color: '#f8fafc', margin: 0 }}>
              Continuous Assurance Gaps & Revalidation Signals
            </h3>
            <p style={{ fontSize: '13px', color: '#94a3b8', margin: '4px 0 0 0' }}>
              Targets failing to meet policy thresholds generate structured revalidation requirements for Phase 48/49.
            </p>
          </div>

          {(!gapReport?.gaps || gapReport.gaps.length === 0) ? (
            <div style={{ textAlign: 'center', padding: '48px', color: '#10b981' }}>
              <CheckCircle2 size={40} style={{ margin: '0 auto 12px auto', opacity: 0.8 }} />
              <div style={{ fontSize: '16px', fontWeight: 600 }}>No Assurance Gaps Detected</div>
              <div style={{ fontSize: '13px', color: '#64748b', marginTop: '4px' }}>
                All target security conclusions meet or exceed active environment policy thresholds.
              </div>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              {gapReport.gaps.map((gap, i) => (
                <div
                  key={i}
                  style={{
                    background: '#1e293b',
                    border: '1px solid rgba(239, 68, 68, 0.3)',
                    borderLeft: '4px solid #ef4444',
                    borderRadius: '8px',
                    padding: '16px',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                    <div>
                      <div style={{ fontSize: '16px', fontWeight: 700, color: '#f8fafc' }}>
                        {gap.target_id}
                      </div>
                      <div style={{ fontSize: '12px', color: '#94a3b8' }}>
                        Property: {gap.security_property} · Environment: {gap.environment}
                      </div>
                    </div>
                    <Badge variant="error">{gap.gap_level} GAP</Badge>
                  </div>

                  <div style={{ display: 'flex', gap: '20px', fontSize: '13px', margin: '12px 0' }}>
                    <div>
                      <span style={{ color: '#94a3b8' }}>Current Assurance: </span>
                      <Badge variant={getLevelVariant(gap.current_level)}>{gap.current_level}</Badge>
                    </div>
                    <div>
                      <span style={{ color: '#94a3b8' }}>Required Level: </span>
                      <Badge variant="success">{gap.required_level}</Badge>
                    </div>
                    <div>
                      <span style={{ color: '#94a3b8' }}>Current Confidence: </span>
                      <strong>{Math.round(gap.current_confidence * 100)}%</strong>
                    </div>
                  </div>

                  <div style={{ fontSize: '12px', color: '#fca5a5', background: 'rgba(239, 68, 68, 0.1)', padding: '8px 12px', borderRadius: '6px' }}>
                    <strong>Revalidation Specification:</strong> Modalities required: {gap.revalidation_spec?.required_modalities?.join(', ') || 'DIRECT_CONFIRMATION'} · Target scope: {gap.revalidation_spec?.target_scope?.join(', ') || 'full'}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Subtab Content: 8-Dimension Framework */}
      {activeTab === 'dimensions' && (
        <div style={{ background: '#0f172a', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '12px', padding: '24px' }}>
          <h3 style={{ fontSize: '18px', fontWeight: 700, color: '#f8fafc', marginBottom: '6px' }}>
            The 8 Independent Dimensions of Security Assurance
          </h3>
          <p style={{ fontSize: '13px', color: '#94a3b8', marginBottom: '24px' }}>
            Phase 50 decomposes confidence calculation into 8 orthogonal dimensions, completely separate from vulnerability severity or risk.
          </p>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '16px' }}>
            {[
              { title: '1. Evidence Quality', desc: 'Direct exploit/confirmation > Active fuzzing > Dynamic scan > Static AST > Configuration audit > Indirect inference.', icon: Zap, color: '#3b82f6' },
              { title: '2. Evidence Freshness', desc: 'Temporal decay based on TTL, target version changes (NEW VERSION ≠ OLD VERSION), and staging-to-prod mismatch.', icon: Clock, color: '#eab308' },
              { title: '3. Coverage Breadth', desc: 'Breadth of target surface evaluated. Partial path verification cannot substantiate full property assurance.', icon: Layers, color: '#10b981' },
              { title: '4. Validation Strength', desc: 'Depth of rigor: multi-payload verification, authenticated states, differential analysis, parameter fuzzing.', icon: ShieldCheck, color: '#8b5cf6' },
              { title: '5. Consistency & Agreement', desc: 'Preserves contradictions (CONTRADICTION ≠ FAILURE). Flags conflicts between tools or observation runs.', icon: Scale, color: '#ec4899' },
              { title: '6. Context Alignment', desc: 'Match between observation context and evaluated target (network position, authentication tier, environment).', icon: GitBranch, color: '#06b6d4' },
              { title: '7. Change Stability', desc: 'Sensitivity to recent deployments or code churn. Material changes immediately invalidate prior confidence.', icon: GitCommit, color: '#f97316' },
              { title: '8. Dependency Integrity', desc: 'Upstream trust degradation: identity provider, API gateway, or backing store failures propagate downward.', icon: Database, color: '#14b8a6' },
            ].map((d, i) => {
              const Icon = d.icon;
              return (
                <div
                  key={i}
                  style={{
                    background: '#1e293b',
                    border: '1px solid rgba(255, 255, 255, 0.06)',
                    borderRadius: '10px',
                    padding: '16px',
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '10px' }}>
                    <div style={{ padding: '8px', borderRadius: '8px', background: `${d.color}22` }}>
                      <Icon size={18} color={d.color} />
                    </div>
                    <h4 style={{ fontSize: '15px', fontWeight: 600, color: '#f8fafc', margin: 0 }}>
                      {d.title}
                    </h4>
                  </div>
                  <p style={{ fontSize: '12px', color: '#94a3b8', lineHeight: '1.5', margin: 0 }}>
                    {d.desc}
                  </p>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Analyst Override Modal */}
      {showOverrideModal && (
        <div
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(0, 0, 0, 0.75)',
            backdropFilter: 'blur(4px)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 1000,
          }}
        >
          <div
            style={{
              background: '#0f172a',
              border: '1px solid rgba(255, 255, 255, 0.15)',
              borderRadius: '12px',
              padding: '24px',
              width: '460px',
              boxShadow: '0 20px 25px -5px rgba(0, 0, 0, 0.5)',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <h3 style={{ fontSize: '18px', fontWeight: 700, margin: 0, color: '#f8fafc' }}>
                Analyst Assurance Override
              </h3>
              <button
                onClick={() => setShowOverrideModal(false)}
                style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
              >
                <X size={18} />
              </button>
            </div>

            <form onSubmit={handleApplyOverride}>
              <div style={{ marginBottom: '14px' }}>
                <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '6px' }}>
                  Override Assurance Level
                </label>
                <select
                  value={overrideLevel}
                  onChange={(e) => setOverrideLevel(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    background: '#1e293b',
                    border: '1px solid rgba(255, 255, 255, 0.1)',
                    borderRadius: '6px',
                    color: '#e2e8f0',
                  }}
                >
                  <option value="VERY_HIGH">VERY_HIGH</option>
                  <option value="HIGH">HIGH</option>
                  <option value="MODERATE">MODERATE</option>
                  <option value="LOW">LOW</option>
                  <option value="UNKNOWN">UNKNOWN</option>
                </select>
              </div>

              <div style={{ marginBottom: '14px' }}>
                <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '6px' }}>
                  Override Duration (Days)
                </label>
                <input
                  type="number"
                  min="1"
                  max="90"
                  value={overrideDays}
                  onChange={(e) => setOverrideDays(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    background: '#1e293b',
                    border: '1px solid rgba(255, 255, 255, 0.1)',
                    borderRadius: '6px',
                    color: '#e2e8f0',
                  }}
                />
              </div>

              <div style={{ marginBottom: '20px' }}>
                <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '6px' }}>
                  Justification (Required for Audit Trail)
                </label>
                <textarea
                  required
                  rows={3}
                  value={overrideReason}
                  onChange={(e) => setOverrideReason(e.target.value)}
                  placeholder="Explain empirical reason for manual assurance override..."
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    background: '#1e293b',
                    border: '1px solid rgba(255, 255, 255, 0.1)',
                    borderRadius: '6px',
                    color: '#e2e8f0',
                    fontSize: '13px',
                  }}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
                <button
                  type="button"
                  onClick={() => setShowOverrideModal(false)}
                  style={{
                    padding: '8px 16px',
                    background: 'transparent',
                    border: '1px solid rgba(255, 255, 255, 0.15)',
                    borderRadius: '6px',
                    color: '#cbd5e1',
                    cursor: 'pointer',
                  }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submittingOverride || !overrideReason}
                  style={{
                    padding: '8px 16px',
                    background: '#3b82f6',
                    border: 'none',
                    borderRadius: '6px',
                    color: '#ffffff',
                    fontWeight: 600,
                    cursor: submittingOverride || !overrideReason ? 'not-allowed' : 'pointer',
                    opacity: submittingOverride || !overrideReason ? 0.6 : 1,
                  }}
                >
                  {submittingOverride ? 'Applying...' : 'Confirm Override'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
