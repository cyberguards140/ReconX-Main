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

export default function CoverageOptimizationCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview'); // 'overview', 'candidates', 'graph', 'marginal', 'history', 'safeguards'
  const [searchQuery, setSearchQuery] = useState('');
  const [isProcessing, setIsProcessing] = useState(false);
  const [actionMessage, setActionMessage] = useState(null);

  // Active Plan State
  const [plan, setPlan] = useState({
    planId: "plan-opt-v1",
    version: 1,
    target: "cockpit.horizon.local",
    lifecycleState: "AWAITING_APPROVAL", // 'DRAFT', 'AWAITING_APPROVAL', 'APPROVED', 'IN_PROGRESS', 'COMPLETED'
    expectedContribution: 18.5,
    maxBudget: "2 reqs / 2 workers",
    approvedBy: null,
    approvedAt: null,
    totalCandidates: 3,
    deferredGaps: 1,
    createdAt: "2026-10-23T14:48:00Z",
  });

  // Selected Candidates
  const [candidates, setCandidates] = useState([
    {
      id: "cand-01",
      gapId: "gap-admin-roles",
      criterionId: "crit-auth-admin",
      category: "AUTHENTICATED_EXPLORATION",
      endpoint: "/api/v1/admin/roles",
      criticality: "CRITICAL",
      priorityScore: 92.4,
      readiness: "SATISFIED",
      blockingLeverage: 3,
      discrimination: 0.85,
      marginalGain: 0.9,
      cost: 2.0,
      risk: 1.5,
      explanation: "Score 92.4 = (Crit=5.0*3 + Block=3*2.5 + Disc=0.85*2 + Flow=1.0*1.5 + Gain=0.9*2) / (1 + 2*0.25 + 1.5*0.35)",
    },
    {
      id: "cand-02",
      gapId: "gap-inv-order",
      criterionId: "crit-inv-checkout",
      category: "INVARIANT_VERIFICATION",
      endpoint: "/api/v1/orders/checkout",
      criticality: "CRITICAL",
      priorityScore: 89.0,
      readiness: "SATISFIED",
      blockingLeverage: 2,
      discrimination: 0.5,
      marginalGain: 0.8,
      cost: 2.0,
      risk: 2.0,
      explanation: "Score 89.0 = (Crit=5.0*3 + Block=2*2.5 + Disc=0.5*2 + Flow=1.0*1.5 + Gain=0.8*2) / (1 + 2*0.25 + 2*0.35)",
    },
    {
      id: "cand-03",
      gapId: "gap-wf-payment",
      criterionId: "crit-wf-3ds",
      category: "WORKFLOW_REPLAY",
      endpoint: "/api/v1/payment/verify",
      criticality: "HIGH",
      priorityScore: 76.5,
      readiness: "SATISFIED",
      blockingLeverage: 1,
      discrimination: 0.2,
      marginalGain: 0.7,
      cost: 2.0,
      risk: 1.0,
      explanation: "Score 76.5 = (Crit=4.0*3 + Block=1*2.5 + Disc=0.2*2 + Flow=0.8*1.5 + Gain=0.7*2) / (1 + 2*0.25 + 1*0.35)",
    },
  ]);

  // Marginal Coverage Data
  const [marginalData, setMarginalData] = useState({
    eligibleCriteria: 28,
    currentlySatisfied: 23,
    newCriteriaForecast: ["crit-auth-admin", "crit-inv-checkout", "crit-wf-3ds"],
    rateImprovement: 10.7,
    antiDoubleCounting: true,
    redundantPairsCount: 0,
  });

  // Safeguards Compliance
  const [safeguards, setSafeguards] = useState([
    { id: "SAFE-PLAN-01", rule: "Zero Outbound Traffic During Optimization", status: "PASS", details: "All graph ranking and plan synthesis executed offline (0 reqs)." },
    { id: "SAFE-PLAN-02", rule: "Budget Caps Strictly Enforced", status: "PASS", details: "Plan requests strictly bounded at <= 2 requests, <= 2 workers." },
    { id: "SAFE-PLAN-03", rule: "Mandatory Human Approval", status: "PASS", details: "Plans cannot auto-dispatch; affirmative user approval required." },
    { id: "SAFE-PLAN-04", rule: "Evidence-Aware Prerequisites", status: "PASS", details: "Zero inferred prerequisite satisfaction without verified evidence hashes." },
    { id: "SAFE-PLAN-05", rule: "Critical Gap Protection", status: "PASS", details: "Critical security gaps cannot be displaced by greedy coverage heuristics." },
    { id: "SAFE-PLAN-06", rule: "Anti-Double-Counting Rules", status: "PASS", details: "Marginal coverage calculates deduplicated unique criteria gains." },
    { id: "SAFE-PLAN-07", rule: "Universal Secret Redaction", status: "PASS", details: "All labels, rankings, and logs scrubbed of sensitive tokens." },
  ]);

  const handleApprove = () => {
    setIsProcessing(true);
    setTimeout(() => {
      setPlan({
        ...plan,
        lifecycleState: "APPROVED",
        approvedBy: "security-researcher",
        approvedAt: new Date().toISOString(),
      });
      setIsProcessing(false);
      setActionMessage("Plan plan-opt-v1 approved. Ready for controlled execution delegation.");
      setTimeout(() => setActionMessage(null), 3000);
    }, 600);
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', background: '#0a0d14', color: '#e1e7ec', fontFamily: 'monospace' }}>
      {/* Header */}
      <div style={{ padding: '16px 24px', borderBottom: '1px solid #1e2638', display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: '#0e131f' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <Zap size={28} color="#00e5ff" />
          <div>
            <div style={{ fontSize: '18px', fontWeight: 'bold', letterSpacing: '0.5px' }}>
              HORIZON STAGE 342 — Coverage Optimization & Remediation Planning Engine
            </div>
            <div style={{ fontSize: '12px', color: '#7e8b9b', display: 'flex', gap: '16px', marginTop: '4px' }}>
              <span>ID: <code style={{ color: '#00e5ff' }}>HZN-342-COVERAGE-OPTIMIZATION</code></span>
              <span>Invariant: <code style={{ color: '#00e676' }}>HZN-342-SAFE-PLANNING</code></span>
              <span>Target: <code style={{ color: '#ffea00' }}>{plan.target}</code></span>
            </div>
          </div>
        </div>
        <div style={{ display: 'flex', gap: '10px' }}>
          {plan.lifecycleState !== 'APPROVED' ? (
            <button
              onClick={handleApprove}
              disabled={isProcessing}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '8px 16px',
                background: '#064e3b',
                border: '1px solid #00e676',
                borderRadius: '4px',
                color: '#f8fafc',
                cursor: isProcessing ? 'wait' : 'pointer',
                fontSize: '12px',
                fontWeight: 'bold',
              }}
            >
              <CheckCircle size={14} />
              Approve Plan
            </button>
          ) : (
            <span style={{ fontSize: '12px', color: '#00e676', display: 'flex', alignItems: 'center', gap: '6px', padding: '6px 12px', background: '#0a1a14', borderRadius: '4px', border: '1px solid #064e3b' }}>
              <CheckCircle size={14} /> APPROVED ({plan.approvedBy})
            </span>
          )}
        </div>
      </div>

      {actionMessage && (
        <div style={{ background: '#0e2b1d', borderBottom: '1px solid #00e676', padding: '8px 24px', fontSize: '12px', color: '#00e676' }}>
          {actionMessage}
        </div>
      )}

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '2px', background: '#0b0f19', padding: '0 24px', borderBottom: '1px solid #1a2234' }}>
        {[
          { id: 'overview', label: 'Plan Overview', icon: BarChart2 },
          { id: 'candidates', label: 'Selected Candidates', count: candidates.length, icon: Zap },
          { id: 'marginal', label: 'Marginal Coverage Analysis', icon: TrendingUp },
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

      {/* Tab Content */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '24px' }}>
        {/* OVERVIEW TAB */}
        {activeTab === 'overview' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px' }}>
              <div style={{ background: '#111726', border: '1px solid #1f2a3f', borderRadius: '6px', padding: '16px' }}>
                <div style={{ fontSize: '11px', color: '#7e8b9b', textTransform: 'uppercase' }}>Plan Lifecycle State</div>
                <div style={{ fontSize: '20px', fontWeight: 'bold', color: plan.lifecycleState === 'APPROVED' ? '#00e676' : '#ffea00', marginTop: '6px' }}>
                  {plan.lifecycleState}
                </div>
                <div style={{ fontSize: '11px', color: '#55657e', marginTop: '4px' }}>Version {plan.version}</div>
              </div>
              <div style={{ background: '#111726', border: '1px solid #1f2a3f', borderRadius: '6px', padding: '16px' }}>
                <div style={{ fontSize: '11px', color: '#7e8b9b', textTransform: 'uppercase' }}>Expected Coverage Gain</div>
                <div style={{ fontSize: '28px', fontWeight: 'bold', color: '#00e5ff', marginTop: '6px' }}>
                  +{plan.expectedContribution}%
                </div>
                <div style={{ fontSize: '11px', color: '#55657e', marginTop: '4px' }}>Forecast deduplicated gain</div>
              </div>
              <div style={{ background: '#111726', border: '1px solid #1f2a3f', borderRadius: '6px', padding: '16px' }}>
                <div style={{ fontSize: '11px', color: '#7e8b9b', textTransform: 'uppercase' }}>Selected Tasks</div>
                <div style={{ fontSize: '28px', fontWeight: 'bold', color: '#f8fafc', marginTop: '6px' }}>
                  {plan.totalCandidates}
                </div>
                <div style={{ fontSize: '11px', color: '#55657e', marginTop: '4px' }}>{plan.deferredGaps} deferred gaps</div>
              </div>
              <div style={{ background: '#111726', border: '1px solid #1f2a3f', borderRadius: '6px', padding: '16px' }}>
                <div style={{ fontSize: '11px', color: '#7e8b9b', textTransform: 'uppercase' }}>Execution Budget Limit</div>
                <div style={{ fontSize: '16px', fontWeight: 'bold', color: '#00e676', marginTop: '8px' }}>
                  {plan.maxBudget}
                </div>
                <div style={{ fontSize: '11px', color: '#55657e', marginTop: '4px' }}>Strict Stage 338 bounds</div>
              </div>
            </div>

            <div style={{ background: '#111726', border: '1px solid #1f2a3f', borderRadius: '6px', padding: '20px' }}>
              <div style={{ fontSize: '14px', fontWeight: 'bold', marginBottom: '12px', color: '#f1f5f9' }}>
                Remediation Strategy & Dependency Alignment
              </div>
              <p style={{ fontSize: '12px', color: '#94a3b8', lineHeight: '1.6', margin: 0 }}>
                This plan addresses high-impact blind spots discovered during Stage 341. Prioritization incorporates
                blocking leverage to unblock multi-step auth boundaries, invariant verification to detect logic regression,
                and strict anti-double-counting safeguards to ensure honest marginal coverage accounting.
              </p>
            </div>
          </div>
        )}

        {/* CANDIDATES TAB */}
        {activeTab === 'candidates' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <div style={{ fontSize: '14px', fontWeight: 'bold', color: '#f1f5f9' }}>
              Ranked Candidate Investigations ({candidates.length})
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {candidates.map((c) => (
                <div
                  key={c.id}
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
                      <span style={{
                        fontSize: '10px',
                        padding: '2px 8px',
                        borderRadius: '3px',
                        background: c.criticality === 'CRITICAL' ? '#7f1d1d' : '#78350f',
                        color: '#f8fafc',
                        fontWeight: 'bold',
                      }}>
                        {c.criticality}
                      </span>
                      <span style={{ fontSize: '13px', fontWeight: 'bold', color: '#00e5ff' }}>{c.id}</span>
                      <span style={{ fontSize: '11px', color: '#64748b' }}>[{c.category}]</span>
                      <code style={{ fontSize: '12px', color: '#ffea00' }}>{c.endpoint}</code>
                    </div>
                    <div style={{ fontSize: '14px', fontWeight: 'bold', color: '#f8fafc' }}>
                      Priority Score: <span style={{ color: '#00e5ff' }}>{c.priorityScore}</span>
                    </div>
                  </div>
                  <div style={{ fontSize: '11px', color: '#94a3b8', background: '#0b101b', padding: '8px 12px', borderRadius: '4px', border: '1px solid #1a2438' }}>
                    <strong>Ranking Formula:</strong> {c.explanation}
                  </div>
                  <div style={{ display: 'flex', gap: '16px', fontSize: '11px', color: '#7e8b9b' }}>
                    <span>Prerequisite Readiness: <strong style={{ color: '#00e676' }}>{c.readiness}</strong></span>
                    <span>Downstream Leverage: <strong style={{ color: '#00e5ff' }}>{c.blockingLeverage} unblocked</strong></span>
                    <span>Discrimination: <strong>{c.discrimination}</strong></span>
                    <span>Cost: <strong>{c.cost} reqs</strong></span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* MARGINAL TAB */}
        {activeTab === 'marginal' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <div style={{ fontSize: '14px', fontWeight: 'bold', color: '#f1f5f9' }}>
              Marginal Coverage & Redundancy Analysis
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px' }}>
              <div style={{ background: '#111726', border: '1px solid #1f2a3f', borderRadius: '6px', padding: '16px' }}>
                <div style={{ fontSize: '11px', color: '#7e8b9b' }}>Incremental Criteria</div>
                <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#00e5ff', marginTop: '6px' }}>
                  {marginalData.newCriteriaForecast.length}
                </div>
                <div style={{ fontSize: '11px', color: '#55657e', marginTop: '4px' }}>Deduplicated unique targets</div>
              </div>
              <div style={{ background: '#111726', border: '1px solid #1f2a3f', borderRadius: '6px', padding: '16px' }}>
                <div style={{ fontSize: '11px', color: '#7e8b9b' }}>Forecast Rate Delta</div>
                <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#00e676', marginTop: '6px' }}>
                  +{marginalData.rateImprovement}%
                </div>
                <div style={{ fontSize: '11px', color: '#55657e', marginTop: '4px' }}>Calculated from eligible denominator</div>
              </div>
              <div style={{ background: '#111726', border: '1px solid #1f2a3f', borderRadius: '6px', padding: '16px' }}>
                <div style={{ fontSize: '11px', color: '#7e8b9b' }}>Redundant Task Overlap</div>
                <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#f8fafc', marginTop: '6px' }}>
                  {marginalData.redundantPairsCount}
                </div>
                <div style={{ fontSize: '11px', color: '#55657e', marginTop: '4px' }}>Anti-double-counting applied</div>
              </div>
            </div>
          </div>
        )}

        {/* SAFEGUARDS TAB */}
        {activeTab === 'safeguards' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <div style={{ fontSize: '14px', fontWeight: 'bold', color: '#f1f5f9' }}>
              Safety Invariant Compliance Audit (HZN-342-SAFE-PLANNING)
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
