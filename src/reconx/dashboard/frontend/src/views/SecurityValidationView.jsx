import React, { useState, useEffect } from 'react';
import {
  ShieldCheck,
  ShieldAlert,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Clock,
  RefreshCw,
  Plus,
  Play,
  Search,
  Filter,
  Layers,
  Activity,
  FileCheck,
  Zap,
  Eye,
  Check,
  AlertOctagon,
  ArrowUpRight,
  Sparkles,
  Lock,
} from 'lucide-react';
import { apiFetch } from '../api/client';

export default function SecurityValidationView({ activeProject }) {
  const [activeTab, setActiveTab] = useState('overview');
  const [loading, setLoading] = useState(false);
  const [statusMessage, setStatusMessage] = useState(null);

  // Overview data
  const [overview, setOverview] = useState(null);
  const [postureScores, setPostureScores] = useState([]);

  // Controls data
  const [controls, setControls] = useState([]);
  const [selectedControl, setSelectedControl] = useState(null);
  const [controlSearch, setControlSearch] = useState('');
  const [controlCategoryFilter, setControlCategoryFilter] = useState('');

  // Plans data
  const [plans, setPlans] = useState([]);
  const [showNewPlanModal, setShowNewPlanModal] = useState(false);
  const [newPlanName, setNewPlanName] = useState('');
  const [newPlanProfile, setNewPlanProfile] = useState('OBSERVE');
  const [newPlanControls, setNewPlanControls] = useState('CTRL-AUTH-001,CTRL-AUTHZ-001');

  // Results & Gaps
  const [results, setResults] = useState([]);
  const [gaps, setGaps] = useState([]);
  const [regressions, setRegressions] = useState([]);
  const [detectionCoverage, setDetectionCoverage] = useState([]);

  // Probe Run Modal
  const [showRunModal, setShowRunModal] = useState(false);
  const [probeTarget, setProbeTarget] = useState('https://api.example.com');
  const [probeProfile, setProbeProfile] = useState('OBSERVE');
  const [probeControls, setProbeControls] = useState('CTRL-AUTH-001,CTRL-AUTHZ-001');

  const projectId = activeProject?.id || 'default';

  useEffect(() => {
    loadAllData();
  }, [projectId]);

  const loadAllData = async () => {
    setLoading(true);
    setStatusMessage(null);
    try {
      const [ov, post, ctrlList, plList, resList, gapList, regList, covList] = await Promise.all([
        apiFetch(`/projects/${projectId}/validation/overview`).catch(() => null),
        apiFetch(`/projects/${projectId}/validation/posture`).catch(() => []),
        apiFetch(`/projects/${projectId}/validation/controls`).catch(() => []),
        apiFetch(`/projects/${projectId}/validation/plans`).catch(() => []),
        apiFetch(`/projects/${projectId}/validation/results`).catch(() => []),
        apiFetch(`/projects/${projectId}/validation/gaps`).catch(() => []),
        apiFetch(`/projects/${projectId}/validation/regressions`).catch(() => []),
        apiFetch(`/projects/${projectId}/validation/detection/coverage`).catch(() => []),
      ]);

      setOverview(ov);
      setPostureScores(post || []);
      setControls(ctrlList || []);
      setPlans(plList || []);
      setResults(resList || []);
      setGaps(gapList || []);
      setRegressions(regList || []);
      setDetectionCoverage(covList || []);
    } catch (err) {
      console.error('Failed to load validation data:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleExecuteProbe = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const ctrlArray = probeControls.split(',').map((c) => c.strip ? c.strip() : c.trim()).filter(Boolean);
      const res = await apiFetch(`/projects/${projectId}/validation/run`, {
        method: 'POST',
        body: JSON.stringify({
          target: probeTarget,
          profile: probeProfile,
          control_ids: ctrlArray,
        }),
      });
      setStatusMessage({ type: 'success', text: `Validation executed: ${res.summary}` });
      setShowRunModal(false);
      await loadAllData();
    } catch (err) {
      setStatusMessage({ type: 'error', text: err.message || 'Validation execution failed' });
    } finally {
      setLoading(false);
    }
  };

  const handleCreatePlan = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const ctrlArray = newPlanControls.split(',').map((c) => c.trim()).filter(Boolean);
      await apiFetch(`/projects/${projectId}/validation/plans`, {
        method: 'POST',
        body: JSON.stringify({
          name: newPlanName,
          profile: newPlanProfile,
          control_ids: ctrlArray,
          priority: 'MEDIUM',
        }),
      });
      setStatusMessage({ type: 'success', text: 'Validation plan created successfully.' });
      setShowNewPlanModal(false);
      setNewPlanName('');
      await loadAllData();
    } catch (err) {
      setStatusMessage({ type: 'error', text: err.message || 'Plan creation failed' });
    } finally {
      setLoading(false);
    }
  };

  const handleApprovePlan = async (planId) => {
    setLoading(true);
    try {
      await apiFetch(`/projects/${projectId}/validation/plans/${planId}/approve`, { method: 'POST' });
      setStatusMessage({ type: 'success', text: `Plan ${planId} approved.` });
      await loadAllData();
    } catch (err) {
      setStatusMessage({ type: 'error', text: err.message || 'Plan approval failed' });
    } finally {
      setLoading(false);
    }
  };

  // Filter controls
  const filteredControls = controls.filter((c) => {
    const matchSearch =
      c.name?.toLowerCase().includes(controlSearch.toLowerCase()) ||
      c.control_id?.toLowerCase().includes(controlSearch.toLowerCase()) ||
      c.category?.toLowerCase().includes(controlSearch.toLowerCase());
    const matchCat = controlCategoryFilter ? c.category === controlCategoryFilter : true;
    return matchSearch && matchCat;
  });

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 border-b border-slate-800 pb-4">
        <div>
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-7 w-7 text-cyan-400" />
            <h1 className="text-2xl font-bold tracking-tight text-white">Security Validation & Detection Center</h1>
            <span className="bg-cyan-500/10 text-cyan-400 text-xs font-semibold px-2 py-0.5 rounded border border-cyan-500/20">
              Phase 13
            </span>
          </div>
          <p className="text-sm text-slate-400 mt-1">
            Continuous adversarial control testing, differential verification & defensive detection telemetry
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={loadAllData}
            disabled={loading}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800 text-slate-300 hover:bg-slate-700 text-sm border border-slate-700 transition"
          >
            <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
          <button
            onClick={() => setShowRunModal(true)}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-sm font-medium transition shadow-lg shadow-cyan-900/30"
          >
            <Play className="h-4 w-4" />
            Run Safe Probe
          </button>
          <button
            onClick={() => setShowNewPlanModal(true)}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium transition shadow-lg shadow-indigo-900/30"
          >
            <Plus className="h-4 w-4" />
            New Plan
          </button>
        </div>
      </div>

      {/* Status banner */}
      {statusMessage && (
        <div
          className={`p-3 rounded-lg border text-sm flex items-center justify-between ${
            statusMessage.type === 'error'
              ? 'bg-red-500/10 border-red-500/30 text-red-300'
              : 'bg-green-500/10 border-green-500/30 text-green-300'
          }`}
        >
          <span>{statusMessage.text}</span>
          <button onClick={() => setStatusMessage(null)} className="text-slate-400 hover:text-white">
            &times;
          </button>
        </div>
      )}

      {/* Primary Navigation Tabs */}
      <div className="flex border-b border-slate-800 gap-1 overflow-x-auto pb-px">
        {[
          { id: 'overview', label: 'Overview & Posture', icon: Activity },
          { id: 'controls', label: `Control Registry (${controls.length})`, icon: Layers },
          { id: 'plans', label: `Validation Plans (${plans.length})`, icon: FileCheck },
          { id: 'results', label: `Results & Evidence (${results.length})`, icon: Eye },
          { id: 'gaps', label: `Control Gaps (${gaps.length})`, icon: AlertTriangle },
          { id: 'detection', label: `Detection Coverage (${detectionCoverage.length})`, icon: Zap },
          { id: 'regressions', label: `Regression Center (${regressions.length})`, icon: ShieldAlert },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-2 px-4 py-2.5 text-sm font-medium rounded-t-lg transition border-b-2 -mb-px whitespace-nowrap ${
                isActive
                  ? 'border-cyan-500 text-cyan-400 bg-cyan-500/10'
                  : 'border-transparent text-slate-400 hover:text-slate-200 hover:border-slate-700'
              }`}
            >
              <Icon className="h-4 w-4" />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* TAB 1: OVERVIEW & POSTURE */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          {/* KPI Cards Grid */}
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
            <div className="bg-slate-900/60 border border-slate-800 p-4 rounded-xl">
              <span className="text-xs text-slate-400 font-medium uppercase">Active Controls</span>
              <div className="text-2xl font-bold text-white mt-1">
                {overview?.active_controls ?? 0}
                <span className="text-xs text-slate-500 font-normal ml-1">/ {overview?.total_controls ?? 0}</span>
              </div>
              <div className="text-xs text-slate-500 mt-1">Verifiable properties</div>
            </div>

            <div className="bg-slate-900/60 border border-slate-800 p-4 rounded-xl">
              <span className="text-xs text-slate-400 font-medium uppercase">Validation Pass Rate</span>
              <div className="text-2xl font-bold text-green-400 mt-1">
                {overview?.pass_rate_pct ?? 100}%
              </div>
              <div className="text-xs text-slate-500 mt-1">Empirically confirmed</div>
            </div>

            <div className="bg-slate-900/60 border border-slate-800 p-4 rounded-xl">
              <span className="text-xs text-slate-400 font-medium uppercase">Open Control Gaps</span>
              <div className={`text-2xl font-bold mt-1 ${(overview?.control_gaps_count ?? 0) > 0 ? 'text-amber-400' : 'text-slate-300'}`}>
                {overview?.control_gaps_count ?? 0}
              </div>
              <div className="text-xs text-slate-500 mt-1">Behavioral deviations</div>
            </div>

            <div className="bg-slate-900/60 border border-slate-800 p-4 rounded-xl">
              <span className="text-xs text-slate-400 font-medium uppercase">Active Regressions</span>
              <div className={`text-2xl font-bold mt-1 ${(overview?.active_regressions_count ?? 0) > 0 ? 'text-rose-400' : 'text-slate-300'}`}>
                {overview?.active_regressions_count ?? 0}
              </div>
              <div className="text-xs text-slate-500 mt-1">Degraded controls</div>
            </div>

            <div className="bg-slate-900/60 border border-slate-800 p-4 rounded-xl">
              <span className="text-xs text-slate-400 font-medium uppercase">Detection Coverage</span>
              <div className="text-2xl font-bold text-cyan-400 mt-1">
                {overview?.detection_coverage_pct ?? 0}%
              </div>
              <div className="text-xs text-slate-500 mt-1">Observable telemetry</div>
            </div>

            <div className="bg-slate-900/60 border border-slate-800 p-4 rounded-xl">
              <span className="text-xs text-slate-400 font-medium uppercase">Posture Health</span>
              <div className={`text-xl font-bold mt-1 uppercase ${
                overview?.validation_health === 'HEALTHY' ? 'text-green-400' : overview?.validation_health === 'ATTENTION_REQUIRED' ? 'text-amber-400' : 'text-rose-400'
              }`}>
                {overview?.validation_health ?? 'HEALTHY'}
              </div>
              <div className="text-xs text-slate-500 mt-1">7-Gate Status</div>
            </div>
          </div>

          {/* Posture Score Breakdown */}
          <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-5">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="text-base font-semibold text-white">Multi-Dimensional Control Posture Scores</h3>
                <p className="text-xs text-slate-400">
                  Decomposable security evaluation across effectiveness, confidence, evidence quality, and detection telemetry
                </p>
              </div>
            </div>

            {postureScores.length === 0 ? (
              <div className="text-center py-8 text-slate-500 text-sm">
                No posture scores generated yet. Run a safe validation probe to calculate empirical scores.
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                {postureScores.map((score) => (
                  <div key={score.control_id} className="bg-slate-800/40 border border-slate-700/60 rounded-lg p-4 space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-xs font-bold text-cyan-400">{score.control_id}</span>
                      <span className={`text-sm font-bold ${score.overall_score >= 80 ? 'text-green-400' : score.overall_score >= 60 ? 'text-amber-400' : 'text-rose-400'}`}>
                        {score.overall_score}/100
                      </span>
                    </div>

                    <div className="space-y-1 text-xs">
                      <div className="flex justify-between text-slate-400">
                        <span>Effectiveness:</span>
                        <span className="text-white font-medium">{score.control_effectiveness}%</span>
                      </div>
                      <div className="flex justify-between text-slate-400">
                        <span>Confidence:</span>
                        <span className="text-white font-medium">{score.validation_confidence}%</span>
                      </div>
                      <div className="flex justify-between text-slate-400">
                        <span>Detection Coverage:</span>
                        <span className="text-white font-medium">{score.detection_coverage}%</span>
                      </div>
                      <div className="flex justify-between text-slate-400">
                        <span>Evidence Quality:</span>
                        <span className="text-white font-medium">{score.evidence_quality}%</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 2: CONTROL REGISTRY */}
      {activeTab === 'controls' && (
        <div className="space-y-4">
          <div className="flex flex-col sm:flex-row gap-3 items-center justify-between">
            <div className="flex items-center gap-2 w-full sm:w-auto">
              <div className="relative flex-1 sm:w-72">
                <Search className="h-4 w-4 absolute left-3 top-2.5 text-slate-500" />
                <input
                  type="text"
                  placeholder="Search controls..."
                  value={controlSearch}
                  onChange={(e) => setControlSearch(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-800 rounded-lg pl-9 pr-3 py-1.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-cyan-500"
                />
              </div>

              <select
                value={controlCategoryFilter}
                onChange={(e) => setControlCategoryFilter(e.target.value)}
                className="bg-slate-900 border border-slate-800 rounded-lg px-3 py-1.5 text-sm text-white focus:outline-none focus:border-cyan-500"
              >
                <option value="">All Categories</option>
                <option value="AUTHENTICATION">Authentication</option>
                <option value="AUTHORIZATION">Authorization</option>
                <option value="SESSION_SECURITY">Session Security</option>
                <option value="SECURITY_HEADERS">Security Headers</option>
                <option value="RATE_LIMITING">Rate Limiting</option>
                <option value="TRANSPORT_SECURITY">Transport Security</option>
                <option value="EXPOSURE_CONTROL">Exposure Control</option>
                <option value="REMEDIATION_EFFECTIVENESS">Remediation</option>
              </select>
            </div>
          </div>

          <div className="bg-slate-900/60 border border-slate-800 rounded-xl overflow-hidden">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-800/60 text-xs uppercase text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-3 px-4">Control ID</th>
                  <th className="py-3 px-4">Name & Objective</th>
                  <th className="py-3 px-4">Category</th>
                  <th className="py-3 px-4">Criticality</th>
                  <th className="py-3 px-4">Level</th>
                  <th className="py-3 px-4">Expectations</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {filteredControls.map((c) => (
                  <tr key={c.id} className="hover:bg-slate-800/30 transition">
                    <td className="py-3 px-4 font-mono font-bold text-cyan-400 whitespace-nowrap">{c.control_id}</td>
                    <td className="py-3 px-4">
                      <div className="font-medium text-white">{c.name}</div>
                      <div className="text-xs text-slate-400 mt-0.5">{c.expected_behavior}</div>
                    </td>
                    <td className="py-3 px-4 text-xs font-mono text-slate-300">{c.category}</td>
                    <td className="py-3 px-4">
                      <span className={`px-2 py-0.5 rounded text-xs font-semibold ${
                        c.criticality === 'CRITICAL' ? 'bg-red-500/10 text-red-400 border border-red-500/20' :
                        c.criticality === 'HIGH' ? 'bg-amber-500/10 text-amber-400 border border-amber-500/20' :
                        'bg-blue-500/10 text-blue-400 border border-blue-500/20'
                      }`}>
                        {c.criticality}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-xs text-slate-400">{c.validation_level}</td>
                    <td className="py-3 px-4 text-xs text-slate-300">{c.expectations?.length || 0} defined</td>
                    <td className="py-3 px-4 text-right">
                      <button
                        onClick={() => setSelectedControl(c)}
                        className="text-xs text-cyan-400 hover:text-cyan-300 underline"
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

      {/* TAB 3: VALIDATION PLANS */}
      {activeTab === 'plans' && (
        <div className="space-y-4">
          <div className="bg-slate-900/60 border border-slate-800 rounded-xl overflow-hidden">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-800/60 text-xs uppercase text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-3 px-4">Plan ID</th>
                  <th className="py-3 px-4">Name</th>
                  <th className="py-3 px-4">Profile</th>
                  <th className="py-3 px-4">Priority</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {plans.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="py-8 text-center text-slate-500">
                      No validation plans created yet. Click 'New Plan' to author one.
                    </td>
                  </tr>
                ) : (
                  plans.map((p) => (
                    <tr key={p.id} className="hover:bg-slate-800/30 transition">
                      <td className="py-3 px-4 font-mono text-cyan-400">{p.plan_id}</td>
                      <td className="py-3 px-4 font-medium text-white">{p.name}</td>
                      <td className="py-3 px-4 font-mono text-xs text-slate-300">{p.profile}</td>
                      <td className="py-3 px-4 text-xs text-slate-400">{p.priority}</td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-0.5 rounded text-xs font-semibold ${
                          p.status === 'COMPLETED' ? 'bg-green-500/10 text-green-400 border border-green-500/20' :
                          p.status === 'APPROVED' ? 'bg-cyan-500/10 text-cyan-400 border border-cyan-500/20' :
                          p.status === 'APPROVAL_REQUIRED' ? 'bg-amber-500/10 text-amber-400 border border-amber-500/20' :
                          'bg-slate-800 text-slate-400'
                        }`}>
                          {p.status}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-right">
                        {p.status === 'APPROVAL_REQUIRED' && (
                          <button
                            onClick={() => handleApprovePlan(p.plan_id)}
                            className="px-2.5 py-1 rounded bg-amber-600 hover:bg-amber-500 text-white text-xs font-semibold mr-2"
                          >
                            Approve
                          </button>
                        )}
                        <button
                          onClick={() => {
                            setProbeControls(p.control_ids.join(','));
                            setShowRunModal(true);
                          }}
                          className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-cyan-400 text-xs border border-slate-700"
                        >
                          Run
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 4: RESULTS & EVIDENCE */}
      {activeTab === 'results' && (
        <div className="space-y-4">
          <div className="bg-slate-900/60 border border-slate-800 rounded-xl overflow-hidden">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-800/60 text-xs uppercase text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-3 px-4">Validation ID</th>
                  <th className="py-3 px-4">Control</th>
                  <th className="py-3 px-4">Target</th>
                  <th className="py-3 px-4">Expected vs Observed</th>
                  <th className="py-3 px-4">Outcome</th>
                  <th className="py-3 px-4">Confidence</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {results.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="py-8 text-center text-slate-500">
                      No validation execution results recorded. Run a validation probe to evaluate live targets.
                    </td>
                  </tr>
                ) : (
                  results.map((r) => (
                    <tr key={r.id} className="hover:bg-slate-800/30 transition">
                      <td className="py-3 px-4 font-mono text-xs text-cyan-400">{r.validation_id}</td>
                      <td className="py-3 px-4 font-mono text-xs text-white">{r.control_id}</td>
                      <td className="py-3 px-4 text-xs text-slate-300 max-w-xs truncate">{r.target}</td>
                      <td className="py-3 px-4 text-xs">
                        <div className="text-slate-400"><span className="text-slate-500">Exp:</span> {r.expected}</div>
                        <div className="text-slate-200 mt-0.5"><span className="text-slate-500">Obs:</span> {r.observed}</div>
                      </td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-0.5 rounded text-xs font-semibold ${
                          r.result === 'PASS' ? 'bg-green-500/10 text-green-400 border border-green-500/20' :
                          r.result === 'FAIL' ? 'bg-red-500/10 text-red-400 border border-red-500/20' :
                          'bg-amber-500/10 text-amber-400 border border-amber-500/20'
                        }`}>
                          {r.result}
                        </span>
                      </td>
                      <td className="py-3 px-4 font-mono text-xs text-slate-400">{r.confidence}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 5: CONTROL GAPS */}
      {activeTab === 'gaps' && (
        <div className="space-y-4">
          <div className="bg-slate-900/60 border border-slate-800 rounded-xl overflow-hidden">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-800/60 text-xs uppercase text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-3 px-4">Gap ID</th>
                  <th className="py-3 px-4">Control</th>
                  <th className="py-3 px-4">Target</th>
                  <th className="py-3 px-4">Description</th>
                  <th className="py-3 px-4">Severity</th>
                  <th className="py-3 px-4">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {gaps.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="py-8 text-center text-slate-500">
                      No active control gaps identified. All verified controls are operating within specification.
                    </td>
                  </tr>
                ) : (
                  gaps.map((g) => (
                    <tr key={g.id} className="hover:bg-slate-800/30 transition">
                      <td className="py-3 px-4 font-mono text-xs text-amber-400">{g.gap_id}</td>
                      <td className="py-3 px-4 font-mono text-xs text-white">{g.control_id}</td>
                      <td className="py-3 px-4 text-xs text-slate-300">{g.target}</td>
                      <td className="py-3 px-4 text-xs text-slate-400">{g.description}</td>
                      <td className="py-3 px-4">
                        <span className="px-2 py-0.5 rounded text-xs font-semibold bg-amber-500/10 text-amber-400 border border-amber-500/20">
                          {g.severity}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-xs text-slate-300 font-semibold">{g.status}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 6: DETECTION COVERAGE */}
      {activeTab === 'detection' && (
        <div className="space-y-4">
          <div className="bg-slate-900/60 border border-slate-800 rounded-xl overflow-hidden">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-800/60 text-xs uppercase text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-3 px-4">Control</th>
                  <th className="py-3 px-4">Detection Rule</th>
                  <th className="py-3 px-4">Expected Defensive Signal</th>
                  <th className="py-3 px-4">Observed Signal</th>
                  <th className="py-3 px-4">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {detectionCoverage.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="py-8 text-center text-slate-500">
                      No detection coverage records evaluated yet.
                    </td>
                  </tr>
                ) : (
                  detectionCoverage.map((c) => (
                    <tr key={c.id} className="hover:bg-slate-800/30 transition">
                      <td className="py-3 px-4 font-mono text-xs text-cyan-400">{c.control_id}</td>
                      <td className="py-3 px-4 font-mono text-xs text-white">{c.detection_rule_id}</td>
                      <td className="py-3 px-4 text-xs text-slate-400 font-mono">{c.expected_signal}</td>
                      <td className="py-3 px-4 text-xs text-slate-300">{c.observed_signal}</td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-0.5 rounded text-xs font-semibold ${
                          c.coverage_status === 'COVERED' ? 'bg-green-500/10 text-green-400 border border-green-500/20' :
                          c.coverage_status === 'PARTIAL' ? 'bg-amber-500/10 text-amber-400 border border-amber-500/20' :
                          'bg-slate-800 text-slate-400'
                        }`}>
                          {c.coverage_status}
                        </span>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 7: REGRESSIONS */}
      {activeTab === 'regressions' && (
        <div className="space-y-4">
          <div className="bg-slate-900/60 border border-slate-800 rounded-xl overflow-hidden">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-800/60 text-xs uppercase text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-3 px-4">Target</th>
                  <th className="py-3 px-4">Regressed Property</th>
                  <th className="py-3 px-4">Significance</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4">Detected At</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {regressions.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="py-8 text-center text-slate-500">
                      Zero active security regressions detected. All validated controls maintain baseline stability.
                    </td>
                  </tr>
                ) : (
                  regressions.map((r) => (
                    <tr key={r.id} className="hover:bg-slate-800/30 transition">
                      <td className="py-3 px-4 text-xs text-white">{r.target}</td>
                      <td className="py-3 px-4 font-mono text-xs text-rose-400">{r.property_name}</td>
                      <td className="py-3 px-4">
                        <span className="px-2 py-0.5 rounded text-xs font-semibold bg-red-500/10 text-red-400 border border-red-500/20">
                          {r.significance}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-xs text-white font-semibold">{r.status}</td>
                      <td className="py-3 px-4 text-xs text-slate-500">{r.detected_at}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* MODAL: Run Probe */}
      {showRunModal && (
        <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-slate-900 border border-slate-800 rounded-xl max-w-md w-full p-6 space-y-4 shadow-2xl">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-white flex items-center gap-2">
                <Play className="h-5 w-5 text-cyan-400" />
                Execute Validation Probe
              </h3>
              <button onClick={() => setShowRunModal(false)} className="text-slate-400 hover:text-white">
                &times;
              </button>
            </div>

            <form onSubmit={handleExecuteProbe} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-400 uppercase mb-1">Target Endpoint / Host</label>
                <input
                  type="text"
                  required
                  value={probeTarget}
                  onChange={(e) => setProbeTarget(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-sm text-white focus:outline-none focus:border-cyan-500"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-400 uppercase mb-1">Validation Profile</label>
                <select
                  value={probeProfile}
                  onChange={(e) => setProbeProfile(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-sm text-white focus:outline-none focus:border-cyan-500"
                >
                  <option value="OBSERVE">OBSERVE (Telemetry Analysis)</option>
                  <option value="PASSIVE_VALIDATE">PASSIVE_VALIDATE (Headers & Metadata)</option>
                  <option value="STANDARD_VALIDATE">STANDARD_VALIDATE (Bounded Probing)</option>
                  <option value="CONTROLLED_VALIDATE">CONTROLLED_VALIDATE (Approved Actions)</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-400 uppercase mb-1">Control IDs (comma-separated)</label>
                <input
                  type="text"
                  value={probeControls}
                  onChange={(e) => setProbeControls(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-sm text-white focus:outline-none focus:border-cyan-500"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowRunModal(false)}
                  className="px-4 py-2 rounded-lg bg-slate-800 text-slate-300 text-sm hover:bg-slate-700"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={loading}
                  className="px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-sm font-medium"
                >
                  {loading ? 'Executing...' : 'Run Probe'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL: New Plan */}
      {showNewPlanModal && (
        <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-slate-900 border border-slate-800 rounded-xl max-w-md w-full p-6 space-y-4 shadow-2xl">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-white flex items-center gap-2">
                <Plus className="h-5 w-5 text-indigo-400" />
                Create Validation Plan
              </h3>
              <button onClick={() => setShowNewPlanModal(false)} className="text-slate-400 hover:text-white">
                &times;
              </button>
            </div>

            <form onSubmit={handleCreatePlan} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-400 uppercase mb-1">Plan Name</label>
                <input
                  type="text"
                  required
                  placeholder="e.g., Q3 Authentication Boundary Audit"
                  value={newPlanName}
                  onChange={(e) => setNewPlanName(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-sm text-white focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-400 uppercase mb-1">Profile</label>
                <select
                  value={newPlanProfile}
                  onChange={(e) => setNewPlanProfile(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-sm text-white focus:outline-none focus:border-indigo-500"
                >
                  <option value="OBSERVE">OBSERVE</option>
                  <option value="STANDARD_VALIDATE">STANDARD_VALIDATE</option>
                  <option value="CONTROLLED_VALIDATE">CONTROLLED_VALIDATE (Requires Approval)</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-400 uppercase mb-1">Target Controls</label>
                <input
                  type="text"
                  value={newPlanControls}
                  onChange={(e) => setNewPlanControls(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-sm text-white focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowNewPlanModal(false)}
                  className="px-4 py-2 rounded-lg bg-slate-800 text-slate-300 text-sm hover:bg-slate-700"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={loading}
                  className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium"
                >
                  {loading ? 'Creating...' : 'Create Plan'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
