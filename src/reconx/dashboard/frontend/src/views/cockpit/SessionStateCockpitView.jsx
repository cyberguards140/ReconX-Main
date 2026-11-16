import React, { useState, useEffect } from 'react';

export default function SessionStateCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('OVERVIEW');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedStateFilter, setSelectedStateFilter] = useState('ALL');
  const [selectedSession, setSelectedSession] = useState(null);
  const [loading, setLoading] = useState(false);
  const [report, setReport] = useState(null);

  const targetId = activeProject?.target || 'demo-corp.com';

  useEffect(() => {
    fetchSessionData();
  }, [targetId]);

  const fetchSessionData = async () => {
    setLoading(true);
    try {
      const res = await fetch(`/api/v1/sessions/${targetId}`);
      if (res.ok) {
        const data = await res.json();
        setReport(data);
      } else {
        // Fallback demo state
        setReport({
          target_id: targetId,
          generated_at: new Date().toISOString(),
          sessions: [
            {
              session_id: 'sess_9f18a24c5b12ef31',
              target_id: targetId,
              state: 'AUTHENTICATED',
              confidence: 'HIGH',
              created_at: new Date(Date.now() - 3600000).toISOString(),
              updated_at: new Date().toISOString(),
              last_observed: new Date().toISOString(),
              authentication_flow_id: 'flow_primary_login_01',
              identity_reference: 'user_ref_a1b2c3d4',
              cookie_references: ['ck_session_id_01', 'ck_auth_token_02'],
              token_references: [
                {
                  token_id: 'tok_bearer_88f1',
                  token_type: 'bearer',
                  location: 'header:Authorization',
                  fingerprint: 'tfp_99014a6dc912a',
                  lifecycle: 'active',
                  metadata: {},
                },
              ],
              associated_hosts: ['auth.demo-corp.com', 'api.demo-corp.com'],
              fingerprint: 'sfp_8812a4b12c99a01',
              is_active: true,
              is_authenticated: true,
              state_history: [
                {
                  transition_id: 'trans_01',
                  session_id: 'sess_9f18a24c5b12ef31',
                  previous_state: 'ANONYMOUS',
                  new_state: 'AUTHENTICATING',
                  trigger: 'POST /api/auth/login',
                  timestamp: new Date(Date.now() - 3600000).toISOString(),
                  confidence: 'HIGH',
                  evidence_ids: ['ev_login_post'],
                  source: 'http_pipeline',
                },
                {
                  transition_id: 'trans_02',
                  session_id: 'sess_9f18a24c5b12ef31',
                  previous_state: 'AUTHENTICATING',
                  new_state: 'AUTHENTICATED',
                  trigger: '200 OK on /api/me with identity',
                  timestamp: new Date(Date.now() - 3590000).toISOString(),
                  confidence: 'HIGH',
                  evidence_ids: ['ev_identity_ok'],
                  source: 'state_resolver',
                },
              ],
              observations: [
                {
                  observation_id: 'obs_01',
                  session_id: 'sess_9f18a24c5b12ef31',
                  observation_type: 'HTTP_POST',
                  endpoint: '/api/auth/login',
                  status_code: 200,
                  headers_present: ['Set-Cookie'],
                  timestamp: new Date(Date.now() - 3600000).toISOString(),
                  evidence_id: 'ev_login_post',
                  details: {},
                },
                {
                  observation_id: 'obs_02',
                  session_id: 'sess_9f18a24c5b12ef31',
                  observation_type: 'HTTP_GET',
                  endpoint: '/api/me',
                  status_code: 200,
                  headers_present: ['Authorization'],
                  timestamp: new Date(Date.now() - 3590000).toISOString(),
                  evidence_id: 'ev_identity_ok',
                  details: {},
                },
              ],
              conflicts: [],
              evidence_ids: ['ev_login_post', 'ev_identity_ok'],
            },
            {
              session_id: 'sess_44a9bc81f02219e8',
              target_id: targetId,
              state: 'MFA_PENDING',
              confidence: 'HIGH',
              created_at: new Date(Date.now() - 1800000).toISOString(),
              updated_at: new Date().toISOString(),
              last_observed: new Date().toISOString(),
              authentication_flow_id: 'flow_mfa_stepup_02',
              identity_reference: 'user_ref_e5f6g7h8',
              cookie_references: ['ck_temp_session_03'],
              token_references: [],
              associated_hosts: ['auth.demo-corp.com'],
              fingerprint: 'sfp_44a9bc81f0aa123',
              is_active: true,
              is_authenticated: false,
              state_history: [
                {
                  transition_id: 'trans_mfa_01',
                  session_id: 'sess_44a9bc81f02219e8',
                  previous_state: 'AUTHENTICATING',
                  new_state: 'MFA_PENDING',
                  trigger: 'Login challenge requires TOTP',
                  timestamp: new Date(Date.now() - 1800000).toISOString(),
                  confidence: 'HIGH',
                  evidence_ids: ['ev_mfa_challenge'],
                  source: 'state_resolver',
                },
              ],
              observations: [],
              conflicts: [],
              evidence_ids: ['ev_mfa_challenge'],
            },
            {
              session_id: 'sess_198bba23fe09117c',
              target_id: targetId,
              state: 'EXPIRED',
              confidence: 'MEDIUM',
              created_at: new Date(Date.now() - 86400000).toISOString(),
              updated_at: new Date(Date.now() - 7200000).toISOString(),
              last_observed: new Date(Date.now() - 7200000).toISOString(),
              authentication_flow_id: 'flow_primary_login_01',
              identity_reference: 'user_ref_a1b2c3d4',
              cookie_references: ['ck_old_session_04'],
              token_references: [],
              associated_hosts: ['demo-corp.com'],
              fingerprint: 'sfp_198bba23fe999',
              is_active: false,
              is_authenticated: false,
              state_history: [
                {
                  transition_id: 'trans_exp_01',
                  session_id: 'sess_198bba23fe09117c',
                  previous_state: 'AUTHENTICATED',
                  new_state: 'EXPIRED',
                  trigger: 'Observed 401 on /api/me after session timeout',
                  timestamp: new Date(Date.now() - 7200000).toISOString(),
                  confidence: 'MEDIUM',
                  evidence_ids: ['ev_expired_401'],
                  source: 'state_resolver',
                },
              ],
              observations: [],
              conflicts: [],
              evidence_ids: ['ev_expired_401'],
            },
          ],
          coverage: {
            target_id: targetId,
            total_sessions: 3,
            active_sessions: 2,
            authenticated_sessions: 1,
            mfa_pending_sessions: 1,
            expired_sessions: 1,
            logged_out_sessions: 0,
            unknown_sessions: 0,
            anonymous_contexts: 14,
            total_transitions: 4,
            total_events: 18,
            total_conflicts: 0,
            high_confidence_ratio: 0.67,
            auth_flow_linkage_ratio: 1.0,
            cookie_correlation_ratio: 1.0,
            token_correlation_ratio: 0.33,
            evaluated_at: new Date().toISOString(),
          },
          conflicts: [],
          active_auth_contexts: [
            {
              target_id: targetId,
              session_id: 'sess_9f18a24c5b12ef31',
              state: 'AUTHENTICATED',
              identity_reference: 'user_ref_a1b2c3d4',
              authentication_flow_id: 'flow_primary_login_01',
              artifact_references: ['ck_session_id_01', 'tok_bearer_88f1'],
              timestamp: new Date().toISOString(),
              confidence: 'HIGH',
              is_anonymous: false,
              is_authenticated: true,
              can_crawl_authenticated: true,
              metadata: {},
            },
            {
              target_id: targetId,
              session_id: null,
              state: 'ANONYMOUS',
              identity_reference: null,
              authentication_flow_id: null,
              artifact_references: [],
              timestamp: new Date().toISOString(),
              confidence: 'HIGH',
              is_anonymous: true,
              is_authenticated: false,
              can_crawl_authenticated: false,
              metadata: {},
            },
          ],
          diff: null,
        });
      }
    } catch (e) {
      console.error('Error fetching session data', e);
    } finally {
      setLoading(false);
    }
  };

  const sessions = report?.sessions || [];
  const coverage = report?.coverage || {};
  const conflicts = report?.conflicts || [];
  const activeAuthContexts = report?.active_auth_contexts || [];

  const filteredSessions = sessions.filter((s) => {
    const matchesState = selectedStateFilter === 'ALL' || s.state === selectedStateFilter;
    const matchesSearch =
      !searchQuery ||
      s.session_id.toLowerCase().includes(searchQuery.toLowerCase()) ||
      (s.identity_reference && s.identity_reference.toLowerCase().includes(searchQuery.toLowerCase())) ||
      (s.authentication_flow_id && s.authentication_flow_id.toLowerCase().includes(searchQuery.toLowerCase()));
    return matchesState && matchesSearch;
  });

  const getBadgeColor = (state) => {
    switch (state) {
      case 'AUTHENTICATED':
        return 'bg-emerald-950/80 text-emerald-400 border-emerald-800';
      case 'MFA_PENDING':
        return 'bg-amber-950/80 text-amber-400 border-amber-800';
      case 'AUTHENTICATING':
        return 'bg-cyan-950/80 text-cyan-400 border-cyan-800';
      case 'EXPIRED':
        return 'bg-rose-950/80 text-rose-400 border-rose-800';
      case 'LOGGED_OUT':
        return 'bg-slate-800 text-slate-400 border-slate-700';
      case 'ANONYMOUS':
        return 'bg-indigo-950/80 text-indigo-400 border-indigo-800';
      default:
        return 'bg-slate-900 text-slate-500 border-slate-800';
    }
  };

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 p-6 overflow-y-auto space-y-6">
      {/* Top Header Bar */}
      <div className="flex items-center justify-between border-b border-slate-800 pb-4">
        <div>
          <div className="flex items-center space-x-3">
            <h1 className="text-2xl font-bold tracking-tight text-white flex items-center gap-2">
              <span className="text-cyan-400">SESSION</span> STATE INTELLIGENCE
            </h1>
            <span className="px-2 py-0.5 rounded text-xs font-semibold bg-cyan-950 border border-cyan-800 text-cyan-300">
              PHASE 133
            </span>
          </div>
          <p className="text-sm text-slate-400 mt-1">
            Authoritative source of truth for observed authentication states, transitions, AuthContext crawling contracts, and secret-safe artifact bindings.
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <button
            onClick={fetchSessionData}
            disabled={loading}
            className="px-3 py-1.5 rounded bg-slate-900 hover:bg-slate-800 border border-slate-700 text-xs font-medium text-slate-200 transition"
          >
            {loading ? 'Refreshing...' : 'Refresh State'}
          </button>
        </div>
      </div>

      {/* Metric Cards Banner */}
      <div className="grid grid-cols-2 md:grid-cols-6 gap-3">
        <div className="bg-slate-900/90 border border-slate-800 p-3 rounded-lg">
          <div className="text-xs text-slate-400 font-medium">Active Sessions</div>
          <div className="text-2xl font-bold text-cyan-400 mt-1">{coverage.active_sessions || 0}</div>
          <div className="text-[10px] text-slate-500 mt-1">Operational contexts</div>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 p-3 rounded-lg">
          <div className="text-xs text-slate-400 font-medium">Authenticated</div>
          <div className="text-2xl font-bold text-emerald-400 mt-1">{coverage.authenticated_sessions || 0}</div>
          <div className="text-[10px] text-slate-500 mt-1">Confirmed sessions</div>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 p-3 rounded-lg">
          <div className="text-xs text-slate-400 font-medium">MFA Pending</div>
          <div className="text-2xl font-bold text-amber-400 mt-1">{coverage.mfa_pending_sessions || 0}</div>
          <div className="text-[10px] text-slate-500 mt-1">Challenge issued</div>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 p-3 rounded-lg">
          <div className="text-xs text-slate-400 font-medium">Expired / Out</div>
          <div className="text-2xl font-bold text-rose-400 mt-1">
            {(coverage.expired_sessions || 0) + (coverage.logged_out_sessions || 0)}
          </div>
          <div className="text-[10px] text-slate-500 mt-1">Terminated contexts</div>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 p-3 rounded-lg">
          <div className="text-xs text-slate-400 font-medium">Anonymous Contexts</div>
          <div className="text-2xl font-bold text-indigo-400 mt-1">{coverage.anonymous_contexts || 0}</div>
          <div className="text-[10px] text-slate-500 mt-1">Baseline crawler tags</div>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 p-3 rounded-lg">
          <div className="text-xs text-slate-400 font-medium">Conflicts</div>
          <div className="text-2xl font-bold text-amber-500 mt-1">{coverage.total_conflicts || 0}</div>
          <div className="text-[10px] text-slate-500 mt-1">Contradictory signals</div>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex border-b border-slate-800 space-x-1">
        {[
          { id: 'OVERVIEW', label: 'Overview' },
          { id: 'ACTIVE_CONTEXTS', label: 'Active Contexts (Phase 134)' },
          { id: 'SESSIONS', label: `Sessions (${sessions.length})` },
          { id: 'TIMELINE', label: 'State Timeline' },
          { id: 'ARTIFACTS', label: 'Artifacts & Scopes' },
          { id: 'CONFLICTS', label: `Conflicts (${conflicts.length})` },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`px-4 py-2 text-xs font-semibold rounded-t-md transition ${
              activeTab === tab.id
                ? 'bg-slate-900 text-cyan-400 border-t-2 border-cyan-500'
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900/50'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* TAB 1: OVERVIEW */}
      {activeTab === 'OVERVIEW' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="bg-slate-900 border border-slate-800 rounded-lg p-5">
              <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-cyan-400"></span>
                Session State Distribution
              </h3>
              <div className="space-y-3">
                {[
                  { label: 'AUTHENTICATED', count: coverage.authenticated_sessions || 0, color: 'bg-emerald-500' },
                  { label: 'MFA_PENDING', count: coverage.mfa_pending_sessions || 0, color: 'bg-amber-500' },
                  { label: 'EXPIRED', count: coverage.expired_sessions || 0, color: 'bg-rose-500' },
                  { label: 'LOGGED_OUT', count: coverage.logged_out_sessions || 0, color: 'bg-slate-600' },
                  { label: 'UNKNOWN', count: coverage.unknown_sessions || 0, color: 'bg-indigo-500' },
                ].map((row) => (
                  <div key={row.label} className="flex items-center justify-between text-xs">
                    <span className="text-slate-400">{row.label}</span>
                    <div className="flex items-center gap-3">
                      <div className="w-32 bg-slate-800 rounded-full h-2 overflow-hidden">
                        <div
                          className={`${row.color} h-2 rounded-full`}
                          style={{
                            width: `${coverage.total_sessions ? (row.count / coverage.total_sessions) * 100 : 0}%`,
                          }}
                        ></div>
                      </div>
                      <span className="font-semibold text-white w-6 text-right">{row.count}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-slate-900 border border-slate-800 rounded-lg p-5">
              <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-emerald-400"></span>
                Intelligence & Quality Ratios
              </h3>
              <div className="space-y-3 text-xs">
                <div className="flex justify-between items-center py-1 border-b border-slate-800">
                  <span className="text-slate-400">High Confidence Determinations</span>
                  <span className="font-semibold text-emerald-400">
                    {((coverage.high_confidence_ratio || 0) * 100).toFixed(1)}%
                  </span>
                </div>
                <div className="flex justify-between items-center py-1 border-b border-slate-800">
                  <span className="text-slate-400">AuthFlow Linkage Ratio</span>
                  <span className="font-semibold text-cyan-400">
                    {((coverage.auth_flow_linkage_ratio || 0) * 100).toFixed(1)}%
                  </span>
                </div>
                <div className="flex justify-between items-center py-1 border-b border-slate-800">
                  <span className="text-slate-400">Cookie Correlation Ratio</span>
                  <span className="font-semibold text-yellow-400">
                    {((coverage.cookie_correlation_ratio || 0) * 100).toFixed(1)}%
                  </span>
                </div>
                <div className="flex justify-between items-center py-1 border-b border-slate-800">
                  <span className="text-slate-400">Token Correlation Ratio</span>
                  <span className="font-semibold text-purple-400">
                    {((coverage.token_correlation_ratio || 0) * 100).toFixed(1)}%
                  </span>
                </div>
                <div className="flex justify-between items-center py-1">
                  <span className="text-slate-400">Total Lifecycle Transitions</span>
                  <span className="font-semibold text-white">{coverage.total_transitions || 0}</span>
                </div>
              </div>
            </div>
          </div>

          {/* Secret safety assurance banner */}
          <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-4 flex items-center justify-between text-xs">
            <div className="flex items-center space-x-3">
              <span className="px-2 py-1 rounded bg-emerald-950 border border-emerald-800 text-emerald-300 font-bold">
                SECRET-SAFE
              </span>
              <span className="text-slate-300">
                Zero target session tokens or credentials are stored or displayed. All references use one-way SHA-256 fingerprints (<code className="text-cyan-400">sess_...</code>).
              </span>
            </div>
            <span className="text-slate-500 font-mono text-[11px]">{targetId}</span>
          </div>
        </div>
      )}

      {/* TAB 2: ACTIVE CONTEXTS (PHASE 134 HANDOFF) */}
      {activeTab === 'ACTIVE_CONTEXTS' && (
        <div className="space-y-4">
          <div className="bg-slate-900 border border-slate-800 rounded-lg p-4">
            <h3 className="text-sm font-semibold text-white mb-2">Phase 134 Crawler Handoff Contexts</h3>
            <p className="text-xs text-slate-400 mb-4">
              Authoritative <code className="text-cyan-400">AuthContext</code> structures consumed by authentication-aware crawling to separate unauthenticated exploration from privileged crawl targets.
            </p>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {activeAuthContexts.map((ctx, idx) => (
                <div
                  key={idx}
                  className="bg-slate-950 border border-slate-800 rounded-lg p-4 space-y-3 font-mono text-xs"
                >
                  <div className="flex items-center justify-between border-b border-slate-850 pb-2">
                    <span className="text-slate-400 font-semibold">
                      {ctx.is_anonymous ? 'ANONYMOUS CONTEXT' : `SESSION: ${ctx.session_id}`}
                    </span>
                    <span className={`px-2 py-0.5 rounded text-[10px] font-bold border ${getBadgeColor(ctx.state)}`}>
                      {ctx.state}
                    </span>
                  </div>

                  <div className="space-y-1.5 text-slate-300">
                    <div>
                      <span className="text-slate-500">Identity:</span> {ctx.identity_reference || '<ANONYMOUS>'}
                    </div>
                    <div>
                      <span className="text-slate-500">AuthFlow:</span> {ctx.authentication_flow_id || 'None'}
                    </div>
                    <div>
                      <span className="text-slate-500">Artifact Count:</span> {ctx.artifact_references.length} (Cookies/Tokens)
                    </div>
                    <div>
                      <span className="text-slate-500">Crawler Permitted:</span>{' '}
                      <span className={ctx.can_crawl_authenticated ? 'text-emerald-400 font-bold' : 'text-slate-400'}>
                        {ctx.can_crawl_authenticated ? 'AUTHENTICATED CRAWL' : 'ANONYMOUS CRAWL ONLY'}
                      </span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: SESSIONS LIST & INSPECTOR */}
      {activeTab === 'SESSIONS' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 space-y-4">
            <div className="flex items-center space-x-3">
              <input
                type="text"
                placeholder="Search session ID, identity, or flow..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="flex-1 bg-slate-900 border border-slate-800 rounded px-3 py-1.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-cyan-500"
              />
              <select
                value={selectedStateFilter}
                onChange={(e) => setSelectedStateFilter(e.target.value)}
                className="bg-slate-900 border border-slate-800 rounded px-3 py-1.5 text-xs text-slate-300 focus:outline-none focus:border-cyan-500"
              >
                <option value="ALL">All States</option>
                <option value="AUTHENTICATED">AUTHENTICATED</option>
                <option value="MFA_PENDING">MFA_PENDING</option>
                <option value="AUTHENTICATING">AUTHENTICATING</option>
                <option value="EXPIRED">EXPIRED</option>
                <option value="LOGGED_OUT">LOGGED_OUT</option>
              </select>
            </div>

            <div className="bg-slate-900 border border-slate-800 rounded-lg overflow-hidden">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-950 text-slate-400 border-b border-slate-800">
                  <tr>
                    <th className="p-3">Session ID</th>
                    <th className="p-3">State</th>
                    <th className="p-3">Identity</th>
                    <th className="p-3">Artifacts</th>
                    <th className="p-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {filteredSessions.map((s) => (
                    <tr
                      key={s.session_id}
                      onClick={() => setSelectedSession(s)}
                      className={`cursor-pointer transition ${
                        selectedSession?.session_id === s.session_id
                          ? 'bg-cyan-950/40 text-cyan-200'
                          : 'hover:bg-slate-800/60 text-slate-300'
                      }`}
                    >
                      <td className="p-3 font-mono font-bold text-cyan-400">{s.session_id}</td>
                      <td className="p-3">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold border ${getBadgeColor(s.state)}`}>
                          {s.state}
                        </span>
                      </td>
                      <td className="p-3 font-mono">{s.identity_reference || '-'}</td>
                      <td className="p-3 text-slate-400">
                        {s.cookie_references.length} cookies, {s.token_references.length} tokens
                      </td>
                      <td className="p-3 text-right">
                        <button className="text-[11px] text-cyan-400 hover:underline font-medium">Inspect</button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Inspector Panel */}
          <div className="bg-slate-900 border border-slate-800 rounded-lg p-5 space-y-4">
            <h3 className="text-sm font-semibold text-white border-b border-slate-800 pb-2">Session Inspector</h3>
            {selectedSession ? (
              <div className="space-y-4 text-xs font-mono">
                <div>
                  <div className="text-slate-500">Session ID</div>
                  <div className="text-cyan-400 font-bold break-all">{selectedSession.session_id}</div>
                </div>

                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <div className="text-slate-500">State</div>
                    <span className={`px-2 py-0.5 rounded text-[10px] font-bold border inline-block mt-1 ${getBadgeColor(selectedSession.state)}`}>
                      {selectedSession.state}
                    </span>
                  </div>
                  <div>
                    <div className="text-slate-500">Confidence</div>
                    <div className="text-emerald-400 font-semibold mt-1">{selectedSession.confidence}</div>
                  </div>
                </div>

                <div>
                  <div className="text-slate-500">Identity Reference</div>
                  <div className="text-white mt-1">{selectedSession.identity_reference || 'None'}</div>
                </div>

                <div>
                  <div className="text-slate-500">Authentication Flow</div>
                  <div className="text-blue-400 mt-1">{selectedSession.authentication_flow_id || 'None'}</div>
                </div>

                <div>
                  <div className="text-slate-500">Protected Fingerprint</div>
                  <div className="text-slate-400 text-[11px] break-all mt-1">{selectedSession.fingerprint}</div>
                </div>

                <div>
                  <div className="text-slate-500">Associated Hosts</div>
                  <div className="text-slate-300 mt-1">
                    {selectedSession.associated_hosts?.length ? selectedSession.associated_hosts.join(', ') : 'None'}
                  </div>
                </div>

                <div>
                  <div className="text-slate-500">Transitions Recorded</div>
                  <div className="text-white mt-1">{selectedSession.state_history.length}</div>
                </div>
              </div>
            ) : (
              <div className="text-xs text-slate-500 text-center py-12">Select a session to inspect details</div>
            )}
          </div>
        </div>
      )}

      {/* TAB 4: STATE TIMELINE */}
      {activeTab === 'TIMELINE' && (
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-5 space-y-4">
          <h3 className="text-sm font-semibold text-white">Chronological State Progression</h3>
          {selectedSession ? (
            <div className="relative border-l-2 border-slate-800 ml-4 pl-6 space-y-6">
              {selectedSession.state_history.map((t, idx) => (
                <div key={idx} className="relative">
                  <div className="absolute -left-[31px] top-1 w-3.5 h-3.5 rounded-full bg-cyan-500 border-2 border-slate-950"></div>
                  <div className="flex items-center space-x-3 text-xs">
                    <span className="font-mono text-slate-500">{t.timestamp}</span>
                    <span className={`px-2 py-0.5 rounded text-[10px] font-bold border ${getBadgeColor(t.new_state)}`}>
                      {t.new_state}
                    </span>
                    <span className="text-slate-300">via {t.trigger}</span>
                  </div>
                  <div className="text-[11px] text-slate-500 mt-1">
                    Confidence: {t.confidence} | Source: {t.source}
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-xs text-slate-500 text-center py-8">Select a session from the Sessions tab to view its timeline</div>
          )}
        </div>
      )}

      {/* TAB 5: ARTIFACTS & SCOPES */}
      {activeTab === 'ARTIFACTS' && (
        <div className="space-y-4">
          <div className="bg-slate-900 border border-slate-800 rounded-lg p-5">
            <h3 className="text-sm font-semibold text-white mb-3">Linked Session Artifacts</h3>
            {selectedSession ? (
              <div className="space-y-4 text-xs font-mono">
                <div>
                  <h4 className="text-yellow-400 font-bold mb-2">Cookies ({selectedSession.cookie_references.length})</h4>
                  <div className="space-y-1">
                    {selectedSession.cookie_references.map((cid, idx) => (
                      <div key={idx} className="bg-slate-950 p-2 rounded border border-slate-850 flex justify-between">
                        <span className="text-cyan-400">{cid}</span>
                        <span className="text-slate-500">VALUE: ████████</span>
                      </div>
                    ))}
                  </div>
                </div>

                <div>
                  <h4 className="text-purple-400 font-bold mb-2">Tokens ({selectedSession.token_references.length})</h4>
                  <div className="space-y-1">
                    {selectedSession.token_references.map((tok, idx) => (
                      <div key={idx} className="bg-slate-950 p-2 rounded border border-slate-850 flex justify-between">
                        <span className="text-cyan-400">{tok.token_id} ({tok.token_type})</span>
                        <span className="text-slate-500">{tok.location} &rarr; {tok.fingerprint}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            ) : (
              <div className="text-xs text-slate-500 text-center py-8">Select a session to view associated cookies and tokens</div>
            )}
          </div>
        </div>
      )}

      {/* TAB 6: CONFLICTS */}
      {activeTab === 'CONFLICTS' && (
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-5 space-y-4">
          <h3 className="text-sm font-semibold text-white">Contradictory Evidence & Conflicts</h3>
          {conflicts.length > 0 ? (
            <div className="space-y-3">
              {conflicts.map((c) => (
                <div key={c.conflict_id} className="bg-slate-950 border border-amber-900/60 rounded p-4 text-xs space-y-2">
                  <div className="flex justify-between items-center">
                    <span className="font-bold text-amber-400">{c.conflict_type}</span>
                    <span className="text-slate-500 font-mono text-[11px]">{c.conflict_id}</span>
                  </div>
                  <div className="text-slate-300">
                    Reported contradictory states: <code className="text-rose-400">{c.reported_states.join(', ')}</code>
                  </div>
                  <div className="text-slate-400">Resolution: {c.resolution}</div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-xs text-slate-500 text-center py-8">Zero state conflicts or contradictory evidence detected</div>
          )}
        </div>
      )}
    </div>
  );
}
