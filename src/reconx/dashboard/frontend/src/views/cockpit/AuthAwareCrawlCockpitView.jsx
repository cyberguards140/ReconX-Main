import React, { useState, useEffect } from 'react';
import {
  Globe,
  Shield,
  Key,
  Lock,
  Unlock,
  AlertTriangle,
  RefreshCw,
  Play,
  FileText,
  Layers,
  ArrowRight,
  ExternalLink,
  Search,
  Filter,
  CheckCircle2,
  XCircle,
  HelpCircle,
  Network
} from 'lucide-react';

export default function AuthAwareCrawlCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('EXPANSION');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedBoundary, setSelectedBoundary] = useState('ALL');
  const [loading, setLoading] = useState(false);
  const [crawling, setCrawling] = useState(false);
  const [report, setReport] = useState(null);
  const [diff, setDiff] = useState(null);
  const [graph, setGraph] = useState(null);

  const targetId = activeProject?.target || 'demo-corp.com';

  useEffect(() => {
    fetchCrawlData();
  }, [targetId]);

  const fetchCrawlData = async () => {
    setLoading(true);
    try {
      const res = await fetch(`/api/v1/crawl-context/${targetId}/report`);
      if (res.ok) {
        const data = await res.json();
        setReport(data);
        setDiff(data.diff);
      } else {
        // High fidelity demo fallback
        const demoData = {
          target_id: targetId,
          crawl_id: `crawl_${targetId}_88219`,
          generated_at: new Date().toISOString(),
          contexts_evaluated: ['ctx_anon', 'ctx_sess_admin_01'],
          total_discoveries: 18,
          anonymous_endpoints_count: 6,
          authenticated_endpoints_count: 15,
          shared_endpoints_count: 3,
          auth_only_endpoints_count: 12,
          boundary_map: {
            target_id: targetId,
            public_endpoints: ['/', '/login', '/register', '/about', '/contact', '/api/public/info'],
            authenticated_endpoints: [
              '/dashboard',
              '/profile',
              '/api/v1/user/settings',
              '/api/v1/export',
              '/admin/users',
              '/admin/audit-logs',
              '/api/v1/billing/invoices',
              '/api/internal/config',
            ],
            mfa_required_endpoints: ['/admin/security/keys', '/api/v1/transfer'],
            unknown_endpoints: ['/legacy/endpoint'],
            evaluated_at: new Date().toISOString(),
          },
          discoveries: [
            {
              discovery_id: 'disc_01',
              endpoint: '/dashboard',
              method: 'GET',
              context_class: 'AUTHENTICATED',
              session_id: 'sess_admin_01',
              status_code: 200,
              response_size: 4210,
              content_fingerprint: 'cfp_99a8b12f45',
              discovery_source: 'HTML_LINK',
              is_authenticated_only: true,
            },
            {
              discovery_id: 'disc_02',
              endpoint: '/api/v1/export',
              method: 'POST',
              context_class: 'AUTHENTICATED',
              session_id: 'sess_admin_01',
              status_code: 200,
              response_size: 1530,
              content_fingerprint: 'cfp_33d7c01a9e',
              discovery_source: 'DYNAMIC_XHR',
              is_authenticated_only: true,
            },
            {
              discovery_id: 'disc_03',
              endpoint: '/admin/security/keys',
              method: 'GET',
              context_class: 'AUTHENTICATED',
              session_id: 'sess_admin_01',
              status_code: 403,
              response_size: 610,
              content_fingerprint: 'cfp_81aa09e512',
              discovery_source: 'JAVASCRIPT',
              is_authenticated_only: true,
            },
            {
              discovery_id: 'disc_04',
              endpoint: '/api/public/info',
              method: 'GET',
              context_class: 'ANONYMOUS',
              status_code: 200,
              response_size: 890,
              content_fingerprint: 'cfp_1109a8bc43',
              discovery_source: 'DYNAMIC_XHR',
              is_authenticated_only: false,
            },
          ],
          comparisons: [
            {
              comparison_id: 'cmp_01',
              endpoint: '/dashboard',
              method: 'GET',
              anonymous_status: 302,
              authenticated_status: 200,
              classification: 'AUTHENTICATED',
              response_difference: 'Login redirect gate: Anonymous 302 -> Authenticated 200',
              is_auth_dependent: true,
            },
            {
              comparison_id: 'cmp_02',
              endpoint: '/api/v1/export',
              method: 'POST',
              anonymous_status: 401,
              authenticated_status: 200,
              classification: 'AUTHENTICATED',
              response_difference: 'Access gate: Anonymous 401 Unauthorized -> Authenticated 200 OK',
              is_auth_dependent: true,
            },
            {
              comparison_id: 'cmp_03',
              endpoint: '/admin/security/keys',
              method: 'GET',
              anonymous_status: 401,
              authenticated_status: 403,
              classification: 'MFA_REQUIRED',
              response_difference: 'MFA Challenge active: MFA required for hardware keys',
              is_auth_dependent: true,
            },
            {
              comparison_id: 'cmp_04',
              endpoint: '/api/public/info',
              method: 'GET',
              anonymous_status: 200,
              authenticated_status: 200,
              classification: 'PUBLIC',
              response_difference: 'Public resource accessible anonymously',
              is_auth_dependent: false,
            },
          ],
          diff: {
            diff_id: 'diff_88192',
            items: [
              {
                diff_type: 'SURFACE_EXPANSION',
                method: 'GET',
                endpoint: '/dashboard',
                description: 'Surface Expansion: Endpoint /dashboard unlocked under authenticated context',
              },
              {
                diff_type: 'SURFACE_EXPANSION',
                method: 'POST',
                endpoint: '/api/v1/export',
                description: 'Surface Expansion: Protected admin export capability unlocked',
              },
              {
                diff_type: 'RESPONSE_DRIFT',
                method: 'GET',
                endpoint: '/api/public/info',
                description: 'Response Drift: User profile context embedded into public response',
              },
            ],
            summary: {
              SURFACE_EXPANSION: 2,
              RESPONSE_DRIFT: 1,
              SURFACE_REDUCTION: 0,
            },
          },
          recon_nodes: [{ id: 'target_01' }, { id: 'ep_dash' }, { id: 'ep_exp' }],
          recon_edges: [{ id: 'edge_01' }, { id: 'edge_02' }],
        };
        setReport(demoData);
        setDiff(demoData.diff);
      }
    } catch (e) {
      console.error('Failed to load crawl data', e);
    } finally {
      setLoading(false);
    }
  };

  const triggerCrawl = async () => {
    setCrawling(true);
    try {
      const res = await fetch(`/api/v1/crawl-context/${targetId}/run`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          seed_urls: [`http://${targetId}/`],
          max_depth: 3,
          max_requests: 100,
        }),
      });
      if (res.ok) {
        const data = await res.json();
        setReport(data);
        setDiff(data.diff);
      }
    } catch (e) {
      console.error('Crawl execution failed', e);
    } finally {
      setCrawling(false);
    }
  };

  const getBadgeStyle = (classification) => {
    switch (classification) {
      case 'AUTHENTICATED':
        return { background: 'rgba(168, 85, 247, 0.15)', color: '#c084fc', border: '1px solid rgba(168, 85, 247, 0.3)' };
      case 'MFA_REQUIRED':
        return { background: 'rgba(234, 179, 8, 0.15)', color: '#facc15', border: '1px solid rgba(234, 179, 8, 0.3)' };
      case 'PUBLIC':
        return { background: 'rgba(34, 197, 94, 0.15)', color: '#4ade80', border: '1px solid rgba(34, 197, 94, 0.3)' };
      default:
        return { background: 'rgba(148, 163, 184, 0.15)', color: '#94a3b8', border: '1px solid rgba(148, 163, 184, 0.3)' };
    }
  };

  const filteredComparisons = (report?.comparisons || []).filter((c) => {
    const matchesSearch = c.endpoint.toLowerCase().includes(searchQuery.toLowerCase()) ||
                          c.method.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesBoundary = selectedBoundary === 'ALL' || c.classification === selectedBoundary;
    return matchesSearch && matchesBoundary;
  });

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', background: '#0b0f19', color: '#e2e8f0', fontFamily: 'Inter, system-ui, sans-serif' }}>
      {/* Header bar */}
      <div style={{ padding: '16px 24px', borderBottom: '1px solid rgba(255, 255, 255, 0.08)', display: 'flex', alignItems: 'center', justifyContent: 'space-between', background: 'rgba(15, 23, 42, 0.7)' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
          <div style={{ width: '40px', height: '40px', borderRadius: '10px', background: 'linear-gradient(135deg, #6366f1, #a855f7)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 4px 12px rgba(99, 102, 241, 0.3)' }}>
            <Globe size={22} color="#fff" />
          </div>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <h1 style={{ margin: 0, fontSize: '18px', fontWeight: '700', letterSpacing: '-0.02em' }}>Authentication-Aware Crawling Cockpit</h1>
              <span style={{ fontSize: '11px', background: 'rgba(99, 102, 241, 0.2)', color: '#818cf8', padding: '2px 8px', borderRadius: '12px', border: '1px solid rgba(99, 102, 241, 0.3)', fontWeight: '600' }}>Phase 134</span>
            </div>
            <p style={{ margin: '2px 0 0', fontSize: '13px', color: '#94a3b8' }}>
              Target: <strong style={{ color: '#cbd5e1' }}>{targetId}</strong> • Context Isolation Invariant Enforced
            </p>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <button
            onClick={fetchCrawlData}
            disabled={loading}
            style={{ display: 'flex', alignItems: 'center', gap: '6px', padding: '8px 14px', borderRadius: '8px', background: 'rgba(255, 255, 255, 0.05)', border: '1px solid rgba(255, 255, 255, 0.1)', color: '#cbd5e1', cursor: 'pointer', fontSize: '13px', fontWeight: '500' }}
          >
            <RefreshCw size={15} className={loading ? 'spin' : ''} />
            Refresh
          </button>
          <button
            onClick={triggerCrawl}
            disabled={crawling}
            style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '8px 18px', borderRadius: '8px', background: 'linear-gradient(135deg, #4f46e5, #7c3aed)', border: 'none', color: '#fff', cursor: 'pointer', fontSize: '13px', fontWeight: '600', boxShadow: '0 4px 12px rgba(79, 70, 229, 0.35)' }}
          >
            <Play size={15} />
            {crawling ? 'Crawling...' : 'Run Context Crawl'}
          </button>
        </div>
      </div>

      {/* KPI Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: '14px', padding: '20px 24px' }}>
        <div style={{ background: 'rgba(30, 41, 59, 0.5)', border: '1px solid rgba(255, 255, 255, 0.06)', borderRadius: '12px', padding: '16px' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', color: '#94a3b8', fontSize: '12px', fontWeight: '500' }}>
            <span>Total Endpoints</span>
            <Globe size={16} color="#60a5fa" />
          </div>
          <div style={{ fontSize: '24px', fontWeight: '700', marginTop: '6px', color: '#f8fafc' }}>
            {report?.total_discoveries || 0}
          </div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Across all contexts</div>
        </div>

        <div style={{ background: 'rgba(30, 41, 59, 0.5)', border: '1px solid rgba(255, 255, 255, 0.06)', borderRadius: '12px', padding: '16px' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', color: '#94a3b8', fontSize: '12px', fontWeight: '500' }}>
            <span>Public Surface</span>
            <Unlock size={16} color="#4ade80" />
          </div>
          <div style={{ fontSize: '24px', fontWeight: '700', marginTop: '6px', color: '#4ade80' }}>
            {report?.boundary_map?.public_endpoints?.length || 0}
          </div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Anonymous reachable</div>
        </div>

        <div style={{ background: 'rgba(168, 85, 247, 0.08)', border: '1px solid rgba(168, 85, 247, 0.25)', borderRadius: '12px', padding: '16px' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', color: '#c084fc', fontSize: '12px', fontWeight: '600' }}>
            <span>Expanded Surface</span>
            <Lock size={16} color="#c084fc" />
          </div>
          <div style={{ fontSize: '24px', fontWeight: '700', marginTop: '6px', color: '#c084fc' }}>
            {report?.auth_only_endpoints_count || report?.boundary_map?.authenticated_endpoints?.length || 0}
          </div>
          <div style={{ fontSize: '11px', color: '#a855f7', marginTop: '4px' }}>Authenticated-only surface</div>
        </div>

        <div style={{ background: 'rgba(234, 179, 8, 0.08)', border: '1px solid rgba(234, 179, 8, 0.25)', borderRadius: '12px', padding: '16px' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', color: '#facc15', fontSize: '12px', fontWeight: '600' }}>
            <span>MFA Protected</span>
            <Shield size={16} color="#facc15" />
          </div>
          <div style={{ fontSize: '24px', fontWeight: '700', marginTop: '6px', color: '#facc15' }}>
            {report?.boundary_map?.mfa_required_endpoints?.length || 0}
          </div>
          <div style={{ fontSize: '11px', color: '#ca8a04', marginTop: '4px' }}>Secondary factor gates</div>
        </div>

        <div style={{ background: 'rgba(30, 41, 59, 0.5)', border: '1px solid rgba(255, 255, 255, 0.06)', borderRadius: '12px', padding: '16px' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', color: '#94a3b8', fontSize: '12px', fontWeight: '500' }}>
            <span>ReconGraph Projection</span>
            <Network size={16} color="#818cf8" />
          </div>
          <div style={{ fontSize: '24px', fontWeight: '700', marginTop: '6px', color: '#818cf8' }}>
            {report?.recon_nodes?.length || 0} <span style={{ fontSize: '14px', color: '#64748b' }}>nodes</span>
          </div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>{report?.recon_edges?.length || 0} directed relations</div>
        </div>
      </div>

      {/* Tabs navigation */}
      <div style={{ display: 'flex', gap: '8px', padding: '0 24px', borderBottom: '1px solid rgba(255, 255, 255, 0.08)' }}>
        {[
          { id: 'EXPANSION', label: 'Surface Expansion & Boundaries' },
          { id: 'DIFF', label: 'Differential Drift Engine' },
          { id: 'RECON_GRAPH', label: 'ReconGraph Topology' },
          { id: 'REPORT', label: 'Markdown Audit Report' },
        ].map((t) => (
          <button
            key={t.id}
            onClick={() => setActiveTab(t.id)}
            style={{
              padding: '10px 16px',
              background: 'transparent',
              border: 'none',
              borderBottom: activeTab === t.id ? '2px solid #818cf8' : '2px solid transparent',
              color: activeTab === t.id ? '#f8fafc' : '#94a3b8',
              fontSize: '13px',
              fontWeight: activeTab === t.id ? '600' : '500',
              cursor: 'pointer',
            }}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* Tab Contents */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '20px 24px' }}>
        {activeTab === 'EXPANSION' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            {/* Filter controls */}
            <div style={{ display: 'flex', gap: '12px', alignItems: 'center', justifyContent: 'space-between' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', background: 'rgba(30, 41, 59, 0.6)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '8px', padding: '6px 12px', width: '320px' }}>
                <Search size={16} color="#64748b" />
                <input
                  type="text"
                  placeholder="Filter endpoints or methods..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  style={{ background: 'transparent', border: 'none', color: '#fff', fontSize: '13px', outline: 'none', width: '100%' }}
                />
              </div>

              <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                <Filter size={15} color="#94a3b8" />
                {['ALL', 'AUTHENTICATED', 'PUBLIC', 'MFA_REQUIRED'].map((cat) => (
                  <button
                    key={cat}
                    onClick={() => setSelectedBoundary(cat)}
                    style={{
                      padding: '4px 10px',
                      borderRadius: '6px',
                      fontSize: '12px',
                      fontWeight: '500',
                      cursor: 'pointer',
                      border: selectedBoundary === cat ? '1px solid #818cf8' : '1px solid rgba(255, 255, 255, 0.08)',
                      background: selectedBoundary === cat ? 'rgba(99, 102, 241, 0.2)' : 'rgba(255, 255, 255, 0.03)',
                      color: selectedBoundary === cat ? '#c7d2fe' : '#94a3b8',
                    }}
                  >
                    {cat}
                  </button>
                ))}
              </div>
            </div>

            {/* Boundaries & Comparisons Table */}
            <div style={{ background: 'rgba(15, 23, 42, 0.5)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '12px', overflow: 'hidden' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
                <thead>
                  <tr style={{ background: 'rgba(255, 255, 255, 0.02)', borderBottom: '1px solid rgba(255, 255, 255, 0.08)', color: '#94a3b8' }}>
                    <th style={{ padding: '12px 16px', fontWeight: '600' }}>Method</th>
                    <th style={{ padding: '12px 16px', fontWeight: '600' }}>Endpoint</th>
                    <th style={{ padding: '12px 16px', fontWeight: '600' }}>Classification</th>
                    <th style={{ padding: '12px 16px', fontWeight: '600', textAlign: 'center' }}>Anon Status</th>
                    <th style={{ padding: '12px 16px', fontWeight: '600', textAlign: 'center' }}>Auth Status</th>
                    <th style={{ padding: '12px 16px', fontWeight: '600' }}>Response Drift / Gate Observation</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredComparisons.length === 0 ? (
                    <tr>
                      <td colSpan="6" style={{ padding: '32px', textAlign: 'center', color: '#64748b' }}>
                        No endpoints match the selected filter.
                      </td>
                    </tr>
                  ) : (
                    filteredComparisons.map((c, idx) => (
                      <tr key={idx} style={{ borderBottom: '1px solid rgba(255, 255, 255, 0.04)' }}>
                        <td style={{ padding: '12px 16px' }}>
                          <span style={{ fontWeight: '700', color: c.method === 'GET' ? '#38bdf8' : c.method === 'POST' ? '#34d399' : '#fb923c' }}>
                            {c.method}
                          </span>
                        </td>
                        <td style={{ padding: '12px 16px', fontFamily: 'monospace', color: '#f1f5f9', fontWeight: '500' }}>
                          {c.endpoint}
                        </td>
                        <td style={{ padding: '12px 16px' }}>
                          <span style={{ display: 'inline-block', padding: '2px 8px', borderRadius: '6px', fontSize: '11px', fontWeight: '600', ...getBadgeStyle(c.classification) }}>
                            {c.classification}
                          </span>
                        </td>
                        <td style={{ padding: '12px 16px', textAlign: 'center', fontFamily: 'monospace', color: c.anonymous_status === 200 ? '#4ade80' : c.anonymous_status ? '#f87171' : '#64748b' }}>
                          {c.anonymous_status || '—'}
                        </td>
                        <td style={{ padding: '12px 16px', textAlign: 'center', fontFamily: 'monospace', color: c.authenticated_status === 200 ? '#4ade80' : c.authenticated_status ? '#fbbf24' : '#64748b' }}>
                          {c.authenticated_status || '—'}
                        </td>
                        <td style={{ padding: '12px 16px', color: '#94a3b8', fontSize: '12px' }}>
                          {c.response_difference || 'Identical behavior'}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {activeTab === 'DIFF' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <div style={{ background: 'rgba(30, 41, 59, 0.4)', borderRadius: '12px', border: '1px solid rgba(255, 255, 255, 0.08)', padding: '18px' }}>
              <h3 style={{ margin: '0 0 12px', fontSize: '15px', color: '#f1f5f9' }}>Differential Attack Surface Summary</h3>
              <div style={{ display: 'flex', gap: '20px' }}>
                <div style={{ padding: '12px 16px', borderRadius: '8px', background: 'rgba(168, 85, 247, 0.1)', border: '1px solid rgba(168, 85, 247, 0.2)' }}>
                  <div style={{ fontSize: '11px', color: '#c084fc', textTransform: 'uppercase', fontWeight: '600' }}>Surface Expansion</div>
                  <div style={{ fontSize: '20px', fontWeight: '700', color: '#e9d5ff', marginTop: '4px' }}>
                    {diff?.summary?.SURFACE_EXPANSION || 0}
                  </div>
                </div>
                <div style={{ padding: '12px 16px', borderRadius: '8px', background: 'rgba(56, 189, 248, 0.1)', border: '1px solid rgba(56, 189, 248, 0.2)' }}>
                  <div style={{ fontSize: '11px', color: '#38bdf8', textTransform: 'uppercase', fontWeight: '600' }}>Response Drift</div>
                  <div style={{ fontSize: '20px', fontWeight: '700', color: '#bae6fd', marginTop: '4px' }}>
                    {diff?.summary?.RESPONSE_DRIFT || 0}
                  </div>
                </div>
                <div style={{ padding: '12px 16px', borderRadius: '8px', background: 'rgba(148, 163, 184, 0.1)', border: '1px solid rgba(148, 163, 184, 0.2)' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase', fontWeight: '600' }}>Surface Reduction</div>
                  <div style={{ fontSize: '20px', fontWeight: '700', color: '#e2e8f0', marginTop: '4px' }}>
                    {diff?.summary?.SURFACE_REDUCTION || 0}
                  </div>
                </div>
              </div>
            </div>

            <div style={{ background: 'rgba(15, 23, 42, 0.5)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '12px', overflow: 'hidden' }}>
              <div style={{ padding: '14px 18px', borderBottom: '1px solid rgba(255, 255, 255, 0.08)', fontWeight: '600', fontSize: '14px', color: '#f8fafc' }}>
                Detected Drift Items
              </div>
              <div style={{ display: 'flex', flexDirection: 'column' }}>
                {(diff?.items || []).map((item, i) => (
                  <div key={i} style={{ padding: '14px 18px', borderBottom: '1px solid rgba(255, 255, 255, 0.04)', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                      <span style={{ fontSize: '11px', fontWeight: '700', padding: '2px 8px', borderRadius: '4px', background: item.diff_type === 'SURFACE_EXPANSION' ? 'rgba(168, 85, 247, 0.2)' : 'rgba(56, 189, 248, 0.2)', color: item.diff_type === 'SURFACE_EXPANSION' ? '#c084fc' : '#38bdf8' }}>
                        {item.diff_type}
                      </span>
                      <span style={{ fontFamily: 'monospace', fontWeight: '600', color: '#e2e8f0' }}>{item.method} {item.endpoint}</span>
                    </div>
                    <div style={{ fontSize: '12px', color: '#94a3b8' }}>
                      {item.description}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {activeTab === 'RECON_GRAPH' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <div style={{ background: 'rgba(30, 41, 59, 0.4)', borderRadius: '12px', border: '1px solid rgba(255, 255, 255, 0.08)', padding: '18px' }}>
              <h3 style={{ margin: '0 0 8px', fontSize: '15px', color: '#f1f5f9' }}>Phase 108 ReconGraph Projection</h3>
              <p style={{ margin: '0 0 16px', fontSize: '13px', color: '#94a3b8' }}>
                Contextual crawl results are automatically projected into persistent ReconGraph nodes and directed relationships.
              </p>
              <div style={{ display: 'flex', gap: '20px' }}>
                <div style={{ padding: '10px 16px', borderRadius: '8px', background: 'rgba(99, 102, 241, 0.1)', border: '1px solid rgba(99, 102, 241, 0.2)' }}>
                  <div style={{ fontSize: '11px', color: '#818cf8', fontWeight: '600' }}>PROJECTED NODES</div>
                  <div style={{ fontSize: '20px', fontWeight: '700', color: '#c7d2fe', marginTop: '4px' }}>
                    {report?.recon_nodes?.length || 0}
                  </div>
                </div>
                <div style={{ padding: '10px 16px', borderRadius: '8px', background: 'rgba(168, 85, 247, 0.1)', border: '1px solid rgba(168, 85, 247, 0.2)' }}>
                  <div style={{ fontSize: '11px', color: '#c084fc', fontWeight: '600' }}>DIRECTED EDGES</div>
                  <div style={{ fontSize: '20px', fontWeight: '700', color: '#e9d5ff', marginTop: '4px' }}>
                    {report?.recon_edges?.length || 0}
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {activeTab === 'REPORT' && (
          <div style={{ background: 'rgba(15, 23, 42, 0.5)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '12px', padding: '24px' }}>
            <h2 style={{ margin: '0 0 16px', fontSize: '18px', color: '#f8fafc' }}>Authentication-Aware Crawl Audit</h2>
            <div style={{ background: '#090d16', border: '1px solid rgba(255, 255, 255, 0.06)', borderRadius: '8px', padding: '16px', fontFamily: 'monospace', fontSize: '12px', lineHeight: '1.6', color: '#cbd5e1', whiteSpace: 'pre-wrap' }}>
{`# Authentication-Aware Crawl Report: ${targetId}
Crawl ID: ${report?.crawl_id || 'N/A'}
Generated: ${report?.generated_at || 'N/A'}
Contexts Evaluated: ${(report?.contexts_evaluated || []).join(', ')}

Total Discoveries: ${report?.total_discoveries || 0}
Anonymous Visible Endpoints: ${report?.anonymous_endpoints_count || 0}
Authenticated Visible Endpoints: ${report?.authenticated_endpoints_count || 0}
Authenticated-Only (Expanded Surface): ${report?.auth_only_endpoints_count || 0}

Access Boundaries:
- Public: ${report?.boundary_map?.public_endpoints?.length || 0}
- Authenticated: ${report?.boundary_map?.authenticated_endpoints?.length || 0}
- MFA Required: ${report?.boundary_map?.mfa_required_endpoints?.length || 0}
- Unknown: ${report?.boundary_map?.unknown_endpoints?.length || 0}

Projected ReconGraph Nodes: ${report?.recon_nodes?.length || 0}
Projected ReconGraph Edges: ${report?.recon_edges?.length || 0}
`}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
