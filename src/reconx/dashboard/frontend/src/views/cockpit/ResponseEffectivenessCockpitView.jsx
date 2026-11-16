import React, { useState } from 'react';
import {
  Activity,
  AlertOctagon,
  AlertTriangle,
  ArrowRight,
  Award,
  BookOpen,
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

export default function ResponseEffectivenessCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('evaluations'); // 'evaluations', 'baseline_comparison', 'containment', 'recovery', 'recurrence', 'lessons'
  const [searchQuery, setSearchQuery] = useState('');
  const [filterAssessment, setFilterAssessment] = useState('all');
  const [selectedEvalId, setSelectedEvalId] = useState('eff-eval-101');

  // KPI metadata
  const [kpiStats] = useState({
    stageId: 'HZN-355-RESPONSE-EFFECTIVENESS',
    safetyInvariant: 'HZN-355-SAFE-EVALUATION',
    maxOfflineRequestsBudget: 0,
    executionAuthorized: false,
    totalEvaluations: 3,
    verifiedRecoveryRatio: '100%',
    activeRecurrences: 0,
    promotedLessons: 2,
  });

  // Sample Evaluations
  const [evaluations, setEvaluations] = useState([
    {
      id: 'eff-eval-101',
      incidentId: 'inc-9f20-a881',
      incidentRevision: '1.0.0',
      planId: 'resp-plan-901',
      planRevision: 1,
      timestamp: '2026-10-25 06:15 UTC',
      overallAssessment: 'successful_within_scope',
      containmentOutcome: 'effective',
      recoveryOutcome: 'recovery_verified',
      rootCauseOutcome: 'cause_supported_by_response',
      recurrenceType: 'not_evaluated',
      fingerprint: '3a49f81d77cb89104e12d5918cae78342110cba7993041e12760a920311f42cd',
      observationWindowSeconds: 300,
      completenessRatio: 1.0,
      efficiencyScore: 1.0,
      limitations: [],
    },
    {
      id: 'eff-eval-102',
      incidentId: 'inc-4c81-b210',
      incidentRevision: '1.1.0',
      planId: 'resp-plan-902',
      planRevision: 2,
      timestamp: '2026-10-24 18:40 UTC',
      overallAssessment: 'successful_with_limitations',
      containmentOutcome: 'effective_with_limitations',
      recoveryOutcome: 'recovery_verified_with_limitations',
      rootCauseOutcome: 'cause_supported_by_response',
      recurrenceType: 'possible_recurrence',
      fingerprint: 'bc810012e84fa98011244cdb9914ef0182664917a80012fae8499211c0192841',
      observationWindowSeconds: 600,
      completenessRatio: 0.95,
      efficiencyScore: 0.92,
      limitations: ['Minor unverified historical scan record in secondary archive'],
    },
    {
      id: 'eff-eval-103',
      incidentId: 'inc-7a11-cc09',
      incidentRevision: '2.0.0',
      planId: 'resp-plan-903',
      planRevision: 1,
      timestamp: '2026-10-23 11:20 UTC',
      overallAssessment: 'invalidated',
      containmentOutcome: 'regressed',
      recoveryOutcome: 'recovery_regressed',
      rootCauseOutcome: 'cause_contradicted_by_response',
      recurrenceType: 'same_incident_reopened',
      fingerprint: '0192efaa4419cb7712398014ccaef9182310bba990011244301982736154ef91',
      observationWindowSeconds: 300,
      completenessRatio: 0.40,
      efficiencyScore: 0.55,
      limitations: ['Incident recurred with identical signature; prior assessment invalidated'],
    },
  ]);

  // Sample Baseline Comparison Data
  const [comparisons] = useState([
    {
      criterionId: 'crit-checksum-mismatch',
      description: 'Audit ledger entry hash matches cryptographic anchor',
      preResponse: 'mismatch (hash corrupt)',
      postResponse: 'matched (valid sha256)',
      outcome: 'improved',
      justification: 'Authoritative state repair restored ledger anchor.',
    },
    {
      criterionId: 'crit-derived-taint',
      description: 'Derived summary view quarantined from queries',
      preResponse: 'tainted active view',
      postResponse: 'quarantined',
      outcome: 'improved',
      justification: 'Derived view marked stale and isolated in quarantine store.',
    },
    {
      criterionId: 'crit-secondary-index',
      description: 'Secondary search index reconciliation check',
      preResponse: 'unreconciled index',
      postResponse: 'check not executed',
      outcome: 'not_observed',
      justification: 'Check was not run in observation window; not assumed improved.',
    },
  ]);

  // Sample Residual Risk Data
  const [residualRisk] = useState({
    unresolvedIssues: [],
    unverifiedResources: ['archive-scan-2025-ledger'],
    untrustedHistoricalRecords: ['legacy-cache-v1'],
    incompleteReconciliations: [],
    manualReviewItems: ['Operator signoff on monthly cold archive checksum'],
  });

  // Sample Post-Incident Lessons
  const [lessons, setLessons] = useState([
    {
      id: 'lesson-801',
      incidentId: 'inc-9f20-a881',
      classification: 'response_effectiveness_supported',
      strategySummary: 'Quarantine derived views before applying authoritative state repair',
      actions: ['quarantine_derived_artifact', 'apply_state_repair', 'reconcile_views'],
      outcomes: ['Zero downstream contamination', 'Ledger consistency 100% verified'],
      isPromoted: true,
      grantsExecutionAuthorization: false,
    },
    {
      id: 'lesson-802',
      incidentId: 'inc-4c81-b210',
      classification: 'containment_gap_pattern',
      strategySummary: 'Broaden initial isolation scope to include secondary replica caches',
      actions: ['isolate_primary_only'],
      outcomes: ['Secondary cache retained stale view for 120s'],
      isPromoted: true,
      grantsExecutionAuthorization: false,
    },
  ]);

  const selectedEval = evaluations.find(e => e.id === selectedEvalId) || evaluations[0];

  const getAssessmentBadge = (assessment) => {
    switch (assessment) {
      case 'successful_within_scope':
        return <span className="px-2 py-0.5 text-xs font-semibold rounded bg-emerald-950 text-emerald-400 border border-emerald-800 flex items-center gap-1"><CheckCircle className="w-3 h-3" /> Successful</span>;
      case 'successful_with_limitations':
        return <span className="px-2 py-0.5 text-xs font-semibold rounded bg-amber-950 text-amber-400 border border-amber-800 flex items-center gap-1"><AlertTriangle className="w-3 h-3" /> With Limitations</span>;
      case 'partially_successful':
        return <span className="px-2 py-0.5 text-xs font-semibold rounded bg-blue-950 text-blue-400 border border-blue-800 flex items-center gap-1"><Clock className="w-3 h-3" /> Partially Successful</span>;
      case 'unsuccessful':
        return <span className="px-2 py-0.5 text-xs font-semibold rounded bg-rose-950 text-rose-400 border border-rose-800 flex items-center gap-1"><XCircle className="w-3 h-3" /> Unsuccessful</span>;
      case 'invalidated':
        return <span className="px-2 py-0.5 text-xs font-semibold rounded bg-red-950 text-red-400 border border-red-800 flex items-center gap-1"><RotateCcw className="w-3 h-3" /> Invalidated</span>;
      default:
        return <span className="px-2 py-0.5 text-xs font-semibold rounded bg-slate-800 text-slate-300 border border-slate-700">{assessment}</span>;
    }
  };

  const getComparisonBadge = (outcome) => {
    switch (outcome) {
      case 'improved':
        return <span className="text-emerald-400 font-medium flex items-center gap-1"><TrendingUp className="w-3 h-3" /> Improved</span>;
      case 'not_observed':
        return <span className="text-amber-400 font-medium flex items-center gap-1"><Eye className="w-3 h-3" /> Not Observed (Unconflated)</span>;
      case 'regressed':
        return <span className="text-rose-400 font-medium flex items-center gap-1"><TrendingDown className="w-3 h-3" /> Regressed</span>;
      default:
        return <span className="text-slate-400">{outcome}</span>;
    }
  };

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 overflow-hidden font-sans">
      {/* Top Header */}
      <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800 bg-slate-900/60 backdrop-blur">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-400">
            <Award className="w-6 h-6" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-lg font-bold tracking-tight text-white">Response Effectiveness & Recovery Assurance</h1>
              <span className="px-2 py-0.5 text-xs font-mono font-semibold rounded bg-emerald-950 text-emerald-400 border border-emerald-800">
                Stage 355
              </span>
              <span className="px-2 py-0.5 text-xs font-mono font-semibold rounded bg-slate-800 text-slate-300 border border-slate-700">
                {kpiStats.safetyInvariant}
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-0.5">
              Evidence-Gated Effectiveness Measurement, Completeness Denominator & Post-Incident Learning
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 px-3 py-1.5 rounded border border-slate-800 bg-slate-900 text-xs font-mono">
            <Lock className="w-3.5 h-3.5 text-emerald-400" />
            <span className="text-slate-400">execution_authorized:</span>
            <span className="text-emerald-400 font-bold">FALSE (Immutable)</span>
          </div>
          <div className="flex items-center gap-2 px-3 py-1.5 rounded border border-slate-800 bg-slate-900 text-xs font-mono">
            <Network className="w-3.5 h-3.5 text-cyan-400" />
            <span className="text-slate-400">offline_budget:</span>
            <span className="text-cyan-400 font-bold">0 (Strictly Local)</span>
          </div>
        </div>
      </div>

      {/* KPI Stats Bar */}
      <div className="grid grid-cols-4 gap-4 px-6 py-3 border-b border-slate-800/80 bg-slate-900/30 text-xs">
        <div className="flex items-center gap-3 p-2 rounded border border-slate-800/60 bg-slate-900/40">
          <FileCheck className="w-5 h-5 text-emerald-400" />
          <div>
            <div className="text-slate-400 font-medium">Evaluations Completed</div>
            <div className="text-sm font-bold text-white mt-0.5">{kpiStats.totalEvaluations} records</div>
          </div>
        </div>
        <div className="flex items-center gap-3 p-2 rounded border border-slate-800/60 bg-slate-900/40">
          <Scale className="w-5 h-5 text-cyan-400" />
          <div>
            <div className="text-slate-400 font-medium">Recovery Completeness</div>
            <div className="text-sm font-bold text-cyan-400 mt-0.5">{kpiStats.verifiedRecoveryRatio} denominator</div>
          </div>
        </div>
        <div className="flex items-center gap-3 p-2 rounded border border-slate-800/60 bg-slate-900/40">
          <ShieldAlert className="w-5 h-5 text-amber-400" />
          <div>
            <div className="text-slate-400 font-medium">Recurrence Alerts</div>
            <div className="text-sm font-bold text-amber-400 mt-0.5">{kpiStats.activeRecurrences} active</div>
          </div>
        </div>
        <div className="flex items-center gap-3 p-2 rounded border border-slate-800/60 bg-slate-900/40">
          <BookOpen className="w-5 h-5 text-purple-400" />
          <div>
            <div className="text-slate-400 font-medium">Promoted Lessons</div>
            <div className="text-sm font-bold text-purple-400 mt-0.5">{kpiStats.promotedLessons} verified</div>
          </div>
        </div>
      </div>

      {/* Cockpit Navigation Tabs */}
      <div className="flex items-center px-6 border-b border-slate-800 bg-slate-900/40 gap-2">
        {[
          { id: 'evaluations', label: 'Response Evaluations', icon: FileCheck },
          { id: 'baseline_comparison', label: 'Baseline vs Outcome', icon: Scale },
          { id: 'containment', label: 'Containment Scope', icon: Shield },
          { id: 'recovery', label: 'Recovery & Residual Risk', icon: CheckCircle },
          { id: 'recurrence', label: 'Recurrence Detector', icon: RotateCcw },
          { id: 'lessons', label: 'Post-Incident Lessons', icon: BookOpen },
        ].map(tab => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-2 px-4 py-3 text-xs font-medium border-b-2 transition-colors ${
                isActive
                  ? 'border-emerald-500 text-emerald-400 bg-emerald-500/5'
                  : 'border-transparent text-slate-400 hover:text-slate-200 hover:border-slate-700'
              }`}
            >
              <Icon className="w-4 h-4" />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Main Content Area */}
      <div className="flex-1 overflow-auto p-6">
        {/* TAB 1: EVALUATIONS */}
        {activeTab === 'evaluations' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between gap-4">
              <div className="relative flex-1 max-w-md">
                <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-500" />
                <input
                  type="text"
                  placeholder="Filter by incident ID, plan ID, or evaluation ID..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full pl-9 pr-4 py-2 bg-slate-900 border border-slate-800 rounded text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-emerald-500"
                />
              </div>
              <div className="flex items-center gap-2 text-xs">
                <Filter className="w-3.5 h-3.5 text-slate-400" />
                <span className="text-slate-400">Assessment:</span>
                <select
                  value={filterAssessment}
                  onChange={(e) => setFilterAssessment(e.target.value)}
                  className="bg-slate-900 border border-slate-800 rounded px-2.5 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-emerald-500"
                >
                  <option value="all">All Assessments</option>
                  <option value="successful_within_scope">Successful Within Scope</option>
                  <option value="successful_with_limitations">Successful With Limitations</option>
                  <option value="invalidated">Invalidated</option>
                </select>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {/* Evaluations Table List */}
              <div className="md:col-span-2 border border-slate-800 rounded-lg bg-slate-900/40 overflow-hidden">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-900 border-b border-slate-800 text-slate-400 uppercase font-mono">
                    <tr>
                      <th className="px-4 py-3">Evaluation</th>
                      <th className="px-4 py-3">Incident / Plan</th>
                      <th className="px-4 py-3">Overall Assessment</th>
                      <th className="px-4 py-3">Recovery Denominator</th>
                      <th className="px-4 py-3 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60">
                    {evaluations.map(ev => {
                      const isSelected = ev.id === selectedEvalId;
                      return (
                        <tr
                          key={ev.id}
                          onClick={() => setSelectedEvalId(ev.id)}
                          className={`cursor-pointer transition-colors ${
                            isSelected ? 'bg-emerald-500/10' : 'hover:bg-slate-900/60'
                          }`}
                        >
                          <td className="px-4 py-3 font-mono font-semibold text-slate-200">
                            {ev.id}
                            <div className="text-[10px] text-slate-500 font-sans mt-0.5">{ev.timestamp}</div>
                          </td>
                          <td className="px-4 py-3 font-mono text-slate-300">
                            <div>{ev.incidentId}</div>
                            <div className="text-[10px] text-slate-500">{ev.planId} (rev {ev.planRevision})</div>
                          </td>
                          <td className="px-4 py-3">
                            {getAssessmentBadge(ev.overallAssessment)}
                          </td>
                          <td className="px-4 py-3 font-mono text-slate-300">
                            <div className="flex items-center gap-1.5">
                              <div className="w-16 bg-slate-800 h-1.5 rounded-full overflow-hidden">
                                <div
                                  className={`h-full ${ev.completenessRatio >= 1.0 ? 'bg-emerald-400' : 'bg-amber-400'}`}
                                  style={{ width: `${ev.completenessRatio * 100}%` }}
                                />
                              </div>
                              <span className="text-[11px]">{(ev.completenessRatio * 100).toFixed(0)}%</span>
                            </div>
                          </td>
                          <td className="px-4 py-3 text-right">
                            <button
                              onClick={() => setSelectedEvalId(ev.id)}
                              className="px-2 py-1 text-[11px] rounded bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700"
                            >
                              Inspect
                            </button>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              {/* Selected Evaluation Detail Inspector */}
              <div className="border border-slate-800 rounded-lg bg-slate-900/60 p-5 space-y-4 text-xs">
                <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                  <div>
                    <h3 className="font-bold text-white text-sm">Evaluation Inspector</h3>
                    <p className="text-slate-400 font-mono text-[11px]">{selectedEval.id}</p>
                  </div>
                  {getAssessmentBadge(selectedEval.overallAssessment)}
                </div>

                <div className="space-y-2">
                  <div className="text-slate-400 font-medium">Cryptographic SHA-256 Fingerprint:</div>
                  <div className="p-2 rounded bg-slate-950 border border-slate-800 font-mono text-[10px] text-slate-300 break-all select-all flex items-center gap-2">
                    <Fingerprint className="w-4 h-4 text-emerald-400 shrink-0" />
                    <span>{selectedEval.fingerprint}</span>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3 pt-1">
                  <div className="p-2.5 rounded bg-slate-950 border border-slate-800">
                    <span className="text-slate-400 block text-[10px] uppercase">Containment</span>
                    <span className="font-semibold text-slate-200 font-mono">{selectedEval.containmentOutcome}</span>
                  </div>
                  <div className="p-2.5 rounded bg-slate-950 border border-slate-800">
                    <span className="text-slate-400 block text-[10px] uppercase">Recovery</span>
                    <span className="font-semibold text-slate-200 font-mono">{selectedEval.recoveryOutcome}</span>
                  </div>
                  <div className="p-2.5 rounded bg-slate-950 border border-slate-800">
                    <span className="text-slate-400 block text-[10px] uppercase">Root Cause</span>
                    <span className="font-semibold text-slate-200 font-mono">{selectedEval.rootCauseOutcome}</span>
                  </div>
                  <div className="p-2.5 rounded bg-slate-950 border border-slate-800">
                    <span className="text-slate-400 block text-[10px] uppercase">Observation Window</span>
                    <span className="font-semibold text-slate-200 font-mono">{selectedEval.observationWindowSeconds}s</span>
                  </div>
                </div>

                {selectedEval.limitations.length > 0 && (
                  <div className="p-3 rounded bg-amber-950/40 border border-amber-900/60 text-amber-300 text-[11px] space-y-1">
                    <div className="font-bold flex items-center gap-1.5">
                      <AlertTriangle className="w-3.5 h-3.5" />
                      Known Limitations / Invalidation Notes:
                    </div>
                    <ul className="list-disc list-inside space-y-0.5 text-amber-200/90 text-[10px]">
                      {selectedEval.limitations.map((lim, idx) => (
                        <li key={idx}>{lim}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* TAB 2: BASELINE VS OUTCOME */}
        {activeTab === 'baseline_comparison' && (
          <div className="space-y-4">
            <div className="border border-slate-800 rounded-lg bg-slate-900/40 p-5 space-y-4">
              <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                <div>
                  <h3 className="font-bold text-white text-sm">Pre-Response Baseline vs Verified Post-Response State</h3>
                  <p className="text-xs text-slate-400">Strictly prevents conflating unobserved checks with genuine improvement.</p>
                </div>
              </div>

              <div className="overflow-hidden border border-slate-800 rounded">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-900 text-slate-400 uppercase font-mono text-[11px]">
                    <tr>
                      <th className="px-4 py-2.5">Criterion</th>
                      <th className="px-4 py-2.5">Pre-Response State</th>
                      <th className="px-4 py-2.5">Post-Response State</th>
                      <th className="px-4 py-2.5">Outcome</th>
                      <th className="px-4 py-2.5">Justification</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60">
                    {comparisons.map((c, i) => (
                      <tr key={i} className="hover:bg-slate-900/60 font-sans">
                        <td className="px-4 py-3">
                          <div className="font-mono font-medium text-slate-200">{c.criterionId}</div>
                          <div className="text-[11px] text-slate-400 mt-0.5">{c.description}</div>
                        </td>
                        <td className="px-4 py-3 font-mono text-rose-400">{c.preResponse}</td>
                        <td className="px-4 py-3 font-mono text-slate-200">{c.postResponse}</td>
                        <td className="px-4 py-3">{getComparisonBadge(c.outcome)}</td>
                        <td className="px-4 py-3 text-slate-400 text-[11px]">{c.justification}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* TAB 3: CONTAINMENT */}
        {activeTab === 'containment' && (
          <div className="grid grid-cols-2 gap-6">
            <div className="border border-slate-800 rounded-lg bg-slate-900/40 p-5 space-y-3 text-xs">
              <h3 className="font-bold text-white text-sm flex items-center gap-2">
                <Shield className="w-4 h-4 text-emerald-400" />
                Containment Scope Fidelity
              </h3>
              <p className="text-slate-400 text-xs">
                Approved target scope is verified against actual mutations. Out-of-scope mutations trigger immediate containment violation.
              </p>
              <div className="space-y-2 pt-2">
                <div className="flex justify-between p-2 rounded bg-slate-950 border border-slate-800">
                  <span className="text-slate-400">Approved Targets:</span>
                  <span className="font-mono text-emerald-400">evidence_record:ev-9901, view:summary-findings-01</span>
                </div>
                <div className="flex justify-between p-2 rounded bg-slate-950 border border-slate-800">
                  <span className="text-slate-400">Actual Modified Scope:</span>
                  <span className="font-mono text-emerald-400">evidence_record:ev-9901, view:summary-findings-01</span>
                </div>
                <div className="flex justify-between p-2 rounded bg-slate-950 border border-slate-800">
                  <span className="text-slate-400">Unintended Scope Mutations:</span>
                  <span className="font-mono text-emerald-400 font-bold">0 (Clean Scope Fidelity)</span>
                </div>
              </div>
            </div>

            <div className="border border-slate-800 rounded-lg bg-slate-900/40 p-5 space-y-3 text-xs">
              <h3 className="font-bold text-white text-sm flex items-center gap-2">
                <Lock className="w-4 h-4 text-cyan-400" />
                Derived State Suppression & Persistence
              </h3>
              <p className="text-slate-400 text-xs">
                Derived views based on compromised evidence are quarantined. Persistence verified throughout 300s window.
              </p>
              <div className="space-y-2 pt-2">
                <div className="flex justify-between p-2 rounded bg-slate-950 border border-slate-800">
                  <span className="text-slate-400">Derived Views Quarantined:</span>
                  <span className="font-mono text-emerald-400">view:summary-findings-01 (STALE)</span>
                </div>
                <div className="flex justify-between p-2 rounded bg-slate-950 border border-slate-800">
                  <span className="text-slate-400">Containment Persistence Window:</span>
                  <span className="font-mono text-slate-200">300s (0 Breaches Observed)</span>
                </div>
                <div className="flex justify-between p-2 rounded bg-slate-950 border border-slate-800">
                  <span className="text-slate-400">Containment Status:</span>
                  <span className="font-mono text-emerald-400 font-bold">EFFECTIVE</span>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* TAB 4: RECOVERY & RESIDUAL RISK */}
        {activeTab === 'recovery' && (
          <div className="space-y-4">
            <div className="border border-slate-800 rounded-lg bg-slate-900/40 p-5 space-y-4 text-xs">
              <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                <div>
                  <h3 className="font-bold text-white text-sm">Recovery Completeness & Residual Risk Accounting</h3>
                  <p className="text-slate-400">Reports explicit completeness denominator and tracks lingering uncertainties.</p>
                </div>
                <div className="px-3 py-1 rounded bg-emerald-950 text-emerald-400 border border-emerald-800 font-mono font-bold">
                  Completeness: 100%
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <div className="text-slate-400 font-medium">Unverified Resources:</div>
                  <div className="p-3 rounded bg-slate-950 border border-slate-800 font-mono text-slate-300">
                    {residualRisk.unverifiedResources.length > 0 ? (
                      residualRisk.unverifiedResources.map((u, i) => <div key={i}>• {u}</div>)
                    ) : (
                      <span className="text-emerald-400">None (All resources verified restored)</span>
                    )}
                  </div>
                </div>

                <div className="space-y-2">
                  <div className="text-slate-400 font-medium">Manual Review Items:</div>
                  <div className="p-3 rounded bg-slate-950 border border-slate-800 font-mono text-slate-300">
                    {residualRisk.manualReviewItems.map((m, i) => <div key={i}>• {m}</div>)}
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* TAB 5: RECURRENCE */}
        {activeTab === 'recurrence' && (
          <div className="border border-slate-800 rounded-lg bg-slate-900/40 p-5 space-y-4 text-xs">
            <div className="border-b border-slate-800 pb-3">
              <h3 className="font-bold text-white text-sm flex items-center gap-2">
                <RotateCcw className="w-4 h-4 text-red-400" />
                Response Regression & Recurrence Detection Console
              </h3>
              <p className="text-slate-400 mt-1">
                Classifies recurring integrity faults. Upon detection, prior evaluations are marked INVALIDATED and associated lessons are revoked without mutating historical evidence.
              </p>
            </div>

            <div className="grid grid-cols-3 gap-4">
              <div className="p-3 rounded bg-slate-950 border border-slate-800 space-y-1">
                <div className="text-slate-400 text-[10px] uppercase font-mono">Classification Engine</div>
                <div className="font-bold text-white">6 Explicit States</div>
                <div className="text-slate-500 text-[10px]">SAME_INCIDENT_REOPENED, RELATED, POSSIBLE, NEW, INSUFFICIENT, NOT_EVALUATED</div>
              </div>
              <div className="p-3 rounded bg-slate-950 border border-slate-800 space-y-1">
                <div className="text-slate-400 text-[10px] uppercase font-mono">Similarity Metric</div>
                <div className="font-bold text-emerald-400">Jaccard Signature (Violations + Resources)</div>
                <div className="text-slate-500 text-[10px]">Temporal proximity threshold: 86,400s</div>
              </div>
              <div className="p-3 rounded bg-slate-950 border border-slate-800 space-y-1">
                <div className="text-slate-400 text-[10px] uppercase font-mono">Audit Preservation</div>
                <div className="font-bold text-cyan-400">Append-Only Invalidation</div>
                <div className="text-slate-500 text-[10px]">Historical records preserved; stale certifications revoked</div>
              </div>
            </div>
          </div>
        )}

        {/* TAB 6: LESSONS */}
        {activeTab === 'lessons' && (
          <div className="space-y-4">
            <div className="border border-slate-800 rounded-lg bg-slate-900/40 p-5 space-y-4 text-xs">
              <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                <div>
                  <h3 className="font-bold text-white text-sm flex items-center gap-2">
                    <BookOpen className="w-4 h-4 text-purple-400" />
                    Post-Incident Learning & Strategy Library
                  </h3>
                  <p className="text-slate-400">
                    Evidence-backed lessons inform future draft recommendations. Lessons can NEVER grant execution authorization.
                  </p>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {lessons.map(l => (
                  <div key={l.id} className="p-4 rounded-lg bg-slate-950 border border-slate-800 space-y-3">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <span className="font-mono font-bold text-slate-200">{l.id}</span>
                        <span className="text-[10px] font-mono text-slate-400">({l.incidentId})</span>
                      </div>
                      <span className="px-2 py-0.5 text-[10px] font-semibold rounded bg-purple-950 text-purple-300 border border-purple-800">
                        {l.isPromoted ? 'PROMOTED' : 'UNDER REVIEW'}
                      </span>
                    </div>

                    <div className="font-medium text-slate-200 text-xs">
                      {l.strategySummary}
                    </div>

                    <div className="space-y-1">
                      <div className="text-[10px] text-slate-400 uppercase font-mono">Actions Performed:</div>
                      <div className="flex flex-wrap gap-1 font-mono text-[10px]">
                        {l.actions.map((act, i) => (
                          <span key={i} className="px-1.5 py-0.5 rounded bg-slate-900 border border-slate-800 text-slate-300">{act}</span>
                        ))}
                      </div>
                    </div>

                    <div className="p-2 rounded bg-slate-900/60 border border-slate-800 text-[10px] font-mono text-emerald-400 flex items-center justify-between">
                      <span>grants_execution_authorization:</span>
                      <span className="font-bold">FALSE (Immutable)</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
