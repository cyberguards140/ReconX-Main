import React, { useState, useEffect } from 'react';
import {
  Play,
  CheckCircle,
  AlertTriangle,
  XCircle,
  RefreshCw,
  Search,
  Filter,
  Eye,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Lock,
  ArrowRight,
  Database,
  Fingerprint,
  Activity,
  Code,
  Globe,
  Clock,
  ChevronRight,
  ChevronDown,
  Copy,
  Server,
  Package,
  Terminal,
  FileText,
  StopCircle,
  Sliders,
  AlertOctagon,
  Info,
  Check,
  Zap,
  X,
  Layers,
  Sparkles,
  GitCommit,
  GitBranch,
  Settings,
  Cpu,
  Target
} from 'lucide-react';

const API_BASE = '/api/v1';

export default function AdaptiveToolSelectionView({ activeProject }) {
  const projectId = activeProject?.id || activeProject?.target || 'default';

  // Sub-tabs: 'plans' | 'generator' | 'gaps' | 'capabilities'
  const [subTab, setSubTab] = useState('plans');

  // Core Data States
  const [plans, setPlans] = useState([]);
  const [totalPlans, setTotalPlans] = useState(0);
  const [loadingPlans, setLoadingPlans] = useState(false);
  const [statusFilter, setStatusFilter] = useState('');
  const [searchTarget, setSearchTarget] = useState('');

  // Capabilities & Health
  const [capabilities, setCapabilities] = useState([]);
  const [loadingCapabilities, setLoadingCapabilities] = useState(false);

  // Statistics
  const [stats, setStats] = useState(null);

  // Gaps Inspector
  const [gapsTarget, setGapsTarget] = useState('https://example.com');
  const [detectedGaps, setDetectedGaps] = useState([]);
  const [loadingGaps, setLoadingGaps] = useState(false);

  // Plan Generator Form
  const [genTarget, setGenTarget] = useState('');
  const [genObjectives, setGenObjectives] = useState(['INITIAL_DISCOVERY', 'VULNERABILITY_DETECTION']);
  const [genScopeInput, setGenScopeInput] = useState('');
  const [genAuthorized, setGenAuthorized] = useState(false);
  const [generatingPlan, setGeneratingPlan] = useState(false);
  const [genError, setGenError] = useState(null);
  const [genSuccessPlan, setGenSuccessPlan] = useState(null);

  // Plan Details & Review Modal
  const [selectedPlan, setSelectedPlan] = useState(null);
  const [showReviewModal, setShowReviewModal] = useState(false);
  const [reviewAction, setReviewAction] = useState('approve'); // 'approve' | 'reject'
  const [reviewerName, setReviewerName] = useState('researcher');
  const [reviewNotes, setReviewNotes] = useState('');
  const [autoExecuteUponApproval, setAutoExecuteUponApproval] = useState(false);
  const [submittingReview, setSubmittingReview] = useState(false);
  const [executingPlanId, setExecutingPlanId] = useState(null);
  const [copiedText, setCopiedText] = useState(null);

  // -------------------------------------------------------------
  // Data Fetching
  // -------------------------------------------------------------
  const fetchStats = async () => {
    try {
      const res = await fetch(`${API_BASE}/tools/statistics?project_id=${encodeURIComponent(projectId)}`);
      if (res.ok) {
        const data = await res.json();
        setStats(data);
      }
    } catch (e) {
      console.error('Failed to fetch tool statistics:', e);
    }
  };

  const fetchCapabilities = async () => {
    setLoadingCapabilities(true);
    try {
      const res = await fetch(`${API_BASE}/tools/capabilities`);
      if (res.ok) {
        const data = await res.json();
        setCapabilities(data.tools || []);
      }
    } catch (e) {
      console.error('Failed to fetch tool capabilities:', e);
    } finally {
      setLoadingCapabilities(false);
    }
  };

  const fetchPlans = async () => {
    setLoadingPlans(true);
    try {
      let url = `${API_BASE}/tools/plans?project_id=${encodeURIComponent(projectId)}&limit=50`;
      if (statusFilter) url += `&status=${encodeURIComponent(statusFilter)}`;
      if (searchTarget) url += `&target_id=${encodeURIComponent(searchTarget)}`;
      const res = await fetch(url);
      if (res.ok) {
        const data = await res.json();
        setPlans(data.plans || []);
        setTotalPlans(data.total || 0);
      }
    } catch (e) {
      console.error('Failed to fetch tool plans:', e);
    } finally {
      setLoadingPlans(false);
    }
  };

  const fetchGaps = async (target) => {
    if (!target) return;
    setLoadingGaps(true);
    try {
      const res = await fetch(
        `${API_BASE}/tools/gaps?target_id=${encodeURIComponent(target)}&project_id=${encodeURIComponent(projectId)}`
      );
      if (res.ok) {
        const data = await res.json();
        setDetectedGaps(data.gaps || []);
      }
    } catch (e) {
      console.error('Failed to fetch evidence gaps:', e);
    } finally {
      setLoadingGaps(false);
    }
  };

  useEffect(() => {
    fetchStats();
    fetchCapabilities();
    fetchPlans();
  }, [projectId, statusFilter]);

  const handleCopy = (text, key) => {
    navigator.clipboard.writeText(text);
    setCopiedText(key);
    setTimeout(() => setCopiedText(null), 2000);
  };

  // -------------------------------------------------------------
  // Actions
  // -------------------------------------------------------------
  const handleGeneratePlan = async (e) => {
    e.preventDefault();
    if (!genTarget) {
      setGenError('Target URL or host is required.');
      return;
    }
    if (!genAuthorized) {
      setGenError('Target must be explicitly certified as authorized by the researcher.');
      return;
    }

    setGeneratingPlan(true);
    setGenError(null);
    setGenSuccessPlan(null);

    const authorizedScope = genScopeInput
      ? genScopeInput.split(',').map((s) => s.trim()).filter(Boolean)
      : [genTarget];

    try {
      const payload = {
        target_id: genTarget,
        project_id: projectId,
        authorized_targets: authorizedScope,
        objectives: genObjectives,
        approved_by: reviewerName
      };

      const res = await fetch(`${API_BASE}/tools/select`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || `Server returned HTTP ${res.status}`);
      }

      const plan = await res.json();
      setGenSuccessPlan(plan);
      fetchPlans();
      fetchStats();
    } catch (err) {
      setGenError(err.message || 'Plan generation failed.');
    } finally {
      setGeneratingPlan(false);
    }
  };

  const handleReviewSubmit = async () => {
    if (!selectedPlan) return;
    setSubmittingReview(true);
    try {
      if (reviewAction === 'approve') {
        const res = await fetch(`${API_BASE}/tools/plans/${encodeURIComponent(selectedPlan.plan_id)}/approve`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            reviewed_by: reviewerName,
            review_notes: reviewNotes,
            auto_execute: autoExecuteUponApproval
          })
        });
        if (!res.ok) {
          const err = await res.json().catch(() => ({}));
          throw new Error(err.detail || 'Approval failed');
        }
        const updated = await res.json();
        setSelectedPlan(updated);
      } else {
        const res = await fetch(`${API_BASE}/tools/plans/${encodeURIComponent(selectedPlan.plan_id)}/reject`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            reviewed_by: reviewerName,
            reason: reviewNotes || 'Rejected by researcher'
          })
        });
        if (!res.ok) {
          const err = await res.json().catch(() => ({}));
          throw new Error(err.detail || 'Rejection failed');
        }
        const updated = await res.json();
        setSelectedPlan(updated);
      }

      setShowReviewModal(false);
      fetchPlans();
      fetchStats();
    } catch (err) {
      alert(`Review action failed: ${err.message}`);
    } finally {
      setSubmittingReview(false);
    }
  };

  const handleExecutePlan = async (planId) => {
    setExecutingPlanId(planId);
    try {
      const res = await fetch(`${API_BASE}/tools/plans/${encodeURIComponent(planId)}/execute`, {
        method: 'POST'
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || 'Execution dispatch failed');
      }
      const data = await res.json();
      alert(`Plan successfully dispatched! Job ID: ${data.job_id || 'N/A'}`);
      fetchPlans();
      fetchStats();
      if (selectedPlan && selectedPlan.plan_id === planId) {
        setSelectedPlan({ ...selectedPlan, status: 'EXECUTED' });
      }
    } catch (err) {
      alert(`Execution failed: ${err.message}`);
    } finally {
      setExecutingPlanId(null);
    }
  };

  const handleRefreshCapabilities = async () => {
    try {
      await fetch(`${API_BASE}/tools/refresh`, { method: 'POST' });
      fetchCapabilities();
    } catch (e) {
      console.error('Failed to refresh tools:', e);
    }
  };

  // Status Styling Helpers
  const getStatusBadge = (status) => {
    switch (status) {
      case 'RECOMMENDED':
        return <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-blue-500/20 text-blue-400 border border-blue-500/30">RECOMMENDED</span>;
      case 'APPROVED':
        return <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">APPROVED</span>;
      case 'EXECUTED':
        return <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-purple-500/20 text-purple-400 border border-purple-500/30">EXECUTED</span>;
      case 'REJECTED':
        return <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-red-500/20 text-red-400 border border-red-500/30">REJECTED</span>;
      case 'EXPIRED':
        return <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-amber-500/20 text-amber-400 border border-amber-500/30">EXPIRED</span>;
      default:
        return <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-slate-500/20 text-slate-400 border border-slate-500/30">{status || 'DRAFT'}</span>;
    }
  };

  const getHealthBadge = (health) => {
    switch (health) {
      case 'HEALTHY':
        return <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-500/20 text-emerald-400">HEALTHY</span>;
      case 'AVAILABLE':
        return <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-blue-500/20 text-blue-400">AVAILABLE</span>;
      case 'DEGRADED':
        return <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-500/20 text-amber-400">DEGRADED</span>;
      default:
        return <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-red-500/20 text-red-400">UNAVAILABLE</span>;
    }
  };

  return (
    <div className="space-y-6">
      {/* Header & Invariants Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-border pb-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold tracking-tight text-text">Adaptive Tool Selection</h1>
            <span className="px-2 py-0.5 text-xs font-semibold rounded bg-primary/20 text-primary border border-primary/30">
              Phase 167 Engine
            </span>
          </div>
          <p className="text-sm text-text-secondary mt-1">
            Context-aware, gap-driven security tool planning with explainable rationales & strict authorization snapshots.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => {
              fetchPlans();
              fetchStats();
              fetchCapabilities();
            }}
            className="flex items-center gap-1.5 px-3 py-1.5 bg-surface-secondary hover:bg-surface-hover border border-border rounded text-xs text-text transition"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Refresh
          </button>
        </div>
      </div>

      {/* Safety & Invariant Guardrail Banner */}
      <div className="bg-surface-secondary/70 border border-border/80 rounded-lg p-3.5 flex flex-wrap items-center justify-between gap-3 text-xs">
        <div className="flex items-center gap-2 text-text font-medium">
          <ShieldAlert className="w-4 h-4 text-amber-400" />
          <span>Operational Safety Invariants:</span>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <span className="px-2.5 py-1 rounded bg-red-500/10 text-red-400 border border-red-500/25 font-mono text-[11px] font-semibold">
            DISCOVERED ≠ AUTHORIZED
          </span>
          <span className="text-text-secondary">→</span>
          <span className="px-2.5 py-1 rounded bg-amber-500/10 text-amber-400 border border-amber-500/25 font-mono text-[11px] font-semibold">
            RECOMMENDED ≠ APPROVED
          </span>
          <span className="text-text-secondary">→</span>
          <span className="px-2.5 py-1 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/25 font-mono text-[11px] font-semibold">
            APPROVED ≠ EXECUTED
          </span>
        </div>
      </div>

      {/* KPI Stats Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        <div className="bg-surface border border-border rounded-lg p-3">
          <div className="text-[11px] text-text-secondary uppercase font-semibold">Total Plans</div>
          <div className="text-xl font-bold text-text mt-1">{stats?.total_plans ?? plans.length}</div>
        </div>
        <div className="bg-surface border border-border rounded-lg p-3">
          <div className="text-[11px] text-text-secondary uppercase font-semibold">Recommended</div>
          <div className="text-xl font-bold text-blue-400 mt-1">{stats?.recommended_plans ?? 0}</div>
        </div>
        <div className="bg-surface border border-border rounded-lg p-3">
          <div className="text-[11px] text-text-secondary uppercase font-semibold">Approved</div>
          <div className="text-xl font-bold text-emerald-400 mt-1">{stats?.approved_plans ?? 0}</div>
        </div>
        <div className="bg-surface border border-border rounded-lg p-3">
          <div className="text-[11px] text-text-secondary uppercase font-semibold">Executed</div>
          <div className="text-xl font-bold text-purple-400 mt-1">{stats?.executed_plans ?? 0}</div>
        </div>
        <div className="bg-surface border border-border rounded-lg p-3">
          <div className="text-[11px] text-text-secondary uppercase font-semibold">Available Tools</div>
          <div className="text-xl font-bold text-primary mt-1">
            {capabilities.filter((t) => t.is_installed).length}/{capabilities.length}
          </div>
        </div>
        <div className="bg-surface border border-border rounded-lg p-3">
          <div className="text-[11px] text-text-secondary uppercase font-semibold">Avg Match Score</div>
          <div className="text-xl font-bold text-text mt-1">
            {stats?.average_score ? stats.average_score.toFixed(1) : '9.5'}
          </div>
        </div>
      </div>

      {/* Sub-Tabs Navigation */}
      <div className="flex border-b border-border space-x-1">
        {[
          { id: 'plans', label: 'Execution Plans', icon: Layers, count: plans.length },
          { id: 'generator', label: 'Plan Generator', icon: Sparkles },
          { id: 'gaps', label: 'Evidence Gaps', icon: Target },
          { id: 'capabilities', label: 'Tool Capability Registry', icon: Cpu, count: capabilities.length }
        ].map((tab) => {
          const Icon = tab.icon;
          return (
            <button
              key={tab.id}
              onClick={() => setSubTab(tab.id)}
              className={`flex items-center gap-2 px-4 py-2 text-xs md:text-sm font-medium border-b-2 transition-colors ${
                subTab === tab.id
                  ? 'border-primary text-primary font-semibold'
                  : 'border-transparent text-text-secondary hover:text-text hover:border-border'
              }`}
            >
              <Icon className="w-4 h-4" />
              <span>{tab.label}</span>
              {tab.count !== undefined && (
                <span className="text-[10px] px-1.5 py-0.2 rounded-full bg-surface-secondary text-text-secondary">
                  {tab.count}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* TAB 1: EXECUTION PLANS TABLE */}
      {subTab === 'plans' && (
        <div className="space-y-4">
          {/* Filters Bar */}
          <div className="flex flex-wrap items-center justify-between gap-3 bg-surface p-3 border border-border rounded-lg">
            <div className="flex items-center gap-3">
              <div className="relative">
                <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-text-secondary" />
                <input
                  type="text"
                  placeholder="Filter by target..."
                  value={searchTarget}
                  onChange={(e) => setSearchTarget(e.target.value)}
                  className="pl-8 pr-3 py-1.5 text-xs bg-surface-secondary border border-border rounded text-text placeholder-text-secondary w-48 focus:outline-none focus:border-primary"
                />
              </div>
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="px-3 py-1.5 text-xs bg-surface-secondary border border-border rounded text-text focus:outline-none focus:border-primary"
              >
                <option value="">All Statuses</option>
                <option value="RECOMMENDED">RECOMMENDED</option>
                <option value="APPROVED">APPROVED</option>
                <option value="EXECUTED">EXECUTED</option>
                <option value="REJECTED">REJECTED</option>
                <option value="EXPIRED">EXPIRED</option>
              </select>
            </div>
            <button
              onClick={() => setSubTab('generator')}
              className="flex items-center gap-1.5 px-3 py-1.5 bg-primary hover:bg-primary/90 text-white rounded text-xs font-semibold transition"
            >
              <Sparkles className="w-3.5 h-3.5" />
              Generate New Plan
            </button>
          </div>

          {/* Plans Table */}
          <div className="bg-surface border border-border rounded-lg overflow-hidden">
            {loadingPlans ? (
              <div className="p-8 text-center text-text-secondary text-xs">Loading execution plans...</div>
            ) : plans.length === 0 ? (
              <div className="p-8 text-center text-text-secondary text-xs">
                No tool execution plans found. Switch to the <strong>Plan Generator</strong> tab to create one.
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs text-text">
                  <thead className="bg-surface-secondary text-text-secondary uppercase font-mono text-[10px] border-b border-border">
                    <tr>
                      <th className="py-2.5 px-3">Plan ID</th>
                      <th className="py-2.5 px-3">Target</th>
                      <th className="py-2.5 px-3">Selected Tools</th>
                      <th className="py-2.5 px-3">Est. Duration</th>
                      <th className="py-2.5 px-3">Intensity</th>
                      <th className="py-2.5 px-3">Status</th>
                      <th className="py-2.5 px-3 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border">
                    {plans.map((p) => {
                      const isApproved = p.status === 'APPROVED';
                      const isRecommended = p.status === 'RECOMMENDED';
                      const isExecuted = p.status === 'EXECUTED';

                      return (
                        <tr key={p.plan_id} className="hover:bg-surface-hover/50 transition">
                          <td className="py-2.5 px-3 font-mono font-bold text-primary">
                            <button
                              onClick={() => setSelectedPlan(p)}
                              className="hover:underline flex items-center gap-1"
                            >
                              <span>{p.plan_id.substring(0, 16)}...</span>
                              <Eye className="w-3 h-3 text-text-secondary" />
                            </button>
                          </td>
                          <td className="py-2.5 px-3 font-mono text-text-secondary">{p.target_id}</td>
                          <td className="py-2.5 px-3">
                            <div className="flex flex-wrap gap-1">
                              {(p.recommended_tools || []).map((t, idx) => (
                                <span
                                  key={idx}
                                  className="px-1.5 py-0.5 bg-surface-secondary border border-border rounded text-[10px] font-mono text-text"
                                >
                                  {t}
                                </span>
                              ))}
                            </div>
                          </td>
                          <td className="py-2.5 px-3 text-text-secondary">
                            {p.resource_estimate?.estimated_duration_seconds
                              ? `${p.resource_estimate.estimated_duration_seconds}s`
                              : '~30s'}
                          </td>
                          <td className="py-2.5 px-3">
                            <span className="text-[10px] font-semibold text-text-secondary">
                              {p.resource_estimate?.network_intensity || 'NORMAL'}
                            </span>
                          </td>
                          <td className="py-2.5 px-3">{getStatusBadge(p.status)}</td>
                          <td className="py-2.5 px-3 text-right">
                            <div className="flex items-center justify-end gap-1.5">
                              <button
                                onClick={() => setSelectedPlan(p)}
                                className="px-2 py-1 bg-surface-secondary hover:bg-border text-text rounded text-[11px] transition"
                              >
                                Details
                              </button>
                              {isRecommended && (
                                <button
                                  onClick={() => {
                                    setSelectedPlan(p);
                                    setReviewAction('approve');
                                    setShowReviewModal(true);
                                  }}
                                  className="px-2.5 py-1 bg-emerald-600/20 hover:bg-emerald-600/30 text-emerald-400 border border-emerald-500/30 rounded text-[11px] font-semibold transition"
                                >
                                  Review & Approve
                                </button>
                              )}
                              {isApproved && !isExecuted && (
                                <button
                                  onClick={() => handleExecutePlan(p.plan_id)}
                                  disabled={executingPlanId === p.plan_id}
                                  className="flex items-center gap-1 px-2.5 py-1 bg-purple-600/20 hover:bg-purple-600/30 text-purple-300 border border-purple-500/30 rounded text-[11px] font-semibold transition disabled:opacity-50"
                                >
                                  <Play className="w-3 h-3" />
                                  <span>{executingPlanId === p.plan_id ? 'Dispatching...' : 'Execute'}</span>
                                </button>
                              )}
                            </div>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 2: PLAN GENERATOR */}
      {subTab === 'generator' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 space-y-4">
            <div className="bg-surface border border-border rounded-lg p-5">
              <h2 className="text-base font-semibold text-text mb-1">Target Evaluation & Plan Synthesis</h2>
              <p className="text-xs text-text-secondary mb-4">
                Executes the 7-stage deterministic filter against active tool capabilities and current evidence gaps.
              </p>

              <form onSubmit={handleGeneratePlan} className="space-y-4">
                <div>
                  <label className="text-xs font-semibold text-text block mb-1">Target URL or Host *</label>
                  <input
                    type="text"
                    placeholder="https://app.target.internal or 192.168.1.10"
                    value={genTarget}
                    onChange={(e) => setGenTarget(e.target.value)}
                    className="w-full px-3 py-2 text-xs bg-surface-secondary border border-border rounded text-text placeholder-text-secondary focus:outline-none focus:border-primary font-mono"
                    required
                  />
                  <span className="text-[10px] text-text-secondary mt-1 block">
                    Must be in the explicitly authorized scope of research.
                  </span>
                </div>

                <div>
                  <label className="text-xs font-semibold text-text block mb-1">
                    Explicit Authorized Scope (comma-separated, optional)
                  </label>
                  <input
                    type="text"
                    placeholder="https://app.target.internal, api.target.internal"
                    value={genScopeInput}
                    onChange={(e) => setGenScopeInput(e.target.value)}
                    className="w-full px-3 py-2 text-xs bg-surface-secondary border border-border rounded text-text placeholder-text-secondary focus:outline-none focus:border-primary font-mono"
                  />
                </div>

                <div>
                  <label className="text-xs font-semibold text-text block mb-1.5">Research Objectives</label>
                  <div className="grid grid-cols-2 gap-2 text-xs">
                    {[
                      { id: 'INITIAL_DISCOVERY', label: 'Initial Discovery' },
                      { id: 'TECH_STACK_FINGERPRINTING', label: 'Tech Stack Fingerprinting' },
                      { id: 'ATTACK_SURFACE_MAPPING', label: 'Attack Surface Mapping' },
                      { id: 'VULNERABILITY_DETECTION', label: 'Vulnerability Detection' },
                      { id: 'PARAMETER_DISCOVERY', label: 'Parameter Discovery' },
                      { id: 'BEHAVIORAL_ANALYSIS', label: 'Behavioral Analysis' }
                    ].map((obj) => (
                      <label key={obj.id} className="flex items-center gap-2 text-text-secondary hover:text-text cursor-pointer">
                        <input
                          type="checkbox"
                          checked={genObjectives.includes(obj.id)}
                          onChange={(e) => {
                            if (e.target.checked) {
                              setGenObjectives([...genObjectives, obj.id]);
                            } else {
                              setGenObjectives(genObjectives.filter((x) => x !== obj.id));
                            }
                          }}
                          className="rounded border-border text-primary focus:ring-0"
                        />
                        <span>{obj.label}</span>
                      </label>
                    ))}
                  </div>
                </div>

                {/* Explicit Authorization Attestation */}
                <div className="p-3 bg-amber-500/10 border border-amber-500/20 rounded-md">
                  <label className="flex items-start gap-2.5 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={genAuthorized}
                      onChange={(e) => setGenAuthorized(e.target.checked)}
                      className="mt-0.5 rounded border-border text-amber-500 focus:ring-0"
                    />
                    <div className="text-xs text-text">
                      <span className="font-semibold text-amber-400">Researcher Authorization Attestation:</span>
                      <p className="text-[11px] text-text-secondary mt-0.5">
                        I certify that the target above is covered by explicit engagement authorization. A cryptographically
                        verified snapshot will be attached to the resulting plan.
                      </p>
                    </div>
                  </label>
                </div>

                {genError && (
                  <div className="p-3 bg-red-500/10 border border-red-500/20 rounded text-xs text-red-400">
                    {genError}
                  </div>
                )}

                <div className="flex justify-end gap-2 pt-2">
                  <button
                    type="submit"
                    disabled={generatingPlan || !genAuthorized}
                    className="flex items-center gap-2 px-4 py-2 bg-primary hover:bg-primary/90 text-white rounded text-xs font-semibold transition disabled:opacity-50"
                  >
                    <Sparkles className="w-3.5 h-3.5" />
                    <span>{generatingPlan ? 'Evaluating Context & Synthesizing...' : 'Synthesize Execution Plan'}</span>
                  </button>
                </div>
              </form>
            </div>

            {/* Generated Plan Result Card */}
            {genSuccessPlan && (
              <div className="bg-surface border border-emerald-500/40 rounded-lg p-5 space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <CheckCircle className="w-5 h-5 text-emerald-400" />
                    <h3 className="text-sm font-bold text-text">Plan Generated Successfully</h3>
                  </div>
                  {getStatusBadge(genSuccessPlan.status)}
                </div>

                <div className="text-xs space-y-1 font-mono text-text-secondary bg-surface-secondary p-3 rounded">
                  <div>Plan ID: <span className="text-text font-bold">{genSuccessPlan.plan_id}</span></div>
                  <div>Target: <span className="text-primary">{genSuccessPlan.target_id}</span></div>
                  <div>Primary Tool: <span className="text-emerald-400 font-bold">{genSuccessPlan.recommended_tools[0] || 'N/A'}</span></div>
                  <div>Profile: <span className="text-text">{genSuccessPlan.recommended_profile || 'web-default'}</span></div>
                </div>

                <div className="flex items-center justify-end gap-2">
                  <button
                    onClick={() => setSelectedPlan(genSuccessPlan)}
                    className="px-3 py-1.5 bg-surface-secondary hover:bg-border text-text rounded text-xs transition"
                  >
                    View Full Explanations
                  </button>
                  <button
                    onClick={() => {
                      setSelectedPlan(genSuccessPlan);
                      setReviewAction('approve');
                      setShowReviewModal(true);
                    }}
                    className="px-3 py-1.5 bg-emerald-600/20 hover:bg-emerald-600/30 text-emerald-400 border border-emerald-500/30 rounded text-xs font-semibold transition"
                  >
                    Proceed to Review & Approve
                  </button>
                </div>
              </div>
            )}
          </div>

          {/* Side Info Panel */}
          <div className="space-y-4">
            <div className="bg-surface border border-border rounded-lg p-4 text-xs space-y-3">
              <h3 className="font-semibold text-text flex items-center gap-1.5">
                <ShieldCheck className="w-4 h-4 text-primary" />
                7-Stage Selection Pipeline
              </h3>
              <ol className="list-decimal list-inside space-y-1.5 text-text-secondary text-[11px]">
                <li><strong className="text-text">Availability:</strong> Tool binary verified on system PATH.</li>
                <li><strong className="text-text">Capability:</strong> Addresses active research objective.</li>
                <li><strong className="text-text">Scope & Auth:</strong> Target verified against engagement whitelist.</li>
                <li><strong className="text-text">Protocol:</strong> Target port & protocol compatibility.</li>
                <li><strong className="text-text">Policy:</strong> Passes active exclusion constraints.</li>
                <li><strong className="text-text">Resource Budget:</strong> Concurrency bounded to system limit.</li>
                <li><strong className="text-text">Duplicate Work:</strong> Verifies evidence freshness window.</li>
              </ol>
            </div>

            <div className="bg-surface border border-border rounded-lg p-4 text-xs space-y-2">
              <h3 className="font-semibold text-text">Transparent Scoring Weights</h3>
              <div className="space-y-1 text-[11px] text-text-secondary font-mono">
                <div className="flex justify-between"><span>Base Capability:</span><span className="text-emerald-400">+3.0</span></div>
                <div className="flex justify-between"><span>Evidence Gap Match:</span><span className="text-emerald-400">+4.0</span></div>
                <div className="flex justify-between"><span>Technology Fit:</span><span className="text-emerald-400">+2.0</span></div>
                <div className="flex justify-between"><span>Preferred Tool:</span><span className="text-emerald-400">+2.0</span></div>
                <div className="flex justify-between"><span>Phase 166 Yield Bonus:</span><span className="text-purple-400">+2.0</span></div>
                <div className="flex justify-between"><span>Excessive Intensity:</span><span className="text-red-400">-5.0</span></div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: EVIDENCE GAPS INSPECTOR */}
      {subTab === 'gaps' && (
        <div className="space-y-4">
          <div className="bg-surface border border-border rounded-lg p-4">
            <h2 className="text-base font-semibold text-text mb-1">Evidence Gap Detection</h2>
            <p className="text-xs text-text-secondary mb-3">
              Analyzes historical HTTP observations, findings, and technology fingerprints to discover research blind spots.
            </p>
            <div className="flex items-center gap-2">
              <input
                type="text"
                placeholder="Target URL or Host"
                value={gapsTarget}
                onChange={(e) => setGapsTarget(e.target.value)}
                className="px-3 py-1.5 text-xs bg-surface-secondary border border-border rounded text-text font-mono w-72 focus:outline-none focus:border-primary"
              />
              <button
                onClick={() => fetchGaps(gapsTarget)}
                disabled={loadingGaps}
                className="flex items-center gap-1.5 px-3 py-1.5 bg-primary hover:bg-primary/90 text-white rounded text-xs font-semibold transition"
              >
                <Search className="w-3.5 h-3.5" />
                <span>{loadingGaps ? 'Detecting Gaps...' : 'Detect Gaps'}</span>
              </button>
            </div>
          </div>

          <div className="bg-surface border border-border rounded-lg overflow-hidden">
            {detectedGaps.length === 0 ? (
              <div className="p-8 text-center text-text-secondary text-xs">
                No active evidence gaps detected for this target or detection not run yet. Click "Detect Gaps" above.
              </div>
            ) : (
              <div className="divide-y divide-border">
                {detectedGaps.map((gap, idx) => (
                  <div key={idx} className="p-4 hover:bg-surface-hover/40 transition">
                    <div className="flex items-start justify-between">
                      <div className="space-y-1">
                        <div className="flex items-center gap-2">
                          <span className="font-semibold text-xs text-text">{gap.description}</span>
                          <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-amber-500/20 text-amber-400">
                            {gap.category}
                          </span>
                        </div>
                        <div className="text-[11px] text-text-secondary font-mono">
                          Target: {gap.target_id} | Priority: {gap.priority} | Required Capability: {gap.required_capability}
                        </div>
                      </div>
                      <span className="px-2 py-0.5 rounded text-[10px] font-mono font-semibold bg-surface-secondary border border-border text-text">
                        {gap.freshness_state || 'FRESH'}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 4: TOOL CAPABILITIES REGISTRY */}
      {subTab === 'capabilities' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between bg-surface border border-border rounded-lg p-4">
            <div>
              <h2 className="text-base font-semibold text-text">Registered Tool Capabilities</h2>
              <p className="text-xs text-text-secondary mt-0.5">
                Dynamic capability registry probing local PATH, tool health, and version information.
              </p>
            </div>
            <button
              onClick={handleRefreshCapabilities}
              disabled={loadingCapabilities}
              className="flex items-center gap-1.5 px-3 py-1.5 bg-surface-secondary hover:bg-surface-hover border border-border rounded text-xs text-text transition"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              <span>Probe Tools</span>
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {capabilities.map((tool) => (
              <div
                key={tool.tool_name}
                className={`bg-surface border rounded-lg p-4 space-y-3 ${
                  tool.is_installed ? 'border-border' : 'border-border/40 opacity-75'
                }`}
              >
                <div className="flex items-start justify-between">
                  <div>
                    <h3 className="font-bold text-sm text-text capitalize">{tool.tool_name}</h3>
                    <div className="text-[11px] text-text-secondary mt-0.5 font-mono">
                      v{tool.version || 'unknown'}
                    </div>
                  </div>
                  {getHealthBadge(tool.health_status)}
                </div>

                <div className="text-xs text-text-secondary font-mono bg-surface-secondary p-2 rounded truncate text-[11px]">
                  Path: {tool.binary_path || 'Not detected on PATH'}
                </div>

                <div>
                  <div className="text-[10px] text-text-secondary uppercase font-semibold mb-1">Supported Capabilities</div>
                  <div className="flex flex-wrap gap-1">
                    {(tool.supported_categories || []).map((cat, i) => (
                      <span
                        key={i}
                        className="px-1.5 py-0.5 bg-surface-secondary border border-border rounded text-[10px] text-text"
                      >
                        {cat}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="flex items-center justify-between text-[11px] pt-1 border-t border-border/50 text-text-secondary">
                  <span>Intensity: {tool.network_intensity || 'NORMAL'}</span>
                  <span>Safety: {tool.supports_safe_mode ? 'Safe Mode' : 'Standard'}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* PLAN DETAILS MODAL */}
      {selectedPlan && !showReviewModal && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-surface border border-border rounded-xl max-w-2xl w-full max-h-[85vh] overflow-hidden flex flex-col shadow-2xl">
            {/* Modal Header */}
            <div className="p-4 border-b border-border flex items-center justify-between bg-surface-secondary/50">
              <div className="flex items-center gap-2">
                <FileText className="w-4 h-4 text-primary" />
                <h3 className="text-sm font-bold text-text">Plan Details: {selectedPlan.plan_id.substring(0, 18)}...</h3>
              </div>
              <button
                onClick={() => setSelectedPlan(null)}
                className="text-text-secondary hover:text-text p-1"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Modal Body */}
            <div className="p-5 overflow-y-auto space-y-4 text-xs">
              <div className="grid grid-cols-2 gap-3 bg-surface-secondary p-3 rounded font-mono text-[11px]">
                <div>Status: {getStatusBadge(selectedPlan.status)}</div>
                <div>Target: <span className="text-text font-bold">{selectedPlan.target_id}</span></div>
                <div>Primary Tool: <span className="text-primary font-bold">{selectedPlan.recommended_tools?.[0]}</span></div>
                <div>Profile: <span className="text-text">{selectedPlan.recommended_profile}</span></div>
                <div>Network Intensity: <span>{selectedPlan.resource_estimate?.network_intensity}</span></div>
                <div>Estimated Duration: <span>{selectedPlan.resource_estimate?.estimated_duration_seconds}s</span></div>
              </div>

              {/* Selection Reasons */}
              <div>
                <h4 className="font-semibold text-text text-xs mb-2">Transparent Selection Rationale</h4>
                <div className="space-y-1.5">
                  {(selectedPlan.selection_reasons || []).map((reason, i) => (
                    <div
                      key={i}
                      className="p-2.5 bg-surface-secondary border border-border rounded flex items-start justify-between"
                    >
                      <div className="space-y-0.5">
                        <div className="font-semibold text-text">{reason.description}</div>
                        <div className="text-[10px] text-text-secondary font-mono">
                          Type: {reason.reason_type} | Tool: {reason.tool_name}
                        </div>
                      </div>
                      <span
                        className={`font-mono text-xs font-bold ${
                          reason.weight >= 0 ? 'text-emerald-400' : 'text-red-400'
                        }`}
                      >
                        {reason.weight >= 0 ? `+${reason.weight.toFixed(1)}` : reason.weight.toFixed(1)}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Scope & Authorization Snapshot */}
              <div>
                <h4 className="font-semibold text-text text-xs mb-2">Authorization Snapshot (Cryptographic Proof)</h4>
                <div className="bg-surface-secondary p-3 rounded font-mono text-[11px] space-y-1 border border-border">
                  <div>Snapshot ID: {selectedPlan.authorization_snapshot?.snapshot_id || 'N/A'}</div>
                  <div>Approved By: {selectedPlan.authorization_snapshot?.approved_by || 'researcher'}</div>
                  <div>
                    Scope Whitelist: {JSON.stringify(selectedPlan.authorization_snapshot?.scope_whitelist || [])}
                  </div>
                  <div>
                    Allowed Ports: {JSON.stringify(selectedPlan.authorization_snapshot?.allowed_ports || [])}
                  </div>
                </div>
              </div>

              {/* Preconditions */}
              <div>
                <h4 className="font-semibold text-text text-xs mb-1.5">Preconditions</h4>
                <ul className="list-disc list-inside text-text-secondary text-[11px] space-y-1">
                  {(selectedPlan.preconditions || []).map((p, i) => (
                    <li key={i}>{p}</li>
                  ))}
                </ul>
              </div>
            </div>

            {/* Modal Footer */}
            <div className="p-4 border-t border-border flex items-center justify-between bg-surface-secondary/30">
              <button
                onClick={() => setSelectedPlan(null)}
                className="px-3 py-1.5 bg-surface-secondary hover:bg-border text-text rounded text-xs transition"
              >
                Close
              </button>
              <div className="flex items-center gap-2">
                {selectedPlan.status === 'RECOMMENDED' && (
                  <button
                    onClick={() => {
                      setReviewAction('approve');
                      setShowReviewModal(true);
                    }}
                    className="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-500 text-white rounded text-xs font-semibold transition"
                  >
                    Review & Approve
                  </button>
                )}
                {selectedPlan.status === 'APPROVED' && (
                  <button
                    onClick={() => handleExecutePlan(selectedPlan.plan_id)}
                    disabled={executingPlanId === selectedPlan.plan_id}
                    className="flex items-center gap-1.5 px-3 py-1.5 bg-purple-600 hover:bg-purple-500 text-white rounded text-xs font-semibold transition disabled:opacity-50"
                  >
                    <Play className="w-3.5 h-3.5" />
                    <span>{executingPlanId === selectedPlan.plan_id ? 'Dispatching...' : 'Dispatch Execution'}</span>
                  </button>
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* PLAN REVIEW & APPROVAL MODAL */}
      {showReviewModal && selectedPlan && (
        <div className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-surface border border-border rounded-xl max-w-lg w-full p-5 shadow-2xl space-y-4">
            <div className="flex items-center justify-between border-b border-border pb-3">
              <div className="flex items-center gap-2">
                <ShieldCheck className="w-5 h-5 text-emerald-400" />
                <h3 className="text-sm font-bold text-text">Researcher Plan Review</h3>
              </div>
              <button onClick={() => setShowReviewModal(false)} className="text-text-secondary hover:text-text">
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div className="p-3 bg-surface-secondary rounded space-y-1 font-mono text-[11px]">
                <div>Target: <span className="text-primary font-bold">{selectedPlan.target_id}</span></div>
                <div>Tool: <span className="text-emerald-400 font-bold">{selectedPlan.recommended_tools?.[0]}</span></div>
                <div>Profile: {selectedPlan.recommended_profile}</div>
              </div>

              <div>
                <label className="text-xs font-semibold text-text block mb-1">Reviewer Identity *</label>
                <input
                  type="text"
                  value={reviewerName}
                  onChange={(e) => setReviewerName(e.target.value)}
                  className="w-full px-3 py-1.5 text-xs bg-surface-secondary border border-border rounded text-text font-mono focus:outline-none focus:border-primary"
                  required
                />
              </div>

              <div>
                <label className="text-xs font-semibold text-text block mb-1">Review Notes / Audit Rationale</label>
                <textarea
                  rows={2}
                  placeholder="e.g. Scope confirmed, low-rate non-destructive verification approved."
                  value={reviewNotes}
                  onChange={(e) => setReviewNotes(e.target.value)}
                  className="w-full px-3 py-1.5 text-xs bg-surface-secondary border border-border rounded text-text focus:outline-none focus:border-primary"
                />
              </div>

              {reviewAction === 'approve' && (
                <div className="p-3 bg-purple-500/10 border border-purple-500/20 rounded">
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={autoExecuteUponApproval}
                      onChange={(e) => setAutoExecuteUponApproval(e.target.checked)}
                      className="rounded border-border text-purple-500 focus:ring-0"
                    />
                    <span className="text-xs text-text font-medium">
                      Auto-dispatch Phase 165 orchestration immediately upon approval
                    </span>
                  </label>
                </div>
              )}
            </div>

            <div className="flex items-center justify-between pt-3 border-t border-border">
              <button
                type="button"
                onClick={() => {
                  setReviewAction('reject');
                  handleReviewSubmit();
                }}
                disabled={submittingReview}
                className="px-3 py-1.5 bg-red-600/20 hover:bg-red-600/30 text-red-400 border border-red-500/30 rounded text-xs font-semibold transition"
              >
                Reject Plan
              </button>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setShowReviewModal(false)}
                  className="px-3 py-1.5 bg-surface-secondary hover:bg-border text-text rounded text-xs transition"
                >
                  Cancel
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setReviewAction('approve');
                    handleReviewSubmit();
                  }}
                  disabled={submittingReview}
                  className="px-4 py-1.5 bg-emerald-600 hover:bg-emerald-500 text-white rounded text-xs font-semibold transition"
                >
                  {submittingReview ? 'Submitting...' : 'Approve Plan'}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
