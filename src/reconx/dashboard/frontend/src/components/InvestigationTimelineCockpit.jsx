/**
 * Investigation Timeline Cockpit Component (Stage 371).
 *
 * Chronological, searchable, paginated research timeline with append-only
 * corrections, operation reproducibility snapshots, and research session continuity.
 *
 * Stage Identifier: HZN-371-INVESTIGATION-TIMELINE-REPRODUCIBILITY
 * Safety Invariant: HZN-371-SAFE-RESEARCH-CONTINUITY
 */

import React, { useState, useEffect, useCallback } from 'react';
import {
  fetchPaginatedTimeline,
  fetchTimelineEvent,
  recordEventCorrection,
  fetchContinuityStatus,
  resumeInvestigationSession,
  pauseInvestigationSession,
  fetchReproducibilityRecords,
  prepareOperationReplay,
} from '../api/timeline';

export default function InvestigationTimelineCockpit({
  investigationId,
  investigation,
  onInvestigationUpdated,
  onNavigateToAsset,
  onNavigateToFinding,
}) {
  // Timeline State
  const [timelinePage, setTimelinePage] = useState({ events: [], total_events: 0, offset: 0, limit: 20 });
  const [loading, setLoading] = useState(true);
  const [eventTypeFilter, setEventTypeFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [offset, setOffset] = useState(0);

  // Continuity & Reproducibility State
  const [continuity, setContinuity] = useState(null);
  const [reproRecords, setReproRecords] = useState([]);
  const [activeTab, setActiveTab] = useState('timeline'); // 'timeline' | 'reproducibility'

  // Modals
  const [selectedEvent, setSelectedEvent] = useState(null);
  const [correctionTarget, setCorrectionTarget] = useState(null);
  const [correctionSummary, setCorrectionSummary] = useState('');
  const [correctionRationale, setCorrectionRationale] = useState('');
  const [replayModalRecord, setReplayModalRecord] = useState(null);
  const [operatorConfirmedScope, setOperatorConfirmedScope] = useState(false);
  const [replayResult, setReplayResult] = useState(null);
  const [actionError, setActionError] = useState(null);
  const [actionSuccess, setActionSuccess] = useState(null);

  const loadData = useCallback(async () => {
    if (!investigationId) return;
    setLoading(true);
    setActionError(null);
    try {
      const [tlRes, contRes, reproRes] = await Promise.all([
        fetchPaginatedTimeline(investigationId, {
          eventType: eventTypeFilter || undefined,
          status: statusFilter || undefined,
          search: searchQuery || undefined,
          limit: 20,
          offset,
        }),
        fetchContinuityStatus(investigationId),
        fetchReproducibilityRecords(investigationId),
      ]);

      setTimelinePage(tlRes || { events: [], total_events: 0, offset: 0, limit: 20 });
      setContinuity(contRes);
      setReproRecords(reproRes || []);
    } catch (err) {
      setActionError(err.message || 'Failed to load timeline data');
    } finally {
      setLoading(false);
    }
  }, [investigationId, eventTypeFilter, statusFilter, searchQuery, offset]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  // Handle Session Resume/Pause
  const handleToggleSession = async () => {
    if (!continuity) return;
    try {
      if (continuity.lifecycle_status === 'PAUSED') {
        await resumeInvestigationSession(investigationId, 'Resuming research session from cockpit.');
        setActionSuccess('Research session resumed.');
      } else {
        await pauseInvestigationSession(investigationId, 'Research session paused by operator.');
        setActionSuccess('Research session paused.');
      }
      if (onInvestigationUpdated) onInvestigationUpdated();
      loadData();
    } catch (err) {
      setActionError(err.message || 'Failed to update session state');
    }
  };

  // Submit Event Correction
  const handleSubmitCorrection = async (e) => {
    e.preventDefault();
    if (!correctionTarget) return;
    try {
      await recordEventCorrection(investigationId, correctionTarget.id, {
        summary: correctionSummary,
        rationale: correctionRationale,
        actor: 'Operator',
      });
      setActionSuccess(`Recorded correction for event ${correctionTarget.id}`);
      setCorrectionTarget(null);
      setCorrectionSummary('');
      setCorrectionRationale('');
      loadData();
    } catch (err) {
      setActionError(err.message || 'Failed to record correction');
    }
  };

  // Prepare Replay
  const handlePrepareReplay = async () => {
    if (!replayModalRecord) return;
    setActionError(null);
    setReplayResult(null);
    try {
      const res = await prepareOperationReplay(investigationId, replayModalRecord.operation_id, {
        operatorConfirmedScope,
      });
      setReplayResult(res);
      if (res.is_valid_for_replay) {
        setActionSuccess(`Replay pre-flight passed for operation ${replayModalRecord.operation_id}. Ready for execution.`);
      } else {
        setActionError(`Replay check rejected: ${res.scope_validation_message}`);
      }
    } catch (err) {
      setActionError(err.message || 'Failed to validate replay');
    }
  };

  // Status Badge Helper
  const getStatusBadge = (status) => {
    const s = String(status || '').toUpperCase();
    if (s.includes('SUCCESS') || s === 'COMPLETED' || s === 'ACTIVE') {
      return <span className="px-2 py-0.5 text-xs rounded bg-emerald-950/80 text-emerald-400 border border-emerald-800/60 font-mono">SUCCESS</span>;
    }
    if (s.includes('FAIL') || s === 'INTERRUPTED') {
      return <span className="px-2 py-0.5 text-xs rounded bg-rose-950/80 text-rose-400 border border-rose-800/60 font-mono">{s}</span>;
    }
    if (s === 'PAUSED' || s === 'AWAITING_VALIDATION') {
      return <span className="px-2 py-0.5 text-xs rounded bg-amber-950/80 text-amber-400 border border-amber-800/60 font-mono">{s}</span>;
    }
    return <span className="px-2 py-0.5 text-xs rounded bg-slate-800 text-slate-300 border border-slate-700 font-mono">{s || 'RECORDED'}</span>;
  };

  return (
    <div className="space-y-6">
      {/* 1. Continuity Health Banner */}
      <div className="bg-slate-900/90 border border-slate-800 rounded-lg p-4 flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className={`w-3 h-3 rounded-full ${continuity?.lifecycle_status === 'PAUSED' ? 'bg-amber-400 animate-pulse' : 'bg-emerald-400'}`} />
          <div>
            <div className="flex items-center gap-2">
              <span className="font-semibold text-slate-200">Session Continuity</span>
              <span className="text-xs px-2 py-0.5 rounded bg-slate-800 border border-slate-700 text-slate-300 font-mono">
                {continuity?.lifecycle_status || investigation?.status || 'ACTIVE'}
              </span>
              {continuity?.interrupted_operations?.length > 0 && (
                <span className="text-xs px-2 py-0.5 rounded bg-rose-950 text-rose-300 border border-rose-800 font-mono">
                  {continuity.interrupted_operations.length} Interrupted Ops
                </span>
              )}
            </div>
            <p className="text-xs text-slate-400 mt-0.5">
              Append-only audit trail • {timelinePage.total_events} events • Reproducible local cockpit (Budget = 0)
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 self-end md:self-auto">
          <button
            onClick={handleToggleSession}
            className={`px-3 py-1.5 text-xs font-medium rounded border transition ${
              continuity?.lifecycle_status === 'PAUSED'
                ? 'bg-emerald-600 hover:bg-emerald-500 border-emerald-500 text-white'
                : 'bg-amber-900/40 hover:bg-amber-900/70 border-amber-700 text-amber-200'
            }`}
          >
            {continuity?.lifecycle_status === 'PAUSED' ? '▶ Resume Session' : '⏸ Pause Session'}
          </button>
          <button
            onClick={() => loadData()}
            className="px-3 py-1.5 text-xs font-medium rounded border border-slate-700 bg-slate-800 hover:bg-slate-700 text-slate-300 transition"
          >
            ⟳ Refresh
          </button>
        </div>
      </div>

      {/* Notifications */}
      {actionSuccess && (
        <div className="p-3 bg-emerald-950/80 border border-emerald-700 text-emerald-200 rounded text-xs flex justify-between items-center">
          <span>✓ {actionSuccess}</span>
          <button onClick={() => setActionSuccess(null)} className="text-emerald-400 font-bold ml-2">×</button>
        </div>
      )}
      {actionError && (
        <div className="p-3 bg-rose-950/80 border border-rose-700 text-rose-200 rounded text-xs flex justify-between items-center">
          <span>⚠ {actionError}</span>
          <button onClick={() => setActionError(null)} className="text-rose-400 font-bold ml-2">×</button>
        </div>
      )}

      {/* 2. Sub-Tab Switcher */}
      <div className="flex border-b border-slate-800 gap-4">
        <button
          onClick={() => setActiveTab('timeline')}
          className={`pb-2 text-sm font-medium border-b-2 transition ${
            activeTab === 'timeline'
              ? 'border-cyan-500 text-cyan-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          Chronological Activity ({timelinePage.total_events})
        </button>
        <button
          onClick={() => setActiveTab('reproducibility')}
          className={`pb-2 text-sm font-medium border-b-2 transition ${
            activeTab === 'reproducibility'
              ? 'border-cyan-500 text-cyan-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          Operation Reproducibility ({reproRecords.length})
        </button>
      </div>

      {/* 3. TAB 1: Chronological Timeline */}
      {activeTab === 'timeline' && (
        <div className="space-y-4">
          {/* Filter Bar */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-3 bg-slate-900/60 p-3 rounded border border-slate-800 text-xs">
            <div>
              <label className="block text-slate-400 mb-1">Search Events</label>
              <input
                type="text"
                placeholder="Search summary or details..."
                value={searchQuery}
                onChange={(e) => { setSearchQuery(e.target.value); setOffset(0); }}
                className="w-full bg-slate-950 border border-slate-700 rounded px-2.5 py-1 text-slate-200 placeholder-slate-500 focus:outline-none focus:border-cyan-500"
              />
            </div>
            <div>
              <label className="block text-slate-400 mb-1">Event Classification</label>
              <select
                value={eventTypeFilter}
                onChange={(e) => { setEventTypeFilter(e.target.value); setOffset(0); }}
                className="w-full bg-slate-950 border border-slate-700 rounded px-2.5 py-1 text-slate-200 focus:outline-none focus:border-cyan-500"
              >
                <option value="">All Categories</option>
                <option value="OPERATION_COMPLETED">Operations</option>
                <option value="ASSET_LINKED">Asset Activity</option>
                <option value="FINDING_LINKED">Findings</option>
                <option value="EVIDENCE_CAPTURED">Evidence</option>
                <option value="RESEARCH_NOTE_ADDED">Research Notes</option>
                <option value="INVESTIGATION_STATUS_CHANGED">Lifecycle</option>
                <option value="EVENT_CORRECTION_RECORDED">Corrections</option>
              </select>
            </div>
            <div>
              <label className="block text-slate-400 mb-1">Execution Status</label>
              <select
                value={statusFilter}
                onChange={(e) => { setStatusFilter(e.target.value); setOffset(0); }}
                className="w-full bg-slate-950 border border-slate-700 rounded px-2.5 py-1 text-slate-200 focus:outline-none focus:border-cyan-500"
              >
                <option value="">All Statuses</option>
                <option value="COMPLETED_SUCCESS">Success</option>
                <option value="FAILED">Failed</option>
                <option value="INTERRUPTED">Interrupted</option>
                <option value="RUNNING">In Progress</option>
              </select>
            </div>
            <div className="flex items-end">
              <button
                onClick={() => { setSearchQuery(''); setEventTypeFilter(''); setStatusFilter(''); setOffset(0); }}
                className="w-full py-1 text-slate-400 hover:text-slate-200 bg-slate-800 rounded border border-slate-700 hover:bg-slate-700 transition"
              >
                Reset Filters
              </button>
            </div>
          </div>

          {/* Timeline Event List */}
          {loading ? (
            <div className="py-12 text-center text-slate-500 text-sm">Loading research timeline...</div>
          ) : timelinePage.events.length === 0 ? (
            <div className="py-12 text-center border border-dashed border-slate-800 rounded-lg text-slate-500 text-sm">
              No timeline events match the selected criteria.
            </div>
          ) : (
            <div className="space-y-3">
              {timelinePage.events.map((ev) => {
                const isSuperseded = Boolean(ev.superseded_by_event_id);
                const isCorrection = Boolean(ev.correction_of_event_id);

                return (
                  <div
                    key={ev.id}
                    className={`p-4 rounded-lg border transition ${
                      isSuperseded
                        ? 'bg-slate-900/30 border-slate-800/60 opacity-60'
                        : isCorrection
                        ? 'bg-amber-950/20 border-amber-800/40'
                        : 'bg-slate-900/70 border-slate-800 hover:border-slate-700'
                    }`}
                  >
                    <div className="flex flex-col md:flex-row md:items-center justify-between gap-2">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="font-mono text-xs text-cyan-400 font-medium">{ev.id}</span>
                        <span className="px-2 py-0.5 text-xs rounded bg-slate-800 text-slate-300 border border-slate-700">
                          {ev.event_type}
                        </span>
                        {getStatusBadge(ev.status)}
                        {isSuperseded && (
                          <span className="px-2 py-0.5 text-xs rounded bg-rose-950/60 text-rose-400 border border-rose-900">
                            Superseded by {ev.superseded_by_event_id}
                          </span>
                        )}
                        {isCorrection && (
                          <span className="px-2 py-0.5 text-xs rounded bg-amber-900/60 text-amber-300 border border-amber-800">
                            Correction Record
                          </span>
                        )}
                      </div>
                      <div className="text-xs text-slate-500 font-mono">
                        {ev.occurred_at ? ev.occurred_at.slice(0, 19).replace('T', ' ') : ''} UTC
                      </div>
                    </div>

                    <div className="mt-2 text-sm text-slate-200">
                      <p className={isSuperseded ? 'line-through text-slate-400' : ''}>{ev.summary}</p>
                    </div>

                    {/* Metadata & Linked Entity Pills */}
                    <div className="mt-3 flex items-center gap-2 flex-wrap text-xs">
                      {ev.source_capability_id && (
                        <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-400 border border-slate-700">
                          Cap: {ev.source_capability_id}
                        </span>
                      )}
                      {ev.operation_id && (
                        <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-400 border border-slate-700">
                          Op: {ev.operation_id}
                        </span>
                      )}
                      {ev.asset_id && (
                        <button
                          onClick={() => onNavigateToAsset && onNavigateToAsset(ev.asset_id)}
                          className="px-2 py-0.5 rounded bg-blue-950 text-blue-300 border border-blue-800 hover:underline"
                        >
                          Asset: {ev.asset_id}
                        </button>
                      )}
                      {ev.finding_id && (
                        <button
                          onClick={() => onNavigateToFinding && onNavigateToFinding(ev.finding_id)}
                          className="px-2 py-0.5 rounded bg-purple-950 text-purple-300 border border-purple-800 hover:underline"
                        >
                          Finding: {ev.finding_id}
                        </button>
                      )}
                      {ev.evidence_ids?.length > 0 && (
                        <span className="px-2 py-0.5 rounded bg-emerald-950 text-emerald-300 border border-emerald-800">
                          Evidence: {ev.evidence_ids.length} SHA-256 artifacts
                        </span>
                      )}

                      <div className="ml-auto flex items-center gap-2">
                        {!isSuperseded && !isCorrection && (
                          <button
                            onClick={() => {
                              setCorrectionTarget(ev);
                              setCorrectionSummary(`Correction for ${ev.id}: `);
                              setCorrectionRationale('');
                            }}
                            className="text-xs text-amber-400 hover:text-amber-300 hover:underline"
                          >
                            Correct
                          </button>
                        )}
                        <button
                          onClick={() => setSelectedEvent(ev)}
                          className="text-xs text-cyan-400 hover:text-cyan-300 hover:underline"
                        >
                          Inspect Details →
                        </button>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}

          {/* Bounded Pagination Controls */}
          {timelinePage.total_events > 0 && (
            <div className="flex items-center justify-between text-xs text-slate-400 border-t border-slate-800 pt-3">
              <span>
                Showing {timelinePage.offset + 1} to{' '}
                {Math.min(timelinePage.offset + timelinePage.limit, timelinePage.total_events)} of{' '}
                {timelinePage.total_events} events
              </span>
              <div className="flex gap-2">
                <button
                  disabled={offset <= 0}
                  onClick={() => setOffset(Math.max(0, offset - timelinePage.limit))}
                  className="px-3 py-1 rounded bg-slate-800 border border-slate-700 disabled:opacity-40 hover:bg-slate-700 text-slate-200 transition"
                >
                  Previous
                </button>
                <button
                  disabled={!timelinePage.has_more}
                  onClick={() => setOffset(offset + timelinePage.limit)}
                  className="px-3 py-1 rounded bg-slate-800 border border-slate-700 disabled:opacity-40 hover:bg-slate-700 text-slate-200 transition"
                >
                  Next
                </button>
              </div>
            </div>
          )}
        </div>
      )}

      {/* 4. TAB 2: Operation Reproducibility */}
      {activeTab === 'reproducibility' && (
        <div className="space-y-4">
          <div className="text-xs text-slate-400 bg-slate-900/50 p-3 rounded border border-slate-800">
            <strong>Reproducibility Assurance:</strong> Captures sanitized configuration fingerprints,
            parameter snapshots, and tool versions for every executed operation. Replays require explicit scope re-validation.
          </div>

          {reproRecords.length === 0 ? (
            <div className="py-12 text-center border border-dashed border-slate-800 rounded text-slate-500 text-sm">
              No operation reproducibility records captured for this investigation.
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {reproRecords.map((rec) => (
                <div key={rec.reproducibility_id} className="bg-slate-900/80 border border-slate-800 rounded-lg p-4 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-xs text-cyan-400 font-semibold">{rec.operation_id}</span>
                    <span
                      className={`text-xs px-2 py-0.5 rounded font-mono border ${
                        rec.reproducibility_status === 'REPRODUCIBLE'
                          ? 'bg-emerald-950 text-emerald-300 border-emerald-800'
                          : rec.reproducibility_status === 'HISTORICAL_ONLY'
                          ? 'bg-slate-800 text-slate-300 border-slate-700'
                          : 'bg-amber-950 text-amber-300 border-amber-800'
                      }`}
                    >
                      {rec.reproducibility_status}
                    </span>
                  </div>

                  <div className="text-xs text-slate-300 space-y-1">
                    <div>
                      <span className="text-slate-500">Capability:</span> {rec.capability_id} (v{rec.capability_version})
                    </div>
                    <div>
                      <span className="text-slate-500">Target Host:</span> {rec.target_host || 'localhost'}
                    </div>
                    <div>
                      <span className="text-slate-500">Fingerprint:</span>{' '}
                      <span className="font-mono text-slate-400">{rec.configuration_fingerprint.slice(0, 16)}...</span>
                    </div>
                  </div>

                  {rec.limitations_notes?.length > 0 && (
                    <div className="bg-slate-950 p-2 rounded text-xs text-slate-400 space-y-1 border border-slate-800/60">
                      <div className="font-semibold text-slate-300">Environmental Notes:</div>
                      {rec.limitations_notes.map((n, i) => (
                        <div key={i} className="text-slate-400">• {n}</div>
                      ))}
                    </div>
                  )}

                  <div className="pt-2 border-t border-slate-800/80 flex items-center justify-between">
                    <span className="text-xs text-slate-500">
                      Findings: {rec.findings_count} • Evidence: {rec.result_evidence_refs?.length || 0}
                    </span>
                    <button
                      onClick={() => {
                        setReplayModalRecord(rec);
                        setOperatorConfirmedScope(false);
                        setReplayResult(null);
                      }}
                      className="px-3 py-1 text-xs rounded bg-cyan-900/40 hover:bg-cyan-800/60 border border-cyan-700 text-cyan-200 font-medium transition"
                    >
                      Prepare Replay →
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* MODAL 1: Inspect Event Details */}
      {selectedEvent && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-700 rounded-lg max-w-2xl w-full p-6 space-y-4 max-h-[85vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="font-semibold text-slate-200 text-base">Timeline Event Details</h3>
              <button
                onClick={() => setSelectedEvent(null)}
                className="text-slate-400 hover:text-slate-200 text-xl font-bold"
              >
                ×
              </button>
            </div>

            <div className="grid grid-cols-2 gap-2 text-xs">
              <div><span className="text-slate-500">Event ID:</span> <span className="font-mono text-cyan-400">{selectedEvent.id}</span></div>
              <div><span className="text-slate-500">Type:</span> <span className="text-slate-300">{selectedEvent.event_type}</span></div>
              <div><span className="text-slate-500">Occurred:</span> <span className="text-slate-300">{selectedEvent.occurred_at}</span></div>
              <div><span className="text-slate-500">Recorded:</span> <span className="text-slate-300">{selectedEvent.recorded_at}</span></div>
              <div><span className="text-slate-500">Provenance:</span> <span className="text-slate-300">{selectedEvent.provenance}</span></div>
              <div><span className="text-slate-500">Status:</span> <span className="text-slate-300">{selectedEvent.status || 'N/A'}</span></div>
            </div>

            <div>
              <label className="text-xs text-slate-500 block mb-1">Redacted Summary</label>
              <div className="p-2.5 bg-slate-950 border border-slate-800 rounded text-xs text-slate-200">
                {selectedEvent.summary}
              </div>
            </div>

            <div>
              <label className="text-xs text-slate-500 block mb-1">Structured Details (Sanitized)</label>
              <pre className="p-3 bg-slate-950 border border-slate-800 rounded text-xs text-slate-300 font-mono overflow-x-auto max-h-48">
                {JSON.stringify(selectedEvent.details, null, 2)}
              </pre>
            </div>

            <div className="flex justify-end pt-2">
              <button
                onClick={() => setSelectedEvent(null)}
                className="px-4 py-1.5 text-xs rounded bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {/* MODAL 2: Event Correction */}
      {correctionTarget && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <form onSubmit={handleSubmitCorrection} className="bg-slate-900 border border-slate-700 rounded-lg max-w-lg w-full p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="font-semibold text-slate-200 text-base">Record Append-Only Correction</h3>
              <button
                type="button"
                onClick={() => setCorrectionTarget(null)}
                className="text-slate-400 hover:text-slate-200 text-xl font-bold"
              >
                ×
              </button>
            </div>

            <p className="text-xs text-slate-400">
              Target Event: <span className="font-mono text-cyan-400">{correctionTarget.id}</span>
              <br />
              Corrections supersede prior events without rewriting historical logs.
            </p>

            <div>
              <label className="block text-xs text-slate-400 mb-1">Correction Summary</label>
              <input
                type="text"
                required
                value={correctionSummary}
                onChange={(e) => setCorrectionSummary(e.target.value)}
                className="w-full bg-slate-950 border border-slate-700 rounded px-3 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-cyan-500"
              />
            </div>

            <div>
              <label className="block text-xs text-slate-400 mb-1">Justification Rationale (min 5 chars)</label>
              <textarea
                required
                rows={3}
                placeholder="Explain why the original record was erroneous..."
                value={correctionRationale}
                onChange={(e) => setCorrectionRationale(e.target.value)}
                className="w-full bg-slate-950 border border-slate-700 rounded px-3 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-cyan-500"
              />
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setCorrectionTarget(null)}
                className="px-4 py-1.5 text-xs rounded bg-slate-800 text-slate-300 border border-slate-700 hover:bg-slate-700"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="px-4 py-1.5 text-xs rounded bg-amber-600 hover:bg-amber-500 text-white font-medium"
              >
                Record Correction
              </button>
            </div>
          </form>
        </div>
      )}

      {/* MODAL 3: Prepare Replay */}
      {replayModalRecord && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-700 rounded-lg max-w-xl w-full p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="font-semibold text-slate-200 text-base">Operation Replay Pre-Flight</h3>
              <button
                onClick={() => setReplayModalRecord(null)}
                className="text-slate-400 hover:text-slate-200 text-xl font-bold"
              >
                ×
              </button>
            </div>

            <div className="text-xs text-slate-300 space-y-1">
              <div><span className="text-slate-500">Operation:</span> <span className="font-mono text-cyan-400">{replayModalRecord.operation_id}</span></div>
              <div><span className="text-slate-500">Capability:</span> {replayModalRecord.capability_id}</div>
              <div><span className="text-slate-500">Target:</span> {replayModalRecord.target_host || 'localhost'}</div>
            </div>

            <div className="bg-slate-950 p-3 rounded border border-slate-800 text-xs text-slate-400">
              <strong>Safety Invariant:</strong> Replays are never executed automatically. Horizon validates target scope,
              enforces zero offline requests, and requires operator confirmation before dispatching.
            </div>

            <label className="flex items-center gap-2 text-xs text-slate-200 cursor-pointer pt-2">
              <input
                type="checkbox"
                checked={operatorConfirmedScope}
                onChange={(e) => setOperatorConfirmedScope(e.target.checked)}
                className="rounded bg-slate-950 border-slate-700 text-cyan-500 focus:ring-0"
              />
              <span>I confirm that target <strong>{replayModalRecord.target_host || 'localhost'}</strong> is in authorized local research scope.</span>
            </label>

            {replayResult && (
              <div className={`p-3 rounded text-xs border ${
                replayResult.is_valid_for_replay
                  ? 'bg-emerald-950/80 border-emerald-700 text-emerald-200'
                  : 'bg-rose-950/80 border-rose-700 text-rose-200'
              }`}>
                <div className="font-semibold">{replayResult.scope_validation_message}</div>
                {replayResult.preparation_notes?.map((n, i) => (
                  <div key={i} className="text-slate-400 mt-1">• {n}</div>
                ))}
              </div>
            )}

            <div className="flex justify-end gap-2 pt-3 border-t border-slate-800">
              <button
                onClick={() => setReplayModalRecord(null)}
                className="px-4 py-1.5 text-xs rounded bg-slate-800 text-slate-300 border border-slate-700 hover:bg-slate-700"
              >
                Close
              </button>
              <button
                onClick={handlePrepareReplay}
                className="px-4 py-1.5 text-xs rounded bg-cyan-600 hover:bg-cyan-500 text-white font-medium"
              >
                Validate Scope & Prepare Replay
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
