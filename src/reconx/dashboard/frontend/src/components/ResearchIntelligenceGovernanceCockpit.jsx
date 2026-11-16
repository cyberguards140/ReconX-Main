/**
 * Research Intelligence Governance, Correlation Quality & Continuous Knowledge Assurance Cockpit (Stage 389)
 *
 * Stage Identifier: HZN-389-RESEARCH-INTELLIGENCE-GOVERNANCE
 * Safety Invariant: HZN-389-NO-IMPLICIT-EXECUTION-INTEL-GOVERNANCE
 * Strict Sandbox: max_offline_requests_budget = 0
 */

import React, { useState, useEffect } from 'react';
import {
  fetchGovernanceStatus,
  fetchGovernanceOverview,
  fetchQualityScorecard,
  runFullGovernanceAssessment,
  fetchQualityIssues,
  fetchEntityProposals,
  reviewEntityProposal,
  fetchContradictionRecords,
  explainContradiction,
  resolveContradiction,
  fetchGovernanceDecisions,
  fetchQualityTrends,
} from '../api/intelligenceGovernance';

export default function ResearchIntelligenceGovernanceCockpit() {
  const [activeTab, setActiveTab] = useState('overview'); // overview, scorecard, issues, proposals, contradictions, decisions, trends
  const [statusMeta, setStatusMeta] = useState(null);
  const [overview, setOverview] = useState(null);
  const [scorecard, setScorecard] = useState(null);
  const [issues, setIssues] = useState([]);
  const [proposals, setProposals] = useState([]);
  const [contradictions, setContradictions] = useState([]);
  const [decisions, setDecisions] = useState([]);
  const [trends, setTrends] = useState([]);

  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [explainModal, setExplainModal] = useState({ open: false, ctdId: '', category: 'ASSET_MODIFICATION', notes: '' });

  const loadData = async () => {
    setLoading(true);
    try {
      const [meta, ov, sc, iss, propList, ctdList, decList, trdList] = await Promise.all([
        fetchGovernanceStatus(),
        fetchGovernanceOverview(),
        fetchQualityScorecard(),
        fetchQualityIssues(),
        fetchEntityProposals(),
        fetchContradictionRecords(),
        fetchGovernanceDecisions(),
        fetchQualityTrends(),
      ]);
      setStatusMeta(meta);
      setOverview(ov);
      setScorecard(sc);
      setIssues(iss);
      setProposals(propList);
      setContradictions(ctdList);
      setDecisions(decList);
      setTrends(trdList);
    } catch (err) {
      console.error('[Stage389] Failed to load intelligence governance data:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleRunAudit = async () => {
    setActionLoading(true);
    try {
      await runFullGovernanceAssessment();
      await loadData();
    } catch (err) {
      alert(`Audit failed: ${err.message}`);
    } finally {
      setActionLoading(false);
    }
  };

  const handleReviewProposal = async (proposalId, decision) => {
    setActionLoading(true);
    try {
      await reviewEntityProposal(proposalId, decision, 'Operator reviewed via Cockpit UI');
      await loadData();
    } catch (err) {
      alert(`Proposal review failed: ${err.message}`);
    } finally {
      setActionLoading(false);
    }
  };

  const handleExplainContradictionSubmit = async (e) => {
    if (e) e.preventDefault();
    setActionLoading(true);
    try {
      await explainContradiction(explainModal.ctdId, explainModal.category, explainModal.notes);
      setExplainModal({ open: false, ctdId: '', category: 'ASSET_MODIFICATION', notes: '' });
      await loadData();
    } catch (err) {
      alert(`Explanation submission failed: ${err.message}`);
    } finally {
      setActionLoading(false);
    }
  };

  const handleResolveContradiction = async (contradictionId) => {
    const notes = prompt('Enter resolution notes for this contradiction:', 'Resolved by operator review');
    if (!notes) return;
    setActionLoading(true);
    try {
      await resolveContradiction(contradictionId, notes);
      await loadData();
    } catch (err) {
      alert(`Resolution failed: ${err.message}`);
    } finally {
      setActionLoading(false);
    }
  };

  if (loading && !overview) {
    return (
      <div className="flex items-center justify-center p-12 text-slate-400">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-500 mr-3"></div>
        <span>Loading Research Intelligence Governance Ecosystem...</span>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-lg flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-3">
            <h2 className="text-xl font-bold text-slate-100 flex items-center gap-2">
              <span className="text-indigo-400">🛡️</span> Research Intelligence Governance Cockpit
            </h2>
            <span className="text-xs px-2.5 py-0.5 rounded-full font-mono bg-indigo-950/80 text-indigo-300 border border-indigo-800/60">
              Stage 389 · HZN-389
            </span>
            <span className="text-xs px-2.5 py-0.5 rounded-full font-mono bg-emerald-950/80 text-emerald-300 border border-emerald-800/60">
              max_offline_requests_budget = 0
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Continuous knowledge assurance, entity identity quality, correlation reliability, freshness decay, contradiction governance, and auditable mutations.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={handleRunAudit}
            disabled={actionLoading || loading}
            className="px-3 py-1.5 text-xs bg-indigo-600 hover:bg-indigo-500 text-white font-medium rounded-lg shadow transition flex items-center gap-1.5"
          >
            <span>▶</span> Run Full Quality Audit
          </button>
          <button
            onClick={loadData}
            disabled={actionLoading || loading}
            className="px-3 py-1.5 text-xs bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-lg border border-slate-700 transition flex items-center gap-1.5"
          >
            <span>↻</span> Refresh
          </button>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex flex-wrap border-b border-slate-800 gap-2">
        {[
          { id: 'overview', label: 'Governance Overview', icon: '📊' },
          { id: 'scorecard', label: 'Quality Scorecard', icon: '🎯' },
          { id: 'issues', label: `Actionable Issues (${issues.length})`, icon: '⚠️' },
          { id: 'proposals', label: `Entity Proposals (${proposals.length})`, icon: '🏷️' },
          { id: 'contradictions', label: `Contradictions (${contradictions.length})`, icon: '⚖️' },
          { id: 'decisions', label: `Audit Log (${decisions.length})`, icon: '📜' },
          { id: 'trends', label: 'Quality Trends', icon: '📈' },
        ].map(tab => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`px-4 py-2 text-xs font-medium rounded-t-lg transition flex items-center gap-2 border-b-2 ${
              activeTab === tab.id
                ? 'bg-slate-800/80 text-indigo-400 border-indigo-500'
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/40 border-transparent'
            }`}
          >
            <span>{tab.icon}</span>
            <span>{tab.label}</span>
          </button>
        ))}
      </div>

      {/* Tab: Overview */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-3">
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-3.5">
              <div className="text-[11px] text-slate-400 font-medium">Quality Score</div>
              <div className={`text-xl font-bold mt-1 ${scorecard?.is_governance_compliant ? 'text-emerald-400' : 'text-rose-400'}`}>
                {overview?.overall_quality_score?.toFixed(1) ?? '0.0'}%
              </div>
              <div className="text-[10px] text-slate-400 mt-1">
                {scorecard?.is_governance_compliant ? 'Compliant' : 'Non-Compliant'}
              </div>
            </div>
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-3.5">
              <div className="text-[11px] text-slate-400 font-medium">Assessed Subjects</div>
              <div className="text-xl font-bold text-slate-100 mt-1">{scorecard?.total_assessed_subjects ?? 0}</div>
              <div className="text-[10px] text-indigo-400 mt-1">{overview?.total_assessed_entities ?? 0} entities, {overview?.total_assessed_relationships ?? 0} rels</div>
            </div>
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-3.5">
              <div className="text-[11px] text-slate-400 font-medium">Active Issues</div>
              <div className="text-xl font-bold text-amber-400 mt-1">{overview?.active_quality_issues_count ?? 0}</div>
              <div className="text-[10px] text-slate-400 mt-1">{scorecard?.failed_mandatory_gates_count ?? 0} failed gates</div>
            </div>
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-3.5">
              <div className="text-[11px] text-slate-400 font-medium">Stale Telemetry</div>
              <div className="text-xl font-bold text-yellow-300 mt-1">{overview?.stale_intelligence_count ?? 0}</div>
              <div className="text-[10px] text-slate-400 mt-1">Decay qualification</div>
            </div>
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-3.5">
              <div className="text-[11px] text-slate-400 font-medium">Contradictions</div>
              <div className="text-xl font-bold text-rose-400 mt-1">{overview?.unresolved_contradictions_count ?? 0}</div>
              <div className="text-[10px] text-slate-400 mt-1">Under governance</div>
            </div>
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-3.5">
              <div className="text-[11px] text-slate-400 font-medium">Pending Reviews</div>
              <div className="text-xl font-bold text-indigo-300 mt-1">{overview?.pending_governance_reviews_count ?? 0}</div>
              <div className="text-[10px] text-slate-400 mt-1">Proposals awaiting action</div>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
              <h3 className="text-sm font-semibold text-slate-200 mb-3 flex items-center gap-2">
                <span>⏳</span> Freshness Distribution
              </h3>
              <div className="space-y-2">
                {overview?.freshness_distribution && Object.entries(overview.freshness_distribution).map(([fst, cnt]) => (
                  <div key={fst} className="flex items-center justify-between text-xs py-1 border-b border-slate-800/60 font-mono">
                    <span className="text-slate-300">{fst}</span>
                    <span className="px-2 py-0.5 rounded bg-slate-800 text-indigo-300 font-semibold">{cnt}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
              <h3 className="text-sm font-semibold text-slate-200 mb-3 flex items-center gap-2">
                <span>📑</span> Assessments by Category
              </h3>
              <div className="space-y-2">
                {overview?.category_distribution && Object.entries(overview.category_distribution).map(([cat, cnt]) => (
                  <div key={cat} className="flex items-center justify-between text-xs py-1 border-b border-slate-800/60 font-mono">
                    <span className="text-slate-300">{cat}</span>
                    <span className="px-2 py-0.5 rounded bg-slate-800 text-emerald-300 font-semibold">{cnt}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tab: Scorecard */}
      {activeTab === 'scorecard' && (
        <div className="space-y-6">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
            <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4 border-b border-slate-800 pb-4 mb-4">
              <div>
                <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
                  <span>🎯</span> Multi-Dimensional Quality Scorecard
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  Explainable scoring with explicit weights, missing-data penalties, and mandatory gate override enforcement.
                </p>
              </div>
              <div className="text-right">
                <div className="text-2xl font-bold text-indigo-400">{scorecard?.overall_quality_score?.toFixed(1) ?? '0.0'}%</div>
                <div className={`text-xs font-mono font-bold ${scorecard?.is_governance_compliant ? 'text-emerald-400' : 'text-rose-400'}`}>
                  {scorecard?.is_governance_compliant ? 'GOVERNANCE COMPLIANT' : 'NON-COMPLIANT (GATE BLOCKED)'}
                </div>
              </div>
            </div>

            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-6">
              {scorecard?.dimension_scores && Object.entries(scorecard.dimension_scores).map(([dim, sc]) => (
                <div key={dim} className="bg-slate-800/60 border border-slate-700/60 rounded-lg p-3">
                  <div className="text-[11px] text-slate-400 font-mono">{dim}</div>
                  <div className="text-lg font-bold text-slate-100 mt-1">{sc.toFixed(1)}%</div>
                  <div className="w-full bg-slate-700 h-1.5 rounded-full mt-2 overflow-hidden">
                    <div
                      className={`h-full ${sc >= 80 ? 'bg-emerald-500' : sc >= 60 ? 'bg-amber-500' : 'bg-rose-500'}`}
                      style={{ width: `${Math.min(100, Math.max(0, sc))}%` }}
                    ></div>
                  </div>
                </div>
              ))}
            </div>

            <div className="bg-slate-800/40 rounded-lg p-4 border border-slate-700/40">
              <h4 className="text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">Score Breakdown Rationale:</h4>
              <ul className="list-disc list-inside text-xs text-slate-400 space-y-1 font-mono">
                {scorecard?.score_breakdown_rationale?.map((r, idx) => (
                  <li key={idx}>{r}</li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}

      {/* Tab: Actionable Issues */}
      {activeTab === 'issues' && (
        <div className="space-y-4">
          <div className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="bg-slate-800/80 text-slate-400 uppercase text-[10px] tracking-wider font-semibold">
                <tr>
                  <th className="py-2.5 px-3">Assessment ID</th>
                  <th className="py-2.5 px-3">Subject ID</th>
                  <th className="py-2.5 px-3">Category</th>
                  <th className="py-2.5 px-3">Status</th>
                  <th className="py-2.5 px-3">Quality Score</th>
                  <th className="py-2.5 px-3">Failed Gates</th>
                  <th className="py-2.5 px-3">Recommended Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-mono">
                {issues.map(iss => (
                  <tr key={iss.assessment_id} className="hover:bg-slate-800/40 transition">
                    <td className="py-2 px-3 text-indigo-300 font-semibold">{iss.assessment_id}</td>
                    <td className="py-2 px-3 text-slate-200">{iss.subject_id}</td>
                    <td className="py-2 px-3 text-slate-400 text-[10px]">{iss.category}</td>
                    <td className="py-2 px-3">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                        iss.overall_status === 'VERIFIED' ? 'bg-emerald-950 text-emerald-400 border border-emerald-800' :
                        iss.overall_status === 'CONTRADICTED' || iss.overall_status === 'DEGRADED' ? 'bg-rose-950 text-rose-300 border border-rose-800' :
                        'bg-amber-950 text-amber-300 border border-amber-800'
                      }`}>
                        {iss.overall_status}
                      </span>
                    </td>
                    <td className="py-2 px-3 font-semibold text-amber-300">{iss.quality_score.toFixed(2)}</td>
                    <td className="py-2 px-3 text-rose-400 text-[11px]">
                      {iss.failed_mandatory_gates?.length > 0 ? iss.failed_mandatory_gates.join(', ') : '-'}
                    </td>
                    <td className="py-2 px-3 text-emerald-400 font-sans text-xs">
                      {iss.recommended_action || iss.action_rationale || '-'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab: Entity Proposals */}
      {activeTab === 'proposals' && (
        <div className="space-y-4">
          {proposals.length === 0 ? (
            <div className="text-center py-12 text-slate-500 text-xs bg-slate-900 border border-slate-800 rounded-xl">
              No pending entity resolution correction proposals.
            </div>
          ) : (
            <div className="space-y-3">
              {proposals.map(p => (
                <div key={p.proposal_id} className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs text-indigo-400 font-bold">{p.proposal_id}</span>
                      <span className="text-xs font-semibold text-slate-200">
                        {p.original_entity?.label} ➔ <span className="text-emerald-400">{p.proposed_canonical_name}</span>
                      </span>
                      <span className="px-2 py-0.5 rounded bg-slate-800 text-[10px] font-mono text-slate-400">
                        {p.review_status}
                      </span>
                    </div>
                    <div className="text-xs text-slate-400 mt-1 font-sans">{p.conflict_reason}</div>
                  </div>
                  {p.review_status === 'PENDING_REVIEW' && (
                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => handleReviewProposal(p.proposal_id, 'APPROVE')}
                        disabled={actionLoading}
                        className="px-3 py-1 text-xs bg-emerald-900/60 hover:bg-emerald-800 text-emerald-200 rounded border border-emerald-700 transition"
                      >
                        Approve Proposal
                      </button>
                      <button
                        onClick={() => handleReviewProposal(p.proposal_id, 'REJECT')}
                        disabled={actionLoading}
                        className="px-3 py-1 text-xs bg-rose-900/60 hover:bg-rose-800 text-rose-200 rounded border border-rose-700 transition"
                      >
                        Reject
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab: Contradictions */}
      {activeTab === 'contradictions' && (
        <div className="space-y-4">
          {contradictions.map(c => (
            <div key={c.governance_record_id} className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-3">
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-2 border-b border-slate-800 pb-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs text-amber-400 font-bold">{c.contradiction_id}</span>
                    <span className="px-2 py-0.5 rounded bg-slate-800 text-xs font-mono text-indigo-300">
                      {c.status}
                    </span>
                    {c.explanation_category && (
                      <span className="px-2 py-0.5 rounded bg-slate-800 text-[10px] font-mono text-emerald-400">
                        {c.explanation_category}
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-slate-300 mt-1">{c.explanation_notes || 'No explanation recorded yet.'}</p>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => setExplainModal({ open: true, ctdId: c.contradiction_id, category: 'ASSET_MODIFICATION', notes: '' })}
                    disabled={actionLoading}
                    className="px-2.5 py-1 text-xs bg-slate-800 hover:bg-slate-700 text-slate-200 rounded border border-slate-700 transition"
                  >
                    Explain Discrepancy
                  </button>
                  <button
                    onClick={() => handleResolveContradiction(c.contradiction_id)}
                    disabled={actionLoading}
                    className="px-2.5 py-1 text-xs bg-emerald-900/60 hover:bg-emerald-800 text-emerald-200 rounded border border-emerald-700 transition"
                  >
                    Resolve
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Tab: Decisions Audit Log */}
      {activeTab === 'decisions' && (
        <div className="space-y-4">
          <div className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="bg-slate-800/80 text-slate-400 uppercase text-[10px] tracking-wider font-semibold">
                <tr>
                  <th className="py-2.5 px-3">Decision ID</th>
                  <th className="py-2.5 px-3">Action Type</th>
                  <th className="py-2.5 px-3">Target ID</th>
                  <th className="py-2.5 px-3">Operator</th>
                  <th className="py-2.5 px-3">Rationale</th>
                  <th className="py-2.5 px-3">Audit Hash</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-mono">
                {decisions.map(d => (
                  <tr key={d.decision_id} className="hover:bg-slate-800/40 transition">
                    <td className="py-2 px-3 text-indigo-300">{d.decision_id}</td>
                    <td className="py-2 px-3 text-emerald-400 font-semibold">{d.action_type}</td>
                    <td className="py-2 px-3 text-slate-200">{d.target_id}</td>
                    <td className="py-2 px-3 text-slate-400">{d.operator_id}</td>
                    <td className="py-2 px-3 font-sans text-slate-300">{d.rationale}</td>
                    <td className="py-2 px-3 text-slate-500 text-[10px]">{d.audit_hash?.slice(0, 14)}...</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab: Quality Trends */}
      {activeTab === 'trends' && (
        <div className="space-y-4">
          <div className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="bg-slate-800/80 text-slate-400 uppercase text-[10px] tracking-wider font-semibold">
                <tr>
                  <th className="py-2.5 px-3">Snapshot ID</th>
                  <th className="py-2.5 px-3">Timestamp</th>
                  <th className="py-2.5 px-3">Quality Score</th>
                  <th className="py-2.5 px-3">Compliant</th>
                  <th className="py-2.5 px-3">Assessed</th>
                  <th className="py-2.5 px-3">Flagged Issues</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-mono">
                {trends.map(s => (
                  <tr key={s.snapshot_id} className="hover:bg-slate-800/40 transition">
                    <td className="py-2 px-3 text-indigo-300">{s.snapshot_id}</td>
                    <td className="py-2 px-3 text-slate-400">{s.timestamp?.slice(0, 19)}</td>
                    <td className="py-2 px-3 text-emerald-400 font-bold">{s.overall_quality_score?.toFixed(1)}%</td>
                    <td className="py-2 px-3">
                      <span className={`px-2 py-0.5 rounded text-[10px] ${s.is_governance_compliant ? 'bg-emerald-950 text-emerald-300' : 'bg-rose-950 text-rose-300'}`}>
                        {s.is_governance_compliant ? 'YES' : 'NO'}
                      </span>
                    </td>
                    <td className="py-2 px-3 text-slate-300">{s.total_assessed}</td>
                    <td className="py-2 px-3 text-amber-300">{s.flagged_count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Explanation Modal */}
      {explainModal.open && (
        <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-slate-900 border border-slate-700 rounded-xl p-5 max-w-lg w-full space-y-4">
            <h3 className="text-sm font-bold text-slate-100 flex items-center gap-2">
              <span>⚖️</span> Document Contradiction Explanation
            </h3>
            <p className="text-xs text-slate-400">
              Contradiction ID: <span className="font-mono text-indigo-300">{explainModal.ctdId}</span>
            </p>
            <form onSubmit={handleExplainContradictionSubmit} className="space-y-3">
              <div>
                <label className="block text-[11px] font-medium text-slate-300 mb-1">Explanation Category:</label>
                <select
                  value={explainModal.category}
                  onChange={(e) => setExplainModal({ ...explainModal, category: e.target.value })}
                  className="w-full bg-slate-800 border border-slate-700 text-xs text-slate-200 rounded-lg p-2"
                >
                  <option value="ASSET_MODIFICATION">Asset Modified Between Observations</option>
                  <option value="DIFFERENT_AUTH_CONTEXT">Different Authentication Contexts</option>
                  <option value="ENVIRONMENT_VARIATION">Environment Variation (Staging vs Prod)</option>
                  <option value="CAPTURE_TIME_DISCREPANCY">Evidence Captured at Different Times</option>
                  <option value="INCORRECT_ENTITY_RESOLUTION">Incorrect Entity Resolution</option>
                  <option value="FALSE_ALARM">False Alarm / Tool Artifact</option>
                  <option value="ACTUAL_INCONSISTENCY">Actual Inconsistent Vulnerability Validation</option>
                </select>
              </div>
              <div>
                <label className="block text-[11px] font-medium text-slate-300 mb-1">Operator Notes / Rationale:</label>
                <textarea
                  rows={3}
                  required
                  value={explainModal.notes}
                  onChange={(e) => setExplainModal({ ...explainModal, notes: e.target.value })}
                  placeholder="Detail why observations differed (e.g. SNI banner differed from raw IP)..."
                  className="w-full bg-slate-800 border border-slate-700 text-xs text-slate-200 rounded-lg p-2"
                />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setExplainModal({ open: false, ctdId: '', category: 'ASSET_MODIFICATION', notes: '' })}
                  className="px-3 py-1.5 text-xs text-slate-300 hover:bg-slate-800 rounded-lg"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={actionLoading}
                  className="px-4 py-1.5 text-xs bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg font-medium"
                >
                  Save Explanation
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
