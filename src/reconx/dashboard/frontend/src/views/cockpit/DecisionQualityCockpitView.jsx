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
  Compass,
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

export default function DecisionQualityCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('quadrant'); // 'quadrant', 'dimensions', 'counterfactuals', 'calibration', 'regret', 'reviews'
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedDecisionId, setSelectedDecisionId] = useState('dec-snap-84920');

  // KPI metadata
  const [kpiStats] = useState({
    stageId: 'HZN-357-DECISION-QUALITY',
    safetyInvariant: 'HZN-357-SAFE-CALIBRATION',
    maxOfflineRequestsBudget: 0,
    executionAuthorized: false,
    evaluatedDecisions: 12,
    wellSupportedCount: 8,
    resultingBiasDetected: 2,
    unmeritedLuckCount: 1,
    activeProposals: 3,
    brierScore: 0.114,
  });

  // Mock decision records for 2-axis quadrant
  const [decisions] = useState([
    {
      decisionId: 'dec-snap-84920',
      incidentId: 'INC-2026-8812',
      strategy: 'strat-quarantine-lateral-creds',
      qualityState: 'well_supported_at_decision_time',
      quadrant: 'good_decision_favorable_outcome',
      realizedOutcome: 'verified_recovery',
      passedDimensions: 10,
      confidence: 0.85,
      brierContribution: 0.022,
      rationale: 'Quarantined lateral tokens based on multi-source credential access logs.',
    },
    {
      decisionId: 'dec-snap-84921',
      incidentId: 'INC-2026-8814',
      strategy: 'strat-isolate-endpoint',
      qualityState: 'well_supported_at_decision_time',
      quadrant: 'good_decision_unfavorable_outcome',
      realizedOutcome: 'failed_external_recurrence',
      passedDimensions: 9,
      confidence: 0.80,
      brierContribution: 0.640,
      rationale: 'Sound isolation rationale, but secondary external zero-day triggered uncontained recurrence.',
    },
    {
      decisionId: 'dec-snap-84922',
      incidentId: 'INC-2026-8819',
      strategy: 'strat-soft-restart',
      qualityState: 'overconfident_recommendation',
      quadrant: 'poor_decision_favorable_outcome',
      realizedOutcome: 'effective_stochastic_luck',
      passedDimensions: 4,
      confidence: 0.95,
      brierContribution: 0.002,
      rationale: 'Single unverified hash used to claim 95% confidence; lucked into benign transient crash.',
    },
    {
      decisionId: 'dec-snap-84923',
      incidentId: 'INC-2026-8825',
      strategy: 'strat-bypass-containment',
      qualityState: 'constraint_violation',
      quadrant: 'poor_decision_unfavorable_outcome',
      realizedOutcome: 'failed_cost_overrun',
      passedDimensions: 2,
      confidence: 0.40,
      brierContribution: 0.160,
      rationale: 'Selected strategy violated resource budget ceiling and omitted mandatory isolation.',
    },
  ]);

  // Selected decision detail
  const currentDecision = decisions.find((d) => d.decisionId === selectedDecisionId) || decisions[0];

  return (
    <div className="cockpit-container" style={{ padding: '24px', background: '#0a0d14', color: '#f0f4fc', minHeight: '100vh', fontFamily: 'system-ui, sans-serif' }}>
      {/* Top Banner */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px', borderBottom: '1px solid #1a2234', paddingBottom: '16px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <Compass size={28} color="#38bdf8" />
            <h1 style={{ fontSize: '22px', fontWeight: 700, margin: 0 }}>
              Decision Quality Auditing & Counterfactual Calibration
            </h1>
            <span style={{ fontSize: '11px', background: 'rgba(56, 189, 248, 0.15)', color: '#38bdf8', padding: '3px 8px', borderRadius: '4px', border: '1px solid rgba(56, 189, 248, 0.3)' }}>
              {kpiStats.stageId}
            </span>
            <span style={{ fontSize: '11px', background: 'rgba(34, 197, 94, 0.15)', color: '#22c55e', padding: '3px 8px', borderRadius: '4px', border: '1px solid rgba(34, 197, 94, 0.3)' }}>
              LOCAL ADVISORY ONLY
            </span>
          </div>
          <p style={{ margin: '6px 0 0 0', color: '#94a3b8', fontSize: '13px' }}>
            Retrospective decision evaluation separating process soundness from resulting bias and stochastic luck.
          </p>
        </div>

        {/* Safety Invariant Badges */}
        <div style={{ display: 'flex', gap: '12px' }}>
          <div style={{ background: '#131b2e', border: '1px solid #233354', padding: '8px 12px', borderRadius: '6px', textAlign: 'right' }}>
            <div style={{ fontSize: '10px', color: '#64748b', textTransform: 'uppercase' }}>Safety Invariant</div>
            <div style={{ fontSize: '12px', fontWeight: 600, color: '#f8fafc' }}>{kpiStats.safetyInvariant}</div>
          </div>
          <div style={{ background: '#131b2e', border: '1px solid #233354', padding: '8px 12px', borderRadius: '6px', textAlign: 'right' }}>
            <div style={{ fontSize: '10px', color: '#64748b', textTransform: 'uppercase' }}>Execution Authorized</div>
            <div style={{ fontSize: '12px', fontWeight: 600, color: '#ef4444' }}>False (Advisory)</div>
          </div>
          <div style={{ background: '#131b2e', border: '1px solid #233354', padding: '8px 12px', borderRadius: '6px', textAlign: 'right' }}>
            <div style={{ fontSize: '10px', color: '#64748b', textTransform: 'uppercase' }}>Offline Budget</div>
            <div style={{ fontSize: '12px', fontWeight: 600, color: '#22c55e' }}>0 Requests (Pure Local)</div>
          </div>
        </div>
      </div>

      {/* KPI Stats Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: '16px', marginBottom: '24px' }}>
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#9ca3af', marginBottom: '4px' }}>Evaluated Decisions</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#f9fafb' }}>{kpiStats.evaluatedDecisions}</div>
          <div style={{ fontSize: '11px', color: '#10b981', marginTop: '4px' }}>100% Cryptographically Sealed</div>
        </div>

        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#9ca3af', marginBottom: '4px' }}>Well Supported Process</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#38bdf8' }}>{kpiStats.wellSupportedCount}</div>
          <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px' }}>Passed &ge; 9 Dimensions</div>
        </div>

        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#9ca3af', marginBottom: '4px' }}>Anti-Resulting Bias (Good &rarr; Bad)</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#f59e0b' }}>{kpiStats.resultingBiasDetected}</div>
          <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px' }}>Sound Process Despite Failure</div>
        </div>

        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#9ca3af', marginBottom: '4px' }}>Unmerited Luck (Poor &rarr; Good)</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#ec4899' }}>{kpiStats.unmeritedLuckCount}</div>
          <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px' }}>Flawed Process Succeeded By Chance</div>
        </div>

        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#9ca3af', marginBottom: '4px' }}>Calibration Brier Score</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#a855f7' }}>{kpiStats.brierScore}</div>
          <div style={{ fontSize: '11px', color: '#10b981', marginTop: '4px' }}>Well Calibrated (&lt; 0.15)</div>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div style={{ display: 'flex', borderBottom: '1px solid #1f2937', marginBottom: '20px' }}>
        {[
          { id: 'quadrant', label: '2-Axis Outcome Matrix', icon: Scale },
          { id: 'dimensions', label: '10-Dimension Scorecard', icon: Award },
          { id: 'counterfactuals', label: 'Counterfactual Explorer', icon: GitBranch },
          { id: 'calibration', label: 'Calibration & Brier Auditing', icon: BarChart2 },
          { id: 'regret', label: 'Regret & Opportunity Cost', icon: TrendingDown },
          { id: 'reviews', label: 'Human Oversight & Proposals', icon: BookOpen },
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
                padding: '10px 18px',
                background: 'transparent',
                border: 'none',
                borderBottom: isActive ? '2px solid #38bdf8' : '2px solid transparent',
                color: isActive ? '#38bdf8' : '#94a3b8',
                fontSize: '13px',
                fontWeight: isActive ? 600 : 500,
                cursor: 'pointer',
              }}
            >
              <Icon size={16} />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab 1: 2-Axis Decision vs Realized Outcome Quadrant Matrix */}
      {activeTab === 'quadrant' && (
        <div>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px', marginBottom: '24px' }}>
            {/* Top-Left: Good Decision + Favorable Outcome */}
            <div style={{ background: '#0e1e1a', border: '1px solid #14532d', borderRadius: '8px', padding: '20px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                <span style={{ fontSize: '14px', fontWeight: 700, color: '#4ade80' }}>
                  Good Decision &times; Favorable Outcome
                </span>
                <span style={{ fontSize: '11px', background: '#166534', color: '#dcfce7', padding: '2px 8px', borderRadius: '4px' }}>
                  Sound Process &bull; Favorable Recovery
                </span>
              </div>
              <p style={{ fontSize: '12px', color: '#86efac', margin: '0 0 12px 0' }}>
                Decisions thoroughly supported by decision-time evidence where the containment/recovery plan verified successfully.
              </p>
              <div style={{ background: '#064e3b', borderRadius: '6px', padding: '10px', fontSize: '12px', color: '#f0fdf4' }}>
                <strong>dec-snap-84920:</strong> {decisions[0].strategy} (Confidence: 85%) &mdash; Verified Recovery
              </div>
            </div>

            {/* Top-Right: Good Decision + Unfavorable Outcome (Resulting Bias Guard) */}
            <div style={{ background: '#241a0b', border: '1px solid #78350f', borderRadius: '8px', padding: '20px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                <span style={{ fontSize: '14px', fontWeight: 700, color: '#fde047' }}>
                  Good Decision &times; Unfavorable Outcome
                </span>
                <span style={{ fontSize: '11px', background: '#92400e', color: '#fef3c7', padding: '2px 8px', borderRadius: '4px' }}>
                  Anti-Resulting Bias
                </span>
              </div>
              <p style={{ fontSize: '12px', color: '#fde68a', margin: '0 0 12px 0' }}>
                Exemplary decision process that yielded an unfavorable outcome due to stochastic noise, low-probability contingencies, or external recurrence.
              </p>
              <div style={{ background: '#451a03', borderRadius: '6px', padding: '10px', fontSize: '12px', color: '#fffbeb' }}>
                <strong>dec-snap-84921:</strong> {decisions[1].strategy} (Confidence: 80%) &mdash; Secondary zero-day recurrence
              </div>
            </div>

            {/* Bottom-Left: Poor Decision + Favorable Outcome (Unmerited Luck) */}
            <div style={{ background: '#240f1a', border: '1px solid #831843', borderRadius: '8px', padding: '20px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                <span style={{ fontSize: '14px', fontWeight: 700, color: '#f472b6' }}>
                  Poor Decision &times; Favorable Outcome
                </span>
                <span style={{ fontSize: '11px', background: '#9d174d', color: '#fce7f3', padding: '2px 8px', borderRadius: '4px' }}>
                  Unmerited Luck
                </span>
              </div>
              <p style={{ fontSize: '12px', color: '#fbcfe8', margin: '0 0 12px 0' }}>
                Flawed decision process (overconfidence, omitted alternatives, missing evidence) that happened to succeed purely by chance.
              </p>
              <div style={{ background: '#500724', borderRadius: '6px', padding: '10px', fontSize: '12px', color: '#fff1f2' }}>
                <strong>dec-snap-84922:</strong> {decisions[2].strategy} (Claimed: 95%, Passed 4/10) &mdash; Benign crash recovered
              </div>
            </div>

            {/* Bottom-Right: Poor Decision + Unfavorable Outcome */}
            <div style={{ background: '#261214', border: '1px solid #7f1d1d', borderRadius: '8px', padding: '20px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                <span style={{ fontSize: '14px', fontWeight: 700, color: '#f87171' }}>
                  Poor Decision &times; Unfavorable Outcome
                </span>
                <span style={{ fontSize: '11px', background: '#991b1b', color: '#fee2e2', padding: '2px 8px', borderRadius: '4px' }}>
                  Process Defect &amp; Failure
                </span>
              </div>
              <p style={{ fontSize: '12px', color: '#fca5a5', margin: '0 0 12px 0' }}>
                Flawed decision process that failed due to foreseeable constraints, unevaluated alternatives, or ignored risks.
              </p>
              <div style={{ background: '#450a0a', borderRadius: '6px', padding: '10px', fontSize: '12px', color: '#fef2f2' }}>
                <strong>dec-snap-84923:</strong> {decisions[3].strategy} &mdash; Budget exceeded and containment failed
              </div>
            </div>
          </div>

          {/* Decision List Table */}
          <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
            <h3 style={{ fontSize: '14px', fontWeight: 600, margin: '0 0 16px 0', color: '#e2e8f0' }}>
              Recorded Decision Snapshots &amp; Classification
            </h3>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '12px' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid #1f2937', color: '#94a3b8', textAlign: 'left' }}>
                  <th style={{ padding: '8px' }}>Decision ID</th>
                  <th style={{ padding: '8px' }}>Incident ID</th>
                  <th style={{ padding: '8px' }}>Selected Strategy</th>
                  <th style={{ padding: '8px' }}>Process Quality State</th>
                  <th style={{ padding: '8px' }}>Quadrant</th>
                  <th style={{ padding: '8px' }}>Realized Outcome</th>
                  <th style={{ padding: '8px' }}>Confidence</th>
                  <th style={{ padding: '8px' }}>Action</th>
                </tr>
              </thead>
              <tbody>
                {decisions.map((d) => (
                  <tr key={d.decisionId} style={{ borderBottom: '1px solid #1f2937', background: d.decisionId === selectedDecisionId ? '#1e293b' : 'transparent' }}>
                    <td style={{ padding: '8px', color: '#38bdf8', fontWeight: 600 }}>{d.decisionId}</td>
                    <td style={{ padding: '8px', color: '#94a3b8' }}>{d.incidentId}</td>
                    <td style={{ padding: '8px', color: '#e2e8f0' }}>{d.strategy}</td>
                    <td style={{ padding: '8px' }}>
                      <span style={{ padding: '2px 6px', borderRadius: '4px', background: '#334155', color: '#e2e8f0' }}>
                        {d.qualityState}
                      </span>
                    </td>
                    <td style={{ padding: '8px', color: '#cbd5e1' }}>{d.quadrant}</td>
                    <td style={{ padding: '8px', color: '#cbd5e1' }}>{d.realizedOutcome}</td>
                    <td style={{ padding: '8px', color: '#fbbf24' }}>{(d.confidence * 100).toFixed(0)}%</td>
                    <td style={{ padding: '8px' }}>
                      <button
                        onClick={() => setSelectedDecisionId(d.decisionId)}
                        style={{ padding: '4px 8px', background: '#0284c7', color: '#fff', border: 'none', borderRadius: '4px', cursor: 'pointer', fontSize: '11px' }}
                      >
                        Inspect
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab 2: 10-Dimension Scorecard */}
      {activeTab === 'dimensions' && (
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '20px' }}>
          <div style={{ marginBottom: '16px' }}>
            <h3 style={{ fontSize: '16px', fontWeight: 600, margin: '0 0 6px 0', color: '#f8fafc' }}>
              Standardized 10-Dimension Decision Quality Scorecard &mdash; {currentDecision.decisionId}
            </h3>
            <p style={{ fontSize: '13px', color: '#94a3b8', margin: 0 }}>
              Evaluated strictly against decision-time knowledge cutoff without look-ahead bias.
            </p>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px' }}>
            {[
              { dim: 'Evidence Adequacy', desc: 'At least 1 verified cryptographic hash and plausible root causes present at decision time.', passed: true },
              { dim: 'Eligibility Correctness', desc: 'Strategy complied with catalog eligibility and exclusion rules.', passed: true },
              { dim: 'Context Fit', desc: 'Selected strategy properly addressed the observed incident context and severity.', passed: true },
              { dim: 'Constraint Compliance', desc: 'Estimated latency and resource expenditures remained strictly within budget ceilings.', passed: currentDecision.qualityState !== 'constraint_violation' },
              { dim: 'Alternative Consideration', desc: 'Viable counterfactual candidate strategies were systematically identified and evaluated.', passed: true },
              { dim: 'Risk Awareness', desc: 'Operational side effects, disruption potential, and recurrence risks were explicitly documented.', passed: true },
              { dim: 'Uncertainty Calibration', desc: 'Claimed recommendation strength matched empirical evidence without overconfidence.', passed: currentDecision.qualityState !== 'overconfident_recommendation' },
              { dim: 'Verification Readiness', desc: 'Predefined containment and recovery verification criteria bound prior to execution.', passed: true },
              { dim: 'Decision Traceability', desc: 'SHA-256 sealed snapshot with uncorrupted provenance and policy version reference.', passed: true },
              { dim: 'Outcome Interpretation', desc: 'Post-incident analysis decoupled from resulting bias and stochastic outcomes.', passed: true },
            ].map((d, idx) => (
              <div key={idx} style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '6px', padding: '14px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                  <span style={{ fontSize: '13px', fontWeight: 600, color: '#e2e8f0' }}>{idx + 1}. {d.dim}</span>
                  {d.passed ? (
                    <span style={{ display: 'flex', alignItems: 'center', gap: '4px', color: '#22c55e', fontSize: '11px', fontWeight: 600 }}>
                      <CheckCircle size={14} /> PASSED
                    </span>
                  ) : (
                    <span style={{ display: 'flex', alignItems: 'center', gap: '4px', color: '#ef4444', fontSize: '11px', fontWeight: 600 }}>
                      <XCircle size={14} /> DEFECT
                    </span>
                  )}
                </div>
                <p style={{ fontSize: '11px', color: '#94a3b8', margin: 0 }}>{d.desc}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab 3: Counterfactual Explorer */}
      {activeTab === 'counterfactuals' && (
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '20px' }}>
          <div style={{ marginBottom: '16px' }}>
            <h3 style={{ fontSize: '16px', fontWeight: 600, margin: '0 0 6px 0', color: '#f8fafc' }}>
              Counterfactual Strategy Explorer
            </h3>
            <p style={{ fontSize: '13px', color: '#94a3b8', margin: 0 }}>
              Analytical evaluation of what might have happened under feasible alternative response options.
            </p>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px' }}>
            <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '6px', padding: '16px' }}>
              <div style={{ fontSize: '12px', color: '#38bdf8', fontWeight: 600, marginBottom: '4px' }}>Alternative Option A</div>
              <div style={{ fontSize: '14px', fontWeight: 700, color: '#f8fafc', marginBottom: '8px' }}>strat-credential-revocation</div>
              <div style={{ fontSize: '12px', color: '#cbd5e1', marginBottom: '8px' }}>
                Outcome: <span style={{ color: '#22c55e' }}>Observed Comparable Support</span>
              </div>
              <div style={{ fontSize: '12px', color: '#94a3b8' }}>Estimated Recovery: <strong>92%</strong></div>
              <div style={{ fontSize: '12px', color: '#94a3b8' }}>Latency: <strong>45s</strong></div>
              <div style={{ marginTop: '12px', fontSize: '11px', color: '#64748b' }}>
                Evidentiary Basis: Matched historical incident profile (similarity &gt; 0.90).
              </div>
            </div>

            <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '6px', padding: '16px' }}>
              <div style={{ fontSize: '12px', color: '#38bdf8', fontWeight: 600, marginBottom: '4px' }}>Alternative Option B</div>
              <div style={{ fontSize: '14px', fontWeight: 700, color: '#f8fafc', marginBottom: '8px' }}>strat-full-container-rebuild</div>
              <div style={{ fontSize: '12px', color: '#cbd5e1', marginBottom: '8px' }}>
                Outcome: <span style={{ color: '#38bdf8' }}>Simulated Estimate</span>
              </div>
              <div style={{ fontSize: '12px', color: '#94a3b8' }}>Estimated Recovery: <strong>98%</strong></div>
              <div style={{ fontSize: '12px', color: '#94a3b8' }}>Latency: <strong>180s</strong> (High Cost)</div>
              <div style={{ marginTop: '12px', fontSize: '11px', color: '#64748b' }}>
                Evidentiary Basis: Controlled offline replay harness.
              </div>
            </div>

            <div style={{ background: '#0f172a', border: '1px solid #7f1d1d', borderRadius: '6px', padding: '16px' }}>
              <div style={{ fontSize: '12px', color: '#ef4444', fontWeight: 600, marginBottom: '4px' }}>Alternative Option C</div>
              <div style={{ fontSize: '14px', fontWeight: 700, color: '#f8fafc', marginBottom: '8px' }}>strat-unbounded-wipe</div>
              <div style={{ fontSize: '12px', color: '#cbd5e1', marginBottom: '8px' }}>
                Outcome: <span style={{ color: '#ef4444' }}>Blocked by Constraints</span>
              </div>
              <div style={{ fontSize: '12px', color: '#ef4444' }}>Safety Invariant Violation</div>
              <div style={{ marginTop: '12px', fontSize: '11px', color: '#f87171' }}>
                Hard constraint: Unbounded wipe prohibited by lab safety policy.
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tab 4: Calibration & Brier Auditing */}
      {activeTab === 'calibration' && (
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '20px' }}>
          <div style={{ marginBottom: '16px' }}>
            <h3 style={{ fontSize: '16px', fontWeight: 600, margin: '0 0 6px 0', color: '#f8fafc' }}>
              Confidence Calibration &amp; Brier Score Analysis
            </h3>
            <p style={{ fontSize: '13px', color: '#94a3b8', margin: 0 }}>
              Statistical alignment between claimed recommendation confidence and empirical recovery outcomes.
            </p>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 2fr', gap: '20px' }}>
            <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '6px', padding: '16px' }}>
              <h4 style={{ fontSize: '13px', fontWeight: 600, color: '#e2e8f0', margin: '0 0 12px 0' }}>Calibration Metrics</h4>
              <div style={{ marginBottom: '12px' }}>
                <div style={{ fontSize: '11px', color: '#94a3b8' }}>Overall Brier Score</div>
                <div style={{ fontSize: '20px', fontWeight: 700, color: '#10b981' }}>0.114</div>
                <div style={{ fontSize: '10px', color: '#64748b' }}>Ideal is 0.0 (perfect certainty &amp; accuracy)</div>
              </div>
              <div style={{ marginBottom: '12px' }}>
                <div style={{ fontSize: '11px', color: '#94a3b8' }}>Log Loss (Cross-Entropy)</div>
                <div style={{ fontSize: '20px', fontWeight: 700, color: '#38bdf8' }}>0.342</div>
              </div>
              <div>
                <div style={{ fontSize: '11px', color: '#94a3b8' }}>Sample Size (N)</div>
                <div style={{ fontSize: '20px', fontWeight: 700, color: '#f8fafc' }}>12</div>
                <div style={{ fontSize: '10px', color: '#10b981' }}>Exceeds minimal robust threshold (N &ge; 10)</div>
              </div>
            </div>

            <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '6px', padding: '16px' }}>
              <h4 style={{ fontSize: '13px', fontWeight: 600, color: '#e2e8f0', margin: '0 0 12px 0' }}>Binned Reliability Table</h4>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '12px' }}>
                <thead>
                  <tr style={{ borderBottom: '1px solid #334155', color: '#94a3b8', textAlign: 'left' }}>
                    <th style={{ padding: '6px' }}>Confidence Bin</th>
                    <th style={{ padding: '6px' }}>Sample Count</th>
                    <th style={{ padding: '6px' }}>Mean Confidence</th>
                    <th style={{ padding: '6px' }}>Empirical Recovery Rate</th>
                    <th style={{ padding: '6px' }}>Calibration Gap</th>
                  </tr>
                </thead>
                <tbody>
                  {[
                    { bin: '[0.00, 0.20]', count: 1, mean: '15.0%', empirical: '0.0%', gap: '+15.0%' },
                    { bin: '[0.20, 0.40]', count: 2, mean: '32.5%', empirical: '50.0%', gap: '-17.5%' },
                    { bin: '[0.40, 0.60]', count: 2, mean: '52.0%', empirical: '50.0%', gap: '+2.0%' },
                    { bin: '[0.60, 0.80]', count: 4, mean: '72.5%', empirical: '75.0%', gap: '-2.5%' },
                    { bin: '[0.80, 1.00]', count: 3, mean: '89.0%', empirical: '100.0%', gap: '-11.0%' },
                  ].map((row, i) => (
                    <tr key={i} style={{ borderBottom: '1px solid #1e293b' }}>
                      <td style={{ padding: '6px', color: '#38bdf8' }}>{row.bin}</td>
                      <td style={{ padding: '6px', color: '#cbd5e1' }}>{row.count}</td>
                      <td style={{ padding: '6px', color: '#cbd5e1' }}>{row.mean}</td>
                      <td style={{ padding: '6px', color: '#22c55e' }}>{row.empirical}</td>
                      <td style={{ padding: '6px', color: row.gap.startsWith('+') ? '#f59e0b' : '#38bdf8' }}>{row.gap}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* Tab 5: Regret & Opportunity Cost */}
      {activeTab === 'regret' && (
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '20px' }}>
          <div style={{ marginBottom: '16px' }}>
            <h3 style={{ fontSize: '16px', fontWeight: 600, margin: '0 0 6px 0', color: '#f8fafc' }}>
              Decision Regret &amp; Opportunity Cost Analysis
            </h3>
            <p style={{ fontSize: '13px', color: '#94a3b8', margin: 0 }}>
              Causal-guarded comparison against counterfactuals requiring matched context and confounder control.
            </p>
          </div>

          <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '6px', padding: '16px', marginBottom: '16px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#eab308', marginBottom: '8px' }}>
              <AlertTriangle size={16} />
              <strong style={{ fontSize: '13px' }}>Threat T4 Guard: Spurious Causal Attribution Shield</strong>
            </div>
            <p style={{ fontSize: '12px', color: '#cbd5e1', margin: 0 }}>
              Differences in observed outcomes across disparate incident contexts are strictly classified as{' '}
              <code style={{ background: '#1e293b', padding: '2px 4px', borderRadius: '3px' }}>confounded_comparison</code> and cannot be attributed solely to strategy choice without controlling for incident severity and blast radius.
            </p>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px' }}>
            <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '6px', padding: '16px' }}>
              <div style={{ fontSize: '12px', color: '#22c55e', fontWeight: 600 }}>Clean Comparative Match</div>
              <h4 style={{ fontSize: '14px', margin: '4px 0 8px 0', color: '#f8fafc' }}>Recovery Rate Regret: +12%</h4>
              <p style={{ fontSize: '11px', color: '#94a3b8', margin: '0 0 8px 0' }}>
                Alternative strategy (credential revocation) in identical high-criticality token leak context achieved 92% recovery vs selected 80%.
              </p>
              <div style={{ fontSize: '11px', color: '#38bdf8' }}>Classification: observed_comparative_difference</div>
            </div>

            <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '6px', padding: '16px' }}>
              <div style={{ fontSize: '12px', color: '#f59e0b', fontWeight: 600 }}>Confounded Comparison</div>
              <h4 style={{ fontSize: '14px', margin: '4px 0 8px 0', color: '#f8fafc' }}>Regret Not Estimable</h4>
              <p style={{ fontSize: '11px', color: '#94a3b8', margin: '0 0 8px 0' }}>
                Workload peak traffic differed by 400% between incident cohorts. Direct causal attribution blocked.
              </p>
              <div style={{ fontSize: '11px', color: '#f59e0b' }}>Classification: confounded_comparison</div>
            </div>
          </div>
        </div>
      )}

      {/* Tab 6: Human Oversight & Proposals */}
      {activeTab === 'reviews' && (
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '20px' }}>
          <div style={{ marginBottom: '16px' }}>
            <h3 style={{ fontSize: '16px', fontWeight: 600, margin: '0 0 6px 0', color: '#f8fafc' }}>
              Human Review Oversight &amp; 14-State Improvement Proposals
            </h3>
            <p style={{ fontSize: '13px', color: '#94a3b8', margin: 0 }}>
              Operator dispositions, immutable dispute preservation, and offline-validated recommendation logic proposals.
            </p>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
            <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '6px', padding: '16px' }}>
              <h4 style={{ fontSize: '13px', fontWeight: 600, color: '#e2e8f0', margin: '0 0 12px 0' }}>Recent Human Reviews</h4>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                <div style={{ background: '#1e293b', borderRadius: '6px', padding: '10px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', marginBottom: '4px' }}>
                    <strong style={{ color: '#38bdf8' }}>Reviewer: lead_analyst</strong>
                    <span style={{ color: '#22c55e' }}>accept_as_reasonable</span>
                  </div>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>
                    Decision was well supported by available decision-time evidence. No process defects found.
                  </div>
                </div>

                <div style={{ background: '#1e293b', borderRadius: '6px', padding: '10px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', marginBottom: '4px' }}>
                    <strong style={{ color: '#38bdf8' }}>Reviewer: auditor_jane</strong>
                    <span style={{ color: '#f59e0b' }}>flag_decision_process_defect</span>
                  </div>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>
                    Candidate set was incomplete; containment was not considered under high severity.
                  </div>
                </div>
              </div>
            </div>

            <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '6px', padding: '16px' }}>
              <h4 style={{ fontSize: '13px', fontWeight: 600, color: '#e2e8f0', margin: '0 0 12px 0' }}>Active Improvement Proposals</h4>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                <div style={{ background: '#1e293b', borderRadius: '6px', padding: '10px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', marginBottom: '4px' }}>
                    <strong style={{ color: '#f8fafc' }}>prop-severity-latency-60s</strong>
                    <span style={{ color: '#38bdf8', padding: '2px 6px', background: '#0f172a', borderRadius: '4px' }}>approval_required</span>
                  </div>
                  <div style={{ fontSize: '11px', color: '#cbd5e1', marginBottom: '4px' }}>
                    Cap latency ceiling to 60s for CRITICAL severity incidents.
                  </div>
                  <div style={{ fontSize: '10px', color: '#10b981' }}>
                    &check; Offline Regression Tests Passed &bull; Modifies Production Rules Directly: False
                  </div>
                </div>

                <div style={{ background: '#1e293b', borderRadius: '6px', padding: '10px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', marginBottom: '4px' }}>
                    <strong style={{ color: '#f8fafc' }}>prop-sparse-evidence-calibration</strong>
                    <span style={{ color: '#eab308', padding: '2px 6px', background: '#0f172a', borderRadius: '4px' }}>under_evaluation</span>
                  </div>
                  <div style={{ fontSize: '11px', color: '#cbd5e1', marginBottom: '4px' }}>
                    Flag sparse evidence (&le;1 hash) with confidence &gt;0.8 as overconfident.
                  </div>
                  <div style={{ fontSize: '10px', color: '#94a3b8' }}>
                    Running offline benchmark replay across 15 historical incident fixtures.
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
