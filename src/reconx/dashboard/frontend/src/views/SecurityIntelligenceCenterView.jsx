import React, { useState, useEffect } from 'react';
import {
  Network,
  Sparkles,
  GitFork,
  Shield,
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  HelpCircle,
  Search,
  Filter,
  RefreshCw,
  Layers,
  Clock,
  ArrowRight,
  Eye,
  ThumbsUp,
  ThumbsDown,
  Lock,
  Unlock,
  Play,
  Share2,
  FileText
} from 'lucide-react';

function Badge({ children, variant = 'neutral' }) {
  const styles = {
    neutral: { background: 'rgba(255, 255, 255, 0.08)', color: '#94a3b8' },
    success: { background: 'rgba(16, 185, 129, 0.15)', color: '#10b981' },
    warning: { background: 'rgba(234, 179, 8, 0.15)', color: '#eab308' },
    error: { background: 'rgba(239, 68, 68, 0.15)', color: '#ef4444' },
    info: { background: 'rgba(59, 130, 246, 0.15)', color: '#3b82f6' },
    purple: { background: 'rgba(168, 85, 247, 0.15)', color: '#c084fc' },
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

export default function SecurityIntelligenceCenterView({ activeProject }) {
  const [activeTab, setActiveTab] = useState('correlations');
  const [loading, setLoading] = useState(false);
  const [selectedCorrelation, setSelectedCorrelation] = useState(null);
  const [selectedPath, setSelectedPath] = useState(null);
  const [feedbackDialogItem, setFeedbackDialogItem] = useState(null);
  const [feedbackAction, setFeedbackAction] = useState('CONFIRM');
  const [feedbackReason, setFeedbackReason] = useState('');
  const [feedbackSuccess, setFeedbackSuccess] = useState('');

  // Entity Resolution State
  const [entityHostA, setEntityHostA] = useState('api.horizon.internal');
  const [entityIpA, setEntityIpA] = useState('10.240.0.15');
  const [entityHashA, setEntityHashA] = useState('favicon-987a6c');
  const [entityHostB, setEntityHostB] = useState('backend-staging.horizon.internal');
  const [entityIpB, setEntityIpB] = useState('10.240.0.15');
  const [entityHashB, setEntityHashB] = useState('favicon-987a6c');
  const [entityResolutionResult, setEntityResolutionResult] = useState(null);

  // Metrics
  const [metrics, setMetrics] = useState({
    correlations_total: 48,
    correlations_confirmed: 19,
    correlations_active: 26,
    attack_paths_total: 12,
    attack_paths_validated: 4,
    security_controls_tracked: 31,
    signal_conflicts_total: 3,
    active_suppressions: 1,
    correlation_rules_total: 8,
  });

  // Sample correlations
  const [correlations, setCorrelations] = useState([
    {
      id: 'c-1',
      correlation_id: 'corr-b829af1',
      correlation_type: 'SHARED_INFRASTRUCTURE',
      confidence: 'HIGH',
      confidence_score: 0.84,
      risk_relevance: 4.2,
      status: 'ACTIVE',
      reason: 'Shared ingress gateway (10.240.0.15) and identical TLS wildcard cert between auth and admin pods',
      rule_id: 'RULE-SHARED-INFRA-01',
      sources: [
        { source_type: 'OBSERVATION', source_id: 'obs-dns-auth', signal_type: 'DNS_RECORD', confidence: 'HIGH' },
        { source_type: 'OBSERVATION', source_id: 'obs-tls-cert', signal_type: 'TLS_SAN', confidence: 'VERY_HIGH' },
        { source_type: 'EVIDENCE', source_id: 'evi-http-headers', signal_type: 'HTTP_HEADER', confidence: 'HIGH' },
      ],
      explanation: {
        causation: 'Ingress traffic multiplexed via common AWS ALB target group',
        confidence_breakdown: 'DNS (0.80) + TLS SAN (0.85) dampened = 0.84',
        staleness_risk: 'LOW (last observed 14m ago)',
      },
      contradictions: []
    },
    {
      id: 'c-2',
      correlation_id: 'corr-912c0fa',
      correlation_type: 'TEMPORAL_CASCADE',
      confidence: 'VERY_HIGH',
      confidence_score: 0.92,
      risk_relevance: 4.6,
      status: 'CONFIRMED',
      reason: 'Deployment change event ev-901 immediately preceded new BOLA finding f-441 on /api/v2/orders',
      rule_id: 'RULE-DEPLOY-FINDING-CASCADE',
      sources: [
        { source_type: 'CHANGE_EVENT', source_id: 'ev-901-deploy', signal_type: 'CI_DEPLOYMENT', confidence: 'VERY_HIGH' },
        { source_type: 'FINDING', source_id: 'f-441-bola', signal_type: 'API_VULNERABILITY', confidence: 'HIGH' },
      ],
      explanation: {
        causation: 'Route /api/v2/orders introduced in commit 8fa19b without authorization middleware',
        time_delta: '+4m 12s post-deployment',
      },
      contradictions: []
    },
    {
      id: 'c-3',
      correlation_id: 'corr-fa4819d',
      correlation_type: 'ROOT_CAUSE_CLUSTER',
      confidence: 'HIGH',
      confidence_score: 0.78,
      risk_relevance: 3.9,
      status: 'ACTIVE',
      reason: '3 distinct endpoints emit GraphQL stack traces traceable to common microservice user-service:8080',
      rule_id: 'RULE-GRAPHQL-ERROR-CLUSTER',
      sources: [
        { source_type: 'OBSERVATION', source_id: 'obs-gql-1', signal_type: 'HTTP_BODY_TRACE', confidence: 'HIGH' },
        { source_type: 'OBSERVATION', source_id: 'obs-gql-2', signal_type: 'HTTP_BODY_TRACE', confidence: 'HIGH' },
        { source_type: 'OBSERVATION', source_id: 'obs-gql-3', signal_type: 'HTTP_BODY_TRACE', confidence: 'HIGH' },
      ],
      explanation: {
        causation: 'Uncaught resolver exception exposes internal database hostnames',
        cluster_size: 3,
      },
      contradictions: []
    },
    {
      id: 'c-4',
      correlation_id: 'corr-1092ebc',
      correlation_type: 'CONTRADICTION_FLAG',
      confidence: 'MEDIUM',
      confidence_score: 0.55,
      risk_relevance: 2.8,
      status: 'ACTIVE',
      reason: 'Conflicting server header: CDN claims Cloudflare while TLS handshake reveals Envoy edge proxy',
      rule_id: 'RULE-HEADER-DISCREPANCY',
      sources: [
        { source_type: 'OBSERVATION', source_id: 'obs-header-cf', signal_type: 'HTTP_HEADER', confidence: 'MEDIUM' },
        { source_type: 'OBSERVATION', source_id: 'obs-tls-envoy', signal_type: 'TLS_ALPN', confidence: 'HIGH' },
      ],
      explanation: {
        causation: 'CDN caching layer sits in front of customer self-hosted Envoy gateway',
        conflict_property: 'Server Engine',
      },
      contradictions: [
        { property: 'Server Software', reason: 'Cloudflare header vs Envoy TLS ALPN extension', state: 'UNRESOLVED' }
      ]
    }
  ]);

  // Sample Attack Paths
  const [attackPaths, setAttackPaths] = useState([
    {
      id: 'p-1',
      fingerprint: 'path-9a8f21bc',
      title: 'Public GraphQL Introspection -> User JWT Forgery -> Internal Admin DB',
      entry_point: 'https://api.horizon.corp/graphql',
      target_impact: 'Full read/write access to internal customer database cluster',
      severity: 'CRITICAL',
      confidence: 'HIGH',
      status: 'CANDIDATE',
      risk_score: 9.4,
      nodes: [
        { step: 1, label: 'Public Ingress /graphql', type: 'ENTRY_POINT' },
        { step: 2, label: 'Introspected mutation resetPassword', type: 'ENDPOINT' },
        { step: 3, label: 'Weak Secret Key HS256', type: 'VULNERABILITY' },
        { step: 4, label: 'Internal RDS postgres-prod.vpc.internal', type: 'TARGET_ASSET' },
      ],
      conditions: [
        { control: 'Cloudflare WAF', type: 'WAF', effectiveness: 'INEFFECTIVE', reason: 'GraphQL payload inspection disabled' },
        { control: 'AWS VPC Security Group', type: 'NETWORK_ACL', effectiveness: 'PARTIAL', reason: 'Database accessible from all app pods' },
        { control: 'JWT Signature Verification', type: 'AUTH_GATEWAY', effectiveness: 'INEFFECTIVE', reason: 'Hardcoded key in dev config' },
      ],
      validations: [
        { date: '2026-09-12 11:45', status: 'SCHEDULED', workload: 'workload-8812a', summary: 'Safe non-intrusive introspection probe scheduled' }
      ]
    },
    {
      id: 'p-2',
      fingerprint: 'path-31cd89aa',
      title: 'Staging S3 Bucket Listing -> Exposed API Token -> AWS IAM Escalation',
      entry_point: 'https://horizon-stage-artifacts.s3.amazonaws.com',
      target_impact: 'AWS AdministratorAccess credential assumption',
      severity: 'HIGH',
      confidence: 'HIGH',
      status: 'VALIDATED',
      risk_score: 8.7,
      nodes: [
        { step: 1, label: 'Public S3 Bucket', type: 'ENTRY_POINT' },
        { step: 2, label: 'Exposed deploy_config.env', type: 'DATA_EXPOSURE' },
        { step: 3, label: 'AWS_ACCESS_KEY_ID assume-role', type: 'IDENTITY' },
        { step: 4, label: 'Production EKS Cluster', type: 'TARGET_ASSET' },
      ],
      conditions: [
        { control: 'S3 Block Public Access', type: 'CLOUD_POLICY', effectiveness: 'INEFFECTIVE', reason: 'Bucket ACL explicitly configured Public-Read' },
        { control: 'IAM Session Policy Guardrails', type: 'IAM_POLICY', effectiveness: 'PARTIAL', reason: 'Role allows sts:AssumeRole without MFA' },
      ],
      validations: [
        { date: '2026-09-12 09:20', status: 'COMPLETED', workload: 'workload-7719f', summary: 'Non-intrusive STS get-caller-identity verified token validity' }
      ]
    }
  ]);

  // Sample Signal Conflicts
  const [signalConflicts, setSignalConflicts] = useState([
    {
      id: 'conf-1',
      entity: 'auth.horizon.corp',
      property: 'Server Banner',
      source_a: 'HTTP GET (Apache/2.4.52 - observed 2h ago)',
      source_b: 'HTTP OPTIONS (nginx/1.22.1 - observed 10m ago)',
      reason: 'Reverse proxy cache vs upstream application server banner divergence',
      state: 'UNRESOLVED'
    },
    {
      id: 'conf-2',
      entity: '10.240.10.4',
      property: 'Port 8443 Status',
      source_a: 'SYN Stealth Scan (FILTERED by Firewall)',
      source_b: 'TCP Connect Probe (OPEN - responding with TLS alert)',
      reason: 'Stateful firewall drops unsolicited SYNs while established connections pass',
      state: 'UNRESOLVED'
    },
    {
      id: 'conf-3',
      entity: 'api.horizon.corp/v1/checkout',
      property: 'Auth Scheme',
      source_a: 'OpenAPI Spec (OAuth2 Bearer token required)',
      source_b: 'Empirical Crawl (200 OK without Authorization header)',
      reason: 'Route unauthenticated in current staging release',
      state: 'RESOLVED_BY_TEST'
    }
  ]);

  const handleRunEntityResolution = () => {
    // Check signals
    const isSameIp = entityIpA && entityIpB && entityIpA === entityIpB;
    const isSameHash = entityHashA && entityHashB && entityHashA === entityHashB;

    let verdict = 'INDEPENDENT_ENTITY';
    let relType = 'UNRELATED';
    let score = 0.50;
    let tier = 'MEDIUM';
    let reason = 'Targets exhibit independent network and behavioral properties.';
    let signalsCount = 0;

    if (entityHostA === entityHostB) {
      verdict = 'IDENTICAL_ENTITY';
      relType = 'EXACT_MATCH';
      score = 0.99;
      tier = 'VERY_HIGH';
      reason = 'Identical canonical hostnames.';
      signalsCount = 1;
    } else if (isSameIp && isSameHash) {
      verdict = 'LINKED_RELATIONSHIP';
      relType = 'SHARES_INFRASTRUCTURE';
      score = 0.88;
      tier = 'HIGH';
      reason = 'Both targets resolve to identical IP and return matching HTTP favicon/structural hash.';
      signalsCount = 2;
    } else if (isSameIp) {
      verdict = 'LINKED_RELATIONSHIP';
      relType = 'CO_HOSTED';
      score = 0.65;
      tier = 'MEDIUM';
      reason = 'Targets co-located on common host IP address.';
      signalsCount = 1;
    }

    setEntityResolutionResult({
      verdict,
      relType,
      score,
      tier,
      reason,
      signalsCount,
    });
  };

  const handleApplyFeedback = () => {
    if (!feedbackDialogItem) return;
    const delta = feedbackAction === 'CONFIRM' ? 0.10 : (feedbackAction === 'REJECT' ? -0.25 : -0.15);
    const updated = correlations.map(c => {
      if (c.id === feedbackDialogItem.id) {
        const newScore = Math.max(0.1, Math.min(0.99, c.confidence_score + delta));
        const newStatus = feedbackAction === 'CONFIRM' ? 'CONFIRMED' : (feedbackAction === 'REJECT' ? 'REJECTED' : 'DISMISSED');
        return {
          ...c,
          confidence_score: parseFloat(newScore.toFixed(2)),
          status: newStatus,
        };
      }
      return c;
    });
    setCorrelations(updated);
    setFeedbackSuccess(`Feedback '${feedbackAction}' recorded for ${feedbackDialogItem.correlation_id}`);
    setTimeout(() => {
      setFeedbackSuccess('');
      setFeedbackDialogItem(null);
    }, 1500);
  };

  return (
    <div style={{ padding: '24px', background: '#090d16', minHeight: '100vh', color: '#e2e8f0' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '24px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <div style={{ background: 'rgba(59, 130, 246, 0.15)', padding: '8px', borderRadius: '8px', color: '#3b82f6' }}>
              <Network size={24} />
            </div>
            <div>
              <h1 style={{ fontSize: '24px', fontWeight: 700, margin: 0 }}>Security Intelligence Center</h1>
              <p style={{ color: '#94a3b8', fontSize: '13px', margin: '4px 0 0 0' }}>
                Detection Intelligence, Correlation Hypotheses, Attack-Path Synthesis & Multi-Signal Fusion
              </p>
            </div>
          </div>
        </div>
        <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
          <Badge variant="info">Phase 30 Production</Badge>
          <button
            onClick={() => setLoading(!loading)}
            style={{
              background: 'rgba(255, 255, 255, 0.05)',
              border: '1px solid rgba(255, 255, 255, 0.1)',
              padding: '6px 12px',
              borderRadius: '6px',
              color: '#cbd5e1',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              fontSize: '12px',
            }}
          >
            <RefreshCw size={14} className={loading ? 'spin' : ''} />
            Refresh
          </button>
        </div>
      </div>

      {/* Metrics Strip */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(6, 1fr)', gap: '12px', marginBottom: '24px' }}>
        {[
          { label: 'Active Correlations', value: metrics.correlations_active, color: '#3b82f6', icon: GitFork },
          { label: 'Confirmed Hypotheses', value: metrics.correlations_confirmed, color: '#10b981', icon: CheckCircle2 },
          { label: 'Attack Paths', value: metrics.attack_paths_total, color: '#f59e0b', icon: ShieldAlert },
          { label: 'Validated Paths', value: metrics.attack_paths_validated, color: '#8b5cf6', icon: ShieldCheck },
          { label: 'Controls Tracked', value: metrics.security_controls_tracked, color: '#06b6d4', icon: Shield },
          { label: 'Signal Conflicts', value: metrics.signal_conflicts_total, color: '#ef4444', icon: AlertTriangle },
        ].map((m, idx) => {
          const Icon = m.icon;
          return (
            <div
              key={idx}
              style={{
                background: '#131b2e',
                border: '1px solid rgba(255, 255, 255, 0.06)',
                borderRadius: '8px',
                padding: '12px 16px',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                <span style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.5px' }}>{m.label}</span>
                <Icon size={14} style={{ color: m.color }} />
              </div>
              <div style={{ fontSize: '20px', fontWeight: 700, color: '#f8fafc' }}>{m.value}</div>
            </div>
          );
        })}
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', borderBottom: '1px solid rgba(255, 255, 255, 0.1)', marginBottom: '20px', gap: '8px' }}>
        {[
          { id: 'correlations', label: 'Correlation Hypotheses', count: correlations.length },
          { id: 'attack_paths', label: 'Attack-Path Synthesis', count: attackPaths.length },
          { id: 'entity_resolution', label: 'Multi-Signal Entity Resolution' },
          { id: 'conflicts', label: 'Signal Contradictions', count: signalConflicts.length },
        ].map(tab => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            style={{
              background: 'none',
              border: 'none',
              borderBottom: activeTab === tab.id ? '2px solid #3b82f6' : '2px solid transparent',
              color: activeTab === tab.id ? '#60a5fa' : '#94a3b8',
              padding: '10px 16px',
              fontWeight: 600,
              fontSize: '13px',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
            }}
          >
            {tab.label}
            {tab.count !== undefined && (
              <span
                style={{
                  background: activeTab === tab.id ? 'rgba(59, 130, 246, 0.2)' : 'rgba(255, 255, 255, 0.08)',
                  padding: '1px 6px',
                  borderRadius: '10px',
                  fontSize: '10px',
                }}
              >
                {tab.count}
              </span>
            )}
          </button>
        ))}
      </div>

      {/* TAB 1: CORRELATIONS EXPLORER */}
      {activeTab === 'correlations' && (
        <div style={{ display: 'grid', gridTemplateColumns: selectedCorrelation ? '1fr 400px' : '1fr', gap: '20px' }}>
          <div>
            <div style={{ background: '#131b2e', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '8px', overflow: 'hidden' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
                <thead>
                  <tr style={{ background: 'rgba(255, 255, 255, 0.03)', borderBottom: '1px solid rgba(255, 255, 255, 0.08)', color: '#94a3b8' }}>
                    <th style={{ padding: '12px 16px' }}>Correlation ID</th>
                    <th style={{ padding: '12px 16px' }}>Type</th>
                    <th style={{ padding: '12px 16px' }}>Hypothesis Reason</th>
                    <th style={{ padding: '12px 16px' }}>Confidence</th>
                    <th style={{ padding: '12px 16px' }}>Status</th>
                    <th style={{ padding: '12px 16px', textAlign: 'right' }}>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {correlations.map(c => (
                    <tr
                      key={c.id}
                      onClick={() => setSelectedCorrelation(c)}
                      style={{
                        borderBottom: '1px solid rgba(255, 255, 255, 0.04)',
                        cursor: 'pointer',
                        background: selectedCorrelation?.id === c.id ? 'rgba(59, 130, 246, 0.08)' : 'transparent',
                      }}
                    >
                      <td style={{ padding: '12px 16px', fontFamily: 'monospace', color: '#60a5fa' }}>{c.correlation_id}</td>
                      <td style={{ padding: '12px 16px' }}>
                        <Badge variant="purple">{c.correlation_type}</Badge>
                      </td>
                      <td style={{ padding: '12px 16px', color: '#f1f5f9', maxWidth: '350px' }}>
                        <div style={{ whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{c.reason}</div>
                        <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px' }}>{c.rule_id}</div>
                      </td>
                      <td style={{ padding: '12px 16px' }}>
                        <Badge variant={c.confidence === 'VERY_HIGH' || c.confidence === 'HIGH' ? 'success' : 'warning'}>
                          {c.confidence} ({(c.confidence_score * 100).toFixed(0)}%)
                        </Badge>
                      </td>
                      <td style={{ padding: '12px 16px' }}>
                        <Badge variant={c.status === 'CONFIRMED' ? 'success' : (c.status === 'REJECTED' ? 'error' : 'neutral')}>
                          {c.status}
                        </Badge>
                      </td>
                      <td style={{ padding: '12px 16px', textAlign: 'right' }}>
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            setFeedbackDialogItem(c);
                          }}
                          style={{
                            background: 'rgba(255, 255, 255, 0.06)',
                            border: '1px solid rgba(255, 255, 255, 0.1)',
                            borderRadius: '4px',
                            color: '#cbd5e1',
                            padding: '4px 8px',
                            fontSize: '11px',
                            cursor: 'pointer',
                          }}
                        >
                          Feedback
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Explanation Drawer */}
          {selectedCorrelation && (
            <div style={{ background: '#131b2e', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '8px', padding: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px', borderBottom: '1px solid rgba(255, 255, 255, 0.08)', paddingBottom: '10px' }}>
                <h3 style={{ margin: 0, fontSize: '15px', color: '#60a5fa' }}>Hypothesis Explanation</h3>
                <button
                  onClick={() => setSelectedCorrelation(null)}
                  style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer', fontSize: '16px' }}
                >
                  &times;
                </button>
              </div>

              <div style={{ marginBottom: '12px' }}>
                <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase' }}>Causal Hypothesis</div>
                <div style={{ fontSize: '13px', color: '#f8fafc', marginTop: '4px', lineHeight: 1.4 }}>{selectedCorrelation.reason}</div>
              </div>

              <div style={{ marginBottom: '12px' }}>
                <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase' }}>Confidence Calculus</div>
                <div style={{ fontSize: '12px', color: '#cbd5e1', marginTop: '4px', background: 'rgba(0,0,0,0.2)', padding: '8px', borderRadius: '4px' }}>
                  {selectedCorrelation.explanation?.confidence_breakdown || 'Deterministic rule confidence calculation'}
                </div>
              </div>

              <div style={{ marginBottom: '16px' }}>
                <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase', marginBottom: '8px' }}>Contributing Empirical Signals ({selectedCorrelation.sources.length})</div>
                {selectedCorrelation.sources.map((src, i) => (
                  <div key={i} style={{ background: 'rgba(255,255,255,0.03)', padding: '6px 8px', borderRadius: '4px', marginBottom: '4px', fontSize: '12px', display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: '#93c5fd' }}>{src.signal_type}</span>
                    <span style={{ color: '#94a3b8', fontFamily: 'monospace' }}>{src.source_id}</span>
                  </div>
                ))}
              </div>

              {selectedCorrelation.contradictions?.length > 0 && (
                <div style={{ marginBottom: '16px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', padding: '10px', borderRadius: '6px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: '#ef4444', fontSize: '12px', fontWeight: 600 }}>
                    <AlertTriangle size={14} /> Contradictory Observations Present
                  </div>
                  {selectedCorrelation.contradictions.map((c, i) => (
                    <div key={i} style={{ fontSize: '11px', color: '#fca5a5', marginTop: '4px' }}>
                      • {c.property}: {c.reason}
                    </div>
                  ))}
                </div>
              )}

              <button
                onClick={() => setFeedbackDialogItem(selectedCorrelation)}
                style={{
                  width: '100%',
                  background: '#2563eb',
                  border: 'none',
                  borderRadius: '6px',
                  color: '#fff',
                  padding: '8px 12px',
                  fontWeight: 600,
                  fontSize: '12px',
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: '6px',
                }}
              >
                <ThumbsUp size={14} /> Review & Adjust Hypothesis
              </button>
            </div>
          )}
        </div>
      )}

      {/* TAB 2: ATTACK PATHS */}
      {activeTab === 'attack_paths' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {attackPaths.map(p => (
            <div
              key={p.id}
              style={{
                background: '#131b2e',
                border: '1px solid rgba(255, 255, 255, 0.08)',
                borderRadius: '8px',
                padding: '20px',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '16px' }}>
                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <Badge variant={p.severity === 'CRITICAL' ? 'error' : 'warning'}>{p.severity}</Badge>
                    <Badge variant={p.status === 'VALIDATED' ? 'success' : 'info'}>{p.status}</Badge>
                    <span style={{ fontFamily: 'monospace', color: '#64748b', fontSize: '12px' }}>{p.fingerprint}</span>
                  </div>
                  <h3 style={{ fontSize: '16px', fontWeight: 700, margin: '8px 0 4px 0', color: '#f8fafc' }}>{p.title}</h3>
                  <div style={{ color: '#94a3b8', fontSize: '13px' }}>
                    <strong>Target Impact:</strong> {p.target_impact}
                  </div>
                </div>
                <div style={{ textAlign: 'right' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>Risk Score</div>
                  <div style={{ fontSize: '22px', fontWeight: 700, color: '#f59e0b' }}>{p.risk_score}</div>
                </div>
              </div>

              {/* Path Graph Traversal Hops */}
              <div style={{ marginBottom: '20px', background: 'rgba(0, 0, 0, 0.25)', padding: '14px', borderRadius: '6px' }}>
                <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase', marginBottom: '10px' }}>
                  Synthesized Traversal Hops
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                  {p.nodes.map((node, i) => (
                    <React.Fragment key={i}>
                      <div
                        style={{
                          background: 'rgba(255, 255, 255, 0.05)',
                          border: '1px solid rgba(255, 255, 255, 0.1)',
                          borderRadius: '6px',
                          padding: '6px 12px',
                          fontSize: '12px',
                        }}
                      >
                        <div style={{ fontSize: '10px', color: '#60a5fa' }}>{node.type}</div>
                        <div style={{ color: '#f1f5f9', fontWeight: 500 }}>{node.label}</div>
                      </div>
                      {i < p.nodes.length - 1 && <ArrowRight size={14} style={{ color: '#64748b' }} />}
                    </React.Fragment>
                  ))}
                </div>
              </div>

              {/* Security Controls & Validation History */}
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
                <div>
                  <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase', marginBottom: '8px' }}>
                    Evaluated Security Controls
                  </div>
                  {p.conditions.map((cond, i) => {
                    const effColor = cond.effectiveness === 'EFFECTIVE' ? 'success' : (cond.effectiveness === 'INEFFECTIVE' ? 'error' : 'warning');
                    return (
                      <div key={i} style={{ background: 'rgba(255, 255, 255, 0.02)', border: '1px solid rgba(255, 255, 255, 0.05)', padding: '8px 12px', borderRadius: '6px', marginBottom: '6px' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                          <span style={{ fontSize: '12px', fontWeight: 600, color: '#e2e8f0' }}>{cond.control}</span>
                          <Badge variant={effColor}>{cond.effectiveness}</Badge>
                        </div>
                        <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '2px' }}>{cond.reason}</div>
                      </div>
                    );
                  })}
                </div>

                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                    <span style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase' }}>Controlled Validation Bridge</span>
                    <button
                      onClick={() => alert(`Validation workload dispatched for ${p.fingerprint}`)}
                      style={{
                        background: 'rgba(16, 185, 129, 0.15)',
                        border: '1px solid rgba(16, 185, 129, 0.3)',
                        borderRadius: '4px',
                        color: '#10b981',
                        padding: '3px 8px',
                        fontSize: '11px',
                        cursor: 'pointer',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '4px',
                      }}
                    >
                      <Play size={12} /> Schedule Non-Intrusive Validation
                    </button>
                  </div>
                  {p.validations.map((v, i) => (
                    <div key={i} style={{ background: 'rgba(255, 255, 255, 0.02)', border: '1px solid rgba(255, 255, 255, 0.05)', padding: '8px 12px', borderRadius: '6px', marginBottom: '6px' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <Badge variant={v.status === 'COMPLETED' ? 'success' : 'info'}>{v.status}</Badge>
                        <span style={{ fontSize: '11px', color: '#64748b' }}>{v.date}</span>
                      </div>
                      <div style={{ fontSize: '12px', color: '#cbd5e1', marginTop: '4px' }}>{v.summary}</div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* TAB 3: MULTI-SIGNAL ENTITY RESOLUTION */}
      {activeTab === 'entity_resolution' && (
        <div style={{ background: '#131b2e', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '8px', padding: '24px' }}>
          <h3 style={{ margin: '0 0 8px 0', fontSize: '16px', color: '#f8fafc' }}>Multi-Signal Entity Resolution Playground</h3>
          <p style={{ color: '#94a3b8', fontSize: '13px', margin: '0 0 20px 0' }}>
            Deterministically resolves whether two targets represent identical entities, shared infrastructure, or independent tenants across network, TLS, and HTTP hash observations.
          </p>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px', marginBottom: '20px' }}>
            <div style={{ background: 'rgba(255, 255, 255, 0.02)', border: '1px solid rgba(255, 255, 255, 0.06)', padding: '16px', borderRadius: '6px' }}>
              <div style={{ fontSize: '13px', fontWeight: 600, color: '#60a5fa', marginBottom: '12px' }}>Target Entity A</div>
              <div style={{ marginBottom: '10px' }}>
                <label style={{ fontSize: '11px', color: '#94a3b8', display: 'block', marginBottom: '4px' }}>Hostname / Asset Target</label>
                <input
                  type="text"
                  value={entityHostA}
                  onChange={(e) => setEntityHostA(e.target.value)}
                  style={{ width: '100%', background: '#090d16', border: '1px solid rgba(255, 255, 255, 0.1)', borderRadius: '4px', padding: '6px 10px', color: '#fff', fontSize: '12px' }}
                />
              </div>
              <div style={{ marginBottom: '10px' }}>
                <label style={{ fontSize: '11px', color: '#94a3b8', display: 'block', marginBottom: '4px' }}>IP Address</label>
                <input
                  type="text"
                  value={entityIpA}
                  onChange={(e) => setEntityIpA(e.target.value)}
                  style={{ width: '100%', background: '#090d16', border: '1px solid rgba(255, 255, 255, 0.1)', borderRadius: '4px', padding: '6px 10px', color: '#fff', fontSize: '12px' }}
                />
              </div>
              <div>
                <label style={{ fontSize: '11px', color: '#94a3b8', display: 'block', marginBottom: '4px' }}>Favicon / Structural Hash</label>
                <input
                  type="text"
                  value={entityHashA}
                  onChange={(e) => setEntityHashA(e.target.value)}
                  style={{ width: '100%', background: '#090d16', border: '1px solid rgba(255, 255, 255, 0.1)', borderRadius: '4px', padding: '6px 10px', color: '#fff', fontSize: '12px' }}
                />
              </div>
            </div>

            <div style={{ background: 'rgba(255, 255, 255, 0.02)', border: '1px solid rgba(255, 255, 255, 0.06)', padding: '16px', borderRadius: '6px' }}>
              <div style={{ fontSize: '13px', fontWeight: 600, color: '#c084fc', marginBottom: '12px' }}>Target Entity B</div>
              <div style={{ marginBottom: '10px' }}>
                <label style={{ fontSize: '11px', color: '#94a3b8', display: 'block', marginBottom: '4px' }}>Hostname / Asset Target</label>
                <input
                  type="text"
                  value={entityHostB}
                  onChange={(e) => setEntityHostB(e.target.value)}
                  style={{ width: '100%', background: '#090d16', border: '1px solid rgba(255, 255, 255, 0.1)', borderRadius: '4px', padding: '6px 10px', color: '#fff', fontSize: '12px' }}
                />
              </div>
              <div style={{ marginBottom: '10px' }}>
                <label style={{ fontSize: '11px', color: '#94a3b8', display: 'block', marginBottom: '4px' }}>IP Address</label>
                <input
                  type="text"
                  value={entityIpB}
                  onChange={(e) => setEntityIpB(e.target.value)}
                  style={{ width: '100%', background: '#090d16', border: '1px solid rgba(255, 255, 255, 0.1)', borderRadius: '4px', padding: '6px 10px', color: '#fff', fontSize: '12px' }}
                />
              </div>
              <div>
                <label style={{ fontSize: '11px', color: '#94a3b8', display: 'block', marginBottom: '4px' }}>Favicon / Structural Hash</label>
                <input
                  type="text"
                  value={entityHashB}
                  onChange={(e) => setEntityHashB(e.target.value)}
                  style={{ width: '100%', background: '#090d16', border: '1px solid rgba(255, 255, 255, 0.1)', borderRadius: '4px', padding: '6px 10px', color: '#fff', fontSize: '12px' }}
                />
              </div>
            </div>
          </div>

          <button
            onClick={handleRunEntityResolution}
            style={{
              background: '#2563eb',
              border: 'none',
              borderRadius: '6px',
              color: '#fff',
              padding: '10px 18px',
              fontWeight: 600,
              fontSize: '13px',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
            }}
          >
            <Sparkles size={16} /> Execute Multi-Signal Resolution
          </button>

          {entityResolutionResult && (
            <div style={{ marginTop: '20px', background: 'rgba(59, 130, 246, 0.08)', border: '1px solid rgba(59, 130, 246, 0.2)', padding: '16px', borderRadius: '6px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <Badge variant={entityResolutionResult.verdict === 'IDENTICAL_ENTITY' ? 'success' : (entityResolutionResult.verdict === 'LINKED_RELATIONSHIP' ? 'info' : 'warning')}>
                    {entityResolutionResult.verdict}
                  </Badge>
                  <span style={{ fontSize: '12px', color: '#cbd5e1' }}>Relationship: <strong>{entityResolutionResult.relType}</strong></span>
                </div>
                <span style={{ fontSize: '12px', fontWeight: 600, color: '#60a5fa' }}>
                  Confidence: {entityResolutionResult.tier} ({(entityResolutionResult.score * 100).toFixed(0)}%)
                </span>
              </div>
              <div style={{ fontSize: '13px', color: '#f8fafc', marginTop: '6px' }}>{entityResolutionResult.reason}</div>
            </div>
          )}
        </div>
      )}

      {/* TAB 4: SIGNAL CONFLICTS */}
      {activeTab === 'conflicts' && (
        <div style={{ background: '#131b2e', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '8px', overflow: 'hidden' }}>
          <div style={{ padding: '16px', borderBottom: '1px solid rgba(255, 255, 255, 0.08)' }}>
            <h3 style={{ margin: 0, fontSize: '15px', color: '#f8fafc' }}>Empirical Contradictions Ledger</h3>
            <p style={{ margin: '4px 0 0 0', color: '#94a3b8', fontSize: '12px' }}>
              Preserves both conflicting perspectives with timestamped provenance rather than arbitrarily choosing a single claim.
            </p>
          </div>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
            <thead>
              <tr style={{ background: 'rgba(255, 255, 255, 0.03)', borderBottom: '1px solid rgba(255, 255, 255, 0.08)', color: '#94a3b8' }}>
                <th style={{ padding: '12px 16px' }}>Target Entity</th>
                <th style={{ padding: '12px 16px' }}>Property</th>
                <th style={{ padding: '12px 16px' }}>Observation A</th>
                <th style={{ padding: '12px 16px' }}>Observation B</th>
                <th style={{ padding: '12px 16px' }}>Resolution State</th>
              </tr>
            </thead>
            <tbody>
              {signalConflicts.map(c => (
                <tr key={c.id} style={{ borderBottom: '1px solid rgba(255, 255, 255, 0.04)' }}>
                  <td style={{ padding: '12px 16px', fontWeight: 600, color: '#f1f5f9' }}>{c.entity}</td>
                  <td style={{ padding: '12px 16px', color: '#c084fc' }}>{c.property}</td>
                  <td style={{ padding: '12px 16px', fontSize: '12px', color: '#94a3b8' }}>{c.source_a}</td>
                  <td style={{ padding: '12px 16px', fontSize: '12px', color: '#94a3b8' }}>{c.source_b}</td>
                  <td style={{ padding: '12px 16px' }}>
                    <Badge variant={c.state === 'RESOLVED_BY_TEST' ? 'success' : 'warning'}>{c.state}</Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* FEEDBACK MODAL DIALOG */}
      {feedbackDialogItem && (
        <div style={{ position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, background: 'rgba(0,0,0,0.7)', display: 'flex', justifyContent: 'center', alignItems: 'center', zIndex: 1000 }}>
          <div style={{ background: '#131b2e', border: '1px solid rgba(255, 255, 255, 0.15)', borderRadius: '8px', padding: '24px', width: '450px', color: '#e2e8f0' }}>
            <h3 style={{ margin: '0 0 12px 0', fontSize: '16px', color: '#f8fafc' }}>Analyst Feedback on Hypothesis</h3>
            <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '16px' }}>
              Adjust ranking confidence for <strong>{feedbackDialogItem.correlation_id}</strong>
            </div>

            <div style={{ marginBottom: '12px' }}>
              <label style={{ fontSize: '11px', color: '#94a3b8', display: 'block', marginBottom: '6px' }}>Action</label>
              <select
                value={feedbackAction}
                onChange={(e) => setFeedbackAction(e.target.value)}
                style={{ width: '100%', background: '#090d16', border: '1px solid rgba(255, 255, 255, 0.1)', borderRadius: '4px', padding: '6px 10px', color: '#fff', fontSize: '12px' }}
              >
                <option value="CONFIRM">CONFIRM (+0.10 confidence, mark validated)</option>
                <option value="REJECT">REJECT (-0.25 confidence, mark refuted)</option>
                <option value="DISMISS">DISMISS (mark inactive/suppressed)</option>
                <option value="FALSE_POSITIVE">FALSE_POSITIVE (-0.30 confidence)</option>
              </select>
            </div>

            <div style={{ marginBottom: '16px' }}>
              <label style={{ fontSize: '11px', color: '#94a3b8', display: 'block', marginBottom: '6px' }}>Justification Notes</label>
              <textarea
                value={feedbackReason}
                onChange={(e) => setFeedbackReason(e.target.value)}
                rows={3}
                placeholder="Observed verification evidence..."
                style={{ width: '100%', background: '#090d16', border: '1px solid rgba(255, 255, 255, 0.1)', borderRadius: '4px', padding: '6px 10px', color: '#fff', fontSize: '12px' }}
              />
            </div>

            {feedbackSuccess && (
              <div style={{ color: '#10b981', fontSize: '12px', marginBottom: '12px' }}>{feedbackSuccess}</div>
            )}

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px' }}>
              <button
                onClick={() => setFeedbackDialogItem(null)}
                style={{ background: 'none', border: '1px solid rgba(255, 255, 255, 0.1)', borderRadius: '4px', color: '#94a3b8', padding: '6px 12px', cursor: 'pointer', fontSize: '12px' }}
              >
                Cancel
              </button>
              <button
                onClick={handleApplyFeedback}
                style={{ background: '#2563eb', border: 'none', borderRadius: '4px', color: '#fff', padding: '6px 14px', cursor: 'pointer', fontSize: '12px', fontWeight: 600 }}
              >
                Save Feedback
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
