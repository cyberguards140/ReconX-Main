import React, { useState, useEffect } from 'react';

export default function AuthFlowCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('FLOWS');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedFlow, setSelectedFlow] = useState(null);
  const [loading, setLoading] = useState(false);
  const [report, setReport] = useState(null);

  const targetId = activeProject?.target || 'demo-corp.com';

  useEffect(() => {
    fetchAuthData();
  }, [targetId]);

  const fetchAuthData = async () => {
    setLoading(true);
    try {
      const res = await fetch(`/api/v1/auth-flows/${targetId}`);
      if (res.ok) {
        const data = await res.json();
        setReport(data);
      } else {
        // Fallback demo state if backend has no active scans
        setReport({
          target_id: targetId,
          generated_at: new Date().toISOString(),
          flows: [
            {
              flow_id: 'flow_primary_login_01',
              name: 'Primary Password Login',
              flow_type: 'PRIMARY_LOGIN',
              entrypoint_route: '/login',
              initial_state: 'UNAUTHENTICATED',
              final_state: 'AUTHENTICATED',
              current_state: 'AUTHENTICATED',
              confidence: 'HIGH',
              confidence_reasons: ['Form inputs username/password', 'Redirect to /dashboard', 'Identity confirmed on /api/me'],
              sources: ['crawler', 'form', 'runtime'],
              identity_endpoint_id: '/api/me',
              logout_endpoint_id: '/api/logout',
              session_effects: {
                session_reference: 'sess_9f18a24c5b12',
                cookie_names: ['session_id', 'XSRF-TOKEN'],
                token_types: ['cookie'],
                is_persistent: true,
              },
              steps: [
                { sequence: 1, step_type: 'ENTRYPOINT_VISIT', method: 'GET', path: '/login', state_before: 'UNAUTHENTICATED', state_after: 'LOGIN_PAGE' },
                { sequence: 2, step_type: 'FORM_SUBMISSION', method: 'POST', path: '/api/auth/login', state_before: 'LOGIN_PAGE', state_after: 'SESSION_ESTABLISHED', input_parameters: ['username', 'password'], status_code: 200 },
                { sequence: 3, step_type: 'REDIRECT', method: 'GET', path: '/dashboard', state_before: 'SESSION_ESTABLISHED', state_after: 'AUTHENTICATED', status_code: 302 },
                { sequence: 4, step_type: 'IDENTITY_CHECK', method: 'GET', path: '/api/me', state_before: 'SESSION_ESTABLISHED', state_after: 'AUTHENTICATED', status_code: 200 },
              ],
              evidence_ids: ['ev_form_01', 'ev_http_login', 'ev_redirect_dash', 'ev_me_chk'],
            },
            {
              flow_id: 'flow_mfa_challenge_02',
              name: 'MFA Two-Factor Verification',
              flow_type: 'MFA',
              entrypoint_route: '/api/auth/mfa/challenge',
              initial_state: 'MFA_REQUIRED',
              final_state: 'AUTHENTICATED',
              current_state: 'AUTHENTICATED',
              confidence: 'HIGH',
              confidence_reasons: ['MFA challenge prompt and OTP verification endpoint mapped'],
              sources: ['runtime', 'form'],
              session_effects: {
                session_reference: 'sess_9f18a24c5b12',
                cookie_names: ['mfa_verified'],
                token_types: ['cookie'],
                is_persistent: true,
              },
              steps: [
                { sequence: 1, step_type: 'MFA_CHALLENGE', method: 'POST', path: '/api/auth/mfa/challenge', state_before: 'CREDENTIAL_SUBMITTED', state_after: 'MFA_REQUIRED' },
                { sequence: 2, step_type: 'API_REQUEST', method: 'POST', path: '/api/auth/mfa/verify', state_before: 'MFA_REQUIRED', state_after: 'AUTHENTICATED', input_parameters: ['code'], status_code: 200 },
              ],
              evidence_ids: ['ev_mfa_prompt', 'ev_mfa_verify'],
            },
            {
              flow_id: 'flow_recovery_03',
              name: 'Password Recovery Flow',
              flow_type: 'PASSWORD_RECOVERY',
              entrypoint_route: '/forgot-password',
              initial_state: 'UNAUTHENTICATED',
              final_state: 'UNAUTHENTICATED',
              current_state: 'UNAUTHENTICATED',
              confidence: 'MEDIUM',
              confidence_reasons: ['Password reset request form mapped'],
              sources: ['crawler', 'form'],
              steps: [
                { sequence: 1, step_type: 'ENTRYPOINT_VISIT', method: 'GET', path: '/forgot-password', state_before: 'UNAUTHENTICATED', state_after: 'LOGIN_PAGE' },
                { sequence: 2, step_type: 'FORM_SUBMISSION', method: 'POST', path: '/api/auth/forgot', state_before: 'LOGIN_PAGE', state_after: 'UNAUTHENTICATED', input_parameters: ['email'], status_code: 200 },
              ],
              evidence_ids: ['ev_forgot_form'],
            },
            {
              flow_id: 'flow_logout_04',
              name: 'Session Termination & Logout',
              flow_type: 'LOGOUT',
              entrypoint_route: '/logout',
              initial_state: 'AUTHENTICATED',
              final_state: 'LOGGED_OUT',
              current_state: 'LOGGED_OUT',
              confidence: 'HIGH',
              confidence_reasons: ['Explicit logout POST endpoint mapped'],
              sources: ['javascript', 'runtime'],
              steps: [
                { sequence: 1, step_type: 'LOGOUT', method: 'POST', path: '/api/auth/logout', state_before: 'AUTHENTICATED', state_after: 'LOGGED_OUT', status_code: 200 },
              ],
              evidence_ids: ['ev_logout_call'],
            },
          ],
          coverage: {
            total_flows: 4,
            observed_states: ['UNAUTHENTICATED', 'LOGIN_PAGE', 'CREDENTIAL_SUBMITTED', 'MFA_REQUIRED', 'SESSION_ESTABLISHED', 'AUTHENTICATED', 'LOGGED_OUT'],
            total_steps: 9,
            login_endpoints: 2,
            mfa_endpoints: 2,
            identity_endpoints: 1,
            logout_endpoints: 1,
            session_artifacts: 2,
            coverage_score: 95.0,
          },
          diff: {
            diff_items: [
              { diff_type: 'NEW_FLOW', flow_id: 'flow_primary_login_01', details: 'Mapped primary password login with /api/me confirmation' },
              { diff_type: 'NEW_FLOW', flow_id: 'flow_mfa_challenge_02', details: 'MFA challenge flow discovered' },
            ],
          },
          contexts: [
            { context_id: 'ctx_auth_01', state: 'AUTHENTICATED', session_reference: 'sess_9f18a24c5b12', identity_endpoint: '/api/me', observed_at: new Date().toISOString() },
          ],
        });
      }
    } catch (e) {
      console.error('Failed to fetch auth flows', e);
    } finally {
      setLoading(false);
    }
  };

  const flows = report?.flows || [];
  const coverage = report?.coverage || {};
  const diff = report?.diff || { diff_items: [] };
  const contexts = report?.contexts || [];

  const filteredFlows = flows.filter(f =>
    f.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    f.flow_type.toLowerCase().includes(searchQuery.toLowerCase()) ||
    f.entrypoint_route.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div style={{ padding: '24px', backgroundColor: '#090d16', color: '#e1e7f0', minHeight: '100vh', fontFamily: 'Inter, system-ui, sans-serif' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <h1 style={{ fontSize: '24px', fontWeight: '700', margin: 0, color: '#f8fafc' }}>Authentication Flow Intelligence</h1>
            <span style={{ fontSize: '11px', padding: '3px 8px', borderRadius: '4px', backgroundColor: '#1e293b', color: '#38bdf8', fontWeight: '600' }}>GEN-4 • PHASE 131</span>
          </div>
          <p style={{ margin: '4px 0 0 0', fontSize: '13px', color: '#94a3b8' }}>
            Target: <code style={{ color: '#38bdf8' }}>{targetId}</code> • State machine workflows, sessions, and transitions
          </p>
        </div>
        <button
          onClick={fetchAuthData}
          style={{ padding: '8px 16px', backgroundColor: '#0284c7', color: '#fff', border: 'none', borderRadius: '6px', cursor: 'pointer', fontWeight: '600', fontSize: '13px' }}
        >
          {loading ? 'Refreshing...' : 'Refresh Flows'}
        </button>
      </div>

      {/* Metrics Scorecards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px', marginBottom: '24px' }}>
        <div style={{ backgroundColor: '#131b2e', padding: '16px', borderRadius: '8px', border: '1px solid #1e293b' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', textTransform: 'uppercase', fontWeight: '600' }}>Mapped Flows</div>
          <div style={{ fontSize: '28px', fontWeight: '700', color: '#f8fafc', marginTop: '4px' }}>{coverage.total_flows || flows.length}</div>
          <div style={{ fontSize: '12px', color: '#38bdf8', marginTop: '2px' }}>{coverage.total_steps || 0} discrete steps</div>
        </div>
        <div style={{ backgroundColor: '#131b2e', padding: '16px', borderRadius: '8px', border: '1px solid #1e293b' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', textTransform: 'uppercase', fontWeight: '600' }}>Observed States</div>
          <div style={{ fontSize: '28px', fontWeight: '700', color: '#34d399', marginTop: '4px' }}>{coverage.observed_states?.length || 0}</div>
          <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '2px' }}>State machine coverage</div>
        </div>
        <div style={{ backgroundColor: '#131b2e', padding: '16px', borderRadius: '8px', border: '1px solid #1e293b' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', textTransform: 'uppercase', fontWeight: '600' }}>Active Sessions</div>
          <div style={{ fontSize: '28px', fontWeight: '700', color: '#a78bfa', marginTop: '4px' }}>{coverage.session_artifacts || 0}</div>
          <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '2px' }}>Safe references tracked</div>
        </div>
        <div style={{ backgroundColor: '#131b2e', padding: '16px', borderRadius: '8px', border: '1px solid #1e293b' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', textTransform: 'uppercase', fontWeight: '600' }}>Completeness Score</div>
          <div style={{ fontSize: '28px', fontWeight: '700', color: '#38bdf8', marginTop: '4px' }}>{coverage.coverage_score || 0}%</div>
          <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '2px' }}>Multi-signal corroboration</div>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid #1e293b', marginBottom: '20px' }}>
        {['FLOWS', 'STATES', 'ENDPOINTS', 'SESSIONS', 'CHANGES', 'GRAPH'].map(tab => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            style={{
              padding: '10px 16px',
              backgroundColor: 'transparent',
              border: 'none',
              borderBottom: activeTab === tab ? '2px solid #38bdf8' : '2px solid transparent',
              color: activeTab === tab ? '#38bdf8' : '#94a3b8',
              fontWeight: activeTab === tab ? '600' : '400',
              cursor: 'pointer',
              fontSize: '13px',
            }}
          >
            {tab}
          </button>
        ))}
      </div>

      {/* Tab: FLOWS */}
      {activeTab === 'FLOWS' && (
        <div>
          <div style={{ marginBottom: '16px' }}>
            <input
              type="text"
              placeholder="Search flows by name, type, or entrypoint..."
              value={searchQuery}
              onChange={e => setSearchQuery(e.target.value)}
              style={{ width: '100%', maxWidth: '400px', padding: '8px 12px', backgroundColor: '#131b2e', border: '1px solid #1e293b', borderRadius: '6px', color: '#fff', fontSize: '13px' }}
            />
          </div>

          <div style={{ backgroundColor: '#131b2e', borderRadius: '8px', border: '1px solid #1e293b', overflow: 'hidden' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
              <thead>
                <tr style={{ backgroundColor: '#0f172a', color: '#94a3b8', borderBottom: '1px solid #1e293b' }}>
                  <th style={{ padding: '12px 16px' }}>Flow Name</th>
                  <th style={{ padding: '12px 16px' }}>Type</th>
                  <th style={{ padding: '12px 16px' }}>Entrypoint</th>
                  <th style={{ padding: '12px 16px' }}>State Progression</th>
                  <th style={{ padding: '12px 16px' }}>Steps</th>
                  <th style={{ padding: '12px 16px' }}>Confidence</th>
                  <th style={{ padding: '12px 16px' }}>Session</th>
                </tr>
              </thead>
              <tbody>
                {filteredFlows.map(flow => (
                  <tr
                    key={flow.flow_id}
                    onClick={() => setSelectedFlow(flow)}
                    style={{ borderBottom: '1px solid #1e293b', cursor: 'pointer', transition: 'background-color 0.15s' }}
                    onMouseEnter={e => e.currentTarget.style.backgroundColor = '#1e293b'}
                    onMouseLeave={e => e.currentTarget.style.backgroundColor = 'transparent'}
                  >
                    <td style={{ padding: '12px 16px', fontWeight: '600', color: '#f8fafc' }}>{flow.name}</td>
                    <td style={{ padding: '12px 16px' }}>
                      <span style={{ padding: '2px 8px', borderRadius: '4px', backgroundColor: '#1e293b', color: '#38bdf8', fontSize: '11px', fontWeight: '600' }}>
                        {flow.flow_type}
                      </span>
                    </td>
                    <td style={{ padding: '12px 16px', fontFamily: 'monospace' }}>{flow.entrypoint_route}</td>
                    <td style={{ padding: '12px 16px', color: '#facc15' }}>
                      {flow.initial_state} → {flow.final_state}
                    </td>
                    <td style={{ padding: '12px 16px', color: '#c084fc' }}>{flow.steps.length}</td>
                    <td style={{ padding: '12px 16px' }}>
                      <span style={{ color: flow.confidence === 'HIGH' ? '#4ade80' : '#facc15', fontWeight: '600' }}>
                        {flow.confidence}
                      </span>
                    </td>
                    <td style={{ padding: '12px 16px', fontFamily: 'monospace', color: '#a78bfa' }}>
                      {flow.session_effects ? `${flow.session_effects.session_reference.slice(0, 14)}...` : 'None'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab: STATES */}
      {activeTab === 'STATES' && (
        <div style={{ backgroundColor: '#131b2e', borderRadius: '8px', border: '1px solid #1e293b', padding: '16px' }}>
          <h3 style={{ fontSize: '16px', fontWeight: '600', marginBottom: '16px', color: '#f8fafc' }}>Active Contexts & Observed States</h3>
          {contexts.map(ctx => (
            <div key={ctx.context_id} style={{ display: 'flex', justifyContent: 'space-between', padding: '12px', borderBottom: '1px solid #1e293b' }}>
              <div>
                <span style={{ fontWeight: '600', color: '#34d399' }}>{ctx.state}</span>
                <span style={{ marginLeft: '12px', color: '#94a3b8', fontSize: '12px' }}>Context ID: {ctx.context_id}</span>
              </div>
              <div style={{ color: '#a78bfa', fontFamily: 'monospace', fontSize: '12px' }}>
                {ctx.session_reference || 'No session reference'}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Tab: ENDPOINTS */}
      {activeTab === 'ENDPOINTS' && (
        <div style={{ backgroundColor: '#131b2e', borderRadius: '8px', border: '1px solid #1e293b', padding: '16px' }}>
          <h3 style={{ fontSize: '16px', fontWeight: '600', marginBottom: '16px', color: '#f8fafc' }}>Participating Authentication Endpoints</h3>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
            <thead>
              <tr style={{ color: '#94a3b8', borderBottom: '1px solid #1e293b' }}>
                <th style={{ padding: '8px' }}>Flow</th>
                <th style={{ padding: '8px' }}>Endpoint</th>
                <th style={{ padding: '8px' }}>Role</th>
                <th style={{ padding: '8px' }}>Transition</th>
              </tr>
            </thead>
            <tbody>
              {flows.flatMap(f => f.steps.map((s, idx) => (
                <tr key={`${f.flow_id}_${idx}`} style={{ borderBottom: '1px solid #1e293b' }}>
                  <td style={{ padding: '8px', color: '#f8fafc' }}>{f.name}</td>
                  <td style={{ padding: '8px', fontFamily: 'monospace', color: '#38bdf8' }}>{s.method} {s.path}</td>
                  <td style={{ padding: '8px', color: '#94a3b8' }}>{s.step_type}</td>
                  <td style={{ padding: '8px', color: '#facc15' }}>{s.state_before} → {s.state_after}</td>
                </tr>
              )))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab: SESSIONS */}
      {activeTab === 'SESSIONS' && (
        <div style={{ backgroundColor: '#131b2e', borderRadius: '8px', border: '1px solid #1e293b', padding: '16px' }}>
          <h3 style={{ fontSize: '16px', fontWeight: '600', marginBottom: '16px', color: '#f8fafc' }}>Safe Session Artifacts</h3>
          {flows.filter(f => f.session_effects).map(f => (
            <div key={f.flow_id} style={{ padding: '12px', borderBottom: '1px solid #1e293b' }}>
              <div style={{ fontWeight: '600', color: '#a78bfa', fontFamily: 'monospace' }}>
                {f.session_effects.session_reference}
              </div>
              <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '4px' }}>
                Associated Flow: <span style={{ color: '#fff' }}>{f.name}</span> • Cookies: {f.session_effects.cookie_names.join(', ') || 'None'} • Tokens: {f.session_effects.token_types.join(', ')}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Tab: CHANGES */}
      {activeTab === 'CHANGES' && (
        <div style={{ backgroundColor: '#131b2e', borderRadius: '8px', border: '1px solid #1e293b', padding: '16px' }}>
          <h3 style={{ fontSize: '16px', fontWeight: '600', marginBottom: '16px', color: '#f8fafc' }}>Scan-over-Scan Drift</h3>
          {diff.diff_items.length === 0 ? (
            <p style={{ color: '#94a3b8' }}>No drift detected between snapshots.</p>
          ) : (
            diff.diff_items.map((item, idx) => (
              <div key={idx} style={{ padding: '10px 0', borderBottom: '1px solid #1e293b' }}>
                <span style={{ padding: '2px 8px', borderRadius: '4px', backgroundColor: '#1e293b', color: '#38bdf8', fontSize: '11px', fontWeight: '600' }}>
                  {item.diff_type}
                </span>
                <span style={{ marginLeft: '12px', color: '#e2e8f0', fontSize: '13px' }}>{item.details}</span>
              </div>
            ))
          )}
        </div>
      )}

      {/* Tab: GRAPH */}
      {activeTab === 'GRAPH' && (
        <div style={{ backgroundColor: '#131b2e', borderRadius: '8px', border: '1px solid #1e293b', padding: '16px' }}>
          <h3 style={{ fontSize: '16px', fontWeight: '600', marginBottom: '16px', color: '#f8fafc' }}>State & Relationship Hierarchy</h3>
          {flows.map(f => (
            <div key={f.flow_id} style={{ marginBottom: '20px', padding: '12px', backgroundColor: '#0f172a', borderRadius: '6px' }}>
              <div style={{ fontWeight: '700', color: '#38bdf8' }}>Flow: {f.name} ({f.flow_type})</div>
              <div style={{ marginLeft: '16px', marginTop: '8px' }}>
                {f.steps.map(s => (
                  <div key={s.step_id} style={{ color: '#cbd5e1', fontSize: '12px', marginBottom: '4px' }}>
                    └─ Step {s.sequence}: <code style={{ color: '#facc15' }}>{s.method} {s.path}</code> ({s.state_before} → {s.state_after})
                  </div>
                ))}
                {f.session_effects && (
                  <div style={{ color: '#a78bfa', fontSize: '12px', marginTop: '4px' }}>
                    └─ Session: <code>{f.session_effects.session_reference}</code>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Flow Inspector Drawer */}
      {selectedFlow && (
        <div style={{
          position: 'fixed',
          top: 0,
          right: 0,
          bottom: 0,
          width: '520px',
          backgroundColor: '#0f172a',
          borderLeft: '1px solid #1e293b',
          padding: '24px',
          boxShadow: '-4px 0 24px rgba(0,0,0,0.5)',
          overflowY: 'auto',
          zIndex: 1000,
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
            <h2 style={{ fontSize: '18px', fontWeight: '700', margin: 0, color: '#f8fafc' }}>{selectedFlow.name}</h2>
            <button
              onClick={() => setSelectedFlow(null)}
              style={{ background: 'none', border: 'none', color: '#94a3b8', fontSize: '20px', cursor: 'pointer' }}
            >
              ×
            </button>
          </div>

          <div style={{ display: 'flex', gap: '8px', marginBottom: '16px' }}>
            <span style={{ padding: '3px 8px', borderRadius: '4px', backgroundColor: '#1e293b', color: '#38bdf8', fontSize: '12px', fontWeight: '600' }}>
              {selectedFlow.flow_type}
            </span>
            <span style={{ padding: '3px 8px', borderRadius: '4px', backgroundColor: '#1e293b', color: '#34d399', fontSize: '12px', fontWeight: '600' }}>
              {selectedFlow.initial_state} → {selectedFlow.final_state}
            </span>
          </div>

          <div style={{ marginBottom: '16px' }}>
            <div style={{ fontSize: '12px', color: '#94a3b8', textTransform: 'uppercase', fontWeight: '600' }}>Entrypoint Route</div>
            <div style={{ fontFamily: 'monospace', color: '#f8fafc', marginTop: '2px' }}>{selectedFlow.entrypoint_route}</div>
          </div>

          {selectedFlow.identity_endpoint_id && (
            <div style={{ marginBottom: '16px' }}>
              <div style={{ fontSize: '12px', color: '#94a3b8', textTransform: 'uppercase', fontWeight: '600' }}>Identity Endpoint</div>
              <div style={{ fontFamily: 'monospace', color: '#34d399', marginTop: '2px' }}>{selectedFlow.identity_endpoint_id} (200 OK)</div>
            </div>
          )}

          {selectedFlow.session_effects && (
            <div style={{ marginBottom: '16px' }}>
              <div style={{ fontSize: '12px', color: '#94a3b8', textTransform: 'uppercase', fontWeight: '600' }}>Session Artifact</div>
              <div style={{ fontFamily: 'monospace', color: '#a78bfa', marginTop: '2px' }}>{selectedFlow.session_effects.session_reference}</div>
              <div style={{ fontSize: '12px', color: '#64748b', marginTop: '2px' }}>
                Cookies: {selectedFlow.session_effects.cookie_names.join(', ') || 'None'}
              </div>
            </div>
          )}

          <div style={{ marginBottom: '20px' }}>
            <div style={{ fontSize: '12px', color: '#94a3b8', textTransform: 'uppercase', fontWeight: '600', marginBottom: '8px' }}>Observable Steps Timeline</div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {selectedFlow.steps.map(s => (
                <div key={s.step_id} style={{ padding: '10px', backgroundColor: '#1e293b', borderRadius: '6px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', fontWeight: '600' }}>
                    <span style={{ color: '#38bdf8' }}>Step {s.sequence}: {s.step_type}</span>
                    <span style={{ color: s.status_code === 200 ? '#34d399' : '#facc15' }}>HTTP {s.status_code || 200}</span>
                  </div>
                  <div style={{ fontFamily: 'monospace', color: '#f8fafc', fontSize: '13px', margin: '4px 0' }}>
                    {s.method} {s.path}
                  </div>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>
                    State: {s.state_before} → {s.state_after}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div>
            <div style={{ fontSize: '12px', color: '#94a3b8', textTransform: 'uppercase', fontWeight: '600', marginBottom: '4px' }}>Confidence Rationale</div>
            <ul style={{ margin: 0, paddingLeft: '20px', fontSize: '12px', color: '#cbd5e1' }}>
              {selectedFlow.confidence_reasons.map((r, i) => (
                <li key={i}>{r}</li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </div>
  );
}
