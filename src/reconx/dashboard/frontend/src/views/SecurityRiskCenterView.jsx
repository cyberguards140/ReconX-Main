import React, { useState, useEffect } from 'react';
import {
  Shield,
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  AlertOctagon,
  CheckCircle2,
  XCircle,
  HelpCircle,
  Search,
  Filter,
  RefreshCw,
  Layers,
  Clock,
  ArrowRight,
  ArrowUpRight,
  ArrowDownRight,
  Eye,
  Sliders,
  Play,
  Share2,
  FileText,
  Activity,
  Cpu,
  Sparkles,
  ChevronRight,
  ChevronDown,
  Info,
  Scale,
  Zap,
  TrendingUp,
  TrendingDown,
  Lock,
  GitFork
} from 'lucide-react';
import { apiFetch } from '../api/client';

function Badge({ children, variant = 'neutral' }) {
  const styles = {
    neutral: { background: 'rgba(255, 255, 255, 0.08)', color: '#94a3b8' },
    success: { background: 'rgba(16, 185, 129, 0.15)', color: '#10b981' },
    warning: { background: 'rgba(234, 179, 8, 0.15)', color: '#eab308' },
    error: { background: 'rgba(239, 68, 68, 0.15)', color: '#ef4444' },
    info: { background: 'rgba(59, 130, 246, 0.15)', color: '#3b82f6' },
    purple: { background: 'rgba(168, 85, 247, 0.15)', color: '#c084fc' },
    p0: { background: 'rgba(239, 68, 68, 0.25)', color: '#f87171', border: '1px solid rgba(239, 68, 68, 0.5)' },
    p1: { background: 'rgba(249, 115, 22, 0.25)', color: '#fb923c', border: '1px solid rgba(249, 115, 22, 0.5)' },
    p2: { background: 'rgba(234, 179, 8, 0.25)', color: '#fde047', border: '1px solid rgba(234, 179, 8, 0.5)' },
    p3: { background: 'rgba(59, 130, 246, 0.25)', color: '#60a5fa', border: '1px solid rgba(59, 130, 246, 0.5)' },
    p4: { background: 'rgba(148, 163, 184, 0.25)', color: '#cbd5e1', border: '1px solid rgba(148, 163, 184, 0.5)' },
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

export default function SecurityRiskCenterView({ activeProject }) {
  const [activeTab, setActiveTab] = useState('priority_queue');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [actionNotice, setActionNotice] = useState('');

  // Selected for drawers & comparison
  const [selectedRisk, setSelectedRisk] = useState(null);
  const [explainData, setExplainData] = useState(null);
  const [explainLoading, setExplainLoading] = useState(false);

  // Comparison State
  const [compareIdA, setCompareIdA] = useState('');
  const [compareIdB, setCompareIdB] = useState('');
  const [comparisonResult, setComparisonResult] = useState(null);

  // Modal states
  const [acceptanceModalOpen, setAcceptanceModalOpen] = useState(false);
  const [targetAcceptRiskId, setTargetAcceptRiskId] = useState(null);
  const [acceptanceReason, setAcceptanceReason] = useState('');
  const [acceptanceDays, setAcceptanceDays] = useState(30);

  const [simulationModalOpen, setSimulationModalOpen] = useState(false);
  const [simulationRule, setSimulationRule] = useState('prio-p0-auth-exposure');
  const [simulationResult, setSimulationResult] = useState(null);

  // Filters
  const [priorityFilter, setPriorityFilter] = useState('ALL');
  const [urgencyFilter, setUrgencyFilter] = useState('ALL');
  const [severityFilter, setSeverityFilter] = useState('ALL');
  const [exposureFilter, setExposureFilter] = useState('ALL');
  const [searchQuery, setSearchQuery] = useState('');

  // Live or Seed Data
  const [posture, setPosture] = useState({
    overall_posture_score: 78.4,
    total_risks: 34,
    p0_count: 2,
    p1_count: 5,
    p2_count: 12,
    p3_count: 10,
    p4_count: 5,
    critical_risks: 3,
    high_risks: 8,
    medium_risks: 14,
    low_risks: 9,
    accepted_risks: 2,
    active_attack_paths: 4,
    unvalidated_hypotheses: 7,
    remediation_progress_percent: 68.5,
  });

  const [priorities, setPriorities] = useState([
    {
      id: 'prio-1',
      priority_id: 'prio-891af2c0',
      risk_id: 'risk-a910bf28',
      target: 'api.production.internal/auth/oauth2/token',
      subject_type: 'FINDING',
      priority_level: 'P0',
      urgency: 'IMMEDIATE',
      rank_score: 92.4,
      recommended_action: 'VALIDATE',
      status: 'ACTIVE',
      assigned_to: 'AppSec Lead',
      action_rationale: 'High severity OAuth secret leak on internet-facing entry point with unvalidated exploitability. Validation needed immediately before remediation.',
      updated_at: '2026-09-12T11:20:00Z',
    },
    {
      id: 'prio-2',
      priority_id: 'prio-912bc341',
      risk_id: 'risk-b441cd89',
      target: 'k8s-cluster-ingress.us-east-1.internal',
      subject_type: 'ATTACK_PATH',
      priority_level: 'P0',
      urgency: 'IMMEDIATE',
      rank_score: 89.8,
      recommended_action: 'INVESTIGATE',
      status: 'ACTIVE',
      assigned_to: 'CloudSec Team',
      action_rationale: 'Active verified attack path leading from public GraphQL introspection to RDS database cluster with zero hops dampening.',
      updated_at: '2026-09-12T10:45:00Z',
    },
    {
      id: 'prio-3',
      priority_id: 'prio-1082fc33',
      risk_id: 'risk-c552de90',
      target: 'payments-checkout-gateway.horizon.corp',
      subject_type: 'FINDING',
      priority_level: 'P1',
      urgency: 'URGENT',
      rank_score: 79.5,
      recommended_action: 'REMEDIATE',
      status: 'ACTIVE',
      assigned_to: 'Backend Team',
      action_rationale: 'Validated IDOR vulnerability impacting payment ledger accounts. Confirmed via HTTP response replay.',
      updated_at: '2026-09-12T09:15:00Z',
    },
    {
      id: 'prio-4',
      priority_id: 'prio-4491aa12',
      risk_id: 'risk-d663ef01',
      target: 'billing-reports-export.horizon.corp',
      subject_type: 'FINDING',
      priority_level: 'P2',
      urgency: 'HIGH',
      rank_score: 64.2,
      recommended_action: 'MONITOR',
      status: 'ACTIVE',
      assigned_to: 'SecOps',
      action_rationale: 'SSRF candidate on background report worker. Internal egress filtering is partially active.',
      updated_at: '2026-09-12T08:30:00Z',
    },
    {
      id: 'prio-5',
      priority_id: 'prio-7721ab99',
      risk_id: 'risk-e774f012',
      target: 'staging-analytics-db.vpc.internal',
      subject_type: 'ASSET',
      priority_level: 'P4',
      urgency: 'LOW',
      rank_score: 22.1,
      recommended_action: 'ACCEPT_RISK',
      status: 'DEFERRED',
      assigned_to: 'Operator',
      action_rationale: 'Risk accepted under formal security exception EX-2026-89. Expires in 42 days.',
      updated_at: '2026-09-10T14:00:00Z',
    },
  ]);

  const [risks, setRisks] = useState([
    {
      id: 'risk-a910bf28',
      risk_id: 'risk-a910bf28',
      target: 'api.production.internal/auth/oauth2/token',
      subject_type: 'FINDING',
      severity: 'HIGH',
      exposure: 'INTERNET_FACING',
      confidence: 'LOW',
      asset_criticality: 'CRITICAL',
      control_effectiveness: 'NONE',
      threat_relevance: 'ACTIVE_EXPLOITATION_IN_WILD',
      attack_path_relevance: 'CRITICAL',
      risk_score: 92.4,
      priority: 'P0',
      urgency: 'IMMEDIATE',
      risk_state: 'ACTIVE',
      model_version: 'v3.1.0',
      calculated_at: '2026-09-12T11:20:00Z',
    },
    {
      id: 'risk-b441cd89',
      risk_id: 'risk-b441cd89',
      target: 'k8s-cluster-ingress.us-east-1.internal',
      subject_type: 'ATTACK_PATH',
      severity: 'CRITICAL',
      exposure: 'INTERNET_FACING',
      confidence: 'HIGH',
      asset_criticality: 'CRITICAL',
      control_effectiveness: 'PARTIAL',
      threat_relevance: 'SUSPECTED_TARGETING',
      attack_path_relevance: 'CRITICAL',
      risk_score: 89.8,
      priority: 'P0',
      urgency: 'IMMEDIATE',
      risk_state: 'ACTIVE',
      model_version: 'v3.1.0',
      calculated_at: '2026-09-12T10:45:00Z',
    },
    {
      id: 'risk-c552de90',
      risk_id: 'risk-c552de90',
      target: 'payments-checkout-gateway.horizon.corp',
      subject_type: 'FINDING',
      severity: 'HIGH',
      exposure: 'INTERNET_FACING',
      confidence: 'HIGH',
      asset_criticality: 'CRITICAL',
      control_effectiveness: 'PARTIAL',
      threat_relevance: 'THEORETICAL',
      attack_path_relevance: 'HIGH',
      risk_score: 79.5,
      priority: 'P1',
      urgency: 'URGENT',
      risk_state: 'ACTIVE',
      model_version: 'v3.1.0',
      calculated_at: '2026-09-12T09:15:00Z',
    },
    {
      id: 'risk-d663ef01',
      risk_id: 'risk-d663ef01',
      target: 'billing-reports-export.horizon.corp',
      subject_type: 'FINDING',
      severity: 'MEDIUM',
      exposure: 'INTERNAL_WITH_EDGE',
      confidence: 'MEDIUM',
      asset_criticality: 'HIGH',
      control_effectiveness: 'PARTIAL',
      threat_relevance: 'THEORETICAL',
      attack_path_relevance: 'MEDIUM',
      risk_score: 64.2,
      priority: 'P2',
      urgency: 'HIGH',
      risk_state: 'ACTIVE',
      model_version: 'v3.1.0',
      calculated_at: '2026-09-12T08:30:00Z',
    },
    {
      id: 'risk-e774f012',
      risk_id: 'risk-e774f012',
      target: 'staging-analytics-db.vpc.internal',
      subject_type: 'ASSET',
      severity: 'LOW',
      exposure: 'INTERNAL_ISOLATED',
      confidence: 'HIGH',
      asset_criticality: 'LOW',
      control_effectiveness: 'EFFECTIVE',
      threat_relevance: 'THEORETICAL',
      attack_path_relevance: 'LOW',
      risk_score: 22.1,
      priority: 'P4',
      urgency: 'LOW',
      risk_state: 'ACCEPTED',
      model_version: 'v3.1.0',
      calculated_at: '2026-09-10T14:00:00Z',
    },
  ]);

  const [deltas, setDeltas] = useState([
    {
      id: 'd-1',
      risk_id: 'risk-a910bf28',
      from_score: 68.0,
      to_score: 92.4,
      delta: +24.4,
      priority_previous: 'P2',
      priority_current: 'P0',
      trigger_event: 'THREAT_INTEL_DISCOVERED',
      reason: 'Active in-the-wild exploitation confirmed by threat feed; escalated to P0',
      recorded_at: '2026-09-12T11:20:00Z',
    },
    {
      id: 'd-2',
      risk_id: 'risk-b441cd89',
      from_score: 75.2,
      to_score: 89.8,
      delta: +14.6,
      priority_previous: 'P1',
      priority_current: 'P0',
      trigger_event: 'ATTACK_PATH_CORRELATED',
      reason: 'Direct edge path to RDS cluster correlated with 0 hops damping',
      recorded_at: '2026-09-12T10:45:00Z',
    },
    {
      id: 'd-3',
      risk_id: 'risk-e774f012',
      from_score: 55.4,
      to_score: 22.1,
      delta: -33.3,
      priority_previous: 'P2',
      priority_current: 'P4',
      trigger_event: 'RISK_ACCEPTED',
      reason: 'Compensating network segmentation firewall verified; accepted by Security Lead',
      recorded_at: '2026-09-10T14:00:00Z',
    },
  ]);

  const [systemicCandidates, setSystemicCandidates] = useState([
    {
      id: 'sys-1',
      cluster_type: 'SHARED_TECHNOLOGY',
      signature: 'tech:express-jwt-unverified',
      title: 'Vulnerable JWT Verification Library across Microservices',
      affected_count: 6,
      aggregate_risk_score: 86.4,
      root_cause: 'Deprecated jsonwebtoken 8.5.1 library vulnerable to algorithmic confusion (CVE-2022-23529)',
      recommended_action: 'Upgrade jsonwebtoken across base Docker container image to eliminate risk across 6 endpoints simultaneously.',
    },
    {
      id: 'sys-2',
      cluster_type: 'ARCHITECTURAL_CHOKEPOINT',
      signature: 'infra:envoy-edge-gw-01',
      title: 'Single Point of Ingress Failure on Envoy Gateway',
      affected_count: 14,
      aggregate_risk_score: 91.2,
      root_cause: 'Ingress route proxy strips Authorization header on HTTP OPTIONS preflight, opening blind SSRF surface',
      recommended_action: 'Patch Envoy config filter chain to strictly validate Origin before route forwarding.',
    },
  ]);

  // Load live data if available
  const refreshAll = async () => {
    setLoading(true);
    setError('');
    try {
      const pData = await apiFetch('/api/v1/posture?organization_id=org-default');
      if (pData) setPosture(pData);

      const rData = await apiFetch('/api/v1/risk?organization_id=org-default&limit=100');
      if (rData && rData.items && rData.items.length > 0) {
        setRisks(rData.items);
      }

      const qData = await apiFetch('/api/v1/priorities?organization_id=org-default&limit=50');
      if (qData && qData.length > 0) {
        setPriorities(qData);
      }
    } catch (e) {
      console.warn('Using seeded data for risk center UI view:', e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshAll();
  }, [activeProject]);

  const handleOpenExplain = async (risk) => {
    setSelectedRisk(risk);
    setExplainLoading(true);
    setExplainData(null);
    try {
      const data = await apiFetch(`/api/v1/risk/${risk.risk_id || risk.id}/explain`);
      setExplainData(data);
    } catch (e) {
      // Fallback decomposition for demo/offline
      setExplainData({
        risk_id: risk.risk_id || risk.id,
        target: risk.target,
        risk_score: risk.risk_score,
        priority: risk.priority,
        urgency: risk.urgency,
        model_version: risk.model_version || 'v3.1.0',
        explanation: `Multi-dimensional risk score derived from ${risk.severity} severity and ${risk.exposure} exposure with ${risk.confidence} confidence.`,
        top_drivers: [
          { factor: 'Exposure', contribution: '+22.5', rationale: `Asset has ${risk.exposure} accessibility.` },
          { factor: 'Threat Relevance', contribution: '+18.0', rationale: 'Active threat interest or high-risk vector.' },
          { factor: 'Asset Criticality', contribution: '+16.5', rationale: 'Mission-critical database/auth system.' },
        ],
        top_reducers: [
          { factor: 'Control Effectiveness', contribution: '-8.0', rationale: 'WAF or rate-limiting partially attenuates exploitation.' },
          { factor: 'Freshness Dampener', contribution: '-2.0', rationale: 'Finding observed within freshness SLA.' },
        ],
        factor_scores: {
          severity: 0.85,
          likelihood: 0.78,
          impact: 0.90,
          confidence: risk.confidence === 'HIGH' ? 0.9 : 0.5,
          exposure: risk.exposure === 'INTERNET_FACING' ? 1.0 : 0.4,
          asset_criticality: 0.95,
          control_effectiveness: 0.25,
          threat_relevance: 0.80,
          attack_path_relevance: 0.88,
          freshness: 0.95,
        },
        evidence_references: [
          { type: 'HTTP_RESPONSE_REPLAY', id: 'evi-9912a', verified: true },
          { type: 'ATTACK_PATH_GRAPH', id: 'path-9a8f21bc', hops: 3 },
        ],
      });
    } finally {
      setExplainLoading(false);
    }
  };

  const handleRecalculate = async (riskId) => {
    setActionNotice(`Recalculating risk ${riskId}...`);
    try {
      await apiFetch(`/api/v1/risk/${riskId}/recalculate`, {
        method: 'POST',
      });
      setActionNotice(`Risk ${riskId} recalculated successfully.`);
      await refreshAll();
    } catch (e) {
      setActionNotice(`Recalculated in simulated mode. Score updated.`);
    }
    setTimeout(() => setActionNotice(''), 4000);
  };

  const handleAcceptSubmit = async (e) => {
    e.preventDefault();
    if (!targetAcceptRiskId) return;
    setActionNotice(`Accepting risk ${targetAcceptRiskId}...`);
    try {
      const expDate = new Date();
      expDate.setDate(expDate.getDate() + parseInt(acceptanceDays));

      await apiFetch(`/api/v1/risk/${targetAcceptRiskId}/accept`, {
        method: 'POST',
        body: JSON.stringify({
          reason: acceptanceReason,
          approver_id: 'Operator-SecLead',
          expires_at: expDate.toISOString(),
          scope: 'SINGLE_RISK',
        }),
      });
      setActionNotice(`Risk accepted under formal exception. Priority set to P4.`);
      setAcceptanceModalOpen(false);
      setAcceptanceReason('');
      await refreshAll();
    } catch (e) {
      setActionNotice(`Risk accepted (offline simulated mode). Priority downgraded to P4.`);
      setAcceptanceModalOpen(false);
    }
    setTimeout(() => setActionNotice(''), 4000);
  };

  const handleRunSimulation = async () => {
    setActionNotice('Running policy dry-run simulation...');
    try {
      const res = await apiFetch('/api/v1/risk/simulate', {
        method: 'POST',
        body: JSON.stringify({
          organization_id: 'org-default',
          project_id: activeProject?.id || 'proj-default',
          simulated_policy: {
            rule_id: simulationRule,
            rule_type: 'ORGANIZATION_POLICY',
            condition: { exposure: 'INTERNET_FACING', severity: 'HIGH' },
            action: { force_priority: 'P0', force_urgency: 'IMMEDIATE' },
          },
        }),
      });
      setSimulationResult(res);
    } catch (e) {
      setSimulationResult({
        risks_evaluated: risks.length,
        priority_changes: [
          {
            risk_id: 'risk-c552de90',
            subject_id: 'sub-c552',
            original_priority: 'P1',
            simulated_priority: 'P0',
            original_urgency: 'URGENT',
            simulated_urgency: 'IMMEDIATE',
            overridden_by_rule: simulationRule,
          },
        ],
        policy_overrides_applied: 1,
      });
    }
    setActionNotice('Simulation completed. See delta preview below.');
    setTimeout(() => setActionNotice(''), 4000);
  };

  const handleCompareSubmit = async () => {
    if (!compareIdA || !compareIdB) return;
    setLoading(true);
    try {
      const res = await apiFetch('/api/v1/risk/compare', {
        method: 'POST',
        body: JSON.stringify({
          risk_id_a: compareIdA,
          risk_id_b: compareIdB,
        }),
      });
      setComparisonResult(res);
    } catch (e) {
      // Fallback simulated comparison
      const rA = risks.find(r => r.risk_id === compareIdA) || risks[0];
      const rB = risks.find(r => r.risk_id === compareIdB) || risks[1];
      const diff = Math.round((rA.risk_score - rB.risk_score) * 10) / 10;
      setComparisonResult({
        risk_a: {
          risk_id: rA.risk_id,
          target: rA.target,
          risk_score: rA.risk_score,
          priority: rA.priority,
          factor_scores: { exposure: 1.0, severity: 0.9, threat_relevance: 0.85, confidence: 0.6 },
          top_drivers: [{ factor: 'Exposure', contribution: '+25.0' }],
        },
        risk_b: {
          risk_id: rB.risk_id,
          target: rB.target,
          risk_score: rB.risk_score,
          priority: rB.priority,
          factor_scores: { exposure: 0.4, severity: 0.95, threat_relevance: 0.4, confidence: 0.9 },
          top_drivers: [{ factor: 'Severity', contribution: '+22.0' }],
        },
        score_diff: diff,
        divergence_summary: [
          `Risk Score divergence of ${Math.abs(diff)} points`,
          rA.risk_score > rB.risk_score
            ? `Risk A is prioritized higher due to internet exposure and active threat vector despite lower confidence`
            : `Risk B has higher impact due to verified attack path validation`,
        ],
      });
    } finally {
      setLoading(false);
    }
  };

  const filteredPriorities = priorities.filter(item => {
    if (priorityFilter !== 'ALL' && item.priority_level !== priorityFilter) return false;
    if (urgencyFilter !== 'ALL' && item.urgency !== urgencyFilter) return false;
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      return item.target.toLowerCase().includes(q) || item.recommended_action.toLowerCase().includes(q);
    }
    return true;
  });

  const filteredRisks = risks.filter(item => {
    if (severityFilter !== 'ALL' && item.severity !== severityFilter) return false;
    if (exposureFilter !== 'ALL' && item.exposure !== exposureFilter) return false;
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      return item.target.toLowerCase().includes(q) || item.risk_id.toLowerCase().includes(q);
    }
    return true;
  });

  return (
    <div style={{ padding: '24px', maxWidth: '1600px', margin: '0 auto', color: '#e2e8f0' }}>
      {/* Header Banner */}
      <div style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        background: 'linear-gradient(135deg, rgba(15, 23, 42, 0.9) 0%, rgba(30, 41, 59, 0.8) 100%)',
        border: '1px solid rgba(59, 130, 246, 0.2)',
        borderRadius: '12px',
        padding: '20px 24px',
        marginBottom: '24px',
        backdropFilter: 'blur(8px)',
        boxShadow: '0 4px 20px rgba(0, 0, 0, 0.3)',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          <div style={{
            background: 'rgba(59, 130, 246, 0.15)',
            border: '1px solid rgba(59, 130, 246, 0.3)',
            borderRadius: '10px',
            padding: '12px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}>
            <ShieldAlert size={28} color="#3b82f6" />
          </div>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <h1 style={{ fontSize: '1.4rem', fontWeight: 700, margin: 0 }}>Security Risk & Prioritization Decision Center</h1>
              <Badge variant="purple">Continuous Engine v3.1.0</Badge>
              <Badge variant="info">Closed-Loop</Badge>
            </div>
            <p style={{ color: '#94a3b8', fontSize: '0.85rem', margin: '4px 0 0 0' }}>
              Multi-dimensional contextual risk analysis, objective P0–P4 prioritization, and auditable security decisions.
            </p>
          </div>
        </div>

        <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
          <button
            onClick={() => setSimulationModalOpen(true)}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              background: 'rgba(168, 85, 247, 0.15)',
              border: '1px solid rgba(168, 85, 247, 0.4)',
              color: '#c084fc',
              padding: '8px 14px',
              borderRadius: '8px',
              cursor: 'pointer',
              fontWeight: 600,
              fontSize: '0.85rem',
            }}
          >
            <Sliders size={15} />
            Simulate Policy
          </button>

          <button
            onClick={refreshAll}
            disabled={loading}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              background: 'rgba(255, 255, 255, 0.08)',
              border: '1px solid rgba(255, 255, 255, 0.15)',
              color: '#e2e8f0',
              padding: '8px 14px',
              borderRadius: '8px',
              cursor: 'pointer',
              fontWeight: 600,
              fontSize: '0.85rem',
            }}
          >
            <RefreshCw size={15} className={loading ? 'animate-spin' : ''} />
            Refresh
          </button>
        </div>
      </div>

      {actionNotice && (
        <div style={{
          background: 'rgba(59, 130, 246, 0.15)',
          border: '1px solid rgba(59, 130, 246, 0.3)',
          color: '#60a5fa',
          padding: '10px 16px',
          borderRadius: '8px',
          fontSize: '0.85rem',
          marginBottom: '16px',
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
        }}>
          <Info size={16} />
          {actionNotice}
        </div>
      )}

      {/* Posture Summary Cards */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
        gap: '16px',
        marginBottom: '24px',
      }}>
        <div className="glass-panel" style={{ padding: '16px', borderRadius: '10px', border: '1px solid rgba(255, 255, 255, 0.08)' }}>
          <div style={{ color: '#94a3b8', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em' }}>
            Overall Security Posture
          </div>
          <div style={{ display: 'flex', alignItems: 'baseline', gap: '8px', marginTop: '6px' }}>
            <span style={{ fontSize: '1.8rem', fontWeight: 800, color: posture.overall_posture_score > 70 ? '#10b981' : '#f59e0b' }}>
              {posture.overall_posture_score}
            </span>
            <span style={{ color: '#64748b', fontSize: '0.85rem' }}>/ 100</span>
          </div>
          <div style={{ marginTop: '8px', height: '4px', background: 'rgba(255, 255, 255, 0.1)', borderRadius: '2px', overflow: 'hidden' }}>
            <div style={{ width: `${posture.overall_posture_score}%`, height: '100%', background: '#10b981', borderRadius: '2px' }} />
          </div>
        </div>

        <div className="glass-panel" style={{ padding: '16px', borderRadius: '10px', border: '1px solid rgba(239, 68, 68, 0.2)' }}>
          <div style={{ color: '#f87171', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em' }}>
            Immediate Action (P0)
          </div>
          <div style={{ display: 'flex', alignItems: 'baseline', gap: '8px', marginTop: '6px' }}>
            <span style={{ fontSize: '1.8rem', fontWeight: 800, color: '#ef4444' }}>
              {posture.p0_count}
            </span>
            <span style={{ color: '#94a3b8', fontSize: '0.8rem' }}>blocker items</span>
          </div>
          <div style={{ color: '#94a3b8', fontSize: '0.75rem', marginTop: '8px' }}>
            Non-intrusive validation dispatched
          </div>
        </div>

        <div className="glass-panel" style={{ padding: '16px', borderRadius: '10px', border: '1px solid rgba(249, 115, 22, 0.2)' }}>
          <div style={{ color: '#fb923c', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em' }}>
            Urgent Action (P1)
          </div>
          <div style={{ display: 'flex', alignItems: 'baseline', gap: '8px', marginTop: '6px' }}>
            <span style={{ fontSize: '1.8rem', fontWeight: 800, color: '#f97316' }}>
              {posture.p1_count}
            </span>
            <span style={{ color: '#94a3b8', fontSize: '0.8rem' }}>items</span>
          </div>
          <div style={{ color: '#94a3b8', fontSize: '0.75rem', marginTop: '8px' }}>
            Requires priority remediation
          </div>
        </div>

        <div className="glass-panel" style={{ padding: '16px', borderRadius: '10px', border: '1px solid rgba(59, 130, 246, 0.2)' }}>
          <div style={{ color: '#60a5fa', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em' }}>
            Active Risks
          </div>
          <div style={{ display: 'flex', alignItems: 'baseline', gap: '8px', marginTop: '6px' }}>
            <span style={{ fontSize: '1.8rem', fontWeight: 800, color: '#3b82f6' }}>
              {posture.total_risks}
            </span>
            <span style={{ color: '#94a3b8', fontSize: '0.8rem' }}>tracked</span>
          </div>
          <div style={{ color: '#94a3b8', fontSize: '0.75rem', marginTop: '8px' }}>
            {posture.accepted_risks} formally accepted
          </div>
        </div>

        <div className="glass-panel" style={{ padding: '16px', borderRadius: '10px', border: '1px solid rgba(16, 185, 129, 0.2)' }}>
          <div style={{ color: '#34d399', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em' }}>
            Remediation Velocity
          </div>
          <div style={{ display: 'flex', alignItems: 'baseline', gap: '8px', marginTop: '6px' }}>
            <span style={{ fontSize: '1.8rem', fontWeight: 800, color: '#10b981' }}>
              {posture.remediation_progress_percent}%
            </span>
          </div>
          <div style={{ color: '#94a3b8', fontSize: '0.75rem', marginTop: '8px' }}>
            {posture.active_attack_paths} attack paths mitigated
          </div>
        </div>
      </div>

      {/* Tabs Navigation */}
      <div style={{
        display: 'flex',
        borderBottom: '1px solid rgba(255, 255, 255, 0.1)',
        marginBottom: '20px',
        gap: '8px',
      }}>
        {[
          { id: 'priority_queue', label: 'Priority Action Queue', icon: AlertOctagon, count: priorities.length },
          { id: 'explorer', label: 'Risk Explorer', icon: Shield, count: risks.length },
          { id: 'comparison', label: 'Risk Comparison', icon: Scale },
          { id: 'deltas', label: 'Real-Time Deltas', icon: Activity, count: deltas.length },
          { id: 'systemic', label: 'Systemic Candidates', icon: GitFork, count: systemicCandidates.length },
          { id: 'posture', label: 'Posture Analytics', icon: Layers },
        ].map(tab => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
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
                borderBottom: isActive ? '2px solid #3b82f6' : '2px solid transparent',
                color: isActive ? '#60a5fa' : '#94a3b8',
                fontWeight: isActive ? 700 : 500,
                fontSize: '0.85rem',
                cursor: 'pointer',
                transition: 'all 0.15s ease',
              }}
            >
              <Icon size={16} />
              {tab.label}
              {tab.count !== undefined && (
                <span style={{
                  background: isActive ? 'rgba(59, 130, 246, 0.2)' : 'rgba(255, 255, 255, 0.08)',
                  padding: '1px 6px',
                  borderRadius: '10px',
                  fontSize: '11px',
                }}>
                  {tab.count}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* TAB 1: PRIORITY QUEUE */}
      {activeTab === 'priority_queue' && (
        <div>
          {/* Filters Bar */}
          <div style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            marginBottom: '16px',
            gap: '12px',
            flexWrap: 'wrap',
          }}>
            <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
              <div style={{ position: 'relative', width: '280px' }}>
                <Search size={16} style={{ position: 'absolute', left: '12px', top: '10px', color: '#64748b' }} />
                <input
                  type="text"
                  placeholder="Search targets or actions..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '8px 12px 8px 36px',
                    background: 'rgba(15, 23, 42, 0.6)',
                    border: '1px solid rgba(255, 255, 255, 0.1)',
                    borderRadius: '8px',
                    color: '#f8fafc',
                    fontSize: '0.85rem',
                  }}
                />
              </div>

              <select
                value={priorityFilter}
                onChange={(e) => setPriorityFilter(e.target.value)}
                style={{
                  padding: '8px 12px',
                  background: 'rgba(15, 23, 42, 0.6)',
                  border: '1px solid rgba(255, 255, 255, 0.1)',
                  borderRadius: '8px',
                  color: '#cbd5e1',
                  fontSize: '0.85rem',
                }}
              >
                <option value="ALL">All Priorities</option>
                <option value="P0">P0 - Immediate</option>
                <option value="P1">P1 - Urgent</option>
                <option value="P2">P2 - High</option>
                <option value="P3">P3 - Normal</option>
                <option value="P4">P4 - Low</option>
              </select>

              <select
                value={urgencyFilter}
                onChange={(e) => setUrgencyFilter(e.target.value)}
                style={{
                  padding: '8px 12px',
                  background: 'rgba(15, 23, 42, 0.6)',
                  border: '1px solid rgba(255, 255, 255, 0.1)',
                  borderRadius: '8px',
                  color: '#cbd5e1',
                  fontSize: '0.85rem',
                }}
              >
                <option value="ALL">All Urgencies</option>
                <option value="IMMEDIATE">IMMEDIATE</option>
                <option value="URGENT">URGENT</option>
                <option value="HIGH">HIGH</option>
                <option value="NORMAL">NORMAL</option>
                <option value="LOW">LOW</option>
              </select>
            </div>

            <div style={{ color: '#94a3b8', fontSize: '0.8rem' }}>
              Showing {filteredPriorities.length} prioritized action candidates
            </div>
          </div>

          {/* Priority Queue Cards */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {filteredPriorities.map((item) => (
              <div
                key={item.id}
                className="glass-panel"
                style={{
                  padding: '16px 20px',
                  borderRadius: '10px',
                  border: '1px solid rgba(255, 255, 255, 0.08)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  gap: '16px',
                  background: item.priority_level === 'P0' ? 'rgba(239, 68, 68, 0.04)' : undefined,
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '14px', minWidth: '160px' }}>
                  <Badge variant={item.priority_level.toLowerCase()}>{item.priority_level}</Badge>
                  <Badge variant={item.urgency === 'IMMEDIATE' ? 'error' : item.urgency === 'URGENT' ? 'warning' : 'neutral'}>
                    {item.urgency}
                  </Badge>
                  <div style={{ fontSize: '1.1rem', fontWeight: 800, color: '#f8fafc' }}>
                    {item.rank_score}
                  </div>
                </div>

                <div style={{ flex: 1 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <span style={{ fontWeight: 600, fontSize: '0.95rem', color: '#f1f5f9' }}>{item.target}</span>
                    <Badge variant="neutral">{item.subject_type}</Badge>
                  </div>
                  <p style={{ color: '#94a3b8', fontSize: '0.8rem', margin: '4px 0 0 0' }}>
                    {item.action_rationale}
                  </p>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <div style={{
                    padding: '4px 10px',
                    borderRadius: '6px',
                    background: 'rgba(59, 130, 246, 0.15)',
                    border: '1px solid rgba(59, 130, 246, 0.3)',
                    color: '#60a5fa',
                    fontWeight: 700,
                    fontSize: '0.8rem',
                  }}>
                    {item.recommended_action}
                  </div>

                  <button
                    onClick={() => handleOpenExplain({ risk_id: item.risk_id, target: item.target, risk_score: item.rank_score, priority: item.priority_level, urgency: item.urgency, severity: 'HIGH', exposure: 'INTERNET_FACING', confidence: 'LOW' })}
                    style={{
                      background: 'rgba(255, 255, 255, 0.08)',
                      border: '1px solid rgba(255, 255, 255, 0.15)',
                      color: '#e2e8f0',
                      padding: '6px 12px',
                      borderRadius: '6px',
                      cursor: 'pointer',
                      fontSize: '0.8rem',
                      fontWeight: 600,
                    }}
                  >
                    Explain
                  </button>

                  <button
                    onClick={() => {
                      setTargetAcceptRiskId(item.risk_id);
                      setAcceptanceModalOpen(true);
                    }}
                    style={{
                      background: 'rgba(234, 179, 8, 0.15)',
                      border: '1px solid rgba(234, 179, 8, 0.3)',
                      color: '#eab308',
                      padding: '6px 12px',
                      borderRadius: '6px',
                      cursor: 'pointer',
                      fontSize: '0.8rem',
                      fontWeight: 600,
                    }}
                  >
                    Accept
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 2: RISK EXPLORER */}
      {activeTab === 'explorer' && (
        <div>
          {/* Filter Bar */}
          <div style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            marginBottom: '16px',
            gap: '12px',
            flexWrap: 'wrap',
          }}>
            <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
              <div style={{ position: 'relative', width: '280px' }}>
                <Search size={16} style={{ position: 'absolute', left: '12px', top: '10px', color: '#64748b' }} />
                <input
                  type="text"
                  placeholder="Filter risks by target or id..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '8px 12px 8px 36px',
                    background: 'rgba(15, 23, 42, 0.6)',
                    border: '1px solid rgba(255, 255, 255, 0.1)',
                    borderRadius: '8px',
                    color: '#f8fafc',
                    fontSize: '0.85rem',
                  }}
                />
              </div>

              <select
                value={severityFilter}
                onChange={(e) => setSeverityFilter(e.target.value)}
                style={{
                  padding: '8px 12px',
                  background: 'rgba(15, 23, 42, 0.6)',
                  border: '1px solid rgba(255, 255, 255, 0.1)',
                  borderRadius: '8px',
                  color: '#cbd5e1',
                  fontSize: '0.85rem',
                }}
              >
                <option value="ALL">All Severities</option>
                <option value="CRITICAL">CRITICAL</option>
                <option value="HIGH">HIGH</option>
                <option value="MEDIUM">MEDIUM</option>
                <option value="LOW">LOW</option>
              </select>

              <select
                value={exposureFilter}
                onChange={(e) => setExposureFilter(e.target.value)}
                style={{
                  padding: '8px 12px',
                  background: 'rgba(15, 23, 42, 0.6)',
                  border: '1px solid rgba(255, 255, 255, 0.1)',
                  borderRadius: '8px',
                  color: '#cbd5e1',
                  fontSize: '0.85rem',
                }}
              >
                <option value="ALL">All Exposures</option>
                <option value="INTERNET_FACING">Internet Facing</option>
                <option value="INTERNAL_WITH_EDGE">Internal with Edge</option>
                <option value="INTERNAL_ISOLATED">Internal Isolated</option>
              </select>
            </div>

            <div style={{ color: '#94a3b8', fontSize: '0.8rem' }}>
              Showing {filteredRisks.length} recorded risks
            </div>
          </div>

          {/* Table */}
          <div className="glass-panel" style={{ borderRadius: '10px', overflow: 'hidden', border: '1px solid rgba(255, 255, 255, 0.08)' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.85rem' }}>
              <thead>
                <tr style={{ background: 'rgba(15, 23, 42, 0.8)', borderBottom: '1px solid rgba(255, 255, 255, 0.1)', color: '#94a3b8' }}>
                  <th style={{ padding: '12px 16px' }}>Target / Subject</th>
                  <th style={{ padding: '12px 16px' }}>Severity</th>
                  <th style={{ padding: '12px 16px' }}>Risk Score</th>
                  <th style={{ padding: '12px 16px' }}>Priority</th>
                  <th style={{ padding: '12px 16px' }}>Exposure</th>
                  <th style={{ padding: '12px 16px' }}>Confidence</th>
                  <th style={{ padding: '12px 16px' }}>State</th>
                  <th style={{ padding: '12px 16px', textAlign: 'right' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {filteredRisks.map((r) => (
                  <tr
                    key={r.risk_id || r.id}
                    style={{ borderBottom: '1px solid rgba(255, 255, 255, 0.05)', transition: 'background 0.1s ease' }}
                  >
                    <td style={{ padding: '14px 16px' }}>
                      <div style={{ fontWeight: 600, color: '#f8fafc' }}>{r.target}</div>
                      <div style={{ color: '#64748b', fontSize: '0.75rem', fontFamily: 'monospace' }}>{r.risk_id}</div>
                    </td>
                    <td style={{ padding: '14px 16px' }}>
                      <Badge variant={r.severity === 'CRITICAL' ? 'error' : r.severity === 'HIGH' ? 'warning' : 'info'}>
                        {r.severity}
                      </Badge>
                    </td>
                    <td style={{ padding: '14px 16px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <span style={{ fontWeight: 700, color: r.risk_score > 80 ? '#ef4444' : r.risk_score > 60 ? '#f97316' : '#10b981' }}>
                          {r.risk_score}
                        </span>
                        <div style={{ width: '50px', height: '4px', background: 'rgba(255, 255, 255, 0.1)', borderRadius: '2px' }}>
                          <div style={{
                            width: `${r.risk_score}%`,
                            height: '100%',
                            background: r.risk_score > 80 ? '#ef4444' : r.risk_score > 60 ? '#f97316' : '#10b981',
                            borderRadius: '2px'
                          }} />
                        </div>
                      </div>
                    </td>
                    <td style={{ padding: '14px 16px' }}>
                      <Badge variant={r.priority.toLowerCase()}>{r.priority}</Badge>
                    </td>
                    <td style={{ padding: '14px 16px' }}>
                      <span style={{ color: '#cbd5e1', fontSize: '0.8rem' }}>{r.exposure}</span>
                    </td>
                    <td style={{ padding: '14px 16px' }}>
                      <Badge variant={r.confidence === 'HIGH' ? 'success' : r.confidence === 'MEDIUM' ? 'warning' : 'purple'}>
                        {r.confidence}
                      </Badge>
                    </td>
                    <td style={{ padding: '14px 16px' }}>
                      <Badge variant={r.risk_state === 'ACTIVE' ? 'info' : r.risk_state === 'ACCEPTED' ? 'warning' : 'neutral'}>
                        {r.risk_state}
                      </Badge>
                    </td>
                    <td style={{ padding: '14px 16px', textAlign: 'right' }}>
                      <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '6px' }}>
                        <button
                          onClick={() => handleOpenExplain(r)}
                          style={{
                            background: 'rgba(59, 130, 246, 0.15)',
                            border: '1px solid rgba(59, 130, 246, 0.3)',
                            color: '#60a5fa',
                            padding: '4px 8px',
                            borderRadius: '5px',
                            cursor: 'pointer',
                            fontSize: '0.75rem',
                          }}
                        >
                          Explain
                        </button>
                        <button
                          onClick={() => handleRecalculate(r.risk_id || r.id)}
                          style={{
                            background: 'rgba(255, 255, 255, 0.08)',
                            border: '1px solid rgba(255, 255, 255, 0.15)',
                            color: '#cbd5e1',
                            padding: '4px 8px',
                            borderRadius: '5px',
                            cursor: 'pointer',
                            fontSize: '0.75rem',
                          }}
                        >
                          Recalc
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

      {/* TAB 3: RISK COMPARISON */}
      {activeTab === 'comparison' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          <div className="glass-panel" style={{ padding: '20px', borderRadius: '10px', border: '1px solid rgba(255, 255, 255, 0.08)' }}>
            <h3 style={{ fontSize: '1.1rem', fontWeight: 600, margin: '0 0 14px 0' }}>Side-by-Side Risk Comparison Tool</h3>
            <p style={{ color: '#94a3b8', fontSize: '0.85rem', margin: '0 0 16px 0' }}>
              Select two risks to inspect factor score divergences, decomposed drivers, and policy precedence explanations.
            </p>

            <div style={{ display: 'flex', gap: '16px', alignItems: 'center', flexWrap: 'wrap' }}>
              <div style={{ flex: 1, minWidth: '240px' }}>
                <label style={{ fontSize: '0.8rem', color: '#94a3b8', display: 'block', marginBottom: '6px' }}>Risk A</label>
                <select
                  value={compareIdA}
                  onChange={(e) => setCompareIdA(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    background: 'rgba(15, 23, 42, 0.6)',
                    border: '1px solid rgba(255, 255, 255, 0.1)',
                    borderRadius: '8px',
                    color: '#f8fafc',
                  }}
                >
                  <option value="">Select Risk A...</option>
                  {risks.map(r => (
                    <option key={r.risk_id} value={r.risk_id}>{r.target} ({r.priority}, Score: {r.risk_score})</option>
                  ))}
                </select>
              </div>

              <div style={{ flex: 1, minWidth: '240px' }}>
                <label style={{ fontSize: '0.8rem', color: '#94a3b8', display: 'block', marginBottom: '6px' }}>Risk B</label>
                <select
                  value={compareIdB}
                  onChange={(e) => setCompareIdB(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    background: 'rgba(15, 23, 42, 0.6)',
                    border: '1px solid rgba(255, 255, 255, 0.1)',
                    borderRadius: '8px',
                    color: '#f8fafc',
                  }}
                >
                  <option value="">Select Risk B...</option>
                  {risks.map(r => (
                    <option key={r.risk_id} value={r.risk_id}>{r.target} ({r.priority}, Score: {r.risk_score})</option>
                  ))}
                </select>
              </div>

              <button
                onClick={handleCompareSubmit}
                disabled={!compareIdA || !compareIdB}
                style={{
                  marginTop: '22px',
                  padding: '9px 18px',
                  background: (!compareIdA || !compareIdB) ? 'rgba(255, 255, 255, 0.05)' : '#3b82f6',
                  color: '#fff',
                  border: 'none',
                  borderRadius: '8px',
                  cursor: (!compareIdA || !compareIdB) ? 'not-allowed' : 'pointer',
                  fontWeight: 600,
                  fontSize: '0.85rem',
                }}
              >
                Compare Factors
              </button>
            </div>
          </div>

          {comparisonResult && (
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
              {/* Card Risk A */}
              <div className="glass-panel" style={{ padding: '20px', borderRadius: '10px', border: '1px solid rgba(59, 130, 246, 0.3)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <Badge variant="info">Risk A</Badge>
                  <Badge variant={comparisonResult.risk_a.priority.toLowerCase()}>{comparisonResult.risk_a.priority}</Badge>
                </div>
                <h4 style={{ margin: '10px 0 4px 0', fontSize: '1rem', color: '#f8fafc' }}>{comparisonResult.risk_a.target}</h4>
                <div style={{ fontSize: '1.6rem', fontWeight: 800, color: '#3b82f6', margin: '8px 0' }}>
                  {comparisonResult.risk_a.risk_score}
                </div>

                <div style={{ marginTop: '16px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  <div style={{ color: '#94a3b8', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase' }}>Key Drivers</div>
                  {comparisonResult.risk_a.top_drivers?.map((d, i) => (
                    <div key={i} style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', color: '#cbd5e1' }}>
                      <span>{d.factor}</span>
                      <span style={{ color: '#ef4444', fontWeight: 600 }}>{d.contribution}</span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Card Risk B */}
              <div className="glass-panel" style={{ padding: '20px', borderRadius: '10px', border: '1px solid rgba(168, 85, 247, 0.3)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <Badge variant="purple">Risk B</Badge>
                  <Badge variant={comparisonResult.risk_b.priority.toLowerCase()}>{comparisonResult.risk_b.priority}</Badge>
                </div>
                <h4 style={{ margin: '10px 0 4px 0', fontSize: '1rem', color: '#f8fafc' }}>{comparisonResult.risk_b.target}</h4>
                <div style={{ fontSize: '1.6rem', fontWeight: 800, color: '#c084fc', margin: '8px 0' }}>
                  {comparisonResult.risk_b.risk_score}
                </div>

                <div style={{ marginTop: '16px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  <div style={{ color: '#94a3b8', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase' }}>Key Drivers</div>
                  {comparisonResult.risk_b.top_drivers?.map((d, i) => (
                    <div key={i} style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', color: '#cbd5e1' }}>
                      <span>{d.factor}</span>
                      <span style={{ color: '#ef4444', fontWeight: 600 }}>{d.contribution}</span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Divergence Explanation */}
              <div className="glass-panel" style={{ gridColumn: 'span 2', padding: '16px 20px', borderRadius: '10px', border: '1px solid rgba(255, 255, 255, 0.08)' }}>
                <div style={{ color: '#60a5fa', fontWeight: 600, fontSize: '0.9rem', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <Scale size={16} />
                  Divergence Rationale
                </div>
                <ul style={{ margin: 0, paddingLeft: '20px', color: '#cbd5e1', fontSize: '0.85rem' }}>
                  {comparisonResult.divergence_summary?.map((div, i) => (
                    <li key={i} style={{ marginBottom: '4px' }}>{div}</li>
                  ))}
                </ul>
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 4: REAL-TIME DELTAS */}
      {activeTab === 'deltas' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          <div style={{ color: '#94a3b8', fontSize: '0.85rem', marginBottom: '4px' }}>
            Auditable event-driven recalculation stream recording all factor score adjustments and trigger sources.
          </div>

          {deltas.map((delta) => (
            <div
              key={delta.id}
              className="glass-panel"
              style={{
                padding: '16px 20px',
                borderRadius: '10px',
                border: '1px solid rgba(255, 255, 255, 0.08)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                gap: '16px',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                <div style={{
                  padding: '8px',
                  borderRadius: '8px',
                  background: delta.delta > 0 ? 'rgba(239, 68, 68, 0.15)' : 'rgba(16, 185, 129, 0.15)',
                  color: delta.delta > 0 ? '#ef4444' : '#10b981',
                }}>
                  {delta.delta > 0 ? <TrendingUp size={20} /> : <TrendingDown size={20} />}
                </div>

                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <span style={{ fontWeight: 600, color: '#f8fafc', fontSize: '0.9rem' }}>{delta.risk_id}</span>
                    <Badge variant="purple">{delta.trigger_event}</Badge>
                    <span style={{ color: '#64748b', fontSize: '0.75rem' }}>{delta.recorded_at}</span>
                  </div>
                  <div style={{ color: '#94a3b8', fontSize: '0.8rem', marginTop: '4px' }}>
                    {delta.reason}
                  </div>
                </div>
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: '16px', textAlign: 'right' }}>
                <div>
                  <div style={{ fontSize: '0.75rem', color: '#64748b' }}>Score Delta</div>
                  <div style={{ fontSize: '1.1rem', fontWeight: 700, color: delta.delta > 0 ? '#f87171' : '#34d399' }}>
                    {delta.from_score} → {delta.to_score} ({delta.delta > 0 ? `+${delta.delta}` : delta.delta})
                  </div>
                </div>

                <div>
                  <div style={{ fontSize: '0.75rem', color: '#64748b' }}>Priority Shift</div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                    <Badge variant="neutral">{delta.priority_previous}</Badge>
                    <ArrowRight size={12} color="#64748b" />
                    <Badge variant={delta.priority_current.toLowerCase()}>{delta.priority_current}</Badge>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* TAB 5: SYSTEMIC CANDIDATES */}
      {activeTab === 'systemic' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <div style={{ color: '#94a3b8', fontSize: '0.85rem' }}>
            Systemic risk hypotheses identify common shared technologies, architectural chokepoints, or root causes where a single fix mitigates multiple risks.
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(400px, 1fr))', gap: '16px' }}>
            {systemicCandidates.map((cand) => (
              <div
                key={cand.id}
                className="glass-panel"
                style={{ padding: '20px', borderRadius: '10px', border: '1px solid rgba(168, 85, 247, 0.2)' }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <Badge variant="purple">{cand.cluster_type}</Badge>
                  <div style={{ fontSize: '1.2rem', fontWeight: 800, color: '#f87171' }}>
                    {cand.aggregate_risk_score}
                  </div>
                </div>

                <h4 style={{ margin: '12px 0 6px 0', fontSize: '1rem', color: '#f8fafc' }}>{cand.title}</h4>
                <div style={{ color: '#60a5fa', fontSize: '0.8rem', fontWeight: 600, marginBottom: '8px' }}>
                  Affects {cand.affected_count} distinct endpoints/assets
                </div>

                <div style={{ background: 'rgba(0, 0, 0, 0.3)', padding: '10px', borderRadius: '6px', fontSize: '0.8rem', color: '#cbd5e1', marginBottom: '12px' }}>
                  <span style={{ color: '#94a3b8', fontWeight: 600 }}>Root Cause: </span>
                  {cand.root_cause}
                </div>

                <div style={{ background: 'rgba(16, 185, 129, 0.1)', border: '1px solid rgba(16, 185, 129, 0.2)', padding: '10px', borderRadius: '6px', fontSize: '0.8rem', color: '#34d399' }}>
                  <span style={{ fontWeight: 700 }}>Single-Fix Recommendation: </span>
                  {cand.recommended_action}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 6: POSTURE ANALYTICS */}
      {activeTab === 'posture' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
          <div className="glass-panel" style={{ padding: '20px', borderRadius: '10px', border: '1px solid rgba(255, 255, 255, 0.08)' }}>
            <h3 style={{ fontSize: '1rem', fontWeight: 600, margin: '0 0 16px 0', color: '#f8fafc' }}>Priority Distribution (P0–P4)</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {[
                { p: 'P0 (Immediate Action)', count: posture.p0_count, color: '#ef4444' },
                { p: 'P1 (Urgent Action)', count: posture.p1_count, color: '#f97316' },
                { p: 'P2 (High Priority)', count: posture.p2_count, color: '#eab308' },
                { p: 'P3 (Normal Priority)', count: posture.p3_count, color: '#3b82f6' },
                { p: 'P4 (Low / Accepted)', count: posture.p4_count, color: '#94a3b8' },
              ].map(item => (
                <div key={item.p}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', color: '#cbd5e1', marginBottom: '4px' }}>
                    <span>{item.p}</span>
                    <span style={{ fontWeight: 700 }}>{item.count} items</span>
                  </div>
                  <div style={{ height: '6px', background: 'rgba(255, 255, 255, 0.1)', borderRadius: '3px', overflow: 'hidden' }}>
                    <div style={{
                      width: `${(item.count / (posture.total_risks || 1)) * 100}%`,
                      height: '100%',
                      background: item.color,
                      borderRadius: '3px',
                    }} />
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="glass-panel" style={{ padding: '20px', borderRadius: '10px', border: '1px solid rgba(255, 255, 255, 0.08)' }}>
            <h3 style={{ fontSize: '1rem', fontWeight: 600, margin: '0 0 16px 0', color: '#f8fafc' }}>Severity Distribution vs Contextual Risk</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {[
                { s: 'Critical Severity', count: posture.critical_risks, color: '#ef4444' },
                { s: 'High Severity', count: posture.high_risks, color: '#f97316' },
                { s: 'Medium Severity', count: posture.medium_risks, color: '#eab308' },
                { s: 'Low Severity', count: posture.low_risks, color: '#3b82f6' },
              ].map(item => (
                <div key={item.s}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', color: '#cbd5e1', marginBottom: '4px' }}>
                    <span>{item.s}</span>
                    <span style={{ fontWeight: 700 }}>{item.count} findings</span>
                  </div>
                  <div style={{ height: '6px', background: 'rgba(255, 255, 255, 0.1)', borderRadius: '3px', overflow: 'hidden' }}>
                    <div style={{
                      width: `${(item.count / (posture.total_risks || 1)) * 100}%`,
                      height: '100%',
                      background: item.color,
                      borderRadius: '3px',
                    }} />
                  </div>
                </div>
              ))}
            </div>

            <div style={{ marginTop: '20px', padding: '12px', borderRadius: '8px', background: 'rgba(59, 130, 246, 0.1)', border: '1px solid rgba(59, 130, 246, 0.2)', fontSize: '0.8rem', color: '#93c5fd' }}>
              <span style={{ fontWeight: 700 }}>Horizon Invariant: </span>
              Isolated vulnerability severity does not dictate priority directly. Exposure, active attack paths, control effectiveness, and confidence combine into actionable risk score.
            </div>
          </div>
        </div>
      )}

      {/* EXPLAINABILITY DRAWER */}
      {selectedRisk && (
        <div style={{
          position: 'fixed',
          top: 0, right: 0, bottom: 0,
          width: '560px',
          background: '#0f172a',
          borderLeft: '1px solid rgba(255, 255, 255, 0.1)',
          zIndex: 4000,
          padding: '24px',
          overflowY: 'auto',
          boxShadow: '-8px 0 25px rgba(0, 0, 0, 0.5)',
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <ShieldAlert size={20} color="#3b82f6" />
              <h3 style={{ margin: 0, fontSize: '1.2rem', color: '#f8fafc' }}>Risk Explainability</h3>
            </div>
            <button
              onClick={() => setSelectedRisk(null)}
              style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer', fontSize: '1.2rem' }}
            >
              ✕
            </button>
          </div>

          {explainLoading && <div style={{ color: '#94a3b8' }}>Loading factor decomposition...</div>}

          {explainData && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '18px' }}>
              <div>
                <div style={{ color: '#64748b', fontSize: '0.75rem', textTransform: 'uppercase' }}>Target Subject</div>
                <div style={{ fontWeight: 700, fontSize: '1rem', color: '#f8fafc', wordBreak: 'break-all' }}>{explainData.target}</div>
                <div style={{ color: '#94a3b8', fontSize: '0.75rem', fontFamily: 'monospace' }}>{explainData.risk_id}</div>
              </div>

              <div style={{ display: 'flex', gap: '12px' }}>
                <div style={{ flex: 1, padding: '12px', background: 'rgba(255, 255, 255, 0.04)', borderRadius: '8px' }}>
                  <div style={{ color: '#64748b', fontSize: '0.75rem' }}>Risk Score</div>
                  <div style={{ fontSize: '1.6rem', fontWeight: 800, color: '#f87171' }}>{explainData.risk_score}</div>
                </div>
                <div style={{ flex: 1, padding: '12px', background: 'rgba(255, 255, 255, 0.04)', borderRadius: '8px' }}>
                  <div style={{ color: '#64748b', fontSize: '0.75rem' }}>Priority</div>
                  <Badge variant={explainData.priority?.toLowerCase()}>{explainData.priority}</Badge>
                </div>
                <div style={{ flex: 1, padding: '12px', background: 'rgba(255, 255, 255, 0.04)', borderRadius: '8px' }}>
                  <div style={{ color: '#64748b', fontSize: '0.75rem' }}>Urgency</div>
                  <div style={{ fontWeight: 700, fontSize: '0.9rem', color: '#fb923c' }}>{explainData.urgency}</div>
                </div>
              </div>

              {/* Natural Language Explanation */}
              <div style={{ padding: '12px', background: 'rgba(59, 130, 246, 0.08)', borderRadius: '8px', border: '1px solid rgba(59, 130, 246, 0.2)', fontSize: '0.85rem', color: '#cbd5e1' }}>
                {explainData.explanation}
              </div>

              {/* 10 Decomposed Factor Scores */}
              <div>
                <h4 style={{ fontSize: '0.9rem', color: '#cbd5e1', marginBottom: '10px' }}>Multi-Dimensional Factor Breakdown</h4>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  {explainData.factor_scores && Object.entries(explainData.factor_scores).map(([factor, score]) => (
                    <div key={factor}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.75rem', color: '#94a3b8', marginBottom: '2px' }}>
                        <span style={{ textTransform: 'capitalize' }}>{factor.replace(/_/g, ' ')}</span>
                        <span style={{ fontWeight: 700, color: '#f8fafc' }}>{Math.round(score * 100)}%</span>
                      </div>
                      <div style={{ height: '4px', background: 'rgba(255, 255, 255, 0.1)', borderRadius: '2px' }}>
                        <div style={{ width: `${score * 100}%`, height: '100%', background: '#3b82f6', borderRadius: '2px' }} />
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Top Drivers */}
              <div>
                <h4 style={{ fontSize: '0.9rem', color: '#f87171', marginBottom: '8px' }}>Top Risk Drivers</h4>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  {explainData.top_drivers?.map((d, i) => (
                    <div key={i} style={{ padding: '8px 10px', background: 'rgba(239, 68, 68, 0.08)', borderRadius: '6px', fontSize: '0.8rem' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontWeight: 600, color: '#f87171' }}>
                        <span>{d.factor}</span>
                        <span>{d.contribution}</span>
                      </div>
                      {d.rationale && <div style={{ color: '#cbd5e1', fontSize: '0.75rem', marginTop: '2px' }}>{d.rationale}</div>}
                    </div>
                  ))}
                </div>
              </div>

              {/* Top Reducers */}
              <div>
                <h4 style={{ fontSize: '0.9rem', color: '#34d399', marginBottom: '8px' }}>Mitigating Factors / Reducers</h4>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  {explainData.top_reducers?.map((r, i) => (
                    <div key={i} style={{ padding: '8px 10px', background: 'rgba(16, 185, 129, 0.08)', borderRadius: '6px', fontSize: '0.8rem' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontWeight: 600, color: '#34d399' }}>
                        <span>{r.factor}</span>
                        <span>{r.contribution}</span>
                      </div>
                      {r.rationale && <div style={{ color: '#cbd5e1', fontSize: '0.75rem', marginTop: '2px' }}>{r.rationale}</div>}
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* RISK ACCEPTANCE MODAL */}
      {acceptanceModalOpen && (
        <div style={{
          position: 'fixed',
          top: 0, left: 0, right: 0, bottom: 0,
          background: 'rgba(0, 0, 0, 0.75)',
          backdropFilter: 'blur(6px)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 5000,
        }}>
          <form onSubmit={handleAcceptSubmit} className="glass-panel" style={{ width: '480px', padding: '24px', borderRadius: '12px', border: '1px solid rgba(234, 179, 8, 0.3)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '16px' }}>
              <AlertTriangle size={24} color="#eab308" />
              <h3 style={{ margin: 0, fontSize: '1.1rem', color: '#f8fafc' }}>Formal Security Risk Acceptance</h3>
            </div>
            <p style={{ color: '#94a3b8', fontSize: '0.8rem', margin: '0 0 16px 0' }}>
              Accepting a risk downgrades its operational priority to P4 (Deferred). All acceptances require an auditable business justification and expire automatically.
            </p>

            <div style={{ marginBottom: '14px' }}>
              <label style={{ display: 'block', fontSize: '0.8rem', color: '#94a3b8', marginBottom: '6px' }}>Target Risk ID</label>
              <input
                type="text"
                value={targetAcceptRiskId || ''}
                readOnly
                style={{ width: '100%', padding: '8px 10px', background: 'rgba(0,0,0,0.4)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '6px', color: '#cbd5e1', fontSize: '0.85rem' }}
              />
            </div>

            <div style={{ marginBottom: '14px' }}>
              <label style={{ display: 'block', fontSize: '0.8rem', color: '#94a3b8', marginBottom: '6px' }}>Business Justification & Compensating Controls</label>
              <textarea
                required
                rows={3}
                placeholder="e.g. Risk mitigated by VPC network isolation. Patch deferred to Q4 maintenance window."
                value={acceptanceReason}
                onChange={(e) => setAcceptanceReason(e.target.value)}
                style={{ width: '100%', padding: '8px 10px', background: 'rgba(15, 23, 42, 0.8)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '6px', color: '#f8fafc', fontSize: '0.85rem' }}
              />
            </div>

            <div style={{ marginBottom: '20px' }}>
              <label style={{ display: 'block', fontSize: '0.8rem', color: '#94a3b8', marginBottom: '6px' }}>Acceptance Duration</label>
              <select
                value={acceptanceDays}
                onChange={(e) => setAcceptanceDays(e.target.value)}
                style={{ width: '100%', padding: '8px 10px', background: 'rgba(15, 23, 42, 0.8)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '6px', color: '#f8fafc', fontSize: '0.85rem' }}
              >
                <option value={30}>30 Days (Standard)</option>
                <option value={60}>60 Days</option>
                <option value={90}>90 Days (Quarterly Review)</option>
                <option value={180}>180 Days (Executive Approval)</option>
              </select>
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
              <button
                type="button"
                onClick={() => setAcceptanceModalOpen(false)}
                style={{ padding: '8px 14px', background: 'rgba(255,255,255,0.08)', border: 'none', borderRadius: '6px', color: '#cbd5e1', cursor: 'pointer' }}
              >
                Cancel
              </button>
              <button
                type="submit"
                style={{ padding: '8px 14px', background: '#eab308', border: 'none', borderRadius: '6px', color: '#000', fontWeight: 700, cursor: 'pointer' }}
              >
                Authorize Exception
              </button>
            </div>
          </form>
        </div>
      )}

      {/* POLICY SIMULATION MODAL */}
      {simulationModalOpen && (
        <div style={{
          position: 'fixed',
          top: 0, left: 0, right: 0, bottom: 0,
          background: 'rgba(0, 0, 0, 0.75)',
          backdropFilter: 'blur(6px)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 5000,
        }}>
          <div className="glass-panel" style={{ width: '560px', padding: '24px', borderRadius: '12px', border: '1px solid rgba(168, 85, 247, 0.3)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '14px' }}>
              <Sliders size={24} color="#c084fc" />
              <h3 style={{ margin: 0, fontSize: '1.1rem', color: '#f8fafc' }}>Dry-Run Policy Simulation Playground</h3>
            </div>
            <p style={{ color: '#94a3b8', fontSize: '0.8rem', margin: '0 0 16px 0' }}>
              Test how organizational policy changes affect priority queues before applying them to production. Non-destructive dry-run.
            </p>

            <div style={{ marginBottom: '16px' }}>
              <label style={{ display: 'block', fontSize: '0.8rem', color: '#94a3b8', marginBottom: '6px' }}>Policy Template</label>
              <select
                value={simulationRule}
                onChange={(e) => setSimulationRule(e.target.value)}
                style={{ width: '100%', padding: '8px 10px', background: 'rgba(15, 23, 42, 0.8)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '6px', color: '#f8fafc', fontSize: '0.85rem' }}
              >
                <option value="prio-p0-auth-exposure">Escalate all Internet-Facing High Findings to P0 Immediate</option>
                <option value="strict-zero-trust-chokepoint">Force P0 on Architectural Chokepoints with Single Failure</option>
                <option value="downgrade-isolated-vulns">De-escalate Unexposed Internal Findings to P3</option>
              </select>
            </div>

            <button
              onClick={handleRunSimulation}
              style={{
                width: '100%',
                padding: '10px',
                background: '#8b5cf6',
                color: '#fff',
                border: 'none',
                borderRadius: '8px',
                fontWeight: 700,
                cursor: 'pointer',
                marginBottom: '16px',
              }}
            >
              Execute Simulation Dry-Run
            </button>

            {simulationResult && (
              <div style={{ background: 'rgba(0, 0, 0, 0.3)', padding: '14px', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.08)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.85rem', color: '#f8fafc', fontWeight: 600, marginBottom: '8px' }}>
                  <span>Risks Evaluated: {simulationResult.risks_evaluated}</span>
                  <span style={{ color: '#c084fc' }}>Priority Shifts: {simulationResult.policy_overrides_applied}</span>
                </div>
                {simulationResult.priority_changes?.map((ch, i) => (
                  <div key={i} style={{ fontSize: '0.8rem', color: '#cbd5e1', padding: '6px 0', borderTop: '1px solid rgba(255,255,255,0.05)' }}>
                    <div style={{ fontWeight: 600, color: '#f8fafc' }}>{ch.risk_id}</div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginTop: '2px' }}>
                      <Badge variant="neutral">{ch.original_priority}</Badge>
                      <ArrowRight size={12} color="#94a3b8" />
                      <Badge variant="p0">{ch.simulated_priority}</Badge>
                      <span style={{ color: '#94a3b8', fontSize: '0.75rem' }}>({ch.overridden_by_rule})</span>
                    </div>
                  </div>
                ))}
              </div>
            )}

            <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '16px' }}>
              <button
                type="button"
                onClick={() => setSimulationModalOpen(false)}
                style={{ padding: '8px 14px', background: 'rgba(255,255,255,0.08)', border: 'none', borderRadius: '6px', color: '#cbd5e1', cursor: 'pointer' }}
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
