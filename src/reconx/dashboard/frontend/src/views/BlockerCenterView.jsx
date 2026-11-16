import React, { useState, useEffect } from 'react';
import { AlertOctagon, CheckCircle2, RefreshCw, ArrowRight, ShieldCheck, Wrench } from 'lucide-react';
import { apiFetch } from '../api/client';
import EmptyState from '../components/EmptyState';
import ErrorState from '../components/ErrorState';

export default function BlockerCenterView({ activeProject, onNavigate }) {
  const [blockers, setBlockers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const projectId = activeProject?.id;

  const loadBlockers = async () => {
    if (!projectId) return;
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch(`/api/v1/projects/${projectId}/assessments/blockers`);
      if (res.ok) {
        setBlockers(await res.json());
      } else {
        setError('Failed to fetch active blockers.');
      }
    } catch (e) {
      setError(e.message || 'Error loading blockers');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadBlockers();
  }, [projectId]);

  if (!activeProject) {
    return (
      <EmptyState
        icon={AlertOctagon}
        title="No Project Selected"
        message="Select a project to view active bottlenecks and operational blockers."
      />
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <h2>Blocker Center</h2>
            <span className="badge badge-warning">Operational Bottlenecks</span>
          </div>
          <p className="text-sm" style={{ marginTop: '2px' }}>
            Real-time diagnostics detailing why Horizon is halted with actionable remediation advice.
          </p>
        </div>

        <button className="btn btn-secondary" onClick={loadBlockers}>
          <RefreshCw size={14} /> Refresh
        </button>
      </div>

      {error && <ErrorState error={error} onRetry={loadBlockers} />}

      {blockers.length === 0 ? (
        <EmptyState
          icon={CheckCircle2}
          title="Zero Active Blockers"
          message="All assessment tasks, worker pipelines, and scope authorizers are progressing normally."
        />
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
          {blockers.map((blk) => (
            <div
              key={blk.id}
              className="glass-panel"
              style={{
                padding: '18px 20px',
                borderLeft: `4px solid ${blk.severity === 'CRITICAL' ? '#ef4444' : '#facc15'}`,
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                gap: '16px',
              }}
            >
              <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <strong style={{ fontSize: '0.95rem', color: '#f8fafc' }}>{blk.title}</strong>
                  <span className="badge badge-warning">{blk.blocker_type}</span>
                  <span className="text-xs" style={{ color: '#64748b' }}>Owner: {blk.current_owner}</span>
                </div>

                <div style={{ fontSize: '0.825rem', color: '#cbd5e1' }}>
                  <strong>Reason:</strong> {blk.reason}
                </div>

                <div style={{ fontSize: '0.8rem', color: '#94a3b8' }}>
                  <strong>Impact:</strong> {blk.impact}
                </div>

                <div style={{
                  marginTop: '4px',
                  background: 'rgba(59, 130, 246, 0.08)',
                  padding: '6px 10px',
                  borderRadius: '4px',
                  fontSize: '0.78rem',
                  color: '#93c5fd',
                }}>
                  💡 <strong>Recommended Action:</strong> {blk.recommended_action}
                </div>
              </div>

              <button
                className="btn btn-primary"
                style={{ padding: '6px 14px', fontSize: '0.8rem', whiteSpace: 'nowrap' }}
                onClick={() => {
                  if (blk.blocker_type === 'APPROVAL_REQUIRED') onNavigate('approvals');
                  else if (blk.blocker_type === 'NO_TARGETS') onNavigate('projects');
                  else onNavigate('assessments');
                }}
              >
                <span>Resolve</span>
                <ArrowRight size={14} />
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
