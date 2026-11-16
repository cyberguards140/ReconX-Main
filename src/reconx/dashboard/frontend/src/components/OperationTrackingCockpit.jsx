import React, { useState, useEffect } from 'react';
import {
  Activity,
  Play,
  CheckCircle,
  XCircle,
  AlertTriangle,
  Clock,
  RotateCcw,
  RefreshCw,
  Search,
  Filter,
  Eye,
  StopCircle,
  HelpCircle,
  Shield,
  Layers,
  ChevronRight,
  ChevronDown,
  FileText,
  AlertOctagon,
  LifeBuoy,
} from 'lucide-react';
import {
  listOperations,
  getOperation,
  getOperationEvents,
  requestCancellation,
  assessOperationRecovery,
  reconcileOperation,
  getStage379Status,
} from '../api/operationTracking';

export default function OperationTrackingCockpit({ planId, investigationId, onOperationUpdated }) {
  const [operations, setOperations] = useState([]);
  const [totalCount, setTotalCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [selectedOperation, setSelectedOperation] = useState(null);
  const [events, setEvents] = useState([]);
  const [recoveryAssessment, setRecoveryAssessment] = useState(null);
  const [loadingAssessment, setLoadingAssessment] = useState(false);
  const [statusDiagnostics, setStatusDiagnostics] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [stateFilter, setStateFilter] = useState('');
  const [autoRefresh, setAutoRefresh] = useState(true);

  // Cancellation modal state
  const [cancellingOpId, setCancellingOpId] = useState(null);
  const [cancelReason, setCancelReason] = useState('Researcher cancellation request');
  const [cancelling, setCancelling] = useState(false);

  // Reconciliation modal state
  const [reconcilingOpId, setReconcilingOpId] = useState(null);
  const [reconcileTarget, setReconcileTarget] = useState('TIMED_OUT');
  const [reconcileReason, setReconcileReason] = useState('Operation timed out without terminal heartbeat');
  const [reconciling, setReconciling] = useState(false);

  useEffect(() => {
    loadOperations();
    loadDiagnostics();
  }, [planId, investigationId, stateFilter]);

  useEffect(() => {
    if (!autoRefresh) return;
    const interval = setInterval(() => {
      loadOperations(false);
    }, 5000);
    return () => clearInterval(interval);
  }, [autoRefresh, planId, investigationId, stateFilter]);

  const loadDiagnostics = async () => {
    try {
      const res = await getStage379Status();
      setStatusDiagnostics(res?.diagnostics || null);
    } catch (err) {
      console.warn('Diagnostics load failed:', err);
    }
  };

  const loadOperations = async (showLoading = true) => {
    if (showLoading) setLoading(true);
    try {
      const res = await listOperations({
        planId: planId || undefined,
        investigationId: investigationId || undefined,
        state: stateFilter || undefined,
        limit: 100,
      });
      setOperations(res?.operations || []);
      setTotalCount(res?.total || 0);
    } catch (err) {
      console.error('Failed to load operations:', err);
    } finally {
      if (showLoading) setLoading(false);
    }
  };

  const handleSelectOperation = async (op) => {
    setSelectedOperation(op);
    setRecoveryAssessment(null);
    try {
      const auditEvts = await getOperationEvents(op.operation_id);
      setEvents(auditEvts || []);
    } catch (err) {
      console.warn('Failed to load events:', err);
      setEvents(op.events || []);
    }
  };

  const handleAssessRecovery = async (opId) => {
    setLoadingAssessment(true);
    try {
      const assessment = await assessOperationRecovery(opId);
      setRecoveryAssessment(assessment);
    } catch (err) {
      console.error('Recovery assessment failed:', err);
    } finally {
      setLoadingAssessment(false);
    }
  };

  const handleConfirmCancel = async () => {
    if (!cancellingOpId) return;
    setCancelling(true);
    try {
      await requestCancellation(cancellingOpId, {
        reason: cancelReason,
        cancelledBy: 'RESEARCHER_COCKPIT',
      });
      setCancellingOpId(null);
      await loadOperations(false);
      if (selectedOperation?.operation_id === cancellingOpId) {
        const refreshed = await getOperation(cancellingOpId);
        setSelectedOperation(refreshed);
      }
      if (onOperationUpdated) onOperationUpdated();
    } catch (err) {
      console.error('Cancellation failed:', err);
    } finally {
      setCancelling(false);
    }
  };

  const handleConfirmReconcile = async () => {
    if (!reconcilingOpId) return;
    setReconciling(true);
    try {
      await reconcileOperation(reconcilingOpId, {
        targetState: reconcileTarget,
        reason: reconcileReason,
        actor: 'RESEARCHER_COCKPIT',
      });
      setReconcilingOpId(null);
      await loadOperations(false);
      if (selectedOperation?.operation_id === reconcilingOpId) {
        const refreshed = await getOperation(reconcilingOpId);
        setSelectedOperation(refreshed);
      }
      if (onOperationUpdated) onOperationUpdated();
    } catch (err) {
      console.error('Reconciliation failed:', err);
    } finally {
      setReconciling(false);
    }
  };

  const filteredOps = operations.filter((op) => {
    if (!searchQuery) return true;
    const q = searchQuery.toLowerCase();
    return (
      op.operation_id.toLowerCase().includes(q) ||
      op.capability_id.toLowerCase().includes(q) ||
      op.operation_type.toLowerCase().includes(q) ||
      (op.target_asset && op.target_asset.toLowerCase().includes(q))
    );
  });

  const getStateBadge = (state) => {
    switch (state) {
      case 'SUCCEEDED':
        return <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-semibold bg-emerald-950/80 text-emerald-400 border border-emerald-800"><CheckCircle className="w-3 h-3" /> SUCCEEDED</span>;
      case 'RUNNING':
        return <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-semibold bg-blue-950/80 text-blue-400 border border-blue-800 animate-pulse"><Activity className="w-3 h-3" /> RUNNING</span>;
      case 'ACCEPTED':
      case 'QUEUED':
        return <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-semibold bg-cyan-950/80 text-cyan-400 border border-cyan-800"><Clock className="w-3 h-3" /> {state}</span>;
      case 'CANCEL_REQUESTED':
        return <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-semibold bg-amber-950/80 text-amber-400 border border-amber-800"><AlertTriangle className="w-3 h-3" /> CANCEL_REQ</span>;
      case 'CANCELLED':
        return <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-semibold bg-zinc-800 text-zinc-400 border border-zinc-700"><StopCircle className="w-3 h-3" /> CANCELLED</span>;
      case 'FAILED':
      case 'REJECTED':
        return <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-semibold bg-rose-950/80 text-rose-400 border border-rose-800"><XCircle className="w-3 h-3" /> {state}</span>;
      case 'TIMED_OUT':
      case 'INTERRUPTED':
        return <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-semibold bg-orange-950/80 text-orange-400 border border-orange-800"><AlertOctagon className="w-3 h-3" /> {state}</span>;
      default:
        return <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-semibold bg-zinc-800 text-zinc-300 border border-zinc-700">{state}</span>;
    }
  };

  return (
    <div className="flex flex-col h-full bg-zinc-950 text-zinc-100 p-4 space-y-4">
      {/* Top Banner & Telemetry Header */}
      <div className="flex flex-wrap items-center justify-between gap-4 p-4 rounded-lg bg-zinc-900 border border-zinc-800">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-md bg-indigo-950/60 text-indigo-400 border border-indigo-800">
            <Activity className="w-6 h-6" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-lg font-bold text-white tracking-wide">Operation Observability & Lifecycle Tracking</h2>
              <span className="text-xs px-2 py-0.5 rounded bg-indigo-900/60 text-indigo-300 border border-indigo-700 font-mono">
                Stage 379
              </span>
            </div>
            <p className="text-xs text-zinc-400 mt-0.5">
              Invariant: <span className="text-indigo-300 font-mono">HZN-379-RECOVERY-RETRY-SEPARATION</span> (Tracking != Execution Permission)
            </p>
          </div>
        </div>

        {/* Telemetry counters */}
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-4 text-xs bg-zinc-950 px-3 py-2 rounded-md border border-zinc-800">
            <div>
              <span className="text-zinc-500 block">Total</span>
              <span className="font-semibold text-zinc-200">{statusDiagnostics?.total_operations ?? totalCount}</span>
            </div>
            <div className="h-6 w-px bg-zinc-800" />
            <div>
              <span className="text-zinc-500 block">Active</span>
              <span className="font-semibold text-blue-400">{statusDiagnostics?.active_operations ?? 0}</span>
            </div>
            <div className="h-6 w-px bg-zinc-800" />
            <div>
              <span className="text-zinc-500 block">Terminal</span>
              <span className="font-semibold text-emerald-400">{statusDiagnostics?.terminal_operations ?? 0}</span>
            </div>
            <div className="h-6 w-px bg-zinc-800" />
            <div>
              <span className="text-zinc-500 block">Stale</span>
              <span className={`font-semibold ${statusDiagnostics?.stale_operations ? 'text-amber-400' : 'text-zinc-400'}`}>
                {statusDiagnostics?.stale_operations ?? 0}
              </span>
            </div>
          </div>

          <button
            onClick={() => loadOperations(true)}
            className="p-2 rounded bg-zinc-800 hover:bg-zinc-700 text-zinc-300 transition"
            title="Refresh operations"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {/* Main Workspace Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 flex-1 min-h-0">
        {/* Left Column: Operation List (2 cols) */}
        <div className="lg:col-span-2 flex flex-col bg-zinc-900 border border-zinc-800 rounded-lg overflow-hidden">
          {/* Controls Bar */}
          <div className="flex items-center justify-between p-3 border-b border-zinc-800 bg-zinc-900/80 gap-3">
            <div className="flex items-center gap-2 flex-1 max-w-sm">
              <Search className="w-4 h-4 text-zinc-400" />
              <input
                type="text"
                placeholder="Filter by ID, capability, asset..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full bg-zinc-950 border border-zinc-800 rounded px-2.5 py-1 text-xs text-zinc-200 placeholder-zinc-500 focus:outline-none focus:border-indigo-600"
              />
            </div>

            <div className="flex items-center gap-2">
              <select
                value={stateFilter}
                onChange={(e) => setStateFilter(e.target.value)}
                className="bg-zinc-950 border border-zinc-800 rounded px-2 py-1 text-xs text-zinc-300 focus:outline-none"
              >
                <option value="">All States</option>
                <option value="RUNNING">RUNNING</option>
                <option value="SUCCEEDED">SUCCEEDED</option>
                <option value="FAILED">FAILED</option>
                <option value="CANCELLED">CANCELLED</option>
                <option value="TIMED_OUT">TIMED_OUT</option>
                <option value="INTERRUPTED">INTERRUPTED</option>
              </select>

              <label className="flex items-center gap-1.5 text-xs text-zinc-400 cursor-pointer">
                <input
                  type="checkbox"
                  checked={autoRefresh}
                  onChange={(e) => setAutoRefresh(e.target.checked)}
                  className="rounded bg-zinc-950 border-zinc-800 text-indigo-600 focus:ring-0"
                />
                Auto (5s)
              </label>
            </div>
          </div>

          {/* Table Container */}
          <div className="flex-1 overflow-auto">
            {loading && operations.length === 0 ? (
              <div className="p-8 text-center text-xs text-zinc-500">Loading operations telemetry...</div>
            ) : filteredOps.length === 0 ? (
              <div className="p-8 text-center text-xs text-zinc-500">No matching operations tracked.</div>
            ) : (
              <table className="w-full text-left text-xs">
                <thead className="bg-zinc-950/60 text-zinc-400 uppercase font-mono text-[10px] border-b border-zinc-800 sticky top-0">
                  <tr>
                    <th className="px-3 py-2">Operation ID / Target</th>
                    <th className="px-3 py-2">Capability</th>
                    <th className="px-3 py-2">State</th>
                    <th className="px-3 py-2">Progress / Phase</th>
                    <th className="px-3 py-2">Requested</th>
                    <th className="px-3 py-2 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-zinc-800/60 font-mono">
                  {filteredOps.map((op) => {
                    const isSelected = selectedOperation?.operation_id === op.operation_id;
                    return (
                      <tr
                        key={op.operation_id}
                        onClick={() => handleSelectOperation(op)}
                        className={`hover:bg-zinc-800/50 cursor-pointer transition ${
                          isSelected ? 'bg-indigo-950/30 border-l-2 border-indigo-500' : ''
                        }`}
                      >
                        <td className="px-3 py-2.5">
                          <div className="font-semibold text-zinc-200">{op.operation_id}</div>
                          <div className="text-[11px] text-zinc-400">{op.target_asset || 'Local Task'}</div>
                        </td>
                        <td className="px-3 py-2.5">
                          <div className="text-zinc-300 font-sans">{op.capability_id}</div>
                          <div className="text-[10px] text-zinc-500 font-mono">{op.operation_type}</div>
                        </td>
                        <td className="px-3 py-2.5">{getStateBadge(op.state)}</td>
                        <td className="px-3 py-2.5 max-w-xs">
                          <div className="flex items-center justify-between text-[11px] text-zinc-400 mb-1">
                            <span>{op.progress?.phase || 'IDLE'}</span>
                            {op.progress?.percentage !== null && op.progress?.percentage !== undefined && (
                              <span className="font-bold text-zinc-300">{op.progress.percentage.toFixed(0)}%</span>
                            )}
                          </div>
                          {op.progress?.percentage !== null && op.progress?.percentage !== undefined && (
                            <div className="w-full bg-zinc-800 rounded-full h-1.5 overflow-hidden">
                              <div
                                className={`h-1.5 rounded-full ${
                                  op.state === 'SUCCEEDED' ? 'bg-emerald-500' : op.state === 'FAILED' ? 'bg-rose-500' : 'bg-indigo-500'
                                }`}
                                style={{ width: `${Math.min(100, Math.max(0, op.progress.percentage))}%` }}
                              />
                            </div>
                          )}
                          {op.progress?.is_stale && (
                            <span className="inline-block mt-1 text-[10px] px-1.5 py-0.2 rounded bg-amber-950/80 text-amber-400 border border-amber-800 font-sans">
                              STALE ({Math.round(op.progress.stale_seconds)}s)
                            </span>
                          )}
                        </td>
                        <td className="px-3 py-2.5 text-zinc-400 text-[11px]">
                          {op.requested_at ? new Date(op.requested_at).toLocaleTimeString() : '-'}
                        </td>
                        <td className="px-3 py-2.5 text-right space-x-1" onClick={(e) => e.stopPropagation()}>
                          {op.is_cancellable && op.state !== 'CANCELLED' && op.state !== 'SUCCEEDED' && (
                            <button
                              onClick={() => {
                                setCancellingOpId(op.operation_id);
                              }}
                              className="px-2 py-0.5 rounded text-[11px] bg-rose-950/50 hover:bg-rose-900 text-rose-300 border border-rose-800 transition"
                              title="Request safe cancellation"
                            >
                              Cancel
                            </button>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            )}
          </div>
        </div>

        {/* Right Column: Operation Details & Recovery Intelligence (1 col) */}
        <div className="flex flex-col bg-zinc-900 border border-zinc-800 rounded-lg overflow-hidden">
          <div className="p-3 border-b border-zinc-800 bg-zinc-900/80 flex items-center justify-between">
            <h3 className="text-xs font-bold text-zinc-200 uppercase tracking-wider flex items-center gap-1.5">
              <FileText className="w-3.5 h-3.5 text-indigo-400" />
              Operation Detail & Recovery
            </h3>
            {selectedOperation && (
              <span className="font-mono text-[11px] text-zinc-400">{selectedOperation.operation_id}</span>
            )}
          </div>

          <div className="flex-1 overflow-auto p-4 space-y-4 text-xs">
            {selectedOperation ? (
              <>
                {/* Status Card */}
                <div className="p-3 rounded bg-zinc-950 border border-zinc-800 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-zinc-400">Current State:</span>
                    {getStateBadge(selectedOperation.state)}
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-zinc-400">Capability:</span>
                    <span className="text-zinc-200 font-mono">{selectedOperation.capability_id}</span>
                  </div>
                  {selectedOperation.plan_id && (
                    <div className="flex items-center justify-between">
                      <span className="text-zinc-400">Plan / Revision:</span>
                      <span className="text-zinc-200 font-mono">
                        {selectedOperation.plan_id} (rev {selectedOperation.plan_revision})
                      </span>
                    </div>
                  )}
                  {selectedOperation.step_id && (
                    <div className="flex items-center justify-between">
                      <span className="text-zinc-400">Workflow Step:</span>
                      <span className="text-zinc-200 font-mono">{selectedOperation.step_id}</span>
                    </div>
                  )}
                  {selectedOperation.policy_evaluation_id && (
                    <div className="flex items-center justify-between">
                      <span className="text-zinc-400">Policy Clearance:</span>
                      <span className="text-zinc-400 font-mono text-[10px]">{selectedOperation.policy_evaluation_id}</span>
                    </div>
                  )}
                </div>

                {/* Progress / Status Message */}
                {selectedOperation.progress?.message && (
                  <div className="p-3 rounded bg-zinc-950/60 border border-zinc-800/80">
                    <span className="text-[10px] uppercase font-mono text-zinc-500 block mb-1">Status Message</span>
                    <p className="text-zinc-300 font-sans text-xs">{selectedOperation.progress.message}</p>
                  </div>
                )}

                {/* Evidence Linkage */}
                {selectedOperation.evidence_ids?.length > 0 && (
                  <div className="p-3 rounded bg-zinc-950/60 border border-zinc-800/80">
                    <span className="text-[10px] uppercase font-mono text-zinc-500 block mb-1">Evidence Records</span>
                    <div className="space-y-1">
                      {selectedOperation.evidence_ids.map((eid) => (
                        <div key={eid} className="font-mono text-[11px] text-emerald-400 flex items-center gap-1">
                          <CheckCircle className="w-3 h-3" /> {eid}
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Recovery Intelligence Trigger */}
                <div className="p-3 rounded bg-indigo-950/30 border border-indigo-900/60 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-indigo-300 flex items-center gap-1.5">
                      <LifeBuoy className="w-4 h-4" /> Recovery Intelligence
                    </span>
                    <button
                      onClick={() => handleAssessRecovery(selectedOperation.operation_id)}
                      disabled={loadingAssessment}
                      className="px-2 py-1 rounded bg-indigo-600 hover:bg-indigo-500 text-white text-[11px] transition flex items-center gap-1"
                    >
                      {loadingAssessment ? <RefreshCw className="w-3 h-3 animate-spin" /> : 'Assess'}
                    </button>
                  </div>

                  {recoveryAssessment && (
                    <div className="mt-2 space-y-2 pt-2 border-t border-indigo-900/50">
                      <div className="flex items-center justify-between text-[11px]">
                        <span className="text-zinc-400">Scenario:</span>
                        <span className="font-mono text-amber-300 font-semibold">{recoveryAssessment.scenario}</span>
                      </div>
                      <div className="flex items-center justify-between text-[11px]">
                        <span className="text-zinc-400">Category:</span>
                        <span className="font-mono text-zinc-200">{recoveryAssessment.category}</span>
                      </div>
                      <div className="p-2 rounded bg-zinc-950/80 border border-zinc-800 text-[11px] text-zinc-300 font-sans">
                        {recoveryAssessment.explanation}
                      </div>

                      {/* Retry Safety Boundary Alert */}
                      <div className="p-2 rounded bg-rose-950/40 border border-rose-900/60 text-[11px] text-rose-300 flex items-start gap-1.5">
                        <AlertOctagon className="w-4 h-4 shrink-0 text-rose-400 mt-0.5" />
                        <div>
                          <strong>Retry Safety Boundary:</strong>{' '}
                          {recoveryAssessment.is_safe_to_retry
                            ? 'Advisory retry may be considered with fresh approval.'
                            : 'Automatic rescan strictly prohibited. Research plan revision required.'}
                        </div>
                      </div>

                      {/* Reconciliation Actions */}
                      {recoveryAssessment.reconciliation_steps?.length > 0 && (
                        <div>
                          <span className="text-[10px] uppercase font-mono text-zinc-400 block mb-1">
                            Reconciliation Steps:
                          </span>
                          <ul className="list-disc pl-4 space-y-0.5 text-[11px] text-zinc-400">
                            {recoveryAssessment.reconciliation_steps.map((st, i) => (
                              <li key={i}>{st}</li>
                            ))}
                          </ul>
                        </div>
                      )}

                      {/* Reconciliation Button if operation is not terminal */}
                      {!['SUCCEEDED', 'FAILED', 'CANCELLED'].includes(selectedOperation.state) && (
                        <div className="pt-2">
                          <button
                            onClick={() => setReconcilingOpId(selectedOperation.operation_id)}
                            className="w-full py-1.5 rounded bg-zinc-800 hover:bg-zinc-700 text-zinc-200 text-xs font-semibold border border-zinc-700 transition"
                          >
                            Reconcile Operation State
                          </button>
                        </div>
                      )}
                    </div>
                  )}
                </div>

                {/* Audit Trail Timeline */}
                <div className="space-y-2">
                  <span className="text-[10px] uppercase font-mono text-zinc-500 block">Audit Event Log</span>
                  <div className="space-y-1.5 max-h-60 overflow-y-auto pr-1">
                    {events.map((ev) => (
                      <div
                        key={ev.event_id}
                        className="p-2 rounded bg-zinc-950/80 border border-zinc-800/80 font-mono text-[11px] space-y-0.5"
                      >
                        <div className="flex items-center justify-between text-zinc-500 text-[10px]">
                          <span>{new Date(ev.timestamp).toLocaleTimeString()}</span>
                          <span className="text-indigo-400">{ev.event_name}</span>
                        </div>
                        <div className="text-zinc-300 font-sans text-xs">{ev.message}</div>
                        <div className="text-[10px] text-zinc-500">
                          {ev.from_state ? `${ev.from_state} → ` : ''}
                          <span className="text-zinc-400">{ev.to_state}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </>
            ) : (
              <div className="h-full flex flex-col items-center justify-center text-center p-6 text-zinc-500">
                <FileText className="w-8 h-8 mb-2 opacity-50" />
                <p>Select an operation from the list to view telemetry and recovery options.</p>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Safe Cancellation Modal */}
      {cancellingOpId && (
        <div className="fixed inset-0 z-50 bg-black/75 flex items-center justify-center p-4">
          <div className="bg-zinc-900 border border-zinc-800 rounded-lg max-w-md w-full p-5 space-y-4 text-xs">
            <div className="flex items-center gap-2 text-rose-400 font-semibold text-sm">
              <StopCircle className="w-5 h-5" />
              Safe Cancellation Request
            </div>
            <p className="text-zinc-300">
              Request graceful cancellation for operation <code className="text-indigo-300 font-mono">{cancellingOpId}</code>.
              Unrelated processes will not be killed, and partial evidence will be safely preserved.
            </p>
            <div className="space-y-1">
              <label className="text-zinc-400 text-[11px]">Cancellation Reason:</label>
              <textarea
                value={cancelReason}
                onChange={(e) => setCancelReason(e.target.value)}
                className="w-full bg-zinc-950 border border-zinc-800 rounded p-2 text-zinc-200 focus:outline-none focus:border-rose-600"
                rows={2}
              />
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button
                onClick={() => setCancellingOpId(null)}
                className="px-3 py-1.5 rounded bg-zinc-800 hover:bg-zinc-700 text-zinc-300"
              >
                Cancel
              </button>
              <button
                onClick={handleConfirmCancel}
                disabled={cancelling}
                className="px-3 py-1.5 rounded bg-rose-600 hover:bg-rose-500 text-white font-semibold flex items-center gap-1"
              >
                {cancelling ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : 'Confirm Cancellation'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Manual Reconciliation Modal */}
      {reconcilingOpId && (
        <div className="fixed inset-0 z-50 bg-black/75 flex items-center justify-center p-4">
          <div className="bg-zinc-900 border border-zinc-800 rounded-lg max-w-md w-full p-5 space-y-4 text-xs">
            <div className="flex items-center gap-2 text-indigo-400 font-semibold text-sm">
              <LifeBuoy className="w-5 h-5" />
              Reconcile Operation State
            </div>
            <p className="text-zinc-300">
              Safely transition uncertain or interrupted operation <code className="text-indigo-300 font-mono">{reconcilingOpId}</code> to a terminal state.
            </p>
            <div className="space-y-1">
              <label className="text-zinc-400 text-[11px]">Target Terminal State:</label>
              <select
                value={reconcileTarget}
                onChange={(e) => setReconcileTarget(e.target.value)}
                className="w-full bg-zinc-950 border border-zinc-800 rounded p-2 text-zinc-200 focus:outline-none"
              >
                <option value="TIMED_OUT">TIMED_OUT</option>
                <option value="INTERRUPTED">INTERRUPTED</option>
                <option value="FAILED">FAILED</option>
                <option value="CANCELLED">CANCELLED</option>
              </select>
            </div>
            <div className="space-y-1">
              <label className="text-zinc-400 text-[11px]">Reconciliation Reason:</label>
              <textarea
                value={reconcileReason}
                onChange={(e) => setReconcileReason(e.target.value)}
                className="w-full bg-zinc-950 border border-zinc-800 rounded p-2 text-zinc-200 focus:outline-none focus:border-indigo-600"
                rows={2}
              />
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button
                onClick={() => setReconcilingOpId(null)}
                className="px-3 py-1.5 rounded bg-zinc-800 hover:bg-zinc-700 text-zinc-300"
              >
                Cancel
              </button>
              <button
                onClick={handleConfirmReconcile}
                disabled={reconciling}
                className="px-3 py-1.5 rounded bg-indigo-600 hover:bg-indigo-500 text-white font-semibold flex items-center gap-1"
              >
                {reconciling ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : 'Confirm Reconciliation'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
