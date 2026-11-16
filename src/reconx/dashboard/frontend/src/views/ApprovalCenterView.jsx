import React, { useState, useEffect } from 'react';
import { ShieldAlert, CheckCircle2, XCircle, Clock, AlertTriangle, RefreshCw } from 'lucide-react';
import { apiFetch } from '../api/client';
import EmptyState from '../components/EmptyState';
import ErrorState from '../components/ErrorState';
import ConfirmDialog from '../components/ConfirmDialog';

export default function ApprovalCenterView({ activeProject }) {
  const [approvals, setApprovals] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [confirmModal, setConfirmModal] = useState(null); // { action: 'approve' | 'reject', item: approval }
  const [rationale, setRationale] = useState('');

  const projectId = activeProject?.id;

  const loadApprovals = async () => {
    if (!projectId) return;
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch(`/api/v1/projects/${projectId}/approvals`);
      if (res.ok) {
        setApprovals(await res.json());
      } else {
        setError('Failed to load pending approvals.');
      }
    } catch (e) {
      setError(e.message || 'Failed to fetch approvals');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadApprovals();
  }, [projectId]);

  const handleExecuteApproval = async () => {
    if (!confirmModal || !projectId) return;
    const { action, item } = confirmModal;
    try {
      const endpoint = `/api/v1/projects/${projectId}/approvals/${item.id}/${action}`;
      const res = await apiFetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reason: rationale || (action === 'approve' ? 'Operator authorized' : 'Operator rejected') }),
      });
      if (res.ok) {
        setConfirmModal(null);
        setRationale('');
        loadApprovals();
      }
    } catch (e) {
      console.error(e);
    }
  };

  if (!activeProject) {
    return (
      <EmptyState
        icon={ShieldAlert}
        title="No Project Selected"
        message="Select a project to review and manage operator authorization requests."
      />
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <h2>Approval Center</h2>
            <span className="badge badge-danger">Safety Blast Radius Control</span>
          </div>
          <p className="text-sm" style={{ marginTop: '2px' }}>
            Centralized operator sign-off for high-risk verification plans and active validation probes.
          </p>
        </div>

        <button className="btn btn-secondary" onClick={loadApprovals}>
          <RefreshCw size={14} /> Refresh
        </button>
      </div>

      {error && <ErrorState error={error} onRetry={loadApprovals} />}

      {approvals.length === 0 ? (
        <EmptyState
          icon={CheckCircle2}
          title="No Pending Approvals"
          message="There are currently no active verification plans requiring operator sign-off."
        />
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          {approvals.map((app) => {
            const isPending = app.status === 'PENDING';
            return (
              <div 
                key={app.id} 
                className="glass-panel" 
                style={{ 
                  padding: '16px 20px',
                  borderLeft: `4px solid ${isPending ? '#f97316' : (app.status === 'APPROVED' ? '#10b981' : '#64748b')}`,
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                }}
              >
                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <strong style={{ fontSize: '0.95rem', color: '#f8fafc' }}>
                      Verification Plan #{app.plan_id}
                    </strong>
                    <span className={isPending ? 'badge badge-warning' : (app.status === 'APPROVED' ? 'badge badge-success' : 'badge badge-muted')}>
                      {app.status}
                    </span>
                  </div>

                  <p className="text-sm" style={{ color: '#94a3b8', margin: '4px 0' }}>
                    {app.reason || 'High-risk verification plan awaits operator safety sign-off.'}
                  </p>

                  <div className="text-xs" style={{ color: '#64748b' }}>
                    Requested: {app.created_at ? new Date(app.created_at).toLocaleString() : 'N/A'} • 
                    Expires: {app.expires_at ? new Date(app.expires_at).toLocaleString() : '24h default'}
                  </div>
                </div>

                {isPending && (
                  <div style={{ display: 'flex', gap: '8px' }}>
                    <button
                      className="btn btn-primary"
                      style={{ background: '#16a34a', padding: '6px 12px', fontSize: '0.78rem' }}
                      onClick={() => setConfirmModal({ action: 'approve', item: app })}
                    >
                      <CheckCircle2 size={14} /> Approve
                    </button>
                    <button
                      className="btn btn-danger"
                      style={{ padding: '6px 12px', fontSize: '0.78rem' }}
                      onClick={() => setConfirmModal({ action: 'reject', item: app })}
                    >
                      <XCircle size={14} /> Reject
                    </button>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      {/* Confirmation Modal */}
      {confirmModal && (
        <ConfirmDialog
          isOpen={true}
          title={confirmModal.action === 'approve' ? 'Authorize Verification Plan' : 'Reject Verification Plan'}
          actionLabel={confirmModal.action === 'approve' ? 'Authorize Execution' : 'Reject Execution'}
          target={`Plan ${confirmModal.item.plan_id}`}
          impact={confirmModal.action === 'approve' ? 'Engine will dispatch active verification probes against the authorized target.' : 'Verification plan will be canceled.'}
          riskLevel={confirmModal.action === 'approve' ? 'HIGH' : 'LOW'}
          confirmButtonVariant={confirmModal.action === 'approve' ? 'primary' : 'danger'}
          onConfirm={handleExecuteApproval}
          onCancel={() => setConfirmModal(null)}
        />
      )}
    </div>
  );
}
