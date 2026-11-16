import React, { useState, useEffect } from 'react';
import {
  Brain,
  Shield,
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  FileText,
  Search,
  Filter,
  CheckCircle,
  XCircle,
  Play,
  Download,
  Activity,
  RefreshCw,
  Layers,
  ArrowRight,
  GitBranch,
  Zap,
  Lock,
  Eye,
  Database,
  Target,
  Sparkles,
  HelpCircle,
  Clock
} from 'lucide-react';

export default function AssessmentIntelligenceCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview');
  const [metrics, setMetrics] = useState(null);
  const [observations, setObservations] = useState([]);
  const [mappings, setMappings] = useState([]);
  const [correlations, setCorrelations] = useState([]);
  const [hypotheses, setHypotheses] = useState([]);
  const [patterns, setPatterns] = useState([]);
  const [recommendations, setRecommendations] = useState([]);
  const [reportMarkdown, setReportMarkdown] = useState('');
  const [loading, setLoading] = useState(false);
  const [recomputing, setRecomputing] = useState(false);
  const [error, setError] = useState(null);
  const [labResults, setLabResults] = useState(null);
  const [runningLab, setRunningLab] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  const fetchAllData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [mRes, obsRes, mapRes, corrRes, rchRes, patRes, recRes] = await Promise.all([
        fetch('/api/v1/assessment-intelligence/metrics'),
        fetch('/api/v1/assessment-intelligence/observations'),
        fetch('/api/v1/assessment-intelligence/mappings'),
        fetch('/api/v1/assessment-intelligence/correlations'),
        fetch('/api/v1/assessment-intelligence/root-causes'),
        fetch('/api/v1/assessment-intelligence/patterns'),
        fetch('/api/v1/assessment-intelligence/recommendations'),
      ]);

      if (mRes.ok) setMetrics(await mRes.json());
      if (obsRes.ok) setObservations(await obsRes.json());
      if (mapRes.ok) setMappings(await mapRes.json());
      if (corrRes.ok) setCorrelations(await corrRes.json());
      if (rchRes.ok) setHypotheses(await rchRes.json());
      if (patRes.ok) setPatterns(await patRes.json());
      if (recRes.ok) setRecommendations(await recRes.json());
    } catch (err) {
      setError(err.message || 'Failed to load assessment intelligence records');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAllData();
  }, []);

  const handleRecompute = async () => {
    setRecomputing(true);
    try {
      const res = await fetch('/api/v1/assessment-intelligence/recompute', { method: 'POST' });
      if (res.ok) {
        await fetchAllData();
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setRecomputing(false);
    }
  };

  const handleLoadReport = async () => {
    try {
      const res = await fetch('/api/v1/assessment-intelligence/report?format=markdown');
      if (res.ok) {
        setReportMarkdown(await res.text());
      }
    } catch (err) {
      setError(err.message);
    }
  };

  const handleRunLab = async () => {
    setRunningLab(true);
    try {
      const res = await fetch('/api/v1/assessment-intelligence/lab/run', { method: 'POST' });
      if (res.ok) {
        setLabResults(await res.json());
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setRunningLab(false);
    }
  };

  const downloadJsonWorkbench = async () => {
    try {
      const res = await fetch('/api/v1/assessment-intelligence/workbench');
      if (res.ok) {
        const data = await res.json();
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `assessment-intelligence-workbench-${Date.now()}.json`;
        a.click();
      }
    } catch (err) {
      setError(err.message);
    }
  };

  const filteredObservations = observations.filter(o =>
    (o.sanitized_summary || '').toLowerCase().includes(searchQuery.toLowerCase()) ||
    (o.asset_id || '').toLowerCase().includes(searchQuery.toLowerCase()) ||
    (o.finding_fingerprint || '').toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 p-6 overflow-y-auto space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-800 pb-4">
        <div>
          <div className="flex items-center gap-3">
            <Brain className="w-8 h-8 text-cyan-400" />
            <div>
              <h1 className="text-2xl font-bold tracking-tight text-white flex items-center gap-2">
                Assessment Intelligence & Cross-Campaign Correlation
                <span className="text-xs px-2.5 py-0.5 rounded-full font-mono bg-cyan-950 text-cyan-400 border border-cyan-800">
                  Phase 280
                </span>
              </h1>
              <p className="text-sm text-slate-400 mt-1">
                Local-first intelligence layer synthesizing multi-campaign findings, resolving asset identities, and generating falsifiable root causes.
              </p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={downloadJsonWorkbench}
            className="flex items-center gap-2 px-3 py-2 text-xs font-medium rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition"
          >
            <Download className="w-4 h-4 text-cyan-400" />
            Workbench JSON
          </button>
          <button
            onClick={handleRecompute}
            disabled={recomputing}
            className="flex items-center gap-2 px-3.5 py-2 text-xs font-semibold rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white transition shadow-sm disabled:opacity-50"
          >
            <RefreshCw className={`w-4 h-4 ${recomputing ? 'animate-spin' : ''}`} />
            {recomputing ? 'Recomputing...' : 'Recompute Intelligence'}
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-lg bg-red-950/40 border border-red-800/80 text-red-200 flex items-center gap-3 text-sm">
          <AlertTriangle className="w-5 h-5 text-red-400 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Tabs */}
      <div className="flex border-b border-slate-800 gap-2 overflow-x-auto">
        {[
          { id: 'overview', label: 'Overview & KPIs', icon: Activity },
          { id: 'patterns', label: `Systemic Patterns (${patterns.length})`, icon: Sparkles },
          { id: 'root_causes', label: `Root Causes (${hypotheses.length})`, icon: Target },
          { id: 'recommendations', label: `Recommendations (${recommendations.length})`, icon: Zap },
          { id: 'correlations', label: `Correlations (${correlations.length})`, icon: GitBranch },
          { id: 'history', label: `Observations (${observations.length})`, icon: Database },
          { id: 'report', label: 'Audit Report (17-Sec)', icon: FileText },
          { id: 'lab', label: 'Synthetic Lab', icon: Play },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => {
                setActiveTab(tab.id);
                if (tab.id === 'report' && !reportMarkdown) handleLoadReport();
              }}
              className={`flex items-center gap-2 px-4 py-2.5 text-sm font-medium border-b-2 transition whitespace-nowrap ${
                isActive
                  ? 'border-cyan-500 text-cyan-400 bg-cyan-950/20'
                  : 'border-transparent text-slate-400 hover:text-slate-200 hover:border-slate-700'
              }`}
            >
              <Icon className="w-4 h-4" />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab 1: Overview & KPIs */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          {/* Top Metric Cards */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="p-4 rounded-xl bg-slate-900 border border-slate-800">
              <span className="text-xs font-medium text-slate-400 uppercase tracking-wider">Normalized Observations</span>
              <div className="text-2xl font-bold text-white mt-1">{metrics?.total_normalized_observations ?? 0}</div>
              <div className="text-xs text-slate-500 mt-1">Multi-campaign records</div>
            </div>

            <div className="p-4 rounded-xl bg-slate-900 border border-slate-800">
              <span className="text-xs font-medium text-slate-400 uppercase tracking-wider">Distinct Findings (Anti-Inflation)</span>
              <div className="text-2xl font-bold text-emerald-400 mt-1">{metrics?.distinct_findings_count ?? 0}</div>
              <div className="text-xs text-emerald-500/80 mt-1">
                {(metrics?.total_normalized_observations / Math.max(1, metrics?.distinct_findings_count ?? 1)).toFixed(1)}x deduplication factor
              </div>
            </div>

            <div className="p-4 rounded-xl bg-slate-900 border border-slate-800">
              <span className="text-xs font-medium text-slate-400 uppercase tracking-wider">Canonical Assets</span>
              <div className="text-2xl font-bold text-cyan-400 mt-1">{metrics?.distinct_canonical_assets ?? 0}</div>
              <div className="text-xs text-slate-500 mt-1">Isolated tenants & environments</div>
            </div>

            <div className="p-4 rounded-xl bg-slate-900 border border-slate-800">
              <span className="text-xs font-medium text-slate-400 uppercase tracking-wider">Discovered Correlations</span>
              <div className="text-2xl font-bold text-purple-400 mt-1">{metrics?.total_correlations_discovered ?? 0}</div>
              <div className="text-xs text-purple-500/80 mt-1">Evidence-backed linkages</div>
            </div>

            <div className="p-4 rounded-xl bg-slate-900 border border-slate-800">
              <span className="text-xs font-medium text-slate-400 uppercase tracking-wider">Recurring Patterns</span>
              <div className="text-2xl font-bold text-amber-400 mt-1">{metrics?.recurring_patterns_detected ?? 0}</div>
              <div className="text-xs text-slate-500 mt-1">Cross-campaign recurrence</div>
            </div>

            <div className="p-4 rounded-xl bg-slate-900 border border-slate-800">
              <span className="text-xs font-medium text-slate-400 uppercase tracking-wider">Root-Cause Hypotheses</span>
              <div className="text-2xl font-bold text-pink-400 mt-1">{metrics?.active_root_cause_hypotheses ?? 0}</div>
              <div className="text-xs text-slate-500 mt-1">Falsifiable suggestions</div>
            </div>

            <div className="p-4 rounded-xl bg-slate-900 border border-slate-800">
              <span className="text-xs font-medium text-slate-400 uppercase tracking-wider">Adaptive Actions</span>
              <div className="text-2xl font-bold text-blue-400 mt-1">{metrics?.adaptive_recommendations_count ?? 0}</div>
              <div className="text-xs text-blue-500/80 mt-1">Avg conf: {(metrics?.average_recommendation_confidence ?? 0).toFixed(2)}</div>
            </div>

            <div className="p-4 rounded-xl bg-slate-900 border border-slate-800">
              <span className="text-xs font-medium text-slate-400 uppercase tracking-wider">Stale Evidence</span>
              <div className="text-2xl font-bold text-yellow-400 mt-1">{metrics?.stale_observations_count ?? 0}</div>
              <div className="text-xs text-slate-500 mt-1">Requiring refresh</div>
            </div>
          </div>

          {/* Safety & Anti-Inflation Banner */}
          <div className="p-4 rounded-xl bg-gradient-to-r from-slate-900 to-slate-900/60 border border-slate-800 flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
            <div className="space-y-1">
              <div className="flex items-center gap-2 text-emerald-400 font-semibold text-sm">
                <ShieldCheck className="w-5 h-5 text-emerald-400" />
                <span>HZN-280-SAFE Governance Verified</span>
              </div>
              <p className="text-xs text-slate-400 max-w-2xl">
                Zero raw secrets disclosure enforced via HMAC fingerprinting (<code className="text-cyan-400 font-mono">secfp:...</code>).
                All adaptive recommendations require operator approval and enforce read-only execution constraints.
              </p>
            </div>
            <div className="text-xs px-3 py-1.5 rounded-lg bg-emerald-950/60 text-emerald-300 border border-emerald-800">
              Anti-Inflation Guarantee Active
            </div>
          </div>
        </div>
      )}

      {/* Tab 2: Systemic Patterns */}
      {activeTab === 'patterns' && (
        <div className="space-y-4">
          <div className="text-sm text-slate-400">
            Systemic weakness patterns recurring across multiple campaigns or assets without inflating finding counts.
          </div>
          {patterns.length === 0 ? (
            <div className="p-8 text-center text-slate-500 bg-slate-900/40 rounded-xl border border-slate-800">
              No systemic patterns currently detected. Recompute after ingesting more campaign observations.
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {patterns.map((pat) => (
                <div key={pat.pattern_id} className="p-5 rounded-xl bg-slate-900 border border-slate-800 space-y-3">
                  <div className="flex items-start justify-between gap-2">
                    <h3 className="font-semibold text-white text-base">{pat.title}</h3>
                    <span className="text-xs px-2 py-0.5 rounded bg-cyan-950 text-cyan-400 border border-cyan-800 whitespace-nowrap">
                      {pat.category}
                    </span>
                  </div>
                  <p className="text-xs text-slate-300">{pat.systemic_cause_description}</p>
                  <div className="p-3 rounded-lg bg-slate-950 border border-slate-800/80 text-xs text-slate-400">
                    <span className="font-semibold text-slate-200">Recommended Validation: </span>
                    {pat.recommended_validation}
                  </div>
                  <div className="flex flex-wrap items-center gap-3 pt-2 border-t border-slate-800 text-xs text-slate-400">
                    <span>Raw Scans: <strong className="text-white">{pat.raw_observations_count}</strong></span>
                    <span>Distinct Findings: <strong className="text-emerald-400">{pat.distinct_findings_count}</strong></span>
                    <span>Assets: <strong className="text-cyan-400">{pat.distinct_assets_count}</strong></span>
                    <span>Campaigns: <strong className="text-purple-400">{pat.distinct_campaigns_count}</strong></span>
                    <span>Confidence: <strong className="text-yellow-400">{pat.confidence.toFixed(2)}</strong></span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab 3: Root-Cause Hypotheses */}
      {activeTab === 'root_causes' && (
        <div className="space-y-4">
          <div className="text-sm text-slate-400">
            Falsifiable root-cause hypotheses linking disparate observations to systemic causes with explicit disproving checks.
          </div>
          {hypotheses.length === 0 ? (
            <div className="p-8 text-center text-slate-500 bg-slate-900/40 rounded-xl border border-slate-800">
              No root-cause hypotheses generated yet.
            </div>
          ) : (
            <div className="space-y-4">
              {hypotheses.map((hyp) => (
                <div key={hyp.hypothesis_id} className="p-5 rounded-xl bg-slate-900 border border-slate-800 space-y-3">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="font-semibold text-white text-base">{hyp.title}</h3>
                      <div className="text-xs text-slate-500 font-mono mt-0.5">{hyp.hypothesis_id}</div>
                    </div>
                    <span className={`text-xs px-2.5 py-0.5 rounded-full font-medium ${
                      hyp.status === 'SUPPORTED' ? 'bg-emerald-950 text-emerald-400 border border-emerald-800' :
                      hyp.status === 'CONTRADICTED' ? 'bg-red-950 text-red-400 border border-red-800' :
                      hyp.status === 'REVIEW_REQUIRED' ? 'bg-yellow-950 text-yellow-400 border border-yellow-800' :
                      'bg-cyan-950 text-cyan-400 border border-cyan-800'
                    }`}>
                      {hyp.status}
                    </span>
                  </div>
                  <p className="text-xs text-slate-300">{hyp.proposed_cause}</p>
                  <div className="p-3 rounded-lg bg-cyan-950/20 border border-cyan-800/40 text-xs text-cyan-200">
                    <span className="font-semibold text-cyan-300">Falsifiable Validation Suggestion: </span>
                    {hyp.falsifiable_validation_suggestion}
                  </div>
                  {hyp.alternative_explanations.length > 0 && (
                    <div className="text-xs text-slate-400">
                      <span className="font-semibold text-slate-300">Alternative Explanations: </span>
                      {hyp.alternative_explanations.join('; ')}
                    </div>
                  )}
                  <div className="flex items-center gap-4 text-xs text-slate-500 pt-2 border-t border-slate-800">
                    <span>Confidence: <strong className="text-slate-200">{hyp.confidence.toFixed(2)}</strong></span>
                    <span>Supporting: <strong className="text-emerald-400">{hyp.supporting_observation_ids.length}</strong></span>
                    <span>Contradicting: <strong className="text-red-400">{hyp.contradicting_observation_ids.length}</strong></span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab 4: Adaptive Research Recommendations */}
      {activeTab === 'recommendations' && (
        <div className="space-y-4">
          <div className="text-sm text-slate-400">
            Ranked, explainable next investigation steps. Strictly non-executable without operator approval.
          </div>
          {recommendations.length === 0 ? (
            <div className="p-8 text-center text-slate-500 bg-slate-900/40 rounded-xl border border-slate-800">
              No pending adaptive recommendations.
            </div>
          ) : (
            <div className="space-y-3">
              {recommendations.map((rec) => (
                <div key={rec.recommendation_id} className="p-4 rounded-xl bg-slate-900 border border-slate-800 flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
                  <div className="space-y-1.5 max-w-3xl">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-semibold px-2 py-0.5 rounded bg-blue-950 text-blue-400 border border-blue-800">
                        {rec.category}
                      </span>
                      <span className="text-xs font-mono text-slate-400">Target: {rec.target_asset_ref}</span>
                    </div>
                    <p className="text-xs text-slate-200">{rec.rationale}</p>
                    <div className="flex flex-wrap items-center gap-2 text-xs text-slate-400">
                      <span>Gain: <strong className="text-emerald-400">{rec.expected_information_gain.toFixed(2)}</strong></span>
                      <span>Cost: <strong className="text-yellow-400">{rec.estimated_resource_cost}</strong></span>
                      <span>Score: <strong className="text-cyan-400">{rec.priority_score.toFixed(3)}</strong></span>
                      <span>Constraints: <code className="text-slate-300 font-mono">{rec.safety_constraints.join(', ')}</code></span>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs px-2.5 py-1 rounded bg-amber-950/80 text-amber-300 border border-amber-800 font-medium">
                      Approval Required
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab 5: Correlations Graph */}
      {activeTab === 'correlations' && (
        <div className="space-y-4">
          <div className="text-sm text-slate-400">
            Evidence-backed relationships discovered across cross-campaign observations.
          </div>
          <div className="overflow-x-auto rounded-xl border border-slate-800">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="bg-slate-900 text-slate-400 uppercase tracking-wider font-semibold">
                <tr>
                  <th className="p-3">Relationship ID</th>
                  <th className="p-3">Type</th>
                  <th className="p-3">Source Observation</th>
                  <th className="p-3">Target Observation</th>
                  <th className="p-3">Rule ID</th>
                  <th className="p-3">Confidence</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800 bg-slate-950">
                {correlations.map((r) => (
                  <tr key={r.relationship_id} className="hover:bg-slate-900/60">
                    <td className="p-3 font-mono text-cyan-400">{r.relationship_id}</td>
                    <td className="p-3 font-semibold text-slate-200">{r.relationship_type}</td>
                    <td className="p-3 font-mono text-slate-400">{r.source_ref}</td>
                    <td className="p-3 font-mono text-slate-400">{r.target_ref}</td>
                    <td className="p-3 font-mono text-slate-500">{r.rule_id}</td>
                    <td className="p-3 font-mono text-emerald-400">{r.confidence.toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab 6: Historical Observations */}
      {activeTab === 'history' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between gap-4">
            <div className="relative flex-1 max-w-md">
              <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-500" />
              <input
                type="text"
                placeholder="Search by summary, asset, fingerprint..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full pl-9 pr-4 py-2 bg-slate-900 border border-slate-800 rounded-lg text-xs text-white placeholder-slate-500 focus:outline-none focus:border-cyan-500"
              />
            </div>
            <div className="text-xs text-slate-400">
              Showing {filteredObservations.length} of {observations.length} observations
            </div>
          </div>

          <div className="overflow-x-auto rounded-xl border border-slate-800">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="bg-slate-900 text-slate-400 uppercase tracking-wider font-semibold">
                <tr>
                  <th className="p-3">Observation ID</th>
                  <th className="p-3">Campaign</th>
                  <th className="p-3">Asset</th>
                  <th className="p-3">Type</th>
                  <th className="p-3">Status</th>
                  <th className="p-3">Summary</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800 bg-slate-950">
                {filteredObservations.map((o) => (
                  <tr key={o.observation_id} className="hover:bg-slate-900/60">
                    <td className="p-3 font-mono text-cyan-400">{o.observation_id}</td>
                    <td className="p-3 font-mono text-purple-400">{o.campaign_id}</td>
                    <td className="p-3 font-mono text-slate-400 max-w-xs truncate">{o.asset_id}</td>
                    <td className="p-3 font-medium text-slate-200">{o.observation_type}</td>
                    <td className="p-3">
                      <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                        {o.status}
                      </span>
                    </td>
                    <td className="p-3 text-slate-300 max-w-sm truncate">{o.sanitized_summary}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab 7: 17-Section Audit Report */}
      {activeTab === 'report' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <span className="text-sm text-slate-400">17-Section Assessment Intelligence Markdown Audit Report</span>
            <button
              onClick={() => {
                const blob = new Blob([reportMarkdown], { type: 'text/markdown' });
                const url = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `assessment-intelligence-report-${Date.now()}.md`;
                a.click();
              }}
              className="flex items-center gap-2 px-3 py-1.5 text-xs font-medium rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition"
            >
              <Download className="w-4 h-4 text-cyan-400" />
              Download Markdown
            </button>
          </div>
          <div className="p-6 rounded-xl bg-slate-900 border border-slate-800 font-mono text-xs text-slate-300 whitespace-pre-wrap overflow-x-auto max-h-[600px]">
            {reportMarkdown || 'Loading report...'}
          </div>
        </div>
      )}

      {/* Tab 8: Synthetic Verification Lab */}
      {activeTab === 'lab' && (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="font-semibold text-white">Synthetic Verification Lab</h3>
              <p className="text-xs text-slate-400 mt-0.5">
                Deterministic offline testbed asserting 10 core capability scenarios.
              </p>
            </div>
            <button
              onClick={handleRunLab}
              disabled={runningLab}
              className="flex items-center gap-2 px-4 py-2 text-xs font-semibold rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white transition disabled:opacity-50"
            >
              <Play className="w-4 h-4" />
              {runningLab ? 'Running 10 Scenarios...' : 'Run Lab Scenarios'}
            </button>
          </div>

          {labResults && (
            <div className="space-y-4">
              <div className="p-4 rounded-xl bg-slate-900 border border-slate-800 flex items-center justify-between">
                <div>
                  <span className="text-xs text-slate-400 uppercase">Lab Result</span>
                  <div className={`text-xl font-bold mt-1 ${labResults.success ? 'text-emerald-400' : 'text-red-400'}`}>
                    {labResults.passed_scenarios} / {labResults.total_scenarios} PASS
                  </div>
                </div>
                <div className="text-xs text-slate-400">
                  {labResults.success ? '10/10 Invariants Verified' : 'Failures Detected'}
                </div>
              </div>

              <div className="overflow-x-auto rounded-xl border border-slate-800">
                <table className="w-full text-left text-xs text-slate-300">
                  <thead className="bg-slate-900 text-slate-400 font-semibold">
                    <tr>
                      <th className="p-3">Scenario ID</th>
                      <th className="p-3">Status</th>
                      <th className="p-3">Duration (ms)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800 bg-slate-950">
                    {labResults.scenario_results.map((s) => (
                      <tr key={s.scenario_id}>
                        <td className="p-3 font-mono text-slate-200">{s.scenario_id}</td>
                        <td className="p-3">
                          <span className={`px-2 py-0.5 rounded font-semibold ${
                            s.status === 'PASS' ? 'bg-emerald-950 text-emerald-400' : 'bg-red-950 text-red-400'
                          }`}>
                            {s.status}
                          </span>
                        </td>
                        <td className="p-3 font-mono text-slate-400">{s.duration_ms}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
