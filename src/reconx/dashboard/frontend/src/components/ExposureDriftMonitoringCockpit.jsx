/**
 * Horizon Stage 396 — Continuous Exposure Monitoring, Change Detection & Attack-Path Drift Intelligence Cockpit.
 *
 * Safety Invariant: HZN-396-NO-UNAUTHORIZED-CONTINUOUS-SCANNING
 * Strict Sandbox: max_offline_requests_budget = 0
 */

import React, { useState, useEffect } from 'react';
import {
  getStageStatus,
  getOverview,
  getObservations,
  getBaselines,
  getChanges,
  getPathDriftEvents,
  getRiskDriftRecords,
  getMonitoringProfiles,
  getEntityTimeline,
  getRemediations,
  verifyRemediation,
  getChangeQueue,
  recordReviewDecision,
  getAudits,
} from '../api/exposureDriftMonitoring';

export default function ExposureDriftMonitoringCockpit() {
  const [activeTab, setActiveTab] = useState('overview');
  const [loading, setLoading] = useState(true);
  const [status, setStatus] = useState(null);
  const [overview, setOverview] = useState(null);
  const [baselines, setBaselines] = useState([]);
  const [changes, setChanges] = useState([]);
  const [driftEvents, setDriftEvents] = useState([]);
  const [riskDrift, setRiskDrift] = useState([]);
  const [profiles, setProfiles] = useState([]);
  const [remediations, setRemediations] = useState([]);
  const [queueItems, setQueueItems] = useState([]);
  const [audits, setAudits] = useState([]);

  // Timeline state
  const [timelineEntity, setTimelineEntity] = useState('SERVICE:svc-auth-broker');
  const [timelineEvents, setTimelineEvents] = useState([]);
  const [loadingTimeline, setLoadingTimeline] = useState(false);

  // Remediation Verification state
  const [selectedRemediation, setSelectedRemediation] = useState(null);
  const [afterEvidenceInput, setAfterEvidenceInput] = useState('EVID-VULN-01-FIX');
  const [evaluatorNotes, setEvaluatorNotes] = useState('Verified code change and closed port');
  const [verifying, setVerifying] = useState(false);

  // Review Decision modal state
  const [selectedQueueItem, setSelectedQueueItem] = useState(null);
  const [decision, setDecision] = useState('ACKNOWLEDGE');
  const [rationale, setRationale] = useState('Change verified against authorized baseline change ticket');
  const [recordingDecision, setRecordingDecision] = useState(false);

  useEffect(() => {
    loadAllData();
  }, []);

  async function loadAllData() {
    setLoading(true);
    try {
      const [st, ov, bs, ch, de, rd, pf, rm, qi, au] = await Promise.all([
        getStageStatus(),
        getOverview(),
        getBaselines(),
        getChanges(),
        getPathDriftEvents(),
        getRiskDriftRecords(),
        getMonitoringProfiles(),
        getRemediations(),
        getChangeQueue(),
        getAudits(),
      ]);

      setStatus(st);
      setOverview(ov);
      setBaselines(bs);
      setChanges(ch);
      setDriftEvents(de);
      setRiskDrift(rd);
      setProfiles(pf);
      setRemediations(rm);
      setQueueItems(qi);
      setAudits(au);
    } catch (err) {
      console.error('[Stage 396] Error loading data:', err);
    } finally {
      setLoading(false);
    }
  }

  async function handleLoadTimeline(entityId) {
    setLoadingTimeline(true);
    try {
      const events = await getEntityTimeline(entityId);
      setTimelineEvents(events);
    } catch (err) {
      console.error('[Stage 396] Error fetching timeline:', err);
    } finally {
      setLoadingTimeline(false);
    }
  }

  async function handleVerifyRemediation(e) {
    e.preventDefault();
    if (!selectedRemediation) return;
    setVerifying(true);
    try {
      const refs = afterEvidenceInput.split(',').map((s) => s.trim()).filter(Boolean);
      await verifyRemediation(selectedRemediation.verification_id, {
        after_evidence_refs: refs,
        residual_paths_count: 0,
        remaining_exposure: 0.0,
        evaluator_notes: evaluatorNotes,
      });
      setSelectedRemediation(null);
      await loadAllData();
    } catch (err) {
      console.error('[Stage 396] Error verifying remediation:', err);
    } finally {
      setVerifying(false);
    }
  }

  async function handleRecordDecision(e) {
    e.preventDefault();
    if (!selectedQueueItem) return;
    setRecordingDecision(true);
    try {
      await recordReviewDecision(selectedQueueItem.queue_item_id, {
        decision,
        rationale,
        reviewer_id: 'operator',
      });
      setSelectedQueueItem(null);
      await loadAllData();
    } catch (err) {
      console.error('[Stage 396] Error recording decision:', err);
    } finally {
      setRecordingDecision(false);
    }
  }

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 p-6 space-y-6 overflow-y-auto">
      {/* Header with Safety Invariant Badge */}
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-4">
        <div>
          <div className="flex items-center space-x-3">
            <h1 className="text-2xl font-bold tracking-tight text-white">Continuous Exposure Monitoring</h1>
            <span className="px-2.5 py-0.5 text-xs font-semibold rounded-full bg-cyan-900/60 text-cyan-300 border border-cyan-700/50">
              Stage 396
            </span>
            <span className="px-2.5 py-0.5 text-xs font-semibold rounded-full bg-emerald-900/60 text-emerald-300 border border-emerald-700/50">
              OPERATIONAL
            </span>
          </div>
          <p className="text-sm text-slate-400 mt-1">
            Deterministic Change Detection, Scope-Aware Baselines & Attack-Path Drift Intelligence
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <div className="flex flex-col text-right">
            <span className="text-xs font-mono text-emerald-400 font-semibold">
              HZN-396-NO-UNAUTHORIZED-CONTINUOUS-SCANNING
            </span>
            <span className="text-xs text-slate-400">Strict Offline Budget: max_offline_requests_budget = 0</span>
          </div>
          <button
            onClick={loadAllData}
            className="px-3 py-1.5 text-xs font-medium rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition"
          >
            Refresh Telemetry
          </button>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex space-x-2 border-b border-slate-800">
        {[
          { id: 'overview', label: 'Overview & Diagnostics' },
          { id: 'baselines', label: `Baselines & Diff (${baselines.length})` },
          { id: 'drift', label: `Path & Risk Drift (${driftEvents.length})` },
          { id: 'remediations', label: `Remediation Verifications (${remediations.length})` },
          { id: 'queue', label: `Review Queue (${queueItems.filter((i) => i.status === 'PENDING').length})` },
          { id: 'timeline', label: 'Entity Timeline' },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => {
              setActiveTab(tab.id);
              if (tab.id === 'timeline' && timelineEvents.length === 0) {
                handleLoadTimeline(timelineEntity);
              }
            }}
            className={`px-4 py-2.5 text-xs font-medium border-b-2 transition -mb-px ${
              activeTab === tab.id
                ? 'border-cyan-500 text-cyan-400 bg-cyan-950/20'
                : 'border-transparent text-slate-400 hover:text-slate-200 hover:border-slate-700'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-20 text-slate-400 text-sm">
          Loading Stage 396 Exposure Drift Telemetry...
        </div>
      ) : (
        <>
          {/* TAB 1: OVERVIEW */}
          {activeTab === 'overview' && (
            <div className="space-y-6">
              {/* Metric KPI Cards */}
              <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
                <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl">
                  <div className="text-xs text-slate-400">Total Observations</div>
                  <div className="text-2xl font-bold text-white mt-1">{overview?.total_observations_tracked || 0}</div>
                  <div className="text-xs text-cyan-400 mt-1">Append-only ledger</div>
                </div>

                <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl">
                  <div className="text-xs text-slate-400">Active Baselines</div>
                  <div className="text-2xl font-bold text-emerald-400 mt-1">{overview?.active_baselines_count || 0}</div>
                  <div className="text-xs text-slate-400 mt-1">Scope-validated</div>
                </div>

                <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl">
                  <div className="text-xs text-slate-400">Detected Changes</div>
                  <div className="text-2xl font-bold text-amber-400 mt-1">{overview?.changes_detected_count || 0}</div>
                  <div className="text-xs text-slate-400 mt-1">12 Classifications</div>
                </div>

                <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl">
                  <div className="text-xs text-slate-400">Path Drift Events</div>
                  <div className="text-2xl font-bold text-purple-400 mt-1">{overview?.active_path_drift_events_count || 0}</div>
                  <div className="text-xs text-slate-400 mt-1">Topology & Evidence</div>
                </div>

                <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl">
                  <div className="text-xs text-slate-400">Remediations Verified</div>
                  <div className="text-2xl font-bold text-blue-400 mt-1">{overview?.remediation_verifications_count || 0}</div>
                  <div className="text-xs text-slate-400 mt-1">Evidence-backed</div>
                </div>

                <div className="bg-slate-900 border border-slate-800 p-4 rounded-xl">
                  <div className="text-xs text-slate-400">Pending Review Queue</div>
                  <div className="text-2xl font-bold text-rose-400 mt-1">{overview?.pending_queue_items_count || 0}</div>
                  <div className="text-xs text-slate-400 mt-1">Awaiting Decision</div>
                </div>
              </div>

              {/* Changes by Classification Breakdown */}
              <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl space-y-4">
                <h3 className="text-sm font-semibold text-white">Detected Changes by Classification</h3>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  {Object.entries(overview?.changes_by_classification || {}).map(([classification, count]) => (
                    <div key={classification} className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex justify-between items-center">
                      <span className="text-xs font-mono text-cyan-300">{classification}</span>
                      <span className="text-sm font-bold text-white px-2 py-0.5 rounded bg-slate-800">{count}</span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Safety Invariant & Monitoring Profile Cards */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl space-y-3">
                  <h3 className="text-sm font-semibold text-white">Continuous Monitoring Governance Invariant</h3>
                  <p className="text-xs text-slate-300 leading-relaxed">
                    Continuous monitoring in Horizon executes local offline diffs over already ingested telemetry,
                    imported vulnerability records, and authorized baseline snapshots. Active network probing or continuous
                    scanning is strictly prohibited without explicit human authorization.
                  </p>
                  <div className="flex items-center gap-2 pt-2 text-xs font-mono text-emerald-400">
                    <span className="w-2 h-2 rounded-full bg-emerald-500"></span>
                    <span>Safety Invariant HZN-396 Active & Enforced</span>
                  </div>
                </div>

                <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl space-y-3">
                  <h3 className="text-sm font-semibold text-white">Active Monitoring Profile</h3>
                  {profiles.length > 0 ? (
                    <div className="text-xs text-slate-300 space-y-1">
                      <div><strong className="text-white">Profile:</strong> {profiles[0].name}</div>
                      <div><strong className="text-white">Mode:</strong> <span className="font-mono text-cyan-300">{profiles[0].execution_mode}</span></div>
                      <div><strong className="text-white">Authorized Scopes:</strong> {profiles[0].scope_target_ids.join(', ')}</div>
                      <div><strong className="text-white">Comparison Interval:</strong> {profiles[0].comparison_interval_hours} hours</div>
                    </div>
                  ) : (
                    <div className="text-xs text-slate-500">No active monitoring profiles configured.</div>
                  )}
                </div>
              </div>
            </div>
          )}

          {/* TAB 2: BASELINES & DIFF */}
          {activeTab === 'baselines' && (
            <div className="space-y-6">
              <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl space-y-4">
                <h3 className="text-sm font-semibold text-white">Registered Scope-Bound Environment Baselines</h3>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs text-slate-300">
                    <thead className="border-b border-slate-800 text-slate-400 bg-slate-950/50">
                      <tr>
                        <th className="py-2.5 px-3">Baseline ID</th>
                        <th className="py-2.5 px-3">Version</th>
                        <th className="py-2.5 px-3">Scope Boundary</th>
                        <th className="py-2.5 px-3">Entities</th>
                        <th className="py-2.5 px-3">Observations</th>
                        <th className="py-2.5 px-3">Created At</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/60 font-mono">
                      {baselines.map((b) => (
                        <tr key={b.baseline_id} className="hover:bg-slate-800/30">
                          <td className="py-2.5 px-3 text-cyan-400 font-semibold">{b.baseline_id}</td>
                          <td className="py-2.5 px-3 text-emerald-400">{b.baseline_version}</td>
                          <td className="py-2.5 px-3 text-slate-300">{b.scope_reference.join(', ')}</td>
                          <td className="py-2.5 px-3 text-white">{b.included_entities.length}</td>
                          <td className="py-2.5 px-3 text-white">{b.included_observation_ids.length}</td>
                          <td className="py-2.5 px-3 text-slate-400">{b.creation_timestamp.substring(0, 19)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Detected Changes Diff */}
              <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl space-y-4">
                <h3 className="text-sm font-semibold text-white">Detected Environmental Changes ({changes.length})</h3>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs text-slate-300">
                    <thead className="border-b border-slate-800 text-slate-400 bg-slate-950/50">
                      <tr>
                        <th className="py-2.5 px-3">Change ID</th>
                        <th className="py-2.5 px-3">Canonical Entity</th>
                        <th className="py-2.5 px-3">Category</th>
                        <th className="py-2.5 px-3">Classification</th>
                        <th className="py-2.5 px-3">Confidence</th>
                        <th className="py-2.5 px-3">Description</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/60 font-mono">
                      {changes.map((c) => (
                        <tr key={c.change_id} className="hover:bg-slate-800/30">
                          <td className="py-2.5 px-3 text-cyan-400">{c.change_id}</td>
                          <td className="py-2.5 px-3 text-yellow-300">{c.canonical_entity_id}</td>
                          <td className="py-2.5 px-3 text-slate-400">{c.category}</td>
                          <td className="py-2.5 px-3">
                            <span
                              className={`px-2 py-0.5 rounded text-[11px] font-semibold ${
                                c.classification === 'NEWLY_OBSERVED'
                                  ? 'bg-amber-950 text-amber-300 border border-amber-800'
                                  : c.classification === 'RESOLVED'
                                  ? 'bg-emerald-950 text-emerald-300 border border-emerald-800'
                                  : c.classification === 'MODIFIED'
                                  ? 'bg-blue-950 text-blue-300 border border-blue-800'
                                  : 'bg-slate-800 text-slate-300'
                              }`}
                            >
                              {c.classification}
                            </span>
                          </td>
                          <td className="py-2.5 px-3 text-white">{(c.confidence * 100).toFixed(0)}%</td>
                          <td className="py-2.5 px-3 text-slate-300 font-sans">{c.description}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}

          {/* TAB 3: ATTACK-PATH DRIFT & RISK SHIFTS */}
          {activeTab === 'drift' && (
            <div className="space-y-6">
              {/* Path Drift Events */}
              <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl space-y-4">
                <h3 className="text-sm font-semibold text-white">Attack-Path Drift Shifts ({driftEvents.length})</h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {driftEvents.map((e) => (
                    <div key={e.drift_event_id} className="p-4 rounded-lg bg-slate-950 border border-slate-800 space-y-2">
                      <div className="flex justify-between items-center">
                        <span className="text-xs font-mono text-cyan-400 font-bold">{e.path_id}</span>
                        <span
                          className={`text-[11px] px-2 py-0.5 rounded font-semibold ${
                            e.drift_type === 'REMEDIATED_PATH'
                              ? 'bg-emerald-950 text-emerald-300 border border-emerald-800'
                              : e.drift_type === 'TOPOLOGY_DRIFT'
                              ? 'bg-amber-950 text-amber-300 border border-amber-800'
                              : 'bg-slate-800 text-slate-300'
                          }`}
                        >
                          {e.drift_type}
                        </span>
                      </div>
                      <div className="text-xs text-slate-300">{e.reassessment_reason}</div>
                      <div className="flex items-center gap-4 text-xs font-mono pt-2 text-slate-400">
                        <div>Priority Delta: <span className="text-white font-bold">{e.risk_priority_delta}</span></div>
                        <div>Reassessment: <span className={e.reassessment_required ? 'text-amber-400' : 'text-slate-400'}>{e.reassessment_required ? 'REQUIRED' : 'NONE'}</span></div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Risk Drift Records */}
              <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl space-y-4">
                <h3 className="text-sm font-semibold text-white">Longitudinal Risk Drift & Causality Breakdown</h3>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs text-slate-300">
                    <thead className="border-b border-slate-800 text-slate-400 bg-slate-950/50">
                      <tr>
                        <th className="py-2.5 px-3">Path ID</th>
                        <th className="py-2.5 px-3">Prev ARI</th>
                        <th className="py-2.5 px-3">Curr ARI</th>
                        <th className="py-2.5 px-3">Delta ARI</th>
                        <th className="py-2.5 px-3">Priority Shift</th>
                        <th className="py-2.5 px-3">Causality</th>
                        <th className="py-2.5 px-3">Drift Explanation</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/60 font-mono">
                      {riskDrift.map((r) => (
                        <tr key={r.record_id} className="hover:bg-slate-800/30">
                          <td className="py-2.5 px-3 text-cyan-400 font-semibold">{r.path_id}</td>
                          <td className="py-2.5 px-3 text-slate-400">{r.previous_risk_index.toFixed(1)}</td>
                          <td className="py-2.5 px-3 text-white font-bold">{r.current_risk_index.toFixed(1)}</td>
                          <td className={`py-2.5 px-3 font-bold ${r.risk_delta < 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                            {r.risk_delta > 0 ? `+${r.risk_delta.toFixed(1)}` : r.risk_delta.toFixed(1)}
                          </td>
                          <td className="py-2.5 px-3 text-yellow-300">
                            {r.previous_priority} → {r.current_priority}
                          </td>
                          <td className="py-2.5 px-3">
                            <span
                              className={`px-2 py-0.5 rounded text-[11px] font-semibold ${
                                r.is_environment_driven
                                  ? 'bg-blue-950 text-blue-300 border border-blue-800'
                                  : 'bg-purple-950 text-purple-300 border border-purple-800'
                              }`}
                            >
                              {r.is_environment_driven ? 'ENVIRONMENT' : 'METHODOLOGY'}
                            </span>
                          </td>
                          <td className="py-2.5 px-3 text-slate-300 font-sans">{r.drift_explanation}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}

          {/* TAB 4: DEFENSIVE REMEDIATION VERIFICATION */}
          {activeTab === 'remediations' && (
            <div className="space-y-6">
              <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl space-y-4">
                <div className="flex justify-between items-center">
                  <div>
                    <h3 className="text-sm font-semibold text-white">Remediation Verification Records</h3>
                    <p className="text-xs text-slate-400 mt-0.5">
                      User-reported completion is never treated as verified without corroborating before-and-after evidence.
                    </p>
                  </div>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs text-slate-300">
                    <thead className="border-b border-slate-800 text-slate-400 bg-slate-950/50">
                      <tr>
                        <th className="py-2.5 px-3">Verification ID</th>
                        <th className="py-2.5 px-3">Recommendation</th>
                        <th className="py-2.5 px-3">Weakness ID</th>
                        <th className="py-2.5 px-3">Lifecycle State</th>
                        <th className="py-2.5 px-3">Verified?</th>
                        <th className="py-2.5 px-3">Notes</th>
                        <th className="py-2.5 px-3">Action</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/60 font-mono">
                      {remediations.map((r) => (
                        <tr key={r.verification_id} className="hover:bg-slate-800/30">
                          <td className="py-2.5 px-3 text-cyan-400 font-semibold">{r.verification_id}</td>
                          <td className="py-2.5 px-3 text-yellow-300">{r.recommendation_id}</td>
                          <td className="py-2.5 px-3 text-slate-400">{r.original_weakness_id}</td>
                          <td className="py-2.5 px-3">
                            <span
                              className={`px-2 py-0.5 rounded text-[11px] font-semibold ${
                                r.state === 'EVIDENCE_SUPPORTED'
                                  ? 'bg-emerald-950 text-emerald-300 border border-emerald-800'
                                  : r.state === 'AWAITING_VERIFICATION'
                                  ? 'bg-amber-950 text-amber-300 border border-amber-800'
                                  : 'bg-slate-800 text-slate-300'
                              }`}
                            >
                              {r.state}
                            </span>
                          </td>
                          <td className="py-2.5 px-3 font-bold text-white">{r.is_verified ? 'YES' : 'NO'}</td>
                          <td className="py-2.5 px-3 text-slate-300 font-sans">{r.notes}</td>
                          <td className="py-2.5 px-3">
                            <button
                              onClick={() => setSelectedRemediation(r)}
                              className="px-2.5 py-1 text-[11px] rounded bg-cyan-900 hover:bg-cyan-800 text-cyan-200 transition font-sans font-medium"
                            >
                              Verify Evidence
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Verification Form Modal */}
              {selectedRemediation && (
                <div className="bg-slate-900 border border-cyan-700/60 p-5 rounded-xl space-y-4">
                  <div className="flex justify-between items-center">
                    <h4 className="text-sm font-semibold text-white">
                      Verify Remediation Evidence: {selectedRemediation.verification_id}
                    </h4>
                    <button
                      onClick={() => setSelectedRemediation(null)}
                      className="text-xs text-slate-400 hover:text-white"
                    >
                      Cancel
                    </button>
                  </div>
                  <form onSubmit={handleVerifyRemediation} className="space-y-3 text-xs">
                    <div>
                      <label className="block text-slate-300 mb-1">Post-Remediation Evidence IDs (comma-separated):</label>
                      <input
                        type="text"
                        value={afterEvidenceInput}
                        onChange={(e) => setAfterEvidenceInput(e.target.value)}
                        className="w-full bg-slate-950 border border-slate-700 rounded p-2 text-white font-mono"
                        required
                      />
                    </div>
                    <div>
                      <label className="block text-slate-300 mb-1">Evaluator Notes:</label>
                      <input
                        type="text"
                        value={evaluatorNotes}
                        onChange={(e) => setEvaluatorNotes(e.target.value)}
                        className="w-full bg-slate-950 border border-slate-700 rounded p-2 text-white"
                        required
                      />
                    </div>
                    <button
                      type="submit"
                      disabled={verifying}
                      className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white font-medium rounded transition"
                    >
                      {verifying ? 'Evaluating...' : 'Confirm Evidence Verification'}
                    </button>
                  </form>
                </div>
              )}
            </div>
          )}

          {/* TAB 5: CHANGE REVIEW QUEUE */}
          {activeTab === 'queue' && (
            <div className="space-y-6">
              <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl space-y-4">
                <h3 className="text-sm font-semibold text-white">Operator Change Review Queue ({queueItems.length} items)</h3>
                <div className="space-y-3">
                  {queueItems.map((item) => (
                    <div
                      key={item.queue_item_id}
                      className="p-4 rounded-lg bg-slate-950 border border-slate-800 flex flex-col md:flex-row justify-between items-start md:items-center gap-3"
                    >
                      <div className="space-y-1">
                        <div className="flex items-center gap-2">
                          <span className="text-xs font-mono text-cyan-400 font-bold">{item.queue_item_id}</span>
                          <span
                            className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                              item.importance === 'HIGH'
                                ? 'bg-rose-950 text-rose-300 border border-rose-800'
                                : 'bg-amber-950 text-amber-300 border border-amber-800'
                            }`}
                          >
                            {item.importance}
                          </span>
                          <span className="text-xs font-mono text-slate-400">[{item.category}]</span>
                        </div>
                        <div className="text-sm font-medium text-white">{item.title}</div>
                        <div className="text-xs text-slate-400">{item.reason_for_review}</div>
                        <div className="text-xs text-cyan-300 font-mono">Next: {item.recommended_next_step}</div>
                      </div>

                      <div className="flex items-center gap-3">
                        <span
                          className={`text-xs px-2 py-1 rounded font-semibold ${
                            item.status === 'PENDING' ? 'text-amber-400 bg-amber-950/40' : 'text-emerald-400 bg-emerald-950/40'
                          }`}
                        >
                          {item.status}
                        </span>
                        {item.status === 'PENDING' && (
                          <button
                            onClick={() => setSelectedQueueItem(item)}
                            className="px-3 py-1.5 text-xs font-medium rounded bg-cyan-900 hover:bg-cyan-800 text-cyan-200 transition"
                          >
                            Review & Decide
                          </button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Review Decision Modal */}
              {selectedQueueItem && (
                <div className="bg-slate-900 border border-cyan-700/60 p-5 rounded-xl space-y-4">
                  <div className="flex justify-between items-center">
                    <h4 className="text-sm font-semibold text-white">Record Review Decision: {selectedQueueItem.title}</h4>
                    <button onClick={() => setSelectedQueueItem(null)} className="text-xs text-slate-400 hover:text-white">
                      Cancel
                    </button>
                  </div>
                  <form onSubmit={handleRecordDecision} className="space-y-3 text-xs">
                    <div>
                      <label className="block text-slate-300 mb-1">Decision:</label>
                      <select
                        value={decision}
                        onChange={(e) => setDecision(e.target.value)}
                        className="w-full bg-slate-950 border border-slate-700 rounded p-2 text-white"
                      >
                        <option value="ACKNOWLEDGE">ACKNOWLEDGE</option>
                        <option value="DEFER">DEFER</option>
                        <option value="DISMISS_WITH_REASON">DISMISS_WITH_REASON</option>
                        <option value="CREATE_INVESTIGATION">CREATE_INVESTIGATION</option>
                        <option value="REQUEST_EVIDENCE">REQUEST_EVIDENCE</option>
                        <option value="REQUEST_REASSESSMENT">REQUEST_REASSESSMENT</option>
                      </select>
                    </div>
                    <div>
                      <label className="block text-slate-300 mb-1">Rationale / Justification:</label>
                      <input
                        type="text"
                        value={rationale}
                        onChange={(e) => setRationale(e.target.value)}
                        className="w-full bg-slate-950 border border-slate-700 rounded p-2 text-white"
                        required
                      />
                    </div>
                    <button
                      type="submit"
                      disabled={recordingDecision}
                      className="px-4 py-2 bg-cyan-600 hover:bg-cyan-500 text-white font-medium rounded transition"
                    >
                      {recordingDecision ? 'Recording...' : 'Commit Immutable Decision'}
                    </button>
                  </form>
                </div>
              )}

              {/* Audit Log */}
              {audits.length > 0 && (
                <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl space-y-4">
                  <h3 className="text-sm font-semibold text-white">Immutable Decision Audit Log</h3>
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs text-slate-300">
                      <thead className="border-b border-slate-800 text-slate-400 bg-slate-950/50">
                        <tr>
                          <th className="py-2.5 px-3">Audit ID</th>
                          <th className="py-2.5 px-3">Queue Item ID</th>
                          <th className="py-2.5 px-3">Decision</th>
                          <th className="py-2.5 px-3">Reviewer</th>
                          <th className="py-2.5 px-3">Rationale</th>
                          <th className="py-2.5 px-3">Decided At</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-800/60 font-mono">
                        {audits.map((a) => (
                          <tr key={a.audit_id} className="hover:bg-slate-800/30">
                            <td className="py-2.5 px-3 text-cyan-400">{a.audit_id}</td>
                            <td className="py-2.5 px-3 text-slate-400">{a.queue_item_id}</td>
                            <td className="py-2.5 px-3 text-emerald-400 font-bold">{a.decision}</td>
                            <td className="py-2.5 px-3 text-white">{a.reviewer_id}</td>
                            <td className="py-2.5 px-3 text-slate-300 font-sans">{a.rationale}</td>
                            <td className="py-2.5 px-3 text-slate-400">{a.decided_at.substring(0, 19)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* TAB 6: ENTITY LONGITUDINAL TIMELINE */}
          {activeTab === 'timeline' && (
            <div className="space-y-6">
              <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl space-y-4">
                <div className="flex flex-col md:flex-row gap-3 items-end">
                  <div className="flex-1">
                    <label className="block text-xs font-medium text-slate-400 mb-1">Canonical Entity ID:</label>
                    <input
                      type="text"
                      value={timelineEntity}
                      onChange={(e) => setTimelineEntity(e.target.value)}
                      className="w-full bg-slate-950 border border-slate-700 rounded px-3 py-2 text-xs text-white font-mono"
                      placeholder="e.g. SERVICE:svc-auth-broker"
                    />
                  </div>
                  <button
                    onClick={() => handleLoadTimeline(timelineEntity)}
                    disabled={loadingTimeline}
                    className="px-4 py-2 bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-medium rounded transition"
                  >
                    {loadingTimeline ? 'Loading...' : 'Query Timeline'}
                  </button>
                </div>

                <div className="border-t border-slate-800 pt-4 space-y-4">
                  <h4 className="text-xs font-semibold text-slate-300">
                    Chronological Timeline (Distinguishing Observation Time vs Ingestion Time)
                  </h4>

                  {timelineEvents.length === 0 ? (
                    <div className="text-xs text-slate-500 py-6 text-center">No timeline events found for entity.</div>
                  ) : (
                    <div className="relative pl-6 space-y-6 before:absolute before:left-2 before:top-2 before:bottom-2 before:w-0.5 before:bg-slate-800">
                      {timelineEvents.map((ev, idx) => (
                        <div key={idx} className="relative space-y-1">
                          <div className="absolute -left-6 top-1 w-2.5 h-2.5 rounded-full bg-cyan-500 ring-4 ring-slate-950"></div>
                          <div className="flex items-center gap-3">
                            <span className="text-xs font-bold font-mono text-cyan-300">
                              {ev.timestamp ? ev.timestamp.substring(0, 19) : 'N/A'} (Observed)
                            </span>
                            <span className="text-[11px] font-mono text-slate-400">
                              Ingested: {ev.ingestion_timestamp ? ev.ingestion_timestamp.substring(0, 19) : 'N/A'}
                            </span>
                            <span className="text-[10px] px-1.5 py-0.5 rounded font-mono bg-slate-800 text-slate-300">
                              {ev.event_type}
                            </span>
                          </div>
                          <div className="text-xs text-white">{ev.summary}</div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
