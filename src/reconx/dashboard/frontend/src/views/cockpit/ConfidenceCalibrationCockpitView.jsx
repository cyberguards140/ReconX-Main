import React, { useState } from 'react';
import {
  ShieldAlert,
  ShieldCheck,
  CheckCircle,
  XCircle,
  AlertTriangle,
  RefreshCw,
  Terminal,
  Activity,
  Layers,
  FileText,
  Search,
  Code,
  Lock,
  ArrowRight,
  Database,
  ExternalLink,
  Zap,
  BarChart2,
  TrendingUp,
  Cpu,
  Sliders,
  Scale,
  Award,
  BookOpen,
} from 'lucide-react';

export default function ConfidenceCalibrationCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('assessments'); // 'assessments', 'families', 'contradictions', 'benchmark', 'policies'
  const [selectedAssessment, setSelectedAssessment] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [bandFilter, setBandFilter] = useState('ALL');
  const [isRunningBenchmark, setIsRunningBenchmark] = useState(false);

  // Overview metrics
  const [metrics, setMetrics] = useState({
    stageId: "HZN-329-CONF-CALIB",
    safetyInvariant: "HZN-329-CONF-INTEGRITY",
    calibrationBasis: "EVIDENCE_SUPPORT_INDEX",
    totalAssessed: 5,
    averageScore: 51.4,
    brierScore: 0.1030,
    expectedCalibrationError: 0.2400,
    maxCalibrationError: 0.4750,
  });

  // Sample assessments
  const [assessments, setAssessments] = useState([
    {
      finding_id: "FINDING-IDOR-001",
      assessment_id: "CONF-EVAL-329-a1b2c3d4",
      confidence_score: 75.0,
      confidence_band: "HIGH",
      assessment_status: "ASSESSED",
      evidence_count: 2,
      independent_evidence_count: 2,
      category_policy_used: "AUTHORIZATION_FAILURE",
      supporting_evidence_ids: ["EVD-BENCH-IDOR-01", "EVD-BENCH-IDOR-02"],
      contradicting_evidence_ids: [],
      excluded_evidence_ids: [],
      assessed_at: "2026-10-19T12:50:00Z",
      uncertainty_factors: [],
      reasons: [
        "Evidence family FAM-001-a1b2c3d4 (primary: EVD-BENCH-IDOR-01) contributed 45.0/45.0 points",
        "Evidence family FAM-002-e5f6g7h8 (primary: EVD-BENCH-IDOR-02) contributed 25.0/25.0 points",
        "Multi-engine corroboration bonus (+5.0 points) from engines: horizon.engine.differential, horizon.engine.privilege_escalation",
        "Authorization failure policy: differential verified across 2 roles/identities",
      ],
    },
    {
      finding_id: "FINDING-STORED-005",
      assessment_id: "CONF-EVAL-329-e5f6g7h8",
      confidence_score: 70.0,
      confidence_band: "HIGH",
      assessment_status: "ASSESSED",
      evidence_count: 2,
      independent_evidence_count: 2,
      category_policy_used: "STORED_INJECTION",
      supporting_evidence_ids: ["EVD-BENCH-SXSS-W", "EVD-BENCH-SXSS-R"],
      contradicting_evidence_ids: [],
      excluded_evidence_ids: [],
      assessed_at: "2026-10-19T12:52:00Z",
      uncertainty_factors: [],
      reasons: [
        "Evidence family FAM-001-post-write contributed 45.0/45.0 points",
        "Evidence family FAM-002-get-read contributed 25.0/25.0 points",
        "Stored injection policy: verified separate write and read phase observations",
      ],
    },
    {
      finding_id: "FINDING-SSRF-003",
      assessment_id: "CONF-EVAL-329-c9d0e1f2",
      confidence_score: 55.0,
      confidence_band: "MODERATE",
      assessment_status: "ASSESSED",
      evidence_count: 1,
      independent_evidence_count: 1,
      category_policy_used: "SSRF",
      supporting_evidence_ids: ["EVD-BENCH-SSRF-01"],
      contradicting_evidence_ids: [],
      excluded_evidence_ids: [],
      assessed_at: "2026-10-19T12:55:00Z",
      uncertainty_factors: [],
      reasons: [
        "Evidence family FAM-001-oob contributed 45.0/45.0 points",
        "Reproducibility verification bonus (+5.0 points)",
        "SSRF policy: verified OOB callback or internal data disclosure present",
      ],
    },
    {
      finding_id: "FINDING-XSS-FP-002",
      assessment_id: "CONF-EVAL-329-1234abcd",
      confidence_score: 0.0,
      confidence_band: "VERY_LOW",
      assessment_status: "CONTRADICTORY_UNRESOLVED",
      evidence_count: 1,
      independent_evidence_count: 1,
      category_policy_used: "REFLECTED_INJECTION",
      supporting_evidence_ids: [],
      contradicting_evidence_ids: ["EVD-BENCH-XSS-FP"],
      excluded_evidence_ids: [],
      assessed_at: "2026-10-19T13:00:00Z",
      uncertainty_factors: [
        {
          factor_code: "UNC_CONTRADICTION_BENIGN_EXPLANATION",
          severity: "HIGH",
          description: "Observed parameter reflection is benign: reflected_in_text_only",
          score_penalty: 30.0,
        },
        {
          factor_code: "UNC_NO_EXECUTION_PROOF",
          severity: "HIGH",
          description: "Parameter reflection observed, but execution context or sink mutation was not verified",
          score_penalty: 15.0,
        },
      ],
      reasons: [
        "Contradiction detected in EVD-BENCH-XSS-FP: Observed parameter reflection is benign: reflected_in_text_only",
        "Reflected injection policy: capped at 45.0 due to missing execution/sink mutation proof",
        "Final score capped at 39.99 due to unresolved contradictory evidence",
      ],
    },
    {
      finding_id: "FINDING-LFI-FP-004",
      assessment_id: "CONF-EVAL-329-5678ef01",
      confidence_score: 0.0,
      confidence_band: "VERY_LOW",
      assessment_status: "CONTRADICTORY_UNRESOLVED",
      evidence_count: 1,
      independent_evidence_count: 1,
      category_policy_used: "PATH_TRAVERSAL",
      supporting_evidence_ids: [],
      contradicting_evidence_ids: ["EVD-BENCH-LFI-01"],
      excluded_evidence_ids: [],
      assessed_at: "2026-10-19T13:05:00Z",
      uncertainty_factors: [
        {
          factor_code: "UNC_CONTRADICTION_FAILED_REPRODUCTION",
          severity: "HIGH",
          description: "Controlled replay/reproduction attempt failed under matching conditions",
          score_penalty: 35.0,
        },
      ],
      reasons: [
        "Contradiction detected in EVD-BENCH-LFI-01: Controlled replay/reproduction attempt failed under matching conditions",
        "Final score capped at 39.99 due to unresolved contradictory evidence",
      ],
    },
  ]);

  // Benchmark reliability bins
  const [benchmarkBins, setBenchmarkBins] = useState([
    { range: "[0.00 - 0.20]", samples: 2, avgConf: 0.000, avgAcc: 0.000, gap: 0.000 },
    { range: "[0.20 - 0.40]", samples: 0, avgConf: 0.000, avgAcc: 0.000, gap: 0.000 },
    { range: "[0.40 - 0.60]", samples: 2, avgConf: 0.525, avgAcc: 1.000, gap: 0.475 },
    { range: "[0.60 - 0.80]", samples: 1, avgConf: 0.750, avgAcc: 1.000, gap: 0.250 },
    { range: "[0.80 - 1.00]", samples: 0, avgConf: 0.000, avgAcc: 0.000, gap: 0.000 },
  ]);

  const handleRunBenchmark = () => {
    setIsRunningBenchmark(true);
    setTimeout(() => {
      setIsRunningBenchmark(false);
    }, 600);
  };

  const getBandBadge = (band) => {
    switch (band) {
      case 'VERY_HIGH':
        return <span className="px-2.5 py-0.5 rounded text-xs font-bold bg-emerald-950 text-emerald-400 border border-emerald-800">VERY HIGH</span>;
      case 'HIGH':
        return <span className="px-2.5 py-0.5 rounded text-xs font-bold bg-green-950 text-green-400 border border-green-800">HIGH</span>;
      case 'MODERATE':
        return <span className="px-2.5 py-0.5 rounded text-xs font-bold bg-yellow-950 text-yellow-400 border border-yellow-800">MODERATE</span>;
      case 'LOW':
        return <span className="px-2.5 py-0.5 rounded text-xs font-bold bg-amber-950 text-amber-400 border border-amber-800">LOW</span>;
      case 'VERY_LOW':
      default:
        return <span className="px-2.5 py-0.5 rounded text-xs font-bold bg-red-950 text-red-400 border border-red-800">VERY LOW</span>;
    }
  };

  const getStatusBadge = (status) => {
    switch (status) {
      case 'ASSESSED':
        return <span className="px-2 py-0.5 rounded text-xs font-medium bg-blue-950 text-blue-400 border border-blue-800">ASSESSED</span>;
      case 'CONTRADICTORY_UNRESOLVED':
        return <span className="px-2 py-0.5 rounded text-xs font-medium bg-red-950 text-red-400 border border-red-800">CONTRADICTORY</span>;
      case 'INTEGRITY_COMPROMISED':
        return <span className="px-2 py-0.5 rounded text-xs font-medium bg-rose-950 text-rose-400 border border-rose-800">COMPROMISED</span>;
      case 'INSUFFICIENT_EVIDENCE':
        return <span className="px-2 py-0.5 rounded text-xs font-medium bg-zinc-800 text-zinc-400 border border-zinc-700">INSUFFICIENT</span>;
      default:
        return <span className="px-2 py-0.5 rounded text-xs font-medium bg-purple-950 text-purple-400 border border-purple-800">{status}</span>;
    }
  };

  const filteredAssessments = assessments.filter(a => {
    const matchesQuery = searchQuery === '' ||
      a.finding_id.toLowerCase().includes(searchQuery.toLowerCase()) ||
      a.category_policy_used.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesBand = bandFilter === 'ALL' || a.confidence_band === bandFilter;
    return matchesQuery && matchesBand;
  });

  return (
    <div className="flex flex-col h-full bg-zinc-950 text-zinc-100 font-sans p-6 overflow-y-auto">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between pb-6 border-b border-zinc-800 gap-4">
        <div>
          <div className="flex items-center gap-3">
            <Scale className="w-7 h-7 text-emerald-400" />
            <h1 className="text-2xl font-bold tracking-tight text-white">
              Confidence Calibration Cockpit
            </h1>
            <span className="px-2 py-0.5 text-xs font-mono font-semibold bg-emerald-950/80 text-emerald-400 border border-emerald-800 rounded">
              {metrics.stageId}
            </span>
            <span className="px-2 py-0.5 text-xs font-mono font-semibold bg-zinc-800 text-zinc-300 border border-zinc-700 rounded">
              {metrics.safetyInvariant}
            </span>
          </div>
          <p className="text-sm text-zinc-400 mt-1">
            Deterministic evidence-support calibration, independence family clustering, and contradiction resolution.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={handleRunBenchmark}
            disabled={isRunningBenchmark}
            className="flex items-center gap-2 px-3.5 py-1.5 text-xs font-medium bg-zinc-800 hover:bg-zinc-700 text-zinc-200 border border-zinc-700 rounded transition"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isRunningBenchmark ? 'animate-spin text-emerald-400' : ''}`} />
            Run Calibration Benchmark
          </button>
        </div>
      </div>

      {/* Metrics Strip */}
      <div className="grid grid-cols-2 md:grid-cols-6 gap-3 py-6">
        <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-3.5">
          <div className="text-xs text-zinc-400 font-medium">Assessed Findings</div>
          <div className="text-xl font-bold text-white mt-1">{metrics.totalAssessed}</div>
          <div className="text-xs text-zinc-500 mt-0.5">5 labeled benchmarks</div>
        </div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-3.5">
          <div className="text-xs text-zinc-400 font-medium">Average Support Index</div>
          <div className="text-xl font-bold text-emerald-400 mt-1">{metrics.averageScore.toFixed(1)} / 100</div>
          <div className="text-xs text-zinc-500 mt-0.5">diminishing returns schedule</div>
        </div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-3.5">
          <div className="text-xs text-zinc-400 font-medium">Brier Score</div>
          <div className="text-xl font-bold text-blue-400 mt-1">{metrics.brierScore.toFixed(4)}</div>
          <div className="text-xs text-zinc-500 mt-0.5">mean squared error [0, 1]</div>
        </div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-3.5">
          <div className="text-xs text-zinc-400 font-medium">Expected Calib. Error</div>
          <div className="text-xl font-bold text-purple-400 mt-1">{metrics.expectedCalibrationError.toFixed(4)}</div>
          <div className="text-xs text-zinc-500 mt-0.5">5-bin weighted gap</div>
        </div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-3.5">
          <div className="text-xs text-zinc-400 font-medium">Max Calib. Error (MCE)</div>
          <div className="text-xl font-bold text-amber-400 mt-1">{metrics.maxCalibrationError.toFixed(4)}</div>
          <div className="text-xs text-zinc-500 mt-0.5">peak gap in single bin</div>
        </div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-3.5">
          <div className="text-xs text-zinc-400 font-medium">Calibration Basis</div>
          <div className="text-xs font-mono font-bold text-zinc-200 mt-2 truncate">SUPPORT_INDEX</div>
          <div className="text-xs text-zinc-500 mt-0.5">transparent scoring</div>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex border-b border-zinc-800 gap-2 mb-6">
        <button
          onClick={() => setActiveTab('assessments')}
          className={`flex items-center gap-2 px-4 py-2.5 text-xs font-semibold border-b-2 transition ${
            activeTab === 'assessments'
              ? 'border-emerald-500 text-emerald-400 bg-emerald-950/20'
              : 'border-transparent text-zinc-400 hover:text-zinc-200 hover:border-zinc-700'
          }`}
        >
          <Layers className="w-4 h-4" />
          Finding Assessments ({assessments.length})
        </button>
        <button
          onClick={() => setActiveTab('families')}
          className={`flex items-center gap-2 px-4 py-2.5 text-xs font-semibold border-b-2 transition ${
            activeTab === 'families'
              ? 'border-emerald-500 text-emerald-400 bg-emerald-950/20'
              : 'border-transparent text-zinc-400 hover:text-zinc-200 hover:border-zinc-700'
          }`}
        >
          <Cpu className="w-4 h-4" />
          Independence & Families
        </button>
        <button
          onClick={() => setActiveTab('contradictions')}
          className={`flex items-center gap-2 px-4 py-2.5 text-xs font-semibold border-b-2 transition ${
            activeTab === 'contradictions'
              ? 'border-emerald-500 text-emerald-400 bg-emerald-950/20'
              : 'border-transparent text-zinc-400 hover:text-zinc-200 hover:border-zinc-700'
          }`}
        >
          <AlertTriangle className="w-4 h-4" />
          Contradictions & Confounds
        </button>
        <button
          onClick={() => setActiveTab('benchmark')}
          className={`flex items-center gap-2 px-4 py-2.5 text-xs font-semibold border-b-2 transition ${
            activeTab === 'benchmark'
              ? 'border-emerald-500 text-emerald-400 bg-emerald-950/20'
              : 'border-transparent text-zinc-400 hover:text-zinc-200 hover:border-zinc-700'
          }`}
        >
          <BarChart2 className="w-4 h-4" />
          Reliability Benchmark
        </button>
        <button
          onClick={() => setActiveTab('policies')}
          className={`flex items-center gap-2 px-4 py-2.5 text-xs font-semibold border-b-2 transition ${
            activeTab === 'policies'
              ? 'border-emerald-500 text-emerald-400 bg-emerald-950/20'
              : 'border-transparent text-zinc-400 hover:text-zinc-200 hover:border-zinc-700'
          }`}
        >
          <BookOpen className="w-4 h-4" />
          Category Policies (7)
        </button>
      </div>

      {/* Tab: Assessments */}
      {activeTab === 'assessments' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 flex flex-col gap-4">
            {/* Search and Filters */}
            <div className="flex items-center gap-3">
              <div className="relative flex-1">
                <Search className="w-4 h-4 absolute left-3 top-2.5 text-zinc-500" />
                <input
                  type="text"
                  placeholder="Filter by finding ID or category policy..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full bg-zinc-900 border border-zinc-800 rounded pl-9 pr-3 py-2 text-xs text-zinc-200 placeholder-zinc-500 focus:outline-none focus:border-zinc-600"
                />
              </div>
              <select
                value={bandFilter}
                onChange={(e) => setBandFilter(e.target.value)}
                className="bg-zinc-900 border border-zinc-800 rounded px-3 py-2 text-xs text-zinc-200 focus:outline-none focus:border-zinc-600"
              >
                <option value="ALL">All Bands</option>
                <option value="VERY_HIGH">VERY HIGH (80–100)</option>
                <option value="HIGH">HIGH (60–79)</option>
                <option value="MODERATE">MODERATE (40–59)</option>
                <option value="LOW">LOW (20–39)</option>
                <option value="VERY_LOW">VERY LOW (0–19)</option>
              </select>
            </div>

            {/* Assessments Table */}
            <div className="bg-zinc-900 border border-zinc-800 rounded-lg overflow-hidden">
              <table className="w-full text-left text-xs text-zinc-300">
                <thead className="bg-zinc-800/60 text-zinc-400 border-b border-zinc-800">
                  <tr>
                    <th className="py-2.5 px-3 font-semibold">Finding ID</th>
                    <th className="py-2.5 px-3 font-semibold">Confidence Band</th>
                    <th className="py-2.5 px-3 font-semibold">Score</th>
                    <th className="py-2.5 px-3 font-semibold">Status</th>
                    <th className="py-2.5 px-3 font-semibold">Families</th>
                    <th className="py-2.5 px-3 font-semibold">Policy</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-zinc-800/50">
                  {filteredAssessments.map((a) => (
                    <tr
                      key={a.finding_id}
                      onClick={() => setSelectedAssessment(a)}
                      className={`cursor-pointer hover:bg-zinc-800/40 transition ${
                        selectedAssessment?.finding_id === a.finding_id ? 'bg-zinc-800/70' : ''
                      }`}
                    >
                      <td className="py-3 px-3 font-mono font-bold text-zinc-200">
                        {a.finding_id}
                      </td>
                      <td className="py-3 px-3">{getBandBadge(a.confidence_band)}</td>
                      <td className="py-3 px-3 font-mono font-bold text-white">
                        {a.confidence_score.toFixed(1)}
                      </td>
                      <td className="py-3 px-3">{getStatusBadge(a.assessment_status)}</td>
                      <td className="py-3 px-3 font-mono text-zinc-400">
                        {a.independent_evidence_count} / {a.evidence_count}
                      </td>
                      <td className="py-3 px-3 font-mono text-zinc-400 text-xs">
                        {a.category_policy_used}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Details Drawer */}
          <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-5 flex flex-col gap-4">
            <h3 className="text-sm font-bold text-white flex items-center gap-2 border-b border-zinc-800 pb-3">
              <FileText className="w-4 h-4 text-emerald-400" />
              Assessment Explanations & Evidence
            </h3>

            {selectedAssessment ? (
              <div className="flex flex-col gap-3 text-xs">
                <div>
                  <span className="text-zinc-500 block">Finding Identifier</span>
                  <span className="font-mono font-bold text-white">{selectedAssessment.finding_id}</span>
                </div>
                <div>
                  <span className="text-zinc-500 block">Assessment ID</span>
                  <span className="font-mono text-zinc-300">{selectedAssessment.assessment_id}</span>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <span className="text-zinc-500 block">Band</span>
                    {getBandBadge(selectedAssessment.confidence_band)}
                  </div>
                  <div>
                    <span className="text-zinc-500 block">Status</span>
                    {getStatusBadge(selectedAssessment.assessment_status)}
                  </div>
                </div>

                <div>
                  <span className="text-zinc-500 block mb-1">Assessment Rationale</span>
                  <div className="bg-zinc-950 p-2.5 rounded border border-zinc-800/80 font-mono text-zinc-300 space-y-1">
                    {selectedAssessment.reasons.map((r, i) => (
                      <div key={i} className="text-zinc-300 text-xs flex items-start gap-1.5">
                        <span className="text-emerald-500 mt-0.5">•</span>
                        <span>{r}</span>
                      </div>
                    ))}
                  </div>
                </div>

                {selectedAssessment.uncertainty_factors.length > 0 && (
                  <div>
                    <span className="text-zinc-500 block mb-1">Uncertainty Penalties</span>
                    <div className="space-y-1.5">
                      {selectedAssessment.uncertainty_factors.map((u, i) => (
                        <div key={i} className="p-2 bg-red-950/30 border border-red-900/50 rounded text-red-300 text-xs">
                          <div className="font-bold flex justify-between">
                            <span>{u.factor_code}</span>
                            <span>-{u.score_penalty} pts</span>
                          </div>
                          <div className="text-zinc-400 mt-0.5">{u.description}</div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="text-zinc-500 text-xs italic py-12 text-center">
                Select an assessment from the table to inspect evidence breakdown and explainability logs.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab: Families */}
      {activeTab === 'families' && (
        <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-6">
          <h2 className="text-base font-bold text-white mb-2 flex items-center gap-2">
            <Cpu className="w-5 h-5 text-emerald-400" />
            Double-Counting Prevention via Evidence Family Clustering
          </h2>
          <p className="text-xs text-zinc-400 mb-6 max-w-3xl">
            In security testing, multiple scanner signatures or derived analyses often trigger on the exact same underlying HTTP response.
            The Confidence Calibration Engine groups these observations into <span className="text-emerald-400 font-mono">Evidence Families</span>.
            Each family counts as at most <strong>one independent unit of corroboration</strong>.
          </p>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="bg-zinc-950 border border-zinc-800 rounded p-4">
              <div className="text-xs font-bold text-white mb-1">Family 1 (Primary Direct Interaction)</div>
              <div className="text-xs text-zinc-400 mb-2">Weight: up to 45.0 points</div>
              <div className="p-2 bg-zinc-900 rounded font-mono text-xs text-zinc-300">
                EVD-BENCH-IDOR-01 (horizon.engine.privilege_escalation)
              </div>
              <div className="text-xs text-emerald-400 mt-2 font-semibold">✓ 100% Quality Multiplier</div>
            </div>

            <div className="bg-zinc-950 border border-zinc-800 rounded p-4">
              <div className="text-xs font-bold text-white mb-1">Family 2 (Independent Secondary Validation)</div>
              <div className="text-xs text-zinc-400 mb-2">Weight: up to 25.0 points</div>
              <div className="p-2 bg-zinc-900 rounded font-mono text-xs text-zinc-300">
                EVD-BENCH-IDOR-02 (horizon.engine.differential)
              </div>
              <div className="text-xs text-emerald-400 mt-2 font-semibold">✓ Independent Differential Role Check</div>
            </div>

            <div className="bg-zinc-950 border border-zinc-800 rounded p-4">
              <div className="text-xs font-bold text-white mb-1">Clustered Redundant Observations</div>
              <div className="text-xs text-zinc-400 mb-2">Excluded from duplicate score addition</div>
              <div className="p-2 bg-zinc-900 rounded font-mono text-xs text-zinc-500">
                3x Redundant Scanner Rules on same HTTP payload
              </div>
              <div className="text-xs text-zinc-500 mt-2">Prevented confidence inflation (+0.0)</div>
            </div>
          </div>
        </div>
      )}

      {/* Tab: Contradictions */}
      {activeTab === 'contradictions' && (
        <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-6">
          <h2 className="text-base font-bold text-white mb-2 flex items-center gap-2">
            <AlertTriangle className="w-5 h-5 text-amber-400" />
            Contradiction Resolution & Benign Explanation Evaluator
          </h2>
          <p className="text-xs text-zinc-400 mb-6 max-w-3xl">
            When evidence indicates a failed reproduction, benign reflection without DOM execution, or session expiration,
            the engine enforces confidence caps and applies documented penalties. <strong>Contradictory evidence is never discarded.</strong>
          </p>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="bg-zinc-950 border border-zinc-800 rounded p-4">
              <div className="text-xs font-bold text-red-400 mb-1">Failed Reproduction (FINDING-LFI-FP-004)</div>
              <div className="text-xs text-zinc-400 mb-2">Replay attempt failed under identical conditions</div>
              <div className="p-2.5 bg-zinc-900 rounded font-mono text-xs text-zinc-300 space-y-1">
                <div>reproduction_status: "FAILED"</div>
                <div>penalty: -35.0 pts</div>
                <div className="text-amber-400">Score capped at LOW (max 39.99)</div>
              </div>
            </div>

            <div className="bg-zinc-950 border border-zinc-800 rounded p-4">
              <div className="text-xs font-bold text-amber-400 mb-1">Benign Reflection (FINDING-XSS-FP-002)</div>
              <div className="text-xs text-zinc-400 mb-2">Payload reflected in JSON text without DOM sink</div>
              <div className="p-2.5 bg-zinc-900 rounded font-mono text-xs text-zinc-300 space-y-1">
                <div>pattern: "reflected_in_text_only"</div>
                <div>penalty: -30.0 pts</div>
                <div className="text-amber-400">Status: CONTRADICTORY_UNRESOLVED</div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tab: Benchmark */}
      {activeTab === 'benchmark' && (
        <div className="flex flex-col gap-6">
          <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-6">
            <h2 className="text-base font-bold text-white mb-2 flex items-center gap-2">
              <BarChart2 className="w-5 h-5 text-emerald-400" />
              Offline Empirical Calibration Benchmark
            </h2>
            <p className="text-xs text-zinc-400 mb-4 max-w-3xl">
              Evaluates calibration performance against synthetic ground-truth fixtures (known True Positives and False Positives).
              Measures Expected Calibration Error (ECE) and Brier Score without any external network calls.
            </p>

            <table className="w-full text-left text-xs text-zinc-300">
              <thead className="bg-zinc-800/60 text-zinc-400 border-b border-zinc-800">
                <tr>
                  <th className="py-2.5 px-3 font-semibold">Bin Range</th>
                  <th className="py-2.5 px-3 font-semibold text-right">Samples</th>
                  <th className="py-2.5 px-3 font-semibold text-right">Avg Confidence</th>
                  <th className="py-2.5 px-3 font-semibold text-right">Avg Accuracy</th>
                  <th className="py-2.5 px-3 font-semibold text-right">Calibration Gap</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-800/50">
                {benchmarkBins.map((b, i) => (
                  <tr key={i} className="hover:bg-zinc-800/40">
                    <td className="py-2 px-3 font-mono text-zinc-300">{b.range}</td>
                    <td className="py-2 px-3 font-mono text-right">{b.samples}</td>
                    <td className="py-2 px-3 font-mono text-right text-blue-400">{b.avgConf.toFixed(3)}</td>
                    <td className="py-2 px-3 font-mono text-right text-emerald-400">{b.avgAcc.toFixed(3)}</td>
                    <td className="py-2 px-3 font-mono text-right text-purple-400">{b.gap.toFixed(3)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab: Policies */}
      {activeTab === 'policies' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-5">
            <h3 className="text-sm font-bold text-emerald-400 mb-1">REFLECTED_INJECTION</h3>
            <p className="text-xs text-zinc-400 mb-3">Reflected XSS, Template Injection, Header Injection</p>
            <div className="text-xs text-zinc-300 space-y-1">
              <div>• Requires sink mutation or execution context confirmation</div>
              <div>• Pure reflection capped at MODERATE (45.0)</div>
            </div>
          </div>

          <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-5">
            <h3 className="text-sm font-bold text-emerald-400 mb-1">STORED_INJECTION</h3>
            <p className="text-xs text-zinc-400 mb-3">Persistent XSS, Stored Command Injection</p>
            <div className="text-xs text-zinc-300 space-y-1">
              <div>• Requires verified separate WRITE and READ phase interactions</div>
              <div>• Single-phase observation capped at LOW (35.0)</div>
            </div>
          </div>

          <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-5">
            <h3 className="text-sm font-bold text-emerald-400 mb-1">AUTHORIZATION_FAILURE</h3>
            <p className="text-xs text-zinc-400 mb-3">IDOR, BOLA, Horizontal/Vertical Escalation</p>
            <div className="text-xs text-zinc-300 space-y-1">
              <div>• Requires identity differential across at least 2 distinct authenticated roles</div>
              <div>• Single-role check without comparative baseline capped at LOW (35.0)</div>
            </div>
          </div>

          <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-5">
            <h3 className="text-sm font-bold text-emerald-400 mb-1">SSRF</h3>
            <p className="text-xs text-zinc-400 mb-3">Server-Side Request Forgery</p>
            <div className="text-xs text-zinc-300 space-y-1">
              <div>• Requires confirmed Out-of-Band (OOB) DNS/HTTP callback or internal metadata extraction</div>
              <div>• Generic status code response capped at LOW (30.0)</div>
            </div>
          </div>

          <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-5">
            <h3 className="text-sm font-bold text-emerald-400 mb-1">PATH_TRAVERSAL</h3>
            <p className="text-xs text-zinc-400 mb-3">Directory Traversal, LFI, Arbitrary File Read</p>
            <div className="text-xs text-zinc-300 space-y-1">
              <div>• Requires matched system file signatures (e.g. root:x:0:0)</div>
              <div>• Unmatched 200 OK capped at LOW (30.0)</div>
            </div>
          </div>

          <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-5">
            <h3 className="text-sm font-bold text-emerald-400 mb-1">GENERIC_FALLBACK</h3>
            <p className="text-xs text-zinc-400 mb-3">Conservative baseline policy for unspecified vulnerability classes</p>
            <div className="text-xs text-zinc-300 space-y-1">
              <div>• Single evidence family capped at HIGH (65.0)</div>
              <div>• Requires multi-source independent corroboration for VERY_HIGH confidence</div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
