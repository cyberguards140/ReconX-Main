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
  Hash,
  HelpCircle,
  Layers,
  Lock,
  RefreshCw,
  RotateCcw,
  Scale,
  Search,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Terminal,
  XCircle,
  Zap,
} from 'lucide-react';

export default function InvestigationRepairCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('defects'); // 'defects', 'proposals', 'executions', 'audit'
  const [searchQuery, setSearchQuery] = useState('');

  // Stats KPI
  const [stats] = useState({
    investigationId: 'inv-351-integrity-01',
    runId: 'run-8c11-9ef2-1a44',
    hypothesis: 'SSRF in avatar URL preview service',
    stageId: 'HZN-351-INTEGRITY-REPAIR',
    safetyInvariantId: 'HZN-351-SAFE-REPAIR',
    offlineBudget: 0,
    executionAuthorized: false,
    activeDefects: 2,
    proposalsPending: 1,
    repairsVerified: 4,
    auditEventsCount: 18,
  });

  const [defects] = useState([
    {
      id: 'iss-a-01',
      family: 'Family A: Derived State',
      severity: 'medium',
      rule: 'RULE_DERIVED_BUDGET_DRIFT',
      eligibility: 'AUTO_REPAIR_SAFE',
      status: 'verified',
      description: 'Run budget counter desynchronized from authoritative event log (recorded: 1, events: 5).',
      sourceOfTruth: 'authoritative_event_log (events_count:2)',
    },
    {
      id: 'iss-b-02',
      family: 'Family B: Relationship',
      severity: 'high',
      rule: 'RULE_REL_DANGLING_TASK',
      eligibility: 'AUTO_REPAIR_SAFE',
      status: 'verified',
      description: 'Task task-2 scheduled but missing terminal state mapping in task_states dictionary.',
      sourceOfTruth: 'confirmed_scheduler_record',
    },
    {
      id: 'iss-f-03',
      family: 'Family F: Conclusion & Coverage',
      severity: 'critical',
      rule: 'RULE_COV_UNSUPPORTED_CLOSURE',
      eligibility: 'APPROVAL_REQUIRED',
      status: 'proposed',
      description: 'Coverage gap gap-csrf-02 marked closed without affirmative verification scan evidence.',
      sourceOfTruth: 'canonical_evidence_registry',
    },
    {
      id: 'iss-d-04',
      family: 'Family D: Evidence Provenance',
      severity: 'critical',
      rule: 'RULE_EVID_DIGEST_MISMATCH',
      eligibility: 'REPAIR_PROHIBITED',
      status: 'blocked',
      description: 'Raw evidence bytes digest mismatch. Evidence mutation strictly prohibited by invariant.',
      sourceOfTruth: 'canonical_evidence_registry',
    },
  ]);

  const [proposals] = useState([
    {
      id: 'prop-77a1',
      issueId: 'iss-f-03',
      title: 'Reopen Coverage Gap gap-csrf-02',
      targetSubsystem: 'coverage_reconciler',
      status: 'awaiting_approval',
      reversibility: 'REVERSIBLE',
      requiredPermissions: ['ANALYST_APPROVAL_TOKEN'],
      modifications: [
        { field: 'resolved_gap_ids', before: '["gap-auth-01", "gap-csrf-02"]', after: '["gap-auth-01"]' },
      ],
      sideEffects: ['Downgrades Stage 350 certification from CERTIFIED to CERTIFIED_WITH_LIMITATIONS.'],
    },
  ]);

  const [auditEntries] = useState([
    {
      id: 'aud-01',
      timestamp: '2026-10-24T18:45:00Z',
      action: 'diagnose_issue',
      actor: 'system_integrity_engine',
      state: 'detected',
      details: 'Detected budget drift in run-8c11-9ef2-1a44: counter drifted from authoritative events.',
    },
    {
      id: 'aud-02',
      timestamp: '2026-10-24T18:46:12Z',
      action: 'propose_repair',
      actor: 'system_integrity_engine',
      state: 'proposed',
      details: 'Generated minimal atomic modification plan prop-77a1 for issue iss-f-03.',
    },
    {
      id: 'aud-03',
      timestamp: '2026-10-24T18:47:30Z',
      action: 'execute_repair_success',
      actor: 'system_integrity_engine',
      state: 'verified',
      details: 'Executed budget reconciler repair under fingerprint lock. Rollback not required.',
    },
  ]);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between pb-4 border-b border-gray-800 gap-4">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-bold text-white tracking-tight">
              Investigation Integrity Repair & Recovery
            </h1>
            <span className="px-2.5 py-0.5 text-xs font-semibold rounded-full bg-emerald-900/60 text-emerald-300 border border-emerald-700/50">
              Stage 351 Operational
            </span>
          </div>
          <p className="text-sm text-gray-400 mt-1">
            Automated defect diagnosis, minimal non-expanding repair planning, guarded atomic rollback execution, and downstream invalidation.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <div className="flex items-center gap-1.5 px-3 py-1.5 bg-gray-900 border border-gray-800 rounded-lg text-xs font-mono text-gray-300">
            <Lock className="w-3.5 h-3.5 text-emerald-400" />
            <span>Budget: 0 Req (Local-First)</span>
          </div>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="bg-gray-900/60 border border-gray-800 p-4 rounded-xl">
          <div className="text-xs font-medium text-gray-400">Stage Identifier</div>
          <div className="text-sm font-mono font-bold text-emerald-400 mt-1">{stats.stageId}</div>
          <div className="text-xs text-gray-500 mt-1 font-mono">{stats.safetyInvariantId}</div>
        </div>
        <div className="bg-gray-900/60 border border-gray-800 p-4 rounded-xl">
          <div className="text-xs font-medium text-gray-400">Active Defects</div>
          <div className="text-2xl font-bold text-amber-400 mt-1">{stats.activeDefects}</div>
          <div className="text-xs text-gray-500 mt-1">Across 6 defect families</div>
        </div>
        <div className="bg-gray-900/60 border border-gray-800 p-4 rounded-xl">
          <div className="text-xs font-medium text-gray-400">Pending Proposals</div>
          <div className="text-2xl font-bold text-cyan-400 mt-1">{stats.proposalsPending}</div>
          <div className="text-xs text-gray-500 mt-1">Awaiting analyst token</div>
        </div>
        <div className="bg-gray-900/60 border border-gray-800 p-4 rounded-xl">
          <div className="text-xs font-medium text-gray-400">Verified Repairs</div>
          <div className="text-2xl font-bold text-emerald-400 mt-1">{stats.repairsVerified}</div>
          <div className="text-xs text-gray-500 mt-1">100% atomic rollbacks safe</div>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex border-b border-gray-800 gap-2">
        <button
          onClick={() => setActiveTab('defects')}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
            activeTab === 'defects'
              ? 'border-emerald-500 text-emerald-400'
              : 'border-transparent text-gray-400 hover:text-gray-200'
          }`}
        >
          Diagnosed Defects ({defects.length})
        </button>
        <button
          onClick={() => setActiveTab('proposals')}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
            activeTab === 'proposals'
              ? 'border-emerald-500 text-emerald-400'
              : 'border-transparent text-gray-400 hover:text-gray-200'
          }`}
        >
          Repair Proposals ({proposals.length})
        </button>
        <button
          onClick={() => setActiveTab('audit')}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
            activeTab === 'audit'
              ? 'border-emerald-500 text-emerald-400'
              : 'border-transparent text-gray-400 hover:text-gray-200'
          }`}
        >
          Append-Only Audit Trail ({auditEntries.length})
        </button>
      </div>

      {/* Tab: Defects */}
      {activeTab === 'defects' && (
        <div className="space-y-4">
          <div className="bg-gray-900 border border-gray-800 rounded-xl overflow-hidden">
            <table className="w-full text-left text-sm text-gray-300">
              <thead className="bg-gray-950/60 text-xs font-semibold text-gray-400 border-b border-gray-800">
                <tr>
                  <th className="p-3">Defect ID</th>
                  <th className="p-3">Family</th>
                  <th className="p-3">Severity</th>
                  <th className="p-3">Detection Rule</th>
                  <th className="p-3">Eligibility Class</th>
                  <th className="p-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-800">
                {defects.map((d) => (
                  <tr key={d.id} className="hover:bg-gray-800/40">
                    <td className="p-3 font-mono text-cyan-400 font-medium">{d.id}</td>
                    <td className="p-3 text-gray-300">{d.family}</td>
                    <td className="p-3">
                      <span className={`px-2 py-0.5 text-xs rounded font-semibold ${
                        d.severity === 'critical' ? 'bg-red-900/60 text-red-300 border border-red-700/50' :
                        d.severity === 'high' ? 'bg-orange-900/60 text-orange-300 border border-orange-700/50' :
                        'bg-amber-900/60 text-amber-300 border border-amber-700/50'
                      }`}>
                        {d.severity.toUpperCase()}
                      </span>
                    </td>
                    <td className="p-3 font-mono text-xs text-gray-400">{d.rule}</td>
                    <td className="p-3">
                      <span className={`px-2 py-0.5 text-xs rounded font-mono ${
                        d.eligibility === 'AUTO_REPAIR_SAFE' ? 'bg-emerald-950 text-emerald-300 border border-emerald-700/40' :
                        d.eligibility === 'APPROVAL_REQUIRED' ? 'bg-cyan-950 text-cyan-300 border border-cyan-700/40' :
                        'bg-red-950 text-red-400 border border-red-700/40'
                      }`}>
                        {d.eligibility}
                      </span>
                    </td>
                    <td className="p-3">
                      <span className="text-xs text-gray-400 font-mono capitalize">{d.status}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab: Proposals */}
      {activeTab === 'proposals' && (
        <div className="space-y-4">
          {proposals.map((p) => (
            <div key={p.id} className="bg-gray-900 border border-gray-800 p-5 rounded-xl space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <span className="text-sm font-mono font-bold text-cyan-400">{p.id}</span>
                  <span className="text-sm font-semibold text-white">{p.title}</span>
                </div>
                <span className="px-2.5 py-0.5 text-xs font-semibold rounded bg-amber-900/60 text-amber-300 border border-amber-700/50">
                  {p.status.toUpperCase()}
                </span>
              </div>
              <p className="text-xs text-gray-400">Target subsystem: <span className="font-mono text-gray-300">{p.targetSubsystem}</span></p>
              <div className="bg-gray-950 p-3 rounded-lg border border-gray-800 text-xs font-mono space-y-1">
                {p.modifications.map((m, idx) => (
                  <div key={idx} className="flex gap-2">
                    <span className="text-purple-400">{m.field}:</span>
                    <span className="text-red-400">{m.before}</span>
                    <span className="text-gray-500">→</span>
                    <span className="text-emerald-400">{m.after}</span>
                  </div>
                ))}
              </div>
              <div className="text-xs text-amber-300/80 bg-amber-950/30 p-2.5 rounded border border-amber-900/40">
                <strong>Side effect:</strong> {p.sideEffects.join(' ')}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Tab: Audit */}
      {activeTab === 'audit' && (
        <div className="space-y-3">
          {auditEntries.map((a) => (
            <div key={a.id} className="bg-gray-900 border border-gray-800 p-3.5 rounded-lg flex items-start gap-3">
              <Clock className="w-4 h-4 text-gray-500 mt-0.5" />
              <div className="space-y-0.5 flex-1">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-mono font-semibold text-emerald-400">{a.action}</span>
                  <span className="text-xs text-gray-500 font-mono">{a.timestamp}</span>
                </div>
                <p className="text-xs text-gray-300">{a.details}</p>
                <div className="text-[11px] text-gray-500 font-mono">Actor: {a.actor} | State: {a.state}</div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
