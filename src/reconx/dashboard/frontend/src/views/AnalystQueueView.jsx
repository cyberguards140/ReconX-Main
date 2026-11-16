import React, { useState, useEffect } from 'react';
import { 
  Inbox, 
  AlertTriangle, 
  Briefcase, 
  FileText, 
  Plus, 
  CheckCircle2, 
  MessageSquare, 
  RefreshCw, 
  ShieldAlert, 
  ExternalLink,
  Download
} from 'lucide-react';
import { apiFetch } from '../api/client';

export default function AnalystQueueView({ activeProject }) {
  const [queueItems, setQueueItems] = useState([]);
  const [cases, setCases] = useState([]);
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState('QUEUE');
  const [selectedCase, setSelectedCase] = useState(null);
  const [caseReport, setCaseReport] = useState(null);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newTitle, setNewTitle] = useState('');
  const [newDescription, setNewDescription] = useState('');
  const [newPriority, setNewPriority] = useState('MEDIUM');

  const fetchData = async () => {
    if (!activeProject?.id) return;
    setLoading(true);
    try {
      const [queueData, casesData] = await Promise.all([
        apiFetch(`/api/v1/projects/${activeProject.id}/analyst-queue`),
        apiFetch(`/api/v1/projects/${activeProject.id}/cases`),
      ]);
      setQueueItems(queueData || []);
      setCases(casesData || []);
    } catch (err) {
      console.error('Failed to load analyst queue:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [activeProject?.id]);

  const handleCreateCase = async (e) => {
    e.preventDefault();
    if (!activeProject?.id || !newTitle.trim()) return;
    try {
      await apiFetch(`/api/v1/projects/${activeProject.id}/cases`, {
        method: 'POST',
        body: JSON.stringify({
          title: newTitle.trim(),
          description: newDescription.trim(),
          priority: newPriority,
        }),
      });
      setShowCreateModal(false);
      setNewTitle('');
      setNewDescription('');
      await fetchData();
    } catch (err) {
      alert(`Failed to create case: ${err.message}`);
    }
  };

  const handleViewReport = async (caseId) => {
    if (!activeProject?.id || !caseId) return;
    try {
      const report = await apiFetch(`/api/v1/projects/${activeProject.id}/cases/${caseId}/report`);
      setCaseReport(report);
    } catch (err) {
      alert(`Failed to export report: ${err.message}`);
    }
  };

  if (!activeProject) {
    return (
      <div className="p-8 text-center text-slate-400">
        Please select a project to view the analyst triage queue.
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <Inbox className="text-purple-500" size={26} />
            Security Analyst Triage & Case Queue
          </h1>
          <p className="text-sm text-slate-400">
            High-signal triage prioritization, human investigation workflows, and report-readiness certification for <span className="text-slate-200 font-medium">{activeProject.name}</span>.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={() => setShowCreateModal(true)}
            className="btn btn-primary flex items-center gap-1.5 px-3 py-1.5 text-xs bg-purple-600 hover:bg-purple-500 text-white rounded-lg"
          >
            <Plus size={14} />
            New Case
          </button>
          <button
            onClick={fetchData}
            disabled={loading}
            className="btn btn-secondary flex items-center gap-1.5 px-3 py-1.5 text-xs"
          >
            <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
            Refresh
          </button>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex gap-4 border-b border-slate-800 pb-2">
        <button
          onClick={() => setActiveTab('QUEUE')}
          className={`text-sm font-semibold pb-1 cursor-pointer transition-colors ${
            activeTab === 'QUEUE'
              ? 'text-purple-400 border-b-2 border-purple-500'
              : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          Priority Triage Queue ({queueItems.length})
        </button>
        <button
          onClick={() => setActiveTab('CASES')}
          className={`text-sm font-semibold pb-1 cursor-pointer transition-colors ${
            activeTab === 'CASES'
              ? 'text-purple-400 border-b-2 border-purple-500'
              : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          Analyst Cases ({cases.length})
        </button>
      </div>

      {/* Triage Queue Tab */}
      {activeTab === 'QUEUE' && (
        <div className="glass-panel p-5 rounded-xl border border-slate-800 space-y-4">
          <h2 className="text-sm font-bold text-white uppercase tracking-wider">
            Pending Analyst Reviews
          </h2>
          {queueItems.length === 0 ? (
            <div className="text-sm text-slate-500 py-12 text-center">
              All clear! No items currently require human analyst triage.
            </div>
          ) : (
            <div className="space-y-3">
              {queueItems.map((item, idx) => {
                const sev = item.severity || 'MEDIUM';
                const sevColor =
                  sev === 'CRITICAL'
                    ? 'badge-danger'
                    : sev === 'HIGH'
                    ? 'badge-warning'
                    : 'badge-info';

                return (
                  <div
                    key={idx}
                    className="flex items-center justify-between p-3.5 rounded-lg bg-slate-900/50 border border-slate-800/80 hover:border-slate-700 transition-colors"
                  >
                    <div className="flex items-center gap-3">
                      <span className={`badge text-xs uppercase ${sevColor}`}>{sev}</span>
                      <div>
                        <div className="text-sm font-semibold text-white">{item.title}</div>
                        <div className="text-xs text-slate-400 flex items-center gap-3 mt-0.5">
                          <span>Type: {item.item_type}</span>
                          <span>Category: {item.category}</span>
                          <span>Status: {item.status}</span>
                        </div>
                      </div>
                    </div>

                    <div className="flex items-center gap-3 text-xs text-slate-500">
                      <span>{item.created_at ? new Date(item.created_at).toLocaleString() : '-'}</span>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* Cases Tab */}
      {activeTab === 'CASES' && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="glass-panel p-4 rounded-xl border border-slate-800 space-y-3 md:col-span-1">
            <h2 className="text-sm font-bold text-white uppercase tracking-wider">Cases</h2>
            {cases.length === 0 ? (
              <div className="text-xs text-slate-500 py-6 text-center">
                No cases created yet. Click "New Case" above.
              </div>
            ) : (
              <div className="space-y-2 overflow-y-auto max-h-[500px]">
                {cases.map((c) => {
                  const isSelected = selectedCase?.id === c.id;
                  return (
                    <div
                      key={c.id}
                      onClick={() => setSelectedCase(c)}
                      className={`p-3 rounded-lg border cursor-pointer transition-all text-xs ${
                        isSelected
                          ? 'bg-purple-950/40 border-purple-500/60 text-white'
                          : 'bg-slate-900/40 border-slate-800 text-slate-300 hover:bg-slate-800/40'
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-purple-300 truncate">{c.title}</span>
                        <span className="badge text-[10px] badge-info">{c.priority}</span>
                      </div>
                      <div className="flex items-center justify-between text-[11px] text-slate-400 mt-2">
                        <span>Status: {c.status}</span>
                        <span>{c.report_ready ? '✓ Certified' : 'Draft'}</span>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          <div className="glass-panel p-5 rounded-xl border border-slate-800 space-y-4 md:col-span-2">
            {selectedCase ? (
              <>
                <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                  <div>
                    <h2 className="text-base font-bold text-white">{selectedCase.title}</h2>
                    <div className="text-xs text-slate-400 mt-0.5">
                      Priority: <span className="text-purple-400 font-semibold">{selectedCase.priority}</span> | 
                      Status: <span className="text-slate-200">{selectedCase.status}</span>
                    </div>
                  </div>

                  <button
                    onClick={() => handleViewReport(selectedCase.id)}
                    className="btn btn-secondary text-xs flex items-center gap-1.5 text-purple-300 border-purple-900/60 hover:bg-purple-950/40"
                  >
                    <Download size={14} />
                    Export Certified Report
                  </button>
                </div>

                <div className="space-y-2">
                  <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Description</div>
                  <p className="text-xs text-slate-300 leading-relaxed bg-slate-900/40 p-3 rounded border border-slate-800">
                    {selectedCase.description || 'No description provided.'}
                  </p>
                </div>

                <div className="grid grid-cols-2 gap-3 pt-2">
                  <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-800">
                    <div className="text-xs text-slate-400">Report Readiness</div>
                    <div className="text-sm font-semibold text-white mt-1">
                      {selectedCase.report_ready ? 'Certified Report-Ready' : 'Pending Mandatory Evidence'}
                    </div>
                  </div>
                  <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-800">
                    <div className="text-xs text-slate-400">Created At</div>
                    <div className="text-sm font-semibold text-slate-300 mt-1">
                      {selectedCase.created_at ? new Date(selectedCase.created_at).toLocaleString() : '-'}
                    </div>
                  </div>
                </div>
              </>
            ) : (
              <div className="text-center py-16 text-slate-500 text-sm">
                Select a case on the left to inspect details or export certified reports.
              </div>
            )}
          </div>
        </div>
      )}

      {/* New Case Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 bg-black/75 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="glass-panel w-full max-w-lg p-6 rounded-xl border border-slate-800 space-y-4">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <Plus size={18} className="text-purple-400" />
              Create Analyst Investigation Case
            </h3>

            <form onSubmit={handleCreateCase} className="space-y-4 text-xs">
              <div>
                <label className="block text-slate-300 mb-1">Case Title</label>
                <input
                  type="text"
                  required
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                  placeholder="e.g. Account Takeover via JWT Misconfiguration"
                  className="w-full bg-slate-900 border border-slate-700 rounded p-2 text-white"
                />
              </div>

              <div>
                <label className="block text-slate-300 mb-1">Priority</label>
                <select
                  value={newPriority}
                  onChange={(e) => setNewPriority(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-700 rounded p-2 text-white"
                >
                  <option value="LOW">LOW</option>
                  <option value="MEDIUM">MEDIUM</option>
                  <option value="HIGH">HIGH</option>
                  <option value="CRITICAL">CRITICAL</option>
                </select>
              </div>

              <div>
                <label className="block text-slate-300 mb-1">Investigation Summary / Scope</label>
                <textarea
                  rows={3}
                  value={newDescription}
                  onChange={(e) => setNewDescription(e.target.value)}
                  placeholder="Describe the weakness hypothesis, impacted asset, and analyst scope..."
                  className="w-full bg-slate-900 border border-slate-700 rounded p-2 text-white"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  className="btn btn-secondary px-3 py-1.5"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="btn btn-primary px-3 py-1.5 bg-purple-600 hover:bg-purple-500 text-white rounded"
                >
                  Create Case
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Case Report Modal */}
      {caseReport && (
        <div className="fixed inset-0 bg-black/75 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="glass-panel w-full max-w-2xl p-6 rounded-xl border border-slate-800 space-y-4 max-h-[85vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                <FileText size={18} className="text-purple-400" />
                Certified Case Report: {caseReport.title}
              </h3>
              <button onClick={() => setCaseReport(null)} className="text-slate-400 hover:text-white">✕</button>
            </div>

            <pre className="text-[11px] font-mono bg-slate-950 p-4 rounded-lg border border-slate-800 text-slate-300 overflow-x-auto">
              {JSON.stringify(caseReport, null, 2)}
            </pre>

            <div className="flex justify-end pt-2">
              <button onClick={() => setCaseReport(null)} className="btn btn-secondary text-xs px-4 py-1.5">
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
