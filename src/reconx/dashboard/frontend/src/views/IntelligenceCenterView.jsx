import React, { useState, useEffect } from 'react';
import { 
  Network, 
  Search, 
  Lightbulb, 
  Compass, 
  CheckCircle2, 
  AlertTriangle, 
  RefreshCw, 
  ShieldAlert,
  Layers,
  ArrowRight,
  TrendingUp,
  Cpu,
  ShieldCheck,
  FileCheck,
  Clock,
  ThumbsUp,
  ThumbsDown,
  Activity,
  Zap,
  Lock
} from 'lucide-react';
import { apiFetch } from '../api/client';

export default function IntelligenceCenterView({ activeProject }) {
  const [activeTab, setActiveTab] = useState('opportunities');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Data states
  const [opportunityScores, setOpportunityScores] = useState([]);
  const [hypotheses, setHypotheses] = useState([]);
  const [decisions, setDecisions] = useState([]);
  const [regressions, setRegressions] = useState([]);
  const [cases, setCases] = useState([]);
  const [approvals, setApprovals] = useState([]);
  const [timeline, setTimeline] = useState([]);
  const [doctorReport, setDoctorReport] = useState(null);

  // Action states
  const [selectedCaseDossier, setSelectedCaseDossier] = useState(null);
  const [evalTarget, setEvalTarget] = useState('');
  const [actionInProgress, setActionInProgress] = useState(false);

  const fetchTabContent = async () => {
    if (!activeProject?.id) return;
    setLoading(true);
    setError(null);

    try {
      if (activeTab === 'opportunities') {
        const res = await apiFetch(`/api/v1/projects/${activeProject.id}/intelligence/opportunity-scores`);
        if (res.ok) setOpportunityScores(await res.json());
      } else if (activeTab === 'hypotheses') {
        const res = await apiFetch(`/api/v1/projects/${activeProject.id}/intelligence/hypotheses`);
        if (res.ok) setHypotheses(await res.json());
      } else if (activeTab === 'decisions') {
        const res = await apiFetch(`/api/v1/projects/${activeProject.id}/intelligence/decisions`);
        if (res.ok) setDecisions(await res.json());
      } else if (activeTab === 'regressions') {
        const res = await apiFetch(`/api/v1/projects/${activeProject.id}/intelligence/regressions`);
        if (res.ok) setRegressions(await res.json());
      } else if (activeTab === 'cases') {
        const res = await apiFetch(`/api/v1/projects/${activeProject.id}/intelligence/cases`);
        if (res.ok) setCases(await res.json());
      } else if (activeTab === 'approvals') {
        const res = await apiFetch(`/api/v1/projects/${activeProject.id}/intelligence/approvals`);
        if (res.ok) setApprovals(await res.json());
      } else if (activeTab === 'timeline') {
        const res = await apiFetch(`/api/v1/projects/${activeProject.id}/intelligence/timeline`);
        if (res.ok) setTimeline(await res.json());
      } else if (activeTab === 'doctor') {
        const res = await apiFetch(`/api/v1/projects/${activeProject.id}/intelligence/doctor`);
        if (res.ok) setDoctorReport(await res.json());
      }
    } catch (err) {
      console.error('Failed to load tab content:', err);
      setError(err.message || 'Failed loading intelligence data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTabContent();
  }, [activeProject?.id, activeTab]);

  const handleCalculateScore = async (e) => {
    e.preventDefault();
    if (!evalTarget.trim() || !activeProject?.id) return;
    setActionInProgress(true);
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/intelligence/opportunity-scores/calculate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ target: evalTarget.trim(), asset_type: 'ENDPOINT' }),
      });
      if (res.ok) {
        setEvalTarget('');
        await fetchTabContent();
      }
    } catch (err) {
      console.error(err);
    } finally {
      setActionInProgress(false);
    }
  };

  const handleGenerateHypotheses = async (target) => {
    if (!activeProject?.id || !target) return;
    setActionInProgress(true);
    try {
      await apiFetch(`/api/v1/projects/${activeProject.id}/intelligence/hypotheses/generate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ target }),
      });
      setActiveTab('hypotheses');
    } catch (err) {
      console.error(err);
    } finally {
      setActionInProgress(false);
    }
  };

  const handleDecideApproval = async (approvalId, approved) => {
    if (!activeProject?.id) return;
    setActionInProgress(true);
    try {
      await apiFetch(`/api/v1/projects/${activeProject.id}/intelligence/approvals/${approvalId}/decide`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ approver_id: 'web-analyst', approved, rejection_reason: approved ? '' : 'Denied by analyst' }),
      });
      await fetchTabContent();
    } catch (err) {
      console.error(err);
    } finally {
      setActionInProgress(false);
    }
  };

  const handleViewDossier = async (caseId) => {
    if (!activeProject?.id) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/intelligence/cases/${caseId}/dossier`);
      if (res.ok) {
        const data = await res.json();
        setSelectedCaseDossier(data.dossier_markdown);
      }
    } catch (err) {
      console.error(err);
    }
  };

  if (!activeProject) {
    return (
      <div style={{ padding: '32px', textAlign: 'center', color: '#94a3b8' }}>
        Please select a project to view Autonomous Security Intelligence.
      </div>
    );
  }

  const navTabs = [
    { id: 'opportunities', label: 'Opportunity Scoring', icon: TrendingUp },
    { id: 'hypotheses', label: 'Autonomous Hypotheses', icon: Lightbulb },
    { id: 'decisions', label: 'Adaptive Decisions', icon: Cpu },
    { id: 'regressions', label: 'Regressions & State', icon: AlertTriangle },
    { id: 'cases', label: 'Security Cases & Dossiers', icon: FileCheck },
    { id: 'approvals', label: 'Human Approval Gate', icon: ShieldCheck },
    { id: 'timeline', label: 'Intelligence Timeline', icon: Clock },
    { id: 'doctor', label: 'Doctor Diagnostics', icon: Activity },
  ];

  return (
    <div style={{ padding: '24px', maxWidth: '1440px', margin: '0 auto', color: '#f8fafc' }}>
      {/* Header Banner */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '24px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <h1 style={{ fontSize: '1.6rem', fontWeight: 'bold', margin: 0, display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Network className="text-cyan-400" /> Autonomous Security Intelligence
            </h1>
            <span style={{ background: 'rgba(56, 189, 248, 0.15)', color: '#38bdf8', padding: '3px 8px', borderRadius: '4px', fontSize: '0.75rem', fontWeight: 600 }}>
              Phase 10 Adaptive Engine
            </span>
          </div>
          <p style={{ color: '#94a3b8', fontSize: '0.875rem', marginTop: '6px' }}>
            Empirical opportunity scoring, adaptive strategy selection, state drift tracking, and human-in-the-loop governance for {activeProject.name}.
          </p>
        </div>

        {/* Invariant Guarantees */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <div style={{ background: '#1e293b', padding: '6px 12px', borderRadius: '6px', fontSize: '0.75rem', display: 'flex', alignItems: 'center', gap: '6px', border: '1px solid rgba(255,255,255,0.08)' }}>
            <Lock size={13} className="text-amber-400" />
            <span>Submission Lock: <strong style={{ color: '#38bdf8' }}>ENFORCED</strong></span>
          </div>
          <div style={{ background: '#1e293b', padding: '6px 12px', borderRadius: '6px', fontSize: '0.75rem', display: 'flex', alignItems: 'center', gap: '6px', border: '1px solid rgba(255,255,255,0.08)' }}>
            <Zap size={13} className="text-emerald-400" />
            <span>Autonomy Level: <strong style={{ color: '#34d399' }}>RECOMMEND</strong></span>
          </div>
          <button
            onClick={fetchTabContent}
            disabled={loading}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '7px 12px',
              background: '#0f172a',
              border: '1px solid #334155',
              borderRadius: '6px',
              color: '#f8fafc',
              fontSize: '0.8rem',
              cursor: 'pointer',
            }}
          >
            <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
            Refresh
          </button>
        </div>
      </div>

      {/* Sub-Tabs Bar */}
      <div style={{ display: 'flex', gap: '4px', borderBottom: '1px solid #1e293b', marginBottom: '20px', overflowX: 'auto' }}>
        {navTabs.map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '10px 16px',
                background: isActive ? 'rgba(56, 189, 248, 0.1)' : 'transparent',
                color: isActive ? '#38bdf8' : '#94a3b8',
                border: 'none',
                borderBottom: isActive ? '2px solid #38bdf8' : '2px solid transparent',
                fontSize: '0.85rem',
                fontWeight: 600,
                cursor: 'pointer',
                whiteSpace: 'nowrap',
                transition: 'all 0.15s ease',
              }}
            >
              <Icon size={15} />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Main Tab Content */}
      <div style={{ minHeight: '450px' }}>
        {/* --- 1. OPPORTUNITY SCORING TAB --- */}
        {activeTab === 'opportunities' && (
          <div>
            <div style={{ background: '#111827', padding: '16px 20px', borderRadius: '8px', marginBottom: '20px', border: '1px solid #1f2937' }}>
              <h3 style={{ fontSize: '0.95rem', fontWeight: 600, marginBottom: '8px' }}>Evaluate New Target Opportunity</h3>
              <form onSubmit={handleCalculateScore} style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
                <input
                  type="text"
                  placeholder="https://api.example.com/v1/payments"
                  value={evalTarget}
                  onChange={(e) => setEvalTarget(e.target.value)}
                  style={{
                    flex: 1,
                    background: '#030712',
                    border: '1px solid #374151',
                    borderRadius: '6px',
                    padding: '8px 14px',
                    color: '#f8fafc',
                    fontSize: '0.875rem',
                  }}
                />
                <button
                  type="submit"
                  disabled={actionInProgress || !evalTarget.trim()}
                  style={{
                    background: '#2563eb',
                    color: 'white',
                    padding: '8px 16px',
                    borderRadius: '6px',
                    border: 'none',
                    fontWeight: 600,
                    fontSize: '0.85rem',
                    cursor: 'pointer',
                  }}
                >
                  Score Target
                </button>
              </form>
            </div>

            {opportunityScores.length === 0 ? (
              <div style={{ textAlign: 'center', padding: '48px', color: '#64748b' }}>
                No opportunity scores calculated yet. Enter a target above to calculate its multi-dimensional opportunity score.
              </div>
            ) : (
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(380px, 1fr))', gap: '16px' }}>
                {opportunityScores.map((score) => (
                  <div key={score.id} style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '18px' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '12px' }}>
                      <span style={{ fontSize: '0.75rem', color: '#9ca3af', textTransform: 'uppercase', letterSpacing: '0.05em' }}>{score.asset_type}</span>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                        <span style={{ fontSize: '1.25rem', fontWeight: 'bold', color: score.total_score >= 70 ? '#34d399' : '#fbbf24' }}>
                          {score.total_score.toFixed(1)}
                        </span>
                        <span style={{ fontSize: '0.75rem', color: '#6b7280' }}>/ 100</span>
                      </div>
                    </div>
                    <div style={{ fontWeight: 600, fontSize: '0.925rem', wordBreak: 'break-all', marginBottom: '12px' }}>
                      {score.target}
                    </div>

                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', fontSize: '0.75rem', color: '#9ca3af', marginBottom: '14px', background: '#030712', padding: '10px', borderRadius: '6px' }}>
                      <div>Surface Complexity: <strong style={{ color: '#f3f4f6' }}>{(score.attack_surface_score * 100).toFixed(0)}%</strong></div>
                      <div>Change Frequency: <strong style={{ color: '#f3f4f6' }}>{(score.change_frequency_score * 100).toFixed(0)}%</strong></div>
                      <div>Tech Risk: <strong style={{ color: '#f3f4f6' }}>{(score.technology_risk_score * 100).toFixed(0)}%</strong></div>
                      <div>Payout Potential: <strong style={{ color: '#38bdf8' }}>{score.bounty_payout_potential.toFixed(0)} pts</strong></div>
                    </div>

                    <div style={{ marginBottom: '14px' }}>
                      <div style={{ fontSize: '0.72rem', color: '#6b7280', textTransform: 'uppercase', marginBottom: '4px' }}>Justifications</div>
                      {(score.justification_factors || []).slice(0, 3).map((j, i) => (
                        <div key={i} style={{ fontSize: '0.75rem', color: j.startsWith('+') ? '#34d399' : '#f87171', margin: '2px 0' }}>{j}</div>
                      ))}
                    </div>

                    <button
                      onClick={() => handleGenerateHypotheses(score.target)}
                      style={{
                        width: '100%',
                        background: '#1e293b',
                        border: '1px solid #334155',
                        borderRadius: '6px',
                        padding: '6px 10px',
                        color: '#38bdf8',
                        fontSize: '0.75rem',
                        fontWeight: 600,
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        gap: '6px',
                        cursor: 'pointer',
                      }}
                    >
                      <Lightbulb size={13} /> Generate Autonomous Hypotheses
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* --- 2. AUTONOMOUS HYPOTHESES TAB --- */}
        {activeTab === 'hypotheses' && (
          <div>
            {hypotheses.length === 0 ? (
              <div style={{ textAlign: 'center', padding: '48px', color: '#64748b' }}>
                No autonomous security hypotheses generated yet. Evaluate a target in Opportunity Scoring to synthesize hypotheses.
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {hypotheses.map((hyp) => (
                  <div key={hyp.id} style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <span style={{ background: '#1e293b', color: '#38bdf8', padding: '2px 8px', borderRadius: '4px', fontSize: '0.725rem', fontWeight: 600 }}>
                          {hyp.hypothesis_type || 'GENERAL'}
                        </span>
                        <span style={{ background: hyp.priority === 'CRITICAL' ? 'rgba(239, 68, 68, 0.2)' : 'rgba(245, 158, 11, 0.2)', color: hyp.priority === 'CRITICAL' ? '#ef4444' : '#f59e0b', padding: '2px 8px', borderRadius: '4px', fontSize: '0.725rem', fontWeight: 600 }}>
                          {hyp.priority || 'MEDIUM'}
                        </span>
                      </div>
                      <span style={{ background: '#0284c7', color: '#f0f9ff', padding: '2px 8px', borderRadius: '4px', fontSize: '0.725rem', fontWeight: 600 }}>
                        {hyp.status}
                      </span>
                    </div>

                    <div style={{ fontWeight: 600, fontSize: '0.95rem', marginBottom: '6px' }}>{hyp.hypothesis}</div>
                    <div style={{ fontSize: '0.825rem', color: '#9ca3af', marginBottom: '10px' }}>{hyp.description || hyp.rationale}</div>

                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '0.75rem', color: '#6b7280', borderTop: '1px solid #1f2937', paddingTop: '10px' }}>
                      <div>Target: <code style={{ color: '#38bdf8' }}>{hyp.target}</code></div>
                      <div>Confidence: <strong style={{ color: '#f3f4f6' }}>{typeof hyp.confidence === 'number' ? `${(hyp.confidence * 100).toFixed(0)}%` : hyp.confidence}</strong></div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* --- 3. ADAPTIVE DECISIONS TAB --- */}
        {activeTab === 'decisions' && (
          <div>
            {decisions.length === 0 ? (
              <div style={{ textAlign: 'center', padding: '48px', color: '#64748b' }}>
                No autonomous decisions recorded yet. Decisions are logged when adaptive strategies are selected.
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {decisions.map((dec) => (
                  <div key={dec.id} style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '14px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                        <span style={{ fontWeight: 600, color: '#38bdf8', fontSize: '0.85rem' }}>{dec.action}</span>
                        <span style={{ color: '#6b7280' }}>&bull;</span>
                        <span style={{ color: '#c084fc', fontSize: '0.8rem' }}>Strategy: {dec.selected_strategy}</span>
                      </div>
                      <div style={{ fontSize: '0.8rem', color: '#9ca3af' }}>{dec.rationale}</div>
                      <div style={{ fontSize: '0.725rem', color: '#6b7280', marginTop: '4px' }}>Target: {dec.target}</div>
                    </div>
                    <div style={{ textAlign: 'right' }}>
                      <span style={{ background: '#1e293b', color: '#34d399', padding: '3px 8px', borderRadius: '4px', fontSize: '0.725rem', fontWeight: 600 }}>
                        {dec.autonomy_level}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* --- 4. REGRESSIONS TAB --- */}
        {activeTab === 'regressions' && (
          <div>
            {regressions.length === 0 ? (
              <div style={{ textAlign: 'center', padding: '48px', color: '#64748b' }}>
                No security regressions detected. Continuous monitoring baselines are stable.
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {regressions.map((reg) => (
                  <div key={reg.id} style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                      <span style={{ fontWeight: 600, color: '#f87171', fontSize: '0.9rem' }}>{reg.property_name}</span>
                      <span style={{ background: 'rgba(239, 68, 68, 0.2)', color: '#ef4444', padding: '2px 8px', borderRadius: '4px', fontSize: '0.725rem', fontWeight: 600 }}>
                        {reg.significance}
                      </span>
                    </div>
                    <div style={{ fontSize: '0.8rem', color: '#9ca3af', marginBottom: '6px' }}>Target: <code>{reg.target}</code></div>
                    <div style={{ fontSize: '0.75rem', color: '#6b7280' }}>Recommended: {reg.recommended_verification || 'Re-verify property assertion'}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* --- 5. CASES & DOSSIERS TAB --- */}
        {activeTab === 'cases' && (
          <div>
            {cases.length === 0 ? (
              <div style={{ textAlign: 'center', padding: '48px', color: '#64748b' }}>
                No security cases created yet. Cases consolidate verified findings and evidence into submission-ready packages.
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
                {cases.map((c) => (
                  <div key={c.id} style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '18px' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                      <div>
                        <div style={{ fontWeight: 600, fontSize: '1rem' }}>{c.title}</div>
                        <div style={{ fontSize: '0.8rem', color: '#9ca3af', marginTop: '4px' }}>{c.description || 'No description provided.'}</div>
                      </div>
                      <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                        <span style={{ background: c.report_ready ? 'rgba(52, 211, 153, 0.2)' : 'rgba(245, 158, 11, 0.2)', color: c.report_ready ? '#34d399' : '#fbbf24', padding: '3px 8px', borderRadius: '4px', fontSize: '0.75rem', fontWeight: 600 }}>
                          {c.report_ready ? 'REPORT READY' : 'INCOMPLETE'}
                        </span>
                        <span style={{ background: '#1e293b', color: '#38bdf8', padding: '3px 8px', borderRadius: '4px', fontSize: '0.75rem', fontWeight: 600 }}>
                          {c.status}
                        </span>
                      </div>
                    </div>

                    <div style={{ display: 'flex', gap: '16px', fontSize: '0.75rem', color: '#6b7280', margin: '12px 0' }}>
                      <div>Findings: <strong style={{ color: '#f3f4f6' }}>{(c.findings || []).length}</strong></div>
                      <div>Evidence Artifacts: <strong style={{ color: '#f3f4f6' }}>{(c.evidence || []).length}</strong></div>
                      <div>Affected Assets: <strong style={{ color: '#f3f4f6' }}>{(c.affected_assets || []).length}</strong></div>
                    </div>

                    <button
                      onClick={() => handleViewDossier(c.id)}
                      style={{
                        background: '#0f172a',
                        border: '1px solid #334155',
                        borderRadius: '6px',
                        padding: '6px 12px',
                        color: '#38bdf8',
                        fontSize: '0.75rem',
                        fontWeight: 600,
                        cursor: 'pointer',
                      }}
                    >
                      Export Bug-Bounty Dossier Markdown
                    </button>
                  </div>
                ))}
              </div>
            )}

            {/* Modal for viewing dossier */}
            {selectedCaseDossier && (
              <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.8)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 50 }}>
                <div style={{ background: '#111827', border: '1px solid #374151', borderRadius: '8px', padding: '24px', width: '90%', maxWidth: '800px', maxHeight: '80vh', overflowY: 'auto' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
                    <h3 style={{ fontSize: '1.1rem', fontWeight: 'bold' }}>Submission Readiness Dossier</h3>
                    <button onClick={() => setSelectedCaseDossier(null)} style={{ background: 'transparent', border: 'none', color: '#9ca3af', cursor: 'pointer', fontSize: '1rem' }}>&times;</button>
                  </div>
                  <pre style={{ background: '#030712', padding: '16px', borderRadius: '6px', fontSize: '0.8rem', color: '#e5e7eb', whiteSpace: 'pre-wrap', wordBreak: 'break-all' }}>
                    {selectedCaseDossier}
                  </pre>
                </div>
              </div>
            )}
          </div>
        )}

        {/* --- 6. APPROVAL GATES TAB --- */}
        {activeTab === 'approvals' && (
          <div>
            {approvals.length === 0 ? (
              <div style={{ textAlign: 'center', padding: '48px', color: '#64748b' }}>
                No approval requests currently pending. High-risk and submission actions are queued here for human authorization.
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {approvals.map((app) => (
                  <div key={app.id} style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                        <span style={{ fontWeight: 600, color: '#f87171', fontSize: '0.85rem' }}>{app.requested_action}</span>
                        <span style={{ background: '#1e293b', color: '#fbbf24', padding: '2px 6px', borderRadius: '4px', fontSize: '0.7rem' }}>{app.risk_level}</span>
                      </div>
                      <div style={{ fontSize: '0.8rem', color: '#9ca3af' }}>{app.rationale}</div>
                      <div style={{ fontSize: '0.725rem', color: '#6b7280', marginTop: '4px' }}>Target: {app.target}</div>
                    </div>

                    <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                      {app.status === 'PENDING' ? (
                        <>
                          <button
                            onClick={() => handleDecideApproval(app.id, true)}
                            disabled={actionInProgress}
                            style={{
                              background: '#059669',
                              color: 'white',
                              border: 'none',
                              borderRadius: '6px',
                              padding: '6px 12px',
                              fontSize: '0.75rem',
                              fontWeight: 600,
                              cursor: 'pointer',
                              display: 'flex',
                              alignItems: 'center',
                              gap: '4px',
                            }}
                          >
                            <ThumbsUp size={12} /> Authorize
                          </button>
                          <button
                            onClick={() => handleDecideApproval(app.id, false)}
                            disabled={actionInProgress}
                            style={{
                              background: '#dc2626',
                              color: 'white',
                              border: 'none',
                              borderRadius: '6px',
                              padding: '6px 12px',
                              fontSize: '0.75rem',
                              fontWeight: 600,
                              cursor: 'pointer',
                              display: 'flex',
                              alignItems: 'center',
                              gap: '4px',
                            }}
                          >
                            <ThumbsDown size={12} /> Reject
                          </button>
                        </>
                      ) : (
                        <span style={{ background: app.status === 'APPROVED' ? 'rgba(52, 211, 153, 0.2)' : 'rgba(239, 68, 68, 0.2)', color: app.status === 'APPROVED' ? '#34d399' : '#ef4444', padding: '4px 10px', borderRadius: '4px', fontSize: '0.75rem', fontWeight: 600 }}>
                          {app.status}
                        </span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* --- 7. TIMELINE TAB --- */}
        {activeTab === 'timeline' && (
          <div>
            {timeline.length === 0 ? (
              <div style={{ textAlign: 'center', padding: '48px', color: '#64748b' }}>
                No intelligence timeline events recorded yet.
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {timeline.map((ev, idx) => (
                  <div key={idx} style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '6px', padding: '12px 16px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                      <span style={{ background: '#1e293b', color: '#9ca3af', padding: '3px 8px', borderRadius: '4px', fontSize: '0.7rem', fontWeight: 600 }}>
                        {ev.category}
                      </span>
                      <span style={{ fontSize: '0.85rem', color: '#f3f4f6' }}>{ev.summary}</span>
                    </div>
                    <span style={{ fontSize: '0.75rem', color: '#6b7280' }}>
                      {ev.timestamp ? new Date(ev.timestamp).toLocaleTimeString() : ''}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* --- 8. DOCTOR DIAGNOSTICS TAB --- */}
        {activeTab === 'doctor' && (
          <div>
            {doctorReport ? (
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px', background: '#111827', padding: '16px 20px', borderRadius: '8px', border: '1px solid #1f2937' }}>
                  <div>
                    <h3 style={{ fontSize: '1rem', fontWeight: 'bold' }}>Autonomous Intelligence Integrity Status</h3>
                    <p style={{ fontSize: '0.8rem', color: '#9ca3af', margin: '4px 0 0 0' }}>
                      Passed {doctorReport.passed_checks} of {doctorReport.total_checks} safety and engine checks
                    </p>
                  </div>
                  <span style={{ background: doctorReport.healthy ? 'rgba(52, 211, 153, 0.2)' : 'rgba(239, 68, 68, 0.2)', color: doctorReport.healthy ? '#34d399' : '#ef4444', padding: '6px 14px', borderRadius: '6px', fontSize: '0.85rem', fontWeight: 'bold' }}>
                    {doctorReport.status}
                  </span>
                </div>

                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  {(doctorReport.checks || []).map((c, i) => (
                    <div key={i} style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '6px', padding: '12px 16px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <div>
                        <div style={{ fontWeight: 600, fontSize: '0.85rem' }}>{c.check}</div>
                        <div style={{ fontSize: '0.75rem', color: '#9ca3af', marginTop: '2px' }}>{c.message}</div>
                      </div>
                      <span style={{ color: c.status === 'PASS' ? '#34d399' : '#ef4444', fontWeight: 'bold', fontSize: '0.75rem' }}>
                        {c.status}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <div style={{ textAlign: 'center', padding: '48px', color: '#64748b' }}>
                Running diagnostic doctor checks...
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
