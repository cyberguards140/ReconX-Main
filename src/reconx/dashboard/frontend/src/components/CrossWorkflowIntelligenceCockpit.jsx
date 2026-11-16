import React, { useState, useEffect } from 'react';
import {
  TrendingDown,
  TrendingUp,
  AlertTriangle,
  Activity,
  CheckCircle,
  XCircle,
  HelpCircle,
  Shield,
  Layers,
  RefreshCw,
  Search,
  Filter,
  ArrowRight,
  Info,
  Clock,
  Zap,
  Tag,
  Check,
  ChevronDown,
  ChevronRight,
  Database
} from 'lucide-react';
import {
  fetchStage382Status,
  fetchCrossWorkflowOverview,
  fetchRegressions,
  fetchPatterns,
  fetchRecommendations,
  fetchReliabilitySummary,
  fetchEvaluations,
  updateRegressionReview,
  updatePatternReview,
  updateRecommendationReview,
  measureImprovement
} from '../api/crossWorkflowIntelligence';

export default function CrossWorkflowIntelligenceCockpit({ activeWorkflowId = null }) {
  const [loading, setLoading] = useState(true);
  const [overview, setOverview] = useState(null);
  const [regressions, setRegressions] = useState([]);
  const [patterns, setPatterns] = useState([]);
  const [recommendations, setRecommendations] = useState([]);
  const [reliability, setReliability] = useState(null);
  const [evaluations, setEvaluations] = useState([]);
  const [stageDiagnostics, setStageDiagnostics] = useState(null);

  const [activeTab, setActiveTab] = useState('overview'); // 'overview' | 'regressions' | 'patterns' | 'reliability' | 'recommendations' | 'evaluations' | 'diagnostics'
  const [filterSeverity, setFilterSeverity] = useState('ALL');
  const [updatingId, setUpdatingId] = useState(null);

  useEffect(() => {
    loadAllData();
  }, []);

  async function loadAllData() {
    setLoading(true);
    try {
      const [diag, ov, regs, pats, recs, rel, evals] = await Promise.all([
        fetchStage382Status(),
        fetchCrossWorkflowOverview(),
        fetchRegressions(),
        fetchPatterns(),
        fetchRecommendations(),
        fetchReliabilitySummary(),
        fetchEvaluations()
      ]);
      setStageDiagnostics(diag);
      setOverview(ov);
      setRegressions(regs);
      setPatterns(pats);
      setRecommendations(recs);
      setReliability(rel);
      setEvaluations(evals);
    } catch (err) {
      console.error('Failed to load cross-workflow intelligence data:', err);
    } finally {
      setLoading(false);
    }
  }

  async function handleRegressionReview(regressionId, newStatus) {
    setUpdatingId(regressionId);
    try {
      await updateRegressionReview(regressionId, newStatus);
      setRegressions(prev =>
        prev.map(r => (r.regression_id === regressionId ? { ...r, review_status: newStatus } : r))
      );
    } catch (err) {
      console.error('Failed to update regression review status:', err);
    } finally {
      setUpdatingId(null);
    }
  }

  async function handlePatternReview(patternId, newStatus) {
    setUpdatingId(patternId);
    try {
      await updatePatternReview(patternId, newStatus);
      setPatterns(prev =>
        prev.map(p => (p.pattern_id === patternId ? { ...p, review_status: newStatus } : p))
      );
    } catch (err) {
      console.error('Failed to update pattern review status:', err);
    } finally {
      setUpdatingId(null);
    }
  }

  async function handleRecommendationReview(recId, newStatus) {
    setUpdatingId(recId);
    try {
      await updateRecommendationReview(recId, newStatus);
      setRecommendations(prev =>
        prev.map(r => (r.recommendation_id === recId ? { ...r, review_status: newStatus } : r))
      );
    } catch (err) {
      console.error('Failed to update recommendation review status:', err);
    } finally {
      setUpdatingId(null);
    }
  }

  const filteredRegressions = regressions.filter(r => {
    if (filterSeverity === 'ALL') return true;
    return r.severity === filterSeverity;
  });

  return (
    <div className="space-y-6 text-slate-100">
      {/* Top Header Card */}
      <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 shadow-lg backdrop-blur">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-3">
              <span className="px-2.5 py-0.5 rounded-full text-xs font-mono font-semibold bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
                STAGE 382
              </span>
              <span className="px-2.5 py-0.5 rounded-full text-xs font-mono font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 flex items-center gap-1">
                <Shield className="w-3 h-3" /> OFFLINE BUDGET = 0
              </span>
              <h2 className="text-xl font-bold tracking-tight text-white">
                Cross-Workflow Quality Intelligence & Regression Detection
              </h2>
            </div>
            <p className="text-xs text-slate-400 mt-1">
              Historical failure patterns, quality regressions, and evidence-backed research improvement opportunities across multi-run research workflows.
            </p>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={loadAllData}
              disabled={loading}
              className="px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 flex items-center gap-1.5 transition-colors disabled:opacity-50"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
              Refresh
            </button>
          </div>
        </div>

        {/* Epistemic Honesty Alert */}
        <div className="mt-4 p-3 bg-amber-500/10 border border-amber-500/20 rounded-lg flex items-start gap-2.5 text-xs text-amber-300">
          <Info className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
          <div>
            <span className="font-semibold">Epistemic Invariant:</span> Historical correlation is not proof of causation. Prior authorization or findings for historical targets never establish current target authorization or current target state.
          </div>
        </div>
      </div>

      {/* Overview Stat Cards */}
      {overview && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-4">
            <div className="text-xs text-slate-400 font-medium flex items-center justify-between">
              Regressions Detected
              <TrendingDown className="w-4 h-4 text-rose-400" />
            </div>
            <div className="mt-2 text-2xl font-bold text-white flex items-baseline gap-2">
              {overview.total_regressions}
              {overview.critical_regressions > 0 && (
                <span className="text-xs font-semibold px-2 py-0.5 bg-rose-500/20 text-rose-400 rounded-full border border-rose-500/30">
                  {overview.critical_regressions} Critical
                </span>
              )}
            </div>
            <div className="text-xs text-slate-500 mt-1">
              {overview.unreviewed_regressions} unreviewed
            </div>
          </div>

          <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-4">
            <div className="text-xs text-slate-400 font-medium flex items-center justify-between">
              Recurring Failure Patterns
              <AlertTriangle className="w-4 h-4 text-amber-400" />
            </div>
            <div className="mt-2 text-2xl font-bold text-white flex items-baseline gap-2">
              {overview.total_patterns}
            </div>
            <div className="text-xs text-slate-500 mt-1">
              {overview.unreviewed_patterns} pending operator review
            </div>
          </div>

          <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-4">
            <div className="text-xs text-slate-400 font-medium flex items-center justify-between">
              Improvement Recommendations
              <Zap className="w-4 h-4 text-cyan-400" />
            </div>
            <div className="mt-2 text-2xl font-bold text-white flex items-baseline gap-2">
              {overview.total_recommendations}
            </div>
            <div className="text-xs text-slate-500 mt-1">Advisory guidance</div>
          </div>

          <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-4">
            <div className="text-xs text-slate-400 font-medium flex items-center justify-between">
              Median Duration
              <Clock className="w-4 h-4 text-indigo-400" />
            </div>
            <div className="mt-2 text-2xl font-bold text-white flex items-baseline gap-2">
              {reliability ? `${reliability.median_workflow_duration_seconds.toFixed(1)}s` : 'N/A'}
            </div>
            <div className="text-xs text-slate-500 mt-1">
              {reliability ? `${reliability.total_evaluated_workflows} workflows evaluated` : ''}
            </div>
          </div>
        </div>
      )}

      {/* Navigation Tabs */}
      <div className="flex border-b border-slate-800 gap-1 overflow-x-auto pb-1 text-sm">
        {[
          { id: 'overview', label: 'Overview & Regressions' },
          { id: 'patterns', label: `Failure Patterns (${patterns.length})` },
          { id: 'reliability', label: 'Reliability & Bottlenecks' },
          { id: 'recommendations', label: `Recommendations (${recommendations.length})` },
          { id: 'evaluations', label: `Before/After Outcomes (${evaluations.length})` },
          { id: 'diagnostics', label: 'Safety & Diagnostics' },
        ].map(tab => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`px-4 py-2 font-medium rounded-t-lg transition-colors whitespace-nowrap ${
              activeTab === tab.id
                ? 'bg-slate-800 text-indigo-400 border-b-2 border-indigo-500'
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900/40'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab: Overview / Regressions */}
      {activeTab === 'overview' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-semibold text-white">Detected Quality Regressions</h3>
            <div className="flex items-center gap-2">
              <span className="text-xs text-slate-400">Severity:</span>
              {['ALL', 'CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].map(sev => (
                <button
                  key={sev}
                  onClick={() => setFilterSeverity(sev)}
                  className={`px-2.5 py-1 text-xs rounded-md font-medium transition-colors ${
                    filterSeverity === sev
                      ? 'bg-slate-700 text-white font-bold'
                      : 'bg-slate-800/60 text-slate-400 hover:bg-slate-800'
                  }`}
                >
                  {sev}
                </button>
              ))}
            </div>
          </div>

          {filteredRegressions.length === 0 ? (
            <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-8 text-center text-slate-400">
              <CheckCircle className="w-8 h-8 text-emerald-400 mx-auto mb-2" />
              <div className="font-medium text-white">No Regressions Detected</div>
              <p className="text-xs text-slate-500 mt-1">
                Workflow metrics across compatible cohorts have met or exceeded baseline performance.
              </p>
            </div>
          ) : (
            <div className="space-y-3">
              {filteredRegressions.map(reg => (
                <div
                  key={reg.regression_id}
                  className="bg-slate-900/60 border border-slate-800 rounded-xl p-4 hover:border-slate-700 transition-all"
                >
                  <div className="flex flex-col md:flex-row md:items-center justify-between gap-2">
                    <div className="flex items-center gap-2.5">
                      <span
                        className={`px-2 py-0.5 rounded text-xs font-mono font-bold ${
                          reg.severity === 'CRITICAL'
                            ? 'bg-rose-500/20 text-rose-300 border border-rose-500/30'
                            : reg.severity === 'HIGH'
                            ? 'bg-amber-500/20 text-amber-300 border border-amber-500/30'
                            : 'bg-blue-500/20 text-blue-300 border border-blue-500/30'
                        }`}
                      >
                        {reg.severity}
                      </span>
                      <span className="text-sm font-semibold text-white">{reg.metric_type}</span>
                      {reg.affected_capability && (
                        <span className="text-xs font-mono bg-slate-800 px-2 py-0.5 rounded text-slate-300">
                          {reg.affected_capability}
                        </span>
                      )}
                    </div>

                    {/* Review Status Badges & Controls */}
                    <div className="flex items-center gap-1.5">
                      {['UNREVIEWED', 'ACKNOWLEDGED', 'INVESTIGATING', 'ADDRESSED'].map(st => (
                        <button
                          key={st}
                          onClick={() => handleRegressionReview(reg.regression_id, st)}
                          disabled={updatingId === reg.regression_id}
                          className={`px-2 py-0.5 rounded text-xs transition-colors ${
                            reg.review_status === st
                              ? 'bg-indigo-600 text-white font-semibold'
                              : 'bg-slate-800 text-slate-400 hover:bg-slate-700'
                          }`}
                        >
                          {st}
                        </button>
                      ))}
                    </div>
                  </div>

                  {/* Metric Delta Comparison */}
                  <div className="mt-3 grid grid-cols-3 gap-2 bg-slate-950/40 p-2.5 rounded-lg border border-slate-800/80 text-xs">
                    <div>
                      <span className="text-slate-500">Baseline Cohort:</span>{' '}
                      <span className="font-mono font-bold text-slate-300">
                        {reg.baseline_value !== null ? reg.baseline_value.toFixed(2) : 'N/A'}
                      </span>
                    </div>
                    <div>
                      <span className="text-slate-500">Current Cohort:</span>{' '}
                      <span className="font-mono font-bold text-rose-300">
                        {reg.current_value !== null ? reg.current_value.toFixed(2) : 'N/A'}
                      </span>
                    </div>
                    <div>
                      <span className="text-slate-500">Observed Delta:</span>{' '}
                      <span className="font-mono font-bold text-rose-400">
                        {reg.absolute_delta > 0 ? `+${reg.absolute_delta.toFixed(2)}` : reg.absolute_delta.toFixed(2)}
                        {reg.relative_delta_percent !== null && ` (+${reg.relative_delta_percent.toFixed(1)}%)`}
                      </span>
                    </div>
                  </div>

                  {/* Alternative Explanations */}
                  {reg.alternative_explanations && reg.alternative_explanations.length > 0 && (
                    <div className="mt-2.5 text-xs text-slate-400">
                      <span className="font-semibold text-slate-300">Plausible Contributing Factors:</span>
                      <ul className="list-disc list-inside mt-1 space-y-0.5 text-slate-400">
                        {reg.alternative_explanations.map((exp, idx) => (
                          <li key={idx}>{exp}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab: Recurring Failure Patterns */}
      {activeTab === 'patterns' && (
        <div className="space-y-4">
          <h3 className="text-base font-semibold text-white">Discovered Failure Patterns</h3>
          {patterns.length === 0 ? (
            <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-8 text-center text-slate-400">
              <CheckCircle className="w-8 h-8 text-emerald-400 mx-auto mb-2" />
              <div className="font-medium text-white">No Failure Patterns Found</div>
            </div>
          ) : (
            <div className="space-y-3">
              {patterns.map(pat => (
                <div
                  key={pat.pattern_id}
                  className="bg-slate-900/60 border border-slate-800 rounded-xl p-4 hover:border-slate-700 transition-all"
                >
                  <div className="flex flex-col md:flex-row md:items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs px-2 py-0.5 bg-indigo-500/20 text-indigo-300 rounded font-bold">
                        {pat.pattern_id}
                      </span>
                      <span className="font-semibold text-white text-sm">{pat.failure_category}</span>
                      <span
                        className={`text-xs px-2 py-0.5 rounded font-medium ${
                          pat.cause_classification === 'CONFIRMED_CAUSE'
                            ? 'bg-emerald-500/20 text-emerald-300'
                            : 'bg-amber-500/20 text-amber-300'
                        }`}
                      >
                        {pat.cause_classification}
                      </span>
                    </div>

                    <div className="flex items-center gap-1.5">
                      {['UNREVIEWED', 'ACKNOWLEDGED', 'INVESTIGATING', 'ADDRESSED'].map(st => (
                        <button
                          key={st}
                          onClick={() => handlePatternReview(pat.pattern_id, st)}
                          disabled={updatingId === pat.pattern_id}
                          className={`px-2 py-0.5 rounded text-xs transition-colors ${
                            pat.review_status === st
                              ? 'bg-indigo-600 text-white font-semibold'
                              : 'bg-slate-800 text-slate-400 hover:bg-slate-700'
                          }`}
                        >
                          {st}
                        </button>
                      ))}
                    </div>
                  </div>

                  <div className="mt-2.5 text-xs text-slate-300">
                    <span className="font-semibold text-slate-400">Hypothesis:</span> {pat.hypothesis_statement || 'N/A'}
                  </div>

                  <div className="mt-2 grid grid-cols-2 md:grid-cols-4 gap-2 bg-slate-950/40 p-2.5 rounded-lg border border-slate-800/80 text-xs">
                    <div>
                      <span className="text-slate-500">Occurrences:</span>{' '}
                      <span className="font-mono font-bold text-white">{pat.occurrences}</span>
                    </div>
                    <div>
                      <span className="text-slate-500">Eligible Runs:</span>{' '}
                      <span className="font-mono font-bold text-white">{pat.eligible_run_count}</span>
                    </div>
                    <div>
                      <span className="text-slate-500">Frequency Rate:</span>{' '}
                      <span className="font-mono font-bold text-amber-400">
                        {pat.frequency_rate !== null ? `${(pat.frequency_rate * 100).toFixed(1)}%` : 'N/A'}
                      </span>
                    </div>
                    <div>
                      <span className="text-slate-500">Affected Caps:</span>{' '}
                      <span className="font-mono text-slate-300">
                        {pat.affected_capabilities ? pat.affected_capabilities.join(', ') : 'None'}
                      </span>
                    </div>
                  </div>

                  <div className="mt-2 text-xs font-mono text-slate-500 truncate">
                    Signature: {pat.normalized_signature}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab: Reliability & Bottlenecks */}
      {activeTab === 'reliability' && (
        <div className="space-y-4">
          <h3 className="text-base font-semibold text-white">Workflow Operational Reliability Analysis</h3>
          {reliability && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-5 space-y-4">
                <h4 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
                  <Clock className="w-4 h-4 text-indigo-400" /> Duration Distributions
                </h4>
                <div className="space-y-2 text-xs">
                  <div className="flex justify-between py-1.5 border-b border-slate-800">
                    <span className="text-slate-400">Total Evaluated Operations</span>
                    <span className="font-mono font-bold text-white">{reliability.total_evaluated_operations}</span>
                  </div>
                  <div className="flex justify-between py-1.5 border-b border-slate-800">
                    <span className="text-slate-400">Total Evaluated Workflows</span>
                    <span className="font-mono font-bold text-white">{reliability.total_evaluated_workflows}</span>
                  </div>
                  <div className="flex justify-between py-1.5 border-b border-slate-800">
                    <span className="text-slate-400">Median Workflow Duration</span>
                    <span className="font-mono font-bold text-indigo-400">
                      {reliability.median_workflow_duration_seconds ? `${reliability.median_workflow_duration_seconds.toFixed(2)}s` : 'N/A'}
                    </span>
                  </div>
                  <div className="flex justify-between py-1.5">
                    <span className="text-slate-400">Average Workflow Duration</span>
                    <span className="font-mono font-bold text-indigo-400">
                      {reliability.average_workflow_duration_seconds ? `${reliability.average_workflow_duration_seconds.toFixed(2)}s` : 'N/A'}
                    </span>
                  </div>
                </div>
              </div>

              <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-5 space-y-4">
                <h4 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
                  <AlertTriangle className="w-4 h-4 text-amber-400" /> Identified Bottleneck Steps
                </h4>
                {reliability.identified_bottleneck_steps && reliability.identified_bottleneck_steps.length > 0 ? (
                  <div className="space-y-2">
                    {reliability.identified_bottleneck_steps.map((step, idx) => (
                      <div
                        key={idx}
                        className="bg-slate-950/50 border border-amber-500/20 p-2.5 rounded-lg flex items-center gap-2 text-xs font-mono text-amber-300"
                      >
                        <Zap className="w-3.5 h-3.5 text-amber-400 shrink-0" />
                        {step}
                      </div>
                    ))}
                    <p className="text-xs text-slate-500 mt-2">
                      Optimization recommendation: Refactor parallelizable dependencies without reducing evidence integrity or contract checks.
                    </p>
                  </div>
                ) : (
                  <div className="text-xs text-slate-500">No operational bottlenecks detected.</div>
                )}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Tab: Recommendations */}
      {activeTab === 'recommendations' && (
        <div className="space-y-4">
          <h3 className="text-base font-semibold text-white">Evidence-Backed Research Improvement Opportunities</h3>
          {recommendations.length === 0 ? (
            <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-8 text-center text-slate-400">
              <CheckCircle className="w-8 h-8 text-emerald-400 mx-auto mb-2" />
              <div className="font-medium text-white">No Open Recommendations</div>
            </div>
          ) : (
            <div className="space-y-3">
              {recommendations.map(rec => (
                <div
                  key={rec.recommendation_id}
                  className="bg-slate-900/60 border border-slate-800 rounded-xl p-4 hover:border-slate-700 transition-all space-y-2.5"
                >
                  <div className="flex flex-col md:flex-row md:items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs px-2 py-0.5 bg-cyan-500/20 text-cyan-300 rounded font-bold">
                        {rec.recommendation_id}
                      </span>
                      <span className="font-bold text-white text-sm">{rec.title}</span>
                      <span className="text-xs font-mono bg-slate-800 px-2 py-0.5 rounded text-slate-300">
                        {rec.category}
                      </span>
                    </div>

                    <div className="flex items-center gap-1.5">
                      {['UNREVIEWED', 'ACKNOWLEDGED', 'INVESTIGATING', 'ADDRESSED'].map(st => (
                        <button
                          key={st}
                          onClick={() => handleRecommendationReview(rec.recommendation_id, st)}
                          disabled={updatingId === rec.recommendation_id}
                          className={`px-2 py-0.5 rounded text-xs transition-colors ${
                            rec.review_status === st
                              ? 'bg-indigo-600 text-white font-semibold'
                              : 'bg-slate-800 text-slate-400 hover:bg-slate-700'
                          }`}
                        >
                          {st}
                        </button>
                      ))}
                    </div>
                  </div>

                  <p className="text-xs text-slate-300">
                    <span className="font-semibold text-slate-400">Rationale:</span> {rec.evidence_based_rationale}
                  </p>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-xs bg-slate-950/40 p-2.5 rounded-lg border border-slate-800/80">
                    <div>
                      <span className="text-slate-500 font-semibold">Expected Benefit:</span>{' '}
                      <span className="text-slate-300">{rec.expected_benefit}</span>
                    </div>
                    <div>
                      <span className="text-slate-500 font-semibold">Validation Test:</span>{' '}
                      <span className="text-slate-300">{rec.proposed_validation_test || 'N/A'}</span>
                    </div>
                  </div>

                  <div className="text-xs text-emerald-400/90 flex items-center gap-1.5">
                    <Shield className="w-3.5 h-3.5" />
                    <span>Security Assurance: {rec.security_implications}</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab: Evaluations */}
      {activeTab === 'evaluations' && (
        <div className="space-y-4">
          <h3 className="text-base font-semibold text-white">Before-and-After Implementation Outcomes</h3>
          {evaluations.length === 0 ? (
            <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-8 text-center text-slate-400">
              <Info className="w-8 h-8 text-slate-500 mx-auto mb-2" />
              <div className="font-medium text-white">No Improvement Evaluations Recorded</div>
              <p className="text-xs text-slate-500 mt-1">
                Trigger an empirical comparison between baseline and evaluation cohorts when an implementation change is committed.
              </p>
            </div>
          ) : (
            <div className="space-y-3">
              {evaluations.map(ev => (
                <div
                  key={ev.evaluation_id}
                  className="bg-slate-900/60 border border-slate-800 rounded-xl p-4 space-y-2"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-xs font-bold text-indigo-400">{ev.evaluation_id}</span>
                    <span
                      className={`text-xs px-2.5 py-0.5 rounded font-bold ${
                        ev.outcome === 'IMPROVEMENT_OBSERVED'
                          ? 'bg-emerald-500/20 text-emerald-300'
                          : ev.outcome === 'REGRESSION_OBSERVED'
                          ? 'bg-rose-500/20 text-rose-300'
                          : 'bg-slate-700 text-slate-300'
                      }`}
                    >
                      {ev.outcome}
                    </span>
                  </div>
                  <div className="text-sm font-semibold text-white">{ev.claimed_implementation_change}</div>
                  <p className="text-xs text-slate-400">{ev.explanation}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab: Diagnostics & Invariants */}
      {activeTab === 'diagnostics' && stageDiagnostics && (
        <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-5 space-y-4 text-xs font-mono">
          <h3 className="text-sm font-sans font-bold text-white flex items-center gap-2">
            <Shield className="w-4 h-4 text-emerald-400" /> Stage 382 Invariant Assertions & Diagnostics
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 bg-slate-950/60 p-4 rounded-lg border border-slate-800">
            <div>
              <span className="text-slate-500">Stage ID:</span>{' '}
              <span className="text-indigo-400 font-bold">{stageDiagnostics.stage_identifier}</span>
            </div>
            <div>
              <span className="text-slate-500">Safety Invariant:</span>{' '}
              <span className="text-emerald-400 font-bold">{stageDiagnostics.safety_invariant}</span>
            </div>
            <div>
              <span className="text-slate-500">Max Offline Requests Budget:</span>{' '}
              <span className="text-emerald-400 font-bold">
                {stageDiagnostics.diagnostics?.max_offline_requests_budget ?? 0}
              </span>
            </div>
            <div>
              <span className="text-slate-500">Read-Only Mode:</span>{' '}
              <span className="text-white">
                {stageDiagnostics.diagnostics?.read_only_mode ? 'TRUE' : 'FALSE'}
              </span>
            </div>
            <div>
              <span className="text-slate-500">Correlation == Causation:</span>{' '}
              <span className="text-rose-400 font-bold">FALSE (Strict Non-Assumption)</span>
            </div>
            <div>
              <span className="text-slate-500">Past Auth Grants Current:</span>{' '}
              <span className="text-rose-400 font-bold">FALSE (Strict Scope Isolation)</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
