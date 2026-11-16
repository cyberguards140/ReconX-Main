import React, { useState } from 'react';
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  BarChart2,
  CheckCircle,
  Clock,
  Cpu,
  Database,
  ExternalLink,
  FileText,
  Layers,
  Lock,
  RefreshCw,
  RotateCcw,
  Scale,
  Search,
  ShieldAlert,
  ShieldCheck,
  Sliders,
  Terminal,
  TrendingUp,
  XCircle,
  Zap,
} from 'lucide-react';

export default function ConfidenceDriftCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview'); // 'overview', 'baselines', 'outcomes', 'recalibration', 'alerts'
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedBaseline, setSelectedBaseline] = useState(null);
  const [isEvaluating, setIsEvaluating] = useState(false);
  const [isBootstrapping, setIsBootstrapping] = useState(false);

  // Status & metrics
  const [status, setStatus] = useState({
    stageId: "HZN-330-CONF-DRIFT",
    safetyInvariant: "HZN-330-DRIFT-INTEGRITY",
    activeModelVersion: "1.0.0",
    activeModelId: "CONF-MODEL-v1.0.0",
    baselinesCount: 2,
    outcomesCount: 8,
    evaluationsCount: 3,
    latestDriftState: "NORMAL",
    recalibrationEligible: false,
    activeAlertsTotal: 0,
    criticalAlerts: 0,
    warningAlerts: 0,
  });

  // Baselines
  const [baselines, setBaselines] = useState([
    {
      baseline_id: "BASE-BOOTSTRAP-v1",
      baseline_name: "Synthetic Benchmark Bootstrap v1.0",
      sample_size: 5,
      score_mean: 51.4,
      score_median: 55.0,
      score_iqr: 45.0,
      is_synthetic_bootstrap: true,
      created_at: "2026-10-19T13:40:00Z",
      integrity_mismatch_rate: 0.0,
      direct_observation_ratio: 0.80,
      bin_frequencies: [0.20, 0.20, 0.40, 0.20, 0.0],
    },
    {
      baseline_id: "BASE-PROD-2026-W42",
      baseline_name: "Production Baseline Cohort W42",
      sample_size: 14,
      score_mean: 58.2,
      score_median: 62.0,
      score_iqr: 30.0,
      is_synthetic_bootstrap: false,
      created_at: "2026-10-19T13:42:00Z",
      integrity_mismatch_rate: 0.0,
      direct_observation_ratio: 0.85,
      bin_frequencies: [0.14, 0.21, 0.36, 0.21, 0.07],
    },
  ]);

  // Current Metrics
  const [metricsList, setMetricsList] = useState([
    {
      metric_name: "PSI_SCORE_DISTRIBUTION",
      category: "SCORE_DISTRIBUTION",
      current_value: 0.042,
      baseline_value: 0.0,
      delta: 0.042,
      alert_state: "NORMAL",
      interpretation: "Score distribution stable (PSI < 0.10 indicates no significant drift).",
    },
    {
      metric_name: "SCORE_MEDIAN_SHIFT",
      category: "SCORE_DISTRIBUTION",
      current_value: 62.0,
      baseline_value: 60.0,
      delta: 2.0,
      alert_state: "NORMAL",
      interpretation: "Median score shifted +2.0 points (well within ±20.0 tolerance).",
    },
    {
      metric_name: "INTEGRITY_MISMATCH_RATE_DELTA",
      category: "EVIDENCE_QUALITY",
      current_value: 0.0,
      baseline_value: 0.0,
      delta: 0.0,
      alert_state: "NORMAL",
      interpretation: "Zero cryptographic integrity mismatches observed.",
    },
    {
      metric_name: "DIRECT_OBSERVATION_RATIO_DELTA",
      category: "EVIDENCE_QUALITY",
      current_value: 0.85,
      baseline_value: 0.85,
      delta: 0.0,
      alert_state: "NORMAL",
      interpretation: "High ratio of direct scanner observations preserved.",
    },
    {
      metric_name: "HIGH_CONFIDENCE_PRECISION",
      category: "OUTCOME_DRIFT",
      current_value: 1.0,
      baseline_value: 1.0,
      delta: 0.0,
      alert_state: "NORMAL",
      interpretation: "100% empirical precision on high-confidence findings.",
    },
  ]);

  // Validation Outcomes
  const [outcomes, setOutcomes] = useState([
    {
      outcome_id: "OUT-001",
      finding_id: "FINDING-IDOR-001",
      outcome_state: "CONFIRMED",
      validator_id: "horizon.analyst",
      validation_method: "MANUAL_REPRO",
      validated_at: "2026-10-19T13:10:00Z",
      notes: "Confirmed cross-tenant IDOR reproduction on endpoint /api/user/profile.",
    },
    {
      outcome_id: "OUT-002",
      finding_id: "FINDING-STORED-005",
      outcome_state: "CONFIRMED",
      validator_id: "horizon.analyst",
      validation_method: "AUTOMATED_SUITE",
      validated_at: "2026-10-19T13:12:00Z",
      notes: "Stored XSS verified via headless browser execution.",
    },
    {
      outcome_id: "OUT-003",
      finding_id: "FINDING-SSRF-003",
      outcome_state: "CONFIRMED",
      validator_id: "horizon.analyst",
      validation_method: "OOB_INTERACTSH",
      validated_at: "2026-10-19T13:14:00Z",
      notes: "DNS and HTTP interaction received on out-of-band canary.",
    },
    {
      outcome_id: "OUT-004",
      finding_id: "FINDING-PATH-004",
      outcome_state: "REJECTED",
      validator_id: "horizon.analyst",
      validation_method: "MANUAL_REPRO",
      validated_at: "2026-10-19T13:18:00Z",
      notes: "WAF static block page mistaken for directory listing.",
    },
  ]);

  // Models
  const [models, setModels] = useState([
    {
      version_id: "CONF-MODEL-v1.0.0",
      semantic_version: "1.0.0",
      description: "Baseline Stage 329 Confidence Calibration Model",
      is_active: true,
      approved_by: "horizon.system.genesis",
      approved_at: "2026-10-19T13:40:00Z",
    },
    {
      version_id: "CONF-MODEL-v1.1.0-rc1",
      semantic_version: "1.1.0-rc1",
      description: "Candidate Model: Adjusted SSRF policy cap & multi-engine corroboration bonus",
      is_active: false,
      approved_by: null,
      approved_at: null,
    },
  ]);

  // Recalibration Report
  const [recalibReport, setRecalibReport] = useState({
    report_id: "RECALIB-SAMPLE-01",
    active_version_id: "CONF-MODEL-v1.0.0",
    candidate_version_id: "CONF-MODEL-v1.1.0-rc1",
    test_sample_size: 4,
    active_metrics: { brier_score: 0.0825, high_precision: 1.0, high_count: 2 },
    candidate_metrics: { brier_score: 0.0710, high_precision: 1.0, high_count: 2 },
    recommendation: "RECOMMEND_ACTIVATION",
    rationale: [
      "Candidate reduces Brier score from 0.0825 to 0.0710 (13.9% improvement).",
      "Candidate maintains high-confidence empirical precision at 100.0%.",
      "Finding-partitioned test split prevents training data contamination.",
    ],
    approval_status: "PENDING_APPROVAL",
    approved_by: null,
  });

  const handleBootstrap = () => {
    setIsBootstrapping(true);
    setTimeout(() => {
      setIsBootstrapping(false);
      setStatus(prev => ({ ...prev, baselinesCount: prev.baselinesCount + 1 }));
    }, 600);
  };

  const handleEvaluateDrift = () => {
    setIsEvaluating(true);
    setTimeout(() => {
      setIsEvaluating(false);
      setStatus(prev => ({ ...prev, evaluationsCount: prev.evaluationsCount + 1 }));
    }, 600);
  };

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100">
      {/* Header */}
      <div className="border-b border-slate-800 bg-slate-900/60 px-6 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-cyan-950/80 border border-cyan-800/60 text-cyan-400">
              <TrendingUp className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-lg font-bold text-slate-100">
                  Confidence Drift Monitoring & Recalibration Engine
                </h1>
                <span className="px-2 py-0.5 text-xs font-mono rounded bg-cyan-950 border border-cyan-800/80 text-cyan-300">
                  STAGE 330
                </span>
                <span className="px-2 py-0.5 text-xs font-mono rounded bg-slate-800 text-slate-300">
                  HZN-330-CONF-DRIFT
                </span>
              </div>
              <p className="text-xs text-slate-400 mt-0.5">
                Invariant <code className="text-cyan-400 font-mono">HZN-330-DRIFT-INTEGRITY</code> • Six-Dimensional Drift Tracking • PSI Distribution Metrics • Governed Offline Recalibration
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={handleBootstrap}
              disabled={isBootstrapping}
              className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-md bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition"
            >
              <Database className={`w-3.5 h-3.5 ${isBootstrapping ? 'animate-spin' : ''}`} />
              Bootstrap Baseline
            </button>
            <button
              onClick={handleEvaluateDrift}
              disabled={isEvaluating}
              className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-md bg-cyan-600 hover:bg-cyan-500 text-white font-semibold transition"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${isEvaluating ? 'animate-spin' : ''}`} />
              Run Drift Evaluation
            </button>
          </div>
        </div>

        {/* Overview Metric Cards */}
        <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-7 gap-3 mt-4">
          <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800">
            <span className="text-[10px] uppercase font-semibold text-slate-400 block">Drift State</span>
            <div className="flex items-center gap-1.5 mt-1">
              <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
              <span className="text-sm font-bold text-emerald-400">{status.latestDriftState}</span>
            </div>
          </div>

          <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800">
            <span className="text-[10px] uppercase font-semibold text-slate-400 block">Active Model</span>
            <span className="text-sm font-mono font-bold text-yellow-400 mt-1 block">v{status.activeModelVersion}</span>
          </div>

          <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800">
            <span className="text-[10px] uppercase font-semibold text-slate-400 block">Baselines</span>
            <span className="text-sm font-bold text-slate-100 mt-1 block">{status.baselinesCount}</span>
          </div>

          <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800">
            <span className="text-[10px] uppercase font-semibold text-slate-400 block">Outcomes Recorded</span>
            <span className="text-sm font-bold text-slate-100 mt-1 block">{status.outcomesCount}</span>
          </div>

          <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800">
            <span className="text-[10px] uppercase font-semibold text-slate-400 block">Population PSI</span>
            <span className="text-sm font-mono font-bold text-cyan-400 mt-1 block">0.042</span>
          </div>

          <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800">
            <span className="text-[10px] uppercase font-semibold text-slate-400 block">Empirical Precision</span>
            <span className="text-sm font-bold text-emerald-400 mt-1 block">100.0%</span>
          </div>

          <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800">
            <span className="text-[10px] uppercase font-semibold text-slate-400 block">Recalib Eligible</span>
            <span className="text-sm font-bold text-slate-400 mt-1 block">NO</span>
          </div>
        </div>

        {/* Tab Navigation */}
        <div className="flex items-center gap-1 mt-4 border-b border-slate-800">
          <button
            onClick={() => setActiveTab('overview')}
            className={`px-3 py-1.5 text-xs font-medium border-b-2 transition ${
              activeTab === 'overview'
                ? 'border-cyan-500 text-cyan-400 font-bold'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            Drift Analysis & Metrics
          </button>
          <button
            onClick={() => setActiveTab('baselines')}
            className={`px-3 py-1.5 text-xs font-medium border-b-2 transition ${
              activeTab === 'baselines'
                ? 'border-cyan-500 text-cyan-400 font-bold'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            Historical Baselines ({baselines.length})
          </button>
          <button
            onClick={() => setActiveTab('outcomes')}
            className={`px-3 py-1.5 text-xs font-medium border-b-2 transition ${
              activeTab === 'outcomes'
                ? 'border-cyan-500 text-cyan-400 font-bold'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            Validation Outcomes ({outcomes.length})
          </button>
          <button
            onClick={() => setActiveTab('recalibration')}
            className={`px-3 py-1.5 text-xs font-medium border-b-2 transition ${
              activeTab === 'recalibration'
                ? 'border-cyan-500 text-cyan-400 font-bold'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            Recalibration & Models ({models.length})
          </button>
          <button
            onClick={() => setActiveTab('alerts')}
            className={`px-3 py-1.5 text-xs font-medium border-b-2 transition ${
              activeTab === 'alerts'
                ? 'border-cyan-500 text-cyan-400 font-bold'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            Alert Policies
          </button>
        </div>
      </div>

      {/* Main Content Area */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        {/* OVERVIEW TAB */}
        {activeTab === 'overview' && (
          <div className="space-y-6">
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              {/* Score Shift & PSI */}
              <div className="lg:col-span-2 p-4 rounded-lg bg-slate-900/60 border border-slate-800">
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-2">
                    <BarChart2 className="w-4 h-4 text-cyan-400" />
                    <h2 className="text-sm font-bold text-slate-200">Current Cohort Drift Metrics</h2>
                  </div>
                  <span className="text-xs text-slate-500 font-mono">Baseline: BASE-PROD-2026-W42</span>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-xs text-left">
                    <thead className="bg-slate-950 text-slate-400 uppercase font-mono text-[10px]">
                      <tr>
                        <th className="p-2.5">Metric</th>
                        <th className="p-2.5">Category</th>
                        <th className="p-2.5 text-right">Current</th>
                        <th className="p-2.5 text-right">Baseline</th>
                        <th className="p-2.5 text-right">Delta</th>
                        <th className="p-2.5 text-center">Alert State</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/50">
                      {metricsList.map((m, idx) => (
                        <tr key={idx} className="hover:bg-slate-800/30">
                          <td className="p-2.5 font-mono font-medium text-slate-200">{m.metric_name}</td>
                          <td className="p-2.5">
                            <span className="px-1.5 py-0.5 rounded text-[10px] font-mono bg-slate-800 text-slate-300">
                              {m.category}
                            </span>
                          </td>
                          <td className="p-2.5 text-right font-mono">{m.current_value.toFixed(3)}</td>
                          <td className="p-2.5 text-right font-mono text-slate-400">{m.baseline_value.toFixed(3)}</td>
                          <td className={`p-2.5 text-right font-mono font-semibold ${m.delta > 0 ? 'text-amber-400' : 'text-slate-300'}`}>
                            {m.delta >= 0 ? `+${m.delta.toFixed(3)}` : m.delta.toFixed(3)}
                          </td>
                          <td className="p-2.5 text-center">
                            <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-950 text-emerald-400 border border-emerald-800/50">
                              {m.alert_state}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Taxonomy & Invariants Panel */}
              <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 space-y-4">
                <div className="flex items-center gap-2">
                  <ShieldCheck className="w-4 h-4 text-emerald-400" />
                  <h2 className="text-sm font-bold text-slate-200">Safety Invariant & Architecture</h2>
                </div>

                <div className="space-y-3 text-xs text-slate-300">
                  <div className="p-2.5 rounded bg-slate-950 border border-slate-800">
                    <span className="font-semibold text-cyan-400 block mb-1">HZN-330-DRIFT-INTEGRITY</span>
                    <p className="text-slate-400 leading-relaxed text-[11px]">
                      Confidence drift alerts NEVER automatically alter calibration models or findings. Recalibration requires candidate offline evaluation and explicit local approval.
                    </p>
                  </div>

                  <div className="p-2.5 rounded bg-slate-950 border border-slate-800">
                    <span className="font-semibold text-amber-400 block mb-1">Cryptographic Tamper Isolation</span>
                    <p className="text-slate-400 leading-relaxed text-[11px]">
                      Digest mismatch spikes trigger pipeline integrity warnings, NOT model recalibration. Data corruption cannot masquerade as statistical model drift.
                    </p>
                  </div>

                  <div className="p-2.5 rounded bg-slate-950 border border-slate-800">
                    <span className="font-semibold text-purple-400 block mb-1">Sample Sufficiency Rule</span>
                    <p className="text-slate-400 leading-relaxed text-[11px]">
                      Cohorts with fewer than 10 samples report <code className="text-purple-300 font-mono">INSUFFICIENT_DATA</code>. Horizon never fabricates zero-drift or healthy indicators.
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* BASELINES TAB */}
        {activeTab === 'baselines' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-sm font-bold text-slate-200">Historical Reference Baselines</h2>
                <p className="text-xs text-slate-400">Fixed assessment distribution snapshots used as reference points for Population Stability Index (PSI) calculations.</p>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {baselines.map((b) => (
                <div key={b.baseline_id} className="p-4 rounded-lg bg-slate-900 border border-slate-800 space-y-3">
                  <div className="flex items-center justify-between">
                    <div>
                      <h3 className="font-bold text-slate-100 text-sm">{b.baseline_name}</h3>
                      <span className="text-xs font-mono text-cyan-400">{b.baseline_id}</span>
                    </div>
                    {b.is_synthetic_bootstrap ? (
                      <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-purple-950 border border-purple-800 text-purple-300">
                        SYNTHETIC BOOTSTRAP
                      </span>
                    ) : (
                      <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-blue-950 border border-blue-800 text-blue-300">
                        PRODUCTION COHORT
                      </span>
                    )}
                  </div>

                  <div className="grid grid-cols-3 gap-2 py-2 border-y border-slate-800 text-xs">
                    <div>
                      <span className="text-slate-400 block text-[10px]">Valid Samples</span>
                      <span className="font-bold font-mono text-slate-200">{b.sample_size}</span>
                    </div>
                    <div>
                      <span className="text-slate-400 block text-[10px]">Mean Score</span>
                      <span className="font-bold font-mono text-slate-200">{b.score_mean.toFixed(1)}</span>
                    </div>
                    <div>
                      <span className="text-slate-400 block text-[10px]">Median (IQR)</span>
                      <span className="font-bold font-mono text-slate-200">{b.score_median.toFixed(1)} ({b.score_iqr.toFixed(1)})</span>
                    </div>
                  </div>

                  <div className="space-y-1.5 text-xs text-slate-400">
                    <div className="flex justify-between">
                      <span>Integrity Mismatch Rate:</span>
                      <span className="font-mono text-slate-200">{(b.integrity_mismatch_rate * 100).toFixed(1)}%</span>
                    </div>
                    <div className="flex justify-between">
                      <span>Direct Observation Ratio:</span>
                      <span className="font-mono text-slate-200">{(b.direct_observation_ratio * 100).toFixed(1)}%</span>
                    </div>
                    <div className="flex justify-between text-[11px] text-slate-500">
                      <span>Snapshot Timestamp:</span>
                      <span className="font-mono">{b.created_at}</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* OUTCOMES TAB */}
        {activeTab === 'outcomes' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-sm font-bold text-slate-200">Finding Validation Outcomes (Ground Truth)</h2>
                <p className="text-xs text-slate-400">Auditable verification outcomes linked to findings to compute empirical accuracy and Brier scores.</p>
              </div>
            </div>

            <div className="overflow-x-auto rounded-lg border border-slate-800 bg-slate-900/60">
              <table className="w-full text-xs text-left">
                <thead className="bg-slate-950 text-slate-400 uppercase font-mono text-[10px]">
                  <tr>
                    <th className="p-2.5">Outcome ID</th>
                    <th className="p-2.5">Finding ID</th>
                    <th className="p-2.5">Outcome State</th>
                    <th className="p-2.5">Validator</th>
                    <th className="p-2.5">Methodology</th>
                    <th className="p-2.5">Notes</th>
                    <th className="p-2.5">Timestamp</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/50">
                  {outcomes.map((o) => (
                    <tr key={o.outcome_id} className="hover:bg-slate-800/30">
                      <td className="p-2.5 font-mono text-cyan-400">{o.outcome_id}</td>
                      <td className="p-2.5 font-mono font-medium text-slate-200">{o.finding_id}</td>
                      <td className="p-2.5">
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                          o.outcome_state === 'CONFIRMED'
                            ? 'bg-emerald-950 text-emerald-400 border border-emerald-800'
                            : 'bg-rose-950 text-rose-400 border border-rose-800'
                        }`}>
                          {o.outcome_state}
                        </span>
                      </td>
                      <td className="p-2.5 text-slate-400 font-mono text-[11px]">{o.validator_id}</td>
                      <td className="p-2.5 text-slate-300">{o.validation_method}</td>
                      <td className="p-2.5 text-slate-400 max-w-xs truncate">{o.notes}</td>
                      <td className="p-2.5 font-mono text-slate-500 text-[11px]">{o.validated_at ? o.validated_at.slice(0, 19) : ''}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* RECALIBRATION TAB */}
        {activeTab === 'recalibration' && (
          <div className="space-y-6">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* Models List */}
              <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Sliders className="w-4 h-4 text-cyan-400" />
                    <h2 className="text-sm font-bold text-slate-200">Confidence Scoring Model Registry</h2>
                  </div>
                </div>

                <div className="space-y-3">
                  {models.map((m) => (
                    <div key={m.version_id} className={`p-3 rounded-lg border transition ${
                      m.is_active ? 'bg-cyan-950/20 border-cyan-800/60' : 'bg-slate-950 border-slate-800'
                    }`}>
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-2">
                          <span className="font-bold text-sm text-slate-200">v{m.semantic_version}</span>
                          <span className="font-mono text-xs text-slate-400">({m.version_id})</span>
                        </div>
                        {m.is_active ? (
                          <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-950 border border-emerald-800 text-emerald-300">
                            ACTIVE PRODUCTION
                          </span>
                        ) : (
                          <span className="px-2 py-0.5 rounded text-[10px] font-medium bg-slate-800 text-slate-400">
                            CANDIDATE
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-slate-400 mt-2">{m.description}</p>
                      <div className="flex items-center justify-between mt-3 text-[11px] text-slate-500 border-t border-slate-800/60 pt-2">
                        <span>Approved by: {m.approved_by || 'Pending Evaluation'}</span>
                        <span>{m.approved_at ? m.approved_at.slice(0, 19) : ''}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Comparative Candidate Evaluation */}
              <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Scale className="w-4 h-4 text-amber-400" />
                    <h2 className="text-sm font-bold text-slate-200">Candidate Evaluation Report</h2>
                  </div>
                  <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-950 text-emerald-400 border border-emerald-800">
                    {recalibReport.recommendation}
                  </span>
                </div>

                <div className="p-3 rounded bg-slate-950 border border-slate-800 text-xs space-y-2">
                  <div className="flex justify-between">
                    <span className="text-slate-400">Active Model:</span>
                    <span className="font-mono text-slate-200">{recalibReport.active_version_id}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Candidate Model:</span>
                    <span className="font-mono text-amber-400">{recalibReport.candidate_version_id}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Test Partition Size:</span>
                    <span className="font-mono text-slate-200">{recalibReport.test_sample_size} conclusive findings</span>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3 text-xs">
                  <div className="p-2.5 rounded bg-slate-950 border border-slate-800">
                    <span className="text-slate-400 text-[10px] block">Active Brier Score</span>
                    <span className="text-sm font-mono font-bold text-slate-200 mt-1 block">
                      {recalibReport.active_metrics.brier_score}
                    </span>
                    <span className="text-[10px] text-slate-500">Precision: {(recalibReport.active_metrics.high_precision * 100).toFixed(0)}%</span>
                  </div>
                  <div className="p-2.5 rounded bg-slate-950 border border-slate-800">
                    <span className="text-slate-400 text-[10px] block">Candidate Brier Score</span>
                    <span className="text-sm font-mono font-bold text-emerald-400 mt-1 block">
                      {recalibReport.candidate_metrics.brier_score}
                    </span>
                    <span className="text-[10px] text-emerald-400/80">Precision: {(recalibReport.candidate_metrics.high_precision * 100).toFixed(0)}%</span>
                  </div>
                </div>

                <div className="space-y-1.5 text-xs text-slate-300">
                  <span className="font-semibold text-slate-400 text-[11px] block">Evaluation Rationale:</span>
                  {recalibReport.rationale.map((r, i) => (
                    <div key={i} className="flex items-start gap-1.5 text-[11px] text-slate-300">
                      <span className="text-cyan-400 font-bold">•</span>
                      <span>{r}</span>
                    </div>
                  ))}
                </div>

                <div className="pt-3 border-t border-slate-800 flex items-center justify-end gap-2">
                  <button className="px-3 py-1.5 text-xs font-semibold rounded bg-slate-800 hover:bg-slate-700 text-slate-300 transition">
                    Reject Candidate
                  </button>
                  <button className="px-3 py-1.5 text-xs font-semibold rounded bg-emerald-600 hover:bg-emerald-500 text-white transition flex items-center gap-1.5">
                    <CheckCircle className="w-3.5 h-3.5" />
                    Approve & Activate v1.1.0-rc1
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* ALERTS TAB */}
        {activeTab === 'alerts' && (
          <div className="space-y-4">
            <div>
              <h2 className="text-sm font-bold text-slate-200">Registered Drift Detection Policies</h2>
              <p className="text-xs text-slate-400">Rules defining warning and critical thresholds across score distributions, evidence quality, and empirical accuracy.</p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              <div className="p-4 rounded-lg bg-slate-900 border border-slate-800 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-sm text-slate-200">Score Distribution PSI</span>
                  <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-cyan-950 text-cyan-300">SCORE</span>
                </div>
                <p className="text-xs text-slate-400">Population Stability Index across 5 probability bins.</p>
                <div className="pt-2 text-xs font-mono space-y-1 text-slate-300">
                  <div className="flex justify-between"><span>Warning:</span> <span className="text-yellow-400">PSI ≥ 0.10</span></div>
                  <div className="flex justify-between"><span>Critical:</span> <span className="text-red-400">PSI ≥ 0.25</span></div>
                  <div className="flex justify-between"><span>Recalib Trigger:</span> <span className="text-emerald-400">YES</span></div>
                </div>
              </div>

              <div className="p-4 rounded-lg bg-slate-900 border border-slate-800 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-sm text-slate-200">Evidence Digest Mismatches</span>
                  <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-purple-950 text-purple-300">INTEGRITY</span>
                </div>
                <p className="text-xs text-slate-400">Cryptographic hash mismatch rate spike detection.</p>
                <div className="pt-2 text-xs font-mono space-y-1 text-slate-300">
                  <div className="flex justify-between"><span>Warning:</span> <span className="text-yellow-400">Delta ≥ 0.01</span></div>
                  <div className="flex justify-between"><span>Critical:</span> <span className="text-red-400">Delta ≥ 0.05</span></div>
                  <div className="flex justify-between"><span>Recalib Trigger:</span> <span className="text-slate-500">NO (Pipeline Issue)</span></div>
                </div>
              </div>

              <div className="p-4 rounded-lg bg-slate-900 border border-slate-800 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-sm text-slate-200">High-Confidence Precision</span>
                  <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-emerald-950 text-emerald-300">OUTCOMES</span>
                </div>
                <p className="text-xs text-slate-400">Empirical accuracy on HIGH confidence verified findings.</p>
                <div className="pt-2 text-xs font-mono space-y-1 text-slate-300">
                  <div className="flex justify-between"><span>Warning:</span> <span className="text-yellow-400">Precision &lt; 0.80</span></div>
                  <div className="flex justify-between"><span>Critical:</span> <span className="text-red-400">Precision &lt; 0.60</span></div>
                  <div className="flex justify-between"><span>Recalib Trigger:</span> <span className="text-emerald-400">YES</span></div>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
