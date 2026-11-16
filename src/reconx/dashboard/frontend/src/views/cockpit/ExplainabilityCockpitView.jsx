import React, { useState, useEffect } from 'react';

export default function ExplainabilityCockpitView({ currentTarget }) {
  const [activeSubTab, setActiveSubTab] = useState('overview');
  const [explanations, setExplanations] = useState([]);
  const [selectedExplanation, setSelectedExplanation] = useState(null);
  const [selectedEvidence, setSelectedEvidence] = useState(null);
  const [validationResult, setValidationResult] = useState(null);
  const [graphData, setGraphData] = useState(null);
  const [mermaidGraph, setMermaidGraph] = useState('');
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState(null);
  const [successMsg, setSuccessMsg] = useState(null);

  // Diff Form States
  const [baselineExecId, setBaselineExecId] = useState('');
  const [candidateExecId, setCandidateExecId] = useState('');
  const [diffDelta, setDiffDelta] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');

  // Fetch explanations list on mount
  useEffect(() => {
    fetchExplanations();
  }, []);

  const fetchExplanations = async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await fetch('/api/v1/detector-explainability/list?limit=50');
      if (res.ok) {
        const data = await res.json();
        setExplanations(data || []);
        if (data && data.length > 0 && !selectedExplanation) {
          fetchExplanationDetails(data[0].execution_id || data[0].explanation_id);
        }
      }
    } catch (e) {
      console.warn("Could not fetch explanations list:", e);
    } finally {
      setLoading(false);
    }
  };

  const fetchExplanationDetails = async (identifier) => {
    if (!identifier) return;
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await fetch(`/api/v1/detector-explainability/${identifier}`);
      if (res.ok) {
        const data = await res.json();
        setSelectedExplanation(data);
        if (data.root_evidence && data.root_evidence.length > 0) {
          setSelectedEvidence(data.root_evidence[0]);
        }
        // Fetch Graph & Validation
        fetchGraph(identifier);
        fetchValidation(identifier);
      } else {
        setErrorMsg(`Failed to retrieve explanation '${identifier}'`);
      }
    } catch (e) {
      console.warn("Could not fetch explanation details:", e);
      setErrorMsg(`Error fetching explanation: ${e.message}`);
    } finally {
      setLoading(false);
    }
  };

  const fetchGraph = async (identifier) => {
    try {
      const resJson = await fetch(`/api/v1/detector-explainability/${identifier}/graph?format=json`);
      if (resJson.ok) {
        const gJson = await resJson.json();
        setGraphData(gJson);
      }
      const resMmd = await fetch(`/api/v1/detector-explainability/${identifier}/graph?format=mermaid`);
      if (resMmd.ok) {
        const mmdText = await resMmd.text();
        setMermaidGraph(mmdText);
      }
    } catch (e) {
      console.warn("Failed to fetch graph:", e);
    }
  };

  const fetchValidation = async (identifier) => {
    try {
      const res = await fetch(`/api/v1/detector-explainability/${identifier}/validate`);
      if (res.ok) {
        const valData = await res.json();
        setValidationResult(valData);
      }
    } catch (e) {
      console.warn("Failed to run validation:", e);
    }
  };

  const executeRebuild = async () => {
    if (!selectedExplanation) return;
    setLoading(true);
    setErrorMsg(null);
    setSuccessMsg(null);
    try {
      const execId = selectedExplanation.execution_id;
      const res = await fetch(`/api/v1/detector-explainability/${execId}/rebuild`, {
        method: 'POST',
      });
      if (res.ok) {
        const data = await res.json();
        setSelectedExplanation(data);
        setSuccessMsg(`Successfully rebuilt explanation snapshot for '${execId}'!`);
        fetchValidation(execId);
      } else {
        const err = await res.json();
        setErrorMsg(`Rebuild failed: ${err.detail || 'Unknown error'}`);
      }
    } catch (e) {
      setErrorMsg(`Rebuild request failed: ${e.message}`);
    } finally {
      setLoading(false);
    }
  };

  const executeDiff = async () => {
    if (!baselineExecId.trim() || !candidateExecId.trim()) {
      setErrorMsg("Please provide both Baseline and Candidate execution IDs.");
      return;
    }
    setLoading(true);
    setErrorMsg(null);
    setSuccessMsg(null);
    setDiffDelta(null);
    try {
      const res = await fetch('/api/v1/detector-explainability/diff', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          baseline_execution_id: baselineExecId.trim(),
          candidate_execution_id: candidateExecId.trim(),
        }),
      });
      if (res.ok) {
        const data = await res.json();
        setDiffDelta(data);
        setSuccessMsg("Diff successfully computed!");
      } else {
        const err = await res.json();
        setErrorMsg(`Diff failed: ${err.detail || 'Unknown error'}`);
      }
    } catch (e) {
      setErrorMsg(`Diff request failed: ${e.message}`);
    } finally {
      setLoading(false);
    }
  };

  const filteredExplanations = explanations.filter((item) => {
    if (!searchQuery) return true;
    const q = searchQuery.toLowerCase();
    return (
      (item.explanation_id && item.explanation_id.toLowerCase().includes(q)) ||
      (item.execution_id && item.execution_id.toLowerCase().includes(q)) ||
      (item.detector_id && item.detector_id.toLowerCase().includes(q)) ||
      (item.case_id && item.case_id.toLowerCase().includes(q)) ||
      (item.result && item.result.toLowerCase().includes(q))
    );
  });

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="bg-surface-elevated border border-border p-5 rounded-lg flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-3">
            <h2 className="text-xl font-bold text-text">Detector Explainability & Evidence Attribution</h2>
            <span className="px-2.5 py-0.5 text-xs font-semibold rounded-full bg-primary/20 text-primary border border-primary/30">
              Phase 196
            </span>
            <span className="px-2.5 py-0.5 text-xs font-medium rounded-full bg-surface-subtle text-text-secondary border border-border">
              Deterministic Reasoning
            </span>
          </div>
          <p className="text-sm text-text-secondary mt-1 max-w-3xl">
            Deterministic causal tracing: answer why a detector triggered or remained silent, inspect captured immutable evidence artifacts, verify decision logic, and isolate behavior shifts.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={fetchExplanations}
            disabled={loading}
            className="px-3.5 py-2 text-xs font-medium rounded-md bg-surface border border-border text-text hover:bg-surface-hover transition-colors"
          >
            {loading ? 'Refreshing...' : 'Refresh Telemetry'}
          </button>
          {selectedExplanation && (
            <button
              onClick={executeRebuild}
              disabled={loading}
              className="px-3.5 py-2 text-xs font-medium rounded-md bg-primary text-primary-foreground hover:bg-primary/90 transition-colors shadow-sm"
              title="Deterministically rebuild explanation snapshot from raw source records"
            >
              Rebuild Snapshot
            </button>
          )}
        </div>
      </div>

      {/* Scientific Limitation Disclaimer */}
      <div className="bg-amber-950/20 border border-amber-800/40 p-3 rounded-lg text-xs text-amber-300/90 flex items-start gap-2.5">
        <span className="font-bold text-amber-400 shrink-0">RESEARCH NOTICE:</span>
        <span>
          Detector explainability reflects recorded execution telemetry, rule activations, and captured evidence artifacts. It provides deterministic insight into why a detector triggered or remained silent on a specific input, but does not constitute an automated guarantee of target security or vulnerability absence in untested environments.
        </span>
      </div>

      {/* Notifications */}
      {errorMsg && (
        <div className="bg-red-950/40 border border-red-800/50 p-3 rounded-md text-xs text-red-300">
          <strong>Error:</strong> {errorMsg}
        </div>
      )}
      {successMsg && (
        <div className="bg-emerald-950/40 border border-emerald-800/50 p-3 rounded-md text-xs text-emerald-300">
          <strong>Success:</strong> {successMsg}
        </div>
      )}

      {/* Main Layout Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column: Explanations List */}
        <div className="lg:col-span-4 space-y-4">
          <div className="bg-surface-elevated border border-border rounded-lg p-4 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-text">Recorded Explanations</h3>
              <span className="text-xs text-text-secondary">{filteredExplanations.length} records</span>
            </div>

            <input
              type="text"
              placeholder="Filter by detector, case, result..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full text-xs bg-surface border border-border rounded px-3 py-1.5 text-text focus:outline-none focus:border-primary"
            />

            <div className="divide-y divide-border/50 max-h-[600px] overflow-y-auto space-y-1">
              {filteredExplanations.length === 0 ? (
                <div className="py-6 text-center text-xs text-text-secondary">
                  No explanation records stored yet.
                </div>
              ) : (
                filteredExplanations.map((item) => {
                  const isSelected = selectedExplanation && (
                    selectedExplanation.explanation_id === item.explanation_id ||
                    selectedExplanation.execution_id === item.execution_id
                  );
                  const isTrigger = item.result === 'TRIGGER';
                  return (
                    <div
                      key={item.explanation_id || item.execution_id}
                      onClick={() => fetchExplanationDetails(item.execution_id || item.explanation_id)}
                      className={`p-3 rounded-md cursor-pointer transition-colors text-xs ${
                        isSelected
                          ? 'bg-primary/10 border border-primary/30 text-text'
                          : 'hover:bg-surface text-text-secondary hover:text-text'
                      }`}
                    >
                      <div className="flex items-center justify-between font-mono font-medium">
                        <span className="truncate max-w-[180px]">{item.detector_id}</span>
                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                            isTrigger ? 'bg-red-500/20 text-red-400' : 'bg-green-500/20 text-green-400'
                          }`}
                        >
                          {item.result}
                        </span>
                      </div>
                      <div className="flex items-center justify-between mt-1 text-[11px] text-text-muted">
                        <span>Case: {item.case_id || 'synthetic'}</span>
                        <span>Conf: {typeof item.confidence === 'number' ? (item.confidence * 100).toFixed(0) : 0}%</span>
                      </div>
                      <div className="flex items-center justify-between mt-1 text-[10px] text-text-muted">
                        <span className="font-mono">{item.completeness || 'COMPLETE'}</span>
                        <span>{item.created_at ? new Date(item.created_at).toLocaleTimeString() : ''}</span>
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </div>
        </div>

        {/* Right Column: Detailed Cockpit Tabs */}
        <div className="lg:col-span-8 space-y-4">
          {/* SubTab Navigation */}
          <div className="flex flex-wrap gap-1 border-b border-border pb-2">
            {[
              { id: 'overview', label: 'Overview' },
              { id: 'trace', label: 'Decision Trace' },
              { id: 'evidence', label: 'Evidence Artifacts' },
              { id: 'rules', label: 'Rules & Logic' },
              { id: 'features', label: 'Features' },
              { id: 'graph', label: 'Causality Graph' },
              { id: 'validation', label: 'Factual Validation' },
              { id: 'diff', label: 'Root Cause Diff' },
            ].map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveSubTab(tab.id)}
                className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors ${
                  activeSubTab === tab.id
                    ? 'bg-primary text-primary-foreground'
                    : 'text-text-secondary hover:text-text hover:bg-surface'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>

          {/* SubTab Content */}
          {!selectedExplanation && activeSubTab !== 'diff' ? (
            <div className="bg-surface-elevated border border-border rounded-lg p-8 text-center text-xs text-text-secondary">
              Select an explanation record from the left panel to inspect details.
            </div>
          ) : (
            <>
              {/* 1. OVERVIEW */}
              {activeSubTab === 'overview' && selectedExplanation && (
                <div className="bg-surface-elevated border border-border rounded-lg p-5 space-y-5">
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                    <div className="bg-surface p-3 rounded border border-border/70">
                      <div className="text-[10px] text-text-secondary uppercase">Result</div>
                      <div className={`text-base font-bold mt-0.5 ${selectedExplanation.result === 'TRIGGER' ? 'text-red-400' : 'text-green-400'}`}>
                        {selectedExplanation.result}
                      </div>
                    </div>
                    <div className="bg-surface p-3 rounded border border-border/70">
                      <div className="text-[10px] text-text-secondary uppercase">Confidence</div>
                      <div className="text-base font-bold text-text mt-0.5">
                        {(selectedExplanation.confidence * 100).toFixed(1)}%
                      </div>
                    </div>
                    <div className="bg-surface p-3 rounded border border-border/70">
                      <div className="text-[10px] text-text-secondary uppercase">Completeness</div>
                      <div className="text-base font-bold text-cyan-400 mt-0.5">
                        {selectedExplanation.completeness}
                      </div>
                    </div>
                    <div className="bg-surface p-3 rounded border border-border/70">
                      <div className="text-[10px] text-text-secondary uppercase">Evidence Items</div>
                      <div className="text-base font-bold text-amber-400 mt-0.5">
                        {selectedExplanation.root_evidence ? selectedExplanation.root_evidence.length : 0}
                      </div>
                    </div>
                  </div>

                  <div className="space-y-2">
                    <h4 className="text-xs font-semibold text-text uppercase tracking-wider">Executive Summary</h4>
                    <p className="text-xs text-text bg-surface p-3.5 rounded border border-border font-mono leading-relaxed">
                      {selectedExplanation.summary || "No summary string provided."}
                    </p>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs font-mono">
                    <div className="bg-surface p-3 rounded border border-border/70 space-y-1.5">
                      <div><span className="text-text-secondary">Explanation ID:</span> {selectedExplanation.explanation_id}</div>
                      <div><span className="text-text-secondary">Execution ID:</span> {selectedExplanation.execution_id}</div>
                      <div><span className="text-text-secondary">Detector:</span> {selectedExplanation.detector_id} (v{selectedExplanation.detector_version})</div>
                      <div><span className="text-text-secondary">Case ID:</span> {selectedExplanation.case_id || 'N/A'}</div>
                    </div>
                    <div className="bg-surface p-3 rounded border border-border/70 space-y-1.5">
                      <div><span className="text-text-secondary">Trace Status:</span> {selectedExplanation.trace_status}</div>
                      <div><span className="text-text-secondary">Hash (SHA-256):</span> {selectedExplanation.explanation_hash ? selectedExplanation.explanation_hash.substring(0, 24) + '...' : 'N/A'}</div>
                      <div><span className="text-text-secondary">Transformations:</span> {selectedExplanation.transformation_chain ? selectedExplanation.transformation_chain.length : 0} steps</div>
                      <div><span className="text-text-secondary">Claims Count:</span> {selectedExplanation.claims ? selectedExplanation.claims.length : 0} verified</div>
                    </div>
                  </div>
                </div>
              )}

              {/* 2. DECISION TRACE */}
              {activeSubTab === 'trace' && selectedExplanation && (
                <div className="bg-surface-elevated border border-border rounded-lg p-5 space-y-5">
                  <h4 className="text-xs font-semibold text-text uppercase tracking-wider">Decision Logic & Execution Flow</h4>

                  {selectedExplanation.decision_trace ? (
                    <div className="bg-surface p-4 rounded border border-border space-y-3 text-xs font-mono">
                      <div className="flex justify-between border-b border-border pb-2">
                        <span className="text-text-secondary">Boolean Policy:</span>
                        <span className="font-bold text-primary">{selectedExplanation.decision_trace.boolean_policy}</span>
                      </div>
                      <div className="flex justify-between border-b border-border pb-2">
                        <span className="text-text-secondary">Confidence Formula:</span>
                        <span>{selectedExplanation.decision_trace.confidence_formula || 'DIRECT_CONFIDENCE'}</span>
                      </div>
                      <div className="space-y-1">
                        <span className="text-text-secondary">Rules Triggered:</span>
                        <div className="flex flex-wrap gap-1.5 mt-1">
                          {selectedExplanation.decision_trace.rules_triggered && selectedExplanation.decision_trace.rules_triggered.length > 0 ? (
                            selectedExplanation.decision_trace.rules_triggered.map(r => (
                              <span key={r} className="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
                                {r}
                              </span>
                            ))
                          ) : (
                            <span className="text-text-secondary">(none)</span>
                          )}
                        </div>
                      </div>
                      <div className="space-y-1">
                        <span className="text-text-secondary">Rules Failed / Silent:</span>
                        <div className="flex flex-wrap gap-1.5 mt-1">
                          {selectedExplanation.decision_trace.rules_failed && selectedExplanation.decision_trace.rules_failed.length > 0 ? (
                            selectedExplanation.decision_trace.rules_failed.map(r => (
                              <span key={r} className="px-2 py-0.5 rounded bg-red-500/20 text-red-400 border border-red-500/30">
                                {r}
                              </span>
                            ))
                          ) : (
                            <span className="text-text-secondary">(none)</span>
                          )}
                        </div>
                      </div>
                    </div>
                  ) : (
                    <div className="p-4 bg-surface rounded border border-border text-xs text-text-secondary">
                      No decision trace recorded (Completeness: {selectedExplanation.completeness}).
                    </div>
                  )}

                  {/* Transformation chain */}
                  <h4 className="text-xs font-semibold text-text uppercase tracking-wider mt-4">Transformation Pipeline</h4>
                  {selectedExplanation.transformation_chain && selectedExplanation.transformation_chain.length > 0 ? (
                    <div className="overflow-x-auto">
                      <table className="w-full text-xs text-left">
                        <thead className="bg-surface text-text-secondary uppercase text-[10px]">
                          <tr>
                            <th className="p-2.5">Step</th>
                            <th className="p-2.5">Transformation</th>
                            <th className="p-2.5">Input</th>
                            <th className="p-2.5">Output</th>
                            <th className="p-2.5 text-right">Duration</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-border/50 font-mono">
                          {selectedExplanation.transformation_chain.map((step, idx) => (
                            <tr key={idx} className="hover:bg-surface/50">
                              <td className="p-2.5 font-bold">{step.step_index}</td>
                              <td className="p-2.5 text-primary">{step.transformation_type}</td>
                              <td className="p-2.5 text-text-secondary truncate max-w-[150px]">{JSON.stringify(step.input_value)}</td>
                              <td className="p-2.5 text-text truncate max-w-[150px]">{JSON.stringify(step.output_value)}</td>
                              <td className="p-2.5 text-right text-text-secondary">{step.duration_ms ? `${step.duration_ms.toFixed(1)}ms` : '-'}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  ) : (
                    <div className="text-xs text-text-secondary italic">No input transformations recorded.</div>
                  )}
                </div>
              )}

              {/* 3. EVIDENCE ARTIFACTS */}
              {activeSubTab === 'evidence' && selectedExplanation && (
                <div className="bg-surface-elevated border border-border rounded-lg p-5 space-y-4">
                  <h4 className="text-xs font-semibold text-text uppercase tracking-wider">Root Evidence Artifacts</h4>
                  <div className="grid grid-cols-1 md:grid-cols-12 gap-4">
                    <div className="md:col-span-5 space-y-2 max-h-[500px] overflow-y-auto">
                      {selectedExplanation.root_evidence && selectedExplanation.root_evidence.map((ev) => (
                        <div
                          key={ev.evidence_id}
                          onClick={() => setSelectedEvidence(ev)}
                          className={`p-3 rounded border text-xs cursor-pointer transition-colors ${
                            selectedEvidence && selectedEvidence.evidence_id === ev.evidence_id
                              ? 'bg-primary/10 border-primary/40'
                              : 'bg-surface border-border hover:border-border-hover'
                          }`}
                        >
                          <div className="flex justify-between items-center font-bold font-mono">
                            <span>{ev.evidence_id}</span>
                            <span className="px-1.5 py-0.5 text-[10px] rounded bg-surface-subtle text-text-secondary">
                              {ev.role}
                            </span>
                          </div>
                          <div className="text-[11px] text-text-secondary mt-1">
                            Strength: <span className="text-primary font-medium">{ev.strength}</span> | Source: {ev.source_type}
                          </div>
                          <div className="text-[10px] text-text-muted mt-1 font-mono truncate">
                            SHA: {ev.content_hash}
                          </div>
                        </div>
                      ))}
                    </div>

                    <div className="md:col-span-7 bg-surface p-4 rounded border border-border">
                      {selectedEvidence ? (
                        <div className="space-y-3 text-xs">
                          <div className="flex justify-between items-center border-b border-border pb-2">
                            <h5 className="font-bold text-text font-mono">{selectedEvidence.evidence_id}</h5>
                            <span className="font-mono text-[10px] text-text-secondary">Role: {selectedEvidence.role}</span>
                          </div>
                          <div className="space-y-1 font-mono text-[11px]">
                            <div><span className="text-text-secondary">Hash:</span> {selectedEvidence.content_hash}</div>
                            <div><span className="text-text-secondary">Source URI:</span> {selectedEvidence.source_location ? selectedEvidence.source_location.uri : 'N/A'}</div>
                            <div><span className="text-text-secondary">Line / Span:</span> {selectedEvidence.source_location ? `${selectedEvidence.source_location.start_offset ?? '-'}..${selectedEvidence.source_location.end_offset ?? '-'}` : 'N/A'}</div>
                          </div>
                          <div>
                            <div className="text-[11px] text-text-secondary mb-1">Payload Content:</div>
                            <pre className="bg-black/40 p-3 rounded border border-border/80 font-mono text-[11px] text-text overflow-x-auto max-h-[300px]">
                              {JSON.stringify(selectedEvidence.payload, null, 2)}
                            </pre>
                          </div>
                        </div>
                      ) : (
                        <div className="py-8 text-center text-xs text-text-secondary">
                          Select an evidence artifact to view payload.
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              )}

              {/* 4. RULES & LOGIC */}
              {activeSubTab === 'rules' && selectedExplanation && (
                <div className="bg-surface-elevated border border-border rounded-lg p-5 space-y-4">
                  <h4 className="text-xs font-semibold text-text uppercase tracking-wider">Evaluated Detector Rules</h4>
                  {selectedExplanation.rules_evaluated && selectedExplanation.rules_evaluated.length > 0 ? (
                    <div className="overflow-x-auto">
                      <table className="w-full text-xs text-left">
                        <thead className="bg-surface text-text-secondary uppercase text-[10px]">
                          <tr>
                            <th className="p-2.5">Rule ID</th>
                            <th className="p-2.5">Status</th>
                            <th className="p-2.5">Weight</th>
                            <th className="p-2.5">Contribution</th>
                            <th className="p-2.5">Description</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-border/50 font-mono">
                          {selectedExplanation.rules_evaluated.map((r) => {
                            const isTriggered = selectedExplanation.rules_triggered &&
                              selectedExplanation.rules_triggered.some(tr => tr.rule_id === r.rule_id);
                            return (
                              <tr key={r.rule_id} className="hover:bg-surface/50">
                                <td className="p-2.5 font-bold">{r.rule_id}</td>
                                <td className="p-2.5">
                                  <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                                    isTriggered ? 'bg-emerald-500/20 text-emerald-400' : 'bg-red-500/20 text-red-400'
                                  }`}>
                                    {isTriggered ? 'TRIGGERED' : 'SILENT'}
                                  </span>
                                </td>
                                <td className="p-2.5">{r.weight.toFixed(2)}</td>
                                <td className="p-2.5 text-primary">{r.contribution_type}</td>
                                <td className="p-2.5 text-text-secondary font-sans">{r.description || '-'}</td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                  ) : (
                    <div className="text-xs text-text-secondary italic">No explicit rules exposed by this detector.</div>
                  )}
                </div>
              )}

              {/* 5. FEATURES */}
              {activeSubTab === 'features' && selectedExplanation && (
                <div className="bg-surface-elevated border border-border rounded-lg p-5 space-y-4">
                  <h4 className="text-xs font-semibold text-text uppercase tracking-wider">Feature Contributions</h4>
                  {selectedExplanation.feature_contributions && selectedExplanation.feature_contributions.length > 0 ? (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                      {selectedExplanation.feature_contributions.map((f, idx) => (
                        <div key={idx} className="bg-surface p-3 rounded border border-border space-y-1.5 text-xs font-mono">
                          <div className="flex justify-between items-center font-bold">
                            <span className="text-primary">{f.feature_name}</span>
                            <span className="text-text-secondary text-[11px]">Score: {f.contribution_score.toFixed(2)}</span>
                          </div>
                          <div className="text-[11px] text-text-secondary">
                            <div>Observed: <span className="text-text">{JSON.stringify(f.observed_value)}</span></div>
                            {f.expected_value !== null && f.expected_value !== undefined && (
                              <div>Expected: <span className="text-text">{JSON.stringify(f.expected_value)}</span></div>
                            )}
                            {f.sensitivity && <div>Sensitivity: {f.sensitivity}</div>}
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="text-xs text-text-secondary italic">No feature contributions normalized for this execution.</div>
                  )}
                </div>
              )}

              {/* 6. CAUSALITY GRAPH */}
              {activeSubTab === 'graph' && selectedExplanation && (
                <div className="bg-surface-elevated border border-border rounded-lg p-5 space-y-4">
                  <div className="flex justify-between items-center">
                    <h4 className="text-xs font-semibold text-text uppercase tracking-wider">Multi-Dimensional Causality Graph</h4>
                    <div className="text-xs text-text-secondary">
                      {graphData ? `${graphData.nodes.length} Nodes, ${graphData.edges.length} Edges` : ''}
                    </div>
                  </div>

                  {mermaidGraph ? (
                    <div className="space-y-3">
                      <div className="text-[11px] text-text-secondary">Mermaid Flow Definition:</div>
                      <pre className="bg-black/50 p-4 rounded border border-border text-[11px] font-mono text-emerald-400 overflow-x-auto max-h-[350px]">
                        {mermaidGraph}
                      </pre>
                    </div>
                  ) : (
                    <div className="text-xs text-text-secondary italic">Graph data not ready.</div>
                  )}
                </div>
              )}

              {/* 7. FACTUAL VALIDATION */}
              {activeSubTab === 'validation' && selectedExplanation && (
                <div className="bg-surface-elevated border border-border rounded-lg p-5 space-y-4">
                  <div className="flex justify-between items-center">
                    <h4 className="text-xs font-semibold text-text uppercase tracking-wider">Factual Integrity Validation</h4>
                    {validationResult && (
                      <span className={`px-2.5 py-0.5 rounded text-xs font-bold ${
                        validationResult.valid ? 'bg-emerald-500/20 text-emerald-400' : 'bg-red-500/20 text-red-400'
                      }`}>
                        {validationResult.valid ? 'PASSED' : 'FAILED'}
                      </span>
                    )}
                  </div>

                  {validationResult ? (
                    <div className="space-y-4 text-xs">
                      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                        <div className="bg-surface p-3 rounded border border-border">
                          <div className="text-[10px] text-text-secondary uppercase">Claim Coverage</div>
                          <div className="text-base font-bold text-text mt-0.5">
                            {(validationResult.claim_coverage_score * 100).toFixed(1)}%
                          </div>
                        </div>
                        <div className="bg-surface p-3 rounded border border-border">
                          <div className="text-[10px] text-text-secondary uppercase">Checks Run</div>
                          <div className="text-base font-bold text-text mt-0.5">{validationResult.checks_performed.length}</div>
                        </div>
                        <div className="bg-surface p-3 rounded border border-border">
                          <div className="text-[10px] text-text-secondary uppercase">Errors</div>
                          <div className="text-base font-bold text-red-400 mt-0.5">{validationResult.errors.length}</div>
                        </div>
                        <div className="bg-surface p-3 rounded border border-border">
                          <div className="text-[10px] text-text-secondary uppercase">Warnings</div>
                          <div className="text-base font-bold text-yellow-400 mt-0.5">{validationResult.warnings.length}</div>
                        </div>
                      </div>

                      {validationResult.errors.length > 0 && (
                        <div className="bg-red-950/20 border border-red-800/40 p-3 rounded space-y-1">
                          <div className="font-bold text-red-400">Integrity Errors:</div>
                          {validationResult.errors.map((e, idx) => (
                            <div key={idx} className="text-red-300 font-mono text-[11px]">• {e}</div>
                          ))}
                        </div>
                      )}

                      {validationResult.warnings.length > 0 && (
                        <div className="bg-amber-950/20 border border-amber-800/40 p-3 rounded space-y-1">
                          <div className="font-bold text-amber-400">Warnings:</div>
                          {validationResult.warnings.map((w, idx) => (
                            <div key={idx} className="text-amber-300 font-mono text-[11px]">• {w}</div>
                          ))}
                        </div>
                      )}
                    </div>
                  ) : (
                    <div className="text-xs text-text-secondary italic">Validation pending.</div>
                  )}
                </div>
              )}

              {/* 8. ROOT CAUSE DIFF */}
              {activeSubTab === 'diff' && (
                <div className="bg-surface-elevated border border-border rounded-lg p-5 space-y-5">
                  <div className="flex justify-between items-center">
                    <h4 className="text-xs font-semibold text-text uppercase tracking-wider">Root-Cause Behavior Shift Diff</h4>
                    <span className="text-[11px] text-text-secondary">Phase 195 & 196 Regression Integration</span>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="space-y-1">
                      <label className="text-[11px] text-text-secondary uppercase font-semibold">Baseline Execution ID</label>
                      <input
                        type="text"
                        placeholder="e.g. exec-001"
                        value={baselineExecId}
                        onChange={(e) => setBaselineExecId(e.target.value)}
                        className="w-full text-xs bg-surface border border-border rounded px-3 py-2 text-text font-mono focus:outline-none focus:border-primary"
                      />
                    </div>
                    <div className="space-y-1">
                      <label className="text-[11px] text-text-secondary uppercase font-semibold">Candidate Execution ID</label>
                      <input
                        type="text"
                        placeholder="e.g. exec-002"
                        value={candidateExecId}
                        onChange={(e) => setCandidateExecId(e.target.value)}
                        className="w-full text-xs bg-surface border border-border rounded px-3 py-2 text-text font-mono focus:outline-none focus:border-primary"
                      />
                    </div>
                  </div>

                  <div className="flex justify-end">
                    <button
                      onClick={executeDiff}
                      disabled={loading}
                      className="px-4 py-2 text-xs font-semibold rounded bg-primary text-primary-foreground hover:bg-primary/90 transition-colors shadow-sm"
                    >
                      {loading ? 'Diffing...' : 'Compute Behavioral Shift'}
                    </button>
                  </div>

                  {diffDelta && (
                    <div className="bg-surface p-4 rounded border border-border space-y-4 text-xs font-mono">
                      <div className="flex justify-between border-b border-border pb-2">
                        <span className="text-text-secondary">Outcome Transition:</span>
                        <span className="font-bold text-primary">
                          {diffDelta.baseline_result} ➔ {diffDelta.candidate_result}
                        </span>
                      </div>
                      <div className="flex justify-between border-b border-border pb-2">
                        <span className="text-text-secondary">Confidence Delta:</span>
                        <span className={diffDelta.confidence_delta < 0 ? 'text-red-400' : 'text-green-400'}>
                          {diffDelta.confidence_delta > 0 ? `+${diffDelta.confidence_delta.toFixed(2)}` : diffDelta.confidence_delta.toFixed(2)}
                        </span>
                      </div>
                      <div>
                        <div className="text-text-secondary mb-1">Root Cause Explanation:</div>
                        <div className="bg-black/30 p-3 rounded border border-border/80 text-text font-sans">
                          {diffDelta.root_cause_explanation}
                        </div>
                      </div>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div>
                          <div className="text-emerald-400 font-bold mb-1">Rules Added / Triggered:</div>
                          <div className="text-text-secondary">
                            {diffDelta.rules_added && diffDelta.rules_added.length > 0 ? diffDelta.rules_added.join(', ') : '(none)'}
                          </div>
                        </div>
                        <div>
                          <div className="text-red-400 font-bold mb-1">Rules Removed / Suppressed:</div>
                          <div className="text-text-secondary">
                            {diffDelta.rules_removed && diffDelta.rules_removed.length > 0 ? diffDelta.rules_removed.join(', ') : '(none)'}
                          </div>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
