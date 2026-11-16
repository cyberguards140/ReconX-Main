import React, { useState, useEffect } from 'react';
import {
  FlaskConical,
  Play,
  CheckCircle,
  XCircle,
  AlertTriangle,
  Shield,
  Layers,
  RefreshCw,
  Info,
  Clock,
  ArrowRight,
  TrendingUp,
  FileText,
  UserCheck,
  Ban,
  Sliders,
  Check,
  ChevronRight
} from 'lucide-react';
import {
  getOptimizationDiagnostics,
  listExperiments,
  getExperiment,
  simulateExperiment,
  submitExperimentForReview,
  reviewExperiment,
  modifyExperimentConfiguration,
  evaluateExperiment
} from '../api/researchOptimization';

export default function ResearchExperimentCockpit({ activeWorkflowId = null }) {
  const [loading, setLoading] = useState(true);
  const [diagnostics, setDiagnostics] = useState(null);
  const [experiments, setExperiments] = useState([]);
  const [selectedExperiment, setSelectedExperiment] = useState(null);
  const [activeSubTab, setActiveSubTab] = useState('hypothesis'); // 'hypothesis' | 'simulation' | 'evaluation' | 'review'
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [actionLoading, setActionLoading] = useState(false);
  const [actionFeedback, setActionFeedback] = useState(null);

  // Review modal / inline form state
  const [operatorId, setOperatorId] = useState('researcher-local');
  const [reviewNotes, setReviewNotes] = useState('');
  const [blockReason, setBlockReason] = useState('');
  const [showConfigEdit, setShowConfigEdit] = useState(false);
  const [configJson, setConfigJson] = useState('{}');

  useEffect(() => {
    loadData();
  }, [statusFilter]);

  async function loadData() {
    setLoading(true);
    try {
      const [diag, exps] = await Promise.all([
        getOptimizationDiagnostics(),
        listExperiments(statusFilter === 'ALL' ? null : statusFilter)
      ]);
      setDiagnostics(diag);
      setExperiments(exps);
      if (exps.length > 0) {
        // preserve or select first
        if (selectedExperiment) {
          const match = exps.find(e => e.experiment_id === selectedExperiment.experiment_id);
          setSelectedExperiment(match || exps[0]);
        } else {
          setSelectedExperiment(exps[0]);
        }
      } else {
        setSelectedExperiment(null);
      }
    } catch (err) {
      console.error('Failed to load optimization experiments:', err);
    } finally {
      setLoading(false);
    }
  }

  async function handleSimulate() {
    if (!selectedExperiment) return;
    setActionLoading(true);
    setActionFeedback(null);
    try {
      const res = await simulateExperiment(selectedExperiment.experiment_id);
      setActionFeedback({ type: 'success', message: res.message || 'Simulation completed successfully.' });
      await refreshCurrentExperiment();
      setActiveSubTab('simulation');
    } catch (err) {
      setActionFeedback({ type: 'error', message: err.message || 'Simulation failed.' });
    } finally {
      setActionLoading(false);
    }
  }

  async function handleSubmitReview() {
    if (!selectedExperiment) return;
    setActionLoading(true);
    setActionFeedback(null);
    try {
      const res = await submitExperimentForReview(selectedExperiment.experiment_id);
      setActionFeedback({ type: 'success', message: res.message || 'Submitted for review.' });
      await refreshCurrentExperiment();
    } catch (err) {
      setActionFeedback({ type: 'error', message: err.message || 'Submission failed.' });
    } finally {
      setActionLoading(false);
    }
  }

  async function handleApprove() {
    if (!selectedExperiment) return;
    setActionLoading(true);
    setActionFeedback(null);
    try {
      const res = await reviewExperiment(selectedExperiment.experiment_id, {
        action: 'APPROVE',
        operator_id: operatorId,
        notes: reviewNotes || 'Approved for offline evaluation.'
      });
      setActionFeedback({ type: 'success', message: res.message || 'Experiment approved.' });
      await refreshCurrentExperiment();
    } catch (err) {
      setActionFeedback({ type: 'error', message: err.message || 'Approval failed.' });
    } finally {
      setActionLoading(false);
    }
  }

  async function handleBlock() {
    if (!selectedExperiment || !blockReason) return;
    setActionLoading(true);
    setActionFeedback(null);
    try {
      const res = await reviewExperiment(selectedExperiment.experiment_id, {
        action: 'BLOCK',
        operator_id: operatorId,
        notes: blockReason
      });
      setActionFeedback({ type: 'warning', message: res.message || 'Experiment marked BLOCKED.' });
      await refreshCurrentExperiment();
    } catch (err) {
      setActionFeedback({ type: 'error', message: err.message || 'Block action failed.' });
    } finally {
      setActionLoading(false);
    }
  }

  async function handleModifyConfig() {
    if (!selectedExperiment) return;
    let parsed;
    try {
      parsed = JSON.parse(configJson);
    } catch {
      setActionFeedback({ type: 'error', message: 'Invalid JSON configuration syntax.' });
      return;
    }
    setActionLoading(true);
    setActionFeedback(null);
    try {
      const res = await modifyExperimentConfiguration(selectedExperiment.experiment_id, parsed);
      setActionFeedback({ type: 'info', message: res.message || 'Configuration modified. Revision bumped.' });
      setShowConfigEdit(false);
      await refreshCurrentExperiment();
    } catch (err) {
      setActionFeedback({ type: 'error', message: err.message || 'Modification failed.' });
    } finally {
      setActionLoading(false);
    }
  }

  async function handleEvaluate() {
    if (!selectedExperiment) return;
    setActionLoading(true);
    setActionFeedback(null);
    try {
      const res = await evaluateExperiment(selectedExperiment.experiment_id);
      setActionFeedback({ type: 'success', message: res.message || 'Evaluation completed.' });
      await refreshCurrentExperiment();
      setActiveSubTab('evaluation');
    } catch (err) {
      setActionFeedback({ type: 'error', message: err.message || 'Evaluation failed.' });
    } finally {
      setActionLoading(false);
    }
  }

  async function refreshCurrentExperiment() {
    if (!selectedExperiment) return;
    try {
      const exp = await getExperiment(selectedExperiment.experiment_id);
      setSelectedExperiment(exp);
      const exps = await listExperiments(statusFilter === 'ALL' ? null : statusFilter);
      setExperiments(exps);
    } catch (err) {
      console.error('Failed to refresh experiment:', err);
    }
  }

  const getStatusBadge = (status) => {
    switch (status) {
      case 'EVALUATED':
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-emerald-900/50 text-emerald-300 border border-emerald-700/50">EVALUATED</span>;
      case 'APPROVED_FOR_EVALUATION':
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-cyan-900/50 text-cyan-300 border border-cyan-700/50">APPROVED</span>;
      case 'READY_FOR_REVIEW':
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-blue-900/50 text-blue-300 border border-blue-700/50">IN REVIEW</span>;
      case 'BLOCKED':
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-rose-900/50 text-rose-300 border border-rose-700/50">BLOCKED</span>;
      case 'INCONCLUSIVE':
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-amber-900/50 text-amber-300 border border-amber-700/50">INCONCLUSIVE</span>;
      default:
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-slate-800 text-slate-300 border border-slate-700">DRAFT</span>;
    }
  };

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 font-sans">
      {/* Top Header & Diagnostics Bar */}
      <div className="px-6 py-4 bg-slate-900/80 border-b border-slate-800 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-indigo-950/70 text-indigo-400 rounded-lg border border-indigo-700/40">
            <FlaskConical className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-lg font-bold tracking-tight text-white">Stage 383: Adaptive Research Optimization</h2>
              <span className="text-xs px-2 py-0.5 rounded bg-indigo-900/50 text-indigo-300 border border-indigo-700/50 font-mono">
                HZN-383-ADAPTIVE-OPTIMIZATION
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-0.5">
              Evidence-based strategy improvement, hypothesis synthesis & safe offline experiment evaluation
            </p>
          </div>
        </div>

        {/* Safety Invariant & Offline Guarantee */}
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-md bg-slate-800/80 border border-slate-700 text-xs">
            <Shield className="w-4 h-4 text-emerald-400" />
            <span className="text-slate-300 font-medium">HZN-383-NO-IMPLICIT-EXECUTION-EXPERIMENT</span>
            <span className="px-1.5 py-0.2 rounded bg-emerald-950 text-emerald-400 font-mono text-[10px] border border-emerald-800">
              Budget: 0 requests
            </span>
          </div>

          <button
            onClick={loadData}
            disabled={loading}
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-slate-300 bg-slate-800 hover:bg-slate-700 rounded-md border border-slate-700 transition"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
        </div>
      </div>

      {/* Action Feedback Banner */}
      {actionFeedback && (
        <div className={`px-6 py-2.5 text-xs font-medium flex items-center justify-between ${
          actionFeedback.type === 'error' ? 'bg-rose-950/80 text-rose-200 border-b border-rose-800' :
          actionFeedback.type === 'warning' ? 'bg-amber-950/80 text-amber-200 border-b border-amber-800' :
          actionFeedback.type === 'info' ? 'bg-cyan-950/80 text-cyan-200 border-b border-cyan-800' :
          'bg-emerald-950/80 text-emerald-200 border-b border-emerald-800'
        }`}>
          <div className="flex items-center gap-2">
            {actionFeedback.type === 'error' ? <AlertTriangle className="w-4 h-4 text-rose-400" /> : <CheckCircle className="w-4 h-4 text-emerald-400" />}
            <span>{actionFeedback.message}</span>
          </div>
          <button onClick={() => setActionFeedback(null)} className="text-slate-400 hover:text-white">&times;</button>
        </div>
      )}

      {/* Main Workspace Split View */}
      <div className="flex-1 flex overflow-hidden">
        {/* Left Column: Experiments List */}
        <div className="w-80 border-r border-slate-800 bg-slate-900/40 flex flex-col">
          {/* Status Filter */}
          <div className="p-3 border-b border-slate-800 flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Experiments</span>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="bg-slate-800 border border-slate-700 text-slate-300 rounded px-2 py-1 text-xs"
            >
              <option value="ALL">All Statuses</option>
              <option value="DRAFT">Draft</option>
              <option value="READY_FOR_REVIEW">In Review</option>
              <option value="APPROVED_FOR_EVALUATION">Approved</option>
              <option value="EVALUATED">Evaluated</option>
              <option value="BLOCKED">Blocked</option>
            </select>
          </div>

          {/* List items */}
          <div className="flex-1 overflow-y-auto divide-y divide-slate-800/60">
            {experiments.length === 0 ? (
              <div className="p-6 text-center text-slate-500 text-xs">
                No experiments match filter.
              </div>
            ) : (
              experiments.map((exp) => {
                const isSelected = selectedExperiment && selectedExperiment.experiment_id === exp.experiment_id;
                return (
                  <button
                    key={exp.experiment_id}
                    onClick={() => {
                      setSelectedExperiment(exp);
                      setActionFeedback(null);
                      setShowConfigEdit(false);
                    }}
                    className={`w-full text-left p-3.5 transition flex flex-col gap-1.5 ${
                      isSelected
                        ? 'bg-indigo-950/40 border-l-2 border-indigo-500'
                        : 'hover:bg-slate-800/40'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-[11px] text-slate-400">
                        {exp.experiment_id} <span className="text-slate-500">v{exp.revision}</span>
                      </span>
                      {getStatusBadge(exp.status)}
                    </div>
                    <div className="text-xs font-medium text-slate-200 line-clamp-2">
                      {exp.title}
                    </div>
                    <div className="flex items-center justify-between text-[11px] text-slate-500 mt-0.5">
                      <span className="truncate max-w-[140px]">{exp.baseline_workflow_id}</span>
                      <span className="text-indigo-400">{exp.hypothesis?.primary_metric?.replace(/_/g, ' ')}</span>
                    </div>
                  </button>
                );
              })
            )}
          </div>
        </div>

        {/* Right Column: Experiment Inspector & Controls */}
        <div className="flex-1 flex flex-col bg-slate-950 overflow-y-auto">
          {selectedExperiment ? (
            <div className="p-6 max-w-5xl mx-auto w-full flex flex-col gap-6">
              {/* Header Box */}
              <div className="p-5 rounded-xl bg-slate-900/90 border border-slate-800 flex flex-col gap-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-sm font-semibold text-indigo-400">{selectedExperiment.experiment_id}</span>
                    <span className="px-2 py-0.5 rounded text-xs bg-slate-800 text-slate-300 font-mono">
                      Revision {selectedExperiment.revision}
                    </span>
                    {getStatusBadge(selectedExperiment.status)}
                  </div>
                  <div className="text-xs text-slate-400 flex items-center gap-2">
                    <Clock className="w-3.5 h-3.5" />
                    <span>Created {new Date(selectedExperiment.created_at).toLocaleDateString()}</span>
                  </div>
                </div>

                <h1 className="text-xl font-bold text-white tracking-tight">{selectedExperiment.title}</h1>
                <p className="text-xs text-slate-300 leading-relaxed">{selectedExperiment.research_objective}</p>

                {/* Sub-Tabs */}
                <div className="flex items-center gap-2 pt-2 border-t border-slate-800">
                  <button
                    onClick={() => setActiveSubTab('hypothesis')}
                    className={`px-3 py-1.5 rounded-md text-xs font-medium transition ${
                      activeSubTab === 'hypothesis'
                        ? 'bg-indigo-600 text-white'
                        : 'text-slate-400 hover:text-white hover:bg-slate-800'
                    }`}
                  >
                    Hypothesis & Guardrails
                  </button>
                  <button
                    onClick={() => setActiveSubTab('simulation')}
                    className={`px-3 py-1.5 rounded-md text-xs font-medium transition ${
                      activeSubTab === 'simulation'
                        ? 'bg-indigo-600 text-white'
                        : 'text-slate-400 hover:text-white hover:bg-slate-800'
                    }`}
                  >
                    Non-Executing Simulation
                    {selectedExperiment.simulation_result && (
                      <span className="ml-1.5 px-1.5 py-0.2 rounded bg-indigo-900 text-indigo-200 text-[10px]">
                        {selectedExperiment.simulation_result.outcome}
                      </span>
                    )}
                  </button>
                  <button
                    onClick={() => setActiveSubTab('evaluation')}
                    className={`px-3 py-1.5 rounded-md text-xs font-medium transition ${
                      activeSubTab === 'evaluation'
                        ? 'bg-indigo-600 text-white'
                        : 'text-slate-400 hover:text-white hover:bg-slate-800'
                    }`}
                  >
                    Cohort Evaluation
                    {selectedExperiment.evaluation_result && (
                      <span className="ml-1.5 px-1.5 py-0.2 rounded bg-emerald-900 text-emerald-200 text-[10px]">
                        {selectedExperiment.evaluation_result.outcome}
                      </span>
                    )}
                  </button>
                  <button
                    onClick={() => setActiveSubTab('review')}
                    className={`px-3 py-1.5 rounded-md text-xs font-medium transition ${
                      activeSubTab === 'review'
                        ? 'bg-indigo-600 text-white'
                        : 'text-slate-400 hover:text-white hover:bg-slate-800'
                    }`}
                  >
                    Review & Controls
                  </button>
                </div>
              </div>

              {/* Sub-Tab 1: Hypothesis & Guardrails */}
              {activeSubTab === 'hypothesis' && (
                <div className="flex flex-col gap-5">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 flex flex-col gap-2">
                      <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Observed Failure / Shortfall</span>
                      <p className="text-xs text-slate-200 leading-relaxed">{selectedExperiment.hypothesis?.observed_problem}</p>
                    </div>

                    <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 flex flex-col gap-2">
                      <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Proposed Controlled Change</span>
                      <p className="text-xs text-indigo-300 leading-relaxed font-mono">{selectedExperiment.hypothesis?.proposed_change}</p>
                    </div>
                  </div>

                  <div className="p-4 rounded-lg bg-indigo-950/20 border border-indigo-900/40 flex flex-col gap-2">
                    <span className="text-xs font-semibold text-indigo-400 uppercase tracking-wider">Hypothesized Causal Mechanism</span>
                    <p className="text-xs text-slate-200 leading-relaxed italic">{selectedExperiment.hypothesis?.expected_mechanism}</p>
                  </div>

                  {/* Primary Metric & Falsification */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 flex flex-col gap-2">
                      <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Primary Empirical Metric</span>
                      <div className="text-sm font-bold text-emerald-400 font-mono">
                        {selectedExperiment.hypothesis?.primary_metric}
                      </div>
                      <span className="text-[11px] text-slate-500">Target outcome measured between baseline and candidate</span>
                    </div>

                    <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 flex flex-col gap-2">
                      <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Falsification Criteria</span>
                      <p className="text-xs text-rose-300 leading-relaxed font-mono">{selectedExperiment.hypothesis?.falsification_criteria}</p>
                    </div>
                  </div>

                  {/* Mandatory Security Guardrails */}
                  <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 flex flex-col gap-3">
                    <div className="flex items-center gap-2">
                      <Shield className="w-4 h-4 text-emerald-400" />
                      <span className="text-xs font-semibold text-slate-300 uppercase tracking-wider">Mandatory Security Guardrails</span>
                    </div>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                      {selectedExperiment.hypothesis?.guardrail_metrics?.map((g) => (
                        <div key={g} className="flex items-center gap-2 p-2 rounded bg-slate-800/60 text-xs text-slate-300 border border-slate-700/60">
                          <Check className="w-3.5 h-3.5 text-emerald-400" />
                          <span className="font-mono text-[11px]">{g}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}

              {/* Sub-Tab 2: Non-Executing Simulation */}
              {activeSubTab === 'simulation' && (
                <div className="flex flex-col gap-5">
                  <div className="flex items-center justify-between p-4 rounded-lg bg-slate-900/60 border border-slate-800">
                    <div>
                      <h4 className="text-sm font-semibold text-white">Offline Strategy Simulator</h4>
                      <p className="text-xs text-slate-400">
                        Tests DAG validity, contract compatibility, and cost projection without network calls
                      </p>
                    </div>
                    <button
                      onClick={handleSimulate}
                      disabled={actionLoading}
                      className="flex items-center gap-2 px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-md text-xs font-semibold transition"
                    >
                      <Play className="w-3.5 h-3.5 fill-current" />
                      Run Simulation Preview
                    </button>
                  </div>

                  {selectedExperiment.simulation_result ? (
                    <div className="flex flex-col gap-4">
                      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                        <div className="p-4 rounded-lg bg-slate-900/40 border border-slate-800">
                          <span className="text-[11px] font-semibold text-slate-400 uppercase">Simulation Outcome</span>
                          <div className="text-sm font-bold text-white mt-1">
                            {selectedExperiment.simulation_result.outcome}
                          </div>
                        </div>

                        <div className="p-4 rounded-lg bg-slate-900/40 border border-slate-800">
                          <span className="text-[11px] font-semibold text-slate-400 uppercase">Structural Validity</span>
                          <div className={`text-sm font-bold mt-1 ${selectedExperiment.simulation_result.is_structurally_valid ? 'text-emerald-400' : 'text-rose-400'}`}>
                            {selectedExperiment.simulation_result.is_structurally_valid ? 'Valid (DAG acyclic)' : 'Invalid DAG'}
                          </div>
                        </div>

                        <div className="p-4 rounded-lg bg-slate-900/40 border border-slate-800">
                          <span className="text-[11px] font-semibold text-slate-400 uppercase">Est. Processing Cost</span>
                          <div className="text-sm font-bold text-cyan-400 mt-1 font-mono">
                            {selectedExperiment.simulation_result.estimated_processing_cost_seconds ? `${selectedExperiment.simulation_result.estimated_processing_cost_seconds.toFixed(2)}s` : '0.00s'}
                          </div>
                        </div>
                      </div>

                      {/* Assumptions */}
                      <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 flex flex-col gap-2">
                        <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Simulation Assumptions</span>
                        <ul className="list-disc list-inside text-xs text-slate-300 space-y-1">
                          {selectedExperiment.simulation_result.simulation_assumptions?.map((asm, idx) => (
                            <li key={idx}>{asm}</li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  ) : (
                    <div className="p-8 text-center rounded-lg border border-dashed border-slate-800 text-slate-500 text-xs">
                      No simulation preview generated yet. Click "Run Simulation Preview" above.
                    </div>
                  )}
                </div>
              )}

              {/* Sub-Tab 3: Cohort Evaluation */}
              {activeSubTab === 'evaluation' && (
                <div className="flex flex-col gap-5">
                  <div className="flex items-center justify-between p-4 rounded-lg bg-slate-900/60 border border-slate-800">
                    <div>
                      <h4 className="text-sm font-semibold text-white">Empirical Cohort Evaluator</h4>
                      <p className="text-xs text-slate-400">
                        Compares historical baseline vs candidate runs under strict security guardrails
                      </p>
                    </div>
                    {selectedExperiment.status === 'APPROVED_FOR_EVALUATION' ? (
                      <button
                        onClick={handleEvaluate}
                        disabled={actionLoading}
                        className="flex items-center gap-2 px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-md text-xs font-semibold transition"
                      >
                        <TrendingUp className="w-3.5 h-3.5" />
                        Evaluate Cohorts
                      </button>
                    ) : (
                      <span className="text-xs text-slate-500 italic">
                        Evaluation requires APPROVED_FOR_EVALUATION status
                      </span>
                    )}
                  </div>

                  {selectedExperiment.evaluation_result ? (
                    <div className="flex flex-col gap-4">
                      {/* Metric Comparison Card */}
                      <div className="p-5 rounded-lg bg-slate-900/80 border border-slate-800 flex flex-col gap-3">
                        <div className="flex items-center justify-between">
                          <span className="text-xs font-semibold text-slate-400 uppercase">
                            Metric: {selectedExperiment.evaluation_result.primary_metric}
                          </span>
                          <span className="px-2 py-0.5 rounded text-xs font-bold font-mono bg-emerald-950 text-emerald-300 border border-emerald-800">
                            {selectedExperiment.evaluation_result.outcome}
                          </span>
                        </div>

                        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-2">
                          <div className="p-3 bg-slate-800/50 rounded border border-slate-700/60">
                            <span className="text-[10px] text-slate-400 uppercase">Baseline (N={selectedExperiment.evaluation_result.baseline_sample_size})</span>
                            <div className="text-lg font-bold font-mono text-slate-200 mt-1">
                              {(selectedExperiment.evaluation_result.baseline_value * 100).toFixed(1)}%
                            </div>
                          </div>

                          <div className="p-3 bg-slate-800/50 rounded border border-slate-700/60">
                            <span className="text-[10px] text-slate-400 uppercase">Candidate (N={selectedExperiment.evaluation_result.candidate_sample_size})</span>
                            <div className="text-lg font-bold font-mono text-cyan-300 mt-1">
                              {(selectedExperiment.evaluation_result.candidate_value * 100).toFixed(1)}%
                            </div>
                          </div>

                          <div className="p-3 bg-slate-800/50 rounded border border-slate-700/60">
                            <span className="text-[10px] text-slate-400 uppercase">Absolute Delta</span>
                            <div className={`text-lg font-bold font-mono mt-1 ${
                              selectedExperiment.evaluation_result.absolute_delta >= 0 ? 'text-emerald-400' : 'text-rose-400'
                            }`}>
                              {selectedExperiment.evaluation_result.absolute_delta >= 0 ? '+' : ''}
                              {(selectedExperiment.evaluation_result.absolute_delta * 100).toFixed(1)}%
                            </div>
                          </div>
                        </div>

                        <div className="p-3 bg-slate-950 rounded text-xs text-slate-300 mt-1 border border-slate-800">
                          <span className="font-semibold text-slate-400">Rationale: </span>
                          {selectedExperiment.evaluation_result.outcome_rationale}
                        </div>
                      </div>

                      {/* Guardrail Check Results */}
                      <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 flex flex-col gap-3">
                        <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Guardrail Invariant Verifications</span>
                        <div className="divide-y divide-slate-800">
                          {selectedExperiment.evaluation_result.guardrail_results?.map((g, idx) => (
                            <div key={idx} className="py-2.5 flex items-start justify-between gap-3 text-xs">
                              <div className="flex items-center gap-2">
                                {g.passed ? <CheckCircle className="w-4 h-4 text-emerald-400" /> : <XCircle className="w-4 h-4 text-rose-400" />}
                                <span className="font-mono text-slate-200">{g.guardrail}</span>
                              </div>
                              <span className="text-slate-400 text-right max-w-md">{g.rationale}</span>
                            </div>
                          ))}
                        </div>
                      </div>
                    </div>
                  ) : (
                    <div className="p-8 text-center rounded-lg border border-dashed border-slate-800 text-slate-500 text-xs">
                      No evaluation record. Ensure experiment is approved, then run evaluation.
                    </div>
                  )}
                </div>
              )}

              {/* Sub-Tab 4: Review & Invalidation Controls */}
              {activeSubTab === 'review' && (
                <div className="flex flex-col gap-5">
                  <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 flex flex-col gap-3">
                    <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Approval Integrity & Version Binding</span>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
                      <div className="p-3 bg-slate-800/40 rounded border border-slate-700/60">
                        <span className="text-slate-400">Current Revision:</span>
                        <div className="font-mono font-bold text-white mt-0.5">{selectedExperiment.revision}</div>
                      </div>
                      <div className="p-3 bg-slate-800/40 rounded border border-slate-700/60">
                        <span className="text-slate-400">Approved Revision:</span>
                        <div className="font-mono font-bold text-white mt-0.5">{selectedExperiment.approved_revision || 'Not Approved'}</div>
                      </div>
                    </div>
                    {selectedExperiment.approved_by && (
                      <p className="text-xs text-slate-400">
                        Approved by <span className="text-indigo-300 font-semibold">{selectedExperiment.approved_by}</span> on {new Date(selectedExperiment.approved_at).toLocaleString()}
                      </p>
                    )}
                  </div>

                  {/* Actions depending on status */}
                  <div className="p-5 rounded-lg bg-slate-900/60 border border-slate-800 flex flex-col gap-4">
                    <span className="text-xs font-semibold text-slate-300 uppercase tracking-wider">Lifecycle Actions</span>

                    {selectedExperiment.status === 'DRAFT' && (
                      <div className="flex items-center justify-between p-3 bg-slate-800/40 rounded border border-slate-700">
                        <div>
                          <div className="text-xs font-semibold text-white">Submit for Human Review</div>
                          <div className="text-[11px] text-slate-400">Transitions DRAFT to READY_FOR_REVIEW for safety assessment.</div>
                        </div>
                        <button
                          onClick={handleSubmitReview}
                          disabled={actionLoading}
                          className="px-3 py-1.5 bg-blue-600 hover:bg-blue-500 text-white rounded text-xs font-semibold transition"
                        >
                          Submit
                        </button>
                      </div>
                    )}

                    {(selectedExperiment.status === 'READY_FOR_REVIEW' || selectedExperiment.status === 'DRAFT') && (
                      <div className="flex flex-col gap-3 p-4 bg-slate-800/40 rounded border border-slate-700">
                        <div className="text-xs font-semibold text-white">Reviewer Decision</div>
                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                          <div>
                            <label className="text-[11px] text-slate-400">Operator ID</label>
                            <input
                              type="text"
                              value={operatorId}
                              onChange={(e) => setOperatorId(e.target.value)}
                              className="w-full bg-slate-900 border border-slate-700 rounded px-2.5 py-1 text-xs text-slate-200 mt-1"
                            />
                          </div>
                          <div>
                            <label className="text-[11px] text-slate-400">Review Notes / Rationale</label>
                            <input
                              type="text"
                              value={reviewNotes}
                              onChange={(e) => setReviewNotes(e.target.value)}
                              placeholder="e.g., Safe offline configuration."
                              className="w-full bg-slate-900 border border-slate-700 rounded px-2.5 py-1 text-xs text-slate-200 mt-1"
                            />
                          </div>
                        </div>

                        <div className="flex items-center gap-3 mt-2">
                          <button
                            onClick={handleApprove}
                            disabled={actionLoading}
                            className="flex items-center gap-1.5 px-3 py-1.5 bg-emerald-600 hover:bg-emerald-500 text-white rounded text-xs font-semibold transition"
                          >
                            <UserCheck className="w-3.5 h-3.5" />
                            Approve for Evaluation
                          </button>
                        </div>
                      </div>
                    )}

                    {/* Block Action */}
                    {selectedExperiment.status !== 'BLOCKED' && (
                      <div className="flex flex-col gap-2 p-3 bg-rose-950/20 rounded border border-rose-900/40">
                        <div className="text-xs font-semibold text-rose-300">Block Experiment</div>
                        <div className="flex gap-2">
                          <input
                            type="text"
                            value={blockReason}
                            onChange={(e) => setBlockReason(e.target.value)}
                            placeholder="Reason for blocking..."
                            className="flex-1 bg-slate-900 border border-slate-700 rounded px-2.5 py-1 text-xs text-slate-200"
                          />
                          <button
                            onClick={handleBlock}
                            disabled={actionLoading || !blockReason}
                            className="px-3 py-1 bg-rose-600 hover:bg-rose-500 text-white rounded text-xs font-semibold transition disabled:opacity-50"
                          >
                            Block
                          </button>
                        </div>
                      </div>
                    )}

                    {/* Configuration Modification (Revision Invalidation Demonstration) */}
                    <div className="flex flex-col gap-3 p-4 bg-slate-800/40 rounded border border-slate-700">
                      <div className="flex items-center justify-between">
                        <div>
                          <div className="text-xs font-semibold text-white">Modify Candidate Configuration</div>
                          <div className="text-[11px] text-amber-400">
                            Modifying configuration automatically increments revision and invalidates prior approvals!
                          </div>
                        </div>
                        <button
                          onClick={() => {
                            setConfigJson(JSON.stringify(selectedExperiment.candidate_configuration_change || {}, null, 2));
                            setShowConfigEdit(!showConfigEdit);
                          }}
                          className="px-3 py-1 bg-slate-700 hover:bg-slate-600 text-slate-200 rounded text-xs font-medium"
                        >
                          {showConfigEdit ? 'Cancel' : 'Edit Config'}
                        </button>
                      </div>

                      {showConfigEdit && (
                        <div className="flex flex-col gap-2 mt-2">
                          <textarea
                            value={configJson}
                            onChange={(e) => setConfigJson(e.target.value)}
                            rows={4}
                            className="w-full bg-slate-950 font-mono text-xs text-cyan-300 border border-slate-700 rounded p-2"
                          />
                          <button
                            onClick={handleModifyConfig}
                            disabled={actionLoading}
                            className="self-end px-3 py-1.5 bg-amber-600 hover:bg-amber-500 text-white rounded text-xs font-semibold transition"
                          >
                            Save Changes & Bump Revision
                          </button>
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="flex-1 flex items-center justify-center text-slate-500 text-sm">
              Select an experiment to inspect or simulate.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
