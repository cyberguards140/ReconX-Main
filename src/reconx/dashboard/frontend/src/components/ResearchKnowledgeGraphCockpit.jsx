/**
 * Research Knowledge Graph & Cross-Investigation Intelligence Cockpit (Stage 373).
 *
 * Provides operators with an authoritative research knowledge explorer:
 * - Bounded graph topology exploration across assets, findings, evidence, and investigations.
 * - Human-in-the-loop review of candidate cross-investigation correlation edges.
 * - Temporal change detection distinguishing confirmed mutations from missing observations.
 * - Candidate duplicate finding and common root-cause weakness clusters.
 * - Non-automated next-step research recommendations.
 *
 * Stage Identifier: HZN-373-RESEARCH-KNOWLEDGE-GRAPH
 * Safety Invariant: HZN-373-SAFE-CORRELATION-BOUNDARY
 */

import React, { useState, useEffect } from 'react';
import {
  queryKnowledgeGraph,
  reviewKnowledgeEdge,
  refreshCorrelations,
  getTemporalChanges,
  getDuplicateFindingGroups,
  getInvestigationRecommendations,
  getKnowledgeReportManifest,
  getKnowledgeReportAppendix,
} from '../api/knowledgeGraph';

export default function ResearchKnowledgeGraphCockpit({
  investigationId,
  centerNodeId,
  onNavigateNode,
}) {
  const [subgraph, setSubgraph] = useState({ nodes: [], edges: [], total_nodes: 0, total_edges: 0 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Tab state
  const [activeTab, setActiveTab] = useState('topology'); // topology, correlations, temporal, duplicates, recommendations

  // Filter & Search
  const [searchTerm, setSearchTerm] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [reviewFilter, setReviewFilter] = useState('');

  // Selected item inspection
  const [selectedNode, setSelectedNode] = useState(null);
  const [selectedEdge, setSelectedEdge] = useState(null);

  // Cross-Investigation Intelligence
  const [temporalData, setTemporalData] = useState(null);
  const [duplicateGroups, setDuplicateGroups] = useState([]);
  const [recommendations, setRecommendations] = useState([]);
  const [actionLoading, setActionLoading] = useState(false);

  // Export Modal
  const [exportData, setExportData] = useState(null);
  const [showExportModal, setShowExportModal] = useState(false);

  const fetchGraph = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await queryKnowledgeGraph({
        investigation_id: investigationId || undefined,
        center_node_id: centerNodeId || undefined,
        node_categories: categoryFilter ? [categoryFilter] : undefined,
        review_states: reviewFilter ? [reviewFilter] : undefined,
        search: searchTerm || undefined,
        limit: 100,
        max_depth: 2,
      });
      setSubgraph(res);
    } catch (err) {
      console.error('Failed to load knowledge graph:', err);
      setError('Error loading knowledge graph. Displaying local projection.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchGraph();
  }, [investigationId, centerNodeId, categoryFilter, reviewFilter, searchTerm]);

  // Load contextual intelligence when tab changes
  useEffect(() => {
    if (activeTab === 'temporal' && !temporalData) {
      getTemporalChanges(investigationId).then(setTemporalData).catch(console.warn);
    }
    if (activeTab === 'duplicates' && duplicateGroups.length === 0) {
      getDuplicateFindingGroups().then(setDuplicateGroups).catch(console.warn);
    }
    if (activeTab === 'recommendations' && recommendations.length === 0 && investigationId) {
      getInvestigationRecommendations(investigationId).then(setRecommendations).catch(console.warn);
    }
  }, [activeTab, investigationId]);

  const handleReview = async (edgeId, action) => {
    setActionLoading(true);
    try {
      await reviewKnowledgeEdge(edgeId, {
        action,
        reviewed_by: 'Operator UI',
        review_notes: `Operator decided ${action} in cockpit.`,
      });
      // Refresh current graph view
      fetchGraph();
    } catch (err) {
      alert('Failed to update edge review status: ' + err.message);
    } finally {
      setActionLoading(false);
    }
  };

  const handleRunCorrelations = async () => {
    setActionLoading(true);
    try {
      await refreshCorrelations();
      fetchGraph();
      alert('Cross-investigation correlation evaluation complete.');
    } catch (err) {
      alert('Correlation evaluation failed: ' + err.message);
    } finally {
      setActionLoading(false);
    }
  };

  const handleExport = async (format) => {
    if (!investigationId) return;
    try {
      if (format === 'manifest') {
        const data = await getKnowledgeReportManifest(investigationId);
        setExportData({ format: 'json', content: JSON.stringify(data, null, 2) });
      } else {
        const data = await getKnowledgeReportAppendix(investigationId);
        setExportData({ format: 'markdown', content: data.markdown });
      }
      setShowExportModal(true);
    } catch (err) {
      alert('Export failed: ' + err.message);
    }
  };

  const getReviewBadge = (state) => {
    switch (state) {
      case 'ACCEPTED':
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-medium bg-emerald-950 text-emerald-300 border border-emerald-800">Accepted</span>;
      case 'REJECTED':
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-medium bg-rose-950 text-rose-300 border border-rose-800">Rejected</span>;
      case 'NEEDS_REVIEW':
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-medium bg-amber-950 text-amber-300 border border-amber-800">Needs Review</span>;
      default:
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-medium bg-indigo-950 text-indigo-300 border border-indigo-800">Candidate</span>;
    }
  };

  return (
    <div className="bg-gray-950 text-gray-100 rounded-lg border border-gray-800 shadow-xl overflow-hidden flex flex-col min-h-[620px]">
      {/* Header & Invariant Callout */}
      <div className="bg-gray-900/90 border-b border-gray-800 px-6 py-4">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <span className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
                <svg className="w-5 h-5 text-indigo-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1" />
                </svg>
                Research Knowledge Graph & Cross-Investigation Intelligence
              </span>
              <span className="text-xs px-2 py-0.5 bg-indigo-950/80 text-indigo-300 border border-indigo-800 rounded font-mono">
                Stage 373
              </span>
            </div>
            <p className="text-xs text-gray-400 mt-1">
              Deterministic cross-investigation correlation, temporal mutation tracking, and evidence-grounded research discovery.
            </p>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={handleRunCorrelations}
              disabled={actionLoading}
              className="px-3 py-1.5 text-xs font-medium rounded bg-indigo-600 hover:bg-indigo-500 text-white transition-colors disabled:opacity-50"
            >
              {actionLoading ? 'Evaluating...' : 'Evaluate Correlations'}
            </button>
            {investigationId && (
              <button
                onClick={() => handleExport('markdown')}
                className="px-3 py-1.5 text-xs font-medium rounded bg-gray-800 hover:bg-gray-700 text-gray-200 border border-gray-700"
              >
                Export Topology
              </button>
            )}
          </div>
        </div>

        {/* Safety Boundary Banner */}
        <div className="mt-3 bg-indigo-950/40 border border-indigo-900/60 rounded px-3 py-2 text-xs text-indigo-200 flex items-start gap-2">
          <svg className="w-4 h-4 text-indigo-400 shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
          <div>
            <strong className="font-semibold text-white">Correlation Boundary Invariant:</strong> Knowledge graph exploration discovers relationships and historical similarities without confusing correlation with proof. Graph traversal <em>never</em> triggers automated target scans or scope escalations.
          </div>
        </div>
      </div>

      {/* Cockpit View Navigation Tabs */}
      <div className="flex border-b border-gray-800 bg-gray-900/40 px-6 overflow-x-auto">
        <button
          onClick={() => setActiveTab('topology')}
          className={`py-2.5 px-4 text-xs font-medium border-b-2 whitespace-nowrap transition-colors ${
            activeTab === 'topology'
              ? 'border-indigo-500 text-white'
              : 'border-transparent text-gray-400 hover:text-gray-200'
          }`}
        >
          Topology Explorer ({subgraph.total_nodes} nodes, {subgraph.total_edges} edges)
        </button>
        <button
          onClick={() => setActiveTab('correlations')}
          className={`py-2.5 px-4 text-xs font-medium border-b-2 whitespace-nowrap transition-colors ${
            activeTab === 'correlations'
              ? 'border-indigo-500 text-white'
              : 'border-transparent text-gray-400 hover:text-gray-200'
          }`}
        >
          Correlations & Reviews
        </button>
        <button
          onClick={() => setActiveTab('temporal')}
          className={`py-2.5 px-4 text-xs font-medium border-b-2 whitespace-nowrap transition-colors ${
            activeTab === 'temporal'
              ? 'border-indigo-500 text-white'
              : 'border-transparent text-gray-400 hover:text-gray-200'
          }`}
        >
          Temporal Mutations
        </button>
        <button
          onClick={() => setActiveTab('duplicates')}
          className={`py-2.5 px-4 text-xs font-medium border-b-2 whitespace-nowrap transition-colors ${
            activeTab === 'duplicates'
              ? 'border-indigo-500 text-white'
              : 'border-transparent text-gray-400 hover:text-gray-200'
          }`}
        >
          Duplicate Finding Hypotheses
        </button>
        {investigationId && (
          <button
            onClick={() => setActiveTab('recommendations')}
            className={`py-2.5 px-4 text-xs font-medium border-b-2 whitespace-nowrap transition-colors ${
              activeTab === 'recommendations'
                ? 'border-indigo-500 text-white'
                : 'border-transparent text-gray-400 hover:text-gray-200'
            }`}
          >
            Research Discovery Advisor
          </button>
        )}
      </div>

      {/* TAB 1: Topology Explorer */}
      {activeTab === 'topology' && (
        <div className="flex-1 flex flex-col md:flex-row overflow-hidden">
          {/* Main Nodes & Edges View */}
          <div className="flex-1 p-6 flex flex-col overflow-y-auto">
            {/* Filter controls */}
            <div className="flex flex-wrap items-center gap-3 mb-4">
              <input
                type="text"
                placeholder="Search node label or ID..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="bg-gray-900 border border-gray-800 text-xs text-white rounded px-3 py-1.5 focus:outline-none focus:border-indigo-500 w-56"
              />
              <select
                value={categoryFilter}
                onChange={(e) => setCategoryFilter(e.target.value)}
                className="bg-gray-900 border border-gray-800 text-xs text-white rounded px-2.5 py-1.5 focus:outline-none focus:border-indigo-500"
              >
                <option value="">All Categories</option>
                <option value="ASSET">Asset</option>
                <option value="ENDPOINT">Endpoint</option>
                <option value="FINDING">Finding</option>
                <option value="EVIDENCE">Evidence</option>
                <option value="TECHNOLOGY">Technology</option>
                <option value="INVESTIGATION">Investigation</option>
              </select>

              {(searchTerm || categoryFilter) && (
                <button
                  onClick={() => {
                    setSearchTerm('');
                    setCategoryFilter('');
                  }}
                  className="text-xs text-indigo-400 hover:text-indigo-300 ml-auto"
                >
                  Clear filters
                </button>
              )}
            </div>

            {loading ? (
              <div className="flex-1 flex items-center justify-center text-gray-500 text-sm">
                Projecting research knowledge graph...
              </div>
            ) : subgraph.nodes.length === 0 ? (
              <div className="flex-1 flex flex-col items-center justify-center border border-dashed border-gray-800 rounded-lg p-12 text-center text-gray-500">
                <p className="text-sm font-medium text-gray-400">No knowledge nodes match query criteria</p>
                <p className="text-xs mt-1">Clear applied filters or run correlation evaluation.</p>
              </div>
            ) : (
              <div className="border border-gray-800 rounded-lg overflow-hidden bg-gray-900/60">
                <table className="min-w-full divide-y divide-gray-800 text-left text-xs">
                  <thead className="bg-gray-900 text-gray-400 uppercase tracking-wider font-semibold">
                    <tr>
                      <th className="px-4 py-3">Node Label / ID</th>
                      <th className="px-3 py-3">Category</th>
                      <th className="px-3 py-3">Scope Boundary</th>
                      <th className="px-3 py-3">Workspaces</th>
                      <th className="px-3 py-3 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-800">
                    {subgraph.nodes.map((node) => {
                      const isSelected = selectedNode?.node_id === node.node_id;
                      return (
                        <tr
                          key={node.node_id}
                          onClick={() => setSelectedNode(node)}
                          className={`cursor-pointer transition-colors ${
                            isSelected ? 'bg-indigo-950/40 text-white' : 'hover:bg-gray-800/40 text-gray-300'
                          }`}
                        >
                          <td className="px-4 py-3">
                            <div className="font-semibold text-white">{node.label}</div>
                            <div className="text-[11px] font-mono text-gray-500 mt-0.5">{node.node_id}</div>
                          </td>
                          <td className="px-3 py-3">
                            <span className="px-2 py-0.5 text-[10px] rounded bg-indigo-950 text-indigo-300 border border-indigo-800 font-mono">
                              {node.category}
                            </span>
                          </td>
                          <td className="px-3 py-3 font-mono text-[11px]">
                            {node.scope_status === 'IN_SCOPE' ? (
                              <span className="text-emerald-400">IN_SCOPE</span>
                            ) : (
                              <span className="text-gray-400">{node.scope_status}</span>
                            )}
                          </td>
                          <td className="px-3 py-3 text-gray-400 font-mono text-[11px]">
                            {node.investigation_ids.join(', ') || 'None'}
                          </td>
                          <td className="px-3 py-3 text-right">
                            <button
                              onClick={(e) => {
                                e.stopPropagation();
                                setSelectedNode(node);
                              }}
                              className="px-2.5 py-1 text-xs rounded bg-gray-800 hover:bg-gray-700 text-indigo-300 border border-gray-700"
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
            )}
          </div>

          {/* Node Detail Drawer */}
          {selectedNode && (
            <div className="w-full md:w-96 border-t md:border-t-0 md:border-l border-gray-800 bg-gray-900/95 p-6 flex flex-col overflow-y-auto">
              <div className="flex items-start justify-between pb-3 border-b border-gray-800">
                <div>
                  <h3 className="font-bold text-white text-sm">{selectedNode.label}</h3>
                  <div className="text-xs font-mono text-indigo-400">{selectedNode.node_id}</div>
                </div>
                <button onClick={() => setSelectedNode(null)} className="text-gray-400 hover:text-white">
                  ✕
                </button>
              </div>

              <div className="my-3 space-y-2 text-xs">
                <div><span className="text-gray-500">Category:</span> {selectedNode.category}</div>
                <div><span className="text-gray-500">Scope:</span> {selectedNode.scope_status}</div>
                <div><span className="text-gray-500">First Observed:</span> {selectedNode.first_observed_at}</div>
                <div><span className="text-gray-500">Last Observed:</span> {selectedNode.last_observed_at}</div>
                <div><span className="text-gray-500">Workspaces:</span> {selectedNode.investigation_ids.join(', ') || 'None'}</div>
              </div>

              {selectedNode.properties && Object.keys(selectedNode.properties).length > 0 && (
                <div className="mt-3">
                  <h5 className="text-xs font-semibold text-gray-300 mb-1">Entity Attributes</h5>
                  <div className="bg-gray-950 border border-gray-800 rounded p-2.5 text-xs font-mono text-gray-300 space-y-1">
                    {Object.entries(selectedNode.properties).map(([k, v]) => (
                      <div key={k}><span className="text-gray-500">{k}:</span> {JSON.stringify(v)}</div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* TAB 2: Correlations & Reviews */}
      {activeTab === 'correlations' && (
        <div className="flex-1 p-6 flex flex-col overflow-y-auto">
          <div className="flex items-center justify-between mb-4">
            <h4 className="text-sm font-semibold text-white">
              Cross-Investigation Relationships & Candidate Reviews
            </h4>
            <div className="flex items-center gap-2">
              <select
                value={reviewFilter}
                onChange={(e) => setReviewFilter(e.target.value)}
                className="bg-gray-900 border border-gray-800 text-xs text-white rounded px-2.5 py-1.5 focus:outline-none focus:border-indigo-500"
              >
                <option value="">All Review States</option>
                <option value="CANDIDATE">Candidate Only</option>
                <option value="ACCEPTED">Accepted</option>
                <option value="REJECTED">Rejected</option>
              </select>
            </div>
          </div>

          <div className="space-y-3">
            {subgraph.edges.map((edge) => (
              <div key={edge.edge_id} className="p-4 rounded-lg bg-gray-900/60 border border-gray-800 text-xs">
                <div className="flex flex-col md:flex-row md:items-center justify-between gap-2 mb-2">
                  <div className="flex items-center gap-2 font-mono">
                    <span className="text-indigo-400 font-bold">{edge.source_id}</span>
                    <span className="text-yellow-400 font-semibold text-[11px]">→ {edge.relationship_type} →</span>
                    <span className="text-indigo-400 font-bold">{edge.target_id}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    {getReviewBadge(edge.review_state)}
                    <span className="text-gray-400 text-[11px]">Rule: {edge.rule_id || 'STRUCTURAL'}</span>
                  </div>
                </div>

                {edge.explanation && (
                  <div className="text-gray-300 text-xs mt-1 bg-gray-950 p-2 rounded border border-gray-800/80">
                    <span className="text-gray-500 font-medium">Rationale:</span> {edge.explanation}
                  </div>
                )}

                {/* Operator Review Actions */}
                <div className="flex items-center justify-between pt-3 mt-3 border-t border-gray-800/60">
                  <div className="text-[11px] text-gray-500">
                    Confidence: {(edge.confidence * 100).toFixed(0)}% • Inferred: {String(edge.is_inferred)}
                  </div>
                  <div className="flex items-center gap-2">
                    {edge.review_state !== 'ACCEPTED' && (
                      <button
                        onClick={() => handleReview(edge.edge_id, 'ACCEPTED')}
                        disabled={actionLoading}
                        className="px-2.5 py-1 rounded text-xs bg-emerald-950 hover:bg-emerald-900 text-emerald-300 border border-emerald-800"
                      >
                        Accept
                      </button>
                    )}
                    {edge.review_state !== 'REJECTED' && (
                      <button
                        onClick={() => handleReview(edge.edge_id, 'REJECTED')}
                        disabled={actionLoading}
                        className="px-2.5 py-1 rounded text-xs bg-rose-950 hover:bg-rose-900 text-rose-300 border border-rose-800"
                      >
                        Reject
                      </button>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 3: Temporal Mutations */}
      {activeTab === 'temporal' && (
        <div className="flex-1 p-6 flex flex-col overflow-y-auto">
          <div className="mb-4">
            <h4 className="text-sm font-semibold text-white">Observed Technical Mutations & State Deltas</h4>
            <p className="text-xs text-gray-400 mt-1">
              Tracks verified component upgrades, repeated observations, and response mutations across scan timestamps.
            </p>
          </div>

          {temporalData && (
            <div className="space-y-3">
              {temporalData.mutations.map((mut) => (
                <div key={mut.mutation_id} className="p-3 rounded bg-gray-900/60 border border-gray-800 text-xs">
                  <div className="flex items-center justify-between mb-1">
                    <span className="font-bold text-white">{mut.description}</span>
                    <span className="px-2 py-0.5 rounded text-[10px] bg-purple-950 text-purple-300 border border-purple-800 font-mono">
                      {mut.category}
                    </span>
                  </div>
                  <div className="text-[11px] text-gray-400 font-mono">
                    Entity: {mut.entity_id} • Observed: {mut.subsequent_observed_at}
                  </div>
                  {mut.limitations && (
                    <div className="text-[11px] text-gray-500 italic mt-1">{mut.limitations}</div>
                  )}
                </div>
              ))}
              <div className="p-3 bg-gray-950 rounded border border-gray-800 text-[11px] text-gray-400">
                {temporalData.completeness_notes}
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 4: Duplicate Finding Hypotheses */}
      {activeTab === 'duplicates' && (
        <div className="flex-1 p-6 flex flex-col overflow-y-auto">
          <div className="mb-4">
            <h4 className="text-sm font-semibold text-white">Duplicate Findings & Root-Cause Hypotheses</h4>
            <p className="text-xs text-gray-400 mt-1">
              Non-destructive candidate clusters proposing shared root causes or identical probe observations.
            </p>
          </div>

          <div className="space-y-3">
            {duplicateGroups.map((grp) => (
              <div key={grp.group_id} className="p-4 rounded bg-gray-900/60 border border-gray-800 text-xs">
                <div className="flex items-center justify-between mb-1.5">
                  <span className="font-bold text-white font-mono">{grp.group_id}</span>
                  <span className="px-2 py-0.5 rounded text-[10px] bg-blue-950 text-blue-300 border border-blue-800 font-mono">
                    {grp.group_type}
                  </span>
                </div>
                <p className="text-xs text-gray-300 mb-2">{grp.similarity_rationale}</p>
                <div className="text-[11px] font-mono text-gray-400">
                  Primary: <span className="text-white">{grp.primary_finding_id}</span> • Members: {grp.member_finding_ids.join(', ') || 'None'}
                </div>
              </div>
            ))}
            {duplicateGroups.length === 0 && (
              <div className="text-center py-12 text-gray-500 text-xs">No duplicate finding groups detected.</div>
            )}
          </div>
        </div>
      )}

      {/* TAB 5: Research Discovery Recommendations */}
      {activeTab === 'recommendations' && (
        <div className="flex-1 p-6 flex flex-col overflow-y-auto">
          <div className="mb-4">
            <h4 className="text-sm font-semibold text-white">Next-Step Research Recommendations</h4>
            <p className="text-xs text-gray-400 mt-1">
              Contextual suggestions linking current research questions to past findings and evidence.
            </p>
          </div>

          <div className="space-y-3">
            {recommendations.map((rec) => (
              <div key={rec.recommendation_id} className="p-4 rounded bg-gray-900/60 border border-gray-800 text-xs">
                <div className="flex items-center justify-between mb-1.5">
                  <span className="font-bold text-white">{rec.target_entity_label}</span>
                  <span className="text-[10px] font-mono text-indigo-400">{rec.target_entity_id}</span>
                </div>
                <p className="text-xs text-gray-300 mb-2">{rec.rationale}</p>
                <div className="bg-gray-950 p-2 rounded border border-gray-800 text-xs text-yellow-300 font-medium">
                  Suggested Action: {rec.suggested_action}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Export Modal */}
      {showExportModal && exportData && (
        <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-gray-900 border border-gray-800 rounded-lg max-w-2xl w-full p-6 shadow-2xl flex flex-col max-h-[80vh]">
            <h3 className="text-base font-bold text-white mb-2">Research Knowledge Topology Export</h3>
            <div className="flex-1 bg-black/80 border border-gray-800 rounded p-3 overflow-y-auto font-mono text-xs text-gray-300 whitespace-pre-wrap select-all">
              {exportData.content}
            </div>
            <div className="flex justify-end pt-4 border-t border-gray-800 mt-4">
              <button
                onClick={() => setShowExportModal(false)}
                className="px-3 py-1.5 text-xs rounded bg-indigo-600 hover:bg-indigo-500 text-white"
              >
                Done
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
