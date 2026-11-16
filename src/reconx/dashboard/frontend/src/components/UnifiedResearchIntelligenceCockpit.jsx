/**
 * Unified Research Intelligence, Cross-Domain Correlation & Knowledge-Driven Discovery Cockpit (Stage 388)
 *
 * Stage Identifier: HZN-388-RESEARCH-INTELLIGENCE
 * Safety Invariant: HZN-388-NO-IMPLICIT-EXECUTION-RESEARCH-INTEL
 * Strict Sandbox: max_offline_requests_budget = 0
 */

import React, { useState, useEffect } from 'react';
import {
  fetchResearchIntelligenceStatus,
  fetchResearchIntelligenceOverview,
  fetchResolvedEntities,
  fetchResolutionCandidates,
  reviewResolutionCandidate,
  fetchCrossDomainRelationships,
  fetchVulnerabilityChains,
  fetchContradictions,
  reviewContradiction,
  fetchResearchInsights,
  reviewResearchInsight,
  queryHistoricalResearch
} from '../api/researchIntelligence';

export default function UnifiedResearchIntelligenceCockpit() {
  const [activeTab, setActiveTab] = useState('overview'); // overview, entities, relationships, chains, contradictions, insights, history
  const [statusMeta, setStatusMeta] = useState(null);
  const [overview, setOverview] = useState(null);
  const [entities, setEntities] = useState([]);
  const [candidates, setCandidates] = useState([]);
  const [relationships, setRelationships] = useState([]);
  const [chains, setChains] = useState([]);
  const [contradictions, setContradictions] = useState([]);
  const [insights, setInsights] = useState([]);
  const [historyResults, setHistoryResults] = useState([]);
  const [historyFilter, setHistoryFilter] = useState({ asset: '', technology: '', category: '' });

  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [filterQuery, setFilterQuery] = useState('');
  const [selectedEntity, setSelectedEntity] = useState(null);

  const loadData = async () => {
    setLoading(true);
    try {
      const [meta, ov, entList, candList, relList, chnList, ctdList, insList] = await Promise.all([
        fetchResearchIntelligenceStatus(),
        fetchResearchIntelligenceOverview(),
        fetchResolvedEntities(),
        fetchResolutionCandidates(),
        fetchCrossDomainRelationships(),
        fetchVulnerabilityChains(),
        fetchContradictions(),
        fetchResearchInsights()
      ]);
      setStatusMeta(meta);
      setOverview(ov);
      setEntities(entList);
      setCandidates(candList);
      setRelationships(relList);
      setChains(chnList);
      setContradictions(ctdList);
      setInsights(insList);
    } catch (err) {
      console.error('[Stage388] Failed to load research intelligence data:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleReviewCandidate = async (candidateId, decision) => {
    setActionLoading(true);
    try {
      await reviewResolutionCandidate(candidateId, decision, 'Operator reviewed via Cockpit UI');
      await loadData();
    } catch (err) {
      alert(`Candidate review failed: ${err.message}`);
    } finally {
      setActionLoading(false);
    }
  };

  const handleReviewContradiction = async (contradictionId, status) => {
    setActionLoading(true);
    try {
      await reviewContradiction(contradictionId, status, 'Operator reviewed via Cockpit UI');
      await loadData();
    } catch (err) {
      alert(`Contradiction review failed: ${err.message}`);
    } finally {
      setActionLoading(false);
    }
  };

  const handleReviewInsight = async (insightId, decision) => {
    setActionLoading(true);
    try {
      await reviewResearchInsight(insightId, decision, 'Operator reviewed via Cockpit UI');
      await loadData();
    } catch (err) {
      alert(`Insight review failed: ${err.message}`);
    } finally {
      setActionLoading(false);
    }
  };

  const handleRunHistoryQuery = async (e) => {
    if (e) e.preventDefault();
    setActionLoading(true);
    try {
      const res = await queryHistoricalResearch(historyFilter);
      setHistoryResults(res);
    } catch (err) {
      alert(`History query failed: ${err.message}`);
    } finally {
      setActionLoading(false);
    }
  };

  if (loading && !overview) {
    return (
      <div className="flex items-center justify-center p-12 text-slate-400">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-500 mr-3"></div>
        <span>Loading Unified Research Intelligence Ecosystem...</span>
      </div>
    );
  }

  const filteredEntities = entities.filter(e => {
    if (!filterQuery) return true;
    const q = filterQuery.toLowerCase();
    return (
      e.canonical_name?.toLowerCase().includes(q) ||
      e.entity_id?.toLowerCase().includes(q) ||
      e.entity_type?.toLowerCase().includes(q) ||
      (e.aliases && e.aliases.some(a => a.toLowerCase().includes(q)))
    );
  });

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-lg flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-3">
            <h2 className="text-xl font-bold text-slate-100 flex items-center gap-2">
              <span className="text-indigo-400">⚡</span> Unified Research Intelligence Cockpit
            </h2>
            <span className="text-xs px-2.5 py-0.5 rounded-full font-mono bg-indigo-950/80 text-indigo-300 border border-indigo-800/60">
              Stage 388 · HZN-388
            </span>
            <span className="text-xs px-2.5 py-0.5 rounded-full font-mono bg-emerald-950/80 text-emerald-300 border border-emerald-800/60">
              max_offline_requests_budget = 0
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Cross-domain entity resolution, relationship discovery, vulnerability chains, contradiction analysis, and knowledge-driven research insights.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={loadData}
            disabled={actionLoading || loading}
            className="px-3 py-1.5 text-xs bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-lg border border-slate-700 transition flex items-center gap-1.5"
          >
            <span>↻</span> Refresh Intelligence
          </button>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex flex-wrap border-b border-slate-800 gap-2">
        {[
          { id: 'overview', label: 'Ecosystem Overview', icon: '📊' },
          { id: 'entities', label: `Resolved Entities (${entities.length})`, icon: '🏷️' },
          { id: 'relationships', label: `Cross-Domain Graph (${relationships.length})`, icon: '🕸️' },
          { id: 'chains', label: `Vulnerability Chains (${chains.length})`, icon: '🔗' },
          { id: 'contradictions', label: `Contradictions (${contradictions.length})`, icon: '⚖️' },
          { id: 'insights', label: `Research Insights (${insights.length})`, icon: '💡' },
          { id: 'history', label: 'Temporal Intelligence', icon: '⏳' }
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
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-3.5">
              <div className="text-[11px] text-slate-400 font-medium">Indexed Entities</div>
              <div className="text-xl font-bold text-slate-100 mt-1">{overview?.total_indexed_entities ?? 0}</div>
              <div className="text-[10px] text-indigo-400 mt-1">{candidates.length} review candidates</div>
            </div>
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-3.5">
              <div className="text-[11px] text-slate-400 font-medium">Cross-Domain Rels</div>
              <div className="text-xl font-bold text-slate-100 mt-1">{overview?.total_relationships ?? 0}</div>
              <div className="text-[10px] text-emerald-400 mt-1">{overview?.verified_relationships_count ?? 0} verified</div>
            </div>
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-3.5">
              <div className="text-[11px] text-slate-400 font-medium">Vuln Chains</div>
              <div className="text-xl font-bold text-rose-400 mt-1">{overview?.vulnerability_chains_count ?? 0}</div>
              <div className="text-[10px] text-slate-400 mt-1">Multi-step composite</div>
            </div>
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-3.5">
              <div className="text-[11px] text-slate-400 font-medium">Contradictions</div>
              <div className="text-xl font-bold text-amber-400 mt-1">{overview?.open_contradictions_count ?? 0}</div>
              <div className="text-[10px] text-slate-400 mt-1">Divergent telemetry</div>
            </div>
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-3.5">
              <div className="text-[11px] text-slate-400 font-medium">Research Insights</div>
              <div className="text-xl font-bold text-indigo-400 mt-1">{overview?.research_insights_count ?? 0}</div>
              <div className="text-[10px] text-slate-400 mt-1">Proactive discoveries</div>
            </div>
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-3.5">
              <div className="text-[11px] text-slate-400 font-medium">Historical Records</div>
              <div className="text-xl font-bold text-slate-100 mt-1">{overview?.relevant_historical_investigations_count ?? 0}</div>
              <div className="text-[10px] text-slate-400 mt-1">Across sessions</div>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
              <h3 className="text-sm font-semibold text-slate-200 mb-3 flex items-center gap-2">
                <span>🏷️</span> Entity Distribution by Domain Type
              </h3>
              <div className="space-y-2">
                {overview?.entity_counts_by_type && Object.entries(overview.entity_counts_by_type).map(([etype, cnt]) => (
                  <div key={etype} className="flex items-center justify-between text-xs py-1 border-b border-slate-800/60">
                    <span className="text-slate-300 font-mono">{etype}</span>
                    <span className="px-2 py-0.5 rounded bg-slate-800 text-indigo-300 font-semibold">{cnt}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
              <h3 className="text-sm font-semibold text-slate-200 mb-3 flex items-center gap-2">
                <span>🕸️</span> Relationships by Predicate Type
              </h3>
              <div className="space-y-2">
                {overview?.relationship_counts_by_type && Object.entries(overview.relationship_counts_by_type).map(([rtype, cnt]) => (
                  <div key={rtype} className="flex items-center justify-between text-xs py-1 border-b border-slate-800/60">
                    <span className="text-slate-300 font-mono">{rtype}</span>
                    <span className="px-2 py-0.5 rounded bg-slate-800 text-emerald-300 font-semibold">{cnt}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tab: Entities */}
      {activeTab === 'entities' && (
        <div className="space-y-4">
          <div className="flex flex-col md:flex-row items-center justify-between gap-3 bg-slate-900/60 p-3 rounded-lg border border-slate-800">
            <input
              type="text"
              placeholder="Search entities by name, alias, or type..."
              value={filterQuery}
              onChange={(e) => setFilterQuery(e.target.value)}
              className="bg-slate-800 border border-slate-700 text-xs text-slate-200 rounded-lg px-3 py-1.5 w-full md:w-80 focus:outline-none focus:border-indigo-500"
            />
            <span className="text-xs text-slate-400">
              Showing {filteredEntities.length} of {entities.length} entities
            </span>
          </div>

          <div className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="bg-slate-800/80 text-slate-400 uppercase text-[10px] tracking-wider font-semibold">
                <tr>
                  <th className="py-2.5 px-3">Entity ID</th>
                  <th className="py-2.5 px-3">Domain Type</th>
                  <th className="py-2.5 px-3">Canonical Name</th>
                  <th className="py-2.5 px-3">Native Reference</th>
                  <th className="py-2.5 px-3">Aliases</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-mono">
                {filteredEntities.map(e => (
                  <tr key={e.entity_id} className="hover:bg-slate-800/40 transition">
                    <td className="py-2 px-3 text-indigo-300 font-semibold">{e.entity_id}</td>
                    <td className="py-2 px-3">
                      <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 text-[10px]">
                        {e.entity_type}
                      </span>
                    </td>
                    <td className="py-2 px-3 text-slate-100 font-sans font-medium">{e.canonical_name}</td>
                    <td className="py-2 px-3 text-slate-400">{e.native_id || '-'}</td>
                    <td className="py-2 px-3 text-emerald-400 font-sans text-[11px]">
                      {e.aliases && e.aliases.length > 0 ? e.aliases.join(', ') : '-'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {candidates.length > 0 && (
            <div className="bg-slate-900 border border-amber-900/40 rounded-xl p-4 mt-6">
              <h3 className="text-sm font-semibold text-amber-300 mb-3 flex items-center gap-2">
                <span>⚠️</span> Pending Resolution Candidates ({candidates.length})
              </h3>
              <div className="space-y-3">
                {candidates.map(c => (
                  <div key={c.candidate_id} className="bg-slate-800/60 border border-slate-700/60 rounded-lg p-3 flex flex-col md:flex-row items-start md:items-center justify-between gap-3">
                    <div>
                      <div className="text-xs font-semibold text-slate-200">
                        {c.entity_a.canonical_name} ↔ {c.entity_b.canonical_name}
                      </div>
                      <div className="text-[11px] text-slate-400 mt-0.5">
                        Tier: <span className="text-amber-400 font-mono">{c.match_tier}</span> | Confidence: {(c.confidence_score * 100).toFixed(0)}% | {c.resolution_reason}
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => handleReviewCandidate(c.candidate_id, 'CONFIRM')}
                        disabled={actionLoading}
                        className="px-2.5 py-1 text-[11px] bg-emerald-900/60 hover:bg-emerald-800 text-emerald-200 rounded border border-emerald-700 transition"
                      >
                        Confirm Match
                      </button>
                      <button
                        onClick={() => handleReviewCandidate(c.candidate_id, 'REJECT')}
                        disabled={actionLoading}
                        className="px-2.5 py-1 text-[11px] bg-rose-900/60 hover:bg-rose-800 text-rose-200 rounded border border-rose-700 transition"
                      >
                        Reject
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Tab: Relationships */}
      {activeTab === 'relationships' && (
        <div className="space-y-4">
          <div className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="bg-slate-800/80 text-slate-400 uppercase text-[10px] tracking-wider font-semibold">
                <tr>
                  <th className="py-2.5 px-3">Rel ID</th>
                  <th className="py-2.5 px-3">Source Entity</th>
                  <th className="py-2.5 px-3">Predicate</th>
                  <th className="py-2.5 px-3">Target Entity</th>
                  <th className="py-2.5 px-3">Confidence</th>
                  <th className="py-2.5 px-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {relationships.map(r => (
                  <tr key={r.relationship_id} className="hover:bg-slate-800/40 transition">
                    <td className="py-2 px-3 text-indigo-300 font-mono">{r.relationship_id}</td>
                    <td className="py-2 px-3 font-medium text-slate-200">
                      {r.source_entity.canonical_name} <span className="text-[10px] text-slate-500 font-mono">({r.source_entity.entity_type})</span>
                    </td>
                    <td className="py-2 px-3">
                      <span className="px-2 py-0.5 rounded bg-slate-800 text-indigo-400 font-mono text-[10px]">
                        {r.relationship_type}
                      </span>
                    </td>
                    <td className="py-2 px-3 font-medium text-slate-200">
                      {r.target_entity.canonical_name} <span className="text-[10px] text-slate-500 font-mono">({r.target_entity.entity_type})</span>
                    </td>
                    <td className="py-2 px-3 font-mono text-amber-300">
                      {(r.confidence_score * 100).toFixed(0)}%
                    </td>
                    <td className="py-2 px-3">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-mono ${
                        r.review_status === 'CONFIRMED' || r.review_status === 'VERIFIED'
                          ? 'bg-emerald-950 text-emerald-400 border border-emerald-800/60'
                          : 'bg-slate-800 text-slate-300'
                      }`}>
                        {r.review_status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab: Chains */}
      {activeTab === 'chains' && (
        <div className="space-y-4">
          {chains.map(chain => (
            <div key={chain.chain_id} className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-3">
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-2 border-b border-slate-800 pb-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs text-rose-400 font-bold">{chain.chain_id}</span>
                    <h3 className="text-sm font-semibold text-slate-100">{chain.title}</h3>
                  </div>
                  <p className="text-xs text-slate-400 mt-1">{chain.composite_impact}</p>
                </div>
                <div className="flex items-center gap-2">
                  <span className={`px-2 py-0.5 rounded text-[10px] font-mono uppercase font-bold ${
                    chain.severity === 'critical' ? 'bg-rose-950 text-rose-300 border border-rose-800' :
                    chain.severity === 'high' ? 'bg-amber-950 text-amber-300 border border-amber-800' :
                    'bg-slate-800 text-slate-300'
                  }`}>
                    {chain.severity}
                  </span>
                  <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-slate-800 text-indigo-300">
                    {chain.verification_status}
                  </span>
                </div>
              </div>

              <div className="space-y-2">
                <div className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">Chain Sequence Steps:</div>
                <div className="grid grid-cols-1 gap-2">
                  {chain.steps?.map((step, idx) => (
                    <div key={idx} className="bg-slate-800/60 border border-slate-700/60 rounded-lg p-2.5 flex items-start gap-3">
                      <span className="px-2 py-0.5 rounded bg-indigo-950 text-indigo-300 font-mono text-xs font-bold">
                        Step {step.step_number || idx + 1}
                      </span>
                      <div className="text-xs">
                        <div className="text-slate-200 font-medium">{step.description}</div>
                        <div className="text-[11px] text-slate-400 mt-0.5 font-mono">
                          {step.source_entity?.canonical_name} ➔ {step.target_entity?.canonical_name}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {chain.recommended_investigation_playbook && (
                <div className="text-[11px] text-slate-400 bg-slate-800/40 p-2 rounded flex items-center justify-between">
                  <span>Recommended Investigation Playbook:</span>
                  <span className="font-mono text-indigo-300 font-semibold">{chain.recommended_investigation_playbook}</span>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Tab: Contradictions */}
      {activeTab === 'contradictions' && (
        <div className="space-y-4">
          {contradictions.map(ctd => (
            <div key={ctd.contradiction_id} className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-3">
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-2 border-b border-slate-800 pb-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs text-amber-400 font-bold">{ctd.contradiction_id}</span>
                    <span className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold ${
                      ctd.severity === 'HIGH' ? 'bg-rose-950 text-rose-300 border border-rose-800' :
                      ctd.severity === 'MEDIUM' ? 'bg-amber-950 text-amber-300 border border-amber-800' :
                      'bg-slate-800 text-slate-300'
                    }`}>
                      {ctd.severity}
                    </span>
                    <span className="text-xs text-slate-400 font-mono">Status: {ctd.status}</span>
                  </div>
                  <p className="text-xs text-slate-200 mt-1">{ctd.description}</p>
                </div>
                <div className="flex items-center gap-1.5">
                  <button
                    onClick={() => handleReviewContradiction(ctd.contradiction_id, 'CONFIRM_ACCURATE')}
                    disabled={actionLoading}
                    className="px-2 py-1 text-[11px] bg-slate-800 hover:bg-slate-700 text-slate-300 rounded border border-slate-700"
                  >
                    Confirm Accurate
                  </button>
                  <button
                    onClick={() => handleReviewContradiction(ctd.contradiction_id, 'RESOLVED')}
                    disabled={actionLoading}
                    className="px-2 py-1 text-[11px] bg-emerald-900/60 hover:bg-emerald-800 text-emerald-200 rounded border border-emerald-700"
                  >
                    Resolve
                  </button>
                </div>
              </div>

              {ctd.divergent_observations && ctd.divergent_observations.length > 0 && (
                <div className="space-y-1.5">
                  <div className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">Divergent Observations:</div>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                    {ctd.divergent_observations.map((obs, idx) => (
                      <div key={idx} className="bg-slate-800/40 p-2 rounded text-xs border border-slate-700/40 font-mono">
                        <div className="text-indigo-300">{obs.source || 'Observation ' + (idx + 1)}</div>
                        <div className="text-slate-300 mt-0.5">{JSON.stringify(obs)}</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {ctd.recommended_resolution && (
                <div className="text-xs text-emerald-400 bg-emerald-950/30 border border-emerald-900/40 p-2.5 rounded">
                  <span className="font-semibold text-emerald-300">Resolution Recommendation: </span>
                  {ctd.recommended_resolution}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Tab: Insights */}
      {activeTab === 'insights' && (
        <div className="space-y-4">
          {insights.map(ins => (
            <div key={ins.insight_id} className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-3">
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-2 border-b border-slate-800 pb-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs text-indigo-400 font-bold">{ins.insight_id}</span>
                    <h3 className="text-sm font-semibold text-slate-100">{ins.title}</h3>
                    <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-slate-800 text-slate-300">
                      {ins.category}
                    </span>
                  </div>
                  <p className="text-xs text-slate-400 mt-1">{ins.summary}</p>
                </div>
                <div className="flex items-center gap-2">
                  <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-indigo-950 text-indigo-300 border border-indigo-800">
                    Confidence: {(ins.confidence_score * 100).toFixed(0)}%
                  </span>
                  <button
                    onClick={() => handleReviewInsight(ins.insight_id, 'ACCEPT')}
                    disabled={actionLoading}
                    className="px-2.5 py-1 text-[11px] bg-emerald-900/60 hover:bg-emerald-800 text-emerald-200 rounded border border-emerald-700"
                  >
                    Accept
                  </button>
                  <button
                    onClick={() => handleReviewInsight(ins.insight_id, 'REJECT')}
                    disabled={actionLoading}
                    className="px-2.5 py-1 text-[11px] bg-rose-900/60 hover:bg-rose-800 text-rose-200 rounded border border-rose-700"
                  >
                    Reject
                  </button>
                </div>
              </div>

              {ins.suggested_actions && ins.suggested_actions.length > 0 && (
                <div className="space-y-1">
                  <div className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">Suggested Actions:</div>
                  <ul className="list-disc list-inside text-xs text-slate-300 space-y-1">
                    {ins.suggested_actions.map((act, idx) => (
                      <li key={idx}>{act}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Tab: Temporal History */}
      {activeTab === 'history' && (
        <div className="space-y-4">
          <form onSubmit={handleRunHistoryQuery} className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex flex-col md:flex-row items-center gap-3">
            <input
              type="text"
              placeholder="Filter asset (e.g. api.target.com)"
              value={historyFilter.asset}
              onChange={(e) => setHistoryFilter({ ...historyFilter, asset: e.target.value })}
              className="bg-slate-800 border border-slate-700 text-xs text-slate-200 rounded-lg px-3 py-1.5 w-full md:w-48"
            />
            <input
              type="text"
              placeholder="Filter tech (e.g. nginx, redis)"
              value={historyFilter.technology}
              onChange={(e) => setHistoryFilter({ ...historyFilter, technology: e.target.value })}
              className="bg-slate-800 border border-slate-700 text-xs text-slate-200 rounded-lg px-3 py-1.5 w-full md:w-48"
            />
            <input
              type="text"
              placeholder="Filter category (e.g. injection, auth)"
              value={historyFilter.category}
              onChange={(e) => setHistoryFilter({ ...historyFilter, category: e.target.value })}
              className="bg-slate-800 border border-slate-700 text-xs text-slate-200 rounded-lg px-3 py-1.5 w-full md:w-48"
            />
            <button
              type="submit"
              disabled={actionLoading}
              className="px-4 py-1.5 text-xs bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg font-medium transition"
            >
              Query Historical Intelligence
            </button>
          </form>

          {historyResults.length > 0 ? (
            <div className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900">
              <table className="w-full text-left text-xs text-slate-300">
                <thead className="bg-slate-800/80 text-slate-400 uppercase text-[10px] tracking-wider font-semibold">
                  <tr>
                    <th className="py-2.5 px-3">Record ID</th>
                    <th className="py-2.5 px-3">Type</th>
                    <th className="py-2.5 px-3">Asset</th>
                    <th className="py-2.5 px-3">Title / Target</th>
                    <th className="py-2.5 px-3">Age</th>
                    <th className="py-2.5 px-3">Freshness</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 font-mono">
                  {historyResults.map((r, idx) => (
                    <tr key={idx} className="hover:bg-slate-800/40 transition">
                      <td className="py-2 px-3 text-indigo-300">{r.record_id || '-'}</td>
                      <td className="py-2 px-3">{r.source_type || '-'}</td>
                      <td className="py-2 px-3 font-sans text-slate-200">{r.asset_name || '-'}</td>
                      <td className="py-2 px-3 font-sans text-slate-300">{r.title || '-'}</td>
                      <td className="py-2 px-3 text-amber-300">{r.age_days ? `${r.age_days}d` : '-'}</td>
                      <td className="py-2 px-3">
                        <span className="px-2 py-0.5 rounded bg-slate-800 text-emerald-300 text-[10px]">
                          {r.freshness_rating || 'CURRENT'}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="text-center py-10 text-slate-500 text-xs">
              Use the filters above and query historical investigations, vulnerabilities, and telemetry across Horizon sessions.
            </div>
          )}
        </div>
      )}
    </div>
  );
}
