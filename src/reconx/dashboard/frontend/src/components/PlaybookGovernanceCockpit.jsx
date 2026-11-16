/**
 * Playbook Governance Intelligence, Risk-Based Prioritization & Portfolio Optimization Cockpit (Stage 387)
 *
 * Stage Identifier: HZN-387-PLAYBOOK-GOVERNANCE
 * Safety Invariant: HZN-387-NO-IMPLICIT-EXECUTION-GOVERNANCE
 * Strict Sandbox: max_offline_requests_budget = 0
 */

import React, { useState, useEffect } from 'react';
import {
  fetchStage387Status,
  fetchPortfolioSummary,
  fetchGovernanceAssessments,
  refreshAssessments,
  fetchPrioritizedIssues,
  fetchCapabilityCoverage,
  fetchOverlapAnalysis,
  fetchImprovementOpportunities,
  reviewOpportunity,
  fetchEffortAllocationProposals,
  fetchHistoricalTrends,
  captureTrendSnapshot,
} from '../api/playbookGovernance';

export default function PlaybookGovernanceCockpit() {
  const [activeTab, setActiveTab] = useState('overview'); // overview, health_library, priorities, coverage, overlap, opportunities, trends
  const [statusMeta, setStatusMeta] = useState(null);
  const [summary, setSummary] = useState(null);
  const [assessments, setAssessments] = useState([]);
  const [selectedAssessment, setSelectedAssessment] = useState(null);
  const [priorities, setPriorities] = useState([]);
  const [coverage, setCoverage] = useState(null);
  const [overlapReports, setOverlapReports] = useState([]);
  const [opportunities, setOpportunities] = useState([]);
  const [effortProposals, setEffortProposals] = useState([]);
  const [trends, setTrends] = useState([]);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [filterQuery, setFilterQuery] = useState('');
  const [governanceFilter, setGovernanceFilter] = useState('ALL');

  const loadData = async () => {
    setLoading(true);
    try {
      const [meta, sum, asses, pris, cov, opps] = await Promise.all([
        fetchStage387Status(),
        fetchPortfolioSummary(),
        fetchGovernanceAssessments(),
        fetchPrioritizedIssues(),
        fetchCapabilityCoverage(),
        fetchImprovementOpportunities(),
      ]);
      setStatusMeta(meta);
      setSummary(sum);
      setAssessments(asses);
      if (asses.length > 0 && !selectedAssessment) {
        setSelectedAssessment(asses[0]);
      }
      setPriorities(pris);
      setCoverage(cov);
      setOpportunities(opps);
    } catch (err) {
      console.error('[PlaybookGovernanceCockpit] Error loading data:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  // Lazy load extra tabs when clicked
  useEffect(() => {
    if (activeTab === 'overlap' && overlapReports.length === 0) {
      fetchOverlapAnalysis().then(setOverlapReports);
    } else if (activeTab === 'trends' && trends.length === 0) {
      fetchHistoricalTrends().then(setTrends);
    } else if (activeTab === 'opportunities' && effortProposals.length === 0) {
      fetchEffortAllocationProposals().then(setEffortProposals);
    }
  }, [activeTab]);

  const handleRefreshPortfolio = async () => {
    setActionLoading(true);
    try {
      await refreshAssessments();
      await loadData();
      alert('Portfolio governance re-assessment completed.');
    } catch (err) {
      alert(`Re-assessment failed: ${err.message}`);
    } finally {
      setActionLoading(false);
    }
  };

  const handleCaptureTrend = async () => {
    setActionLoading(true);
    try {
      await captureTrendSnapshot();
      const tr = await fetchHistoricalTrends();
      setTrends(tr);
      alert('Historical trend snapshot captured.');
    } catch (err) {
      alert(`Trend capture failed: ${err.message}`);
    } finally {
      setActionLoading(false);
    }
  };

  const handleReviewOpp = async (oppId, decision) => {
    setActionLoading(true);
    try {
      await reviewOpportunity(oppId, decision, `Operator recorded ${decision}`);
      const updated = await fetchImprovementOpportunities();
      setOpportunities(updated);
    } catch (err) {
      alert(`Opportunity review failed: ${err.message}`);
    } finally {
      setActionLoading(false);
    }
  };

  const getStatusBadge = (status) => {
    const map = {
      HEALTHY: 'bg-emerald-950 text-emerald-300 border-emerald-700',
      HEALTHY_WITH_OBSERVATIONS: 'bg-teal-950 text-teal-300 border-teal-700',
      NEEDS_REVIEW: 'bg-amber-950 text-amber-300 border-amber-700',
      MAINTENANCE_REQUIRED: 'bg-orange-950 text-orange-300 border-orange-700',
      DEGRADED: 'bg-rose-950 text-rose-300 border-rose-700',
      INCOMPATIBLE: 'bg-red-950 text-red-300 border-red-700 animate-pulse',
      INSUFFICIENT_DATA: 'bg-slate-900 text-slate-400 border-slate-700'
    };
    return (
      <span className={`px-2 py-0.5 rounded text-xs border font-mono ${map[status] || 'bg-gray-800 text-gray-300'}`}>
        {status}
      </span>
    );
  };

  const getPriorityBadge = (pri, isSecurity = false) => {
    const map = {
      CRITICAL: 'bg-red-950 text-red-300 border-red-700 font-bold',
      HIGH: 'bg-orange-950 text-orange-300 border-orange-700 font-bold',
      MEDIUM: 'bg-amber-950 text-amber-300 border-amber-700',
      LOW: 'bg-blue-950 text-blue-300 border-blue-700',
      INFORMATIONAL: 'bg-slate-900 text-slate-400 border-slate-700'
    };
    return (
      <div className="flex items-center gap-1.5">
        {isSecurity && (
          <span className="px-1.5 py-0.5 rounded text-[10px] bg-red-900 text-white font-bold animate-pulse">
            SECURITY BLOCK
          </span>
        )}
        <span className={`px-2 py-0.5 rounded text-xs border font-mono ${map[pri] || 'bg-gray-800 text-gray-300'}`}>
          {pri}
        </span>
      </div>
    );
  };

  const filteredAssessments = assessments.filter((a) => {
    const matchesQuery = !filterQuery || a.playbook_id.toLowerCase().includes(filterQuery.toLowerCase());
    const matchesStatus = governanceFilter === 'ALL' || a.overall_governance_status === governanceFilter;
    return matchesQuery && matchesStatus;
  });

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 p-6 overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between pb-4 border-b border-slate-800">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-xl font-bold tracking-tight text-white">Playbook Governance & Portfolio Cockpit</h1>
            <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-indigo-950 text-indigo-400 border border-indigo-800">
              Stage 387 Active
            </span>
            <span className="px-2 py-0.5 rounded text-xs font-mono bg-cyan-950/60 text-cyan-400 border border-cyan-800">
              max_offline_requests_budget = 0
            </span>
          </div>
          <p className="text-sm text-slate-400 mt-1">
            Portfolio-level health, deterministic risk prioritization, capability coverage, redundancy detection & advisory research effort allocation.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={handleRefreshPortfolio}
            disabled={actionLoading}
            className="px-3 py-1.5 text-xs font-medium rounded bg-indigo-600 hover:bg-indigo-500 text-white shadow-sm"
          >
            Refresh Portfolio
          </button>
          <button
            onClick={handleCaptureTrend}
            disabled={actionLoading}
            className="px-3 py-1.5 text-xs font-medium rounded bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700"
          >
            Capture Trend
          </button>
        </div>
      </div>

      {/* Stats Counter Bar */}
      {summary && (
        <div className="grid grid-cols-6 gap-3 my-4">
          <div className="p-3 bg-slate-900/60 rounded-lg border border-slate-800">
            <div className="text-xs text-slate-400">Total Playbooks</div>
            <div className="text-lg font-bold text-white mt-0.5">{summary.total_playbooks_count}</div>
          </div>
          <div className="p-3 bg-slate-900/60 rounded-lg border border-slate-800">
            <div className="text-xs text-slate-400">Approved Active</div>
            <div className="text-lg font-bold text-emerald-400 mt-0.5">{summary.approved_playbooks_count}</div>
          </div>
          <div className="p-3 bg-slate-900/60 rounded-lg border border-slate-800">
            <div className="text-xs text-slate-400">Needing Review</div>
            <div className="text-lg font-bold text-amber-400 mt-0.5">
              {(summary.governance_status_breakdown.NEEDS_REVIEW || 0) + (summary.governance_status_breakdown.MAINTENANCE_REQUIRED || 0)}
            </div>
          </div>
          <div className="p-3 bg-slate-900/60 rounded-lg border border-slate-800">
            <div className="text-xs text-slate-400">Active Regressions</div>
            <div className="text-lg font-bold text-rose-400 mt-0.5">{summary.recent_regressions_count}</div>
          </div>
          <div className="p-3 bg-slate-900/60 rounded-lg border border-slate-800">
            <div className="text-xs text-slate-400">Insufficient Data</div>
            <div className="text-lg font-bold text-slate-400 mt-0.5">{summary.insufficient_evaluation_data_count}</div>
          </div>
          <div className="p-3 bg-slate-900/60 rounded-lg border border-slate-800">
            <div className="text-xs text-slate-400">Capability Coverage</div>
            <div className="text-xs font-mono text-cyan-400 mt-1">
              {coverage ? `${coverage.covered_capabilities_count} / ${coverage.total_registered_capabilities}` : 'Active'}
            </div>
          </div>
        </div>
      )}

      {/* Navigation Sub-Tabs */}
      <div className="flex gap-1 border-b border-slate-800 mb-4 pb-1">
        {[
          { id: 'overview', label: 'Portfolio Overview' },
          { id: 'health_library', label: 'Governance Health Library' },
          { id: 'priorities', label: 'Risk Priority Center' },
          { id: 'coverage', label: 'Capability Coverage Explorer' },
          { id: 'overlap', label: 'Overlap & Redundancy' },
          { id: 'opportunities', label: 'Improvement & Effort Planning' },
          { id: 'trends', label: 'Longitudinal Trends' },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`px-3 py-1.5 text-xs font-medium rounded-t transition-colors ${
              activeTab === tab.id
                ? 'bg-slate-800 text-cyan-400 border-b-2 border-cyan-500 font-semibold'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab 1: Overview */}
      {activeTab === 'overview' && summary && (
        <div className="grid grid-cols-2 gap-6 flex-1 min-h-0 overflow-y-auto">
          <div className="p-4 bg-slate-900/40 rounded-lg border border-slate-800">
            <h3 className="text-sm font-bold text-white mb-3">Governance Status Breakdown</h3>
            <div className="space-y-2 text-xs">
              {Object.entries(summary.governance_status_breakdown).map(([st, cnt]) => (
                <div key={st} className="flex items-center justify-between p-2.5 rounded bg-slate-950/70 border border-slate-800">
                  <div className="flex items-center gap-2">
                    {getStatusBadge(st)}
                    <span className="text-slate-300 font-medium">{st}</span>
                  </div>
                  <span className="font-bold text-white font-mono">{cnt} playbook(s)</span>
                </div>
              ))}
            </div>
          </div>

          <div className="p-4 bg-slate-900/40 rounded-lg border border-slate-800">
            <h3 className="text-sm font-bold text-white mb-3">Research Category Coverage</h3>
            <div className="space-y-2 text-xs">
              {Object.entries(summary.category_breakdown).map(([cat, cnt]) => (
                <div key={cat} className="flex items-center justify-between p-2.5 rounded bg-slate-950/70 border border-slate-800">
                  <span className="text-slate-300 font-mono font-medium">{cat}</span>
                  <span className="font-bold text-cyan-400 font-mono">{cnt} playbook(s)</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Tab 2: Health Library */}
      {activeTab === 'health_library' && (
        <div className="grid grid-cols-12 gap-6 flex-1 min-h-0 overflow-hidden">
          <div className="col-span-5 flex flex-col bg-slate-900/40 rounded-lg border border-slate-800 p-4 overflow-hidden">
            <div className="flex gap-2 mb-3">
              <input
                type="text"
                placeholder="Search playbook ID..."
                value={filterQuery}
                onChange={(e) => setFilterQuery(e.target.value)}
                className="flex-1 px-3 py-1.5 text-xs rounded bg-slate-950 border border-slate-800 text-slate-200 placeholder-slate-500 focus:outline-none focus:border-cyan-600"
              />
              <select
                value={governanceFilter}
                onChange={(e) => setGovernanceFilter(e.target.value)}
                className="px-2 py-1.5 text-xs rounded bg-slate-950 border border-slate-800 text-slate-300 focus:outline-none"
              >
                <option value="ALL">All Statuses</option>
                <option value="HEALTHY">HEALTHY</option>
                <option value="HEALTHY_WITH_OBSERVATIONS">OBSERVATIONS</option>
                <option value="NEEDS_REVIEW">NEEDS_REVIEW</option>
                <option value="MAINTENANCE_REQUIRED">MAINTENANCE_REQUIRED</option>
                <option value="DEGRADED">DEGRADED</option>
                <option value="INCOMPATIBLE">INCOMPATIBLE</option>
                <option value="INSUFFICIENT_DATA">INSUFFICIENT_DATA</option>
              </select>
            </div>

            <div className="flex-1 overflow-y-auto space-y-2 pr-1">
              {filteredAssessments.map((a) => {
                const isSelected = selectedAssessment?.assessment_id === a.assessment_id;
                return (
                  <div
                    key={a.assessment_id}
                    onClick={() => setSelectedAssessment(a)}
                    className={`p-3 rounded-lg border cursor-pointer transition-colors ${
                      isSelected
                        ? 'bg-slate-800/80 border-cyan-500 shadow-sm'
                        : 'bg-slate-950/60 border-slate-800/80 hover:bg-slate-900/80'
                    }`}
                  >
                    <div className="flex items-center justify-between mb-1">
                      <span className="font-mono text-xs font-bold text-cyan-400">{a.playbook_id}</span>
                      {getStatusBadge(a.overall_governance_status)}
                    </div>
                    <div className="flex items-center gap-2 mt-2 text-xs text-slate-400">
                      <span>v{a.approved_version}</span>
                      <span>•</span>
                      <span>Rel: <strong className="text-slate-200">{a.reliability_status}</strong></span>
                      <span>•</span>
                      <span>Ev: <strong className="text-slate-200">{a.evidence_quality_status}</strong></span>
                      <span className="ml-auto font-mono text-[11px] text-slate-400">N={a.evaluation_sample_size}</span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="col-span-7 flex flex-col bg-slate-900/40 rounded-lg border border-slate-800 p-5 overflow-y-auto">
            {selectedAssessment ? (
              <div className="space-y-4">
                <div className="flex items-center justify-between pb-3 border-b border-slate-800">
                  <div>
                    <h2 className="text-base font-bold text-white font-mono">{selectedAssessment.playbook_id}</h2>
                    <span className="text-xs text-slate-400">Approved Version v{selectedAssessment.approved_version}</span>
                  </div>
                  {getStatusBadge(selectedAssessment.overall_governance_status)}
                </div>

                <div className="grid grid-cols-3 gap-3 text-xs">
                  <div className="p-2.5 bg-slate-950 rounded border border-slate-800">
                    <span className="text-slate-400 block mb-1">Reliability</span>
                    <span className="font-bold text-white">{selectedAssessment.reliability_status}</span>
                    <span className="block text-slate-500 text-[11px] mt-0.5">Completion: {Math.round((selectedAssessment.verified_completion_score || 0) * 100)}%</span>
                  </div>
                  <div className="p-2.5 bg-slate-950 rounded border border-slate-800">
                    <span className="text-slate-400 block mb-1">Evidence Quality</span>
                    <span className="font-bold text-white">{selectedAssessment.evidence_quality_status}</span>
                    <span className="block text-slate-500 text-[11px] mt-0.5">Completeness: {Math.round((selectedAssessment.evidence_completeness_score || 0) * 100)}%</span>
                  </div>
                  <div className="p-2.5 bg-slate-950 rounded border border-slate-800">
                    <span className="text-slate-400 block mb-1">Dependency Health</span>
                    <span className="font-bold text-white">{selectedAssessment.dependency_health}</span>
                    <span className="block text-slate-500 text-[11px] mt-0.5">Confidence: {selectedAssessment.effectiveness_confidence}</span>
                  </div>
                </div>

                <div className="p-3 bg-slate-950/80 rounded border border-slate-800 text-xs">
                  <span className="text-slate-400 font-bold uppercase tracking-wider block mb-2">Governance Status Rationale</span>
                  <ul className="space-y-1">
                    {selectedAssessment.reasons?.map((r, i) => (
                      <li key={i} className="text-slate-200 flex items-start gap-1.5">
                        <span className="text-cyan-400">•</span>
                        <span>{r}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                {selectedAssessment.assessment_limitations?.length > 0 && (
                  <div className="p-3 bg-amber-950/20 rounded border border-amber-900/50 text-xs">
                    <span className="text-amber-400 font-bold uppercase tracking-wider block mb-1">Documented Limitations & Uncertainty</span>
                    <ul className="space-y-1">
                      {selectedAssessment.assessment_limitations.map((lim, i) => (
                        <li key={i} className="text-amber-200">⚠ {lim}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            ) : (
              <div className="text-center py-12 text-xs text-slate-500">Select an assessment on the left to inspect multi-dimensional details.</div>
            )}
          </div>
        </div>
      )}

      {/* Tab 3: Priorities */}
      {activeTab === 'priorities' && (
        <div className="flex-1 overflow-y-auto space-y-3">
          {priorities.map((iss) => (
            <div key={iss.issue_id} className="p-4 bg-slate-900/60 rounded-lg border border-slate-800 text-xs">
              <div className="flex items-center justify-between mb-2">
                <div className="flex items-center gap-3">
                  <span className="font-mono font-bold text-cyan-400">{iss.issue_id}</span>
                  {getPriorityBadge(iss.priority, iss.is_security_blocking)}
                  <span className="text-slate-200 font-bold font-mono">{iss.playbook_id} v{iss.version}</span>
                </div>
                <span className="font-mono text-xs font-bold text-amber-400">Score: {iss.composite_risk_score.toFixed(1)}/100</span>
              </div>

              <div className="text-slate-300 mb-2 font-medium">{iss.summary}</div>

              {/* Contributing Risk Factors Breakdown */}
              <div className="grid grid-cols-5 gap-2 my-2 bg-slate-950/70 p-2.5 rounded border border-slate-800/80">
                {iss.contributing_factors.map((f, i) => (
                  <div key={i} className="text-[11px]">
                    <span className="text-slate-400 block">{f.dimension}</span>
                    <span className="font-mono font-bold text-slate-200">{f.weighted_score.toFixed(1)} pts</span>
                  </div>
                ))}
              </div>

              <div className="flex items-center justify-between text-xs text-slate-400 pt-2 border-t border-slate-800/60">
                <span>Action: <strong className="text-emerald-400">{iss.suggested_next_action}</strong></span>
                <span className="text-slate-500 font-mono">Confidence: {iss.confidence_level}</span>
              </div>
            </div>
          ))}
          {priorities.length === 0 && (
            <div className="text-center py-12 text-xs text-slate-500">No active governance priority risks identified.</div>
          )}
        </div>
      )}

      {/* Tab 4: Capability Coverage */}
      {activeTab === 'coverage' && coverage && (
        <div className="flex-1 overflow-y-auto space-y-4">
          <div className="grid grid-cols-3 gap-4">
            <div className="p-3 bg-slate-900/60 rounded border border-slate-800 text-xs">
              <span className="text-slate-400">Total Registered</span>
              <div className="text-base font-bold text-white mt-1">{coverage.total_registered_capabilities}</div>
            </div>
            <div className="p-3 bg-slate-900/60 rounded border border-slate-800 text-xs">
              <span className="text-slate-400">Covered in Playbooks</span>
              <div className="text-base font-bold text-emerald-400 mt-1">{coverage.covered_capabilities_count}</div>
            </div>
            <div className="p-3 bg-slate-900/60 rounded border border-slate-800 text-xs">
              <span className="text-slate-400">Orphaned Capabilities</span>
              <div className="text-base font-bold text-rose-400 mt-1">{coverage.orphaned_capabilities_count}</div>
            </div>
          </div>

          <div className="space-y-2">
            {coverage.items.map((item) => (
              <div key={item.capability_id} className="p-3 bg-slate-900/40 rounded border border-slate-800 flex items-center justify-between text-xs">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-cyan-400 font-bold">{item.capability_id}</span>
                    <span className="text-slate-200">({item.capability_name})</span>
                    <span className="px-1.5 py-0.5 rounded text-[10px] bg-slate-800 text-slate-400 font-mono">{item.category}</span>
                  </div>
                  <div className="text-slate-400 text-[11px] mt-1">{item.governance_observation}</div>
                </div>

                <div className="text-right font-mono">
                  <span className={`text-xs font-bold ${item.is_orphaned ? 'text-red-400' : 'text-emerald-400'}`}>
                    {item.playbook_coverage_count} Playbook(s)
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab 5: Overlap & Redundancy */}
      {activeTab === 'overlap' && (
        <div className="flex-1 overflow-y-auto space-y-3">
          {overlapReports.map((rep, idx) => (
            <div key={idx} className="p-3 bg-slate-900/50 rounded border border-slate-800 text-xs">
              <div className="flex items-center justify-between mb-1.5">
                <div className="flex items-center gap-2">
                  <span className="font-mono text-cyan-400 font-bold">{rep.base_playbook_id}</span>
                  <span className="text-slate-500">↔</span>
                  <span className="font-mono text-cyan-400 font-bold">{rep.compare_playbook_id}</span>
                  <span className="px-2 py-0.5 rounded text-[11px] bg-slate-800 border border-slate-700 text-slate-300 font-mono">
                    {rep.classification}
                  </span>
                </div>
                <span className="font-mono font-bold text-amber-400">
                  Similarity: {(rep.overall_similarity_coefficient * 100).toFixed(0)}%
                </span>
              </div>
              <p className="text-slate-300 text-xs">{rep.similarity_explanation}</p>
              {rep.consolidation_candidate && (
                <div className="mt-2 text-emerald-400 font-semibold text-[11px]">
                  💡 Flagged as advisory consolidation candidate.
                </div>
              )}
            </div>
          ))}
          {overlapReports.length === 0 && (
            <div className="text-center py-12 text-xs text-slate-500">No overlapping playbooks detected.</div>
          )}
        </div>
      )}

      {/* Tab 6: Opportunities & Effort Planning */}
      {activeTab === 'opportunities' && (
        <div className="flex-1 overflow-y-auto space-y-4">
          <div className="space-y-2">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400">
              Evidence-Backed Improvement Opportunities ({opportunities.length})
            </h3>
            {opportunities.map((opp) => (
              <div key={opp.opportunity_id} className="p-3.5 bg-slate-900/60 rounded border border-slate-800 text-xs">
                <div className="flex items-center justify-between mb-1">
                  <span className="font-mono text-cyan-400 font-bold">{opp.opportunity_id}</span>
                  <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-indigo-950 text-indigo-300 border border-indigo-800">
                    {opp.category}
                  </span>
                </div>
                <div className="font-bold text-white text-sm mt-1">{opp.title}</div>
                <p className="text-slate-300 text-xs mt-1">{opp.description}</p>
                <div className="text-[11px] text-emerald-400 mt-2">Benefit: {opp.estimated_benefit}</div>

                <div className="flex items-center justify-between pt-2 mt-2 border-t border-slate-800/80">
                  <span className="text-slate-400">Action: <strong className="text-slate-200">{opp.suggested_next_action}</strong></span>
                  <div className="flex items-center gap-1.5">
                    {opp.status === 'NEW' && (
                      <>
                        <button
                          onClick={() => handleReviewOpp(opp.opportunity_id, 'ACCEPT')}
                          disabled={actionLoading}
                          className="px-2 py-1 rounded bg-emerald-600 hover:bg-emerald-500 text-white font-medium"
                        >
                          Accept
                        </button>
                        <button
                          onClick={() => handleReviewOpp(opp.opportunity_id, 'REJECT')}
                          disabled={actionLoading}
                          className="px-2 py-1 rounded bg-rose-700 hover:bg-rose-600 text-white font-medium"
                        >
                          Reject
                        </button>
                        <button
                          onClick={() => handleReviewOpp(opp.opportunity_id, 'DEFER')}
                          disabled={actionLoading}
                          className="px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-300"
                        >
                          Defer
                        </button>
                      </>
                    )}
                    {opp.status !== 'NEW' && (
                      <span className="font-mono text-xs text-slate-400 font-bold">{opp.status}</span>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>

          {effortProposals.length > 0 && (
            <div className="space-y-2 pt-2 border-t border-slate-800">
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400">
                Advisory Research Effort Planning Directions
              </h3>
              {effortProposals.map((prop, i) => (
                <div key={i} className="p-3 bg-slate-950 rounded border border-slate-800 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-white text-sm">{prop.focus_area}</span>
                    <span className="font-mono text-cyan-400 font-bold">Value Score: {prop.strategic_value_score.toFixed(0)}</span>
                  </div>
                  <p className="text-slate-300 text-xs mt-1">{prop.supporting_evidence}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab 7: Longitudinal Trends */}
      {activeTab === 'trends' && (
        <div className="flex-1 overflow-y-auto space-y-3">
          {trends.map((t) => (
            <div key={t.record_id} className="p-3 bg-slate-900/50 rounded border border-slate-800 text-xs flex items-center justify-between">
              <div>
                <span className="font-bold text-white font-mono">{t.measurement_period}</span>
                <span className="text-slate-500 text-[11px] ml-2">Snapshot {t.record_id}</span>
                <div className="text-slate-400 text-xs mt-1">
                  Sample Size: {t.sample_size} | Coverage: {(t.capability_coverage_ratio * 100).toFixed(0)}%
                </div>
              </div>
              <div className="text-right">
                <span className="text-emerald-400 font-bold block">{(t.healthy_playbook_ratio * 100).toFixed(0)}% Healthy</span>
                <span className="text-rose-400 font-mono text-[11px] block">{t.maintenance_backlog_count} Backlog Item(s)</span>
              </div>
            </div>
          ))}
          {trends.length === 0 && (
            <div className="text-center py-12 text-xs text-slate-500">No historical trend snapshots captured yet.</div>
          )}
        </div>
      )}
    </div>
  );
}
