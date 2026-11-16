import React, { useState, useEffect } from 'react';
import {
  Activity,
  AlertOctagon,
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
  GitBranch,
  GitCommit,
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

export default function InvestigationFeedbackCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview'); // 'overview', 'strategies', 'recommendations', 'policies', 'reproducibility', 'safety'
  const [searchQuery, setSearchQuery] = useState('');
  const [isProcessing, setIsProcessing] = useState(false);
  const [actionMessage, setActionMessage] = useState(null);

  // Engine Summary State
  const [summary, setSummary] = useState({
    stageId: "HZN-339-FEEDBACK",
    safetyInvariant: "HZN-339-SAFE-FEEDBACK",
    engineStatus: "OPERATIONAL",
    activePolicyVersion: "POLICY-v1.1.0",
    totalOutcomes: 28,
    realOutcomes: 24,
    syntheticOutcomes: 3,
    fixtureOutcomes: 1,
    strategiesTracked: 6,
    recommendedStrategies: 2,
    notRecommendedStrategies: 1,
    insufficientDataStrategies: 3,
    findingsTracked: 9,
    reproducibilityRate: 0.75,
    falsePositiveRate: 0.125,
  });

  // Tracked Strategy Metric Snapshots
  const [strategies, setStrategies] = useState([
    {
      strategyKey: "STRAT:INVESTIGATION_TASK:HISTORICAL_TELEMETRY_DIFF:none:UNAUTHENTICATED:OFFLINE_ANALYSIS:v1.0.0",
      category: "INVESTIGATION_TASK",
      taskType: "HISTORICAL_TELEMETRY_DIFF",
      mode: "OFFLINE_ANALYSIS",
      auth: "UNAUTHENTICATED",
      sampleCount: 8,
      usefulYield: 0.75,
      hypoYield: 0.65,
      dupRate: 0.10,
      failRate: 0.0,
      status: "RECOMMENDED",
      scoreMultiplier: 1.20,
    },
    {
      strategyKey: "STRAT:INVESTIGATION_TASK:OFFLINE_EVIDENCE_INSPECTION:none:UNAUTHENTICATED:OFFLINE_ANALYSIS:v1.0.0",
      category: "INVESTIGATION_TASK",
      taskType: "OFFLINE_EVIDENCE_INSPECTION",
      mode: "OFFLINE_ANALYSIS",
      auth: "UNAUTHENTICATED",
      sampleCount: 6,
      usefulYield: 0.833,
      hypoYield: 0.70,
      dupRate: 0.166,
      failRate: 0.0,
      status: "RECOMMENDED",
      scoreMultiplier: 1.35,
    },
    {
      strategyKey: "STRAT:INVESTIGATION_TASK:WORKFLOW_INVARIANT_EVALUATION:none:UNAUTHENTICATED:OFFLINE_ANALYSIS:v1.0.0",
      category: "INVESTIGATION_TASK",
      taskType: "WORKFLOW_INVARIANT_EVALUATION",
      mode: "OFFLINE_ANALYSIS",
      auth: "UNAUTHENTICATED",
      sampleCount: 5,
      usefulYield: 0.20,
      hypoYield: 0.20,
      dupRate: 0.60,
      failRate: 0.0,
      status: "NOT_RECOMMENDED",
      scoreMultiplier: 0.75,
    },
    {
      strategyKey: "STRAT:INVESTIGATION_TASK:AUTHORIZED_BOUNDED_NETWORK_VALIDATION:none:ADMIN_ROLE:BOUNDED_NETWORK_VALIDATION:v1.0.0",
      category: "INVESTIGATION_TASK",
      taskType: "AUTHORIZED_BOUNDED_NETWORK_VALIDATION",
      mode: "BOUNDED_NETWORK_VALIDATION",
      auth: "ADMIN_ROLE",
      sampleCount: 2,
      usefulYield: null,
      hypoYield: null,
      dupRate: null,
      failRate: null,
      status: "INSUFFICIENT_DATA",
      scoreMultiplier: 1.0,
    },
    {
      strategyKey: "STRAT:INVESTIGATION_TASK:PARSER_NORMALIZER_REANALYSIS:none:UNAUTHENTICATED:OFFLINE_ANALYSIS:v1.0.0",
      category: "INVESTIGATION_TASK",
      taskType: "PARSER_NORMALIZER_REANALYSIS",
      mode: "OFFLINE_ANALYSIS",
      auth: "UNAUTHENTICATED",
      sampleCount: 2,
      usefulYield: null,
      hypoYield: null,
      dupRate: null,
      failRate: null,
      status: "INSUFFICIENT_DATA",
      scoreMultiplier: 1.0,
    },
    {
      strategyKey: "STRAT:INVESTIGATION_TASK:HYPOTHESIS_DISCRIMINATION_EVAL:none:UNAUTHENTICATED:OFFLINE_ANALYSIS:v1.0.0",
      category: "INVESTIGATION_TASK",
      taskType: "HYPOTHESIS_DISCRIMINATION_EVAL",
      mode: "OFFLINE_ANALYSIS",
      auth: "UNAUTHENTICATED",
      sampleCount: 1,
      usefulYield: null,
      hypoYield: null,
      dupRate: null,
      failRate: null,
      status: "INSUFFICIENT_DATA",
      scoreMultiplier: 1.0,
    },
  ]);

  // Policy History
  const [policies, setPolicies] = useState([
    {
      version: "POLICY-v1.1.0",
      isActive: true,
      promotedBy: "lead_analyst",
      promotedAt: "2026-10-20T10:45:00Z",
      rationale: "Empirical optimization update: promoted offline inspection & telemetry diff",
      previousVersion: "POLICY-v1.0.0",
      adjustments: [
        { strategyKey: "OFFLINE_EVIDENCE_INSPECTION", weight: 1.25, delta: "+0.25" },
        { strategyKey: "WORKFLOW_INVARIANT_EVALUATION", weight: 0.70, delta: "-0.30" },
      ],
    },
    {
      version: "POLICY-v1.0.0",
      isActive: false,
      promotedBy: "system_baseline",
      promotedAt: "2026-10-20T08:00:00Z",
      rationale: "Initial default strategy ranking baseline",
      previousVersion: null,
      adjustments: [],
    },
  ]);

  // Findings Feedback & Reproducibility State
  const [findings, setFindings] = useState([
    {
      findingId: "FIND-AUTH-8821",
      ruleOrInvariant: "INV-RBAC-01",
      status: "REPRODUCED",
      reviewer: "lead_analyst",
      notes: "Reproduced via 2 independent offline state diff traces",
      evidenceCount: 2,
      updatedAt: "2026-10-20T10:15:00Z",
    },
    {
      findingId: "FIND-CSRF-1902",
      ruleOrInvariant: "INV-CSRF-02",
      status: "CONFIRMED_FALSE_POSITIVE",
      reviewer: "lead_analyst",
      notes: "Custom header validation present in API gateway layer; not vulnerable",
      evidenceCount: 1,
      updatedAt: "2026-10-20T09:30:00Z",
    },
    {
      findingId: "FIND-SSRF-4410",
      ruleOrInvariant: "INV-SSRF-01",
      status: "REPRODUCED",
      reviewer: "analyst_bob",
      notes: "Replayed loopback payload in authorized local container",
      evidenceCount: 3,
      updatedAt: "2026-10-20T10:50:00Z",
    },
    {
      findingId: "FIND-IDOR-5509",
      ruleOrInvariant: "INV-OBJECT-AUTH-03",
      status: "AWAITING_VALIDATION",
      reviewer: "system",
      notes: "Awaiting secondary differential check",
      evidenceCount: 1,
      updatedAt: "2026-10-20T11:00:00Z",
    },
  ]);

  // Recommendation Evaluator Form State
  const [evalTaskType, setEvalTaskType] = useState('HISTORICAL_TELEMETRY_DIFF');
  const [evalAuthContext, setEvalAuthContext] = useState('UNAUTHENTICATED');
  const [evalRequiresAuth, setEvalRequiresAuth] = useState(false);
  const [evalResult, setEvalResult] = useState(null);

  const handleEvaluateRecommendation = () => {
    setIsProcessing(true);
    setTimeout(() => {
      if (evalRequiresAuth && evalAuthContext === 'UNAUTHENTICATED') {
        setEvalResult({
          status: "CONTEXT_INCOMPATIBLE",
          scoreMultiplier: 1.0,
          sampleCount: 0,
          rationale: "Target context explicitly requires authenticated credentials; unauthenticated strategy is incompatible.",
          limitations: ["Cannot execute network validation against authenticated endpoint without credentials"],
          policyVersion: summary.activePolicyVersion,
        });
      } else if (evalTaskType === 'HISTORICAL_TELEMETRY_DIFF') {
        setEvalResult({
          status: "RECOMMENDED",
          scoreMultiplier: 1.20,
          sampleCount: 8,
          rationale: "Strategy recommended based on strong historical useful evidence yield (75.0%) and zero infrastructure failures.",
          limitations: ["Standard Stage 338 concurrency and network budget caps remain strictly enforced"],
          policyVersion: summary.activePolicyVersion,
        });
      } else if (evalTaskType === 'WORKFLOW_INVARIANT_EVALUATION') {
        setEvalResult({
          status: "NOT_RECOMMENDED",
          scoreMultiplier: 0.75,
          sampleCount: 5,
          rationale: "Strategy deprioritized due to high duplicate evidence rate (60.0%) and low useful evidence yield (20.0%).",
          limitations: ["Deprioritization is advisory; planner retains autonomy to dispatch if no alternative exists"],
          policyVersion: summary.activePolicyVersion,
        });
      } else {
        setEvalResult({
          status: "INSUFFICIENT_DATA",
          scoreMultiplier: 1.0,
          sampleCount: 2,
          rationale: "Insufficient historical sample data (2 < 3); applying neutral baseline preference weights.",
          limitations: ["Confidence cannot be established without minimum 3 independently verified outcomes"],
          policyVersion: summary.activePolicyVersion,
        });
      }
      setIsProcessing(false);
    }, 200);
  };

  const handleRollback = (targetVer) => {
    setIsProcessing(true);
    setTimeout(() => {
      const rollbackVersionId = `POLICY-v1.2.0-ROLLBACK-${targetVer}`;
      const newPolicies = policies.map(p => ({ ...p, isActive: false }));
      newPolicies.unshift({
        version: rollbackVersionId,
        isActive: true,
        promotedBy: "rollback_by_operator",
        promotedAt: new Date().toISOString(),
        rationale: `Instant rollback to stable baseline ${targetVer}`,
        previousVersion: summary.activePolicyVersion,
        adjustments: [],
      });
      setPolicies(newPolicies);
      setSummary(prev => ({ ...prev, activePolicyVersion: rollbackVersionId }));
      setActionMessage(`Successfully rolled back active strategy policy to ${targetVer}`);
      setIsProcessing(false);
      setTimeout(() => setActionMessage(null), 4000);
    }, 300);
  };

  const filteredStrategies = strategies.filter(s =>
    s.strategyKey.toLowerCase().includes(searchQuery.toLowerCase()) ||
    s.taskType.toLowerCase().includes(searchQuery.toLowerCase()) ||
    s.status.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div style={{ backgroundColor: '#0B0F19', color: '#E2E8F0', minHeight: '100vh', padding: '24px', fontFamily: 'Inter, system-ui, sans-serif' }}>
      {/* Top Cockpit Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px', borderBottom: '1px solid #1E293B', paddingBottom: '16px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <h1 style={{ fontSize: '24px', fontWeight: '700', color: '#F8FAFC', margin: 0 }}>
              Investigation Feedback & Strategy Optimization Cockpit
            </h1>
            <span style={{ backgroundColor: '#0284C7', color: '#F0F9FF', padding: '2px 8px', borderRadius: '4px', fontSize: '11px', fontWeight: '700' }}>
              STAGE 339
            </span>
            <span style={{ backgroundColor: '#065F46', color: '#D1FAE5', padding: '2px 8px', borderRadius: '4px', fontSize: '11px', fontWeight: '600', display: 'flex', alignItems: 'center', gap: '4px' }}>
              <ShieldCheck size={12} /> {summary.safetyInvariant}
            </span>
          </div>
          <p style={{ color: '#94A3B8', fontSize: '13px', margin: '4px 0 0 0' }}>
            Evidence-driven feedback loop, outcome learning, transparent utility metrics & bounded strategy optimization
          </p>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', backgroundColor: '#1E293B', padding: '6px 12px', borderRadius: '6px', fontSize: '12px' }}>
            <span style={{ color: '#64748B' }}>Active Policy:</span>
            <span style={{ color: '#38BDF8', fontWeight: '700' }}>{summary.activePolicyVersion}</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', backgroundColor: '#1E293B', padding: '6px 12px', borderRadius: '6px', fontSize: '12px' }}>
            <span style={{ color: '#64748B' }}>Isolation:</span>
            <span style={{ color: '#10B981', fontWeight: '600' }}>LOCAL_FIRST</span>
          </div>
        </div>
      </div>

      {actionMessage && (
        <div style={{ backgroundColor: '#064E3B', border: '1px solid #059669', color: '#ECFDF5', padding: '10px 16px', borderRadius: '6px', marginBottom: '20px', display: 'flex', alignItems: 'center', gap: '8px', fontSize: '13px' }}>
          <CheckCircle size={16} /> {actionMessage}
        </div>
      )}

      {/* Navigation Tabs */}
      <div style={{ display: 'flex', gap: '8px', marginBottom: '24px', borderBottom: '1px solid #1E293B' }}>
        {[
          { id: 'overview', label: 'Engine Overview', icon: Activity },
          { id: 'strategies', label: 'Strategy Effectiveness Matrix', icon: BarChart2 },
          { id: 'recommendations', label: 'Advisory Evaluator', icon: Compass },
          { id: 'policies', label: 'Policy Versioning & Rollback', icon: Sliders },
          { id: 'reproducibility', label: 'Finding Reproducibility', icon: CheckCircle },
          { id: 'safety', label: 'Anti-Poisoning & Invariants', icon: Shield },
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
                backgroundColor: 'transparent',
                border: 'none',
                borderBottom: isActive ? '2px solid #38BDF8' : '2px solid transparent',
                color: isActive ? '#38BDF8' : '#94A3B8',
                fontWeight: isActive ? '600' : '400',
                cursor: 'pointer',
                fontSize: '13px',
              }}
            >
              <Icon size={16} />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* TAB 1: OVERVIEW */}
      {activeTab === 'overview' && (
        <div>
          {/* Quick Metric Cards */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px', marginBottom: '24px' }}>
            <div style={{ backgroundColor: '#131D31', padding: '16px', borderRadius: '8px', border: '1px solid #1E293B' }}>
              <div style={{ color: '#94A3B8', fontSize: '12px', fontWeight: '500' }}>TOTAL OUTCOMES INGESTED</div>
              <div style={{ fontSize: '28px', fontWeight: '700', color: '#F8FAFC', margin: '4px 0' }}>{summary.totalOutcomes}</div>
              <div style={{ fontSize: '11px', color: '#10B981', display: 'flex', alignItems: 'center', gap: '4px' }}>
                <CheckCircle size={12} /> {summary.realOutcomes} Real / {summary.syntheticOutcomes} Synthetic / {summary.fixtureOutcomes} Fixture
              </div>
            </div>

            <div style={{ backgroundColor: '#131D31', padding: '16px', borderRadius: '8px', border: '1px solid #1E293B' }}>
              <div style={{ color: '#94A3B8', fontSize: '12px', fontWeight: '500' }}>STRATEGIES TRACKED</div>
              <div style={{ fontSize: '28px', fontWeight: '700', color: '#38BDF8', margin: '4px 0' }}>{summary.strategiesTracked}</div>
              <div style={{ fontSize: '11px', color: '#94A3B8' }}>
                <span style={{ color: '#10B981' }}>{summary.recommendedStrategies} Recommended</span> | <span style={{ color: '#EF4444' }}>{summary.notRecommendedStrategies} Deprioritized</span>
              </div>
            </div>

            <div style={{ backgroundColor: '#131D31', padding: '16px', borderRadius: '8px', border: '1px solid #1E293B' }}>
              <div style={{ color: '#94A3B8', fontSize: '12px', fontWeight: '500' }}>FINDING REPRODUCIBILITY</div>
              <div style={{ fontSize: '28px', fontWeight: '700', color: '#10B981', margin: '4px 0' }}>
                {(summary.reproducibilityRate * 100).toFixed(1)}%
              </div>
              <div style={{ fontSize: '11px', color: '#94A3B8' }}>
                FP Rate: <span style={{ color: '#F59E0B' }}>{(summary.falsePositiveRate * 100).toFixed(1)}%</span> across {summary.findingsTracked} findings
              </div>
            </div>

            <div style={{ backgroundColor: '#131D31', padding: '16px', borderRadius: '8px', border: '1px solid #1E293B' }}>
              <div style={{ color: '#94A3B8', fontSize: '12px', fontWeight: '500' }}>DATA GUARD STATUS</div>
              <div style={{ fontSize: '28px', fontWeight: '700', color: '#F59E0B', margin: '4px 0' }}>
                {summary.insufficientDataStrategies}
              </div>
              <div style={{ fontSize: '11px', color: '#94A3B8' }}>
                Strategies guarded (<span style={{ color: '#F59E0B' }}>&lt; 3 samples</span>)
              </div>
            </div>
          </div>

          {/* Feedback Architecture Cards */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
            <div style={{ backgroundColor: '#131D31', padding: '20px', borderRadius: '8px', border: '1px solid #1E293B' }}>
              <h3 style={{ fontSize: '16px', fontWeight: '600', color: '#F8FAFC', margin: '0 0 12px 0', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Compass size={18} color="#38BDF8" /> Stage 337 / 338 Closed-Loop Interaction
              </h3>
              <p style={{ color: '#94A3B8', fontSize: '13px', lineHeight: '1.5' }}>
                Stage 339 closes the loop without breaching architectural boundaries:
              </p>
              <ul style={{ color: '#CBD5E1', fontSize: '13px', lineHeight: '1.6', paddingLeft: '20px', margin: '8px 0 0 0' }}>
                <li><strong>Advisory Recommendations Only:</strong> Stage 337 planner considers strategy multipliers (0.6x to 1.35x) but retains autonomous planning authority.</li>
                <li><strong>Inviolable Execution Controls:</strong> Stage 338 retains full, final veto power over scopes, HTTP methods, operator approvals, and resource limits (&le; 2 network requests).</li>
                <li><strong>Strict Denominator Transparency:</strong> Every yield rate explicitly records eligible sample counts and prevents percentage inflation on sparse datasets.</li>
              </ul>
            </div>

            <div style={{ backgroundColor: '#131D31', padding: '20px', borderRadius: '8px', border: '1px solid #1E293B' }}>
              <h3 style={{ fontSize: '16px', fontWeight: '600', color: '#F8FAFC', margin: '0 0 12px 0', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <ShieldCheck size={18} color="#10B981" /> Anti-Feedback Poisoning Safeguards
              </h3>
              <p style={{ color: '#94A3B8', fontSize: '13px', lineHeight: '1.5' }}>
                Multiple layers of cryptographic and logical defenses protect operational policies:
              </p>
              <ul style={{ color: '#CBD5E1', fontSize: '13px', lineHeight: '1.6', paddingLeft: '20px', margin: '8px 0 0 0' }}>
                <li><strong>Data Source Segregation:</strong> Test fixtures and synthetic benchmarks are strictly quarantined from operational policy ranking.</li>
                <li><strong>Target Secret Hashing:</strong> URL paths, IP addresses, session tokens, and passwords are unconditionally stripped and hashed before strategy hashing.</li>
                <li><strong>Independent Finding Verification:</strong> Findings cannot be marked <code>REPRODUCED</code> without evidence IDs or <code>CONFIRMED_FALSE_POSITIVE</code> without human review notes.</li>
              </ul>
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: STRATEGIES MATRIX */}
      {activeTab === 'strategies' && (
        <div style={{ backgroundColor: '#131D31', padding: '20px', borderRadius: '8px', border: '1px solid #1E293B' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <h3 style={{ fontSize: '16px', fontWeight: '600', color: '#F8FAFC', margin: 0 }}>
              Tracked Strategy Methodology & Effectiveness Metrics
            </h3>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Search size={16} color="#64748B" />
              <input
                type="text"
                placeholder="Search strategies or task types..."
                value={searchQuery}
                onChange={e => setSearchQuery(e.target.value)}
                style={{ backgroundColor: '#0B0F19', border: '1px solid #334155', borderRadius: '4px', padding: '6px 12px', color: '#F8FAFC', fontSize: '12px', width: '260px' }}
              />
            </div>
          </div>

          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px', color: '#CBD5E1' }}>
            <thead>
              <tr style={{ borderBottom: '1px solid #334155', color: '#94A3B8', textAlign: 'left', fontSize: '12px' }}>
                <th style={{ padding: '10px 8px' }}>Task Type</th>
                <th style={{ padding: '10px 8px' }}>Auth Category</th>
                <th style={{ padding: '10px 8px' }}>Samples</th>
                <th style={{ padding: '10px 8px' }}>Useful Yield</th>
                <th style={{ padding: '10px 8px' }}>Hypo Yield</th>
                <th style={{ padding: '10px 8px' }}>Dup Rate</th>
                <th style={{ padding: '10px 8px' }}>Fail Rate</th>
                <th style={{ padding: '10px 8px' }}>Status</th>
                <th style={{ padding: '10px 8px' }}>Score Mult</th>
              </tr>
            </thead>
            <tbody>
              {filteredStrategies.map((s, idx) => {
                const statusColor = s.status === 'RECOMMENDED' ? '#10B981' : s.status === 'NOT_RECOMMENDED' ? '#EF4444' : '#F59E0B';
                return (
                  <tr key={idx} style={{ borderBottom: '1px solid #1E293B' }}>
                    <td style={{ padding: '12px 8px', fontWeight: '600', color: '#F1F5F9' }}>{s.taskType}</td>
                    <td style={{ padding: '12px 8px', color: '#94A3B8' }}>{s.auth}</td>
                    <td style={{ padding: '12px 8px' }}>{s.sampleCount}</td>
                    <td style={{ padding: '12px 8px', color: s.usefulYield && s.usefulYield >= 0.65 ? '#10B981' : '#CBD5E1' }}>
                      {s.usefulYield !== null ? `${(s.usefulYield * 100).toFixed(1)}%` : <span style={{ color: '#64748B' }}>N/A (&lt;3)</span>}
                    </td>
                    <td style={{ padding: '12px 8px' }}>
                      {s.hypoYield !== null ? `${(s.hypoYield * 100).toFixed(1)}%` : <span style={{ color: '#64748B' }}>N/A</span>}
                    </td>
                    <td style={{ padding: '12px 8px', color: s.dupRate && s.dupRate >= 0.50 ? '#EF4444' : '#CBD5E1' }}>
                      {s.dupRate !== null ? `${(s.dupRate * 100).toFixed(1)}%` : <span style={{ color: '#64748B' }}>N/A</span>}
                    </td>
                    <td style={{ padding: '12px 8px', color: s.failRate && s.failRate >= 0.25 ? '#EF4444' : '#CBD5E1' }}>
                      {s.failRate !== null ? `${(s.failRate * 100).toFixed(1)}%` : <span style={{ color: '#64748B' }}>N/A</span>}
                    </td>
                    <td style={{ padding: '12px 8px' }}>
                      <span style={{ color: statusColor, fontWeight: '700', fontSize: '11px', border: `1px solid ${statusColor}44`, padding: '2px 6px', borderRadius: '4px' }}>
                        {s.status}
                      </span>
                    </td>
                    <td style={{ padding: '12px 8px', fontWeight: '700', color: '#38BDF8' }}>
                      {s.scoreMultiplier.toFixed(2)}x
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      {/* TAB 3: ADVISORY RECOMMENDATIONS EVALUATOR */}
      {activeTab === 'recommendations' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
          <div style={{ backgroundColor: '#131D31', padding: '20px', borderRadius: '8px', border: '1px solid #1E293B' }}>
            <h3 style={{ fontSize: '16px', fontWeight: '600', color: '#F8FAFC', margin: '0 0 16px 0', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Compass size={18} color="#38BDF8" /> Advisory Recommendation Query Form
            </h3>
            <div style={{ marginBottom: '14px' }}>
              <label style={{ display: 'block', fontSize: '12px', color: '#94A3B8', marginBottom: '6px' }}>INVESTIGATION TASK TYPE</label>
              <select
                value={evalTaskType}
                onChange={e => setEvalTaskType(e.target.value)}
                style={{ width: '100%', backgroundColor: '#0B0F19', border: '1px solid #334155', borderRadius: '6px', padding: '8px 12px', color: '#F8FAFC', fontSize: '13px' }}
              >
                <option value="HISTORICAL_TELEMETRY_DIFF">HISTORICAL_TELEMETRY_DIFF (High Yield)</option>
                <option value="OFFLINE_EVIDENCE_INSPECTION">OFFLINE_EVIDENCE_INSPECTION (High Yield)</option>
                <option value="WORKFLOW_INVARIANT_EVALUATION">WORKFLOW_INVARIANT_EVALUATION (High Dup / Wasteful)</option>
                <option value="AUTHORIZED_BOUNDED_NETWORK_VALIDATION">AUTHORIZED_BOUNDED_NETWORK_VALIDATION (Network)</option>
                <option value="PARSER_NORMALIZER_REANALYSIS">PARSER_NORMALIZER_REANALYSIS (Insufficient Data)</option>
              </select>
            </div>

            <div style={{ marginBottom: '14px' }}>
              <label style={{ display: 'block', fontSize: '12px', color: '#94A3B8', marginBottom: '6px' }}>AUTHENTICATION CONTEXT</label>
              <select
                value={evalAuthContext}
                onChange={e => setEvalAuthContext(e.target.value)}
                style={{ width: '100%', backgroundColor: '#0B0F19', border: '1px solid #334155', borderRadius: '6px', padding: '8px 12px', color: '#F8FAFC', fontSize: '13px' }}
              >
                <option value="UNAUTHENTICATED">UNAUTHENTICATED</option>
                <option value="AUTHENTICATED_USER">AUTHENTICATED_USER</option>
                <option value="ADMIN_ROLE">ADMIN_ROLE</option>
              </select>
            </div>

            <div style={{ marginBottom: '20px', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <input
                type="checkbox"
                id="reqAuth"
                checked={evalRequiresAuth}
                onChange={e => setEvalRequiresAuth(e.target.checked)}
              />
              <label htmlFor="reqAuth" style={{ fontSize: '13px', color: '#CBD5E1' }}>
                Target Context Requires Authentication (Context Check)
              </label>
            </div>

            <button
              onClick={handleEvaluateRecommendation}
              disabled={isProcessing}
              style={{
                backgroundColor: '#0284C7',
                color: '#FFFFFF',
                border: 'none',
                padding: '10px 18px',
                borderRadius: '6px',
                fontWeight: '600',
                fontSize: '13px',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
              }}
            >
              {isProcessing ? <RefreshCw size={14} className="animate-spin" /> : <Play size={14} />}
              Query Advisory Recommendation
            </button>
          </div>

          <div style={{ backgroundColor: '#131D31', padding: '20px', borderRadius: '8px', border: '1px solid #1E293B' }}>
            <h3 style={{ fontSize: '16px', fontWeight: '600', color: '#F8FAFC', margin: '0 0 16px 0', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Eye size={18} color="#10B981" /> Recommendation Verdict & Rationale
            </h3>

            {evalResult ? (
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px', backgroundColor: '#0B0F19', padding: '12px 16px', borderRadius: '6px' }}>
                  <div>
                    <span style={{ fontSize: '12px', color: '#94A3B8' }}>STATUS:</span>
                    <span style={{ marginLeft: '8px', fontWeight: '700', fontSize: '14px', color: evalResult.status === 'RECOMMENDED' ? '#10B981' : evalResult.status === 'NOT_RECOMMENDED' ? '#EF4444' : '#F59E0B' }}>
                      {evalResult.status}
                    </span>
                  </div>
                  <div>
                    <span style={{ fontSize: '12px', color: '#94A3B8' }}>MULTIPLIER:</span>
                    <span style={{ marginLeft: '8px', fontWeight: '700', fontSize: '16px', color: '#38BDF8' }}>
                      {evalResult.scoreMultiplier.toFixed(2)}x
                    </span>
                  </div>
                </div>

                <div style={{ marginBottom: '12px' }}>
                  <div style={{ fontSize: '12px', color: '#94A3B8', marginBottom: '4px' }}>EXPLAINABLE RATIONALE</div>
                  <div style={{ backgroundColor: '#0B0F19', padding: '12px', borderRadius: '6px', fontSize: '13px', color: '#E2E8F0', borderLeft: '3px solid #38BDF8' }}>
                    {evalResult.rationale}
                  </div>
                </div>

                <div>
                  <div style={{ fontSize: '12px', color: '#94A3B8', marginBottom: '4px' }}>LIMITATIONS & SAFEGUARDS</div>
                  <ul style={{ margin: 0, paddingLeft: '18px', color: '#94A3B8', fontSize: '12px' }}>
                    {evalResult.limitations.map((lim, i) => (
                      <li key={i}>{lim}</li>
                    ))}
                  </ul>
                </div>
              </div>
            ) : (
              <div style={{ textAlign: 'center', padding: '40px 20px', color: '#64748B', fontSize: '13px' }}>
                Select task parameters and click "Query Advisory Recommendation" to inspect live advisory score.
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 4: POLICIES VERSIONING & ROLLBACK */}
      {activeTab === 'policies' && (
        <div style={{ backgroundColor: '#131D31', padding: '20px', borderRadius: '8px', border: '1px solid #1E293B' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
            <div>
              <h3 style={{ fontSize: '16px', fontWeight: '600', color: '#F8FAFC', margin: 0 }}>
                Versioned Strategy Recommendation Policies & Instant Rollback
              </h3>
              <p style={{ color: '#94A3B8', fontSize: '12px', margin: '4px 0 0 0' }}>
                All policy adjustments are versioned, bounded (&plusmn;0.35 max delta), and auditable with zero retroactive plan mutation.
              </p>
            </div>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            {policies.map((p, idx) => (
              <div
                key={idx}
                style={{
                  backgroundColor: '#0B0F19',
                  padding: '16px',
                  borderRadius: '6px',
                  border: p.isActive ? '1px solid #0284C7' : '1px solid #1E293B',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                    <span style={{ fontSize: '15px', fontWeight: '700', color: p.isActive ? '#38BDF8' : '#94A3B8' }}>
                      {p.version}
                    </span>
                    {p.isActive && (
                      <span style={{ backgroundColor: '#0284C7', color: '#F0F9FF', fontSize: '10px', padding: '2px 6px', borderRadius: '4px', fontWeight: '700' }}>
                        ACTIVE POLICY
                      </span>
                    )}
                  </div>

                  {!p.isActive && (
                    <button
                      onClick={() => handleRollback(p.version)}
                      disabled={isProcessing}
                      style={{
                        backgroundColor: '#334155',
                        color: '#F8FAFC',
                        border: 'none',
                        padding: '6px 12px',
                        borderRadius: '4px',
                        fontSize: '12px',
                        fontWeight: '600',
                        cursor: 'pointer',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '6px',
                      }}
                    >
                      <RotateCcw size={12} /> Rollback to {p.version}
                    </button>
                  )}
                </div>

                <div style={{ fontSize: '13px', color: '#CBD5E1', marginBottom: '6px' }}>{p.rationale}</div>
                <div style={{ fontSize: '11px', color: '#64748B', display: 'flex', gap: '16px' }}>
                  <span>Promoted by: <strong style={{ color: '#94A3B8' }}>{p.promotedBy}</strong></span>
                  <span>Previous: <strong style={{ color: '#94A3B8' }}>{p.previousVersion || 'none (baseline)'}</strong></span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 5: REPRODUCIBILITY */}
      {activeTab === 'reproducibility' && (
        <div style={{ backgroundColor: '#131D31', padding: '20px', borderRadius: '8px', border: '1px solid #1E293B' }}>
          <h3 style={{ fontSize: '16px', fontWeight: '600', color: '#F8FAFC', margin: '0 0 16px 0', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <CheckCircle size={18} color="#10B981" /> Finding Reproducibility & False-Positive Verification
          </h3>

          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px', color: '#CBD5E1' }}>
            <thead>
              <tr style={{ borderBottom: '1px solid #334155', color: '#94A3B8', textAlign: 'left', fontSize: '12px' }}>
                <th style={{ padding: '10px 8px' }}>Finding ID</th>
                <th style={{ padding: '10px 8px' }}>Invariant / Rule</th>
                <th style={{ padding: '10px 8px' }}>Verification Status</th>
                <th style={{ padding: '10px 8px' }}>Reviewer</th>
                <th style={{ padding: '10px 8px' }}>Evidence Records</th>
                <th style={{ padding: '10px 8px' }}>Review Notes</th>
              </tr>
            </thead>
            <tbody>
              {findings.map((f, idx) => {
                const sColor = f.status === 'REPRODUCED' ? '#10B981' : f.status === 'CONFIRMED_FALSE_POSITIVE' ? '#EF4444' : '#F59E0B';
                return (
                  <tr key={idx} style={{ borderBottom: '1px solid #1E293B' }}>
                    <td style={{ padding: '12px 8px', fontWeight: '700', color: '#38BDF8' }}>{f.findingId}</td>
                    <td style={{ padding: '12px 8px' }}>{f.ruleOrInvariant}</td>
                    <td style={{ padding: '12px 8px' }}>
                      <span style={{ color: sColor, fontWeight: '700', fontSize: '11px', border: `1px solid ${sColor}44`, padding: '2px 6px', borderRadius: '4px' }}>
                        {f.status}
                      </span>
                    </td>
                    <td style={{ padding: '12px 8px', color: '#94A3B8' }}>{f.reviewer}</td>
                    <td style={{ padding: '12px 8px' }}>{f.evidenceCount} verified</td>
                    <td style={{ padding: '12px 8px', color: '#94A3B8', fontSize: '12px' }}>{f.notes}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      {/* TAB 6: SAFETY */}
      {activeTab === 'safety' && (
        <div style={{ backgroundColor: '#131D31', padding: '20px', borderRadius: '8px', border: '1px solid #1E293B' }}>
          <h3 style={{ fontSize: '16px', fontWeight: '600', color: '#F8FAFC', margin: '0 0 16px 0', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <ShieldAlert size={18} color="#F59E0B" /> Anti-Poisoning & Safety Invariant Enforcement
          </h3>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px' }}>
            <div style={{ backgroundColor: '#0B0F19', padding: '16px', borderRadius: '6px', border: '1px solid #1E293B' }}>
              <div style={{ color: '#10B981', fontWeight: '700', fontSize: '13px', marginBottom: '8px' }}>
                DATA SOURCE ISOLATION
              </div>
              <p style={{ color: '#94A3B8', fontSize: '12px', lineHeight: '1.5', margin: 0 }}>
                Operational policy ranking exclusively ingests <code>REAL_INVESTIGATION</code> data. Synthetic benchmarks and test fixtures are strictly quarantined to isolated namespaces.
              </p>
            </div>

            <div style={{ backgroundColor: '#0B0F19', padding: '16px', borderRadius: '6px', border: '1px solid #1E293B' }}>
              <div style={{ color: '#38BDF8', fontWeight: '700', fontSize: '13px', marginBottom: '8px' }}>
                SECRET & TARGET REDACTION
              </div>
              <p style={{ color: '#94A3B8', fontSize: '12px', lineHeight: '1.5', margin: 0 }}>
                Raw target hostnames, URLs, authorization headers, bearer tokens, and session cookies are unconditionally redacted before generating strategy comparability keys.
              </p>
            </div>

            <div style={{ backgroundColor: '#0B0F19', padding: '16px', borderRadius: '6px', border: '1px solid #1E293B' }}>
              <div style={{ color: '#F59E0B', fontWeight: '700', fontSize: '13px', marginBottom: '8px' }}>
                IMMUTABLE AUDIT TRAIL
              </div>
              <p style={{ color: '#94A3B8', fontSize: '12px', lineHeight: '1.5', margin: 0 }}>
                Historical investigation plans, tasks, and recommendations permanently preserve their original policy version reference and are never retroactively overwritten.
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
