import React, { useState, useEffect } from 'react';
import {
  Shield,
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  Play,
  RotateCcw,
  Download,
  FileText,
  Clock,
  Layers,
  CheckCircle,
  XCircle,
  HelpCircle,
  ExternalLink,
  ChevronDown,
  ChevronRight,
  Filter,
  Activity,
  Terminal,
  Zap,
  RefreshCw,
} from 'lucide-react';
import {
  runSimulation,
  getLatestSimulation,
  evaluateFailureScenario,
  exportSimulationManifest,
  exportSafetyReviewReport,
} from '../api/workflowSimulation';

const FAILURE_SCENARIOS = [
  { value: 'PREREQUISITE_PRODUCES_NO_OUTPUT', label: 'Prerequisite Produces No Output' },
  { value: 'EVIDENCE_MISSING', label: 'Mandatory Evidence Missing' },
  { value: 'EVIDENCE_INTEGRITY_FAILED', label: 'Evidence Cryptographic Hash Mismatch' },
  { value: 'CAPABILITY_UNAVAILABLE', label: 'Capability Missing / Dependency Fault' },
  { value: 'SCHEMA_MISMATCH', label: 'Input / Output Schema Incompatibility' },
  { value: 'PLAN_REVISION_STALE', label: 'Plan Revision Superseded' },
  { value: 'AUTHORIZATION_UNCONFIRMED', label: 'Scope Authorization Missing' },
  { value: 'BUDGET_EXCEEDED', label: 'Offline Execution Budget Exceeded' },
  { value: 'OPERATION_TIMEOUT', label: 'Execution Timeout Exceeded' },
];

export default function WorkflowSimulationCockpit({ planId, currentPlan, onSimulationComplete }) {
  const [snapshot, setSnapshot] = useState(null);
  const [loading, setLoading] = useState(true);
  const [simulating, setSimulating] = useState(false);
  const [activeTab, setActiveTab] = useState('overview'); // 'overview', 'steps', 'handoffs', 'scenarios'
  const [stepFilter, setStepFilter] = useState('ALL');
  const [expandedStepId, setExpandedStepId] = useState(null);

  // Scenario state
  const [selectedScenario, setSelectedScenario] = useState('OPERATION_TIMEOUT');
  const [scenarioStepId, setScenarioStepId] = useState('');
  const [scenarioResult, setScenarioResult] = useState(null);
  const [evaluatingScenario, setEvaluatingScenario] = useState(false);

  // Export Modal
  const [exportModal, setExportModal] = useState({ open: false, title: '', content: '', format: 'text' });

  useEffect(() => {
    if (planId) {
      loadLatestSimulation();
    }
  }, [planId]);

  async function loadLatestSimulation() {
    setLoading(true);
    try {
      const data = await getLatestSimulation(planId);
      if (data && data.simulation_id) {
        setSnapshot(data);
      }
    } catch (err) {
      console.warn('Failed to load latest simulation:', err);
    } finally {
      setLoading(false);
    }
  }

  async function handleRunSimulation() {
    setSimulating(true);
    try {
      const res = await runSimulation(planId);
      setSnapshot(res);
      if (onSimulationComplete) {
        onSimulationComplete(res);
      }
    } catch (err) {
      console.error('Simulation failed:', err);
    } finally {
      setSimulating(false);
    }
  }

  async function handleEvaluateScenario() {
    if (!planId) return;
    setEvaluatingScenario(true);
    try {
      const res = await evaluateFailureScenario(planId, selectedScenario, scenarioStepId || null);
      setScenarioResult(res);
    } catch (err) {
      console.error('Scenario evaluation failed:', err);
    } finally {
      setEvaluatingScenario(false);
    }
  }

  async function handleExportManifest() {
    if (!snapshot) return;
    try {
      const manifest = await exportSimulationManifest(snapshot.simulation_id);
      setExportModal({
        open: true,
        title: `Simulation Manifest (${snapshot.simulation_id})`,
        content: JSON.stringify(manifest, null, 2),
        format: 'json',
      });
    } catch (err) {
      console.error('Export manifest error:', err);
    }
  }

  async function handleExportReport() {
    if (!snapshot) return;
    try {
      const report = await exportSafetyReviewReport(snapshot.simulation_id);
      setExportModal({
        open: true,
        title: `Pre-Execution Safety Review (${snapshot.simulation_id})`,
        content: report,
        format: 'markdown',
      });
    } catch (err) {
      console.error('Export report error:', err);
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center p-12 text-slate-400">
        <RefreshCw className="w-6 h-6 animate-spin mr-3 text-cyan-400" />
        <span>Loading simulation telemetry...</span>
      </div>
    );
  }

  const outcomeColors = {
    SIMULATED_SUCCESS: 'text-emerald-400 bg-emerald-950/60 border-emerald-800/80',
    SIMULATED_FEASIBLE_WITH_WARNINGS: 'text-amber-400 bg-amber-950/60 border-amber-800/80',
    SIMULATED_REQUIRES_APPROVAL: 'text-cyan-400 bg-cyan-950/60 border-cyan-800/80',
    SIMULATED_BLOCKED: 'text-rose-400 bg-rose-950/60 border-rose-800/80',
    SIMULATED_FAILED: 'text-red-400 bg-red-950/60 border-red-800/80',
  };

  const currentOutcome = snapshot?.overall_outcome || 'SIMULATED_FEASIBLE_WITH_WARNINGS';
  const outcomeBadgeClass = outcomeColors[currentOutcome] || 'text-slate-400 bg-slate-800 border-slate-700';

  const impact = snapshot?.impact_analysis;
  const stepResultsList = snapshot ? Object.values(snapshot.step_results || {}) : [];

  const filteredSteps = stepResultsList.filter((step) => {
    if (stepFilter === 'READY') return step.predicted_outcome.includes('READY');
    if (stepFilter === 'WARNING') return step.predicted_outcome.includes('WARNING');
    if (stepFilter === 'BLOCKED') return step.predicted_outcome.includes('BLOCKED');
    return true;
  });

  return (
    <div className="space-y-6">
      {/* Top Header & Action Bar */}
      <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-5 shadow-lg backdrop-blur">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="flex items-center space-x-3">
              <span className="px-2.5 py-1 text-xs font-mono font-semibold rounded border border-cyan-500/40 bg-cyan-950/50 text-cyan-300">
                STAGE 377
              </span>
              <h2 className="text-xl font-bold text-slate-100 flex items-center">
                Pre-Execution Workflow Simulation & Impact Preview
              </h2>
            </div>
            <p className="text-xs text-slate-400 mt-1">
              Deterministic offline analytical preview. Enforces zero target network calls and zero tool execution.
            </p>
          </div>

          <div className="flex items-center space-x-2">
            <button
              onClick={handleRunSimulation}
              disabled={simulating}
              className="flex items-center space-x-2 px-3.5 py-1.5 bg-cyan-600 hover:bg-cyan-500 disabled:bg-slate-800 text-white text-xs font-medium rounded-lg shadow transition"
            >
              {simulating ? (
                <>
                  <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                  <span>Simulating...</span>
                </>
              ) : (
                <>
                  <Play className="w-3.5 h-3.5 fill-current" />
                  <span>Run Simulation</span>
                </>
              )}
            </button>

            <button
              onClick={handleExportReport}
              disabled={!snapshot}
              className="flex items-center space-x-1.5 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 disabled:opacity-50 text-slate-200 text-xs font-medium rounded-lg border border-slate-700 transition"
            >
              <FileText className="w-3.5 h-3.5 text-slate-400" />
              <span>Safety Review</span>
            </button>

            <button
              onClick={handleExportManifest}
              disabled={!snapshot}
              className="flex items-center space-x-1.5 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 disabled:opacity-50 text-slate-200 text-xs font-medium rounded-lg border border-slate-700 transition"
            >
              <Download className="w-3.5 h-3.5 text-slate-400" />
              <span>Manifest</span>
            </button>
          </div>
        </div>

        {/* Safety Boundary Notice */}
        <div className="mt-4 p-3 bg-cyan-950/30 border border-cyan-800/40 rounded-lg flex items-start space-x-3 text-xs text-cyan-200">
          <Shield className="w-4 h-4 text-cyan-400 shrink-0 mt-0.5" />
          <div>
            <span className="font-semibold text-cyan-300">Safety Invariant (HZN-377): </span>
            This simulation preview is computed offline. Zero capabilities are dispatched, zero network requests are issued (
            <code className="text-cyan-300 font-mono">max_offline_requests_budget = 0</code>), and predicted data carries explicit hypothetical provenance. Simulation does not authorize execution.
          </div>
        </div>

        {/* Stale Warning Banner */}
        {snapshot?.is_stale && (
          <div className="mt-3 p-3 bg-amber-950/40 border border-amber-800/60 rounded-lg flex items-start space-x-3 text-xs text-amber-200">
            <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
            <div>
              <span className="font-semibold text-amber-300">Simulation Is Stale: </span>
              The underlying workflow plan or capability definitions have changed since this simulation was generated.
              <ul className="list-disc list-inside mt-1 text-amber-300/90 font-mono text-[11px]">
                {snapshot.stale_reasons.map((r, i) => (
                  <li key={i}>{r}</li>
                ))}
              </ul>
            </div>
          </div>
        )}
      </div>

      {/* Snapshot Summary Cards */}
      {snapshot && (
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
          <div className={`p-3.5 rounded-xl border ${outcomeBadgeClass} flex flex-col justify-between`}>
            <span className="text-[11px] font-medium tracking-wide uppercase opacity-75">Simulated Outcome</span>
            <div className="text-sm font-bold font-mono mt-1 break-words">
              {snapshot.overall_outcome.replace('SIMULATED_', '')}
            </div>
          </div>

          <div className="p-3.5 rounded-xl border border-slate-800 bg-slate-900/60 flex flex-col justify-between">
            <span className="text-[11px] font-medium text-slate-400 tracking-wide uppercase">Critical Path</span>
            <div className="text-lg font-bold font-mono text-cyan-400 mt-1 flex items-baseline">
              ~{impact?.resources?.estimated_total_duration_seconds?.toFixed(1) || '0.0'}s
            </div>
            <span className="text-[10px] text-slate-500">{impact?.resources?.concurrency_waves || 1} parallel wave(s)</span>
          </div>

          <div className="p-3.5 rounded-xl border border-slate-800 bg-slate-900/60 flex flex-col justify-between">
            <span className="text-[11px] font-medium text-slate-400 tracking-wide uppercase">Max Network</span>
            <div className="text-xs font-bold font-mono text-slate-200 mt-1 break-words">
              {impact?.resources?.max_network_interaction || 'NONE'}
            </div>
            <span className="text-[10px] text-slate-500">Interaction taxonomy</span>
          </div>

          <div className="p-3.5 rounded-xl border border-slate-800 bg-slate-900/60 flex flex-col justify-between">
            <span className="text-[11px] font-medium text-slate-400 tracking-wide uppercase">Max Mutation</span>
            <div className="text-xs font-bold font-mono text-slate-200 mt-1 break-words">
              {impact?.resources?.max_state_mutation || 'READ_ONLY'}
            </div>
            <span className="text-[10px] text-slate-500">Target/Local state</span>
          </div>

          <div className="p-3.5 rounded-xl border border-slate-800 bg-slate-900/60 flex flex-col justify-between">
            <span className="text-[11px] font-medium text-slate-400 tracking-wide uppercase">Evidence Reused</span>
            <div className="text-lg font-bold font-mono text-emerald-400 mt-1">
              {impact?.evidence?.verified_evidence_reused?.length || 0}
            </div>
            <span className="text-[10px] text-slate-500">
              {impact?.evidence?.missing_evidence_inputs?.length || 0} missing inputs
            </span>
          </div>

          <div className="p-3.5 rounded-xl border border-slate-800 bg-slate-900/60 flex flex-col justify-between">
            <span className="text-[11px] font-medium text-slate-400 tracking-wide uppercase">Warnings / Blocks</span>
            <div className="text-lg font-bold font-mono mt-1 flex items-center space-x-1">
              <span className="text-amber-400">{snapshot.warnings?.length || 0}</span>
              <span className="text-slate-600">/</span>
              <span className="text-rose-400">{snapshot.blockers?.length || 0}</span>
            </div>
            <span className="text-[10px] text-slate-500">Operational flags</span>
          </div>
        </div>
      )}

      {/* Tabs */}
      <div className="border-b border-slate-800 flex space-x-4">
        {[
          { id: 'overview', label: 'Impact Overview' },
          { id: 'steps', label: `Step Simulation (${stepResultsList.length})` },
          { id: 'handoffs', label: `Data Propagation (${snapshot?.data_handoffs?.length || 0})` },
          { id: 'scenarios', label: 'Failure Scenarios' },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`pb-2.5 text-xs font-medium border-b-2 transition ${
              activeTab === tab.id
                ? 'border-cyan-500 text-cyan-400'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab: Overview */}
      {activeTab === 'overview' && snapshot && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Target & Scope Box */}
            <div className="bg-slate-900/70 border border-slate-800 rounded-xl p-4">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300 flex items-center">
                <Shield className="w-3.5 h-3.5 text-cyan-400 mr-2" />
                Target Scope & Safety Analysis
              </h3>
              <div className="mt-3 space-y-2 text-xs">
                <div className="flex justify-between py-1 border-b border-slate-800/60">
                  <span className="text-slate-400">Target Assets Evaluated:</span>
                  <span className="text-slate-200 font-mono">
                    {impact?.target_scope?.target_assets?.join(', ') || 'None'}
                  </span>
                </div>
                <div className="flex justify-between py-1 border-b border-slate-800/60">
                  <span className="text-slate-400">Out-of-Scope Flags:</span>
                  <span className={`font-mono ${impact?.target_scope?.out_of_scope_assets?.length ? 'text-rose-400 font-bold' : 'text-emerald-400'}`}>
                    {impact?.target_scope?.out_of_scope_assets?.length
                      ? `${impact.target_scope.out_of_scope_assets.length} out-of-scope asset(s)`
                      : 'None (Clean)'}
                  </span>
                </div>
                <div className="flex justify-between py-1 border-b border-slate-800/60">
                  <span className="text-slate-400">Active Attack Steps:</span>
                  <span className="text-amber-400 font-mono font-bold">
                    {impact?.state_changes?.active_attack_steps_count || 0}
                  </span>
                </div>
                <div className="flex justify-between py-1">
                  <span className="text-slate-400">Passive Analysis Steps:</span>
                  <span className="text-slate-200 font-mono">
                    {impact?.state_changes?.passive_analysis_steps_count || 0}
                  </span>
                </div>
              </div>
            </div>

            {/* State Changes Box */}
            <div className="bg-slate-900/70 border border-slate-800 rounded-xl p-4">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300 flex items-center">
                <Zap className="w-3.5 h-3.5 text-amber-400 mr-2" />
                Projected Side-Effects & Mutations
              </h3>
              <div className="mt-3 space-y-2 text-xs">
                <div className="flex justify-between py-1 border-b border-slate-800/60">
                  <span className="text-slate-400">Filesystem Writes:</span>
                  <span className="text-slate-200 font-mono">
                    {impact?.state_changes?.filesystem_paths_written?.length || 0} path(s)
                  </span>
                </div>
                <div className="flex justify-between py-1 border-b border-slate-800/60">
                  <span className="text-slate-400">Database Mutations:</span>
                  <span className="text-slate-200 font-mono">
                    {impact?.state_changes?.database_mutations?.length || 0} table(s)
                  </span>
                </div>
                <div className="flex justify-between py-1 border-b border-slate-800/60">
                  <span className="text-slate-400">Remote State Mutations:</span>
                  <span className="text-slate-200 font-mono">
                    {impact?.state_changes?.remote_state_mutations?.length || 0} target mutation(s)
                  </span>
                </div>
                <div className="flex justify-between py-1">
                  <span className="text-slate-400">Reproducibility Digest:</span>
                  <span className="text-cyan-400 font-mono text-[11px] truncate max-w-[200px]" title={snapshot.reproducibility_fingerprint}>
                    {snapshot.reproducibility_fingerprint}
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* Blockers & Advisories */}
          {(snapshot.blockers?.length > 0 || snapshot.warnings?.length > 0) && (
            <div className="bg-slate-900/70 border border-slate-800 rounded-xl p-4 space-y-3">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                Operational Flags & Advisories
              </h3>
              {snapshot.blockers?.map((b, i) => (
                <div key={i} className="flex items-start space-x-2 text-xs text-rose-300 bg-rose-950/40 p-2.5 rounded-lg border border-rose-900/50">
                  <XCircle className="w-4 h-4 text-rose-400 shrink-0 mt-0.5" />
                  <span><strong>BLOCKER:</strong> {b}</span>
                </div>
              ))}
              {snapshot.warnings?.map((w, i) => (
                <div key={i} className="flex items-start space-x-2 text-xs text-amber-300 bg-amber-950/40 p-2.5 rounded-lg border border-amber-900/50">
                  <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
                  <span><strong>ADVISORY:</strong> {w}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab: Step Simulation */}
      {activeTab === 'steps' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-2 text-xs">
              <span className="text-slate-400 font-medium">Filter:</span>
              {['ALL', 'READY', 'WARNING', 'BLOCKED'].map((f) => (
                <button
                  key={f}
                  onClick={() => setStepFilter(f)}
                  className={`px-2.5 py-1 rounded text-[11px] font-medium transition ${
                    stepFilter === f
                      ? 'bg-cyan-600 text-white'
                      : 'bg-slate-800 text-slate-400 hover:text-slate-200'
                  }`}
                >
                  {f}
                </button>
              ))}
            </div>
            <span className="text-xs text-slate-400">{filteredSteps.length} step(s)</span>
          </div>

          <div className="space-y-2">
            {filteredSteps.map((step) => {
              const isExpanded = expandedStepId === step.step_id;
              const outcomeColor = step.predicted_outcome.includes('READY')
                ? 'text-emerald-400'
                : step.predicted_outcome.includes('BLOCKED')
                ? 'text-rose-400'
                : 'text-amber-400';

              return (
                <div
                  key={step.step_id}
                  className="bg-slate-900/70 border border-slate-800 rounded-xl overflow-hidden transition"
                >
                  <div
                    onClick={() => setExpandedStepId(isExpanded ? null : step.step_id)}
                    className="p-3.5 flex items-center justify-between cursor-pointer hover:bg-slate-800/40"
                  >
                    <div className="flex items-center space-x-3">
                      {isExpanded ? (
                        <ChevronDown className="w-4 h-4 text-slate-400" />
                      ) : (
                        <ChevronRight className="w-4 h-4 text-slate-400" />
                      )}
                      <span className="px-2 py-0.5 font-mono text-xs font-semibold bg-slate-800 text-cyan-400 rounded">
                        {step.step_id}
                      </span>
                      <span className="text-xs font-medium text-slate-200">{step.title}</span>
                      <span className="text-[11px] text-slate-400 font-mono">
                        ({step.capability_id || step.step_type})
                      </span>
                    </div>

                    <div className="flex items-center space-x-3 text-xs">
                      <span className="font-mono text-[11px] text-slate-400">{step.network_interaction}</span>
                      <span className={`font-mono font-semibold ${outcomeColor}`}>
                        {step.predicted_outcome}
                      </span>
                    </div>
                  </div>

                  {isExpanded && (
                    <div className="px-4 pb-4 pt-1 border-t border-slate-800/60 bg-slate-950/40 text-xs space-y-3">
                      <div className="grid grid-cols-2 md:grid-cols-4 gap-2 pt-2">
                        <div className="p-2 bg-slate-900/80 rounded border border-slate-800">
                          <span className="text-[10px] text-slate-400 uppercase">Safety Level</span>
                          <div className="font-mono text-slate-200 mt-0.5">{step.safety_level}</div>
                        </div>
                        <div className="p-2 bg-slate-900/80 rounded border border-slate-800">
                          <span className="text-[10px] text-slate-400 uppercase">Timeout Class</span>
                          <div className="font-mono text-slate-200 mt-0.5">{step.timeout_class}</div>
                        </div>
                        <div className="p-2 bg-slate-900/80 rounded border border-slate-800">
                          <span className="text-[10px] text-slate-400 uppercase">State Mutation</span>
                          <div className="font-mono text-slate-200 mt-0.5">{step.state_mutation}</div>
                        </div>
                        <div className="p-2 bg-slate-900/80 rounded border border-slate-800">
                          <span className="text-[10px] text-slate-400 uppercase">Est. Duration</span>
                          <div className="font-mono text-slate-200 mt-0.5">{step.estimated_duration_seconds}s</div>
                        </div>
                      </div>

                      {/* Inputs & Outputs */}
                      <div className="space-y-1">
                        <span className="text-[11px] font-semibold text-slate-400 uppercase">Data Propagation</span>
                        <div className="text-[11px] text-slate-300">
                          <strong>Available Inputs:</strong> {step.available_inputs?.join(', ') || 'None'}<br />
                          {step.missing_inputs?.length > 0 && (
                            <span className="text-rose-400">
                              <strong>Missing Inputs:</strong> {step.missing_inputs.join(', ')}<br />
                            </span>
                          )}
                          <strong>Projected Outputs:</strong> {step.predicted_output_types?.join(', ') || 'None'}{' '}
                          <span className="px-1.5 py-0.2 text-[10px] font-mono bg-cyan-950 text-cyan-300 rounded border border-cyan-800/40">
                            PROVENANCE_SIMULATION_HYPOTHETICAL
                          </span>
                        </div>
                      </div>

                      {step.blocking_reasons?.length > 0 && (
                        <div className="p-2 bg-rose-950/30 border border-rose-900/40 rounded text-rose-300 text-[11px]">
                          <strong>Blocking Reasons:</strong>
                          <ul className="list-disc list-inside mt-0.5">
                            {step.blocking_reasons.map((b, i) => (
                              <li key={i}>{b}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Tab: Data Propagation */}
      {activeTab === 'handoffs' && (
        <div className="space-y-4">
          <div className="bg-slate-900/70 border border-slate-800 rounded-xl p-4">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300 mb-3">
              Hypothetical Parameter Handoffs & Provenance Markers
            </h3>
            {snapshot?.data_handoffs?.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-800 text-slate-400 text-[11px]">
                      <th className="pb-2 font-medium">Source Step</th>
                      <th className="pb-2 font-medium">Target Step</th>
                      <th className="pb-2 font-medium">Parameter</th>
                      <th className="pb-2 font-medium">Schema / Projected Type</th>
                      <th className="pb-2 font-medium">Satisfied?</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60 font-mono text-[11px]">
                    {snapshot.data_handoffs.map((h, i) => (
                      <tr key={i} className="hover:bg-slate-800/30">
                        <td className="py-2.5 text-cyan-400">{h.source_step_id || 'Initial Input'}</td>
                        <td className="py-2.5 text-cyan-400">{h.target_step_id}</td>
                        <td className="py-2.5 text-slate-200">{h.parameter_name}</td>
                        <td className="py-2.5 text-slate-400">{h.projected_type}</td>
                        <td className="py-2.5">
                          {h.is_satisfied ? (
                            <span className="text-emerald-400 flex items-center">
                              <CheckCircle className="w-3.5 h-3.5 mr-1" /> Satisfied
                            </span>
                          ) : (
                            <span className="text-rose-400 flex items-center">
                              <XCircle className="w-3.5 h-3.5 mr-1" /> Missing
                            </span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-xs text-slate-400">No inter-step data handoffs recorded for this workflow plan.</p>
            )}
          </div>
        </div>
      )}

      {/* Tab: Failure Scenarios */}
      {activeTab === 'scenarios' && (
        <div className="space-y-4">
          <div className="bg-slate-900/70 border border-slate-800 rounded-xl p-5 space-y-4">
            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                Hypothetical Failure Cascade Explorer
              </h3>
              <p className="text-xs text-slate-400 mt-1">
                Evaluate what happens if a specific prerequisite or network operation fails, without executing any tools.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              <div>
                <label className="block text-[11px] font-medium text-slate-400 mb-1">Failure Scenario Mode</label>
                <select
                  value={selectedScenario}
                  onChange={(e) => setSelectedScenario(e.target.value)}
                  className="w-full bg-slate-800 border border-slate-700 text-slate-200 text-xs rounded-lg px-2.5 py-1.5 focus:outline-none focus:border-cyan-500"
                >
                  {FAILURE_SCENARIOS.map((s) => (
                    <option key={s.value} value={s.value}>
                      {s.label}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-[11px] font-medium text-slate-400 mb-1">Trigger Step ID (Optional)</label>
                <select
                  value={scenarioStepId}
                  onChange={(e) => setScenarioStepId(e.target.value)}
                  className="w-full bg-slate-800 border border-slate-700 text-slate-200 text-xs rounded-lg px-2.5 py-1.5 focus:outline-none focus:border-cyan-500"
                >
                  <option value="">Any / Plan Root</option>
                  {stepResultsList.map((s) => (
                    <option key={s.step_id} value={s.step_id}>
                      {s.step_id}: {s.title}
                    </option>
                  ))}
                </select>
              </div>

              <div className="flex items-end">
                <button
                  onClick={handleEvaluateScenario}
                  disabled={evaluatingScenario}
                  className="w-full flex items-center justify-center space-x-2 px-3.5 py-1.5 bg-cyan-600 hover:bg-cyan-500 disabled:bg-slate-800 text-white text-xs font-medium rounded-lg shadow transition"
                >
                  {evaluatingScenario ? (
                    <>
                      <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                      <span>Evaluating...</span>
                    </>
                  ) : (
                    <>
                      <Activity className="w-3.5 h-3.5" />
                      <span>Simulate Cascade</span>
                    </>
                  )}
                </button>
              </div>
            </div>

            {/* Scenario Evaluation Results */}
            {scenarioResult && (
              <div className="mt-4 p-4 bg-slate-950/70 border border-slate-800 rounded-xl space-y-3">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs font-bold text-amber-400">
                    {scenarioResult.scenario_type}
                  </span>
                  <span className="text-[11px] text-slate-400">
                    Trigger: <code className="text-cyan-400">{scenarioResult.affected_step_id || 'Global'}</code>
                  </span>
                </div>

                <p className="text-xs text-slate-300">{scenarioResult.description}</p>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-2">
                  <div className="p-3 bg-rose-950/30 border border-rose-900/50 rounded-lg">
                    <span className="text-[11px] font-semibold text-rose-300 uppercase">
                      Cascading Blocked Steps ({scenarioResult.cascading_blocked_step_ids?.length || 0})
                    </span>
                    <div className="font-mono text-xs text-rose-200 mt-1">
                      {scenarioResult.cascading_blocked_step_ids?.join(', ') || 'None'}
                    </div>
                  </div>

                  <div className="p-3 bg-emerald-950/30 border border-emerald-900/50 rounded-lg">
                    <span className="text-[11px] font-semibold text-emerald-300 uppercase">
                      Unaffected Independent Steps ({scenarioResult.unaffected_step_ids?.length || 0})
                    </span>
                    <div className="font-mono text-xs text-emerald-200 mt-1">
                      {scenarioResult.unaffected_step_ids?.join(', ') || 'None'}
                    </div>
                  </div>
                </div>

                <div className="p-3 bg-cyan-950/30 border border-cyan-800/40 rounded-lg text-xs text-cyan-200">
                  <strong>Recommended Recovery Guidance:</strong> {scenarioResult.recovery_suggestion}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Export / Report Modal */}
      {exportModal.open && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-xl w-full max-w-3xl max-h-[85vh] flex flex-col shadow-2xl">
            <div className="p-4 border-b border-slate-800 flex items-center justify-between">
              <h3 className="text-sm font-bold text-slate-100">{exportModal.title}</h3>
              <button
                onClick={() => setExportModal({ open: false, title: '', content: '', format: 'text' })}
                className="text-slate-400 hover:text-slate-200 text-xs px-2 py-1 bg-slate-800 rounded"
              >
                Close
              </button>
            </div>
            <div className="p-4 overflow-y-auto font-mono text-xs text-slate-300 whitespace-pre-wrap bg-slate-950">
              {exportModal.content}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
