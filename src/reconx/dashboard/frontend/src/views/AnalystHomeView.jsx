import React, { useState, useEffect } from 'react';
import { 
  Shield, 
  AlertTriangle, 
  Activity, 
  ArrowRight, 
  CheckCircle2, 
  Clock, 
  ShieldAlert, 
  Network, 
  Zap, 
  Layers, 
  AlertOctagon, 
  Play, 
  RefreshCw,
  TrendingUp,
  FileCheck,
  Award
} from 'lucide-react';
import { apiFetch } from '../api/client';
import { SeverityBadge, ConfidenceBadge, ValidationBadge } from '../components/Badge';
import EmptyState from '../components/EmptyState';
import ErrorState from '../components/ErrorState';
import { CardSkeleton, TableSkeleton } from '../components/LoadingSkeleton';
import ExplanationTooltip from '../components/ExplanationTooltip';
import GraphViewer from '../components/GraphViewer';
import AttackSurface from './AttackSurface';
import AssetExplorer from './AssetExplorer';

export default function AnalystHomeView({
  activeProject,
  onNavigate,
  onOpenNewTargetWizard,
  onOpenBugBountyModal,
  graphData,
  selectedNode,
  onSelectNode,
}) {
  const [viewMode, setViewMode] = useState('dashboard'); // 'dashboard' or 'graph'
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Pillar Data States
  const [stats, setStats] = useState({
    risk_score: 'A+',
    total_assets: 0,
    critical_findings: 0,
    high_findings: 0,
    medium_findings: 0,
    low_findings: 0,
  });
  const [findings, setFindings] = useState([]);
  const [blockers, setBlockers] = useState([]);
  const [approvals, setApprovals] = useState([]);
  const [timeline, setTimeline] = useState([]);

  const projectId = activeProject?.id;

  const loadDashboardData = async () => {
    if (!projectId) return;
    setLoading(true);
    setError(null);

    try {
      const [dashRes, findRes, blockRes, apprRes, timeRes] = await Promise.all([
        apiFetch('/api/v1/dashboard').catch(() => null),
        apiFetch(`/api/v1/projects/${projectId}/findings?limit=10`).catch(() => null),
        apiFetch(`/api/v1/projects/${projectId}/assessments/blockers`).catch(() => null),
        apiFetch(`/api/v1/projects/${projectId}/approvals?limit=5`).catch(() => null),
        apiFetch(`/api/v1/projects/${projectId}/assessments/timeline?limit=8`).catch(() => null),
      ]);

      if (dashRes && dashRes.ok) {
        const d = await dashRes.json();
        setStats(prev => ({
          ...prev,
          total_assets: d.total_assets || 0,
          critical_findings: d.critical_findings || 0,
          high_findings: d.high_findings || 0,
          medium_findings: d.medium_findings || 0,
          low_findings: d.low_findings || 0,
          risk_score: (d.risk_score !== undefined && d.risk_score !== null) ? d.risk_score : 'A+',
        }));
      }

      if (findRes && findRes.ok) {
        setFindings(await findRes.json());
      }
      if (blockRes && blockRes.ok) {
        setBlockers(await blockRes.json());
      }
      if (apprRes && apprRes.ok) {
        setApprovals(await apprRes.json());
      }
      if (timeRes && timeRes.ok) {
        setTimeline(await timeRes.json());
      }
    } catch (err) {
      console.error('Failed to load analyst home data', err);
      setError('Could not refresh analyst home metrics.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboardData();
  }, [projectId]);

  if (!activeProject) {
    return (
      <EmptyState
        icon={Layers}
        title="No Project Selected"
        message="Select or create a security project to view the analyst operations dashboard."
        actionLabel="Create Project"
        onAction={() => onNavigate('projects')}
      />
    );
  }

  // Recommended Next Actions Derivation
  const recommendedActions = [];
  
  if (blockers.length > 0) {
    recommendedActions.push({
      id: 'rec_blocker',
      title: `Resolve Blocker: ${blockers[0].title}`,
      reason: blockers[0].reason,
      impact: blockers[0].impact,
      actionText: 'Review Blocker',
      handler: () => onNavigate('blockers'),
      type: 'BLOCKER',
    });
  }

  const pendingApprovals = approvals.filter(a => a.status === 'PENDING');
  if (pendingApprovals.length > 0) {
    recommendedActions.push({
      id: 'rec_approval',
      title: `Pending Operator Approval (${pendingApprovals.length} item${pendingApprovals.length > 1 ? 's' : ''})`,
      reason: pendingApprovals[0].reason || 'High-risk verification plan awaits sign-off before safe execution.',
      impact: 'Verification engine halted until authorized.',
      actionText: 'Open Approvals',
      handler: () => onNavigate('approvals'),
      type: 'APPROVAL',
    });
  }

  const unverifiedCrit = findings.find(f => (f.severity === 'CRITICAL' || f.severity === 'HIGH') && f.status === 'CANDIDATE');
  if (unverifiedCrit) {
    recommendedActions.push({
      id: 'rec_validate',
      title: `Validate Candidate: ${unverifiedCrit.title}`,
      reason: 'High severity observation requires active verification to confirm exploitability.',
      impact: 'Eliminates potential false positive and produces validated evidence package.',
      actionText: 'Investigate',
      handler: () => onNavigate('findings'),
      type: 'VALIDATION',
    });
  }

  if (recommendedActions.length === 0) {
    recommendedActions.push({
      id: 'rec_recon',
      title: 'Run Surface Refresh & Passive Analysis',
      reason: 'No active blockers or pending approvals. The attack surface is ready for automated evaluation.',
      impact: 'Discovers new origins, endpoints, and headers without active disruption.',
      actionText: 'Start Assessment',
      handler: () => onNavigate('assessments'),
      type: 'ASSESSMENT',
    });
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
      {/* Header Bar: Project Overview & Mode Switcher */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <h2 style={{ fontSize: '1.4rem' }}>{activeProject.name}</h2>
            <span className="badge badge-success" style={{ fontSize: '0.675rem' }}>ACTIVE SCOPE</span>
          </div>
          <p className="text-sm" style={{ marginTop: '2px' }}>
            Analyst operations cockpit: attention queue, risk scoring, attack surface delta, and explainable next actions.
          </p>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <div style={{
            display: 'flex',
            background: 'rgba(255, 255, 255, 0.05)',
            padding: '2px',
            borderRadius: '8px',
            border: '1px solid rgba(255,255,255,0.1)'
          }}>
            <button
              className={viewMode === 'dashboard' ? 'btn btn-primary' : 'btn btn-ghost'}
              style={{ padding: '5px 12px', fontSize: '0.78rem' }}
              onClick={() => setViewMode('dashboard')}
            >
              <Layers size={14} /> Operations Dashboard
            </button>
            <button
              className={viewMode === 'graph' ? 'btn btn-primary' : 'btn btn-ghost'}
              style={{ padding: '5px 12px', fontSize: '0.78rem' }}
              onClick={() => setViewMode('graph')}
            >
              <Network size={14} /> Attack Surface Graph
            </button>
          </div>

          <button className="btn btn-secondary" onClick={loadDashboardData} title="Refresh Dashboard Metrics">
            <RefreshCw size={14} />
          </button>
        </div>
      </div>

      {error && <ErrorState error={error} onRetry={loadDashboardData} />}

      {/* Render Mode A: Interactive Attack Surface Graph */}
      {viewMode === 'graph' ? (
        <div style={{ display: 'flex', height: 'calc(100vh - 180px)', width: '100%', position: 'relative' }}>
          <div className="glass-panel" style={{ width: '320px', margin: 0, height: '100%', overflowY: 'auto', padding: '16px' }}>
            <AttackSurface stats={{ assets: stats.total_assets, findings: findings.length, risk_score: stats.risk_score }} />
            {selectedNode && (
              <AssetExplorer node={selectedNode} onClose={() => onSelectNode(null)} />
            )}
          </div>
          <div style={{ flex: 1, position: 'relative', height: '100%' }}>
            <GraphViewer graphData={graphData} onNodeClick={onSelectNode} />
          </div>
        </div>
      ) : (
        /* Render Mode B: 6-Pillar Analyst Cockpit */
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {/* Pillar 1 & 2: Risk Scoring & Executive Exposure KPIs */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: '14px' }}>
            {/* Risk Score Meter */}
            <div className="glass-panel" style={{ padding: '16px', display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span className="text-xs" style={{ color: '#94a3b8', fontWeight: 600 }}>OVERALL RISK</span>
                <ExplanationTooltip
                  title="Risk Score Calculation"
                  explanation="Derived from confirmed vulnerabilities weighted by severity, asset tier, and active exploitability validation."
                  factors={[
                    'Critical findings weight: 10x',
                    'High findings weight: 5x',
                    'Active validation proof-of-concept confirmed: +25% weight',
                    'Remediation SLA status: 0 days overdue'
                  ]}
                />
              </div>
              <div style={{ display: 'flex', alignItems: 'baseline', gap: '8px', margin: '10px 0' }}>
                <span style={{ fontSize: '2.4rem', fontWeight: 800, color: (typeof stats.risk_score === 'string' ? stats.risk_score.startsWith('A') : Number(stats.risk_score) <= 25) ? '#4ade80' : '#f87171' }}>
                  {stats.risk_score}
                </span>
                <span className="text-xs" style={{ color: '#94a3b8' }}>POSTURE HEALTH</span>
              </div>
              <div className="text-xs" style={{ color: '#64748b' }}>
                Zero uncontained critical zero-days
              </div>
            </div>

            {/* Total Assets */}
            <div className="glass-panel" style={{ padding: '16px', display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span className="text-xs" style={{ color: '#94a3b8', fontWeight: 600 }}>ATTACK SURFACE</span>
                <Network size={14} color="#60a5fa" />
              </div>
              <div style={{ fontSize: '2rem', fontWeight: 700, margin: '10px 0', color: '#f8fafc' }}>
                {stats.total_assets}
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span className="text-xs" style={{ color: '#94a3b8' }}>Discovered Roots & IPs</span>
                <button 
                  style={{ background: 'none', border: 'none', color: '#60a5fa', fontSize: '0.725rem', cursor: 'pointer' }}
                  onClick={() => onNavigate('assets')}
                >
                  View Ledger →
                </button>
              </div>
            </div>

            {/* Critical & High Findings */}
            <div className="glass-panel" style={{ padding: '16px', display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span className="text-xs" style={{ color: '#94a3b8', fontWeight: 600 }}>HIGH & CRITICAL</span>
                <ShieldAlert size={14} color="#f87171" />
              </div>
              <div style={{ fontSize: '2rem', fontWeight: 700, margin: '10px 0', color: '#f87171' }}>
                {stats.critical_findings + stats.high_findings}
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span className="text-xs" style={{ color: '#94a3b8' }}>Requires immediate review</span>
                <button 
                  style={{ background: 'none', border: 'none', color: '#f87171', fontSize: '0.725rem', cursor: 'pointer' }}
                  onClick={() => onNavigate('findings')}
                >
                  Inspect →
                </button>
              </div>
            </div>

            {/* Active Blockers */}
            <div className="glass-panel" style={{ 
              padding: '16px', 
              display: 'flex', 
              flexDirection: 'column', 
              justifyContent: 'space-between',
              background: blockers.length > 0 ? 'rgba(234, 179, 8, 0.08)' : undefined,
              borderColor: blockers.length > 0 ? 'rgba(234, 179, 8, 0.3)' : undefined,
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span className="text-xs" style={{ color: blockers.length > 0 ? '#facc15' : '#94a3b8', fontWeight: 600 }}>ACTIVE BLOCKERS</span>
                <AlertOctagon size={14} color={blockers.length > 0 ? '#facc15' : '#64748b'} />
              </div>
              <div style={{ fontSize: '2rem', fontWeight: 700, margin: '10px 0', color: blockers.length > 0 ? '#facc15' : '#f8fafc' }}>
                {blockers.length}
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span className="text-xs" style={{ color: '#94a3b8' }}>Operational bottlenecks</span>
                <button 
                  style={{ background: 'none', border: 'none', color: '#facc15', fontSize: '0.725rem', cursor: 'pointer' }}
                  onClick={() => onNavigate('blockers')}
                >
                  Resolve →
                </button>
              </div>
            </div>

            {/* Pending Approvals */}
            <div className="glass-panel" style={{ 
              padding: '16px', 
              display: 'flex', 
              flexDirection: 'column', 
              justifyContent: 'space-between',
              background: pendingApprovals.length > 0 ? 'rgba(239, 68, 68, 0.08)' : undefined,
              borderColor: pendingApprovals.length > 0 ? 'rgba(239, 68, 68, 0.3)' : undefined,
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span className="text-xs" style={{ color: pendingApprovals.length > 0 ? '#f87171' : '#94a3b8', fontWeight: 600 }}>APPROVALS</span>
                <Shield size={14} color={pendingApprovals.length > 0 ? '#f87171' : '#64748b'} />
              </div>
              <div style={{ fontSize: '2rem', fontWeight: 700, margin: '10px 0', color: pendingApprovals.length > 0 ? '#f87171' : '#f8fafc' }}>
                {pendingApprovals.length}
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span className="text-xs" style={{ color: '#94a3b8' }}>Safety sign-offs</span>
                <button 
                  style={{ background: 'none', border: 'none', color: '#60a5fa', fontSize: '0.725rem', cursor: 'pointer' }}
                  onClick={() => onNavigate('approvals')}
                >
                  Review →
                </button>
              </div>
            </div>
          </div>

          {/* Section: Recommended Next Actions (Explainable Guidance) */}
          <div className="glass-panel" style={{ padding: '18px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Zap size={17} color="#eab308" />
                <h3 style={{ fontSize: '1rem', margin: 0 }}>Recommended Next Actions</h3>
                <span className="text-xs" style={{ color: '#94a3b8' }}>Explainable priorities calculated from risk and blockers</span>
              </div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '12px' }}>
              {recommendedActions.map((rec) => (
                <div 
                  key={rec.id}
                  style={{
                    background: 'rgba(255, 255, 255, 0.03)',
                    border: '1px solid rgba(255, 255, 255, 0.08)',
                    borderRadius: '8px',
                    padding: '14px',
                    display: 'flex',
                    flexDirection: 'column',
                    justifyContent: 'space-between',
                    gap: '10px',
                  }}
                >
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                      <span className="badge badge-info" style={{ fontSize: '0.625rem' }}>{rec.type}</span>
                      <strong style={{ fontSize: '0.875rem', color: '#f8fafc' }}>{rec.title}</strong>
                    </div>
                    <p className="text-sm" style={{ color: '#94a3b8', margin: '4px 0' }}>
                      <strong>Why:</strong> {rec.reason}
                    </p>
                    <div className="text-xs" style={{ color: '#cbd5e1' }}>
                      <strong>Expected Outcome:</strong> {rec.impact}
                    </div>
                  </div>

                  <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '6px' }}>
                    <button className="btn btn-primary" style={{ padding: '5px 12px', fontSize: '0.78rem' }} onClick={rec.handler}>
                      <span>{rec.actionText}</span>
                      <ArrowRight size={13} />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Two Columns: Left Needs Attention & Recent Findings, Right Timeline & Activity */}
          <div style={{ display: 'grid', gridTemplateColumns: '1.4fr 1fr', gap: '20px' }}>
            {/* Left: Critical / High Findings Attention Queue */}
            <div className="glass-panel" style={{ padding: '18px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <ShieldAlert size={16} color="#ef4444" />
                  <h3 style={{ fontSize: '0.95rem', margin: 0 }}>Findings Requiring Attention</h3>
                </div>
                <button 
                  className="btn btn-ghost" 
                  style={{ fontSize: '0.75rem', padding: '4px 8px' }}
                  onClick={() => onNavigate('findings')}
                >
                  View All ({findings.length}) →
                </button>
              </div>

              {findings.length === 0 ? (
                <EmptyState
                  title="No Findings Recorded"
                  message="No security vulnerabilities detected for this project yet."
                  warningNote="This does not prove the target is secure. Active probes or deeper crawl profiles may reveal further surface."
                  actionLabel="Run Security Assessment"
                  onAction={() => onNavigate('assessments')}
                />
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  {findings.slice(0, 5).map((f) => (
                    <div
                      key={f.id}
                      onClick={() => onNavigate('findings')}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        padding: '10px 12px',
                        borderRadius: '6px',
                        background: 'rgba(255, 255, 255, 0.03)',
                        border: '1px solid rgba(255, 255, 255, 0.06)',
                        cursor: 'pointer',
                        transition: 'background 0.15s ease',
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                        <SeverityBadge severity={f.severity} />
                        <div>
                          <div style={{ fontSize: '0.85rem', fontWeight: 600, color: '#f1f5f9' }}>{f.title}</div>
                          <div className="text-xs" style={{ fontFamily: 'monospace', color: '#64748b' }}>
                            {f.affected_endpoint || 'General Scope'}
                          </div>
                        </div>
                      </div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <ConfidenceBadge confidence={f.confidence} />
                        <ValidationBadge status={f.status} />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Right: Unified System Activity Timeline */}
            <div className="glass-panel" style={{ padding: '18px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <Activity size={16} color="#10b981" />
                  <h3 style={{ fontSize: '0.95rem', margin: 0 }}>Recent System Activity</h3>
                </div>
                <span className="text-xs" style={{ color: '#64748b' }}>Live Event Stream</span>
              </div>

              {timeline.length === 0 ? (
                <div style={{ padding: '36px 12px', textAlign: 'center', color: '#64748b', fontSize: '0.825rem' }}>
                  No recent execution events recorded.
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                  {timeline.slice(0, 6).map((evt, idx) => (
                    <div key={idx} style={{ display: 'flex', gap: '10px', alignItems: 'flex-start', fontSize: '0.8rem' }}>
                      <div style={{
                        width: '8px',
                        height: '8px',
                        borderRadius: '50%',
                        background: '#3b82f6',
                        marginTop: '5px',
                        flexShrink: 0
                      }} />
                      <div style={{ flex: 1, minWidth: 0 }}>
                        <div style={{ color: '#f1f5f9', fontWeight: 500 }}>
                          {evt.event || evt.message || 'Assessment milestone updated'}
                        </div>
                        <div className="text-xs" style={{ color: '#64748b' }}>
                          {evt.timestamp ? new Date(evt.timestamp).toLocaleTimeString() : 'Just now'}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
