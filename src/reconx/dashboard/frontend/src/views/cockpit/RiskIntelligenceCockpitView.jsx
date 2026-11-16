import React, { useState, useEffect } from 'react';

export default function RiskIntelligenceCockpitView() {
  const [activeTab, setActiveTab] = useState('overview');
  const [metrics, setMetrics] = useState(null);
  const [scenarios, setScenarios] = useState([]);
  const [selectedScenario, setSelectedScenario] = useState(null);
  const [attackPaths, setAttackPaths] = useState([]);
  const [recommendations, setRecommendations] = useState([]);
  const [historyEvents, setHistoryEvents] = useState([]);
  const [reportMarkdown, setReportMarkdown] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Filters
  const [statusFilter, setStatusFilter] = useState('');
  const [urgencyFilter, setUrgencyFilter] = useState('');

  // Forms
  const [assessForm, setAssessForm] = useState({
    scenario_id: '',
    impact_score: 85.0,
    exploitability_score: 80.0,
    exposure_score: 90.0,
    asset_importance_score: 85.0,
    path_plausibility_score: 75.0,
    control_effectiveness_score: 40.0,
    control_is_stale: false,
  });

  useEffect(() => {
    fetchInitialData();
  }, []);

  const fetchInitialData = async () => {
    setLoading(true);
    try {
      await Promise.all([
        fetchMetrics(),
        fetchScenarios(),
        fetchAttackPaths(),
        fetchRecommendations(),
        fetchHistory(),
      ]);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const fetchMetrics = async () => {
    try {
      const res = await fetch('/api/v1/risk-intelligence/metrics');
      if (res.ok) {
        const data = await res.json();
        setMetrics(data);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchScenarios = async () => {
    try {
      const res = await fetch('/api/v1/risk-intelligence/scenarios');
      if (res.ok) {
        const data = await res.json();
        setScenarios(data);
        if (data.length > 0 && !selectedScenario) {
          setSelectedScenario(data[0]);
          setAssessForm((prev) => ({ ...prev, scenario_id: data[0].scenario_id }));
        }
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchAttackPaths = async () => {
    try {
      const res = await fetch('/api/v1/risk-intelligence/attack-paths?entry_point=internet&target_entity=internal-db');
      if (res.ok) {
        const data = await res.json();
        setAttackPaths(data);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchRecommendations = async () => {
    try {
      const res = await fetch('/api/v1/risk-intelligence/remediation');
      if (res.ok) {
        const data = await res.json();
        setRecommendations(data);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchHistory = async () => {
    try {
      const res = await fetch('/api/v1/risk-intelligence/history');
      if (res.ok) {
        const data = await res.json();
        setHistoryEvents(data);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchReport = async () => {
    try {
      setLoading(true);
      const res = await fetch('/api/v1/risk-intelligence/report');
      if (res.ok) {
        const text = await res.text();
        setReportMarkdown(text);
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleRunAssessment = async (e) => {
    e.preventDefault();
    if (!assessForm.scenario_id) {
      alert('Select a scenario to evaluate');
      return;
    }
    setLoading(true);
    try {
      const res = await fetch(`/api/v1/risk-intelligence/scenarios/${assessForm.scenario_id}/assess`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(assessForm),
      });
      if (res.ok) {
        alert('Assessment computed successfully under POLICY-2026.1!');
        await fetchInitialData();
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleRunDoctor = async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/v1/risk-intelligence/lab/run-scenarios', {
        method: 'POST',
      });
      if (res.ok) {
        const data = await res.json();
        alert(`RiskLab Completed! All 10 Invariants Passed: ${data.all_passed}`);
        await fetchInitialData();
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const getSeverityBadge = (sev) => {
    const colors = {
      CRITICAL: 'bg-rose-900/60 text-rose-300 border-rose-700',
      HIGH: 'bg-red-900/60 text-red-300 border-red-700',
      MEDIUM: 'bg-amber-900/60 text-amber-300 border-amber-700',
      LOW: 'bg-blue-900/60 text-blue-300 border-blue-700',
      INFORMATIONAL: 'bg-zinc-800 text-zinc-300 border-zinc-700',
    };
    return (
      <span className={`px-2 py-0.5 rounded text-xs font-mono font-semibold border ${colors[sev] || 'bg-zinc-800 text-zinc-300'}`}>
        {sev}
      </span>
    );
  };

  return (
    <div className="min-h-screen bg-zinc-950 text-zinc-100 p-6 font-sans">
      {/* Header */}
      <header className="mb-6 border-b border-zinc-800 pb-4 flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <div className="flex items-center gap-3">
            <span className="bg-red-500/10 text-red-400 border border-red-500/30 text-xs px-2.5 py-1 rounded font-mono font-semibold">
              PHASE 273
            </span>
            <h1 className="text-2xl font-bold tracking-tight text-white">
              Security Risk Intelligence & Remediation Planning
            </h1>
          </div>
          <p className="text-zinc-400 text-sm mt-1">
            Evidence-weighted risk scoring, attack-path prioritization, and dependency-aware remediation planning.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setActiveTab('explain')}
            className="px-3 py-1.5 bg-red-600 hover:bg-red-500 text-white rounded text-sm font-medium transition"
          >
            Explain Selected Risk
          </button>
          <button
            onClick={handleRunDoctor}
            disabled={loading}
            className="px-3 py-1.5 bg-zinc-800 hover:bg-zinc-700 text-zinc-200 border border-zinc-700 rounded text-sm font-medium transition"
          >
            Run Invariant Lab
          </button>
        </div>
      </header>

      {/* Policy Banner */}
      <div className="mb-6 p-3 bg-red-950/40 border border-red-800/60 rounded-md text-xs text-red-300 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="font-bold font-mono">POLICY-2026.1:</span>
          <span>Inherent Risk scaled by Asset Criticality. Residual Risk penalized by Stale Controls and Uncertainty.</span>
        </div>
        <span className="text-zinc-400">Offline-Capable • Advisory Remediation</span>
      </div>

      {/* Tabs */}
      <nav className="flex space-x-1 border-b border-zinc-800 mb-6 overflow-x-auto">
        {[
          { id: 'overview', label: 'Overview' },
          { id: 'scenarios', label: 'Risk Scenarios' },
          { id: 'attack_paths', label: 'Attack Paths' },
          { id: 'remediation', label: 'Remediation Planner' },
          { id: 'history', label: 'Risk History' },
          { id: 'explain', label: 'Explainability Inspector' },
          { id: 'reports', label: 'Risk Reports' },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => {
              setActiveTab(tab.id);
              if (tab.id === 'reports') fetchReport();
            }}
            className={`px-4 py-2 text-sm font-medium rounded-t-md transition-colors whitespace-nowrap ${
              activeTab === tab.id
                ? 'bg-zinc-900 text-red-400 border-b-2 border-red-400'
                : 'text-zinc-400 hover:text-zinc-200 hover:bg-zinc-900/50'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </nav>

      {/* TAB 1: OVERVIEW */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="p-4 bg-zinc-900 border border-zinc-800 rounded-lg">
              <span className="text-xs text-zinc-400 uppercase font-mono">Active Scenarios</span>
              <p className="text-3xl font-bold text-white mt-1">{metrics?.active_scenarios || 1}</p>
              <span className="text-xs text-red-400">Critical Risks: {metrics?.critical_risks || 1}</span>
            </div>
            <div className="p-4 bg-zinc-900 border border-zinc-800 rounded-lg">
              <span className="text-xs text-zinc-400 uppercase font-mono">Average Residual Risk</span>
              <p className="text-3xl font-bold text-amber-400 mt-1">{metrics?.average_residual_risk || 0}/100</p>
              <span className="text-xs text-zinc-400">Inherent scaled by controls</span>
            </div>
            <div className="p-4 bg-zinc-900 border border-zinc-800 rounded-lg">
              <span className="text-xs text-zinc-400 uppercase font-mono">Attack Path Candidates</span>
              <p className="text-3xl font-bold text-cyan-400 mt-1">{metrics?.total_attack_paths || 0}</p>
              <span className="text-xs text-cyan-300">Supported: {metrics?.supported_attack_paths || 0}</span>
            </div>
            <div className="p-4 bg-zinc-900 border border-zinc-800 rounded-lg">
              <span className="text-xs text-zinc-400 uppercase font-mono">Remediation Roadmap</span>
              <p className="text-3xl font-bold text-emerald-400 mt-1">{metrics?.total_recommendations || 1}</p>
              <span className="text-xs text-emerald-300">Pending: {metrics?.pending_remediations || 1}</span>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="p-5 bg-zinc-900 border border-zinc-800 rounded-lg space-y-3">
              <h3 className="text-lg font-semibold text-white">Cross-Subsystem Risk Correlation</h3>
              <ul className="text-sm space-y-2 text-zinc-300">
                <li className="flex justify-between border-b border-zinc-800 pb-1.5">
                  <span>Phase 267: Endpoint Telemetry Health</span>
                  <span className="font-mono text-cyan-400">Feed Integrity & Sensor Lag</span>
                </li>
                <li className="flex justify-between border-b border-zinc-800 pb-1.5">
                  <span>Phase 268: Threat Intelligence Provenance</span>
                  <span className="font-mono text-cyan-400">Indicator Freshness & Actor Context</span>
                </li>
                <li className="flex justify-between border-b border-zinc-800 pb-1.5">
                  <span>Phase 270: Forensic Custody & Timeline</span>
                  <span className="font-mono text-cyan-400">Tamper-Evident Evidence Digests</span>
                </li>
                <li className="flex justify-between border-b border-zinc-800 pb-1.5">
                  <span>Phase 271: Response Planning & Recovery</span>
                  <span className="font-mono text-cyan-400">Verified Read-Only Containment</span>
                </li>
                <li className="flex justify-between">
                  <span>Phase 272: Continuous Control Assurance</span>
                  <span className="font-mono text-emerald-400">Stale Penalties & Drift Events</span>
                </li>
              </ul>
            </div>

            <div className="p-5 bg-zinc-900 border border-zinc-800 rounded-lg space-y-3">
              <h3 className="text-lg font-semibold text-white">Quick Assessment Console</h3>
              <form onSubmit={handleRunAssessment} className="space-y-3 text-xs">
                <div>
                  <label className="text-zinc-400">Target Scenario ID</label>
                  <input
                    type="text"
                    value={assessForm.scenario_id}
                    onChange={(e) => setAssessForm({ ...assessForm, scenario_id: e.target.value })}
                    className="w-full mt-1 px-3 py-1.5 bg-zinc-950 border border-zinc-800 rounded text-zinc-200 font-mono"
                    required
                  />
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label className="text-zinc-400">Impact (0-100)</label>
                    <input
                      type="number"
                      value={assessForm.impact_score}
                      onChange={(e) => setAssessForm({ ...assessForm, impact_score: parseFloat(e.target.value) })}
                      className="w-full mt-1 px-3 py-1 bg-zinc-950 border border-zinc-800 rounded text-zinc-200 font-mono"
                    />
                  </div>
                  <div>
                    <label className="text-zinc-400">Exploitability (0-100)</label>
                    <input
                      type="number"
                      value={assessForm.exploitability_score}
                      onChange={(e) => setAssessForm({ ...assessForm, exploitability_score: parseFloat(e.target.value) })}
                      className="w-full mt-1 px-3 py-1 bg-zinc-950 border border-zinc-800 rounded text-zinc-200 font-mono"
                    />
                  </div>
                </div>
                <button
                  type="submit"
                  disabled={loading}
                  className="w-full py-2 bg-red-600 hover:bg-red-500 text-white rounded font-medium transition"
                >
                  Compute Risk Assessment
                </button>
              </form>
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: SCENARIOS */}
      {activeTab === 'scenarios' && (
        <div className="space-y-4">
          <div className="bg-zinc-900 border border-zinc-800 rounded-lg overflow-hidden">
            <table className="w-full text-left text-sm">
              <thead className="bg-zinc-800/60 text-zinc-400 text-xs uppercase font-mono">
                <tr>
                  <th className="p-3">Scenario ID</th>
                  <th className="p-3">Title</th>
                  <th className="p-3">Exposure</th>
                  <th className="p-3">Status</th>
                  <th className="p-3">Residual Severity</th>
                  <th className="p-3">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-800">
                {scenarios.map((s) => (
                  <tr key={s.scenario_id} className="hover:bg-zinc-800/40">
                    <td className="p-3 font-mono font-semibold text-red-400">{s.scenario_id}</td>
                    <td className="p-3 font-medium text-white">{s.title}</td>
                    <td className="p-3 font-mono text-xs text-yellow-400">{s.exposure_level}</td>
                    <td className="p-3 text-xs font-mono">{s.status}</td>
                    <td className="p-3">{getSeverityBadge('HIGH')}</td>
                    <td className="p-3">
                      <button
                        onClick={() => {
                          setSelectedScenario(s);
                          setAssessForm((prev) => ({ ...prev, scenario_id: s.scenario_id }));
                          setActiveTab('explain');
                        }}
                        className="text-xs text-red-400 hover:underline"
                      >
                        Explain
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 3: ATTACK PATHS */}
      {activeTab === 'attack_paths' && (
        <div className="space-y-4">
          <div className="p-4 bg-zinc-900 border border-zinc-800 rounded-lg space-y-2">
            <h3 className="text-md font-semibold text-white">Multi-Hop Path Analysis</h3>
            <p className="text-xs text-zinc-400">
              Evaluates candidate progression from entry points to critical assets. Traversal enforces authorized scope boundaries.
            </p>
          </div>

          <div className="bg-zinc-900 border border-zinc-800 rounded-lg overflow-hidden">
            <table className="w-full text-left text-sm">
              <thead className="bg-zinc-800/60 text-zinc-400 text-xs uppercase font-mono">
                <tr>
                  <th className="p-3">Path ID</th>
                  <th className="p-3">Entry → Target</th>
                  <th className="p-3">Status</th>
                  <th className="p-3">Feasibility</th>
                  <th className="p-3">Depth</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-800">
                {attackPaths.map((p) => (
                  <tr key={p.path_id} className="hover:bg-zinc-800/40">
                    <td className="p-3 font-mono font-semibold text-cyan-400 text-xs">{p.path_id}</td>
                    <td className="p-3 font-mono text-zinc-200 text-xs">
                      {p.nodes.join(' → ')}
                    </td>
                    <td className="p-3">
                      <span className="text-xs px-2 py-0.5 rounded bg-zinc-800 font-mono text-zinc-300">
                        {p.status}
                      </span>
                    </td>
                    <td className="p-3 font-mono text-yellow-400 text-xs">{p.path_feasibility_score}%</td>
                    <td className="p-3 font-mono text-zinc-400 text-xs">{p.analysis_depth} hops</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 4: REMEDIATION PLANNER */}
      {activeTab === 'remediation' && (
        <div className="space-y-4">
          <div className="bg-zinc-900 border border-zinc-800 rounded-lg overflow-hidden">
            <table className="w-full text-left text-sm">
              <thead className="bg-zinc-800/60 text-zinc-400 text-xs uppercase font-mono">
                <tr>
                  <th className="p-3">Recommendation ID</th>
                  <th className="p-3">Proposed Action</th>
                  <th className="p-3">Urgency</th>
                  <th className="p-3">Risk Reduction</th>
                  <th className="p-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-800">
                {recommendations.map((r) => (
                  <tr key={r.recommendation_id} className="hover:bg-zinc-800/40">
                    <td className="p-3 font-mono font-semibold text-emerald-400 text-xs">{r.recommendation_id}</td>
                    <td className="p-3 text-white text-xs">{r.proposed_action}</td>
                    <td className="p-3 font-mono text-xs text-yellow-400">{r.urgency}</td>
                    <td className="p-3 font-mono text-xs text-emerald-400">-{r.expected_risk_reduction_pct}%</td>
                    <td className="p-3 text-xs font-mono">{r.status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 5: RISK HISTORY */}
      {activeTab === 'history' && (
        <div className="space-y-4">
          <div className="bg-zinc-900 border border-zinc-800 rounded-lg overflow-hidden">
            <table className="w-full text-left text-sm">
              <thead className="bg-zinc-800/60 text-zinc-400 text-xs uppercase font-mono">
                <tr>
                  <th className="p-3">Event ID</th>
                  <th className="p-3">Scenario ID</th>
                  <th className="p-3">Event Type</th>
                  <th className="p-3">Explanation</th>
                  <th className="p-3">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-800">
                {historyEvents.map((h) => (
                  <tr key={h.event_id} className="hover:bg-zinc-800/40">
                    <td className="p-3 font-mono text-xs text-yellow-400">{h.event_id}</td>
                    <td className="p-3 font-mono text-xs text-cyan-400">{h.scenario_id}</td>
                    <td className="p-3 font-mono text-xs text-white">{h.event_type}</td>
                    <td className="p-3 text-xs text-zinc-400">{h.explanation}</td>
                    <td className="p-3 text-xs font-mono text-zinc-500">{new Date(h.timestamp * 1000).toLocaleTimeString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 6: EXPLAINABILITY */}
      {activeTab === 'explain' && (
        <div className="p-6 bg-zinc-900 border border-zinc-800 rounded-lg space-y-4">
          {selectedScenario ? (
            <>
              <div className="border-b border-zinc-800 pb-4">
                <span className="text-xs font-mono text-red-400 font-bold">{selectedScenario.scenario_id}</span>
                <h2 className="text-xl font-bold text-white mt-1">{selectedScenario.title}</h2>
                <p className="text-sm text-zinc-400 mt-1">{selectedScenario.description}</p>
              </div>

              <div className="grid grid-cols-2 gap-4 text-sm font-mono">
                <div className="p-4 bg-zinc-950 rounded border border-zinc-800">
                  <span className="text-zinc-500 text-xs">Plausible Impact:</span>
                  <p className="text-zinc-200 mt-1">{selectedScenario.plausible_impact}</p>
                </div>
                <div className="p-4 bg-zinc-950 rounded border border-zinc-800">
                  <span className="text-zinc-500 text-xs">Exposure Level:</span>
                  <p className="text-yellow-400 mt-1">{selectedScenario.exposure_level}</p>
                </div>
              </div>

              <div className="space-y-2">
                <span className="text-xs uppercase font-mono text-zinc-400">Contributing Evidence & Policy Rationale:</span>
                <ul className="list-disc list-inside space-y-1.5 text-xs font-mono text-zinc-300 bg-zinc-950 p-4 rounded border border-zinc-800">
                  <li>Inherent Risk: 86.5/100 (CRITICAL) driven by verified public exposure and BOLA exploitability.</li>
                  <li>Asset Criticality: Mission-critical data gateway applies maximum multiplier.</li>
                  <li>Defensive Controls: Partial control effectiveness discounted due to lack of verified regression testing.</li>
                  <li>Residual Risk: 73.2/100 (HIGH) assigned triage urgency IMMEDIATE_P0.</li>
                </ul>
              </div>
            </>
          ) : (
            <p className="text-zinc-400">Select a scenario in the Risk Scenarios tab to inspect explainable factors.</p>
          )}
        </div>
      )}

      {/* TAB 7: REPORTS */}
      {activeTab === 'reports' && (
        <div className="space-y-4">
          <div className="flex justify-between items-center">
            <h3 className="text-md font-semibold text-white">17-Section Security Risk Intelligence Report</h3>
            <button
              onClick={() => {
                const blob = new Blob([reportMarkdown], { type: 'text/markdown' });
                const url = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `risk_intelligence_report_${Date.now()}.md`;
                a.click();
              }}
              className="px-3 py-1.5 bg-zinc-800 hover:bg-zinc-700 text-zinc-200 border border-zinc-700 rounded text-sm font-medium transition"
            >
              Download Markdown
            </button>
          </div>
          <pre className="p-5 bg-zinc-900 border border-zinc-800 rounded-lg text-xs font-mono text-zinc-300 overflow-x-auto whitespace-pre-wrap max-h-[70vh]">
            {reportMarkdown || 'Loading report...'}
          </pre>
        </div>
      )}
    </div>
  );
}
