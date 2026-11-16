import React, { useState, useEffect } from 'react';
import {
  Compass,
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
  FileText,
  AlertCircle,
  Play,
  Pause,
  Target,
  ChevronRight,
  Eye,
  Crosshair,
  HelpCircle,
  GitPullRequest,
  Sparkles,
  Search,
  Plus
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

export default function MissionControlView({ activeProject }) {
  const [activeTab, setActiveTab] = useState('missions');
  const [loading, setLoading] = useState(false);
  const [missions, setMissions] = useState([]);
  const [selectedMissionId, setSelectedMissionId] = useState(null);
  const [missionDetail, setMissionDetail] = useState(null);
  const [progressData, setProgressData] = useState(null);
  const [coverageData, setCoverageData] = useState(null);
  const [unknowns, setUnknowns] = useState([]);
  const [contradictions, setContradictions] = useState([]);
  const [blindSpots, setBlindSpots] = useState([]);
  const [driftData, setDriftData] = useState(null);
  const [narrative, setNarrative] = useState(null);
  const [gateCheck, setGateCheck] = useState(null);
  const [narrativeLoading, setNarrativeLoading] = useState(false);

  const [metrics, setMetrics] = useState({
    total_missions: 0,
    active_missions: 0,
    healthy_missions: 0,
    degraded_missions: 0,
    completed_missions: 0,
    unresolved_unknowns: 0,
    unresolved_contradictions: 0,
    total_blind_spots: 0,
    overall_health: 'UNKNOWN'
  });

  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newMissionName, setNewMissionName] = useState('');
  const [newMissionDesc, setNewMissionDesc] = useState('');
  const [newMissionType, setNewMissionType] = useState('ASSESSMENT');

  const loadSummary = async () => {
    try {
      const res = await apiFetch('/api/v1/missions/summary');
      if (res) setMetrics(res);
    } catch (e) {
      console.error('Failed to load mission summary', e);
    }
  };

  const loadMissions = async () => {
    setLoading(true);
    try {
      const res = await apiFetch('/api/v1/missions');
      if (Array.isArray(res)) {
        setMissions(res);
        if (res.length > 0 && !selectedMissionId) {
          setSelectedMissionId(res[0].id);
        }
      }
    } catch (e) {
      console.error('Failed to load missions', e);
    } finally {
      setLoading(false);
    }
  };

  const loadMissionDetails = async (missionId) => {
    if (!missionId) return;
    try {
      const [det, prog, cov, unk, con, bs, drf] = await Promise.all([
        apiFetch(`/api/v1/missions/${missionId}`),
        apiFetch(`/api/v1/missions/${missionId}/progress`),
        apiFetch(`/api/v1/missions/${missionId}/coverage`),
        apiFetch(`/api/v1/missions/${missionId}/unknowns`),
        apiFetch(`/api/v1/missions/${missionId}/contradictions`),
        apiFetch(`/api/v1/missions/${missionId}/blind-spots`),
        apiFetch(`/api/v1/missions/${missionId}/drift`),
      ]);
      setMissionDetail(det);
      setProgressData(prog);
      setCoverageData(cov);
      setUnknowns(unk || []);
      setContradictions(con || []);
      setBlindSpots(bs?.blind_spots || []);
      setDriftData(drf);
    } catch (e) {
      console.error('Failed to load mission details', e);
    }
  };

  useEffect(() => {
    loadSummary();
    loadMissions();
  }, [activeProject]);

  useEffect(() => {
    if (selectedMissionId) {
      loadMissionDetails(selectedMissionId);
    }
  }, [selectedMissionId]);

  const handleCreateMission = async (e) => {
    e.preventDefault();
    try {
      const res = await apiFetch('/api/v1/missions', {
        method: 'POST',
        body: JSON.stringify({
          name: newMissionName,
          description: newMissionDesc,
          mission_type: newMissionType,
          organization_id: 'default'
        })
      });
      setShowCreateModal(false);
      setNewMissionName('');
      setNewMissionDesc('');
      loadMissions();
      loadSummary();
      if (res?.id) setSelectedMissionId(res.id);
    } catch (e) {
      console.error('Failed to create mission', e);
    }
  };

  const handleActivate = async (missionId) => {
    try {
      await apiFetch(`/api/v1/missions/${missionId}/activate`, { method: 'POST' });
      loadMissionDetails(missionId);
      loadMissions();
      loadSummary();
    } catch (e) {
      console.error('Failed to activate mission', e);
    }
  };

  const handlePause = async (missionId) => {
    try {
      await apiFetch(`/api/v1/missions/${missionId}/pause`, { method: 'POST' });
      loadMissionDetails(missionId);
      loadMissions();
      loadSummary();
    } catch (e) {
      console.error('Failed to pause mission', e);
    }
  };

  const handleCheckCompletion = async (missionId) => {
    try {
      const res = await apiFetch(`/api/v1/missions/${missionId}/completion-gate`);
      setGateCheck(res);
    } catch (e) {
      console.error('Failed to check completion gate', e);
    }
  };

  const handleComplete = async (missionId) => {
    try {
      await apiFetch(`/api/v1/missions/${missionId}/complete`, {
        method: 'POST',
        body: JSON.stringify({
          final_verdict: 'VERIFIED_COMPLETE',
          completed_by: 'operator_ui'
        })
      });
      setGateCheck(null);
      loadMissionDetails(missionId);
      loadMissions();
      loadSummary();
    } catch (e) {
      console.error('Failed to complete mission', e);
    }
  };

  const handleGenerateNarrative = async (missionId) => {
    setNarrativeLoading(true);
    try {
      const res = await apiFetch(`/api/v1/missions/${missionId}/narrative`);
      setNarrative(res);
    } catch (e) {
      console.error('Failed to generate narrative', e);
    } finally {
      setNarrativeLoading(false);
    }
  };

  const getStatusBadge = (status) => {
    switch (status) {
      case 'ACTIVE': return <Badge variant="success">Active</Badge>;
      case 'COMPLETED': return <Badge variant="info">Completed</Badge>;
      case 'PAUSED': return <Badge variant="warning">Paused</Badge>;
      case 'FAILED': return <Badge variant="error">Failed</Badge>;
      case 'ABORTED': return <Badge variant="error">Aborted</Badge>;
      default: return <Badge variant="neutral">{status}</Badge>;
    }
  };

  const getHealthBadge = (health) => {
    switch (health) {
      case 'HEALTHY': return <Badge variant="success">Healthy</Badge>;
      case 'DEGRADED': return <Badge variant="warning">Degraded</Badge>;
      case 'AT_RISK': return <Badge variant="error">At Risk</Badge>;
      case 'CRITICAL': return <Badge variant="error">Critical</Badge>;
      default: return <Badge variant="neutral">{health || 'Unknown'}</Badge>;
    }
  };

  return (
    <div style={{ padding: '24px', background: '#0a0d14', color: '#f8fafc', minHeight: '100vh', fontFamily: 'Inter, system-ui, sans-serif' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
        <div>
          <h1 style={{ fontSize: '24px', fontWeight: 700, margin: 0, display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Compass color="#38bdf8" size={28} />
            Collective Security Mission Control
          </h1>
          <p style={{ margin: '4px 0 0 0', color: '#94a3b8', fontSize: '13px' }}>
            Outcome-Oriented Coordination, Multidimensional Progress, Fail-Closed Completion & Factual Narrative (Phase 42)
          </p>
        </div>
        <div style={{ display: 'flex', gap: '12px' }}>
          <button
            onClick={() => { loadSummary(); loadMissions(); if (selectedMissionId) loadMissionDetails(selectedMissionId); }}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '8px 14px',
              background: '#1e293b',
              border: '1px solid #334155',
              borderRadius: '6px',
              color: '#f8fafc',
              fontSize: '13px',
              cursor: 'pointer'
            }}
          >
            <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
            Refresh
          </button>
          <button
            onClick={() => setShowCreateModal(true)}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '8px 14px',
              background: '#0284c7',
              border: 'none',
              borderRadius: '6px',
              color: '#fff',
              fontSize: '13px',
              fontWeight: 600,
              cursor: 'pointer'
            }}
          >
            <Plus size={16} />
            New Security Mission
          </button>
        </div>
      </div>

      {/* Invariants Banner */}
      <div style={{
        background: 'rgba(56, 189, 248, 0.05)',
        border: '1px solid rgba(56, 189, 248, 0.2)',
        borderRadius: '8px',
        padding: '10px 16px',
        marginBottom: '20px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        fontSize: '12px',
        color: '#94a3b8'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Shield size={16} color="#38bdf8" />
          <strong style={{ color: '#e2e8f0' }}>Axiomatic Invariants Enforced:</strong>
          <span>UNKNOWN ≠ SAFE</span> • <span>PROGRESS ≠ SUCCESS</span> • <span>COMPLETION ≠ VALIDATION</span> • <span>ACTIVITY ≠ PROGRESS</span>
        </div>
        <div>
          <Badge variant="cyan">FAIL-CLOSED VERIFICATION ACTIVE</Badge>
        </div>
      </div>

      {/* Top Metrics Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '16px', marginBottom: '24px' }}>
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', textTransform: 'uppercase', fontWeight: 600 }}>Total Missions</div>
          <div style={{ fontSize: '24px', fontWeight: 700, marginTop: '8px', color: '#f8fafc' }}>{metrics.total_missions}</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>{metrics.active_missions} active</div>
        </div>
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', textTransform: 'uppercase', fontWeight: 600 }}>Collective Health</div>
          <div style={{ fontSize: '24px', fontWeight: 700, marginTop: '8px', color: '#10b981' }}>{metrics.healthy_missions}</div>
          <div style={{ fontSize: '11px', color: '#eab308', marginTop: '4px' }}>{metrics.degraded_missions} degraded / at-risk</div>
        </div>
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', textTransform: 'uppercase', fontWeight: 600 }}>Active Unknowns</div>
          <div style={{ fontSize: '24px', fontWeight: 700, marginTop: '8px', color: '#eab308' }}>{metrics.unresolved_unknowns}</div>
          <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px' }}>Explicitly tracked (UNKNOWN ≠ SAFE)</div>
        </div>
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', textTransform: 'uppercase', fontWeight: 600 }}>Open Contradictions</div>
          <div style={{ fontSize: '24px', fontWeight: 700, marginTop: '8px', color: '#ef4444' }}>{metrics.unresolved_contradictions}</div>
          <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px' }}>Disputed claims requiring resolution</div>
        </div>
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', textTransform: 'uppercase', fontWeight: 600 }}>Surface Blind Spots</div>
          <div style={{ fontSize: '24px', fontWeight: 700, marginTop: '8px', color: '#c084fc' }}>{metrics.total_blind_spots}</div>
          <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px' }}>High criticality / low coverage</div>
        </div>
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', textTransform: 'uppercase', fontWeight: 600 }}>Completed Missions</div>
          <div style={{ fontSize: '24px', fontWeight: 700, marginTop: '8px', color: '#3b82f6' }}>{metrics.completed_missions}</div>
          <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px' }}>Gate verified</div>
        </div>
      </div>

      {/* Main Grid: Mission List / Selector on Left, Intelligence Workspace on Right */}
      <div style={{ display: 'grid', gridTemplateColumns: '320px 1fr', gap: '20px' }}>
        {/* Left Column: Mission Directory */}
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px', display: 'flex', flexDirection: 'column', height: 'calc(100vh - 280px)' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
            <h3 style={{ margin: 0, fontSize: '14px', fontWeight: 600, color: '#e2e8f0', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Layers size={16} color="#38bdf8" />
              Security Missions
            </h3>
            <span style={{ fontSize: '11px', color: '#64748b' }}>{missions.length} registered</span>
          </div>

          <div style={{ overflowY: 'auto', flex: 1, display: 'flex', flexDirection: 'column', gap: '8px' }}>
            {missions.length === 0 ? (
              <div style={{ padding: '24px', textAlign: 'center', color: '#64748b', fontSize: '12px' }}>
                No security missions found. Create a new mission to begin outcome-oriented coordination.
              </div>
            ) : (
              missions.map((m) => {
                const isSelected = m.id === selectedMissionId;
                return (
                  <div
                    key={m.id}
                    onClick={() => setSelectedMissionId(m.id)}
                    style={{
                      padding: '12px',
                      background: isSelected ? '#1e293b' : '#18202f',
                      border: isSelected ? '1px solid #0284c7' : '1px solid #1f2937',
                      borderRadius: '6px',
                      cursor: 'pointer',
                      transition: 'all 0.15s ease'
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '6px' }}>
                      <span style={{ fontWeight: 600, fontSize: '13px', color: isSelected ? '#38bdf8' : '#f1f5f9' }}>
                        {m.name}
                      </span>
                      {getStatusBadge(m.status)}
                    </div>
                    <div style={{ fontSize: '11px', color: '#94a3b8', marginBottom: '8px', lineClamp: 2, overflow: 'hidden' }}>
                      {m.description || 'No description provided'}
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '10px', color: '#64748b' }}>
                      <span>Type: <strong style={{ color: '#cbd5e1' }}>{m.mission_type}</strong></span>
                      <span>Health: {getHealthBadge(m.health_status)}</span>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Right Column: Mission Intelligence Workspace */}
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '20px', display: 'flex', flexDirection: 'column' }}>
          {selectedMissionId && missionDetail ? (
            <div>
              {/* Mission Header & Control Bar */}
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', paddingBottom: '16px', borderBottom: '1px solid #1f2937', marginBottom: '16px' }}>
                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '6px' }}>
                    <h2 style={{ fontSize: '18px', fontWeight: 700, margin: 0, color: '#f8fafc' }}>
                      {missionDetail.name}
                    </h2>
                    {getStatusBadge(missionDetail.status)}
                    {getHealthBadge(missionDetail.health_status)}
                    <Badge variant="purple">{missionDetail.mission_type}</Badge>
                  </div>
                  <p style={{ margin: 0, color: '#94a3b8', fontSize: '12px' }}>
                    Mission ID: <code style={{ color: '#38bdf8', fontSize: '11px' }}>{missionDetail.id}</code> • Created {new Date(missionDetail.created_at).toLocaleDateString()}
                  </p>
                </div>

                <div style={{ display: 'flex', gap: '8px' }}>
                  {missionDetail.status === 'DRAFT' && (
                    <button
                      onClick={() => handleActivate(missionDetail.id)}
                      style={{ padding: '6px 12px', background: '#10b981', border: 'none', borderRadius: '4px', color: '#fff', fontSize: '12px', fontWeight: 600, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '4px' }}
                    >
                      <Play size={14} /> Activate
                    </button>
                  )}
                  {missionDetail.status === 'ACTIVE' && (
                    <>
                      <button
                        onClick={() => handlePause(missionDetail.id)}
                        style={{ padding: '6px 12px', background: '#eab308', border: 'none', borderRadius: '4px', color: '#111827', fontSize: '12px', fontWeight: 600, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '4px' }}
                      >
                        <Pause size={14} /> Pause
                      </button>
                      <button
                        onClick={() => handleCheckCompletion(missionDetail.id)}
                        style={{ padding: '6px 12px', background: '#3b82f6', border: 'none', borderRadius: '4px', color: '#fff', fontSize: '12px', fontWeight: 600, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '4px' }}
                      >
                        <CheckCircle2 size={14} /> Complete Gate Check
                      </button>
                    </>
                  )}
                  {missionDetail.status === 'PAUSED' && (
                    <button
                      onClick={() => handleActivate(missionDetail.id)}
                      style={{ padding: '6px 12px', background: '#10b981', border: 'none', borderRadius: '4px', color: '#fff', fontSize: '12px', fontWeight: 600, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '4px' }}
                    >
                      <Play size={14} /> Resume
                    </button>
                  )}
                </div>
              </div>

              {/* Navigation Tabs */}
              <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid #1f2937', marginBottom: '20px' }}>
                {[
                  { id: 'progress', label: 'Multidimensional Progress', icon: Activity },
                  { id: 'objectives', label: `Objectives (${missionDetail.objectives?.length || 0})`, icon: Target },
                  { id: 'coverage', label: 'Coverage & Blind Spots', icon: Crosshair },
                  { id: 'unknowns', label: `Unknowns (${unknowns.length})`, icon: HelpCircle },
                  { id: 'contradictions', label: `Contradictions (${contradictions.length})`, icon: AlertTriangle },
                  { id: 'narrative', label: 'Mission Narrative', icon: FileText },
                ].map((tab) => {
                  const Icon = tab.icon;
                  const isActive = activeTab === tab.id;
                  return (
                    <button
                      key={tab.id}
                      onClick={() => setActiveTab(tab.id)}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '6px',
                        padding: '10px 14px',
                        background: 'none',
                        border: 'none',
                        borderBottom: isActive ? '2px solid #38bdf8' : '2px solid transparent',
                        color: isActive ? '#38bdf8' : '#94a3b8',
                        fontWeight: isActive ? 600 : 500,
                        fontSize: '13px',
                        cursor: 'pointer',
                        transition: 'all 0.15s ease'
                      }}
                    >
                      <Icon size={14} />
                      {tab.label}
                    </button>
                  );
                })}
              </div>

              {/* Tab 1: Multidimensional Progress */}
              {activeTab === 'progress' && progressData && (
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
                    <h3 style={{ fontSize: '15px', fontWeight: 600, margin: 0, color: '#e2e8f0' }}>
                      Composite Mission Progress: {((progressData.composite_progress || 0) * 100).toFixed(1)}%
                    </h3>
                    <Badge variant={progressData.is_converging ? 'success' : 'warning'}>
                      {progressData.is_converging ? 'CONVERGING' : 'DIVERGING / HIGH UNCERTAINTY'}
                    </Badge>
                  </div>

                  {/* Discrepancy Warnings */}
                  {progressData.operational_discrepancy && (
                    <div style={{ background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.3)', borderRadius: '6px', padding: '12px', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '10px' }}>
                      <AlertTriangle color="#ef4444" size={20} />
                      <div>
                        <strong style={{ color: '#ef4444', fontSize: '13px' }}>Operational Discrepancy Warning (Activity ≠ Progress):</strong>
                        <div style={{ color: '#cbd5e1', fontSize: '12px', marginTop: '2px' }}>
                          High operational activity ({progressData.activity_count || 0} actions) does NOT correlate with objective progress ({((progressData.composite_progress || 0) * 100).toFixed(1)}%).
                        </div>
                      </div>
                    </div>
                  )}

                  {/* 7 Progress Vectors */}
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px' }}>
                    {[
                      { name: 'Objective Progress', val: progressData.vectors?.objective_progress, desc: 'Weighted completion of verified mission objectives' },
                      { name: 'Attack Surface Coverage', val: progressData.vectors?.attack_surface_coverage, desc: 'Portion of in-scope surfaces assessed' },
                      { name: 'Tool Diversity', val: progressData.vectors?.tool_diversity_progress, desc: 'Cross-technique & tool corroboration' },
                      { name: 'Evidence Depth', val: progressData.vectors?.evidence_depth_progress, desc: 'Factual proof vs speculation' },
                      { name: 'Hypothesis Convergence', val: progressData.vectors?.hypothesis_convergence_progress, desc: 'Resolution of security hypotheses' },
                      { name: 'Adversarial Coverage', val: progressData.vectors?.adversarial_coverage, desc: 'Testing against realistic adversary tactics' },
                      { name: 'Resilience Verification', val: progressData.vectors?.resilience_verification_progress, desc: 'Validation under degraded operational states' }
                    ].map((vec, i) => (
                      <div key={i} style={{ background: '#18202f', border: '1px solid #1f2937', borderRadius: '6px', padding: '14px' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px' }}>
                          <span style={{ fontSize: '13px', fontWeight: 600, color: '#f1f5f9' }}>{vec.name}</span>
                          <span style={{ fontSize: '13px', fontWeight: 700, color: '#38bdf8' }}>{((vec.val || 0) * 100).toFixed(0)}%</span>
                        </div>
                        <div style={{ width: '100%', height: '8px', background: '#0f172a', borderRadius: '4px', overflow: 'hidden', marginBottom: '6px' }}>
                          <div style={{ width: `${Math.min(100, Math.max(0, (vec.val || 0) * 100))}%`, height: '100%', background: '#0284c7', borderRadius: '4px' }} />
                        </div>
                        <div style={{ fontSize: '11px', color: '#64748b' }}>{vec.desc}</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Tab 2: Objectives */}
              {activeTab === 'objectives' && (
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
                    <h3 style={{ fontSize: '15px', fontWeight: 600, margin: 0, color: '#e2e8f0' }}>
                      Mission Objectives & Success Criteria
                    </h3>
                    <Badge variant="cyan">FAIL-CLOSED GATED</Badge>
                  </div>

                  <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                    {missionDetail.objectives?.length === 0 ? (
                      <div style={{ padding: '24px', textAlign: 'center', color: '#64748b', fontSize: '12px' }}>
                        No objectives defined for this mission.
                      </div>
                    ) : (
                      missionDetail.objectives?.map((obj) => (
                        <div key={obj.id} style={{ background: '#18202f', border: '1px solid #1f2937', borderRadius: '6px', padding: '14px' }}>
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                              <Target size={16} color="#38bdf8" />
                              <strong style={{ fontSize: '14px', color: '#f8fafc' }}>{obj.name}</strong>
                              {obj.is_critical && <Badge variant="error">CRITICAL</Badge>}
                            </div>
                            <Badge variant={obj.status === 'ACHIEVED' ? 'success' : obj.status === 'IN_PROGRESS' ? 'info' : 'neutral'}>
                              {obj.status}
                            </Badge>
                          </div>
                          <p style={{ margin: '4px 0 8px 0', fontSize: '12px', color: '#94a3b8' }}>{obj.description}</p>
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '11px', color: '#64748b' }}>
                            <span>Target: <code style={{ color: '#cbd5e1' }}>{obj.target_surface || 'All'}</code></span>
                            <span>Weight: <strong style={{ color: '#e2e8f0' }}>{obj.weight}</strong></span>
                            <span>Gate: <strong style={{ color: obj.verification_gate_satisfied ? '#10b981' : '#ef4444' }}>
                              {obj.verification_gate_satisfied ? 'Satisfied' : 'Pending'}
                            </strong></span>
                          </div>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}

              {/* Tab 3: Coverage & Blind Spots */}
              {activeTab === 'coverage' && (
                <div>
                  <div style={{ marginBottom: '20px' }}>
                    <h3 style={{ fontSize: '15px', fontWeight: 600, margin: '0 0 12px 0', color: '#e2e8f0' }}>
                      Attack Surface Coverage Matrix
                    </h3>
                    {coverageData && (
                      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '12px', marginBottom: '20px' }}>
                        <div style={{ background: '#18202f', padding: '12px', borderRadius: '6px', border: '1px solid #1f2937' }}>
                          <div style={{ fontSize: '11px', color: '#94a3b8' }}>Endpoints Covered</div>
                          <div style={{ fontSize: '18px', fontWeight: 700, color: '#38bdf8', marginTop: '4px' }}>
                            {coverageData.covered_endpoints || 0} / {coverageData.total_endpoints || 0}
                          </div>
                        </div>
                        <div style={{ background: '#18202f', padding: '12px', borderRadius: '6px', border: '1px solid #1f2937' }}>
                          <div style={{ fontSize: '11px', color: '#94a3b8' }}>Parameters Tested</div>
                          <div style={{ fontSize: '18px', fontWeight: 700, color: '#38bdf8', marginTop: '4px' }}>
                            {coverageData.tested_parameters || 0} / {coverageData.total_parameters || 0}
                          </div>
                        </div>
                        <div style={{ background: '#18202f', padding: '12px', borderRadius: '6px', border: '1px solid #1f2937' }}>
                          <div style={{ fontSize: '11px', color: '#94a3b8' }}>Protocols Assessed</div>
                          <div style={{ fontSize: '18px', fontWeight: 700, color: '#38bdf8', marginTop: '4px' }}>
                            {coverageData.assessed_protocols || 0}
                          </div>
                        </div>
                        <div style={{ background: '#18202f', padding: '12px', borderRadius: '6px', border: '1px solid #1f2937' }}>
                          <div style={{ fontSize: '11px', color: '#94a3b8' }}>Overall Surface Ratio</div>
                          <div style={{ fontSize: '18px', fontWeight: 700, color: '#10b981', marginTop: '4px' }}>
                            {((coverageData.composite_coverage || 0) * 100).toFixed(0)}%
                          </div>
                        </div>
                      </div>
                    )}
                  </div>

                  {/* Blind Spots Section */}
                  <div>
                    <h3 style={{ fontSize: '15px', fontWeight: 600, margin: '0 0 12px 0', color: '#e2e8f0', display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <AlertCircle size={16} color="#c084fc" />
                      Critical Blind Spots (High Asset Impact + Low Validation)
                    </h3>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                      {blindSpots.length === 0 ? (
                        <div style={{ padding: '20px', textAlign: 'center', color: '#64748b', fontSize: '12px', background: '#18202f', borderRadius: '6px' }}>
                          No high-criticality blind spots currently detected.
                        </div>
                      ) : (
                        blindSpots.map((bs, i) => (
                          <div key={i} style={{ background: '#18202f', border: '1px solid #334155', borderRadius: '6px', padding: '12px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                            <div>
                              <div style={{ fontWeight: 600, fontSize: '13px', color: '#f8fafc' }}>{bs.surface_identifier}</div>
                              <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '2px' }}>{bs.rationale}</div>
                            </div>
                            <div style={{ textAlign: 'right' }}>
                              <Badge variant="purple">CRITICALITY: {bs.criticality}</Badge>
                              <div style={{ fontSize: '10px', color: '#ef4444', marginTop: '4px' }}>COVERAGE: {((bs.coverage_ratio || 0) * 100).toFixed(0)}%</div>
                            </div>
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                </div>
              )}

              {/* Tab 4: Unknowns */}
              {activeTab === 'unknowns' && (
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
                    <div>
                      <h3 style={{ fontSize: '15px', fontWeight: 600, margin: 0, color: '#e2e8f0' }}>
                        Explicit Unknowns Registry (UNKNOWN ≠ SAFE)
                      </h3>
                      <p style={{ fontSize: '12px', color: '#94a3b8', margin: '2px 0 0 0' }}>
                        Surfaces and hypotheses with uncollected evidence remain explicitly uncertain.
                      </p>
                    </div>
                    <Badge variant="warning">{unknowns.filter(u => u.status === 'UNRESOLVED').length} UNRESOLVED</Badge>
                  </div>

                  <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                    {unknowns.length === 0 ? (
                      <div style={{ padding: '24px', textAlign: 'center', color: '#64748b', fontSize: '12px' }}>
                        No explicit unknowns recorded for this mission.
                      </div>
                    ) : (
                      unknowns.map((u) => (
                        <div key={u.id} style={{ background: '#18202f', border: '1px solid #1f2937', borderRadius: '6px', padding: '14px' }}>
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                            <strong style={{ fontSize: '13px', color: '#f8fafc' }}>{u.title}</strong>
                            <Badge variant={u.status === 'RESOLVED' ? 'success' : 'warning'}>{u.status}</Badge>
                          </div>
                          <p style={{ margin: '4px 0 8px 0', fontSize: '12px', color: '#94a3b8' }}>{u.description}</p>
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '11px', color: '#64748b' }}>
                            <span>Type: <strong style={{ color: '#cbd5e1' }}>{u.unknown_type}</strong></span>
                            <span>Potential Impact: <strong style={{ color: '#e2e8f0' }}>{u.potential_impact}</strong></span>
                            <span>Resolution: {u.resolution_action || 'Pending Investigation'}</span>
                          </div>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}

              {/* Tab 5: Contradictions */}
              {activeTab === 'contradictions' && (
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
                    <div>
                      <h3 style={{ fontSize: '15px', fontWeight: 600, margin: 0, color: '#e2e8f0' }}>
                        Contradiction & Dispute Registry
                      </h3>
                      <p style={{ fontSize: '12px', color: '#94a3b8', margin: '2px 0 0 0' }}>
                        Conflicting tool outputs, differing participant claims, or invalidated hypotheses.
                      </p>
                    </div>
                    <Badge variant="error">{contradictions.filter(c => c.status === 'OPEN').length} OPEN</Badge>
                  </div>

                  <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                    {contradictions.length === 0 ? (
                      <div style={{ padding: '24px', textAlign: 'center', color: '#64748b', fontSize: '12px' }}>
                        No contradictory findings recorded.
                      </div>
                    ) : (
                      contradictions.map((c) => (
                        <div key={c.id} style={{ background: '#18202f', border: '1px solid #1f2937', borderRadius: '6px', padding: '14px' }}>
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                            <strong style={{ fontSize: '13px', color: '#ef4444' }}>{c.title}</strong>
                            <Badge variant={c.status === 'RESOLVED' ? 'success' : 'error'}>{c.status}</Badge>
                          </div>
                          <p style={{ margin: '4px 0 8px 0', fontSize: '12px', color: '#94a3b8' }}>{c.description}</p>
                          <div style={{ background: '#111827', borderRadius: '4px', padding: '8px', fontSize: '11px', color: '#cbd5e1', marginBottom: '8px' }}>
                            <div><strong>Claim A:</strong> {c.claim_a}</div>
                            <div style={{ marginTop: '4px' }}><strong>Claim B:</strong> {c.claim_b}</div>
                          </div>
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '11px', color: '#64748b' }}>
                            <span>Surface: <code style={{ color: '#cbd5e1' }}>{c.target_surface || 'System-wide'}</code></span>
                            <span>Resolution: {c.resolution_details || 'Pending adjudication'}</span>
                          </div>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}

              {/* Tab 6: Mission Narrative */}
              {activeTab === 'narrative' && (
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
                    <div>
                      <h3 style={{ fontSize: '15px', fontWeight: 600, margin: 0, color: '#e2e8f0' }}>
                        Explainable Factual Mission Narrative
                      </h3>
                      <p style={{ fontSize: '12px', color: '#94a3b8', margin: '2px 0 0 0' }}>
                        Evidence-grounded answers to fundamental security questions (no speculative AI hallucinations).
                      </p>
                    </div>
                    <button
                      onClick={() => handleGenerateNarrative(missionDetail.id)}
                      disabled={narrativeLoading}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '6px',
                        padding: '8px 14px',
                        background: '#0284c7',
                        border: 'none',
                        borderRadius: '6px',
                        color: '#fff',
                        fontSize: '12px',
                        fontWeight: 600,
                        cursor: 'pointer'
                      }}
                    >
                      <Sparkles size={14} />
                      {narrativeLoading ? 'Generating...' : 'Synthesize Narrative'}
                    </button>
                  </div>

                  {narrative ? (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                      <div style={{ background: '#18202f', border: '1px solid #1f2937', borderRadius: '6px', padding: '16px' }}>
                        <div style={{ fontSize: '14px', fontWeight: 600, color: '#38bdf8', marginBottom: '6px' }}>Executive Summary</div>
                        <div style={{ fontSize: '13px', color: '#e2e8f0', lineHeight: 1.6 }}>{narrative.executive_summary}</div>
                      </div>

                      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '14px' }}>
                        <div style={{ background: '#18202f', border: '1px solid #1f2937', borderRadius: '6px', padding: '14px' }}>
                          <strong style={{ fontSize: '12px', color: '#94a3b8', textTransform: 'uppercase' }}>1. Mission Objective & Scope</strong>
                          <div style={{ fontSize: '13px', color: '#e2e8f0', marginTop: '6px' }}>{narrative.answers?.what_was_the_mission}</div>
                        </div>
                        <div style={{ background: '#18202f', border: '1px solid #1f2937', borderRadius: '6px', padding: '14px' }}>
                          <strong style={{ fontSize: '12px', color: '#94a3b8', textTransform: 'uppercase' }}>2. Verified Attack Surface</strong>
                          <div style={{ fontSize: '13px', color: '#e2e8f0', marginTop: '6px' }}>{narrative.answers?.what_was_covered}</div>
                        </div>
                        <div style={{ background: '#18202f', border: '1px solid #1f2937', borderRadius: '6px', padding: '14px' }}>
                          <strong style={{ fontSize: '12px', color: '#94a3b8', textTransform: 'uppercase' }}>3. Confirmed Vulnerabilities & Exploits</strong>
                          <div style={{ fontSize: '13px', color: '#e2e8f0', marginTop: '6px' }}>{narrative.answers?.what_was_found}</div>
                        </div>
                        <div style={{ background: '#18202f', border: '1px solid #1f2937', borderRadius: '6px', padding: '14px' }}>
                          <strong style={{ fontSize: '12px', color: '#94a3b8', textTransform: 'uppercase' }}>4. Explicit Unknowns & Blind Spots</strong>
                          <div style={{ fontSize: '13px', color: '#e2e8f0', marginTop: '6px' }}>{narrative.answers?.what_remains_unknown}</div>
                        </div>
                        <div style={{ background: '#18202f', border: '1px solid #1f2937', borderRadius: '6px', padding: '14px' }}>
                          <strong style={{ fontSize: '12px', color: '#94a3b8', textTransform: 'uppercase' }}>5. Disputed / Contradicted Evidence</strong>
                          <div style={{ fontSize: '13px', color: '#e2e8f0', marginTop: '6px' }}>{narrative.answers?.what_contradictions_exist}</div>
                        </div>
                        <div style={{ background: '#18202f', border: '1px solid #1f2937', borderRadius: '6px', padding: '14px' }}>
                          <strong style={{ fontSize: '12px', color: '#94a3b8', textTransform: 'uppercase' }}>6. Confidence & Uncertainty Quantification</strong>
                          <div style={{ fontSize: '13px', color: '#e2e8f0', marginTop: '6px' }}>{narrative.answers?.confidence_assessment}</div>
                        </div>
                      </div>
                    </div>
                  ) : (
                    <div style={{ padding: '36px', textAlign: 'center', color: '#64748b', fontSize: '13px', background: '#18202f', borderRadius: '6px' }}>
                      Click "Synthesize Narrative" to assemble a comprehensive, factual briefing for this mission.
                    </div>
                  )}
                </div>
              )}

              {/* Completion Gate Check Modal / Drawer */}
              {gateCheck && (
                <div style={{ marginTop: '20px', background: '#1e293b', border: '1px solid #3b82f6', borderRadius: '8px', padding: '16px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <Shield size={18} color="#38bdf8" />
                      <strong style={{ fontSize: '14px', color: '#f8fafc' }}>Mission Completion Gate Verification</strong>
                    </div>
                    <Badge variant={gateCheck.can_complete ? 'success' : 'error'}>
                      {gateCheck.can_complete ? 'GATE PASSED - READY' : 'GATE FAILED - COMPLETION BLOCKED'}
                    </Badge>
                  </div>

                  <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', marginBottom: '14px', fontSize: '12px' }}>
                    <div style={{ color: gateCheck.unachieved_critical_objectives === 0 ? '#10b981' : '#ef4444' }}>
                      • Critical Objectives Unachieved: {gateCheck.unachieved_critical_objectives}
                    </div>
                    <div style={{ color: gateCheck.unresolved_contradictions === 0 ? '#10b981' : '#ef4444' }}>
                      • Unresolved Contradictions: {gateCheck.unresolved_contradictions}
                    </div>
                    <div style={{ color: gateCheck.unresolved_high_unknowns === 0 ? '#10b981' : '#eab308' }}>
                      • High Impact Unknowns: {gateCheck.unresolved_high_unknowns}
                    </div>
                    {gateCheck.blocking_reasons?.length > 0 && (
                      <div style={{ color: '#ef4444', marginTop: '4px' }}>
                        <strong>Blocking Reasons:</strong>
                        {gateCheck.blocking_reasons.map((r, i) => (
                          <div key={i} style={{ marginLeft: '12px', marginTop: '2px' }}>- {r}</div>
                        ))}
                      </div>
                    )}
                  </div>

                  <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
                    <button
                      onClick={() => setGateCheck(null)}
                      style={{ padding: '6px 12px', background: '#334155', border: 'none', borderRadius: '4px', color: '#f8fafc', fontSize: '12px', cursor: 'pointer' }}
                    >
                      Dismiss
                    </button>
                    <button
                      onClick={() => handleComplete(missionDetail.id)}
                      disabled={!gateCheck.can_complete}
                      style={{
                        padding: '6px 14px',
                        background: gateCheck.can_complete ? '#10b981' : '#475569',
                        border: 'none',
                        borderRadius: '4px',
                        color: '#fff',
                        fontSize: '12px',
                        fontWeight: 600,
                        cursor: gateCheck.can_complete ? 'pointer' : 'not-allowed'
                      }}
                    >
                      Confirm Completion
                    </button>
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div style={{ padding: '48px', textAlign: 'center', color: '#64748b' }}>
              <Compass size={40} color="#334155" style={{ margin: '0 auto 12px auto' }} />
              <div style={{ fontSize: '15px', fontWeight: 600, color: '#94a3b8' }}>Select a Security Mission</div>
              <p style={{ fontSize: '12px', margin: '6px 0 0 0' }}>
                Choose a mission from the directory on the left or create a new mission to view intelligence and coordinate operations.
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Create Mission Modal */}
      {showCreateModal && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'rgba(0, 0, 0, 0.75)',
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          zIndex: 1000
        }}>
          <div style={{
            background: '#111827',
            border: '1px solid #1f2937',
            borderRadius: '8px',
            width: '480px',
            padding: '24px',
            color: '#f8fafc'
          }}>
            <h3 style={{ margin: '0 0 16px 0', fontSize: '16px', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Compass color="#38bdf8" size={20} />
              Create Security Mission
            </h3>
            <form onSubmit={handleCreateMission} style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              <div>
                <label style={{ fontSize: '12px', color: '#94a3b8', display: 'block', marginBottom: '6px' }}>Mission Name</label>
                <input
                  type="text"
                  required
                  value={newMissionName}
                  onChange={(e) => setNewMissionName(e.target.value)}
                  placeholder="e.g. Q3 Cloud Ingress Assessment"
                  style={{ width: '100%', padding: '8px 12px', background: '#1e293b', border: '1px solid #334155', borderRadius: '4px', color: '#f8fafc', fontSize: '13px', boxSizing: 'border-box' }}
                />
              </div>

              <div>
                <label style={{ fontSize: '12px', color: '#94a3b8', display: 'block', marginBottom: '6px' }}>Description</label>
                <textarea
                  rows={3}
                  value={newMissionDesc}
                  onChange={(e) => setNewMissionDesc(e.target.value)}
                  placeholder="Describe the target outcome, scope, and validation standards..."
                  style={{ width: '100%', padding: '8px 12px', background: '#1e293b', border: '1px solid #334155', borderRadius: '4px', color: '#f8fafc', fontSize: '13px', boxSizing: 'border-box' }}
                />
              </div>

              <div>
                <label style={{ fontSize: '12px', color: '#94a3b8', display: 'block', marginBottom: '6px' }}>Mission Type</label>
                <select
                  value={newMissionType}
                  onChange={(e) => setNewMissionType(e.target.value)}
                  style={{ width: '100%', padding: '8px 12px', background: '#1e293b', border: '1px solid #334155', borderRadius: '4px', color: '#f8fafc', fontSize: '13px', boxSizing: 'border-box' }}
                >
                  <option value="ASSESSMENT">Assessment (Discovery & Testing)</option>
                  <option value="VERIFICATION">Verification (Proof & Assurance)</option>
                  <option value="REMEDIATION">Remediation (Fix Validation)</option>
                  <option value="ADVERSARIAL_SIMULATION">Adversarial Simulation</option>
                  <option value="CONTINUOUS_SURVEILLANCE">Continuous Surveillance</option>
                  <option value="INCIDENT_RESPONSE">Incident Response</option>
                </select>
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '12px' }}>
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  style={{ padding: '8px 14px', background: '#1e293b', border: '1px solid #334155', borderRadius: '4px', color: '#94a3b8', fontSize: '13px', cursor: 'pointer' }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  style={{ padding: '8px 16px', background: '#0284c7', border: 'none', borderRadius: '4px', color: '#fff', fontSize: '13px', fontWeight: 600, cursor: 'pointer' }}
                >
                  Create Mission
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
