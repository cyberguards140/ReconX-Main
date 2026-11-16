import React, { useState, useEffect } from 'react';

export default function ContinuousAssuranceCockpitView() {
  const [activeTab, setActiveTab] = useState('overview');
  const [metrics, setMetrics] = useState(null);
  const [controls, setControls] = useState([]);
  const [selectedControl, setSelectedControl] = useState(null);
  const [results, setResults] = useState([]);
  const [snapshots, setSnapshots] = useState([]);
  const [driftEvents, setDriftEvents] = useState([]);
  const [reviewItems, setReviewItems] = useState([]);
  const [reportMarkdown, setReportMarkdown] = useState('');
  const [compareResult, setCompareResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Filter states
  const [familyFilter, setFamilyFilter] = useState('');
  const [stateFilter, setStateFilter] = useState('');
  const [reviewStatusFilter, setReviewStatusFilter] = useState('');

  // Form states
  const [evalForm, setEvalForm] = useState({
    scope: 'authorized-environment',
    timeout_seconds: 30.0,
  });
  const [compareForm, setCompareForm] = useState({
    base_snapshot_id: '',
    target_snapshot_id: '',
  });
  const [ackForm, setAckForm] = useState({
    item_id: '',
    operator: 'secops_lead@corp.local',
    notes: 'Acknowledged operational risk deviation; tracking remediation sprint.',
  });

  useEffect(() => {
    fetchInitialData();
  }, []);

  const fetchInitialData = async () => {
    setLoading(true);
    try {
      await Promise.all([
        fetchMetrics(),
        fetchControls(),
        fetchResults(),
        fetchSnapshots(),
        fetchDriftEvents(),
        fetchReviewItems(),
      ]);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const fetchMetrics = async () => {
    try {
      const res = await fetch('/api/v1/continuous-assurance/metrics');
      if (res.ok) {
        const data = await res.json();
        setMetrics(data);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchControls = async () => {
    try {
      const res = await fetch('/api/v1/continuous-assurance/controls');
      if (res.ok) {
        const data = await res.json();
        setControls(data);
        if (data.length > 0 && !selectedControl) {
          setSelectedControl(data[0]);
        }
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchResults = async () => {
    try {
      const res = await fetch('/api/v1/continuous-assurance/results');
      if (res.ok) {
        const data = await res.json();
        setResults(data);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchSnapshots = async () => {
    try {
      const res = await fetch('/api/v1/continuous-assurance/snapshots');
      if (res.ok) {
        const data = await res.json();
        setSnapshots(data);
        if (data.length >= 2) {
          setCompareForm({
            base_snapshot_id: data[1].snapshot_id,
            target_snapshot_id: data[0].snapshot_id,
          });
        }
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchDriftEvents = async () => {
    try {
      const res = await fetch('/api/v1/continuous-assurance/drift/events');
      if (res.ok) {
        const data = await res.json();
        setDriftEvents(data);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchReviewItems = async () => {
    try {
      const res = await fetch('/api/v1/continuous-assurance/reviews');
      if (res.ok) {
        const data = await res.json();
        setReviewItems(data);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchReport = async () => {
    try {
      setLoading(true);
      const res = await fetch('/api/v1/continuous-assurance/report');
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

  const handleRunEvaluation = async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/v1/continuous-assurance/evaluate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(evalForm),
      });
      if (res.ok) {
        await fetchInitialData();
        setActiveTab('evaluations');
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleRunLab = async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/v1/continuous-assurance/lab/run-scenarios', {
        method: 'POST',
      });
      if (res.ok) {
        const data = await res.json();
        alert(`Lab Completed! All Invariants Passed: ${data.all_passed}`);
        await fetchInitialData();
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleCompareSnapshots = async () => {
    if (!compareForm.base_snapshot_id || !compareForm.target_snapshot_id) {
      alert('Select base and target snapshot IDs');
      return;
    }
    setLoading(true);
    try {
      const res = await fetch('/api/v1/continuous-assurance/snapshots/compare', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(compareForm),
      });
      if (res.ok) {
        const data = await res.json();
        setCompareResult(data);
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleAcknowledgeReview = async (e) => {
    e.preventDefault();
    if (!ackForm.item_id) {
      alert('Select a review item to acknowledge');
      return;
    }
    setLoading(true);
    try {
      const res = await fetch(`/api/v1/continuous-assurance/reviews/${ackForm.item_id}/acknowledge`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          acknowledged_by: ackForm.operator,
          notes: ackForm.notes,
        }),
      });
      if (res.ok) {
        alert('Review acknowledged. Safety Invariant: underlying failing control state remains FAIL.');
        await fetchReviewItems();
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const getStateBadge = (state) => {
    const colors = {
      ASSURED: 'bg-emerald-900/60 text-emerald-300 border-emerald-700',
      PASS: 'bg-green-900/60 text-green-300 border-green-700',
      PARTIAL: 'bg-yellow-900/60 text-yellow-300 border-yellow-700',
      FAIL: 'bg-rose-900/60 text-rose-300 border-rose-700',
      STALE: 'bg-amber-900/60 text-amber-300 border-amber-700',
      UNKNOWN: 'bg-purple-900/60 text-purple-300 border-purple-700',
      NOT_APPLICABLE: 'bg-zinc-800 text-zinc-400 border-zinc-700',
      ERROR: 'bg-red-950 text-red-400 border-red-800',
    };
    return (
      <span className={`px-2 py-0.5 rounded text-xs font-mono font-semibold border ${colors[state] || 'bg-zinc-800 text-zinc-300'}`}>
        {state}
      </span>
    );
  };

  return (
    <div className="min-h-screen bg-zinc-950 text-zinc-100 p-6 font-sans">
      {/* Header */}
      <header className="mb-6 border-b border-zinc-800 pb-4 flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <div className="flex items-center gap-3">
            <span className="bg-cyan-500/10 text-cyan-400 border border-cyan-500/30 text-xs px-2.5 py-1 rounded font-mono font-semibold">
              PHASE 272
            </span>
            <h1 className="text-2xl font-bold tracking-tight text-white">
              Continuous Security Assurance & Drift Intelligence
            </h1>
          </div>
          <p className="text-zinc-400 text-sm mt-1">
            Local-first control validation, post-remediation regression monitoring & auditable posture tracking.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={handleRunEvaluation}
            disabled={loading}
            className="px-3 py-1.5 bg-cyan-600 hover:bg-cyan-500 text-white rounded text-sm font-medium transition disabled:opacity-50"
          >
            {loading ? 'Evaluating...' : 'Run Evaluation Suite'}
          </button>
          <button
            onClick={handleRunLab}
            disabled={loading}
            className="px-3 py-1.5 bg-zinc-800 hover:bg-zinc-700 text-zinc-200 border border-zinc-700 rounded text-sm font-medium transition"
          >
            Run Invariant Lab
          </button>
        </div>
      </header>

      {/* Safety Invariant Notice */}
      <div className="mb-6 p-3 bg-cyan-950/40 border border-cyan-800/60 rounded-md text-xs text-cyan-300 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="font-bold font-mono">HZN-272-SAFE:</span>
          <span>Configured, observed, evaluated, validated, and assured states are distinctly segregated. Zero external mutations.</span>
        </div>
        <span className="text-zinc-400">Offline-Capable • Read-Only Assurance</span>
      </div>

      {/* Navigation Tabs */}
      <nav className="flex space-x-1 border-b border-zinc-800 mb-6 overflow-x-auto">
        {[
          { id: 'overview', label: 'Overview' },
          { id: 'catalog', label: 'Control Catalog' },
          { id: 'evaluations', label: 'Evaluations' },
          { id: 'history', label: 'Posture History' },
          { id: 'drift', label: 'Drift Events' },
          { id: 'reviews', label: 'Review Queue' },
          { id: 'control_detail', label: 'Control Inspector' },
          { id: 'reports', label: 'Assurance Reports' },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => {
              setActiveTab(tab.id);
              if (tab.id === 'reports') fetchReport();
            }}
            className={`px-4 py-2 text-sm font-medium rounded-t-md transition-colors whitespace-nowrap ${
              activeTab === tab.id
                ? 'bg-zinc-900 text-cyan-400 border-b-2 border-cyan-400'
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
          {/* Metrics Grid */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="p-4 bg-zinc-900 border border-zinc-800 rounded-lg">
              <span className="text-xs text-zinc-400 uppercase font-mono">Standard Controls</span>
              <p className="text-3xl font-bold text-white mt-1">{metrics?.total_controls || 15}</p>
              <span className="text-xs text-emerald-400">15 / 15 Families Active</span>
            </div>
            <div className="p-4 bg-zinc-900 border border-zinc-800 rounded-lg">
              <span className="text-xs text-zinc-400 uppercase font-mono">Assured Controls</span>
              <p className="text-3xl font-bold text-emerald-400 mt-1">{metrics?.assured_results || 0}</p>
              <span className="text-xs text-zinc-400">Passing: {metrics?.passing_results || 0}</span>
            </div>
            <div className="p-4 bg-zinc-900 border border-zinc-800 rounded-lg">
              <span className="text-xs text-zinc-400 uppercase font-mono">Active Posture Drifts</span>
              <p className="text-3xl font-bold text-amber-400 mt-1">{metrics?.active_drifts || driftEvents.length}</p>
              <span className="text-xs text-amber-300">Requires investigation</span>
            </div>
            <div className="p-4 bg-zinc-900 border border-zinc-800 rounded-lg">
              <span className="text-xs text-zinc-400 uppercase font-mono">Unresolved Review Items</span>
              <p className="text-3xl font-bold text-rose-400 mt-1">{metrics?.unresolved_review_items || reviewItems.length}</p>
              <span className="text-xs text-rose-300">Pending triage</span>
            </div>
          </div>

          {/* Status Cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="p-5 bg-zinc-900 border border-zinc-800 rounded-lg space-y-3">
              <h3 className="text-lg font-semibold text-white">Cross-Pipeline Assurance Integrations</h3>
              <ul className="text-sm space-y-2 text-zinc-300">
                <li className="flex justify-between border-b border-zinc-800 pb-1.5">
                  <span>Phase 267: Endpoint Telemetry Health</span>
                  <span className="font-mono text-cyan-400">CTRL-TELEM-010</span>
                </li>
                <li className="flex justify-between border-b border-zinc-800 pb-1.5">
                  <span>Phase 268: Threat Intel Freshness</span>
                  <span className="font-mono text-cyan-400">CTRL-INTEL-011</span>
                </li>
                <li className="flex justify-between border-b border-zinc-800 pb-1.5">
                  <span>Phase 270: Forensic Timeline Custody</span>
                  <span className="font-mono text-cyan-400">CTRL-INVEST-012</span>
                </li>
                <li className="flex justify-between border-b border-zinc-800 pb-1.5">
                  <span>Phase 271: Incident Recovery Verification</span>
                  <span className="font-mono text-cyan-400">CTRL-RECOV-013</span>
                </li>
                <li className="flex justify-between">
                  <span>Phase 272: Post-Remediation Regression</span>
                  <span className="font-mono text-emerald-400">CTRL-VULN-015</span>
                </li>
              </ul>
            </div>

            <div className="p-5 bg-zinc-900 border border-zinc-800 rounded-lg space-y-3">
              <h3 className="text-lg font-semibold text-white">System Health & Integrity</h3>
              <p className="text-xs text-zinc-400">
                The continuous security assurance engine continuously evaluates control applicability against
                assets, authenticates cryptographic digests, checks observation freshness deadlines, and tracks state drift.
              </p>
              <div className="p-3 bg-zinc-950 border border-zinc-800 rounded text-xs space-y-1 font-mono text-zinc-300">
                <div>Operating Scope: authorized-environment</div>
                <div>Policy Version: 2026.1</div>
                <div>Digest Algorithm: SHA-256 (Zero-Persistence Redaction)</div>
                <div>Latest Snapshot: {metrics?.latest_snapshot_id || 'Not captured yet'}</div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: CONTROL CATALOG */}
      {activeTab === 'catalog' && (
        <div className="space-y-4">
          <div className="flex gap-4 items-center">
            <select
              value={familyFilter}
              onChange={(e) => setFamilyFilter(e.target.value)}
              className="px-3 py-1.5 bg-zinc-900 border border-zinc-800 rounded text-sm text-zinc-200"
            >
              <option value="">All Control Families</option>
              {Array.from(new Set(controls.map((c) => c.family))).map((f) => (
                <option key={f} value={f}>{f}</option>
              ))}
            </select>
          </div>

          <div className="bg-zinc-900 border border-zinc-800 rounded-lg overflow-hidden">
            <table className="w-full text-left text-sm">
              <thead className="bg-zinc-800/60 text-zinc-400 text-xs uppercase font-mono">
                <tr>
                  <th className="p-3">Control ID</th>
                  <th className="p-3">Name</th>
                  <th className="p-3">Family</th>
                  <th className="p-3">Severity</th>
                  <th className="p-3">Freshness Window</th>
                  <th className="p-3">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-800">
                {controls
                  .filter((c) => !familyFilter || c.family === familyFilter)
                  .map((c) => (
                    <tr key={c.control_id} className="hover:bg-zinc-800/40">
                      <td className="p-3 font-mono font-semibold text-cyan-400">{c.control_id}</td>
                      <td className="p-3 font-medium text-white">{c.name}</td>
                      <td className="p-3 font-mono text-xs text-zinc-400">{c.family}</td>
                      <td className="p-3">
                        <span className="text-xs px-2 py-0.5 rounded bg-zinc-800 font-mono text-zinc-300">
                          {c.severity_when_unmet}
                        </span>
                      </td>
                      <td className="p-3 text-zinc-400 font-mono text-xs">{c.evidence_freshness_seconds}s</td>
                      <td className="p-3">
                        <button
                          onClick={() => {
                            setSelectedControl(c);
                            setActiveTab('control_detail');
                          }}
                          className="text-xs text-cyan-400 hover:underline"
                        >
                          Inspect
                        </button>
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 3: EVALUATIONS */}
      {activeTab === 'evaluations' && (
        <div className="space-y-4">
          <div className="flex gap-4 items-center">
            <select
              value={stateFilter}
              onChange={(e) => setStateFilter(e.target.value)}
              className="px-3 py-1.5 bg-zinc-900 border border-zinc-800 rounded text-sm text-zinc-200"
            >
              <option value="">All States</option>
              {['ASSURED', 'PASS', 'PARTIAL', 'FAIL', 'STALE', 'UNKNOWN', 'NOT_APPLICABLE'].map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
          </div>

          <div className="bg-zinc-900 border border-zinc-800 rounded-lg overflow-hidden">
            <table className="w-full text-left text-sm">
              <thead className="bg-zinc-800/60 text-zinc-400 text-xs uppercase font-mono">
                <tr>
                  <th className="p-3">Control ID</th>
                  <th className="p-3">Asset Target</th>
                  <th className="p-3">State</th>
                  <th className="p-3">Confidence</th>
                  <th className="p-3">Decisive Reason</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-800">
                {results
                  .filter((r) => !stateFilter || r.state === stateFilter)
                  .map((r) => (
                    <tr key={r.result_id} className="hover:bg-zinc-800/40">
                      <td className="p-3 font-mono font-semibold text-cyan-400">{r.control_id}</td>
                      <td className="p-3 font-mono text-zinc-300">{r.asset_ref}</td>
                      <td className="p-3">{getStateBadge(r.state)}</td>
                      <td className="p-3 font-mono text-xs text-cyan-400">{(r.confidence * 100).toFixed(0)}%</td>
                      <td className="p-3 text-xs text-zinc-400 max-w-md truncate">{r.decisive_reason}</td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 4: POSTURE HISTORY */}
      {activeTab === 'history' && (
        <div className="space-y-6">
          <div className="p-5 bg-zinc-900 border border-zinc-800 rounded-lg space-y-4">
            <h3 className="text-md font-semibold text-white">Compare Snapshots</h3>
            <div className="flex flex-wrap gap-4 items-center">
              <select
                value={compareForm.base_snapshot_id}
                onChange={(e) => setCompareForm({ ...compareForm, base_snapshot_id: e.target.value })}
                className="px-3 py-1.5 bg-zinc-950 border border-zinc-800 rounded text-sm text-zinc-200"
              >
                <option value="">Select Base Snapshot</option>
                {snapshots.map((s) => (
                  <option key={s.snapshot_id} value={s.snapshot_id}>
                    {s.snapshot_id} ({s.assurance_score_pct}%)
                  </option>
                ))}
              </select>
              <span className="text-zinc-500">vs</span>
              <select
                value={compareForm.target_snapshot_id}
                onChange={(e) => setCompareForm({ ...compareForm, target_snapshot_id: e.target.value })}
                className="px-3 py-1.5 bg-zinc-950 border border-zinc-800 rounded text-sm text-zinc-200"
              >
                <option value="">Select Target Snapshot</option>
                {snapshots.map((s) => (
                  <option key={s.snapshot_id} value={s.snapshot_id}>
                    {s.snapshot_id} ({s.assurance_score_pct}%)
                  </option>
                ))}
              </select>
              <button
                onClick={handleCompareSnapshots}
                className="px-3 py-1.5 bg-cyan-600 hover:bg-cyan-500 text-white rounded text-sm font-medium transition"
              >
                Compute Diff
              </button>
            </div>

            {compareResult && (
              <div className="mt-4 p-4 bg-zinc-950 border border-zinc-800 rounded-md space-y-2">
                <div className="flex justify-between items-center">
                  <span className="font-semibold text-white">Comparative Differential</span>
                  <span
                    className={`font-mono font-bold text-sm ${
                      compareResult.score_delta >= 0 ? 'text-emerald-400' : 'text-rose-400'
                    }`}
                  >
                    Score Delta: {compareResult.score_delta > 0 ? '+' : ''}{compareResult.score_delta}%
                  </span>
                </div>
                <div className="grid grid-cols-3 gap-2 text-xs font-mono text-zinc-300">
                  <div>Regressions: {compareResult.total_regressions}</div>
                  <div>Recoveries: {compareResult.total_recoveries}</div>
                  <div>State Changes: {compareResult.total_state_changes}</div>
                </div>
              </div>
            )}
          </div>

          <div className="bg-zinc-900 border border-zinc-800 rounded-lg overflow-hidden">
            <table className="w-full text-left text-sm">
              <thead className="bg-zinc-800/60 text-zinc-400 text-xs uppercase font-mono">
                <tr>
                  <th className="p-3">Snapshot ID</th>
                  <th className="p-3">Timestamp</th>
                  <th className="p-3">Evaluated</th>
                  <th className="p-3">Assured</th>
                  <th className="p-3">Failing</th>
                  <th className="p-3">Assurance Score</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-800">
                {snapshots.map((s) => (
                  <tr key={s.snapshot_id} className="hover:bg-zinc-800/40">
                    <td className="p-3 font-mono font-semibold text-cyan-400">{s.snapshot_id}</td>
                    <td className="p-3 text-xs text-zinc-400">{new Date(s.timestamp * 1000).toLocaleString()}</td>
                    <td className="p-3 font-mono">{s.total_evaluated}</td>
                    <td className="p-3 font-mono text-emerald-400">{s.total_assured}</td>
                    <td className="p-3 font-mono text-rose-400">{s.total_fail}</td>
                    <td className="p-3 font-mono font-bold text-emerald-400">{s.assurance_score_pct}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 5: DRIFT EVENTS */}
      {activeTab === 'drift' && (
        <div className="space-y-4">
          <div className="bg-zinc-900 border border-zinc-800 rounded-lg overflow-hidden">
            <table className="w-full text-left text-sm">
              <thead className="bg-zinc-800/60 text-zinc-400 text-xs uppercase font-mono">
                <tr>
                  <th className="p-3">Drift ID</th>
                  <th className="p-3">Control</th>
                  <th className="p-3">Asset Target</th>
                  <th className="p-3">Transition</th>
                  <th className="p-3">Severity</th>
                  <th className="p-3">Regression?</th>
                  <th className="p-3">Causal Explanation</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-800">
                {driftEvents.map((d) => (
                  <tr key={d.drift_id} className="hover:bg-zinc-800/40">
                    <td className="p-3 font-mono text-amber-400 text-xs">{d.drift_id}</td>
                    <td className="p-3 font-mono font-semibold text-cyan-400">{d.control_id}</td>
                    <td className="p-3 font-mono text-zinc-300">{d.asset_ref}</td>
                    <td className="p-3 text-xs font-mono">
                      {d.previous_state} → <span className="text-rose-400 font-bold">{d.new_state}</span>
                    </td>
                    <td className="p-3 text-xs font-mono text-zinc-300">{d.severity}</td>
                    <td className="p-3">
                      {d.is_regression ? (
                        <span className="px-2 py-0.5 rounded bg-rose-900/60 text-rose-300 border border-rose-700 text-xs font-mono">
                          REGRESSION
                        </span>
                      ) : (
                        <span className="text-zinc-500 text-xs">No</span>
                      )}
                    </td>
                    <td className="p-3 text-xs text-zinc-400 max-w-sm">{d.causal_explanation}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 6: REVIEW QUEUE */}
      {activeTab === 'reviews' && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="md:col-span-2 space-y-4">
            <div className="bg-zinc-900 border border-zinc-800 rounded-lg overflow-hidden">
              <table className="w-full text-left text-sm">
                <thead className="bg-zinc-800/60 text-zinc-400 text-xs uppercase font-mono">
                  <tr>
                    <th className="p-3">Item ID</th>
                    <th className="p-3">Control</th>
                    <th className="p-3">Priority</th>
                    <th className="p-3">State</th>
                    <th className="p-3">Status</th>
                    <th className="p-3">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-zinc-800">
                  {reviewItems.map((item) => (
                    <tr key={item.item_id} className="hover:bg-zinc-800/40">
                      <td className="p-3 font-mono text-xs text-zinc-400">{item.item_id}</td>
                      <td className="p-3 font-mono text-cyan-400 font-semibold">{item.control_id}</td>
                      <td className="p-3 font-mono text-yellow-400 font-bold">{item.priority_score.toFixed(0)}</td>
                      <td className="p-3">{getStateBadge(item.current_state)}</td>
                      <td className="p-3 text-xs font-mono">{item.status}</td>
                      <td className="p-3">
                        <button
                          onClick={() => setAckForm({ ...ackForm, item_id: item.item_id })}
                          className="text-xs text-cyan-400 hover:underline"
                        >
                          Select
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Acknowledge Form */}
          <div className="p-5 bg-zinc-900 border border-zinc-800 rounded-lg space-y-4 h-fit">
            <h3 className="text-md font-semibold text-white">Operator Triage</h3>
            <p className="text-xs text-zinc-400">
              Acknowledging records human review notes. Under invariant HZN-272-SAFE, this never changes a failing control into PASS.
            </p>
            <form onSubmit={handleAcknowledgeReview} className="space-y-3">
              <div>
                <label className="text-xs text-zinc-400">Selected Item ID</label>
                <input
                  type="text"
                  value={ackForm.item_id}
                  onChange={(e) => setAckForm({ ...ackForm, item_id: e.target.value })}
                  placeholder="Select item above"
                  className="w-full mt-1 px-3 py-1.5 bg-zinc-950 border border-zinc-800 rounded text-sm text-zinc-200 font-mono"
                  required
                />
              </div>
              <div>
                <label className="text-xs text-zinc-400">Operator Identity</label>
                <input
                  type="text"
                  value={ackForm.operator}
                  onChange={(e) => setAckForm({ ...ackForm, operator: e.target.value })}
                  className="w-full mt-1 px-3 py-1.5 bg-zinc-950 border border-zinc-800 rounded text-sm text-zinc-200"
                  required
                />
              </div>
              <div>
                <label className="text-xs text-zinc-400">Triage Notes</label>
                <textarea
                  value={ackForm.notes}
                  onChange={(e) => setAckForm({ ...ackForm, notes: e.target.value })}
                  rows={3}
                  className="w-full mt-1 px-3 py-1.5 bg-zinc-950 border border-zinc-800 rounded text-sm text-zinc-200"
                  required
                />
              </div>
              <button
                type="submit"
                disabled={loading}
                className="w-full py-2 bg-amber-600 hover:bg-amber-500 text-white rounded text-sm font-medium transition"
              >
                Acknowledge Review Item
              </button>
            </form>
          </div>
        </div>
      )}

      {/* TAB 7: CONTROL INSPECTOR */}
      {activeTab === 'control_detail' && (
        <div className="p-6 bg-zinc-900 border border-zinc-800 rounded-lg space-y-4">
          {selectedControl ? (
            <>
              <div className="flex justify-between items-start border-b border-zinc-800 pb-4">
                <div>
                  <span className="text-xs font-mono text-cyan-400 font-bold">{selectedControl.control_id}</span>
                  <h2 className="text-xl font-bold text-white mt-1">{selectedControl.name}</h2>
                  <p className="text-sm text-zinc-400 mt-1">{selectedControl.description}</p>
                </div>
                <span className="px-3 py-1 rounded bg-zinc-800 text-xs font-mono text-zinc-300">
                  {selectedControl.family}
                </span>
              </div>

              <div className="grid grid-cols-2 gap-4 text-sm font-mono">
                <div className="p-3 bg-zinc-950 rounded border border-zinc-800">
                  <span className="text-zinc-500 text-xs">Security Objective:</span>
                  <p className="text-zinc-200 mt-1">{selectedControl.security_objective}</p>
                </div>
                <div className="p-3 bg-zinc-950 rounded border border-zinc-800">
                  <span className="text-zinc-500 text-xs">Evaluation Method:</span>
                  <p className="text-zinc-200 mt-1">{selectedControl.evaluation_method}</p>
                </div>
              </div>

              <div className="space-y-2">
                <span className="text-xs uppercase font-mono text-zinc-400">Required Conditions:</span>
                <ul className="list-disc list-inside space-y-1 text-sm font-mono text-cyan-300 bg-zinc-950 p-3 rounded border border-zinc-800">
                  {selectedControl.required_conditions.map((cond, idx) => (
                    <li key={idx}>{cond}</li>
                  ))}
                </ul>
              </div>
            </>
          ) : (
            <p className="text-zinc-400">Select a control in the Control Catalog to inspect specifications.</p>
          )}
        </div>
      )}

      {/* TAB 8: REPORTS */}
      {activeTab === 'reports' && (
        <div className="space-y-4">
          <div className="flex justify-between items-center">
            <h3 className="text-md font-semibold text-white">17-Section Continuous Assurance Report</h3>
            <button
              onClick={() => {
                const blob = new Blob([reportMarkdown], { type: 'text/markdown' });
                const url = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `continuous_assurance_report_${Date.now()}.md`;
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
