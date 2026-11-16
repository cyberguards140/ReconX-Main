import React, { useState } from 'react';
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  BarChart2,
  CheckCircle,
  Clock,
  Compass,
  Cpu,
  Database,
  ExternalLink,
  Eye,
  FileText,
  Filter,
  Layers,
  Lock,
  RefreshCw,
  RotateCcw,
  Scale,
  Search,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Sliders,
  Terminal,
  TrendingUp,
  XCircle,
  Zap,
} from 'lucide-react';

export default function BehavioralBaselineCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview'); // 'overview', 'baselines', 'differentials', 'anomalies', 'recommendations'
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedAnomaly, setSelectedAnomaly] = useState(null);
  const [categoryFilter, setCategoryFilter] = useState('ALL');
  const [isComparing, setIsComparing] = useState(false);
  const [isBootstrapping, setIsBootstrapping] = useState(false);

  // Engine status state
  const [status, setStatus] = useState({
    stageId: "HZN-331-BEHAVIORAL-ANOMALY",
    safetyInvariant: "HZN-331-ANOMALY-INTEGRITY",
    engineStatus: "OPERATIONAL",
    totalBaselines: 2,
    activeBaselines: 1,
    candidateBaselines: 1,
    totalObservations: 142,
    totalReports: 3,
    totalAnomalies: 4,
    totalRecommendations: 4,
    lastUpdated: new Date().toISOString(),
  });

  // Reference baselines state
  const [baselines, setBaselines] = useState([
    {
      baseline_id: "BASE-BOOTSTRAP-v1",
      target_id: "target_primary",
      version: "1.0.0",
      status: "ACTIVE",
      stability_score: 0.94,
      endpoint_count: 5,
      sample_count: 25,
      source_scan_ids: ["scan_init_01", "scan_init_02"],
      approved_by: "system.bootstrap",
      created_at: "2026-10-19T10:00:00Z",
    },
    {
      candidate_id: "BASE-CANDIDATE-v1.1",
      baseline_id: "BASE-CANDIDATE-v1.1",
      target_id: "target_primary",
      version: "1.1.0",
      status: "CANDIDATE",
      stability_score: 0.88,
      endpoint_count: 6,
      sample_count: 12,
      source_scan_ids: ["scan_run_03"],
      approved_by: null,
      created_at: "2026-10-19T13:30:00Z",
    },
  ]);

  // Detected anomalies state
  const [anomalies, setAnomalies] = useState([
    {
      anomaly_id: "ANOM-AUTH-001",
      category: "AUTHORIZATION_BEHAVIOR_CHANGE",
      target_id: "target_primary",
      method: "GET",
      normalized_path: "/api/v1/user/export",
      novelty_score: 0.95,
      anomaly_confidence: 0.90,
      security_relevance: 0.95,
      composite_priority: 0.88,
      context_match_quality: "EXACT",
      investigation_status: "UNDER_INVESTIGATION",
      deviation_description: "Access control boundary shift: status changed from 403 Forbidden to 200 OK under low-privilege context.",
      previous_behavior: { status_code: 403, response_size_bucket: "TINY" },
      current_behavior: { status_code: 200, response_size_bucket: "MEDIUM" },
      uncertainty_factors: ["Verify if endpoint was intentionally made public in recent deployment."],
      recommended_action: "Perform differential access verification on GET /api/v1/user/export across distinct user roles.",
    },
    {
      anomaly_id: "ANOM-HDR-002",
      category: "SECURITY_HEADER_CHANGE",
      target_id: "target_primary",
      method: "POST",
      normalized_path: "/api/v1/auth/login",
      novelty_score: 0.70,
      anomaly_confidence: 0.85,
      security_relevance: 0.75,
      composite_priority: 0.72,
      context_match_quality: "EXACT",
      investigation_status: "UNINVESTIGATED",
      deviation_description: "Security headers previously present are absent: Strict-Transport-Security, Content-Security-Policy.",
      previous_behavior: { present_headers: ["strict-transport-security", "content-security-policy", "x-frame-options"] },
      current_behavior: { missing_headers: ["strict-transport-security", "content-security-policy"] },
      uncertainty_factors: ["Headers may be conditionally stripped in staging environment or CDN bypass."],
      recommended_action: "Audit response headers on POST /api/v1/auth/login; check reverse proxy configuration.",
    },
    {
      anomaly_id: "ANOM-ADD-003",
      category: "ENDPOINT_ADDED",
      target_id: "target_primary",
      method: "GET",
      normalized_path: "/internal/metrics/debug",
      novelty_score: 0.90,
      anomaly_confidence: 0.85,
      security_relevance: 0.60,
      composite_priority: 0.69,
      context_match_quality: "EXACT",
      investigation_status: "UNINVESTIGATED",
      deviation_description: "Newly exposed endpoint path discovered: GET /internal/metrics/debug (status 200 OK).",
      previous_behavior: { observed: false },
      current_behavior: { observed: true, status_code: 200 },
      uncertainty_factors: ["New route may be an internal telemetry endpoint accidentally exposed."],
      recommended_action: "Confirm authorization scope and intended public exposure for newly discovered route.",
    },
    {
      anomaly_id: "ANOM-ERR-004",
      category: "ERROR_BEHAVIOR_CHANGE",
      target_id: "target_primary",
      method: "POST",
      normalized_path: "/api/v1/orders/checkout",
      novelty_score: 0.85,
      anomaly_confidence: 0.75,
      security_relevance: 0.85,
      composite_priority: 0.76,
      context_match_quality: "EXACT",
      investigation_status: "UNINVESTIGATED",
      deviation_description: "Unhandled internal error: status code shifted from 400 Bad Request to 500 Internal Server Error with stack trace.",
      previous_behavior: { status_code: 400 },
      current_behavior: { status_code: 500, error_details: "Traceback exposed in JSON payload" },
      uncertainty_factors: ["Inspect error body to verify internal database credentials are not exposed."],
      recommended_action: "Inspect error payload for sensitive stack traces, framework versions, or internal SQL strings.",
    },
  ]);

  // Cross-scan reports state
  const [reports, setReports] = useState([
    {
      report_id: "REP-COMPARE-001",
      target_id: "target_primary",
      baseline_id: "BASE-BOOTSTRAP-v1",
      current_scan_run_id: "scan_run_04",
      endpoints_matched: 5,
      endpoints_added: 1,
      endpoints_removed: 0,
      anomalies_detected_count: 4,
      generated_at: "2026-10-19T14:15:00Z",
    },
  ]);

  // Validation recommendations state
  const [recommendations, setRecommendations] = useState([
    {
      recommendation_id: "REC-001",
      anomaly_id: "ANOM-AUTH-001",
      action_type: "DIFFERENTIAL_AUTH_CHECK",
      priority: "CRITICAL",
      is_safe_read_only: true,
      target_endpoint: "/api/v1/user/export",
      method: "GET",
      description: "Perform differential access verification on GET /api/v1/user/export across distinct user roles (admin, member, unauthenticated).",
      expected_supporting: "Unauthenticated request returns 200 OK with sensitive tenant data.",
      expected_weakening: "Endpoint serves public non-sensitive content intentionally or redirects to login.",
    },
    {
      recommendation_id: "REC-002",
      anomaly_id: "ANOM-HDR-002",
      action_type: "AUDIT_SECURITY_HEADERS",
      priority: "MEDIUM",
      is_safe_read_only: true,
      target_endpoint: "/api/v1/auth/login",
      method: "POST",
      description: "Audit response headers on POST /api/v1/auth/login; missing: HSTS, CSP.",
      expected_supporting: "Response headers consistently omit HSTS and CSP across requests.",
      expected_weakening: "Headers are conditionally injected by an upstream reverse proxy or CDN in production.",
    },
    {
      recommendation_id: "REC-003",
      anomaly_id: "ANOM-ADD-003",
      action_type: "ENDPOINT_INVENTORY_VALIDATION",
      priority: "MEDIUM",
      is_safe_read_only: true,
      target_endpoint: "/internal/metrics/debug",
      method: "GET",
      description: "Confirm authorization scope and intended public exposure for newly discovered endpoint GET /internal/metrics/debug.",
      expected_supporting: "Endpoint is undocumented, exposes debug or internal runtime metrics without auth.",
      expected_weakening: "Endpoint is part of an officially planned feature release or protected by network gateway.",
    },
    {
      recommendation_id: "REC-004",
      anomaly_id: "ANOM-ERR-004",
      action_type: "ERROR_DISCLOSURE_AUDIT",
      priority: "HIGH",
      is_safe_read_only: true,
      target_endpoint: "/api/v1/orders/checkout",
      method: "POST",
      description: "Inspect error payload on POST /api/v1/orders/checkout for sensitive stack traces or SQL details.",
      expected_supporting: "Error body contains framework stack trace or unmasked exception details.",
      expected_weakening: "Error body conforms to a generic sanitized RFC 7807 Problem Details schema.",
    },
  ]);

  // Handlers
  const handleBootstrap = () => {
    setIsBootstrapping(true);
    setTimeout(() => {
      setIsBootstrapping(false);
      setStatus(prev => ({ ...prev, activeBaselines: prev.activeBaselines + 1, totalBaselines: prev.totalBaselines + 1 }));
    }, 600);
  };

  const handlePromote = (candidateId) => {
    setBaselines(prev =>
      prev.map(b => (b.baseline_id === candidateId ? { ...b, status: 'ACTIVE', approved_by: 'operator.local' } : b))
    );
  };

  const handleUpdateStatus = (anomalyId, newStatus) => {
    setAnomalies(prev =>
      prev.map(a => (a.anomaly_id === anomalyId ? { ...a, investigation_status: newStatus } : a))
    );
    if (selectedAnomaly && selectedAnomaly.anomaly_id === anomalyId) {
      setSelectedAnomaly(prev => ({ ...prev, investigation_status: newStatus }));
    }
  };

  const filteredAnomalies = anomalies.filter(a => {
    const matchesCategory = categoryFilter === 'ALL' || a.category === categoryFilter;
    const matchesSearch =
      a.normalized_path.toLowerCase().includes(searchQuery.toLowerCase()) ||
      a.anomaly_id.toLowerCase().includes(searchQuery.toLowerCase()) ||
      a.deviation_description.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesCategory && matchesSearch;
  });

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', backgroundColor: '#0f172a', color: '#f8fafc', overflow: 'hidden' }}>
      {/* Top Cockpit Header */}
      <div style={{ padding: '16px 24px', borderBottom: '1px solid #1e293b', backgroundColor: '#131e33', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          <div style={{ width: 42, height: 42, borderRadius: 10, backgroundColor: 'rgba(56, 189, 248, 0.15)', border: '1px solid rgba(56, 189, 248, 0.3)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <Activity size={24} style={{ color: '#38bdf8' }} />
          </div>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <h1 style={{ margin: 0, fontSize: '1.25rem', fontWeight: 700, letterSpacing: '-0.025em' }}>Cross-Scan Behavioral Baseline & Anomaly Engine</h1>
              <span style={{ fontSize: '0.75rem', padding: '2px 8px', borderRadius: 4, backgroundColor: '#1e293b', border: '1px solid #334155', color: '#94a3b8', fontFamily: 'monospace' }}>
                {status.stageId}
              </span>
              <span style={{ fontSize: '0.75rem', padding: '2px 8px', borderRadius: 4, backgroundColor: 'rgba(16, 185, 129, 0.15)', border: '1px solid rgba(16, 185, 129, 0.3)', color: '#34d399', fontWeight: 600 }}>
                {status.safetyInvariant}
              </span>
            </div>
            <p style={{ margin: '4px 0 0 0', fontSize: '0.85rem', color: '#94a3b8' }}>
              Context-aware behavioral profiling, deterministic response fingerprinting, and non-intrusive validation recommendations
            </p>
          </div>
        </div>

        <div style={{ display: 'flex', gap: '10px' }}>
          <button
            onClick={handleBootstrap}
            disabled={isBootstrapping}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '8px 14px',
              borderRadius: 6,
              backgroundColor: '#1e293b',
              border: '1px solid #334155',
              color: '#cbd5e1',
              fontSize: '0.82rem',
              fontWeight: 500,
              cursor: 'pointer',
            }}
          >
            <RefreshCw size={14} className={isBootstrapping ? 'spin' : ''} />
            {isBootstrapping ? 'Bootstrapping...' : 'Bootstrap Baseline'}
          </button>
          <button
            onClick={() => setActiveTab('differentials')}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '8px 14px',
              borderRadius: 6,
              backgroundColor: '#0284c7',
              border: '1px solid #38bdf8',
              color: '#ffffff',
              fontSize: '0.82rem',
              fontWeight: 600,
              cursor: 'pointer',
            }}
          >
            <Compass size={14} />
            Run Differential
          </button>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div style={{ display: 'flex', borderBottom: '1px solid #1e293b', backgroundColor: '#0f172a', padding: '0 24px' }}>
        {[
          { id: 'overview', label: 'Overview & Telemetry', icon: BarChart2 },
          { id: 'baselines', label: 'Reference Baselines', icon: Layers, count: baselines.length },
          { id: 'differentials', label: 'Cross-Scan Differentials', icon: Sliders, count: reports.length },
          { id: 'anomalies', label: 'Detected Anomalies', icon: AlertTriangle, count: anomalies.length, alert: true },
          { id: 'recommendations', label: 'Validation Recommendations', icon: ShieldCheck, count: recommendations.length },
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
                padding: '12px 18px',
                backgroundColor: 'transparent',
                border: 'none',
                borderBottom: isActive ? '2px solid #38bdf8' : '2px solid transparent',
                color: isActive ? '#38bdf8' : '#94a3b8',
                fontSize: '0.875rem',
                fontWeight: isActive ? 600 : 500,
                cursor: 'pointer',
              }}
            >
              <Icon size={16} />
              {tab.label}
              {tab.count !== undefined && (
                <span
                  style={{
                    fontSize: '0.7rem',
                    padding: '1px 6px',
                    borderRadius: 10,
                    backgroundColor: tab.alert ? 'rgba(239, 68, 68, 0.2)' : '#1e293b',
                    color: tab.alert ? '#f87171' : '#cbd5e1',
                    border: tab.alert ? '1px solid rgba(239, 68, 68, 0.4)' : '1px solid #334155',
                  }}
                >
                  {tab.count}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* Main Tab Content Area */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '24px' }}>
        {/* TAB 1: OVERVIEW */}
        {activeTab === 'overview' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
            {/* KPI Cards */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px' }}>
              <div style={{ backgroundColor: '#1e293b', borderRadius: 8, padding: '16px', border: '1px solid #334155' }}>
                <div style={{ fontSize: '0.75rem', color: '#94a3b8', fontWeight: 600, textTransform: 'uppercase' }}>Active Reference Baselines</div>
                <div style={{ fontSize: '1.75rem', fontWeight: 700, color: '#f8fafc', marginTop: '6px' }}>{status.activeBaselines}</div>
                <div style={{ fontSize: '0.8rem', color: '#38bdf8', marginTop: '4px' }}>{status.totalBaselines} total registered profiles</div>
              </div>

              <div style={{ backgroundColor: '#1e293b', borderRadius: 8, padding: '16px', border: '1px solid #334155' }}>
                <div style={{ fontSize: '0.75rem', color: '#94a3b8', fontWeight: 600, textTransform: 'uppercase' }}>Observations Ingested</div>
                <div style={{ fontSize: '1.75rem', fontWeight: 700, color: '#f8fafc', marginTop: '6px' }}>{status.totalObservations}</div>
                <div style={{ fontSize: '0.8rem', color: '#34d399', marginTop: '4px' }}>100% cryptographic integrity verified</div>
              </div>

              <div style={{ backgroundColor: '#1e293b', borderRadius: 8, padding: '16px', border: '1px solid #334155' }}>
                <div style={{ fontSize: '0.75rem', color: '#94a3b8', fontWeight: 600, textTransform: 'uppercase' }}>Detected Behavioral Anomalies</div>
                <div style={{ fontSize: '1.75rem', fontWeight: 700, color: '#f87171', marginTop: '6px' }}>{status.totalAnomalies}</div>
                <div style={{ fontSize: '0.8rem', color: '#cbd5e1', marginTop: '4px' }}>Across {status.totalReports} differential reports</div>
              </div>

              <div style={{ backgroundColor: '#1e293b', borderRadius: 8, padding: '16px', border: '1px solid #334155' }}>
                <div style={{ fontSize: '0.75rem', color: '#94a3b8', fontWeight: 600, textTransform: 'uppercase' }}>Validation Directives</div>
                <div style={{ fontSize: '1.75rem', fontWeight: 700, color: '#fbbf24', marginTop: '6px' }}>{status.totalRecommendations}</div>
                <div style={{ fontSize: '0.8rem', color: '#94a3b8', marginTop: '4px' }}>All safe, non-intrusive actions</div>
              </div>
            </div>

            {/* Invariant & Governance Notice */}
            <div style={{ backgroundColor: 'rgba(30, 41, 59, 0.7)', borderRadius: 8, padding: '16px', border: '1px solid #334155', display: 'flex', gap: '14px', alignItems: 'flex-start' }}>
              <ShieldCheck size={24} style={{ color: '#10b981', flexShrink: 0, marginTop: '2px' }} />
              <div>
                <h3 style={{ margin: 0, fontSize: '0.95rem', fontWeight: 600, color: '#f8fafc' }}>
                  Safety Invariant HZN-331-ANOMALY-INTEGRITY Enforced
                </h3>
                <p style={{ margin: '6px 0 0 0', fontSize: '0.85rem', color: '#94a3b8', lineHeight: 1.5 }}>
                  An observed anomaly is a measured behavioral deviation, <strong>not automatically a confirmed vulnerability</strong>.
                  Horizon rigorously separates <em>novelty</em> (distance from baseline normal), <em>measurement confidence</em>, and <em>security relevance</em> from vulnerability severity.
                  Candidate baselines require offline evaluation and explicit human operator promotion (<code style={{ color: '#38bdf8' }}>approved_by</code>) to prevent baseline poisoning.
                </p>
              </div>
            </div>

            {/* Critical Anomalies Spotlight */}
            <div style={{ backgroundColor: '#1e293b', borderRadius: 8, padding: '20px', border: '1px solid #334155' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
                <h2 style={{ margin: 0, fontSize: '1rem', fontWeight: 600 }}>High-Relevance Anomalies Requiring Investigation</h2>
                <button
                  onClick={() => setActiveTab('anomalies')}
                  style={{ display: 'flex', alignItems: 'center', gap: '4px', background: 'none', border: 'none', color: '#38bdf8', fontSize: '0.85rem', cursor: 'pointer', fontWeight: 500 }}
                >
                  View all ({anomalies.length}) <ArrowRight size={14} />
                </button>
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {anomalies.slice(0, 3).map(a => (
                  <div
                    key={a.anomaly_id}
                    onClick={() => {
                      setSelectedAnomaly(a);
                      setActiveTab('anomalies');
                    }}
                    style={{
                      padding: '12px 16px',
                      backgroundColor: '#0f172a',
                      borderRadius: 6,
                      border: '1px solid #334155',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      cursor: 'pointer',
                      transition: 'border-color 0.15s ease',
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                      <span style={{ fontSize: '0.75rem', fontWeight: 700, padding: '3px 8px', borderRadius: 4, backgroundColor: 'rgba(239, 68, 68, 0.15)', color: '#f87171', border: '1px solid rgba(239, 68, 68, 0.3)' }}>
                        {a.category}
                      </span>
                      <div>
                        <div style={{ fontSize: '0.875rem', fontWeight: 600, color: '#f8fafc' }}>
                          <span style={{ color: '#38bdf8' }}>{a.method}</span> {a.normalized_path}
                        </div>
                        <div style={{ fontSize: '0.8rem', color: '#94a3b8', marginTop: '2px' }}>{a.deviation_description}</div>
                      </div>
                    </div>

                    <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                      <div style={{ textAlign: 'right' }}>
                        <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Security Relevance</div>
                        <div style={{ fontSize: '0.9rem', fontWeight: 700, color: '#f87171' }}>{(a.security_relevance * 100).toFixed(0)}%</div>
                      </div>
                      <span style={{ fontSize: '0.75rem', padding: '3px 8px', borderRadius: 4, backgroundColor: '#1e293b', border: '1px solid #334155', color: '#cbd5e1' }}>
                        {a.investigation_status}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* TAB 2: BASELINES */}
        {activeTab === 'baselines' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <h2 style={{ margin: 0, fontSize: '1.1rem', fontWeight: 600 }}>Behavioral Baselines & Poisoning Safeguards</h2>
              <span style={{ fontSize: '0.85rem', color: '#94a3b8' }}>
                Candidate baselines remain isolated until approved by authorized analyst
              </span>
            </div>

            <div style={{ backgroundColor: '#1e293b', borderRadius: 8, border: '1px solid #334155', overflow: 'hidden' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.85rem' }}>
                <thead>
                  <tr style={{ borderBottom: '1px solid #334155', backgroundColor: '#131e33', color: '#94a3b8' }}>
                    <th style={{ padding: '12px 16px', fontWeight: 600 }}>Baseline ID</th>
                    <th style={{ padding: '12px 16px', fontWeight: 600 }}>Target</th>
                    <th style={{ padding: '12px 16px', fontWeight: 600 }}>Version</th>
                    <th style={{ padding: '12px 16px', fontWeight: 600 }}>Status</th>
                    <th style={{ padding: '12px 16px', fontWeight: 600 }}>Stability</th>
                    <th style={{ padding: '12px 16px', fontWeight: 600 }}>Endpoints</th>
                    <th style={{ padding: '12px 16px', fontWeight: 600 }}>Approved By</th>
                    <th style={{ padding: '12px 16px', fontWeight: 600, textAlign: 'right' }}>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {baselines.map(b => (
                    <tr key={b.baseline_id} style={{ borderBottom: '1px solid #334155' }}>
                      <td style={{ padding: '12px 16px', fontFamily: 'monospace', color: '#fbbf24', fontWeight: 600 }}>{b.baseline_id}</td>
                      <td style={{ padding: '12px 16px', color: '#cbd5e1' }}>{b.target_id}</td>
                      <td style={{ padding: '12px 16px', color: '#38bdf8' }}>{b.version}</td>
                      <td style={{ padding: '12px 16px' }}>
                        <span
                          style={{
                            fontSize: '0.75rem',
                            padding: '2px 8px',
                            borderRadius: 4,
                            fontWeight: 600,
                            backgroundColor: b.status === 'ACTIVE' ? 'rgba(16, 185, 129, 0.15)' : 'rgba(234, 179, 8, 0.15)',
                            color: b.status === 'ACTIVE' ? '#34d399' : '#facc15',
                            border: b.status === 'ACTIVE' ? '1px solid rgba(16, 185, 129, 0.3)' : '1px solid rgba(234, 179, 8, 0.3)',
                          }}
                        >
                          {b.status}
                        </span>
                      </td>
                      <td style={{ padding: '12px 16px', color: '#f8fafc' }}>{(b.stability_score * 100).toFixed(0)}%</td>
                      <td style={{ padding: '12px 16px', color: '#cbd5e1' }}>{b.endpoint_count}</td>
                      <td style={{ padding: '12px 16px', color: '#94a3b8' }}>{b.approved_by || 'Awaiting Approval'}</td>
                      <td style={{ padding: '12px 16px', textAlign: 'right' }}>
                        {b.status === 'CANDIDATE' ? (
                          <button
                            onClick={() => handlePromote(b.baseline_id)}
                            style={{
                              padding: '4px 10px',
                              borderRadius: 4,
                              backgroundColor: '#0284c7',
                              border: '1px solid #38bdf8',
                              color: '#fff',
                              fontSize: '0.75rem',
                              fontWeight: 600,
                              cursor: 'pointer',
                            }}
                          >
                            Promote to Active
                          </button>
                        ) : (
                          <span style={{ fontSize: '0.75rem', color: '#34d399' }}>Active In-Use</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* TAB 3: DIFFERENTIALS */}
        {activeTab === 'differentials' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <h2 style={{ margin: 0, fontSize: '1.1rem', fontWeight: 600 }}>Cross-Scan Differential Reports</h2>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {reports.map(r => (
                <div key={r.report_id} style={{ backgroundColor: '#1e293b', borderRadius: 8, padding: '18px', border: '1px solid #334155' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                      <span style={{ fontFamily: 'monospace', fontWeight: 700, color: '#38bdf8' }}>{r.report_id}</span>
                      <span style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Target: {r.target_id}</span>
                      <span style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Scan: {r.current_scan_run_id}</span>
                    </div>
                    <span style={{ fontSize: '0.8rem', color: '#94a3b8' }}>{new Date(r.generated_at).toLocaleString()}</span>
                  </div>

                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '12px', marginTop: '14px', paddingTop: '14px', borderTop: '1px solid #334155' }}>
                    <div>
                      <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Endpoints Matched</div>
                      <div style={{ fontSize: '1.25rem', fontWeight: 600, color: '#34d399' }}>{r.endpoints_matched}</div>
                    </div>
                    <div>
                      <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Endpoints Added</div>
                      <div style={{ fontSize: '1.25rem', fontWeight: 600, color: '#38bdf8' }}>{r.endpoints_added}</div>
                    </div>
                    <div>
                      <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Endpoints Removed</div>
                      <div style={{ fontSize: '1.25rem', fontWeight: 600, color: '#cbd5e1' }}>{r.endpoints_removed}</div>
                    </div>
                    <div>
                      <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Anomalies Flagged</div>
                      <div style={{ fontSize: '1.25rem', fontWeight: 600, color: '#f87171' }}>{r.anomalies_detected_count}</div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* TAB 4: ANOMALIES */}
        {activeTab === 'anomalies' && (
          <div style={{ display: 'flex', gap: '20px', height: '100%' }}>
            {/* Left list */}
            <div style={{ flex: selectedAnomaly ? '1 1 55%' : '1 1 100%', display: 'flex', flexDirection: 'column', gap: '14px' }}>
              <div style={{ display: 'flex', gap: '10px' }}>
                <div style={{ flex: 1, position: 'relative' }}>
                  <Search size={16} style={{ position: 'absolute', left: 12, top: 10, color: '#64748b' }} />
                  <input
                    type="text"
                    placeholder="Search by path, anomaly ID, or description..."
                    value={searchQuery}
                    onChange={e => setSearchQuery(e.target.value)}
                    style={{
                      width: '100%',
                      padding: '8px 12px 8px 36px',
                      backgroundColor: '#1e293b',
                      border: '1px solid #334155',
                      borderRadius: 6,
                      color: '#f8fafc',
                      fontSize: '0.85rem',
                      outline: 'none',
                    }}
                  />
                </div>

                <select
                  value={categoryFilter}
                  onChange={e => setCategoryFilter(e.target.value)}
                  style={{
                    padding: '8px 12px',
                    backgroundColor: '#1e293b',
                    border: '1px solid #334155',
                    borderRadius: 6,
                    color: '#f8fafc',
                    fontSize: '0.85rem',
                    outline: 'none',
                  }}
                >
                  <option value="ALL">All Categories</option>
                  <option value="AUTHORIZATION_BEHAVIOR_CHANGE">AUTHORIZATION_BEHAVIOR_CHANGE</option>
                  <option value="AUTHENTICATION_BEHAVIOR_CHANGE">AUTHENTICATION_BEHAVIOR_CHANGE</option>
                  <option value="SECURITY_HEADER_CHANGE">SECURITY_HEADER_CHANGE</option>
                  <option value="ENDPOINT_ADDED">ENDPOINT_ADDED</option>
                  <option value="ERROR_BEHAVIOR_CHANGE">ERROR_BEHAVIOR_CHANGE</option>
                </select>
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', overflowY: 'auto' }}>
                {filteredAnomalies.map(a => {
                  const isSelected = selectedAnomaly && selectedAnomaly.anomaly_id === a.anomaly_id;
                  return (
                    <div
                      key={a.anomaly_id}
                      onClick={() => setSelectedAnomaly(a)}
                      style={{
                        padding: '14px',
                        backgroundColor: isSelected ? '#1e293b' : '#131e33',
                        borderRadius: 8,
                        border: isSelected ? '1px solid #38bdf8' : '1px solid #1e293b',
                        cursor: 'pointer',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: '8px',
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                          <span style={{ fontSize: '0.7rem', padding: '2px 6px', borderRadius: 4, backgroundColor: 'rgba(239, 68, 68, 0.15)', color: '#f87171', border: '1px solid rgba(239, 68, 68, 0.3)', fontWeight: 600 }}>
                            {a.category}
                          </span>
                          <span style={{ fontFamily: 'monospace', fontSize: '0.8rem', color: '#fbbf24' }}>{a.anomaly_id}</span>
                        </div>
                        <div style={{ display: 'flex', gap: '6px' }}>
                          <span style={{ fontSize: '0.75rem', color: '#f87171', fontWeight: 700 }}>
                            Rel: {(a.security_relevance * 100).toFixed(0)}%
                          </span>
                        </div>
                      </div>

                      <div style={{ fontSize: '0.9rem', fontWeight: 600, color: '#f8fafc' }}>
                        <span style={{ color: '#38bdf8' }}>{a.method}</span> {a.normalized_path}
                      </div>

                      <div style={{ fontSize: '0.8rem', color: '#94a3b8' }}>{a.deviation_description}</div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Right details panel */}
            {selectedAnomaly && (
              <div style={{ flex: '1 1 45%', backgroundColor: '#1e293b', borderRadius: 8, padding: '20px', border: '1px solid #334155', display: 'flex', flexDirection: 'column', gap: '16px', overflowY: 'auto' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <h3 style={{ margin: 0, fontSize: '1rem', fontWeight: 600, color: '#f8fafc' }}>Anomaly Deep Dive</h3>
                  <button
                    onClick={() => setSelectedAnomaly(null)}
                    style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer', fontSize: '1.1rem' }}
                  >
                    ✕
                  </button>
                </div>

                <div style={{ padding: '12px', borderRadius: 6, backgroundColor: '#0f172a', border: '1px solid #334155' }}>
                  <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Endpoint & Context</div>
                  <div style={{ fontSize: '1rem', fontWeight: 700, color: '#38bdf8', marginTop: '2px' }}>
                    {selectedAnomaly.method} {selectedAnomaly.normalized_path}
                  </div>
                  <div style={{ fontSize: '0.75rem', color: '#cbd5e1', marginTop: '4px' }}>
                    Match Quality: <span style={{ color: '#34d399' }}>{selectedAnomaly.context_match_quality}</span> | Target: {selectedAnomaly.target_id}
                  </div>
                </div>

                {/* Triple Score Bar */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '10px' }}>
                  <div style={{ padding: '10px', borderRadius: 6, backgroundColor: '#0f172a', textAlign: 'center' }}>
                    <div style={{ fontSize: '0.7rem', color: '#94a3b8' }}>Novelty</div>
                    <div style={{ fontSize: '1.2rem', fontWeight: 700, color: '#38bdf8' }}>{(selectedAnomaly.novelty_score * 100).toFixed(0)}%</div>
                  </div>
                  <div style={{ padding: '10px', borderRadius: 6, backgroundColor: '#0f172a', textAlign: 'center' }}>
                    <div style={{ fontSize: '0.7rem', color: '#94a3b8' }}>Confidence</div>
                    <div style={{ fontSize: '1.2rem', fontWeight: 700, color: '#34d399' }}>{(selectedAnomaly.anomaly_confidence * 100).toFixed(0)}%</div>
                  </div>
                  <div style={{ padding: '10px', borderRadius: 6, backgroundColor: '#0f172a', textAlign: 'center' }}>
                    <div style={{ fontSize: '0.7rem', color: '#94a3b8' }}>Security Relevance</div>
                    <div style={{ fontSize: '1.2rem', fontWeight: 700, color: '#f87171' }}>{(selectedAnomaly.security_relevance * 100).toFixed(0)}%</div>
                  </div>
                </div>

                {/* Behavioral Comparison */}
                <div>
                  <h4 style={{ margin: '0 0 8px 0', fontSize: '0.85rem', color: '#94a3b8', textTransform: 'uppercase' }}>Observed Shift</h4>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
                    <div style={{ padding: '10px', borderRadius: 6, backgroundColor: '#0f172a', border: '1px solid #334155' }}>
                      <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginBottom: '4px' }}>Reference Baseline</div>
                      <pre style={{ margin: 0, fontSize: '0.75rem', color: '#cbd5e1', overflowX: 'auto' }}>
                        {JSON.stringify(selectedAnomaly.previous_behavior, null, 2)}
                      </pre>
                    </div>
                    <div style={{ padding: '10px', borderRadius: 6, backgroundColor: '#0f172a', border: '1px solid #334155' }}>
                      <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginBottom: '4px' }}>Current Scan Run</div>
                      <pre style={{ margin: 0, fontSize: '0.75rem', color: '#f87171', overflowX: 'auto' }}>
                        {JSON.stringify(selectedAnomaly.current_behavior, null, 2)}
                      </pre>
                    </div>
                  </div>
                </div>

                {/* Recommended Action */}
                <div>
                  <h4 style={{ margin: '0 0 6px 0', fontSize: '0.85rem', color: '#94a3b8', textTransform: 'uppercase' }}>Safe Validation Directive</h4>
                  <div style={{ padding: '12px', borderRadius: 6, backgroundColor: 'rgba(56, 189, 248, 0.1)', border: '1px solid rgba(56, 189, 248, 0.3)', color: '#cbd5e1', fontSize: '0.85rem', lineHeight: 1.4 }}>
                    {selectedAnomaly.recommended_action}
                  </div>
                </div>

                {/* Investigation Status Selector */}
                <div>
                  <h4 style={{ margin: '0 0 6px 0', fontSize: '0.85rem', color: '#94a3b8', textTransform: 'uppercase' }}>Investigation State</h4>
                  <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                    {['UNINVESTIGATED', 'UNDER_INVESTIGATION', 'CONFIRMED_ANOMALY', 'BENIGN_CHANGE'].map(st => (
                      <button
                        key={st}
                        onClick={() => handleUpdateStatus(selectedAnomaly.anomaly_id, st)}
                        style={{
                          padding: '6px 12px',
                          borderRadius: 4,
                          fontSize: '0.75rem',
                          fontWeight: 600,
                          backgroundColor: selectedAnomaly.investigation_status === st ? '#0284c7' : '#0f172a',
                          border: selectedAnomaly.investigation_status === st ? '1px solid #38bdf8' : '1px solid #334155',
                          color: selectedAnomaly.investigation_status === st ? '#fff' : '#94a3b8',
                          cursor: 'pointer',
                        }}
                      >
                        {st}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 5: RECOMMENDATIONS */}
        {activeTab === 'recommendations' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <h2 style={{ margin: 0, fontSize: '1.1rem', fontWeight: 600 }}>Controlled Non-Intrusive Validation Directives</h2>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {recommendations.map(r => (
                <div key={r.recommendation_id} style={{ backgroundColor: '#1e293b', borderRadius: 8, padding: '18px', border: '1px solid #334155' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                      <span
                        style={{
                          fontSize: '0.75rem',
                          padding: '2px 8px',
                          borderRadius: 4,
                          fontWeight: 700,
                          backgroundColor: r.priority === 'CRITICAL' ? 'rgba(239, 68, 68, 0.2)' : 'rgba(234, 179, 8, 0.2)',
                          color: r.priority === 'CRITICAL' ? '#f87171' : '#facc15',
                          border: r.priority === 'CRITICAL' ? '1px solid rgba(239, 68, 68, 0.4)' : '1px solid rgba(234, 179, 8, 0.4)',
                        }}
                      >
                        {r.priority} PRIORITY
                      </span>
                      <span style={{ fontFamily: 'monospace', fontWeight: 600, color: '#38bdf8' }}>{r.action_type}</span>
                      <span style={{ fontSize: '0.85rem', color: '#cbd5e1' }}>{r.method} {r.target_endpoint}</span>
                    </div>

                    <span style={{ fontSize: '0.75rem', padding: '2px 8px', borderRadius: 4, backgroundColor: 'rgba(16, 185, 129, 0.15)', color: '#34d399', border: '1px solid rgba(16, 185, 129, 0.3)' }}>
                      Safe Read-Only
                    </span>
                  </div>

                  <p style={{ margin: '12px 0 0 0', fontSize: '0.85rem', color: '#cbd5e1', lineHeight: 1.4 }}>
                    {r.description}
                  </p>

                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', marginTop: '12px', paddingTop: '12px', borderTop: '1px solid #334155' }}>
                    <div style={{ fontSize: '0.8rem', color: '#94a3b8' }}>
                      <strong style={{ color: '#34d399' }}>Supporting Observation:</strong> {r.expected_supporting}
                    </div>
                    <div style={{ fontSize: '0.8rem', color: '#94a3b8' }}>
                      <strong style={{ color: '#f87171' }}>Weakening Observation:</strong> {r.expected_weakening}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
