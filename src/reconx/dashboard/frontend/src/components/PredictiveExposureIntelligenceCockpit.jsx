/**
 * Horizon Stage 397 — Predictive Exposure Intelligence, Emerging Threat Patterns & Proactive Risk Forecasting Cockpit.
 *
 * Safety Invariant: HZN-397-NO-PREDICTIVE-AUTONOMOUS-ACTIONS
 * Strict Sandbox: max_offline_requests_budget = 0
 */

import React, { useState, useEffect } from 'react';
import {
  getStageStatus,
  getOverview,
  assessDataReadiness,
  getPatterns,
  getForecasts,
  getPathIndicators,
  getAssetTrends,
  getDependencyForecasts,
  getStalenessForecasts,
  getResearchOpportunities,
  getPredictions,
  recordReviewDecision,
  evaluatePrediction,
  getCalibration,
} from '../api/predictiveExposureIntelligence';

export default function PredictiveExposureIntelligenceCockpit() {
  const [activeTab, setActiveTab] = useState('overview');
  const [loading, setLoading] = useState(true);
  const [status, setStatus] = useState(null);
  const [overview, setOverview] = useState(null);
  const [patterns, setPatterns] = useState([]);
  const [forecasts, setForecasts] = useState([]);
  const [pathIndicators, setPathIndicators] = useState([]);
  const [assetTrends, setAssetTrends] = useState([]);
  const [dependencyForecasts, setDependencyForecasts] = useState([]);
  const [stalenessForecasts, setStalenessForecasts] = useState([]);
  const [opportunities, setOpportunities] = useState([]);
  const [predictions, setPredictions] = useState([]);
  const [calibration, setCalibration] = useState(null);

  // Data Readiness form state
  const [readinessScope, setReadinessScope] = useState('TARGET-AUTH-01, TARGET-AUTH-02');
  const [readinessResult, setReadinessResult] = useState(null);
  const [checkingReadiness, setCheckingReadiness] = useState(false);

  // Review Decision modal state
  const [selectedPrediction, setSelectedPrediction] = useState(null);
  const [reviewDecision, setReviewDecision] = useState('ACCEPT_AS_RESEARCH_SIGNAL');
  const [reviewRationale, setReviewRationale] = useState('Approved as proactive research signal for sprint review');
  const [submittingReview, setSubmittingReview] = useState(false);

  useEffect(() => {
    loadAllData();
  }, []);

  async function loadAllData() {
    setLoading(true);
    try {
      const [st, ov, pt, fc, pi, at, df, sf, op, pr, cl] = await Promise.all([
        getStageStatus(),
        getOverview(),
        getPatterns(),
        getForecasts(),
        getPathIndicators(),
        getAssetTrends(),
        getDependencyForecasts(),
        getStalenessForecasts(),
        getResearchOpportunities(),
        getPredictions(),
        getCalibration(),
      ]);

      setStatus(st);
      setOverview(ov);
      setPatterns(pt);
      setForecasts(fc);
      setPathIndicators(pi);
      setAssetTrends(at);
      setDependencyForecasts(df);
      setStalenessForecasts(sf);
      setOpportunities(op);
      setPredictions(pr);
      setCalibration(cl);
    } catch (err) {
      console.error('[Stage 397] Error loading data:', err);
    } finally {
      setLoading(false);
    }
  }

  async function handleCheckReadiness(e) {
    e.preventDefault();
    setCheckingReadiness(true);
    try {
      const scopes = readinessScope.split(',').map((s) => s.trim()).filter(Boolean);
      const res = await assessDataReadiness(scopes);
      setReadinessResult(res);
    } catch (err) {
      console.error('[Stage 397] Readiness check error:', err);
    } finally {
      setCheckingReadiness(false);
    }
  }

  async function handleSubmitReview(e) {
    e.preventDefault();
    if (!selectedPrediction) return;
    setSubmittingReview(true);
    try {
      await recordReviewDecision(selectedPrediction.prediction_id, {
        decision: reviewDecision,
        rationale: reviewRationale,
        reviewer_id: 'operator',
      });
      setSelectedPrediction(null);
      await loadAllData();
    } catch (err) {
      console.error('[Stage 397] Error submitting review:', err);
    } finally {
      setSubmittingReview(false);
    }
  }

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 p-6 space-y-6 overflow-y-auto">
      {/* Header with Safety Invariant Badge */}
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-4">
        <div>
          <div className="flex items-center space-x-3">
            <h1 className="text-2xl font-bold tracking-tight text-white">Predictive Exposure Intelligence</h1>
            <span className="px-2.5 py-0.5 text-xs font-semibold rounded-full bg-purple-900/60 text-purple-300 border border-purple-700/50">
              Stage 397
            </span>
            <span className="px-2.5 py-0.5 text-xs font-semibold rounded-full bg-emerald-900/60 text-emerald-300 border border-emerald-700/50">
              OPERATIONAL
            </span>
          </div>
          <p className="text-sm text-slate-400 mt-1">
            Emerging Threat Patterns, Proactive Risk Forecasting & Epistemic Research Signals
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <div className="flex flex-col text-right">
            <span className="text-xs font-mono text-purple-400 font-semibold">
              HZN-397-NO-PREDICTIVE-AUTONOMOUS-ACTIONS
            </span>
            <span className="text-xs text-slate-400">Strict Offline Budget: max_offline_requests_budget = 0</span>
          </div>
          <button
            onClick={loadAllData}
            className="px-3 py-1.5 text-xs font-medium rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition"
          >
            Refresh Forecasts
          </button>
        </div>
      </div>

      {/* Epistemic Classification Banner */}
      <div className="p-3 rounded-lg bg-slate-900 border border-slate-800 text-xs flex flex-wrap items-center justify-between gap-2">
        <span className="text-slate-400 font-medium">Epistemic Classification Standard:</span>
        <div className="flex flex-wrap gap-2 text-[11px] font-mono">
          <span className="px-2 py-0.5 rounded bg-blue-950 text-blue-300 border border-blue-800">OBSERVED_FACT</span>
          <span className="px-2 py-0.5 rounded bg-amber-950 text-amber-300 border border-amber-800">HISTORICAL_PATTERN</span>
          <span className="px-2 py-0.5 rounded bg-purple-950 text-purple-300 border border-purple-800">STATISTICAL_PROJECTION</span>
          <span className="px-2 py-0.5 rounded bg-cyan-950 text-cyan-300 border border-cyan-800">RESEARCH_HYPOTHESIS</span>
          <span className="px-2 py-0.5 rounded bg-emerald-950 text-emerald-300 border border-emerald-800">VERIFIED_OUTCOME</span>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex space-x-2 border-b border-slate-800">
        {[
          { id: 'overview', label: 'Overview & Readiness' },
          { id: 'trends', label: `Trend Explorer (${forecasts.length})` },
          { id: 'patterns', label: `Patterns & Path Indicators (${patterns.length + pathIndicators.length})` },
          { id: 'assets', label: `Asset Trends (${assetTrends.length})` },
          { id: 'opportunities', label: `Research Opportunities (${opportunities.length})` },
          { id: 'predictions', label: `Prediction Governance (${predictions.length})` },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`px-4 py-2.5 text-xs font-medium border-b-2 transition -mb-px ${
              activeTab === tab.id
                ? 'border-purple-500 text-purple-400 bg-purple-950/20'
                : 'border-transparent text-slate-400 hover:text-slate-200 hover:border-slate-700'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-20 text-slate-400 text-sm">
          Loading Stage 397 Predictive Exposure Intelligence Telemetry...
        </div>
      ) : (
        <>
          {/* TAB 1: OVERVIEW & DATA READINESS */}
          {activeTab === 'overview' && (
            <div className="space-y-6">
              {/* KPI Cards */}
              <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
                <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl">
                  <div className="text-xs text-slate-400">Total Predictions</div>
                  <div className="text-2xl font-bold text-white mt-1">{overview?.total_predictions_count || 0}</div>
                  <div className="text-xs text-purple-400 mt-1">Research signals</div>
                </div>

                <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl">
                  <div className="text-xs text-slate-400">Active Patterns</div>
                  <div className="text-2xl font-bold text-amber-400 mt-1">{overview?.active_patterns_count || 0}</div>
                  <div className="text-xs text-slate-400 mt-1">Recurring exposure</div>
                </div>

                <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl">
                  <div className="text-xs text-slate-400">Metric Forecasts</div>
                  <div className="text-2xl font-bold text-cyan-400 mt-1">{overview?.active_forecasts_count || 0}</div>
                  <div className="text-xs text-slate-400 mt-1">Bounded projections</div>
                </div>

                <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl">
                  <div className="text-xs text-slate-400">Emerging Path Signals</div>
                  <div className="text-2xl font-bold text-rose-400 mt-1">{overview?.emerging_path_indicators_count || 0}</div>
                  <div className="text-xs text-slate-400 mt-1">Topological shifts</div>
                </div>

                <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl">
                  <div className="text-xs text-slate-400">Research Proposals</div>
                  <div className="text-2xl font-bold text-emerald-400 mt-1">{overview?.research_opportunities_count || 0}</div>
                  <div className="text-xs text-slate-400 mt-1">Evidence-driven</div>
                </div>

                <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl">
                  <div className="text-xs text-slate-400">Calibration State</div>
                  <div className="text-xs font-mono font-bold text-yellow-400 mt-2 truncate">
                    {overview?.calibration_status.replace('CALIBRATION_', '') || 'UNAVAILABLE'}
                  </div>
                  <div className="text-[10px] text-slate-500 mt-1">No temporal leakage</div>
                </div>
              </div>

              {/* Data Readiness Interactive Assessment */}
              <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl space-y-4">
                <div className="flex justify-between items-center">
                  <h3 className="text-sm font-semibold text-white">Historical Data Readiness Assessment</h3>
                  <span className="text-xs text-slate-400">Never fabricate forecasts when history is insufficient</span>
                </div>

                <form onSubmit={handleCheckReadiness} className="flex gap-3 text-xs">
                  <input
                    type="text"
                    value={readinessScope}
                    onChange={(e) => setReadinessScope(e.target.value)}
                    className="flex-1 bg-slate-950 border border-slate-700 rounded px-3 py-2 text-white font-mono"
                    placeholder="e.g. TARGET-AUTH-01, TARGET-AUTH-02"
                  />
                  <button
                    type="submit"
                    disabled={checkingReadiness}
                    className="px-4 py-2 bg-purple-600 hover:bg-purple-500 text-white font-medium rounded transition"
                  >
                    {checkingReadiness ? 'Evaluating...' : 'Check Readiness'}
                  </button>
                </form>

                {readinessResult && (
                  <div className="p-4 rounded-lg bg-slate-950 border border-slate-800 space-y-2 text-xs">
                    <div className="flex items-center gap-3">
                      <span className="text-slate-400">Readiness State:</span>
                      <span
                        className={`font-mono font-bold px-2 py-0.5 rounded text-[11px] ${
                          readinessResult.readiness_state === 'SUFFICIENT_HISTORY'
                            ? 'bg-emerald-950 text-emerald-300 border border-emerald-800'
                            : 'bg-amber-950 text-amber-300 border border-amber-800'
                        }`}
                      >
                        {readinessResult.readiness_state}
                      </span>
                      <span className="text-slate-400">Observations: <strong className="text-white">{readinessResult.observation_count}</strong></span>
                      <span className="text-slate-400">Coverage: <strong className="text-white">{readinessResult.time_coverage_days}d</strong></span>
                    </div>
                    <div className="text-slate-300">
                      <strong>Reasons:</strong> {readinessResult.reasons.join('; ')}
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* TAB 2: TREND EXPLORER */}
          {activeTab === 'trends' && (
            <div className="space-y-6">
              <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl space-y-4">
                <div className="flex justify-between items-center">
                  <h3 className="text-sm font-semibold text-white">Bounded Exposure Metric Trend Forecasts</h3>
                  <span className="text-xs text-slate-400">Historical observations strictly distinguished from projected estimates</span>
                </div>

                <div className="space-y-6">
                  {forecasts.map((fc) => (
                    <div key={fc.forecast_id} className="p-4 rounded-lg bg-slate-950 border border-slate-800 space-y-3">
                      <div className="flex justify-between items-center">
                        <div className="flex items-center gap-2">
                          <span className="text-sm font-bold text-white">{fc.metric_name}</span>
                          <span className="text-xs font-mono text-purple-400">[{fc.methodology}]</span>
                          <span className="text-xs font-mono text-cyan-300">Horizon: {fc.forecast_horizon_days}d</span>
                        </div>
                        <span className="text-xs text-slate-400 font-mono">Uncertainty: ±{(fc.uncertainty_score * 100).toFixed(0)}%</span>
                      </div>

                      {/* Projections Visualizer */}
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs font-mono">
                        <div className="p-3 rounded bg-slate-900 border border-slate-800 space-y-2">
                          <div className="text-slate-400 font-semibold font-sans">Historical Baseline Values (Observed Fact)</div>
                          {fc.historical_values.map((h, idx) => (
                            <div key={idx} className="flex justify-between text-slate-300">
                              <span>{h.timestamp ? h.timestamp.substring(0, 10) : `T-${idx}`}</span>
                              <span className="text-white font-bold">{h.value}</span>
                            </div>
                          ))}
                        </div>

                        <div className="p-3 rounded bg-slate-900 border border-purple-800/40 space-y-2">
                          <div className="text-purple-300 font-semibold font-sans">Forward Projections (Statistical Projection)</div>
                          {fc.forecast_points.map((pt, idx) => (
                            <div key={idx} className="flex justify-between text-purple-200">
                              <span>{pt.timestamp_iso.substring(0, 10)}</span>
                              <span className="font-bold">
                                {pt.predicted_value} <span className="text-slate-400 text-[10px]">[{pt.lower_bound} - {pt.upper_bound}]</span>
                              </span>
                            </div>
                          ))}
                        </div>
                      </div>

                      <div className="text-[11px] text-slate-400 italic">
                        Assumptions: {fc.assumptions.join('; ')}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* TAB 3: PATTERNS & PATH INDICATORS */}
          {activeTab === 'patterns' && (
            <div className="space-y-6">
              {/* Emerging Patterns */}
              <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl space-y-4">
                <h3 className="text-sm font-semibold text-white">Emerging Exposure Patterns ({patterns.length})</h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {patterns.map((p) => (
                    <div key={p.pattern_id} className="p-4 rounded-lg bg-slate-950 border border-slate-800 space-y-2">
                      <div className="flex justify-between items-center">
                        <span className="text-xs font-mono text-cyan-400 font-bold">{p.pattern_id}</span>
                        <span className="text-xs px-2 py-0.5 rounded bg-amber-950 text-amber-300 border border-amber-800 font-bold">
                          Recurrence: {p.frequency}x
                        </span>
                      </div>
                      <div className="text-sm font-medium text-white">{p.pattern_name}</div>
                      <div className="text-xs text-slate-300">{p.recurrence_explanation}</div>
                      <div className="text-xs text-slate-400">Affected: <span className="font-mono text-white">{p.affected_entities.join(', ')}</span></div>
                      <div className="text-xs text-purple-300">Suggested: {p.suggested_investigation}</div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Emerging Path Indicators */}
              <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl space-y-4">
                <h3 className="text-sm font-semibold text-white">Emerging Attack-Path Indicators ({pathIndicators.length})</h3>
                <div className="space-y-3">
                  {pathIndicators.map((ind) => (
                    <div key={ind.indicator_id} className="p-4 rounded-lg bg-slate-950 border border-slate-800 space-y-2">
                      <div className="flex justify-between items-center">
                        <div className="flex items-center gap-2">
                          <span className="text-xs font-mono text-rose-400 font-bold">{ind.indicator_id}</span>
                          <span className="text-xs font-mono text-slate-400">Path: {ind.candidate_path_id || 'Emerging Route'}</span>
                        </div>
                        <span className="text-[11px] px-2 py-0.5 rounded bg-slate-800 text-slate-300 font-mono">
                          {ind.current_path_status}
                        </span>
                      </div>
                      <div className="text-xs text-white">{ind.recommended_review}</div>
                      <div className="text-xs text-slate-400">
                        <strong>Missing Evidence Requirements:</strong> {ind.missing_evidence_requirements.join('; ')}
                      </div>
                      <div className="text-xs text-slate-400">
                        <strong>Alternative Explanations:</strong> {ind.alternative_explanations.join('; ')}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* TAB 4: ASSET TRENDS */}
          {activeTab === 'assets' && (
            <div className="space-y-6">
              <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl space-y-4">
                <h3 className="text-sm font-semibold text-white">Asset-Level Longitudinal Exposure Trends</h3>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs text-slate-300">
                    <thead className="border-b border-slate-800 text-slate-400 bg-slate-950/50">
                      <tr>
                        <th className="py-2.5 px-3">Asset ID</th>
                        <th className="py-2.5 px-3">Trajectory Category</th>
                        <th className="py-2.5 px-3">Observations</th>
                        <th className="py-2.5 px-3">Findings</th>
                        <th className="py-2.5 px-3">Candidate Paths</th>
                        <th className="py-2.5 px-3">Volatility</th>
                        <th className="py-2.5 px-3">Rationale</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/60 font-mono">
                      {assetTrends.map((t) => (
                        <tr key={t.asset_id} className="hover:bg-slate-800/30">
                          <td className="py-2.5 px-3 text-cyan-400 font-bold">{t.asset_id}</td>
                          <td className="py-2.5 px-3">
                            <span
                              className={`px-2 py-0.5 rounded text-[11px] font-semibold ${
                                t.trend_category === 'INCREASING'
                                  ? 'bg-rose-950 text-rose-300 border border-rose-800'
                                  : t.trend_category === 'STABLE'
                                  ? 'bg-blue-950 text-blue-300 border border-blue-800'
                                  : t.trend_category === 'VOLATILE'
                                  ? 'bg-amber-950 text-amber-300 border border-amber-800'
                                  : 'bg-slate-800 text-slate-300'
                              }`}
                            >
                              {t.trend_category}
                            </span>
                          </td>
                          <td className="py-2.5 px-3 text-white">{t.historical_observation_count}</td>
                          <td className="py-2.5 px-3 text-white">{t.verified_findings_count}</td>
                          <td className="py-2.5 px-3 text-white">{t.candidate_paths_involved_count}</td>
                          <td className="py-2.5 px-3 text-purple-300">{t.volatility_score.toFixed(2)}</td>
                          <td className="py-2.5 px-3 text-slate-300 font-sans">{t.supporting_rationale}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}

          {/* TAB 5: RESEARCH OPPORTUNITIES */}
          {activeTab === 'opportunities' && (
            <div className="space-y-6">
              <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl space-y-4">
                <div className="flex justify-between items-center">
                  <h3 className="text-sm font-semibold text-white">Proactive Research Proposals ({opportunities.length})</h3>
                  <span className="text-xs text-slate-400">Proposals remain advisory and never trigger scanning automatically</span>
                </div>

                <div className="space-y-3">
                  {opportunities.map((o) => (
                    <div key={o.opportunity_id} className="p-4 rounded-lg bg-slate-950 border border-slate-800 space-y-2">
                      <div className="flex justify-between items-center">
                        <span className="text-xs font-mono text-cyan-400 font-bold">{o.opportunity_id}</span>
                        <span
                          className={`text-[10px] px-2 py-0.5 rounded font-bold ${
                            o.priority === 'HIGH' ? 'bg-rose-950 text-rose-300 border border-rose-800' : 'bg-slate-800 text-slate-300'
                          }`}
                        >
                          {o.priority} PRIORITY
                        </span>
                      </div>
                      <div className="text-sm font-medium text-white">{o.research_objective}</div>
                      <div className="text-xs text-slate-400">
                        <strong>Hypotheses:</strong> {o.hypotheses.join(' ')}
                      </div>
                      <div className="text-xs text-slate-400">
                        <strong>Expected Value:</strong> {o.expected_research_value}
                      </div>
                      <div className="text-xs text-emerald-300 font-mono">
                        Safe Next Step: {o.safe_next_steps[0] || 'Review configuration repository.'}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* TAB 6: PREDICTION GOVERNANCE */}
          {activeTab === 'predictions' && (
            <div className="space-y-6">
              <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl space-y-4">
                <div className="flex justify-between items-center">
                  <h3 className="text-sm font-semibold text-white">Master Predictive Intelligence Records ({predictions.length})</h3>
                  <span className="text-xs text-slate-400">Human review controls all lifecycle transitions</span>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs text-slate-300">
                    <thead className="border-b border-slate-800 text-slate-400 bg-slate-950/50">
                      <tr>
                        <th className="py-2.5 px-3">Prediction ID</th>
                        <th className="py-2.5 px-3">Type</th>
                        <th className="py-2.5 px-3">Subject Entity</th>
                        <th className="py-2.5 px-3">Horizon</th>
                        <th className="py-2.5 px-3">Confidence</th>
                        <th className="py-2.5 px-3">Lifecycle State</th>
                        <th className="py-2.5 px-3">Statement</th>
                        <th className="py-2.5 px-3">Action</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/60 font-mono">
                      {predictions.map((p) => (
                        <tr key={p.prediction_id} className="hover:bg-slate-800/30">
                          <td className="py-2.5 px-3 text-cyan-400 font-bold">{p.prediction_id}</td>
                          <td className="py-2.5 px-3 text-purple-300">{p.prediction_type}</td>
                          <td className="py-2.5 px-3 text-yellow-300">{p.subject_entity}</td>
                          <td className="py-2.5 px-3 text-white">{p.prediction_horizon}</td>
                          <td className="py-2.5 px-3 text-emerald-400">{(p.confidence_score * 100).toFixed(0)}%</td>
                          <td className="py-2.5 px-3">
                            <span
                              className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                                p.lifecycle_state === 'ACCEPTED_AS_RESEARCH_SIGNAL'
                                  ? 'bg-emerald-950 text-emerald-300 border border-emerald-800'
                                  : 'bg-slate-800 text-slate-300'
                              }`}
                            >
                              {p.lifecycle_state}
                            </span>
                          </td>
                          <td className="py-2.5 px-3 text-slate-300 font-sans max-w-xs truncate">{p.prediction_statement}</td>
                          <td className="py-2.5 px-3">
                            <button
                              onClick={() => setSelectedPrediction(p)}
                              className="px-2.5 py-1 text-[11px] rounded bg-purple-900 hover:bg-purple-800 text-purple-200 transition font-sans font-medium"
                            >
                              Review
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Review Decision Modal */}
              {selectedPrediction && (
                <div className="bg-slate-900 border border-purple-700/60 p-5 rounded-xl space-y-4">
                  <div className="flex justify-between items-center">
                    <h4 className="text-sm font-semibold text-white">Record Review Decision: {selectedPrediction.prediction_id}</h4>
                    <button onClick={() => setSelectedPrediction(null)} className="text-xs text-slate-400 hover:text-white">
                      Cancel
                    </button>
                  </div>
                  <form onSubmit={handleSubmitReview} className="space-y-3 text-xs">
                    <div>
                      <label className="block text-slate-300 mb-1">Decision:</label>
                      <select
                        value={reviewDecision}
                        onChange={(e) => setReviewDecision(e.target.value)}
                        className="w-full bg-slate-950 border border-slate-700 rounded p-2 text-white"
                      >
                        <option value="ACCEPT_AS_RESEARCH_SIGNAL">ACCEPT_AS_RESEARCH_SIGNAL</option>
                        <option value="REJECT_WITH_REASON">REJECT_WITH_REASON</option>
                        <option value="REQUEST_MORE_EVIDENCE">REQUEST_MORE_EVIDENCE</option>
                        <option value="LINK_TO_INVESTIGATION">LINK_TO_INVESTIGATION</option>
                        <option value="MARK_OUTCOME_OBSERVED">MARK_OUTCOME_OBSERVED</option>
                        <option value="REASSESS">REASSESS</option>
                      </select>
                    </div>
                    <div>
                      <label className="block text-slate-300 mb-1">Rationale / Justification:</label>
                      <input
                        type="text"
                        value={reviewRationale}
                        onChange={(e) => setReviewRationale(e.target.value)}
                        className="w-full bg-slate-950 border border-slate-700 rounded p-2 text-white"
                        required
                      />
                    </div>
                    <button
                      type="submit"
                      disabled={submittingReview}
                      className="px-4 py-2 bg-purple-600 hover:bg-purple-500 text-white font-medium rounded transition"
                    >
                      {submittingReview ? 'Recording...' : 'Commit Immutable Decision'}
                    </button>
                  </form>
                </div>
              )}
            </div>
          )}
        </>
      )}
    </div>
  );
}
