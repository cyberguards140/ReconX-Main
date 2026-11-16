/**
 * Horizon Stage 392 — Research Intelligence Knowledge Synthesis,
 * Hypothesis Discovery & Evidence-Driven Reasoning Cockpit.
 *
 * Stage Identifier: HZN-392-RESEARCH-REASONING
 * Safety Invariant: HZN-392-NO-IMPLICIT-EXECUTION-RESEARCH-REASONING
 * Strict Offline Budget: max_offline_requests_budget = 0
 */

import React, { useState, useEffect } from 'react';
import {
  fetchStage392Status,
  fetchReasoningOverview,
  fetchHypotheses,
  fetchHypothesisDetails,
  fetchKnowledgeGaps,
  synthesizeContext,
  detectGaps,
  generateHypotheses,
  evaluateHypothesis,
  compareCompetingHypotheses,
  prioritizeHypotheses,
  planEvidenceRequirements,
  createExperimentProposal,
  reviewHypothesis,
  attachEvidence,
  fetchProvenance
} from '../api/researchReasoning';

export default function ResearchReasoningCockpit() {
  const [activeTab, setActiveTab] = useState('overview');
  const [statusData, setStatusData] = useState(null);
  const [overview, setOverview] = useState(null);
  const [hypotheses, setHypotheses] = useState([]);
  const [selectedHypothesis, setSelectedHypothesis] = useState(null);
  const [gaps, setGaps] = useState([]);
  const [provenanceList, setProvenanceList] = useState([]);
  const [loading, setLoading] = useState(false);
  const [actionMessage, setActionMessage] = useState(null);

  // Filters
  const [filterCategory, setFilterCategory] = useState('');
  const [filterStatus, setFilterStatus] = useState('');

  // Context Synthesizer Form
  const [invIdInput, setInvIdInput] = useState('INV-2026-0932');
  const [targetScopeInput, setTargetScopeInput] = useState('svc-auth-gw, edge-proxy-01');
  const [synthesizedPackage, setSynthesizedPackage] = useState(null);
  const [synthesizing, setSynthesizing] = useState(false);

  // Evaluation & Competing Explanations State
  const [evaluationResult, setEvaluationResult] = useState(null);
  const [competingResult, setCompetingResult] = useState(null);
  const [prioritizedList, setPrioritizedList] = useState([]);
  const [evaluating, setEvaluating] = useState(false);

  // Experiment Bridging & Requirements State
  const [evidenceRequirements, setEvidenceRequirements] = useState([]);
  const [experimentProposal, setExperimentProposal] = useState(null);
  const [experimentObjective, setExperimentObjective] = useState('Evaluate token handling semantics offline');
  const [planningRequirements, setPlanningRequirements] = useState(false);

  // Human Review State
  const [newStatusInput, setNewStatusInput] = useState('UNDER_EVALUATION');
  const [reviewRationale, setReviewRationale] = useState('');
  const [reviewerInput, setReviewerInput] = useState('operator-lead');
  const [reviewSubmitting, setReviewSubmitting] = useState(false);

  useEffect(() => {
    loadInitialData();
  }, []);

  const loadInitialData = async () => {
    setLoading(true);
    try {
      const [st, ov, hyps, gList, prov] = await Promise.all([
        fetchStage392Status(),
        fetchReasoningOverview(),
        fetchHypotheses(),
        fetchKnowledgeGaps(),
        fetchProvenance()
      ]);
      setStatusData(st);
      setOverview(ov);
      setHypotheses(hyps || []);
      if (hyps && hyps.length > 0) {
        setSelectedHypothesis(hyps[0]);
      }
      setGaps(gList || []);
      setProvenanceList(prov || []);
    } catch (err) {
      console.error('Error loading research reasoning data:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleSelectHypothesis = async (hyp) => {
    setSelectedHypothesis(hyp);
    setEvaluationResult(null);
    setCompetingResult(null);
    setEvidenceRequirements([]);
    setExperimentProposal(null);
    try {
      const details = await fetchHypothesisDetails(hyp.hypothesis_id);
      setSelectedHypothesis(details);
    } catch (e) {
      console.warn('Using existing hypothesis data', e);
    }
  };

  const handleSynthesizeContext = async () => {
    setSynthesizing(true);
    setActionMessage(null);
    try {
      const scopes = targetScopeInput.split(',').map(s => s.trim()).filter(Boolean);
      const res = await synthesizeContext({
        investigation_id: invIdInput,
        target_scope: scopes,
        current_investigation: { id: invIdInput, scope: scopes },
        findings: [
          { finding_id: 'FND-001', title: 'Unvalidated parameter in redirect flow', severity: 'HIGH' }
        ],
        evidence_artifacts: [
          { evidence_id: 'EV-DUMP-01', title: 'Route configuration dump', type: 'CONFIG', collected_at: new Date().toISOString() }
        ]
      });
      setSynthesizedPackage(res);
      setActionMessage({ type: 'success', text: `Context synthesized successfully. Package ID: ${res.package_id}` });
      // Refresh gaps
      const newGaps = await fetchKnowledgeGaps();
      setGaps(newGaps);
    } catch (err) {
      setActionMessage({ type: 'error', text: `Context synthesis failed: ${err.message}` });
    } finally {
      setSynthesizing(false);
    }
  };

  const handleGenerateHypotheses = async (useAi = false) => {
    setLoading(true);
    setActionMessage(null);
    try {
      const res = await generateHypotheses({
        context: synthesizedPackage || undefined,
        context_id: synthesizedPackage ? synthesizedPackage.package_id : undefined,
        use_ai: useAi
      });
      setActionMessage({ type: 'success', text: `Generated ${res.count} candidate hypotheses (Mode: ${res.mode}).` });
      const refreshed = await fetchHypotheses();
      setHypotheses(refreshed);
      if (refreshed.length > 0) setSelectedHypothesis(refreshed[0]);
    } catch (err) {
      setActionMessage({ type: 'error', text: `Hypothesis generation failed: ${err.message}` });
    } finally {
      setLoading(false);
    }
  };

  const handleEvaluateHypothesis = async () => {
    if (!selectedHypothesis) return;
    setEvaluating(true);
    setActionMessage(null);
    try {
      const res = await evaluateHypothesis(selectedHypothesis.hypothesis_id, {
        available_evidence: [
          {
            evidence_id: 'EV-CHECK-01',
            relevance: 0.85,
            integrity: 0.95,
            age_hours: 4.0,
            independent_sources: 2,
            contradictory: false,
            content_summary: 'Verified offline inspection report'
          }
        ]
      });
      setEvaluationResult(res);
      setActionMessage({ type: 'success', text: `Deterministic evaluation complete. Confidence: ${Math.round(res.evaluated_confidence_score * 100)}% (${res.evidence_sufficiency}).` });
      // Refresh hypothesis
      const updated = await fetchHypothesisDetails(selectedHypothesis.hypothesis_id);
      setSelectedHypothesis(updated);
    } catch (err) {
      setActionMessage({ type: 'error', text: `Evaluation failed: ${err.message}` });
    } finally {
      setEvaluating(false);
    }
  };

  const handleCompareCompeting = async () => {
    if (!selectedHypothesis) return;
    setEvaluating(true);
    setActionMessage(null);
    try {
      const res = await compareCompetingHypotheses(selectedHypothesis.hypothesis_id);
      setCompetingResult(res);
      setActionMessage({ type: 'success', text: `Competing explanations analyzed. Lead explanation: ${res.lead_explanation}. Margin: ${(res.relative_margin * 100).toFixed(1)}%` });
    } catch (err) {
      setActionMessage({ type: 'error', text: `Competing comparison failed: ${err.message}` });
    } finally {
      setEvaluating(false);
    }
  };

  const handlePrioritize = async () => {
    setLoading(true);
    setActionMessage(null);
    try {
      const res = await prioritizeHypotheses({});
      setPrioritizedList(res);
      setActionMessage({ type: 'success', text: `Calculated 9-dimensional ranking for ${res.length} hypotheses.` });
    } catch (err) {
      setActionMessage({ type: 'error', text: `Prioritization failed: ${err.message}` });
    } finally {
      setLoading(false);
    }
  };

  const handlePlanRequirements = async () => {
    if (!selectedHypothesis) return;
    setPlanningRequirements(true);
    setActionMessage(null);
    try {
      const res = await planEvidenceRequirements(selectedHypothesis.hypothesis_id, {
        available_capability_ids: ['PB-HTTP-OFFLINE-INSPECT', 'PB-TECH-DETECTION', 'PB-JWT-ALGO-AUDIT']
      });
      setEvidenceRequirements(res);
      setActionMessage({ type: 'success', text: `Planned ${res.length} evidence requirements with mapped safe capabilities.` });
    } catch (err) {
      setActionMessage({ type: 'error', text: `Requirement planning failed: ${err.message}` });
    } finally {
      setPlanningRequirements(false);
    }
  };

  const handleCreateProposal = async () => {
    if (!selectedHypothesis) return;
    setPlanningRequirements(true);
    setActionMessage(null);
    try {
      const res = await createExperimentProposal(selectedHypothesis.hypothesis_id, {
        experiment_objective: experimentObjective
      });
      setExperimentProposal(res);
      setActionMessage({ type: 'success', text: `Generated non-executing proposal: ${res.proposal_id} [is_executable=${String(res.is_executable)}].` });
    } catch (err) {
      setActionMessage({ type: 'error', text: `Experiment proposal generation failed: ${err.message}` });
    } finally {
      setPlanningRequirements(false);
    }
  };

  const handleReviewSubmit = async (e) => {
    e.preventDefault();
    if (!selectedHypothesis) return;
    if (!reviewRationale.trim()) {
      setActionMessage({ type: 'error', text: 'Audit decision rationale is required for human governance review.' });
      return;
    }
    setReviewSubmitting(true);
    setActionMessage(null);
    try {
      const rec = await reviewHypothesis(selectedHypothesis.hypothesis_id, {
        new_status: newStatusInput,
        decision_rationale: reviewRationale,
        reviewer_id: reviewerInput
      });
      setActionMessage({ type: 'success', text: `Committed status transition to ${rec.new_status}. Review ID: ${rec.review_id}` });
      setReviewRationale('');
      // Refresh
      const updated = await fetchHypothesisDetails(selectedHypothesis.hypothesis_id);
      setSelectedHypothesis(updated);
      const allHyps = await fetchHypotheses();
      setHypotheses(allHyps);
    } catch (err) {
      setActionMessage({ type: 'error', text: `Review transition rejected: ${err.message}` });
    } finally {
      setReviewSubmitting(false);
    }
  };

  const filteredHypotheses = hypotheses.filter(h => {
    if (filterCategory && h.category !== filterCategory) return false;
    if (filterStatus && h.current_status !== filterStatus) return false;
    return true;
  });

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 text-slate-100 shadow-2xl space-y-6">
      {/* Top Header & Diagnostics */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 border-b border-slate-800 pb-5">
        <div>
          <div className="flex items-center gap-3">
            <div className="p-2 bg-indigo-500/20 text-indigo-400 rounded-lg font-mono text-xs border border-indigo-500/30">
              STAGE 392
            </div>
            <h2 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
              Research Reasoning & Hypothesis Synthesis
            </h2>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Knowledge Synthesis, Competing Explanations & Evidence-Driven Reasoning (Strict Budget: 0 Offline Packets)
          </p>
        </div>

        <div className="flex items-center gap-2">
          <span className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 mr-1.5 animate-pulse"></span>
            OPERATIONAL
          </span>
          <span className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-mono bg-blue-500/10 text-blue-400 border border-blue-500/30">
            HZN-392-NO-IMPLICIT-EXECUTION
          </span>
        </div>
      </div>

      {/* Global Alerts / Toasts */}
      {actionMessage && (
        <div className={`p-4 rounded-lg text-sm border flex items-center justify-between ${
          actionMessage.type === 'error'
            ? 'bg-rose-500/10 border-rose-500/30 text-rose-300'
            : 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300'
        }`}>
          <span>{actionMessage.text}</span>
          <button onClick={() => setActionMessage(null)} className="text-xs opacity-70 hover:opacity-100 underline ml-4">
            Dismiss
          </button>
        </div>
      )}

      {/* Navigation Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-slate-800 pb-3 text-sm font-medium">
        {[
          { id: 'overview', label: 'Reasoning Overview' },
          { id: 'context_gaps', label: 'Context & Knowledge Gaps' },
          { id: 'hypotheses', label: 'Hypothesis Workspace' },
          { id: 'evaluation_priority', label: 'Evidence Evaluation & Ranking' },
          { id: 'governance_experiments', label: 'Experiment Bridging & Governance' }
        ].map(tab => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`px-4 py-2 rounded-lg transition-all ${
              activeTab === tab.id
                ? 'bg-indigo-600 text-white shadow-lg shadow-indigo-500/20 font-semibold'
                : 'bg-slate-800/60 hover:bg-slate-800 text-slate-300 hover:text-white'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* TAB 1: OVERVIEW */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          {/* Key Metric KPI Cards */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="bg-slate-800/40 border border-slate-800 p-4 rounded-xl">
              <span className="text-xs uppercase tracking-wider text-slate-400">Total Hypotheses</span>
              <p className="text-2xl font-bold text-white mt-1">
                {overview?.total_hypotheses_count ?? hypotheses.length}
              </p>
              <span className="text-xs text-indigo-400 mt-1 block">Candidate explanations</span>
            </div>

            <div className="bg-slate-800/40 border border-slate-800 p-4 rounded-xl">
              <span className="text-xs uppercase tracking-wider text-slate-400">Supported Hypotheses</span>
              <p className="text-2xl font-bold text-emerald-400 mt-1">
                {overview?.supported_hypotheses_count ?? 0}
              </p>
              <span className="text-xs text-emerald-400/80 mt-1 block">Backed by proof</span>
            </div>

            <div className="bg-slate-800/40 border border-slate-800 p-4 rounded-xl">
              <span className="text-xs uppercase tracking-wider text-slate-400">Unresolved Gaps</span>
              <p className="text-2xl font-bold text-amber-400 mt-1">
                {overview?.unresolved_gaps_count ?? gaps.length}
              </p>
              <span className="text-xs text-amber-400/80 mt-1 block">Missing evidence</span>
            </div>

            <div className="bg-slate-800/40 border border-slate-800 p-4 rounded-xl">
              <span className="text-xs uppercase tracking-wider text-slate-400">Experiment Proposals</span>
              <p className="text-2xl font-bold text-cyan-400 mt-1">
                {overview?.experiment_proposals_count ?? 0}
              </p>
              <span className="text-xs text-cyan-400/80 mt-1 block">Non-executing designs</span>
            </div>
          </div>

          {/* Architecture & Safety Invariants Panel */}
          <div className="bg-slate-800/30 border border-slate-800 p-5 rounded-xl space-y-3">
            <h3 className="text-sm font-semibold text-slate-200 uppercase tracking-wider">
              Safety Governance & Reasoning Guarantees
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
              <div className="p-3 bg-slate-900/60 rounded-lg border border-slate-800/80">
                <span className="font-semibold text-indigo-300 block mb-1">HZN-392-NO-IMPLICIT-EXECUTION</span>
                <p className="text-slate-400">
                  Hypotheses and synthesized proposals strictly forbid automatic tool execution. Network probe budget = 0.
                </p>
              </div>
              <div className="p-3 bg-slate-900/60 rounded-lg border border-slate-800/80">
                <span className="font-semibold text-emerald-300 block mb-1">Deterministic Evaluation</span>
                <p className="text-slate-400">
                  Scoring utilizes verifiable mathematical rules considering relevance, integrity, freshness, and independence.
                </p>
              </div>
              <div className="p-3 bg-slate-900/60 rounded-lg border border-slate-800/80">
                <span className="font-semibold text-amber-300 block mb-1">Human Review Mandatory</span>
                <p className="text-slate-400">
                  State transitions (Candidate → Supported / Rejected) require explicit operator audit rationale.
                </p>
              </div>
            </div>
          </div>

          {/* Quick Actions */}
          <div className="flex flex-wrap gap-3">
            <button
              onClick={() => handleGenerateHypotheses(false)}
              disabled={loading}
              className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-semibold shadow-md transition disabled:opacity-50"
            >
              Generate Hypotheses (Deterministic)
            </button>
            <button
              onClick={() => handleGenerateHypotheses(true)}
              disabled={loading}
              className="px-4 py-2 bg-purple-600 hover:bg-purple-500 text-white rounded-lg text-xs font-semibold shadow-md transition disabled:opacity-50"
            >
              Generate Hypotheses (AI-Assisted + Defense)
            </button>
            <button
              onClick={handlePrioritize}
              disabled={loading}
              className="px-4 py-2 bg-slate-700 hover:bg-slate-600 text-slate-200 rounded-lg text-xs font-semibold transition disabled:opacity-50"
            >
              Run 9-Dimensional Prioritization
            </button>
          </div>
        </div>
      )}

      {/* TAB 2: CONTEXT & KNOWLEDGE GAPS */}
      {activeTab === 'context_gaps' && (
        <div className="space-y-6">
          {/* Synthesizer Bar */}
          <div className="bg-slate-800/40 border border-slate-800 p-4 rounded-xl space-y-3">
            <h3 className="text-sm font-semibold text-slate-200">Synthesize Multi-Source Research Context</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
              <div>
                <label className="text-slate-400 block mb-1">Investigation Identifier</label>
                <input
                  type="text"
                  value={invIdInput}
                  onChange={(e) => setInvIdInput(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white font-mono"
                />
              </div>
              <div>
                <label className="text-slate-400 block mb-1">Target Scope (comma-separated entities)</label>
                <input
                  type="text"
                  value={targetScopeInput}
                  onChange={(e) => setTargetScopeInput(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white font-mono"
                />
              </div>
            </div>
            <button
              onClick={handleSynthesizeContext}
              disabled={synthesizing}
              className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-semibold transition disabled:opacity-50"
            >
              {synthesizing ? 'Synthesizing Context...' : 'Synthesize Context Package'}
            </button>
          </div>

          {/* Active Knowledge Gaps */}
          <div className="bg-slate-800/30 border border-slate-800 rounded-xl p-4">
            <div className="flex justify-between items-center mb-3">
              <h3 className="text-sm font-semibold text-slate-200">
                Identified Knowledge Gaps ({gaps.length})
              </h3>
              <span className="text-xs text-slate-400">Deterministic gap detector</span>
            </div>

            <div className="space-y-3">
              {gaps.length === 0 ? (
                <p className="text-xs text-slate-500">No knowledge gaps detected. Synthesize context to detect gaps.</p>
              ) : (
                gaps.map((gap) => (
                  <div key={gap.gap_id} className="p-3 bg-slate-900/60 border border-slate-800 rounded-lg text-xs space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-amber-400">{gap.title}</span>
                      <span className="px-2 py-0.5 rounded bg-amber-500/10 text-amber-300 font-mono text-[10px]">
                        {gap.category}
                      </span>
                    </div>
                    <p className="text-slate-300">{gap.description}</p>
                    <div className="text-[11px] text-slate-400 pt-1">
                      <span className="text-slate-500">Impact: </span>{gap.uncertainty_impact}
                    </div>
                    {gap.mapped_safe_capabilities?.length > 0 && (
                      <div className="flex items-center gap-1 pt-1">
                        <span className="text-[10px] text-slate-500">Safe Capabilities:</span>
                        {gap.mapped_safe_capabilities.map((cap, i) => (
                          <span key={i} className="px-1.5 py-0.5 rounded bg-blue-500/10 text-blue-300 font-mono text-[10px]">
                            {cap}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: HYPOTHESIS WORKSPACE */}
      {activeTab === 'hypotheses' && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {/* Left Column: Hypotheses List */}
          <div className="md:col-span-1 space-y-4">
            {/* Filters */}
            <div className="flex gap-2 text-xs">
              <select
                value={filterCategory}
                onChange={(e) => setFilterCategory(e.target.value)}
                className="w-1/2 bg-slate-900 border border-slate-800 rounded-lg px-2 py-1.5 text-slate-300"
              >
                <option value="">All Categories</option>
                <option value="AUTHENTICATION_BYPASS">Authentication Bypass</option>
                <option value="AUTHORIZATION_FLAW">Authorization Flaw</option>
                <option value="CRYPTOGRAPHIC_WEAKNESS">Cryptographic Weakness</option>
                <option value="INPUT_VALIDATION_FAILURE">Input Validation</option>
                <option value="MISCONFIGURATION">Misconfiguration</option>
              </select>
              <select
                value={filterStatus}
                onChange={(e) => setFilterStatus(e.target.value)}
                className="w-1/2 bg-slate-900 border border-slate-800 rounded-lg px-2 py-1.5 text-slate-300"
              >
                <option value="">All Statuses</option>
                <option value="DRAFT">Draft</option>
                <option value="CANDIDATE">Candidate</option>
                <option value="UNDER_EVALUATION">Under Evaluation</option>
                <option value="SUPPORTED">Supported</option>
                <option value="CONTRADICTED">Contradicted</option>
                <option value="INCONCLUSIVE">Inconclusive</option>
              </select>
            </div>

            {/* List */}
            <div className="space-y-2 max-h-[600px] overflow-y-auto pr-1">
              {filteredHypotheses.length === 0 ? (
                <p className="text-xs text-slate-500">No hypotheses found matching filters.</p>
              ) : (
                filteredHypotheses.map(hyp => {
                  const isSelected = selectedHypothesis?.hypothesis_id === hyp.hypothesis_id;
                  return (
                    <div
                      key={hyp.hypothesis_id}
                      onClick={() => handleSelectHypothesis(hyp)}
                      className={`p-3 rounded-lg border cursor-pointer transition text-xs space-y-1.5 ${
                        isSelected
                          ? 'bg-indigo-900/30 border-indigo-500/50 shadow-md'
                          : 'bg-slate-800/40 border-slate-800 hover:bg-slate-800'
                      }`}
                    >
                      <div className="flex justify-between items-start">
                        <span className="font-mono text-[10px] text-slate-400">{hyp.hypothesis_id}</span>
                        <span className={`px-1.5 py-0.5 rounded text-[10px] font-semibold ${
                          hyp.current_status === 'SUPPORTED'
                            ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/30'
                            : hyp.current_status === 'CONTRADICTED'
                            ? 'bg-rose-500/10 text-rose-400 border border-rose-500/30'
                            : 'bg-amber-500/10 text-amber-400 border border-amber-500/30'
                        }`}>
                          {hyp.current_status}
                        </span>
                      </div>
                      <p className="font-medium text-slate-200 line-clamp-2">{hyp.hypothesis_statement}</p>
                      <div className="flex justify-between items-center text-[10px] text-slate-400 pt-1">
                        <span>Confidence: {Math.round((hyp.confidence_score || 0) * 100)}%</span>
                        <span className="font-mono">Priority: {Math.round(hyp.priority_score || 0)}</span>
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </div>

          {/* Right Column: Hypothesis Detail & Competing Explanations */}
          <div className="md:col-span-2 space-y-4">
            {selectedHypothesis ? (
              <div className="bg-slate-800/40 border border-slate-800 rounded-xl p-5 space-y-4">
                {/* Header */}
                <div className="border-b border-slate-700/80 pb-3">
                  <div className="flex justify-between items-start">
                    <div>
                      <span className="text-[11px] font-mono text-indigo-400">{selectedHypothesis.hypothesis_id}</span>
                      <h3 className="text-base font-bold text-white mt-0.5">
                        {selectedHypothesis.research_question}
                      </h3>
                    </div>
                    <div className="text-right">
                      <span className="text-xs text-slate-400 block">Sufficiency</span>
                      <span className="text-xs font-semibold text-emerald-400">
                        {selectedHypothesis.evidence_sufficiency}
                      </span>
                    </div>
                  </div>
                </div>

                {/* Hypothesis Statement */}
                <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-800 text-xs">
                  <span className="text-slate-400 block font-semibold mb-1">Hypothesis Statement:</span>
                  <p className="text-slate-200">{selectedHypothesis.hypothesis_statement}</p>
                </div>

                {/* Supporting vs Contradicting Observations */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
                  <div className="bg-emerald-950/20 border border-emerald-500/20 p-3 rounded-lg">
                    <span className="text-emerald-400 font-semibold block mb-1">
                      Supporting Observations ({selectedHypothesis.supporting_observations?.length || 0})
                    </span>
                    <ul className="list-disc list-inside space-y-1 text-slate-300">
                      {selectedHypothesis.supporting_observations?.map((obs, i) => (
                        <li key={i}>{obs}</li>
                      )) || <li className="text-slate-500">None</li>}
                    </ul>
                  </div>

                  <div className="bg-rose-950/20 border border-rose-500/20 p-3 rounded-lg">
                    <span className="text-rose-400 font-semibold block mb-1">
                      Contradicting Observations ({selectedHypothesis.contradicting_observations?.length || 0})
                    </span>
                    <ul className="list-disc list-inside space-y-1 text-slate-300">
                      {selectedHypothesis.contradicting_observations?.map((obs, i) => (
                        <li key={i}>{obs}</li>
                      )) || <li className="text-slate-500">None</li>}
                    </ul>
                  </div>
                </div>

                {/* Competing Explanations & Alternatives */}
                <div className="bg-slate-900/60 border border-slate-800 p-4 rounded-lg space-y-3">
                  <div className="flex justify-between items-center">
                    <span className="text-xs font-semibold text-slate-200">
                      Competing Alternative Explanations ({selectedHypothesis.alternative_explanations?.length || 0})
                    </span>
                    <button
                      onClick={handleCompareCompeting}
                      disabled={evaluating}
                      className="px-2.5 py-1 bg-indigo-600/30 hover:bg-indigo-600/50 border border-indigo-500/40 text-indigo-300 text-xs rounded transition"
                    >
                      Compare Competing Explanations
                    </button>
                  </div>

                  {selectedHypothesis.alternative_explanations?.length > 0 ? (
                    selectedHypothesis.alternative_explanations.map((alt, idx) => (
                      <div key={idx} className="p-2.5 bg-slate-800/40 rounded border border-slate-700 text-xs space-y-1">
                        <div className="flex justify-between items-center">
                          <span className="font-semibold text-slate-200">{alt.title}</span>
                          <span className="text-amber-400 font-mono text-[10px]">
                            Plausibility: {Math.round(alt.plausibility_score * 100)}%
                          </span>
                        </div>
                        <p className="text-slate-400">{alt.explanation_statement}</p>
                        <p className="text-[11px] text-indigo-300">
                          <span className="text-slate-500">Distinguishing Evidence: </span>
                          {alt.distinguishing_evidence_needed}
                        </p>
                      </div>
                    ))
                  ) : (
                    <p className="text-xs text-slate-500">No competing explanations registered.</p>
                  )}

                  {competingResult && (
                    <div className="p-3 bg-indigo-950/30 border border-indigo-500/30 rounded-lg text-xs space-y-1">
                      <span className="text-indigo-400 font-semibold block">Comparison Analysis Result:</span>
                      <p className="text-slate-200">{competingResult.comparison_analysis}</p>
                      <span className="text-[11px] text-slate-400 block mt-1">
                        Lead: <strong className="text-white">{competingResult.lead_explanation}</strong> (Relative Margin: {(competingResult.relative_margin * 100).toFixed(1)}%)
                      </span>
                    </div>
                  )}
                </div>

                {/* Safe Method Recommendation */}
                <div className="text-xs text-slate-400 bg-slate-900/40 p-2.5 rounded border border-slate-800">
                  <span className="text-slate-500 font-semibold">Suggested Safe Investigation: </span>
                  {selectedHypothesis.suggested_safe_investigation_method}
                </div>
              </div>
            ) : (
              <div className="p-8 text-center bg-slate-800/20 border border-dashed border-slate-800 rounded-xl text-xs text-slate-500">
                Select a hypothesis from the left panel to inspect details and alternative explanations.
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 4: EVIDENCE EVALUATION & 9-DIMENSIONAL RANKING */}
      {activeTab === 'evaluation_priority' && (
        <div className="space-y-6">
          {/* Action Row */}
          <div className="flex flex-wrap items-center justify-between gap-3 bg-slate-800/40 border border-slate-800 p-4 rounded-xl">
            <div>
              <h3 className="text-sm font-semibold text-slate-200">
                Evidence Evaluation & Transparent Ranking
              </h3>
              <p className="text-xs text-slate-400">
                Deterministic mathematical scoring without arbitrary probabilistic magic.
              </p>
            </div>
            <div className="flex gap-2">
              <button
                onClick={handleEvaluateHypothesis}
                disabled={!selectedHypothesis || evaluating}
                className="px-3.5 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg text-xs font-semibold shadow transition disabled:opacity-50"
              >
                {evaluating ? 'Evaluating...' : 'Evaluate Selected Hypothesis'}
              </button>
              <button
                onClick={handlePrioritize}
                disabled={loading}
                className="px-3.5 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-semibold shadow transition disabled:opacity-50"
              >
                Rank All Hypotheses (9 Dimensions)
              </button>
            </div>
          </div>

          {/* Evaluation Result Panel */}
          {evaluationResult && (
            <div className="bg-slate-800/30 border border-emerald-500/30 p-5 rounded-xl space-y-4">
              <div className="flex justify-between items-center border-b border-slate-800 pb-3">
                <h4 className="text-sm font-bold text-emerald-400">
                  Deterministic Evaluation Outcome: {evaluationResult.hypothesis_id}
                </h4>
                <span className="px-2.5 py-0.5 rounded bg-emerald-500/10 text-emerald-300 font-mono text-xs">
                  Confidence: {Math.round(evaluationResult.evaluated_confidence_score * 100)}%
                </span>
              </div>
              <p className="text-xs text-slate-300">{evaluationResult.rationale}</p>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
                <div className="p-2.5 bg-slate-900 rounded border border-slate-800">
                  <span className="text-slate-500 block text-[10px]">Sufficiency</span>
                  <span className="font-semibold text-slate-200">{evaluationResult.evidence_sufficiency}</span>
                </div>
                <div className="p-2.5 bg-slate-900 rounded border border-slate-800">
                  <span className="text-slate-500 block text-[10px]">Supporting Evidence</span>
                  <span className="font-semibold text-emerald-400">{evaluationResult.supporting_evidence_count}</span>
                </div>
                <div className="p-2.5 bg-slate-900 rounded border border-slate-800">
                  <span className="text-slate-500 block text-[10px]">Contradictions</span>
                  <span className="font-semibold text-rose-400">{evaluationResult.contradicting_evidence_count}</span>
                </div>
                <div className="p-2.5 bg-slate-900 rounded border border-slate-800">
                  <span className="text-slate-500 block text-[10px]">Missing Requirements</span>
                  <span className="font-semibold text-amber-400">{evaluationResult.missing_requirements_count}</span>
                </div>
              </div>
            </div>
          )}

          {/* 9-Dimensional Prioritization Table */}
          <div className="bg-slate-800/40 border border-slate-800 rounded-xl overflow-hidden">
            <div className="p-4 border-b border-slate-800 flex justify-between items-center">
              <h4 className="text-xs font-semibold text-slate-300 uppercase tracking-wider">
                9-Dimensional Prioritization Ranking
              </h4>
              <span className="text-[11px] text-slate-400 font-mono">Normalized scale [0.0 - 100.0]</span>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs text-slate-300">
                <thead className="bg-slate-900/60 text-slate-400 text-[11px] uppercase border-b border-slate-800">
                  <tr>
                    <th className="px-4 py-3">Rank</th>
                    <th className="px-4 py-3">Hypothesis</th>
                    <th className="px-4 py-3">Relevance</th>
                    <th className="px-4 py-3">Support</th>
                    <th className="px-4 py-3">Integrity</th>
                    <th className="px-4 py-3">Penalty</th>
                    <th className="px-4 py-3">Impact</th>
                    <th className="px-4 py-3">Priority Score</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {(prioritizedList.length > 0 ? prioritizedList : hypotheses).map((item, idx) => {
                    const hypId = item.hypothesis_id;
                    const pScore = item.priority_score ?? 50.0;
                    const dims = item.dimension_scores || {};
                    return (
                      <tr key={hypId} className="hover:bg-slate-800/50">
                        <td className="px-4 py-3 font-mono text-indigo-400 font-bold">#{idx + 1}</td>
                        <td className="px-4 py-3 font-mono text-slate-200">{hypId}</td>
                        <td className="px-4 py-3 font-mono text-slate-400">{dims.relevance_score?.toFixed(2) ?? '-'}</td>
                        <td className="px-4 py-3 font-mono text-emerald-400">{dims.evidence_support_score?.toFixed(2) ?? '-'}</td>
                        <td className="px-4 py-3 font-mono text-slate-400">{dims.evidence_quality_score?.toFixed(2) ?? '-'}</td>
                        <td className="px-4 py-3 font-mono text-rose-400">{dims.contradiction_penalty?.toFixed(2) ?? '-'}</td>
                        <td className="px-4 py-3 font-mono text-amber-400">{dims.potential_impact_score?.toFixed(2) ?? '-'}</td>
                        <td className="px-4 py-3 font-mono font-bold text-indigo-300">{pScore.toFixed(1)}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* TAB 5: EXPERIMENT BRIDGING & GOVERNANCE */}
      {activeTab === 'governance_experiments' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Left Column: Experiment Bridging */}
          <div className="bg-slate-800/40 border border-slate-800 rounded-xl p-5 space-y-4">
            <h3 className="text-sm font-bold text-slate-200 uppercase tracking-wider flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-cyan-400"></span>
              Stage 383 Experiment Candidate Bridging
            </h3>
            <p className="text-xs text-slate-400">
              Transform hypotheses into non-executing candidate proposals with explicit safety budgets and capability bindings.
            </p>

            <div className="space-y-3 text-xs">
              <div>
                <label className="text-slate-400 block mb-1">Target Hypothesis</label>
                <div className="p-2.5 bg-slate-900 rounded border border-slate-800 font-mono text-slate-200">
                  {selectedHypothesis?.hypothesis_id || 'None selected'}
                </div>
              </div>

              <div>
                <label className="text-slate-400 block mb-1">Experiment Objective</label>
                <input
                  type="text"
                  value={experimentObjective}
                  onChange={(e) => setExperimentObjective(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white"
                />
              </div>

              <div className="flex gap-2 pt-1">
                <button
                  onClick={handlePlanRequirements}
                  disabled={!selectedHypothesis || planningRequirements}
                  className="px-3 py-2 bg-slate-700 hover:bg-slate-600 text-slate-200 rounded-lg text-xs font-semibold transition disabled:opacity-50"
                >
                  Plan Evidence Requirements
                </button>
                <button
                  onClick={handleCreateProposal}
                  disabled={!selectedHypothesis || planningRequirements}
                  className="px-3 py-2 bg-cyan-600 hover:bg-cyan-500 text-white rounded-lg text-xs font-semibold shadow transition disabled:opacity-50"
                >
                  Generate Non-Executing Proposal
                </button>
              </div>

              {experimentProposal && (
                <div className="p-3 bg-cyan-950/30 border border-cyan-500/30 rounded-lg space-y-2 mt-3">
                  <div className="flex justify-between items-center">
                    <span className="font-mono text-cyan-300 font-bold">{experimentProposal.proposal_id}</span>
                    <span className="px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-400 font-mono text-[10px]">
                      is_executable={String(experimentProposal.is_executable)}
                    </span>
                  </div>
                  <p className="text-slate-300 text-xs">{experimentProposal.experiment_objective}</p>
                  <div className="text-[11px] text-slate-400 font-mono">
                    Capability: {experimentProposal.mapped_capability_id} (Budget: {experimentProposal.offline_probe_budget})
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Right Column: Human Review & Lifecycle Transition */}
          <div className="bg-slate-800/40 border border-slate-800 rounded-xl p-5 space-y-4">
            <h3 className="text-sm font-bold text-slate-200 uppercase tracking-wider flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-indigo-400"></span>
              Human Review & Lifecycle Governance
            </h3>
            <p className="text-xs text-slate-400">
              Transition hypothesis lifecycle state with immutable operator decision audit log.
            </p>

            <form onSubmit={handleReviewSubmit} className="space-y-3 text-xs">
              <div>
                <label className="text-slate-400 block mb-1">Target Hypothesis</label>
                <div className="p-2.5 bg-slate-900 rounded border border-slate-800 font-mono text-slate-200 flex justify-between">
                  <span>{selectedHypothesis?.hypothesis_id || 'None'}</span>
                  <span className="text-indigo-400">Current: {selectedHypothesis?.current_status}</span>
                </div>
              </div>

              <div>
                <label className="text-slate-400 block mb-1">New Lifecycle State</label>
                <select
                  value={newStatusInput}
                  onChange={(e) => setNewStatusInput(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white"
                >
                  <option value="CANDIDATE">CANDIDATE</option>
                  <option value="UNDER_EVALUATION">UNDER_EVALUATION</option>
                  <option value="SUPPORTED">SUPPORTED</option>
                  <option value="PARTIALLY_SUPPORTED">PARTIALLY_SUPPORTED</option>
                  <option value="CONTRADICTED">CONTRADICTED</option>
                  <option value="INCONCLUSIVE">INCONCLUSIVE</option>
                  <option value="SUPERSEDED">SUPERSEDED</option>
                  <option value="REJECTED">REJECTED</option>
                  <option value="ARCHIVED">ARCHIVED</option>
                </select>
              </div>

              <div>
                <label className="text-slate-400 block mb-1">Reviewer Operator ID</label>
                <input
                  type="text"
                  value={reviewerInput}
                  onChange={(e) => setReviewerInput(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white font-mono"
                />
              </div>

              <div>
                <label className="text-slate-400 block mb-1">Audit Decision Rationale (Mandatory)</label>
                <textarea
                  rows={3}
                  value={reviewRationale}
                  onChange={(e) => setReviewRationale(e.target.value)}
                  placeholder="Explain why this hypothesis is being transitioned based on verified evidence..."
                  className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white"
                />
              </div>

              <button
                type="submit"
                disabled={!selectedHypothesis || reviewSubmitting}
                className="w-full py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-semibold shadow transition disabled:opacity-50"
              >
                {reviewSubmitting ? 'Committing Review...' : 'Commit Human Review Decision'}
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
