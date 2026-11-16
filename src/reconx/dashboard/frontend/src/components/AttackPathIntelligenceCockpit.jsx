import React, { useState, useEffect } from 'react';
import {
  getStage393Status,
  getExposureOverview,
  listAttackPaths,
  getAttackPathDetail,
  triggerDiscoveryCycle,
  getExposureGraph,
  listRemediations,
  listHypothesisBridges,
} from '../api/attackPathIntelligence';

export default function AttackPathIntelligenceCockpit() {
  const [activeTab, setActiveTab] = useState('overview');
  const [status, setStatus] = useState(null);
  const [overview, setOverview] = useState(null);
  const [paths, setPaths] = useState([]);
  const [selectedPath, setSelectedPath] = useState(null);
  const [graphData, setGraphData] = useState(null);
  const [remediations, setRemediations] = useState([]);
  const [hypothesisBridges, setHypothesisBridges] = useState([]);
  const [loading, setLoading] = useState(true);
  const [discovering, setDiscovering] = useState(false);
  const [filterTier, setFilterTier] = useState('ALL');

  useEffect(() => {
    loadAllData();
  }, []);

  async function loadAllData() {
    setLoading(true);
    try {
      const [statusRes, overviewRes, pathsRes, graphRes, remRes, bridgesRes] = await Promise.all([
        getStage393Status(),
        getExposureOverview(),
        listAttackPaths(),
        getExposureGraph(),
        listRemediations(),
        listHypothesisBridges(),
      ]);
      setStatus(statusRes);
      setOverview(overviewRes);
      setPaths(pathsRes);
      if (pathsRes.length > 0) {
        setSelectedPath(pathsRes[0]);
      }
      setGraphData(graphRes);
      setRemediations(remRes);
      setHypothesisBridges(bridgesRes);
    } catch (err) {
      console.error('Failed to load attack path intelligence data:', err);
    } finally {
      setLoading(false);
    }
  }

  async function handleTriggerDiscovery() {
    setDiscovering(true);
    try {
      await triggerDiscoveryCycle();
      await loadAllData();
    } catch (err) {
      console.error('Discovery cycle failed:', err);
    } finally {
      setDiscovering(false);
    }
  }

  const filteredPaths = paths.filter((p) => {
    if (filterTier === 'ALL') return true;
    return p.feasibility_tier === filterTier;
  });

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 text-slate-100 shadow-2xl">
      {/* Header Banner */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center pb-6 border-b border-slate-800 gap-4">
        <div>
          <div className="flex items-center gap-3">
            <span className="px-2.5 py-0.5 text-xs font-semibold rounded-full bg-red-950 text-red-400 border border-red-800">
              STAGE 393
            </span>
            <span className="px-2.5 py-0.5 text-xs font-semibold rounded-full bg-emerald-950 text-emerald-400 border border-emerald-800">
              {status?.status || 'OPERATIONAL'}
            </span>
            <span className="px-2.5 py-0.5 text-xs font-mono rounded bg-slate-800 text-slate-300">
              HZN-393-ATTACK-PATH
            </span>
          </div>
          <h2 className="text-2xl font-bold mt-2 text-white">
            Advanced Attack-Path Intelligence & Exposure Graph Cockpit
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Safety Invariant:{' '}
            <code className="text-amber-400">HZN-393-NO-IMPLICIT-EXECUTION-ATTACK-PATH</code> | Offline
            Budget:{' '}
            <code className="text-emerald-400">max_offline_requests_budget = 0</code>
          </p>
        </div>

        <button
          onClick={handleTriggerDiscovery}
          disabled={discovering}
          className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white font-medium text-sm rounded-lg transition-colors shadow-md flex items-center gap-2"
        >
          {discovering ? 'Analyzing Graph...' : 'Re-run Discovery Cycle'}
        </button>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-6 gap-3 my-6">
        <div className="bg-slate-800/60 p-3 rounded-lg border border-slate-700/60">
          <p className="text-xs text-slate-400 uppercase font-medium">Nodes</p>
          <p className="text-2xl font-bold text-slate-100">{overview?.total_nodes ?? 0}</p>
        </div>
        <div className="bg-slate-800/60 p-3 rounded-lg border border-slate-700/60">
          <p className="text-xs text-slate-400 uppercase font-medium">Edges</p>
          <p className="text-2xl font-bold text-cyan-400">
            {overview?.total_relationships ?? 0}{' '}
            <span className="text-xs text-slate-400 font-normal">
              ({overview?.inferred_relationships ?? 0} inf)
            </span>
          </p>
        </div>
        <div className="bg-slate-800/60 p-3 rounded-lg border border-slate-700/60">
          <p className="text-xs text-slate-400 uppercase font-medium">Paths Discovered</p>
          <p className="text-2xl font-bold text-amber-400">
            {overview?.total_paths_discovered ?? 0}
          </p>
        </div>
        <div className="bg-slate-800/60 p-3 rounded-lg border border-slate-700/60">
          <p className="text-xs text-slate-400 uppercase font-medium">Active Paths</p>
          <p className="text-2xl font-bold text-emerald-400">{overview?.active_paths_count ?? 0}</p>
        </div>
        <div className="bg-slate-800/60 p-3 rounded-lg border border-slate-700/60">
          <p className="text-xs text-slate-400 uppercase font-medium">Max Risk Score</p>
          <p className="text-2xl font-bold text-rose-500">
            {overview?.highest_risk_score != null ? overview.highest_risk_score.toFixed(1) : '0.0'}
          </p>
        </div>
        <div className="bg-slate-800/60 p-3 rounded-lg border border-slate-700/60">
          <p className="text-xs text-slate-400 uppercase font-medium">Avg Risk Score</p>
          <p className="text-2xl font-bold text-orange-400">
            {overview?.average_risk_score != null ? overview.average_risk_score.toFixed(1) : '0.0'}
          </p>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex border-b border-slate-800 space-x-4 mb-6">
        {[
          { id: 'overview', label: '1. Overview & Topology' },
          { id: 'paths', label: '2. Attack Paths & Trajectories' },
          { id: 'chains', label: '3. Trust Boundaries & Chains' },
          { id: 'remediations', label: '4. Choke Points & Remediations' },
          { id: 'hypotheses', label: '5. Stage 392 Reasoning Bridges' },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`pb-3 text-sm font-medium transition-colors border-b-2 ${
              activeTab === tab.id
                ? 'border-indigo-500 text-indigo-400'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab 1: Overview & Topology */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="bg-slate-800/40 border border-slate-700/50 rounded-lg p-5">
              <h3 className="text-base font-semibold text-slate-200 mb-3">
                Exposure Nodes by Category (15 Canonical Types)
              </h3>
              <div className="space-y-2">
                {overview?.node_counts_by_type &&
                  Object.entries(overview.node_counts_by_type).map(([type, count]) => (
                    <div key={type} className="flex justify-between items-center text-sm py-1 border-b border-slate-800">
                      <span className="text-slate-300 font-mono text-xs">{type}</span>
                      <span className="font-semibold text-indigo-400 bg-indigo-950/60 px-2 py-0.5 rounded text-xs">
                        {count} nodes
                      </span>
                    </div>
                  ))}
              </div>
            </div>

            <div className="bg-slate-800/40 border border-slate-700/50 rounded-lg p-5">
              <h3 className="text-base font-semibold text-slate-200 mb-3">
                Relationships by Type (13 Canonical Types)
              </h3>
              <div className="space-y-2">
                {overview?.relationship_counts_by_type &&
                  Object.entries(overview.relationship_counts_by_type).map(([rel, count]) => (
                    <div key={rel} className="flex justify-between items-center text-sm py-1 border-b border-slate-800">
                      <span className="text-slate-300 font-mono text-xs">{rel}</span>
                      <span className="font-semibold text-cyan-400 bg-cyan-950/60 px-2 py-0.5 rounded text-xs">
                        {count} edges
                      </span>
                    </div>
                  ))}
              </div>
            </div>
          </div>

          <div className="bg-slate-800/40 border border-slate-700/50 rounded-lg p-5">
            <h3 className="text-base font-semibold text-slate-200 mb-3">
              Observed vs. Inferred Boundary Enforcement
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs text-slate-300">
              <div className="bg-slate-900/60 p-3 rounded border border-emerald-900/40">
                <p className="font-bold text-emerald-400 mb-1">
                  Observed Edges ({overview?.observed_relationships ?? 0})
                </p>
                <p>
                  Directly substantiated by telemetry, verified findings, or cryptographic evidence
                  hashes. Confidence = 1.0.
                </p>
              </div>
              <div className="bg-slate-900/60 p-3 rounded border border-amber-900/40">
                <p className="font-bold text-amber-400 mb-1">
                  Inferred Edges ({overview?.inferred_relationships ?? 0})
                </p>
                <p>
                  Deduced via structural rules with explicit inference IDs and bounded confidence.
                  Never silently converted into facts.
                </p>
              </div>
              <div className="bg-slate-900/60 p-3 rounded border border-rose-900/40">
                <p className="font-bold text-rose-400 mb-1">Contradiction Override</p>
                <p>
                  Any contradicted relationship or patched entity forces path risk score strictly
                  to 0.0.
                </p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tab 2: Attack Paths & Trajectories */}
      {activeTab === 'paths' && (
        <div className="grid grid-cols-1 md:grid-cols-12 gap-6">
          {/* Path List Column */}
          <div className="md:col-span-5 space-y-3">
            <div className="flex justify-between items-center mb-2">
              <span className="text-xs uppercase font-bold text-slate-400">
                Discovered Paths ({filteredPaths.length})
              </span>
              <select
                value={filterTier}
                onChange={(e) => setFilterTier(e.target.value)}
                className="bg-slate-800 text-xs text-slate-200 border border-slate-700 rounded px-2 py-1"
              >
                <option value="ALL">All Tiers</option>
                <option value="SUPPORTED">SUPPORTED</option>
                <option value="PLAUSIBLE">PLAUSIBLE</option>
                <option value="UNCERTAIN">UNCERTAIN</option>
                <option value="CONTRADICTED">CONTRADICTED</option>
              </select>
            </div>

            <div className="space-y-2 max-h-[600px] overflow-y-auto pr-1">
              {filteredPaths.map((p) => {
                const isSelected = selectedPath?.path_id === p.path_id;
                const risk = p.risk_assessment?.overall_risk_score ?? 0;
                return (
                  <div
                    key={p.path_id}
                    onClick={() => setSelectedPath(p)}
                    className={`p-3 rounded-lg border cursor-pointer transition-all ${
                      isSelected
                        ? 'bg-indigo-950/40 border-indigo-500 shadow-md'
                        : 'bg-slate-800/40 border-slate-700/60 hover:bg-slate-800/70'
                    }`}
                  >
                    <div className="flex justify-between items-start">
                      <span className="font-mono text-xs font-bold text-indigo-400">
                        {p.path_id}
                      </span>
                      <span
                        className={`text-xs font-bold px-2 py-0.5 rounded ${
                          risk >= 70
                            ? 'bg-rose-950 text-rose-400'
                            : risk >= 40
                            ? 'bg-amber-950 text-amber-400'
                            : 'bg-emerald-950 text-emerald-400'
                        }`}
                      >
                        Risk: {risk.toFixed(1)}
                      </span>
                    </div>
                    <p className="text-xs text-slate-200 font-medium mt-1 truncate">{p.title}</p>
                    <div className="flex gap-2 mt-2 text-[10px] text-slate-400">
                      <span className="bg-slate-900 px-1.5 py-0.5 rounded">
                        {p.hop_count} hops
                      </span>
                      <span className="bg-slate-900 px-1.5 py-0.5 rounded text-cyan-400">
                        {p.feasibility_tier}
                      </span>
                      <span className="bg-slate-900 px-1.5 py-0.5 rounded text-slate-400">
                        {p.lifecycle_status}
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Selected Path Detail Column */}
          <div className="md:col-span-7 bg-slate-800/40 border border-slate-700/50 rounded-lg p-5">
            {selectedPath ? (
              <div className="space-y-5">
                <div>
                  <div className="flex justify-between items-start">
                    <div>
                      <h3 className="text-lg font-bold text-white">{selectedPath.title}</h3>
                      <p className="text-xs text-slate-400 font-mono mt-0.5">
                        {selectedPath.path_id} | {selectedPath.fingerprint}
                      </p>
                    </div>
                    <div className="text-right">
                      <span className="text-2xl font-black text-rose-400">
                        {selectedPath.risk_assessment?.overall_risk_score.toFixed(1)}
                      </span>
                      <span className="text-xs text-slate-400 block">/ 100 Risk</span>
                    </div>
                  </div>
                  <p className="text-xs text-slate-300 mt-2 bg-slate-900/60 p-2.5 rounded border border-slate-800">
                    {selectedPath.description}
                  </p>
                </div>

                {/* Deterministic Signature */}
                <div className="bg-slate-900/80 p-3 rounded border border-slate-800">
                  <p className="text-[10px] font-bold uppercase text-slate-400">
                    Canonical Signature (SHA-256 Verified)
                  </p>
                  <p className="text-xs font-mono text-cyan-300 break-all mt-1">
                    {selectedPath.canonical_signature}
                  </p>
                </div>

                {/* Trajectory Steps */}
                <div>
                  <h4 className="text-xs font-bold uppercase text-slate-400 mb-2">
                    Trajectory Hops ({selectedPath.steps.length})
                  </h4>
                  <div className="space-y-2">
                    {selectedPath.steps.map((s) => (
                      <div
                        key={s.step_number}
                        className="bg-slate-900/70 p-2.5 rounded border border-slate-800 flex items-start gap-3 text-xs"
                      >
                        <span className="font-bold text-indigo-400 bg-indigo-950/70 px-2 py-1 rounded">
                          Hop {s.step_number}
                        </span>
                        <div className="flex-1">
                          <p className="text-slate-200 font-medium">{s.step_description}</p>
                          <div className="flex gap-3 text-[10px] text-slate-400 mt-1">
                            <span>
                              Type: <strong className="text-slate-300">{s.relationship_type}</strong>
                            </span>
                            <span>
                              Status:{' '}
                              {s.is_inferred ? (
                                <span className="text-amber-400">
                                  INFERRED ({(s.confidence * 100).toFixed(0)}%)
                                </span>
                              ) : (
                                <span className="text-emerald-400">OBSERVED</span>
                              )}
                            </span>
                            {s.mitigating_controls.length > 0 && (
                              <span className="text-cyan-400">
                                Controls: {s.mitigating_controls.length}
                              </span>
                            )}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Risk Component Breakdown */}
                {selectedPath.risk_assessment && (
                  <div className="bg-slate-900/60 p-3 rounded border border-slate-800">
                    <h4 className="text-xs font-bold uppercase text-slate-400 mb-2">
                      Mathematical Risk Score Breakdown
                    </h4>
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-2 text-xs">
                      <div className="bg-slate-800/60 p-2 rounded">
                        <span className="text-slate-400 block text-[10px]">Finding Severity</span>
                        <span className="font-bold text-slate-100">
                          +{selectedPath.risk_assessment.finding_severity_component.toFixed(1)}
                        </span>
                      </div>
                      <div className="bg-slate-800/60 p-2 rounded">
                        <span className="text-slate-400 block text-[10px]">Asset Criticality</span>
                        <span className="font-bold text-slate-100">
                          +{selectedPath.risk_assessment.asset_criticality_component.toFixed(1)}
                        </span>
                      </div>
                      <div className="bg-slate-800/60 p-2 rounded">
                        <span className="text-slate-400 block text-[10px]">Exposure Ingress</span>
                        <span className="font-bold text-slate-100">
                          +{selectedPath.risk_assessment.exposure_level_component.toFixed(1)}
                        </span>
                      </div>
                      <div className="bg-slate-800/60 p-2 rounded">
                        <span className="text-slate-400 block text-[10px]">Evidence Factor</span>
                        <span className="font-bold text-slate-100">
                          +{selectedPath.risk_assessment.evidence_quality_component.toFixed(1)}
                        </span>
                      </div>
                      <div className="bg-slate-800/60 p-2 rounded">
                        <span className="text-slate-400 block text-[10px]">Hop Penalty</span>
                        <span className="font-bold text-slate-100">
                          -{selectedPath.risk_assessment.path_length_penalty.toFixed(1)}
                        </span>
                      </div>
                      <div className="bg-slate-800/60 p-2 rounded">
                        <span className="text-slate-400 block text-[10px]">Controls Mitigated</span>
                        <span className="font-bold text-slate-100">
                          -{selectedPath.risk_assessment.controls_mitigation_score.toFixed(1)}
                        </span>
                      </div>
                      <div className="bg-slate-800/60 p-2 rounded">
                        <span className="text-slate-400 block text-[10px]">Inference Penalty</span>
                        <span className="font-bold text-slate-100">
                          -{selectedPath.risk_assessment.inferred_uncertainty_penalty.toFixed(1)}
                        </span>
                      </div>
                      <div className="bg-slate-800/60 p-2 rounded">
                        <span className="text-slate-400 block text-[10px]">Feasibility Mult.</span>
                        <span className="font-bold text-indigo-400">
                          ×{selectedPath.risk_assessment.feasibility_multiplier.toFixed(2)}
                        </span>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <p className="text-xs text-slate-500">Select an attack path to view details</p>
            )}
          </div>
        </div>
      )}

      {/* Tab 3: Trust Boundaries & Chains */}
      {activeTab === 'chains' && (
        <div className="space-y-6">
          <div className="bg-slate-800/40 border border-slate-700/50 rounded-lg p-5">
            <h3 className="text-base font-semibold text-slate-200 mb-3">
              Trust Boundary & Security Zone Crossings
            </h3>
            <p className="text-xs text-slate-400 mb-4">
              Crossings between network perimeters, IAM roles, and authentication walls detected
              across candidate paths.
            </p>
            {selectedPath?.trust_boundary_transitions && selectedPath.trust_boundary_transitions.length > 0 ? (
              <div className="space-y-2">
                {selectedPath.trust_boundary_transitions.map((tb) => (
                  <div
                    key={tb.transition_id}
                    className="p-3 bg-slate-900/70 border border-slate-800 rounded-lg flex justify-between items-center text-xs"
                  >
                    <div>
                      <span className="font-bold text-amber-400 uppercase mr-2">{tb.boundary_type}</span>
                      <span className="text-slate-300 font-mono">
                        {tb.from_zone} &rarr; {tb.to_zone}
                      </span>
                    </div>
                    <span
                      className={`px-2 py-0.5 rounded text-[10px] font-semibold ${
                        tb.authentication_required
                          ? 'bg-rose-950 text-rose-400'
                          : 'bg-emerald-950 text-emerald-400'
                      }`}
                    >
                      {tb.authentication_required ? 'AUTH REQUIRED' : 'NO AUTH REQUIRED'}
                    </span>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-xs text-slate-500">No trust boundary crossings in selected path.</p>
            )}
          </div>

          <div className="bg-slate-800/40 border border-slate-700/50 rounded-lg p-5">
            <h3 className="text-base font-semibold text-slate-200 mb-3">
              Chained Verified Findings & Vulnerabilities
            </h3>
            <p className="text-xs text-slate-400 mb-4">
              Multi-vulnerability sequences connected across the trajectory without mutating individual finding identities.
            </p>
            {selectedPath?.vulnerability_chain && selectedPath.vulnerability_chain.length > 0 ? (
              <div className="space-y-2">
                {selectedPath.vulnerability_chain.map((vc) => (
                  <div
                    key={vc.chain_link_id}
                    className="p-3 bg-slate-900/70 border border-slate-800 rounded-lg flex justify-between items-center text-xs"
                  >
                    <div>
                      <span className="font-bold text-indigo-400 mr-2">{vc.finding_id}</span>
                      <span className="text-slate-200 font-medium">{vc.finding_title}</span>
                    </div>
                    <div className="flex gap-2">
                      <span className="bg-rose-950 text-rose-400 px-2 py-0.5 rounded font-bold">
                        {vc.severity}
                      </span>
                      <span className="bg-slate-800 text-slate-300 px-2 py-0.5 rounded font-mono">
                        CVSS {vc.cvss_score.toFixed(1)}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-xs text-slate-500">No chained vulnerabilities in selected path.</p>
            )}
          </div>
        </div>
      )}

      {/* Tab 4: Choke Points & Remediations */}
      {activeTab === 'remediations' && (
        <div className="space-y-4">
          <div className="bg-slate-800/40 border border-slate-700/50 rounded-lg p-5">
            <h3 className="text-base font-semibold text-slate-200 mb-2">
              Prioritized Defensive Choke Points ({remediations.length} Recommendations)
            </h3>
            <p className="text-xs text-slate-400 mb-4">
              Strategic mitigation recommendations targeting nodes traversed by multiple candidate attack paths to maximize risk reduction with minimal disruption.
            </p>

            <div className="space-y-3">
              {remediations.map((rem) => (
                <div
                  key={rem.recommendation_id}
                  className="p-4 bg-slate-900/80 border border-slate-800 rounded-lg flex flex-col md:flex-row justify-between items-start md:items-center gap-3 text-xs"
                >
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="bg-indigo-950 text-indigo-400 font-bold px-2 py-0.5 rounded">
                        Rank #{rem.choke_point_rank}
                      </span>
                      <span
                        className={`font-bold px-2 py-0.5 rounded ${
                          rem.priority === 'CRITICAL'
                            ? 'bg-rose-950 text-rose-400'
                            : 'bg-amber-950 text-amber-400'
                        }`}
                      >
                        {rem.priority}
                      </span>
                      <span className="text-slate-400 uppercase font-mono">{rem.mitigation_type}</span>
                    </div>
                    <h4 className="text-sm font-bold text-white">{rem.title}</h4>
                    <p className="text-slate-300">{rem.description}</p>
                    <p className="text-slate-400 text-[10px]">
                      Target Entity: <code className="text-cyan-400">{rem.target_node_name}</code>
                    </p>
                  </div>

                  <div className="text-right whitespace-nowrap bg-slate-950/60 p-3 rounded border border-slate-800">
                    <span className="text-xl font-bold text-emerald-400">
                      -{rem.estimated_risk_reduction.toFixed(0)}%
                    </span>
                    <span className="text-[10px] text-slate-400 block">Est. Risk Reduction</span>
                    <span className="text-[10px] text-indigo-400 block mt-1">
                      Breaks {rem.breaks_path_ids.length} Path(s)
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Tab 5: Stage 392 Reasoning Bridges */}
      {activeTab === 'hypotheses' && (
        <div className="space-y-4">
          <div className="bg-slate-800/40 border border-slate-700/50 rounded-lg p-5">
            <h3 className="text-base font-semibold text-slate-200 mb-2">
              Stage 392 Research Hypothesis Bridges
            </h3>
            <p className="text-xs text-slate-400 mb-4">
              Discovered attack paths translated into structured hypotheses with safe non-executing verification steps and non-executing Stage 383 experiment proposals.
            </p>

            <div className="space-y-3">
              {hypothesisBridges.map((b) => (
                <div
                  key={b.bridge_id}
                  className="p-4 bg-slate-900/80 border border-slate-800 rounded-lg space-y-2 text-xs"
                >
                  <div className="flex justify-between items-start">
                    <span className="font-mono text-indigo-400 font-bold">{b.bridge_id}</span>
                    <span className="text-[10px] text-slate-400 font-mono bg-slate-950 px-2 py-0.5 rounded">
                      Linked Path: {b.path_id}
                    </span>
                  </div>
                  <h4 className="text-sm font-bold text-white">{b.hypothesis_title}</h4>
                  <p className="text-slate-300">{b.rationale}</p>

                  <div className="bg-slate-950/60 p-2.5 rounded border border-slate-800">
                    <p className="text-[10px] font-bold uppercase text-slate-400 mb-1">
                      Non-Executing Safe Validation Steps:
                    </p>
                    <ul className="list-disc list-inside space-y-0.5 text-slate-300">
                      {b.non_executing_validation_steps.map((st, i) => (
                        <li key={i}>{st}</li>
                      ))}
                    </ul>
                  </div>

                  <p className="text-[10px] text-emerald-400 font-mono">
                    Experiment Proposal: {b.experiment_proposal_ref}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
