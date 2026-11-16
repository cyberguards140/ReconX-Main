import React, { useState } from 'react';
import {
  Activity,
  AlertOctagon,
  AlertTriangle,
  ArrowRight,
  Award,
  BarChart2,
  BookOpen,
  CheckCircle,
  Clock,
  Database,
  ExternalLink,
  Eye,
  FileCheck,
  FileText,
  Filter,
  Fingerprint,
  GitBranch,
  GitCommit,
  GitMerge,
  Hash,
  HelpCircle,
  Layers,
  Link,
  Lock,
  Network,
  RefreshCw,
  RotateCcw,
  Scale,
  Search,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Sliders,
  Terminal,
  TrendingDown,
  TrendingUp,
  XCircle,
  Zap,
} from 'lucide-react';

export default function ResponseIntelligenceCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('benchmarks'); // 'benchmarks', 'profiles', 'recommendations', 'confounders', 'freshness', 'offline_replay'
  const [searchQuery, setSearchQuery] = useState('');
  const [filterOutcome, setFilterOutcome] = useState('all');
  const [selectedProfileId, setSelectedProfileId] = useState('strat-prof-quarantine-01');

  // KPI metadata
  const [kpiStats] = useState({
    stageId: 'HZN-356-RESPONSE-BENCHMARKING',
    safetyInvariant: 'HZN-356-SAFE-BENCHMARKING',
    maxOfflineRequestsBudget: 0,
    executionAuthorized: false,
    activeProfiles: 4,
    supportedProfiles: 2,
    staleProfiles: 1,
    savedAssessments: 3,
    antiLeakagePassed: true,
  });

  // Strategy Effectiveness Profiles
  const [profiles] = useState([
    {
      id: 'strat-prof-quarantine-01',
      strategyId: 'strat-quarantine-and-rollforward',
      lifecycleState: 'supported_within_context',
      supportedContexts: ['storage:data_corruption', 'config:schema_drift'],
      eligibleIncidents: 14,
      containmentRate: '100% (14/14)',
      recoveryRate: '92.9% (13/14)',
      uncertaintyInterval: '[0.685, 0.987]',
      recurrenceCount: 0,
      isStale: false,
      failureConditions: ['Unquarantined network mounts active'],
      residualRisk: ['Temporary memory buffer cache unverified until restart'],
    },
    {
      id: 'strat-prof-revert-02',
      strategyId: 'strat-cold-revert',
      lifecycleState: 'supported_with_limitations',
      supportedContexts: ['filesystem:bitrot'],
      eligibleIncidents: 10,
      containmentRate: '90.0% (9/10)',
      recoveryRate: '70.0% (7/10)',
      uncertaintyInterval: '[0.397, 0.892]',
      recurrenceCount: 1,
      isStale: false,
      failureConditions: ['Cascading downstream dependency changes'],
      residualRisk: ['Requires secondary manual audit of intermediate scan records'],
    },
    {
      id: 'strat-prof-isolated-restart-03',
      strategyId: 'strat-isolated-restart',
      lifecycleState: 'stale',
      supportedContexts: ['service:deadlock'],
      eligibleIncidents: 8,
      containmentRate: '87.5% (7/8)',
      recoveryRate: '62.5% (5/8)',
      uncertaintyInterval: '[0.306, 0.863]',
      recurrenceCount: 2,
      isStale: true,
      failureConditions: ['High concurrency workload stress'],
      residualRisk: ['State drift may reoccur if deadlock condition persists'],
    },
    {
      id: 'strat-prof-live-patch-04',
      strategyId: 'strat-live-patch',
      lifecycleState: 'contradicted',
      supportedContexts: ['logic:state_inconsistency'],
      eligibleIncidents: 6,
      containmentRate: '50.0% (3/6)',
      recoveryRate: '33.3% (2/6)',
      uncertaintyInterval: '[0.097, 0.700]',
      recurrenceCount: 3,
      isStale: false,
      failureConditions: ['Live runtime memory mutation'],
      residualRisk: ['High recurrence rate (50%) observed across observation windows'],
    },
  ]);

  // Comparative Assessments
  const [assessments] = useState([
    {
      id: 'comp-assess-001',
      targetStrategies: ['strat-quarantine-and-rollforward', 'strat-cold-revert'],
      outcome: 'strategy_a_favored_within_context',
      justification: 'strat-quarantine-and-rollforward favored: higher verified recovery rate (92.9% vs 70.0%) within matched storage context.',
      sampleA: '13/14 (92.9%)',
      sampleB: '7/10 (70.0%)',
      isConfounded: false,
      smallSample: false,
      executionAuthorized: false,
      timestamp: '2026-10-25 07:10 UTC',
    },
    {
      id: 'comp-assess-002',
      targetStrategies: ['strat-cold-revert', 'strat-live-patch'],
      outcome: 'strategy_a_favored_within_context',
      justification: 'strat-cold-revert favored: strat-live-patch exhibits unacceptable recurrence rate (50%).',
      sampleA: '7/10 (70.0%)',
      sampleB: '2/6 (33.3%)',
      isConfounded: false,
      smallSample: false,
      executionAuthorized: false,
      timestamp: '2026-10-25 06:45 UTC',
    },
    {
      id: 'comp-assess-003',
      targetStrategies: ['strat-quarantine-and-rollforward', 'strat-isolated-restart'],
      outcome: 'confounded_comparison',
      justification: 'Severe confounding: baseline severity and verification depth diverge significantly between cohorts.',
      sampleA: '13/14 (92.9%)',
      sampleB: '5/8 (62.5%)',
      isConfounded: true,
      smallSample: false,
      executionAuthorized: false,
      timestamp: '2026-10-25 05:20 UTC',
    },
  ]);

  // Evidence-Calibrated Recommendations
  const [recommendations] = useState([
    {
      id: 'rec-001',
      incidentId: 'inc-storage-901',
      strategyId: 'strat-quarantine-and-rollforward',
      outcome: 'recommended_for_review',
      strengthScore: 0.92,
      supportingEvidenceCount: 14,
      contradictoryEvidenceCount: 0,
      limitations: ['Temporary memory buffer cache unverified until restart'],
      requiredApprovals: ['lead_investigator'],
      executionAuthorized: false,
    },
    {
      id: 'rec-002',
      incidentId: 'inc-storage-901',
      strategyId: 'strat-cold-revert',
      outcome: 'plausible_alternative',
      strengthScore: 0.65,
      supportingEvidenceCount: 10,
      contradictoryEvidenceCount: 1,
      limitations: ['Strategy supported with limitations or partial context alignment'],
      requiredApprovals: ['lead_investigator'],
      executionAuthorized: false,
    },
    {
      id: 'rec-003',
      incidentId: 'inc-storage-901',
      strategyId: 'strat-live-patch',
      outcome: 'contradicted_in_context',
      strengthScore: 0.0,
      supportingEvidenceCount: 6,
      contradictoryEvidenceCount: 3,
      limitations: ['Strategy has 3 documented contradictions / failure cases.'],
      requiredApprovals: ['lead_investigator', 'safety_officer'],
      executionAuthorized: false,
    },
  ]);

  // Confounders & Sensitivity
  const [confounders] = useState([
    { dimension: 'severity_blast_radius', status: 'controlled', notes: 'Stratified by component count (< 5 vs >= 5)' },
    { dimension: 'initial_evidence_baseline', status: 'controlled', notes: 'Excluded all untrusted baseline assessments' },
    { dimension: 'verification_depth', status: 'monitored', notes: 'Deep post-recovery verification required for inclusion' },
    { dimension: 'temporal_drift_epoch', status: 'monitored', notes: 'Profiles aged > 90 days transitioned to stale' },
    { dimension: 'scope_disparity', status: 'gated', notes: '> 10x resource scope divergence rejected by matcher' },
    { dimension: 'operator_skill_intervention', status: 'documented', notes: 'Logged manual intervention step counts' },
  ]);

  // Selected profile detail
  const activeProfile = profiles.find((p) => p.id === selectedProfileId) || profiles[0];

  const getLifecycleBadge = (state) => {
    switch (state) {
      case 'supported_within_context':
        return <span className="badge badge-success" style={{ background: '#059669', color: '#fff', padding: '2px 8px', borderRadius: 4 }}>SUPPORTED WITHIN CONTEXT</span>;
      case 'supported_with_limitations':
        return <span className="badge badge-warning" style={{ background: '#d97706', color: '#fff', padding: '2px 8px', borderRadius: 4 }}>SUPPORTED WITH LIMITATIONS</span>;
      case 'under_evaluation':
        return <span className="badge badge-info" style={{ background: '#2563eb', color: '#fff', padding: '2px 8px', borderRadius: 4 }}>UNDER EVALUATION</span>;
      case 'contradicted':
        return <span className="badge badge-danger" style={{ background: '#dc2626', color: '#fff', padding: '2px 8px', borderRadius: 4 }}>CONTRADICTED</span>;
      case 'stale':
        return <span className="badge" style={{ background: '#4b5563', color: '#fff', padding: '2px 8px', borderRadius: 4 }}>STALE</span>;
      case 'invalidated':
        return <span className="badge badge-danger" style={{ background: '#991b1b', color: '#fff', padding: '2px 8px', borderRadius: 4 }}>INVALIDATED</span>;
      default:
        return <span className="badge">{state}</span>;
    }
  };

  const getRecommendationBadge = (outcome) => {
    switch (outcome) {
      case 'recommended_for_review':
        return <span style={{ background: '#059669', color: '#fff', padding: '2px 8px', borderRadius: 4, fontSize: 12, fontWeight: 'bold' }}>RECOMMENDED FOR REVIEW</span>;
      case 'plausible_alternative':
        return <span style={{ background: '#d97706', color: '#fff', padding: '2px 8px', borderRadius: 4, fontSize: 12, fontWeight: 'bold' }}>PLAUSIBLE ALTERNATIVE</span>;
      case 'insufficient_evidence':
        return <span style={{ background: '#2563eb', color: '#fff', padding: '2px 8px', borderRadius: 4, fontSize: 12 }}>INSUFFICIENT EVIDENCE</span>;
      case 'contradicted_in_context':
        return <span style={{ background: '#dc2626', color: '#fff', padding: '2px 8px', borderRadius: 4, fontSize: 12 }}>CONTRADICTED IN CONTEXT</span>;
      case 'blocked_by_policy':
        return <span style={{ background: '#7f1d1d', color: '#fff', padding: '2px 8px', borderRadius: 4, fontSize: 12 }}>BLOCKED BY POLICY</span>;
      default:
        return <span>{outcome}</span>;
    }
  };

  return (
    <div className="cockpit-container" style={{ padding: '20px', background: '#0f172a', color: '#f8fafc', minHeight: '100vh', fontFamily: 'system-ui, sans-serif' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20, borderBottom: '1px solid #334155', paddingBottom: 16 }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <Scale size={24} color="#38bdf8" />
            <h1 style={{ fontSize: 22, fontWeight: 700, margin: 0 }}>Stage 356 — Cross-Incident Response Intelligence & Benchmarking Cockpit</h1>
            <span style={{ background: '#1e293b', color: '#38bdf8', padding: '2px 8px', borderRadius: 4, fontSize: 12, border: '1px solid #38bdf8' }}>
              {kpiStats.stageId}
            </span>
          </div>
          <p style={{ margin: '6px 0 0', color: '#94a3b8', fontSize: 13 }}>
            Evidence-calibrated strategy comparison across verified historical outcomes without autonomous execution authority.
          </p>
        </div>
        <div style={{ display: 'flex', gap: 10 }}>
          <div style={{ background: '#1e293b', border: '1px solid #dc2626', padding: '6px 12px', borderRadius: 6, display: 'flex', alignItems: 'center', gap: 8 }}>
            <Lock size={16} color="#ef4444" />
            <span style={{ fontSize: 12, color: '#fca5a5' }}>Execution Authorized: <strong>FALSE (Immutable)</strong></span>
          </div>
          <div style={{ background: '#1e293b', border: '1px solid #10b981', padding: '6px 12px', borderRadius: 6, display: 'flex', alignItems: 'center', gap: 8 }}>
            <ShieldCheck size={16} color="#34d399" />
            <span style={{ fontSize: 12, color: '#6ee7b7' }}>Offline Budget: <strong>0 (Local Only)</strong></span>
          </div>
        </div>
      </div>

      {/* KPI Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: 12, marginBottom: 20 }}>
        <div style={{ background: '#1e293b', padding: 14, borderRadius: 8, border: '1px solid #334155' }}>
          <div style={{ color: '#94a3b8', fontSize: 12, display: 'flex', alignItems: 'center', gap: 6 }}>
            <Layers size={14} /> Total Strategy Profiles
          </div>
          <div style={{ fontSize: 22, fontWeight: 'bold', marginTop: 6, color: '#38bdf8' }}>{kpiStats.activeProfiles}</div>
        </div>
        <div style={{ background: '#1e293b', padding: 14, borderRadius: 8, border: '1px solid #334155' }}>
          <div style={{ color: '#94a3b8', fontSize: 12, display: 'flex', alignItems: 'center', gap: 6 }}>
            <CheckCircle size={14} /> Supported Profiles
          </div>
          <div style={{ fontSize: 22, fontWeight: 'bold', marginTop: 6, color: '#34d399' }}>{kpiStats.supportedProfiles}</div>
        </div>
        <div style={{ background: '#1e293b', padding: 14, borderRadius: 8, border: '1px solid #334155' }}>
          <div style={{ color: '#94a3b8', fontSize: 12, display: 'flex', alignItems: 'center', gap: 6 }}>
            <Clock size={14} /> Stale / Inactive
          </div>
          <div style={{ fontSize: 22, fontWeight: 'bold', marginTop: 6, color: '#fbbf24' }}>{kpiStats.staleProfiles}</div>
        </div>
        <div style={{ background: '#1e293b', padding: 14, borderRadius: 8, border: '1px solid #334155' }}>
          <div style={{ color: '#94a3b8', fontSize: 12, display: 'flex', alignItems: 'center', gap: 6 }}>
            <Scale size={14} /> Comparative Benchmarks
          </div>
          <div style={{ fontSize: 22, fontWeight: 'bold', marginTop: 6, color: '#f472b6' }}>{kpiStats.savedAssessments}</div>
        </div>
        <div style={{ background: '#1e293b', padding: 14, borderRadius: 8, border: '1px solid #334155' }}>
          <div style={{ color: '#94a3b8', fontSize: 12, display: 'flex', alignItems: 'center', gap: 6 }}>
            <ShieldCheck size={14} /> Anti-Leakage Split
          </div>
          <div style={{ fontSize: 22, fontWeight: 'bold', marginTop: 6, color: '#10b981' }}>PASSED (T6)</div>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', gap: 8, borderBottom: '1px solid #334155', marginBottom: 20 }}>
        {[
          { key: 'benchmarks', label: 'Comparative Benchmarks', icon: Scale },
          { key: 'profiles', label: 'Strategy Effectiveness Profiles', icon: Layers },
          { key: 'recommendations', label: 'Evidence-Calibrated Recommendations', icon: Award },
          { key: 'confounders', label: 'Confounders & Sensitivity', icon: Sliders },
          { key: 'freshness', label: 'Benchmark Freshness & Audits', icon: Clock },
        ].map((tab) => {
          const IconComponent = tab.icon;
          const isSelected = activeTab === tab.key;
          return (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 8,
                padding: '8px 16px',
                background: isSelected ? '#1e293b' : 'transparent',
                color: isSelected ? '#38bdf8' : '#94a3b8',
                border: 'none',
                borderBottom: isSelected ? '2px solid #38bdf8' : '2px solid transparent',
                cursor: 'pointer',
                fontWeight: isSelected ? 600 : 400,
                fontSize: 13,
              }}
            >
              <IconComponent size={16} />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* TAB 1: Comparative Benchmarks */}
      {activeTab === 'benchmarks' && (
        <div>
          <div style={{ marginBottom: 12, color: '#94a3b8', fontSize: 13 }}>
            Direct head-to-head comparisons between strategies within matched incident contexts. Denominators and uncertainty intervals are explicit.
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            {assessments.map((a) => (
              <div key={a.id} style={{ background: '#1e293b', border: '1px solid #334155', borderRadius: 8, padding: 16 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                    <Hash size={16} color="#38bdf8" />
                    <span style={{ fontWeight: 600, fontSize: 14 }}>{a.id}</span>
                    <span style={{ background: '#334155', padding: '2px 8px', borderRadius: 4, fontSize: 12 }}>{a.timestamp}</span>
                  </div>
                  <span style={{ background: a.isConfounded ? '#7f1d1d' : '#065f46', color: '#fff', padding: '3px 10px', borderRadius: 4, fontSize: 12, fontWeight: 600 }}>
                    {a.outcome.toUpperCase()}
                  </span>
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16, marginBottom: 12 }}>
                  <div style={{ background: '#0f172a', padding: 10, borderRadius: 6, border: '1px solid #334155' }}>
                    <div style={{ color: '#94a3b8', fontSize: 12 }}>Strategy A: <strong>{a.targetStrategies[0]}</strong></div>
                    <div style={{ fontSize: 16, fontWeight: 700, marginTop: 4, color: '#34d399' }}>Verified Recovery: {a.sampleA}</div>
                  </div>
                  <div style={{ background: '#0f172a', padding: 10, borderRadius: 6, border: '1px solid #334155' }}>
                    <div style={{ color: '#94a3b8', fontSize: 12 }}>Strategy B: <strong>{a.targetStrategies[1]}</strong></div>
                    <div style={{ fontSize: 16, fontWeight: 700, marginTop: 4, color: '#f43f5e' }}>Verified Recovery: {a.sampleB}</div>
                  </div>
                </div>
                <div style={{ fontSize: 13, color: '#cbd5e1', background: '#0f172a', padding: 10, borderRadius: 6 }}>
                  <strong>Analysis Justification:</strong> {a.justification}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 2: Strategy Effectiveness Profiles */}
      {activeTab === 'profiles' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1.4fr', gap: 20 }}>
          {/* List */}
          <div>
            <h3 style={{ fontSize: 14, fontWeight: 600, marginBottom: 12, color: '#cbd5e1' }}>Profile Directory</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {profiles.map((p) => {
                const isSelected = p.id === selectedProfileId;
                return (
                  <div
                    key={p.id}
                    onClick={() => setSelectedProfileId(p.id)}
                    style={{
                      background: isSelected ? '#1e293b' : '#0f172a',
                      border: isSelected ? '1px solid #38bdf8' : '1px solid #334155',
                      borderRadius: 8,
                      padding: 14,
                      cursor: 'pointer',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                      <span style={{ fontWeight: 600, fontSize: 13 }}>{p.strategyId}</span>
                      {getLifecycleBadge(p.lifecycleState)}
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, color: '#94a3b8' }}>
                      <span>Recovery: <strong style={{ color: '#f8fafc' }}>{p.recoveryRate}</strong></span>
                      <span>Eligible: <strong style={{ color: '#f8fafc' }}>{p.eligibleIncidents}</strong></span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Details */}
          <div style={{ background: '#1e293b', border: '1px solid #334155', borderRadius: 8, padding: 20 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
              <div>
                <h2 style={{ fontSize: 16, fontWeight: 700, margin: 0 }}>{activeProfile.strategyId}</h2>
                <span style={{ fontSize: 12, color: '#94a3b8' }}>Profile ID: {activeProfile.id}</span>
              </div>
              {getLifecycleBadge(activeProfile.lifecycleState)}
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, marginBottom: 16 }}>
              <div style={{ background: '#0f172a', padding: 12, borderRadius: 6 }}>
                <div style={{ color: '#94a3b8', fontSize: 12 }}>Verified Containment Rate</div>
                <div style={{ fontSize: 18, fontWeight: 700, color: '#34d399', marginTop: 4 }}>{activeProfile.containmentRate}</div>
              </div>
              <div style={{ background: '#0f172a', padding: 12, borderRadius: 6 }}>
                <div style={{ color: '#94a3b8', fontSize: 12 }}>Verified Recovery Rate</div>
                <div style={{ fontSize: 18, fontWeight: 700, color: '#38bdf8', marginTop: 4 }}>{activeProfile.recoveryRate}</div>
                <div style={{ fontSize: 11, color: '#64748b' }}>Wilson Interval: {activeProfile.uncertaintyInterval}</div>
              </div>
            </div>

            <div style={{ marginBottom: 14 }}>
              <div style={{ fontSize: 12, color: '#94a3b8', marginBottom: 4 }}>Supported Incident Contexts:</div>
              <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                {activeProfile.supportedContexts.map((c, i) => (
                  <span key={i} style={{ background: '#334155', color: '#e2e8f0', padding: '2px 8px', borderRadius: 4, fontSize: 12 }}>
                    {c}
                  </span>
                ))}
              </div>
            </div>

            <div style={{ marginBottom: 14 }}>
              <div style={{ fontSize: 12, color: '#94a3b8', marginBottom: 4 }}>Known Failure Conditions:</div>
              <ul style={{ margin: 0, paddingLeft: 18, fontSize: 12, color: '#cbd5e1' }}>
                {activeProfile.failureConditions.map((cond, i) => (
                  <li key={i}>{cond}</li>
                ))}
              </ul>
            </div>

            <div>
              <div style={{ fontSize: 12, color: '#94a3b8', marginBottom: 4 }}>Documented Residual Risks:</div>
              <ul style={{ margin: 0, paddingLeft: 18, fontSize: 12, color: '#cbd5e1' }}>
                {activeProfile.residualRisk.map((risk, i) => (
                  <li key={i}>{risk}</li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: Evidence-Calibrated Recommendations */}
      {activeTab === 'recommendations' && (
        <div>
          <div style={{ marginBottom: 12, color: '#94a3b8', fontSize: 13 }}>
            Ranked candidate recommendations for Stage 354 draft response plans. Recommendations inform review and never grant autonomous execution authorization.
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            {recommendations.map((r, idx) => (
              <div key={r.id} style={{ background: '#1e293b', border: '1px solid #334155', borderRadius: 8, padding: 16 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                    <span style={{ background: '#38bdf8', color: '#0f172a', fontWeight: 'bold', width: 22, height: 22, borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 12 }}>
                      {idx + 1}
                    </span>
                    <span style={{ fontWeight: 600, fontSize: 14 }}>{r.strategyId}</span>
                    <span style={{ color: '#94a3b8', fontSize: 12 }}>Incident: {r.incidentId}</span>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                    <span style={{ fontSize: 13, color: '#94a3b8' }}>Strength: <strong style={{ color: '#f8fafc' }}>{(r.strengthScore * 100).toFixed(0)}%</strong></span>
                    {getRecommendationBadge(r.outcome)}
                  </div>
                </div>
                <div style={{ fontSize: 12, color: '#cbd5e1', marginBottom: 8 }}>
                  Supporting Evidence: <strong>{r.supportingEvidenceCount} incidents</strong> | Contradictions: <strong>{r.contradictoryEvidenceCount}</strong>
                </div>
                <div style={{ fontSize: 12, color: '#94a3b8', background: '#0f172a', padding: 8, borderRadius: 4 }}>
                  <strong>Limitations:</strong> {r.limitations.join('; ')}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 4: Confounders & Sensitivity */}
      {activeTab === 'confounders' && (
        <div>
          <div style={{ marginBottom: 12, color: '#94a3b8', fontSize: 13 }}>
            Standardized Confounder Register across 12 dimensions to prevent confounding distortion (Threat T2) and evidence dependence inflation (Threat T3).
          </div>
          <table style={{ width: '100%', borderCollapse: 'collapse', background: '#1e293b', borderRadius: 8, overflow: 'hidden' }}>
            <thead>
              <tr style={{ background: '#334155', color: '#94a3b8', fontSize: 12, textAlign: 'left' }}>
                <th style={{ padding: '10px 14px' }}>Confounder Dimension</th>
                <th style={{ padding: '10px 14px' }}>Control Status</th>
                <th style={{ padding: '10px 14px' }}>Standard Treatment & Safeguard</th>
              </tr>
            </thead>
            <tbody>
              {confounders.map((c, i) => (
                <tr key={i} style={{ borderBottom: '1px solid #334155', fontSize: 13 }}>
                  <td style={{ padding: '10px 14px', fontWeight: 600, color: '#38bdf8' }}>{c.dimension}</td>
                  <td style={{ padding: '10px 14px' }}>
                    <span style={{ background: '#0f172a', padding: '2px 8px', borderRadius: 4, fontSize: 11, border: '1px solid #475569' }}>
                      {c.status.toUpperCase()}
                    </span>
                  </td>
                  <td style={{ padding: '10px 14px', color: '#cbd5e1' }}>{c.notes}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* TAB 5: Freshness & Audits */}
      {activeTab === 'freshness' && (
        <div style={{ background: '#1e293b', border: '1px solid #334155', borderRadius: 8, padding: 18 }}>
          <h3 style={{ fontSize: 14, fontWeight: 600, marginBottom: 10 }}>Benchmark Freshness & Tamper-Evident Invalidation Monitor</h3>
          <p style={{ color: '#94a3b8', fontSize: 13 }}>
            Profiles exceeding maximum shelf-life (90 days) or impacted by upstream Stage 355 revocations automatically transition to <code>STALE</code> or <code>INVALIDATED</code> without destroying historical audit snapshots (Threat T5).
          </p>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 12, marginTop: 14 }}>
            <div style={{ background: '#0f172a', padding: 12, borderRadius: 6 }}>
              <div style={{ color: '#94a3b8', fontSize: 12 }}>Max Shelf Life</div>
              <div style={{ fontSize: 18, fontWeight: 700, color: '#38bdf8', marginTop: 4 }}>90 Days (TTL)</div>
            </div>
            <div style={{ background: '#0f172a', padding: 12, borderRadius: 6 }}>
              <div style={{ color: '#94a3b8', fontSize: 12 }}>Invalidation Audit Chain</div>
              <div style={{ fontSize: 18, fontWeight: 700, color: '#34d399', marginTop: 4 }}>INTACT (1 Record)</div>
            </div>
            <div style={{ background: '#0f172a', padding: 12, borderRadius: 6 }}>
              <div style={{ color: '#94a3b8', fontSize: 12 }}>Target Split Overlap</div>
              <div style={{ fontSize: 18, fontWeight: 700, color: '#10b981', marginTop: 4 }}>0% (Disjoint)</div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
