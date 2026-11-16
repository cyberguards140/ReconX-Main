import React, { useState, useEffect } from 'react';
import {
  Send,
  Plus,
  ShieldAlert,
  CheckCircle,
  XCircle,
  AlertTriangle,
  FileText,
  Lock,
  Eye,
  RefreshCw,
  ExternalLink,
  ShieldCheck,
  CheckSquare
} from 'lucide-react';
import { apiFetch } from '../api/client';

export default function SubmissionWorkflowView({ activeProject }) {
  const [submissions, setSubmissions] = useState([]);
  const [programs, setPrograms] = useState([]);
  const [findings, setFindings] = useState([]);
  const [selectedSubmission, setSelectedSubmission] = useState(null);
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState('report'); // 'report', 'readiness', 'duplicate', 'sanitization'

  // Prepare modal state
  const [showPrepareModal, setShowPrepareModal] = useState(false);
  const [prepFindingId, setPrepFindingId] = useState('');
  const [prepProgramId, setPrepProgramId] = useState('');
  const [readinessCheck, setReadinessCheck] = useState(null);
  const [prepLoading, setPrepLoading] = useState(false);

  // Approval state
  const [confirmAuth, setConfirmAuth] = useState(false);
  const [approverComments, setApproverComments] = useState('Manual verification completed; authorized for submission.');
  const [approving, setApproving] = useState(false);

  const fetchSubmissionsAndMeta = async () => {
    if (!activeProject?.id) return;
    setLoading(true);
    try {
      const [sRes, pRes, fRes] = await Promise.all([
        apiFetch(`/api/v1/projects/${activeProject.id}/submissions`),
        apiFetch(`/api/v1/projects/${activeProject.id}/programs`),
        apiFetch(`/api/v1/projects/${activeProject.id}/findings`),
      ]);
      if (sRes.ok) {
        const data = await sRes.json();
        setSubmissions(data);
        if (data.length > 0 && (!selectedSubmission || !data.some(s => s.id === selectedSubmission.id))) {
          setSelectedSubmission(data[0]);
        }
      }
      if (pRes.ok) {
        const progs = await pRes.json();
        setPrograms(progs);
        if (progs.length > 0 && !prepProgramId) setPrepProgramId(progs[0].id);
      }
      if (fRes.ok) {
        const fList = await fRes.json();
        setFindings(fList);
        if (fList.length > 0 && !prepFindingId) setPrepFindingId(fList[0].id);
      }
    } catch (err) {
      console.error('Failed to load submissions:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSubmissionsAndMeta();
  }, [activeProject?.id]);

  const handleEvaluatePrepReadiness = async () => {
    if (!prepFindingId || !prepProgramId || !activeProject?.id) return;
    setPrepLoading(true);
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/submissions/readiness`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          finding_id: prepFindingId,
          program_id: prepProgramId,
        }),
      });
      if (res.ok) {
        setReadinessCheck(await res.json());
      }
    } catch (err) {
      console.error('Error evaluating readiness:', err);
    } finally {
      setPrepLoading(false);
    }
  };

  const handlePrepareSubmission = async (e) => {
    e.preventDefault();
    if (!prepFindingId || !prepProgramId || !activeProject?.id) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/submissions/prepare`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          finding_id: prepFindingId,
          program_id: prepProgramId,
        }),
      });
      if (res.ok) {
        const newSub = await res.json();
        setSubmissions([newSub, ...submissions]);
        setSelectedSubmission(newSub);
        setShowPrepareModal(false);
        setReadinessCheck(null);
      }
    } catch (err) {
      console.error('Error preparing submission:', err);
    }
  };

  const handleApproveAndSubmit = async () => {
    if (!selectedSubmission?.id || !confirmAuth || !activeProject?.id) return;
    setApproving(true);
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/submissions/${selectedSubmission.id}/approve`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          approval_comments: approverComments,
          force: false,
        }),
      });
      if (res.ok) {
        const approvedSub = await res.json();
        setSelectedSubmission(approvedSub);
        setSubmissions(submissions.map(s => s.id === approvedSub.id ? approvedSub : s));
        setConfirmAuth(false);
      }
    } catch (err) {
      console.error('Error approving submission:', err);
    } finally {
      setApproving(false);
    }
  };

  return (
    <div style={{ display: 'flex', height: '100%', width: '100%', gap: '16px', padding: '16px', boxSizing: 'border-box' }}>
      {/* Left Sidebar: Submissions List */}
      <div className="glass-panel" style={{ width: '320px', display: 'flex', flexDirection: 'column', height: '100%' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Send size={18} color="#3b82f6" />
            <h2 style={{ fontSize: '1rem', fontWeight: 600, margin: 0 }}>Submissions</h2>
          </div>
          <button
            className="btn btn-primary"
            style={{ padding: '4px 8px', fontSize: '0.75rem' }}
            onClick={() => setShowPrepareModal(true)}
          >
            <Plus size={14} /> Prepare
          </button>
        </div>

        <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '8px' }}>
          {submissions.map((s) => {
            const isSelected = selectedSubmission?.id === s.id;
            const isApproved = s.status === 'SUBMITTED' || s.status === 'APPROVED';
            return (
              <div
                key={s.id}
                onClick={() => setSelectedSubmission(s)}
                style={{
                  padding: '10px 12px',
                  borderRadius: '6px',
                  background: isSelected ? 'rgba(59, 130, 246, 0.15)' : 'rgba(255, 255, 255, 0.03)',
                  border: isSelected ? '1px solid #3b82f6' : '1px solid rgba(255, 255, 255, 0.05)',
                  cursor: 'pointer',
                  transition: 'all 0.15s ease',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontWeight: 600, fontSize: '0.85rem', color: isSelected ? '#60a5fa' : '#f1f5f9' }}>
                    {s.title}
                  </span>
                  <span className={`badge ${isApproved ? 'badge-success' : 'badge-warning'}`} style={{ fontSize: '0.65rem' }}>
                    {s.status}
                  </span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '6px', fontSize: '0.75rem', color: '#94a3b8' }}>
                  <span>{s.external_id || 'Manual Review Gate'}</span>
                  <span>{s.created_by || 'analyst'}</span>
                </div>
              </div>
            );
          })}
          {submissions.length === 0 && !loading && (
            <div style={{ textAlign: 'center', color: '#64748b', marginTop: '40px', fontSize: '0.85rem' }}>
              No bug bounty submissions prepared yet.
            </div>
          )}
        </div>
      </div>

      {/* Main Submission Workspace */}
      <div className="glass-panel" style={{ flex: 1, display: 'flex', flexDirection: 'column', height: '100%', overflow: 'hidden' }}>
        {selectedSubmission ? (
          <>
            {/* Header */}
            <div style={{ borderBottom: '1px solid rgba(255, 255, 255, 0.08)', paddingBottom: '12px', marginBottom: '14px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <div>
                  <h1 style={{ fontSize: '1.2rem', fontWeight: 600, margin: '0 0 4px 0', color: '#f8fafc' }}>
                    {selectedSubmission.title}
                  </h1>
                  <div style={{ display: 'flex', gap: '12px', fontSize: '0.8rem', color: '#94a3b8' }}>
                    <span>Status: <strong style={{ color: selectedSubmission.status === 'SUBMITTED' ? '#4ade80' : '#fbbf24' }}>{selectedSubmission.status}</strong></span>
                    <span>Finding: <strong style={{ color: '#38bdf8' }}>{selectedSubmission.finding_id?.substring(0, 8)}</strong></span>
                    <span>Tracking ID: <strong style={{ color: '#e2e8f0' }}>{selectedSubmission.external_id || 'NOT_DISPATCHED'}</strong></span>
                  </div>
                </div>

                {/* Human Confirmation & Dispatch Box */}
                {selectedSubmission.status !== 'SUBMITTED' && (
                  <div className="card" style={{ padding: '10px 14px', background: 'rgba(239, 68, 68, 0.08)', border: '1px solid rgba(239, 68, 68, 0.25)', maxWidth: '420px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: '#ef4444', fontWeight: 600, fontSize: '0.75rem', marginBottom: '4px' }}>
                      <Lock size={13} /> Strict Human Safety Gate
                    </div>
                    <label style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.75rem', color: '#e2e8f0', cursor: 'pointer' }}>
                      <input
                        type="checkbox"
                        checked={confirmAuth}
                        onChange={(e) => setConfirmAuth(e.target.checked)}
                      />
                      <span>I explicitly authorize external submission of this report</span>
                    </label>
                    <button
                      className="btn btn-primary"
                      style={{ width: '100%', marginTop: '8px', padding: '4px 8px', fontSize: '0.75rem', justifyContent: 'center' }}
                      disabled={!confirmAuth || approving}
                      onClick={handleApproveAndSubmit}
                    >
                      <Send size={13} /> {approving ? 'Dispatching...' : 'Approve & Dispatch Submission'}
                    </button>
                  </div>
                )}
              </div>

              {/* Subtabs */}
              <div style={{ display: 'flex', gap: '8px', marginTop: '14px' }}>
                <button
                  className={`btn ${activeTab === 'report' ? 'btn-primary' : 'btn-secondary'}`}
                  style={{ padding: '4px 12px', fontSize: '0.8rem' }}
                  onClick={() => setActiveTab('report')}
                >
                  <FileText size={14} /> Report Preview (11 Sections)
                </button>
                <button
                  className={`btn ${activeTab === 'sanitization' ? 'btn-primary' : 'btn-secondary'}`}
                  style={{ padding: '4px 12px', fontSize: '0.8rem' }}
                  onClick={() => setActiveTab('sanitization')}
                >
                  <ShieldCheck size={14} /> Sanitized Evidence
                </button>
              </div>
            </div>

            {/* Tab: Report Content */}
            {activeTab === 'report' && (
              <div style={{ flex: 1, overflowY: 'auto', padding: '12px', background: 'rgba(0, 0, 0, 0.2)', borderRadius: '6px', fontFamily: 'monospace', fontSize: '0.8rem', whiteSpace: 'pre-wrap', color: '#cbd5e1' }}>
                {selectedSubmission.report_markdown || 'No report markdown available.'}
              </div>
            )}

            {/* Tab: Sanitization */}
            {activeTab === 'sanitization' && (
              <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '12px' }}>
                <div className="card" style={{ padding: '14px', background: 'rgba(255, 255, 255, 0.02)' }}>
                  <h3 style={{ fontSize: '0.85rem', fontWeight: 600, color: '#f8fafc', marginBottom: '8px' }}>
                    Sanitized Payload & Secret Redaction
                  </h3>
                  <p className="text-xs" style={{ color: '#94a3b8', margin: '0 0 10px 0' }}>
                    Sensitive bearer tokens, authorization headers, session cookies, and internal IP addresses have been automatically masked with [REDACTED_*]. Original raw evidence is preserved internally for audit trails.
                  </p>
                  <pre style={{ background: '#0b0f19', padding: '10px', borderRadius: '4px', fontSize: '0.75rem', overflowX: 'auto' }}>
                    {selectedSubmission.sanitized_payload_json || 'No secrets identified for redaction; evidence verified clean.'}
                  </pre>
                </div>
              </div>
            )}
          </>
        ) : (
          <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%', color: '#64748b' }}>
            Select or prepare a submission from the left sidebar.
          </div>
        )}
      </div>

      {/* Modal: Prepare Submission */}
      {showPrepareModal && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.7)', display: 'flex', justifyContent: 'center', alignItems: 'center', zIndex: 100 }}>
          <div className="glass-panel" style={{ width: '480px', background: '#0d1322', padding: '20px' }}>
            <h3 style={{ margin: '0 0 14px 0', fontSize: '1.1rem' }}>Prepare Submission Package</h3>
            
            <div style={{ marginBottom: '10px' }}>
              <label className="text-xs" style={{ color: '#94a3b8' }}>Target Program</label>
              <select className="input-field" style={{ width: '100%' }} value={prepProgramId} onChange={(e) => setPrepProgramId(e.target.value)}>
                {programs.map((p) => (
                  <option key={p.id} value={p.id}>{p.name} ({p.platform})</option>
                ))}
              </select>
            </div>

            <div style={{ marginBottom: '14px' }}>
              <label className="text-xs" style={{ color: '#94a3b8' }}>Source Security Finding</label>
              <select className="input-field" style={{ width: '100%' }} value={prepFindingId} onChange={(e) => setPrepFindingId(e.target.value)}>
                {findings.map((f) => (
                  <option key={f.id} value={f.id}>[{f.severity}] {f.title} ({f.affected_endpoint?.substring(0, 30)})</option>
                ))}
              </select>
            </div>

            <div style={{ display: 'flex', gap: '8px', marginBottom: '14px' }}>
              <button
                type="button"
                className="btn btn-secondary"
                style={{ flex: 1, justifyContent: 'center', fontSize: '0.75rem' }}
                onClick={handleEvaluatePrepReadiness}
                disabled={prepLoading}
              >
                <ShieldCheck size={14} /> {prepLoading ? 'Evaluating...' : 'Pre-flight Readiness Gate'}
              </button>
            </div>

            {readinessCheck && (
              <div className="card" style={{ padding: '10px', background: readinessCheck.is_ready ? 'rgba(74, 222, 128, 0.08)' : 'rgba(239, 68, 68, 0.08)', marginBottom: '14px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                  <span style={{ fontWeight: 600, fontSize: '0.8rem', color: readinessCheck.is_ready ? '#4ade80' : '#ef4444' }}>
                    {readinessCheck.readiness_status} ({readinessCheck.overall_score?.toFixed(0)}/100)
                  </span>
                  <span className="badge">{readinessCheck.is_ready ? 'Ready' : 'Gates Incomplete'}</span>
                </div>
                {readinessCheck.missing_requirements?.length > 0 && (
                  <div className="text-xs" style={{ color: '#fca5a5' }}>
                    Missing: {readinessCheck.missing_requirements.join(', ')}
                  </div>
                )}
              </div>
            )}

            <div style={{ display: 'flex', gap: '8px', justifyContent: 'flex-end' }}>
              <button type="button" className="btn btn-secondary" onClick={() => setShowPrepareModal(false)}>
                Cancel
              </button>
              <button type="button" className="btn btn-primary" onClick={handlePrepareSubmission}>
                Prepare Package
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
