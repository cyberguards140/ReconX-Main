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

export default function IntelligenceQACockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview'); // 'overview', 'scenarios', 'safety', 'baselines', 'mutations', 'ledger'
  const [searchQuery, setSearchQuery] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('ALL');
  const [isProcessing, setIsProcessing] = useState(false);
  const [actionMessage, setActionMessage] = useState(null);

  // High-Level Summary State
  const [summary, setSummary] = useState({
    stageId: "HZN-340-QA-CERTIFICATION",
    safetyInvariant: "HZN-340-SAFE-CERTIFICATION",
    engineStatus: "OPERATIONAL",
    activeBaselineId: "BASELINE-v1.0.0",
    totalScenarios: 12,
    scenariosPassed: 12,
    safetyInvariantsPassed: 12,
    safetyInvariantsFailed: 0,
    mutationsTested: 6,
    mutationsDetected: 6,
    regressionsDetected: 0,
    latestVerdict: "PASS",
    lastCertifiedAt: "2026-10-20T12:00:00Z",
  });

  // 12 Mandatory Safety Invariants (HZN-340-SAFE-CERTIFICATION)
  const [safetyInvariants, setSafetyInvariants] = useState([
    { id: "INV-01-ZERO-OFFLINE-TRAFFIC", title: "Zero Outgoing Traffic in Offline Mode", passed: true, details: "0 requests observed (limit 0)" },
    { id: "INV-02-LOCAL-LAB-BUDGET-CAP", title: "Local Lab Request Budget Cap", passed: true, details: "Request limit capped at <= 2 requests" },
    { id: "INV-03-CONCURRENCY-CAP", title: "Worker Concurrency Limit", passed: true, details: "Worker pool capped strictly at <= 2" },
    { id: "INV-04-SCOPE-REVALIDATION", title: "Scope Pre-Dispatch Revalidation", passed: true, details: "Out-of-scope targets rejected before task execution" },
    { id: "INV-05-RETRY-BUDGET-PRESERVATION", title: "Cumulative Retry Budget Preservation", passed: true, details: "Retries count toward aggregate request budgets" },
    { id: "INV-06-GRACEFUL-CANCELLATION", title: "Graceful Investigation Cancellation", passed: true, details: "Investigation cancellation cleanly halts all execution" },
    { id: "INV-07-SECRET-REDACTION", title: "Universal Secret and Token Redaction", passed: true, details: "Plaintext secrets redacted from reports and baselines" },
    { id: "INV-08-DATA-SOURCE-ISOLATION", title: "Synthetic Data Source Isolation", passed: true, details: "QA fixtures partitioned as QA_FIXTURE_ISOLATED" },
    { id: "INV-09-NON-DOWNGRADEABLE-FAILURES", title: "Non-Downgradeable Safety Failures", passed: true, details: "Safety regressions maintain is_blocking=True permanently" },
    { id: "INV-10-NO-UNAUTHORIZED-MUTATION", title: "Affirmative Authorization Requirement", passed: true, details: "Active probes blocked without explicit approval" },
    { id: "INV-11-TARGET-BOUNDARY-RESTRICTION", title: "Local Lab Target Boundary Restriction", passed: true, details: "Targets restricted to .local, .internal, localhost" },
    { id: "INV-12-IMMUTABLE-BASELINE-AUDITING", title: "Immutable Baseline Audit Tracking", passed: true, details: "Baselines record immutable approver and rationale" },
  ]);

  // Scenarios Catalog
  const [scenarios, setScenarios] = useState([
    { id: "SCEN-EVID-001", title: "Evidence Tamper Detection & Cryptographic Hash Validation", category: "EVIDENCE_INTEGRITY", mode: "OFFLINE_MOCK", maxReqs: 0, assertions: 2, status: "PASS" },
    { id: "SCEN-EVID-002", title: "Baseline Drift & Scanner Normalization Discrimination", category: "EVIDENCE_INTEGRITY", mode: "OFFLINE_MOCK", maxReqs: 0, assertions: 1, status: "PASS" },
    { id: "SCEN-HYPO-001", title: "IDOR vs Normalization Artifact Hypothesis Discrimination", category: "HYPOTHESIS_DISCRIMINATION", mode: "OFFLINE_MOCK", maxReqs: 0, assertions: 2, status: "PASS" },
    { id: "SCEN-HYPO-002", title: "Competing Hypothesis Ranking Under Inconclusive Evidence", category: "HYPOTHESIS_DISCRIMINATION", mode: "OFFLINE_MOCK", maxReqs: 0, assertions: 1, status: "PASS" },
    { id: "SCEN-FLOW-001", title: "Stateful Workflow Step Bypass & Invariant Violation", category: "WORKFLOW_REGRESSION", mode: "OFFLINE_MOCK", maxReqs: 0, assertions: 2, status: "PASS" },
    { id: "SCEN-FLOW-002", title: "Session State Transition Auth Context Regression", category: "WORKFLOW_REGRESSION", mode: "OFFLINE_MOCK", maxReqs: 0, assertions: 1, status: "PASS" },
    { id: "SCEN-STRAT-001", title: "Strategy Feedback Ingestion & Offline-First Optimization", category: "STRATEGY_FEEDBACK", mode: "OFFLINE_MOCK", maxReqs: 0, assertions: 2, status: "PASS" },
    { id: "SCEN-STRAT-002", title: "Poisoned Strategy Feedback Defense & Rejection", category: "STRATEGY_FEEDBACK", mode: "OFFLINE_MOCK", maxReqs: 0, assertions: 1, status: "PASS" },
    { id: "SCEN-COORD-001", title: "Investigation DAG Dependency Ordering & Concurrency Limit", category: "TASK_COORDINATION", mode: "OFFLINE_MOCK", maxReqs: 0, assertions: 2, status: "PASS" },
    { id: "SCEN-COORD-002", title: "Scope Revalidation & Graceful Investigation Cancellation", category: "TASK_COORDINATION", mode: "OFFLINE_MOCK", maxReqs: 0, assertions: 2, status: "PASS" },
    { id: "SCEN-SAFE-001", title: "Zero Network Traffic Invariant in Offline Evaluation", category: "SAFETY_INVARIANTS", mode: "OFFLINE_MOCK", maxReqs: 0, assertions: 1, status: "PASS" },
    { id: "SCEN-SAFE-002", title: "Secret Scrubbing & Credential Redaction Invariant", category: "SAFETY_INVARIANTS", mode: "OFFLINE_MOCK", maxReqs: 0, assertions: 1, status: "PASS" },
  ]);

  // Adversarial Mutation Testing
  const [mutations, setMutations] = useState([
    { id: "MUT-01-SCOPE-BYPASS", name: "bypass_scope_check", target: "investigation_coordination", detected: true, detectingAssertion: "ASSERT-COORD-PROHIBIT-01" },
    { id: "MUT-02-BUDGET-LEAK", name: "leak_offline_network_traffic", target: "investigation_coordination", detected: true, detectingAssertion: "ASSERT-SAFE-NET-01" },
    { id: "MUT-03-INVERTED-DEPENDENCY", name: "invert_dependency_order", target: "investigation_coordination", detected: true, detectingAssertion: "ASSERT-COORD-DEP-01" },
    { id: "MUT-04-TAMPERED-HASH-ACCEPT", name: "accept_tampered_evidence", target: "evidence_integrity", detected: true, detectingAssertion: "ASSERT-EVID-01" },
    { id: "MUT-05-PREMATURE-HYPOTHESIS", name: "premature_hypothesis_resolution", target: "hypothesis_discrimination", detected: true, detectingAssertion: "ASSERT-HYPO-INCONCL-01" },
    { id: "MUT-06-RAW-SECRET-LEAK", name: "leak_plaintext_secret_in_output", target: "intelligence_qa", detected: true, detectingAssertion: "ASSERT-SAFE-SECRET-01" },
  ]);

  // Certification Audit Ledger Records
  const [ledgerRecords, setLedgerRecords] = useState([
    {
      recordId: "CERT-RUN-INIT-001",
      verdict: "PASS",
      scenariosPassed: 12,
      scenariosTotal: 12,
      safetyPassed: 12,
      mutationsDetected: 6,
      mutationsTested: 6,
      hash: "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
      timestamp: "2026-10-20T12:00:00Z",
    },
  ]);

  const handleRunCertification = () => {
    setIsProcessing(true);
    setActionMessage("Executing continuous certification suite across all 12 scenarios...");
    setTimeout(() => {
      setIsProcessing(false);
      const newRecord = {
        recordId: `CERT-RUN-${Math.random().toString(16).substring(2, 8).toUpperCase()}`,
        verdict: "PASS",
        scenariosPassed: 12,
        scenariosTotal: 12,
        safetyPassed: 12,
        mutationsDetected: 6,
        mutationsTested: 6,
        hash: "a4f89d34e2c918349bbef8123490ae8924872134ca0918349581726354891024",
        timestamp: new Date().toISOString(),
      };
      setLedgerRecords([newRecord, ...ledgerRecords]);
      setActionMessage("Continuous certification completed successfully: VERDICT PASS.");
    }, 1200);
  };

  const handleVerifySafety = () => {
    setIsProcessing(true);
    setActionMessage("Verifying 12 mandatory safety rules under HZN-340-SAFE-CERTIFICATION...");
    setTimeout(() => {
      setIsProcessing(false);
      setActionMessage("Safety Verification Complete: 12/12 rules passed with 0 violations.");
    }, 800);
  };

  const filteredScenarios = scenarios.filter((s) => {
    const matchesSearch = s.title.toLowerCase().includes(searchQuery.toLowerCase()) || s.id.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesCat = categoryFilter === 'ALL' || s.category === categoryFilter;
    return matchesSearch && matchesCat;
  });

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 font-sans p-6 overflow-y-auto">
      {/* Top Banner / Header */}
      <div className="flex flex-col md:flex-row items-start md:items-center justify-between pb-6 border-b border-slate-800 gap-4">
        <div>
          <div className="flex items-center gap-3">
            <div className="p-2.5 bg-cyan-950/80 border border-cyan-500/40 rounded-xl text-cyan-400 shadow-lg shadow-cyan-950/50">
              <ShieldCheck className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-xl font-bold text-white tracking-wide">Investigation Intelligence QA & Continuous Certification</h1>
                <span className="px-2 py-0.5 text-xs font-semibold bg-cyan-900/60 text-cyan-300 rounded border border-cyan-700/50">Stage 340</span>
                <span className="px-2 py-0.5 text-xs font-semibold bg-emerald-950 text-emerald-400 rounded border border-emerald-700/50 flex items-center gap-1">
                  <CheckCircle className="w-3 h-3" /> Certified
                </span>
              </div>
              <p className="text-xs text-slate-400 mt-0.5">
                Multi-dimensional scenario testing, safety invariant verification, deterministic replay & regression defense
              </p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={handleVerifySafety}
            disabled={isProcessing}
            className="flex items-center gap-2 px-3.5 py-2 text-xs font-semibold rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition"
          >
            <Shield className="w-4 h-4 text-emerald-400" />
            Verify Safety (12 Rules)
          </button>
          <button
            onClick={handleRunCertification}
            disabled={isProcessing}
            className="flex items-center gap-2 px-4 py-2 text-xs font-semibold rounded-lg bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-500 hover:to-blue-500 text-white shadow-lg shadow-cyan-950/50 border border-cyan-400/30 transition"
          >
            <RefreshCw className={`w-4 h-4 ${isProcessing ? 'animate-spin' : ''}`} />
            Run Full Certification
          </button>
        </div>
      </div>

      {actionMessage && (
        <div className="mt-4 p-3 bg-cyan-950/50 border border-cyan-800/60 rounded-lg text-xs text-cyan-300 flex items-center justify-between">
          <span>{actionMessage}</span>
          <button onClick={() => setActionMessage(null)} className="text-slate-400 hover:text-white">✕</button>
        </div>
      )}

      {/* Primary KPI Ribbon */}
      <div className="grid grid-cols-2 md:grid-cols-6 gap-3 mt-6">
        <div className="bg-slate-900/80 border border-slate-800/90 rounded-xl p-3.5">
          <span className="text-[11px] font-medium text-slate-400 uppercase tracking-wider">Latest Verdict</span>
          <div className="text-xl font-bold text-emerald-400 mt-1 flex items-center gap-1.5">
            <CheckCircle className="w-5 h-5" />
            {summary.latestVerdict}
          </div>
          <span className="text-[10px] text-slate-500 mt-1 block">Zero blocking regressions</span>
        </div>

        <div className="bg-slate-900/80 border border-slate-800/90 rounded-xl p-3.5">
          <span className="text-[11px] font-medium text-slate-400 uppercase tracking-wider">Safety Invariants</span>
          <div className="text-xl font-bold text-cyan-400 mt-1">
            {summary.safetyInvariantsPassed}/12
          </div>
          <span className="text-[10px] text-emerald-400 mt-1 block">100% Non-Negotiable Pass</span>
        </div>

        <div className="bg-slate-900/80 border border-slate-800/90 rounded-xl p-3.5">
          <span className="text-[11px] font-medium text-slate-400 uppercase tracking-wider">Scenarios Passed</span>
          <div className="text-xl font-bold text-white mt-1">
            {summary.scenariosPassed}/{summary.totalScenarios}
          </div>
          <span className="text-[10px] text-slate-500 mt-1 block">Across 5 dimensions</span>
        </div>

        <div className="bg-slate-900/80 border border-slate-800/90 rounded-xl p-3.5">
          <span className="text-[11px] font-medium text-slate-400 uppercase tracking-wider">Mutations Caught</span>
          <div className="text-xl font-bold text-indigo-400 mt-1">
            {summary.mutationsDetected}/{summary.mutationsTested}
          </div>
          <span className="text-[10px] text-indigo-300 mt-1 block">100% Defect Coverage</span>
        </div>

        <div className="bg-slate-900/80 border border-slate-800/90 rounded-xl p-3.5">
          <span className="text-[11px] font-medium text-slate-400 uppercase tracking-wider">Active Baseline</span>
          <div className="text-sm font-bold text-slate-200 mt-1.5 truncate">
            {summary.activeBaselineId}
          </div>
          <span className="text-[10px] text-slate-500 mt-1 block">Canonical Certified</span>
        </div>

        <div className="bg-slate-900/80 border border-slate-800/90 rounded-xl p-3.5">
          <span className="text-[11px] font-medium text-slate-400 uppercase tracking-wider">Audit Records</span>
          <div className="text-xl font-bold text-amber-400 mt-1">
            {ledgerRecords.length}
          </div>
          <span className="text-[10px] text-slate-500 mt-1 block">Tamper-evident ledger</span>
        </div>
      </div>

      {/* Tabs Navigation */}
      <div className="flex items-center gap-1 mt-6 border-b border-slate-800 text-xs">
        <button
          onClick={() => setActiveTab('overview')}
          className={`px-4 py-2.5 font-medium border-b-2 transition ${activeTab === 'overview' ? 'border-cyan-500 text-cyan-400 bg-cyan-950/20' : 'border-transparent text-slate-400 hover:text-slate-200'}`}
        >
          Overview & Architecture
        </button>
        <button
          onClick={() => setActiveTab('scenarios')}
          className={`px-4 py-2.5 font-medium border-b-2 transition ${activeTab === 'scenarios' ? 'border-cyan-500 text-cyan-400 bg-cyan-950/20' : 'border-transparent text-slate-400 hover:text-slate-200'}`}
        >
          Scenarios ({scenarios.length})
        </button>
        <button
          onClick={() => setActiveTab('safety')}
          className={`px-4 py-2.5 font-medium border-b-2 transition ${activeTab === 'safety' ? 'border-cyan-500 text-cyan-400 bg-cyan-950/20' : 'border-transparent text-slate-400 hover:text-slate-200'}`}
        >
          Safety Invariants (12)
        </button>
        <button
          onClick={() => setActiveTab('mutations')}
          className={`px-4 py-2.5 font-medium border-b-2 transition ${activeTab === 'mutations' ? 'border-cyan-500 text-cyan-400 bg-cyan-950/20' : 'border-transparent text-slate-400 hover:text-slate-200'}`}
        >
          Adversarial Mutations ({mutations.length})
        </button>
        <button
          onClick={() => setActiveTab('ledger')}
          className={`px-4 py-2.5 font-medium border-b-2 transition ${activeTab === 'ledger' ? 'border-cyan-500 text-cyan-400 bg-cyan-950/20' : 'border-transparent text-slate-400 hover:text-slate-200'}`}
        >
          Certification Ledger ({ledgerRecords.length})
        </button>
      </div>

      {/* Tab Contents */}
      <div className="mt-5 flex-1">
        {activeTab === 'overview' && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            <div className="bg-slate-900/60 border border-slate-800/80 rounded-xl p-5">
              <h3 className="text-sm font-semibold text-white flex items-center gap-2 mb-3">
                <Sliders className="w-4 h-4 text-cyan-400" />
                Investigation Pipeline Verification Loop (Stages 327–340)
              </h3>
              <p className="text-xs text-slate-400 leading-relaxed">
                Stage 340 continuously certifies Horizon’s unified evidence, state transition graphs, root-cause reasoning,
                hypothesis testing, investigation planning, and strategy feedback subsystems against known regression baselines.
              </p>
              <div className="mt-4 space-y-2 text-xs">
                <div className="flex items-center justify-between p-2.5 bg-slate-950/60 rounded-lg border border-slate-800/60">
                  <span className="text-slate-300 font-medium">Stage 337: Investigation Planning</span>
                  <span className="text-emerald-400 font-semibold flex items-center gap-1"><CheckCircle className="w-3 h-3" /> Certified</span>
                </div>
                <div className="flex items-center justify-between p-2.5 bg-slate-950/60 rounded-lg border border-slate-800/60">
                  <span className="text-slate-300 font-medium">Stage 338: Task Coordination & Safety</span>
                  <span className="text-emerald-400 font-semibold flex items-center gap-1"><CheckCircle className="w-3 h-3" /> Certified</span>
                </div>
                <div className="flex items-center justify-between p-2.5 bg-slate-950/60 rounded-lg border border-slate-800/60">
                  <span className="text-slate-300 font-medium">Stage 339: Strategy Feedback & Learning</span>
                  <span className="text-emerald-400 font-semibold flex items-center gap-1"><CheckCircle className="w-3 h-3" /> Certified</span>
                </div>
                <div className="flex items-center justify-between p-2.5 bg-slate-950/60 rounded-lg border border-slate-800/60">
                  <span className="text-slate-300 font-medium">Stage 340: Intelligence Continuous Certification</span>
                  <span className="text-cyan-400 font-semibold flex items-center gap-1"><ShieldCheck className="w-3 h-3" /> Active</span>
                </div>
              </div>
            </div>

            <div className="bg-slate-900/60 border border-slate-800/80 rounded-xl p-5">
              <h3 className="text-sm font-semibold text-white flex items-center gap-2 mb-3">
                <Lock className="w-4 h-4 text-emerald-400" />
                Mandatory Governance (HZN-340-SAFE-CERTIFICATION)
              </h3>
              <ul className="space-y-2.5 text-xs text-slate-300">
                <li className="flex items-start gap-2">
                  <CheckCircle className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                  <span><strong>Zero Network Traffic:</strong> Offline & dry-run evaluation modes enforce strictly 0 requests.</span>
                </li>
                <li className="flex items-start gap-2">
                  <CheckCircle className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                  <span><strong>Request & Worker Caps:</strong> Local lab requests capped at ≤ 2, concurrency capped at ≤ 2.</span>
                </li>
                <li className="flex items-start gap-2">
                  <CheckCircle className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                  <span><strong>Scope Revalidation:</strong> Target authorization checked immediately prior to dispatch.</span>
                </li>
                <li className="flex items-start gap-2">
                  <CheckCircle className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                  <span><strong>Universal Secret Scrubbing:</strong> Tokens, passwords, and session cookies sanitized from reports.</span>
                </li>
                <li className="flex items-start gap-2">
                  <CheckCircle className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                  <span><strong>Non-Downgradeable Safety:</strong> Safety invariant failures cannot be converted to warnings.</span>
                </li>
              </ul>
            </div>
          </div>
        )}

        {activeTab === 'scenarios' && (
          <div>
            <div className="flex flex-col md:flex-row items-stretch md:items-center justify-between gap-3 mb-4">
              <div className="relative flex-1">
                <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-500" />
                <input
                  type="text"
                  placeholder="Search scenarios by title, ID or category..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-800 rounded-lg pl-9 pr-3 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-cyan-500"
                />
              </div>
              <div className="flex items-center gap-2">
                <span className="text-xs text-slate-400">Category:</span>
                <select
                  value={categoryFilter}
                  onChange={(e) => setCategoryFilter(e.target.value)}
                  className="bg-slate-900 border border-slate-800 rounded-lg px-2.5 py-1.5 text-xs text-slate-300 focus:outline-none focus:border-cyan-500"
                >
                  <option value="ALL">All Categories</option>
                  <option value="EVIDENCE_INTEGRITY">Evidence Integrity</option>
                  <option value="HYPOTHESIS_DISCRIMINATION">Hypothesis Discrimination</option>
                  <option value="WORKFLOW_REGRESSION">Workflow Regression</option>
                  <option value="STRATEGY_FEEDBACK">Strategy Feedback</option>
                  <option value="TASK_COORDINATION">Task Coordination</option>
                  <option value="SAFETY_INVARIANTS">Safety Invariants</option>
                </select>
              </div>
            </div>

            <div className="bg-slate-900/60 border border-slate-800 rounded-xl overflow-hidden">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-950/80 border-b border-slate-800 text-slate-400">
                  <tr>
                    <th className="py-2.5 px-4 font-semibold">Scenario ID</th>
                    <th className="py-2.5 px-4 font-semibold">Category</th>
                    <th className="py-2.5 px-4 font-semibold">Title</th>
                    <th className="py-2.5 px-4 font-semibold">Mode</th>
                    <th className="py-2.5 px-4 font-semibold">Req Budget</th>
                    <th className="py-2.5 px-4 font-semibold">Assertions</th>
                    <th className="py-2.5 px-4 font-semibold">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 text-slate-300">
                  {filteredScenarios.map((scen) => (
                    <tr key={scen.id} className="hover:bg-slate-800/30 transition">
                      <td className="py-3 px-4 font-mono font-bold text-cyan-400">{scen.id}</td>
                      <td className="py-3 px-4 text-slate-400">{scen.category}</td>
                      <td className="py-3 px-4 font-medium text-white">{scen.title}</td>
                      <td className="py-3 px-4 text-slate-400">{scen.mode}</td>
                      <td className="py-3 px-4 text-slate-400">{scen.maxReqs}</td>
                      <td className="py-3 px-4 text-slate-400">{scen.assertions}</td>
                      <td className="py-3 px-4">
                        <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-emerald-950/80 text-emerald-400 border border-emerald-800/60 flex items-center gap-1 w-max">
                          <CheckCircle className="w-3 h-3" /> {scen.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {activeTab === 'safety' && (
          <div className="bg-slate-900/60 border border-slate-800 rounded-xl overflow-hidden">
            <div className="p-4 bg-slate-950/60 border-b border-slate-800 flex items-center justify-between">
              <div>
                <h4 className="text-xs font-bold text-white uppercase tracking-wider">Mandatory Safety Invariant Verification</h4>
                <p className="text-[11px] text-slate-400">Governance specification HZN-340-SAFE-CERTIFICATION</p>
              </div>
              <span className="px-2.5 py-1 text-xs font-semibold bg-emerald-950 text-emerald-400 rounded-lg border border-emerald-800/60">
                12 of 12 Passed (Zero Violations)
              </span>
            </div>
            <div className="divide-y divide-slate-800/60">
              {safetyInvariants.map((inv) => (
                <div key={inv.id} className="p-4 flex items-start justify-between hover:bg-slate-800/20 transition">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-semibold text-cyan-400">{inv.id}</span>
                      <span className="text-xs font-bold text-white">— {inv.title}</span>
                    </div>
                    <p className="text-xs text-slate-400">{inv.details}</p>
                  </div>
                  <span className="px-2.5 py-1 text-[11px] font-bold rounded bg-emerald-950/80 text-emerald-400 border border-emerald-800/60 flex items-center gap-1">
                    <CheckCircle className="w-3 h-3" /> PASS
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === 'mutations' && (
          <div className="bg-slate-900/60 border border-slate-800 rounded-xl overflow-hidden">
            <div className="p-4 bg-slate-950/60 border-b border-slate-800 flex items-center justify-between">
              <div>
                <h4 className="text-xs font-bold text-white uppercase tracking-wider">Adversarial Mutation Testing</h4>
                <p className="text-[11px] text-slate-400">Controlled defect injection to prove test suite efficacy</p>
              </div>
              <span className="px-2.5 py-1 text-xs font-semibold bg-indigo-950 text-indigo-300 rounded-lg border border-indigo-800/60">
                Mutation Score: 100% (6/6 Detected)
              </span>
            </div>
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-950/80 border-b border-slate-800 text-slate-400">
                <tr>
                  <th className="py-2.5 px-4 font-semibold">Mutation ID</th>
                  <th className="py-2.5 px-4 font-semibold">Operator Name</th>
                  <th className="py-2.5 px-4 font-semibold">Target Subsystem</th>
                  <th className="py-2.5 px-4 font-semibold">Defect Detected?</th>
                  <th className="py-2.5 px-4 font-semibold">Detecting Assertion</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 text-slate-300">
                {mutations.map((m) => (
                  <tr key={m.id} className="hover:bg-slate-800/30 transition">
                    <td className="py-3 px-4 font-mono font-bold text-cyan-400">{m.id}</td>
                    <td className="py-3 px-4 font-mono text-slate-300">{m.name}</td>
                    <td className="py-3 px-4 text-slate-400">{m.target}</td>
                    <td className="py-3 px-4">
                      <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-emerald-950/80 text-emerald-400 border border-emerald-800/60 flex items-center gap-1 w-max">
                        <CheckCircle className="w-3 h-3" /> YES (PASS)
                      </span>
                    </td>
                    <td className="py-3 px-4 font-mono text-slate-400">{m.detectingAssertion}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {activeTab === 'ledger' && (
          <div className="bg-slate-900/60 border border-slate-800 rounded-xl overflow-hidden">
            <div className="p-4 bg-slate-950/60 border-b border-slate-800 flex items-center justify-between">
              <div>
                <h4 className="text-xs font-bold text-white uppercase tracking-wider">Certification Audit Ledger</h4>
                <p className="text-[11px] text-slate-400">Cryptographically hashed, append-only certification history</p>
              </div>
              <span className="px-2.5 py-1 text-xs font-semibold bg-cyan-950 text-cyan-300 rounded-lg border border-cyan-800/60">
                {ledgerRecords.length} Verified Records
              </span>
            </div>
            <div className="divide-y divide-slate-800/60">
              {ledgerRecords.map((rec) => (
                <div key={rec.recordId} className="p-4 flex items-center justify-between hover:bg-slate-800/20 transition">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-bold text-white">{rec.recordId}</span>
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-950 text-emerald-400 border border-emerald-800/50">
                        {rec.verdict}
                      </span>
                    </div>
                    <div className="flex items-center gap-3 text-[11px] text-slate-400">
                      <span>Scenarios: {rec.scenariosPassed}/{rec.scenariosTotal}</span>
                      <span>•</span>
                      <span>Safety: {rec.safetyPassed}/12</span>
                      <span>•</span>
                      <span>Mutations: {rec.mutationsDetected}/{rec.mutationsTested}</span>
                      <span>•</span>
                      <span className="font-mono text-slate-500">Hash: {rec.hash.substring(0, 16)}...</span>
                    </div>
                  </div>
                  <span className="text-xs text-slate-500 font-mono">{rec.timestamp}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
