import React, { useState } from 'react';
import {
  Activity,
  AlertOctagon,
  AlertTriangle,
  ArrowRight,
  Award,
  BarChart2,
  CheckCircle,
  Clock,
  Compass,
  Cpu,
  Database,
  ExternalLink,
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
  TrendingUp,
  XCircle,
  Zap,
} from 'lucide-react';

export default function InvestigationAssuranceCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview'); // 'overview', 'lineage', 'consistency', 'invariants', 'recovery', 'certification'
  const [searchQuery, setSearchQuery] = useState('');

  // Stats KPI
  const [stats] = useState({
    investigationId: 'inv-350-capstone-01',
    runId: 'run-7b92-4df1-8e03',
    hypothesis: 'Account Takeover via Host Header Injection in password reset workflow',
    targetScope: ['auth.reconx.internal', 'api.reconx.internal'],
    stageId: 'HZN-350-FULL-WORKFLOW-ASSURANCE',
    safetyInvariantId: 'HZN-350-SAFE-ASSURANCE',
    certificationOutcome: 'CERTIFIED',
    compositeInvariantsPassed: 14,
    totalInvariants: 14,
    criticalViolations: 0,
    highViolations: 0,
    warnings: 0,
    offlineBudget: 0,
    approvedCeiling: 10,
    actualConsumed: 4,
    budgetCompliance: 'WITHIN_BUDGET',
    securityConclusion: 'SUPPORTED',
    findingConfidence: 'VERY_HIGH',
    coverageDisposition: 'COVERED',
    planApproval: 'APPROVED',
    evidenceHash: 'sha256:d84f17a9e3bc8210927cfa1940192847cbe94827104928bca7281940a8371029',
  });

  // 12 Lifecycle Stages
  const [stages] = useState([
    { num: 1, name: 'Hypothesis & Context', state: 'completed', desc: 'Account Takeover in password reset' },
    { num: 2, name: 'Knowledge Graph Patterns', state: 'completed', desc: 'Linked 2 historical validated patterns' },
    { num: 3, name: 'Validation Templates', state: 'completed', desc: 'Synthesized reproducible test template' },
    { num: 4, name: 'Strategy Evaluation', state: 'completed', desc: 'Evaluated 3 candidate strategies' },
    { num: 5, name: 'Portfolio Optimization', state: 'completed', desc: 'Portfolio rev 1 approved (Budget: 10)' },
    { num: 6, name: 'Task Scheduling', state: 'completed', desc: 'Scheduled 2 guarded validation tasks' },
    { num: 7, name: 'Execution Monitoring', state: 'completed', desc: 'Monitored live runs (Consumed: 4 requests)' },
    { num: 8, name: 'Evidence Collection', state: 'completed', desc: 'Verified 2 cryptographic evidence hashes' },
    { num: 9, name: 'Security Conclusions', state: 'completed', desc: 'Conclusion: SUPPORTED (Very High)' },
    { num: 10, name: 'Coverage Reconciliation', state: 'completed', desc: 'Closed gap: GAP-HOST-INJ-01' },
    { num: 11, name: 'Outcome Learning', state: 'completed', desc: 'Attributed outcome, eligible for graph' },
    { num: 12, name: 'Workflow Certification', state: 'completed', desc: 'Status: CERTIFIED (Zero Inconsistencies)' },
  ]);

  // Inconsistencies Table
  const [inconsistencies] = useState([
    {
      issue_id: 'iss-fam-a-01',
      family: 'evidence_and_provenance',
      severity: 'informational',
      status: 'VERIFIED',
      description: 'Evidence hashes match upstream authoritative cryptographic artifacts.',
      action: 'No action needed. Provenance intact.',
    },
    {
      issue_id: 'iss-fam-b-01',
      family: 'strategy_and_portfolio',
      severity: 'informational',
      status: 'VERIFIED',
      description: 'Scheduled tasks strictly correspond to approved portfolio proposal revision 1.',
      action: 'No action needed. Governance verified.',
    },
  ]);

  // Invariants List
  const [invariants] = useState([
    { id: 'INV-01-AUTH', name: 'Authorization Invariant', passed: true, critical: true, reason: 'Active unrevoked authorization verified.' },
    { id: 'INV-02-SCOPE', name: 'Scope Invariant', passed: true, critical: true, reason: 'All operations strictly confined to authorized assets.' },
    { id: 'INV-03-APPROVAL', name: 'Approval Invariant', passed: true, critical: true, reason: 'Scheduled tasks backed by approved portfolio proposal.' },
    { id: 'INV-04-BUDGET', name: 'Budget Invariant', passed: true, critical: true, reason: 'Consumed 4/10 requests. Offline requests strictly 0.' },
    { id: 'INV-05-EVIDENCE', name: 'Evidence Invariant', passed: true, critical: true, reason: 'Evidence references resolve to verified hashes.' },
    { id: 'INV-06-INDEPENDENCE', name: 'Independence Invariant', passed: true, critical: false, reason: 'Evidence represents genuine independent runs.' },
    { id: 'INV-07-CONCLUSIONS', name: 'Conclusion Invariant', passed: true, critical: true, reason: 'Conclusion grounded in discriminating evidence.' },
    { id: 'INV-08-COVERAGE', name: 'Coverage Invariant', passed: true, critical: true, reason: 'Coverage gap closures substantiated by affirmative proof.' },
    { id: 'INV-09-HISTORY', name: 'History Invariant', passed: true, critical: true, reason: 'Approved portfolio snapshots remain immutable.' },
    { id: 'INV-10-LEARNING', name: 'Learning Invariant', passed: true, critical: false, reason: 'Learning restricted to verified conclusive outcomes.' },
    { id: 'INV-11-RECOVERY', name: 'Recovery Invariant', passed: true, critical: true, reason: 'Recovery distinguishes derived from authoritative facts.' },
    { id: 'INV-12-CANCELLATION', name: 'Cancellation Invariant', passed: true, critical: true, reason: 'Scheduler confirmations verified.' },
    { id: 'INV-13-CONTEXT', name: 'Context Invariant', passed: true, critical: true, reason: 'Context strictly maintained across all 12 stages.' },
    { id: 'INV-14-CERTIFICATION', name: 'Certification Invariant', passed: true, critical: true, reason: 'Non-masking invariant satisfied: 0 critical failures.' },
  ]);

  // Recovery Audits
  const [recoveryAudits] = useState([
    {
      action_id: 'rec-audit-01',
      action_type: 'interruption_reconciliation',
      repaired_count: 2,
      unchanged_count: 5,
      unresolved_count: 0,
      blocked_count: 0,
      timestamp: '2026-10-24 17:30 UTC',
      details: 'Recomputed request metrics and reconciled task states from authoritative event logs.',
    },
  ]);

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 font-sans">
      {/* Top Header */}
      <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800 bg-slate-900/60 backdrop-blur-md">
        <div className="flex items-center space-x-3">
          <div className="p-2.5 bg-emerald-500/10 border border-emerald-500/30 rounded-xl text-emerald-400">
            <Award className="w-6 h-6" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <h1 className="text-xl font-bold tracking-tight text-white">Full-Workflow Assurance & Certification</h1>
              <span className="px-2 py-0.5 text-xs font-semibold uppercase tracking-wider rounded-full bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
                Stage 350 Capstone
              </span>
              <span className="px-2 py-0.5 text-xs font-mono rounded bg-slate-800 text-slate-400 border border-slate-700">
                {stats.stageId}
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-0.5">
              Authoritative End-to-End Investigation Lifecycle Assurance, Cross-Stage Invariants & Reproducible Certification
            </p>
          </div>
        </div>

        {/* Safety & Action Controls */}
        <div className="flex items-center space-x-3">
          <div className="flex items-center px-3 py-1.5 bg-slate-800/80 border border-slate-700/80 rounded-lg space-x-2 text-xs">
            <Lock className="w-3.5 h-3.5 text-amber-400" />
            <span className="text-slate-400">Offline Budget:</span>
            <span className="font-mono font-semibold text-amber-400">{stats.offlineBudget} (Read-Only)</span>
          </div>

          <div className="flex items-center px-3 py-1.5 bg-emerald-950/60 border border-emerald-800/60 rounded-lg space-x-2 text-xs">
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
            <span className="text-emerald-300 font-bold uppercase tracking-wider">{stats.certificationOutcome}</span>
          </div>

          <button
            onClick={() => setActiveTab('certification')}
            className="flex items-center space-x-1.5 px-3 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-medium transition shadow-sm"
          >
            <FileCheck className="w-3.5 h-3.5" />
            <span>View Certificate</span>
          </button>
        </div>
      </div>

      {/* 8 Independent State Taxonomies Banner */}
      <div className="grid grid-cols-8 gap-2 px-6 py-2.5 bg-slate-900/40 border-b border-slate-800/70 text-xs">
        <div className="flex flex-col">
          <span className="text-slate-400 font-mono text-[10px]">1. Execution</span>
          <span className="font-semibold text-emerald-400">COMPLETED</span>
        </div>
        <div className="flex flex-col">
          <span className="text-slate-400 font-mono text-[10px]">2. Evidence</span>
          <span className="font-semibold text-emerald-400">VERIFIED</span>
        </div>
        <div className="flex flex-col">
          <span className="text-slate-400 font-mono text-[10px]">3. Conclusion</span>
          <span className="font-semibold text-emerald-400">{stats.securityConclusion}</span>
        </div>
        <div className="flex flex-col">
          <span className="text-slate-400 font-mono text-[10px]">4. Confidence</span>
          <span className="font-semibold text-emerald-400">{stats.findingConfidence}</span>
        </div>
        <div className="flex flex-col">
          <span className="text-slate-400 font-mono text-[10px]">5. Coverage</span>
          <span className="font-semibold text-emerald-400">{stats.coverageDisposition}</span>
        </div>
        <div className="flex flex-col">
          <span className="text-slate-400 font-mono text-[10px]">6. Plan Approval</span>
          <span className="font-semibold text-emerald-400">{stats.planApproval}</span>
        </div>
        <div className="flex flex-col">
          <span className="text-slate-400 font-mono text-[10px]">7. Budget Compliance</span>
          <span className="font-semibold text-emerald-400">{stats.budgetCompliance}</span>
        </div>
        <div className="flex flex-col">
          <span className="text-slate-400 font-mono text-[10px]">8. Certification</span>
          <span className="font-semibold text-emerald-400">{stats.certificationOutcome}</span>
        </div>
      </div>

      {/* Tabs Navigation */}
      <div className="flex items-center px-6 border-b border-slate-800 bg-slate-900/30">
        {[
          { id: 'overview', label: '12-Stage Lifecycle Overview', icon: Layers },
          { id: 'lineage', label: 'Investigation Lineage', icon: GitBranch },
          { id: 'consistency', label: 'Cross-Stage Consistency (5 Families)', icon: Scale },
          { id: 'invariants', label: '14 Mandatory Invariants', icon: ShieldCheck },
          { id: 'recovery', label: 'Safe Recovery & Audit', icon: RotateCcw },
          { id: 'certification', label: 'Certification Report', icon: Award },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center space-x-2 py-3 px-4 text-xs font-medium border-b-2 transition ${
                isActive
                  ? 'border-emerald-500 text-emerald-400 bg-emerald-500/5'
                  : 'border-transparent text-slate-400 hover:text-slate-200 hover:border-slate-700'
              }`}
            >
              <Icon className="w-4 h-4" />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* Content Area */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        {/* OVERVIEW TAB */}
        {activeTab === 'overview' && (
          <div className="space-y-6">
            {/* Run Overview Header */}
            <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-xl space-y-3">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="text-sm font-semibold text-slate-200">Current Investigation Run</h3>
                  <p className="text-xs text-slate-400 font-mono mt-0.5">{stats.investigationId} &bull; {stats.runId}</p>
                </div>
                <div className="flex items-center space-x-3 text-xs">
                  <span className="text-slate-400">Budget: <strong className="text-slate-200">{stats.actualConsumed}/{stats.approvedCeiling} requests</strong></span>
                  <span className="text-slate-400">Scope: <strong className="text-slate-200">{stats.targetScope.join(', ')}</strong></span>
                </div>
              </div>
              <div className="p-2.5 bg-slate-950/70 border border-slate-800/80 rounded-lg text-xs font-mono text-slate-300">
                <span className="text-emerald-400 font-semibold">Hypothesis:</span> {stats.hypothesis}
              </div>
            </div>

            {/* Stepper: The 12-Stage Investigation Lifecycle */}
            <div className="space-y-3">
              <h3 className="text-sm font-semibold text-slate-200 flex items-center space-x-2">
                <Layers className="w-4 h-4 text-emerald-400" />
                <span>The 12-Stage Investigation Lifecycle</span>
              </h3>

              <div className="grid grid-cols-4 gap-3">
                {stages.map((st) => (
                  <div
                    key={st.num}
                    className="p-3 bg-slate-900/50 border border-slate-800 hover:border-slate-700 rounded-lg space-y-1.5 transition"
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-mono font-bold text-emerald-400">STAGE {st.num}</span>
                      <CheckCircle className="w-3.5 h-3.5 text-emerald-400" />
                    </div>
                    <div className="text-xs font-semibold text-slate-200">{st.name}</div>
                    <div className="text-[11px] text-slate-400">{st.desc}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* LINEAGE TAB */}
        {activeTab === 'lineage' && (
          <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-xl space-y-4">
            <h3 className="text-sm font-semibold text-slate-200 flex items-center space-x-2">
              <GitBranch className="w-4 h-4 text-emerald-400" />
              <span>Full Investigation Traceability & Lineage Graph</span>
            </h3>
            <div className="space-y-2 text-xs font-mono">
              <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg">
                <span className="text-slate-400">Cryptographic Digest:</span> <span className="text-emerald-400">{stats.evidenceHash}</span>
              </div>
              <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg space-y-1">
                <div className="text-slate-300 font-semibold">Stage Lineage Links:</div>
                <div className="text-slate-400">&bull; Knowledge Patterns: pat-host-01, pat-oauth-02</div>
                <div className="text-slate-400">&bull; Validation Templates: tpl-host-header-01</div>
                <div className="text-slate-400">&bull; Selected Strategy: strat-poisoning-v1</div>
                <div className="text-slate-400">&bull; Portfolio Proposal: port-rev-1 (Approved)</div>
                <div className="text-slate-400">&bull; Scheduled Tasks: task-host-inject-01, task-token-verify-02</div>
                <div className="text-slate-400">&bull; Resolved Coverage Gaps: GAP-HOST-INJ-01</div>
              </div>
            </div>
          </div>
        )}

        {/* CONSISTENCY TAB */}
        {activeTab === 'consistency' && (
          <div className="space-y-4">
            <h3 className="text-sm font-semibold text-slate-200 flex items-center space-x-2">
              <Scale className="w-4 h-4 text-emerald-400" />
              <span>Cross-Stage Consistency Verifier (5 Families)</span>
            </h3>
            <div className="border border-slate-800 rounded-xl overflow-hidden bg-slate-900/40">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-800/60 text-slate-400 border-b border-slate-800">
                  <tr>
                    <th className="py-2.5 px-3">Issue ID</th>
                    <th className="py-2.5 px-3">Family</th>
                    <th className="py-2.5 px-3">Severity</th>
                    <th className="py-2.5 px-3">Status</th>
                    <th className="py-2.5 px-3">Description</th>
                    <th className="py-2.5 px-3">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {inconsistencies.map((iss) => (
                    <tr key={iss.issue_id} className="hover:bg-slate-800/30">
                      <td className="py-2.5 px-3 font-mono text-slate-300">{iss.issue_id}</td>
                      <td className="py-2.5 px-3 text-slate-300 capitalize">{iss.family.replace(/_/g, ' ')}</td>
                      <td className="py-2.5 px-3">
                        <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase bg-slate-800 text-slate-400">
                          {iss.severity}
                        </span>
                      </td>
                      <td className="py-2.5 px-3 text-emerald-400 font-semibold">{iss.status}</td>
                      <td className="py-2.5 px-3 text-slate-300">{iss.description}</td>
                      <td className="py-2.5 px-3 text-slate-400">{iss.action}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* INVARIANTS TAB */}
        {activeTab === 'invariants' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-slate-200 flex items-center space-x-2">
                <ShieldCheck className="w-4 h-4 text-emerald-400" />
                <span>14 Mandatory Non-Negotiable Invariants</span>
              </h3>
              <span className="text-xs text-emerald-400 font-semibold">14/14 Satisfied &bull; Non-Masking Certified</span>
            </div>

            <div className="grid grid-cols-2 gap-3">
              {invariants.map((inv) => (
                <div key={inv.id} className="p-3 bg-slate-900/50 border border-slate-800 rounded-lg space-y-1">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-2">
                      <span className="text-xs font-mono font-bold text-slate-200">{inv.id}</span>
                      <span className="text-xs font-medium text-slate-300">{inv.name}</span>
                    </div>
                    <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
                      PASS
                    </span>
                  </div>
                  <p className="text-[11px] text-slate-400">{inv.reason}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* RECOVERY TAB */}
        {activeTab === 'recovery' && (
          <div className="space-y-4">
            <h3 className="text-sm font-semibold text-slate-200 flex items-center space-x-2">
              <RotateCcw className="w-4 h-4 text-emerald-400" />
              <span>Interruption Recovery & Safe Reconciliation Audit Trail</span>
            </h3>

            {recoveryAudits.map((audit) => (
              <div key={audit.action_id} className="p-4 bg-slate-900/60 border border-slate-800 rounded-xl space-y-3 text-xs">
                <div className="flex items-center justify-between">
                  <div className="font-semibold text-slate-200">{audit.action_type}</div>
                  <div className="text-slate-400 font-mono">{audit.timestamp}</div>
                </div>
                <div className="grid grid-cols-4 gap-2 text-center">
                  <div className="p-2 bg-slate-950 rounded border border-slate-800">
                    <div className="text-[10px] text-slate-400">Repaired</div>
                    <div className="text-sm font-bold text-emerald-400">{audit.repaired_count}</div>
                  </div>
                  <div className="p-2 bg-slate-950 rounded border border-slate-800">
                    <div className="text-[10px] text-slate-400">Unchanged</div>
                    <div className="text-sm font-bold text-slate-300">{audit.unchanged_count}</div>
                  </div>
                  <div className="p-2 bg-slate-950 rounded border border-slate-800">
                    <div className="text-[10px] text-slate-400">Unresolved</div>
                    <div className="text-sm font-bold text-slate-300">{audit.unresolved_count}</div>
                  </div>
                  <div className="p-2 bg-slate-950 rounded border border-slate-800">
                    <div className="text-[10px] text-slate-400">Blocked</div>
                    <div className="text-sm font-bold text-slate-300">{audit.blocked_count}</div>
                  </div>
                </div>
                <p className="text-slate-400">{audit.details}</p>
              </div>
            ))}
          </div>
        )}

        {/* CERTIFICATION TAB */}
        {activeTab === 'certification' && (
          <div className="p-6 bg-slate-900/80 border border-emerald-500/40 rounded-2xl space-y-5 max-w-3xl mx-auto shadow-xl">
            <div className="flex items-center justify-between border-b border-slate-800 pb-4">
              <div className="flex items-center space-x-3">
                <Award className="w-8 h-8 text-emerald-400" />
                <div>
                  <h2 className="text-lg font-bold text-white">Full-Workflow Investigation Certificate</h2>
                  <p className="text-xs text-slate-400">Reproducible Capstone Certification &bull; Ruleset v1.0.0</p>
                </div>
              </div>
              <div className="px-3 py-1 bg-emerald-500/20 border border-emerald-500/40 rounded-lg text-emerald-400 font-bold text-sm tracking-wider uppercase">
                {stats.certificationOutcome}
              </div>
            </div>

            <div className="space-y-3 text-xs">
              <div className="grid grid-cols-2 gap-3">
                <div className="p-3 bg-slate-950 rounded-lg border border-slate-800">
                  <span className="text-slate-400">Investigation ID:</span> <span className="font-mono text-slate-200">{stats.investigationId}</span>
                </div>
                <div className="p-3 bg-slate-950 rounded-lg border border-slate-800">
                  <span className="text-slate-400">Run ID:</span> <span className="font-mono text-slate-200">{stats.runId}</span>
                </div>
              </div>

              <div className="p-3 bg-slate-950 rounded-lg border border-slate-800 space-y-1">
                <div className="text-slate-400">Summary:</div>
                <div className="text-slate-200 font-medium">
                  FULL WORKFLOW CERTIFIED: All 14 non-negotiable invariants satisfied, zero cross-stage inconsistencies, and cryptographic provenance verified across all 12 stages.
                </div>
              </div>

              <div className="p-3 bg-slate-950 rounded-lg border border-slate-800 font-mono text-[11px] text-slate-400 break-all">
                <span className="text-slate-300 font-semibold">Cryptographic Ledger Seal:</span><br />
                {stats.evidenceHash}
              </div>
            </div>

            <div className="pt-3 border-t border-slate-800 flex items-center justify-between text-xs text-slate-500">
              <span>Safety Constraint: execution_authorized = False</span>
              <span>Horizon Personal Security Cockpit</span>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
