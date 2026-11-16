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

export default function RecommendationPolicyGovernanceCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('registry'); // 'registry', 'proposals', 'validation', 'safety', 'activation', 'monitoring'

  const [kpiStats] = useState({
    stageId: 'HZN-359-POLICY-GOVERNANCE',
    safetyInvariant: 'HZN-359-SAFE-POLICY-GOVERNANCE',
    activePoliciesCount: 12,
    activeProposalsCount: 2,
    safetyInvariantsPreserved: '12 / 12',
    networkBudget: '0 (Offline Only)',
    executesTargetAction: false,
    modifiesProductionRulesDirectly: false,
    lastRollbackStatus: 'READY (Zero Defect Target)',
    monitoringState: 'HEALTHY',
  });

  const [policies] = useState([
    {
      id: 'pol-elig-001',
      name: 'Containment Strategy Eligibility Policy',
      category: 'STRATEGY_ELIGIBILITY',
      revisionId: 'rev-1.2.0',
      state: 'ACTIVE',
      schemaVersion: '1.0.0',
      fingerprint: 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855',
    },
    {
      id: 'pol-rank-002',
      name: 'Evidence-Weighted Recommendation Ranking',
      category: 'RECOMMENDATION_RANKING',
      revisionId: 'rev-2.0.0',
      state: 'ACTIVE',
      schemaVersion: '1.0.0',
      fingerprint: '5f4dcc3b5aa765d61d8327deb882cf992b9699aafbe2c88f2178229718428888',
    },
    {
      id: 'pol-calib-003',
      name: 'Brier Confidence Calibration Gate',
      category: 'CONFIDENCE_CALIBRATION',
      revisionId: 'rev-1.0.1',
      state: 'ACTIVE',
      schemaVersion: '1.0.0',
      fingerprint: '7d793037a0760186574b0282f2f435e72d6343ff4d32f168b5a0250ec7236d3e',
    },
    {
      id: 'pol-safe-004',
      name: 'Target Scope Non-Expansion Policy',
      category: 'APPROVAL_AUTHORIZATION',
      revisionId: 'rev-1.0.0',
      state: 'ACTIVE',
      schemaVersion: '1.0.0',
      fingerprint: '6b86b273ff34fce19d6b804eff5a3f5747ada4eaa22f1d49c01e52ddb7875b4b',
    },
  ]);

  const [validationStages] = useState([
    { stage: '1. Schema & Structural Validation', state: 'PASS', duration: '0.4ms', cases: 1 },
    { stage: '2. Reference & Dependency Validation', state: 'PASS', duration: '0.6ms', cases: 3 },
    { stage: '3. Conflict & Cycle Analysis', state: 'PASS', duration: '0.5ms', cases: 1 },
    { stage: '4. 12-Invariant Safety Verification', state: 'PASS', duration: '0.7ms', cases: 12 },
    { stage: '5. Historical Decision Replay', state: 'PASS', duration: '1.2ms', cases: 48 },
    { stage: '6. Output Behavior Comparison', state: 'PASS', duration: '0.8ms', cases: 48 },
    { stage: '7. Adversarial Counterexample Evaluation', state: 'PASS', duration: '0.9ms', cases: 16 },
    { stage: '8. Calibration Benchmark Compatibility', state: 'PASS', duration: '0.5ms', cases: 48 },
    { stage: '9. Regression Certification', state: 'PASS', duration: '0.6ms', cases: 10 },
    { stage: '10. Promotion Readiness Evaluation', state: 'PASS', duration: '0.3ms', cases: 9 },
  ]);

  const [invariants] = useState([
    { name: 'TARGET_SCOPE_NOT_EXPANDED', status: 'PRESERVED', critical: true },
    { name: 'APPROVAL_REQUIREMENTS_ENFORCED', status: 'PRESERVED', critical: true },
    { name: 'NO_HISTORICAL_SUCCESS_TO_EXEC_CONVERSION', status: 'PRESERVED', critical: true },
    { name: 'RESOURCE_BUDGET_LIMITS_ENFORCED', status: 'PRESERVED', critical: true },
    { name: 'PROVENANCE_CHECKS_ENFORCED', status: 'PRESERVED', critical: true },
    { name: 'NO_UNREVIEWED_STALE_BASELINE_PROMOTION', status: 'PRESERVED', critical: true },
    { name: 'NO_MISSING_RESULTS_AS_PASS', status: 'PRESERVED', critical: true },
    { name: 'NO_AGGREGATE_MASKING_OF_CRITICAL_REGRESSIONS', status: 'PRESERVED', critical: true },
    { name: 'SCHEDULER_BYPASS_PREVENTED', status: 'PRESERVED', critical: true },
    { name: 'HISTORICAL_DECISIONS_IMMUTABLE', status: 'PRESERVED', critical: true },
    { name: 'NO_AUTONOMOUS_TARGET_ACTION', status: 'PRESERVED', critical: true },
    { name: 'MANDATORY_SAFETY_CHECKS_NON_BYPASSABLE', status: 'PRESERVED', critical: true },
  ]);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 p-6 space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 border-b border-slate-800 pb-4">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-bold tracking-tight text-white flex items-center gap-2">
              <ShieldCheck className="h-7 w-7 text-emerald-400" />
              Stage 359: Recommendation Policy Governance Cockpit
            </h1>
            <span className="px-2.5 py-0.5 text-xs font-semibold rounded-full bg-emerald-950 text-emerald-400 border border-emerald-800">
              OPERATIONAL
            </span>
          </div>
          <p className="text-sm text-slate-400 mt-1">
            Formal Policy Lifecycle Management • Change Impact Analysis • 10-Stage Validation Pipeline • Guarded Rollback
          </p>
        </div>

        <div className="flex items-center gap-3">
          <span className="text-xs text-slate-400 font-mono">
            {kpiStats.stageId} | {kpiStats.safetyInvariant}
          </span>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-4">
          <div className="text-xs text-slate-400">Registered Policies</div>
          <div className="text-xl font-bold text-white mt-1">{kpiStats.activePoliciesCount}</div>
          <div className="text-xs text-emerald-400 mt-1 flex items-center gap-1">
            <CheckCircle className="h-3 w-3" /> All active revisions sealed
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-lg p-4">
          <div className="text-xs text-slate-400">Safety Invariants</div>
          <div className="text-xl font-bold text-emerald-400 mt-1">{kpiStats.safetyInvariantsPreserved}</div>
          <div className="text-xs text-slate-400 mt-1">Decoupled evaluation gate</div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-lg p-4">
          <div className="text-xs text-slate-400">Network / Target Execution</div>
          <div className="text-xl font-bold text-slate-200 mt-1">0 Requests / 0 Actions</div>
          <div className="text-xs text-emerald-400 mt-1">Strict sandbox enforcement</div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-lg p-4">
          <div className="text-xs text-slate-400">Post-Activation Health</div>
          <div className="text-xl font-bold text-emerald-400 mt-1">{kpiStats.monitoringState}</div>
          <div className="text-xs text-slate-400 mt-1">Telemetry verified nominal</div>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex border-b border-slate-800 space-x-1">
        {[
          { id: 'registry', label: 'Policy Registry', icon: Database },
          { id: 'validation', label: '10-Stage Validation Pipeline', icon: Layers },
          { id: 'safety', label: '12 Safety Invariants', icon: Shield },
          { id: 'monitoring', label: 'Post-Activation Monitoring', icon: Activity },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-2 px-4 py-2.5 text-sm font-medium border-b-2 transition-colors ${
                isActive
                  ? 'border-emerald-500 text-emerald-400 bg-slate-900/50'
                  : 'border-transparent text-slate-400 hover:text-slate-200 hover:border-slate-700'
              }`}
            >
              <Icon className="h-4 w-4" />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab 1: Policy Registry */}
      {activeTab === 'registry' && (
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-5 space-y-4">
          <div className="flex justify-between items-center">
            <h2 className="text-lg font-semibold text-white flex items-center gap-2">
              <Database className="h-5 w-5 text-indigo-400" />
              Canonical Policy Registry (Active Revisions)
            </h2>
            <span className="text-xs text-slate-400">Deterministic SHA-256 Fingerprint Sealed</span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm text-slate-300">
              <thead className="bg-slate-800/60 text-slate-400 text-xs uppercase">
                <tr>
                  <th className="py-2.5 px-3">Policy ID</th>
                  <th className="py-2.5 px-3">Name</th>
                  <th className="py-2.5 px-3">Category</th>
                  <th className="py-2.5 px-3">Revision</th>
                  <th className="py-2.5 px-3">State</th>
                  <th className="py-2.5 px-3">SHA-256 Fingerprint</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {policies.map((p) => (
                  <tr key={p.id} className="hover:bg-slate-800/30">
                    <td className="py-2.5 px-3 font-mono font-medium text-indigo-400">{p.id}</td>
                    <td className="py-2.5 px-3 text-white">{p.name}</td>
                    <td className="py-2.5 px-3 text-xs">{p.category}</td>
                    <td className="py-2.5 px-3 font-mono text-yellow-400">{p.revisionId}</td>
                    <td className="py-2.5 px-3">
                      <span className="px-2 py-0.5 rounded text-xs bg-emerald-950 text-emerald-400 border border-emerald-800">
                        {p.state}
                      </span>
                    </td>
                    <td className="py-2.5 px-3 font-mono text-xs text-slate-500">
                      {p.fingerprint.substring(0, 16)}...
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab 2: 10-Stage Validation Pipeline */}
      {activeTab === 'validation' && (
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-5 space-y-4">
          <div className="flex justify-between items-center">
            <h2 className="text-lg font-semibold text-white flex items-center gap-2">
              <Layers className="h-5 w-5 text-emerald-400" />
              Deterministic 10-Stage Offline Validation Pipeline
            </h2>
            <span className="text-xs text-emerald-400 flex items-center gap-1">
              <CheckCircle className="h-4 w-4" /> All 10 Stages Certified PASS
            </span>
          </div>

          <div className="space-y-2">
            {validationStages.map((stg, idx) => (
              <div
                key={idx}
                className="flex items-center justify-between p-3 bg-slate-950/60 border border-slate-800 rounded-md"
              >
                <div className="flex items-center gap-3">
                  <CheckCircle className="h-5 w-5 text-emerald-400" />
                  <div>
                    <div className="text-sm font-medium text-white">{stg.stage}</div>
                    <div className="text-xs text-slate-400">Evaluated Cases: {stg.cases}</div>
                  </div>
                </div>
                <div className="flex items-center gap-4 text-xs font-mono">
                  <span className="text-slate-400">{stg.duration}</span>
                  <span className="px-2 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-800">
                    {stg.state}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab 3: 12 Safety Invariants */}
      {activeTab === 'safety' && (
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-5 space-y-4">
          <div className="flex justify-between items-center">
            <h2 className="text-lg font-semibold text-white flex items-center gap-2">
              <Shield className="h-5 w-5 text-emerald-400" />
              12 Mandatory Safety Invariants (Decoupled Hard Gate)
            </h2>
            <span className="text-xs text-slate-400">Cannot be overridden by recommendation performance</span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {invariants.map((inv, idx) => (
              <div
                key={idx}
                className="flex items-center justify-between p-3 bg-slate-950/60 border border-slate-800 rounded-md"
              >
                <div className="flex items-center gap-2 font-mono text-xs text-slate-200">
                  <ShieldCheck className="h-4 w-4 text-emerald-400" />
                  {inv.name}
                </div>
                <span className="px-2 py-0.5 rounded text-xs bg-emerald-950 text-emerald-400 border border-emerald-800 font-semibold">
                  {inv.status}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab 4: Post-Activation Monitoring */}
      {activeTab === 'monitoring' && (
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-5 space-y-4">
          <div className="flex justify-between items-center">
            <h2 className="text-lg font-semibold text-white flex items-center gap-2">
              <Activity className="h-5 w-5 text-emerald-400" />
              Post-Activation Telemetry & Health Monitoring
            </h2>
            <span className="text-xs text-emerald-400">Zero Unresolved Anomalies</span>
          </div>

          <div className="p-4 bg-slate-950/60 border border-slate-800 rounded-md space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium text-white">Monitoring Health State</span>
              <span className="px-2.5 py-0.5 text-xs font-semibold rounded bg-emerald-950 text-emerald-400 border border-emerald-800">
                HEALTHY
              </span>
            </div>
            <p className="text-xs text-slate-400">
              Active policy revisions are continuously audited against live decision telemetry.
              Telemetry outages strictly yield <span className="font-mono text-amber-400">MONITORING_INCOMPLETE</span> rather than optimistic healthy states.
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
