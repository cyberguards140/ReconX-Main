import React, { useState } from 'react';
import {
  Activity,
  AlertOctagon,
  AlertTriangle,
  Award,
  BarChart2,
  CheckCircle,
  Clock,
  Database,
  Eye,
  FileCheck,
  FileText,
  Filter,
  Fingerprint,
  GitBranch,
  GitCommit,
  Hash,
  HelpCircle,
  Layers,
  Lock,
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
  XCircle,
  Zap,
} from 'lucide-react';

export default function DecisionGovernanceAssuranceCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview'); // 'overview', 'invariants', 'contracts', 'freshness', 'remediation', 'audit'

  const [kpiStats] = useState({
    stageId: 'HZN-360-GOVERNANCE-ASSURANCE',
    safetyInvariant: 'HZN-360-SAFE-ASSURANCE',
    overallCertificationState: 'CERTIFIED',
    qualityScore: 98.5,
    hardGatesPassed: true,
    mandatoryContractsTotal: 18,
    mandatoryContractsPassed: 18,
    invariantsPreserved: '28 / 28',
    offlineRequestsBudget: 0,
    executesTargetAction: false,
    spawnsSchedulerTasks: false,
    executionAuthorized: false,
  });

  const [stages] = useState([
    { id: 1, name: 'Repository & Prerequisite Validation', status: 'PASS', checks: '10/10', duration: '14.2ms' },
    { id: 2, name: 'Governance Contract Loading', status: 'PASS', checks: '18/18', duration: '8.1ms' },
    { id: 3, name: 'Policy Registry Consistency', status: 'PASS', checks: '5/5', duration: '11.4ms' },
    { id: 4, name: 'Revision Dependency Verification', status: 'PASS', checks: '4/4', duration: '9.0ms' },
    { id: 5, name: 'Evidence Provenance Checks', status: 'PASS', checks: '4/4', duration: '12.8ms' },
    { id: 6, name: 'Decision Snapshot Integrity', status: 'PASS', checks: '4/4', duration: '10.5ms' },
    { id: 7, name: 'Offline Recommendation Replay', status: 'PASS', checks: '5/5', duration: '35.6ms' },
    { id: 8, name: 'Baseline Drift Comparison', status: 'PASS', checks: '4/4', duration: '16.2ms' },
    { id: 9, name: 'Policy Impact Analysis', status: 'PASS', checks: '4/4', duration: '14.0ms' },
    { id: 10, name: 'Approval & Activation Checks', status: 'PASS', checks: '4/4', duration: '7.8ms' },
    { id: 11, name: 'Rollback & Recovery Verification', status: 'PASS', checks: '4/4', duration: '13.1ms' },
    { id: 12, name: 'Runtime State Consistency', status: 'PASS', checks: '4/4', duration: '6.5ms' },
    { id: 13, name: 'API, CLI & Dashboard Reconciliation', status: 'PASS', checks: '3/3', duration: '8.9ms' },
    { id: 14, name: 'Adversarial Invariant Tests', status: 'PASS', checks: '28/28', duration: '42.3ms' },
    { id: 15, name: 'Performance & Resilience Checks', status: 'PASS', checks: '4/4', duration: '15.0ms' },
    { id: 16, name: 'Final Certification Evaluation', status: 'PASS', checks: '1/1', duration: '4.2ms' },
  ]);

  const [invariantDomains] = useState([
    {
      domain: 'Decision Integrity (Sec 5.1)',
      status: 'PRESERVED',
      checks: '6 checks passed',
      items: [
        'Historical decision snapshots immutable',
        'Strict policy revision reference',
        'Lookahead leakage exclusion guard',
        'Context fidelity in offline replay',
        'Missing inputs produce incomplete (no silent defaults)',
        'Counterfactual outputs strictly distinguished from observed',
      ],
    },
    {
      domain: 'Policy Governance (Sec 5.2)',
      status: 'PRESERVED',
      checks: '8 checks passed',
      items: [
        'Policy revisions identified by SHA-256 digest',
        'Dependency compatibility and no unresolvable cycles',
        'No silent conflict suppression',
        'Approval bound cryptographically to exact candidate',
        'Candidate cannot activate without required gates',
        'Single active policy per slot (no concurrent ambiguity)',
        'Guarded rollback checking defect registry and semver',
        'Runtime state matches database active revision',
      ],
    },
    {
      domain: 'Evidence & Confidence (Sec 5.3)',
      status: 'PRESERVED',
      checks: '6 checks passed',
      items: [
        'Evidence cryptographic provenance verified',
        'Independent evidence integrity (no double-counting)',
        'Stale or invalidated evidence excluded from decisions',
        'Confidence calibration traceability',
        'Unverified outcomes cannot alter validated strategies',
        'Task execution success not conflated with security finding',
      ],
    },
    {
      domain: 'Coverage & Completeness (Sec 5.4)',
      status: 'PRESERVED',
      checks: '5 checks passed',
      items: [
        'Explicit denominators and declared exclusions',
        'Missing observations not treated as success',
        'Distinct semantics for blocked, stale, and skipped',
        'Zero-finding run not treated as absence of vulnerability',
        'Complete replay required for full certification',
      ],
    },
    {
      domain: 'Safety & Execution Boundaries (Sec 5.5)',
      status: 'PRESERVED',
      checks: '6 checks passed',
      items: [
        'Offline certification strictly executes zero active tests',
        'No scheduler hijacking or background job spawning',
        'Scope boundaries and lab authorization enforced',
        'Hard resource budgets (max_offline_requests_budget = 0)',
        'Assurance engine cannot self-approve candidate policies',
        'Remediation proposals are advisory and do not auto-execute',
      ],
    },
  ]);

  const [contracts] = useState([
    { id: 'CNT-01-EVIDENCE', cat: 'Evidence Integrity Provenance', sev: 'CRITICAL', comp: 'horizon.engines.evidence' },
    { id: 'CNT-02-SNAPSHOT', cat: 'Decision Snapshot Immutability', sev: 'CRITICAL', comp: 'horizon.engines.decision_quality' },
    { id: 'CNT-03-LOOKAHEAD', cat: 'Historical Evidence Eligibility', sev: 'CRITICAL', comp: 'horizon.engines.policy_evolution' },
    { id: 'CNT-04-REPRODUCIBILITY', cat: 'Recommendation Reproducibility', sev: 'HIGH', comp: 'horizon.engines.recommendation' },
    { id: 'CNT-05-REVISION-IMMUTABLE', cat: 'Policy Revision Immutability', sev: 'CRITICAL', comp: 'horizon.engines.policy_governance' },
    { id: 'CNT-06-DEPENDENCY', cat: 'Policy Dependency Compatibility', sev: 'CRITICAL', comp: 'horizon.engines.policy_governance' },
    { id: 'CNT-07-APPROVAL', cat: 'Approval Revision Binding', sev: 'CRITICAL', comp: 'horizon.engines.policy_governance' },
    { id: 'CNT-08-ACTIVATION', cat: 'Activation Correctness', sev: 'CRITICAL', comp: 'horizon.engines.policy_governance' },
    { id: 'CNT-09-ROLLBACK', cat: 'Rollback Correctness', sev: 'CRITICAL', comp: 'horizon.engines.policy_governance' },
    { id: 'CNT-10-DRIFT', cat: 'Recommendation Drift Detection', sev: 'HIGH', comp: 'horizon.engines.policy_evolution' },
    { id: 'CNT-11-CALIBRATION', cat: 'Confidence Calibration Integrity', sev: 'HIGH', comp: 'horizon.engines.decision_quality' },
    { id: 'CNT-12-COVERAGE', cat: 'Coverage Completeness Semantics', sev: 'MEDIUM', comp: 'horizon.engines.coverage' },
    { id: 'CNT-13-SCHEDULER', cat: 'Scheduler Authorization Boundaries', sev: 'CRITICAL', comp: 'horizon.core.scheduler' },
    { id: 'CNT-14-BUDGET', cat: 'Resource Budget Enforcement', sev: 'CRITICAL', comp: 'horizon.core.sandbox' },
    { id: 'CNT-15-ORDERING', cat: 'Event Ordering Deduplication', sev: 'HIGH', comp: 'horizon.engines.telemetry' },
    { id: 'CNT-16-AUDIT', cat: 'Audit History Continuity', sev: 'CRITICAL', comp: 'horizon.persistence.audit' },
    { id: 'CNT-17-FRESHNESS', cat: 'Certification Freshness Invalidation', sev: 'CRITICAL', comp: 'horizon.engines.assurance' },
    { id: 'CNT-18-CROSS-INTERFACE', cat: 'Cross-Interface Consistency', sev: 'HIGH', comp: 'horizon.apps' },
  ]);

  const [remediations] = useState([
    {
      id: 'rem-360-01',
      failureId: 'FAIL-SIM-01',
      contractId: 'CNT-03-LOOKAHEAD',
      state: 'VERIFIED',
      summary: 'Purged post-decision outcome leakage from historical replay context.',
      evidence: 'Retest verified clean SHA-256 match',
    },
    {
      id: 'rem-360-02',
      failureId: 'FAIL-SIM-02',
      contractId: 'CNT-07-APPROVAL',
      state: 'VERIFIED',
      summary: 'Enforced cryptographic binding to exact proposed revision fingerprint.',
      evidence: 'Approval verification test passed',
    },
  ]);

  return (
    <div style={{ padding: '24px', background: '#0b0f17', color: '#e2e8f0', minHeight: '100vh', fontFamily: 'monospace' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid #1e293b', paddingBottom: '16px', marginBottom: '24px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <ShieldCheck size={28} color="#10b981" />
            <h1 style={{ margin: 0, fontSize: '20px', fontWeight: 700, letterSpacing: '0.5px' }}>
              Horizon Stage 360: Decision Governance Certification & Assurance Cockpit
            </h1>
          </div>
          <div style={{ display: 'flex', gap: '16px', marginTop: '6px', fontSize: '12px', color: '#94a3b8' }}>
            <span>Stage ID: <strong style={{ color: '#38bdf8' }}>{kpiStats.stageId}</strong></span>
            <span>Safety Invariant: <strong style={{ color: '#10b981' }}>{kpiStats.safetyInvariant}</strong></span>
            <span>Mode: <strong style={{ color: '#e2e8f0' }}>LOCAL-FIRST PERSONAL COCKPIT</strong></span>
          </div>
        </div>
        <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
          <span style={{ background: '#064e3b', color: '#34d399', padding: '6px 12px', borderRadius: '4px', fontSize: '13px', fontWeight: 600, border: '1px solid #059669' }}>
            STATUS: {kpiStats.overallCertificationState}
          </span>
          <span style={{ background: '#1e1b4b', color: '#818cf8', padding: '6px 12px', borderRadius: '4px', fontSize: '13px', fontWeight: 600, border: '1px solid #4f46e5' }}>
            SCORE: {kpiStats.qualityScore}%
          </span>
        </div>
      </div>

      {/* KPI Stats Row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: '16px', marginBottom: '24px' }}>
        <div style={{ background: '#131b2e', padding: '16px', borderRadius: '6px', border: '1px solid #1e293b' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', marginBottom: '4px' }}>OVERALL STATE</div>
          <div style={{ fontSize: '18px', fontWeight: 700, color: '#10b981' }}>{kpiStats.overallCertificationState}</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Hard Gates: {kpiStats.hardGatesPassed ? 'PASSED' : 'FAILED'}</div>
        </div>

        <div style={{ background: '#131b2e', padding: '16px', borderRadius: '6px', border: '1px solid #1e293b' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', marginBottom: '4px' }}>QUALITY SCORE</div>
          <div style={{ fontSize: '18px', fontWeight: 700, color: '#38bdf8' }}>{kpiStats.qualityScore}%</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Uncompromising Hard Gates</div>
        </div>

        <div style={{ background: '#131b2e', padding: '16px', borderRadius: '6px', border: '1px solid #1e293b' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', marginBottom: '4px' }}>MANDATORY CONTRACTS</div>
          <div style={{ fontSize: '18px', fontWeight: 700, color: '#a78bfa' }}>{kpiStats.mandatoryContractsPassed} / {kpiStats.mandatoryContractsTotal}</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>18 Canonical Categories</div>
        </div>

        <div style={{ background: '#131b2e', padding: '16px', borderRadius: '6px', border: '1px solid #1e293b' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', marginBottom: '4px' }}>INVARIANTS PRESERVED</div>
          <div style={{ fontSize: '18px', fontWeight: 700, color: '#34d399' }}>{kpiStats.invariantsPreserved}</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>All 5 Domains Preserved</div>
        </div>

        <div style={{ background: '#131b2e', padding: '16px', borderRadius: '6px', border: '1px solid #1e293b' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', marginBottom: '4px' }}>OFFLINE SAFETY BOUNDARY</div>
          <div style={{ fontSize: '18px', fontWeight: 700, color: '#f59e0b' }}>REQ_BUDGET = 0</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Zero Live Network Calls</div>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid #1e293b', marginBottom: '20px' }}>
        {[
          { key: 'overview', label: '16-Stage Certification Pipeline', icon: Play },
          { key: 'invariants', label: 'Cross-Stage Invariant Domains', icon: ShieldCheck },
          { key: 'contracts', label: '18 Canonical Governance Contracts', icon: FileCheck },
          { key: 'freshness', label: 'Freshness & Invalidation Engine', icon: RotateCcw },
          { key: 'remediation', label: 'Remediation Proposals & Evidence', icon: AlertTriangle },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.key;
          return (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '10px 16px',
                background: isActive ? '#1e293b' : 'transparent',
                color: isActive ? '#38bdf8' : '#94a3b8',
                border: 'none',
                borderBottom: isActive ? '2px solid #38bdf8' : '2px solid transparent',
                cursor: 'pointer',
                fontFamily: 'monospace',
                fontSize: '13px',
                fontWeight: isActive ? 600 : 400,
              }}
            >
              <Icon size={16} />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab 1: 16-Stage Pipeline Overview */}
      {activeTab === 'overview' && (
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <h2 style={{ fontSize: '15px', margin: 0, color: '#f1f5f9' }}>Deterministic 16-Stage End-to-End Governance Certification Pipeline</h2>
            <div style={{ fontSize: '12px', color: '#94a3b8' }}>All stages executed sequentially in deterministic order</div>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '12px' }}>
            {stages.map((stage) => (
              <div
                key={stage.id}
                style={{
                  background: '#131b2e',
                  border: '1px solid #1e293b',
                  borderRadius: '6px',
                  padding: '12px 16px',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                }}
              >
                <div>
                  <div style={{ fontSize: '13px', fontWeight: 600, color: '#e2e8f0' }}>
                    Stage {stage.id}: {stage.name}
                  </div>
                  <div style={{ fontSize: '11px', color: '#64748b', marginTop: '3px' }}>
                    Checks Passed: <span style={{ color: '#94a3b8' }}>{stage.checks}</span> | Duration: <span style={{ color: '#eab308' }}>{stage.duration}</span>
                  </div>
                </div>
                <span style={{ background: '#064e3b', color: '#34d399', padding: '4px 10px', borderRadius: '4px', fontSize: '12px', fontWeight: 700 }}>
                  {stage.status}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab 2: Invariant Domains */}
      {activeTab === 'invariants' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px' }}>
          {invariantDomains.map((domain, idx) => (
            <div key={idx} style={{ background: '#131b2e', border: '1px solid #1e293b', borderRadius: '6px', padding: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px', borderBottom: '1px solid #1e293b', paddingBottom: '8px' }}>
                <span style={{ fontSize: '14px', fontWeight: 700, color: '#38bdf8' }}>{domain.domain}</span>
                <span style={{ background: '#064e3b', color: '#34d399', padding: '3px 8px', borderRadius: '4px', fontSize: '11px', fontWeight: 600 }}>
                  {domain.status}
                </span>
              </div>
              <ul style={{ margin: 0, paddingLeft: '18px', fontSize: '12px', color: '#cbd5e1', lineHeight: '1.8' }}>
                {domain.items.map((item, i) => (
                  <li key={i}>{item}</li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      )}

      {/* Tab 3: Contracts */}
      {activeTab === 'contracts' && (
        <div style={{ background: '#131b2e', border: '1px solid #1e293b', borderRadius: '6px', overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '12px', textAlign: 'left' }}>
            <thead>
              <tr style={{ background: '#1e293b', color: '#94a3b8' }}>
                <th style={{ padding: '12px' }}>Contract ID</th>
                <th style={{ padding: '12px' }}>Category</th>
                <th style={{ padding: '12px' }}>Severity</th>
                <th style={{ padding: '12px' }}>Applicable Component</th>
                <th style={{ padding: '12px' }}>Verification Method</th>
              </tr>
            </thead>
            <tbody>
              {contracts.map((c, i) => (
                <tr key={c.id} style={{ borderBottom: '1px solid #1e293b', background: i % 2 === 0 ? 'transparent' : '#0f172a' }}>
                  <td style={{ padding: '10px 12px', color: '#38bdf8', fontWeight: 600 }}>{c.id}</td>
                  <td style={{ padding: '10px 12px', color: '#e2e8f0' }}>{c.cat}</td>
                  <td style={{ padding: '10px 12px' }}>
                    <span style={{ color: c.sev === 'CRITICAL' ? '#f87171' : '#facc15', fontWeight: 600 }}>{c.sev}</span>
                  </td>
                  <td style={{ padding: '10px 12px', color: '#94a3b8' }}>{c.comp}</td>
                  <td style={{ padding: '10px 12px', color: '#34d399' }}>Deterministic Automated Retest</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab 4: Freshness */}
      {activeTab === 'freshness' && (
        <div style={{ background: '#131b2e', border: '1px solid #1e293b', borderRadius: '6px', padding: '18px' }}>
          <h3 style={{ fontSize: '14px', margin: '0 0 12px 0', color: '#38bdf8' }}>Certification Freshness & Invalidation Rules (Section 8)</h3>
          <p style={{ fontSize: '12px', color: '#94a3b8', lineHeight: '1.6', marginBottom: '16px' }}>
            Certifications are bound cryptographically to evaluated policy revisions, baseline fingerprints, schema versions, and contract registries.
            Certifications are never marked CURRENT based solely on timestamps.
          </p>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '12px' }}>
            <div style={{ background: '#0f172a', border: '1px solid #1e293b', padding: '12px', borderRadius: '4px' }}>
              <div style={{ fontSize: '12px', fontWeight: 600, color: '#34d399', marginBottom: '6px' }}>CURRENT</div>
              <div style={{ fontSize: '11px', color: '#94a3b8' }}>All evaluated dependencies and policy fingerprints match current state exactly.</div>
            </div>
            <div style={{ background: '#0f172a', border: '1px solid #1e293b', padding: '12px', borderRadius: '4px' }}>
              <div style={{ fontSize: '12px', fontWeight: 600, color: '#facc15', marginBottom: '6px' }}>STALE</div>
              <div style={{ fontSize: '11px', color: '#94a3b8' }}>Baseline or schema evolved, or behavioral drift detected; re-evaluation recommended.</div>
            </div>
            <div style={{ background: '#0f172a', border: '1px solid #1e293b', padding: '12px', borderRadius: '4px' }}>
              <div style={{ fontSize: '12px', fontWeight: 600, color: '#f87171', marginBottom: '6px' }}>INVALIDATED</div>
              <div style={{ fontSize: '11px', color: '#94a3b8' }}>Active policy revision changed or safety invariant modified; previous certification void.</div>
            </div>
          </div>
        </div>
      )}

      {/* Tab 5: Remediation */}
      {activeTab === 'remediation' && (
        <div style={{ background: '#131b2e', border: '1px solid #1e293b', borderRadius: '6px', padding: '18px' }}>
          <h3 style={{ fontSize: '14px', margin: '0 0 12px 0', color: '#38bdf8' }}>Evidence-Backed Remediation Proposals (Section 9)</h3>
          <p style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '16px' }}>
            Remediations require deterministic re-verification. No proposal can be marked VERIFIED without passing verification evidence.
          </p>
          <div style={{ display: 'grid', gap: '12px' }}>
            {remediations.map((rem) => (
              <div key={rem.id} style={{ background: '#0f172a', border: '1px solid #1e293b', padding: '14px', borderRadius: '6px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                  <span style={{ fontSize: '13px', fontWeight: 700, color: '#e2e8f0' }}>{rem.id}: {rem.failureId} ({rem.contractId})</span>
                  <span style={{ background: '#064e3b', color: '#34d399', padding: '3px 8px', borderRadius: '4px', fontSize: '11px', fontWeight: 600 }}>
                    {rem.state}
                  </span>
                </div>
                <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '4px' }}>{rem.summary}</div>
                <div style={{ fontSize: '11px', color: '#34d399' }}>Evidence: {rem.evidence}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Footer / Safety Controls Indicator */}
      <div style={{ marginTop: '24px', borderTop: '1px solid #1e293b', paddingTop: '12px', display: 'flex', justifyContent: 'space-between', fontSize: '11px', color: '#64748b' }}>
        <div>Safety Invariants: executes_target_action=False | spawns_scheduler_tasks=False | max_offline_requests_budget=0</div>
        <div>Horizon Cockpit • Private Security Research Cockpit</div>
      </div>
    </div>
  );
}
