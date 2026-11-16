import React, { useState } from 'react';
import {
  Activity,
  AlertOctagon,
  AlertTriangle,
  ArrowRight,
  BarChart2,
  CheckCircle,
  Clock,
  Cpu,
  Database,
  ExternalLink,
  Eye,
  FileText,
  Filter,
  GitBranch,
  GitCommit,
  Hash,
  Layers,
  Lock,
  Pause,
  Play,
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

export default function SecurityCoverageCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview'); // 'overview', 'dimensions', 'blind_spots', 'recommendations', 'differentials', 'safeguards'
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedDimension, setSelectedDimension] = useState('ALL');
  const [isProcessing, setIsProcessing] = useState(false);
  const [actionMessage, setActionMessage] = useState(null);

  // Summary State
  const [summary, setSummary] = useState({
    stageId: "HZN-341-COVERAGE-INTELLIGENCE",
    safetyInvariant: "HZN-341-SAFE-COVERAGE",
    target: "cockpit.horizon.local",
    strictRate: 85.7,
    weightedRate: 91.4,
    satisfiedCriteria: 24,
    eligibleCriteria: 28,
    totalCriteria: 32,
    excludedCriteria: 4,
    criticalGapsCount: 2,
    isCriticalSafeguardTriggered: true,
    safeguardMessage: "CRITICAL SAFEGUARD TRIGGERED: 2 critical security criteria remain unsatisfied despite an overall coverage rate of 85.7%.",
    lastEvaluatedAt: "2026-10-23T14:20:00Z",
  });

  // Dimension Summaries
  const [dimensions, setDimensions] = useState([
    { name: "ATTACK_SURFACE", strictRate: 100.0, satisfied: 8, eligible: 8, criticalGaps: 0, status: "COVERED" },
    { name: "INPUT_PARAMETER", strictRate: 87.5, satisfied: 7, eligible: 8, criticalGaps: 0, status: "PARTIALLY_COVERED" },
    { name: "AUTHENTICATION_STATE", strictRate: 60.0, satisfied: 3, eligible: 5, criticalGaps: 1, status: "CRITICAL_GAP" },
    { name: "WORKFLOW_STATE", strictRate: 75.0, satisfied: 3, eligible: 4, criticalGaps: 0, status: "PARTIALLY_COVERED" },
    { name: "STATEFUL_INVARIANT", strictRate: 66.7, satisfied: 2, eligible: 3, criticalGaps: 1, status: "CRITICAL_GAP" },
    { name: "VULNERABILITY_HYPOTHESIS", strictRate: 100.0, satisfied: 2, eligible: 2, criticalGaps: 0, status: "COVERED" },
    { name: "TEMPORAL_VALIDITY", strictRate: 100.0, satisfied: 2, eligible: 2, criticalGaps: 0, status: "COVERED" },
    { name: "EVIDENCE_CORROBORATION", strictRate: 100.0, satisfied: 2, eligible: 2, criticalGaps: 0, status: "COVERED" },
  ]);

  // Detected Blind Spots
  const [blindSpots, setBlindSpots] = useState([
    {
      id: "gap-01",
      category: "UNAUTHENTICATED_ONLY",
      dimension: "AUTHENTICATION_STATE",
      endpoint: "/api/v1/admin/roles",
      criticality: "CRITICAL",
      priority: 88.5,
      impact: 4.8,
      uncertainty: 0.8,
      reason: "Endpoint tested only unauthenticated; admin role differential missing.",
      action: "Execute authenticated differential probe under role 'admin'.",
    },
    {
      id: "gap-02",
      category: "UNVERIFIED_INVARIANT",
      dimension: "STATEFUL_INVARIANT",
      endpoint: "/api/v1/orders/checkout",
      criticality: "CRITICAL",
      priority: 92.0,
      impact: 5.0,
      uncertainty: 0.9,
      reason: "NoUnpaidOrderFulfillment invariant rule has not been dynamically verified.",
      action: "Perform stateful invariant assertion test under Stage 334.",
    },
    {
      id: "gap-03",
      category: "MISSING_PARAMETER_COVERAGE",
      dimension: "INPUT_PARAMETER",
      endpoint: "/api/v1/search",
      criticality: "MEDIUM",
      priority: 54.0,
      impact: 3.2,
      uncertainty: 0.6,
      reason: "Query parameter 'filter_tag' has zero differential fuzzing observations.",
      action: "Execute controlled parameter boundary probe.",
    },
    {
      id: "gap-04",
      category: "INCOMPLETE_WORKFLOW_FLOW",
      dimension: "WORKFLOW_STATE",
      endpoint: "/api/v1/payment/verify",
      criticality: "HIGH",
      priority: 76.5,
      impact: 4.2,
      uncertainty: 0.75,
      reason: "Step '3D-Secure-Callback' was bypassed during automated workflow crawl.",
      action: "Replay complete multi-step transition sequence.",
    },
  ]);

  // Advisory Recommendations
  const [recommendations, setRecommendations] = useState([
    {
      taskId: "adv-task-01",
      blindSpotId: "gap-02",
      actionCategory: "INVARIANT_VERIFICATION",
      target: "cockpit.horizon.local",
      endpoint: "/api/v1/orders/checkout",
      criticality: "CRITICAL",
      priority: 92.0,
      maxBudget: "2 reqs / 1 worker",
      requiresApproval: true,
      justification: "Verify NoUnpaidOrderFulfillment invariant to rule out logic bypass.",
    },
    {
      taskId: "adv-task-02",
      blindSpotId: "gap-01",
      actionCategory: "AUTHENTICATED_EXPLORATION",
      target: "cockpit.horizon.local",
      endpoint: "/api/v1/admin/roles",
      criticality: "CRITICAL",
      priority: 88.5,
      maxBudget: "2 reqs / 1 worker",
      requiresApproval: true,
      justification: "Close critical auth gap on admin endpoint using authorized role session.",
    },
    {
      taskId: "adv-task-03",
      blindSpotId: "gap-04",
      actionCategory: "WORKFLOW_REPLAY",
      target: "cockpit.horizon.local",
      endpoint: "/api/v1/payment/verify",
      criticality: "HIGH",
      priority: 76.5,
      maxBudget: "2 reqs / 1 worker",
      requiresApproval: true,
      justification: "Replay complete 3DS workflow transition to establish complete workflow coverage.",
    },
  ]);

  // Safety Invariants (HZN-341-SAFE-COVERAGE)
  const [safeguards, setSafeguards] = useState([
    { id: "SAFE-01", rule: "Zero Offline Traffic", status: "PASS", details: "Coverage mapping generates 0 network requests." },
    { id: "SAFE-02", rule: "Anti-Inflation Accounting", status: "PASS", details: "Zero inference of COVERED from absence of findings or mocks." },
    { id: "SAFE-03", rule: "Explicit Denominators", status: "PASS", details: "Reported rate satisfies: satisfied / eligible * 100 with exclusions." },
    { id: "SAFE-04", rule: "Critical Gap Isolation", status: "PASS", details: "Critical auth and invariant gaps highlighted independently." },
    { id: "SAFE-05", rule: "Execution Budget Limits", status: "PASS", details: "Advisory tasks capped at <= 2 requests, <= 2 workers." },
    { id: "SAFE-06", rule: "Affirmative User Approval", status: "PASS", details: "Zero autonomous execution of advisory follow-up tasks." },
    { id: "SAFE-07", rule: "Universal Secret Redaction", status: "PASS", details: "Tokens, cookies, and passwords scrubbed across all views." },
  ]);

  const handleRefresh = () => {
    setIsProcessing(true);
    setTimeout(() => {
      setIsProcessing(false);
      setActionMessage("Coverage map and blind-spot detection updated from latest evidence.");
      setTimeout(() => setActionMessage(null), 3000);
    }, 600);
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', background: '#0a0d14', color: '#e1e7ec', fontFamily: 'monospace' }}>
      {/* Header Bar */}
      <div style={{ padding: '16px 24px', borderBottom: '1px solid #1e2638', display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: '#0e131f' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <ShieldAlert size={28} color="#00e5ff" />
          <div>
            <div style={{ fontSize: '18px', fontWeight: 'bold', letterSpacing: '0.5px' }}>
              HORIZON STAGE 341 — Security Intelligence Coverage & Blind-Spot Engine
            </div>
            <div style={{ fontSize: '12px', color: '#7e8b9b', display: 'flex', gap: '16px', marginTop: '4px' }}>
              <span>ID: <code style={{ color: '#00e5ff' }}>{summary.stageId}</code></span>
              <span>Invariant: <code style={{ color: '#00e676' }}>{summary.safetyInvariant}</code></span>
              <span>Target: <code style={{ color: '#ffea00' }}>{summary.target}</code></span>
            </div>
          </div>
        </div>
        <div style={{ display: 'flex', gap: '10px' }}>
          <button
            onClick={handleRefresh}
            disabled={isProcessing}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '8px 14px',
              background: '#141c2e',
              border: '1px solid #2a364f',
              borderRadius: '4px',
              color: '#00e5ff',
              cursor: isProcessing ? 'wait' : 'pointer',
              fontSize: '12px',
            }}
          >
            <RefreshCw size={14} className={isProcessing ? 'animate-spin' : ''} />
            Refresh Coverage
          </button>
        </div>
      </div>

      {/* Critical Safeguard Banner */}
      {summary.isCriticalSafeguardTriggered && (
        <div style={{ background: '#2d1519', borderBottom: '1px solid #f85149', padding: '10px 24px', display: 'flex', alignItems: 'center', gap: '12px' }}>
          <AlertOctagon size={20} color="#f85149" />
          <div style={{ fontSize: '12px', color: '#ffb4a9', flex: 1 }}>
            <strong>CRITICAL DIMENSION SAFEGUARD TRIGGERED:</strong> {summary.safeguardMessage}
          </div>
          <span style={{ fontSize: '11px', background: '#441d24', color: '#ffb4a9', padding: '2px 8px', borderRadius: '3px', border: '1px solid #f85149' }}>
            {summary.criticalGapsCount} CRITICAL GAPS
          </span>
        </div>
      )}

      {actionMessage && (
        <div style={{ background: '#0e2b1d', borderBottom: '1px solid #00e676', padding: '8px 24px', fontSize: '12px', color: '#00e676' }}>
          {actionMessage}
        </div>
      )}

      {/* Navigation Tabs */}
      <div style={{ display: 'flex', gap: '2px', background: '#0b0f19', padding: '0 24px', borderBottom: '1px solid #1a2234' }}>
        {[
          { id: 'overview', label: 'Coverage Overview', icon: BarChart2 },
          { id: 'dimensions', label: '8 Security Dimensions', icon: Layers },
          { id: 'blind_spots', label: 'Detected Blind Spots', count: blindSpots.length, icon: AlertTriangle },
          { id: 'recommendations', label: 'Advisory Planner Bridge', count: recommendations.length, icon: Zap },
          { id: 'safeguards', label: 'Safety Safeguards', icon: ShieldCheck },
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
                gap: '8px',
                padding: '12px 18px',
                background: isActive ? '#141c2e' : 'transparent',
                border: 'none',
                borderBottom: isActive ? '2px solid #00e5ff' : '2px solid transparent',
                color: isActive ? '#00e5ff' : '#8b9bb4',
                fontSize: '12px',
                cursor: 'pointer',
                fontWeight: isActive ? 'bold' : 'normal',
              }}
            >
              <Icon size={14} />
              {tab.label}
              {tab.count !== undefined && (
                <span style={{ fontSize: '10px', background: '#1e293b', padding: '1px 6px', borderRadius: '10px', color: '#e2e8f0' }}>
                  {tab.count}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* Main Tab Content */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '24px' }}>
        {/* OVERVIEW TAB */}
        {activeTab === 'overview' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
            {/* Top Metric Cards */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px' }}>
              <div style={{ background: '#111726', border: '1px solid #1f2a3f', borderRadius: '6px', padding: '16px' }}>
                <div style={{ fontSize: '11px', color: '#7e8b9b', textTransform: 'uppercase' }}>Strict Coverage Rate</div>
                <div style={{ fontSize: '28px', fontWeight: 'bold', color: '#00e5ff', marginTop: '6px' }}>{summary.strictRate}%</div>
                <div style={{ fontSize: '11px', color: '#55657e', marginTop: '4px' }}>Satisfied / Eligible criteria</div>
              </div>
              <div style={{ background: '#111726', border: '1px solid #1f2a3f', borderRadius: '6px', padding: '16px' }}>
                <div style={{ fontSize: '11px', color: '#7e8b9b', textTransform: 'uppercase' }}>Weighted Coverage Rate</div>
                <div style={{ fontSize: '28px', fontWeight: 'bold', color: '#00e676', marginTop: '6px' }}>{summary.weightedRate}%</div>
                <div style={{ fontSize: '11px', color: '#55657e', marginTop: '4px' }}>Includes partial credit (0.5x)</div>
              </div>
              <div style={{ background: '#111726', border: '1px solid #1f2a3f', borderRadius: '6px', padding: '16px' }}>
                <div style={{ fontSize: '11px', color: '#7e8b9b', textTransform: 'uppercase' }}>Explicit Denominator</div>
                <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#f8fafc', marginTop: '8px' }}>
                  {summary.satisfiedCriteria} / {summary.eligibleCriteria}
                </div>
                <div style={{ fontSize: '11px', color: '#55657e', marginTop: '4px' }}>{summary.excludedCriteria} excluded (out-of-scope)</div>
              </div>
              <div style={{ background: '#111726', border: '1px solid #1f2a3f', borderRadius: '6px', padding: '16px' }}>
                <div style={{ fontSize: '11px', color: '#7e8b9b', textTransform: 'uppercase' }}>Critical Security Gaps</div>
                <div style={{ fontSize: '28px', fontWeight: 'bold', color: summary.criticalGapsCount > 0 ? '#f85149' : '#00e676', marginTop: '6px' }}>
                  {summary.criticalGapsCount}
                </div>
                <div style={{ fontSize: '11px', color: '#55657e', marginTop: '4px' }}>Auth & Invariant dimensions</div>
              </div>
            </div>

            {/* Dimension Breakdown Grid */}
            <div style={{ background: '#111726', border: '1px solid #1f2a3f', borderRadius: '6px', padding: '20px' }}>
              <div style={{ fontSize: '14px', fontWeight: 'bold', marginBottom: '16px', color: '#f1f5f9' }}>
                Coverage Across 8 Security Dimensions
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '14px' }}>
                {dimensions.map((dim) => {
                  const isCrit = dim.criticalGaps > 0;
                  return (
                    <div
                      key={dim.name}
                      style={{
                        background: '#0c111d',
                        border: isCrit ? '1px solid #f85149' : '1px solid #1a2336',
                        borderRadius: '4px',
                        padding: '12px 16px',
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                      }}
                    >
                      <div>
                        <div style={{ fontSize: '12px', fontWeight: 'bold', color: isCrit ? '#f85149' : '#e2e8f0' }}>
                          {dim.name}
                        </div>
                        <div style={{ fontSize: '11px', color: '#64748b', marginTop: '3px' }}>
                          {dim.satisfied} of {dim.eligible} criteria satisfied
                          {dim.criticalGaps > 0 && <span style={{ color: '#f85149', marginLeft: '6px' }}>• {dim.criticalGaps} critical gap</span>}
                        </div>
                      </div>
                      <div style={{ textAlign: 'right' }}>
                        <div style={{ fontSize: '16px', fontWeight: 'bold', color: dim.strictRate === 100.0 ? '#00e676' : (isCrit ? '#f85149' : '#00e5ff') }}>
                          {dim.strictRate}%
                        </div>
                        <span style={{
                          fontSize: '9px',
                          padding: '1px 6px',
                          borderRadius: '3px',
                          background: dim.strictRate === 100.0 ? '#064e3b' : (isCrit ? '#7f1d1d' : '#1e293b'),
                          color: '#f8fafc',
                        }}>
                          {dim.status}
                        </span>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        )}

        {/* BLIND SPOTS TAB */}
        {activeTab === 'blind_spots' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ fontSize: '14px', fontWeight: 'bold', color: '#f1f5f9' }}>
                Detected Security Blind Spots ({blindSpots.length})
              </div>
              <div style={{ fontSize: '11px', color: '#64748b' }}>
                Prioritized using multi-factor impact, uncertainty, and gain formula
              </div>
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {blindSpots.map((spot) => (
                <div
                  key={spot.id}
                  style={{
                    background: '#111726',
                    border: '1px solid #1f2a3f',
                    borderRadius: '6px',
                    padding: '16px',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '8px',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span style={{
                        fontSize: '10px',
                        padding: '2px 8px',
                        borderRadius: '3px',
                        background: spot.criticality === 'CRITICAL' ? '#7f1d1d' : (spot.criticality === 'HIGH' ? '#78350f' : '#1e293b'),
                        color: '#f8fafc',
                        fontWeight: 'bold',
                      }}>
                        {spot.criticality}
                      </span>
                      <span style={{ fontSize: '13px', fontWeight: 'bold', color: '#00e5ff' }}>{spot.category}</span>
                      <span style={{ fontSize: '11px', color: '#64748b' }}>[{spot.dimension}]</span>
                      <code style={{ fontSize: '12px', color: '#ffea00' }}>{spot.endpoint}</code>
                    </div>
                    <div style={{ fontSize: '14px', fontWeight: 'bold', color: '#f8fafc' }}>
                      Priority Score: <span style={{ color: '#00e5ff' }}>{spot.priority}</span>
                    </div>
                  </div>
                  <div style={{ fontSize: '12px', color: '#94a3b8' }}>
                    <strong>Root Cause:</strong> {spot.reason}
                  </div>
                  <div style={{ fontSize: '12px', color: '#00e676', background: '#0a1612', padding: '6px 10px', borderRadius: '4px', border: '1px solid #064e3b' }}>
                    <strong>Recommended Action:</strong> {spot.action}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* RECOMMENDATIONS TAB */}
        {activeTab === 'recommendations' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <div style={{ fontSize: '14px', fontWeight: 'bold', color: '#f1f5f9' }}>
                  Stage 337 Adaptive Planner Bridge — Advisory Tasks
                </div>
                <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px' }}>
                  Remediation proposals bounded by Stage 338 safety limits (≤ 2 reqs, ≤ 1 worker)
                </div>
              </div>
              <span style={{ fontSize: '11px', background: '#1e293b', color: '#00e5ff', padding: '4px 10px', borderRadius: '4px' }}>
                HUMAN APPROVAL REQUIRED
              </span>
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {recommendations.map((rec) => (
                <div
                  key={rec.taskId}
                  style={{
                    background: '#111726',
                    border: '1px solid #1f2a3f',
                    borderRadius: '6px',
                    padding: '16px',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '10px',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <Zap size={16} color="#ffea00" />
                      <span style={{ fontSize: '12px', fontWeight: 'bold', color: '#f8fafc' }}>{rec.taskId}</span>
                      <span style={{ fontSize: '11px', color: '#00e5ff' }}>[{rec.actionCategory}]</span>
                      <code style={{ fontSize: '12px', color: '#e2e8f0' }}>{rec.endpoint}</code>
                    </div>
                    <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
                      <span style={{ fontSize: '11px', color: '#94a3b8' }}>Budget: <code style={{ color: '#00e676' }}>{rec.maxBudget}</code></span>
                      <span style={{ fontSize: '11px', background: '#7f1d1d', color: '#fecaca', padding: '2px 8px', borderRadius: '3px' }}>
                        EXPLICIT APPROVAL
                      </span>
                    </div>
                  </div>
                  <div style={{ fontSize: '12px', color: '#cbd5e1' }}>
                    {rec.justification}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* DIMENSIONS TAB */}
        {activeTab === 'dimensions' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <div style={{ fontSize: '14px', fontWeight: 'bold', color: '#f1f5f9' }}>
              Granular Dimension Analysis & Verification Criteria
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {dimensions.map((dim) => (
                <div
                  key={dim.name}
                  style={{
                    background: '#111726',
                    border: '1px solid #1f2a3f',
                    borderRadius: '6px',
                    padding: '16px',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                  }}
                >
                  <div>
                    <div style={{ fontSize: '13px', fontWeight: 'bold', color: '#00e5ff' }}>{dim.name}</div>
                    <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>
                      Satisfied: {dim.satisfied} / Eligible: {dim.eligible} criteria
                    </div>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                    <div style={{ textAlign: 'right' }}>
                      <div style={{ fontSize: '18px', fontWeight: 'bold', color: dim.strictRate === 100 ? '#00e676' : '#00e5ff' }}>
                        {dim.strictRate}%
                      </div>
                      <div style={{ fontSize: '10px', color: '#64748b' }}>Strict Coverage</div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* SAFEGUARDS TAB */}
        {activeTab === 'safeguards' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <div style={{ fontSize: '14px', fontWeight: 'bold', color: '#f1f5f9' }}>
              Safety Invariant Compliance Audit (HZN-341-SAFE-COVERAGE)
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {safeguards.map((s) => (
                <div
                  key={s.id}
                  style={{
                    background: '#111726',
                    border: '1px solid #1f2a3f',
                    borderRadius: '6px',
                    padding: '14px 16px',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                    <CheckCircle size={18} color="#00e676" />
                    <div>
                      <div style={{ fontSize: '12px', fontWeight: 'bold', color: '#f8fafc' }}>
                        {s.id}: {s.rule}
                      </div>
                      <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px' }}>{s.details}</div>
                    </div>
                  </div>
                  <span style={{ fontSize: '10px', background: '#064e3b', color: '#6ee7b7', padding: '2px 8px', borderRadius: '3px', fontWeight: 'bold' }}>
                    {s.status}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
