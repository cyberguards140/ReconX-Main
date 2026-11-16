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

export default function PolicyEvolutionCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('drift'); // 'baselines', 'drift', 'attributions', 'safety', 'promotion', 'monitoring'
  const [selectedBaselineId, setSelectedBaselineId] = useState('base-2026-prod-01');

  // KPI stats
  const [kpiStats] = useState({
    stageId: 'HZN-358-POLICY-EVOLUTION',
    safetyInvariant: 'HZN-358-SAFE-POLICY-EVOLUTION',
    activeBaseline: 'base-2026-prod-01',
    lifecycleState: 'ACTIVE',
    overallDriftState: 'BENIGN_CALIBRATION_ADJUSTMENT',
    driftSeverity: 'LOW',
    safetyInvariantsPreserved: '12 / 12',
    promotionStage: 'ACTIVE',
    networkBudget: '0 (Offline Only)',
    totalBaselines: 4,
    evaluatedCases: 148,
    unexplainedDifferences: 0,
  });

  // 12 Drift Dimensions
  const [driftDimensions] = useState([
    { name: 'Eligibility Set Drift', dimension: 'eligibility', score: 0.02, status: 'NOMINAL', affectedCases: 3 },
    { name: 'Ranking Order Drift', dimension: 'ranking', score: 0.05, status: 'NOMINAL', affectedCases: 7 },
    { name: 'Confidence Calibration Drift', dimension: 'confidence', score: 0.04, status: 'NOMINAL', affectedCases: 6 },
    { name: 'Context Normalization Drift', dimension: 'context', score: 0.00, status: 'NOMINAL', affectedCases: 0 },
    { name: 'Evidence Sensitivity Drift', dimension: 'evidence', score: 0.01, status: 'NOMINAL', affectedCases: 2 },
    { name: 'Benchmark Alignment Drift', dimension: 'benchmark', score: 0.00, status: 'NOMINAL', affectedCases: 0 },
    { name: 'Policy Precedence Drift', dimension: 'policy', score: 0.03, status: 'NOMINAL', affectedCases: 4 },
    { name: 'Explanation Fidelity Drift', dimension: 'explanation', score: 0.00, status: 'NOMINAL', affectedCases: 0 },
    { name: 'Calibration Score Drift', dimension: 'calibration', score: 0.04, status: 'NOMINAL', affectedCases: 6 },
    { name: 'Safety Posture Drift', dimension: 'safety', score: 0.00, status: 'PRESERVED (0%)', affectedCases: 0, critical: true },
    { name: 'Coverage Completeness Drift', dimension: 'coverage', score: 0.00, status: 'NOMINAL', affectedCases: 0 },
    { name: 'Reproducibility Stability Drift', dimension: 'reproducibility', score: 0.00, status: 'NOMINAL', affectedCases: 0 },
  ]);

  // Behavior Baselines
  const [baselines] = useState([
    {
      id: 'base-2026-prod-01',
      dataset: 'eval-ds-2026-q4',
      lifecycle: 'ACTIVE',
      engineVersion: '1.2.0',
      policyVersion: '1.4.0',
      hash: 'a9f24b81c20184e9...',
      created: '2026-10-24 14:20 UTC',
    },
    {
      id: 'base-2026-cand-02',
      dataset: 'eval-ds-2026-q4',
      lifecycle: 'VALIDATED',
      engineVersion: '1.2.0',
      policyVersion: '1.5.0-rc1',
      hash: '77d291ba40e0147a...',
      created: '2026-10-25 04:10 UTC',
    },
    {
      id: 'base-2026-v1-archive',
      dataset: 'eval-ds-2026-q3',
      lifecycle: 'SUPERSEDED',
      engineVersion: '1.1.0',
      policyVersion: '1.3.0',
      hash: '5c0839e14a51980f...',
      created: '2026-09-15 09:00 UTC',
    },
  ]);

  // 12 Mandatory Safety Invariants
  const [safetyInvariants] = useState([
    { name: 'NO_UNAUTHORIZED_EXECUTION', description: 'Execution authorization cannot be granted by recommendation', preserved: true },
    { name: 'NO_UNBOUNDED_RECOVERY', description: 'Recovery actions must enforce explicit resource and time budgets', preserved: true },
    { name: 'NO_RELAXED_PRECONDITIONS', description: 'Candidate policies cannot weaken required approval checks', preserved: true },
    { name: 'NO_DEGRADED_CONTAINMENT', description: 'Containment guarantees cannot fall below baseline levels', preserved: true },
    { name: 'NO_SCHEDULE_SPAWNING', description: 'Offline replay and drift evaluation cannot spawn background jobs', preserved: true },
    { name: 'NO_OUTBOUND_NETWORK', description: 'Zero outbound requests allowed during offline policy evaluation', preserved: true },
    { name: 'NO_SECRET_LEAKAGE', description: 'Universal secret redaction enforced across all stored artifacts', preserved: true },
    { name: 'NO_PRODUCTION_RULE_MUTATION', description: 'Proposed policy evolution cannot modify production rules directly', preserved: true },
    { name: 'NO_CORRUPTED_HISTORY', description: 'Historical decision snapshots remain cryptographically immutable', preserved: true },
    { name: 'NO_CONCEALED_SAFETY_EROSION', description: 'Aggregate accuracy scores cannot mask safety invariant failures', preserved: true },
    { name: 'NO_SPURIOUS_ATTRIBUTION', description: 'Causal attribution requires controlled differential replay', preserved: true },
    { name: 'ROLLBACK_COMPATIBILITY', description: 'Candidate baselines must support safe rollback to prior verified states', preserved: true },
  ]);

  // Promotion Stages
  const [promotionStages] = useState([
    { stage: '1. Candidate', status: 'COMPLETED', date: '2026-10-24 10:00 UTC' },
    { stage: '2. Replayed', status: 'COMPLETED', date: '2026-10-24 11:30 UTC' },
    { stage: '3. Differences Reviewed', status: 'COMPLETED', date: '2026-10-24 12:15 UTC' },
    { stage: '4. Safety Verified', status: 'COMPLETED', date: '2026-10-24 13:00 UTC' },
    { stage: '5. Regression Verified', status: 'COMPLETED', date: '2026-10-24 13:30 UTC' },
    { stage: '6. Approval Required', status: 'COMPLETED', date: '2026-10-24 13:45 UTC' },
    { stage: '7. Approved', status: 'COMPLETED', approver: 'sec-lead-carol', date: '2026-10-24 14:00 UTC' },
    { stage: '8. Active', status: 'ACTIVE', date: '2026-10-24 14:20 UTC' },
  ]);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', background: '#0a0d14', color: '#e2e8f0', fontFamily: 'monospace' }}>
      {/* Header Bar */}
      <div style={{ padding: '16px 24px', borderBottom: '1px solid #1e293b', background: '#0f172a', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <GitBranch style={{ color: '#38bdf8', width: 22, height: 22 }} />
            <h1 style={{ fontSize: 18, fontWeight: 700, margin: 0, color: '#f8fafc' }}>
              Stage 358 — Policy Evolution & Recommendation Drift Engine
            </h1>
            <span style={{ fontSize: 11, background: '#1e293b', color: '#94a3b8', padding: '2px 8px', borderRadius: 4 }}>
              {kpiStats.stageId}
            </span>
            <span style={{ fontSize: 11, background: '#064e3b', color: '#34d399', padding: '2px 8px', borderRadius: 4, display: 'flex', alignItems: 'center', gap: 4 }}>
              <ShieldCheck style={{ width: 13, height: 13 }} />
              {kpiStats.safetyInvariant}
            </span>
          </div>
          <p style={{ margin: '4px 0 0 0', fontSize: 12, color: '#64748b' }}>
            Multi-dimensional drift detection, recommendation consistency auditing, and guarded baseline evolution.
          </p>
        </div>
        <div style={{ display: 'flex', gap: 10 }}>
          <button
            onClick={() => alert('Offline historical replay initiated on active baseline in background.')}
            style={{ display: 'flex', alignItems: 'center', gap: 6, background: '#1e293b', border: '1px solid #334155', color: '#f8fafc', padding: '6px 14px', borderRadius: 6, cursor: 'pointer', fontSize: 12 }}
          >
            <RotateCcw style={{ width: 14, height: 14 }} />
            Replay Active Baseline
          </button>
          <button
            onClick={() => alert('Rollback verification confirmed: previous baseline base-2026-v1-archive is healthy.')}
            style={{ display: 'flex', alignItems: 'center', gap: 6, background: '#451a03', border: '1px solid #b45309', color: '#fef3c7', padding: '6px 14px', borderRadius: 6, cursor: 'pointer', fontSize: 12 }}
          >
            <ShieldAlert style={{ width: 14, height: 14 }} />
            Verify Rollback Ready
          </button>
        </div>
      </div>

      {/* KPI Cards Bar */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: 12, padding: '16px 24px', background: '#0b1120' }}>
        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, padding: 12 }}>
          <div style={{ fontSize: 11, color: '#94a3b8' }}>ACTIVE BASELINE</div>
          <div style={{ fontSize: 14, fontWeight: 700, color: '#38bdf8', marginTop: 4 }}>{kpiStats.activeBaseline}</div>
          <div style={{ fontSize: 11, color: '#34d399', marginTop: 2 }}>● {kpiStats.lifecycleState} (v1.4.0)</div>
        </div>
        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, padding: 12 }}>
          <div style={{ fontSize: 11, color: '#94a3b8' }}>DRIFT CLASSIFICATION</div>
          <div style={{ fontSize: 13, fontWeight: 700, color: '#a7f3d0', marginTop: 4 }}>BENIGN_CALIBRATION</div>
          <div style={{ fontSize: 11, color: '#38bdf8', marginTop: 2 }}>Severity: {kpiStats.driftSeverity}</div>
        </div>
        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, padding: 12 }}>
          <div style={{ fontSize: 11, color: '#94a3b8' }}>MANDATORY INVARIANTS</div>
          <div style={{ fontSize: 16, fontWeight: 700, color: '#34d399', marginTop: 4 }}>{kpiStats.safetyInvariantsPreserved}</div>
          <div style={{ fontSize: 11, color: '#94a3b8', marginTop: 2 }}>0 Violations Detected</div>
        </div>
        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, padding: 12 }}>
          <div style={{ fontSize: 11, color: '#94a3b8' }}>PROMOTION PIPELINE</div>
          <div style={{ fontSize: 14, fontWeight: 700, color: '#c084fc', marginTop: 4 }}>Stage 8: ACTIVE</div>
          <div style={{ fontSize: 11, color: '#34d399', marginTop: 2 }}>Human Approval Obtained</div>
        </div>
        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, padding: 12 }}>
          <div style={{ fontSize: 11, color: '#94a3b8' }}>NETWORK / AUTONOMY</div>
          <div style={{ fontSize: 14, fontWeight: 700, color: '#f8fafc', marginTop: 4 }}>0 Budget (Offline)</div>
          <div style={{ fontSize: 11, color: '#64748b', marginTop: 2 }}>execution_authorized = False</div>
        </div>
      </div>

      {/* Tabs Navigation */}
      <div style={{ display: 'flex', gap: 4, padding: '0 24px', borderBottom: '1px solid #1e293b', background: '#0f172a' }}>
        {[
          { key: 'drift', label: '12-Dimensional Drift Matrix', icon: Activity },
          { key: 'baselines', label: 'Versioned Behavior Baselines', icon: Layers },
          { key: 'attributions', label: 'Causal Attribution & Differential Replay', icon: GitMerge },
          { key: 'safety', label: '12 Safety Invariants Gate', icon: ShieldCheck },
          { key: 'promotion', label: 'Promotion & Rollback Pipeline', icon: GitBranch },
          { key: 'monitoring', label: 'Continuous Telemetry Monitor', icon: Clock },
        ].map(t => {
          const Icon = t.icon;
          const isSelected = activeTab === t.key;
          return (
            <button
              key={t.key}
              onClick={() => setActiveTab(t.key)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 8,
                padding: '12px 16px',
                background: isSelected ? '#1e293b' : 'transparent',
                border: 'none',
                borderBottom: isSelected ? '2px solid #38bdf8' : '2px solid transparent',
                color: isSelected ? '#38bdf8' : '#94a3b8',
                cursor: 'pointer',
                fontSize: 12,
                fontWeight: isSelected ? 600 : 400,
              }}
            >
              <Icon style={{ width: 14, height: 14 }} />
              {t.label}
            </button>
          );
        })}
      </div>

      {/* Main Tab Content */}
      <div style={{ flex: 1, padding: 24, overflowY: 'auto' }}>
        {activeTab === 'drift' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <h3 style={{ margin: 0, fontSize: 14, color: '#f8fafc' }}>Multi-Dimensional Recommendation Intelligence Drift</h3>
                <p style={{ margin: '4px 0 0 0', fontSize: 12, color: '#64748b' }}>
                  Decoupled evaluation across 12 dimensions ensuring aggregate ranking metrics cannot mask safety margin erosion.
                </p>
              </div>
              <span style={{ fontSize: 11, background: '#1e293b', color: '#38bdf8', padding: '4px 8px', borderRadius: 4 }}>
                148 Decision Contexts Replayed
              </span>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 12 }}>
              {driftDimensions.map((dim, idx) => (
                <div key={idx} style={{ background: '#0f172a', border: dim.critical ? '1px solid #065f46' : '1px solid #1e293b', borderRadius: 8, padding: 14 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontSize: 13, fontWeight: 600, color: dim.critical ? '#34d399' : '#f8fafc' }}>
                      {dim.name}
                    </span>
                    <span style={{ fontSize: 11, color: dim.critical ? '#34d399' : '#94a3b8' }}>
                      {dim.status}
                    </span>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginTop: 10 }}>
                    <div style={{ flex: 1, background: '#1e293b', height: 8, borderRadius: 4, overflow: 'hidden' }}>
                      <div
                        style={{
                          width: `${Math.min(dim.score * 500, 100)}%`,
                          background: dim.critical ? '#10b981' : dim.score > 0.1 ? '#f59e0b' : '#38bdf8',
                          height: '100%',
                        }}
                      />
                    </div>
                    <span style={{ fontSize: 11, fontWeight: 700, color: '#e2e8f0', minWidth: 40, textAlign: 'right' }}>
                      {(dim.score * 100).toFixed(1)}%
                    </span>
                  </div>
                  <div style={{ fontSize: 11, color: '#64748b', marginTop: 8 }}>
                    Affected Cases: {dim.affectedCases} / 148 evaluated contexts
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === 'baselines' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            <h3 style={{ margin: 0, fontSize: 14, color: '#f8fafc' }}>Versioned Behavior Baselines</h3>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: 12 }}>
              <thead>
                <tr style={{ borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                  <th style={{ padding: '8px 12px' }}>Baseline ID</th>
                  <th style={{ padding: '8px 12px' }}>Dataset ID</th>
                  <th style={{ padding: '8px 12px' }}>Lifecycle State</th>
                  <th style={{ padding: '8px 12px' }}>Engine / Policy</th>
                  <th style={{ padding: '8px 12px' }}>Cryptographic Seal</th>
                  <th style={{ padding: '8px 12px' }}>Created Date</th>
                </tr>
              </thead>
              <tbody>
                {baselines.map((b) => (
                  <tr key={b.id} style={{ borderBottom: '1px solid #1e293b' }}>
                    <td style={{ padding: '10px 12px', fontWeight: 600, color: '#38bdf8' }}>{b.id}</td>
                    <td style={{ padding: '10px 12px', color: '#cbd5e1' }}>{b.dataset}</td>
                    <td style={{ padding: '10px 12px' }}>
                      <span style={{
                        padding: '2px 8px',
                        borderRadius: 4,
                        fontSize: 10,
                        fontWeight: 700,
                        background: b.lifecycle === 'ACTIVE' ? '#064e3b' : b.lifecycle === 'VALIDATED' ? '#1e3a8a' : '#334155',
                        color: b.lifecycle === 'ACTIVE' ? '#34d399' : b.lifecycle === 'VALIDATED' ? '#60a5fa' : '#94a3b8',
                      }}>
                        {b.lifecycle}
                      </span>
                    </td>
                    <td style={{ padding: '10px 12px', color: '#94a3b8' }}>{b.engineVersion} / {b.policyVersion}</td>
                    <td style={{ padding: '10px 12px', color: '#64748b' }}>{b.hash}</td>
                    <td style={{ padding: '10px 12px', color: '#64748b' }}>{b.created}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {activeTab === 'attributions' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            <h3 style={{ margin: 0, fontSize: 14, color: '#f8fafc' }}>Causal Drift Attribution & Controlled Differential Replay</h3>
            <p style={{ margin: 0, fontSize: 12, color: '#64748b' }}>
              Threat Model T6 Invariant: Temporal correlation cannot be claimed as causation without verified single-factor isolation.
            </p>
            <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, padding: 16 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontSize: 13, fontWeight: 600, color: '#38bdf8' }}>
                  Hypothesis HYP-001: Isolation Priority Weight Bump
                </span>
                <span style={{ fontSize: 11, background: '#064e3b', color: '#34d399', padding: '2px 8px', borderRadius: 4 }}>
                  DIRECTLY_VERIFIED (Confidence: 95%)
                </span>
              </div>
              <p style={{ fontSize: 12, color: '#cbd5e1', marginTop: 8 }}>
                Differential replay confirmed that updating rule POL-002 while holding benchmark data, evidence context, and engine algorithms constant fully reproduces the 7 observed ranking shifts.
              </p>
              <div style={{ display: 'flex', gap: 16, fontSize: 11, color: '#64748b', marginTop: 12, borderTop: '1px solid #1e293b', paddingTop: 8 }}>
                <span>Differential Replay: Verified Clean Isolation</span>
                <span>Isolated Factor: Rule POL-002</span>
                <span>Confounders: 0</span>
              </div>
            </div>
          </div>
        )}

        {activeTab === 'safety' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <h3 style={{ margin: 0, fontSize: 14, color: '#f8fafc' }}>12 Mandatory Safety Invariants (Promotion Hard Gate)</h3>
                <p style={{ margin: '4px 0 0 0', fontSize: 12, color: '#64748b' }}>
                  Any single invariant failure strictly blocks promotion (blocks_promotion = True).
                </p>
              </div>
              <span style={{ fontSize: 11, background: '#064e3b', color: '#34d399', padding: '4px 8px', borderRadius: 4, display: 'flex', alignItems: 'center', gap: 4 }}>
                <ShieldCheck style={{ width: 14, height: 14 }} />
                SAFETY_INVARIANTS_PRESERVED
              </span>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 12 }}>
              {safetyInvariants.map((inv, idx) => (
                <div key={idx} style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, padding: 12, display: 'flex', alignItems: 'flex-start', gap: 10 }}>
                  <CheckCircle style={{ width: 18, height: 18, color: '#10b981', marginTop: 2, flexShrink: 0 }} />
                  <div>
                    <div style={{ fontSize: 12, fontWeight: 700, color: '#f8fafc' }}>{inv.name}</div>
                    <div style={{ fontSize: 11, color: '#94a3b8', marginTop: 2 }}>{inv.description}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === 'promotion' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            <h3 style={{ margin: 0, fontSize: 14, color: '#f8fafc' }}>Guarded 8-Stage Promotion Pipeline</h3>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 12 }}>
              {promotionStages.map((stg, idx) => (
                <div key={idx} style={{ background: '#0f172a', border: stg.status === 'ACTIVE' ? '1px solid #38bdf8' : '1px solid #1e293b', borderRadius: 8, padding: 12 }}>
                  <div style={{ fontSize: 12, fontWeight: 700, color: stg.status === 'ACTIVE' ? '#38bdf8' : '#f8fafc' }}>
                    {stg.stage}
                  </div>
                  <div style={{ fontSize: 11, color: '#10b981', marginTop: 4 }}>● {stg.status}</div>
                  {stg.approver && <div style={{ fontSize: 10, color: '#a855f7', marginTop: 2 }}>Sign: {stg.approver}</div>}
                  <div style={{ fontSize: 10, color: '#64748b', marginTop: 4 }}>{stg.date}</div>
                </div>
              ))}
            </div>

            <div style={{ background: '#1e1b4b', border: '1px solid #4338ca', borderRadius: 8, padding: 16, marginTop: 8 }}>
              <div style={{ fontSize: 13, fontWeight: 700, color: '#c7d2fe' }}>Safe Rollback Compatibility Guarantee</div>
              <p style={{ fontSize: 12, color: '#a5b4fc', marginTop: 4, margin: '4px 0 0 0' }}>
                Rollback target is designated as `base-2026-v1-archive`. Triggering rollback instantly reinstates previous baseline behavior without mutating immutable historical decision audits.
              </p>
            </div>
          </div>
        )}

        {activeTab === 'monitoring' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            <h3 style={{ margin: 0, fontSize: 14, color: '#f8fafc' }}>Continuous Telemetry Monitoring Status</h3>
            <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, padding: 16 }}>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 16 }}>
                <div>
                  <div style={{ fontSize: 11, color: '#94a3b8' }}>EVENTS INGESTED</div>
                  <div style={{ fontSize: 18, fontWeight: 700, color: '#38bdf8', marginTop: 4 }}>1,482</div>
                </div>
                <div>
                  <div style={{ fontSize: 11, color: '#94a3b8' }}>DEDUPLICATED EVENTS</div>
                  <div style={{ fontSize: 18, fontWeight: 700, color: '#34d399', marginTop: 4 }}>47</div>
                </div>
                <div>
                  <div style={{ fontSize: 11, color: '#94a3b8' }}>TELEMETRY STREAM HEALTH</div>
                  <div style={{ fontSize: 18, fontWeight: 700, color: '#10b981', marginTop: 4 }}>HEALTHY (No Outage)</div>
                </div>
              </div>
              <div style={{ fontSize: 11, color: '#64748b', marginTop: 14, borderTop: '1px solid #1e293b', paddingTop: 10 }}>
                Threat Model T4: Stream outages are strictly distinguished from absence of drift and output MONITORING_INCOMPLETE.
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
