import React, { useState, useEffect } from 'react';
import {
  Award,
  CheckCircle,
  XCircle,
  AlertTriangle,
  Clock,
  RefreshCw,
  Shield,
  FileText,
  Ban,
  HelpCircle,
  TrendingUp,
  TrendingDown,
  Layers,
  ChevronRight,
  ChevronDown,
  Sparkles,
  Info,
  GitCommit,
  Check,
  Search,
} from 'lucide-react';
import {
  fetchStage381Status,
  fetchWorkflowQuality,
  assessWorkflowQuality,
  fetchWorkflowQualityFreshness,
  fetchWorkflowConfidence,
  fetchWorkflowRecommendations,
  listQualityAssessments,
  compareQualityAssessments,
} from '../api/workflowQuality';

export default function WorkflowQualityCockpit({ planId = 'PLAN-HZN-STAGE376-001', investigationId }) {
  const [assessment, setAssessment] = useState(null);
  const [loading, setLoading] = useState(true);
  const [evaluating, setEvaluating] = useState(false);
  const [stageDiagnostics, setStageDiagnostics] = useState(null);
  const [freshnessInfo, setFreshnessInfo] = useState(null);
  const [activeTab, setActiveTab] = useState('dimensions'); // 'dimensions' | 'gates' | 'recommendations' | 'comparison' | 'diagnostics'
  const [allAssessments, setAllAssessments] = useState([]);
  const [selectedCompareId, setSelectedCompareId] = useState('');
  const [comparisonResult, setComparisonResult] = useState(null);
  const [comparing, setComparing] = useState(false);

  useEffect(() => {
    loadData();
  }, [planId]);

  async function loadData() {
    setLoading(true);
    try {
      const [diag, qual, fresh, history] = await Promise.all([
        fetchStage381Status(),
        fetchWorkflowQuality(planId),
        fetchWorkflowQualityFreshness(planId),
        listQualityAssessments({ planId, limit: 10 }),
      ]);
      setStageDiagnostics(diag);
      setAssessment(qual);
      setFreshnessInfo(fresh);
      setAllAssessments(history);
      if (history.length > 1 && !selectedCompareId) {
        setSelectedCompareId(history[1].assessment_id);
      }
    } catch (err) {
      console.error('[WorkflowQualityCockpit] Error loading data:', err);
    } finally {
      setLoading(false);
    }
  }

  async function handleAssessQuality(force = true) {
    setEvaluating(true);
    try {
      const updated = await assessWorkflowQuality(planId, { force, investigationId });
      setAssessment(updated);
      const [fresh, history] = await Promise.all([
        fetchWorkflowQualityFreshness(planId),
        listQualityAssessments({ planId, limit: 10 }),
      ]);
      setFreshnessInfo(fresh);
      setAllAssessments(history);
    } catch (err) {
      console.error('[WorkflowQualityCockpit] Assess quality error:', err);
    } finally {
      setEvaluating(false);
    }
  }

  async function handleCompare(e) {
    e.preventDefault();
    if (!selectedCompareId || !assessment) return;
    setComparing(true);
    try {
      const res = await compareQualityAssessments({
        prevAssessmentId: selectedCompareId,
        currAssessmentId: assessment.assessment_id,
      });
      setComparisonResult(res);
    } catch (err) {
      console.error('[WorkflowQualityCockpit] Compare error:', err);
    } finally {
      setComparing(false);
    }
  }

  const getScoreColor = (score) => {
    if (score >= 80) return 'text-emerald-400';
    if (score >= 50) return 'text-amber-400';
    return 'text-rose-400';
  };

  const getScoreBg = (score) => {
    if (score >= 80) return 'bg-emerald-500/10 border-emerald-500/30';
    if (score >= 50) return 'bg-amber-500/10 border-amber-500/30';
    return 'bg-rose-500/10 border-rose-500/30';
  };

  const getClassificationBadge = (classification) => {
    switch (classification) {
      case 'HIGH':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
            <CheckCircle className="w-3.5 h-3.5" /> HIGH QUALITY
          </span>
        );
      case 'MODERATE':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-blue-500/20 text-blue-400 border border-blue-500/30">
            <Info className="w-3.5 h-3.5" /> MODERATE QUALITY
          </span>
        );
      case 'LOW':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-amber-500/20 text-amber-400 border border-amber-500/30">
            <AlertTriangle className="w-3.5 h-3.5" /> LOW QUALITY
          </span>
        );
      case 'BLOCKED':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-rose-500/20 text-rose-400 border border-rose-500/30">
            <Ban className="w-3.5 h-3.5" /> BLOCKED
          </span>
        );
      case 'STALE':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-orange-500/20 text-orange-400 border border-orange-500/30">
            <Clock className="w-3.5 h-3.5" /> STALE
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-slate-500/20 text-slate-400 border border-slate-500/30">
            <HelpCircle className="w-3.5 h-3.5" /> INSUFFICIENT DATA
          </span>
        );
    }
  };

  const getGateStatusBadge = (status) => {
    switch (status) {
      case 'PASSED':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-semibold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
            <Check className="w-3 h-3" /> PASSED
          </span>
        );
      case 'FAILED':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-semibold bg-rose-500/20 text-rose-400 border border-rose-500/30">
            <XCircle className="w-3 h-3" /> FAILED
          </span>
        );
      case 'STALE':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-semibold bg-orange-500/20 text-orange-400 border border-orange-500/30">
            <Clock className="w-3 h-3" /> STALE
          </span>
        );
      case 'BLOCKED':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-semibold bg-purple-500/20 text-purple-400 border border-purple-500/30">
            <Ban className="w-3 h-3" /> BLOCKED
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-semibold bg-slate-500/20 text-slate-400 border border-slate-500/30">
            NOT EVALUATED
          </span>
        );
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center p-12 text-slate-400">
        <RefreshCw className="w-6 h-6 animate-spin mr-3 text-cyan-400" />
        <span>Evaluating deterministic workflow quality & confidence...</span>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header Bar */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 p-4 rounded-xl bg-slate-900/80 border border-slate-800 backdrop-blur-sm">
        <div className="space-y-1">
          <div className="flex items-center gap-3">
            <Award className="w-6 h-6 text-cyan-400" />
            <h2 className="text-lg font-bold text-slate-100 tracking-wide">
              Workflow Quality & Verification Confidence
            </h2>
            <span className="text-xs px-2.5 py-0.5 rounded bg-cyan-950 text-cyan-400 border border-cyan-800/60 font-mono">
              Stage 381
            </span>
          </div>
          <p className="text-xs text-slate-400">
            Transparent scoring, confidence explanation, and mandatory gate evaluation.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {freshnessInfo?.is_stale ? (
            <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-orange-950/60 border border-orange-700/60 text-orange-300 text-xs">
              <Clock className="w-3.5 h-3.5" />
              <span>Assessment Stale</span>
            </div>
          ) : (
            <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-950/40 border border-emerald-700/40 text-emerald-400 text-xs">
              <CheckCircle className="w-3.5 h-3.5" />
              <span>Assessment Current</span>
            </div>
          )}

          <button
            onClick={() => handleAssessQuality(true)}
            disabled={evaluating}
            className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold transition disabled:opacity-50 shadow-sm shadow-cyan-900/30"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${evaluating ? 'animate-spin' : ''}`} />
            <span>{evaluating ? 'Evaluating...' : 'Recalculate Quality'}</span>
          </button>
        </div>
      </div>

      {/* Safety Notice & Sandbox Invariant Banner */}
      <div className="flex items-center justify-between px-4 py-2.5 rounded-lg bg-slate-950/80 border border-slate-800 text-xs text-slate-400">
        <div className="flex items-center gap-2">
          <Shield className="w-4 h-4 text-emerald-400 shrink-0" />
          <span>
            <strong className="text-slate-300">Sandbox Invariant:</strong>{' '}
            <code className="text-cyan-400">HZN-381-NO-IMPLICIT-EXECUTION-QUALITY</code> (offline budget: 0).
            Scoring recalculations never dispatch active operations or network probes.
          </span>
        </div>
        <div className="text-right hidden sm:block">
          <span className="text-slate-500">Plan: </span>
          <span className="font-mono text-slate-300 font-semibold">{planId}</span>
          <span className="text-slate-500 ml-2">Rev: </span>
          <span className="font-mono text-cyan-400">{assessment?.plan_revision || 1}</span>
        </div>
      </div>

      {/* Primary KPI Overview Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {/* Card 1: Composite Quality Score */}
        <div className={`p-5 rounded-xl border backdrop-blur-sm ${getScoreBg(assessment?.composite_quality_score || 0)} flex flex-col justify-between`}>
          <div>
            <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-1 flex items-center justify-between">
              <span>Quality Score</span>
              <Sparkles className="w-4 h-4 text-cyan-400" />
            </div>
            <div className="flex items-baseline gap-2">
              <span className={`text-4xl font-extrabold tracking-tight ${getScoreColor(assessment?.composite_quality_score || 0)}`}>
                {assessment?.composite_quality_score?.toFixed(1) || '0.0'}
              </span>
              <span className="text-sm font-medium text-slate-500">/ 100</span>
            </div>
          </div>
          <div className="mt-4 pt-3 border-t border-slate-800/40 flex items-center justify-between text-xs">
            <span className="text-slate-400">Classification:</span>
            {getClassificationBadge(assessment?.quality_classification)}
          </div>
        </div>

        {/* Card 2: Verification Confidence */}
        <div className="p-5 rounded-xl bg-slate-900/60 border border-slate-800 flex flex-col justify-between">
          <div>
            <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-1 flex items-center justify-between">
              <span>Confidence Label</span>
              <Info className="w-4 h-4 text-blue-400" />
            </div>
            <div className="text-base font-bold text-slate-100 mt-1">
              {assessment?.confidence_label?.replace(/_/g, ' ') || 'UNASSESSED'}
            </div>
            <p className="text-xs text-slate-400 mt-2 line-clamp-2">
              {assessment?.confidence_explanation || 'No confidence explanation generated.'}
            </p>
          </div>
          <div className="mt-4 pt-3 border-t border-slate-800/40 flex items-center justify-between text-xs text-slate-400">
            <span>Evidence Artifacts:</span>
            <span className="font-semibold text-cyan-400">{assessment?.evidence_support_count || 0} SHA-256 verified</span>
          </div>
        </div>

        {/* Card 3: Mandatory Risk Gates */}
        <div className="p-5 rounded-xl bg-slate-900/60 border border-slate-800 flex flex-col justify-between">
          <div>
            <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-1 flex items-center justify-between">
              <span>Mandatory Gates</span>
              <Shield className="w-4 h-4 text-emerald-400" />
            </div>
            <div className="flex items-center gap-2 mt-2">
              {assessment?.mandatory_gates_passed ? (
                <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
                  <CheckCircle className="w-4 h-4" /> ALL GATES PASSED
                </span>
              ) : (
                <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold bg-rose-500/20 text-rose-400 border border-rose-500/30">
                  <XCircle className="w-4 h-4" /> GATES BLOCKED
                </span>
              )}
            </div>
            <p className="text-xs text-slate-400 mt-2">
              Precedence Invariant: a high score never overrides a failed mandatory gate.
            </p>
          </div>
          <div className="mt-4 pt-3 border-t border-slate-800/40 flex items-center justify-between text-xs text-slate-400">
            <span>Passed Gates:</span>
            <span className="font-semibold text-slate-200">
              {assessment?.mandatory_gates?.filter((g) => g.status === 'PASSED').length || 0} / {assessment?.mandatory_gates?.length || 5}
            </span>
          </div>
        </div>

        {/* Card 4: Completion Assurance */}
        <div className="p-5 rounded-xl bg-slate-900/60 border border-slate-800 flex flex-col justify-between">
          <div>
            <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-1 flex items-center justify-between">
              <span>Completion Assured</span>
              <Award className="w-4 h-4 text-purple-400" />
            </div>
            <div className="flex items-center gap-2 mt-2">
              {assessment?.completion_assured ? (
                <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
                  <Check className="w-4 h-4" /> COMPLETION ASSURED
                </span>
              ) : (
                <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold bg-amber-500/20 text-amber-400 border border-amber-500/30">
                  <AlertTriangle className="w-4 h-4" /> NOT ASSURED
                </span>
              )}
            </div>
            <p className="text-xs text-slate-400 mt-2">
              Requires passing all mandatory gates, &gt;=70 score, and verified postconditions.
            </p>
          </div>
          <div className="mt-4 pt-3 border-t border-slate-800/40 flex items-center justify-between text-xs text-slate-400">
            <span>Actionable Items:</span>
            <span className="font-semibold text-slate-200">{assessment?.recommendations?.length || 0} recommendations</span>
          </div>
        </div>
      </div>

      {/* Tabs Navigation */}
      <div className="border-b border-slate-800 flex items-center gap-4">
        {[
          { id: 'dimensions', label: 'Quality Dimensions (6)' },
          { id: 'gates', label: 'Mandatory Risk Gates (5)' },
          { id: 'recommendations', label: `Recommendations (${assessment?.recommendations?.length || 0})` },
          { id: 'confidence', label: 'Confidence & Limitations' },
          { id: 'comparison', label: 'Score Comparison' },
          { id: 'diagnostics', label: 'Engine Diagnostics' },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`pb-3 px-1 text-sm font-semibold border-b-2 transition ${
              activeTab === tab.id
                ? 'border-cyan-500 text-cyan-400'
                : 'border-transparent text-slate-400 hover:text-slate-300'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab 1: Dimensions Breakdown */}
      {activeTab === 'dimensions' && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {assessment?.dimension_scores?.map((dim) => (
              <div
                key={dim.dimension}
                className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 flex flex-col justify-between space-y-3"
              >
                <div>
                  <div className="flex items-center justify-between text-xs mb-1">
                    <span className="font-bold text-slate-200 tracking-wide">
                      {dim.dimension.replace(/_/g, ' ')}
                    </span>
                    <span className="px-2 py-0.5 rounded text-[11px] font-mono bg-slate-800 text-slate-300">
                      Weight: {(dim.weight * 100).toFixed(0)}%
                    </span>
                  </div>

                  <div className="flex items-baseline justify-between mt-2">
                    <span className={`text-2xl font-black ${getScoreColor(dim.score)}`}>
                      {dim.score.toFixed(1)}
                    </span>
                    <span className="text-xs text-slate-400">
                      Weighted: <strong className="text-slate-200">{(dim.score * dim.weight).toFixed(1)}</strong> pts
                    </span>
                  </div>

                  {/* Progress bar */}
                  <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden mt-2">
                    <div
                      className={`h-full ${dim.score >= 80 ? 'bg-emerald-400' : dim.score >= 50 ? 'bg-amber-400' : 'bg-rose-400'}`}
                      style={{ width: `${Math.min(100, Math.max(0, dim.score))}%` }}
                    />
                  </div>

                  <p className="text-xs text-slate-400 mt-3 leading-relaxed">
                    {dim.rationale}
                  </p>
                </div>

                <div className="pt-2 border-t border-slate-800/60 flex items-center justify-between text-[11px] text-slate-500 font-mono">
                  <span>Coverage:</span>
                  <span>{dim.items_evaluated} / {dim.items_possible} items</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab 2: Mandatory Risk Gates */}
      {activeTab === 'gates' && (
        <div className="space-y-4">
          <div className="p-4 rounded-xl bg-amber-950/20 border border-amber-800/40 text-xs text-amber-300 flex items-start gap-3">
            <AlertTriangle className="w-5 h-5 text-amber-400 shrink-0 mt-0.5" />
            <div>
              <strong className="font-semibold text-amber-200">Deterministic Safety Precedence Rule:</strong>
              <p className="mt-1 leading-relaxed text-slate-300">
                A high composite score is purely descriptive and never acts as a waiver or proof of security.
                If any mandatory gate fails or is blocked, overall completion assurance is revoked, and the composite score is strictly capped at 49.0.
              </p>
            </div>
          </div>

          <div className="overflow-hidden rounded-xl border border-slate-800 bg-slate-900/60">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-950 text-slate-400 border-b border-slate-800 font-semibold uppercase tracking-wider text-[11px]">
                <tr>
                  <th className="py-3 px-4">Gate</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4">Blocking</th>
                  <th className="py-3 px-4">Violating Steps</th>
                  <th className="py-3 px-4">Rationale</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {assessment?.mandatory_gates?.map((gate) => (
                  <tr key={gate.gate_id} className="hover:bg-slate-800/30 transition">
                    <td className="py-3 px-4 font-semibold text-slate-200">
                      <div>{gate.gate_name}</div>
                      <div className="font-mono text-[10px] text-slate-500">{gate.gate_id}</div>
                    </td>
                    <td className="py-3 px-4">{getGateStatusBadge(gate.status)}</td>
                    <td className="py-3 px-4 font-mono text-slate-400">
                      {gate.is_blocking ? 'YES' : 'NO'}
                    </td>
                    <td className="py-3 px-4 font-mono text-slate-300">
                      {gate.violating_step_ids?.length > 0 ? (
                        <div className="flex flex-wrap gap-1">
                          {gate.violating_step_ids.map((id) => (
                            <span key={id} className="px-1.5 py-0.5 rounded bg-rose-950 text-rose-300 text-[10px] border border-rose-800/60">
                              {id}
                            </span>
                          ))}
                        </div>
                      ) : (
                        <span className="text-slate-500">—</span>
                      )}
                    </td>
                    <td className="py-3 px-4 text-slate-300 max-w-md">{gate.rationale}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab 3: Recommendations */}
      {activeTab === 'recommendations' && (
        <div className="space-y-4">
          {assessment?.recommendations?.length === 0 ? (
            <div className="p-8 rounded-xl bg-slate-900/60 border border-slate-800 text-center text-slate-400">
              <CheckCircle className="w-8 h-8 text-emerald-400 mx-auto mb-2" />
              <p className="font-semibold text-slate-200">No Actionable Quality Deficiencies</p>
              <p className="text-xs text-slate-400 mt-1">
                All mandatory gates and evaluated dimensions satisfy Horizon completion integrity standards.
              </p>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {assessment?.recommendations?.map((rec) => (
                <div
                  key={rec.recommendation_id}
                  className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 flex flex-col justify-between space-y-3"
                >
                  <div>
                    <div className="flex items-center justify-between text-xs mb-1">
                      <span className="font-bold text-slate-200">{rec.title}</span>
                      <span
                        className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                          rec.priority === 'CRITICAL'
                            ? 'bg-rose-950 text-rose-300 border border-rose-800'
                            : rec.priority === 'HIGH'
                            ? 'bg-amber-950 text-amber-300 border border-amber-800'
                            : 'bg-blue-950 text-blue-300 border border-blue-800'
                        }`}
                      >
                        {rec.priority}
                      </span>
                    </div>

                    <p className="text-xs text-slate-400 mt-2">{rec.rationale}</p>

                    <div className="mt-3 p-2.5 rounded bg-slate-950/80 border border-slate-800 text-xs">
                      <span className="text-slate-500 font-semibold block mb-1">Remediation Action:</span>
                      <span className="text-cyan-300">{rec.remediation}</span>
                    </div>
                  </div>

                  <div className="pt-2 border-t border-slate-800/60 flex items-center justify-between text-xs text-slate-400">
                    <span className="text-[11px] font-mono">
                      Target: {rec.target_step_id || 'Plan-Wide'}
                    </span>
                    {rec.is_read_only ? (
                      <span className="px-2 py-0.5 rounded bg-emerald-950/60 text-emerald-400 border border-emerald-800 text-[10px]">
                        Read-Only Inspection
                      </span>
                    ) : (
                      <span className="px-2 py-0.5 rounded bg-purple-950/60 text-purple-300 border border-purple-800 text-[10px]">
                        Approval Required
                      </span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab 4: Confidence & Limitations */}
      {activeTab === 'confidence' && (
        <div className="space-y-6">
          <div className="p-5 rounded-xl bg-slate-900/60 border border-slate-800 space-y-4">
            <h3 className="text-sm font-bold text-slate-200 uppercase tracking-wide flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-cyan-400" /> Confidence Narrative Explanation
            </h3>
            <p className="text-sm text-slate-300 leading-relaxed font-sans">
              {assessment?.confidence_explanation || 'No confidence explanation generated.'}
            </p>
          </div>

          <div className="p-5 rounded-xl bg-slate-900/60 border border-slate-800 space-y-4">
            <h3 className="text-sm font-bold text-slate-200 uppercase tracking-wide flex items-center gap-2">
              <Info className="w-4 h-4 text-amber-400" /> Epistemic Boundaries & Limitations
            </h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Horizon operates with strict epistemic honesty: confidence reflects the evidence gathered and contracts verified, not an absolute guarantee of absence of unknown vulnerabilities.
            </p>
            <ul className="space-y-2 mt-2">
              {assessment?.limitations?.map((lim, idx) => (
                <li key={idx} className="flex items-start gap-2.5 text-xs text-slate-300">
                  <span className="text-amber-400 mt-0.5">•</span>
                  <span>{lim}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}

      {/* Tab 5: Assessment Comparison */}
      {activeTab === 'comparison' && (
        <div className="space-y-6">
          <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div>
              <h4 className="text-sm font-bold text-slate-200">Compare Quality Snapshot</h4>
              <p className="text-xs text-slate-400">
                Track regression deltas and quality improvements across plan revisions and verification runs.
              </p>
            </div>
            <form onSubmit={handleCompare} className="flex items-center gap-2">
              <select
                value={selectedCompareId}
                onChange={(e) => setSelectedCompareId(e.target.value)}
                className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-slate-200"
              >
                <option value="">Select Historical Assessment</option>
                {allAssessments
                  ?.filter((a) => a.assessment_id !== assessment?.assessment_id)
                  ?.map((a) => (
                    <option key={a.assessment_id} value={a.assessment_id}>
                      {a.assessment_id} (Rev {a.plan_revision} - Score {a.composite_quality_score.toFixed(1)})
                    </option>
                  ))}
              </select>
              <button
                type="submit"
                disabled={!selectedCompareId || comparing}
                className="px-3 py-1.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold disabled:opacity-50"
              >
                {comparing ? 'Comparing...' : 'Compare'}
              </button>
            </form>
          </div>

          {comparisonResult && (
            <div className="p-5 rounded-xl bg-slate-900/60 border border-slate-800 space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h4 className="text-sm font-bold text-slate-200">Comparison Result</h4>
                  <div className="text-xs text-slate-400 font-mono mt-0.5">
                    {comparisonResult.prev_assessment_id} → {comparisonResult.curr_assessment_id}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-xs text-slate-400">Score Delta:</span>
                  <span
                    className={`text-lg font-black ${
                      comparisonResult.score_delta > 0
                        ? 'text-emerald-400'
                        : comparisonResult.score_delta < 0
                        ? 'text-rose-400'
                        : 'text-slate-300'
                    }`}
                  >
                    {comparisonResult.score_delta > 0 ? `+${comparisonResult.score_delta.toFixed(1)}` : comparisonResult.score_delta.toFixed(1)}
                  </span>
                </div>
              </div>

              <p className="text-xs text-slate-300 bg-slate-950/80 p-3 rounded border border-slate-800 leading-relaxed">
                {comparisonResult.delta_explanation}
              </p>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                <div className="p-3 rounded bg-emerald-950/20 border border-emerald-800/40">
                  <span className="font-semibold text-emerald-400 block mb-1 flex items-center gap-1.5">
                    <TrendingUp className="w-3.5 h-3.5" /> Improved Dimensions
                  </span>
                  {comparisonResult.improved_dimensions?.length > 0 ? (
                    <ul className="list-disc list-inside text-slate-300">
                      {comparisonResult.improved_dimensions.map((d) => (
                        <li key={d}>{d}</li>
                      ))}
                    </ul>
                  ) : (
                    <span className="text-slate-500">None</span>
                  )}
                </div>

                <div className="p-3 rounded bg-rose-950/20 border border-rose-800/40">
                  <span className="font-semibold text-rose-400 block mb-1 flex items-center gap-1.5">
                    <TrendingDown className="w-3.5 h-3.5" /> Regressed Dimensions
                  </span>
                  {comparisonResult.regressed_dimensions?.length > 0 ? (
                    <ul className="list-disc list-inside text-slate-300">
                      {comparisonResult.regressed_dimensions.map((d) => (
                        <li key={d}>{d}</li>
                      ))}
                    </ul>
                  ) : (
                    <span className="text-slate-500">None</span>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Tab 6: Diagnostics */}
      {activeTab === 'diagnostics' && (
        <div className="p-5 rounded-xl bg-slate-900/60 border border-slate-800 space-y-4 font-mono text-xs text-slate-300">
          <div className="flex items-center justify-between pb-3 border-b border-slate-800">
            <span className="font-bold text-slate-100">Service Status</span>
            <span className="text-emerald-400">{stageDiagnostics?.diagnostics?.service_status || 'ONLINE'}</span>
          </div>
          <div className="flex items-center justify-between">
            <span>Offline Request Budget:</span>
            <span className="text-cyan-400">{stageDiagnostics?.diagnostics?.max_offline_requests_budget ?? 0}</span>
          </div>
          <div className="flex items-center justify-between">
            <span>Assessments Persisted:</span>
            <span>{stageDiagnostics?.diagnostics?.total_assessments_persisted ?? 0}</span>
          </div>
          <div className="flex items-center justify-between">
            <span>Comparisons Persisted:</span>
            <span>{stageDiagnostics?.diagnostics?.total_comparisons_persisted ?? 0}</span>
          </div>
          <div className="flex items-center justify-between">
            <span>Persistence Root:</span>
            <span className="text-slate-400">{stageDiagnostics?.diagnostics?.persistence_path || 'var/quality'}</span>
          </div>
        </div>
      )}
    </div>
  );
}
