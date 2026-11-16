import React, { useState, useEffect } from 'react';
import {
  Award,
  Target,
  FileText,
  ShieldCheck,
  ShieldAlert,
  Play,
  CheckCircle2,
  AlertTriangle,
  ExternalLink,
  Search,
  Plus,
  RefreshCw,
  Clock,
  DollarSign,
  Copy,
  Zap
} from 'lucide-react';
import EmptyState from '../components/EmptyState';

function Badge({ children, variant = 'neutral' }) {
  const styles = {
    neutral: { background: 'rgba(255, 255, 255, 0.08)', color: '#94a3b8' },
    success: { background: 'rgba(16, 185, 129, 0.15)', color: '#10b981' },
    warning: { background: 'rgba(234, 179, 8, 0.15)', color: '#eab308' },
    danger: { background: 'rgba(239, 68, 68, 0.15)', color: '#ef4444' },
    info: { background: 'rgba(59, 130, 246, 0.15)', color: '#3b82f6' },
  };
  const st = styles[variant] || styles.neutral;
  return (
    <span
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        padding: '2px 8px',
        borderRadius: '4px',
        fontSize: '12px',
        fontWeight: 500,
        ...st,
      }}
    >
      {children}
    </span>
  );
}

export default function BugBountyCenterView({ activeProject, initialTab = 'programs' }) {
  const [activeSubTab, setActiveSubTab] = useState(initialTab);
  const [programs, setPrograms] = useState([]);
  const [selectedProgram, setSelectedProgram] = useState(null);
  const [researchQueue, setResearchQueue] = useState([]);
  const [researchSessions, setResearchSessions] = useState([]);
  const [reportDrafts, setReportDrafts] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);

  // Scope checker state
  const [testTarget, setTestTarget] = useState('');
  const [scopeResult, setScopeResult] = useState(null);
  const [checkingScope, setCheckingScope] = useState(false);

  // New report form state
  const [newReport, setNewReport] = useState({
    title: '',
    affected_asset: '',
    affected_endpoint: '',
    impact: '',
    steps_to_reproduce: '',
    observed_result: '',
    expected_result: '',
    evidence_text: '',
    platform: 'HACKERONE'
  });
  const [reportExportResult, setReportExportResult] = useState(null);

  const projectId = activeProject?.id || 'default';

  useEffect(() => {
    loadBugBountyData();
  }, [projectId]);

  const loadBugBountyData = async () => {
    setLoading(true);
    try {
      // 1. Fetch programs
      const progRes = await fetch(`/api/v1/projects/${projectId}/bug-bounty/programs`);
      if (progRes.ok) {
        const progData = await progRes.json();
        setPrograms(progData);
        if (progData.length > 0 && !selectedProgram) {
          setSelectedProgram(progData[0]);
        }
      }

      // 2. Fetch research queue
      const queueRes = await fetch(`/api/v1/projects/${projectId}/bug-bounty/research-queue`);
      if (queueRes.ok) {
        const qData = await queueRes.json();
        setResearchQueue(qData);
      }

      // 3. Fetch sessions
      const sessRes = await fetch(`/api/v1/projects/${projectId}/bug-bounty/research-sessions`);
      if (sessRes.ok) {
        const sData = await sessRes.json();
        setResearchSessions(sData);
      }

      // 4. Fetch reports
      const repRes = await fetch(`/api/v1/projects/${projectId}/bug-bounty/reports`);
      if (repRes.ok) {
        const rData = await repRes.json();
        setReportDrafts(rData);
      }

      // 5. Fetch analytics
      const anaRes = await fetch(`/api/v1/projects/${projectId}/bug-bounty/analytics`);
      if (anaRes.ok) {
        const aData = await anaRes.json();
        setAnalytics(aData);
      }
    } catch (err) {
      console.error('Failed to load bug bounty data', err);
    } finally {
      setLoading(false);
    }
  };

  const handleCheckScope = async (e) => {
    e.preventDefault();
    if (!testTarget.trim() || !selectedProgram) return;
    setCheckingScope(true);
    try {
      const res = await fetch(`/api/v1/projects/${projectId}/bug-bounty/programs/${selectedProgram.id}/scope/check`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ target: testTarget.trim() }),
      });
      if (res.ok) {
        const data = await res.json();
        setScopeResult(data);
      }
    } catch (err) {
      console.error('Scope check failed', err);
    } finally {
      setCheckingScope(false);
    }
  };

  const handleStartSession = async (targetVal, objective = 'EXPLORE_ATTACK_SURFACE') => {
    if (!selectedProgram) return;
    try {
      const res = await fetch(`/api/v1/projects/${projectId}/bug-bounty/research-sessions`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          program_id: selectedProgram.id,
          target: targetVal,
          objective,
          notes: 'Started from Research Queue',
        }),
      });
      if (res.ok) {
        const newSess = await res.json();
        setResearchSessions([newSess, ...researchSessions]);
        setActiveSubTab('sessions');
      }
    } catch (err) {
      console.error('Failed to start session', err);
    }
  };

  const handleExportReport = async (reportId) => {
    try {
      const res = await fetch(`/api/v1/projects/${projectId}/bug-bounty/reports/${reportId}/export`, {
        method: 'POST',
      });
      if (res.ok) {
        const data = await res.json();
        setReportExportResult(data);
      }
    } catch (err) {
      console.error('Export failed', err);
    }
  };

  return (
    <div className="bug-bounty-workspace" style={{ padding: '24px', maxWidth: '1400px', margin: '0 auto' }}>
      {/* Header with Title & Key Metrics */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <div>
          <h1 style={{ margin: 0, fontSize: '24px', display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Award className="text-primary" size={28} />
            Bug Bounty Operating System
          </h1>
          <p style={{ margin: '4px 0 0 0', color: 'var(--text-muted)', fontSize: '14px' }}>
            Dedicated research, scope intelligence, and finding lifecycle management workspace.
          </p>
        </div>
        <div style={{ display: 'flex', gap: '12px' }}>
          <button
            className="btn btn-secondary"
            onClick={loadBugBountyData}
            style={{ display: 'flex', alignItems: 'center', gap: '6px' }}
          >
            <RefreshCw size={14} /> Refresh
          </button>
        </div>
      </div>

      {/* Metric Summary Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: '16px', marginBottom: '24px' }}>
        <div className="card" style={{ padding: '16px', background: 'var(--card-bg)', border: '1px solid var(--border-color)', borderRadius: '8px' }}>
          <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Active Programs</div>
          <div style={{ fontSize: '22px', fontWeight: 'bold', marginTop: '4px' }}>
            {analytics?.active_programs_count || programs.length}
          </div>
        </div>
        <div className="card" style={{ padding: '16px', background: 'var(--card-bg)', border: '1px solid var(--border-color)', borderRadius: '8px' }}>
          <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Research Leads</div>
          <div style={{ fontSize: '22px', fontWeight: 'bold', marginTop: '4px', color: '#a855f7' }}>
            {researchQueue.length}
          </div>
        </div>
        <div className="card" style={{ padding: '16px', background: 'var(--card-bg)', border: '1px solid var(--border-color)', borderRadius: '8px' }}>
          <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Active Sessions</div>
          <div style={{ fontSize: '22px', fontWeight: 'bold', marginTop: '4px', color: '#3b82f6' }}>
            {researchSessions.filter(s => s.status === 'ACTIVE').length}
          </div>
        </div>
        <div className="card" style={{ padding: '16px', background: 'var(--card-bg)', border: '1px solid var(--border-color)', borderRadius: '8px' }}>
          <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Report Drafts</div>
          <div style={{ fontSize: '22px', fontWeight: 'bold', marginTop: '4px', color: '#10b981' }}>
            {reportDrafts.length}
          </div>
        </div>
        <div className="card" style={{ padding: '16px', background: 'var(--card-bg)', border: '1px solid var(--border-color)', borderRadius: '8px' }}>
          <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Total Bounties Awarded</div>
          <div style={{ fontSize: '22px', fontWeight: 'bold', marginTop: '4px', color: '#eab308' }}>
            ${analytics?.total_bounties_earned?.toLocaleString() || '0.00'}
          </div>
        </div>
      </div>

      {/* Subtab Navigation */}
      <div style={{ display: 'flex', borderBottom: '1px solid var(--border-color)', marginBottom: '20px', gap: '8px' }}>
        {[
          { id: 'programs', label: 'Programs & Profile', icon: Award },
          { id: 'queue', label: 'Research Queue ("What should I hunt?")', icon: Target },
          { id: 'sessions', label: 'Hunting Sessions', icon: Play },
          { id: 'reports', label: 'Report Builder & Quality Gate', icon: FileText },
          { id: 'scope_checker', label: 'Scope Conflict Inspector', icon: ShieldCheck },
        ].map(tab => {
          const Icon = tab.icon;
          const isActive = activeSubTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveSubTab(tab.id)}
              style={{
                padding: '10px 16px',
                border: 'none',
                background: 'transparent',
                cursor: 'pointer',
                borderBottom: isActive ? '2px solid var(--primary-color, #3b82f6)' : '2px solid transparent',
                color: isActive ? 'var(--primary-color, #3b82f6)' : 'var(--text-muted)',
                fontWeight: isActive ? 600 : 400,
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                fontSize: '14px'
              }}
            >
              <Icon size={16} />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab 1: Programs & Profile */}
      {activeSubTab === 'programs' && (
        <div style={{ display: 'grid', gridTemplateColumns: '320px 1fr', gap: '20px' }}>
          {/* Programs List */}
          <div style={{ border: '1px solid var(--border-color)', borderRadius: '8px', background: 'var(--card-bg)', overflow: 'hidden' }}>
            <div style={{ padding: '12px 16px', borderBottom: '1px solid var(--border-color)', fontWeight: 600, fontSize: '14px' }}>
              Bounty Programs ({programs.length})
            </div>
            <div style={{ maxHeight: '600px', overflowY: 'auto' }}>
              {programs.length === 0 ? (
                <div style={{ padding: '24px', textAlign: 'center', color: 'var(--text-muted)' }}>
                  No programs found.
                </div>
              ) : (
                programs.map(prog => (
                  <div
                    key={prog.id}
                    onClick={() => setSelectedProgram(prog)}
                    style={{
                      padding: '12px 16px',
                      borderBottom: '1px solid var(--border-color)',
                      cursor: 'pointer',
                      background: selectedProgram?.id === prog.id ? 'rgba(59, 130, 246, 0.1)' : 'transparent',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span style={{ fontWeight: 600, fontSize: '14px' }}>{prog.name}</span>
                      <Badge variant={prog.status === 'ACTIVE' ? 'success' : 'neutral'}>{prog.status}</Badge>
                    </div>
                    <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '4px' }}>
                      {prog.platform} • {prog.program_type || 'PUBLIC_BOUNTY'}
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          {/* Selected Program Profile View */}
          {selectedProgram ? (
            <div style={{ border: '1px solid var(--border-color)', borderRadius: '8px', background: 'var(--card-bg)', padding: '24px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '16px' }}>
                <div>
                  <h2 style={{ margin: 0, fontSize: '20px' }}>{selectedProgram.name}</h2>
                  <div style={{ display: 'flex', gap: '8px', marginTop: '8px', alignItems: 'center' }}>
                    <Badge variant="info">{selectedProgram.platform}</Badge>
                    <Badge variant="neutral">{selectedProgram.program_type || 'PUBLIC_BOUNTY'}</Badge>
                    {selectedProgram.safe_harbor && <Badge variant="success">Safe Harbor Enforced</Badge>}
                  </div>
                </div>
                <div style={{ textAlign: 'right' }}>
                  <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Bounty Range</div>
                  <div style={{ fontSize: '18px', fontWeight: 'bold', color: '#eab308' }}>
                    ${selectedProgram.minimum_reward || 0} – ${selectedProgram.maximum_reward || 5000} {selectedProgram.reward_currency || 'USD'}
                  </div>
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px', marginBottom: '20px', padding: '16px', background: 'rgba(255, 255, 255, 0.02)', borderRadius: '6px' }}>
                <div>
                  <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Response Expectation</div>
                  <div style={{ fontSize: '14px', marginTop: '2px' }}>{selectedProgram.response_expectation || 'Triage within 2 business days'}</div>
                </div>
                <div>
                  <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Scope Version</div>
                  <div style={{ fontSize: '14px', marginTop: '2px' }}>v{selectedProgram.scope_version}</div>
                </div>
              </div>

              <div style={{ marginBottom: '20px' }}>
                <h4 style={{ margin: '0 0 8px 0', fontSize: '14px' }}>Description</h4>
                <p style={{ margin: 0, fontSize: '13px', color: 'var(--text-muted)' }}>
                  {selectedProgram.description || 'No description provided.'}
                </p>
              </div>

              <div style={{ display: 'flex', gap: '12px', marginTop: '24px' }}>
                <button
                  className="btn btn-primary"
                  onClick={() => setActiveSubTab('scope_checker')}
                  style={{ display: 'flex', alignItems: 'center', gap: '6px' }}
                >
                  <ShieldCheck size={14} /> Inspect Scope
                </button>
                <button
                  className="btn btn-secondary"
                  onClick={() => setActiveSubTab('queue')}
                  style={{ display: 'flex', alignItems: 'center', gap: '6px' }}
                >
                  <Target size={14} /> View Program Leads
                </button>
              </div>
            </div>
          ) : (
            <EmptyState title="No program selected" message="Select a program from the left panel to inspect its profile and scope." />
          )}
        </div>
      )}

      {/* Tab 2: Research Queue ("What should I hunt?") */}
      {activeSubTab === 'queue' && (
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <h3 style={{ margin: 0, fontSize: '16px' }}>
              Top Research Leads ({researchQueue.length})
            </h3>
            <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
              Prioritized by Research Opportunity Score (distinct from vulnerability severity)
            </span>
          </div>

          {researchQueue.length === 0 ? (
            <EmptyState
              title="Research Queue is empty"
              message="Add program targets or synthesize opportunities from discovered attack surface."
              actionLabel="Synthesize Opportunities"
              onAction={async () => {
                if (!selectedProgram) return;
                await fetch(`/api/v1/projects/${projectId}/bug-bounty/programs/${selectedProgram.id}/opportunities/generate`, { method: 'POST' });
                loadBugBountyData();
              }}
            />
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {researchQueue.map(item => (
                <div
                  key={item.id}
                  style={{
                    border: '1px solid var(--border-color)',
                    borderRadius: '8px',
                    padding: '16px',
                    background: 'var(--card-bg)',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                  }}
                >
                  <div style={{ flex: 1, paddingRight: '16px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span style={{ fontWeight: 600, fontSize: '15px' }}>{item.target_value}</span>
                      <Badge variant={item.opportunity_score >= 70 ? 'danger' : item.opportunity_score >= 50 ? 'warning' : 'info'}>
                        Opp Score: {item.opportunity_score.toFixed(1)}
                      </Badge>
                      <Badge variant="neutral">{item.estimated_effort} Effort</Badge>
                    </div>
                    <div style={{ fontSize: '13px', color: 'var(--text-color)', marginTop: '6px' }}>
                      {item.reason}
                    </div>
                    {item.potential_vulnerability_classes?.length > 0 && (
                      <div style={{ display: 'flex', gap: '6px', marginTop: '8px' }}>
                        {item.potential_vulnerability_classes.map((vc, idx) => (
                          <span
                            key={idx}
                            style={{
                              fontSize: '11px',
                              padding: '2px 8px',
                              borderRadius: '4px',
                              background: 'rgba(255, 255, 255, 0.05)',
                              color: 'var(--text-muted)',
                            }}
                          >
                            {vc}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>

                  <div>
                    <button
                      className="btn btn-primary"
                      onClick={() => handleStartSession(item.target_value, 'EXPLORE_OPPORTUNITY')}
                      style={{ display: 'flex', alignItems: 'center', gap: '6px', whiteSpace: 'nowrap' }}
                    >
                      <Play size={14} /> Start Hunting
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab 3: Research Sessions */}
      {activeSubTab === 'sessions' && (
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <h3 style={{ margin: 0, fontSize: '16px' }}>Hunting Sessions ({researchSessions.length})</h3>
          </div>

          {researchSessions.length === 0 ? (
            <EmptyState title="No active research sessions" message="Start a hunting session from the Research Queue to track evidence and findings." />
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {researchSessions.map(sess => (
                <div
                  key={sess.id}
                  style={{
                    border: '1px solid var(--border-color)',
                    borderRadius: '8px',
                    padding: '16px',
                    background: 'var(--card-bg)',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                      <span style={{ fontWeight: 600, fontSize: '15px' }}>{sess.target}</span>
                      <Badge variant={sess.status === 'ACTIVE' ? 'success' : 'neutral'}>{sess.status}</Badge>
                    </div>
                    <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
                      Objective: {sess.objective}
                    </span>
                  </div>

                  <div style={{ fontSize: '13px', color: 'var(--text-muted)', marginTop: '8px' }}>
                    {sess.notes || 'No session notes recorded.'}
                  </div>

                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '12px', borderTop: '1px solid var(--border-color)', paddingTop: '10px' }}>
                    <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
                      Session ID: <code>{sess.id}</code>
                    </span>
                    <button
                      className="btn btn-secondary"
                      onClick={() => setActiveSubTab('reports')}
                      style={{ fontSize: '12px', padding: '4px 10px' }}
                    >
                      Draft Report for Target
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab 4: Report Builder & Quality Gate */}
      {activeSubTab === 'reports' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 400px', gap: '20px' }}>
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <h3 style={{ margin: 0, fontSize: '16px' }}>Report Drafts ({reportDrafts.length})</h3>
            </div>

            {reportDrafts.length === 0 ? (
              <EmptyState title="No report drafts" message="Draft a report from an investigated finding to run through the 11-section quality gate." />
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {reportDrafts.map(rep => (
                  <div
                    key={rep.id}
                    style={{
                      border: '1px solid var(--border-color)',
                      borderRadius: '8px',
                      padding: '16px',
                      background: 'var(--card-bg)',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span style={{ fontWeight: 600, fontSize: '15px' }}>{rep.title}</span>
                      <div style={{ display: 'flex', gap: '8px' }}>
                        <Badge variant={rep.quality_gate_passed ? 'success' : 'warning'}>
                          {rep.quality_gate_passed ? 'Quality Gate: PASSED' : 'Quality Gate: NEEDS REVIEW'}
                        </Badge>
                        <Badge variant="info">{rep.platform}</Badge>
                      </div>
                    </div>

                    <div style={{ fontSize: '13px', color: 'var(--text-muted)', marginTop: '8px' }}>
                      Target: <code>{rep.affected_asset}</code> | Endpoint: <code>{rep.affected_endpoint}</code>
                    </div>

                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '12px', paddingTop: '10px', borderTop: '1px solid var(--border-color)' }}>
                      <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
                        Duplicate Risk Score: <strong>{(rep.duplicate_risk_score * 100).toFixed(0)}%</strong>
                      </span>
                      <button
                        className="btn btn-primary"
                        onClick={() => handleExportReport(rep.id)}
                        style={{ fontSize: '12px', padding: '4px 12px' }}
                      >
                        Export Report
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Quality Gate Inspector / Export Preview Panel */}
          <div style={{ border: '1px solid var(--border-color)', borderRadius: '8px', padding: '16px', background: 'var(--card-bg)' }}>
            <h4 style={{ margin: '0 0 12px 0', fontSize: '15px' }}>11-Section Quality Gate</h4>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '13px' }}>
              {[
                '1. Clear & Concise Title',
                '2. Affected Target Asset',
                '3. Affected Vulnerable Endpoint',
                '4. Observed Behavior Description',
                '5. Expected Behavior Specification',
                '6. Concrete Security Impact',
                '7. Step-by-Step Reproduction',
                '8. Technical Evidence / Provenance',
                '9. Validation Verification Status',
                '10. Scope Confirmation (In-Scope)',
                '11. Authorization Verification',
              ].map((item, idx) => (
                <div key={idx} style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <CheckCircle2 size={14} color="#10b981" />
                  <span>{item}</span>
                </div>
              ))}
            </div>

            {reportExportResult && (
              <div style={{ marginTop: '20px', borderTop: '1px solid var(--border-color)', paddingTop: '16px' }}>
                <h5 style={{ margin: '0 0 8px 0', fontSize: '13px' }}>Export Preview ({reportExportResult.platform})</h5>
                <pre
                  style={{
                    fontSize: '11px',
                    background: 'rgba(0,0,0,0.3)',
                    padding: '8px',
                    borderRadius: '4px',
                    maxHeight: '200px',
                    overflowY: 'auto',
                    whiteSpace: 'pre-wrap',
                  }}
                >
                  {reportExportResult.content}
                </pre>
                <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '8px' }}>
                  Portal: <a href={reportExportResult.submission_portal_url} target="_blank" rel="noreferrer">{reportExportResult.submission_portal_url}</a>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab 5: Scope Conflict Inspector */}
      {activeSubTab === 'scope_checker' && (
        <div style={{ maxWidth: '800px', border: '1px solid var(--border-color)', borderRadius: '8px', padding: '24px', background: 'var(--card-bg)' }}>
          <h3 style={{ margin: '0 0 12px 0', fontSize: '18px' }}>Scope Conflict Inspector</h3>
          <p style={{ margin: '0 0 20px 0', fontSize: '13px', color: 'var(--text-muted)' }}>
            Deterministically evaluates candidate domains, URLs, wildcards, and CIDRs against program scope rules.
            <strong> OUT_OF_SCOPE rules strictly take precedence over IN_SCOPE rules.</strong>
          </p>

          <form onSubmit={handleCheckScope} style={{ display: 'flex', gap: '10px', marginBottom: '20px' }}>
            <input
              type="text"
              className="input"
              placeholder="e.g. api.target.com or https://target.com/admin"
              value={testTarget}
              onChange={(e) => setTestTarget(e.target.value)}
              style={{ flex: 1 }}
            />
            <button
              type="submit"
              className="btn btn-primary"
              disabled={checkingScope || !testTarget.trim()}
              style={{ display: 'flex', alignItems: 'center', gap: '6px' }}
            >
              <Search size={14} /> Check Target
            </button>
          </form>

          {scopeResult && (
            <div
              style={{
                border: `1px solid ${scopeResult.allowed ? '#10b981' : '#ef4444'}`,
                borderRadius: '6px',
                padding: '16px',
                background: scopeResult.allowed ? 'rgba(16, 185, 129, 0.05)' : 'rgba(239, 68, 68, 0.05)',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontWeight: 600, fontSize: '16px' }}>{scopeResult.target}</span>
                <Badge variant={scopeResult.allowed ? 'success' : 'danger'}>
                  {scopeResult.status}
                </Badge>
              </div>
              <div style={{ fontSize: '13px', marginTop: '8px' }}>
                <strong>Reasoning:</strong> {scopeResult.reason}
              </div>
              <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '4px' }}>
                Normalized form: <code>{scopeResult.normalized_target}</code>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
