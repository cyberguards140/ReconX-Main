import React, { useState, useEffect } from 'react';

export default function CookieIntelligenceCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('COOKIES');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('ALL');
  const [selectedCookie, setSelectedCookie] = useState(null);
  const [loading, setLoading] = useState(false);
  const [report, setReport] = useState(null);

  const targetId = activeProject?.target || 'demo-corp.com';

  useEffect(() => {
    fetchCookieData();
  }, [targetId]);

  const fetchCookieData = async () => {
    setLoading(true);
    try {
      const res = await fetch(`/api/v1/cookies/${targetId}`);
      if (res.ok) {
        const data = await res.json();
        setReport(data);
      } else {
        // Fallback demo state if backend has no active scans
        setReport({
          target_id: targetId,
          generated_at: new Date().toISOString(),
          cookies: [
            {
              cookie_id: 'ck_session_id_01',
              name: 'session_id',
              domain: 'auth.demo-corp.com',
              path: '/',
              host_only: true,
              secure: true,
              http_only: true,
              same_site: 'Strict',
              same_site_explicit: true,
              partitioned: false,
              persistent: false,
              value_reference: 'val_9f18a24c5b12ef31',
              value_masked: '████████',
              fingerprint: 'ck_fp_8812a4b12c',
              category: 'SESSION',
              lifecycle_state: 'OBSERVED',
              source: 'http_response',
              first_seen: new Date().toISOString(),
              last_seen: new Date().toISOString(),
              session_references: ['sess_9f18a24c5b12'],
              auth_flow_ids: ['flow_primary_login_01'],
              observed_endpoints: ['/api/auth/login', '/dashboard'],
              security_observations: ['AUTH_COOKIE_INDICATOR', 'BROAD_PATH_SCOPE'],
              evidence_ids: ['ev_resp_set_cookie_01', 'ev_login_exchange'],
            },
            {
              cookie_id: 'ck_auth_token_02',
              name: 'id_token',
              domain: 'demo-corp.com',
              path: '/api',
              host_only: false,
              secure: true,
              http_only: true,
              same_site: 'Lax',
              same_site_explicit: true,
              partitioned: true,
              persistent: true,
              max_age: 86400,
              value_reference: 'val_e5b128f99014a6dc',
              value_masked: '████████',
              fingerprint: 'ck_fp_44a9bc81f0',
              category: 'AUTHENTICATION',
              lifecycle_state: 'REPLACED',
              source: 'http_response',
              first_seen: new Date().toISOString(),
              last_seen: new Date().toISOString(),
              session_references: ['sess_9f18a24c5b12'],
              auth_flow_ids: ['flow_primary_login_01'],
              observed_endpoints: ['/api/me', '/api/token/refresh'],
              security_observations: ['AUTH_COOKIE_INDICATOR', 'PERSISTENT_COOKIE', 'BROAD_DOMAIN_SCOPE'],
              evidence_ids: ['ev_token_grant'],
            },
            {
              cookie_id: 'ck_xsrf_token_03',
              name: 'XSRF-TOKEN',
              domain: 'demo-corp.com',
              path: '/',
              host_only: false,
              secure: true,
              http_only: false,
              same_site: 'Strict',
              same_site_explicit: true,
              partitioned: false,
              persistent: false,
              value_reference: 'val_7c3a0194bf224810',
              value_masked: '████████',
              fingerprint: 'ck_fp_198bba23fe',
              category: 'CSRF',
              lifecycle_state: 'OBSERVED',
              source: 'http_response',
              first_seen: new Date().toISOString(),
              last_seen: new Date().toISOString(),
              session_references: ['sess_9f18a24c5b12'],
              auth_flow_ids: [],
              observed_endpoints: ['/api/auth/csrf'],
              security_observations: ['HTTPONLY_ATTRIBUTE_ABSENT', 'BROAD_DOMAIN_SCOPE', 'BROAD_PATH_SCOPE'],
              evidence_ids: ['ev_csrf_header'],
            },
            {
              cookie_id: 'ck_theme_pref_04',
              name: 'theme_mode',
              domain: 'demo-corp.com',
              path: '/',
              host_only: false,
              secure: false,
              http_only: false,
              same_site: 'Lax',
              same_site_explicit: false,
              partitioned: false,
              persistent: true,
              max_age: 31536000,
              value_reference: 'val_10f4bc9204e84992',
              value_masked: '████████',
              fingerprint: 'ck_fp_a98e21bc4d',
              category: 'PREFERENCE',
              lifecycle_state: 'OBSERVED',
              source: 'http_response',
              first_seen: new Date().toISOString(),
              last_seen: new Date().toISOString(),
              session_references: [],
              auth_flow_ids: [],
              observed_endpoints: ['/settings'],
              security_observations: ['SECURE_ATTRIBUTE_ABSENT', 'HTTPONLY_ATTRIBUTE_ABSENT', 'SAMESITE_ATTRIBUTE_ABSENT', 'BROAD_DOMAIN_SCOPE', 'BROAD_PATH_SCOPE', 'PERSISTENT_COOKIE'],
              evidence_ids: ['ev_pref_set'],
            },
            {
              cookie_id: 'ck_legacy_tracking_05',
              name: '_ga_session',
              domain: 'demo-corp.com',
              path: '/',
              host_only: false,
              secure: false,
              http_only: false,
              same_site: 'None',
              same_site_explicit: true,
              partitioned: false,
              persistent: true,
              max_age: 63072000,
              value_reference: 'val_4f7e22c980ba11fe',
              value_masked: '████████',
              fingerprint: 'ck_fp_33b8a1c900',
              category: 'ANALYTICS',
              lifecycle_state: 'OBSERVED',
              source: 'http_response',
              first_seen: new Date().toISOString(),
              last_seen: new Date().toISOString(),
              session_references: [],
              auth_flow_ids: [],
              observed_endpoints: ['/analytics/collect'],
              security_observations: ['SECURE_ATTRIBUTE_ABSENT', 'HTTPONLY_ATTRIBUTE_ABSENT', 'BROAD_DOMAIN_SCOPE', 'BROAD_PATH_SCOPE', 'PERSISTENT_COOKIE'],
              evidence_ids: ['ev_analytics_resp'],
            },
          ],
          coverage: {
            target_id: targetId,
            total_cookies: 5,
            session_cookies: 2,
            auth_cookies: 2,
            secure_cookies: 3,
            http_only_cookies: 2,
            same_site_cookies: 4,
            partitioned_cookies: 1,
            persistent_cookies: 3,
            rotated_cookies: 1,
            deleted_cookies: 0,
            conflicts_detected: 1,
            coverage_score: 88.5,
          },
          conflicts: [
            {
              conflict_id: 'conf_id_token_secure_01',
              target_id: targetId,
              cookie_id: 'ck_auth_token_02',
              cookie_name: 'id_token',
              attribute_name: 'secure',
              values_observed: [false, true],
              sources: ['http://demo-corp.com/api', 'https://demo-corp.com/api'],
              timestamp: new Date().toISOString(),
              evidence_ids: ['ev_insecure_origin', 'ev_secure_origin'],
            },
          ],
          diff: {
            diff_id: 'diff_01',
            target_id: targetId,
            previous_snapshot_id: 'snap_00',
            current_snapshot_id: 'snap_01',
            diff_items: [
              { diff_type: 'NEW_COOKIE', cookie_name: 'session_id', details: 'Discovered high-privilege session cookie on auth.demo-corp.com' },
              { diff_type: 'VALUE_ROTATED', cookie_name: 'id_token', details: 'Observed value rotation on /api/token/refresh' },
              { diff_type: 'ATTRIBUTE_CHANGED', cookie_name: 'id_token', details: 'Added CHIPS Partitioned directive' },
            ],
          },
          relationships: [
            { source_id: 'auth.demo-corp.com', verb: 'HOST_SETS_COOKIE', target_entity_id: 'ck_session_id_01', confidence: 'HIGH' },
            { source_id: 'ck_session_id_01', verb: 'COOKIE_SCOPED_TO_HOST', target_entity_id: 'auth.demo-corp.com', confidence: 'HIGH' },
            { source_id: 'sess_9f18a24c5b12', verb: 'SESSION_REFERENCES_COOKIE', target_entity_id: 'ck_session_id_01', confidence: 'HIGH' },
            { source_id: 'flow_primary_login_01', verb: 'AUTH_FLOW_ESTABLISHES_COOKIE', target_entity_id: 'ck_session_id_01', confidence: 'HIGH' },
            { source_id: 'ck_auth_token_02', verb: 'COOKIE_SCOPED_TO_PATH', target_entity_id: '/api', confidence: 'HIGH' },
          ],
        });
      }
    } catch (e) {
      console.error('Failed to fetch cookie data', e);
    } finally {
      setLoading(false);
    }
  };

  const cookies = report?.cookies || [];
  const coverage = report?.coverage || {};
  const conflicts = report?.conflicts || [];
  const diff = report?.diff || { diff_items: [] };
  const relationships = report?.relationships || [];

  const categories = ['ALL', 'SESSION', 'AUTHENTICATION', 'CSRF', 'PREFERENCE', 'ANALYTICS', 'FUNCTIONAL'];

  const filteredCookies = cookies.filter(c => {
    const matchesSearch =
      c.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      c.domain.toLowerCase().includes(searchQuery.toLowerCase()) ||
      c.category.toLowerCase().includes(searchQuery.toLowerCase()) ||
      c.value_reference.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesCat = selectedCategory === 'ALL' || c.category === selectedCategory;
    return matchesSearch && matchesCat;
  });

  return (
    <div style={{ padding: '24px', backgroundColor: '#090d16', color: '#e1e7f0', minHeight: '100vh', fontFamily: 'Inter, system-ui, sans-serif' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <h1 style={{ fontSize: '24px', fontWeight: '700', margin: 0, color: '#f8fafc' }}>Cookie Intelligence</h1>
            <span style={{ fontSize: '11px', padding: '3px 8px', borderRadius: '4px', backgroundColor: '#1e293b', color: '#38bdf8', fontWeight: '600' }}>GEN-4 • PHASE 132</span>
          </div>
          <p style={{ margin: '4px 0 0', color: '#94a3b8', fontSize: '14px' }}>
            First-class HTTP cookie inventory, RFC 6265bis scoping, attribute telemetry, and secret-safe lifecycle tracking.
          </p>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <span style={{ fontSize: '12px', color: '#64748b' }}>Target: <code style={{ color: '#38bdf8', background: '#0f172a', padding: '2px 6px', borderRadius: '3px' }}>{targetId}</code></span>
          <button
            onClick={fetchCookieData}
            style={{
              padding: '6px 14px',
              backgroundColor: '#1e293b',
              border: '1px solid #334155',
              borderRadius: '6px',
              color: '#e2e8f0',
              cursor: 'pointer',
              fontSize: '13px',
              fontWeight: '500',
            }}
          >
            {loading ? 'Refreshing...' : 'Refresh'}
          </button>
        </div>
      </div>

      {/* KPI Metrics Ribbon */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(6, 1fr)', gap: '12px', marginBottom: '24px' }}>
        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', fontWeight: '600', textTransform: 'uppercase' }}>Total Cookies</div>
          <div style={{ fontSize: '24px', fontWeight: '700', color: '#f8fafc', marginTop: '4px' }}>{coverage.total_cookies || cookies.length}</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px' }}>Tracked artifacts</div>
        </div>

        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', fontWeight: '600', textTransform: 'uppercase' }}>Session / Auth</div>
          <div style={{ fontSize: '24px', fontWeight: '700', color: '#38bdf8', marginTop: '4px' }}>
            {(coverage.session_cookies || 0) + (coverage.auth_cookies || 0)}
          </div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px' }}>Privilege-bound</div>
        </div>

        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', fontWeight: '600', textTransform: 'uppercase' }}>Secure Protected</div>
          <div style={{ fontSize: '24px', fontWeight: '700', color: '#10b981', marginTop: '4px' }}>
            {coverage.secure_cookies || 0} / {coverage.total_cookies || cookies.length}
          </div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px' }}>HTTPS encrypted</div>
        </div>

        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', fontWeight: '600', textTransform: 'uppercase' }}>HttpOnly Flagged</div>
          <div style={{ fontSize: '24px', fontWeight: '700', color: '#6366f1', marginTop: '4px' }}>
            {coverage.http_only_cookies || 0} / {coverage.total_cookies || cookies.length}
          </div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px' }}>XSS mitigated</div>
        </div>

        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', fontWeight: '600', textTransform: 'uppercase' }}>Conflicts Detected</div>
          <div style={{ fontSize: '24px', fontWeight: '700', color: conflicts.length > 0 ? '#f59e0b' : '#10b981', marginTop: '4px' }}>
            {conflicts.length}
          </div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px' }}>Divergent flags</div>
        </div>

        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', fontWeight: '600', textTransform: 'uppercase' }}>Completeness Score</div>
          <div style={{ fontSize: '24px', fontWeight: '700', color: '#ec4899', marginTop: '4px' }}>
            {coverage.coverage_score || 0}%
          </div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px' }}>Observational score</div>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', borderBottom: '1px solid #1e293b', gap: '24px', marginBottom: '20px' }}>
        {['COOKIES', 'FLAGS', 'CONFLICTS', 'GRAPH', 'DIFF', 'COVERAGE'].map(tab => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            style={{
              padding: '10px 0',
              background: 'none',
              border: 'none',
              borderBottom: activeTab === tab ? '2px solid #38bdf8' : '2px solid transparent',
              color: activeTab === tab ? '#38bdf8' : '#94a3b8',
              fontWeight: activeTab === tab ? '600' : '400',
              cursor: 'pointer',
              fontSize: '13px',
              textTransform: 'uppercase',
              letterSpacing: '0.5px',
            }}
          >
            {tab}
          </button>
        ))}
      </div>

      {/* Search & Category Filter */}
      {activeTab === 'COOKIES' && (
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px', gap: '16px' }}>
          <input
            type="text"
            placeholder="Search cookies by name, domain, category, reference..."
            value={searchQuery}
            onChange={e => setSearchQuery(e.target.value)}
            style={{
              padding: '8px 12px',
              backgroundColor: '#0f172a',
              border: '1px solid #334155',
              borderRadius: '6px',
              color: '#e2e8f0',
              fontSize: '13px',
              width: '380px',
            }}
          />

          <div style={{ display: 'flex', gap: '8px' }}>
            {categories.map(cat => (
              <button
                key={cat}
                onClick={() => setSelectedCategory(cat)}
                style={{
                  padding: '4px 10px',
                  borderRadius: '4px',
                  fontSize: '11px',
                  fontWeight: '600',
                  cursor: 'pointer',
                  border: selectedCategory === cat ? '1px solid #38bdf8' : '1px solid #1e293b',
                  backgroundColor: selectedCategory === cat ? '#0369a1' : '#0f172a',
                  color: selectedCategory === cat ? '#fff' : '#94a3b8',
                }}
              >
                {cat}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Main Tab Content */}
      {activeTab === 'COOKIES' && (
        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
            <thead>
              <tr style={{ background: '#1e293b', color: '#94a3b8', borderBottom: '1px solid #334155' }}>
                <th style={{ padding: '12px 16px' }}>Cookie Name</th>
                <th style={{ padding: '12px 16px' }}>Category</th>
                <th style={{ padding: '12px 16px' }}>Scope & Domain</th>
                <th style={{ padding: '12px 16px', textAlign: 'center' }}>Secure</th>
                <th style={{ padding: '12px 16px', textAlign: 'center' }}>HttpOnly</th>
                <th style={{ padding: '12px 16px' }}>SameSite</th>
                <th style={{ padding: '12px 16px' }}>Lifecycle</th>
                <th style={{ padding: '12px 16px' }}>Safe Reference</th>
                <th style={{ padding: '12px 16px', textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredCookies.map(cookie => (
                <tr
                  key={cookie.cookie_id}
                  style={{ borderBottom: '1px solid #1e293b', cursor: 'pointer' }}
                  onClick={() => setSelectedCookie(cookie)}
                >
                  <td style={{ padding: '12px 16px', fontWeight: '600', color: '#f8fafc' }}>
                    <code>{cookie.name}</code>
                    {cookie.partitioned && (
                      <span style={{ marginLeft: '6px', fontSize: '10px', background: '#3b82f6', color: '#fff', padding: '1px 4px', borderRadius: '3px' }}>CHIPS</span>
                    )}
                  </td>
                  <td style={{ padding: '12px 16px' }}>
                    <span style={{
                      padding: '3px 8px',
                      borderRadius: '4px',
                      fontSize: '11px',
                      fontWeight: '600',
                      backgroundColor:
                        cookie.category === 'AUTHENTICATION' ? '#701a75' :
                        cookie.category === 'SESSION' ? '#1e3a8a' :
                        cookie.category === 'CSRF' ? '#064e3b' : '#334155',
                      color:
                        cookie.category === 'AUTHENTICATION' ? '#f472b6' :
                        cookie.category === 'SESSION' ? '#60a5fa' :
                        cookie.category === 'CSRF' ? '#34d399' : '#cbd5e1',
                    }}>
                      {cookie.category}
                    </span>
                  </td>
                  <td style={{ padding: '12px 16px', color: '#cbd5e1' }}>
                    <code>{cookie.domain}{cookie.path}</code>
                    <span style={{ marginLeft: '6px', fontSize: '10px', color: '#64748b' }}>
                      ({cookie.host_only ? 'HostOnly' : 'Domain'})
                    </span>
                  </td>
                  <td style={{ padding: '12px 16px', textAlign: 'center' }}>
                    {cookie.secure ? <span style={{ color: '#10b981' }}>✓</span> : <span style={{ color: '#ef4444' }}>✗</span>}
                  </td>
                  <td style={{ padding: '12px 16px', textAlign: 'center' }}>
                    {cookie.http_only ? <span style={{ color: '#10b981' }}>✓</span> : <span style={{ color: '#ef4444' }}>✗</span>}
                  </td>
                  <td style={{ padding: '12px 16px', color: cookie.same_site_explicit ? '#e2e8f0' : '#f59e0b' }}>
                    {cookie.same_site}{cookie.same_site_explicit ? '' : '*'}
                  </td>
                  <td style={{ padding: '12px 16px' }}>
                    <span style={{
                      fontSize: '11px',
                      padding: '2px 6px',
                      borderRadius: '3px',
                      backgroundColor: cookie.lifecycle_state === 'DELETED' ? '#7f1d1d' : '#1e293b',
                      color: cookie.lifecycle_state === 'DELETED' ? '#f87171' : '#94a3b8',
                    }}>
                      {cookie.lifecycle_state}
                    </span>
                  </td>
                  <td style={{ padding: '12px 16px', color: '#64748b' }}>
                    <code>{cookie.value_reference}</code>
                  </td>
                  <td style={{ padding: '12px 16px', textAlign: 'right' }}>
                    <button
                      onClick={(e) => { e.stopPropagation(); setSelectedCookie(cookie); }}
                      style={{
                        padding: '4px 8px',
                        background: '#1e293b',
                        border: '1px solid #334155',
                        borderRadius: '4px',
                        color: '#38bdf8',
                        cursor: 'pointer',
                        fontSize: '11px',
                      }}
                    >
                      Inspect
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Security Flags Tab */}
      {activeTab === 'FLAGS' && (
        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
          <h3 style={{ margin: '0 0 16px', fontSize: '16px', color: '#f8fafc' }}>Security Attribute Audit & Security Observations</h3>
          <p style={{ color: '#94a3b8', fontSize: '13px', marginBottom: '20px' }}>
            Deterministic evaluation of security flags per RFC 6265bis. Observations reflect architectural posture rather than speculative vulnerabilities.
          </p>

          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
            <thead>
              <tr style={{ background: '#1e293b', color: '#94a3b8', borderBottom: '1px solid #334155' }}>
                <th style={{ padding: '10px 14px' }}>Cookie</th>
                <th style={{ padding: '10px 14px' }}>Category</th>
                <th style={{ padding: '10px 14px', textAlign: 'center' }}>Secure</th>
                <th style={{ padding: '10px 14px', textAlign: 'center' }}>HttpOnly</th>
                <th style={{ padding: '10px 14px' }}>SameSite</th>
                <th style={{ padding: '10px 14px' }}>Observations</th>
              </tr>
            </thead>
            <tbody>
              {cookies.map(c => (
                <tr key={c.cookie_id} style={{ borderBottom: '1px solid #1e293b' }}>
                  <td style={{ padding: '10px 14px', fontWeight: '600' }}><code>{c.name}</code></td>
                  <td style={{ padding: '10px 14px' }}>{c.category}</td>
                  <td style={{ padding: '10px 14px', textAlign: 'center' }}>
                    {c.secure ? <span style={{ color: '#10b981' }}>✓ YES</span> : <span style={{ color: '#ef4444' }}>✗ ABSENT</span>}
                  </td>
                  <td style={{ padding: '10px 14px', textAlign: 'center' }}>
                    {c.http_only ? <span style={{ color: '#10b981' }}>✓ YES</span> : <span style={{ color: '#ef4444' }}>✗ ABSENT</span>}
                  </td>
                  <td style={{ padding: '10px 14px' }}>
                    {c.same_site} {c.same_site_explicit ? '(Explicit)' : '(Default)'}
                  </td>
                  <td style={{ padding: '10px 14px' }}>
                    <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                      {c.security_observations.map(obs => (
                        <span key={obs} style={{ fontSize: '10px', background: '#1e293b', color: '#f59e0b', padding: '2px 6px', borderRadius: '3px' }}>
                          {obs}
                        </span>
                      ))}
                      {c.security_observations.length === 0 && (
                        <span style={{ fontSize: '11px', color: '#10b981' }}>All primary security flags present</span>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Conflicts Tab */}
      {activeTab === 'CONFLICTS' && (
        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
          <h3 style={{ margin: '0 0 16px', fontSize: '16px', color: '#f8fafc' }}>Observed Cookie Attribute Conflicts</h3>
          {conflicts.length === 0 ? (
            <p style={{ color: '#10b981', fontSize: '13px' }}>✓ No attribute divergence or conflicts detected across endpoints.</p>
          ) : (
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
              <thead>
                <tr style={{ background: '#1e293b', color: '#94a3b8', borderBottom: '1px solid #334155' }}>
                  <th style={{ padding: '10px 14px' }}>Conflict ID</th>
                  <th style={{ padding: '10px 14px' }}>Cookie</th>
                  <th style={{ padding: '10px 14px' }}>Attribute</th>
                  <th style={{ padding: '10px 14px' }}>Observed Values</th>
                  <th style={{ padding: '10px 14px' }}>Observed Sources</th>
                </tr>
              </thead>
              <tbody>
                {conflicts.map(conf => (
                  <tr key={conf.conflict_id} style={{ borderBottom: '1px solid #1e293b' }}>
                    <td style={{ padding: '10px 14px' }}><code>{conf.conflict_id}</code></td>
                    <td style={{ padding: '10px 14px', fontWeight: '600' }}><code>{conf.cookie_name}</code></td>
                    <td style={{ padding: '10px 14px', color: '#f59e0b' }}>{conf.attribute_name}</td>
                    <td style={{ padding: '10px 14px' }}><code>{JSON.stringify(conf.values_observed)}</code></td>
                    <td style={{ padding: '10px 14px', color: '#94a3b8' }}>{conf.sources.join(', ')}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {/* Graph Relationships Tab */}
      {activeTab === 'GRAPH' && (
        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
          <h3 style={{ margin: '0 0 16px', fontSize: '16px', color: '#f8fafc' }}>ReconGraph Cookie Projection ({relationships.length} Edges)</h3>
          <p style={{ color: '#94a3b8', fontSize: '13px', marginBottom: '20px' }}>
            Multi-hop relational edges connecting cookies to Host Scopes, Path Scopes, Authentication Flows, and Active Sessions.
          </p>

          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
            <thead>
              <tr style={{ background: '#1e293b', color: '#94a3b8', borderBottom: '1px solid #334155' }}>
                <th style={{ padding: '10px 14px' }}>Source Entity</th>
                <th style={{ padding: '10px 14px' }}>Relationship Verb</th>
                <th style={{ padding: '10px 14px' }}>Target Entity</th>
                <th style={{ padding: '10px 14px' }}>Confidence</th>
              </tr>
            </thead>
            <tbody>
              {relationships.map((rel, idx) => (
                <tr key={idx} style={{ borderBottom: '1px solid #1e293b' }}>
                  <td style={{ padding: '10px 14px' }}><code>{rel.source_id}</code></td>
                  <td style={{ padding: '10px 14px', color: '#38bdf8', fontWeight: '600' }}>{rel.verb}</td>
                  <td style={{ padding: '10px 14px' }}><code>{rel.target_entity_id}</code></td>
                  <td style={{ padding: '10px 14px', color: '#10b981' }}>{rel.confidence}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Diff Drift Tab */}
      {activeTab === 'DIFF' && (
        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
          <h3 style={{ margin: '0 0 16px', fontSize: '16px', color: '#f8fafc' }}>Differential Cookie Drift</h3>
          <p style={{ color: '#94a3b8', fontSize: '13px', marginBottom: '20px' }}>
            Tracking additions, value rotations, scope drifts, and deletions across scan snapshots (enforcing <code>NOT_OBSERVED != REMOVED</code>).
          </p>

          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
            <thead>
              <tr style={{ background: '#1e293b', color: '#94a3b8', borderBottom: '1px solid #334155' }}>
                <th style={{ padding: '10px 14px' }}>Drift Type</th>
                <th style={{ padding: '10px 14px' }}>Cookie</th>
                <th style={{ padding: '10px 14px' }}>Observation Details</th>
              </tr>
            </thead>
            <tbody>
              {diff.diff_items.map((item, idx) => (
                <tr key={idx} style={{ borderBottom: '1px solid #1e293b' }}>
                  <td style={{ padding: '10px 14px' }}>
                    <span style={{
                      fontSize: '11px',
                      padding: '2px 6px',
                      borderRadius: '3px',
                      backgroundColor: item.diff_type === 'NEW_COOKIE' ? '#064e3b' : '#1e3a8a',
                      color: item.diff_type === 'NEW_COOKIE' ? '#34d399' : '#60a5fa',
                    }}>
                      {item.diff_type}
                    </span>
                  </td>
                  <td style={{ padding: '10px 14px', fontWeight: '600' }}><code>{item.cookie_name}</code></td>
                  <td style={{ padding: '10px 14px', color: '#cbd5e1' }}>{item.details}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Coverage Scorecard Tab */}
      {activeTab === 'COVERAGE' && (
        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '24px' }}>
          <h3 style={{ margin: '0 0 16px', fontSize: '16px', color: '#f8fafc' }}>Completeness & Observational Scorecard</h3>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px' }}>
            <div style={{ background: '#1e293b', padding: '16px', borderRadius: '6px' }}>
              <div style={{ fontSize: '12px', color: '#94a3b8' }}>Overall Score</div>
              <div style={{ fontSize: '28px', fontWeight: '700', color: '#ec4899', marginTop: '4px' }}>{coverage.coverage_score}%</div>
              <p style={{ fontSize: '12px', color: '#64748b', marginTop: '6px' }}>Composite score across inventory, flag verification, and auth session linkages.</p>
            </div>
            <div style={{ background: '#1e293b', padding: '16px', borderRadius: '6px' }}>
              <div style={{ fontSize: '12px', color: '#94a3b8' }}>Session & Auth Linkage</div>
              <div style={{ fontSize: '28px', fontWeight: '700', color: '#38bdf8', marginTop: '4px' }}>
                {(coverage.session_cookies || 0) + (coverage.auth_cookies || 0)} Cookies
              </div>
              <p style={{ fontSize: '12px', color: '#64748b', marginTop: '6px' }}>Privilege cookies mapped to authenticated flows or session trackers.</p>
            </div>
          </div>
        </div>
      )}

      {/* Slide-out Cookie Inspector Drawer */}
      {selectedCookie && (
        <div
          style={{
            position: 'fixed',
            top: 0,
            right: 0,
            bottom: 0,
            width: '450px',
            backgroundColor: '#0b1120',
            borderLeft: '1px solid #1e293b',
            boxShadow: '-8px 0 24px rgba(0,0,0,0.6)',
            padding: '24px',
            overflowY: 'auto',
            zIndex: 1000,
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
            <h3 style={{ margin: 0, fontSize: '18px', color: '#f8fafc' }}>Cookie Inspection</h3>
            <button
              onClick={() => setSelectedCookie(null)}
              style={{
                background: 'none',
                border: 'none',
                color: '#94a3b8',
                cursor: 'pointer',
                fontSize: '18px',
              }}
            >
              ✕
            </button>
          </div>

          <div style={{ marginBottom: '20px' }}>
            <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase', fontWeight: '600' }}>Name & Canonical Key</div>
            <div style={{ fontSize: '16px', fontWeight: '700', color: '#38bdf8', marginTop: '4px' }}>{selectedCookie.name}</div>
            <code style={{ fontSize: '11px', color: '#64748b' }}>{selectedCookie.cookie_id}</code>
          </div>

          <div style={{ marginBottom: '20px', background: '#0f172a', padding: '12px', borderRadius: '6px' }}>
            <div style={{ fontSize: '11px', color: '#94a3b8', fontWeight: '600' }}>SECRET PROTECTION (ZERO RAW SECRETS)</div>
            <div style={{ marginTop: '8px', fontSize: '13px' }}>
              <div>Masked Value: <strong style={{ color: '#10b981' }}>{selectedCookie.value_masked || '████████'}</strong></div>
              <div style={{ marginTop: '4px' }}>Value Reference: <code>{selectedCookie.value_reference}</code></div>
              <div style={{ marginTop: '4px' }}>Fingerprint: <code>{selectedCookie.fingerprint}</code></div>
            </div>
          </div>

          <div style={{ marginBottom: '20px' }}>
            <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase', fontWeight: '600' }}>Scope & Attributes</div>
            <div style={{ marginTop: '8px', fontSize: '13px', display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px' }}>
              <div>Domain: <code>{selectedCookie.domain}</code></div>
              <div>Path: <code>{selectedCookie.path}</code></div>
              <div>HostOnly: <strong>{selectedCookie.host_only ? 'True' : 'False'}</strong></div>
              <div>Partitioned: <strong>{selectedCookie.partitioned ? 'True' : 'False'}</strong></div>
              <div>Secure: <strong style={{ color: selectedCookie.secure ? '#10b981' : '#ef4444' }}>{selectedCookie.secure ? 'Yes' : 'No'}</strong></div>
              <div>HttpOnly: <strong style={{ color: selectedCookie.http_only ? '#10b981' : '#ef4444' }}>{selectedCookie.http_only ? 'Yes' : 'No'}</strong></div>
              <div>SameSite: <strong>{selectedCookie.same_site}</strong></div>
              <div>Persistence: <strong>{selectedCookie.persistent ? `Max-Age: ${selectedCookie.max_age}s` : 'Session'}</strong></div>
            </div>
          </div>

          <div style={{ marginBottom: '20px' }}>
            <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase', fontWeight: '600' }}>Associated Sessions & Auth Flows</div>
            <div style={{ marginTop: '8px', fontSize: '12px' }}>
              <div>Sessions: {selectedCookie.session_references?.length > 0 ? selectedCookie.session_references.join(', ') : 'None'}</div>
              <div style={{ marginTop: '4px' }}>Auth Flows: {selectedCookie.auth_flow_ids?.length > 0 ? selectedCookie.auth_flow_ids.join(', ') : 'None'}</div>
              <div style={{ marginTop: '4px' }}>Endpoints: {selectedCookie.observed_endpoints?.length > 0 ? selectedCookie.observed_endpoints.join(', ') : 'None'}</div>
            </div>
          </div>

          <div>
            <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase', fontWeight: '600' }}>Security Observations ({selectedCookie.security_observations?.length || 0})</div>
            <div style={{ marginTop: '8px', display: 'flex', flexDirection: 'column', gap: '6px' }}>
              {selectedCookie.security_observations?.map(obs => (
                <div key={obs} style={{ fontSize: '12px', background: '#1e293b', padding: '6px 10px', borderRadius: '4px', color: '#f59e0b' }}>
                  • {obs}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
