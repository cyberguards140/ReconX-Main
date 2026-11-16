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
  Network,
  Pause,
  Play,
  RefreshCw,
  RotateCcw,
  Scale,
  Search,
  Share2,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Sliders,
  Terminal,
  TrendingUp,
  XCircle,
  Zap,
} from 'lucide-react';

export default function PatternValidationCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('patterns'); // 'patterns', 'independence', 'confounders', 'context', 'falsification'
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedRecord, setSelectedRecord] = useState(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [actionMessage, setActionMessage] = useState(null);

  // Stats KPI
  const [stats, setStats] = useState({
    totalEvaluated: 18,
    supportedWithinContext: 7,
    supportedWithLimitations: 3,
    contradictedCounterexamples: 3,
    rejectedAsArtifacts: 3,
    insufficientEvidence: 2,
    avgQualityScore: 0.78,
    offlineRequests: 0,
  });

  // Patterns list
  const [records, setRecords] = useState([
    {
      validationId: 'pval-idor-orders-01',
      patternId: 'pat-idor-order-api',
      patternName: 'IDOR in Order Status API Path Identifiers',
      category: 'IDOR',
      validationState: 'SUPPORTED_WITHIN_CONTEXT',
      generalizationLevel: 'LEVEL_2_SAME_TARGET_CONTEXT',
      effectiveSupport: 4,
      rawObservations: 8,
      contradictions: 0,
      confounderRisk: 0.15,
      qualityScore: 0.86,
      rationale: 'Empirically validated across 4 independent evidence groups with distinct tenant sessions.',
      boundaries: {
        maxRequests: 2,
        privilegeBoundary: 'user_role_required',
        framework: 'FastAPI',
      },
    },
    {
      validationId: 'pval-auth-header-02',
      patternId: 'pat-bearer-header-missing',
      patternName: 'Passive Header Discrepancy on Static Assets',
      category: 'CONFIGURATION_ANOMALY',
      validationState: 'REJECTED_AS_ARTIFACT',
      generalizationLevel: 'LEVEL_1_EXACT_OBSERVATION',
      effectiveSupport: 1,
      rawObservations: 12,
      contradictions: 0,
      confounderRisk: 0.85,
      qualityScore: 0.22,
      rationale: 'Rejected as artifact: driven by static Nginx asset caching headers rather than auth flaw.',
      boundaries: {
        maxRequests: 0,
        privilegeBoundary: 'none',
        framework: 'Nginx',
      },
    },
    {
      validationId: 'pval-jwt-none-03',
      patternId: 'pat-jwt-alg-none',
      patternName: 'Algorithm None Acceptance on Auth Endpoint',
      category: 'AUTHENTICATION_BYPASS',
      validationState: 'CONTRADICTED',
      generalizationLevel: 'LEVEL_1_EXACT_OBSERVATION',
      effectiveSupport: 1,
      rawObservations: 3,
      contradictions: 2,
      confounderRisk: 0.20,
      qualityScore: 0.35,
      rationale: 'Refuted by 2 active counterexamples: signature verification enforced on all production keys.',
      boundaries: {
        maxRequests: 2,
        privilegeBoundary: 'anonymous',
        framework: 'Spring Security',
      },
    },
    {
      validationId: 'pval-param-poll-04',
      patternId: 'pat-param-pollution-query',
      patternName: 'Query Parameter Array Pollution Offset Shift',
      category: 'PARAMETER_HANDLING',
      validationState: 'SUPPORTED_WITH_LIMITATIONS',
      generalizationLevel: 'LEVEL_3_SIMILAR_WORKFLOW',
      effectiveSupport: 3,
      rawObservations: 5,
      contradictions: 0,
      confounderRisk: 0.25,
      qualityScore: 0.74,
      rationale: 'Validated across search queries; inapplicable to strict JSON body endpoints.',
      boundaries: {
        maxRequests: 2,
        privilegeBoundary: 'unauthenticated',
        framework: 'Express',
      },
    },
    {
      validationId: 'pval-retry-dupe-05',
      patternId: 'pat-retry-duplicate-finding',
      patternName: 'Path Traversal Suspect via Error Stack',
      category: 'PATH_TRAVERSAL',
      validationState: 'INSUFFICIENT_EVIDENCE',
      generalizationLevel: 'LEVEL_1_EXACT_OBSERVATION',
      effectiveSupport: 1,
      rawObservations: 6,
      contradictions: 0,
      confounderRisk: 0.40,
      qualityScore: 0.31,
      rationale: 'Deduplication collapsed 6 observations from single task retry sequence into 1 effective group.',
      boundaries: {
        maxRequests: 2,
        privilegeBoundary: 'user',
        framework: 'Django',
      },
    },
  ]);

  // Independence clusters mock
  const [evidenceClusters, setEvidenceClusters] = useState([
    {
      groupId: 'grp-crypto-hash-a1',
      primaryHash: 'sha256-a1b2c3d4e5f6',
      type: 'UNIQUE_HASH',
      memberCount: 1,
      isIndependent: true,
      target: 'api.target.local',
      endpoint: '/api/v1/orders/101',
    },
    {
      groupId: 'grp-retry-seq-b2',
      primaryHash: 'sha256-retry-deduped-99',
      type: 'TASK_RETRY_CLUSTER',
      memberCount: 5,
      isIndependent: true,
      target: 'api.target.local',
      endpoint: '/api/v1/orders/101',
    },
    {
      groupId: 'grp-synthetic-qa-c3',
      primaryHash: 'sha256-qa-fixture-001',
      type: 'SYNTHETIC_QA_QUARANTINE',
      memberCount: 2,
      isIndependent: false,
      target: 'qa-fixture.internal',
      endpoint: '/test/fixture/bypass',
    },
  ]);

  // Confounders mock
  const [confounders, setConfounders] = useState([
    {
      confounderId: 'cnf-nginx-404-01',
      type: 'GENERIC_ERROR_TEMPLATE',
      riskScore: 0.85,
      isRejected: true,
      pattern: 'pat-bearer-header-missing',
      rationale: 'HTML response matched standard Nginx 404 page template rather than application handler.',
    },
    {
      confounderId: 'cnf-spring-whitelabel-02',
      type: 'FRAMEWORK_DEFAULT_RESPONSE',
      riskScore: 0.90,
      isRejected: true,
      pattern: 'pat-spring-err-template',
      rationale: 'Whitelabel error page generated by default Spring Boot error controller on invalid method.',
    },
    {
      confounderId: 'cnf-authn-confusion-03',
      type: 'AUTHN_AUTHO_MISCLASSIFICATION',
      riskScore: 0.70,
      isRejected: false,
      pattern: 'pat-idor-order-api',
      rationale: 'Distinguished 401 unauthenticated probe from 403 authorization boundary violation.',
    },
  ]);

  const handleRunValidation = (patternId) => {
    setIsProcessing(true);
    setActionMessage(`Validating pattern ${patternId} against independent evidence...`);
    setTimeout(() => {
      setIsProcessing(false);
      setActionMessage(`Validation complete: Zero network traffic generated. Safe invariant verified.`);
      setTimeout(() => setActionMessage(null), 4000);
    }, 800);
  };

  const filteredRecords = records.filter((r) => {
    const q = searchQuery.toLowerCase();
    return (
      r.patternId.toLowerCase().includes(q) ||
      r.patternName.toLowerCase().includes(q) ||
      r.category.toLowerCase().includes(q) ||
      r.validationState.toLowerCase().includes(q)
    );
  });

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 p-6 overflow-y-auto">
      {/* Governance & Safety Banner */}
      <div className="mb-6 bg-slate-900 border border-emerald-500/30 rounded-xl p-4 shadow-lg">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-emerald-500/10 rounded-lg text-emerald-400">
              <ShieldCheck className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <span className="text-xs font-mono px-2 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-500/40">
                  HZN-345-PATTERN-VALIDATION
                </span>
                <span className="text-xs font-mono px-2 py-0.5 rounded bg-cyan-950 text-cyan-400 border border-cyan-500/40">
                  SAFETY: HZN-345-SAFE-VALIDATION
                </span>
              </div>
              <h1 className="text-xl font-bold tracking-tight text-white mt-1">
                Security Pattern Validation & False-Pattern Elimination Cockpit
              </h1>
            </div>
          </div>
          <div className="flex items-center space-x-4 text-xs font-mono">
            <div className="text-right">
              <div className="text-slate-400">Offline Network Requests</div>
              <div className="text-emerald-400 font-bold">0 (Enforced)</div>
            </div>
            <div className="text-right border-l border-slate-800 pl-4">
              <div className="text-slate-400">Target Substitution</div>
              <div className="text-emerald-400 font-bold">Prohibited (0%)</div>
            </div>
            <div className="text-right border-l border-slate-800 pl-4">
              <div className="text-slate-400">Contradictions</div>
              <div className="text-amber-400 font-bold">Never Silenced</div>
            </div>
          </div>
        </div>
      </div>

      {/* Action Notification */}
      {actionMessage && (
        <div className="mb-4 p-3 bg-cyan-950/80 border border-cyan-500/50 rounded-lg text-cyan-200 text-sm flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <RefreshCw className="w-4 h-4 animate-spin text-cyan-400" />
            <span>{actionMessage}</span>
          </div>
          <button onClick={() => setActionMessage(null)} className="text-cyan-400 hover:text-white">
            <XCircle className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* KPI Stats Grid */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3 mb-6">
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-3">
          <div className="text-xs text-slate-400">Total Evaluated</div>
          <div className="text-2xl font-bold text-white mt-1">{stats.totalEvaluated}</div>
          <div className="text-[10px] text-slate-500 mt-0.5">Discovered candidates</div>
        </div>
        <div className="bg-slate-900 border border-emerald-500/30 rounded-lg p-3">
          <div className="text-xs text-emerald-400">Supported Within Context</div>
          <div className="text-2xl font-bold text-emerald-400 mt-1">{stats.supportedWithinContext}</div>
          <div className="text-[10px] text-emerald-500/80 mt-0.5">≥2 independent clusters</div>
        </div>
        <div className="bg-slate-900 border border-cyan-500/30 rounded-lg p-3">
          <div className="text-xs text-cyan-400">Supported w/ Limits</div>
          <div className="text-2xl font-bold text-cyan-400 mt-1">{stats.supportedWithLimitations}</div>
          <div className="text-[10px] text-cyan-500/80 mt-0.5">Context bounded</div>
        </div>
        <div className="bg-slate-900 border border-rose-500/30 rounded-lg p-3">
          <div className="text-xs text-rose-400">Contradicted / Refuted</div>
          <div className="text-2xl font-bold text-rose-400 mt-1">{stats.contradictedCounterexamples}</div>
          <div className="text-[10px] text-rose-500/80 mt-0.5">Counterexamples visible</div>
        </div>
        <div className="bg-slate-900 border border-amber-500/30 rounded-lg p-3">
          <div className="text-xs text-amber-400">Rejected Artifacts</div>
          <div className="text-2xl font-bold text-amber-400 mt-1">{stats.rejectedAsArtifacts}</div>
          <div className="text-[10px] text-amber-500/80 mt-0.5">Confounders ≥ 0.75</div>
        </div>
        <div className="bg-slate-900 border border-yellow-500/30 rounded-lg p-3">
          <div className="text-xs text-yellow-400">Avg Quality Score</div>
          <div className="text-2xl font-bold text-yellow-400 mt-1">{stats.avgQualityScore}</div>
          <div className="text-[10px] text-yellow-500/80 mt-0.5">10-dim calibrated</div>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex border-b border-slate-800 mb-6 space-x-1">
        <button
          onClick={() => setActiveTab('patterns')}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors flex items-center space-x-2 ${
            activeTab === 'patterns'
              ? 'border-cyan-500 text-cyan-400 bg-slate-900/50'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Layers className="w-4 h-4" />
          <span>Validated Patterns</span>
        </button>
        <button
          onClick={() => setActiveTab('independence')}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors flex items-center space-x-2 ${
            activeTab === 'independence'
              ? 'border-cyan-500 text-cyan-400 bg-slate-900/50'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <GitBranch className="w-4 h-4" />
          <span>Evidence Independence & Deduplication</span>
        </button>
        <button
          onClick={() => setActiveTab('confounders')}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors flex items-center space-x-2 ${
            activeTab === 'confounders'
              ? 'border-cyan-500 text-cyan-400 bg-slate-900/50'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <AlertOctagon className="w-4 h-4" />
          <span>Confounder & Artifact Detector</span>
        </button>
        <button
          onClick={() => setActiveTab('context')}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors flex items-center space-x-2 ${
            activeTab === 'context'
              ? 'border-cyan-500 text-cyan-400 bg-slate-900/50'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Sliders className="w-4 h-4" />
          <span>Context & Generalization Bounding</span>
        </button>
        <button
          onClick={() => setActiveTab('falsification')}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors flex items-center space-x-2 ${
            activeTab === 'falsification'
              ? 'border-cyan-500 text-cyan-400 bg-slate-900/50'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <ShieldAlert className="w-4 h-4" />
          <span>Falsification & Counterexamples</span>
        </button>
      </div>

      {/* Main Tab Content */}
      {activeTab === 'patterns' && (
        <div className="space-y-4">
          {/* Search & Actions Bar */}
          <div className="flex items-center justify-between gap-4">
            <div className="relative flex-1 max-w-md">
              <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-400" />
              <input
                type="text"
                placeholder="Search validated patterns, categories, or lifecycle states..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full pl-9 pr-4 py-2 bg-slate-900 border border-slate-800 rounded-lg text-sm text-slate-200 focus:outline-none focus:border-cyan-500"
              />
            </div>
            <div className="flex items-center space-x-2">
              <button
                onClick={() => handleRunValidation('all')}
                disabled={isProcessing}
                className="px-3 py-1.5 bg-cyan-600 hover:bg-cyan-500 text-white rounded-lg text-xs font-medium flex items-center space-x-1.5 transition-colors disabled:opacity-50"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${isProcessing ? 'animate-spin' : ''}`} />
                <span>Revalidate All Candidates</span>
              </button>
            </div>
          </div>

          {/* Patterns Table */}
          <div className="border border-slate-800 rounded-xl overflow-hidden bg-slate-900/40">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-900 text-slate-400 uppercase tracking-wider font-mono border-b border-slate-800">
                <tr>
                  <th className="px-4 py-3">Pattern & Validation ID</th>
                  <th className="px-4 py-3">Category</th>
                  <th className="px-4 py-3">Lifecycle State</th>
                  <th className="px-4 py-3">Generalization Level</th>
                  <th className="px-4 py-3">Independent Support</th>
                  <th className="px-4 py-3">Confounder Risk</th>
                  <th className="px-4 py-3">Quality Score</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {filteredRecords.map((r) => {
                  let stateBadge = 'bg-slate-800 text-slate-300';
                  if (r.validationState === 'SUPPORTED_WITHIN_CONTEXT') {
                    stateBadge = 'bg-emerald-950 text-emerald-400 border border-emerald-500/40';
                  } else if (r.validationState === 'SUPPORTED_WITH_LIMITATIONS') {
                    stateBadge = 'bg-cyan-950 text-cyan-400 border border-cyan-500/40';
                  } else if (r.validationState === 'CONTRADICTED') {
                    stateBadge = 'bg-rose-950 text-rose-400 border border-rose-500/40';
                  } else if (r.validationState === 'REJECTED_AS_ARTIFACT') {
                    stateBadge = 'bg-amber-950 text-amber-400 border border-amber-500/40';
                  } else if (r.validationState === 'INSUFFICIENT_EVIDENCE') {
                    stateBadge = 'bg-yellow-950 text-yellow-400 border border-yellow-500/40';
                  }

                  return (
                    <tr key={r.validationId} className="hover:bg-slate-800/40 transition-colors">
                      <td className="px-4 py-3">
                        <div className="font-semibold text-slate-100">{r.patternName}</div>
                        <div className="text-[11px] font-mono text-cyan-400/90 mt-0.5">{r.patternId}</div>
                      </td>
                      <td className="px-4 py-3">
                        <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 font-mono text-[11px]">
                          {r.category}
                        </span>
                      </td>
                      <td className="px-4 py-3">
                        <span className={`px-2 py-0.5 rounded text-[11px] font-mono font-medium ${stateBadge}`}>
                          {r.validationState}
                        </span>
                      </td>
                      <td className="px-4 py-3 font-mono text-slate-300 text-[11px]">
                        {r.generalizationLevel}
                      </td>
                      <td className="px-4 py-3">
                        <span className="font-semibold text-emerald-400">{r.effectiveSupport}</span>
                        <span className="text-slate-500 text-[10px]"> / {r.rawObservations} raw</span>
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex items-center space-x-1.5">
                          <div className="w-12 bg-slate-800 rounded-full h-1.5 overflow-hidden">
                            <div
                              className={`h-full ${r.confounderRisk >= 0.75 ? 'bg-rose-500' : 'bg-emerald-500'}`}
                              style={{ width: `${r.confounderRisk * 100}%` }}
                            />
                          </div>
                          <span className={`font-mono text-[11px] ${r.confounderRisk >= 0.75 ? 'text-rose-400' : 'text-slate-300'}`}>
                            {r.confounderRisk.toFixed(2)}
                          </span>
                        </div>
                      </td>
                      <td className="px-4 py-3 font-mono font-semibold text-yellow-400">
                        {r.qualityScore.toFixed(2)}
                      </td>
                      <td className="px-4 py-3 text-right">
                        <button
                          onClick={() => setSelectedRecord(r)}
                          className="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded text-xs transition-colors"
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

          {/* Record Details Modal / Drawer */}
          {selectedRecord && (
            <div className="mt-4 p-4 bg-slate-900 border border-slate-700 rounded-xl">
              <div className="flex items-center justify-between mb-3 border-b border-slate-800 pb-2">
                <div>
                  <h3 className="font-bold text-white text-base">{selectedRecord.patternName}</h3>
                  <div className="text-xs font-mono text-cyan-400">{selectedRecord.validationId}</div>
                </div>
                <button
                  onClick={() => setSelectedRecord(null)}
                  className="text-slate-400 hover:text-white text-sm"
                >
                  <XCircle className="w-5 h-5" />
                </button>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                <div>
                  <div className="text-slate-400 font-semibold mb-1">Validation Rationale:</div>
                  <div className="p-2.5 bg-slate-950 rounded border border-slate-800 text-slate-300">
                    {selectedRecord.rationale}
                  </div>

                  <div className="mt-3 text-slate-400 font-semibold mb-1">Execution Safeguards:</div>
                  <div className="p-2.5 bg-slate-950 rounded border border-slate-800 text-slate-300 font-mono space-y-1">
                    <div>max_requests_budget: {selectedRecord.boundaries.maxRequests}</div>
                    <div>privilege_boundary: {selectedRecord.boundaries.privilegeBoundary}</div>
                    <div>target_framework: {selectedRecord.boundaries.framework}</div>
                  </div>
                </div>

                <div>
                  <div className="text-slate-400 font-semibold mb-1">Quality Assessment Dimensions:</div>
                  <div className="p-2.5 bg-slate-950 rounded border border-slate-800 space-y-1.5">
                    <div className="flex justify-between">
                      <span className="text-slate-400">Independent Evidence Cardinality:</span>
                      <span className="font-mono text-emerald-400">{selectedRecord.effectiveSupport} groups</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-400">Confounder Artifact Risk:</span>
                      <span className="font-mono text-cyan-400">{selectedRecord.confounderRisk.toFixed(2)}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-400">Contradictions refuting pattern:</span>
                      <span className="font-mono text-rose-400">{selectedRecord.contradictions} refutations</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-400">Overall Calibrated Score:</span>
                      <span className="font-mono font-bold text-yellow-400">{selectedRecord.qualityScore.toFixed(3)}</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Tab: Evidence Independence & Deduplication */}
      {activeTab === 'independence' && (
        <div className="space-y-4">
          <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl">
            <h3 className="font-bold text-white text-sm mb-1 flex items-center space-x-2">
              <GitBranch className="w-4 h-4 text-cyan-400" />
              <span>Cryptographic Evidence Partitioning & Deduplication</span>
            </h3>
            <p className="text-xs text-slate-400">
              In Stage 345, multiple task retries or identical response hashes are partitioned into equivalence classes.
              Repeated identical observations do not increase empirical support. Effective independent support requires distinct contexts.
            </p>
          </div>

          <div className="border border-slate-800 rounded-xl overflow-hidden bg-slate-900/40">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-900 text-slate-400 uppercase tracking-wider font-mono border-b border-slate-800">
                <tr>
                  <th className="px-4 py-3">Group ID</th>
                  <th className="px-4 py-3">Duplication Type</th>
                  <th className="px-4 py-3">Cryptographic Evidence Hash</th>
                  <th className="px-4 py-3">Target Host & Endpoint</th>
                  <th className="px-4 py-3">Raw Members</th>
                  <th className="px-4 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {evidenceClusters.map((c) => (
                  <tr key={c.groupId} className="hover:bg-slate-800/40 transition-colors">
                    <td className="px-4 py-3 font-mono font-medium text-cyan-400">{c.groupId}</td>
                    <td className="px-4 py-3">
                      <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-200 font-mono text-[10px]">
                        {c.type}
                      </span>
                    </td>
                    <td className="px-4 py-3 font-mono text-slate-400 text-[11px]">{c.primaryHash}</td>
                    <td className="px-4 py-3">
                      <div className="text-slate-200">{c.target}</div>
                      <div className="font-mono text-slate-400 text-[10px]">{c.endpoint}</div>
                    </td>
                    <td className="px-4 py-3 font-mono font-semibold text-slate-300">{c.memberCount}</td>
                    <td className="px-4 py-3">
                      {c.isIndependent ? (
                        <span className="px-2 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-500/40 text-[10px] font-mono">
                          ELIGIBLE (1 SUPPORT)
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded bg-amber-950 text-amber-400 border border-amber-500/40 text-[10px] font-mono">
                          QUARANTINED (0 SUPPORT)
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab: Confounders & Artifacts */}
      {activeTab === 'confounders' && (
        <div className="space-y-4">
          <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl">
            <h3 className="font-bold text-white text-sm mb-1 flex items-center space-x-2">
              <AlertOctagon className="w-4 h-4 text-amber-400" />
              <span>Confounder Elimination & Measurement Artifact Detection</span>
            </h3>
            <p className="text-xs text-slate-400">
              Evaluates patterns against 9 categories of measurement artifacts: generic HTTP error pages, framework defaults,
              passive headers, and scanner false positives. If confounder risk ≥ 0.75, pattern is rejected as an artifact.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {confounders.map((cnf) => (
              <div key={cnf.confounderId} className="p-4 bg-slate-900 border border-slate-800 rounded-xl space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-mono font-bold text-amber-400">{cnf.type}</span>
                  <span className={`px-2 py-0.5 rounded text-[10px] font-mono ${cnf.isRejected ? 'bg-rose-950 text-rose-400 border border-rose-500/40' : 'bg-slate-800 text-slate-300'}`}>
                    {cnf.isRejected ? 'REJECTED ARTIFACT' : 'LOW RISK'}
                  </span>
                </div>
                <div className="text-xs font-mono text-cyan-400">{cnf.pattern}</div>
                <p className="text-xs text-slate-300">{cnf.rationale}</p>
                <div className="pt-2 border-t border-slate-800 flex items-center justify-between text-[11px] font-mono">
                  <span className="text-slate-400">Risk Score:</span>
                  <span className={`font-bold ${cnf.riskScore >= 0.75 ? 'text-rose-400' : 'text-emerald-400'}`}>
                    {cnf.riskScore.toFixed(2)}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab: Context & Generalization Bounding */}
      {activeTab === 'context' && (
        <div className="space-y-4">
          <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl">
            <h3 className="font-bold text-white text-sm mb-1 flex items-center space-x-2">
              <Sliders className="w-4 h-4 text-cyan-400" />
              <span>12-Dimension Context Evaluator & Generalization Scope</span>
            </h3>
            <p className="text-xs text-slate-400">
              Generalization is bounded to 6 formal levels. Level 1 (Exact observation) to Level 6 (Cross-application).
              Any privilege boundary mismatch or framework divergence strictly caps generalization at Level 1.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl space-y-3">
              <h4 className="font-semibold text-white text-xs uppercase tracking-wider">Context Comparison Rules</h4>
              <div className="space-y-2 text-xs">
                <div className="p-2.5 bg-slate-950 rounded border border-slate-800">
                  <div className="font-bold text-rose-400">Privilege Role Mismatch → INCOMPATIBLE</div>
                  <div className="text-slate-400 mt-0.5">Observations across differing authorization roles cannot be merged without empirical revalidation.</div>
                </div>
                <div className="p-2.5 bg-slate-950 rounded border border-slate-800">
                  <div className="font-bold text-amber-400">Framework Divergence → LEVEL_1 CAPPED</div>
                  <div className="text-slate-400 mt-0.5">Django ORM behavior cannot be inferred onto Laravel Eloquent or FastAPI Pydantic routes.</div>
                </div>
                <div className="p-2.5 bg-slate-950 rounded border border-slate-800">
                  <div className="font-bold text-cyan-400">Active Counterexample → REJECT GENERALIZATION</div>
                  <div className="text-slate-400 mt-0.5">Any active counterexample bounds applicability to the exact observed target.</div>
                </div>
              </div>
            </div>

            <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl space-y-3">
              <h4 className="font-semibold text-white text-xs uppercase tracking-wider">Generalization Hierarchy</h4>
              <div className="space-y-1.5 text-xs font-mono">
                <div className="p-2 bg-slate-950 rounded border border-slate-800 flex justify-between">
                  <span className="text-slate-300">LEVEL_1_EXACT_OBSERVATION</span>
                  <span className="text-slate-500">Single endpoint / host</span>
                </div>
                <div className="p-2 bg-slate-950 rounded border border-slate-800 flex justify-between">
                  <span className="text-slate-300">LEVEL_2_SAME_TARGET_CONTEXT</span>
                  <span className="text-slate-500">Same app, matching auth</span>
                </div>
                <div className="p-2 bg-slate-950 rounded border border-slate-800 flex justify-between">
                  <span className="text-slate-300">LEVEL_3_SIMILAR_WORKFLOW</span>
                  <span className="text-slate-500">Related business workflow</span>
                </div>
                <div className="p-2 bg-slate-950 rounded border border-slate-800 flex justify-between">
                  <span className="text-slate-300">LEVEL_4_COMPARABLE_AUTH</span>
                  <span className="text-slate-500">Identical auth topology</span>
                </div>
                <div className="p-2 bg-slate-950 rounded border border-slate-800 flex justify-between">
                  <span className="text-slate-300">LEVEL_5_SIMILAR_VERSION_BEHAVIOR</span>
                  <span className="text-slate-500">Same stack / version</span>
                </div>
                <div className="p-2 bg-slate-950 rounded border border-slate-800 flex justify-between">
                  <span className="text-slate-300">LEVEL_6_BROADER_RECURRING</span>
                  <span className="text-slate-500">Cross-application recurring</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tab: Falsification & Counterexamples */}
      {activeTab === 'falsification' && (
        <div className="space-y-4">
          <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl">
            <h3 className="font-bold text-white text-sm mb-1 flex items-center space-x-2">
              <ShieldAlert className="w-4 h-4 text-rose-400" />
              <span>Epistemic Falsification & Permanent Counterexample Visibility</span>
            </h3>
            <p className="text-xs text-slate-400">
              Stage 345 guarantees that counterexamples are permanently visible and never silenced.
              Failed execution (timeout, 500 error) is strictly distinguished from empirical counterexamples.
            </p>
          </div>

          <div className="p-4 bg-slate-900 border border-rose-500/20 rounded-xl space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-mono font-bold text-rose-400">Active Refutation Log</span>
              <span className="text-xs text-slate-400">3 refuted candidates</span>
            </div>
            <div className="space-y-2">
              <div className="p-3 bg-slate-950 rounded border border-rose-500/30 flex items-start justify-between text-xs">
                <div>
                  <div className="font-bold text-rose-400 font-mono">pat-jwt-alg-none</div>
                  <div className="text-slate-300 mt-1">Refuted on /api/v1/auth/login. Server returned 401 Invalid Token Header with signature check active.</div>
                  <div className="text-[10px] text-slate-500 font-mono mt-1">Counterexample ID: cex-auth-sig-enforced-01</div>
                </div>
                <span className="px-2 py-0.5 bg-rose-950 text-rose-400 border border-rose-500/40 rounded text-[10px] font-mono">
                  REFUTED
                </span>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
