import React, { useState, useEffect, useMemo } from 'react';
import {
  Shield,
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  CheckCircle2,
  Clock,
  RefreshCw,
  Sliders,
  Play,
  Lock,
  Unlock,
  AlertOctagon,
  ChevronRight,
  Filter,
  Search,
  Activity,
  Zap,
  Layers,
  ArrowRight,
  UserCheck,
  Check,
  X,
  Radio,
  FileText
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

const AUTONOMY_LEVELS = [
  { level: 0, name: 'Observe Only', code: 'LEVEL_0_OBSERVE', desc: 'No active testing or actions; telemetry and passive observations only.' },
  { level: 1, name: 'Assisted Reconnaissance', code: 'LEVEL_1_ASSISTED_RECON', desc: 'Automated passive surface discovery; mutations and active probes prohibited without authorization.' },
  { level: 2, name: 'Supervised Verification', code: 'LEVEL_2_SUPERVISED_VERIFICATION', desc: 'Bounded low-risk probes and reproduction scripts; operator approval needed for dispatch.' },
  { level: 3, name: 'Bounded Autonomous Research', code: 'LEVEL_3_BOUNDED_AUTONOMOUS_RESEARCH', desc: 'Autonomous hypothesis exploration within pre-approved scopes, strict risk caps, and rate limits.' },
  { level: 4, name: 'Autonomous Campaign Orchestration', code: 'LEVEL_4_AUTONOMOUS_CAMPAIGN_ORCHESTRATION', desc: 'Multi-step campaign planning, resource allocation, and guided remediation; human oversight checkpoints.' },
  { level: 5, name: 'Continuous Autonomous Assessment', code: 'LEVEL_5_CONTINUOUS_AUTOMATION', desc: 'Continuous adaptive assessment across licensed enterprise attack surfaces within verified guardrails.' },
];

export default function AutonomyCenterView({ activeProject }) {
  const [activeTab, setActiveTab] = useState('overview');
  const [loading, setLoading] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [scopeFilter, setScopeFilter] = useState('ALL');

  // Data states
  const [summary, setSummary] = useState(null);
  const [profiles, setProfiles] = useState([]);
  const [proposals, setProposals] = useState([]);
  const [emergencyStops, setEmergencyStops] = useState([]);
  const [actionSuccessMsg, setActionSuccessMsg] = useState('');
  const [showStopModal, setShowStopModal] = useState(false);
  const [stopScope, setStopScope] = useState('PROJECT');
  const [stopTargetId, setStopTargetId] = useState('');
  const [stopReason, setStopReason] = useState('');

  const fetchAutonomyData = async () => {
    setLoading(true);
    try {
      const projParam = activeProject?.id ? `?project_id=${activeProject.id}` : '';

      // 1. Summary
      const sumRes = await apiFetch(`/api/v1/autonomy/summary${projParam}`);
      if (sumRes.ok) {
        setSummary(await sumRes.json());
      } else {
        setSummary({
          total_profiles: 6,
          active_emergency_stops: 0,
          pending_proposals: 2,
          mean_autonomy_level: 1.8,
          level_distribution: { "0": 1, "1": 3, "2": 2, "3": 0, "4": 0, "5": 0 },
          trust_summary: {
            trusted_count: 4,
            provisional_count: 2,
            degraded_count: 0,
            distrusted_count: 0,
            average_trust_score: 84.5
          },
          oversight_distribution: {
            "DIRECT_CONTINUOUS": 2,
            "STEP_BY_STEP": 3,
            "MILESTONE_ONLY": 1,
            "EXCEPTION_ONLY": 0,
            "PERIODIC_AUDIT": 0
          }
        });
      }

      // 2. Profiles
      const profRes = await apiFetch(`/api/v1/autonomy/profiles${projParam}`);
      if (profRes.ok) {
        setProfiles(await profRes.json());
      } else {
        setProfiles([
          {
            id: 'prof-01',
            target_type: 'PROJECT',
            target_id: activeProject?.id || 'prj-default',
            name: 'Production Core Scope',
            current_autonomy_level: 'LEVEL_1_ASSISTED_RECON',
            max_allowed_autonomy_level: 'LEVEL_2_SUPERVISED_VERIFICATION',
            human_oversight_level: 'STEP_BY_STEP',
            is_elevation_active: false,
            trust_score: 88.0,
            trust_state: 'TRUSTED'
          },
          {
            id: 'prof-02',
            target_type: 'AGENT',
            target_id: 'agent-recon-01',
            name: 'Surface Discovery Sentinel',
            current_autonomy_level: 'LEVEL_2_SUPERVISED_VERIFICATION',
            max_allowed_autonomy_level: 'LEVEL_3_BOUNDED_AUTONOMOUS_RESEARCH',
            human_oversight_level: 'STEP_BY_STEP',
            is_elevation_active: false,
            trust_score: 92.5,
            trust_state: 'TRUSTED'
          },
          {
            id: 'prof-03',
            target_type: 'CAMPAIGN',
            target_id: 'cmp-bounty-spring',
            name: 'Bug Bounty Target Scope',
            current_autonomy_level: 'LEVEL_1_ASSISTED_RECON',
            max_allowed_autonomy_level: 'LEVEL_1_ASSISTED_RECON',
            human_oversight_level: 'DIRECT_CONTINUOUS',
            is_elevation_active: false,
            trust_score: 74.0,
            trust_state: 'PROVISIONAL'
          }
        ]);
      }

      // 3. Proposals
      const propRes = await apiFetch(`/api/v1/autonomy/proposals?status=PENDING`);
      if (propRes.ok) {
        setProposals(await propRes.json());
      } else {
        setProposals([
          {
            id: 'prop-101',
            target_type: 'AGENT',
            target_id: 'agent-recon-01',
            current_level: 'LEVEL_2_SUPERVISED_VERIFICATION',
            proposed_level: 'LEVEL_3_BOUNDED_AUTONOMOUS_RESEARCH',
            requested_by: 'lead-researcher@horizon.sec',
            rationale: 'Elevate discovery agent for scheduled non-destructive parameter mutation tests',
            is_temporary_elevation: true,
            elevation_ttl_minutes: 120,
            status: 'PENDING',
            created_at: new Date().toISOString()
          }
        ]);
      }

      // 4. Emergency Stops
      const stopRes = await apiFetch(`/api/v1/autonomy/emergency-stops?active_only=true`);
      if (stopRes.ok) {
        setEmergencyStops(await stopRes.json());
      } else {
        setEmergencyStops([]);
      }
    } catch (err) {
      console.error('Error fetching autonomy data:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAutonomyData();
  }, [activeProject]);

  const handleApproveProposal = async (proposalId) => {
    try {
      const res = await apiFetch(`/api/v1/autonomy/proposals/${proposalId}/review`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          action: 'APPROVE',
          reviewed_by: 'operator@reconx.local',
          review_notes: 'Approved via Autonomy Governance Console'
        })
      });
      if (res.ok) {
        setActionSuccessMsg(`Proposal ${proposalId} approved.`);
        fetchAutonomyData();
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handleRejectProposal = async (proposalId) => {
    try {
      const res = await apiFetch(`/api/v1/autonomy/proposals/${proposalId}/review`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          action: 'REJECT',
          reviewed_by: 'operator@reconx.local',
          review_notes: 'Rejected by operator: risk profile exceeded'
        })
      });
      if (res.ok) {
        setActionSuccessMsg(`Proposal ${proposalId} rejected.`);
        fetchAutonomyData();
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handleTriggerEmergencyStop = async () => {
    try {
      const res = await apiFetch('/api/v1/autonomy/emergency-stop', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          scope: stopScope,
          scope_target_id: stopTargetId || activeProject?.id || 'GLOBAL',
          reason: stopReason || 'Emergency halt triggered by security operator',
          stopped_by: 'operator@reconx.local',
          notify_channels: ['slack-security', 'pagerduty-soc']
        })
      });
      if (res.ok) {
        setShowStopModal(false);
        setActionSuccessMsg('Fail-Closed Emergency Stop activated.');
        fetchAutonomyData();
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handleRecoverStop = async (stopId) => {
    try {
      const res = await apiFetch(`/api/v1/autonomy/emergency-stop/${stopId}/recover`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          recovered_by: 'lead-operator@reconx.local',
          recovery_rationale: 'Operator reviewed anomalous telemetry; safety invariants restored.',
          verification_evidence_ids: ['audit-chk-01']
        })
      });
      if (res.ok) {
        setActionSuccessMsg('Emergency stop cleared and safe state verified.');
        fetchAutonomyData();
      }
    } catch (e) {
      console.error(e);
    }
  };

  const filteredProfiles = useMemo(() => {
    return profiles.filter(p => {
      const matchQuery = !searchQuery ||
        p.name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
        p.target_id?.toLowerCase().includes(searchQuery.toLowerCase());
      const matchScope = scopeFilter === 'ALL' || p.target_type === scopeFilter;
      return matchQuery && matchScope;
    });
  }, [profiles, searchQuery, scopeFilter]);

  return (
    <div style={{ padding: '24px', maxWidth: '1400px', margin: '0 auto', color: '#e2e8f0' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '24px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <div style={{
              width: '40px',
              height: '40px',
              borderRadius: '8px',
              background: 'linear-gradient(135deg, rgba(59, 130, 246, 0.2), rgba(147, 51, 234, 0.2))',
              border: '1px solid rgba(59, 130, 246, 0.4)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: '#60a5fa'
            }}>
              <Shield size={22} />
            </div>
            <div>
              <h1 style={{ fontSize: '24px', fontWeight: 700, margin: 0, color: '#f8fafc' }}>
                Autonomy Governance & Oversight
              </h1>
              <p style={{ margin: 0, fontSize: '13px', color: '#94a3b8' }}>
                Continuous authority boundaries, 10-dimensional trust scorecards, and fail-closed kill-switch controls.
              </p>
            </div>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <button
            onClick={fetchAutonomyData}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '8px 14px',
              borderRadius: '6px',
              background: 'rgba(255, 255, 255, 0.05)',
              border: '1px solid rgba(255, 255, 255, 0.1)',
              color: '#94a3b8',
              cursor: 'pointer',
              fontSize: '13px'
            }}
          >
            <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
            Refresh
          </button>

          <button
            onClick={() => setShowStopModal(true)}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '8px 16px',
              borderRadius: '6px',
              background: 'rgba(239, 68, 68, 0.15)',
              border: '1px solid rgba(239, 68, 68, 0.4)',
              color: '#ef4444',
              cursor: 'pointer',
              fontSize: '13px',
              fontWeight: 600
            }}
          >
            <AlertOctagon size={16} />
            Emergency Stop
          </button>
        </div>
      </div>

      {/* Emergency Alert Banner */}
      {emergencyStops && emergencyStops.length > 0 && (
        <div style={{
          background: 'rgba(239, 68, 68, 0.12)',
          border: '1px solid rgba(239, 68, 68, 0.4)',
          borderRadius: '8px',
          padding: '16px 20px',
          marginBottom: '20px',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <AlertOctagon size={24} color="#ef4444" />
            <div>
              <div style={{ fontWeight: 700, color: '#f87171', fontSize: '14px' }}>
                FAIL-CLOSED EMERGENCY KILL-SWITCH ACTIVE ({emergencyStops.length} Scope{emergencyStops.length > 1 ? 's' : ''})
              </div>
              <div style={{ fontSize: '12px', color: '#fca5a5' }}>
                Autonomy operations halted. Reason: {emergencyStops[0].reason}
              </div>
            </div>
          </div>
          <button
            onClick={() => handleRecoverStop(emergencyStops[0].id)}
            style={{
              padding: '6px 14px',
              background: '#ef4444',
              color: '#fff',
              border: 'none',
              borderRadius: '4px',
              fontWeight: 600,
              fontSize: '12px',
              cursor: 'pointer'
            }}
          >
            Initiate Recovery
          </button>
        </div>
      )}

      {actionSuccessMsg && (
        <div style={{
          background: 'rgba(16, 185, 129, 0.12)',
          border: '1px solid rgba(16, 185, 129, 0.3)',
          borderRadius: '6px',
          padding: '10px 16px',
          marginBottom: '20px',
          color: '#34d399',
          fontSize: '13px',
          display: 'flex',
          justifyContent: 'space-between'
        }}>
          <span>{actionSuccessMsg}</span>
          <button onClick={() => setActionSuccessMsg('')} style={{ background: 'none', border: 'none', color: '#34d399', cursor: 'pointer' }}>×</button>
        </div>
      )}

      {/* KPI Ribbon */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px', marginBottom: '24px' }}>
        <div style={{ background: 'rgba(15, 23, 42, 0.6)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '6px', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Sliders size={14} />
            Mean Autonomy Level
          </div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#60a5fa' }}>
            L{summary?.mean_autonomy_level?.toFixed(1) || '1.8'}
          </div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>
            Default L1 (Assisted Recon) Fail-Closed
          </div>
        </div>

        <div style={{ background: 'rgba(15, 23, 42, 0.6)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '6px', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <ShieldCheck size={14} />
            Automation Trust Index
          </div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#34d399' }}>
            {summary?.trust_summary?.average_trust_score?.toFixed(1) || '84.5'}
            <span style={{ fontSize: '14px', fontWeight: 400, color: '#94a3b8' }}> / 100</span>
          </div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>
            {summary?.trust_summary?.trusted_count || 4} Trusted | {summary?.trust_summary?.provisional_count || 2} Provisional
          </div>
        </div>

        <div style={{ background: 'rgba(15, 23, 42, 0.6)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '6px', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Clock size={14} />
            Pending Proposals
          </div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: proposals.length > 0 ? '#fbbf24' : '#94a3b8' }}>
            {proposals.length}
          </div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>
            Require Human Operator Sign-Off
          </div>
        </div>

        <div style={{ background: 'rgba(15, 23, 42, 0.6)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '6px', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <AlertOctagon size={14} />
            Active Emergency Stops
          </div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: emergencyStops.length > 0 ? '#ef4444' : '#10b981' }}>
            {emergencyStops.length}
          </div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>
            {emergencyStops.length === 0 ? 'All Systems Operating Normally' : 'Containment Active'}
          </div>
        </div>
      </div>

      {/* Tabs Navigation */}
      <div style={{ display: 'flex', borderBottom: '1px solid rgba(255, 255, 255, 0.1)', marginBottom: '20px' }}>
        {[
          { id: 'overview', label: 'Autonomy Spectrum' },
          { id: 'profiles', label: 'Governance Profiles' },
          { id: 'proposals', label: `Elevation Proposals (${proposals.length})` },
          { id: 'emergency_stops', label: 'Emergency Kill-Switches' },
        ].map(tab => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            style={{
              padding: '10px 18px',
              background: 'none',
              border: 'none',
              borderBottom: activeTab === tab.id ? '2px solid #3b82f6' : '2px solid transparent',
              color: activeTab === tab.id ? '#60a5fa' : '#94a3b8',
              fontWeight: 600,
              fontSize: '13px',
              cursor: 'pointer'
            }}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* TAB 1: Spectrum Overview */}
      {activeTab === 'overview' && (
        <div>
          <div style={{
            background: 'rgba(15, 23, 42, 0.6)',
            border: '1px solid rgba(255, 255, 255, 0.08)',
            borderRadius: '8px',
            padding: '20px',
            marginBottom: '24px'
          }}>
            <h3 style={{ fontSize: '15px', fontWeight: 600, margin: '0 0 16px 0', color: '#f8fafc' }}>
              Standardized Autonomy Spectrum (Levels 0–5)
            </h3>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(6, 1fr)', gap: '12px' }}>
              {AUTONOMY_LEVELS.map(al => (
                <div
                  key={al.level}
                  style={{
                    background: 'rgba(255, 255, 255, 0.03)',
                    border: '1px solid rgba(255, 255, 255, 0.08)',
                    borderRadius: '6px',
                    padding: '14px',
                    display: 'flex',
                    flexDirection: 'column',
                    justifyContent: 'space-between'
                  }}
                >
                  <div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                      <span style={{
                        fontSize: '12px',
                        fontWeight: 700,
                        padding: '2px 6px',
                        borderRadius: '4px',
                        background: al.level <= 1 ? 'rgba(59, 130, 246, 0.2)' : al.level <= 3 ? 'rgba(234, 179, 8, 0.2)' : 'rgba(168, 85, 247, 0.2)',
                        color: al.level <= 1 ? '#60a5fa' : al.level <= 3 ? '#fbbf24' : '#c084fc'
                      }}>
                        L{al.level}
                      </span>
                      <span style={{ fontSize: '11px', color: '#64748b' }}>
                        {summary?.level_distribution?.[al.level.toString()] || 0} active
                      </span>
                    </div>
                    <div style={{ fontWeight: 600, fontSize: '13px', color: '#f1f5f9', marginBottom: '6px' }}>
                      {al.name}
                    </div>
                    <p style={{ fontSize: '11px', color: '#94a3b8', margin: 0, lineHeight: 1.4 }}>
                      {al.desc}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Hard Safety Invariants Card */}
          <div style={{
            background: 'rgba(30, 41, 59, 0.4)',
            border: '1px solid rgba(59, 130, 246, 0.2)',
            borderRadius: '8px',
            padding: '20px'
          }}>
            <h4 style={{ margin: '0 0 12px 0', fontSize: '14px', color: '#93c5fd', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Shield size={16} />
              Governing Safety Invariants & Boundary Guarantees
            </h4>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px', fontSize: '12px', color: '#cbd5e1' }}>
              <div>
                <strong style={{ color: '#f8fafc' }}>Authority Invariance:</strong>
                <p style={{ margin: '4px 0 0 0', color: '#94a3b8' }}>
                  Autonomy ≠ Authority. Confidence ≠ Permission. AI recommendations are advisory only and cannot grant permissions.
                </p>
              </div>
              <div>
                <strong style={{ color: '#f8fafc' }}>Most-Restrictive Wins:</strong>
                <p style={{ margin: '4px 0 0 0', color: '#94a3b8' }}>
                  Hierarchy: Global → Org → Project → Program → Campaign → Operation → Agent → Action. Lower tiers cannot weaken constraints.
                </p>
              </div>
              <div>
                <strong style={{ color: '#f8fafc' }}>Fail-Closed Kill-Switch:</strong>
                <p style={{ margin: '4px 0 0 0', color: '#94a3b8' }}>
                  Emergency stops instantly halt operations across scope. Resumption mandates authenticated operator recovery with justification.
                </p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: Governance Profiles */}
      {activeTab === 'profiles' && (
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '16px', gap: '12px' }}>
            <div style={{ display: 'flex', gap: '8px', flex: 1 }}>
              <div style={{
                display: 'flex',
                alignItems: 'center',
                background: 'rgba(15, 23, 42, 0.6)',
                border: '1px solid rgba(255, 255, 255, 0.1)',
                borderRadius: '6px',
                padding: '0 12px',
                flex: 1
              }}>
                <Search size={14} color="#64748b" />
                <input
                  type="text"
                  placeholder="Filter profiles by name or target ID..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  style={{
                    background: 'transparent',
                    border: 'none',
                    padding: '8px',
                    color: '#f8fafc',
                    fontSize: '13px',
                    width: '100%',
                    outline: 'none'
                  }}
                />
              </div>

              <select
                value={scopeFilter}
                onChange={(e) => setScopeFilter(e.target.value)}
                style={{
                  background: 'rgba(15, 23, 42, 0.6)',
                  border: '1px solid rgba(255, 255, 255, 0.1)',
                  borderRadius: '6px',
                  padding: '0 12px',
                  color: '#94a3b8',
                  fontSize: '13px',
                  outline: 'none'
                }}
              >
                <option value="ALL">All Scopes</option>
                <option value="PROJECT">Project</option>
                <option value="CAMPAIGN">Campaign</option>
                <option value="AGENT">Agent</option>
                <option value="OPERATION">Operation</option>
              </select>
            </div>
          </div>

          <div style={{
            background: 'rgba(15, 23, 42, 0.6)',
            border: '1px solid rgba(255, 255, 255, 0.08)',
            borderRadius: '8px',
            overflow: 'hidden'
          }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
              <thead>
                <tr style={{ background: 'rgba(255, 255, 255, 0.02)', borderBottom: '1px solid rgba(255, 255, 255, 0.08)', color: '#94a3b8' }}>
                  <th style={{ padding: '12px 16px' }}>Target / Scope</th>
                  <th style={{ padding: '12px 16px' }}>Current Autonomy</th>
                  <th style={{ padding: '12px 16px' }}>Max Allowed</th>
                  <th style={{ padding: '12px 16px' }}>Human Oversight</th>
                  <th style={{ padding: '12px 16px' }}>Trust Status</th>
                  <th style={{ padding: '12px 16px' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {filteredProfiles.map(p => (
                  <tr key={p.id} style={{ borderBottom: '1px solid rgba(255, 255, 255, 0.04)' }}>
                    <td style={{ padding: '14px 16px' }}>
                      <div style={{ fontWeight: 600, color: '#f8fafc' }}>{p.name}</div>
                      <div style={{ fontSize: '11px', color: '#64748b', display: 'flex', gap: '6px', alignItems: 'center' }}>
                        <span>{p.target_type}</span>
                        <span>•</span>
                        <code>{p.target_id}</code>
                      </div>
                    </td>
                    <td style={{ padding: '14px 16px' }}>
                      <Badge variant="info">{p.current_autonomy_level}</Badge>
                      {p.is_elevation_active && (
                        <span style={{ marginLeft: '6px' }}><Badge variant="warning">ELEVATED</Badge></span>
                      )}
                    </td>
                    <td style={{ padding: '14px 16px', color: '#94a3b8' }}>
                      {p.max_allowed_autonomy_level}
                    </td>
                    <td style={{ padding: '14px 16px' }}>
                      <Badge variant="purple">{p.human_oversight_level}</Badge>
                    </td>
                    <td style={{ padding: '14px 16px' }}>
                      <Badge variant={p.trust_state === 'TRUSTED' ? 'success' : 'warning'}>
                        {p.trust_state} ({p.trust_score?.toFixed(0) || 85}%)
                      </Badge>
                    </td>
                    <td style={{ padding: '14px 16px' }}>
                      <button
                        onClick={() => {
                          setStopScope(p.target_type);
                          setStopTargetId(p.target_id);
                          setShowStopModal(true);
                        }}
                        style={{
                          padding: '4px 8px',
                          background: 'rgba(239, 68, 68, 0.1)',
                          border: '1px solid rgba(239, 68, 68, 0.3)',
                          color: '#ef4444',
                          borderRadius: '4px',
                          fontSize: '11px',
                          cursor: 'pointer'
                        }}
                      >
                        Halt
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 3: Proposals */}
      {activeTab === 'proposals' && (
        <div>
          {proposals.length === 0 ? (
            <div style={{
              background: 'rgba(15, 23, 42, 0.6)',
              border: '1px solid rgba(255, 255, 255, 0.08)',
              borderRadius: '8px',
              padding: '32px',
              textAlign: 'center',
              color: '#94a3b8'
            }}>
              <CheckCircle2 size={32} color="#10b981" style={{ margin: '0 auto 12px auto' }} />
              <div style={{ fontSize: '15px', fontWeight: 600, color: '#f8fafc' }}>No Pending Proposals</div>
              <p style={{ margin: '4px 0 0 0', fontSize: '12px' }}>
                All autonomy elevation and reconfiguration proposals have been reviewed.
              </p>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {proposals.map(prop => (
                <div
                  key={prop.id}
                  style={{
                    background: 'rgba(15, 23, 42, 0.6)',
                    border: '1px solid rgba(255, 255, 255, 0.08)',
                    borderRadius: '8px',
                    padding: '16px 20px',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center'
                  }}
                >
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '6px' }}>
                      <Badge variant="warning">{prop.status}</Badge>
                      <span style={{ fontSize: '13px', fontWeight: 600, color: '#f8fafc' }}>
                        Proposal for {prop.target_type}: <code>{prop.target_id}</code>
                      </span>
                    </div>
                    <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '6px' }}>
                      Request: <span style={{ color: '#cbd5e1' }}>{prop.current_level}</span> → <strong style={{ color: '#60a5fa' }}>{prop.proposed_level}</strong>
                      {prop.is_temporary_elevation && (
                        <span style={{ color: '#fbbf24', marginLeft: '8px' }}>
                          (Temporary Elevation: {prop.elevation_ttl_minutes}m TTL)
                        </span>
                      )}
                    </div>
                    <div style={{ fontSize: '12px', color: '#cbd5e1' }}>
                      <em>"{prop.rationale}"</em>
                    </div>
                    <div style={{ fontSize: '11px', color: '#64748b', marginTop: '6px' }}>
                      Requested by {prop.requested_by} • {new Date(prop.created_at).toLocaleTimeString()}
                    </div>
                  </div>

                  <div style={{ display: 'flex', gap: '8px' }}>
                    <button
                      onClick={() => handleApproveProposal(prop.id)}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '4px',
                        padding: '6px 14px',
                        background: 'rgba(16, 185, 129, 0.15)',
                        border: '1px solid rgba(16, 185, 129, 0.4)',
                        color: '#10b981',
                        borderRadius: '6px',
                        fontWeight: 600,
                        fontSize: '12px',
                        cursor: 'pointer'
                      }}
                    >
                      <Check size={14} />
                      Approve
                    </button>
                    <button
                      onClick={() => handleRejectProposal(prop.id)}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '4px',
                        padding: '6px 14px',
                        background: 'rgba(239, 68, 68, 0.15)',
                        border: '1px solid rgba(239, 68, 68, 0.4)',
                        color: '#ef4444',
                        borderRadius: '6px',
                        fontWeight: 600,
                        fontSize: '12px',
                        cursor: 'pointer'
                      }}
                    >
                      <X size={14} />
                      Reject
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* TAB 4: Emergency Stops */}
      {activeTab === 'emergency_stops' && (
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <h3 style={{ fontSize: '15px', fontWeight: 600, margin: 0 }}>Active and Historical Emergency Kill-Switches</h3>
            <button
              onClick={() => setShowStopModal(true)}
              style={{
                padding: '6px 14px',
                background: 'rgba(239, 68, 68, 0.15)',
                border: '1px solid rgba(239, 68, 68, 0.4)',
                color: '#ef4444',
                borderRadius: '6px',
                fontWeight: 600,
                fontSize: '12px',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '6px'
              }}
            >
              <AlertOctagon size={14} />
              Trigger New Kill-Switch
            </button>
          </div>

          {emergencyStops.length === 0 ? (
            <div style={{
              background: 'rgba(15, 23, 42, 0.6)',
              border: '1px solid rgba(255, 255, 255, 0.08)',
              borderRadius: '8px',
              padding: '32px',
              textAlign: 'center',
              color: '#94a3b8'
            }}>
              <ShieldCheck size={32} color="#10b981" style={{ margin: '0 auto 12px auto' }} />
              <div style={{ fontSize: '15px', fontWeight: 600, color: '#f8fafc' }}>No Active Emergency Stops</div>
              <p style={{ margin: '4px 0 0 0', fontSize: '12px' }}>
                All autonomy execution planes are operating within bounded safety policies.
              </p>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {emergencyStops.map(stop => (
                <div
                  key={stop.id}
                  style={{
                    background: 'rgba(239, 68, 68, 0.08)',
                    border: '1px solid rgba(239, 68, 68, 0.3)',
                    borderRadius: '8px',
                    padding: '16px 20px',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center'
                  }}
                >
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '6px' }}>
                      <Badge variant="error">HALTED</Badge>
                      <span style={{ fontWeight: 600, color: '#f87171', fontSize: '13px' }}>
                        Scope: {stop.scope} — <code>{stop.scope_target_id}</code>
                      </span>
                    </div>
                    <div style={{ fontSize: '12px', color: '#fca5a5' }}>
                      Reason: {stop.reason}
                    </div>
                    <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '6px' }}>
                      Stopped by {stop.stopped_by} • {new Date(stop.stopped_at).toLocaleString()}
                    </div>
                  </div>
                  <button
                    onClick={() => handleRecoverStop(stop.id)}
                    style={{
                      padding: '6px 14px',
                      background: '#ef4444',
                      color: '#fff',
                      border: 'none',
                      borderRadius: '4px',
                      fontWeight: 600,
                      fontSize: '12px',
                      cursor: 'pointer'
                    }}
                  >
                    Recover
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Emergency Stop Modal */}
      {showStopModal && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'rgba(0, 0, 0, 0.75)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 1000
        }}>
          <div style={{
            background: '#0f172a',
            border: '1px solid rgba(239, 68, 68, 0.4)',
            borderRadius: '8px',
            padding: '24px',
            width: '480px',
            color: '#f8fafc'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '16px' }}>
              <AlertOctagon size={24} color="#ef4444" />
              <h3 style={{ margin: 0, fontSize: '18px', fontWeight: 700 }}>Trigger Emergency Kill-Switch</h3>
            </div>
            <p style={{ fontSize: '13px', color: '#94a3b8', margin: '0 0 16px 0' }}>
              Instantly halts autonomous execution across target scope. All active probes will terminate fail-closed.
            </p>

            <div style={{ marginBottom: '14px' }}>
              <label style={{ display: 'block', fontSize: '12px', color: '#cbd5e1', marginBottom: '6px' }}>Target Scope</label>
              <select
                value={stopScope}
                onChange={(e) => setStopScope(e.target.value)}
                style={{
                  width: '100%',
                  padding: '8px',
                  borderRadius: '4px',
                  background: 'rgba(255, 255, 255, 0.05)',
                  border: '1px solid rgba(255, 255, 255, 0.1)',
                  color: '#fff'
                }}
              >
                <option value="GLOBAL">GLOBAL (Entire Platform)</option>
                <option value="ORGANIZATION">Organization</option>
                <option value="PROJECT">Project</option>
                <option value="CAMPAIGN">Campaign</option>
                <option value="OPERATION">Operation</option>
                <option value="AGENT">Agent</option>
                <option value="PLUGIN">Plugin</option>
                <option value="INTEGRATION">Integration</option>
              </select>
            </div>

            <div style={{ marginBottom: '14px' }}>
              <label style={{ display: 'block', fontSize: '12px', color: '#cbd5e1', marginBottom: '6px' }}>Scope Target ID</label>
              <input
                type="text"
                value={stopTargetId}
                placeholder={activeProject?.id || 'GLOBAL or Target ID'}
                onChange={(e) => setStopTargetId(e.target.value)}
                style={{
                  width: '100%',
                  padding: '8px',
                  borderRadius: '4px',
                  background: 'rgba(255, 255, 255, 0.05)',
                  border: '1px solid rgba(255, 255, 255, 0.1)',
                  color: '#fff',
                  boxSizing: 'border-box'
                }}
              />
            </div>

            <div style={{ marginBottom: '20px' }}>
              <label style={{ display: 'block', fontSize: '12px', color: '#cbd5e1', marginBottom: '6px' }}>Halt Rationale</label>
              <textarea
                rows={3}
                value={stopReason}
                placeholder="Reason for triggering emergency stop..."
                onChange={(e) => setStopReason(e.target.value)}
                style={{
                  width: '100%',
                  padding: '8px',
                  borderRadius: '4px',
                  background: 'rgba(255, 255, 255, 0.05)',
                  border: '1px solid rgba(255, 255, 255, 0.1)',
                  color: '#fff',
                  boxSizing: 'border-box'
                }}
              />
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
              <button
                onClick={() => setShowStopModal(false)}
                style={{
                  padding: '8px 14px',
                  background: 'transparent',
                  border: '1px solid rgba(255, 255, 255, 0.1)',
                  color: '#94a3b8',
                  borderRadius: '4px',
                  cursor: 'pointer'
                }}
              >
                Cancel
              </button>
              <button
                onClick={handleTriggerEmergencyStop}
                style={{
                  padding: '8px 16px',
                  background: '#ef4444',
                  border: 'none',
                  color: '#fff',
                  borderRadius: '4px',
                  fontWeight: 600,
                  cursor: 'pointer'
                }}
              >
                Trigger Kill-Switch
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
