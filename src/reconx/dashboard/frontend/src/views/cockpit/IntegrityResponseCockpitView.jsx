import React, { useState } from 'react';
import {
  Activity,
  AlertOctagon,
  AlertTriangle,
  ArrowRight,
  CheckCircle,
  Clock,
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

export default function IntegrityResponseCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('plans'); // 'plans', 'containment', 'recovery', 'sequencing', 'timeline', 'closure'
  const [searchQuery, setSearchQuery] = useState('');
  const [filterRiskTier, setFilterRiskTier] = useState('all');
  const [filterState, setFilterState] = useState('all');
  const [selectedPlanId, setSelectedPlanId] = useState('resp-plan-901');

  // KPI metadata
  const [kpiStats] = useState({
    stageId: 'HZN-354-INCIDENT-RESPONSE',
    safetyInvariant: 'HZN-354-SAFE-RESPONSE',
    maxOfflineRequestsBudget: 0,
    executionAuthorized: false,
    totalPlans: 3,
    activeContainment: 1,
    verifiedRecovery: 1,
    closureState: 'CONTAINMENT_VERIFIED',
    recertificationRequired: true,
  });

  // Sample Response Plans
  const [plans, setPlans] = useState([
    {
      id: 'resp-plan-901',
      incidentId: 'inc-9f20-a881',
      incidentRevision: '1.0.0',
      revision: 1,
      fingerprint: 'e89a441df2b894101e18d6a8b1390f05d95ec972a912bb8019ab7230113f892e',
      status: 'contained',
      highestRiskTier: 'approval_required',
      objectives: [
        'Halt propagation of unverified evidence to downstream analysis',
        'Mark suspect derived state views as stale without destructive deletion',
        'Quarantine affected derived artifacts while preserving immutable raw records',
      ],
      targetEntities: [
        'evidence_record:ev-9901',
        'view:summary-findings-01',
        'artifact:derived-payload-01',
      ],
      excludedEntities: ['evidence_record:ev-unrelated-02'],
      approval: {
        operator: 'lead-analyst-alex',
        approvedAt: '2026-10-24 14:30:00 UTC',
        boundFingerprint: 'e89a441df2b894101e18d6a8b1390f05d95ec972a912bb8019ab7230113f892e',
      },
      dryRun: {
        totalAffected: 3,
        networkRequests: 0,
        estimatedCpu: '< 5%',
        sideEffects: [
          'Downstream queries for target views observe stale status',
          'Recommender engine suppresses strategies reliant on quarantined artifacts',
        ],
      },
      actions: [
        {
          id: 'act-01',
          type: 'verify_evidence_references',
          tier: 'read_only',
          targets: ['evidence_record:ev-9901'],
          status: 'completed',
          verification: 'Assert SHA-256 checksum against immutable root ledger',
        },
        {
          id: 'act-02',
          type: 'mark_derived_state_stale',
          tier: 'reversible_bounded',
          targets: ['view:summary-findings-01'],
          status: 'completed',
          verification: 'Query metadata to verify is_stale=True',
        },
        {
          id: 'act-03',
          type: 'quarantine_derived_artifact',
          tier: 'reversible_bounded',
          targets: ['artifact:derived-payload-01'],
          status: 'completed',
          verification: 'Assert artifact moved to quarantine store with matching hash',
        },
      ],
      containmentVerification: {
        isContained: true,
        verifiedCount: 3,
        unaddressed: [],
        verifiedAt: '2026-10-24 14:35:10 UTC',
      },
    },
    {
      id: 'resp-plan-902',
      incidentId: 'inc-3a11-b992',
      incidentRevision: '1.0.0',
      revision: 1,
      fingerprint: '3b09fa1265882319dfac7801a9ec9b0512f4901ab7882291910efb81123490aa',
      status: 'awaiting_approval',
      highestRiskTier: 'approval_required',
      objectives: [
        'Rebuild uncertain derived index from verified sources of truth',
        'Recompute observation fingerprints',
      ],
      targetEntities: ['index:entity-cross-reference'],
      excludedEntities: [],
      approval: null,
      dryRun: {
        totalAffected: 1,
        networkRequests: 0,
        estimatedCpu: '12%',
        sideEffects: ['Index queries temporarily paused during rebuild'],
      },
      actions: [
        {
          id: 'act-10',
          type: 'recompute_observation_fingerprint',
          tier: 'read_only',
          targets: ['index:entity-cross-reference'],
          status: 'pending',
          verification: 'Assert observation hash matches canonical authoritative state',
        },
        {
          id: 'act-11',
          type: 'rebuild_uncertain_derived_index',
          tier: 'approval_required',
          targets: ['index:entity-cross-reference'],
          status: 'pending',
          verification: 'Confirm index restored from clean authoritative sources',
        },
      ],
      containmentVerification: null,
    },
  ]);

  // Selected plan details
  const selectedPlan = plans.find((p) => p.id === selectedPlanId) || plans[0];

  // 7 Evidence Dimensions for selected plan
  const dimensions = [
    { name: 'Incident Confidence', score: 0.95, passing: true, justification: 'Corroborated by 3 independent integrity observations' },
    { name: 'Root-Cause Confidence', score: 0.90, passing: true, justification: 'Causal edge proven from parser mutation to derived view' },
    { name: 'Impact Confidence', score: 0.88, passing: true, justification: 'Blast radius strictly bounded to 3 verified entities' },
    { name: 'Trust Status', score: 1.00, passing: true, justification: 'Audit chain continuity verified with 0 gaps or tampering' },
    { name: 'Action Eligibility', score: 1.00, passing: true, justification: 'All actions conform to non-prohibited catalog definitions' },
    { name: 'Operational Readiness', score: 1.00, passing: true, justification: 'Prerequisites met, offline budget constraint = 0 satisfied' },
    { name: 'Verification Readiness', score: 1.00, passing: true, justification: 'Independent postcondition strategies defined for every action' },
  ];

  // Sample Audit Timeline
  const timelineEntries = [
    { seq: 0, time: '2026-10-24 14:28:10 UTC', action: 'plan_created', entity: 'resp-plan-901', hash: 'a1f89c02...e901', status: 'verified' },
    { seq: 1, time: '2026-10-24 14:29:45 UTC', action: 'dry_run_generated', entity: 'dry-8812-a1', hash: 'b2e78d14...f812', status: 'verified' },
    { seq: 2, time: '2026-10-24 14:30:00 UTC', action: 'approval_granted', entity: 'appr-7721-c3', hash: 'c3d67e26...a723', status: 'verified' },
    { seq: 3, time: '2026-10-24 14:32:15 UTC', action: 'action_execution_completed', entity: 'act-01', hash: 'd4c56f38...b634', status: 'verified' },
    { seq: 4, time: '2026-10-24 14:33:02 UTC', action: 'action_execution_completed', entity: 'act-02', hash: 'e5b4504a...c545', status: 'verified' },
    { seq: 5, time: '2026-10-24 14:34:10 UTC', action: 'action_execution_completed', entity: 'act-03', hash: 'f6a3415c...d456', status: 'verified' },
    { seq: 6, time: '2026-10-24 14:35:10 UTC', action: 'containment_verified', entity: 'cv-9901-d1', hash: '0792326e...e367', status: 'verified' },
    { seq: 7, time: '2026-10-24 14:36:00 UTC', action: 'reconciliation_completed', entity: 'rec-1029-e5', hash: '1881237f...f278', status: 'verified' },
  ];

  return (
    <div style={{ backgroundColor: '#0f172a', color: '#f8fafc', minHeight: '100vh', padding: '24px' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px', borderBottom: '1px solid #1e293b', paddingBottom: '16px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <h1 style={{ fontSize: '24px', fontWeight: 'bold', margin: 0, color: '#f8fafc' }}>
              Incident Response & Recovery Cockpit
            </h1>
            <span style={{ backgroundColor: '#1e293b', color: '#38bdf8', padding: '4px 8px', borderRadius: '4px', fontSize: '12px', fontWeight: '600', border: '1px solid #0284c7' }}>
              {kpiStats.stageId}
            </span>
            <span style={{ backgroundColor: '#1e293b', color: '#4ade80', padding: '4px 8px', borderRadius: '4px', fontSize: '12px', fontWeight: '600', border: '1px solid #16a34a' }}>
              {kpiStats.safetyInvariant}
            </span>
          </div>
          <p style={{ color: '#94a3b8', fontSize: '14px', margin: '4px 0 0 0' }}>
            Evidence-Gated Containment Recommendations, Safe Recovery Coordination & Tamper-Evident Audit
          </p>
        </div>

        <div style={{ display: 'flex', gap: '8px' }}>
          <button
            onClick={() => setActiveTab('containment')}
            style={{ display: 'flex', alignItems: 'center', gap: '6px', backgroundColor: '#0284c7', color: '#ffffff', border: 'none', padding: '8px 14px', borderRadius: '6px', fontSize: '13px', fontWeight: '500', cursor: 'pointer' }}
          >
            <Shield size={16} /> New Containment Plan
          </button>
          <button
            onClick={() => setActiveTab('timeline')}
            style={{ display: 'flex', alignItems: 'center', gap: '6px', backgroundColor: '#1e293b', color: '#f8fafc', border: '1px solid #334155', padding: '8px 14px', borderRadius: '6px', fontSize: '13px', fontWeight: '500', cursor: 'pointer' }}
          >
            <Clock size={16} /> Audit Timeline
          </button>
        </div>
      </div>

      {/* KPI Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: '16px', marginBottom: '24px' }}>
        <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', padding: '16px', border: '1px solid #334155' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', textTransform: 'uppercase', fontWeight: '600' }}>Active Plans</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#f8fafc', marginTop: '4px' }}>{kpiStats.totalPlans}</div>
          <div style={{ fontSize: '12px', color: '#38bdf8', marginTop: '4px' }}>1 Pending Approval</div>
        </div>

        <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', padding: '16px', border: '1px solid #334155' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', textTransform: 'uppercase', fontWeight: '600' }}>Containment Status</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#4ade80', marginTop: '4px' }}>VERIFIED</div>
          <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '4px' }}>3 Entities Isolated</div>
        </div>

        <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', padding: '16px', border: '1px solid #334155' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', textTransform: 'uppercase', fontWeight: '600' }}>Closure State</div>
          <div style={{ fontSize: '20px', fontWeight: 'bold', color: '#fbbf24', marginTop: '4px' }}>{kpiStats.closureState}</div>
          <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '4px' }}>Gated on Recovery Pass</div>
        </div>

        <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', padding: '16px', border: '1px solid #334155' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', textTransform: 'uppercase', fontWeight: '600' }}>Offline Budget</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#4ade80', marginTop: '4px' }}>0 Requests</div>
          <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '4px' }}>Strictly Local Boundary</div>
        </div>

        <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', padding: '16px', border: '1px solid #334155' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', textTransform: 'uppercase', fontWeight: '600' }}>Recertification</div>
          <div style={{ fontSize: '20px', fontWeight: 'bold', color: '#f87171', marginTop: '4px' }}>REQUIRED</div>
          <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '4px' }}>Trigger Issued (Token Active)</div>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid #334155', marginBottom: '20px' }}>
        {[
          { id: 'plans', label: 'Response Plans', icon: Layers },
          { id: 'containment', label: 'Containment Planning', icon: Shield },
          { id: 'recovery', label: 'Recovery Coordination', icon: RotateCcw },
          { id: 'sequencing', label: 'Dependency DAG', icon: GitBranch },
          { id: 'timeline', label: 'Tamper-Evident Audit', icon: Clock },
          { id: 'closure', label: 'Incident Closure', icon: CheckCircle },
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
                padding: '10px 16px',
                border: 'none',
                background: 'none',
                color: isActive ? '#38bdf8' : '#94a3b8',
                borderBottom: isActive ? '2px solid #38bdf8' : '2px solid transparent',
                fontWeight: isActive ? '600' : '500',
                fontSize: '14px',
                cursor: 'pointer',
              }}
            >
              <Icon size={16} /> {tab.label}
            </button>
          );
        })}
      </div>

      {/* TAB CONTENT: PLANS */}
      {activeTab === 'plans' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 2fr', gap: '20px' }}>
          {/* Plan List */}
          <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', padding: '16px', border: '1px solid #334155' }}>
            <h3 style={{ fontSize: '16px', fontWeight: 'bold', marginTop: 0, marginBottom: '12px' }}>Incident Response Plans</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {plans.map((p) => {
                const isSel = p.id === selectedPlanId;
                return (
                  <div
                    key={p.id}
                    onClick={() => setSelectedPlanId(p.id)}
                    style={{
                      padding: '12px',
                      borderRadius: '6px',
                      backgroundColor: isSel ? '#0f172a' : '#334155',
                      border: isSel ? '1px solid #38bdf8' : '1px solid transparent',
                      cursor: 'pointer',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span style={{ fontWeight: 'bold', color: '#f8fafc', fontSize: '14px' }}>{p.id}</span>
                      <span style={{ fontSize: '11px', textTransform: 'uppercase', padding: '2px 6px', borderRadius: '4px', backgroundColor: p.status === 'contained' ? '#14532d' : '#713f12', color: p.status === 'contained' ? '#4ade80' : '#facc15' }}>
                        {p.status}
                      </span>
                    </div>
                    <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '4px' }}>
                      Incident: <span style={{ color: '#cbd5e1' }}>{p.incidentId}</span>
                    </div>
                    <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '2px' }}>
                      Targets: {p.targetEntities.length} | Actions: {p.actions.length}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Selected Plan Details */}
          <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', padding: '20px', border: '1px solid #334155' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '16px' }}>
              <div>
                <h2 style={{ fontSize: '18px', fontWeight: 'bold', margin: 0 }}>Plan: {selectedPlan.id}</h2>
                <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '4px' }}>
                  Cryptographic Fingerprint: <span style={{ fontFamily: 'monospace', color: '#38bdf8' }}>{selectedPlan.fingerprint.slice(0, 24)}...</span>
                </div>
              </div>
              <div style={{ display: 'flex', gap: '8px' }}>
                <span style={{ backgroundColor: '#334155', padding: '4px 10px', borderRadius: '4px', fontSize: '12px', color: '#f8fafc' }}>
                  Revision: {selectedPlan.revision}
                </span>
                <span style={{ backgroundColor: '#1e3a8a', color: '#93c5fd', padding: '4px 10px', borderRadius: '4px', fontSize: '12px' }}>
                  Tier: {selectedPlan.highestRiskTier}
                </span>
              </div>
            </div>

            {/* Response Objectives */}
            <div style={{ marginBottom: '16px' }}>
              <div style={{ fontSize: '13px', fontWeight: 'bold', color: '#cbd5e1', marginBottom: '6px' }}>Response Objectives</div>
              <ul style={{ margin: 0, paddingLeft: '20px', color: '#94a3b8', fontSize: '13px' }}>
                {selectedPlan.objectives.map((obj, i) => (
                  <li key={i} style={{ marginBottom: '4px' }}>{obj}</li>
                ))}
              </ul>
            </div>

            {/* 7-Dimensional Eligibility Overview */}
            <div style={{ marginBottom: '20px' }}>
              <div style={{ fontSize: '13px', fontWeight: 'bold', color: '#cbd5e1', marginBottom: '8px' }}>7-Dimensional Evidence Eligibility Assessment</div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '8px' }}>
                {dimensions.map((d, i) => (
                  <div key={i} style={{ backgroundColor: '#0f172a', padding: '10px', borderRadius: '6px', border: '1px solid #334155' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', fontWeight: '600' }}>
                      <span style={{ color: '#f8fafc' }}>{d.name}</span>
                      <span style={{ color: d.passing ? '#4ade80' : '#f87171' }}>{(d.score * 100).toFixed(0)}%</span>
                    </div>
                    <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px' }}>{d.justification}</div>
                  </div>
                ))}
              </div>
            </div>

            {/* Candidate Actions */}
            <div>
              <div style={{ fontSize: '13px', fontWeight: 'bold', color: '#cbd5e1', marginBottom: '8px' }}>Candidate Response Actions ({selectedPlan.actions.length})</div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {selectedPlan.actions.map((act) => (
                  <div key={act.id} style={{ backgroundColor: '#0f172a', padding: '12px', borderRadius: '6px', border: '1px solid #334155' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span style={{ fontFamily: 'monospace', fontWeight: 'bold', color: '#38bdf8', fontSize: '13px' }}>{act.type}</span>
                      <span style={{ fontSize: '11px', padding: '2px 6px', borderRadius: '4px', backgroundColor: '#334155', color: '#94a3b8' }}>{act.tier}</span>
                    </div>
                    <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '4px' }}>
                      Targets: <span style={{ color: '#cbd5e1' }}>{act.targets.join(', ')}</span>
                    </div>
                    <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px' }}>
                      Strategy: {act.verification}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* TAB CONTENT: CONTAINMENT */}
      {activeTab === 'containment' && (
        <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', padding: '20px', border: '1px solid #334155' }}>
          <h2 style={{ fontSize: '18px', fontWeight: 'bold', marginTop: 0, marginBottom: '8px' }}>Evidence-Preserving Containment Planning</h2>
          <p style={{ color: '#94a3b8', fontSize: '14px', marginBottom: '20px' }}>
            Limits the propagation of unverified findings and isolates suspect artifacts without deleting, overwriting, or truncating raw evidence.
          </p>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px', marginBottom: '24px' }}>
            <div style={{ backgroundColor: '#0f172a', padding: '16px', borderRadius: '6px', border: '1px solid #334155' }}>
              <div style={{ color: '#38bdf8', fontWeight: 'bold', fontSize: '14px' }}>Deterministic Dry-Run</div>
              <div style={{ fontSize: '13px', color: '#94a3b8', marginTop: '6px' }}>
                Total Affected Targets: <span style={{ color: '#f8fafc', fontWeight: 'bold' }}>{selectedPlan.dryRun.totalAffected}</span> (bounded &lt;= 500)
              </div>
              <div style={{ fontSize: '13px', color: '#94a3b8', marginTop: '2px' }}>
                External Network Budget: <span style={{ color: '#4ade80', fontWeight: 'bold' }}>0 Calls</span>
              </div>
            </div>

            <div style={{ backgroundColor: '#0f172a', padding: '16px', borderRadius: '6px', border: '1px solid #334155' }}>
              <div style={{ color: '#4ade80', fontWeight: 'bold', fontSize: '14px' }}>Preservation Guarantee</div>
              <div style={{ fontSize: '13px', color: '#94a3b8', marginTop: '6px' }}>
                Immutable Evidence: <span style={{ color: '#4ade80' }}>100% Preserved</span>
              </div>
              <div style={{ fontSize: '13px', color: '#94a3b8', marginTop: '2px' }}>
                Quarantine Mode: <span style={{ color: '#f8fafc' }}>Isolated Read-Only Container</span>
              </div>
            </div>

            <div style={{ backgroundColor: '#0f172a', padding: '16px', borderRadius: '6px', border: '1px solid #334155' }}>
              <div style={{ color: '#fbbf24', fontWeight: 'bold', fontSize: '14px' }}>Independent Verification</div>
              <div style={{ fontSize: '13px', color: '#94a3b8', marginTop: '6px' }}>
                Action Completed != Containment Verified
              </div>
              <div style={{ fontSize: '13px', color: '#4ade80', marginTop: '2px' }}>
                All 3 Postconditions Satisfied
              </div>
            </div>
          </div>

          <div style={{ backgroundColor: '#0f172a', padding: '16px', borderRadius: '6px', border: '1px solid #334155' }}>
            <div style={{ fontWeight: 'bold', fontSize: '14px', marginBottom: '8px' }}>Potential Side Effects & Bounded Scope</div>
            <ul style={{ margin: 0, paddingLeft: '20px', color: '#94a3b8', fontSize: '13px' }}>
              {selectedPlan.dryRun.sideEffects.map((eff, i) => (
                <li key={i} style={{ marginBottom: '4px' }}>{eff}</li>
              ))}
            </ul>
          </div>
        </div>
      )}

      {/* TAB CONTENT: RECOVERY */}
      {activeTab === 'recovery' && (
        <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', padding: '20px', border: '1px solid #334155' }}>
          <h2 style={{ fontSize: '18px', fontWeight: 'bold', marginTop: 0, marginBottom: '8px' }}>Safe Recovery Coordination Engine</h2>
          <p style={{ color: '#94a3b8', fontSize: '14px', marginBottom: '20px' }}>
            Recovery requires independently verified containment, proven root cause, trustworthy sources of truth, and signed operator approval.
          </p>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px', marginBottom: '20px' }}>
            <div style={{ backgroundColor: '#0f172a', padding: '16px', borderRadius: '6px', border: '1px solid #334155' }}>
              <div style={{ fontWeight: 'bold', fontSize: '14px', color: '#38bdf8', marginBottom: '10px' }}>Recovery Prerequisites Checklist</div>
              {[
                { label: 'Containment Independently Verified', ok: true },
                { label: 'Root Cause Confidence >= 0.60', ok: true },
                { label: 'Source of Truth Trustworthy (Audit Intact)', ok: true },
                { label: 'Backup / Reconstruction Baseline Available', ok: true },
                { label: 'Zero Outbound Network Budget Compliant', ok: true },
                { label: 'Cryptographically Bound Approval Signed', ok: true },
              ].map((item, i) => (
                <div key={i} style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '13px', marginBottom: '6px' }}>
                  {item.ok ? <CheckCircle size={16} color="#4ade80" /> : <XCircle size={16} color="#f87171" />}
                  <span style={{ color: item.ok ? '#f8fafc' : '#94a3b8' }}>{item.label}</span>
                </div>
              ))}
            </div>

            <div style={{ backgroundColor: '#0f172a', padding: '16px', borderRadius: '6px', border: '1px solid #334155' }}>
              <div style={{ fontWeight: 'bold', fontSize: '14px', color: '#fbbf24', marginBottom: '10px' }}>Postcondition Verification Rules</div>
              <p style={{ fontSize: '12px', color: '#94a3b8', lineHeight: '1.5', margin: 0 }}>
                A recovery task completing does not constitute recovery. The engine independently confirms derived state matches authoritative evidence, recomputed hashes verify across all dependent findings, and downstream recertification is scheduled.
              </p>
              <div style={{ marginTop: '12px', padding: '8px 12px', backgroundColor: '#1e293b', borderRadius: '4px', fontSize: '12px', color: '#4ade80' }}>
                Status: Verified Recovery Eligible
              </div>
            </div>
          </div>
        </div>
      )}

      {/* TAB CONTENT: SEQUENCING */}
      {activeTab === 'sequencing' && (
        <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', padding: '20px', border: '1px solid #334155' }}>
          <h2 style={{ fontSize: '18px', fontWeight: 'bold', marginTop: 0, marginBottom: '8px' }}>Dependency-Aware Action Sequencer</h2>
          <p style={{ color: '#94a3b8', fontSize: '14px', marginBottom: '20px' }}>
            Topologically sorted DAG ensuring read-only verifications precede mutations, cycle detection prevents circular deadlocks, and rollbacks execute in inverted LIFO order.
          </p>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '12px', backgroundColor: '#0f172a', padding: '14px', borderRadius: '6px', borderLeft: '4px solid #38bdf8' }}>
              <span style={{ fontWeight: 'bold', color: '#38bdf8' }}>Stage 1</span>
              <div>
                <div style={{ fontWeight: 'bold', color: '#f8fafc', fontSize: '14px' }}>act-01: verify_evidence_references</div>
                <div style={{ fontSize: '12px', color: '#94a3b8' }}>Prerequisites: None (Read-Only Investigation Root)</div>
              </div>
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: '12px', backgroundColor: '#0f172a', padding: '14px', borderRadius: '6px', borderLeft: '4px solid #4ade80' }}>
              <span style={{ fontWeight: 'bold', color: '#4ade80' }}>Stage 2</span>
              <div>
                <div style={{ fontWeight: 'bold', color: '#f8fafc', fontSize: '14px' }}>act-02: mark_derived_state_stale & act-03: quarantine_derived_artifact</div>
                <div style={{ fontSize: '12px', color: '#94a3b8' }}>Prerequisites: [act-01] (Reversible Bounded State Changes)</div>
              </div>
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: '12px', backgroundColor: '#0f172a', padding: '14px', borderRadius: '6px', borderLeft: '4px solid #fbbf24' }}>
              <span style={{ fontWeight: 'bold', color: '#fbbf24' }}>Stage 3</span>
              <div>
                <div style={{ fontWeight: 'bold', color: '#f8fafc', fontSize: '14px' }}>Containment Postcondition Verification</div>
                <div style={{ fontSize: '12px', color: '#94a3b8' }}>Asserts stale flags and quarantine isolation across target set</div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* TAB CONTENT: TIMELINE */}
      {activeTab === 'timeline' && (
        <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', padding: '20px', border: '1px solid #334155' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div>
              <h2 style={{ fontSize: '18px', fontWeight: 'bold', margin: 0 }}>Tamper-Evident Hash-Linked Audit Trail</h2>
              <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '4px' }}>Cryptographically anchored to Stage 352 durable audit chain architecture</div>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', backgroundColor: '#14532d', color: '#4ade80', padding: '6px 12px', borderRadius: '4px', fontSize: '12px', fontWeight: 'bold' }}>
              <ShieldCheck size={16} /> Audit Continuity: 100% Intact
            </div>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            {timelineEntries.map((e) => (
              <div key={e.seq} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', backgroundColor: '#0f172a', padding: '12px', borderRadius: '6px', border: '1px solid #334155' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                  <span style={{ color: '#64748b', fontFamily: 'monospace', fontSize: '12px' }}>#{e.seq}</span>
                  <div>
                    <div style={{ fontWeight: 'bold', color: '#f8fafc', fontSize: '13px' }}>{e.action}</div>
                    <div style={{ fontSize: '11px', color: '#94a3b8' }}>Entity: {e.entity} | {e.time}</div>
                  </div>
                </div>
                <div style={{ textAlign: 'right' }}>
                  <div style={{ fontFamily: 'monospace', fontSize: '11px', color: '#38bdf8' }}>{e.hash}</div>
                  <span style={{ fontSize: '10px', textTransform: 'uppercase', color: '#4ade80' }}>Verified Chained</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB CONTENT: CLOSURE */}
      {activeTab === 'closure' && (
        <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', padding: '20px', border: '1px solid #334155' }}>
          <h2 style={{ fontSize: '18px', fontWeight: 'bold', marginTop: 0, marginBottom: '8px' }}>Controlled Incident Closure & Reopening Engine</h2>
          <p style={{ color: '#94a3b8', fontSize: '14px', marginBottom: '20px' }}>
            Enforces strict state transitions across 10 closure states. Automatic reopening is triggered immediately if subsequent observations affect contained assets.
          </p>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: '10px', marginBottom: '20px' }}>
            {[
              'OPEN',
              'CONTAINMENT_VERIFIED',
              'RECOVERY_VERIFIED',
              'RESOLVED_WITH_LIMITATIONS',
              'CLOSED',
              'CLOSED_WITH_LIMITATIONS',
              'REOPENED',
              'BLOCKED',
              'UNRESOLVED',
              'REQUIRES_MANUAL_REVIEW',
            ].map((st) => {
              const isCurr = st === kpiStats.closureState;
              return (
                <div
                  key={st}
                  style={{
                    padding: '12px',
                    borderRadius: '6px',
                    backgroundColor: isCurr ? '#0284c7' : '#0f172a',
                    border: isCurr ? '1px solid #38bdf8' : '1px solid #334155',
                    textAlign: 'center',
                  }}
                >
                  <div style={{ fontSize: '11px', fontWeight: 'bold', color: isCurr ? '#ffffff' : '#94a3b8' }}>{st}</div>
                  {isCurr && <div style={{ fontSize: '10px', color: '#e0f2fe', marginTop: '4px' }}>Active State</div>}
                </div>
              );
            })}
          </div>

          <div style={{ backgroundColor: '#0f172a', padding: '16px', borderRadius: '6px', border: '1px solid #334155' }}>
            <div style={{ fontWeight: 'bold', fontSize: '14px', color: '#4ade80', marginBottom: '6px' }}>Automatic Reopening Engine Guard Active</div>
            <p style={{ fontSize: '12px', color: '#94a3b8', margin: 0, lineHeight: '1.5' }}>
              Monitoring 3 contained entities for regression or unexplained mutations. Any subsequent anomaly detected on `evidence_record:ev-9901`, `view:summary-findings-01`, or `artifact:derived-payload-01` will transition this incident immediately to `REOPENED` and suspend dependent certifications.
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
