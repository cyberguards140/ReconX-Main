/**
 * Horizon Stage 395 — Attack-Path Prioritization, Risk Intelligence & Remediation Optimization Cockpit.
 *
 * Safety Invariant: HZN-395-NO-ACTIVE-REMEDIATION-OR-MUTATION
 * Strict Sandbox: max_offline_requests_budget = 0
 */

import React, { useState, useEffect } from 'react';
import {
  getPrioritizationStatus,
  getPrioritizationOverview,
  listAssessments,
  getAssetCentrality,
  getSharedWeaknesses,
  getRemediations,
  getRemediationPortfolios,
  createWhatIfScenario,
  getReviewQueue,
  recordReviewDecision,
} from '../api/attackPathPrioritization';

const VIEW_OPTIONS = [
  { value: 'ALL', label: 'All Assessed Paths' },
  { value: 'HIGHEST_EVIDENCE_SUPPORTED_RISK', label: 'Highest Evidence-Supported Risk' },
  { value: 'HIGHEST_POTENTIAL_IMPACT', label: 'Highest Potential Impact' },
  { value: 'HIGHEST_EXPOSURE', label: 'Highest Perimeter Exposure' },
  { value: 'MOST_INCOMPLETE_PATHS', label: 'Most Incomplete Paths' },
  { value: 'PATHS_REQUIRING_EVIDENCE_COLLECTION', label: 'Evidence Collection Needed' },
  { value: 'PATHS_AFFECTED_BY_STALE_OBSERVATIONS', label: 'Stale Observations (>30d)' },
  { value: 'PATHS_WITH_LARGEST_UNCERTAINTY', label: 'Largest Uncertainty' },
  { value: 'PATHS_WITH_SIGNIFICANT_REMEDIATION_OPPORTUNITIES', label: 'High Remediation Opportunity' },
];

export default function AttackPathPrioritizationCockpit() {
  const [activeTab, setActiveTab] = useState('paths');
  const [loading, setLoading] = useState(true);
  const [overview, setOverview] = useState(null);
  const [assessments, setAssessments] = useState([]);
  const [selectedView, setSelectedView] = useState('ALL');
  const [centralities, setCentralities] = useState([]);
  const [weaknesses, setWeaknesses] = useState([]);
  const [remediations, setRemediations] = useState([]);
  const [portfolios, setPortfolios] = useState([]);
  const [queueItems, setQueueItems] = useState([]);
  const [selectedAssessment, setSelectedAssessment] = useState(null);

  // What-If Form state
  const [scenarioTitle, setScenarioTitle] = useState('Hypothetical Edge Gateway Hardening');
  const [simTargetNode, setSimTargetNode] = useState('FIND-SQLI-001');
  const [simChangeType, setSimChangeType] = useState('SIMULATED_PATCH');
  const [simulationResult, setSimulationResult] = useState(null);
  const [simulating, setSimulating] = useState(false);

  // Decision Modal state
  const [reviewModalItem, setReviewModalItem] = useState(null);
  const [decisionType, setDecisionType] = useState('MARK_FOR_REVIEW');
  const [decisionRationale, setDecisionRationale] = useState('Prioritize for sprint planning');

  useEffect(() => {
    loadData();
  }, [selectedView]);

  async function loadData() {
    setLoading(true);
    try {
      const [ovData, assessData, centData, weakData, remData, portData, qData] = await Promise.all([
        getPrioritizationOverview(),
        listAssessments(selectedView !== 'ALL' ? { view_type: selectedView } : {}),
        getAssetCentrality(),
        getSharedWeaknesses(),
        getRemediations(),
        getRemediationPortfolios(),
        getReviewQueue(),
      ]);
      setOverview(ovData);
      setAssessments(assessData || []);
      setCentralities(centData || []);
      setWeaknesses(weakData || []);
      setRemediations(remData || []);
      setPortfolios(portData || []);
      setQueueItems(qData || []);
      if (assessData && assessData.length > 0 && !selectedAssessment) {
        setSelectedAssessment(assessData[0]);
      }
    } catch (err) {
      console.error('Error loading prioritization data:', err);
    } finally {
      setLoading(false);
    }
  }

  async function handleRunSimulation() {
    setSimulating(true);
    try {
      const payload = {
        title: scenarioTitle,
        changes: [
          {
            change_type: simChangeType,
            target_node_id: simTargetNode,
            description: `Simulate ${simChangeType} on ${simTargetNode}`,
          },
        ],
      };
      const res = await createWhatIfScenario(payload);
      setSimulationResult(res);
    } catch (err) {
      console.error('Simulation error:', err);
    } finally {
      setSimulating(false);
    }
  }

  async function handleRecordDecision() {
    if (!reviewModalItem) return;
    try {
      await recordReviewDecision({
        queue_item_id: reviewModalItem.queue_item_id,
        decision: decisionType,
        reviewer_id: 'operator',
        rationale: decisionRationale,
      });
      setReviewModalItem(null);
      // Reload queue
      const updatedQueue = await getReviewQueue();
      setQueueItems(updatedQueue);
    } catch (err) {
      console.error('Error recording decision:', err);
    }
  }

  function getPriorityBadge(priority) {
    switch (priority) {
      case 'CRITICAL_REVIEW_PRIORITY':
        return <span className="px-2 py-0.5 rounded text-xs font-bold bg-red-900/60 text-red-200 border border-red-700">CRITICAL</span>;
      case 'HIGH_REVIEW_PRIORITY':
        return <span className="px-2 py-0.5 rounded text-xs font-bold bg-amber-900/60 text-amber-200 border border-amber-700">HIGH</span>;
      case 'MEDIUM_REVIEW_PRIORITY':
        return <span className="px-2 py-0.5 rounded text-xs font-bold bg-blue-900/60 text-blue-200 border border-blue-700">MEDIUM</span>;
      case 'INSUFFICIENT_EVIDENCE':
        return <span className="px-2 py-0.5 rounded text-xs font-bold bg-purple-900/60 text-purple-200 border border-purple-700">NEED EVIDENCE</span>;
      case 'BLOCKED_BY_UNCERTAINTY':
        return <span className="px-2 py-0.5 rounded text-xs font-bold bg-orange-900/60 text-orange-200 border border-orange-700">UNCERTAIN</span>;
      case 'NOT_CURRENTLY_ACTIONABLE':
        return <span className="px-2 py-0.5 rounded text-xs font-bold bg-gray-800 text-gray-400 border border-gray-700">NOT ACTIONABLE</span>;
      default:
        return <span className="px-2 py-0.5 rounded text-xs font-medium bg-gray-800 text-gray-300">LOW</span>;
    }
  }

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 p-6 space-y-6 overflow-y-auto">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between border-b border-slate-800 pb-4 gap-4">
        <div>
          <div className="flex items-center space-x-3">
            <h1 className="text-2xl font-bold tracking-tight text-white flex items-center">
              <span className="text-indigo-400 mr-2">◈</span>
              Attack-Path Prioritization & Remediation Optimization
            </h1>
            <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-950 text-emerald-400 border border-emerald-800">
              OPERATIONAL
            </span>
          </div>
          <p className="text-sm text-slate-400 mt-1">
            Stage 395 (HZN-395) • Deterministic multi-dimensional risk intelligence, choke points & non-executing what-if simulation.
          </p>
        </div>

        <div className="flex items-center space-x-2 text-xs">
          <span className="px-2 py-1 rounded bg-slate-900 border border-slate-700 text-slate-300">
            Safety: <strong className="text-amber-400">HZN-395-NO-ACTIVE-REMEDIATION-OR-MUTATION</strong>
          </span>
          <span className="px-2 py-1 rounded bg-slate-900 border border-slate-700 text-slate-300">
            Budget: <strong className="text-emerald-400">offline_budget=0</strong>
          </span>
        </div>
      </div>

      {/* KPI Overview Cards */}
      {overview && (
        <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
          <div className="bg-slate-900/80 border border-slate-800 p-4 rounded-xl">
            <div className="text-xs font-medium text-slate-400 uppercase tracking-wider">Assessed Paths</div>
            <div className="text-2xl font-bold text-white mt-1">{overview.total_assessed_paths}</div>
            <div className="text-xs text-indigo-400 mt-1 font-mono">
              {overview.paths_by_priority?.CRITICAL_REVIEW_PRIORITY || 0} Critical • {overview.paths_by_priority?.HIGH_REVIEW_PRIORITY || 0} High
            </div>
          </div>

          <div className="bg-slate-900/80 border border-slate-800 p-4 rounded-xl">
            <div className="text-xs font-medium text-slate-400 uppercase tracking-wider">Aggregate Risk Index</div>
            <div className="text-2xl font-bold text-amber-400 mt-1">{overview.average_aggregate_risk?.toFixed(1)}<span className="text-xs text-slate-500 font-normal"> / 100</span></div>
            <div className="text-xs text-slate-400 mt-1">Peak: <strong className="text-red-400">{overview.highest_aggregate_risk?.toFixed(1)}</strong></div>
          </div>

          <div className="bg-slate-900/80 border border-slate-800 p-4 rounded-xl">
            <div className="text-xs font-medium text-slate-400 uppercase tracking-wider">Defensive Remediations</div>
            <div className="text-2xl font-bold text-emerald-400 mt-1">{overview.total_remediations_available}</div>
            <div className="text-xs text-slate-400 mt-1">Non-Executing Advisory</div>
          </div>

          <div className="bg-slate-900/80 border border-slate-800 p-4 rounded-xl">
            <div className="text-xs font-medium text-slate-400 uppercase tracking-wider">Shared Weaknesses</div>
            <div className="text-2xl font-bold text-purple-400 mt-1">{overview.shared_weaknesses_count}</div>
            <div className="text-xs text-slate-400 mt-1">Systemic Hotspots</div>
          </div>

          <div className="bg-slate-900/80 border border-slate-800 p-4 rounded-xl">
            <div className="text-xs font-medium text-slate-400 uppercase tracking-wider">Review Queue</div>
            <div className="text-2xl font-bold text-cyan-400 mt-1">{overview.pending_queue_items_count}</div>
            <div className="text-xs text-slate-400 mt-1">Pending Human Review</div>
          </div>
        </div>
      )}

      {/* Workspace Tabs */}
      <div className="flex border-b border-slate-800 space-x-6 text-sm font-medium">
        {[
          { id: 'paths', label: 'Prioritized Paths' },
          { id: 'centrality', label: 'Asset Centrality & Choke Points' },
          { id: 'weaknesses', label: 'Shared Weaknesses' },
          { id: 'remediations', label: 'Defensive Remediations' },
          { id: 'whatif', label: 'What-If Simulation' },
          { id: 'queue', label: `Review Queue (${queueItems.length})` },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`pb-3 px-1 border-b-2 transition-colors ${
              activeTab === tab.id
                ? 'border-indigo-500 text-indigo-400 font-semibold'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* TAB 1: PRIORITIZED PATHS */}
      {activeTab === 'paths' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-2">
                <label className="text-xs text-slate-400">View Lens:</label>
                <select
                  value={selectedView}
                  onChange={(e) => setSelectedView(e.target.value)}
                  className="bg-slate-900 border border-slate-700 text-xs rounded px-2.5 py-1 text-slate-200 focus:outline-none focus:border-indigo-500"
                >
                  {VIEW_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>{opt.label}</option>
                  ))}
                </select>
              </div>
              <span className="text-xs text-slate-400">{assessments.length} assessment(s)</span>
            </div>

            <div className="bg-slate-900/60 border border-slate-800 rounded-xl overflow-hidden">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
                  <tr>
                    <th className="py-3 px-4">Path ID</th>
                    <th className="py-3 px-4">Target Asset</th>
                    <th className="py-3 px-4">Priority</th>
                    <th className="py-3 px-4 text-right">Risk Index</th>
                    <th className="py-3 px-4 text-center">Ev. Qual</th>
                    <th className="py-3 px-4 text-center">Uncertainty</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 font-mono">
                  {assessments.map((a) => (
                    <tr
                      key={a.assessment_id}
                      onClick={() => setSelectedAssessment(a)}
                      className={`cursor-pointer hover:bg-slate-800/40 transition-colors ${
                        selectedAssessment?.assessment_id === a.assessment_id ? 'bg-indigo-950/40 border-l-2 border-indigo-500' : ''
                      }`}
                    >
                      <td className="py-3 px-4 text-indigo-400 font-semibold">{a.path_id}</td>
                      <td className="py-3 px-4 text-slate-300">{a.target_asset_id}</td>
                      <td className="py-3 px-4">{getPriorityBadge(a.priority_classification)}</td>
                      <td className="py-3 px-4 text-right font-bold text-amber-400">
                        {a.risk_dimensions.aggregate_risk_index.toFixed(1)}
                      </td>
                      <td className="py-3 px-4 text-center text-slate-300">
                        {(a.risk_dimensions.evidence_quality_score * 100).toFixed(0)}%
                      </td>
                      <td className="py-3 px-4 text-center text-slate-400">
                        {(a.risk_dimensions.uncertainty_score * 100).toFixed(0)}%
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Assessment Detail Drawer */}
          <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-5 space-y-4">
            {selectedAssessment ? (
              <>
                <div className="border-b border-slate-800 pb-3">
                  <div className="text-xs text-indigo-400 font-mono">{selectedAssessment.assessment_id}</div>
                  <h3 className="text-base font-bold text-white mt-1">
                    Path: {selectedAssessment.path_id}
                  </h3>
                  <div className="flex items-center space-x-2 mt-2">
                    {getPriorityBadge(selectedAssessment.priority_classification)}
                    <span className="text-xs text-slate-400">
                      Target: <strong className="text-slate-200">{selectedAssessment.target_asset_id}</strong>
                    </span>
                  </div>
                </div>

                {/* 7-Dimensional Risk Radar / Breakdown */}
                <div className="space-y-2 text-xs">
                  <div className="font-semibold text-slate-300 uppercase tracking-wider">Independent Risk Dimensions</div>
                  {[
                    { label: 'Technical Severity', val: selectedAssessment.risk_dimensions.technical_severity_score, col: 'bg-red-500' },
                    { label: 'Perimeter Exposure', val: selectedAssessment.risk_dimensions.exposure_score, col: 'bg-orange-500' },
                    { label: 'Path Feasibility', val: selectedAssessment.risk_dimensions.path_feasibility_score, col: 'bg-amber-500' },
                    { label: 'Evidence Quality', val: selectedAssessment.risk_dimensions.evidence_quality_score, col: 'bg-emerald-500' },
                    { label: 'Asset Criticality', val: selectedAssessment.risk_dimensions.asset_criticality_score, col: 'bg-purple-500' },
                    { label: 'Potential Impact', val: selectedAssessment.risk_dimensions.potential_impact_score, col: 'bg-pink-500' },
                    { label: 'Uncertainty Penalty', val: selectedAssessment.risk_dimensions.uncertainty_score, col: 'bg-slate-500' },
                  ].map((dim) => (
                    <div key={dim.label} className="space-y-1">
                      <div className="flex justify-between text-slate-400">
                        <span>{dim.label}</span>
                        <span className="font-mono text-slate-200">{(dim.val * 100).toFixed(0)}%</span>
                      </div>
                      <div className="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden">
                        <div className={`h-full ${dim.col}`} style={{ width: `${dim.val * 100}%` }}></div>
                      </div>
                    </div>
                  ))}
                </div>

                {/* Classification Rationale */}
                <div className="bg-slate-950 p-3 rounded-lg border border-slate-800 text-xs space-y-2">
                  <div className="font-semibold text-indigo-400">Decision Rule Rationale</div>
                  <p className="text-slate-300">{selectedAssessment.explanation.classification_rationale}</p>
                </div>

                {/* Contributing vs Mitigating */}
                <div className="text-xs space-y-2">
                  {selectedAssessment.explanation.factors_increasing_concern.length > 0 && (
                    <div>
                      <span className="text-red-400 font-medium">Concern Factors:</span>
                      <ul className="list-disc list-inside text-slate-300 mt-1 space-y-0.5">
                        {selectedAssessment.explanation.factors_increasing_concern.map((f, i) => (
                          <li key={i}>{f}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {selectedAssessment.explanation.unverified_assumptions.length > 0 && (
                    <div>
                      <span className="text-amber-400 font-medium">Unverified Assumptions:</span>
                      <ul className="list-disc list-inside text-slate-400 mt-1 space-y-0.5">
                        {selectedAssessment.explanation.unverified_assumptions.map((f, i) => (
                          <li key={i}>{f}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              </>
            ) : (
              <div className="text-xs text-slate-500 py-12 text-center">Select an attack path to inspect multi-dimensional risk</div>
            )}
          </div>
        </div>
      )}

      {/* TAB 2: ASSET EXPOSURE CENTRALITY */}
      {activeTab === 'centrality' && (
        <div className="space-y-4">
          <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl text-xs text-slate-400 space-y-1">
            <span className="text-indigo-400 font-semibold">Graph Metric Interpretation:</span> Betweenness centrality reflects the proportion of attack paths utilizing the asset as an intermediate hop. High centrality identifies choke points where defensive interventions sever multiple trajectories.
          </div>

          <div className="bg-slate-900/60 border border-slate-800 rounded-xl overflow-hidden">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-900 text-slate-400 border-b border-slate-800 font-medium">
                <tr>
                  <th className="py-3 px-4">Node ID / Name</th>
                  <th className="py-3 px-4">Type</th>
                  <th className="py-3 px-4">Criticality</th>
                  <th className="py-3 px-4 text-center">Path Involv.</th>
                  <th className="py-3 px-4 text-center">Betweenness</th>
                  <th className="py-3 px-4 text-center">Reachability (3 hops)</th>
                  <th className="py-3 px-4 text-center">Choke Point</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-mono">
                {centralities.map((c) => (
                  <tr key={c.node_id} className="hover:bg-slate-800/40">
                    <td className="py-3 px-4 font-semibold text-slate-200">
                      <div>{c.node_name}</div>
                      <div className="text-[10px] text-slate-500 font-normal">{c.node_id}</div>
                    </td>
                    <td className="py-3 px-4 text-indigo-400">{c.node_type}</td>
                    <td className="py-3 px-4 text-amber-300">{c.criticality}</td>
                    <td className="py-3 px-4 text-center font-bold text-white">{c.path_involvement_count}</td>
                    <td className="py-3 px-4 text-center text-cyan-400 font-bold">{c.betweenness_centrality.toFixed(3)}</td>
                    <td className="py-3 px-4 text-center text-slate-300">{c.reachability_score} node(s)</td>
                    <td className="py-3 px-4 text-center">
                      {c.is_choke_point ? (
                        <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-red-950 text-red-300 border border-red-700">CHOKE POINT</span>
                      ) : (
                        <span className="text-slate-600">—</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 3: SHARED WEAKNESSES */}
      {activeTab === 'weaknesses' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {weaknesses.map((w) => (
            <div key={w.weakness_id} className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 space-y-3">
              <div className="flex justify-between items-start">
                <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-purple-950 text-purple-300 border border-purple-800">
                  {w.category}
                </span>
                <span className="text-xs text-slate-400 font-mono">{w.weakness_id}</span>
              </div>
              <h3 className="text-sm font-bold text-white">{w.name}</h3>
              <p className="text-xs text-slate-400">{w.description}</p>

              <div className="bg-slate-950 p-2.5 rounded border border-slate-800/80 text-xs space-y-1">
                <span className="text-slate-500 font-semibold uppercase text-[10px]">Root Cause:</span>
                <p className="text-slate-300">{w.common_root_cause}</p>
              </div>

              <div className="flex justify-between items-center text-xs pt-2 border-t border-slate-800">
                <span className="text-slate-400">Affected Paths: <strong className="text-indigo-400">{w.affected_path_ids.length}</strong></span>
                <span className="text-slate-400">Evidence Coverage: <strong className="text-emerald-400">{(w.evidence_coverage_score * 100).toFixed(0)}%</strong></span>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* TAB 4: DEFENSIVE REMEDIATIONS & PORTFOLIOS */}
      {activeTab === 'remediations' && (
        <div className="space-y-6">
          {/* Portfolio Comparison Cards */}
          <div className="space-y-3">
            <h3 className="text-sm font-semibold text-slate-300 uppercase tracking-wider">Candidate Remediation Portfolios</h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {portfolios.map((p) => (
                <div key={p.portfolio_id} className="bg-slate-900 border border-indigo-900/50 rounded-xl p-5 space-y-3 flex flex-col justify-between">
                  <div>
                    <span className="text-[10px] text-indigo-400 font-mono">{p.portfolio_id}</span>
                    <h4 className="text-base font-bold text-white mt-1">{p.name}</h4>
                    <p className="text-xs text-slate-400 mt-1">{p.description}</p>
                  </div>

                  <div className="space-y-2 text-xs pt-3 border-t border-slate-800">
                    <div className="flex justify-between">
                      <span className="text-slate-400">Exposure Reduction:</span>
                      <span className="text-emerald-400 font-bold font-mono">-{p.total_exposure_reduction.toFixed(1)}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-400">Severed Paths:</span>
                      <span className="text-white font-mono">{p.total_severed_paths_count}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-400">Residual Exposure:</span>
                      <span className="text-amber-400 font-bold font-mono">{p.residual_exposure_score.toFixed(1)}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-400">Complexity:</span>
                      <span className="text-slate-300 font-mono">{p.operational_complexity_score}/10</span>
                    </div>
                  </div>

                  <div className="bg-slate-950 p-2.5 rounded text-[11px] text-slate-300 border border-slate-800">
                    {p.preference_rationale}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Individual Recommendations List */}
          <div className="space-y-3">
            <h3 className="text-sm font-semibold text-slate-300 uppercase tracking-wider">Ranked Defensive Interventions</h3>
            <div className="bg-slate-900/60 border border-slate-800 rounded-xl overflow-hidden">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
                  <tr>
                    <th className="py-3 px-4">Rec ID</th>
                    <th className="py-3 px-4">Category</th>
                    <th className="py-3 px-4">Title</th>
                    <th className="py-3 px-4 text-center">Severed Paths</th>
                    <th className="py-3 px-4 text-right">Expected Benefit</th>
                    <th className="py-3 px-4 text-center">Preconditions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {remediations.map((r) => (
                    <tr key={r.recommendation_id} className="hover:bg-slate-800/40">
                      <td className="py-3 px-4 font-mono text-indigo-400 font-semibold">{r.recommendation_id}</td>
                      <td className="py-3 px-4 font-mono text-slate-300 text-[11px]">{r.category}</td>
                      <td className="py-3 px-4 text-white font-medium">
                        <div>{r.title}</div>
                        <div className="text-[11px] text-slate-400 font-normal">{r.description}</div>
                      </td>
                      <td className="py-3 px-4 text-center font-bold text-white font-mono">{r.paths_severed_count}</td>
                      <td className="py-3 px-4 text-right font-bold text-emerald-400 font-mono">+{r.expected_benefit.toFixed(1)}</td>
                      <td className="py-3 px-4 text-center text-slate-400">{r.preconditions.length} req(s)</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* TAB 5: WHAT-IF SIMULATION */}
      {activeTab === 'whatif' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
            <h3 className="text-sm font-bold text-white uppercase tracking-wider">Create What-If Scenario</h3>
            <p className="text-xs text-slate-400">
              Simulate hypothetical interventions on an isolated in-memory graph. Real target environments are never touched.
            </p>

            <div className="space-y-3 text-xs">
              <div>
                <label className="text-slate-300 font-medium">Scenario Title</label>
                <input
                  type="text"
                  value={scenarioTitle}
                  onChange={(e) => setScenarioTitle(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-700 rounded px-3 py-2 text-slate-200 mt-1 focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div>
                <label className="text-slate-300 font-medium">Intervention Type</label>
                <select
                  value={simChangeType}
                  onChange={(e) => setSimChangeType(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-700 rounded px-3 py-2 text-slate-200 mt-1 focus:outline-none focus:border-indigo-500"
                >
                  <option value="SIMULATED_PATCH">SIMULATED_PATCH (Software Update)</option>
                  <option value="SIMULATED_REMOVE_EXPOSURE">SIMULATED_REMOVE_EXPOSURE (Ingress Teardown)</option>
                  <option value="SIMULATED_RESTRICT_ACCESS">SIMULATED_RESTRICT_ACCESS (Firewall / ACL)</option>
                  <option value="SIMULATED_ADD_SECURITY_CONTROL">SIMULATED_ADD_SECURITY_CONTROL (WAF / MFA)</option>
                </select>
              </div>

              <div>
                <label className="text-slate-300 font-medium">Target Node / Finding ID</label>
                <input
                  type="text"
                  value={simTargetNode}
                  onChange={(e) => setSimTargetNode(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-700 rounded px-3 py-2 text-slate-200 mt-1 font-mono focus:outline-none focus:border-indigo-500"
                />
              </div>

              <button
                onClick={handleRunSimulation}
                disabled={simulating}
                className="w-full py-2.5 rounded bg-indigo-600 hover:bg-indigo-500 text-white font-semibold transition-colors disabled:opacity-50 mt-2"
              >
                {simulating ? 'Simulating...' : 'Run Isolated Simulation'}
              </button>
            </div>
          </div>

          {/* Simulation Output Drawer */}
          <div className="lg:col-span-2 bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
            <h3 className="text-sm font-bold text-white uppercase tracking-wider">Simulation Output & Residual Exposure</h3>
            {simulationResult ? (
              <div className="space-y-4">
                <div className="grid grid-cols-3 gap-3">
                  <div className="bg-slate-950 p-3 rounded border border-slate-800">
                    <span className="text-[10px] text-slate-400 uppercase">Baseline Risk</span>
                    <div className="text-xl font-bold text-slate-200 font-mono mt-0.5">
                      {simulationResult.scenario.baseline_aggregate_risk.toFixed(1)}
                    </div>
                  </div>
                  <div className="bg-slate-950 p-3 rounded border border-slate-800">
                    <span className="text-[10px] text-slate-400 uppercase">Simulated Risk</span>
                    <div className="text-xl font-bold text-emerald-400 font-mono mt-0.5">
                      {simulationResult.scenario.simulated_aggregate_risk.toFixed(1)}
                    </div>
                  </div>
                  <div className="bg-slate-950 p-3 rounded border border-slate-800">
                    <span className="text-[10px] text-slate-400 uppercase">Risk Reduction</span>
                    <div className="text-xl font-bold text-indigo-400 font-mono mt-0.5">
                      -{simulationResult.scenario.risk_reduction_delta.toFixed(1)}
                    </div>
                  </div>
                </div>

                <div className="bg-slate-950 p-4 rounded border border-slate-800 space-y-2 text-xs">
                  <div className="font-semibold text-slate-300">Severed Attack Paths ({simulationResult.scenario.severed_path_ids.length})</div>
                  {simulationResult.scenario.severed_path_ids.length > 0 ? (
                    <div className="flex flex-wrap gap-2">
                      {simulationResult.scenario.severed_path_ids.map((pid) => (
                        <span key={pid} className="px-2 py-0.5 rounded bg-emerald-950 text-emerald-300 border border-emerald-800 font-mono text-[11px]">
                          ✓ {pid}
                        </span>
                      ))}
                    </div>
                  ) : (
                    <p className="text-slate-500">No paths severed directly by this single change.</p>
                  )}
                </div>

                <div className="bg-slate-950 p-4 rounded border border-slate-800 space-y-2 text-xs">
                  <div className="font-semibold text-amber-400">Residual Risk Analysis</div>
                  <p className="text-slate-300">
                    Remaining Paths: <strong className="text-white">{simulationResult.residual_risk.remaining_paths_count}</strong> • Unresolved Findings: <strong className="text-white">{simulationResult.residual_risk.unresolved_findings_count}</strong>
                  </p>
                  {simulationResult.residual_risk.remaining_uncertainties?.length > 0 && (
                    <ul className="list-disc list-inside text-slate-400 space-y-0.5">
                      {simulationResult.residual_risk.remaining_uncertainties.map((u, i) => (
                        <li key={i}>{u}</li>
                      ))}
                    </ul>
                  )}
                </div>
              </div>
            ) : (
              <div className="text-slate-500 text-xs py-16 text-center">
                Configure and execute a simulation on the left to evaluate risk reduction.
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 6: REVIEW QUEUE */}
      {activeTab === 'queue' && (
        <div className="space-y-4">
          <div className="bg-slate-900/60 border border-slate-800 rounded-xl overflow-hidden">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-3 px-4">Queue Item</th>
                  <th className="py-3 px-4">Category</th>
                  <th className="py-3 px-4">Title / Context</th>
                  <th className="py-3 px-4 text-right">Priority</th>
                  <th className="py-3 px-4 text-center">Status</th>
                  <th className="py-3 px-4 text-center">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-mono">
                {queueItems.map((item) => (
                  <tr key={item.queue_item_id} className="hover:bg-slate-800/40">
                    <td className="py-3 px-4 text-indigo-400 font-semibold">{item.queue_item_id}</td>
                    <td className="py-3 px-4 text-[11px] text-slate-300">{item.category}</td>
                    <td className="py-3 px-4 font-sans text-white">
                      <div>{item.title}</div>
                      <div className="text-[11px] text-slate-400">{item.reason_for_queue}</div>
                    </td>
                    <td className="py-3 px-4 text-right font-bold text-amber-400">{item.priority_score.toFixed(1)}</td>
                    <td className="py-3 px-4 text-center">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                        item.status === 'PENDING' ? 'bg-amber-950 text-amber-300 border border-amber-800' : 'bg-slate-800 text-slate-400'
                      }`}>
                        {item.status}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-center">
                      <button
                        onClick={() => setReviewModalItem(item)}
                        className="px-2.5 py-1 rounded bg-indigo-600 hover:bg-indigo-500 text-white font-sans text-xs transition-colors"
                      >
                        Review
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Human Review Modal */}
          {reviewModalItem && (
            <div className="fixed inset-0 bg-black/75 flex items-center justify-center p-4 z-50">
              <div className="bg-slate-900 border border-slate-700 rounded-xl p-6 max-w-md w-full space-y-4">
                <h3 className="text-base font-bold text-white">Record Human Oversight Decision</h3>
                <div className="text-xs text-slate-400 font-mono">{reviewModalItem.queue_item_id}: {reviewModalItem.title}</div>

                <div className="space-y-3 text-xs">
                  <div>
                    <label className="text-slate-300 font-medium">Decision Action</label>
                    <select
                      value={decisionType}
                      onChange={(e) => setDecisionType(e.target.value)}
                      className="w-full bg-slate-950 border border-slate-700 rounded px-3 py-2 text-slate-200 mt-1 focus:outline-none"
                    >
                      <option value="MARK_FOR_REVIEW">MARK_FOR_REVIEW</option>
                      <option value="DEFER">DEFER</option>
                      <option value="DISMISS_WITH_REASON">DISMISS_WITH_REASON</option>
                      <option value="REQUEST_ADDITIONAL_EVIDENCE">REQUEST_ADDITIONAL_EVIDENCE</option>
                      <option value="LINK_TO_INVESTIGATION">LINK_TO_INVESTIGATION</option>
                      <option value="CREATE_REMEDIATION_PLAN">CREATE_REMEDIATION_PLAN</option>
                    </select>
                  </div>

                  <div>
                    <label className="text-slate-300 font-medium">Review Rationale</label>
                    <textarea
                      rows={3}
                      value={decisionRationale}
                      onChange={(e) => setDecisionRationale(e.target.value)}
                      className="w-full bg-slate-950 border border-slate-700 rounded px-3 py-2 text-slate-200 mt-1 focus:outline-none"
                    />
                  </div>
                </div>

                <div className="flex justify-end space-x-3 pt-2">
                  <button
                    onClick={() => setReviewModalItem(null)}
                    className="px-4 py-2 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold"
                  >
                    Cancel
                  </button>
                  <button
                    onClick={handleRecordDecision}
                    className="px-4 py-2 rounded bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold"
                  >
                    Confirm Decision
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
