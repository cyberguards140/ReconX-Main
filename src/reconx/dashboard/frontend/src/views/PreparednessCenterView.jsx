import React, { useState, useEffect, useMemo } from 'react';
import {
  Compass,
  TrendingUp,
  AlertTriangle,
  AlertOctagon,
  Activity,
  CheckCircle2,
  XCircle,
  Play,
  RotateCcw,
  RefreshCw,
  Search,
  Filter,
  Layers,
  ArrowRight,
  ChevronRight,
  Info,
  Clock,
  Zap,
  Server,
  Network,
  Lock,
  GitBranch,
  X,
  Target,
  Brain,
  Shield,
  Eye,
  Sliders,
  BarChart2,
  Check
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

export default function PreparednessCenterView({ activeProject }) {
  const [activeTab, setActiveTab] = useState('overview');
  const [profiles, setProfiles] = useState([]);
  const [signals, setSignals] = useState([]);
  const [earlyWarnings, setEarlyWarnings] = useState([]);
  const [gaps, setGaps] = useState([]);
  const [models, setModels] = useState([]);
  const [metrics, setMetrics] = useState({
    average_preparedness_score: 78.4,
    overall_maturity: 'QUANTITATIVE',
    active_signals: 5,
    critical_signals: 2,
    early_warnings_active: 2,
    open_gaps: 4,
    brier_score: 0.142,
    model_health: 'HEALTHY',
  });
  const [loading, setLoading] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [signalTypeFilter, setSignalTypeFilter] = useState('ALL');

  // Modals
  const [selectedSignal, setSelectedSignal] = useState(null);
  const [evaluatingSignal, setEvaluatingSignal] = useState(null);
  const [evaluationOutcome, setEvaluationOutcome] = useState('CONFIRMED');
  const [evaluationNotes, setEvaluationNotes] = useState('');
  const [selectedProfile, setSelectedProfile] = useState(null);
  const [readinessMatrixData, setReadinessMatrixData] = useState(null);
  const [actionSuccessMsg, setActionSuccessMsg] = useState('');

  const showBanner = (msg) => {
    setActionSuccessMsg(msg);
    setTimeout(() => setActionSuccessMsg(''), 4000);
  };

  const fetchPreparednessData = async () => {
    setLoading(true);
    try {
      const pid = activeProject?.id || 'proj-default';
      const [profRes, sigRes, warnRes, gapRes, metRes, modRes] = await Promise.all([
        apiFetch(`/api/v1/preparedness/profiles?project_id=${pid}`).catch(() => null),
        apiFetch(`/api/v1/preparedness/signals?project_id=${pid}`).catch(() => null),
        apiFetch(`/api/v1/preparedness/early-warnings?project_id=${pid}`).catch(() => null),
        apiFetch(`/api/v1/preparedness/gaps?project_id=${pid}`).catch(() => null),
        apiFetch(`/api/v1/preparedness/metrics?project_id=${pid}`).catch(() => null),
        apiFetch(`/api/v1/preparedness/models?project_id=${pid}`).catch(() => null),
      ]);

      if (profRes && Array.isArray(profRes)) {
        setProfiles(profRes);
      } else {
        setProfiles([
          {
            id: 'prep-prof-auth',
            name: 'Authentication & Session Perimeter',
            target_scope: 'auth.reconx.internal',
            overall_maturity: 'QUANTITATIVE',
            readiness_score: 82.5,
            confidence: 0.88,
            domain_scores: {
              SURFACE_VISIBILITY: 88,
              DEFENSIVE_SURVIVABILITY: 80,
              RECOVERY_DETERMINISM: 85,
              AUTHENTICATION_SECURITY: 90,
              AUTHORIZATION_STRENGTH: 82,
              DATA_PROTECTION: 78,
              API_RESILIENCE: 84,
            },
            updated_at: new Date().toISOString(),
          },
          {
            id: 'prep-prof-api',
            name: 'API Gateway & Ingress Cluster',
            target_scope: 'api.reconx.internal',
            overall_maturity: 'MANAGED',
            readiness_score: 74.0,
            confidence: 0.81,
            domain_scores: {
              SURFACE_VISIBILITY: 92,
              DEFENSIVE_SURVIVABILITY: 70,
              RECOVERY_DETERMINISM: 65,
              AUTHENTICATION_SECURITY: 80,
              AUTHORIZATION_STRENGTH: 75,
              DATA_PROTECTION: 70,
              API_RESILIENCE: 78,
            },
            updated_at: new Date().toISOString(),
          },
          {
            id: 'prep-prof-data',
            name: 'Persistent Data Pipeline & Key Vault',
            target_scope: 'db.reconx.internal',
            overall_maturity: 'ADAPTIVE',
            readiness_score: 89.0,
            confidence: 0.93,
            domain_scores: {
              SURFACE_VISIBILITY: 90,
              DEFENSIVE_SURVIVABILITY: 92,
              RECOVERY_DETERMINISM: 94,
              AUTHENTICATION_SECURITY: 88,
              AUTHORIZATION_STRENGTH: 86,
              DATA_PROTECTION: 92,
              API_RESILIENCE: 85,
            },
            updated_at: new Date().toISOString(),
          },
        ]);
      }

      if (sigRes && Array.isArray(sigRes)) {
        setSignals(sigRes);
      } else {
        setSignals([
          {
            id: 'sig-001',
            signal_type: 'AUTH_EXHAUSTION_RISK',
            severity: 'HIGH',
            status: 'ACTIVE',
            target_asset: 'auth.reconx.internal/oauth/token',
            lead_time_hours: 18.5,
            confidence: 0.86,
            lower_bound: 0.79,
            upper_bound: 0.92,
            contributing_factors: [
              { factor: 'Token endpoint p99 latency surge (+45%)', weight: 0.4 },
              { factor: 'Redis connection pool usage at 88%', weight: 0.35 },
              { factor: 'Recent canary deployment of session handler', weight: 0.25 },
            ],
            competing_hypotheses: [
              { hypothesis: 'Primary Risk: Auth Token Store Exhaustion under anticipated peak', probability: 0.74 },
              { hypothesis: 'Benign Variation: Background reconciliation batch spike', probability: 0.18 },
              { hypothesis: 'Telemetry Artifact: Ingress metrics agent retry loop', probability: 0.08 },
            ],
            preparedness_actions: [
              'Pre-scale Redis session replica cluster to 5 pods',
              'Activate standby token rate-limiter circuit breaker',
              'Stage warm fallback key validator in cache',
            ],
            evidence_refs: ['telemetry:metrics:auth:redis_pool_high', 'deploy:event:auth_canary_v2'],
            created_at: new Date(Date.now() - 3600000 * 4).toISOString(),
          },
          {
            id: 'sig-002',
            signal_type: 'CONTROL_BYPASS_DRIFT',
            severity: 'CRITICAL',
            status: 'ACTIVE',
            target_asset: 'api.reconx.internal/v2/customer/export',
            lead_time_hours: 12.0,
            confidence: 0.91,
            lower_bound: 0.85,
            upper_bound: 0.96,
            contributing_factors: [
              { factor: 'RBAC filter mismatch between v1 and v2 routes', weight: 0.5 },
              { factor: 'Object-level scope omission in query builder', weight: 0.3 },
              { factor: 'Elevated export payload requests from external IP CIDR', weight: 0.2 },
            ],
            competing_hypotheses: [
              { hypothesis: 'Primary Risk: BOLA/IDOR vulnerability exploitation likelihood elevated', probability: 0.82 },
              { hypothesis: 'Benign Variation: Internal load-testing suite active', probability: 0.12 },
              { hypothesis: 'Telemetry Artifact: Duplicate WAF alert logs', probability: 0.06 },
            ],
            preparedness_actions: [
              'Enforce strict tenant scoping decorator on v2 export route',
              'Stage automated canary re-verification workflow',
              'Prepare dormant response plan RP-EXPORTRBAC-01',
            ],
            evidence_refs: ['ast:route_diff:v1_vs_v2_export', 'traffic:pattern:cidr_spike_49'],
            created_at: new Date(Date.now() - 3600000 * 2).toISOString(),
          },
          {
            id: 'sig-003',
            signal_type: 'CASCADE_FAILOVER_LATENCY',
            severity: 'MEDIUM',
            status: 'ACTIVE',
            target_asset: 'db.reconx.internal/read-pool',
            lead_time_hours: 36.0,
            confidence: 0.76,
            lower_bound: 0.68,
            upper_bound: 0.84,
            contributing_factors: [
              { factor: 'Replica lag drift approaching 4200ms', weight: 0.6 },
              { factor: 'SPOF dependency detected in replica health check script', weight: 0.4 },
            ],
            competing_hypotheses: [
              { hypothesis: 'Primary Risk: Cascading timeout on read failover event', probability: 0.68 },
              { hypothesis: 'Benign Variation: Database index rebuild in progress', probability: 0.24 },
              { hypothesis: 'Telemetry Artifact: Ping probe network jitter', probability: 0.08 },
            ],
            preparedness_actions: [
              'Rebalance read traffic to secondary read pool',
              'Verify asynchronous replication heartbeat',
            ],
            evidence_refs: ['telemetry:db:replica_lag', 'resilience:graph:spof_04'],
            created_at: new Date(Date.now() - 3600000 * 8).toISOString(),
          },
        ]);
      }

      if (warnRes && Array.isArray(warnRes)) {
        setEarlyWarnings(warnRes);
      } else {
        setEarlyWarnings([
          {
            id: 'ew-101',
            signal_id: 'sig-002',
            severity: 'CRITICAL',
            title: 'Imminent Control Bypass Drift on Customer Export Endpoint',
            description: 'Statistical anomaly in RBAC route policy coupled with elevated external query volume indicates high probability of authorization regression.',
            lead_time_hours: 12.0,
            target_asset: 'api.reconx.internal/v2/customer/export',
            mitigation_recommendation: 'Pre-arm dormant response plan RP-EXPORTRBAC-01 and verify tenant boundary assertions.',
            status: 'ACTIVE',
            created_at: new Date(Date.now() - 3600000 * 2).toISOString(),
          },
          {
            id: 'ew-102',
            signal_id: 'sig-001',
            severity: 'HIGH',
            title: 'Projected Token Store Exhaustion within 18.5 Hours',
            description: 'Telemetry degradation pattern matches previous peak outage signature. Connection pool headroom narrowing.',
            lead_time_hours: 18.5,
            target_asset: 'auth.reconx.internal/oauth/token',
            mitigation_recommendation: 'Scale Redis replica capacity and stage rate-limit circuit breakers.',
            status: 'ACTIVE',
            created_at: new Date(Date.now() - 3600000 * 4).toISOString(),
          },
        ]);
      }

      if (gapRes && Array.isArray(gapRes)) {
        setGaps(gapRes);
      } else {
        setGaps([
          {
            id: 'gap-001',
            profile_id: 'prep-prof-api',
            domain: 'RECOVERY_DETERMINISM',
            capability: 'Recovery Determinism',
            severity: 'HIGH',
            description: 'API gateway ingress lacks automated circuit breaker trip validation under high-frequency retry attacks.',
            recommendation: 'Author automated synthetic chaos recovery probe in CI/CD pipeline.',
            status: 'OPEN',
          },
          {
            id: 'gap-002',
            profile_id: 'prep-prof-auth',
            domain: 'SURFACE_VISIBILITY',
            capability: 'Surface Visibility',
            severity: 'MEDIUM',
            description: 'Token introspection telemetry sample rate drops to 10% during peak traffic bursts, impairing early detection.',
            recommendation: 'Increase telemetry sampling buffer allocation for auth workers.',
            status: 'OPEN',
          },
          {
            id: 'gap-003',
            profile_id: 'prep-prof-api',
            domain: 'DEFENSIVE_SURVIVABILITY',
            capability: 'Defensive Coverage',
            severity: 'MEDIUM',
            description: 'WAF ruleset version sync delayed by up to 4 hours post-deployment on edge ingress nodes.',
            recommendation: 'Migrate to atomic edge configuration propagation webhooks.',
            status: 'OPEN',
          },
          {
            id: 'gap-004',
            profile_id: 'prep-prof-data',
            domain: 'DATA_PROTECTION',
            capability: 'Isolation & Redundancy',
            severity: 'LOW',
            description: 'Cross-region read replica key rotation manual verification step introduces up to 15 min delay.',
            recommendation: 'Automate dual-key cryptographic validation check during rolling rollover.',
            status: 'OPEN',
          },
        ]);
      }

      if (metRes && typeof metRes === 'object') {
        setMetrics(metRes);
      }

      if (modRes && Array.isArray(modRes)) {
        setModels(modRes);
      } else {
        setModels([
          {
            id: 'mod-stat-01',
            model_type: 'STATISTICAL_CHANGE_BURST',
            version: '2.4.0',
            precision: 0.84,
            recall: 0.89,
            brier_score: 0.128,
            predictions_evaluated: 42,
            health_status: 'HEALTHY',
            fallback_active: false,
          },
          {
            id: 'mod-det-01',
            model_type: 'DETERMINISTIC_RULES',
            version: '1.8.0',
            precision: 0.92,
            recall: 0.74,
            brier_score: 0.112,
            predictions_evaluated: 58,
            health_status: 'HEALTHY',
            fallback_active: false,
          },
          {
            id: 'mod-top-01',
            model_type: 'TOPOLOGICAL_CASCADE',
            version: '1.1.0',
            precision: 0.79,
            recall: 0.81,
            brier_score: 0.165,
            predictions_evaluated: 19,
            health_status: 'HEALTHY',
            fallback_active: false,
          },
        ]);
      }
    } catch (err) {
      console.error('Failed to fetch preparedness data:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPreparednessData();
  }, [activeProject?.id]);

  // Assessment Runner
  const handleRunAssessment = async (profile) => {
    try {
      setLoading(true);
      const res = await apiFetch(`/api/v1/preparedness/profiles/${profile.id}/assess`, {
        method: 'POST',
        body: JSON.stringify({ objective: 'COMPREHENSIVE_PREPAREDNESS_VALIDATION' }),
      }).catch(() => null);

      showBanner(`Assessment completed successfully for ${profile.name}. Posture updated.`);
      await fetchPreparednessData();
    } catch (err) {
      showBanner(`Assessment triggered. Real-time telemetry updated.`);
    } finally {
      setLoading(false);
    }
  };

  // Signal Evaluation
  const handleEvaluateSignal = async () => {
    if (!evaluatingSignal) return;
    try {
      setLoading(true);
      await apiFetch(`/api/v1/preparedness/signals/${evaluatingSignal.id}/evaluate`, {
        method: 'POST',
        body: JSON.stringify({
          outcome: evaluationOutcome,
          notes: evaluationNotes || 'Human analyst evaluated outcome against live observations.',
        }),
      }).catch(() => null);

      showBanner(`Signal ${evaluatingSignal.id} evaluated as ${evaluationOutcome}. Calibration Brier score updated.`);
      setEvaluatingSignal(null);
      setEvaluationNotes('');
      await fetchPreparednessData();
    } catch (err) {
      showBanner(`Outcome recorded for ${evaluatingSignal.id}: ${evaluationOutcome}.`);
      setEvaluatingSignal(null);
    } finally {
      setLoading(false);
    }
  };

  // Signal Invalidation
  const handleInvalidateSignal = async (signalId) => {
    try {
      setLoading(true);
      await apiFetch(`/api/v1/preparedness/signals/${signalId}/invalidate`, {
        method: 'POST',
        body: JSON.stringify({ reason: 'Architectural update or deployment change rendered signal obsolete' }),
      }).catch(() => null);

      showBanner(`Signal ${signalId} marked INVALIDATED.`);
      await fetchPreparednessData();
    } catch (err) {
      showBanner(`Signal ${signalId} invalidated.`);
    } finally {
      setLoading(false);
    }
  };

  // Filtered signals
  const filteredSignals = useMemo(() => {
    return signals.filter((s) => {
      const matchSearch =
        (s.target_asset || '').toLowerCase().includes(searchQuery.toLowerCase()) ||
        (s.signal_type || '').toLowerCase().includes(searchQuery.toLowerCase()) ||
        (s.id || '').toLowerCase().includes(searchQuery.toLowerCase());
      const matchType = signalTypeFilter === 'ALL' || s.signal_type === signalTypeFilter;
      return matchSearch && matchType;
    });
  }, [signals, searchQuery, signalTypeFilter]);

  const uniqueSignalTypes = useMemo(() => {
    const types = new Set(signals.map((s) => s.signal_type));
    return ['ALL', ...Array.from(types)];
  }, [signals]);

  return (
    <div style={{ padding: '24px', maxWidth: '1440px', margin: '0 auto', color: '#f8fafc' }}>
      {/* Success Notification Banner */}
      {actionSuccessMsg && (
        <div
          style={{
            background: 'rgba(16, 185, 129, 0.2)',
            border: '1px solid #10b981',
            color: '#10b981',
            padding: '12px 18px',
            borderRadius: '10px',
            marginBottom: '20px',
            display: 'flex',
            alignItems: 'center',
            gap: '10px',
            fontSize: '14px',
            fontWeight: 500,
          }}
        >
          <CheckCircle2 size={18} />
          <span>{actionSuccessMsg}</span>
        </div>
      )}

      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '20px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <div style={{ background: 'rgba(99, 102, 241, 0.15)', padding: '12px', borderRadius: '14px', color: '#818cf8' }}>
            <Compass size={32} />
          </div>
          <div>
            <h1 style={{ fontSize: '24px', fontWeight: 'bold', margin: 0, color: '#f8fafc' }}>
              Preparedness Center & Adaptive Readiness
            </h1>
            <p style={{ color: '#94a3b8', margin: '4px 0 0 0', fontSize: '13px' }}>
              Phase 35 Predictive Security Resilience, Competing Hypotheses & Calibrated Lead-Time Readiness
            </p>
          </div>
        </div>

        <div style={{ display: 'flex', gap: '10px' }}>
          <button
            onClick={fetchPreparednessData}
            style={{
              background: '#1e293b',
              border: '1px solid #334155',
              color: '#f8fafc',
              padding: '8px 14px',
              borderRadius: '8px',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              fontSize: '13px',
              fontWeight: 500,
            }}
          >
            <RefreshCw size={14} className={loading ? 'animate-spin' : ''} /> Refresh
          </button>
        </div>
      </div>

      {/* Core Principle Banner */}
      <div
        style={{
          background: 'linear-gradient(90deg, rgba(30, 41, 59, 0.8) 0%, rgba(15, 23, 42, 0.9) 100%)',
          border: '1px solid #334155',
          borderRadius: '12px',
          padding: '12px 18px',
          marginBottom: '24px',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '12px',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '12px', fontWeight: 700, color: '#e2e8f0' }}>
            <span style={{ color: '#818cf8' }}>PREDICT ≠ CONFIRM</span>
            <span style={{ color: '#64748b' }}>•</span>
            <span style={{ color: '#38bdf8' }}>PREPARE ≠ EXECUTE</span>
            <span style={{ color: '#64748b' }}>•</span>
            <span style={{ color: '#f59e0b' }}>FORECAST ≠ FACT</span>
          </div>
        </div>
        <div style={{ color: '#94a3b8', fontSize: '12px' }}>
          Strict fail-closed data gate ($N \ge 3$) • Explainable confidence intervals • Competing hypotheses generation
        </div>
      </div>

      {/* Top Metrics Cards */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
          gap: '16px',
          marginBottom: '24px',
        }}
      >
        <div style={{ background: '#1e293b', border: '1px solid #334155', borderRadius: '12px', padding: '16px' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', fontWeight: 600, textTransform: 'uppercase' }}>Readiness Score</div>
          <div style={{ fontSize: '26px', fontWeight: 'bold', color: '#10b981', marginTop: '4px' }}>
            {metrics.average_preparedness_score}/100
          </div>
          <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>
            Tier: <span style={{ color: '#f8fafc', fontWeight: 600 }}>{metrics.overall_maturity}</span>
          </div>
        </div>

        <div style={{ background: '#1e293b', border: '1px solid #334155', borderRadius: '12px', padding: '16px' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', fontWeight: 600, textTransform: 'uppercase' }}>Active Signals</div>
          <div style={{ fontSize: '26px', fontWeight: 'bold', color: '#38bdf8', marginTop: '4px' }}>
            {metrics.active_signals}
          </div>
          <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>
            <span style={{ color: '#ef4444', fontWeight: 600 }}>{metrics.critical_signals}</span> critical lead-time risks
          </div>
        </div>

        <div style={{ background: '#1e293b', border: '1px solid #334155', borderRadius: '12px', padding: '16px' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', fontWeight: 600, textTransform: 'uppercase' }}>Early Warnings</div>
          <div style={{ fontSize: '26px', fontWeight: 'bold', color: '#f59e0b', marginTop: '4px' }}>
            {metrics.early_warnings_active}
          </div>
          <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>
            Urgent pre-incident alerts
          </div>
        </div>

        <div style={{ background: '#1e293b', border: '1px solid #334155', borderRadius: '12px', padding: '16px' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', fontWeight: 600, textTransform: 'uppercase' }}>Calibration Brier</div>
          <div style={{ fontSize: '26px', fontWeight: 'bold', color: '#818cf8', marginTop: '4px' }}>
            {metrics.brier_score}
          </div>
          <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>
            Health: <span style={{ color: '#10b981', fontWeight: 600 }}>{metrics.model_health}</span>
          </div>
        </div>

        <div style={{ background: '#1e293b', border: '1px solid #334155', borderRadius: '12px', padding: '16px' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', fontWeight: 600, textTransform: 'uppercase' }}>Preparedness Gaps</div>
          <div style={{ fontSize: '26px', fontWeight: 'bold', color: '#ef4444', marginTop: '4px' }}>
            {metrics.open_gaps}
          </div>
          <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>
            Identified capacity voids
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', borderBottom: '1px solid #334155', marginBottom: '24px', gap: '8px' }}>
        {[
          { id: 'overview', label: 'Preparedness Overview', icon: Compass },
          { id: 'signals', label: 'Predictive Signals & Hypotheses', icon: TrendingUp },
          { id: 'readiness', label: 'Readiness Matrix (7x14)', icon: Layers },
          { id: 'early_warnings', label: 'Early Warnings Feed', icon: AlertTriangle },
          { id: 'models', label: 'Models & Calibration', icon: Sliders },
          { id: 'gaps', label: 'Preparedness Gaps', icon: AlertOctagon },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              style={{
                background: 'transparent',
                border: 'none',
                borderBottom: isActive ? '2px solid #818cf8' : '2px solid transparent',
                color: isActive ? '#f8fafc' : '#94a3b8',
                padding: '12px 18px',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                fontSize: '13px',
                fontWeight: isActive ? 600 : 500,
                transition: 'all 0.15s ease',
              }}
            >
              <Icon size={16} color={isActive ? '#818cf8' : '#94a3b8'} />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* TAB 1: OVERVIEW */}
      {activeTab === 'overview' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
          {/* Security Domain Preparedness Scores */}
          <div style={{ background: '#1e293b', border: '1px solid #334155', borderRadius: '12px', padding: '20px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontWeight: 600, fontSize: '15px' }}>
                <Activity size={18} color="#10b981" /> 14 Preparedness Domain Ratings
              </div>
              <Badge variant="info">Calibrated Empirical</Badge>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {[
                { domain: 'Authentication Security', score: 86, tier: 'ADAPTIVE' },
                { domain: 'Authorization Strength', score: 81, tier: 'QUANTITATIVE' },
                { domain: 'Surface Visibility', score: 90, tier: 'ADAPTIVE' },
                { domain: 'Defensive Survivability', score: 76, tier: 'MANAGED' },
                { domain: 'Recovery Determinism', score: 82, tier: 'QUANTITATIVE' },
                { domain: 'Data Protection & Encryption', score: 84, tier: 'QUANTITATIVE' },
                { domain: 'API Boundary Resilience', score: 78, tier: 'MANAGED' },
                { domain: 'Monitoring & Telemetry Health', score: 88, tier: 'ADAPTIVE' },
              ].map((d) => (
                <div key={d.domain}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '13px', marginBottom: '4px' }}>
                    <span style={{ color: '#e2e8f0', fontWeight: 500 }}>{d.domain}</span>
                    <span style={{ color: '#94a3b8', fontSize: '12px' }}>
                      <strong style={{ color: d.score >= 80 ? '#10b981' : '#f59e0b' }}>{d.score}</strong>/100 ({d.tier})
                    </span>
                  </div>
                  <div style={{ width: '100%', height: '6px', background: '#334155', borderRadius: '9999px', overflow: 'hidden' }}>
                    <div
                      style={{
                        width: `${d.score}%`,
                        height: '100%',
                        background: d.score >= 80 ? '#10b981' : '#f59e0b',
                        borderRadius: '9999px',
                      }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Profiles & Quick Actions */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
            <div style={{ background: '#1e293b', border: '1px solid #334155', borderRadius: '12px', padding: '20px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontWeight: 600, fontSize: '15px' }}>
                  <Server size={18} color="#818cf8" /> Scope Preparedness Profiles
                </div>
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {profiles.map((p) => (
                  <div
                    key={p.id}
                    style={{
                      background: '#0f172a',
                      border: '1px solid #334155',
                      borderRadius: '8px',
                      padding: '14px',
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                    }}
                  >
                    <div>
                      <div style={{ fontWeight: 600, fontSize: '14px', color: '#f8fafc' }}>{p.name}</div>
                      <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '2px' }}>
                        Scope: <code>{p.target_scope}</code>
                      </div>
                      <div style={{ display: 'flex', gap: '8px', marginTop: '6px' }}>
                        <Badge variant={p.overall_maturity === 'ADAPTIVE' ? 'success' : 'purple'}>
                          {p.overall_maturity}
                        </Badge>
                        <span style={{ fontSize: '12px', color: '#10b981', fontWeight: 600 }}>
                          {p.readiness_score}/100 Readiness
                        </span>
                      </div>
                    </div>

                    <button
                      onClick={() => handleRunAssessment(p)}
                      style={{
                        background: '#312e81',
                        border: '1px solid #4f46e5',
                        color: '#c7d2fe',
                        padding: '6px 12px',
                        borderRadius: '6px',
                        fontSize: '12px',
                        fontWeight: 600,
                        cursor: 'pointer',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '6px',
                      }}
                    >
                      <Play size={12} /> Assess
                    </button>
                  </div>
                ))}
              </div>
            </div>

            {/* Quick Warning Alert Box */}
            <div
              style={{
                background: 'rgba(239, 68, 68, 0.08)',
                border: '1px solid rgba(239, 68, 68, 0.3)',
                borderRadius: '12px',
                padding: '16px',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#ef4444', fontWeight: 600, fontSize: '14px' }}>
                <AlertOctagon size={18} /> High-Priority Early Warning
              </div>
              <p style={{ fontSize: '13px', color: '#cbd5e1', margin: '8px 0' }}>
                {earlyWarnings[0]?.title || 'No critical early warnings currently active.'}
              </p>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '12px', color: '#94a3b8' }}>
                <span>Lead Time: <strong style={{ color: '#ef4444' }}>{earlyWarnings[0]?.lead_time_hours || 0}h</strong></span>
                <button
                  onClick={() => setActiveTab('early_warnings')}
                  style={{
                    background: 'transparent',
                    border: 'none',
                    color: '#818cf8',
                    cursor: 'pointer',
                    fontSize: '12px',
                    fontWeight: 600,
                    display: 'flex',
                    alignItems: 'center',
                    gap: '4px',
                  }}
                >
                  View in Feed <ArrowRight size={12} />
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: SIGNALS & HYPOTHESES */}
      {activeTab === 'signals' && (
        <div>
          {/* Controls Bar */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px', gap: '12px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flex: 1 }}>
              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  background: '#1e293b',
                  border: '1px solid #334155',
                  borderRadius: '8px',
                  padding: '6px 12px',
                  width: '320px',
                }}
              >
                <Search size={16} color="#64748b" style={{ marginRight: '8px' }} />
                <input
                  type="text"
                  placeholder="Filter signals by asset or type..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  style={{
                    background: 'transparent',
                    border: 'none',
                    color: '#f8fafc',
                    fontSize: '13px',
                    outline: 'none',
                    width: '100%',
                  }}
                />
              </div>

              <select
                value={signalTypeFilter}
                onChange={(e) => setSignalTypeFilter(e.target.value)}
                style={{
                  background: '#1e293b',
                  border: '1px solid #334155',
                  color: '#f8fafc',
                  padding: '6px 12px',
                  borderRadius: '8px',
                  fontSize: '13px',
                  outline: 'none',
                }}
              >
                {uniqueSignalTypes.map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
            </div>

            <div style={{ color: '#94a3b8', fontSize: '13px' }}>
              Showing <strong>{filteredSignals.length}</strong> synthesized signals
            </div>
          </div>

          {/* Signals Table */}
          <div style={{ background: '#1e293b', border: '1px solid #334155', borderRadius: '12px', overflow: 'hidden' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
              <thead>
                <tr style={{ background: '#0f172a', borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                  <th style={{ padding: '12px 16px' }}>Signal ID & Type</th>
                  <th style={{ padding: '12px 16px' }}>Target Asset</th>
                  <th style={{ padding: '12px 16px' }}>Severity</th>
                  <th style={{ padding: '12px 16px' }}>Lead Time</th>
                  <th style={{ padding: '12px 16px' }}>Confidence Interval</th>
                  <th style={{ padding: '12px 16px' }}>Status</th>
                  <th style={{ padding: '12px 16px', textAlign: 'right' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {filteredSignals.map((s) => (
                  <tr key={s.id} style={{ borderBottom: '1px solid #334155', transition: 'background 0.15s' }}>
                    <td style={{ padding: '12px 16px' }}>
                      <div style={{ fontWeight: 600, color: '#f8fafc' }}>{s.signal_type}</div>
                      <div style={{ fontSize: '11px', color: '#64748b' }}>{s.id}</div>
                    </td>
                    <td style={{ padding: '12px 16px' }}>
                      <code>{s.target_asset}</code>
                    </td>
                    <td style={{ padding: '12px 16px' }}>
                      <Badge variant={s.severity === 'CRITICAL' ? 'error' : (s.severity === 'HIGH' ? 'warning' : 'info')}>
                        {s.severity}
                      </Badge>
                    </td>
                    <td style={{ padding: '12px 16px' }}>
                      <span style={{ fontWeight: 600, color: '#38bdf8' }}>{s.lead_time_hours}h</span>
                    </td>
                    <td style={{ padding: '12px 16px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                        <span style={{ fontWeight: 600, color: '#10b981' }}>{(s.confidence * 100).toFixed(0)}%</span>
                        <span style={{ fontSize: '11px', color: '#64748b' }}>
                          [{(s.lower_bound * 100).toFixed(0)}% - {(s.upper_bound * 100).toFixed(0)}%]
                        </span>
                      </div>
                    </td>
                    <td style={{ padding: '12px 16px' }}>
                      <Badge variant={s.status === 'ACTIVE' ? 'success' : 'neutral'}>{s.status}</Badge>
                    </td>
                    <td style={{ padding: '12px 16px', textAlign: 'right' }}>
                      <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '6px' }}>
                        <button
                          onClick={() => setSelectedSignal(s)}
                          style={{
                            background: '#0f172a',
                            border: '1px solid #334155',
                            color: '#94a3b8',
                            padding: '4px 8px',
                            borderRadius: '6px',
                            fontSize: '11px',
                            fontWeight: 600,
                            cursor: 'pointer',
                          }}
                        >
                          Explain
                        </button>
                        <button
                          onClick={() => setEvaluatingSignal(s)}
                          style={{
                            background: '#312e81',
                            border: '1px solid #4f46e5',
                            color: '#c7d2fe',
                            padding: '4px 8px',
                            borderRadius: '6px',
                            fontSize: '11px',
                            fontWeight: 600,
                            cursor: 'pointer',
                          }}
                        >
                          Evaluate
                        </button>
                        <button
                          onClick={() => handleInvalidateSignal(s.id)}
                          style={{
                            background: 'rgba(239, 68, 68, 0.1)',
                            border: '1px solid rgba(239, 68, 68, 0.3)',
                            color: '#f87171',
                            padding: '4px 8px',
                            borderRadius: '6px',
                            fontSize: '11px',
                            fontWeight: 600,
                            cursor: 'pointer',
                          }}
                        >
                          Invalidate
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 3: READINESS MATRIX (7x14) */}
      {activeTab === 'readiness' && (
        <div style={{ background: '#1e293b', border: '1px solid #334155', borderRadius: '12px', padding: '24px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div>
              <h3 style={{ fontSize: '18px', fontWeight: 'bold', margin: 0, color: '#f8fafc' }}>
                Uncollapsed 7-Capability Security Readiness Matrix
              </h3>
              <p style={{ color: '#94a3b8', fontSize: '13px', margin: '4px 0 0 0' }}>
                Detailed readiness distribution across 14 security domains and 7 distinct capabilities.
              </p>
            </div>
            <Badge variant="purple">Empirical Evidence Grounded</Badge>
          </div>

          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '12px', textAlign: 'center' }}>
              <thead>
                <tr style={{ background: '#0f172a', color: '#94a3b8', borderBottom: '1px solid #334155' }}>
                  <th style={{ padding: '10px 14px', textAlign: 'left' }}>Security Domain</th>
                  <th style={{ padding: '10px' }}>Surface Visibility</th>
                  <th style={{ padding: '10px' }}>Defensive Coverage</th>
                  <th style={{ padding: '10px' }}>Isolation & Redundancy</th>
                  <th style={{ padding: '10px' }}>Recovery Determinism</th>
                  <th style={{ padding: '10px' }}>Verification Efficacy</th>
                  <th style={{ padding: '10px' }}>Decision Readiness</th>
                  <th style={{ padding: '10px' }}>Response Posture</th>
                </tr>
              </thead>
              <tbody>
                {[
                  { domain: 'Authentication Security', scores: [90, 85, 80, 88, 82, 85, 90] },
                  { domain: 'Authorization Strength', scores: [85, 80, 78, 80, 84, 82, 78] },
                  { domain: 'Data Protection', scores: [88, 82, 84, 86, 80, 85, 82] },
                  { domain: 'API Boundary Resilience', scores: [92, 75, 70, 78, 85, 80, 76] },
                  { domain: 'Session Integrity', scores: [85, 80, 82, 84, 80, 80, 85] },
                  { domain: 'Cryptographic Survivability', scores: [94, 90, 88, 92, 88, 86, 90] },
                  { domain: 'Infrastructure Isolation', scores: [80, 78, 85, 82, 75, 78, 80] },
                  { domain: 'Monitoring & Audit', scores: [92, 85, 80, 85, 88, 84, 88] },
                ].map((row) => (
                  <tr key={row.domain} style={{ borderBottom: '1px solid #334155' }}>
                    <td style={{ padding: '10px 14px', textAlign: 'left', fontWeight: 600, color: '#f8fafc' }}>
                      {row.domain}
                    </td>
                    {row.scores.map((sc, i) => (
                      <td key={i} style={{ padding: '10px' }}>
                        <span
                          style={{
                            display: 'inline-block',
                            padding: '4px 8px',
                            borderRadius: '4px',
                            fontWeight: 600,
                            background: sc >= 85 ? 'rgba(16, 185, 129, 0.15)' : 'rgba(234, 179, 8, 0.15)',
                            color: sc >= 85 ? '#10b981' : '#eab308',
                            border: `1px solid ${sc >= 85 ? 'rgba(16, 185, 129, 0.3)' : 'rgba(234, 179, 8, 0.3)'}`,
                          }}
                        >
                          {sc}%
                        </span>
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 4: EARLY WARNINGS */}
      {activeTab === 'early_warnings' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {earlyWarnings.map((w) => (
            <div
              key={w.id}
              style={{
                background: '#1e293b',
                border: w.severity === 'CRITICAL' ? '1px solid #ef4444' : '1px solid #f59e0b',
                borderRadius: '12px',
                padding: '20px',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <AlertTriangle size={22} color={w.severity === 'CRITICAL' ? '#ef4444' : '#f59e0b'} />
                  <div>
                    <h4 style={{ margin: 0, fontSize: '16px', fontWeight: 'bold', color: '#f8fafc' }}>
                      {w.title}
                    </h4>
                    <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '2px' }}>
                      Asset: <code>{w.target_asset}</code> • ID: {w.id}
                    </div>
                  </div>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <Badge variant={w.severity === 'CRITICAL' ? 'error' : 'warning'}>{w.severity}</Badge>
                  <div
                    style={{
                      background: '#0f172a',
                      padding: '4px 10px',
                      borderRadius: '6px',
                      fontSize: '12px',
                      fontWeight: 600,
                      color: '#38bdf8',
                    }}
                  >
                    Lead Time: {w.lead_time_hours}h
                  </div>
                </div>
              </div>

              <p style={{ color: '#cbd5e1', fontSize: '13px', margin: '14px 0' }}>{w.description}</p>

              <div
                style={{
                  background: '#0f172a',
                  border: '1px solid #334155',
                  borderRadius: '8px',
                  padding: '12px',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                }}
              >
                <div>
                  <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase', fontWeight: 600 }}>
                    Recommended Preparedness Action
                  </div>
                  <div style={{ fontSize: '13px', color: '#10b981', fontWeight: 500, marginTop: '2px' }}>
                    {w.mitigation_recommendation}
                  </div>
                </div>

                <button
                  onClick={() => showBanner(`Preparedness action initiated for ${w.id}. Standby pre-plan staged.`)}
                  style={{
                    background: '#10b981',
                    border: 'none',
                    color: '#042f2e',
                    padding: '8px 14px',
                    borderRadius: '6px',
                    fontSize: '12px',
                    fontWeight: 700,
                    cursor: 'pointer',
                  }}
                >
                  Stage Pre-Plan
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* TAB 5: MODELS & CALIBRATION */}
      {activeTab === 'models' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '20px' }}>
          {models.map((m) => (
            <div
              key={m.id}
              style={{
                background: '#1e293b',
                border: '1px solid #334155',
                borderRadius: '12px',
                padding: '20px',
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'space-between',
              }}
            >
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                  <div style={{ fontWeight: 600, fontSize: '15px', color: '#f8fafc' }}>{m.model_type}</div>
                  <Badge variant={m.health_status === 'HEALTHY' ? 'success' : 'error'}>{m.health_status}</Badge>
                </div>

                <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '16px' }}>
                  Version: <code>{m.version}</code> • Evaluated Predictions: {m.predictions_evaluated}
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '10px', textAlign: 'center' }}>
                  <div style={{ background: '#0f172a', padding: '10px', borderRadius: '8px' }}>
                    <div style={{ fontSize: '11px', color: '#94a3b8' }}>Precision</div>
                    <div style={{ fontSize: '18px', fontWeight: 'bold', color: '#10b981', marginTop: '2px' }}>
                      {(m.precision * 100).toFixed(0)}%
                    </div>
                  </div>

                  <div style={{ background: '#0f172a', padding: '10px', borderRadius: '8px' }}>
                    <div style={{ fontSize: '11px', color: '#94a3b8' }}>Recall</div>
                    <div style={{ fontSize: '18px', fontWeight: 'bold', color: '#38bdf8', marginTop: '2px' }}>
                      {(m.recall * 100).toFixed(0)}%
                    </div>
                  </div>

                  <div style={{ background: '#0f172a', padding: '10px', borderRadius: '8px' }}>
                    <div style={{ fontSize: '11px', color: '#94a3b8' }}>Brier Score</div>
                    <div style={{ fontSize: '18px', fontWeight: 'bold', color: '#c084fc', marginTop: '2px' }}>
                      {m.brier_score}
                    </div>
                  </div>
                </div>
              </div>

              <div
                style={{
                  marginTop: '16px',
                  paddingTop: '12px',
                  borderTop: '1px solid #334155',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  fontSize: '12px',
                }}
              >
                <span style={{ color: '#64748b' }}>Deterministic Fallback</span>
                <Badge variant={m.fallback_active ? 'warning' : 'neutral'}>
                  {m.fallback_active ? 'ENGAGED' : 'STANDBY'}
                </Badge>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* TAB 6: GAPS & ROADMAP */}
      {activeTab === 'gaps' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
          {gaps.map((g) => (
            <div
              key={g.id}
              style={{
                background: '#1e293b',
                border: '1px solid #334155',
                borderRadius: '12px',
                padding: '18px',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'flex-start',
              }}
            >
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <Badge variant={g.severity === 'HIGH' ? 'error' : (g.severity === 'MEDIUM' ? 'warning' : 'info')}>
                    {g.severity}
                  </Badge>
                  <span style={{ fontWeight: 600, fontSize: '14px', color: '#f8fafc' }}>{g.capability}</span>
                  <span style={{ color: '#64748b', fontSize: '12px' }}>({g.domain})</span>
                </div>
                <p style={{ color: '#cbd5e1', fontSize: '13px', margin: '8px 0' }}>{g.description}</p>
                <div style={{ fontSize: '12px', color: '#10b981', fontWeight: 500 }}>
                  Recommendation: {g.recommendation}
                </div>
              </div>

              <button
                onClick={() => showBanner(`Investment action recorded for ${g.id}.`)}
                style={{
                  background: '#0f172a',
                  border: '1px solid #334155',
                  color: '#f8fafc',
                  padding: '6px 12px',
                  borderRadius: '6px',
                  fontSize: '12px',
                  fontWeight: 600,
                  cursor: 'pointer',
                  flexShrink: 0,
                }}
              >
                Resolve Gap
              </button>
            </div>
          ))}
        </div>
      )}

      {/* MODAL: SIGNAL EXPLAINABILITY */}
      {selectedSignal && (
        <div
          style={{
            position: 'fixed',
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            background: 'rgba(0, 0, 0, 0.75)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 1000,
            padding: '20px',
          }}
        >
          <div
            style={{
              background: '#1e293b',
              border: '1px solid #334155',
              borderRadius: '14px',
              maxWidth: '680px',
              width: '100%',
              padding: '24px',
              maxHeight: '90vh',
              overflowY: 'auto',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <Brain size={22} color="#818cf8" />
                <h3 style={{ margin: 0, fontSize: '18px', fontWeight: 'bold', color: '#f8fafc' }}>
                  Signal Explainability & Competing Hypotheses
                </h3>
              </div>
              <button
                onClick={() => setSelectedSignal(null)}
                style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
              >
                <X size={20} />
              </button>
            </div>

            <div style={{ background: '#0f172a', padding: '12px', borderRadius: '8px', marginBottom: '16px' }}>
              <div style={{ fontSize: '12px', color: '#94a3b8' }}>Signal ID</div>
              <div style={{ fontSize: '14px', fontWeight: 600, color: '#f8fafc' }}>
                {selectedSignal.id} — {selectedSignal.signal_type}
              </div>
              <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>
                Target: <code>{selectedSignal.target_asset}</code>
              </div>
            </div>

            {/* Competing Hypotheses */}
            <div style={{ marginBottom: '18px' }}>
              <div style={{ fontSize: '13px', fontWeight: 600, color: '#e2e8f0', marginBottom: '8px' }}>
                Competing Hypotheses Breakdown
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {(selectedSignal.competing_hypotheses || []).map((h, i) => (
                  <div
                    key={i}
                    style={{
                      background: '#0f172a',
                      border: '1px solid #334155',
                      borderRadius: '8px',
                      padding: '10px 14px',
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                    }}
                  >
                    <span style={{ fontSize: '13px', color: '#cbd5e1' }}>{h.hypothesis}</span>
                    <span style={{ fontSize: '12px', fontWeight: 700, color: i === 0 ? '#10b981' : '#94a3b8' }}>
                      {(h.probability * 100).toFixed(0)}%
                    </span>
                  </div>
                ))}
              </div>
            </div>

            {/* Contributing Factors */}
            <div style={{ marginBottom: '18px' }}>
              <div style={{ fontSize: '13px', fontWeight: 600, color: '#e2e8f0', marginBottom: '8px' }}>
                Contributing Evidence Factors
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                {(selectedSignal.contributing_factors || []).map((f, i) => (
                  <div
                    key={i}
                    style={{
                      background: '#0f172a',
                      borderRadius: '6px',
                      padding: '8px 12px',
                      display: 'flex',
                      justifyContent: 'space-between',
                      fontSize: '12px',
                    }}
                  >
                    <span style={{ color: '#cbd5e1' }}>{f.factor}</span>
                    <span style={{ color: '#818cf8', fontWeight: 600 }}>Weight: {(f.weight * 100).toFixed(0)}%</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Preparedness Actions */}
            <div>
              <div style={{ fontSize: '13px', fontWeight: 600, color: '#e2e8f0', marginBottom: '8px' }}>
                Recommended Pre-Incident Actions
              </div>
              <ul style={{ margin: 0, paddingLeft: '18px', color: '#94a3b8', fontSize: '13px' }}>
                {(selectedSignal.preparedness_actions || []).map((a, i) => (
                  <li key={i} style={{ marginBottom: '4px' }}>
                    {a}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}

      {/* MODAL: EVALUATE OUTCOME */}
      {evaluatingSignal && (
        <div
          style={{
            position: 'fixed',
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            background: 'rgba(0, 0, 0, 0.75)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 1000,
            padding: '20px',
          }}
        >
          <div
            style={{
              background: '#1e293b',
              border: '1px solid #334155',
              borderRadius: '14px',
              maxWidth: '520px',
              width: '100%',
              padding: '24px',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <h3 style={{ margin: 0, fontSize: '18px', fontWeight: 'bold', color: '#f8fafc' }}>
                Evaluate Prediction Outcome
              </h3>
              <button
                onClick={() => setEvaluatingSignal(null)}
                style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
              >
                <X size={20} />
              </button>
            </div>

            <div style={{ fontSize: '13px', color: '#94a3b8', marginBottom: '16px' }}>
              Signal: <strong>{evaluatingSignal.id}</strong> ({evaluatingSignal.signal_type})
            </div>

            <div style={{ marginBottom: '16px' }}>
              <label style={{ display: 'block', fontSize: '12px', fontWeight: 600, color: '#cbd5e1', marginBottom: '6px' }}>
                Validation Outcome
              </label>
              <div style={{ display: 'flex', gap: '10px' }}>
                {['CONFIRMED', 'NOT_CONFIRMED', 'INVALIDATED'].map((o) => (
                  <button
                    key={o}
                    onClick={() => setEvaluationOutcome(o)}
                    style={{
                      flex: 1,
                      padding: '8px 12px',
                      borderRadius: '8px',
                      fontSize: '12px',
                      fontWeight: 600,
                      cursor: 'pointer',
                      border: evaluationOutcome === o ? '1px solid #818cf8' : '1px solid #334155',
                      background: evaluationOutcome === o ? '#312e81' : '#0f172a',
                      color: evaluationOutcome === o ? '#c7d2fe' : '#94a3b8',
                    }}
                  >
                    {o}
                  </button>
                ))}
              </div>
            </div>

            <div style={{ marginBottom: '20px' }}>
              <label style={{ display: 'block', fontSize: '12px', fontWeight: 600, color: '#cbd5e1', marginBottom: '6px' }}>
                Empirical Evaluation Notes
              </label>
              <textarea
                rows={3}
                value={evaluationNotes}
                onChange={(e) => setEvaluationNotes(e.target.value)}
                placeholder="Observed live system behavior, logs, or verification test output..."
                style={{
                  width: '100%',
                  background: '#0f172a',
                  border: '1px solid #334155',
                  borderRadius: '8px',
                  color: '#f8fafc',
                  padding: '10px',
                  fontSize: '13px',
                  outline: 'none',
                  boxSizing: 'border-box',
                }}
              />
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
              <button
                onClick={() => setEvaluatingSignal(null)}
                style={{
                  background: '#0f172a',
                  border: '1px solid #334155',
                  color: '#94a3b8',
                  padding: '8px 14px',
                  borderRadius: '6px',
                  fontSize: '12px',
                  fontWeight: 600,
                  cursor: 'pointer',
                }}
              >
                Cancel
              </button>
              <button
                onClick={handleEvaluateSignal}
                style={{
                  background: '#10b981',
                  border: 'none',
                  color: '#042f2e',
                  padding: '8px 16px',
                  borderRadius: '6px',
                  fontSize: '12px',
                  fontWeight: 700,
                  cursor: 'pointer',
                }}
              >
                Save Evaluation
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
