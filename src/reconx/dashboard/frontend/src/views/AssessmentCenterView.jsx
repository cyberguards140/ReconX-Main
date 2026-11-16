import React, { useState, useEffect } from 'react';
import { 
  PlaySquare, 
  Play, 
  Pause, 
  XOctagon, 
  Terminal, 
  AlertOctagon, 
  CheckCircle, 
  Clock, 
  Bug, 
  Layers, 
  RefreshCw,
  Plus
} from 'lucide-react';
import { apiFetch } from '../api/client';
import EmptyState from '../components/EmptyState';
import ErrorState from '../components/ErrorState';
import { TableSkeleton } from '../components/LoadingSkeleton';

export default function AssessmentCenterView({
  activeProject,
  onOpenTerminal,
  onOpenNewTargetWizard,
}) {
  const [assessments, setAssessments] = useState([]);
  const [selectedAssessment, setSelectedAssessment] = useState(null);
  const [blockers, setBlockers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const projectId = activeProject?.id;

  const loadData = async () => {
    if (!projectId) return;
    setLoading(true);
    setError(null);
    try {
      const [assRes, blkRes] = await Promise.all([
        apiFetch(`/api/v1/projects/${projectId}/assessments`),
        apiFetch(`/api/v1/projects/${projectId}/assessments/blockers`),
      ]);

      if (assRes.ok) {
        const data = await assRes.json();
        setAssessments(data);
        if (data.length > 0 && !selectedAssessment) {
          setSelectedAssessment(data[0]);
        }
      }
      if (blkRes.ok) {
        setBlockers(await blkRes.json());
      }
    } catch (err) {
      console.error('Failed to load assessment center data', err);
      setError('Failed to refresh assessment center data.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [projectId]);

  const handlePause = async (id) => {
    try {
      const res = await apiFetch(`/api/v1/projects/${projectId}/assessments/${id}/pause`, { method: 'POST' });
      if (res.ok) loadData();
    } catch (e) {
      console.error(e);
    }
  };

  const handleResume = async (id) => {
    try {
      const res = await apiFetch(`/api/v1/projects/${projectId}/assessments/${id}/resume`, { method: 'POST' });
      if (res.ok) loadData();
    } catch (e) {
      console.error(e);
    }
  };

  const handleCancel = async (id) => {
    try {
      const res = await apiFetch(`/api/v1/projects/${projectId}/assessments/${id}/cancel`, { method: 'POST' });
      if (res.ok) loadData();
    } catch (e) {
      console.error(e);
    }
  };

  if (!activeProject) {
    return (
      <EmptyState
        icon={PlaySquare}
        title="No Project Selected"
        message="Please select a project to view and manage security assessments."
      />
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
      {/* Header Bar */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <h2>Assessment Center</h2>
            <span className="badge badge-info">Continuous Security Validation</span>
          </div>
          <p className="text-sm" style={{ marginTop: '2px' }}>
            Unified command cockpit for target scope, active tasks, real-time progress, blockers, and findings.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '8px' }}>
          <button className="btn btn-secondary" onClick={loadData} title="Refresh Assessments">
            <RefreshCw size={14} /> Refresh
          </button>
          <button className="btn btn-primary" onClick={onOpenNewTargetWizard}>
            <Plus size={14} /> Start New Assessment
          </button>
        </div>
      </div>

      {error && <ErrorState error={error} onRetry={loadData} />}

      {/* Blockers Notification Banner if any */}
      {blockers.length > 0 && (
        <div style={{
          background: 'rgba(234, 179, 8, 0.1)',
          border: '1px solid rgba(234, 179, 8, 0.3)',
          borderRadius: '8px',
          padding: '12px 16px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <AlertOctagon size={18} color="#facc15" />
            <div>
              <strong style={{ fontSize: '0.85rem', color: '#fef08a' }}>
                {blockers.length} Active Operational Blocker{blockers.length > 1 ? 's' : ''} Detected
              </strong>
              <div className="text-xs" style={{ color: '#cbd5e1' }}>
                {blockers[0].title}: {blockers[0].recommended_action}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Assessment List & Inspector Workspace */}
      <div style={{ display: 'grid', gridTemplateColumns: selectedAssessment ? '1.1fr 1.9fr' : '1fr', gap: '20px' }}>
        {/* Left Column: Assessment Sessions Table */}
        <div className="glass-panel" style={{ padding: '16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
            <h3 style={{ fontSize: '0.95rem', margin: 0 }}>Assessment Sessions ({assessments.length})</h3>
          </div>

          {loading && assessments.length === 0 ? (
            <TableSkeleton rows={4} cols={3} />
          ) : assessments.length === 0 ? (
            <EmptyState
              icon={PlaySquare}
              title="No Active Assessments"
              message="No assessment sessions found for this project. Launch an assessment to evaluate security posture."
              actionLabel="Launch Assessment"
              onAction={onOpenNewTargetWizard}
            />
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {assessments.map((a) => {
                const isSelected = selectedAssessment?.id === a.id;
                return (
                  <div
                    key={a.id}
                    onClick={() => setSelectedAssessment(a)}
                    style={{
                      padding: '12px',
                      borderRadius: '8px',
                      background: isSelected ? 'rgba(59, 130, 246, 0.15)' : 'rgba(255, 255, 255, 0.02)',
                      border: `1px solid ${isSelected ? '#3b82f6' : 'rgba(255, 255, 255, 0.06)'}`,
                      cursor: 'pointer',
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                    }}
                  >
                    <div>
                      <div style={{ fontSize: '0.875rem', fontWeight: 600, color: '#f8fafc' }}>{a.name}</div>
                      <div className="text-xs" style={{ color: '#94a3b8', marginTop: '2px' }}>
                        Profile: <code>{a.profile}</code> • Status: <span style={{ color: a.status === 'COMPLETED' ? '#4ade80' : '#38bdf8' }}>{a.status}</span>
                      </div>
                    </div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <span className="badge badge-info" style={{ fontSize: '0.65rem' }}>
                        {a.tasks_completed || 0} / {a.tasks_total || 0} TASKS
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Right Column: Selected Assessment Details & Telemetry */}
        {selectedAssessment ? (
          <div className="glass-panel" style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
              <div>
                <h3 style={{ margin: 0, fontSize: '1.15rem' }}>{selectedAssessment.name}</h3>
                <div style={{ display: 'flex', gap: '8px', marginTop: '6px' }}>
                  <span className="badge badge-info">PROFILE: {selectedAssessment.profile}</span>
                  <span className="badge badge-success">STATUS: {selectedAssessment.status}</span>
                  {selectedAssessment.dry_run && <span className="badge badge-warning">DRY RUN</span>}
                </div>
              </div>

              {/* Assessment Controls */}
              <div style={{ display: 'flex', gap: '8px' }}>
                {selectedAssessment.status === 'RUNNING' && (
                  <button className="btn btn-secondary" onClick={() => handlePause(selectedAssessment.id)} style={{ fontSize: '0.75rem', padding: '5px 10px' }}>
                    <Pause size={13} /> Pause
                  </button>
                )}
                {selectedAssessment.status === 'PAUSED' && (
                  <button className="btn btn-primary" onClick={() => handleResume(selectedAssessment.id)} style={{ fontSize: '0.75rem', padding: '5px 10px' }}>
                    <Play size={13} /> Resume
                  </button>
                )}
                {selectedAssessment.status !== 'COMPLETED' && selectedAssessment.status !== 'CANCELLED' && (
                  <button className="btn btn-danger" onClick={() => handleCancel(selectedAssessment.id)} style={{ fontSize: '0.75rem', padding: '5px 10px' }}>
                    <XOctagon size={13} /> Cancel
                  </button>
                )}
                <button 
                  className="btn btn-secondary" 
                  onClick={() => onOpenTerminal(selectedAssessment.id)}
                  style={{ fontSize: '0.75rem', padding: '5px 10px' }}
                  title="Open Live Execution Terminal"
                >
                  <Terminal size={13} /> Live Console
                </button>
              </div>
            </div>

            {/* Assessment Progress Bar */}
            <div style={{ background: 'rgba(0,0,0,0.25)', padding: '14px', borderRadius: '8px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px', fontSize: '0.8rem' }}>
                <span style={{ color: '#94a3b8' }}>Overall Assessment Execution Progress</span>
                <span style={{ color: '#60a5fa', fontWeight: 'bold' }}>
                  {selectedAssessment.progress_percent || 0}%
                </span>
              </div>
              <div style={{ width: '100%', height: '8px', background: 'rgba(255,255,255,0.08)', borderRadius: '4px', overflow: 'hidden' }}>
                <div style={{
                  width: `${selectedAssessment.progress_percent || 0}%`,
                  height: '100%',
                  background: 'linear-gradient(90deg, #3b82f6, #10b981)',
                  transition: 'width 0.3s ease',
                }} />
              </div>
            </div>

            {/* Assessment Telemetry Grid */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '10px' }}>
              <div style={{ background: 'rgba(255,255,255,0.02)', padding: '12px', borderRadius: '6px', textAlign: 'center' }}>
                <div className="text-xs" style={{ color: '#94a3b8' }}>Active Tasks</div>
                <div style={{ fontSize: '1.3rem', fontWeight: 'bold', color: '#60a5fa', marginTop: '4px' }}>
                  {selectedAssessment.active_tasks_count || 0}
                </div>
              </div>
              <div style={{ background: 'rgba(255,255,255,0.02)', padding: '12px', borderRadius: '6px', textAlign: 'center' }}>
                <div className="text-xs" style={{ color: '#94a3b8' }}>Completed Tasks</div>
                <div style={{ fontSize: '1.3rem', fontWeight: 'bold', color: '#4ade80', marginTop: '4px' }}>
                  {selectedAssessment.completed_tasks_count || 0}
                </div>
              </div>
              <div style={{ background: 'rgba(255,255,255,0.02)', padding: '12px', borderRadius: '6px', textAlign: 'center' }}>
                <div className="text-xs" style={{ color: '#94a3b8' }}>Failed Tasks</div>
                <div style={{ fontSize: '1.3rem', fontWeight: 'bold', color: '#f87171', marginTop: '4px' }}>
                  {selectedAssessment.failed_tasks_count || 0}
                </div>
              </div>
              <div style={{ background: 'rgba(255,255,255,0.02)', padding: '12px', borderRadius: '6px', textAlign: 'center' }}>
                <div className="text-xs" style={{ color: '#94a3b8' }}>Findings Discovered</div>
                <div style={{ fontSize: '1.3rem', fontWeight: 'bold', color: '#facc15', marginTop: '4px' }}>
                  {selectedAssessment.findings_count || 0}
                </div>
              </div>
            </div>

            {/* Scope & Authorization Details */}
            <div style={{ background: 'rgba(255,255,255,0.02)', padding: '14px', borderRadius: '8px', fontSize: '0.825rem' }}>
              <div style={{ fontWeight: 600, color: '#60a5fa', marginBottom: '6px' }}>Scope & Authorization Profile</div>
              <div style={{ color: '#cbd5e1' }}>
                <strong>Project Scope:</strong> {activeProject.name} (ID: <code>{activeProject.id}</code>)
              </div>
              <div style={{ color: '#94a3b8', marginTop: '4px' }}>
                AST Zero-shell execution invariant strictly enforced. Safe-harbor boundaries active.
              </div>
            </div>
          </div>
        ) : (
          <div className="glass-panel" style={{ padding: '32px', textAlign: 'center', color: '#94a3b8' }}>
            Select an assessment session on the left to inspect real-time progress and telemetry.
          </div>
        )}
      </div>
    </div>
  );
}
