import React, { useState, useEffect, useCallback, useRef } from 'react';
import {
  Clock,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Ban,
  RotateCcw,
  ExternalLink,
  Activity,
  Layers,
  StopCircle,
  RefreshCw,
  FileText
} from 'lucide-react';
import {
  fetchOperation,
  fetchOperationProgress,
  cancelOperation,
  retryOperation,
} from '../api/operations';

/**
 * OperationMonitor - Reusable Live Operation Telemetry Component (Stage 367)
 *
 * Tracks operation lifecycle, elapsed time, defensible progress, cancellation,
 * and seamless navigation to the unified Results Workspace.
 */
export default function OperationMonitor({
  operationId,
  onViewResults = null,
  onTerminalState = null,
  autoPoll = true,
  compact = false,
}) {
  const [operation, setOperation] = useState(null);
  const [progress, setProgress] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [cancelling, setCancelling] = useState(false);
  const [retrying, setRetrying] = useState(false);
  const [confirmCancel, setConfirmCancel] = useState(false);

  const pollIntervalRef = useRef(null);

  const isTerminal = (st) =>
    st === 'COMPLETED_SUCCESS' ||
    st === 'COMPLETED_WITH_WARNINGS' ||
    st === 'FAILED' ||
    st === 'CANCELLED';

  const loadOperationData = useCallback(async () => {
    if (!operationId) return;
    try {
      const [opData, progData] = await Promise.all([
        fetchOperation(operationId),
        fetchOperationProgress(operationId).catch(() => null),
      ]);
      setOperation(opData);
      setProgress(progData);
      setError(null);

      if (opData && isTerminal(opData.status)) {
        if (pollIntervalRef.current) {
          clearInterval(pollIntervalRef.current);
          pollIntervalRef.current = null;
        }
        if (onTerminalState) {
          onTerminalState(opData.status, opData);
        }
      }
    } catch (err) {
      console.warn('Failed to load operation status:', err);
      setError(err.message || 'Status connection lost');
    } finally {
      setLoading(false);
    }
  }, [operationId, onTerminalState]);

  useEffect(() => {
    setLoading(true);
    loadOperationData();

    if (autoPoll) {
      pollIntervalRef.current = setInterval(() => {
        loadOperationData();
      }, 2000);
    }

    return () => {
      if (pollIntervalRef.current) {
        clearInterval(pollIntervalRef.current);
      }
    };
  }, [loadOperationData, autoPoll]);

  const handleCancel = async () => {
    if (!operationId || cancelling) return;
    setCancelling(true);
    try {
      await cancelOperation(operationId);
      setConfirmCancel(false);
      await loadOperationData();
    } catch (err) {
      setError(err.message || 'Cancellation request failed');
    } finally {
      setCancelling(false);
    }
  };

  const handleRetry = async () => {
    if (!operationId || retrying) return;
    setRetrying(true);
    try {
      const res = await retryOperation(operationId);
      if (res && res.retry_execution_id) {
        // If parent provided navigation or new ID handler
        if (onViewResults) {
          onViewResults(res.retry_execution_id);
        }
      }
    } catch (err) {
      setError(err.message || 'Retry execution failed');
    } finally {
      setRetrying(false);
    }
  };

  if (loading && !operation) {
    return (
      <div className="p-4 bg-gray-950 border border-gray-800 rounded-lg flex items-center justify-between text-xs text-gray-400">
        <div className="flex items-center gap-2">
          <RefreshCw size={14} className="animate-spin text-cyan-400" />
          <span>Synchronizing operation status for {operationId}...</span>
        </div>
      </div>
    );
  }

  if (error && !operation) {
    return (
      <div className="p-4 bg-red-950/70 border border-red-800 rounded-lg text-xs text-red-200 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <XCircle size={15} className="text-red-400 shrink-0" />
          <span>{error}</span>
        </div>
        <button
          onClick={loadOperationData}
          className="px-2.5 py-1 bg-red-900 hover:bg-red-800 text-white rounded text-[11px]"
        >
          Retry Connect
        </button>
      </div>
    );
  }

  const status = operation?.status || 'QUEUED';
  const hasResult = !!operation?.result;
  const isFinished = isTerminal(status);
  const elapsedSec = progress?.elapsed_seconds ?? 0;
  const stage = progress?.current_stage || operation?.current_stage || 'RUNNING';
  const progressPct = progress?.progress_percentage;

  // Status Styling Badge
  const renderStatusBadge = () => {
    if (status === 'COMPLETED_SUCCESS') {
      return (
        <span className="bg-emerald-950 text-emerald-300 border border-emerald-800 px-2 py-0.5 rounded text-[11px] font-bold flex items-center gap-1">
          <CheckCircle2 size={12} /> COMPLETED
        </span>
      );
    }
    if (status === 'COMPLETED_WITH_WARNINGS') {
      return (
        <span className="bg-yellow-950 text-yellow-300 border border-yellow-800 px-2 py-0.5 rounded text-[11px] font-bold flex items-center gap-1">
          <AlertTriangle size={12} /> WARNINGS
        </span>
      );
    }
    if (status === 'FAILED') {
      return (
        <span className="bg-red-950 text-red-300 border border-red-800 px-2 py-0.5 rounded text-[11px] font-bold flex items-center gap-1">
          <XCircle size={12} /> FAILED
        </span>
      );
    }
    if (status === 'CANCEL_REQUESTED') {
      return (
        <span className="bg-orange-950 text-orange-300 border border-orange-800 px-2 py-0.5 rounded text-[11px] font-bold flex items-center gap-1">
          <RefreshCw size={12} className="animate-spin" /> CANCELLING
        </span>
      );
    }
    if (status === 'CANCELLED') {
      return (
        <span className="bg-gray-800 text-gray-400 border border-gray-700 px-2 py-0.5 rounded text-[11px] font-bold flex items-center gap-1">
          <Ban size={12} /> CANCELLED
        </span>
      );
    }
    return (
      <span className="bg-cyan-950 text-cyan-300 border border-cyan-800 px-2 py-0.5 rounded text-[11px] font-bold flex items-center gap-1">
        <Activity size={12} className="animate-pulse" /> RUNNING
      </span>
    );
  };

  return (
    <div className={`bg-gray-950 border border-gray-800 rounded-lg p-4 space-y-3 ${compact ? 'text-xs' : ''}`}>
      {/* Top Header Row */}
      <div className="flex items-center justify-between border-b border-gray-800/80 pb-2.5">
        <div className="flex items-center gap-2">
          <span className="font-mono text-xs text-cyan-400 font-semibold">{operation.operation_id}</span>
          <span className="text-[11px] text-gray-500">•</span>
          <span className="text-xs font-semibold text-gray-200">{operation.action_id}</span>
          <span className="text-[10px] font-mono text-purple-400 bg-purple-950/60 border border-purple-900/60 px-1.5 py-0.2 rounded">
            {operation.capability_id}
          </span>
        </div>

        <div className="flex items-center gap-2">
          <div className="flex items-center gap-1 text-[11px] font-mono text-gray-400 bg-gray-900 px-2 py-0.5 rounded border border-gray-800">
            <Clock size={11} className="text-gray-400" />
            <span>{elapsedSec.toFixed(1)}s</span>
          </div>
          {renderStatusBadge()}
        </div>
      </div>

      {/* Progress & Stage Telemetry */}
      <div className="space-y-1.5">
        <div className="flex items-center justify-between text-xs">
          <span className="text-gray-400 flex items-center gap-1">
            <Layers size={12} className="text-cyan-400" />
            <span>Stage: </span>
            <strong className="text-gray-200 font-mono">{stage}</strong>
          </span>
          {progressPct !== null && progressPct !== undefined ? (
            <span className="font-mono text-cyan-400 font-semibold text-xs">{progressPct.toFixed(0)}%</span>
          ) : !isFinished ? (
            <span className="text-[10px] text-gray-500 italic">Progress indeterminate</span>
          ) : null}
        </div>

        {/* Progress Bar */}
        <div className="w-full bg-gray-900 h-2 rounded-full overflow-hidden border border-gray-800">
          {progressPct !== null && progressPct !== undefined ? (
            <div
              className="bg-cyan-500 h-full transition-all duration-300"
              style={{ width: `${Math.min(100, Math.max(0, progressPct))}%` }}
            />
          ) : !isFinished ? (
            <div className="bg-cyan-600/70 h-full w-1/3 animate-pulse rounded-full" />
          ) : (
            <div
              className={`h-full w-full ${
                status === 'COMPLETED_SUCCESS' ? 'bg-emerald-500' : 'bg-red-500'
              }`}
            />
          )}
        </div>

        {progress?.message && (
          <p className="text-[11px] text-gray-400 truncate">{progress.message}</p>
        )}
      </div>

      {/* Action Controls Row */}
      <div className="pt-2 flex items-center justify-between border-t border-gray-800/80">
        <div className="flex items-center gap-2">
          {!isFinished && operation.cancellation_supported && (
            confirmCancel ? (
              <div className="flex items-center gap-1.5 bg-red-950/80 p-1 rounded border border-red-800">
                <span className="text-[11px] text-red-200 px-1">Confirm cancel?</span>
                <button
                  type="button"
                  onClick={handleCancel}
                  disabled={cancelling}
                  className="px-2 py-0.5 bg-red-700 hover:bg-red-600 text-white rounded text-[10px] font-bold"
                >
                  {cancelling ? 'Halting...' : 'Yes, Stop'}
                </button>
                <button
                  type="button"
                  onClick={() => setConfirmCancel(false)}
                  className="px-1.5 py-0.5 bg-gray-800 hover:bg-gray-700 text-gray-300 rounded text-[10px]"
                >
                  No
                </button>
              </div>
            ) : (
              <button
                type="button"
                onClick={() => setConfirmCancel(true)}
                className="px-2.5 py-1 bg-gray-800 hover:bg-red-950 hover:text-red-300 hover:border-red-800 border border-gray-700 text-gray-300 text-xs rounded flex items-center gap-1 transition"
              >
                <StopCircle size={12} />
                <span>Cancel</span>
              </button>
            )
          )}

          {isFinished && operation.retry_supported && (
            <button
              type="button"
              onClick={handleRetry}
              disabled={retrying}
              className="px-2.5 py-1 bg-gray-800 hover:bg-gray-700 text-cyan-400 border border-gray-700 text-xs rounded flex items-center gap-1 transition font-medium"
            >
              <RotateCcw size={12} className={retrying ? 'animate-spin' : ''} />
              <span>{retrying ? 'Retrying...' : 'Rerun Operation'}</span>
            </button>
          )}
        </div>

        <div>
          {hasResult && onViewResults && (
            <button
              type="button"
              onClick={() => onViewResults(operation.operation_id)}
              className="px-3 py-1 bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold rounded flex items-center gap-1.5 transition shadow"
            >
              <FileText size={13} />
              <span>Inspect Results Workspace</span>
              <ExternalLink size={11} />
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
