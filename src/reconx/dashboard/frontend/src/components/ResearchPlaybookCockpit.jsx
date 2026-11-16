import React, { useState, useEffect } from 'react';
import {
  BookOpen,
  GitBranch,
  Shield,
  CheckCircle,
  XCircle,
  AlertTriangle,
  Play,
  RefreshCw,
  Plus,
  ArrowRight,
  Layers,
  Clock,
  UserCheck,
  FileText,
  Sliders,
  Hash,
  Eye,
  Trash2,
  Tag
} from 'lucide-react';
import {
  getPlaybookDiagnostics,
  listPlaybooks,
  getPlaybook,
  listPlaybookVersions,
  diffPlaybooks,
  submitPlaybookForReview,
  approvePlaybook,
  activatePlaybook,
  deprecatePlaybook,
  revokePlaybook,
  branchPlaybookVersion,
  instantiatePlaybook
} from '../api/researchPlaybooks';

export default function ResearchPlaybookCockpit({ activeWorkflowId = null }) {
  const [loading, setLoading] = useState(true);
  const [diagnostics, setDiagnostics] = useState(null);
  const [playbooks, setPlaybooks] = useState([]);
  const [selectedPlaybook, setSelectedPlaybook] = useState(null);
  const [versions, setVersions] = useState([]);
  const [activeSubTab, setActiveSubTab] = useState('overview'); // 'overview' | 'steps' | 'instantiate' | 'diff' | 'governance'
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [actionLoading, setActionLoading] = useState(false);
  const [actionFeedback, setActionFeedback] = useState(null);

  // Instantiation form state
  const [instantiateParams, setInstantiateParams] = useState({ target: 'target.local' });
  const [instantiatedResult, setInstantiatedResult] = useState(null);

  // Diff form state
  const [diffCompareVersion, setDiffCompareVersion] = useState('');
  const [diffResult, setDiffResult] = useState(null);

  // Governance action form states
  const [operatorId, setOperatorId] = useState('researcher-lead');
  const [reviewNotes, setReviewNotes] = useState('');
  const [actionReason, setActionReason] = useState('');
  const [branchBumpType, setBranchBumpType] = useState('minor');

  useEffect(() => {
    loadData();
  }, [statusFilter]);

  useEffect(() => {
    if (selectedPlaybook) {
      loadPlaybookVersions(selectedPlaybook.playbook_id);
    }
  }, [selectedPlaybook?.playbook_id]);

  async function loadData() {
    setLoading(true);
    try {
      const [diag, pbks] = await Promise.all([
        getPlaybookDiagnostics(),
        listPlaybooks(statusFilter === 'ALL' ? null : statusFilter)
      ]);
      setDiagnostics(diag);
      setPlaybooks(pbks);
      if (pbks.length > 0) {
        if (selectedPlaybook) {
          const match = pbks.find(p => p.playbook_id === selectedPlaybook.playbook_id);
          setSelectedPlaybook(match || pbks[0]);
        } else {
          setSelectedPlaybook(pbks[0]);
        }
      } else {
        setSelectedPlaybook(null);
      }
    } catch (err) {
      console.error('Failed to load playbooks:', err);
    } finally {
      setLoading(false);
    }
  }

  async function loadPlaybookVersions(playbookId) {
    try {
      const vers = await listPlaybookVersions(playbookId);
      setVersions(vers);
      if (vers.length > 1) {
        setDiffCompareVersion(vers[1].version);
      }
    } catch (err) {
      console.error('Failed to load playbook versions:', err);
    }
  }

  async function refreshCurrentPlaybook() {
    if (!selectedPlaybook) return;
    try {
      const pbk = await getPlaybook(selectedPlaybook.playbook_id, selectedPlaybook.version);
      setSelectedPlaybook(pbk);
      const pbks = await listPlaybooks(statusFilter === 'ALL' ? null : statusFilter);
      setPlaybooks(pbks);
      await loadPlaybookVersions(pbk.playbook_id);
    } catch (err) {
      console.error('Failed to refresh playbook:', err);
    }
  }

  async function handleInstantiate() {
    if (!selectedPlaybook) return;
    setActionLoading(true);
    setActionFeedback(null);
    try {
      const res = await instantiatePlaybook(selectedPlaybook.playbook_id, {
        parameters: instantiateParams,
        version: selectedPlaybook.version
      });
      setInstantiatedResult(res);
      setActionFeedback({ type: 'success', message: res.message });
    } catch (err) {
      setActionFeedback({ type: 'error', message: err.message || 'Instantiation failed.' });
    } finally {
      setActionLoading(false);
    }
  }

  async function handleRunDiff() {
    if (!selectedPlaybook || !diffCompareVersion) return;
    setActionLoading(true);
    setActionFeedback(null);
    try {
      const res = await diffPlaybooks(
        selectedPlaybook.playbook_id,
        selectedPlaybook.playbook_id,
        selectedPlaybook.version,
        diffCompareVersion
      );
      setDiffResult(res.diff);
    } catch (err) {
      setActionFeedback({ type: 'error', message: err.message || 'Diff calculation failed.' });
    } finally {
      setActionLoading(false);
    }
  }

  async function handleSubmitReview() {
    if (!selectedPlaybook) return;
    setActionLoading(true);
    try {
      const res = await submitPlaybookForReview(selectedPlaybook.playbook_id, selectedPlaybook.version);
      setActionFeedback({ type: 'success', message: res.message });
      await refreshCurrentPlaybook();
    } catch (err) {
      setActionFeedback({ type: 'error', message: err.message || 'Submission failed.' });
    } finally {
      setActionLoading(false);
    }
  }

  async function handleApprove() {
    if (!selectedPlaybook) return;
    setActionLoading(true);
    try {
      const res = await approvePlaybook(selectedPlaybook.playbook_id, {
        operator_id: operatorId,
        version: selectedPlaybook.version,
        notes: reviewNotes || 'Approved by operator.'
      });
      setActionFeedback({ type: 'success', message: res.message });
      await refreshCurrentPlaybook();
    } catch (err) {
      setActionFeedback({ type: 'error', message: err.message || 'Approval failed.' });
    } finally {
      setActionLoading(false);
    }
  }

  async function handleActivate() {
    if (!selectedPlaybook) return;
    setActionLoading(true);
    try {
      const res = await activatePlaybook(selectedPlaybook.playbook_id, selectedPlaybook.version);
      setActionFeedback({ type: 'success', message: res.message });
      await refreshCurrentPlaybook();
    } catch (err) {
      setActionFeedback({ type: 'error', message: err.message || 'Activation failed.' });
    } finally {
      setActionLoading(false);
    }
  }

  async function handleDeprecate() {
    if (!selectedPlaybook || !actionReason) return;
    setActionLoading(true);
    try {
      const res = await deprecatePlaybook(selectedPlaybook.playbook_id, {
        reason: actionReason,
        version: selectedPlaybook.version
      });
      setActionFeedback({ type: 'warning', message: res.message });
      await refreshCurrentPlaybook();
    } catch (err) {
      setActionFeedback({ type: 'error', message: err.message || 'Deprecation failed.' });
    } finally {
      setActionLoading(false);
    }
  }

  async function handleRevoke() {
    if (!selectedPlaybook || !actionReason) return;
    setActionLoading(true);
    try {
      const res = await revokePlaybook(selectedPlaybook.playbook_id, {
        reason: actionReason,
        version: selectedPlaybook.version
      });
      setActionFeedback({ type: 'error', message: res.message });
      await refreshCurrentPlaybook();
    } catch (err) {
      setActionFeedback({ type: 'error', message: err.message || 'Revocation failed.' });
    } finally {
      setActionLoading(false);
    }
  }

  async function handleBranchVersion() {
    if (!selectedPlaybook) return;
    setActionLoading(true);
    try {
      const res = await branchPlaybookVersion(selectedPlaybook.playbook_id, {
        bump_type: branchBumpType,
        version: selectedPlaybook.version,
        author_id: operatorId
      });
      setActionFeedback({ type: 'success', message: res.message });
      await refreshCurrentPlaybook();
    } catch (err) {
      setActionFeedback({ type: 'error', message: err.message || 'Branching failed.' });
    } finally {
      setActionLoading(false);
    }
  }

  const getStatusBadge = (status) => {
    switch (status) {
      case 'ACTIVE':
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-emerald-900/50 text-emerald-300 border border-emerald-700/50">ACTIVE</span>;
      case 'APPROVED':
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-cyan-900/50 text-cyan-300 border border-cyan-700/50">APPROVED</span>;
      case 'PENDING_REVIEW':
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-blue-900/50 text-blue-300 border border-blue-700/50">PENDING REVIEW</span>;
      case 'DEPRECATED':
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-amber-900/50 text-amber-300 border border-amber-700/50">DEPRECATED</span>;
      case 'REVOKED':
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-rose-900/50 text-rose-300 border border-rose-700/50">REVOKED</span>;
      default:
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-slate-800 text-slate-300 border border-slate-700">DRAFT</span>;
    }
  };

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 font-sans">
      {/* Top Header & Diagnostics Bar */}
      <div className="px-6 py-4 bg-slate-900/80 border-b border-slate-800 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-indigo-950/70 text-indigo-400 rounded-lg border border-indigo-700/40">
            <BookOpen className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-lg font-bold tracking-tight text-white">Stage 384: Research Playbooks & Strategy Governance</h2>
              <span className="text-xs px-2 py-0.5 rounded bg-indigo-900/50 text-indigo-300 border border-indigo-700/50 font-mono">
                HZN-384-RESEARCH-PLAYBOOKS
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-0.5">
              Reusable workflow templates, semver governance, cryptographic integrity & parameterized instantiation
            </p>
          </div>
        </div>

        {/* Safety Invariant & Offline Guarantee */}
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-md bg-slate-800/80 border border-slate-700 text-xs">
            <Shield className="w-4 h-4 text-emerald-400" />
            <span className="text-slate-300 font-medium">HZN-384-NO-IMPLICIT-EXECUTION-PLAYBOOK</span>
            <span className="px-1.5 py-0.2 rounded bg-emerald-950 text-emerald-400 font-mono text-[10px] border border-emerald-800">
              Budget: 0 requests
            </span>
          </div>

          <button
            onClick={loadData}
            disabled={loading}
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-slate-300 bg-slate-800 hover:bg-slate-700 rounded-md border border-slate-700 transition"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
        </div>
      </div>

      {/* Action Feedback Banner */}
      {actionFeedback && (
        <div className={`px-6 py-2.5 text-xs font-medium flex items-center justify-between ${
          actionFeedback.type === 'error' ? 'bg-rose-950/80 text-rose-200 border-b border-rose-800' :
          actionFeedback.type === 'warning' ? 'bg-amber-950/80 text-amber-200 border-b border-amber-800' :
          'bg-emerald-950/80 text-emerald-200 border-b border-emerald-800'
        }`}>
          <div className="flex items-center gap-2">
            {actionFeedback.type === 'error' ? <AlertTriangle className="w-4 h-4 text-rose-400" /> : <CheckCircle className="w-4 h-4 text-emerald-400" />}
            <span>{actionFeedback.message}</span>
          </div>
          <button onClick={() => setActionFeedback(null)} className="text-slate-400 hover:text-white">&times;</button>
        </div>
      )}

      {/* Workspace Split View */}
      <div className="flex-1 flex overflow-hidden">
        {/* Left Column: Playbooks List */}
        <div className="w-80 border-r border-slate-800 bg-slate-900/40 flex flex-col">
          <div className="p-3 border-b border-slate-800 flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Playbooks</span>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="bg-slate-800 border border-slate-700 text-slate-300 rounded px-2 py-1 text-xs"
            >
              <option value="ALL">All Statuses</option>
              <option value="ACTIVE">Active</option>
              <option value="APPROVED">Approved</option>
              <option value="PENDING_REVIEW">In Review</option>
              <option value="DRAFT">Draft</option>
              <option value="DEPRECATED">Deprecated</option>
              <option value="REVOKED">Revoked</option>
            </select>
          </div>

          <div className="flex-1 overflow-y-auto divide-y divide-slate-800/60">
            {playbooks.length === 0 ? (
              <div className="p-6 text-center text-slate-500 text-xs">
                No research playbooks match filter.
              </div>
            ) : (
              playbooks.map((pbk) => {
                const isSelected = selectedPlaybook && selectedPlaybook.playbook_id === pbk.playbook_id;
                return (
                  <button
                    key={`${pbk.playbook_id}-${pbk.version}`}
                    onClick={() => {
                      setSelectedPlaybook(pbk);
                      setActionFeedback(null);
                      setInstantiatedResult(null);
                      setDiffResult(null);
                    }}
                    className={`w-full text-left p-3.5 transition flex flex-col gap-1.5 ${
                      isSelected
                        ? 'bg-indigo-950/40 border-l-2 border-indigo-500'
                        : 'hover:bg-slate-800/40'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-[11px] text-slate-400">
                        {pbk.playbook_id} <span className="text-indigo-400">v{pbk.version}</span>
                      </span>
                      {getStatusBadge(pbk.lifecycle_status)}
                    </div>
                    <div className="text-xs font-medium text-slate-200 line-clamp-2">
                      {pbk.name}
                    </div>
                    <div className="flex items-center justify-between text-[11px] text-slate-500 mt-0.5">
                      <span className="px-1.5 py-0.2 rounded bg-slate-800 text-slate-400">{pbk.category}</span>
                      <span>{Object.keys(pbk.steps || {}).length} steps</span>
                    </div>
                  </button>
                );
              })
            )}
          </div>
        </div>

        {/* Right Column: Playbook Inspector & Workflow Controls */}
        <div className="flex-1 flex flex-col bg-slate-950 overflow-y-auto">
          {selectedPlaybook ? (
            <div className="p-6 max-w-5xl mx-auto w-full flex flex-col gap-6">
              {/* Header Card */}
              <div className="p-5 rounded-xl bg-slate-900/90 border border-slate-800 flex flex-col gap-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-sm font-semibold text-indigo-400">{selectedPlaybook.playbook_id}</span>
                    <span className="px-2 py-0.5 rounded text-xs bg-slate-800 text-slate-300 font-mono">
                      v{selectedPlaybook.version} (rev {selectedPlaybook.revision})
                    </span>
                    {getStatusBadge(selectedPlaybook.lifecycle_status)}
                  </div>
                  <div className="text-xs text-slate-400 flex items-center gap-2">
                    <Clock className="w-3.5 h-3.5" />
                    <span>Updated {new Date(selectedPlaybook.updated_at).toLocaleDateString()}</span>
                  </div>
                </div>

                <h1 className="text-xl font-bold text-white tracking-tight">{selectedPlaybook.name}</h1>
                <p className="text-xs text-slate-300 leading-relaxed">{selectedPlaybook.description}</p>

                {/* Sub-Tabs */}
                <div className="flex items-center gap-2 pt-2 border-t border-slate-800">
                  <button
                    onClick={() => setActiveSubTab('overview')}
                    className={`px-3 py-1.5 rounded-md text-xs font-medium transition ${
                      activeSubTab === 'overview'
                        ? 'bg-indigo-600 text-white'
                        : 'text-slate-400 hover:text-white hover:bg-slate-800'
                    }`}
                  >
                    Overview & Parameters
                  </button>
                  <button
                    onClick={() => setActiveSubTab('steps')}
                    className={`px-3 py-1.5 rounded-md text-xs font-medium transition ${
                      activeSubTab === 'steps'
                        ? 'bg-indigo-600 text-white'
                        : 'text-slate-400 hover:text-white hover:bg-slate-800'
                    }`}
                  >
                    Steps & Graph ({Object.keys(selectedPlaybook.steps || {}).length})
                  </button>
                  <button
                    onClick={() => setActiveSubTab('instantiate')}
                    className={`px-3 py-1.5 rounded-md text-xs font-medium transition ${
                      activeSubTab === 'instantiate'
                        ? 'bg-indigo-600 text-white'
                        : 'text-slate-400 hover:text-white hover:bg-slate-800'
                    }`}
                  >
                    Instantiate Workflow
                  </button>
                  <button
                    onClick={() => setActiveSubTab('diff')}
                    className={`px-3 py-1.5 rounded-md text-xs font-medium transition ${
                      activeSubTab === 'diff'
                        ? 'bg-indigo-600 text-white'
                        : 'text-slate-400 hover:text-white hover:bg-slate-800'
                    }`}
                  >
                    Version History & Diff ({versions.length})
                  </button>
                  <button
                    onClick={() => setActiveSubTab('governance')}
                    className={`px-3 py-1.5 rounded-md text-xs font-medium transition ${
                      activeSubTab === 'governance'
                        ? 'bg-indigo-600 text-white'
                        : 'text-slate-400 hover:text-white hover:bg-slate-800'
                    }`}
                  >
                    Governance & Review
                  </button>
                </div>
              </div>

              {/* Sub-Tab 1: Overview & Parameters */}
              {activeSubTab === 'overview' && (
                <div className="flex flex-col gap-5">
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                    <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800">
                      <span className="text-[11px] font-semibold text-slate-400 uppercase">Category</span>
                      <div className="text-sm font-bold text-white mt-1 capitalize">{selectedPlaybook.category}</div>
                    </div>
                    <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800">
                      <span className="text-[11px] font-semibold text-slate-400 uppercase">Target Scope</span>
                      <div className="text-sm font-bold text-emerald-400 mt-1 font-mono">{selectedPlaybook.target_scope}</div>
                    </div>
                    <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800">
                      <span className="text-[11px] font-semibold text-slate-400 uppercase">Originating Experiment</span>
                      <div className="text-sm font-bold text-cyan-400 mt-1 font-mono">
                        {selectedPlaybook.originating_experiment_id || 'Standalone / Direct'}
                      </div>
                    </div>
                  </div>

                  <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 flex flex-col gap-2">
                    <div className="flex items-center gap-2">
                      <Hash className="w-4 h-4 text-indigo-400" />
                      <span className="text-xs font-semibold text-slate-300 uppercase tracking-wider">Cryptographic Content Hash (SHA-256)</span>
                    </div>
                    <p className="font-mono text-xs text-indigo-300 break-all p-2 rounded bg-slate-950 border border-slate-800">
                      {selectedPlaybook.content_hash || 'Uncalculated'}
                    </p>
                  </div>

                  {/* Parameter Schema */}
                  <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 flex flex-col gap-3">
                    <div className="flex items-center gap-2">
                      <Sliders className="w-4 h-4 text-indigo-400" />
                      <span className="text-xs font-semibold text-slate-300 uppercase tracking-wider">Parameter Schema Definitions</span>
                    </div>
                    {selectedPlaybook.parameters_schema?.length === 0 ? (
                      <div className="text-xs text-slate-500 italic">No parameters declared. Workflow will instantiate with fixed configuration.</div>
                    ) : (
                      <div className="divide-y divide-slate-800">
                        {selectedPlaybook.parameters_schema?.map((p) => (
                          <div key={p.name} className="py-2.5 flex items-start justify-between text-xs">
                            <div>
                              <span className="font-mono font-semibold text-white">{p.name}</span>
                              <span className="ml-2 text-[10px] px-1.5 py-0.2 rounded bg-slate-800 text-slate-400 font-mono">
                                {p.parameter_type}
                              </span>
                              {p.is_required && (
                                <span className="ml-1 text-[10px] text-amber-400 font-semibold">*Required</span>
                              )}
                              <p className="text-slate-400 mt-0.5">{p.description}</p>
                            </div>
                            <div className="text-right font-mono text-[11px] text-slate-400">
                              Default: <span className="text-indigo-300">{p.default_value !== null ? String(p.default_value) : 'None'}</span>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* Sub-Tab 2: Step Templates & Graph */}
              {activeSubTab === 'steps' && (
                <div className="flex flex-col gap-4">
                  <div className="text-xs text-slate-400">
                    Step templates represent parameterized blueprints instantiated with caller supplied variables.
                  </div>
                  <div className="flex flex-col gap-3">
                    {Object.entries(selectedPlaybook.steps || {}).map(([sid, st]) => (
                      <div key={sid} className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 flex flex-col gap-2">
                        <div className="flex items-center justify-between">
                          <div className="flex items-center gap-2">
                            <span className="font-mono text-xs font-semibold text-indigo-400">{st.step_template_id}</span>
                            <span className="text-xs font-bold text-white">{st.title}</span>
                          </div>
                          <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-slate-800 text-slate-300">
                            {st.capability_id}
                          </span>
                        </div>
                        <p className="text-xs text-slate-300">{st.description}</p>
                        <div className="flex flex-wrap gap-2 pt-2 border-t border-slate-800/80 text-[11px] text-slate-400 font-mono">
                          <span>Required Evidence: {st.required_evidence_types?.join(', ') || 'None'}</span>
                          <span>•</span>
                          <span>Postconditions: {st.verification_postconditions?.join(', ') || 'None'}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Sub-Tab 3: Instantiate Workflow */}
              {activeSubTab === 'instantiate' && (
                <div className="flex flex-col gap-5">
                  <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 flex flex-col gap-4">
                    <div>
                      <h4 className="text-sm font-semibold text-white">Instantiate into Executable WorkflowPlan</h4>
                      <p className="text-xs text-slate-400 mt-0.5">
                        Binds parameters, interpolates variable placeholders, maps dependencies, and generates a concrete Stage 376 WorkflowPlan.
                      </p>
                    </div>

                    {/* Parameter inputs */}
                    <div className="flex flex-col gap-3">
                      {selectedPlaybook.parameters_schema?.map((p) => (
                        <div key={p.name} className="flex flex-col gap-1">
                          <label className="text-xs font-medium text-slate-300 flex items-center justify-between">
                            <span>{p.name} {p.is_required && <span className="text-amber-400">*</span>}</span>
                            <span className="text-[10px] text-slate-500 font-mono">{p.parameter_type}</span>
                          </label>
                          <input
                            type="text"
                            value={instantiateParams[p.name] !== undefined ? instantiateParams[p.name] : (p.default_value || '')}
                            onChange={(e) => setInstantiateParams({ ...instantiateParams, [p.name]: e.target.value })}
                            placeholder={p.description}
                            className="bg-slate-950 border border-slate-700 rounded px-3 py-1.5 text-xs text-slate-100 font-mono"
                          />
                        </div>
                      ))}
                    </div>

                    <button
                      onClick={handleInstantiate}
                      disabled={actionLoading || selectedPlaybook.lifecycle_status === 'DRAFT'}
                      className="self-start flex items-center gap-2 px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded text-xs font-semibold transition disabled:opacity-50"
                    >
                      <Play className="w-3.5 h-3.5 fill-current" />
                      Instantiate Workflow Plan
                    </button>

                    {selectedPlaybook.lifecycle_status === 'DRAFT' && (
                      <span className="text-xs text-amber-400 italic">
                        Playbook must be APPROVED or ACTIVE before instantiation.
                      </span>
                    )}
                  </div>

                  {/* Instantiation Result Banner */}
                  {instantiatedResult && (
                    <div className="p-4 rounded-lg bg-emerald-950/40 border border-emerald-800 flex flex-col gap-2">
                      <div className="flex items-center gap-2 text-xs font-bold text-emerald-300">
                        <CheckCircle className="w-4 h-4" />
                        <span>Workflow Plan Instantiated Successfully</span>
                      </div>
                      <div className="text-xs text-slate-300 font-mono">
                        Plan ID: <span className="text-white font-bold">{instantiatedResult.instantiated_plan?.plan_id}</span>
                      </div>
                      <div className="text-xs text-slate-400">
                        Total Steps: {Object.keys(instantiatedResult.instantiated_plan?.steps || {}).length} |
                        Execution Waves: {instantiatedResult.instantiated_plan?.execution_waves?.length || 1}
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* Sub-Tab 4: Version History & Diff */}
              {activeSubTab === 'diff' && (
                <div className="flex flex-col gap-5">
                  <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 flex flex-col gap-3">
                    <h4 className="text-sm font-semibold text-white">Compare Versions (Deterministic Diff)</h4>
                    <div className="flex items-center gap-3">
                      <span className="text-xs text-slate-400">Compare current (v{selectedPlaybook.version}) with:</span>
                      <select
                        value={diffCompareVersion}
                        onChange={(e) => setDiffCompareVersion(e.target.value)}
                        className="bg-slate-950 border border-slate-700 rounded px-2.5 py-1 text-xs text-slate-200"
                      >
                        {versions.map((v) => (
                          <option key={v.version} value={v.version}>v{v.version} ({v.lifecycle_status})</option>
                        ))}
                      </select>
                      <button
                        onClick={handleRunDiff}
                        disabled={actionLoading || !diffCompareVersion}
                        className="px-3 py-1 bg-indigo-600 hover:bg-indigo-500 text-white rounded text-xs font-semibold"
                      >
                        Calculate Diff
                      </button>
                    </div>
                  </div>

                  {diffResult && (
                    <div className="p-5 rounded-lg bg-slate-900/80 border border-slate-800 flex flex-col gap-3">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-bold text-white">{diffResult.summary}</span>
                        {diffResult.risk_boundary_changed && (
                          <span className="px-2 py-0.5 rounded text-[10px] bg-rose-950 text-rose-300 border border-rose-800 font-bold">
                            Risk Boundary Altered
                          </span>
                        )}
                      </div>

                      <div className="divide-y divide-slate-800 pt-2">
                        {diffResult.step_diffs?.map((sd) => (
                          <div key={sd.step_template_id} className="py-2 flex items-center justify-between text-xs font-mono">
                            <span className="text-slate-300">{sd.step_template_id}</span>
                            <span className={`font-bold ${
                              sd.diff_type === 'ADDED' ? 'text-emerald-400' :
                              sd.diff_type === 'REMOVED' ? 'text-rose-400' :
                              sd.diff_type === 'MODIFIED' ? 'text-amber-400' : 'text-slate-500'
                            }`}>
                              {sd.diff_type}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Versions Table */}
                  <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 flex flex-col gap-3">
                    <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Version History</span>
                    <div className="divide-y divide-slate-800">
                      {versions.map((v) => (
                        <div key={v.version} className="py-2 flex items-center justify-between text-xs">
                          <div>
                            <span className="font-mono font-bold text-indigo-400">v{v.version}</span>
                            <span className="ml-2 font-mono text-slate-500 text-[11px]">{v.content_hash.slice(0, 16)}...</span>
                          </div>
                          <div className="flex items-center gap-3">
                            {getStatusBadge(v.lifecycle_status)}
                            <span className="text-slate-400">{new Date(v.updated_at).toLocaleDateString()}</span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}

              {/* Sub-Tab 5: Governance & Review */}
              {activeSubTab === 'governance' && (
                <div className="flex flex-col gap-5">
                  <div className="p-5 rounded-lg bg-slate-900/60 border border-slate-800 flex flex-col gap-4">
                    <span className="text-xs font-semibold text-slate-300 uppercase tracking-wider">Lifecycle Governance Actions</span>

                    {/* Submit for Review */}
                    {selectedPlaybook.lifecycle_status === 'DRAFT' && (
                      <div className="flex items-center justify-between p-3 bg-slate-800/40 rounded border border-slate-700">
                        <div>
                          <div className="text-xs font-semibold text-white">Submit for Operator Review</div>
                          <div className="text-[11px] text-slate-400">Locks structural payload and transitions DRAFT to PENDING_REVIEW.</div>
                        </div>
                        <button
                          onClick={handleSubmitReview}
                          disabled={actionLoading}
                          className="px-3 py-1.5 bg-blue-600 hover:bg-blue-500 text-white rounded text-xs font-semibold transition"
                        >
                          Submit
                        </button>
                      </div>
                    )}

                    {/* Approve & Activate */}
                    {selectedPlaybook.lifecycle_status === 'PENDING_REVIEW' && (
                      <div className="flex flex-col gap-3 p-4 bg-slate-800/40 rounded border border-slate-700">
                        <div className="text-xs font-semibold text-white">Operator Approval</div>
                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                          <div>
                            <label className="text-[11px] text-slate-400">Operator ID</label>
                            <input
                              type="text"
                              value={operatorId}
                              onChange={(e) => setOperatorId(e.target.value)}
                              className="w-full bg-slate-950 border border-slate-700 rounded px-2.5 py-1 text-xs text-slate-200 mt-1"
                            />
                          </div>
                          <div>
                            <label className="text-[11px] text-slate-400">Approval Notes</label>
                            <input
                              type="text"
                              value={reviewNotes}
                              onChange={(e) => setReviewNotes(e.target.value)}
                              placeholder="e.g., Verified against Stage 383 experiment."
                              className="w-full bg-slate-950 border border-slate-700 rounded px-2.5 py-1 text-xs text-slate-200 mt-1"
                            />
                          </div>
                        </div>
                        <button
                          onClick={handleApprove}
                          disabled={actionLoading}
                          className="self-start flex items-center gap-1.5 px-3 py-1.5 bg-emerald-600 hover:bg-emerald-500 text-white rounded text-xs font-semibold transition mt-2"
                        >
                          <UserCheck className="w-3.5 h-3.5" />
                          Approve Version
                        </button>
                      </div>
                    )}

                    {selectedPlaybook.lifecycle_status === 'APPROVED' && (
                      <div className="flex items-center justify-between p-3 bg-slate-800/40 rounded border border-slate-700">
                        <div>
                          <div className="text-xs font-semibold text-white">Activate Playbook</div>
                          <div className="text-[11px] text-slate-400">Enables playbook for general research workflow instantiation.</div>
                        </div>
                        <button
                          onClick={handleActivate}
                          disabled={actionLoading}
                          className="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-500 text-white rounded text-xs font-semibold transition"
                        >
                          Activate
                        </button>
                      </div>
                    )}

                    {/* Branch new version */}
                    <div className="flex flex-col gap-2 p-3 bg-slate-800/40 rounded border border-slate-700">
                      <div className="text-xs font-semibold text-white">Branch New Version (SemVer Bump)</div>
                      <div className="text-[11px] text-slate-400">Approved versions cannot be edited directly; branch a new editable DRAFT.</div>
                      <div className="flex items-center gap-3 mt-1">
                        <select
                          value={branchBumpType}
                          onChange={(e) => setBranchBumpType(e.target.value)}
                          className="bg-slate-950 border border-slate-700 rounded px-2.5 py-1 text-xs text-slate-200"
                        >
                          <option value="patch">Patch (x.x.+1 bug fix / minor tweak)</option>
                          <option value="minor">Minor (x.+1.0 capability or step addition)</option>
                          <option value="major">Major (+1.0.0 breaking change / scope shift)</option>
                        </select>
                        <button
                          onClick={handleBranchVersion}
                          disabled={actionLoading}
                          className="px-3 py-1 bg-indigo-600 hover:bg-indigo-500 text-white rounded text-xs font-semibold"
                        >
                          Branch Version
                        </button>
                      </div>
                    </div>

                    {/* Deprecate & Revoke */}
                    <div className="flex flex-col gap-2 p-3 bg-rose-950/20 rounded border border-rose-900/40">
                      <div className="text-xs font-semibold text-rose-300">Deprecate or Revoke Playbook</div>
                      <div className="flex gap-2">
                        <input
                          type="text"
                          value={actionReason}
                          onChange={(e) => setActionReason(e.target.value)}
                          placeholder="Reason for deprecation or emergency revocation..."
                          className="flex-1 bg-slate-950 border border-slate-700 rounded px-2.5 py-1 text-xs text-slate-200"
                        />
                        <button
                          onClick={handleDeprecate}
                          disabled={actionLoading || !actionReason}
                          className="px-3 py-1 bg-amber-600 hover:bg-amber-500 text-white rounded text-xs font-semibold transition disabled:opacity-50"
                        >
                          Deprecate
                        </button>
                        <button
                          onClick={handleRevoke}
                          disabled={actionLoading || !actionReason}
                          className="px-3 py-1 bg-rose-600 hover:bg-rose-500 text-white rounded text-xs font-semibold transition disabled:opacity-50"
                        >
                          Revoke
                        </button>
                      </div>
                    </div>
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="flex-1 flex items-center justify-center text-slate-500 text-sm">
              Select a research playbook to view or instantiate.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
