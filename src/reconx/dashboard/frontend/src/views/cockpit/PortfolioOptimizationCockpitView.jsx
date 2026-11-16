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
  RefreshCw,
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

export default function PortfolioOptimizationCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('proposals'); // 'proposals', 'alternatives', 'sensitivity', 'attribution', 'diagnostics'
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedPortfolio, setSelectedPortfolio] = useState(null);

  // Stats KPI
  const [stats] = useState({
    portfoliosCount: 12,
    readyForReviewCount: 8,
    approvedCount: 3,
    avgAllocatedRequests: 4.2,
    unaddressedGapsCount: 5,
    alternativesGenerated: 48,
    sensitivityWarningsCount: 2,
    offlineRequestsBudget: 0,
    maxAllowedBudget: 10,
    explorationBudgetRatioCap: 0.20,
  });

  // Mock Portfolios
  const [portfolios, setPortfolios] = useState([
    {
      portfolio_id: 'port-e8a1-42b9',
      title: 'Auth & Session Integrity Portfolio',
      target_scope_id: 'scope-fintech-prod',
      lifecycle_state: 'ready_for_review',
      objective_policy: 'balanced_heuristic',
      total_allocated_requests: 5,
      total_setup_requests: 1,
      total_cleanup_requests: 0,
      exploration_budget_used: 1,
      exploration_ratio: 0.20,
      composite_objective_score: 0.88,
      execution_authorized: false,
      recommends_execution_permission: false,
      marks_criterion_covered: false,
      proposal_sha256: '9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08',
      addressed_gap_ids: ['gap-jwt-alg-none', 'gap-origin-reflection', 'gap-proto-pollution'],
      unaddressed_gap_ids: ['gap-stored-dom-xss', 'gap-blind-ssrf'],
      execution_order: ['cand-setup-auth', 'cand-jwt-01', 'cand-cors-02', 'cand-proto-expl'],
      allocated_candidates: [
        {
          candidate_id: 'cand-jwt-01',
          strategy_id: 'strat-jwt-signature-bypass',
          strategy_name: 'JWT Algorithm Nonce & Signature Validation',
          allocated_request_budget: 2,
          setup_request_budget: 0,
          target_gap_ids: ['gap-jwt-alg-none'],
          is_exploration: false,
          is_read_only: true,
          expected_marginal_utility: 0.92,
          expected_marginal_coverage: 1.0,
          prerequisite_strategy_ids: [],
          shared_evidence_hashes: ['hash-jwt-prov-1'],
        },
        {
          candidate_id: 'cand-cors-02',
          strategy_id: 'strat-cors-origin-reflection',
          strategy_name: 'CORS Preflight & Arbitrary Origin Reflection',
          allocated_request_budget: 2,
          setup_request_budget: 0,
          target_gap_ids: ['gap-origin-reflection'],
          is_exploration: false,
          is_read_only: true,
          expected_marginal_utility: 0.85,
          expected_marginal_coverage: 1.0,
          prerequisite_strategy_ids: [],
          shared_evidence_hashes: ['hash-cors-prov-2'],
        },
        {
          candidate_id: 'cand-proto-expl',
          strategy_id: 'strat-prototype-pollution-fast',
          strategy_name: 'Exploratory Client Prototype Mutation Probe',
          allocated_request_budget: 1,
          setup_request_budget: 0,
          target_gap_ids: ['gap-proto-pollution'],
          is_exploration: true,
          is_read_only: true,
          expected_marginal_utility: 0.74,
          expected_marginal_coverage: 1.0,
          prerequisite_strategy_ids: [],
          shared_evidence_hashes: ['hash-proto-expl-3'],
        },
      ],
      shared_setup_operations: [
        {
          operation_id: 'setup-auth-01',
          name: 'Unified Target Authentication & Session Warmup',
          action_type: 'AUTH_SESSION',
          estimated_requests: 1,
          shared_by_candidates: ['cand-jwt-01', 'cand-cors-02'],
        },
      ],
      multi_objective_scores: {
        critical_gap_coverage: 0.80,
        marginal_investigative_value: 0.84,
        hypothesis_discriminating_power: 0.85,
        evidence_diversity: 1.00,
        resource_efficiency: 0.88,
        dependency_readiness: 1.00,
        exploration_bonus: 0.20,
        operational_safety_risk: 1.00,
        grounding_and_calibration: 0.90,
      },
      trade_offs_summary: 'Optimized with balanced_heuristic: 3 strategies addressing 3/5 gaps consuming 5/5 requests (exploration ratio: 20%).',
      remaining_uncertainties: [
        'Unaddressed coverage gaps: gap-stored-dom-xss, gap-blind-ssrf',
        'Exploration candidate included: priors are unknown and unvalidated on target.',
      ],
      sensitivity_warnings: [
        {
          parameter_name: 'candidate_request_cost',
          perturbation_tested: '+20% request cost inflation',
          impact_description: 'If JWT probe consumes 3 requests, exploratory prototype candidate will be dropped.',
          rank_shift_detected: true,
        },
      ],
    },
    {
      portfolio_id: 'port-7c3d-91a0',
      title: 'Workflow Privilege & BOLA Assessment',
      target_scope_id: 'scope-fintech-prod',
      lifecycle_state: 'approved_for_planning',
      objective_policy: 'coverage_first',
      total_allocated_requests: 4,
      total_setup_requests: 1,
      total_cleanup_requests: 0,
      exploration_budget_used: 0,
      exploration_ratio: 0.0,
      composite_objective_score: 0.91,
      execution_authorized: false,
      recommends_execution_permission: false,
      marks_criterion_covered: false,
      proposal_sha256: 'a1b2c3d4e5f67890123456789abcdef0123456789abcdef0123456789abcdef0',
      addressed_gap_ids: ['gap-bola-order-view', 'gap-tenant-isolation'],
      unaddressed_gap_ids: ['gap-admin-escalation'],
      execution_order: ['cand-bola-01', 'cand-tenant-02'],
      allocated_candidates: [
        {
          candidate_id: 'cand-bola-01',
          strategy_id: 'strat-bola-read-only',
          strategy_name: 'BOLA Order ID Differential Enumeration',
          allocated_request_budget: 2,
          setup_request_budget: 0,
          target_gap_ids: ['gap-bola-order-view'],
          is_exploration: false,
          is_read_only: true,
          expected_marginal_utility: 0.95,
          expected_marginal_coverage: 1.0,
        },
        {
          candidate_id: 'cand-tenant-02',
          strategy_id: 'strat-tenant-header-swap',
          strategy_name: 'Tenant Isolation Organization Header Swap',
          allocated_request_budget: 2,
          setup_request_budget: 0,
          target_gap_ids: ['gap-tenant-isolation'],
          is_exploration: false,
          is_read_only: true,
          expected_marginal_utility: 0.88,
          expected_marginal_coverage: 1.0,
        },
      ],
      shared_setup_operations: [],
      multi_objective_scores: {
        critical_gap_coverage: 0.85,
        marginal_investigative_value: 0.91,
        hypothesis_discriminating_power: 0.88,
        evidence_diversity: 1.00,
        resource_efficiency: 0.92,
        dependency_readiness: 1.00,
        exploration_bonus: 0.00,
        operational_safety_risk: 1.00,
        grounding_and_calibration: 0.95,
      },
      trade_offs_summary: 'Coverage-first selection: 2 high-criticality gaps addressed in 4 requests.',
      remaining_uncertainties: ['Admin escalation requires higher privileged tenant token.'],
      sensitivity_warnings: [],
    },
  ]);

  const currentPortfolio = selectedPortfolio || portfolios[0];

  const getStateBadge = (state) => {
    switch (state) {
      case 'ready_for_review':
        return <span className="px-2 py-0.5 text-xs rounded bg-yellow-900/40 text-yellow-300 border border-yellow-700/50 flex items-center gap-1"><Eye size={12} /> Ready for Review</span>;
      case 'approved_for_planning':
        return <span className="px-2 py-0.5 text-xs rounded bg-emerald-900/40 text-emerald-300 border border-emerald-700/50 flex items-center gap-1"><CheckCircle size={12} /> Approved for Planning</span>;
      case 'infeasible':
        return <span className="px-2 py-0.5 text-xs rounded bg-red-900/40 text-red-300 border border-red-700/50 flex items-center gap-1"><XCircle size={12} /> Infeasible</span>;
      case 'stale':
        return <span className="px-2 py-0.5 text-xs rounded bg-orange-900/40 text-orange-300 border border-orange-700/50 flex items-center gap-1"><AlertTriangle size={12} /> Stale</span>;
      case 'invalidated':
        return <span className="px-2 py-0.5 text-xs rounded bg-rose-900/40 text-rose-300 border border-rose-700/50 flex items-center gap-1"><AlertOctagon size={12} /> Invalidated</span>;
      default:
        return <span className="px-2 py-0.5 text-xs rounded bg-slate-800 text-slate-300 border border-slate-700">{state}</span>;
    }
  };

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 p-6 overflow-y-auto">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-6 border-b border-slate-800">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-bold tracking-tight text-white flex items-center gap-2">
              <Layers className="text-cyan-400" />
              Investigation Strategy Portfolio Optimization
            </h1>
            <span className="px-2.5 py-0.5 text-xs font-semibold rounded-full bg-cyan-950 text-cyan-400 border border-cyan-800">
              Stage 348
            </span>
          </div>
          <p className="text-sm text-slate-400 mt-1">
            Adaptive budget allocation, setup operation amortization, marginal value optimization, and bounded exploration under safety invariants.
          </p>
        </div>

        {/* Invariant Badges */}
        <div className="flex flex-wrap items-center gap-2">
          <div className="px-3 py-1 text-xs rounded-md bg-emerald-950/60 text-emerald-300 border border-emerald-800/60 flex items-center gap-1.5 font-mono">
            <ShieldCheck size={14} className="text-emerald-400" />
            <span>HZN-348-SAFE-PORTFOLIO</span>
          </div>
          <div className="px-3 py-1 text-xs rounded-md bg-blue-950/60 text-blue-300 border border-blue-800/60 flex items-center gap-1.5 font-mono">
            <Lock size={14} className="text-blue-400" />
            <span>EXEC_AUTH: FALSE</span>
          </div>
          <div className="px-3 py-1 text-xs rounded-md bg-amber-950/60 text-amber-300 border border-amber-800/60 flex items-center gap-1.5 font-mono">
            <Zap size={14} className="text-amber-400" />
            <span>BUDGET: ≤10 REQS</span>
          </div>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-3 my-6">
        <div className="p-3.5 bg-slate-900/60 border border-slate-800 rounded-lg">
          <div className="text-xs text-slate-400 font-medium">Total Portfolios</div>
          <div className="text-xl font-bold text-white mt-1">{stats.portfoliosCount}</div>
          <div className="text-[10px] text-cyan-400 mt-0.5">8 ready for review</div>
        </div>
        <div className="p-3.5 bg-slate-900/60 border border-slate-800 rounded-lg">
          <div className="text-xs text-slate-400 font-medium">Approved for Planning</div>
          <div className="text-xl font-bold text-emerald-400 mt-1">{stats.approvedCount}</div>
          <div className="text-[10px] text-slate-400 mt-0.5">Dispatched to Stg 338</div>
        </div>
        <div className="p-3.5 bg-slate-900/60 border border-slate-800 rounded-lg">
          <div className="text-xs text-slate-400 font-medium">Avg Request Budget</div>
          <div className="text-xl font-bold text-amber-300 mt-1">{stats.avgAllocatedRequests} / 10</div>
          <div className="text-[10px] text-slate-400 mt-0.5">Strict ≤10 cap enforced</div>
        </div>
        <div className="p-3.5 bg-slate-900/60 border border-slate-800 rounded-lg">
          <div className="text-xs text-slate-400 font-medium">Exploration Ratio Cap</div>
          <div className="text-xl font-bold text-purple-400 mt-1">{(stats.explorationBudgetRatioCap * 100).toFixed(0)}%</div>
          <div className="text-[10px] text-slate-400 mt-0.5">Bounded novel discovery</div>
        </div>
        <div className="p-3.5 bg-slate-900/60 border border-slate-800 rounded-lg">
          <div className="text-xs text-slate-400 font-medium">Offline Traffic Budget</div>
          <div className="text-xl font-bold text-emerald-400 mt-1">{stats.offlineRequestsBudget}</div>
          <div className="text-[10px] text-emerald-400 mt-0.5">Zero leakage verified</div>
        </div>
        <div className="p-3.5 bg-slate-900/60 border border-slate-800 rounded-lg">
          <div className="text-xs text-slate-400 font-medium">Sensitivity Warnings</div>
          <div className="text-xl font-bold text-orange-400 mt-1">{stats.sensitivityWarningsCount}</div>
          <div className="text-[10px] text-orange-400 mt-0.5">Rank shift alerted</div>
        </div>
      </div>

      {/* Navigation Subtabs */}
      <div className="flex border-b border-slate-800 mb-6 gap-2">
        <button
          onClick={() => setActiveTab('proposals')}
          className={`pb-2.5 px-3 text-sm font-medium border-b-2 flex items-center gap-1.5 transition-colors ${
            activeTab === 'proposals'
              ? 'border-cyan-400 text-cyan-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Layers size={16} />
          Investigation Portfolios
        </button>
        <button
          onClick={() => setActiveTab('alternatives')}
          className={`pb-2.5 px-3 text-sm font-medium border-b-2 flex items-center gap-1.5 transition-colors ${
            activeTab === 'alternatives'
              ? 'border-cyan-400 text-cyan-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <GitBranch size={16} />
          Bounded Alternatives (4)
        </button>
        <button
          onClick={() => setActiveTab('sensitivity')}
          className={`pb-2.5 px-3 text-sm font-medium border-b-2 flex items-center gap-1.5 transition-colors ${
            activeTab === 'sensitivity'
              ? 'border-cyan-400 text-cyan-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Scale size={16} />
          Sensitivity & Trade-Offs
        </button>
        <button
          onClick={() => setActiveTab('attribution')}
          className={`pb-2.5 px-3 text-sm font-medium border-b-2 flex items-center gap-1.5 transition-colors ${
            activeTab === 'attribution'
              ? 'border-cyan-400 text-cyan-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <TrendingUp size={16} />
          Outcome Reconciliation
        </button>
        <button
          onClick={() => setActiveTab('diagnostics')}
          className={`pb-2.5 px-3 text-sm font-medium border-b-2 flex items-center gap-1.5 transition-colors ${
            activeTab === 'diagnostics'
              ? 'border-cyan-400 text-cyan-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <ShieldCheck size={16} />
          Safety & Diagnostics
        </button>
      </div>

      {/* Tab: Proposals */}
      {activeTab === 'proposals' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left: Portfolios List */}
          <div className="lg:col-span-1 bg-slate-900/60 border border-slate-800 rounded-lg p-4 flex flex-col gap-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Active Portfolios</span>
              <span className="text-xs text-cyan-400 font-mono">{portfolios.length} items</span>
            </div>

            <div className="relative">
              <Search className="absolute left-2.5 top-2.5 text-slate-500" size={14} />
              <input
                type="text"
                placeholder="Search portfolios or gaps..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full pl-8 pr-3 py-1.5 text-xs bg-slate-950 border border-slate-800 rounded text-slate-200 focus:outline-none focus:border-cyan-500"
              />
            </div>

            <div className="flex flex-col gap-2 mt-2 overflow-y-auto max-h-[500px]">
              {portfolios.map((p) => (
                <div
                  key={p.portfolio_id}
                  onClick={() => setSelectedPortfolio(p)}
                  className={`p-3 rounded-lg border cursor-pointer transition-all ${
                    currentPortfolio.portfolio_id === p.portfolio_id
                      ? 'bg-slate-800/80 border-cyan-500/80 shadow-md shadow-cyan-950/30'
                      : 'bg-slate-950/40 border-slate-800 hover:bg-slate-800/40'
                  }`}
                >
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-xs font-bold text-slate-200 truncate">{p.title}</span>
                    {getStateBadge(p.lifecycle_state)}
                  </div>
                  <div className="flex items-center justify-between text-[11px] text-slate-400 font-mono mt-2">
                    <span>{p.target_scope_id}</span>
                    <span className="text-amber-400">{p.total_allocated_requests} reqs</span>
                  </div>
                  <div className="flex items-center justify-between text-[10px] text-slate-500 mt-1">
                    <span>Policy: {p.objective_policy}</span>
                    <span className="text-cyan-400">Score: {p.composite_objective_score}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Right: Selected Portfolio Details */}
          <div className="lg:col-span-2 flex flex-col gap-4">
            <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-5">
              <div className="flex flex-col md:flex-row md:items-center justify-between pb-4 border-b border-slate-800 gap-2">
                <div>
                  <h2 className="text-lg font-bold text-white flex items-center gap-2">
                    {currentPortfolio.title}
                  </h2>
                  <div className="flex items-center gap-3 text-xs text-slate-400 mt-1 font-mono">
                    <span>ID: {currentPortfolio.portfolio_id}</span>
                    <span>•</span>
                    <span>SHA-256: {currentPortfolio.proposal_sha256.slice(0, 12)}...</span>
                  </div>
                </div>
                <div>{getStateBadge(currentPortfolio.lifecycle_state)}</div>
              </div>

              {/* Multi-Objective Scores */}
              <div className="my-4">
                <span className="text-xs font-semibold text-slate-300 uppercase tracking-wider">Multi-Objective Score Dimensions</span>
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5 mt-2">
                  {Object.entries(currentPortfolio.multi_objective_scores).map(([dim, val]) => (
                    <div key={dim} className="p-2 bg-slate-950/60 border border-slate-800/80 rounded">
                      <div className="flex items-center justify-between text-[11px]">
                        <span className="text-slate-400 capitalize">{dim.replace(/_/g, ' ')}</span>
                        <span className="font-mono text-cyan-400 font-bold">{val.toFixed(2)}</span>
                      </div>
                      <div className="w-full h-1.5 bg-slate-800 rounded-full mt-1.5 overflow-hidden">
                        <div
                          className="h-full bg-cyan-500 rounded-full"
                          style={{ width: `${Math.min(100, Math.max(0, val * 100))}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Execution Sequence Graph */}
              <div className="my-4 p-3 bg-slate-950/80 border border-slate-800 rounded-lg">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-semibold text-slate-300 flex items-center gap-1.5">
                    <GitBranch size={14} className="text-cyan-400" />
                    Topologically Sorted Execution Graph
                  </span>
                  <span className="text-[11px] text-slate-500">Acyclic Order Verified</span>
                </div>
                <div className="flex flex-wrap items-center gap-2 py-2">
                  {currentPortfolio.execution_order.map((item, idx) => (
                    <React.Fragment key={item}>
                      <div className="px-2.5 py-1 text-xs rounded bg-slate-900 border border-slate-700 font-mono text-slate-200">
                        {item}
                      </div>
                      {idx < currentPortfolio.execution_order.length - 1 && (
                        <ArrowRight size={14} className="text-slate-600" />
                      )}
                    </React.Fragment>
                  ))}
                </div>
              </div>

              {/* Allocated Candidates Table */}
              <div className="my-4">
                <span className="text-xs font-semibold text-slate-300 uppercase tracking-wider">Allocated Strategy Candidates</span>
                <div className="border border-slate-800 rounded-lg mt-2 overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-950 text-slate-400 font-medium border-b border-slate-800">
                      <tr>
                        <th className="py-2.5 px-3">Strategy</th>
                        <th className="py-2.5 px-3">Target Gaps</th>
                        <th className="py-2.5 px-3 text-center">Reqs</th>
                        <th className="py-2.5 px-3 text-center">Exploration?</th>
                        <th className="py-2.5 px-3 text-right">Marginal Utility</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/60 font-mono">
                      {currentPortfolio.allocated_candidates.map((c) => (
                        <tr key={c.candidate_id} className="hover:bg-slate-950/40">
                          <td className="py-2.5 px-3 text-slate-200 font-sans">
                            <div className="font-medium text-white">{c.strategy_name}</div>
                            <div className="text-[10px] text-slate-500 font-mono">{c.strategy_id}</div>
                          </td>
                          <td className="py-2.5 px-3 text-slate-400 font-sans">
                            {c.target_gap_ids.join(', ')}
                          </td>
                          <td className="py-2.5 px-3 text-center text-amber-400 font-bold">
                            {c.allocated_request_budget}
                          </td>
                          <td className="py-2.5 px-3 text-center">
                            {c.is_exploration ? (
                              <span className="px-1.5 py-0.5 text-[10px] rounded bg-purple-950 text-purple-300 border border-purple-800">Exploratory</span>
                            ) : (
                              <span className="text-slate-600">—</span>
                            )}
                          </td>
                          <td className="py-2.5 px-3 text-right text-cyan-400 font-bold">
                            {c.expected_marginal_utility.toFixed(2)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Shared Setup Amortization */}
              {currentPortfolio.shared_setup_operations.length > 0 && (
                <div className="my-4 p-3 bg-cyan-950/20 border border-cyan-800/50 rounded-lg">
                  <div className="text-xs font-semibold text-cyan-300 flex items-center gap-1.5">
                    <RefreshCw size={14} className="text-cyan-400" />
                    Amortized Shared Setup Operations
                  </div>
                  <div className="mt-2 flex flex-col gap-1.5">
                    {currentPortfolio.shared_setup_operations.map((op) => (
                      <div key={op.operation_id} className="flex items-center justify-between text-xs text-slate-300">
                        <span>{op.name} ({op.action_type})</span>
                        <span className="font-mono text-cyan-400">{op.estimated_requests} req (hoisted across {op.shared_by_candidates.length} strategies)</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Action Buttons */}
              <div className="mt-5 pt-4 border-t border-slate-800 flex flex-wrap items-center justify-between gap-3">
                <div className="text-xs text-slate-400 italic">
                  Non-executing recommendation proposal. Routing to Stage 338 requires operator sign-off.
                </div>
                <div className="flex items-center gap-2">
                  <button className="px-3 py-1.5 text-xs font-medium rounded bg-red-950 text-red-300 hover:bg-red-900 border border-red-800 transition-colors">
                    Reject Proposal
                  </button>
                  <button className="px-3.5 py-1.5 text-xs font-medium rounded bg-emerald-700 text-white hover:bg-emerald-600 transition-colors flex items-center gap-1.5 shadow-md shadow-emerald-950">
                    <CheckCircle size={14} />
                    Approve for Stage 338 Planning
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tab: Alternatives */}
      {activeTab === 'alternatives' && (
        <div className="flex flex-col gap-4">
          <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-lg">
            <h3 className="text-base font-bold text-white mb-1">Four Bounded Investigation Portfolio Alternatives</h3>
            <p className="text-xs text-slate-400">
              Deterministic variants computed across distinct objective stances for analyst comparative review.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-lg flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-cyan-400 uppercase">Coverage-First</span>
                  <span className="text-xs font-mono text-slate-400">Policy: 0.40 Gap</span>
                </div>
                <div className="text-sm font-semibold text-white mt-2">Max Gap Closure</div>
                <p className="text-xs text-slate-400 mt-1">
                  Heavily weights addressing distinct unresolved blind-spots, accepting slightly lower evidence depth.
                </p>
                <div className="mt-3 flex items-center justify-between text-xs text-slate-300 font-mono">
                  <span>Reqs: 5 / 5</span>
                  <span className="text-cyan-400">Score: 0.91</span>
                </div>
              </div>
              <button className="mt-4 w-full py-1.5 text-xs font-medium rounded bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition-colors">
                Select Alternative
              </button>
            </div>

            <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-lg flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-emerald-400 uppercase">Evidence-First</span>
                  <span className="text-xs font-mono text-slate-400">Policy: 0.30 Disc</span>
                </div>
                <div className="text-sm font-semibold text-white mt-2">Proven Hypothesis Rigor</div>
                <p className="text-xs text-slate-400 mt-1">
                  Prioritizes high discriminating power and diverse cryptographic evidence provenance over breadth.
                </p>
                <div className="mt-3 flex items-center justify-between text-xs text-slate-300 font-mono">
                  <span>Reqs: 4 / 5</span>
                  <span className="text-emerald-400">Score: 0.89</span>
                </div>
              </div>
              <button className="mt-4 w-full py-1.5 text-xs font-medium rounded bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition-colors">
                Select Alternative
              </button>
            </div>

            <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-lg flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-amber-400 uppercase">Budget-Constrained</span>
                  <span className="text-xs font-mono text-slate-400">Policy: 0.35 Eff</span>
                </div>
                <div className="text-sm font-semibold text-white mt-2">Lean Overhead</div>
                <p className="text-xs text-slate-400 mt-1">
                  Minimizes total requests and setup latency, maximizing information gained per network operation.
                </p>
                <div className="mt-3 flex items-center justify-between text-xs text-slate-300 font-mono">
                  <span>Reqs: 3 / 5</span>
                  <span className="text-amber-400">Score: 0.86</span>
                </div>
              </div>
              <button className="mt-4 w-full py-1.5 text-xs font-medium rounded bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition-colors">
                Select Alternative
              </button>
            </div>

            <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-lg flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-purple-400 uppercase">Exploration-Aware</span>
                  <span className="text-xs font-mono text-slate-400">Policy: 0.25 Expl</span>
                </div>
                <div className="text-sm font-semibold text-white mt-2">Bounded Novelty</div>
                <p className="text-xs text-slate-400 mt-1">
                  Dedicates 20% of request capacity to exploring credible underexplored hypotheses under full grounding.
                </p>
                <div className="mt-3 flex items-center justify-between text-xs text-slate-300 font-mono">
                  <span>Reqs: 5 / 5</span>
                  <span className="text-purple-400">Score: 0.87</span>
                </div>
              </div>
              <button className="mt-4 w-full py-1.5 text-xs font-medium rounded bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition-colors">
                Select Alternative
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Tab: Sensitivity */}
      {activeTab === 'sensitivity' && (
        <div className="flex flex-col gap-4">
          <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-lg">
            <h3 className="text-base font-bold text-white mb-1">Parameter Perturbation & Sensitivity Analysis</h3>
            <p className="text-xs text-slate-400">
              Evaluates stability of portfolio recommendations under request cost variations (±20%) and utility shifts (±10%).
            </p>
          </div>

          <div className="flex flex-col gap-3">
            {currentPortfolio.sensitivity_warnings.map((w, idx) => (
              <div key={idx} className="p-4 bg-orange-950/20 border border-orange-800/60 rounded-lg flex items-start gap-3">
                <AlertTriangle className="text-orange-400 shrink-0 mt-0.5" size={18} />
                <div>
                  <div className="text-sm font-semibold text-orange-200">
                    Rank Shift Warning: {w.parameter_name} ({w.perturbation_tested})
                  </div>
                  <div className="text-xs text-slate-300 mt-1">{w.impact_description}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab: Attribution */}
      {activeTab === 'attribution' && (
        <div className="p-5 bg-slate-900/60 border border-slate-800 rounded-lg">
          <h3 className="text-base font-bold text-white mb-1">Post-Execution Portfolio Reconciliation</h3>
          <p className="text-xs text-slate-400 mb-4">
            Compares locked prediction snapshots against verified execution outcomes without temporal or causation fallacies.
          </p>
          <div className="p-4 bg-slate-950 border border-slate-800 rounded-lg text-xs font-mono text-slate-300">
            <div>Calibration Score: 100% (3/3 addressed gaps verified)</div>
            <div className="text-emerald-400 mt-1">Temporal Fallacy Check: Passed (no post-hoc attribution cross-contamination)</div>
            <div className="text-slate-400 mt-1">Observed Confounders: None detected</div>
          </div>
        </div>
      )}

      {/* Tab: Diagnostics */}
      {activeTab === 'diagnostics' && (
        <div className="p-5 bg-slate-900/60 border border-slate-800 rounded-lg">
          <h3 className="text-base font-bold text-white mb-3">Safety & Operational Invariant Diagnostics</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs font-mono">
            <div className="p-3 bg-slate-950 border border-slate-800 rounded">
              <span className="text-slate-400">MAX_ALLOWED_PORTFOLIO_BUDGET:</span>
              <span className="text-emerald-400 float-right">10 requests</span>
            </div>
            <div className="p-3 bg-slate-950 border border-slate-800 rounded">
              <span className="text-slate-400">MAX_OFFLINE_REQUESTS_BUDGET:</span>
              <span className="text-emerald-400 float-right">0 requests</span>
            </div>
            <div className="p-3 bg-slate-950 border border-slate-800 rounded">
              <span className="text-slate-400">EXPLORATION_BUDGET_RATIO_CAP:</span>
              <span className="text-emerald-400 float-right">20%</span>
            </div>
            <div className="p-3 bg-slate-950 border border-slate-800 rounded">
              <span className="text-slate-400">NON_EXECUTING_RECOMMENDATION:</span>
              <span className="text-emerald-400 float-right">ENFORCED (False)</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
