/**
 * Playbook Maintenance, Lifecycle Governance & Controlled Evolution Cockpit (Stage 386)
 *
 * Stage Identifier: HZN-386-PLAYBOOK-MAINTENANCE
 * Safety Invariant: HZN-386-NO-IMPLICIT-EXECUTION-MAINTENANCE
 * Strict Sandbox: max_offline_requests_budget = 0
 */

import React, { useState, useEffect, useMemo } from 'react';
import {
  fetchStage386Status,
  fetchMaintenanceRecords,
  fetchMaintenanceRecord,
  submitManualSignal,
  startInvestigation,
  runImpactAnalysis,
  proposeRevision,
  validateProposal,
  submitReviewDecision,
  scanFreshness
} from '../api/playbookMaintenance';

export default function PlaybookMaintenanceCockpit() {
  const [statusMeta, setStatusMeta] = useState(null);
  const [records, setRecords] = useState([]);
  const [selectedRecordId, setSelectedRecordId] = useState(null);
  const [selectedRecord, setSelectedRecord] = useState(null);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [decisionNotes, setDecisionNotes] = useState('');
  const [showManualModal, setShowManualModal] = useState(false);
  const [manualForm, setManualForm] = useState({
    playbook_id: '',
    version: '1.0.0',
    category: 'MANUAL_REVIEW_REQUEST',
    severity: 'REVIEW_RECOMMENDED',
    summary: ''
  });

  const loadData = async () => {
    setLoading(true);
    try {
      const [meta, recs] = await Promise.all([
        fetchStage386Status(),
        fetchMaintenanceRecords()
      ]);
      setStatusMeta(meta);
      setRecords(recs);
      if (recs.length > 0 && !selectedRecordId) {
        setSelectedRecordId(recs[0].maintenance_id);
        setSelectedRecord(recs[0]);
      }
    } catch (err) {
      console.error('[PlaybookMaintenanceCockpit] Error loading data:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleSelectRecord = async (id) => {
    setSelectedRecordId(id);
    setActionLoading(true);
    try {
      const rec = await fetchMaintenanceRecord(id);
      setSelectedRecord(rec);
    } catch (err) {
      console.error('Error fetching record detail:', err);
    } finally {
      setActionLoading(false);
    }
  };

  const handleStartInvestigation = async () => {
    if (!selectedRecord) return;
    setActionLoading(true);
    try {
      const updated = await startInvestigation(selectedRecord.maintenance_id);
      setSelectedRecord(updated);
      loadData();
    } catch (err) {
      alert(`Failed to start investigation: ${err.message}`);
    } finally {
      setActionLoading(false);
    }
  };

  const handleRunImpact = async () => {
    if (!selectedRecord) return;
    setActionLoading(true);
    try {
      await runImpactAnalysis(selectedRecord.maintenance_id);
      const updated = await fetchMaintenanceRecord(selectedRecord.maintenance_id);
      setSelectedRecord(updated);
      loadData();
    } catch (err) {
      alert(`Impact analysis failed: ${err.message}`);
    } finally {
      setActionLoading(false);
    }
  };

  const handleProposeRevision = async () => {
    if (!selectedRecord) return;
    setActionLoading(true);
    try {
      await proposeRevision(selectedRecord.maintenance_id, {
        operator_notes: 'Revision proposed via dashboard cockpit.'
      });
      const updated = await fetchMaintenanceRecord(selectedRecord.maintenance_id);
      setSelectedRecord(updated);
      loadData();
    } catch (err) {
      alert(`Propose revision failed: ${err.message}`);
    } finally {
      setActionLoading(false);
    }
  };

  const handleValidateGates = async () => {
    if (!selectedRecord) return;
    setActionLoading(true);
    try {
      const res = await validateProposal(selectedRecord.maintenance_id);
      setSelectedRecord(res.record);
      loadData();
    } catch (err) {
      alert(`Validation gates failed: ${err.message}`);
    } finally {
      setActionLoading(false);
    }
  };

  const handleReviewDecision = async (decision) => {
    if (!selectedRecord) return;
    setActionLoading(true);
    try {
      const updated = await submitReviewDecision(
        selectedRecord.maintenance_id,
        decision,
        decisionNotes || `Operator recorded ${decision}`
      );
      setSelectedRecord(updated);
      setDecisionNotes('');
      loadData();
    } catch (err) {
      alert(`Decision failed: ${err.message}`);
    } finally {
      setActionLoading(false);
    }
  };

  const handleScanFreshness = async () => {
    setActionLoading(true);
    try {
      const emitted = await scanFreshness();
      alert(`Freshness scan completed. Emitted ${emitted?.length || 0} maintenance signal(s).`);
      loadData();
    } catch (err) {
      alert(`Freshness scan failed: ${err.message}`);
    } finally {
      setActionLoading(false);
    }
  };

  const handleManualSubmit = async (e) => {
    e.preventDefault();
    if (!manualForm.playbook_id || !manualForm.summary) return;
    setActionLoading(true);
    try {
      await submitManualSignal(manualForm);
      setShowManualModal(false);
      setManualForm({
        playbook_id: '',
        version: '1.0.0',
        category: 'MANUAL_REVIEW_REQUEST',
        severity: 'REVIEW_RECOMMENDED',
        summary: ''
      });
      loadData();
    } catch (err) {
      alert(`Failed to submit request: ${err.message}`);
    } finally {
      setActionLoading(false);
    }
  };

  const filteredRecords = useMemo(() => {
    return records.filter(r => {
      const matchesSearch =
        !searchQuery ||
        r.playbook_id.toLowerCase().includes(searchQuery.toLowerCase()) ||
        r.maintenance_id.toLowerCase().includes(searchQuery.toLowerCase());
      const matchesStatus = statusFilter === 'ALL' || r.status === statusFilter;
      return matchesSearch && matchesStatus;
    });
  }, [records, searchQuery, statusFilter]);

  const getStatusBadge = (status) => {
    const map = {
      DETECTED: 'bg-yellow-900/50 text-yellow-300 border-yellow-700',
      INVESTIGATING: 'bg-blue-900/50 text-blue-300 border-blue-700',
      IMPACT_ASSESSED: 'bg-cyan-900/50 text-cyan-300 border-cyan-700',
      REVISION_PROPOSED: 'bg-indigo-900/50 text-indigo-300 border-indigo-700',
      VALIDATING: 'bg-purple-900/50 text-purple-300 border-purple-700',
      VALIDATION_FAILED: 'bg-red-900/50 text-red-300 border-red-700',
      PENDING_REVIEW: 'bg-amber-900/50 text-amber-300 border-amber-600 animate-pulse',
      APPROVED_FOR_REVISION: 'bg-emerald-900/50 text-emerald-300 border-emerald-600',
      REVISION_REJECTED: 'bg-rose-900/50 text-rose-300 border-rose-700',
      DEFERRED: 'bg-slate-800 text-slate-300 border-slate-700',
      RESOLVED: 'bg-green-900/50 text-green-300 border-green-700',
      CLOSED: 'bg-gray-800 text-gray-400 border-gray-700'
    };
    return (
      <span className={`px-2 py-0.5 rounded text-xs border font-mono ${map[status] || 'bg-gray-800 text-gray-300'}`}>
        {status}
      </span>
    );
  };

  const getSeverityBadge = (sev) => {
    const map = {
      CRITICAL_COMPATIBILITY_ISSUE: 'bg-red-900/60 text-red-200 border-red-700',
      MAINTENANCE_REQUIRED: 'bg-orange-900/60 text-orange-200 border-orange-700',
      REVIEW_RECOMMENDED: 'bg-amber-900/50 text-amber-200 border-amber-700',
      INFORMATIONAL: 'bg-blue-900/40 text-blue-200 border-blue-700'
    };
    return (
      <span className={`px-2 py-0.5 rounded text-xs border font-mono ${map[sev] || 'bg-gray-800 text-gray-300'}`}>
        {sev}
      </span>
    );
  };

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 p-6 overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between pb-4 border-b border-slate-800">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-xl font-bold tracking-tight text-white">Playbook Maintenance Cockpit</h1>
            <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-950 text-emerald-400 border border-emerald-800">
              Stage 386 Active
            </span>
            <span className="px-2 py-0.5 rounded text-xs font-mono bg-cyan-950/60 text-cyan-400 border border-cyan-800">
              max_offline_requests_budget = 0
            </span>
          </div>
          <p className="text-sm text-slate-400 mt-1">
            Intelligent lifecycle maintenance, signal correlation, change simulation, and 12-state human review governance.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={handleScanFreshness}
            disabled={actionLoading}
            className="px-3 py-1.5 text-xs font-medium rounded bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200"
          >
            Scan Freshness
          </button>
          <button
            onClick={() => setShowManualModal(true)}
            className="px-3 py-1.5 text-xs font-medium rounded bg-emerald-600 hover:bg-emerald-500 text-white shadow-sm"
          >
            + Manual Request
          </button>
          <button
            onClick={loadData}
            disabled={loading || actionLoading}
            className="px-3 py-1.5 text-xs font-medium rounded bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700"
          >
            Refresh
          </button>
        </div>
      </div>

      {/* Stats Counter Bar */}
      {statusMeta && (
        <div className="grid grid-cols-4 gap-4 my-4">
          <div className="p-3 bg-slate-900/60 rounded-lg border border-slate-800">
            <div className="text-xs text-slate-400">Total Records</div>
            <div className="text-lg font-bold text-white mt-0.5">{statusMeta.total_records_count}</div>
          </div>
          <div className="p-3 bg-slate-900/60 rounded-lg border border-slate-800">
            <div className="text-xs text-slate-400">Open Investigations</div>
            <div className="text-lg font-bold text-amber-400 mt-0.5">{statusMeta.open_records_count}</div>
          </div>
          <div className="p-3 bg-slate-900/60 rounded-lg border border-slate-800">
            <div className="text-xs text-slate-400">Signals Ingested</div>
            <div className="text-lg font-bold text-cyan-400 mt-0.5">{statusMeta.total_signals_count}</div>
          </div>
          <div className="p-3 bg-slate-900/60 rounded-lg border border-slate-800">
            <div className="text-xs text-slate-400">Strict Sandbox Boundary</div>
            <div className="text-xs font-mono text-emerald-400 mt-1">OFFLINE_REQUESTS = 0</div>
          </div>
        </div>
      )}

      {/* Main Grid View */}
      <div className="grid grid-cols-12 gap-6 flex-1 min-h-0 overflow-hidden">
        {/* Left Column: Records List */}
        <div className="col-span-4 flex flex-col bg-slate-900/40 rounded-lg border border-slate-800 p-4 overflow-hidden">
          <div className="flex gap-2 mb-3">
            <input
              type="text"
              placeholder="Filter by playbook ID..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="flex-1 px-3 py-1.5 text-xs rounded bg-slate-950 border border-slate-800 text-slate-200 placeholder-slate-500 focus:outline-none focus:border-cyan-600"
            />
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="px-2 py-1.5 text-xs rounded bg-slate-950 border border-slate-800 text-slate-300 focus:outline-none"
            >
              <option value="ALL">All States</option>
              <option value="DETECTED">DETECTED</option>
              <option value="INVESTIGATING">INVESTIGATING</option>
              <option value="IMPACT_ASSESSED">IMPACT_ASSESSED</option>
              <option value="REVISION_PROPOSED">REVISION_PROPOSED</option>
              <option value="PENDING_REVIEW">PENDING_REVIEW</option>
              <option value="APPROVED_FOR_REVISION">APPROVED</option>
              <option value="RESOLVED">RESOLVED</option>
            </select>
          </div>

          <div className="flex-1 overflow-y-auto space-y-2 pr-1">
            {filteredRecords.map((r) => {
              const isSelected = r.maintenance_id === selectedRecordId;
              return (
                <div
                  key={r.maintenance_id}
                  onClick={() => handleSelectRecord(r.maintenance_id)}
                  className={`p-3 rounded-lg border cursor-pointer transition-colors ${
                    isSelected
                      ? 'bg-slate-800/80 border-cyan-500 shadow-sm'
                      : 'bg-slate-950/60 border-slate-800/80 hover:bg-slate-900/80'
                  }`}
                >
                  <div className="flex items-center justify-between mb-1">
                    <span className="font-mono text-xs font-bold text-cyan-400">{r.maintenance_id}</span>
                    {getStatusBadge(r.status)}
                  </div>
                  <div className="text-sm font-medium text-slate-200 truncate">{r.playbook_id}</div>
                  <div className="flex items-center gap-2 mt-2 text-xs">
                    <span className="text-slate-400">v{r.current_version}</span>
                    {r.proposed_version && (
                      <>
                        <span className="text-slate-500">→</span>
                        <span className="text-emerald-400 font-bold">v{r.proposed_version}</span>
                      </>
                    )}
                    <span className="ml-auto">{getSeverityBadge(r.severity)}</span>
                  </div>
                </div>
              );
            })}
            {filteredRecords.length === 0 && (
              <div className="text-center py-8 text-xs text-slate-500">
                No maintenance records matching criteria.
              </div>
            )}
          </div>
        </div>

        {/* Right Column: Selected Record Detail Pane */}
        <div className="col-span-8 flex flex-col bg-slate-900/40 rounded-lg border border-slate-800 p-5 overflow-y-auto">
          {selectedRecord ? (
            <div className="space-y-5">
              {/* Record Title & Action Banner */}
              <div className="flex items-start justify-between pb-4 border-b border-slate-800">
                <div>
                  <div className="flex items-center gap-3">
                    <span className="text-lg font-bold text-white font-mono">{selectedRecord.maintenance_id}</span>
                    {getStatusBadge(selectedRecord.status)}
                    {getSeverityBadge(selectedRecord.severity)}
                  </div>
                  <div className="text-sm text-slate-300 mt-1 font-mono">
                    Target Playbook: <span className="text-cyan-400 font-bold">{selectedRecord.playbook_id}</span> v{selectedRecord.current_version}
                    {selectedRecord.proposed_version && (
                      <span className="text-emerald-400 font-bold"> → Proposed: v{selectedRecord.proposed_version}</span>
                    )}
                  </div>
                </div>

                {/* Workflow Stepper Action Buttons */}
                <div className="flex items-center gap-2">
                  {selectedRecord.status === 'DETECTED' && (
                    <button
                      onClick={handleStartInvestigation}
                      disabled={actionLoading}
                      className="px-3 py-1.5 text-xs font-semibold rounded bg-blue-600 hover:bg-blue-500 text-white"
                    >
                      Start Investigation
                    </button>
                  )}
                  {['DETECTED', 'INVESTIGATING'].includes(selectedRecord.status) && (
                    <button
                      onClick={handleRunImpact}
                      disabled={actionLoading}
                      className="px-3 py-1.5 text-xs font-semibold rounded bg-cyan-600 hover:bg-cyan-500 text-white"
                    >
                      Run Impact Analysis
                    </button>
                  )}
                  {selectedRecord.status === 'IMPACT_ASSESSED' && (
                    <button
                      onClick={handleProposeRevision}
                      disabled={actionLoading}
                      className="px-3 py-1.5 text-xs font-semibold rounded bg-indigo-600 hover:bg-indigo-500 text-white"
                    >
                      Propose Revision
                    </button>
                  )}
                  {['REVISION_PROPOSED', 'VALIDATION_FAILED'].includes(selectedRecord.status) && (
                    <button
                      onClick={handleValidateGates}
                      disabled={actionLoading}
                      className="px-3 py-1.5 text-xs font-semibold rounded bg-purple-600 hover:bg-purple-500 text-white"
                    >
                      Run 6 Validation Gates
                    </button>
                  )}
                </div>
              </div>

              {/* Correlated Signals Section */}
              <div>
                <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-2">
                  Correlated Maintenance Signals ({selectedRecord.signals?.length || 0})
                </h3>
                <div className="space-y-2">
                  {selectedRecord.signals?.map((sig) => (
                    <div key={sig.signal_id} className="p-3 bg-slate-950/80 rounded border border-slate-800 text-xs">
                      <div className="flex items-center justify-between mb-1">
                        <span className="font-mono text-cyan-400 font-bold">{sig.signal_id}</span>
                        <span className="text-slate-500">{new Date(sig.timestamp).toLocaleTimeString()}</span>
                      </div>
                      <div className="text-slate-200 font-medium">{sig.summary}</div>
                      <div className="flex items-center gap-3 mt-1.5 text-slate-400 text-[11px]">
                        <span>Source: <strong className="text-slate-300">{sig.source_type}</strong></span>
                        <span>Ref: <strong className="text-slate-300">{sig.source_reference}</strong></span>
                        <span>Fingerprint: <code className="text-slate-400">{sig.fingerprint || 'N/A'}</code></span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Impact Assessment Section */}
              {selectedRecord.impact_report && (
                <div className="p-4 bg-slate-950/80 rounded border border-slate-800">
                  <div className="flex items-center justify-between mb-2">
                    <h3 className="text-xs font-bold uppercase tracking-wider text-cyan-400">
                      Maintenance Impact Analysis
                    </h3>
                    <span className="px-2 py-0.5 rounded text-xs bg-slate-800 border border-slate-700 text-slate-300 font-mono">
                      {selectedRecord.impact_report.impact_classification}
                    </span>
                  </div>
                  <div className="grid grid-cols-2 gap-4 my-2 text-xs">
                    <div>
                      <span className="text-slate-400">Affected Steps: </span>
                      <span className="text-slate-200 font-mono">
                        {selectedRecord.impact_report.affected_steps?.join(', ') || 'None'}
                      </span>
                    </div>
                    <div>
                      <span className="text-slate-400">Changed Capabilities: </span>
                      <span className="text-slate-200 font-mono">
                        {selectedRecord.impact_report.changed_capability_contracts?.join(', ') || 'None'}
                      </span>
                    </div>
                  </div>
                  <div className="text-xs text-slate-300 mt-2 bg-slate-900/60 p-2.5 rounded border border-slate-800/80">
                    <div className="font-semibold text-slate-200 mb-1">What Changed:</div>
                    <pre className="whitespace-pre-wrap font-sans text-slate-300 text-xs">{selectedRecord.impact_report.what_changed}</pre>
                    <div className="font-semibold text-amber-300 mt-2 mb-1">What Could Break:</div>
                    <pre className="whitespace-pre-wrap font-sans text-slate-300 text-xs">{selectedRecord.impact_report.what_could_break}</pre>
                  </div>
                </div>
              )}

              {/* 6 Mandatory Validation Gates Checklist */}
              {selectedRecord.validation_gate_results && Object.keys(selectedRecord.validation_gate_results).length > 0 && (
                <div className="p-4 bg-slate-950/80 rounded border border-slate-800">
                  <div className="flex items-center justify-between mb-3">
                    <h3 className="text-xs font-bold uppercase tracking-wider text-purple-400">
                      6 Mandatory Validation Gates (Gates A–F)
                    </h3>
                    <span className={`text-xs font-bold font-mono px-2 py-0.5 rounded border ${
                      selectedRecord.all_validation_gates_passed
                        ? 'bg-emerald-950 text-emerald-300 border-emerald-800'
                        : 'bg-red-950 text-red-300 border-red-800'
                    }`}>
                      {selectedRecord.all_validation_gates_passed ? 'ALL GATES PASSED' : 'VALIDATION ISSUES'}
                    </span>
                  </div>

                  <div className="grid grid-cols-2 gap-2 text-xs">
                    {Object.entries(selectedRecord.validation_gate_results).map(([key, gate]) => (
                      <div key={key} className="p-2.5 rounded bg-slate-900/80 border border-slate-800 flex flex-col justify-between">
                        <div className="flex items-center justify-between">
                          <span className="font-medium text-slate-200">{gate.gate_name}</span>
                          <span className={`font-bold font-mono ${gate.passed ? 'text-emerald-400' : 'text-red-400'}`}>
                            {gate.passed ? '✓ PASS' : '✗ FAIL'}
                          </span>
                        </div>
                        {gate.errors && gate.errors.length > 0 && (
                          <div className="text-[11px] text-red-400 mt-1">
                            {gate.errors.join('; ')}
                          </div>
                        )}
                        {gate.warnings && gate.warnings.length > 0 && (
                          <div className="text-[11px] text-yellow-400 mt-1">
                            Warn: {gate.warnings.join('; ')}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Operator Review & Approval Decision Panel */}
              <div className="p-4 bg-slate-900/60 rounded border border-slate-800">
                <h3 className="text-xs font-bold uppercase tracking-wider text-slate-300 mb-2">
                  Human Operator Review & Governance Decision
                </h3>
                <p className="text-xs text-slate-400 mb-3">
                  Under Horizon Safety Invariant HZN-386-NO-IMPLICIT-EXECUTION-MAINTENANCE, revisions are never auto-promoted. Explicit operator confirmation is required.
                </p>

                <div className="flex gap-2 mb-3">
                  <input
                    type="text"
                    placeholder="Operator review notes or rationale..."
                    value={decisionNotes}
                    onChange={(e) => setDecisionNotes(e.target.value)}
                    className="flex-1 px-3 py-1.5 text-xs rounded bg-slate-950 border border-slate-800 text-slate-200 placeholder-slate-500 focus:outline-none focus:border-cyan-600"
                  />
                </div>

                <div className="flex items-center gap-2 flex-wrap">
                  <button
                    onClick={() => handleReviewDecision('APPROVE')}
                    disabled={actionLoading || selectedRecord.status !== 'PENDING_REVIEW' || !selectedRecord.all_validation_gates_passed}
                    className="px-3 py-1.5 text-xs font-bold rounded bg-emerald-600 hover:bg-emerald-500 disabled:opacity-40 disabled:cursor-not-allowed text-white shadow-sm"
                  >
                    Approve Revision
                  </button>
                  <button
                    onClick={() => handleReviewDecision('REJECT')}
                    disabled={actionLoading || ['RESOLVED', 'CLOSED'].includes(selectedRecord.status)}
                    className="px-3 py-1.5 text-xs font-semibold rounded bg-rose-700 hover:bg-rose-600 disabled:opacity-40 text-white"
                  >
                    Reject Revision
                  </button>
                  <button
                    onClick={() => handleReviewDecision('DEFER')}
                    disabled={actionLoading || ['RESOLVED', 'CLOSED'].includes(selectedRecord.status)}
                    className="px-3 py-1.5 text-xs font-semibold rounded bg-slate-800 hover:bg-slate-700 disabled:opacity-40 text-slate-300 border border-slate-700"
                  >
                    Defer
                  </button>
                  <button
                    onClick={() => handleReviewDecision('RESOLVE')}
                    disabled={actionLoading || selectedRecord.status !== 'APPROVED_FOR_REVISION'}
                    className="px-3 py-1.5 text-xs font-semibold rounded bg-cyan-700 hover:bg-cyan-600 disabled:opacity-40 text-white"
                  >
                    Mark Resolved
                  </button>
                  <button
                    onClick={() => handleReviewDecision('CLOSE')}
                    disabled={actionLoading || selectedRecord.status === 'CLOSED'}
                    className="px-3 py-1.5 text-xs font-semibold rounded bg-gray-800 hover:bg-gray-700 disabled:opacity-40 text-gray-400 border border-gray-700 ml-auto"
                  >
                    Close & Archive
                  </button>
                </div>
              </div>
            </div>
          ) : (
            <div className="flex items-center justify-center h-full text-slate-500 text-sm">
              Select a maintenance record on the left to inspect signals and lifecycle progression.
            </div>
          )}
        </div>
      </div>

      {/* Manual Request Modal */}
      {showManualModal && (
        <div className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-lg max-w-md w-full p-6 text-slate-100 shadow-2xl">
            <h2 className="text-base font-bold text-white mb-3">Submit Manual Maintenance Request</h2>
            <form onSubmit={handleManualSubmit} className="space-y-4 text-xs">
              <div>
                <label className="block text-slate-400 mb-1">Target Playbook ID *</label>
                <input
                  type="text"
                  required
                  value={manualForm.playbook_id}
                  onChange={(e) => setManualForm({ ...manualForm, playbook_id: e.target.value })}
                  placeholder="e.g. PBK-DNS-STANDARD"
                  className="w-full px-3 py-1.5 rounded bg-slate-950 border border-slate-800 text-slate-200 focus:outline-none focus:border-cyan-600"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-400 mb-1">Category</label>
                  <select
                    value={manualForm.category}
                    onChange={(e) => setManualForm({ ...manualForm, category: e.target.value })}
                    className="w-full px-2 py-1.5 rounded bg-slate-950 border border-slate-800 text-slate-200"
                  >
                    <option value="MANUAL_REVIEW_REQUEST">MANUAL_REVIEW_REQUEST</option>
                    <option value="DEPENDENCY_INCOMPATIBILITY">DEPENDENCY_INCOMPATIBILITY</option>
                    <option value="CAPABILITY_DEPRECATION">CAPABILITY_DEPRECATION</option>
                    <option value="PARAMETER_SCHEMA_CHANGE">PARAMETER_SCHEMA_CHANGE</option>
                    <option value="EVIDENCE_REQUIREMENT_DEFICIENCY">EVIDENCE_DEFICIENCY</option>
                    <option value="SECURITY_POLICY_CHANGE">SECURITY_POLICY_CHANGE</option>
                    <option value="REPRODUCIBILITY_ISSUE">REPRODUCIBILITY_ISSUE</option>
                  </select>
                </div>
                <div>
                  <label className="block text-slate-400 mb-1">Severity</label>
                  <select
                    value={manualForm.severity}
                    onChange={(e) => setManualForm({ ...manualForm, severity: e.target.value })}
                    className="w-full px-2 py-1.5 rounded bg-slate-950 border border-slate-800 text-slate-200"
                  >
                    <option value="REVIEW_RECOMMENDED">REVIEW_RECOMMENDED</option>
                    <option value="MAINTENANCE_REQUIRED">MAINTENANCE_REQUIRED</option>
                    <option value="CRITICAL_COMPATIBILITY_ISSUE">CRITICAL</option>
                    <option value="INFORMATIONAL">INFORMATIONAL</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Summary of Maintenance Need *</label>
                <textarea
                  required
                  rows={3}
                  value={manualForm.summary}
                  onChange={(e) => setManualForm({ ...manualForm, summary: e.target.value })}
                  placeholder="Describe observed capability incompatibility, regression, or required upgrade..."
                  className="w-full px-3 py-1.5 rounded bg-slate-950 border border-slate-800 text-slate-200 focus:outline-none focus:border-cyan-600"
                />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowManualModal(false)}
                  className="px-3 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-300"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={actionLoading}
                  className="px-3 py-1.5 rounded bg-emerald-600 hover:bg-emerald-500 text-white font-semibold"
                >
                  Submit Request
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
