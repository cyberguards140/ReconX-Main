import React, { useState, useEffect } from 'react';
import {
  Compass,
  Shield,
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  FileText,
  Search,
  Filter,
  CheckCircle,
  XCircle,
  Play,
  Download,
  Activity,
  RefreshCw,
  Layers,
  ArrowRight,
  GitBranch,
  GitPullRequest,
  Check,
  Zap,
  Lock,
  Eye,
  Sliders,
  Database
} from 'lucide-react';

const SECURITY_DOMAINS = [
  'INJECTION',
  'AUTHENTICATION',
  'AUTHORIZATION',
  'API_SECURITY',
  'TRANSPORT_SECURITY',
  'SUPPLY_CHAIN',
  'SECRETS',
  'ARCHITECTURE',
  'REGRESSION'
];

export default function AssessmentOrchestrationCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview');
  const [metrics, setMetrics] = useState(null);
  const [campaigns, setCampaigns] = useState([]);
  const [selectedCampaign, setSelectedCampaign] = useState(null);
  const [tasks, setTasks] = useState([]);
  const [coverage, setCoverage] = useState(null);
  const [gaps, setGaps] = useState([]);
  const [evidence, setEvidence] = useState([]);
  const [capabilities, setCapabilities] = useState([]);
  const [reportMarkdown, setReportMarkdown] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [labResults, setLabResults] = useState(null);
  const [runningLab, setRunningLab] = useState(false);

  // New campaign modal state
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newCampName, setNewCampName] = useState('Security Assessment Campaign');
  const [newCampScope, setNewCampScope] = useState('http://127.0.0.1:8000/api');
  const [newCampBudget, setNewCampBudget] = useState(50);

  // Filter state
  const [searchQuery, setSearchQuery] = useState('');
  const [domainFilter, setDomainFilter] = useState('');

  useEffect(() => {
    fetchInitialData();
  }, [activeProject]);

  const fetchInitialData = async () => {
    setLoading(true);
    setError(null);
    try {
      // 1. Metrics
      const metricsRes = await fetch('/api/v1/assessment-orchestration/metrics');
      if (metricsRes.ok) {
        const m = await metricsRes.json();
        setMetrics(m);
      }

      // 2. Capabilities
      const capRes = await fetch('/api/v1/assessment-orchestration/capabilities');
      if (capRes.ok) {
        const caps = await capRes.json();
        setCapabilities(caps);
      }

      // 3. Campaigns
      const campRes = await fetch('/api/v1/assessment-orchestration/campaigns');
      if (campRes.ok) {
        const camps = await campRes.json();
        setCampaigns(camps);
        if (camps.length > 0) {
          selectCampaign(camps[0]);
        }
      }
    } catch (err) {
      console.error('Failed to load assessment orchestration data:', err);
      setError(err.message || 'Error loading orchestration data');
    } finally {
      setLoading(false);
    }
  };

  const selectCampaign = async (campaign) => {
    setSelectedCampaign(campaign);
    if (!campaign) return;
    try {
      // Fetch tasks
      const tasksRes = await fetch(`/api/v1/assessment-orchestration/campaigns/${campaign.campaign_id}/tasks`);
      if (tasksRes.ok) {
        const t = await tasksRes.json();
        setTasks(t);
      }

      // Fetch coverage
      const covRes = await fetch(`/api/v1/assessment-orchestration/campaigns/${campaign.campaign_id}/coverage`);
      if (covRes.ok) {
        const c = await covRes.json();
        setCoverage(c);
      } else {
        setCoverage(null);
      }

      // Fetch gaps
      const gapsRes = await fetch(`/api/v1/assessment-orchestration/campaigns/${campaign.campaign_id}/gaps`);
      if (gapsRes.ok) {
        const g = await gapsRes.json();
        setGaps(g);
      }

      // Fetch evidence
      const evRes = await fetch(`/api/v1/assessment-orchestration/campaigns/${campaign.campaign_id}/evidence`);
      if (evRes.ok) {
        const e = await evRes.json();
        setEvidence(e);
      }
    } catch (err) {
      console.warn('Error fetching campaign details:', err);
    }
  };

  const handleCreateCampaign = async (e) => {
    e.preventDefault();
    try {
      const res = await fetch('/api/v1/assessment-orchestration/campaigns', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: newCampName,
          target_scope: newCampScope,
          included_assets: [newCampScope],
          max_requests_budget: parseInt(newCampBudget, 10),
        }),
      });
      if (res.ok) {
        const camp = await res.json();
        setShowCreateModal(false);
        // Automatically plan the new campaign
        await fetch(`/api/v1/assessment-orchestration/campaigns/${camp.campaign_id}/plan`, { method: 'POST' });
        await fetchInitialData();
      }
    } catch (err) {
      setError('Failed to create campaign');
    }
  };

  const handlePlanCampaign = async (campaignId) => {
    try {
      setLoading(true);
      const res = await fetch(`/api/v1/assessment-orchestration/campaigns/${campaignId}/plan`, { method: 'POST' });
      if (res.ok) {
        await fetchInitialData();
      }
    } catch (err) {
      setError('Planning failed');
    } finally {
      setLoading(false);
    }
  };

  const handleExecuteCampaign = async (campaignId) => {
    try {
      setLoading(true);
      const res = await fetch(`/api/v1/assessment-orchestration/campaigns/${campaignId}/execute`, { method: 'POST' });
      if (res.ok) {
        await fetchInitialData();
      }
    } catch (err) {
      setError('Execution failed');
    } finally {
      setLoading(false);
    }
  };

  const runLabScenarios = async () => {
    setRunningLab(true);
    try {
      const res = await fetch('/api/v1/assessment-orchestration/lab/run', { method: 'POST' });
      if (res.ok) {
        const data = await res.json();
        setLabResults(data);
        await fetchInitialData();
      }
    } catch (err) {
      setError('Failed to run orchestration lab');
    } finally {
      setRunningLab(false);
    }
  };

  const loadReport = async (campaignId) => {
    try {
      setLoading(true);
      const res = await fetch(`/api/v1/assessment-orchestration/report/${campaignId}`);
      if (res.ok) {
        const md = await res.text();
        setReportMarkdown(md);
        setActiveTab('report');
      }
    } catch (err) {
      setError('Failed to load markdown report');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 overflow-hidden font-sans">
      {/* Header bar */}
      <header className="flex items-center justify-between px-6 py-4 border-b border-slate-800 bg-slate-900/50 backdrop-blur-sm">
        <div className="flex items-center space-x-3">
          <div className="p-2 rounded-lg bg-emerald-500/10 border border-emerald-500/20 text-emerald-400">
            <Compass className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-tight text-white flex items-center gap-2">
              Security Assessment Orchestration & Evidence Intelligence
              <span className="text-xs px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">
                Phase 279
              </span>
            </h1>
            <p className="text-xs text-slate-400">
              Deterministic DAG Planning, Multi-Dimensional Coverage & Zero-Secrets Evidence Completeness
            </p>
          </div>
        </div>

        <div className="flex items-center space-x-3">
          <button
            onClick={() => setShowCreateModal(true)}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-md text-xs font-semibold bg-emerald-600 hover:bg-emerald-500 text-white shadow-sm transition"
          >
            <Zap className="w-3.5 h-3.5" />
            <span>New Campaign</span>
          </button>

          <button
            onClick={runLabScenarios}
            disabled={runningLab}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-md text-xs font-semibold bg-blue-600 hover:bg-blue-500 text-white shadow-sm transition disabled:opacity-50"
          >
            <Play className="w-3.5 h-3.5" />
            <span>{runningLab ? 'Running Lab...' : 'Run Lab (10/10)'}</span>
          </button>

          <button
            onClick={fetchInitialData}
            disabled={loading}
            className="p-1.5 rounded-md text-slate-400 hover:text-white hover:bg-slate-800 transition"
            title="Refresh"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </header>

      {/* Tabs navigation */}
      <div className="flex border-b border-slate-800 bg-slate-900/30 px-6 space-x-1">
        {[
          { id: 'overview', label: 'Posture Overview', icon: Activity },
          { id: 'campaigns', label: 'Campaigns & Scope', icon: Layers },
          { id: 'tasks', label: 'DAG Task Graph', icon: GitBranch },
          { id: 'coverage', label: 'Coverage Matrix', icon: ShieldCheck },
          { id: 'gaps', label: 'Coverage Gaps', icon: AlertTriangle },
          { id: 'evidence', label: 'Evidence Completeness', icon: Lock },
          { id: 'report', label: '17-Section Audit Report', icon: FileText },
          { id: 'lab', label: 'Synthetic Lab', icon: Zap },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center space-x-2 py-3 px-4 text-xs font-medium border-b-2 transition ${
                isActive
                  ? 'border-emerald-500 text-emerald-400 bg-slate-800/40'
                  : 'border-transparent text-slate-400 hover:text-slate-200 hover:border-slate-700'
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* Main Content Area */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        {error && (
          <div className="p-4 rounded-lg bg-red-950/40 border border-red-800/60 text-red-300 text-xs flex items-center justify-between">
            <span>{error}</span>
            <button onClick={() => setError(null)} className="text-red-400 hover:text-red-200">
              <XCircle className="w-4 h-4" />
            </button>
          </div>
        )}

        {/* Tab 1: Overview */}
        {activeTab === 'overview' && (
          <div className="space-y-6">
            {/* KPI Cards */}
            <div className="grid grid-cols-5 gap-4">
              <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 flex flex-col">
                <span className="text-xs text-slate-400">Total Campaigns</span>
                <span className="text-2xl font-bold text-white mt-1">
                  {metrics ? metrics.total_campaigns : 0}
                </span>
                <span className="text-xs text-emerald-400 mt-2">
                  {metrics ? metrics.active_campaigns : 0} Active
                </span>
              </div>

              <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 flex flex-col">
                <span className="text-xs text-slate-400">Executed Tasks</span>
                <span className="text-2xl font-bold text-blue-400 mt-1">
                  {metrics ? metrics.executed_tasks : 0}
                </span>
                <span className="text-xs text-slate-500 mt-2">
                  {metrics ? metrics.total_planned_tasks : 0} Planned
                </span>
              </div>

              <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 flex flex-col">
                <span className="text-xs text-slate-400">Average Coverage</span>
                <span className="text-2xl font-bold text-emerald-400 mt-1">
                  {metrics ? `${metrics.average_coverage_pct.toFixed(1)}%` : '0.0%'}
                </span>
                <span className="text-xs text-slate-500 mt-2">Explicit Denominator</span>
              </div>

              <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 flex flex-col">
                <span className="text-xs text-slate-400">Identified Gaps</span>
                <span className="text-2xl font-bold text-amber-400 mt-1">
                  {metrics ? metrics.total_gaps_identified : 0}
                </span>
                <span className="text-xs text-amber-500 mt-2">
                  {metrics ? metrics.actionable_gaps : 0} Actionable
                </span>
              </div>

              <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 flex flex-col">
                <span className="text-xs text-slate-400">Safety & Disclosure</span>
                <span className="text-xl font-bold text-emerald-400 mt-1 flex items-center gap-1.5">
                  <ShieldCheck className="w-5 h-5 text-emerald-400" />
                  HZN-279-SAFE
                </span>
                <span className="text-xs text-slate-500 mt-2">Zero-Secrets Confirmed</span>
              </div>
            </div>

            {/* Subsystem Readiness & Capabilities Table */}
            <div className="rounded-lg border border-slate-800 bg-slate-900/40 p-5 space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                  <Sliders className="w-4 h-4 text-emerald-400" />
                  Capability Registry & Integrated Subsystems
                </h3>
                <span className="text-xs text-slate-400">
                  {capabilities.filter((c) => c.is_available).length} of {capabilities.length} Ready
                </span>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs border-collapse">
                  <thead>
                    <tr className="border-b border-slate-800 text-slate-400">
                      <th className="py-2.5 px-3">Capability ID</th>
                      <th className="py-2.5 px-3">Subsystem Name</th>
                      <th className="py-2.5 px-3">Security Domain</th>
                      <th className="py-2.5 px-3">Availability</th>
                      <th className="py-2.5 px-3">Safety Constraints</th>
                      <th className="py-2.5 px-3 text-right">Cost</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60">
                    {capabilities.map((cap) => (
                      <tr key={cap.capability_id} className="hover:bg-slate-800/30">
                        <td className="py-2.5 px-3 font-mono text-emerald-400">{cap.capability_id}</td>
                        <td className="py-2.5 px-3 text-white font-medium">{cap.name}</td>
                        <td className="py-2.5 px-3 text-slate-300 font-mono">{cap.domain}</td>
                        <td className="py-2.5 px-3">
                          {cap.is_available ? (
                            <span className="px-2 py-0.5 rounded text-[10px] bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">
                              AVAILABLE
                            </span>
                          ) : (
                            <span className="px-2 py-0.5 rounded text-[10px] bg-rose-500/20 text-rose-300 border border-rose-500/30">
                              OFFLINE
                            </span>
                          )}
                        </td>
                        <td className="py-2.5 px-3 text-slate-400">{cap.safety_constraints?.join(', ')}</td>
                        <td className="py-2.5 px-3 text-right font-mono text-slate-300">{cap.estimated_budget_cost} req</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* Tab 2: Campaigns */}
        {activeTab === 'campaigns' && (
          <div className="space-y-6">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-white">Configured Assessment Campaigns</h3>
              <button
                onClick={() => setShowCreateModal(true)}
                className="px-3 py-1.5 rounded-md text-xs font-semibold bg-emerald-600 hover:bg-emerald-500 text-white transition"
              >
                + Create Campaign
              </button>
            </div>

            <div className="rounded-lg border border-slate-800 bg-slate-900/40 overflow-hidden">
              <table className="w-full text-left text-xs border-collapse">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400 bg-slate-900/60">
                    <th className="py-3 px-4">Campaign ID</th>
                    <th className="py-3 px-4">Name</th>
                    <th className="py-3 px-4">Target Scope</th>
                    <th className="py-3 px-4">State</th>
                    <th className="py-3 px-4">Budget Consumed</th>
                    <th className="py-3 px-4 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {campaigns.map((c) => {
                    const isSelected = selectedCampaign?.campaign_id === c.campaign_id;
                    return (
                      <tr
                        key={c.campaign_id}
                        className={`hover:bg-slate-800/40 cursor-pointer ${isSelected ? 'bg-slate-800/50' : ''}`}
                        onClick={() => selectCampaign(c)}
                      >
                        <td className="py-3 px-4 font-mono text-emerald-400 font-medium">{c.campaign_id}</td>
                        <td className="py-3 px-4 text-white font-medium">{c.name}</td>
                        <td className="py-3 px-4 text-slate-300 font-mono">{c.target_scope}</td>
                        <td className="py-3 px-4">
                          <span className={`px-2 py-0.5 rounded text-[10px] font-semibold ${
                            c.lifecycle_state === 'COMPLETED'
                              ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30'
                              : c.lifecycle_state === 'RUNNING'
                              ? 'bg-blue-500/20 text-blue-300 border border-blue-500/30'
                              : 'bg-amber-500/20 text-amber-300 border border-amber-500/30'
                          }`}>
                            {c.lifecycle_state}
                          </span>
                        </td>
                        <td className="py-3 px-4 font-mono text-slate-300">
                          {c.consumed_requests} / {c.max_requests_budget} reqs ({c.consumed_seconds?.toFixed(1)}s)
                        </td>
                        <td className="py-3 px-4 text-right space-x-2">
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              handlePlanCampaign(c.campaign_id);
                            }}
                            className="px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-200 text-[11px]"
                          >
                            Plan
                          </button>
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              handleExecuteCampaign(c.campaign_id);
                            }}
                            className="px-2 py-1 rounded bg-emerald-700 hover:bg-emerald-600 text-white text-[11px]"
                          >
                            Execute
                          </button>
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              loadReport(c.campaign_id);
                            }}
                            className="px-2 py-1 rounded bg-blue-800 hover:bg-blue-700 text-white text-[11px]"
                          >
                            Report
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Tab 3: Tasks DAG */}
        {activeTab === 'tasks' && (
          <div className="space-y-6">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-sm font-semibold text-white">
                  Planned & Executed Tasks for {selectedCampaign ? selectedCampaign.name : 'Selected Campaign'}
                </h3>
                <span className="text-xs text-slate-400">
                  {tasks.length} total tasks with deterministic topological sequencing
                </span>
              </div>
            </div>

            <div className="rounded-lg border border-slate-800 bg-slate-900/40 overflow-hidden">
              <table className="w-full text-left text-xs border-collapse">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400 bg-slate-900/60">
                    <th className="py-2.5 px-3">Task ID</th>
                    <th className="py-2.5 px-3">Objective ID</th>
                    <th className="py-2.5 px-3">Target Asset</th>
                    <th className="py-2.5 px-3">Capability</th>
                    <th className="py-2.5 px-3">Prerequisites</th>
                    <th className="py-2.5 px-3">State</th>
                    <th className="py-2.5 px-3 text-right">Duration</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {tasks.map((t) => (
                    <tr key={t.task_id} className="hover:bg-slate-800/30">
                      <td className="py-2.5 px-3 font-mono text-emerald-400">{t.task_id}</td>
                      <td className="py-2.5 px-3 text-slate-200 font-mono">{t.objective_id}</td>
                      <td className="py-2.5 px-3 text-slate-300 font-mono truncate max-w-[200px]">{t.asset_ref}</td>
                      <td className="py-2.5 px-3 text-slate-400 font-mono">{t.capability_id}</td>
                      <td className="py-2.5 px-3 text-slate-400 font-mono">
                        {t.prerequisite_task_ids?.length > 0 ? t.prerequisite_task_ids.join(', ') : 'None (Root)'}
                      </td>
                      <td className="py-2.5 px-3">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-semibold ${
                          t.state === 'SUCCEEDED'
                            ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30'
                            : t.state === 'BLOCKED'
                            ? 'bg-rose-500/20 text-rose-300 border border-rose-500/30'
                            : t.state === 'SKIPPED'
                            ? 'bg-amber-500/20 text-amber-300 border border-amber-500/30'
                            : 'bg-slate-800 text-slate-300'
                        }`}>
                          {t.state}
                        </span>
                      </td>
                      <td className="py-2.5 px-3 text-right font-mono text-slate-400">{t.duration_seconds}s</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Tab 4: Coverage Matrix */}
        {activeTab === 'coverage' && (
          <div className="space-y-6">
            <h3 className="text-sm font-semibold text-white">Multi-Dimensional Coverage Matrix</h3>
            {coverage ? (
              <div className="space-y-6">
                {/* Overall Dimension */}
                <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 flex items-center justify-between">
                  <div>
                    <span className="text-xs text-slate-400 uppercase font-bold tracking-wider">Overall Campaign Coverage</span>
                    <div className="text-3xl font-bold text-emerald-400 mt-1">
                      {coverage.overall.coverage_pct.toFixed(1)}%
                    </div>
                  </div>
                  <div className="text-right text-xs space-y-1 text-slate-300">
                    <div>Total Applicable: <span className="font-mono font-bold text-white">{coverage.overall.total_applicable}</span></div>
                    <div>Executed Tasks: <span className="font-mono font-bold text-emerald-400">{coverage.overall.executed}</span></div>
                    <div>With Valid Evidence: <span className="font-mono font-bold text-blue-400">{coverage.overall.with_evidence}</span></div>
                    <div>Blocked or Skipped: <span className="font-mono font-bold text-amber-400">{coverage.overall.blocked_or_skipped}</span></div>
                  </div>
                </div>

                {/* By Domain */}
                <div className="rounded-lg border border-slate-800 bg-slate-900/40 p-5 space-y-3">
                  <h4 className="text-xs font-bold text-slate-300 uppercase tracking-wider">Coverage by Security Domain</h4>
                  <table className="w-full text-left text-xs border-collapse">
                    <thead>
                      <tr className="border-b border-slate-800 text-slate-400">
                        <th className="py-2 px-3">Security Domain</th>
                        <th className="py-2 px-3">Applicable</th>
                        <th className="py-2 px-3">Executed</th>
                        <th className="py-2 px-3">With Evidence</th>
                        <th className="py-2 px-3 text-right">Coverage %</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/60">
                      {Object.entries(coverage.by_domain || {}).map(([dom, dim]) => (
                        <tr key={dom} className="hover:bg-slate-800/30">
                          <td className="py-2.5 px-3 font-mono text-emerald-400">{dom}</td>
                          <td className="py-2.5 px-3 text-slate-300">{dim.total_applicable}</td>
                          <td className="py-2.5 px-3 text-slate-300">{dim.executed}</td>
                          <td className="py-2.5 px-3 text-slate-300">{dim.with_evidence}</td>
                          <td className="py-2.5 px-3 text-right font-mono font-bold text-emerald-400">
                            {dim.coverage_pct.toFixed(1)}%
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            ) : (
              <div className="p-8 text-center text-slate-400 border border-dashed border-slate-800 rounded-lg">
                No coverage evaluation available. Select a planned campaign to inspect coverage.
              </div>
            )}
          </div>
        )}

        {/* Tab 5: Gaps */}
        {activeTab === 'gaps' && (
          <div className="space-y-6">
            <h3 className="text-sm font-semibold text-white">
              Actionable Coverage & Evidence Gaps ({gaps.length} Identified)
            </h3>
            <div className="rounded-lg border border-slate-800 bg-slate-900/40 overflow-hidden">
              <table className="w-full text-left text-xs border-collapse">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400 bg-slate-900/60">
                    <th className="py-2.5 px-3">Gap ID</th>
                    <th className="py-2.5 px-3">Category</th>
                    <th className="py-2.5 px-3">Affected Asset</th>
                    <th className="py-2.5 px-3">Objective</th>
                    <th className="py-2.5 px-3">Priority Score</th>
                    <th className="py-2.5 px-3">Suggested Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {gaps.map((g) => (
                    <tr key={g.gap_id} className="hover:bg-slate-800/30">
                      <td className="py-2.5 px-3 font-mono text-amber-400">{g.gap_id}</td>
                      <td className="py-2.5 px-3 text-slate-200">{g.category}</td>
                      <td className="py-2.5 px-3 font-mono text-slate-300 truncate max-w-[200px]">{g.affected_asset}</td>
                      <td className="py-2.5 px-3 font-mono text-slate-400">{g.objective_id}</td>
                      <td className="py-2.5 px-3 font-mono font-bold text-rose-400">{g.priority_score.toFixed(2)}</td>
                      <td className="py-2.5 px-3 text-slate-300 max-w-[300px]">{g.suggested_action}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Tab 6: Evidence Completeness */}
        {activeTab === 'evidence' && (
          <div className="space-y-6">
            <h3 className="text-sm font-semibold text-white">Audited Evidence Links & Zero-Secrets Provenance</h3>
            <div className="rounded-lg border border-slate-800 bg-slate-900/40 overflow-hidden">
              <table className="w-full text-left text-xs border-collapse">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400 bg-slate-900/60">
                    <th className="py-2.5 px-3">Link ID</th>
                    <th className="py-2.5 px-3">Task ID</th>
                    <th className="py-2.5 px-3">Provenance</th>
                    <th className="py-2.5 px-3">Quality State</th>
                    <th className="py-2.5 px-3">Summary</th>
                    <th className="py-2.5 px-3">Integrity SHA-256</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {evidence.map((e) => (
                    <tr key={e.link_id} className="hover:bg-slate-800/30">
                      <td className="py-2.5 px-3 font-mono text-emerald-400">{e.link_id}</td>
                      <td className="py-2.5 px-3 font-mono text-slate-300">{e.task_id}</td>
                      <td className="py-2.5 px-3 text-slate-400">{e.provenance_type}</td>
                      <td className="py-2.5 px-3">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-semibold ${
                          e.quality_state === 'COMPLETE'
                            ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30'
                            : 'bg-amber-500/20 text-amber-300 border border-amber-500/30'
                        }`}>
                          {e.quality_state}
                        </span>
                      </td>
                      <td className="py-2.5 px-3 text-slate-200">{e.summary}</td>
                      <td className="py-2.5 px-3 font-mono text-slate-400 truncate max-w-[150px]">{e.integrity_hash}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Tab 7: Report */}
        {activeTab === 'report' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-white">17-Section Markdown Audit Report</h3>
              {reportMarkdown && (
                <button
                  onClick={() => navigator.clipboard.writeText(reportMarkdown)}
                  className="px-3 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs flex items-center gap-1.5"
                >
                  <Download className="w-3.5 h-3.5" />
                  Copy Markdown
                </button>
              )}
            </div>
            <div className="p-5 rounded-lg border border-slate-800 bg-slate-900/60 font-mono text-xs text-slate-300 whitespace-pre-wrap leading-relaxed max-h-[600px] overflow-y-auto">
              {reportMarkdown || 'No report generated yet. Select a campaign and click "Report" to generate.'}
            </div>
          </div>
        )}

        {/* Tab 8: Lab */}
        {activeTab === 'lab' && (
          <div className="space-y-6">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-sm font-semibold text-white">Synthetic Verification Lab</h3>
                <span className="text-xs text-slate-400">10 Deterministic Scenarios Testing Phase 279 Integrity</span>
              </div>
              <button
                onClick={runLabScenarios}
                disabled={runningLab}
                className="px-3 py-1.5 rounded-md text-xs font-semibold bg-blue-600 hover:bg-blue-500 text-white transition disabled:opacity-50 flex items-center gap-1.5"
              >
                <Play className="w-3.5 h-3.5" />
                <span>{runningLab ? 'Executing Scenarios...' : 'Run Lab Scenarios'}</span>
              </button>
            </div>

            {labResults && (
              <div className="space-y-4">
                <div className={`p-4 rounded-lg border flex items-center justify-between ${
                  labResults.all_passed ? 'bg-emerald-950/30 border-emerald-800/50' : 'bg-red-950/30 border-red-800/50'
                }`}>
                  <span className="text-sm font-bold text-white">
                    {labResults.passed_count} of {labResults.total_scenarios} Scenarios Passed
                  </span>
                  <span className={`px-2.5 py-1 rounded text-xs font-bold ${
                    labResults.all_passed ? 'bg-emerald-500 text-slate-950' : 'bg-red-500 text-white'
                  }`}>
                    {labResults.all_passed ? '100% SUCCESS' : 'FAILURES DETECTED'}
                  </span>
                </div>

                <div className="rounded-lg border border-slate-800 bg-slate-900/40 divide-y divide-slate-800/60">
                  {labResults.scenarios.map((sc, i) => (
                    <div key={i} className="p-3.5 flex items-center justify-between text-xs">
                      <div className="space-y-0.5">
                        <span className="font-semibold text-slate-200">{sc.scenario}</span>
                        <div className="text-slate-400">{sc.details || sc.error}</div>
                      </div>
                      <div className="flex items-center space-x-3">
                        <span className="font-mono text-slate-500">{sc.duration_s?.toFixed(4)}s</span>
                        <span className={`px-2 py-0.5 rounded font-bold text-[10px] ${
                          sc.passed ? 'bg-emerald-500/20 text-emerald-300' : 'bg-rose-500/20 text-rose-300'
                        }`}>
                          {sc.passed ? 'PASS' : 'FAIL'}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Modal: Create Campaign */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-lg max-w-md w-full p-6 space-y-4 shadow-xl">
            <h3 className="text-sm font-bold text-white">Create Security Assessment Campaign</h3>
            <form onSubmit={handleCreateCampaign} className="space-y-4 text-xs">
              <div>
                <label className="block text-slate-400 mb-1">Campaign Name</label>
                <input
                  type="text"
                  value={newCampName}
                  onChange={(e) => setNewCampName(e.target.value)}
                  className="w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded text-slate-200 focus:outline-hidden focus:border-emerald-500"
                  required
                />
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Target Scope Boundary (Root URL)</label>
                <input
                  type="text"
                  value={newCampScope}
                  onChange={(e) => setNewCampScope(e.target.value)}
                  className="w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded text-slate-200 focus:outline-hidden focus:border-emerald-500"
                  required
                />
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Max Requests Budget</label>
                <input
                  type="number"
                  value={newCampBudget}
                  onChange={(e) => setNewCampBudget(e.target.value)}
                  className="w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded text-slate-200 focus:outline-hidden focus:border-emerald-500"
                  min="1"
                  required
                />
              </div>
              <div className="flex justify-end space-x-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  className="px-3 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-300"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-3 py-1.5 rounded bg-emerald-600 hover:bg-emerald-500 text-white font-semibold"
                >
                  Create & Plan
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
