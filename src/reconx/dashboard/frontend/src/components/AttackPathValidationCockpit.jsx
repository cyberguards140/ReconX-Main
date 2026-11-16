import React, { useState, useEffect } from 'react';
import {
  getStage394Status,
  getValidationOverview,
  listValidationCases,
  getValidationCaseDetail,
  runCaseAssessment,
  transitionCaseStatus,
  simulateValidationPlan,
  authorizeValidationCase,
  listRevalidations,
} from '../api/attackPathValidation';

export default function AttackPathValidationCockpit() {
  const [activeTab, setActiveTab] = useState('cases');
  const [status, setStatus] = useState(null);
  const [overview, setOverview] = useState(null);
  const [cases, setCases] = useState([]);
  const [selectedCase, setSelectedCase] = useState(null);
  const [revalidations, setRevalidations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [assessing, setAssessing] = useState(false);
  const [simulating, setSimulating] = useState(false);
  const [simulationResult, setSimulationResult] = useState(null);
  const [filterStatus, setFilterStatus] = useState('ALL');

  useEffect(() => {
    loadAllData();
  }, []);

  async function loadAllData() {
    setLoading(true);
    try {
      const [statusRes, overviewRes, casesRes, revalRes] = await Promise.all([
        getStage394Status(),
        getValidationOverview(),
        listValidationCases(),
        listRevalidations(),
      ]);
      setStatus(statusRes);
      setOverview(overviewRes);
      setCases(casesRes);
      if (casesRes.length > 0) {
        setSelectedCase(casesRes[0]);
      }
      setRevalidations(revalRes);
    } catch (err) {
      console.error('Failed to load validation data:', err);
    } finally {
      setLoading(false);
    }
  }

  async function handleRunAssessment(caseId) {
    setAssessing(true);
    try {
      const updated = await runCaseAssessment(caseId);
      setSelectedCase(updated);
      await loadAllData();
    } catch (err) {
      console.error('Assessment failed:', err);
    } finally {
      setAssessing(false);
    }
  }

  async function handleTransitionStatus(targetStatus) {
    if (!selectedCase) return;
    try {
      const updated = await transitionCaseStatus(
        selectedCase.case_id,
        targetStatus,
        'operator',
        `Cockpit operator transitioned to ${targetStatus}`
      );
      setSelectedCase(updated);
      await loadAllData();
    } catch (err) {
      alert(`Transition failed: ${err.message || err}`);
    }
  }

  async function handleSimulatePlan() {
    if (!selectedCase) return;
    setSimulating(true);
    try {
      const res = await simulateValidationPlan(selectedCase.case_id);
      setSimulationResult(res);
    } catch (err) {
      console.error('Simulation failed:', err);
    } finally {
      setSimulating(false);
    }
  }

  async function handleAuthorizeCase() {
    if (!selectedCase) return;
    try {
      await authorizeValidationCase(selectedCase.case_id, 'lead-security-reviewer');
      await loadAllData();
      alert(`Case ${selectedCase.case_id} authorized with immutable cryptographic binding!`);
    } catch (err) {
      alert(`Authorization failed: ${err.message || err}`);
    }
  }

  const filteredCases = cases.filter((c) => {
    if (filterStatus === 'ALL') return true;
    return c.status === filterStatus;
  });

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 text-slate-100 shadow-2xl">
      {/* Header Banner */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center pb-6 border-b border-slate-800 gap-4">
        <div>
          <div className="flex items-center gap-3">
            <span className="px-2.5 py-0.5 text-xs font-semibold rounded-full bg-indigo-950 text-indigo-400 border border-indigo-800">
              STAGE 394
            </span>
            <span className="px-2.5 py-0.5 text-xs font-semibold rounded-full bg-emerald-950 text-emerald-400 border border-emerald-800">
              {status?.status || 'OPERATIONAL'}
            </span>
            <span className="px-2.5 py-0.5 text-xs font-mono rounded bg-slate-800 text-slate-300">
              HZN-394-ATTACK-PATH-VALIDATION
            </span>
          </div>
          <h2 className="text-2xl font-bold mt-2 text-white">
            Attack-Path Validation, Evidence Verification & Exploitability Confidence
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Safety Invariant:{' '}
            <code className="text-amber-400">HZN-394-NO-IMPLICIT-EXECUTION-PATH-VALIDATION</code> |
            Offline Budget:{' '}
            <code className="text-emerald-400">max_offline_requests_budget = 0</code>
          </p>
        </div>

        <div className="flex items-center gap-2">
          {selectedCase && (
            <button
              onClick={() => handleRunAssessment(selectedCase.case_id)}
              disabled={assessing}
              className="px-3.5 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white font-medium text-xs rounded-lg transition-colors shadow flex items-center gap-2"
            >
              {assessing ? 'Assessing...' : 'Re-assess Case'}
            </button>
          )}
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-6 gap-3 my-6">
        <div className="bg-slate-800/60 p-3 rounded-lg border border-slate-700/60">
          <p className="text-xs text-slate-400 uppercase font-medium">Validation Cases</p>
          <p className="text-2xl font-bold text-slate-100">{overview?.total_cases ?? 0}</p>
        </div>
        <div className="bg-slate-800/60 p-3 rounded-lg border border-slate-700/60">
          <p className="text-xs text-slate-400 uppercase font-medium">Assumptions</p>
          <p className="text-2xl font-bold text-cyan-400">
            {overview?.total_assumptions_count ?? 0}
          </p>
        </div>
        <div className="bg-slate-800/60 p-3 rounded-lg border border-slate-700/60">
          <p className="text-xs text-slate-400 uppercase font-medium">Verified Assumptions</p>
          <p className="text-2xl font-bold text-emerald-400">
            {overview?.verified_assumptions_count ?? 0}
          </p>
        </div>
        <div className="bg-slate-800/60 p-3 rounded-lg border border-slate-700/60">
          <p className="text-xs text-slate-400 uppercase font-medium">Pending Reqs</p>
          <p className="text-2xl font-bold text-amber-400">
            {overview?.pending_evidence_requirements_count ?? 0}
          </p>
        </div>
        <div className="bg-slate-800/60 p-3 rounded-lg border border-slate-700/60">
          <p className="text-xs text-slate-400 uppercase font-medium">Avg Confidence</p>
          <p className="text-2xl font-bold text-indigo-400">
            {overview?.average_confidence_score != null
              ? `${(overview.average_confidence_score * 100).toFixed(0)}%`
              : '0%'}
          </p>
        </div>
        <div className="bg-slate-800/60 p-3 rounded-lg border border-slate-700/60">
          <p className="text-xs text-slate-400 uppercase font-medium">Max Confidence</p>
          <p className="text-2xl font-bold text-purple-400">
            {overview?.highest_confidence_score != null
              ? `${(overview.highest_confidence_score * 100).toFixed(0)}%`
              : '0%'}
          </p>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-slate-800 space-x-4 mb-6">
        {[
          { id: 'cases', label: '1. Cases & 16-State Pipeline' },
          { id: 'assumptions', label: '2. Assumption Decomposition' },
          { id: 'evidence', label: '3. Evidence Requirements' },
          { id: 'prereqs', label: '4. Exploitability Prerequisites' },
          { id: 'simulation', label: '5. Competing Hypotheses & Safe Simulation' },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`pb-3 text-sm font-medium transition-colors border-b-2 ${
              activeTab === tab.id
                ? 'border-indigo-500 text-indigo-400'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab 1: Cases & 16-State Pipeline */}
      {activeTab === 'cases' && (
        <div className="grid grid-cols-1 md:grid-cols-12 gap-6">
          {/* Case List Column */}
          <div className="md:col-span-5 space-y-3">
            <div className="flex justify-between items-center mb-2">
              <span className="text-xs uppercase font-bold text-slate-400">
                Validation Cases ({filteredCases.length})
              </span>
              <select
                value={filterStatus}
                onChange={(e) => setFilterStatus(e.target.value)}
                className="bg-slate-800 text-xs text-slate-200 border border-slate-700 rounded px-2 py-1"
              >
                <option value="ALL">All States</option>
                <option value="DRAFT">DRAFT</option>
                <option value="READY_FOR_REVIEW">READY_FOR_REVIEW</option>
                <option value="VALIDATION_PLANNED">VALIDATION_PLANNED</option>
                <option value="VALIDATION_AUTHORIZED">VALIDATION_AUTHORIZED</option>
                <option value="SUPPORTED">SUPPORTED</option>
                <option value="CONTRADICTED">CONTRADICTED</option>
              </select>
            </div>

            <div className="space-y-2 max-h-[600px] overflow-y-auto pr-1">
              {filteredCases.map((c) => {
                const isSelected = selectedCase?.case_id === c.case_id;
                const conf = (c.confidence_assessment?.overall_confidence ?? 0) * 100;
                return (
                  <div
                    key={c.case_id}
                    onClick={() => setSelectedCase(c)}
                    className={`p-3 rounded-lg border cursor-pointer transition-all ${
                      isSelected
                        ? 'bg-indigo-950/40 border-indigo-500 shadow-md'
                        : 'bg-slate-800/40 border-slate-700/60 hover:bg-slate-800/70'
                    }`}
                  >
                    <div className="flex justify-between items-start">
                      <span className="font-mono text-xs font-bold text-indigo-400">
                        {c.case_id}
                      </span>
                      <span className="text-xs font-bold px-2 py-0.5 rounded bg-slate-900 text-cyan-300">
                        {conf.toFixed(0)}% Conf
                      </span>
                    </div>
                    <p className="text-xs text-slate-200 font-medium mt-1 truncate">
                      {c.validation_objective}
                    </p>
                    <div className="flex gap-2 mt-2 text-[10px] text-slate-400">
                      <span className="bg-slate-900 px-1.5 py-0.5 rounded text-amber-400">
                        {c.status}
                      </span>
                      <span className="bg-slate-900 px-1.5 py-0.5 rounded">
                        Path: {c.path_id.substring(0, 10)}...
                      </span>
                      <span className="bg-slate-900 px-1.5 py-0.5 rounded text-slate-300">
                        {c.assumptions.length} assumptions
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Selected Case Workspace Column */}
          <div className="md:col-span-7 bg-slate-800/40 border border-slate-700/50 rounded-lg p-5">
            {selectedCase ? (
              <div className="space-y-5">
                <div>
                  <div className="flex justify-between items-start">
                    <div>
                      <h3 className="text-lg font-bold text-white">{selectedCase.case_id}</h3>
                      <p className="text-xs text-slate-400 font-mono mt-0.5">
                        Path: {selectedCase.path_id} (v{selectedCase.path_version}) | Target:{' '}
                        {selectedCase.target_id}
                      </p>
                    </div>
                    <div className="text-right">
                      <span className="px-2.5 py-1 text-xs font-bold rounded bg-amber-950 text-amber-400 border border-amber-800">
                        {selectedCase.status}
                      </span>
                    </div>
                  </div>
                  <p className="text-xs text-slate-300 mt-2 bg-slate-900/60 p-2.5 rounded border border-slate-800">
                    {selectedCase.validation_objective}
                  </p>
                </div>

                {/* State Transition Action Bar */}
                <div className="bg-slate-900/80 p-3 rounded border border-slate-800">
                  <p className="text-[10px] font-bold uppercase text-slate-400 mb-2">
                    Governed Lifecycle Actions
                  </p>
                  <div className="flex flex-wrap gap-2 text-xs">
                    {selectedCase.status === 'READY_FOR_REVIEW' && (
                      <>
                        <button
                          onClick={() => handleTransitionStatus('VALIDATION_PLANNED')}
                          className="px-2.5 py-1 bg-cyan-700 hover:bg-cyan-600 rounded text-white"
                        >
                          Plan Validation
                        </button>
                        <button
                          onClick={() => handleTransitionStatus('SUPPORTED')}
                          className="px-2.5 py-1 bg-emerald-700 hover:bg-emerald-600 rounded text-white"
                        >
                          Mark Supported
                        </button>
                        <button
                          onClick={() => handleTransitionStatus('CONTRADICTED')}
                          className="px-2.5 py-1 bg-rose-700 hover:bg-rose-600 rounded text-white"
                        >
                          Mark Contradicted
                        </button>
                      </>
                    )}
                    {selectedCase.status === 'VALIDATION_PLANNED' && (
                      <button
                        onClick={handleAuthorizeCase}
                        className="px-2.5 py-1 bg-indigo-600 hover:bg-indigo-500 rounded text-white font-semibold"
                      >
                        Authorize Plan (Human Binding)
                      </button>
                    )}
                    {selectedCase.status === 'VALIDATION_AUTHORIZED' && (
                      <button
                        onClick={handleSimulatePlan}
                        className="px-2.5 py-1 bg-purple-700 hover:bg-purple-600 rounded text-white"
                      >
                        Simulate Execution
                      </button>
                    )}
                  </div>
                </div>

                {/* Audit Trail */}
                <div>
                  <h4 className="text-xs font-bold uppercase text-slate-400 mb-2">
                    Immutable Audit Trail ({selectedCase.audit_history.length})
                  </h4>
                  <div className="space-y-1.5 max-h-48 overflow-y-auto">
                    {selectedCase.audit_history.map((a) => (
                      <div
                        key={a.audit_id}
                        className="text-[11px] p-2 bg-slate-900/60 rounded border border-slate-800 flex justify-between items-center"
                      >
                        <div>
                          <span className="font-bold text-indigo-400 mr-2">{a.action}</span>
                          <span className="text-slate-300">
                            {a.from_status ? `${a.from_status} → ` : ''}
                            {a.to_status}
                          </span>
                        </div>
                        <span className="text-slate-500 font-mono text-[10px]">
                          {new Date(a.timestamp).toLocaleTimeString()}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            ) : (
              <p className="text-xs text-slate-500">Select a validation case to view details</p>
            )}
          </div>
        </div>
      )}

      {/* Tab 2: Assumption Decomposition */}
      {activeTab === 'assumptions' && selectedCase && (
        <div className="space-y-4">
          <div className="bg-slate-800/40 border border-slate-700/50 rounded-lg p-5">
            <h3 className="text-base font-semibold text-slate-200 mb-2">
              Independently Testable Path Assumptions ({selectedCase.assumptions.length})
            </h3>
            <p className="text-xs text-slate-400 mb-4">
              Candidate attack path broken down into 10 categories of discrete hypotheses. Each assumption can be independently audited without conflating path components.
            </p>

            <div className="space-y-2">
              {selectedCase.assumptions.map((a) => (
                <div
                  key={a.assumption_id}
                  className="p-3 bg-slate-900/80 border border-slate-800 rounded-lg flex flex-col md:flex-row justify-between items-start md:items-center gap-2 text-xs"
                >
                  <div className="space-y-1 flex-1">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-[10px] text-indigo-400 bg-indigo-950 px-1.5 py-0.5 rounded">
                        Step {a.source_step_number}
                      </span>
                      <span className="font-bold text-amber-400">{a.category}</span>
                      <span
                        className={`text-[10px] font-semibold px-2 py-0.5 rounded ${
                          a.evidence_status === 'VERIFIED_PRESENT'
                            ? 'bg-emerald-950 text-emerald-400'
                            : a.evidence_status === 'CONTRADICTED'
                            ? 'bg-rose-950 text-rose-400'
                            : 'bg-slate-800 text-slate-300'
                        }`}
                      >
                        {a.evidence_status}
                      </span>
                    </div>
                    <p className="text-slate-200">{a.statement}</p>
                    <p className="text-slate-400 text-[10px]">
                      Required Evidence: <code className="text-cyan-400">{a.required_evidence_type}</code> | Method:{' '}
                      <span className="text-slate-300">{a.verification_method}</span>
                    </p>
                  </div>

                  <div className="text-right whitespace-nowrap bg-slate-950/60 p-2.5 rounded border border-slate-800">
                    <span className="text-base font-bold text-cyan-400">
                      {(a.confidence * 100).toFixed(0)}%
                    </span>
                    <span className="text-[10px] text-slate-400 block">Confidence</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Tab 3: Evidence Requirements */}
      {activeTab === 'evidence' && selectedCase && (
        <div className="space-y-4">
          <div className="bg-slate-800/40 border border-slate-700/50 rounded-lg p-5">
            <h3 className="text-base font-semibold text-slate-200 mb-2">
              Evidence Requirements Across 12 Canonical Categories
            </h3>
            <p className="text-xs text-slate-400 mb-4">
              Missing evidence is explicitly flagged but never assumed to prove that a security weakness exists.
            </p>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {selectedCase.evidence_requirements.map((req) => (
                <div
                  key={req.requirement_id}
                  className="p-3 bg-slate-900/80 border border-slate-800 rounded-lg text-xs space-y-1.5"
                >
                  <div className="flex justify-between items-start">
                    <span className="font-bold text-indigo-400">{req.category}</span>
                    <span
                      className={`text-[10px] font-bold px-2 py-0.5 rounded ${
                        req.is_satisfied
                          ? 'bg-emerald-950 text-emerald-400'
                          : 'bg-amber-950 text-amber-400'
                      }`}
                    >
                      {req.is_satisfied ? 'SATISFIED' : 'PENDING'}
                    </span>
                  </div>
                  <p className="text-slate-200 font-medium">{req.description}</p>
                  <p className="text-slate-400 text-[11px]">{req.why_needed}</p>
                  <div className="text-[10px] text-slate-500 pt-1 border-t border-slate-800">
                    Acceptable Sources: {req.acceptable_evidence_sources.join(', ')}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Tab 4: Exploitability Prerequisites */}
      {activeTab === 'prereqs' && selectedCase && (
        <div className="space-y-4">
          <div className="bg-slate-800/40 border border-slate-700/50 rounded-lg p-5">
            <h3 className="text-base font-semibold text-slate-200 mb-2">
              Exploitability Preconditions (Evaluated Without Exploitation)
            </h3>
            <p className="text-xs text-slate-400 mb-4">
              Technical conditions required for exploitability evaluated purely from configuration, versions, and telemetry.
            </p>

            <div className="space-y-2">
              {selectedCase.prerequisites.map((p) => (
                <div
                  key={p.prerequisite_id}
                  className="p-3 bg-slate-900/80 border border-slate-800 rounded-lg flex justify-between items-center text-xs"
                >
                  <div>
                    <span className="font-bold text-white mr-2">{p.name}</span>
                    <span className="text-slate-400 font-mono text-[10px]">[{p.category}]</span>
                    <p className="text-slate-300 text-[11px] mt-0.5">{p.description}</p>
                  </div>
                  <span
                    className={`px-2.5 py-1 rounded text-xs font-bold ${
                      p.state === 'VERIFIED_PRESENT'
                        ? 'bg-emerald-950 text-emerald-400'
                        : p.state === 'CONTRADICTED'
                        ? 'bg-rose-950 text-rose-400'
                        : 'bg-amber-950 text-amber-400'
                    }`}
                  >
                    {p.state}
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* Multi-Dimensional Confidence Breakdown */}
          {selectedCase.confidence_assessment && (
            <div className="bg-slate-800/40 border border-slate-700/50 rounded-lg p-5">
              <h3 className="text-base font-semibold text-slate-200 mb-3">
                Explainable Confidence Model Dimensions
              </h3>
              <div className="grid grid-cols-2 md:grid-cols-5 gap-2 text-xs">
                <div className="bg-slate-900/70 p-2.5 rounded border border-slate-800">
                  <span className="text-slate-400 block text-[10px]">Relationship Conf</span>
                  <span className="font-bold text-slate-100 text-sm">
                    {(selectedCase.confidence_assessment.relationship_confidence * 100).toFixed(0)}%
                  </span>
                </div>
                <div className="bg-slate-900/70 p-2.5 rounded border border-slate-800">
                  <span className="text-slate-400 block text-[10px]">Evidence Quality</span>
                  <span className="font-bold text-slate-100 text-sm">
                    {(selectedCase.confidence_assessment.evidence_quality * 100).toFixed(0)}%
                  </span>
                </div>
                <div className="bg-slate-900/70 p-2.5 rounded border border-slate-800">
                  <span className="text-slate-400 block text-[10px]">Prereq Completeness</span>
                  <span className="font-bold text-slate-100 text-sm">
                    {(selectedCase.confidence_assessment.prerequisite_completeness * 100).toFixed(0)}%
                  </span>
                </div>
                <div className="bg-slate-900/70 p-2.5 rounded border border-slate-800">
                  <span className="text-slate-400 block text-[10px]">Temporal Freshness</span>
                  <span className="font-bold text-slate-100 text-sm">
                    {(selectedCase.confidence_assessment.temporal_freshness * 100).toFixed(0)}%
                  </span>
                </div>
                <div className="bg-slate-900/70 p-2.5 rounded border border-slate-800">
                  <span className="text-slate-400 block text-[10px]">Overall Confidence</span>
                  <span className="font-bold text-indigo-400 text-sm">
                    {(selectedCase.confidence_assessment.overall_confidence * 100).toFixed(0)}%
                  </span>
                </div>
              </div>
              <p className="text-[10px] text-slate-400 mt-3 italic">
                {selectedCase.confidence_assessment.limitations_disclaimer}
              </p>
            </div>
          )}
        </div>
      )}

      {/* Tab 5: Competing Hypotheses & Safe Simulation */}
      {activeTab === 'simulation' && selectedCase && (
        <div className="space-y-6">
          <div className="bg-slate-800/40 border border-slate-700/50 rounded-lg p-5">
            <h3 className="text-base font-semibold text-slate-200 mb-2">
              Competing Hypotheses & Alternative Explanations
            </h3>
            <p className="text-xs text-slate-400 mb-4">
              Challenging candidate attack paths with alternative real-world explanations before concluding exploitability.
            </p>

            <div className="space-y-3">
              {selectedCase.competing_explanations.map((alt) => (
                <div
                  key={alt.explanation_id}
                  className="p-3 bg-slate-900/80 border border-slate-800 rounded-lg text-xs space-y-1.5"
                >
                  <div className="flex justify-between items-start">
                    <span className="font-mono text-cyan-400 font-bold">{alt.explanation_id}</span>
                    <span className="text-slate-400">
                      Plausibility: <strong className="text-white">{(alt.plausibility_score * 100).toFixed(0)}%</strong>
                    </span>
                  </div>
                  <p className="text-slate-200">{alt.hypothesis_text}</p>
                  <div className="bg-slate-950/60 p-2 rounded text-[11px] text-slate-400">
                    <span className="font-bold text-slate-300">Distinguishing Evidence Needed:</span>{' '}
                    {alt.distinguishing_evidence_needed.join(', ')}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Simulation Result */}
          {simulationResult && (
            <div className="bg-purple-950/40 border border-purple-800/60 rounded-lg p-5 text-xs space-y-2">
              <h4 className="text-sm font-bold text-purple-300">Offline Plan Simulation Verdict</h4>
              <p className="text-slate-200">
                Mode: <strong className="text-emerald-400">{simulationResult.simulation_mode}</strong> |{' '}
                Verdict: <strong className="text-cyan-300">{simulationResult.simulation_verdict}</strong>
              </p>
              <p className="text-slate-300">
                Supported Steps: {simulationResult.simulated_supported_steps} / {simulationResult.total_steps} |{' '}
                Network Requests Emitted: {simulationResult.max_requests_emitted} (Budget Strictly Enforced)
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
