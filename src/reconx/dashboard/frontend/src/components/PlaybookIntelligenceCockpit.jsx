/**
 * PlaybookIntelligenceCockpit Component for Horizon Stage 385:
 * Playbook Intelligence, Effectiveness Analytics & Continuous Research Quality Monitoring.
 *
 * Stage Identifier: HZN-385-PLAYBOOK-INTELLIGENCE
 * Safety Invariant: HZN-385-NO-IMPLICIT-EXECUTION-ANALYTICS
 * Strict Sandbox: max_offline_requests_budget = 0
 */

import React, { useState, useEffect } from 'react';
import {
  fetchStage385Status,
  fetchPlaybookSummary,
  comparePlaybookVersions,
  fetchDependencyHealth,
  fetchRegressions,
  fetchRecommendations,
  generateRecommendations,
  reviewRecommendation
} from '../api/playbookIntelligence';

export default function PlaybookIntelligenceCockpit({ activePlaybookId = 'PBK-DNS-STANDARD' }) {
  const [selectedPlaybookId, setSelectedPlaybookId] = useState(activePlaybookId);
  const [activeTab, setActiveTab] = useState('metrics'); // 'metrics', 'compare', 'dependencies', 'recommendations'
  const [statusDiag, setStatusDiag] = useState(null);
  const [summary, setSummary] = useState(null);
  const [comparison, setComparison] = useState(null);
  const [dependencies, setDependencies] = useState([]);
  const [regressions, setRegressions] = useState([]);
  const [recommendations, setRecommendations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState('');

  // Comparison form states
  const [baseVersion, setBaseVersion] = useState('1.0.0');
  const [compareVersion, setCompareVersion] = useState('1.1.0');

  useEffect(() => {
    loadData();
  }, [selectedPlaybookId]);

  async function loadData() {
    setLoading(true);
    try {
      const diag = await fetchStage385Status();
      setStatusDiag(diag);

      const sum = await fetchPlaybookSummary(selectedPlaybookId);
      setSummary(sum);

      const deps = await fetchDependencyHealth(selectedPlaybookId);
      setDependencies(deps.dependencies || []);

      const regs = await fetchRegressions(selectedPlaybookId);
      setRegressions(regs);

      const recs = await fetchRecommendations(selectedPlaybookId);
      setRecommendations(recs);
    } catch (err) {
      console.error('Failed to load playbook intelligence data', err);
    } finally {
      setLoading(false);
    }
  }

  async function handleCompare(e) {
    e.preventDefault();
    try {
      const res = await comparePlaybookVersions(selectedPlaybookId, baseVersion, compareVersion);
      setComparison(res);
      setMsg(`Compared v${baseVersion} against v${compareVersion}: ${res.verdict}`);
    } catch (err) {
      setMsg(`Comparison failed: ${err.message}`);
    }
  }

  async function handleGenerateRecs() {
    try {
      const newRecs = await generateRecommendations(selectedPlaybookId);
      setRecommendations(newRecs);
      setMsg(`Synthesized ${newRecs.length} recommendation(s).`);
    } catch (err) {
      setMsg(`Generation failed: ${err.message}`);
    }
  }

  async function handleReview(recId, decision) {
    try {
      await reviewRecommendation(recId, decision);
      setMsg(`Recommendation ${recId} marked ${decision}.`);
      const recs = await fetchRecommendations(selectedPlaybookId);
      setRecommendations(recs);
    } catch (err) {
      setMsg(`Review failed: ${err.message}`);
    }
  }

  return (
    <div className="space-y-6">
      {/* Top Banner & Safety Invariant Badge */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-lg flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-3">
            <h2 className="text-xl font-bold text-slate-100 flex items-center gap-2">
              <span className="text-cyan-400">📊</span> Playbook Intelligence & Effectiveness Analytics
            </h2>
            <span className="px-2 py-0.5 text-xs font-semibold rounded bg-cyan-950 text-cyan-400 border border-cyan-800">
              Stage 385
            </span>
          </div>
          <p className="text-sm text-slate-400 mt-1">
            Empirical research effectiveness, multi-dimensional metrics, version comparison, and dependency health.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <div className="px-3 py-1.5 rounded-lg bg-emerald-950/80 border border-emerald-700/60 text-emerald-400 text-xs font-mono">
            max_offline_requests_budget = 0
          </div>
          <button
            onClick={loadData}
            className="px-3 py-1.5 text-xs font-medium text-slate-300 hover:text-white bg-slate-800 hover:bg-slate-700 border border-slate-700 rounded-lg transition"
          >
            Refresh
          </button>
        </div>
      </div>

      {msg && (
        <div className="p-3 text-xs rounded-lg bg-cyan-950/60 border border-cyan-800 text-cyan-300 flex justify-between items-center">
          <span>{msg}</span>
          <button onClick={() => setMsg('')} className="text-cyan-400 hover:text-white">✕</button>
        </div>
      )}

      {/* Overview Metric Cards */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
        <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-3">
          <span className="text-xs text-slate-400">Eligible Samples</span>
          <div className="text-xl font-bold text-slate-100 mt-1">
            {summary ? summary.eligible_evaluations_count : 0}
            <span className="text-xs text-slate-500 font-normal"> / {summary ? summary.total_evaluations_count : 0}</span>
          </div>
        </div>
        <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-3">
          <span className="text-xs text-slate-400">Verified Completion</span>
          <div className="text-xl font-bold text-emerald-400 mt-1">
            {summary ? `${(summary.reliability.verified_completion_rate * 100).toFixed(0)}%` : '0%'}
          </div>
        </div>
        <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-3">
          <span className="text-xs text-slate-400">Evidence Quality</span>
          <div className="text-xl font-bold text-cyan-400 mt-1">
            {summary ? `${(summary.evidence_quality.completeness_score * 100).toFixed(0)}%` : '0%'}
          </div>
        </div>
        <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-3">
          <span className="text-xs text-slate-400">Dependency Health</span>
          <div className={`text-xl font-bold mt-1 ${
            summary && summary.dependency_health === 'HEALTHY' ? 'text-emerald-400' : 'text-amber-400'
          }`}>
            {summary ? summary.dependency_health : 'UNKNOWN'}
          </div>
        </div>
        <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-3">
          <span className="text-xs text-slate-400">Recommendations</span>
          <div className="text-xl font-bold text-purple-400 mt-1">
            {recommendations.length}
          </div>
        </div>
      </div>

      {/* Tab Navigation */}
      <div className="flex border-b border-slate-800 text-sm">
        <button
          onClick={() => setActiveTab('metrics')}
          className={`px-4 py-2 font-medium transition border-b-2 ${
            activeTab === 'metrics'
              ? 'border-cyan-500 text-cyan-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          6-Dimensional Metrics
        </button>
        <button
          onClick={() => setActiveTab('compare')}
          className={`px-4 py-2 font-medium transition border-b-2 ${
            activeTab === 'compare'
              ? 'border-cyan-500 text-cyan-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          Version Comparison
        </button>
        <button
          onClick={() => setActiveTab('dependencies')}
          className={`px-4 py-2 font-medium transition border-b-2 ${
            activeTab === 'dependencies'
              ? 'border-cyan-500 text-cyan-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          Dependency Health
        </button>
        <button
          onClick={() => setActiveTab('recommendations')}
          className={`px-4 py-2 font-medium transition border-b-2 ${
            activeTab === 'recommendations'
              ? 'border-cyan-500 text-cyan-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          Recommendations ({recommendations.length})
        </button>
      </div>

      {/* Tab 1: 6-Dimensional Metrics */}
      {activeTab === 'metrics' && summary && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {/* Dimension 1: Reliability */}
          <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4 space-y-3">
            <h3 className="font-semibold text-sm text-slate-200 flex items-center gap-2">
              <span className="text-emerald-400">⚡</span> Reliability
            </h3>
            <div className="space-y-2 text-xs">
              <div className="flex justify-between text-slate-300">
                <span>Verified Completion Rate:</span>
                <span className="font-bold text-emerald-400">{(summary.reliability.verified_completion_rate * 100).toFixed(1)}%</span>
              </div>
              <div className="w-full bg-slate-800 rounded-full h-1.5">
                <div className="bg-emerald-500 h-1.5 rounded-full" style={{ width: `${summary.reliability.verified_completion_rate * 100}%` }}></div>
              </div>
              <div className="flex justify-between text-slate-400">
                <span>Failure Rate:</span>
                <span>{(summary.reliability.failure_rate * 100).toFixed(1)}%</span>
              </div>
              <div className="flex justify-between text-slate-400">
                <span>Validation Failure Rate:</span>
                <span>{(summary.reliability.validation_failure_rate * 100).toFixed(1)}%</span>
              </div>
            </div>
          </div>

          {/* Dimension 2: Evidence Quality */}
          <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4 space-y-3">
            <h3 className="font-semibold text-sm text-slate-200 flex items-center gap-2">
              <span className="text-cyan-400">🛡️</span> Evidence Quality
            </h3>
            <div className="space-y-2 text-xs">
              <div className="flex justify-between text-slate-300">
                <span>Completeness Score:</span>
                <span className="font-bold text-cyan-400">{(summary.evidence_quality.completeness_score * 100).toFixed(1)}%</span>
              </div>
              <div className="w-full bg-slate-800 rounded-full h-1.5">
                <div className="bg-cyan-500 h-1.5 rounded-full" style={{ width: `${summary.evidence_quality.completeness_score * 100}%` }}></div>
              </div>
              <div className="flex justify-between text-slate-400">
                <span>Missing Evidence Rate:</span>
                <span>{(summary.evidence_quality.missing_evidence_rate * 100).toFixed(1)}%</span>
              </div>
              <div className="flex justify-between text-slate-400">
                <span>Provenance Integrity:</span>
                <span>{(summary.evidence_quality.provenance_integrity_score * 100).toFixed(1)}%</span>
              </div>
            </div>
          </div>

          {/* Dimension 3: Finding Quality */}
          <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4 space-y-3">
            <h3 className="font-semibold text-sm text-slate-200 flex items-center gap-2">
              <span className="text-amber-400">🎯</span> Finding Quality
            </h3>
            <div className="space-y-2 text-xs">
              <div className="flex justify-between text-slate-300">
                <span>Duplicate Finding Rate:</span>
                <span className="font-bold text-amber-400">{(summary.finding_quality.duplicate_finding_rate * 100).toFixed(1)}%</span>
              </div>
              <div className="flex justify-between text-slate-400">
                <span>Evidence-Backed Ratio:</span>
                <span>{(summary.finding_quality.evidence_backed_ratio * 100).toFixed(1)}%</span>
              </div>
              <div className="flex justify-between text-slate-400">
                <span>Severity-Weighted Score:</span>
                <span className="font-mono">{summary.finding_quality.severity_weighted_score.toFixed(1)}</span>
              </div>
            </div>
          </div>

          {/* Dimension 4: Efficiency */}
          <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4 space-y-3">
            <h3 className="font-semibold text-sm text-slate-200 flex items-center gap-2">
              <span className="text-purple-400">⏱️</span> Efficiency & Overhead
            </h3>
            <div className="space-y-2 text-xs">
              <div className="flex justify-between text-slate-300">
                <span>Avg Duration:</span>
                <span className="font-mono font-bold text-purple-400">{summary.efficiency.avg_duration_seconds.toFixed(2)}s</span>
              </div>
              <div className="flex justify-between text-slate-400">
                <span>Requests Consumed:</span>
                <span className="font-mono">{summary.efficiency.requests_consumed}</span>
              </div>
              <div className="flex justify-between text-slate-400">
                <span>Human Intervention Frequency:</span>
                <span>{(summary.efficiency.human_intervention_frequency * 100).toFixed(1)}%</span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tab 2: Version Comparison */}
      {activeTab === 'compare' && (
        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-5 space-y-4">
          <form onSubmit={handleCompare} className="flex flex-wrap items-center gap-3">
            <label className="text-xs text-slate-400">Base Version:</label>
            <input
              type="text"
              value={baseVersion}
              onChange={(e) => setBaseVersion(e.target.value)}
              className="bg-slate-800 border border-slate-700 text-xs text-slate-200 rounded px-2.5 py-1.5 w-24"
            />
            <label className="text-xs text-slate-400">Compare Version:</label>
            <input
              type="text"
              value={compareVersion}
              onChange={(e) => setCompareVersion(e.target.value)}
              className="bg-slate-800 border border-slate-700 text-xs text-slate-200 rounded px-2.5 py-1.5 w-24"
            />
            <button
              type="submit"
              className="px-3 py-1.5 bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-medium rounded-lg transition"
            >
              Compare Versions
            </button>
          </form>

          {comparison && (
            <div className="mt-4 border-t border-slate-800 pt-4 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-300">
                  Differential: v{comparison.base_version} → v{comparison.compare_version}
                </span>
                <span className={`px-2 py-0.5 text-xs font-bold rounded ${
                  comparison.verdict === 'IMPROVEMENT_OBSERVED' ? 'bg-emerald-950 text-emerald-400 border border-emerald-800' :
                  comparison.verdict === 'REGRESSION_OBSERVED' ? 'bg-red-950 text-red-400 border border-red-800' :
                  'bg-slate-800 text-slate-300 border border-slate-700'
                }`}>
                  {comparison.verdict}
                </span>
              </div>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
                <div className="p-2.5 rounded bg-slate-800/60">
                  <div className="text-slate-400">Verified Completion</div>
                  <div className={`font-bold mt-1 ${comparison.verified_completion_delta >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                    {comparison.verified_completion_delta > 0 ? '+' : ''}{(comparison.verified_completion_delta * 100).toFixed(1)}%
                  </div>
                </div>
                <div className="p-2.5 rounded bg-slate-800/60">
                  <div className="text-slate-400">Evidence Quality</div>
                  <div className={`font-bold mt-1 ${comparison.evidence_quality_delta >= 0 ? 'text-cyan-400' : 'text-red-400'}`}>
                    {comparison.evidence_quality_delta > 0 ? '+' : ''}{(comparison.evidence_quality_delta * 100).toFixed(1)}%
                  </div>
                </div>
                <div className="p-2.5 rounded bg-slate-800/60">
                  <div className="text-slate-400">Duplicate Findings</div>
                  <div className={`font-bold mt-1 ${comparison.duplicate_finding_rate_delta <= 0 ? 'text-emerald-400' : 'text-amber-400'}`}>
                    {comparison.duplicate_finding_rate_delta > 0 ? '+' : ''}{(comparison.duplicate_finding_rate_delta * 100).toFixed(1)}%
                  </div>
                </div>
                <div className="p-2.5 rounded bg-slate-800/60">
                  <div className="text-slate-400">Duration Delta</div>
                  <div className="font-bold text-slate-200 mt-1">
                    {comparison.avg_duration_seconds_delta > 0 ? '+' : ''}{comparison.avg_duration_seconds_delta.toFixed(2)}s
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Tab 3: Dependency Health */}
      {activeTab === 'dependencies' && (
        <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4 space-y-3">
          <h3 className="font-semibold text-sm text-slate-200">Required Capability Dependencies</h3>
          {dependencies.length === 0 ? (
            <p className="text-xs text-slate-500">No external capability dependencies detected.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs text-slate-300">
                <thead className="text-slate-500 uppercase bg-slate-800/40">
                  <tr>
                    <th className="p-2">Capability ID</th>
                    <th className="p-2">Health Status</th>
                    <th className="p-2">Contract Version</th>
                    <th className="p-2">Details</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {dependencies.map((d, i) => (
                    <tr key={i}>
                      <td className="p-2 font-mono text-cyan-400">{d.capability_id}</td>
                      <td className="p-2">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                          d.status === 'HEALTHY' ? 'bg-emerald-950 text-emerald-400' : 'bg-amber-950 text-amber-400'
                        }`}>
                          {d.status}
                        </span>
                      </td>
                      <td className="p-2 font-mono">{d.contract_version || 'N/A'}</td>
                      <td className="p-2 text-slate-400">{d.details}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* Tab 4: Recommendations */}
      {activeTab === 'recommendations' && (
        <div className="space-y-3">
          <div className="flex justify-between items-center">
            <h3 className="font-semibold text-sm text-slate-200">Evidence-Backed Improvement Recommendations</h3>
            <button
              onClick={handleGenerateRecs}
              className="px-3 py-1 bg-purple-600 hover:bg-purple-500 text-white text-xs font-medium rounded-lg transition"
            >
              + Synthesize Recommendations
            </button>
          </div>

          {recommendations.length === 0 ? (
            <div className="p-6 text-center text-xs text-slate-500 bg-slate-900/40 rounded-xl border border-slate-800">
              No recommendations currently active for this playbook.
            </div>
          ) : (
            recommendations.map((r) => (
              <div key={r.recommendation_id} className="bg-slate-900/90 border border-slate-800 rounded-xl p-4 space-y-2">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-bold text-purple-400">{r.category}</span>
                    <h4 className="text-sm font-semibold text-slate-100">{r.title}</h4>
                  </div>
                  <span className="px-2 py-0.5 text-[10px] font-bold rounded bg-slate-800 text-slate-300">
                    Status: {r.status}
                  </span>
                </div>
                <p className="text-xs text-slate-300">{r.reasoning_summary}</p>
                <div className="p-2.5 rounded bg-slate-800/40 text-xs text-slate-400 flex justify-between items-center">
                  <span><strong className="text-slate-300">Action:</strong> {r.suggested_human_action}</span>
                  {r.status === 'NEW' && (
                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => handleReview(r.recommendation_id, 'ACCEPT')}
                        className="px-2 py-1 bg-emerald-700 hover:bg-emerald-600 text-white text-[10px] rounded"
                      >
                        Accept
                      </button>
                      <button
                        onClick={() => handleReview(r.recommendation_id, 'DEFER')}
                        className="px-2 py-1 bg-amber-700 hover:bg-amber-600 text-white text-[10px] rounded"
                      >
                        Defer
                      </button>
                      <button
                        onClick={() => handleReview(r.recommendation_id, 'REJECT')}
                        className="px-2 py-1 bg-red-800 hover:bg-red-700 text-white text-[10px] rounded"
                      >
                        Reject
                      </button>
                    </div>
                  )}
                </div>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
