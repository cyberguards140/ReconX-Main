import React, { useState, useEffect } from 'react';
import {
  ShieldAlert,
  ShieldCheck,
  Filter,
  Search,
  RefreshCw,
  AlertTriangle,
  Copy,
  Sliders,
  CheckCircle,
  XCircle,
  Eye,
  Info,
  Clock,
  Play,
  FileText,
  Lock,
  Archive,
  Layers,
  ChevronRight,
  Database,
  ArrowRight,
  Terminal,
  Activity,
  Plus
} from 'lucide-react';

const API_BASE = '/api/v1/false-positives';

export default function FalsePositiveCockpitView({ activeProject, onNavigate }) {
  const targetId = activeProject?.id || activeProject?.target || 'target_default';

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Data states
  const [assessments, setAssessments] = useState([]);
  const [selectedAssessment, setSelectedAssessment] = useState(null);
  const [policies, setPolicies] = useState([]);
  const [activeTab, setActiveTab] = useState('assessments');

  // Filters
  const [searchTerm, setSearchTerm] = useState('');
  const [stateFilter, setStateFilter] = useState('');

  // Simulator Form State
  const [simForm, setSimForm] = useState({
    detection_id: 'det_sim_001',
    detection_type: 'SQL_INJECTION',
    url: 'https://example.com/api/v1/search',
    method: 'GET',
    parameter: 'q',
    status_code: 200,
    content_type: 'application/json',
    auth_required: true,
    confidence_level: 'HIGH',
    overall_confidence: 0.85
  });

  // New Policy Form State
  const [newPolicy, setNewPolicy] = useState({
    name: '',
    reason: '',
    created_by: 'security_analyst',
    url_pattern: '',
    parameter_pattern: '',
    detection_type_pattern: ''
  });

  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}?target_id=${encodeURIComponent(targetId)}`);
      if (res.ok) {
        const data = await res.json();
        setAssessments(data);
        if (data.length > 0 && !selectedAssessment) {
          setSelectedAssessment(data[0]);
        }
      }

      const polRes = await fetch(`${API_BASE}/policies?target_id=${encodeURIComponent(targetId)}`);
      if (polRes.ok) {
        const polData = await polRes.json();
        setPolicies(polData);
      }
    } catch (err) {
      setError(err.message || 'Failed to load false-positive reduction data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [targetId]);

  const handleSimulate = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const payload = {
        detection: {
          target_id: targetId,
          detection_id: simForm.detection_id,
          detection_type: simForm.detection_type,
          url: simForm.url,
          method: simForm.method,
          parameter: simForm.parameter,
          status_code: parseInt(simForm.status_code, 10)
        },
        context: {
          content_type: simForm.content_type,
          auth_required: simForm.auth_required
        },
        confidence: {
          confidence_level: simForm.confidence_level,
          overall_confidence: parseFloat(simForm.overall_confidence)
        }
      };

      const res = await fetch(`${API_BASE}/evaluate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });

      if (res.ok) {
        const created = await res.json();
        setAssessments((prev) => [created, ...prev]);
        setSelectedAssessment(created);
        setActiveTab('assessments');
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleCreatePolicy = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/policies`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...newPolicy, target_id: targetId })
      });
      if (res.ok) {
        const pol = await res.json();
        setPolicies((prev) => [...prev, pol]);
        setNewPolicy({
          name: '',
          reason: '',
          created_by: 'security_analyst',
          url_pattern: '',
          parameter_pattern: '',
          detection_type_pattern: ''
        });
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleOverrideState = async (newState) => {
    if (!selectedAssessment) return;
    const reason = prompt(`Enter reason for manual override to ${newState}:`);
    if (!reason) return;

    try {
      const res = await fetch(`${API_BASE}/${selectedAssessment.assessment_id}/override`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          target_id: targetId,
          new_state: newState,
          actor: 'security_analyst',
          reason
        })
      });
      if (res.ok) {
        const updated = await res.json();
        setSelectedAssessment(updated);
        setAssessments((prev) =>
          prev.map((a) => (a.assessment_id === updated.assessment_id ? updated : a))
        );
      }
    } catch (err) {
      alert(`Override failed: ${err.message}`);
    }
  };

  // KPI Calculations
  const totalCount = assessments.length;
  const retainCount = assessments.filter(
    (a) => a.state === 'RETAIN' || a.state === 'RETAIN_WITH_WARNING'
  ).length;
  const validationCount = assessments.filter((a) => a.state === 'NEEDS_VALIDATION').length;
  const benignCount = assessments.filter(
    (a) => a.state === 'LIKELY_BENIGN' || a.state === 'EXPECTED_BEHAVIOR'
  ).length;
  const dupCount = assessments.filter((a) => a.state === 'DUPLICATE').length;
  const policyCount = assessments.filter((a) => a.state === 'SUPPRESSED_BY_POLICY').length;

  const filteredAssessments = assessments.filter((a) => {
    const matchesSearch =
      a.detection_id.toLowerCase().includes(searchTerm.toLowerCase()) ||
      a.taxonomy_category.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesState = !stateFilter || a.state === stateFilter;
    return matchesSearch && matchesState;
  });

  const getStateBadgeClass = (state) => {
    switch (state) {
      case 'RETAIN':
        return 'bg-emerald-950 text-emerald-400 border-emerald-800';
      case 'RETAIN_WITH_WARNING':
        return 'bg-yellow-950 text-yellow-400 border-yellow-800';
      case 'NEEDS_VALIDATION':
        return 'bg-cyan-950 text-cyan-400 border-cyan-800';
      case 'LIKELY_BENIGN':
        return 'bg-blue-950 text-blue-400 border-blue-800';
      case 'EXPECTED_BEHAVIOR':
        return 'bg-indigo-950 text-indigo-400 border-indigo-800';
      case 'DUPLICATE':
        return 'bg-zinc-900 text-zinc-400 border-zinc-700';
      case 'CONFLICTING_EVIDENCE':
        return 'bg-rose-950 text-rose-400 border-rose-800';
      case 'SUPPRESSED_BY_POLICY':
        return 'bg-purple-950 text-purple-400 border-purple-800';
      default:
        return 'bg-zinc-800 text-zinc-400 border-zinc-700';
    }
  };

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 p-6 space-y-6 overflow-y-auto">
      {/* Header */}
      <div className="flex justify-between items-center border-b border-slate-800 pb-4">
        <div>
          <div className="flex items-center space-x-3">
            <ShieldCheck className="w-8 h-8 text-emerald-400" />
            <div>
              <h1 className="text-2xl font-bold tracking-tight">False-Positive Reduction Engine</h1>
              <p className="text-sm text-slate-400">
                Layer 9 (Phase 149) — Multi-signal synthesis separating true vulnerabilities from benign software behaviors.
              </p>
            </div>
          </div>
        </div>
        <div className="flex items-center space-x-3">
          <button
            onClick={fetchData}
            disabled={loading}
            className="flex items-center space-x-2 px-3 py-1.5 bg-slate-900 hover:bg-slate-800 border border-slate-700 rounded-lg text-sm text-slate-200"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      {/* Epistemic Guardrail Notice */}
      <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-4 flex items-center justify-between">
        <div className="flex items-center space-x-3">
          <Info className="w-5 h-5 text-cyan-400 flex-shrink-0" />
          <p className="text-xs text-slate-300">
            <span className="font-semibold text-cyan-300">Epistemic Invariant:</span> Detection ≠ Finding. Nothing is silently deleted. Suppressed, benign, or duplicate candidates remain fully queryable with all evidence and reasoning preserved.
          </p>
        </div>
        <div className="flex space-x-2 text-xs">
          <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 font-mono">fp-model@1.0</span>
          <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 font-mono">target: {targetId}</span>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-6 gap-4">
        <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-4">
          <div className="flex items-center justify-between text-slate-400 mb-1">
            <span className="text-xs font-medium">Total Evaluated</span>
            <Layers className="w-4 h-4 text-slate-400" />
          </div>
          <div className="text-2xl font-bold text-slate-100">{totalCount}</div>
        </div>

        <div className="bg-emerald-950/30 border border-emerald-900/50 rounded-xl p-4">
          <div className="flex items-center justify-between text-emerald-400 mb-1">
            <span className="text-xs font-medium">Retained Finding</span>
            <CheckCircle className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="text-2xl font-bold text-emerald-300">{retainCount}</div>
        </div>

        <div className="bg-cyan-950/30 border border-cyan-900/50 rounded-xl p-4">
          <div className="flex items-center justify-between text-cyan-400 mb-1">
            <span className="text-xs font-medium">Needs Validation</span>
            <Clock className="w-4 h-4 text-cyan-400" />
          </div>
          <div className="text-2xl font-bold text-cyan-300">{validationCount}</div>
        </div>

        <div className="bg-blue-950/30 border border-blue-900/50 rounded-xl p-4">
          <div className="flex items-center justify-between text-blue-400 mb-1">
            <span className="text-xs font-medium">Benign / Expected</span>
            <ShieldCheck className="w-4 h-4 text-blue-400" />
          </div>
          <div className="text-2xl font-bold text-blue-300">{benignCount}</div>
        </div>

        <div className="bg-zinc-900/50 border border-zinc-800 rounded-xl p-4">
          <div className="flex items-center justify-between text-zinc-400 mb-1">
            <span className="text-xs font-medium">Duplicates</span>
            <Copy className="w-4 h-4 text-zinc-400" />
          </div>
          <div className="text-2xl font-bold text-zinc-300">{dupCount}</div>
        </div>

        <div className="bg-purple-950/30 border border-purple-900/50 rounded-xl p-4">
          <div className="flex items-center justify-between text-purple-400 mb-1">
            <span className="text-xs font-medium">Policy Suppressed</span>
            <Lock className="w-4 h-4 text-purple-400" />
          </div>
          <div className="text-2xl font-bold text-purple-300">{policyCount}</div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-slate-800 space-x-6">
        <button
          onClick={() => setActiveTab('assessments')}
          className={`pb-3 text-sm font-medium transition-colors ${
            activeTab === 'assessments'
              ? 'border-b-2 border-emerald-400 text-emerald-400'
              : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          Assessments & Evidence
        </button>
        <button
          onClick={() => setActiveTab('policies')}
          className={`pb-3 text-sm font-medium transition-colors ${
            activeTab === 'policies'
              ? 'border-b-2 border-emerald-400 text-emerald-400'
              : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          Suppression Policies ({policies.length})
        </button>
        <button
          onClick={() => setActiveTab('simulate')}
          className={`pb-3 text-sm font-medium transition-colors ${
            activeTab === 'simulate'
              ? 'border-b-2 border-emerald-400 text-emerald-400'
              : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          Candidate Simulator
        </button>
      </div>

      {/* TAB 1: ASSESSMENTS */}
      {activeTab === 'assessments' && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 flex-1 min-h-0">
          {/* List Column */}
          <div className="lg:col-span-5 flex flex-col space-y-4">
            {/* Search & State Filter */}
            <div className="flex space-x-2">
              <div className="relative flex-1">
                <Search className="absolute left-3 top-2.5 w-4 h-4 text-slate-500" />
                <input
                  type="text"
                  placeholder="Filter by detection or taxonomy..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-800 rounded-lg pl-9 pr-4 py-2 text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:border-slate-700"
                />
              </div>
              <select
                value={stateFilter}
                onChange={(e) => setStateFilter(e.target.value)}
                className="bg-slate-900 border border-slate-800 rounded-lg px-3 py-2 text-sm text-slate-300 focus:outline-none focus:border-slate-700"
              >
                <option value="">All States</option>
                <option value="RETAIN">RETAIN</option>
                <option value="RETAIN_WITH_WARNING">RETAIN_WITH_WARNING</option>
                <option value="NEEDS_VALIDATION">NEEDS_VALIDATION</option>
                <option value="LIKELY_BENIGN">LIKELY_BENIGN</option>
                <option value="EXPECTED_BEHAVIOR">EXPECTED_BEHAVIOR</option>
                <option value="DUPLICATE">DUPLICATE</option>
                <option value="CONFLICTING_EVIDENCE">CONFLICTING_EVIDENCE</option>
                <option value="SUPPRESSED_BY_POLICY">SUPPRESSED_BY_POLICY</option>
              </select>
            </div>

            {/* List Items */}
            <div className="space-y-2 overflow-y-auto max-h-[600px] pr-1">
              {filteredAssessments.length === 0 ? (
                <div className="p-8 text-center bg-slate-900/40 rounded-xl border border-slate-800 text-slate-500 text-sm">
                  No false-positive assessments found matching filters.
                </div>
              ) : (
                filteredAssessments.map((a) => (
                  <div
                    key={a.assessment_id}
                    onClick={() => setSelectedAssessment(a)}
                    className={`p-4 rounded-xl border cursor-pointer transition-all ${
                      selectedAssessment?.assessment_id === a.assessment_id
                        ? 'bg-slate-800/80 border-slate-600 shadow-md'
                        : 'bg-slate-900/50 border-slate-800/80 hover:bg-slate-900 hover:border-slate-700'
                    }`}
                  >
                    <div className="flex justify-between items-start mb-2">
                      <span className="font-mono text-sm font-semibold text-slate-200">
                        {a.detection_id}
                      </span>
                      <span
                        className={`text-xs px-2 py-0.5 rounded border font-mono font-medium ${getStateBadgeClass(
                          a.state
                        )}`}
                      >
                        {a.state}
                      </span>
                    </div>

                    <div className="text-xs text-slate-400 mb-2 truncate">
                      {a.taxonomy_category}
                    </div>

                    <div className="flex items-center justify-between text-xs text-slate-500 font-mono">
                      <span>
                        {a.confidence_before} → {a.confidence_after}
                      </span>
                      <span>{a.fp_signals?.length || 0} signals</span>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          {/* Details Column */}
          <div className="lg:col-span-7 bg-slate-900/40 border border-slate-800 rounded-xl p-6 flex flex-col space-y-6">
            {selectedAssessment ? (
              <>
                {/* Header details */}
                <div className="flex justify-between items-start border-b border-slate-800 pb-4">
                  <div>
                    <h2 className="text-lg font-bold text-slate-100 flex items-center space-x-2">
                      <span>{selectedAssessment.detection_id}</span>
                      <span
                        className={`text-xs px-2 py-0.5 rounded border font-mono ${getStateBadgeClass(
                          selectedAssessment.state
                        )}`}
                      >
                        {selectedAssessment.state}
                      </span>
                    </h2>
                    <p className="text-xs font-mono text-slate-400 mt-1">
                      ID: {selectedAssessment.assessment_id} | Version: {selectedAssessment.model_version}
                    </p>
                  </div>

                  {/* Manual State Override Actions */}
                  <div className="flex space-x-2">
                    <button
                      onClick={() => handleOverrideState('RETAIN')}
                      className="px-2 py-1 bg-emerald-950/60 hover:bg-emerald-900/80 text-emerald-300 border border-emerald-800 rounded text-xs"
                    >
                      Force Retain
                    </button>
                    <button
                      onClick={() => handleOverrideState('LIKELY_BENIGN')}
                      className="px-2 py-1 bg-blue-950/60 hover:bg-blue-900/80 text-blue-300 border border-blue-800 rounded text-xs"
                    >
                      Mark Benign
                    </button>
                    <button
                      onClick={() => handleOverrideState('NEEDS_VALIDATION')}
                      className="px-2 py-1 bg-cyan-950/60 hover:bg-cyan-900/80 text-cyan-300 border border-cyan-800 rounded text-xs"
                    >
                      Req Validation
                    </button>
                  </div>
                </div>

                {/* Explanation Summary */}
                {selectedAssessment.explanation && (
                  <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-4">
                    <div className="flex items-center space-x-2 text-cyan-400 text-xs font-semibold mb-1">
                      <Info className="w-4 h-4" />
                      <span>Synthesized Explanation</span>
                    </div>
                    <p className="text-sm text-slate-200">
                      {selectedAssessment.explanation.summary || 'No explanation summary available.'}
                    </p>
                  </div>
                )}

                {/* Contributing Signals */}
                <div>
                  <h3 className="text-sm font-semibold text-slate-300 mb-3 flex items-center space-x-2">
                    <Activity className="w-4 h-4 text-emerald-400" />
                    <span>Contributing Signals ({selectedAssessment.fp_signals?.length || 0})</span>
                  </h3>
                  <div className="space-y-2 max-h-56 overflow-y-auto">
                    {selectedAssessment.fp_signals && selectedAssessment.fp_signals.length > 0 ? (
                      selectedAssessment.fp_signals.map((sig, idx) => (
                        <div
                          key={idx}
                          className="bg-slate-900/60 border border-slate-800 rounded-lg p-3 text-xs flex justify-between items-start"
                        >
                          <div>
                            <div className="font-semibold text-slate-200">{sig.signal_type}</div>
                            <div className="text-slate-400 mt-0.5">{sig.observation}</div>
                            <div className="text-slate-500 italic mt-0.5">{sig.reason}</div>
                          </div>
                          <div className="text-right">
                            <span
                              className={`px-1.5 py-0.5 rounded text-[10px] font-mono ${
                                sig.confidence_impact === 'SUPPRESS'
                                  ? 'bg-rose-950 text-rose-300 border border-rose-800'
                                  : 'bg-yellow-950 text-yellow-300 border border-yellow-800'
                              }`}
                            >
                              {sig.confidence_impact}
                            </span>
                            <div className="text-slate-500 font-mono mt-1">wt: {sig.weight}</div>
                          </div>
                        </div>
                      ))
                    ) : (
                      <div className="text-xs text-slate-500 italic">No contributing signals recorded.</div>
                    )}
                  </div>
                </div>

                {/* Validation Requests (if any) */}
                {selectedAssessment.required_validation && selectedAssessment.required_validation.length > 0 && (
                  <div>
                    <h3 className="text-sm font-semibold text-cyan-300 mb-2 flex items-center space-x-2">
                      <Clock className="w-4 h-4" />
                      <span>Active Validation Tasks</span>
                    </h3>
                    <div className="space-y-2">
                      {selectedAssessment.required_validation.map((v, i) => (
                        <div key={i} className="bg-cyan-950/20 border border-cyan-900/40 rounded-lg p-3 text-xs">
                          <div className="font-semibold text-cyan-200">{v.validation_type}</div>
                          <div className="text-slate-300 mt-1">{v.reason}</div>
                          <div className="text-slate-400 mt-1 font-mono text-[10px]">
                            Constraints: {v.safety_constraints?.join(', ')}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </>
            ) : (
              <div className="flex-1 flex items-center justify-center text-slate-500 text-sm">
                Select an assessment to inspect signals, explanation, and audit trail.
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 2: POLICIES */}
      {activeTab === 'policies' && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-8 space-y-4">
            <h2 className="text-base font-semibold text-slate-200">Active Suppression Policies</h2>
            <div className="space-y-3">
              {policies.length === 0 ? (
                <div className="p-8 text-center bg-slate-900/40 rounded-xl border border-slate-800 text-slate-500 text-sm">
                  No active suppression policies registered for target.
                </div>
              ) : (
                policies.map((p) => (
                  <div key={p.policy_id} className="bg-slate-900/60 border border-slate-800 rounded-xl p-4 flex justify-between items-start">
                    <div>
                      <div className="flex items-center space-x-2">
                        <Lock className="w-4 h-4 text-purple-400" />
                        <span className="font-semibold text-slate-200 text-sm">{p.name}</span>
                        <span className="text-[10px] bg-purple-950/80 text-purple-300 border border-purple-800 px-1.5 py-0.5 rounded font-mono">
                          {p.policy_id}
                        </span>
                      </div>
                      <p className="text-xs text-slate-400 mt-1">{p.reason}</p>
                      <div className="flex space-x-4 text-xs font-mono text-slate-500 mt-2">
                        <span>URL: {p.url_pattern || '*'}</span>
                        <span>Param: {p.parameter_pattern || '*'}</span>
                        <span>Type: {p.detection_type_pattern || '*'}</span>
                        <span>By: {p.created_by}</span>
                      </div>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="lg:col-span-4 bg-slate-900/40 border border-slate-800 rounded-xl p-5">
            <h3 className="text-sm font-semibold text-slate-200 mb-3 flex items-center space-x-2">
              <Plus className="w-4 h-4 text-emerald-400" />
              <span>Register Suppression Policy</span>
            </h3>
            <form onSubmit={handleCreatePolicy} className="space-y-3 text-xs">
              <div>
                <label className="block text-slate-400 mb-1">Policy Name</label>
                <input
                  type="text"
                  required
                  value={newPolicy.name}
                  onChange={(e) => setNewPolicy({ ...newPolicy, name: e.target.value })}
                  placeholder="e.g. Suppress Legacy Staging 400s"
                  className="w-full bg-slate-900 border border-slate-800 rounded px-2.5 py-1.5 text-slate-200 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-slate-400 mb-1">Auditable Justification</label>
                <textarea
                  required
                  rows={2}
                  value={newPolicy.reason}
                  onChange={(e) => setNewPolicy({ ...newPolicy, reason: e.target.value })}
                  placeholder="Reason for administrative suppression..."
                  className="w-full bg-slate-900 border border-slate-800 rounded px-2.5 py-1.5 text-slate-200 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-slate-400 mb-1">URL Regex Pattern (optional)</label>
                <input
                  type="text"
                  value={newPolicy.url_pattern}
                  onChange={(e) => setNewPolicy({ ...newPolicy, url_pattern: e.target.value })}
                  placeholder="/api/v1/mock/.*"
                  className="w-full bg-slate-900 border border-slate-800 rounded px-2.5 py-1.5 text-slate-200 font-mono focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-slate-400 mb-1">Detection Type Regex (optional)</label>
                <input
                  type="text"
                  value={newPolicy.detection_type_pattern}
                  onChange={(e) => setNewPolicy({ ...newPolicy, detection_type_pattern: e.target.value })}
                  placeholder="SQL_.*"
                  className="w-full bg-slate-900 border border-slate-800 rounded px-2.5 py-1.5 text-slate-200 font-mono focus:outline-none"
                />
              </div>

              <button
                type="submit"
                disabled={loading}
                className="w-full mt-2 bg-emerald-600 hover:bg-emerald-500 text-slate-950 font-semibold py-2 rounded transition-colors"
              >
                Create Policy
              </button>
            </form>
          </div>
        </div>
      )}

      {/* TAB 3: SIMULATOR */}
      {activeTab === 'simulate' && (
        <div className="max-w-2xl bg-slate-900/40 border border-slate-800 rounded-xl p-6 space-y-4">
          <h2 className="text-base font-semibold text-slate-200 flex items-center space-x-2">
            <Play className="w-4 h-4 text-cyan-400" />
            <span>Simulate Candidate Detection Evaluation</span>
          </h2>
          <p className="text-xs text-slate-400">
            Submit mock candidate detections with context and confidence values to test false-positive classification.
          </p>

          <form onSubmit={handleSimulate} className="space-y-4 text-xs">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-slate-400 mb-1">Detection ID</label>
                <input
                  type="text"
                  value={simForm.detection_id}
                  onChange={(e) => setSimForm({ ...simForm, detection_id: e.target.value })}
                  className="w-full bg-slate-900 border border-slate-800 rounded px-3 py-2 text-slate-200 font-mono"
                />
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Detection Type</label>
                <input
                  type="text"
                  value={simForm.detection_type}
                  onChange={(e) => setSimForm({ ...simForm, detection_type: e.target.value })}
                  className="w-full bg-slate-900 border border-slate-800 rounded px-3 py-2 text-slate-200 font-mono"
                />
              </div>
            </div>

            <div>
              <label className="block text-slate-400 mb-1">Endpoint URL</label>
              <input
                type="text"
                value={simForm.url}
                onChange={(e) => setSimForm({ ...simForm, url: e.target.value })}
                className="w-full bg-slate-900 border border-slate-800 rounded px-3 py-2 text-slate-200 font-mono"
              />
            </div>

            <div className="grid grid-cols-3 gap-4">
              <div>
                <label className="block text-slate-400 mb-1">Method</label>
                <select
                  value={simForm.method}
                  onChange={(e) => setSimForm({ ...simForm, method: e.target.value })}
                  className="w-full bg-slate-900 border border-slate-800 rounded px-3 py-2 text-slate-200"
                >
                  <option value="GET">GET</option>
                  <option value="POST">POST</option>
                  <option value="PUT">PUT</option>
                  <option value="DELETE">DELETE</option>
                </select>
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Parameter</label>
                <input
                  type="text"
                  value={simForm.parameter}
                  onChange={(e) => setSimForm({ ...simForm, parameter: e.target.value })}
                  className="w-full bg-slate-900 border border-slate-800 rounded px-3 py-2 text-slate-200 font-mono"
                />
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Status Code</label>
                <input
                  type="number"
                  value={simForm.status_code}
                  onChange={(e) => setSimForm({ ...simForm, status_code: e.target.value })}
                  className="w-full bg-slate-900 border border-slate-800 rounded px-3 py-2 text-slate-200 font-mono"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="px-6 py-2.5 bg-emerald-600 hover:bg-emerald-500 text-slate-950 font-semibold rounded transition-colors"
            >
              Evaluate Candidate
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
