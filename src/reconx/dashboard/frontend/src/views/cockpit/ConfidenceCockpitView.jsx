import React, { useState, useEffect } from 'react';
import {
  Gauge,
  Search,
  Filter,
  ShieldCheck,
  ShieldAlert,
  AlertTriangle,
  HelpCircle,
  RefreshCw,
  ChevronRight,
  Database,
  Code2,
  Lock,
  GitFork,
  Activity,
  Sliders,
  CheckCircle,
  XCircle,
  Eye,
  Info,
  Clock,
  Play,
  Share2,
  FileText,
  TrendingUp,
  History,
  AlertOctagon
} from 'lucide-react';

const API_BASE = '/api/v1/confidence';

export default function ConfidenceCockpitView({ activeProject, onNavigate }) {
  const targetId = activeProject?.id || activeProject?.target || 'target_default';

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Data states
  const [confidenceList, setConfidenceList] = useState([]);
  const [selectedConfidence, setSelectedConfidence] = useState(null);
  const [timeline, setTimeline] = useState([]);
  const [activeTab, setActiveTab] = useState('evaluations');

  // Filters
  const [searchTerm, setSearchTerm] = useState('');
  const [stateFilter, setStateFilter] = useState('');

  // Interactive Test Calculator State
  const [calcForm, setCalcForm] = useState({
    detection_id: 'det_sim_001',
    endpoint_url: 'https://app.target.local/api/v1/user/lookup',
    detection_type: 'SQL_ERROR_BEHAVIOR_DETECTED',
    category: 'ERROR_BEHAVIOR',
    parameter_name: 'id',
    attempts: 3,
    matches: 3,
    baseline_stability: 'STABLE',
    detector_maturity: 'MATURE',
    context_classification: 'CONTEXTUALLY_RELEVANT',
    inject_contradiction: false,
  });
  const [calcResult, setCalcResult] = useState(null);
  const [calcLoading, setCalcLoading] = useState(false);

  // Fetch Confidence Records
  const fetchConfidenceRecords = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}?target_id=${encodeURIComponent(targetId)}`);
      if (res.ok) {
        const data = await res.json();
        setConfidenceList(data);
        if (data.length > 0 && !selectedConfidence) {
          setSelectedConfidence(data[0]);
          fetchTimeline(data[0].detection_id);
        }
      } else {
        // Fallback demo fixtures if API not yet populated
        loadDemoData();
      }
    } catch (err) {
      loadDemoData();
    } finally {
      setLoading(false);
    }
  };

  const fetchTimeline = async (detectionId) => {
    try {
      const res = await fetch(`${API_BASE}/${encodeURIComponent(detectionId)}/timeline?target_id=${encodeURIComponent(targetId)}`);
      if (res.ok) {
        const data = await res.json();
        setTimeline(data);
      }
    } catch (err) {
      // Keep existing timeline or demo timeline
    }
  };

  const loadDemoData = () => {
    const demo = [
      {
        confidence_id: 'conf_sql_001',
        detection_id: 'det_sql_err_01',
        target_id: targetId,
        overall_confidence: 'HIGH',
        freshness_state: 'FRESH',
        model_version: 'confidence-model@1.0',
        detector_version: '1.2.0',
        evidence_strength: 'VERY_HIGH',
        evidence_completeness: 'HIGH',
        repeatability: 'VERY_HIGH',
        context_consistency: 'HIGH',
        detector_reliability: 'HIGH',
        historical_consistency: 'UNKNOWN',
        calculated_at: new Date().toISOString(),
        confidence_factors: [
          { factor_name: 'evidence_strength', factor_level: 'VERY_HIGH', observed_value: '2 evidence reference(s)', rationale: 'Direct, high-specificity evidence with distinct fingerprint' },
          { factor_name: 'evidence_completeness', factor_level: 'HIGH', observed_value: 'Missing: 0 req, 1 opt', rationale: 'All required dimensions and 3/4 optional dimensions present' },
          { factor_name: 'repeatability', factor_level: 'VERY_HIGH', observed_value: '3/3 matches', rationale: 'Stable, fully repeatable observation (3/3 consecutive matches)' },
          { factor_name: 'baseline_stability', factor_level: 'HIGH', observed_value: 'STABLE', rationale: 'Reference baseline stability evaluated as STABLE' },
          { factor_name: 'context_consistency', factor_level: 'HIGH', observed_value: 'CONTEXTUALLY_RELEVANT', rationale: 'Consistent context alignment across endpoint, parameter, and technology' },
          { factor_name: 'detector_reliability', factor_level: 'HIGH', observed_value: 'detector-sql@1.2.0', rationale: 'Established detector with 0.90 benchmark score' },
          { factor_name: 'historical_consistency', factor_level: 'UNKNOWN', observed_value: 'NEW', rationale: 'New detection candidate: no longitudinal scan history available' },
          { factor_name: 'contradicting_evidence', factor_level: 'VERY_HIGH', observed_value: '0 contradicting item(s)', rationale: 'No contradicting evidence observed' },
        ],
        supporting_evidence: [
          { evidence_id: 'ev_01', source: 'Phase146:ERROR_FINGERPRINT', observation: 'PostgreSQL syntax error signature 42601', reason: 'High-specificity marker verified with SHA256 digest', weight: 1.0 },
          { evidence_id: 'ev_02', source: 'Phase145:BEHAVIOR_DIFF', observation: 'Status code 200 -> 500 differential transition', reason: 'Differential response state on single quote payload', weight: 0.8 },
        ],
        contradicting_evidence: [],
        limitations: [
          'No historical scan comparison available (new detection candidate)',
          'Optional session_state dimension not present',
        ],
        explanation: {
          overall_state: 'HIGH',
          summary_statement: 'High evidence confidence supported by stable 3/3 repeatability and unambiguous context.',
        },
      },
      {
        confidence_id: 'conf_refl_002',
        detection_id: 'det_refl_02',
        target_id: targetId,
        overall_confidence: 'CONFLICTING',
        freshness_state: 'FRESH',
        model_version: 'confidence-model@1.0',
        detector_version: '2.0.0',
        evidence_strength: 'MODERATE',
        evidence_completeness: 'HIGH',
        repeatability: 'LOW',
        context_consistency: 'LOW',
        detector_reliability: 'MODERATE',
        historical_consistency: 'UNKNOWN',
        calculated_at: new Date(Date.now() - 3600000).toISOString(),
        confidence_factors: [
          { factor_name: 'evidence_strength', factor_level: 'MODERATE', observed_value: '1 evidence ref', rationale: 'Standard observational reflection' },
          { factor_name: 'repeatability', factor_level: 'LOW', observed_value: '3/3 matches with unstable baseline', rationale: 'Degraded repeatability: baseline responses are unstable' },
          { factor_name: 'context_consistency', factor_level: 'LOW', observed_value: 'CONTEXT_CONFLICT', rationale: 'Context conflict detected: contradictory claims across context' },
          { factor_name: 'contradicting_evidence', factor_level: 'VERY_LOW', observed_value: '1 contradicting item(s)', rationale: 'Identical reflection occurs naturally in unprobed baseline markup' },
        ],
        supporting_evidence: [
          { evidence_id: 'ev_refl_1', source: 'Phase144:Reflection', observation: 'Reflection in HTML_TEXT', reason: 'Payload observed in response markup', weight: 0.7 },
        ],
        contradicting_evidence: [
          { evidence_id: 'ev_contra_1', source: 'Phase146:NEGATIVE_BASELINE', observation: 'Identical string pattern exists on clean baseline requests', contradiction_reason: 'Static template component pre-exists injected payload', weight: 1.0 },
        ],
        limitations: [
          'Material contradiction between injected probe and reference baseline',
        ],
        explanation: {
          overall_state: 'CONFLICTING',
          summary_statement: 'Conflicting signals: reflection appears identical on unprobed requests.',
        },
      },
    ];
    setConfidenceList(demo);
    setSelectedConfidence(demo[0]);
    setTimeline([
      { entry_id: 'tl_1', state: 'MODERATE', timestamp: new Date(Date.now() - 7200000).toISOString(), event: 'INITIAL_EVALUATION', delta_description: 'Initial assessment: MODERATE (1/1 observation)' },
      { entry_id: 'tl_2', state: 'HIGH', timestamp: new Date(Date.now() - 3600000).toISOString(), event: 'REPEATABILITY_CONFIRMED', delta_description: 'State transition: MODERATE -> HIGH (+ 3/3 repeat & stable baseline)' },
    ]);
  };

  useEffect(() => {
    fetchConfidenceRecords();
  }, [targetId]);

  const handleSelectConfidence = (item) => {
    setSelectedConfidence(item);
    fetchTimeline(item.detection_id);
  };

  // Run Test Calculation
  const handleRunCalculation = async (e) => {
    e.preventDefault();
    setCalcLoading(true);
    setCalcResult(null);

    const payload = {
      detection: {
        detection_id: calcForm.detection_id,
        target_id: targetId,
        detector_id: 'detector_sim_engine',
        detector_version: '1.0',
        detection_type: calcForm.detection_type,
        category: calcForm.category,
        endpoint_url: calcForm.endpoint_url,
        parameter_name: calcForm.parameter_name,
        evidence_refs: [
          {
            evidence_id: 'ev_sim_1',
            evidence_type: 'BEHAVIOR_DIFF',
            source_phase: '145',
            role: 'PRIMARY',
            summary: `${calcForm.detection_type} differential observed on ${calcForm.parameter_name}`,
            sha256: 'a1b2c3d4e5f67890123456789abcdef0123456789abcdef0123456789abcdef0',
            details: { fingerprint_type: calcForm.detection_type },
          },
          ...(calcForm.inject_contradiction ? [{
            evidence_id: 'ev_contra_sim',
            evidence_type: 'NEGATIVE_BASELINE',
            source_phase: '145',
            role: 'BASELINE',
            summary: 'Identical error pattern observed in unprobed baseline',
            sha256: 'b2c3d4e5f67890123456789abcdef0123456789abcdef0123456789abcdef01',
            details: { signature_present_in_baseline: true },
          }] : [])
        ],
        conditions_matched: ['status_code_changed', 'distinct_error_signature'],
      },
      context: {
        endpoint: { path: '/api/v1/user/lookup', http_method: 'POST' },
        parameter: { name: calcForm.parameter_name, location: 'QUERY' },
        technology: { backend: 'PostgreSQL', server: 'Nginx' },
        behavior: { stability: calcForm.baseline_stability, has_change: true },
        historical: { has_history: false },
      },
      interpretation: {
        classification: calcForm.context_classification,
        priority_signal: 'NORMAL',
        conflicts: [],
        missing_context: [],
      },
      repeatability_params: {
        attempts: Number(calcForm.attempts),
        matches: Number(calcForm.matches),
        non_matches: 0,
        baseline_stability: calcForm.baseline_stability,
      },
      detector_metrics: {
        maturity_tier: calcForm.detector_maturity,
        benchmark_score: calcForm.detector_maturity === 'MATURE' ? 0.94 : 0.75,
      },
    };

    try {
      const res = await fetch(`${API_BASE}/calculate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      if (res.ok) {
        const data = await res.json();
        setCalcResult(data);
        fetchConfidenceRecords();
      } else {
        const errData = await res.json();
        alert(`Calculation failed: ${errData.detail || 'Unknown error'}`);
      }
    } catch (err) {
      alert(`Network error: ${err.message}`);
    } finally {
      setCalcLoading(false);
    }
  };

  // State styling helper
  const getStateBadge = (state) => {
    switch (state) {
      case 'VERY_HIGH':
        return { bg: 'bg-emerald-500/20 text-emerald-400 border-emerald-500/40', icon: ShieldCheck };
      case 'HIGH':
        return { bg: 'bg-green-500/20 text-green-400 border-green-500/40', icon: CheckCircle };
      case 'MODERATE':
        return { bg: 'bg-cyan-500/20 text-cyan-400 border-cyan-500/40', icon: Activity };
      case 'LOW':
        return { bg: 'bg-yellow-500/20 text-yellow-400 border-yellow-500/40', icon: AlertTriangle };
      case 'VERY_LOW':
        return { bg: 'bg-rose-500/20 text-rose-400 border-rose-500/40', icon: XCircle };
      case 'CONFLICTING':
        return { bg: 'bg-purple-500/20 text-purple-400 border-purple-500/40', icon: AlertOctagon };
      case 'INSUFFICIENT_DATA':
        return { bg: 'bg-amber-500/20 text-amber-400 border-amber-500/40', icon: HelpCircle };
      default:
        return { bg: 'bg-slate-500/20 text-slate-400 border-slate-500/40', icon: HelpCircle };
    }
  };

  const filteredConfidence = confidenceList.filter((item) => {
    const matchSearch = item.detection_id.toLowerCase().includes(searchTerm.toLowerCase()) ||
      (item.explanation?.summary_statement || '').toLowerCase().includes(searchTerm.toLowerCase());
    const matchState = !stateFilter || item.overall_confidence === stateFilter;
    return matchSearch && matchState;
  });

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 p-6 space-y-6 overflow-y-auto">
      {/* Header */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 border-b border-slate-800 pb-5">
        <div>
          <div className="flex items-center gap-3">
            <div className="p-2.5 bg-gradient-to-tr from-cyan-600 to-emerald-500 rounded-xl shadow-lg shadow-cyan-950/50">
              <Gauge className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-bold tracking-tight text-white flex items-center gap-2">
                Detection Confidence Cockpit
                <span className="text-xs px-2.5 py-0.5 rounded-full bg-cyan-900/60 text-cyan-300 border border-cyan-700/50 font-mono">
                  Phase 148 • Gen 5 Layer 8
                </span>
              </h1>
              <p className="text-sm text-slate-400">
                Epistemic evidence strength, repeatability & context consistency evaluation.
              </p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <div className="bg-slate-900 px-3 py-1.5 rounded-lg border border-slate-800 text-xs font-mono text-slate-400">
            Tenant: <span className="text-cyan-400 font-semibold">{targetId}</span>
          </div>
          <button
            onClick={fetchConfidenceRecords}
            disabled={loading}
            className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 text-xs font-medium transition-all"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin text-cyan-400' : ''}`} />
            Refresh
          </button>
        </div>
      </div>

      {/* Epistemic Guardrail Notice */}
      <div className="bg-amber-950/20 border border-amber-800/40 rounded-xl p-3.5 flex items-start gap-3 text-xs text-amber-300">
        <Info className="w-4 h-4 text-amber-400 flex-shrink-0 mt-0.5" />
        <div>
          <span className="font-semibold text-amber-200">Epistemic Invariant:</span> Confidence measures evidence strength, repeatability, and context alignment. It is <strong>NOT</strong> severity, exploitability, or proof of a confirmed vulnerability (never <em>"90% confidence = confirmed bug"</em>).
        </div>
      </div>

      {/* Tabs */}
      <div className="flex items-center gap-2 border-b border-slate-800">
        <button
          onClick={() => setActiveTab('evaluations')}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition-all flex items-center gap-2 ${
            activeTab === 'evaluations'
              ? 'border-cyan-500 text-cyan-400 bg-cyan-950/10'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Gauge className="w-4 h-4" />
          Evaluations & Factors
        </button>
        <button
          onClick={() => setActiveTab('simulator')}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition-all flex items-center gap-2 ${
            activeTab === 'simulator'
              ? 'border-cyan-500 text-cyan-400 bg-cyan-950/10'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Play className="w-4 h-4" />
          Deterministic Confidence Simulator
        </button>
      </div>

      {activeTab === 'evaluations' ? (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Left Column: Evaluations List */}
          <div className="lg:col-span-4 space-y-4">
            {/* Filters */}
            <div className="flex flex-col gap-2">
              <div className="relative">
                <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-400" />
                <input
                  type="text"
                  placeholder="Filter detection ID or summary..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="w-full pl-9 pr-3 py-1.5 text-xs bg-slate-900 border border-slate-800 rounded-lg text-slate-200 focus:outline-none focus:border-cyan-500"
                />
              </div>

              <select
                value={stateFilter}
                onChange={(e) => setStateFilter(e.target.value)}
                className="w-full py-1.5 px-3 text-xs bg-slate-900 border border-slate-800 rounded-lg text-slate-200 focus:outline-none focus:border-cyan-500"
              >
                <option value="">All Confidence States</option>
                <option value="VERY_HIGH">VERY_HIGH</option>
                <option value="HIGH">HIGH</option>
                <option value="MODERATE">MODERATE</option>
                <option value="LOW">LOW</option>
                <option value="VERY_LOW">VERY_LOW</option>
                <option value="CONFLICTING">CONFLICTING</option>
                <option value="INSUFFICIENT_DATA">INSUFFICIENT_DATA</option>
              </select>
            </div>

            {/* List */}
            <div className="space-y-2 max-h-[640px] overflow-y-auto pr-1">
              {filteredConfidence.length === 0 ? (
                <div className="p-8 text-center text-slate-500 bg-slate-900/40 rounded-xl border border-slate-800 text-xs">
                  No confidence evaluations matching filters.
                </div>
              ) : (
                filteredConfidence.map((item) => {
                  const isSelected = selectedConfidence?.detection_id === item.detection_id;
                  const badge = getStateBadge(item.overall_confidence);
                  const Icon = badge.icon;

                  return (
                    <div
                      key={item.detection_id}
                      onClick={() => handleSelectConfidence(item)}
                      className={`p-3.5 rounded-xl border cursor-pointer transition-all ${
                        isSelected
                          ? 'bg-cyan-950/20 border-cyan-500/50 shadow-md shadow-cyan-950/30'
                          : 'bg-slate-900/60 border-slate-800/80 hover:bg-slate-900 hover:border-slate-700'
                      }`}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <Icon className="w-4 h-4 text-cyan-400" />
                          <span className="font-mono text-xs font-semibold text-slate-200">
                            {item.detection_id}
                          </span>
                        </div>
                        <span className={`text-[10px] font-bold px-2 py-0.5 rounded-md border ${badge.bg}`}>
                          {item.overall_confidence}
                        </span>
                      </div>

                      <div className="mt-2 text-xs text-slate-400 line-clamp-2">
                        {item.explanation?.summary_statement || 'Deterministic confidence evaluation.'}
                      </div>

                      <div className="mt-2.5 flex items-center justify-between text-[10px] text-slate-500 border-t border-slate-800/60 pt-2 font-mono">
                        <span>Strength: {item.evidence_strength}</span>
                        <span>Repeat: {item.repeatability}</span>
                        <span>Freshness: {item.freshness_state}</span>
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </div>

          {/* Right Column: Detailed Breakdown */}
          <div className="lg:col-span-8 space-y-5">
            {selectedConfidence ? (
              <>
                {/* Top Summary Card */}
                <div className="bg-slate-900/70 border border-slate-800 rounded-xl p-5 shadow-lg">
                  <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3 border-b border-slate-800/80 pb-4">
                    <div>
                      <div className="flex items-center gap-2.5">
                        <span className="text-lg font-bold text-white font-mono">{selectedConfidence.detection_id}</span>
                        <span className={`text-xs font-bold px-2.5 py-0.5 rounded-md border ${getStateBadge(selectedConfidence.overall_confidence).bg}`}>
                          {selectedConfidence.overall_confidence}
                        </span>
                        <span className="text-xs px-2 py-0.5 rounded bg-slate-800 text-slate-400 border border-slate-700">
                          {selectedConfidence.freshness_state}
                        </span>
                      </div>
                      <p className="text-xs text-slate-400 mt-1">
                        Model: <span className="font-mono text-cyan-400">{selectedConfidence.model_version}</span> • Detector: <span className="font-mono text-slate-300">{selectedConfidence.detector_version}</span>
                      </p>
                    </div>

                    <div className="text-right text-[11px] text-slate-400 font-mono">
                      Calculated: {new Date(selectedConfidence.calculated_at).toLocaleString()}
                    </div>
                  </div>

                  {/* Factor Grid */}
                  <div className="mt-4 grid grid-cols-2 sm:grid-cols-4 gap-3">
                    <div className="bg-slate-950/60 p-2.5 rounded-lg border border-slate-800">
                      <div className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">Evidence Strength</div>
                      <div className="text-sm font-semibold text-cyan-300 mt-0.5">{selectedConfidence.evidence_strength}</div>
                    </div>
                    <div className="bg-slate-950/60 p-2.5 rounded-lg border border-slate-800">
                      <div className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">Completeness</div>
                      <div className="text-sm font-semibold text-emerald-300 mt-0.5">{selectedConfidence.evidence_completeness}</div>
                    </div>
                    <div className="bg-slate-950/60 p-2.5 rounded-lg border border-slate-800">
                      <div className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">Repeatability</div>
                      <div className="text-sm font-semibold text-amber-300 mt-0.5">{selectedConfidence.repeatability}</div>
                    </div>
                    <div className="bg-slate-950/60 p-2.5 rounded-lg border border-slate-800">
                      <div className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">Context Consistency</div>
                      <div className="text-sm font-semibold text-purple-300 mt-0.5">{selectedConfidence.context_consistency}</div>
                    </div>
                  </div>
                </div>

                {/* Factors Breakdown Table */}
                <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-5">
                  <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
                    <Sliders className="w-4 h-4 text-cyan-400" />
                    Dimensional Factors Breakdown
                  </h3>

                  <div className="space-y-2">
                    {selectedConfidence.confidence_factors?.map((f, idx) => {
                      const badge = getStateBadge(f.factor_level);
                      return (
                        <div key={idx} className="flex flex-col sm:flex-row justify-between items-start sm:items-center p-2.5 bg-slate-950/50 border border-slate-800/80 rounded-lg text-xs gap-2">
                          <div className="space-y-0.5">
                            <span className="font-semibold text-slate-200 capitalize">
                              {f.factor_name.replace(/_/g, ' ')}
                            </span>
                            <div className="text-slate-400 text-[11px]">{f.rationale}</div>
                          </div>
                          <div className="flex items-center gap-2 flex-shrink-0">
                            <span className="text-[10px] font-mono text-slate-400 bg-slate-900 px-2 py-0.5 rounded border border-slate-800">
                              {f.observed_value}
                            </span>
                            <span className={`text-[10px] font-bold px-2 py-0.5 rounded border ${badge.bg}`}>
                              {f.factor_level}
                            </span>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>

                {/* Supporting vs Contradicting Evidence */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {/* Supporting Evidence */}
                  <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-4">
                    <h4 className="text-xs font-semibold text-emerald-400 mb-2.5 flex items-center gap-1.5">
                      <CheckCircle className="w-4 h-4" />
                      Supporting Evidence ({selectedConfidence.supporting_evidence?.length || 0})
                    </h4>
                    {selectedConfidence.supporting_evidence?.length === 0 ? (
                      <div className="text-xs text-slate-500 italic">No supporting evidence recorded.</div>
                    ) : (
                      <div className="space-y-2">
                        {selectedConfidence.supporting_evidence?.map((s, idx) => (
                          <div key={idx} className="p-2 bg-slate-950/50 rounded-lg border border-slate-800 text-xs">
                            <div className="font-mono text-[10px] text-cyan-400">{s.source}</div>
                            <div className="text-slate-200 mt-0.5">{s.observation}</div>
                            <div className="text-[11px] text-slate-400 mt-1 italic">{s.reason}</div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  {/* Contradicting Evidence */}
                  <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-4">
                    <h4 className="text-xs font-semibold text-rose-400 mb-2.5 flex items-center gap-1.5">
                      <XCircle className="w-4 h-4" />
                      Contradicting Evidence ({selectedConfidence.contradicting_evidence?.length || 0})
                    </h4>
                    {selectedConfidence.contradicting_evidence?.length === 0 ? (
                      <div className="text-xs text-slate-500 italic">No contradicting signals detected.</div>
                    ) : (
                      <div className="space-y-2">
                        {selectedConfidence.contradicting_evidence?.map((c, idx) => (
                          <div key={idx} className="p-2 bg-rose-950/20 rounded-lg border border-rose-900/40 text-xs">
                            <div className="font-mono text-[10px] text-rose-400">{c.source}</div>
                            <div className="text-rose-200 mt-0.5">{c.observation}</div>
                            <div className="text-[11px] text-rose-300 mt-1 italic">{c.contradiction_reason}</div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>

                {/* Explanation & Limitations */}
                <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-4">
                  <h4 className="text-xs font-semibold text-white mb-2 flex items-center gap-1.5">
                    <HelpCircle className="w-4 h-4 text-cyan-400" />
                    Why is Confidence {selectedConfidence.overall_confidence}?
                  </h4>
                  <p className="text-xs text-slate-300 leading-relaxed">
                    {selectedConfidence.explanation?.summary_statement || 'Deterministic evaluation based on dimensional factor aggregation.'}
                  </p>

                  {selectedConfidence.limitations?.length > 0 && (
                    <div className="mt-3 pt-3 border-t border-slate-800">
                      <span className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">Limitations:</span>
                      <ul className="mt-1 space-y-1">
                        {selectedConfidence.limitations.map((lim, idx) => (
                          <li key={idx} className="text-xs text-slate-400 flex items-center gap-1.5">
                            <span className="w-1.5 h-1.5 rounded-full bg-slate-600"></span>
                            {lim}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>

                {/* Confidence Evolution Timeline */}
                {timeline.length > 0 && (
                  <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-4">
                    <h4 className="text-xs font-semibold text-white mb-3 flex items-center gap-1.5">
                      <Clock className="w-4 h-4 text-cyan-400" />
                      Confidence Evolution Timeline
                    </h4>

                    <div className="space-y-3 pl-2 border-l-2 border-slate-800 ml-1">
                      {timeline.map((entry, idx) => (
                        <div key={idx} className="relative pl-4">
                          <div className="absolute -left-[9px] top-1 w-3 h-3 rounded-full bg-cyan-500 border-2 border-slate-950"></div>
                          <div className="flex items-center gap-2">
                            <span className="font-mono text-[10px] text-cyan-400">
                              {new Date(entry.timestamp).toLocaleTimeString()}
                            </span>
                            <span className={`text-[9px] font-bold px-1.5 py-0.2 rounded border ${getStateBadge(entry.state).bg}`}>
                              {entry.state}
                            </span>
                          </div>
                          <div className="text-xs text-slate-200 mt-0.5">{entry.delta_description}</div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </>
            ) : (
              <div className="p-12 text-center text-slate-500 bg-slate-900/40 rounded-xl border border-slate-800">
                Select an evaluation from the list to view factor breakdown.
              </div>
            )}
          </div>
        </div>
      ) : (
        /* Interactive Simulator Tab */
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-6 bg-slate-900/60 border border-slate-800 rounded-xl p-5">
            <h3 className="text-sm font-semibold text-white mb-1 flex items-center gap-2">
              <Play className="w-4 h-4 text-cyan-400" />
              Simulate Detection & Evidence Parameters
            </h3>
            <p className="text-xs text-slate-400 mb-4">
              Test how evidence strength, repeatability, and contradicting signals alter confidence.
            </p>

            <form onSubmit={handleRunCalculation} className="space-y-3 text-xs">
              <div>
                <label className="text-slate-300 font-medium">Detection ID</label>
                <input
                  type="text"
                  value={calcForm.detection_id}
                  onChange={(e) => setCalcForm({ ...calcForm, detection_id: e.target.value })}
                  className="w-full mt-1 p-2 bg-slate-950 border border-slate-800 rounded-lg text-slate-200 font-mono"
                />
              </div>

              <div>
                <label className="text-slate-300 font-medium">Detection Type</label>
                <select
                  value={calcForm.detection_type}
                  onChange={(e) => setCalcForm({ ...calcForm, detection_type: e.target.value })}
                  className="w-full mt-1 p-2 bg-slate-950 border border-slate-800 rounded-lg text-slate-200"
                >
                  <option value="SQL_ERROR_BEHAVIOR_DETECTED">SQL_ERROR_BEHAVIOR_DETECTED</option>
                  <option value="REFLECTION_DETECTED">REFLECTION_DETECTED</option>
                  <option value="STATUS_CODE_ANOMALY_DETECTED">STATUS_CODE_ANOMALY_DETECTED</option>
                  <option value="AUTH_STATE_TRANSITION_DETECTED">AUTH_STATE_TRANSITION_DETECTED</option>
                </select>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-slate-300 font-medium">Repeatability Attempts</label>
                  <input
                    type="number"
                    min="1"
                    max="10"
                    value={calcForm.attempts}
                    onChange={(e) => setCalcForm({ ...calcForm, attempts: e.target.value, matches: e.target.value })}
                    className="w-full mt-1 p-2 bg-slate-950 border border-slate-800 rounded-lg text-slate-200"
                  />
                </div>
                <div>
                  <label className="text-slate-300 font-medium">Baseline Stability</label>
                  <select
                    value={calcForm.baseline_stability}
                    onChange={(e) => setCalcForm({ ...calcForm, baseline_stability: e.target.value })}
                    className="w-full mt-1 p-2 bg-slate-950 border border-slate-800 rounded-lg text-slate-200"
                  >
                    <option value="STABLE">STABLE</option>
                    <option value="UNSTABLE">UNSTABLE (degrades confidence)</option>
                    <option value="FLAKY">FLAKY</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-slate-300 font-medium">Detector Maturity</label>
                  <select
                    value={calcForm.detector_maturity}
                    onChange={(e) => setCalcForm({ ...calcForm, detector_maturity: e.target.value })}
                    className="w-full mt-1 p-2 bg-slate-950 border border-slate-800 rounded-lg text-slate-200"
                  >
                    <option value="MATURE">MATURE (Validated benchmark)</option>
                    <option value="ESTABLISHED">ESTABLISHED</option>
                    <option value="EXPERIMENTAL">EXPERIMENTAL</option>
                  </select>
                </div>
                <div>
                  <label className="text-slate-300 font-medium">Context Classification</label>
                  <select
                    value={calcForm.context_classification}
                    onChange={(e) => setCalcForm({ ...calcForm, context_classification: e.target.value })}
                    className="w-full mt-1 p-2 bg-slate-950 border border-slate-800 rounded-lg text-slate-200"
                  >
                    <option value="CONTEXTUALLY_RELEVANT">CONTEXTUALLY_RELEVANT</option>
                    <option value="CONTEXTUALLY_IRRELEVANT">CONTEXTUALLY_IRRELEVANT (Benign)</option>
                    <option value="CONTEXT_CONFLICT">CONTEXT_CONFLICT</option>
                    <option value="INSUFFICIENT_CONTEXT">INSUFFICIENT_CONTEXT</option>
                  </select>
                </div>
              </div>

              <div className="pt-2">
                <label className="flex items-center gap-2 cursor-pointer text-slate-300">
                  <input
                    type="checkbox"
                    checked={calcForm.inject_contradiction}
                    onChange={(e) => setCalcForm({ ...calcForm, inject_contradiction: e.target.checked })}
                    className="rounded border-slate-700 text-cyan-600 focus:ring-cyan-500 bg-slate-950"
                  />
                  <span>Inject Contradicting Baseline Observation (Triggers CONFLICTING)</span>
                </label>
              </div>

              <button
                type="submit"
                disabled={calcLoading}
                className="w-full mt-3 py-2.5 px-4 bg-gradient-to-r from-cyan-600 to-emerald-600 hover:from-cyan-500 hover:to-emerald-500 text-white font-semibold rounded-lg shadow-md transition-all flex items-center justify-center gap-2"
              >
                {calcLoading ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
                Evaluate Deterministic Confidence
              </button>
            </form>
          </div>

          <div className="lg:col-span-6 bg-slate-900/60 border border-slate-800 rounded-xl p-5">
            <h3 className="text-sm font-semibold text-white mb-3">Simulation Output</h3>
            {calcResult ? (
              <div className="space-y-4">
                <div className="p-4 bg-slate-950/70 border border-slate-800 rounded-xl flex items-center justify-between">
                  <div>
                    <div className="text-xs text-slate-400">Assigned Confidence State</div>
                    <div className="text-xl font-bold font-mono text-white mt-0.5">{calcResult.overall_confidence}</div>
                  </div>
                  <span className={`text-xs font-bold px-3 py-1 rounded-md border ${getStateBadge(calcResult.overall_confidence).bg}`}>
                    {calcResult.overall_confidence}
                  </span>
                </div>

                <div className="space-y-2">
                  <div className="text-xs font-semibold text-slate-300">Factor Scores:</div>
                  <div className="grid grid-cols-2 gap-2 text-xs">
                    <div className="p-2 bg-slate-950 border border-slate-800 rounded">
                      <span className="text-slate-400">Strength:</span> <span className="font-semibold text-cyan-400">{calcResult.evidence_strength}</span>
                    </div>
                    <div className="p-2 bg-slate-950 border border-slate-800 rounded">
                      <span className="text-slate-400">Repeatability:</span> <span className="font-semibold text-emerald-400">{calcResult.repeatability}</span>
                    </div>
                    <div className="p-2 bg-slate-950 border border-slate-800 rounded">
                      <span className="text-slate-400">Context:</span> <span className="font-semibold text-purple-400">{calcResult.context_consistency}</span>
                    </div>
                    <div className="p-2 bg-slate-950 border border-slate-800 rounded">
                      <span className="text-slate-400">Detector:</span> <span className="font-semibold text-amber-400">{calcResult.detector_reliability}</span>
                    </div>
                  </div>
                </div>

                {calcResult.contradicting_evidence?.length > 0 && (
                  <div className="p-3 bg-rose-950/20 border border-rose-900/40 rounded-lg text-xs text-rose-300">
                    <span className="font-semibold">Contradiction Triggered:</span> {calcResult.contradicting_evidence[0].contradiction_reason}
                  </div>
                )}

                <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg text-xs text-slate-300">
                  <span className="font-semibold">Rationale:</span> {calcResult.explanation?.supporting_points?.[0] || 'Evaluated.'}
                </div>
              </div>
            ) : (
              <div className="p-12 text-center text-slate-500 bg-slate-950/40 rounded-xl border border-slate-800 text-xs">
                Run simulation on the left to see deterministic confidence calculation.
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
