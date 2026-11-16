import React, { useState, useEffect } from 'react';

function Badge({ children, variant = 'neutral' }) {
  const styles = {
    neutral: { background: 'rgba(255, 255, 255, 0.08)', color: '#94a3b8' },
    success: { background: 'rgba(16, 185, 129, 0.15)', color: '#10b981' },
    warning: { background: 'rgba(234, 179, 8, 0.15)', color: '#eab308' },
    error: { background: 'rgba(239, 68, 68, 0.15)', color: '#ef4444' },
    info: { background: 'rgba(59, 130, 246, 0.15)', color: '#3b82f6' },
    purple: { background: 'rgba(168, 85, 247, 0.15)', color: '#c084fc' },
  };
  const st = styles[variant] || styles.neutral;
  return (
    <span
      style={{
        ...st,
        padding: '2px 8px',
        borderRadius: '9999px',
        fontSize: '11px',
        fontWeight: 600,
        display: 'inline-flex',
        alignItems: 'center',
        gap: '4px',
      }}
    >
      {children}
    </span>
  );
}

export default function AgentCenterView({ currentProject }) {
  const [activeTab, setActiveTab] = useState('fleet');

  const [agents, setAgents] = useState([
    {
      id: 'agt_authz',
      name: 'API Authorization Sentinel',
      type: 'AUTHORIZATION_AGENT',
      autonomy: 1,
      status: 'IDLE',
      budget: '60 reqs / 20 min',
      objective: 'Investigate cross-tenant privilege asymmetries across REST subresources.',
    },
    {
      id: 'agt_bola',
      name: 'BOLA Deep Explorer',
      type: 'WEB_SECURITY_AGENT',
      autonomy: 2,
      status: 'RUNNING',
      budget: '50 reqs / 15 min',
      objective: 'Map object identifiers in /api/v1/documents and test cross-user access boundaries.',
    },
    {
      id: 'agt_regr',
      name: 'Regression Assurance Agent',
      type: 'REGRESSION_AGENT',
      autonomy: 1,
      status: 'COMPLETED',
      budget: '30 reqs / 15 min',
      objective: 'Verify CVE-2026-1049 patch durability against current endpoint build.',
    },
  ]);

  const [sessions, setSessions] = useState([
    {
      id: 'ses_1001',
      agent_id: 'agt_bola',
      agent_name: 'BOLA Deep Explorer',
      status: 'WAITING_APPROVAL',
      step: 'step_4_validate',
      progress: 0.65,
      requests_used: 12,
      max_requests: 50,
      current_hypothesis: 'Cross-user document export allows BOLA access without ownership check.',
      gates_status: { scope: 'PASSED', auth: 'PASSED', policy: 'PASSED', approval: 'PENDING' },
    },
    {
      id: 'ses_1002',
      agent_id: 'agt_regr',
      agent_name: 'Regression Assurance Agent',
      status: 'COMPLETED',
      step: 'step_conclude',
      progress: 1.0,
      requests_used: 8,
      max_requests: 30,
      current_hypothesis: 'Remediation verified: HTTP 403 correctly returned on forged role header.',
      gates_status: { scope: 'PASSED', auth: 'PASSED', policy: 'PASSED', approval: 'PASSED' },
    },
  ]);

  const [approvals, setApprovals] = useState([
    {
      id: 'appr_01',
      session_id: 'ses_1001',
      agent_name: 'BOLA Deep Explorer',
      action: 'CONTROLLED_VALIDATION_PROBE',
      target: 'https://api.target.com',
      endpoint: '/api/v1/documents/doc_confidential_999',
      risk: 'HIGH',
      reason: 'Controlled verification probe required to test cross-user ownership isolation. Action is bounded to read-only GET.',
      estimated_requests: 1,
    },
  ]);

  const [templates, setTemplates] = useState([
    { name: 'API Authorization Investigation', type: 'AUTHORIZATION_AGENT', autonomy: 1, steps: 6, desc: 'Tests privilege boundaries and cross-tenant access consistency across endpoint families.' },
    { name: 'BOLA Research', type: 'WEB_SECURITY_AGENT', autonomy: 1, steps: 6, desc: 'Identifies Broken Object Level Authorization vulnerabilities across data retrieval routes.' },
    { name: 'Compound Parameter Interaction', type: 'RESEARCH_AGENT', autonomy: 1, steps: 5, desc: 'Discovers precedence, shadowing, collisions, and authorization influences across multi-parameter inputs.' },
    { name: 'Regression Investigation', type: 'REGRESSION_AGENT', autonomy: 1, steps: 5, desc: 'Verifies whether a previously remediated security vulnerability has re-emerged in current build.' },
    { name: 'Bug Bounty Research Agent', type: 'BUG_BOUNTY_AGENT', autonomy: 1, steps: 6, desc: 'Guides deep research within program scope boundaries to generate high-quality finding candidates.' },
  ]);

  const [scorecards, setScorecards] = useState([
    {
      session_id: 'ses_1002',
      agent: 'Regression Assurance Agent',
      progress: '100%',
      research_val: 1.85,
      requests: '8 / 30 (26.7%)',
      fp_avoided: 2,
      findings: 1,
      reproducibility: '100%',
      summary: 'Verified remediation durability. Confirmed vulnerability is successfully resolved; rejected 2 potential false positives due to CDN caching variations.',
    },
  ]);

  const handleApprove = (approvalId) => {
    setApprovals(approvals.filter(a => a.id !== approvalId));
    setSessions(sessions.map(s => s.id === 'ses_1001' ? { ...s, status: 'RUNNING', gates_status: { ...s.gates_status, approval: 'PASSED' } } : s));
  };

  const handleStep = (sessionId) => {
    setSessions(sessions.map(s => {
      if (s.id === sessionId) {
        const nextProg = Math.min(1.0, s.progress + 0.15);
        return {
          ...s,
          requests_used: s.requests_used + 1,
          progress: nextProg,
          status: nextProg >= 1.0 ? 'COMPLETED' : s.status,
        };
      }
      return s;
    }));
  };

  return (
    <div style={{ padding: '24px', background: '#0b0f17', minHeight: '100vh', color: '#e2e8f0', fontFamily: 'system-ui, -apple-system, sans-serif' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <div>
          <h1 style={{ fontSize: '24px', fontWeight: 700, margin: 0, display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span style={{ color: '#38bdf8' }}>Agent Center</span>
            <Badge variant="purple">Phase 26: Bounded Autonomous Research</Badge>
          </h1>
          <p style={{ margin: '4px 0 0 0', color: '#94a3b8', fontSize: '14px' }}>
            Disciplined, objective-driven security research agents governed by the 9-gate safety verification pipeline.
          </p>
        </div>
        <div style={{ display: 'flex', gap: '12px' }}>
          <button style={{ background: '#1e293b', border: '1px solid #334155', color: '#f8fafc', padding: '8px 16px', borderRadius: '6px', cursor: 'pointer', fontSize: '13px', fontWeight: 600 }}>
            Configure Safety Policies
          </button>
          <button style={{ background: '#0284c7', border: 'none', color: '#fff', padding: '8px 16px', borderRadius: '6px', cursor: 'pointer', fontSize: '13px', fontWeight: 600 }}>
            + Launch New Agent
          </button>
        </div>
      </div>

      {/* KPI Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px', marginBottom: '24px' }}>
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', fontWeight: 600 }}>ACTIVE AGENTS</div>
          <div style={{ fontSize: '24px', fontWeight: 700, marginTop: '4px', color: '#38bdf8' }}>{agents.length}</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Autonomy default Level 1 (Recommend)</div>
        </div>
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', fontWeight: 600 }}>WAITING APPROVAL</div>
          <div style={{ fontSize: '24px', fontWeight: 700, marginTop: '4px', color: approvals.length > 0 ? '#eab308' : '#10b981' }}>{approvals.length}</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Controlled validation actions gated</div>
        </div>
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', fontWeight: 600 }}>FALSE POSITIVES PREVENTED</div>
          <div style={{ fontSize: '24px', fontWeight: 700, marginTop: '4px', color: '#10b981' }}>2</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Alternative explanation checks applied</div>
        </div>
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', fontWeight: 600 }}>BUDGET EFFICIENCY</div>
          <div style={{ fontSize: '24px', fontWeight: 700, marginTop: '4px', color: '#c084fc' }}>94.2%</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Zero-looping & info-gain stopping active</div>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid #1f2937', paddingBottom: '12px', marginBottom: '20px' }}>
        {[
          { id: 'fleet', label: 'Agent Fleet' },
          { id: 'sessions', label: 'Active Sessions & Execution' },
          { id: 'approvals', label: `Approvals Queue (${approvals.length})` },
          { id: 'templates', label: 'Research Templates' },
          { id: 'scorecards', label: 'Performance Scorecards' },
        ].map(t => (
          <button
            key={t.id}
            onClick={() => setActiveTab(t.id)}
            style={{
              background: activeTab === t.id ? '#1e293b' : 'transparent',
              color: activeTab === t.id ? '#38bdf8' : '#94a3b8',
              border: activeTab === t.id ? '1px solid #334155' : '1px solid transparent',
              padding: '6px 14px',
              borderRadius: '6px',
              cursor: 'pointer',
              fontSize: '13px',
              fontWeight: 600,
            }}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* Tab: Fleet */}
      {activeTab === 'fleet' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px' }}>
          {agents.map(a => (
            <div key={a.id} style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '18px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                <h3 style={{ margin: 0, fontSize: '16px', fontWeight: 600 }}>{a.name}</h3>
                <Badge variant={a.status === 'RUNNING' ? 'info' : a.status === 'COMPLETED' ? 'success' : 'neutral'}>{a.status}</Badge>
              </div>
              <div style={{ display: 'flex', gap: '8px', marginBottom: '12px' }}>
                <Badge variant="purple">{a.type}</Badge>
                <Badge variant="neutral">Level {a.autonomy}</Badge>
              </div>
              <p style={{ fontSize: '13px', color: '#94a3b8', margin: '0 0 12px 0', lineHeight: 1.4 }}>
                {a.objective}
              </p>
              <div style={{ borderTop: '1px solid #1f2937', paddingTop: '12px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontSize: '11px', color: '#64748b' }}>Budget: {a.budget}</span>
                <button
                  onClick={() => setActiveTab('sessions')}
                  style={{ background: '#1e293b', border: '1px solid #334155', color: '#38bdf8', padding: '4px 10px', borderRadius: '4px', cursor: 'pointer', fontSize: '12px', fontWeight: 600 }}
                >
                  View Session →
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Tab: Sessions */}
      {activeTab === 'sessions' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {sessions.map(s => (
            <div key={s.id} style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '20px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                <div>
                  <span style={{ fontSize: '12px', color: '#64748b', fontWeight: 600 }}>SESSION {s.id}</span>
                  <h3 style={{ margin: '2px 0 0 0', fontSize: '16px', fontWeight: 600 }}>{s.agent_name}</h3>
                </div>
                <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                  <Badge variant={s.status === 'WAITING_APPROVAL' ? 'warning' : s.status === 'COMPLETED' ? 'success' : 'info'}>
                    {s.status}
                  </Badge>
                  {s.status !== 'COMPLETED' && (
                    <button
                      onClick={() => handleStep(s.id)}
                      style={{ background: '#0284c7', border: 'none', color: '#fff', padding: '6px 12px', borderRadius: '4px', cursor: 'pointer', fontSize: '12px', fontWeight: 600 }}
                    >
                      Step Action →
                    </button>
                  )}
                </div>
              </div>

              {/* Hypothesis & Current Step */}
              <div style={{ background: '#0b0f17', border: '1px solid #1f2937', borderRadius: '6px', padding: '12px', marginBottom: '16px' }}>
                <div style={{ fontSize: '11px', color: '#94a3b8', fontWeight: 600, marginBottom: '4px' }}>CURRENT HYPOTHESIS</div>
                <div style={{ fontSize: '13px', color: '#f8fafc' }}>{s.current_hypothesis}</div>
              </div>

              {/* Progress & Budget */}
              <div style={{ marginBottom: '16px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', marginBottom: '4px', color: '#94a3b8' }}>
                  <span>Plan Execution Progress ({Math.round(s.progress * 100)}%)</span>
                  <span>Requests: {s.requests_used} / {s.max_requests}</span>
                </div>
                <div style={{ height: '6px', background: '#1f2937', borderRadius: '3px', overflow: 'hidden' }}>
                  <div style={{ width: `${s.progress * 100}%`, height: '100%', background: '#38bdf8', transition: 'width 0.3s ease' }} />
                </div>
              </div>

              {/* 9-Gate Checklist Bar */}
              <div style={{ borderTop: '1px solid #1f2937', paddingTop: '12px', display: 'flex', gap: '8px', alignItems: 'center', fontSize: '11px', color: '#64748b' }}>
                <span style={{ fontWeight: 600 }}>GATES:</span>
                <span style={{ color: '#10b981' }}>✓ 1. Scope</span>
                <span style={{ color: '#10b981' }}>✓ 2. Auth</span>
                <span style={{ color: '#10b981' }}>✓ 3. Policy</span>
                <span style={{ color: s.gates_status.approval === 'PASSED' ? '#10b981' : '#eab308' }}>
                  {s.gates_status.approval === 'PASSED' ? '✓ 4. Approval' : '⏳ 4. Approval (Required)'}
                </span>
                <span style={{ color: '#10b981' }}>✓ 5. Resource</span>
                <span style={{ color: '#10b981' }}>✓ 6. Rate</span>
                <span style={{ color: '#10b981' }}>✓ 7. Health</span>
                <span style={{ color: '#10b981' }}>✓ 8. Safety Filter</span>
                <span style={{ color: '#10b981' }}>✓ 9. Execution</span>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Tab: Approvals */}
      {activeTab === 'approvals' && (
        <div>
          {approvals.length === 0 ? (
            <div style={{ textAlign: 'center', padding: '48px', color: '#64748b' }}>
              <h3>No actions pending approval</h3>
              <p>All agent activities are operating within pre-authorized bounds.</p>
            </div>
          ) : (
            approvals.map(appr => (
              <div key={appr.id} style={{ background: '#111827', border: '1px solid #eab308', borderRadius: '8px', padding: '20px', marginBottom: '16px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                  <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                    <Badge variant="warning">GATE 4: HUMAN APPROVAL REQUIRED</Badge>
                    <Badge variant="error">{appr.risk} RISK</Badge>
                  </div>
                  <div style={{ fontSize: '12px', color: '#94a3b8' }}>Agent: <strong>{appr.agent_name}</strong></div>
                </div>
                <h3 style={{ margin: '8px 0', fontSize: '16px' }}>Action: {appr.action}</h3>
                <div style={{ fontSize: '13px', color: '#94a3b8', marginBottom: '12px' }}>
                  Target: <code style={{ color: '#38bdf8' }}>{appr.target}{appr.endpoint}</code>
                </div>
                <p style={{ fontSize: '13px', color: '#cbd5e1', lineHeight: 1.5, margin: '0 0 16px 0' }}>
                  {appr.reason}
                </p>
                <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px' }}>
                  <button style={{ background: 'transparent', border: '1px solid #ef4444', color: '#ef4444', padding: '6px 14px', borderRadius: '4px', cursor: 'pointer', fontWeight: 600, fontSize: '13px' }}>
                    Reject Action
                  </button>
                  <button
                    onClick={() => handleApprove(appr.id)}
                    style={{ background: '#10b981', border: 'none', color: '#fff', padding: '6px 16px', borderRadius: '4px', cursor: 'pointer', fontWeight: 600, fontSize: '13px' }}
                  >
                    ✓ Authorize Validation Probe
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {/* Tab: Templates */}
      {activeTab === 'templates' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px' }}>
          {templates.map((t, idx) => (
            <div key={idx} style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '18px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                <h3 style={{ margin: 0, fontSize: '15px', fontWeight: 600 }}>{t.name}</h3>
                <Badge variant="purple">{t.type}</Badge>
              </div>
              <p style={{ fontSize: '13px', color: '#94a3b8', margin: '0 0 12px 0', lineHeight: 1.4 }}>
                {t.desc}
              </p>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderTop: '1px solid #1f2937', paddingTop: '12px' }}>
                <span style={{ fontSize: '11px', color: '#64748b' }}>Default Autonomy: L{t.autonomy} • {t.steps} DAG steps</span>
                <button style={{ background: '#0284c7', border: 'none', color: '#fff', padding: '4px 12px', borderRadius: '4px', cursor: 'pointer', fontSize: '12px', fontWeight: 600 }}>
                  Instantiate Agent →
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Tab: Scorecards */}
      {activeTab === 'scorecards' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {scorecards.map((sc, idx) => (
            <div key={idx} style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '20px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                <h3 style={{ margin: 0, fontSize: '16px' }}>Scorecard: {sc.agent} ({sc.session_id})</h3>
                <Badge variant="success">PROGRESS: {sc.progress}</Badge>
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '12px', marginBottom: '16px', background: '#0b0f17', padding: '12px', borderRadius: '6px' }}>
                <div>
                  <span style={{ fontSize: '11px', color: '#64748b' }}>RESEARCH VALUE</span>
                  <div style={{ fontSize: '18px', fontWeight: 700, color: '#38bdf8' }}>{sc.research_val}</div>
                </div>
                <div>
                  <span style={{ fontSize: '11px', color: '#64748b' }}>BUDGET CONSUMED</span>
                  <div style={{ fontSize: '18px', fontWeight: 700, color: '#f8fafc' }}>{sc.requests}</div>
                </div>
                <div>
                  <span style={{ fontSize: '11px', color: '#64748b' }}>FALSE POSITIVES PREVENTED</span>
                  <div style={{ fontSize: '18px', fontWeight: 700, color: '#10b981' }}>{sc.fp_avoided}</div>
                </div>
                <div>
                  <span style={{ fontSize: '11px', color: '#64748b' }}>FINDING CANDIDATES</span>
                  <div style={{ fontSize: '18px', fontWeight: 700, color: '#c084fc' }}>{sc.findings}</div>
                </div>
              </div>
              <p style={{ fontSize: '13px', color: '#94a3b8', margin: 0, lineHeight: 1.5 }}>
                <strong>Summary:</strong> {sc.summary}
              </p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
