import React, { useState, useEffect } from 'react';
import {
  Target,
  Plus,
  Play,
  Pause,
  CheckSquare,
  Flame,
  ListTodo,
  StickyNote,
  Clock,
  ArrowRight,
  ShieldAlert,
  AlertCircle,
  RefreshCw,
  Layers,
  ShieldCheck,
  FileText,
  Ban,
  Activity,
  CheckCircle2,
  XCircle,
  Milestone
} from 'lucide-react';
import { apiFetch } from '../api/client';

export default function CampaignDashboardView({ activeProject }) {
  const [overview, setOverview] = useState(null);
  const [campaigns, setCampaigns] = useState([]);
  const [selectedCampaign, setSelectedCampaign] = useState(null);
  const [objectives, setObjectives] = useState([]);
  const [dag, setDag] = useState(null);
  const [blockers, setBlockers] = useState([]);
  const [checkpoints, setCheckpoints] = useState([]);
  const [tasks, setTasks] = useState([]);
  const [notes, setNotes] = useState([]);
  const [activeTab, setActiveTab] = useState('objectives'); // 'objectives', 'dag', 'blockers', 'checkpoints', 'tasks', 'notes'
  const [loading, setLoading] = useState(false);
  const [statusFilter, setStatusFilter] = useState('');

  // Modals
  const [showCreateCampaignModal, setShowCreateCampaignModal] = useState(false);
  const [campName, setCampName] = useState('');
  const [campType, setCampType] = useState('ATTACK_SURFACE_REVIEW');
  const [campPriority, setCampPriority] = useState('HIGH');
  const [campDesc, setCampDesc] = useState('');

  const [showCreateObjectiveModal, setShowCreateObjectiveModal] = useState(false);
  const [objName, setObjName] = useState('');
  const [objType, setObjType] = useState('REDUCE_EXPOSURE');
  const [objPriority, setObjPriority] = useState(50);
  const [objThreshold, setObjThreshold] = useState(40.0);

  const [reportModalContent, setReportModalContent] = useState(null);

  const fetchOverview = async () => {
    if (!activeProject?.id) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/campaigns/overview`);
      if (res.ok) {
        setOverview(await res.json());
      }
    } catch (e) {
      console.error('Failed to load campaign overview:', e);
    }
  };

  const fetchCampaigns = async () => {
    if (!activeProject?.id) return;
    setLoading(true);
    try {
      let url = `/api/v1/projects/${activeProject.id}/campaigns?limit=50`;
      if (statusFilter) url += `&status=${statusFilter}`;
      const res = await apiFetch(url);
      if (res.ok) {
        const data = await res.json();
        setCampaigns(data);
        if (data.length > 0 && (!selectedCampaign || !data.some(c => c.id === selectedCampaign.id))) {
          setSelectedCampaign(data[0]);
        }
      }
    } catch (err) {
      console.error('Failed to load campaigns:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchCampaignDetails = async (campId) => {
    if (!campId || !activeProject?.id) return;
    try {
      const [objsRes, dagRes, blkRes, chkRes, tasksRes, notesRes] = await Promise.all([
        apiFetch(`/api/v1/projects/${activeProject.id}/campaigns/${campId}/objectives`),
        apiFetch(`/api/v1/projects/${activeProject.id}/campaigns/${campId}/dag`),
        apiFetch(`/api/v1/projects/${activeProject.id}/campaigns/${campId}/blockers?active_only=false`),
        apiFetch(`/api/v1/projects/${activeProject.id}/campaigns/${campId}/checkpoints`),
        apiFetch(`/api/v1/projects/${activeProject.id}/campaigns/${campId}/tasks`),
        apiFetch(`/api/v1/projects/${activeProject.id}/research-notes?campaign_id=${campId}`),
      ]);

      if (objsRes.ok) setObjectives(await objsRes.json());
      if (dagRes.ok) setDag(await dagRes.json());
      if (blkRes.ok) setBlockers(await blkRes.json());
      if (chkRes.ok) setCheckpoints(await chkRes.json());
      if (tasksRes.ok) setTasks(await tasksRes.json());
      if (notesRes.ok) setNotes(await notesRes.json());
    } catch (err) {
      console.error('Failed loading campaign details:', err);
    }
  };

  useEffect(() => {
    fetchOverview();
    fetchCampaigns();
  }, [activeProject?.id, statusFilter]);

  useEffect(() => {
    if (selectedCampaign) {
      fetchCampaignDetails(selectedCampaign.id);
    }
  }, [selectedCampaign?.id]);

  const handleCreateCampaign = async (e) => {
    e.preventDefault();
    if (!campName || !activeProject?.id) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/campaigns`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: campName,
          description: campDesc,
          campaign_type: campType,
          priority: campPriority,
        }),
      });
      if (res.ok) {
        setShowCreateCampaignModal(false);
        setCampName('');
        setCampDesc('');
        await fetchCampaigns();
        await fetchOverview();
      }
    } catch (e) {
      console.error('Failed to create campaign:', e);
    }
  };

  const handleCreateObjective = async (e) => {
    e.preventDefault();
    if (!objName || !selectedCampaign?.id) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/campaigns/${selectedCampaign.id}/objectives`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: objName,
          objective_type: objType,
          priority: parseInt(objPriority, 10),
          success_criteria: { max_risk_threshold: parseFloat(objThreshold) },
        }),
      });
      if (res.ok) {
        setShowCreateObjectiveModal(false);
        setObjName('');
        await fetchCampaignDetails(selectedCampaign.id);
      }
    } catch (e) {
      console.error('Failed to add objective:', e);
    }
  };

  const handleStatusAction = async (action) => {
    if (!selectedCampaign || !activeProject?.id) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/campaigns/${selectedCampaign.id}/${action}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({}),
      });
      if (res.ok) {
        const updated = await res.json();
        setSelectedCampaign(updated);
        await fetchCampaigns();
        await fetchOverview();
        await fetchCampaignDetails(updated.id);
      }
    } catch (e) {
      console.error(`Failed ${action} on campaign:`, e);
    }
  };

  const handleEvaluateObjective = async (objId) => {
    if (!selectedCampaign || !activeProject?.id) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/campaigns/${selectedCampaign.id}/objectives/${objId}/evaluate`, {
        method: 'POST',
      });
      if (res.ok) {
        await fetchCampaignDetails(selectedCampaign.id);
        await fetchOverview();
      }
    } catch (e) {
      console.error('Failed to evaluate objective:', e);
    }
  };

  const handleCaptureCheckpoint = async () => {
    if (!selectedCampaign || !activeProject?.id) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/campaigns/${selectedCampaign.id}/checkpoints`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ checkpoint_name: `Checkpoint ${new Date().toLocaleTimeString()}` }),
      });
      if (res.ok) {
        await fetchCampaignDetails(selectedCampaign.id);
      }
    } catch (e) {
      console.error('Failed to capture checkpoint:', e);
    }
  };

  const handleGenerateReport = async (format) => {
    if (!selectedCampaign || !activeProject?.id) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/campaigns/${selectedCampaign.id}/report?format=${format}`);
      if (res.ok) {
        const rep = await res.json();
        setReportModalContent(rep);
      }
    } catch (e) {
      console.error('Failed to generate report:', e);
    }
  };

  return (
    <div className="flex-1 flex flex-col h-full bg-[#0a0d12] text-slate-200 overflow-hidden">
      {/* Top Header & Posture KPI Cards */}
      <div className="p-6 border-b border-slate-800 bg-[#0d1117]">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold flex items-center gap-2 text-white">
              <Target className="w-6 h-6 text-indigo-400" />
              Security Campaign Orchestration & Coordination Center
            </h1>
            <p className="text-sm text-slate-400 mt-1">
              Phase 18: Objective-driven security assessment campaigns, execution DAGs, adaptive replanning, and verified outcomes.
            </p>
          </div>
          <div className="flex items-center gap-3">
            <button
              onClick={() => { fetchOverview(); fetchCampaigns(); }}
              className="px-3 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 text-sm flex items-center gap-1.5 border border-slate-700"
            >
              <RefreshCw className="w-4 h-4" /> Refresh
            </button>
            <button
              onClick={() => setShowCreateCampaignModal(true)}
              className="px-4 py-2 rounded bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium flex items-center gap-1.5 shadow-lg shadow-indigo-600/20"
            >
              <Plus className="w-4 h-4" /> New Campaign
            </button>
          </div>
        </div>

        {/* Posture KPIs */}
        <div className="grid grid-cols-2 md:grid-cols-6 gap-4">
          <div className="p-3 rounded-lg bg-slate-900/80 border border-slate-800">
            <span className="text-xs text-slate-400">Total Campaigns</span>
            <div className="text-xl font-bold text-white mt-1">{overview?.total_campaigns ?? 0}</div>
          </div>
          <div className="p-3 rounded-lg bg-slate-900/80 border border-slate-800">
            <span className="text-xs text-slate-400">Active Execution</span>
            <div className="text-xl font-bold text-emerald-400 mt-1">{overview?.active_campaigns ?? 0}</div>
          </div>
          <div className="p-3 rounded-lg bg-slate-900/80 border border-slate-800">
            <span className="text-xs text-slate-400">Blocked / Gated</span>
            <div className="text-xl font-bold text-rose-400 mt-1">{overview?.blocked_campaigns ?? 0}</div>
          </div>
          <div className="p-3 rounded-lg bg-slate-900/80 border border-slate-800">
            <span className="text-xs text-slate-400">Objectives Satisfied</span>
            <div className="text-xl font-bold text-indigo-400 mt-1">
              {overview?.satisfied_objectives ?? 0} / {overview?.total_objectives ?? 0}
            </div>
          </div>
          <div className="p-3 rounded-lg bg-slate-900/80 border border-slate-800">
            <span className="text-xs text-slate-400">Risk Reduced</span>
            <div className="text-xl font-bold text-cyan-400 mt-1">-{overview?.total_risk_reduced ?? 0} pts</div>
          </div>
          <div className="p-3 rounded-lg bg-slate-900/80 border border-slate-800">
            <span className="text-xs text-slate-400">Active Blockers</span>
            <div className="text-xl font-bold text-amber-400 mt-1">{overview?.active_blockers_count ?? 0}</div>
          </div>
        </div>
      </div>

      {/* Main Workspace: Left Campaign List + Right Campaign Details */}
      <div className="flex-1 flex overflow-hidden">
        {/* Left Sidebar: Campaigns List */}
        <div className="w-80 border-r border-slate-800 bg-[#0b0e14] flex flex-col">
          <div className="p-3 border-b border-slate-800/80 flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Campaign Explorer</span>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="bg-slate-900 border border-slate-700 text-xs rounded px-2 py-1 text-slate-300"
            >
              <option value="">All Statuses</option>
              <option value="ACTIVE">ACTIVE</option>
              <option value="BLOCKED">BLOCKED</option>
              <option value="PLANNED">PLANNED</option>
              <option value="COMPLETED">COMPLETED</option>
            </select>
          </div>

          <div className="flex-1 overflow-y-auto p-2 space-y-1.5">
            {campaigns.length === 0 ? (
              <div className="p-4 text-center text-xs text-slate-500">No campaigns found</div>
            ) : (
              campaigns.map((c) => (
                <div
                  key={c.id}
                  onClick={() => setSelectedCampaign(c)}
                  className={`p-3 rounded-lg cursor-pointer transition-all border ${
                    selectedCampaign?.id === c.id
                      ? 'bg-indigo-950/40 border-indigo-500/50 shadow-sm'
                      : 'bg-slate-900/40 border-slate-800/80 hover:bg-slate-900 hover:border-slate-700'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-semibold text-white truncate">{c.name}</span>
                    <span
                      className={`text-[10px] px-1.5 py-0.5 rounded font-mono font-medium ${
                        c.status === 'ACTIVE'
                          ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                          : c.status === 'BLOCKED'
                          ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30'
                          : c.status === 'COMPLETED'
                          ? 'bg-cyan-500/20 text-cyan-400 border border-cyan-500/30'
                          : 'bg-slate-700/40 text-slate-300 border border-slate-700'
                      }`}
                    >
                      {c.status}
                    </span>
                  </div>
                  <div className="text-xs text-slate-400 mt-1 flex items-center justify-between">
                    <span>{c.campaign_type}</span>
                    <span className="text-indigo-400">{c.objective_progress.toFixed(0)}% Done</span>
                  </div>
                  <div className="text-[11px] text-slate-500 mt-2 flex items-center justify-between">
                    <span>Priority: {c.priority}</span>
                    <span className="text-emerald-400">Risk -{c.risk_reduced.toFixed(0)}</span>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Right Pane: Selected Campaign Details & Execution Center */}
        {selectedCampaign ? (
          <div className="flex-1 flex flex-col overflow-hidden bg-[#090c10]">
            {/* Action Bar */}
            <div className="p-4 border-b border-slate-800 bg-[#0d1117] flex items-center justify-between">
              <div>
                <div className="flex items-center gap-3">
                  <h2 className="text-lg font-bold text-white">{selectedCampaign.name}</h2>
                  <span className="text-xs px-2 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700">
                    {selectedCampaign.campaign_type}
                  </span>
                  <span className="text-xs px-2 py-0.5 rounded bg-indigo-500/10 text-indigo-400 border border-indigo-500/30">
                    Priority: {selectedCampaign.priority}
                  </span>
                </div>
                <div className="text-xs text-slate-400 mt-1 flex items-center gap-4">
                  <span>Risk Before: <strong className="text-slate-200">{selectedCampaign.risk_before.toFixed(1)}</strong></span>
                  <span>Current: <strong className="text-slate-200">{selectedCampaign.risk_current.toFixed(1)}</strong></span>
                  <span>Reduced: <strong className="text-emerald-400">-{selectedCampaign.risk_reduced.toFixed(1)}</strong></span>
                  <span>Progress: <strong className="text-indigo-400">{selectedCampaign.objective_progress.toFixed(1)}%</strong></span>
                </div>
              </div>

              {/* Lifecycle Execution Controls */}
              <div className="flex items-center gap-2">
                {selectedCampaign.status !== 'ACTIVE' && selectedCampaign.status !== 'COMPLETED' && (
                  <button
                    onClick={() => handleStatusAction('start')}
                    className="px-3 py-1.5 rounded bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-medium flex items-center gap-1.5"
                  >
                    <Play className="w-3.5 h-3.5" /> Start
                  </button>
                )}
                {selectedCampaign.status === 'ACTIVE' && (
                  <button
                    onClick={() => handleStatusAction('pause')}
                    className="px-3 py-1.5 rounded bg-amber-600 hover:bg-amber-500 text-white text-xs font-medium flex items-center gap-1.5"
                  >
                    <Pause className="w-3.5 h-3.5" /> Pause
                  </button>
                )}
                {selectedCampaign.status === 'PAUSED' && (
                  <button
                    onClick={() => handleStatusAction('resume')}
                    className="px-3 py-1.5 rounded bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-medium flex items-center gap-1.5"
                  >
                    <Play className="w-3.5 h-3.5" /> Resume
                  </button>
                )}
                <button
                  onClick={() => handleStatusAction('replan')}
                  className="px-3 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs border border-slate-700 flex items-center gap-1.5"
                >
                  <RefreshCw className="w-3.5 h-3.5" /> Replan
                </button>
                {selectedCampaign.status !== 'COMPLETED' && (
                  <button
                    onClick={() => handleStatusAction('complete')}
                    className="px-3 py-1.5 rounded bg-indigo-600/80 hover:bg-indigo-600 text-white text-xs flex items-center gap-1.5"
                  >
                    <CheckCircle2 className="w-3.5 h-3.5" /> Complete
                  </button>
                )}
                <button
                  onClick={handleCaptureCheckpoint}
                  className="px-2.5 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs border border-slate-700"
                  title="Capture Checkpoint"
                >
                  <Milestone className="w-3.5 h-3.5" />
                </button>
                <button
                  onClick={() => handleGenerateReport('markdown')}
                  className="px-2.5 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs border border-slate-700"
                  title="Generate Report"
                >
                  <FileText className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>

            {/* Sub-tab Navigation */}
            <div className="flex border-b border-slate-800 bg-[#0d1117] px-4">
              {[
                { id: 'objectives', label: 'Objectives & Criteria', icon: Target },
                { id: 'dag', label: 'Execution DAG & Stages', icon: Layers },
                { id: 'blockers', label: `Blockers (${blockers.filter(b => b.status === 'ACTIVE').length})`, icon: ShieldAlert },
                { id: 'checkpoints', label: 'Checkpoints & Timeline', icon: Milestone },
                { id: 'tasks', label: 'Research Tasks', icon: ListTodo },
                { id: 'notes', label: 'Notes', icon: StickyNote },
              ].map((tab) => {
                const Icon = tab.icon;
                return (
                  <button
                    key={tab.id}
                    onClick={() => setActiveTab(tab.id)}
                    className={`flex items-center gap-2 px-4 py-3 text-xs font-medium border-b-2 transition-all ${
                      activeTab === tab.id
                        ? 'border-indigo-500 text-white'
                        : 'border-transparent text-slate-400 hover:text-slate-200'
                    }`}
                  >
                    <Icon className="w-4 h-4" />
                    {tab.label}
                  </button>
                );
              })}
            </div>

            {/* Tab Body */}
            <div className="flex-1 overflow-y-auto p-6">
              {/* Tab 1: Objectives & Criteria */}
              {activeTab === 'objectives' && (
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-semibold text-white">Campaign Objectives</h3>
                    <button
                      onClick={() => setShowCreateObjectiveModal(true)}
                      className="px-3 py-1.5 rounded bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-medium flex items-center gap-1.5"
                    >
                      <Plus className="w-3.5 h-3.5" /> Add Objective
                    </button>
                  </div>

                  <div className="grid gap-3">
                    {objectives.map((o) => (
                      <div key={o.id} className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 flex items-center justify-between">
                        <div className="flex-1">
                          <div className="flex items-center gap-3">
                            <span className="text-sm font-semibold text-white">{o.name}</span>
                            <span className="text-[10px] px-2 py-0.5 rounded bg-slate-800 text-slate-400">{o.objective_type}</span>
                            <span className={`text-[10px] px-2 py-0.5 rounded font-mono font-medium ${
                              o.status === 'SATISFIED' ? 'bg-emerald-500/20 text-emerald-400' :
                              o.status === 'BLOCKED' ? 'bg-rose-500/20 text-rose-400' :
                              o.status === 'IN_PROGRESS' ? 'bg-indigo-500/20 text-indigo-400' : 'bg-slate-800 text-slate-400'
                            }`}>
                              {o.status}
                            </span>
                          </div>
                          <div className="w-full bg-slate-800 rounded-full h-1.5 mt-3 max-w-md">
                            <div
                              className="bg-indigo-500 h-1.5 rounded-full transition-all"
                              style={{ width: `${Math.min(100, Math.max(0, o.progress))}%` }}
                            />
                          </div>
                          <div className="text-[11px] text-slate-500 mt-1">
                            Progress: {o.progress.toFixed(1)}% | Priority: {o.priority} | Weight: {o.weight}
                          </div>
                        </div>

                        <button
                          onClick={() => handleEvaluateObjective(o.id)}
                          className="px-3 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs border border-slate-700 flex items-center gap-1.5"
                        >
                          <Activity className="w-3.5 h-3.5 text-indigo-400" /> Evaluate
                        </button>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Tab 2: Execution DAG */}
              {activeTab === 'dag' && (
                <div className="space-y-6">
                  <div>
                    <h3 className="text-sm font-semibold text-white mb-2">Campaign Execution DAG</h3>
                    <p className="text-xs text-slate-400 mb-4">
                      Sequential execution stages ordered with Kahn's topological algorithm.
                    </p>
                  </div>

                  {dag?.stages && dag.stages.length > 0 ? (
                    <div className="space-y-4">
                      {dag.stages.map((stage, idx) => (
                        <div key={idx} className="p-4 rounded-lg bg-slate-900/60 border border-slate-800">
                          <span className="text-xs font-bold text-indigo-400 uppercase tracking-wider">
                            Stage {idx + 1} (Parallel Batch)
                          </span>
                          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mt-3">
                            {stage.map((nodeId) => {
                              const node = dag.nodes?.find(n => n.id === nodeId);
                              return (
                                <div key={nodeId} className="p-3 rounded bg-slate-800/60 border border-slate-700/60">
                                  <div className="text-xs font-semibold text-white truncate">{node?.name || nodeId}</div>
                                  <div className="text-[10px] text-slate-400 mt-1 flex justify-between">
                                    <span>{node?.type || 'TASK'}</span>
                                    <span className="text-emerald-400">{node?.status || 'READY'}</span>
                                  </div>
                                </div>
                              );
                            })}
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="p-8 text-center text-xs text-slate-500 border border-dashed border-slate-800 rounded-lg">
                      No DAG stages configured
                    </div>
                  )}
                </div>
              )}

              {/* Tab 3: Blockers */}
              {activeTab === 'blockers' && (
                <div className="space-y-4">
                  <h3 className="text-sm font-semibold text-white">Operational Blockers & Safeguards</h3>
                  {blockers.length === 0 ? (
                    <div className="p-8 text-center text-xs text-emerald-400 bg-emerald-950/20 border border-emerald-900/40 rounded-lg">
                      ✓ No active blockers. Campaign execution is authorized and unblocked.
                    </div>
                  ) : (
                    <div className="grid gap-3">
                      {blockers.map((b) => (
                        <div key={b.id} className="p-4 rounded-lg bg-rose-950/20 border border-rose-900/40 flex items-start gap-3">
                          <AlertCircle className="w-5 h-5 text-rose-400 flex-shrink-0 mt-0.5" />
                          <div className="flex-1">
                            <div className="flex items-center gap-2">
                              <span className="text-sm font-bold text-rose-300">{b.blocker_type}</span>
                              <span className="text-[10px] px-1.5 py-0.5 rounded bg-rose-900/60 text-rose-300">{b.status}</span>
                            </div>
                            <p className="text-xs text-slate-300 mt-1">{b.reason}</p>
                            {b.required_action && (
                              <div className="text-xs text-amber-300/90 mt-2">
                                <strong>Required Action:</strong> {b.required_action}
                              </div>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* Tab 4: Checkpoints */}
              {activeTab === 'checkpoints' && (
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-semibold text-white">Point-in-Time State Checkpoints</h3>
                    <button
                      onClick={handleCaptureCheckpoint}
                      className="px-3 py-1.5 rounded bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-medium flex items-center gap-1.5"
                    >
                      <Plus className="w-3.5 h-3.5" /> Capture Checkpoint
                    </button>
                  </div>
                  <div className="grid gap-3">
                    {checkpoints.map((cp) => (
                      <div key={cp.id} className="p-3.5 rounded-lg bg-slate-900/60 border border-slate-800 flex items-center justify-between text-xs">
                        <div>
                          <span className="font-semibold text-white">{cp.checkpoint_name}</span>
                          <span className="text-[10px] text-slate-500 ml-3">
                            {new Date(cp.created_at).toLocaleString()}
                          </span>
                        </div>
                        <div className="flex items-center gap-4 text-slate-400">
                          <span>Risk: <strong className="text-slate-200">{cp.risk_score}</strong></span>
                          <span>Control Cov: <strong className="text-emerald-400">{(cp.control_coverage * 100).toFixed(0)}%</strong></span>
                          <span>Objectives: <strong className="text-indigo-400">{cp.objectives_satisfied}</strong></span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Tab 5: Research Tasks */}
              {activeTab === 'tasks' && (
                <div className="space-y-3">
                  <h3 className="text-sm font-semibold text-white">Linked Research Tasks</h3>
                  {tasks.length === 0 ? (
                    <div className="p-6 text-center text-xs text-slate-500">No linked research tasks</div>
                  ) : (
                    tasks.map((t) => (
                      <div key={t.id} className="p-3 rounded bg-slate-900/60 border border-slate-800 flex justify-between items-center text-xs">
                        <div>
                          <span className="font-semibold text-white">{t.title}</span>
                          <p className="text-[11px] text-slate-400 mt-0.5">{t.description}</p>
                        </div>
                        <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300">{t.status}</span>
                      </div>
                    ))
                  )}
                </div>
              )}

              {/* Tab 6: Notes */}
              {activeTab === 'notes' && (
                <div className="space-y-3">
                  <h3 className="text-sm font-semibold text-white">Investigation Notes</h3>
                  {notes.length === 0 ? (
                    <div className="p-6 text-center text-xs text-slate-500">No notes recorded for this campaign</div>
                  ) : (
                    notes.map((n) => (
                      <div key={n.id} className="p-3 rounded bg-slate-900/60 border border-slate-800 text-xs">
                        <div className="font-semibold text-white">{n.title}</div>
                        <p className="text-slate-300 mt-1 whitespace-pre-wrap">{n.content}</p>
                      </div>
                    ))
                  )}
                </div>
              )}
            </div>
          </div>
        ) : (
          <div className="flex-1 flex items-center justify-center text-slate-500 text-sm">
            Select a campaign to inspect objectives, DAG execution stages, and real-time security progress.
          </div>
        )}
      </div>

      {/* Modal: Create Campaign */}
      {showCreateCampaignModal && (
        <div className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-4">
          <div className="bg-[#111620] border border-slate-800 rounded-xl max-w-md w-full p-6 space-y-4">
            <h3 className="text-base font-bold text-white">Create Security Campaign</h3>
            <form onSubmit={handleCreateCampaign} className="space-y-3 text-xs">
              <div>
                <label className="block text-slate-400 mb-1">Campaign Name</label>
                <input
                  type="text"
                  required
                  value={campName}
                  onChange={(e) => setCampName(e.target.value)}
                  placeholder="e.g., Q3 API Surface Security Review"
                  className="w-full bg-slate-900 border border-slate-700 rounded px-3 py-2 text-white"
                />
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Campaign Type</label>
                <select
                  value={campType}
                  onChange={(e) => setCampType(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-700 rounded px-3 py-2 text-white"
                >
                  <option value="ATTACK_SURFACE_REVIEW">ATTACK_SURFACE_REVIEW</option>
                  <option value="EXPOSURE_REDUCTION">EXPOSURE_REDUCTION</option>
                  <option value="API_SECURITY_ASSESSMENT">API_SECURITY_ASSESSMENT</option>
                  <option value="WEB_SECURITY_ASSESSMENT">WEB_SECURITY_ASSESSMENT</option>
                  <option value="CONTROL_VALIDATION">CONTROL_VALIDATION</option>
                  <option value="REGRESSION_CAMPAIGN">REGRESSION_CAMPAIGN</option>
                </select>
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Priority</label>
                <select
                  value={campPriority}
                  onChange={(e) => setCampPriority(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-700 rounded px-3 py-2 text-white"
                >
                  <option value="CRITICAL">CRITICAL</option>
                  <option value="HIGH">HIGH</option>
                  <option value="MEDIUM">MEDIUM</option>
                  <option value="LOW">LOW</option>
                </select>
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Description</label>
                <textarea
                  rows={3}
                  value={campDesc}
                  onChange={(e) => setCampDesc(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-700 rounded px-3 py-2 text-white"
                />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowCreateCampaignModal(false)}
                  className="px-4 py-2 rounded bg-slate-800 hover:bg-slate-700 text-slate-300"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded bg-indigo-600 hover:bg-indigo-500 text-white font-medium"
                >
                  Create
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Modal: Create Objective */}
      {showCreateObjectiveModal && (
        <div className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-4">
          <div className="bg-[#111620] border border-slate-800 rounded-xl max-w-md w-full p-6 space-y-4">
            <h3 className="text-base font-bold text-white">Add Campaign Objective</h3>
            <form onSubmit={handleCreateObjective} className="space-y-3 text-xs">
              <div>
                <label className="block text-slate-400 mb-1">Objective Name</label>
                <input
                  type="text"
                  required
                  value={objName}
                  onChange={(e) => setObjName(e.target.value)}
                  placeholder="e.g., Validate API Access Controls"
                  className="w-full bg-slate-900 border border-slate-700 rounded px-3 py-2 text-white"
                />
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Type</label>
                <select
                  value={objType}
                  onChange={(e) => setObjType(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-700 rounded px-3 py-2 text-white"
                >
                  <option value="REDUCE_EXPOSURE">REDUCE_EXPOSURE</option>
                  <option value="IDENTIFY_VULNERABILITIES">IDENTIFY_VULNERABILITIES</option>
                  <option value="VALIDATE_CONTROLS">VALIDATE_CONTROLS</option>
                  <option value="VALIDATE_REMEDIATION">VALIDATE_REMEDIATION</option>
                  <option value="REDUCE_ATTACK_PATH_RISK">REDUCE_ATTACK_PATH_RISK</option>
                </select>
              </div>
              <div>
                <label className="block text-slate-400 mb-1">Target Risk Threshold</label>
                <input
                  type="number"
                  value={objThreshold}
                  onChange={(e) => setObjThreshold(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-700 rounded px-3 py-2 text-white"
                />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowCreateObjectiveModal(false)}
                  className="px-4 py-2 rounded bg-slate-800 hover:bg-slate-700 text-slate-300"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded bg-indigo-600 hover:bg-indigo-500 text-white font-medium"
                >
                  Add Objective
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Modal: Report Preview */}
      {reportModalContent && (
        <div className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-4">
          <div className="bg-[#111620] border border-slate-800 rounded-xl max-w-2xl w-full p-6 space-y-4 flex flex-col max-h-[85vh]">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-white">Campaign Report Preview</h3>
              <button
                onClick={() => setReportModalContent(null)}
                className="text-slate-400 hover:text-white text-xs"
              >
                Close
              </button>
            </div>
            <div className="flex-1 overflow-y-auto bg-slate-900 p-4 rounded border border-slate-800 font-mono text-xs text-slate-300 whitespace-pre-wrap">
              {reportModalContent.content}
            </div>
            <div className="flex justify-end gap-2">
              <button
                onClick={() => setReportModalContent(null)}
                className="px-4 py-2 rounded bg-indigo-600 text-white text-xs"
              >
                Done
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
