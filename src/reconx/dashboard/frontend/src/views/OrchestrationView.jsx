import React, { useState, useEffect } from 'react';
import { 
  Play, 
  Pause, 
  Square, 
  RefreshCw, 
  Cpu, 
  FileText, 
  CheckCircle2, 
  Clock, 
  AlertTriangle, 
  HelpCircle,
  Layers,
  Sparkles,
  ArrowRight
} from 'lucide-react';
import { apiFetch } from '../api/client';

export default function OrchestrationView({ activeProject }) {
  const [sessions, setSessions] = useState([]);
  const [selectedSession, setSelectedSession] = useState(null);
  const [loading, setLoading] = useState(false);
  const [templates, setTemplates] = useState([]);
  const [activeSubTab, setActiveSubTab] = useState('SESSIONS');
  const [dryRunModal, setDryRunModal] = useState(null);
  const [selectedProfile, setSelectedProfile] = useState('STANDARD');
  const [actionLoading, setActionLoading] = useState(false);

  const fetchSessions = async () => {
    if (!activeProject?.id) return;
    setLoading(true);
    try {
      const data = await apiFetch(`/api/v1/projects/${activeProject.id}/assessments`);
      setSessions(data || []);
      if (data && data.length > 0 && !selectedSession) {
        setSelectedSession(data[0]);
      }
    } catch (err) {
      console.error('Failed to load assessment sessions:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchTemplates = async () => {
    if (!activeProject?.id) return;
    try {
      const data = await apiFetch(`/api/v1/projects/${activeProject.id}/workflows/templates`);
      setTemplates(data || []);
    } catch (err) {
      console.error('Failed to load workflow templates:', err);
    }
  };

  useEffect(() => {
    fetchSessions();
    fetchTemplates();
  }, [activeProject?.id]);

  const handleStartAssessment = async () => {
    if (!activeProject?.id) return;
    setActionLoading(true);
    try {
      await apiFetch(`/api/v1/projects/${activeProject.id}/assessments`, {
        method: 'POST',
        body: JSON.stringify({
          profile: selectedProfile,
          trigger_type: 'MANUAL',
          dry_run: false,
        }),
      });
      await fetchSessions();
    } catch (err) {
      alert(`Failed to start assessment: ${err.message}`);
    } finally {
      setActionLoading(false);
    }
  };

  const handleDryRun = async () => {
    if (!activeProject?.id) return;
    setActionLoading(true);
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/assessments/dry-run`, {
        method: 'POST',
        body: JSON.stringify({
          profile: selectedProfile,
          trigger_type: 'MANUAL',
          dry_run: true,
        }),
      });
      setDryRunModal(res);
    } catch (err) {
      alert(`Dry run simulation failed: ${err.message}`);
    } finally {
      setActionLoading(false);
    }
  };

  const handleSessionAction = async (sessionId, action) => {
    if (!activeProject?.id || !sessionId) return;
    setActionLoading(true);
    try {
      await apiFetch(`/api/v1/projects/${activeProject.id}/assessments/${sessionId}/${action}`, {
        method: 'POST',
      });
      await fetchSessions();
    } catch (err) {
      alert(`Failed to ${action} session: ${err.message}`);
    } finally {
      setActionLoading(false);
    }
  };

  if (!activeProject) {
    return (
      <div className="p-8 text-center text-slate-400">
        Please select a project to manage continuous security orchestration.
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      {/* Header & Controls */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <Cpu className="text-cyan-500" size={26} />
            Security Assessment Orchestration Engine
          </h1>
          <p className="text-sm text-slate-400">
            Intelligent lifecycle orchestration, DAG execution, and automated resource budgeting for <span className="text-slate-200 font-medium">{activeProject.name}</span>.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <select
            value={selectedProfile}
            onChange={(e) => setSelectedProfile(e.target.value)}
            className="input-field bg-slate-900 text-xs px-3 py-1.5 border border-slate-700 rounded-lg text-white"
          >
            <option value="PASSIVE">PASSIVE (Zero Active Traffic)</option>
            <option value="STANDARD">STANDARD (Safe Non-Destructive)</option>
            <option value="DEEP">DEEP (Comprehensive Verification)</option>
            <option value="NEW_ENDPOINTS_ONLY">NEW ENDPOINTS ONLY</option>
          </select>

          <button
            onClick={handleDryRun}
            disabled={actionLoading}
            className="btn btn-secondary flex items-center gap-1.5 px-3 py-1.5 text-xs text-cyan-400 border-cyan-800/60 hover:bg-cyan-950/40"
          >
            <Sparkles size={14} />
            Dry Run Plan
          </button>

          <button
            onClick={handleStartAssessment}
            disabled={actionLoading}
            className="btn btn-primary flex items-center gap-1.5 px-3 py-1.5 text-xs bg-blue-600 hover:bg-blue-500 text-white rounded-lg"
          >
            <Play size={14} />
            Start Assessment
          </button>
        </div>
      </div>

      {/* Navigation Sub-Tabs */}
      <div className="flex gap-4 border-b border-slate-800 pb-2">
        <button
          onClick={() => setActiveSubTab('SESSIONS')}
          className={`text-sm font-semibold pb-1 cursor-pointer transition-colors ${
            activeSubTab === 'SESSIONS'
              ? 'text-blue-400 border-b-2 border-blue-500'
              : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          Assessment Sessions ({sessions.length})
        </button>
        <button
          onClick={() => setActiveSubTab('TEMPLATES')}
          className={`text-sm font-semibold pb-1 cursor-pointer transition-colors ${
            activeSubTab === 'TEMPLATES'
              ? 'text-blue-400 border-b-2 border-blue-500'
              : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          Workflow DAG Templates ({templates.length})
        </button>
      </div>

      {/* Tab: SESSIONS */}
      {activeSubTab === 'SESSIONS' && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {/* Sessions List */}
          <div className="glass-panel p-4 rounded-xl border border-slate-800 space-y-3 md:col-span-1">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-bold text-white uppercase tracking-wider">Sessions</h2>
              <button onClick={fetchSessions} disabled={loading} className="text-slate-400 hover:text-white">
                <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
              </button>
            </div>

            {sessions.length === 0 ? (
              <div className="text-xs text-slate-500 py-6 text-center">
                No assessment sessions yet. Click "Start Assessment" above.
              </div>
            ) : (
              <div className="space-y-2 overflow-y-auto max-h-[500px]">
                {sessions.map((s) => {
                  const isSelected = selectedSession?.id === s.id;
                  return (
                    <div
                      key={s.id}
                      onClick={() => setSelectedSession(s)}
                      className={`p-3 rounded-lg border cursor-pointer transition-all text-xs ${
                        isSelected
                          ? 'bg-blue-950/40 border-blue-500/60 text-white'
                          : 'bg-slate-900/40 border-slate-800 text-slate-300 hover:bg-slate-800/40'
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-cyan-400">{s.profile}</span>
                        <span
                          className={`badge text-[10px] ${
                            s.status === 'COMPLETED'
                              ? 'badge-success'
                              : s.status === 'RUNNING'
                              ? 'badge-primary'
                              : 'badge-warning'
                          }`}
                        >
                          {s.status}
                        </span>
                      </div>
                      <div className="text-[11px] text-slate-400 mt-1">
                        Trigger: <span className="text-slate-200">{s.trigger_type}</span>
                      </div>
                      <div className="flex items-center justify-between text-[11px] text-slate-500 mt-2">
                        <span>Tasks: {s.tasks_completed}/{s.tasks_created}</span>
                        <span>{s.created_at ? new Date(s.created_at).toLocaleTimeString() : '-'}</span>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          {/* Selected Session Inspector */}
          <div className="glass-panel p-5 rounded-xl border border-slate-800 space-y-4 md:col-span-2">
            {selectedSession ? (
              <>
                <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                  <div>
                    <h2 className="text-base font-bold text-white flex items-center gap-2">
                      Session Details: <span className="font-mono text-cyan-400">{selectedSession.id.substring(0, 8)}...</span>
                    </h2>
                    <div className="text-xs text-slate-400 mt-0.5">
                      Profile: <span className="text-yellow-400 font-semibold">{selectedSession.profile}</span> | 
                      Duration: {selectedSession.duration_seconds ? `${selectedSession.duration_seconds.toFixed(1)}s` : 'Active'}
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    {selectedSession.status === 'RUNNING' && (
                      <button
                        onClick={() => handleSessionAction(selectedSession.id, 'pause')}
                        disabled={actionLoading}
                        className="btn btn-secondary text-xs flex items-center gap-1 text-amber-400 border-amber-900/60"
                      >
                        <Pause size={12} /> Pause
                      </button>
                    )}
                    {selectedSession.status === 'PAUSED' && (
                      <button
                        onClick={() => handleSessionAction(selectedSession.id, 'resume')}
                        disabled={actionLoading}
                        className="btn btn-primary text-xs flex items-center gap-1 bg-emerald-600 hover:bg-emerald-500 text-white"
                      >
                        <Play size={12} /> Resume
                      </button>
                    )}
                    {['RUNNING', 'PAUSED', 'CREATED'].includes(selectedSession.status) && (
                      <button
                        onClick={() => handleSessionAction(selectedSession.id, 'cancel')}
                        disabled={actionLoading}
                        className="btn btn-danger text-xs flex items-center gap-1 text-rose-400 border-rose-900/60"
                      >
                        <Square size={12} /> Cancel
                      </button>
                    )}
                  </div>
                </div>

                {/* Tasks Overview */}
                <div className="space-y-3">
                  <h3 className="text-sm font-semibold text-white">Execution Metrics</h3>
                  <div className="grid grid-cols-4 gap-3">
                    <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-800 text-center">
                      <div className="text-xs text-slate-400">Total Tasks</div>
                      <div className="text-lg font-bold text-white mt-1">{selectedSession.tasks_created}</div>
                    </div>
                    <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-800 text-center">
                      <div className="text-xs text-slate-400">Completed</div>
                      <div className="text-lg font-bold text-emerald-400 mt-1">{selectedSession.tasks_completed}</div>
                    </div>
                    <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-800 text-center">
                      <div className="text-xs text-slate-400">Failed</div>
                      <div className="text-lg font-bold text-rose-400 mt-1">{selectedSession.tasks_failed}</div>
                    </div>
                    <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-800 text-center">
                      <div className="text-xs text-slate-400">Findings</div>
                      <div className="text-lg font-bold text-cyan-400 mt-1">{selectedSession.findings_created}</div>
                    </div>
                  </div>
                </div>
              </>
            ) : (
              <div className="text-center py-16 text-slate-500 text-sm">
                Select an assessment session on the left to inspect tasks and metrics.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab: TEMPLATES */}
      {activeSubTab === 'TEMPLATES' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {templates.map((tmpl, idx) => (
            <div key={idx} className="glass-panel p-5 rounded-xl border border-slate-800 space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="text-base font-bold text-white">{tmpl.name}</h3>
                <span className="badge badge-info text-xs">{tmpl.step_count} DAG Steps</span>
              </div>
              <p className="text-xs text-slate-400 leading-relaxed">{tmpl.description}</p>
              <div className="flex flex-wrap gap-2 pt-2">
                {tmpl.steps?.map((st, sIdx) => (
                  <span
                    key={sIdx}
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-slate-900 border border-slate-800 text-[11px] text-cyan-300 font-mono"
                  >
                    {st.name}
                    {sIdx < tmpl.steps.length - 1 && <ArrowRight size={10} className="text-slate-600 ml-1" />}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Dry Run Plan Modal */}
      {dryRunModal && (
        <div className="fixed inset-0 bg-black/75 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="glass-panel w-full max-w-xl p-6 rounded-xl border border-slate-800 space-y-4">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                <Sparkles size={18} className="text-cyan-400" />
                Assessment Dry Run Simulation
              </h3>
              <button
                onClick={() => setDryRunModal(null)}
                className="text-slate-400 hover:text-white text-sm"
              >
                ✕
              </button>
            </div>

            <div className="space-y-3 text-sm">
              <div className="grid grid-cols-2 gap-3">
                <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-800">
                  <div className="text-xs text-slate-400">Planned Tasks</div>
                  <div className="text-xl font-bold text-white mt-1">{dryRunModal.tasks_planned_count}</div>
                </div>
                <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-800">
                  <div className="text-xs text-slate-400">Estimated HTTP Requests</div>
                  <div className="text-xl font-bold text-cyan-400 mt-1">{dryRunModal.estimated_requests}</div>
                </div>
                <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-800">
                  <div className="text-xs text-slate-400">Candidates Evaluated</div>
                  <div className="text-xl font-bold text-yellow-400 mt-1">{dryRunModal.verification_candidates_count}</div>
                </div>
                <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-800">
                  <div className="text-xs text-slate-400">Estimated Duration</div>
                  <div className="text-xl font-bold text-emerald-400 mt-1">{dryRunModal.estimated_runtime_seconds?.toFixed(1)}s</div>
                </div>
              </div>

              <div className="text-xs text-slate-400 bg-slate-900/40 p-3 rounded border border-slate-800/80">
                Scope Validated: <span className="text-emerald-400 font-semibold">{dryRunModal.scope_valid ? 'YES' : 'NO'}</span> | 
                Profile: <span className="text-slate-200">{dryRunModal.profile}</span>
              </div>
            </div>

            <div className="flex justify-end pt-2">
              <button
                onClick={() => setDryRunModal(null)}
                className="btn btn-secondary text-xs px-4 py-1.5"
              >
                Close Simulation
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
