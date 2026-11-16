import React, { useState, useEffect } from 'react';
import {
  Activity,
  AlertCircle,
  AlertTriangle,
  ArrowRight,
  ChevronDown,
  ChevronRight,
  Code2,
  Cpu,
  Database,
  ExternalLink,
  FileCode,
  FileText,
  Filter,
  Globe,
  Key,
  Layers,
  Lock,
  Network,
  RefreshCw,
  Search,
  Server,
  Share2,
  Shield,
  ShieldAlert,
  Terminal,
  Unlock,
  Wrench,
  Zap,
} from 'lucide-react';
import { apiFetch } from '../../api/client';

export default function UnifiedAttackSurfaceView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('OVERVIEW');
  const [loading, setLoading] = useState(true);
  const [surfaceData, setSurfaceData] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedEntity, setSelectedEntity] = useState(null);
  const [expandedNodes, setExpandedNodes] = useState({ root: true });

  const targetId = activeProject?.target || activeProject?.id || 'target.local';

  useEffect(() => {
    let isMounted = true;
    async function loadData() {
      setLoading(true);
      try {
        const res = await apiFetch(`/api/v1/surface/${targetId}`);
        if (res.ok && isMounted) {
          const data = await res.json();
          setSurfaceData(data);
        }
      } catch (err) {
        console.error('Failed to load unified attack surface', err);
      } finally {
        if (isMounted) setLoading(false);
      }
    }
    loadData();
    return () => {
      isMounted = false;
    };
  }, [targetId]);

  const toggleNode = (nodeId) => {
    setExpandedNodes((prev) => ({ ...prev, [nodeId]: !prev[nodeId] }));
  };

  const coverage = surfaceData?.coverage || {
    total_routes: 0,
    total_apis: 0,
    total_graphql_ops: 0,
    total_websockets: 0,
    total_forms: 0,
    total_parameters: 0,
    total_technologies: 0,
    total_auth_contexts: 0,
    coverage_score: 0.0,
  };

  const applications = surfaceData?.applications || [];
  const assets = surfaceData?.assets || [];
  const endpoints = surfaceData?.endpoints || [];
  const conflicts = surfaceData?.conflicts || [];
  const forms = surfaceData?.forms || [];
  const graphqlOps = surfaceData?.graphql_operations || [];
  const websockets = surfaceData?.websockets || [];
  const signals = surfaceData?.investigation_signals || [];

  // Filtered endpoints based on search
  const filteredEndpoints = endpoints.filter((ep) => {
    if (!searchQuery) return true;
    const q = searchQuery.toLowerCase();
    return (
      ep.canonical_uri?.toLowerCase().includes(q) ||
      ep.normalized_path?.toLowerCase().includes(q) ||
      ep.endpoint_type?.toLowerCase().includes(q) ||
      ep.technologies?.some((t) => t.toLowerCase().includes(q))
    );
  });

  const routes = filteredEndpoints.filter((e) => e.endpoint_type === 'WEB_PAGE');
  const apis = filteredEndpoints.filter((e) => e.endpoint_type === 'REST_API');

  const tabs = [
    { id: 'OVERVIEW', label: 'Overview' },
    { id: 'GRAPH', label: 'Graph' },
    { id: 'ROUTES', label: `Routes (${routes.length})` },
    { id: 'APIs', label: `APIs (${apis.length})` },
    { id: 'JAVASCRIPT', label: 'JavaScript' },
    { id: 'FORMS', label: `Forms (${forms.length})` },
    { id: 'PARAMETERS', label: `Parameters (${coverage.total_parameters})` },
    { id: 'AUTH', label: `Auth (${coverage.authenticated_endpoints || 0})` },
    { id: 'TECHNOLOGIES', label: 'Technologies' },
    { id: 'INFRASTRUCTURE', label: `Infra (${assets.length})` },
    { id: 'CHANGES', label: 'Changes' },
    { id: 'EVIDENCE', label: 'Evidence' },
    { id: 'CONFLICTS', label: `Conflicts (${conflicts.length})`, alert: conflicts.length > 0 },
  ];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', width: '100%', background: '#0a0d14', color: '#f1f5f9', overflow: 'hidden' }}>
      {/* Top Banner */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '12px 20px', borderBottom: '1px solid rgba(255,255,255,0.08)', background: '#0f1422' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <Network size={20} color="#38bdf8" />
          <div>
            <div style={{ fontSize: '16px', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span>Unified Attack Surface</span>
              <span style={{ fontSize: '11px', background: 'rgba(56,189,248,0.15)', color: '#38bdf8', padding: '2px 8px', borderRadius: '4px', border: '1px solid rgba(56,189,248,0.3)' }}>
                Gen-3 Model
              </span>
            </div>
            <div style={{ fontSize: '12px', color: '#94a3b8' }}>
              Target: <span style={{ color: '#e2e8f0', fontWeight: 500 }}>{targetId}</span> | Connected Application Graph
            </div>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <div style={{ position: 'relative', width: '260px' }}>
            <Search size={14} style={{ position: 'absolute', left: '10px', top: '9px', color: '#64748b' }} />
            <input
              type="text"
              placeholder="Search routes, APIs, tech..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              style={{
                width: '100%',
                padding: '6px 10px 6px 32px',
                background: '#1e293b',
                border: '1px solid rgba(255,255,255,0.1)',
                borderRadius: '6px',
                color: '#f8fafc',
                fontSize: '13px',
              }}
            />
          </div>
          <button
            onClick={() => window.location.reload()}
            style={{ display: 'flex', alignItems: 'center', gap: '6px', padding: '6px 12px', background: '#1e293b', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '6px', color: '#94a3b8', fontSize: '13px', cursor: 'pointer' }}
          >
            <RefreshCw size={14} />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      {/* Metric Scorecard Bar */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(6, 1fr)', gap: '10px', padding: '12px 20px', background: '#0b101d', borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
        <div style={{ padding: '8px 12px', background: '#131b2e', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', display: 'flex', alignItems: 'center', gap: '6px' }}><Globe size={13} color="#38bdf8" /> Web Routes</div>
          <div style={{ fontSize: '18px', fontWeight: 700, color: '#f8fafc', marginTop: '4px' }}>{coverage.total_routes}</div>
        </div>
        <div style={{ padding: '8px 12px', background: '#131b2e', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', display: 'flex', alignItems: 'center', gap: '6px' }}><Code2 size={13} color="#34d399" /> APIs & GraphQL</div>
          <div style={{ fontSize: '18px', fontWeight: 700, color: '#f8fafc', marginTop: '4px' }}>{coverage.total_apis + coverage.total_graphql_ops}</div>
        </div>
        <div style={{ padding: '8px 12px', background: '#131b2e', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', display: 'flex', alignItems: 'center', gap: '6px' }}><Zap size={13} color="#eab308" /> Parameters</div>
          <div style={{ fontSize: '18px', fontWeight: 700, color: '#f8fafc', marginTop: '4px' }}>{coverage.total_parameters}</div>
        </div>
        <div style={{ padding: '8px 12px', background: '#131b2e', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', display: 'flex', alignItems: 'center', gap: '6px' }}><Lock size={13} color="#f43f5e" /> Protected Auth</div>
          <div style={{ fontSize: '18px', fontWeight: 700, color: '#f8fafc', marginTop: '4px' }}>{coverage.authenticated_endpoints || 0}</div>
        </div>
        <div style={{ padding: '8px 12px', background: '#131b2e', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', display: 'flex', alignItems: 'center', gap: '6px' }}><Cpu size={13} color="#a855f7" /> Technologies</div>
          <div style={{ fontSize: '18px', fontWeight: 700, color: '#f8fafc', marginTop: '4px' }}>{coverage.total_technologies}</div>
        </div>
        <div style={{ padding: '8px 12px', background: '#131b2e', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', display: 'flex', alignItems: 'center', gap: '6px' }}><AlertTriangle size={13} color="#f59e0b" /> Drift & Conflicts</div>
          <div style={{ fontSize: '18px', fontWeight: 700, color: conflicts.length > 0 ? '#f59e0b' : '#34d399', marginTop: '4px' }}>{conflicts.length}</div>
        </div>
      </div>

      {/* Tabs Navigation */}
      <div style={{ display: 'flex', gap: '2px', padding: '0 20px', background: '#0d1322', borderBottom: '1px solid rgba(255,255,255,0.08)', overflowX: 'auto' }}>
        {tabs.map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            style={{
              padding: '10px 14px',
              fontSize: '12px',
              fontWeight: 500,
              background: 'transparent',
              border: 'none',
              borderBottom: activeTab === tab.id ? '2px solid #38bdf8' : '2px solid transparent',
              color: activeTab === tab.id ? '#38bdf8' : (tab.alert ? '#f59e0b' : '#94a3b8'),
              cursor: 'pointer',
              whiteSpace: 'nowrap',
            }}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Main Content Area */}
      <div style={{ flex: 1, display: 'flex', overflow: 'hidden', position: 'relative' }}>
        <div style={{ flex: 1, overflowY: 'auto', padding: '20px' }}>
          {/* TAB: OVERVIEW */}
          {activeTab === 'OVERVIEW' && (
            <div>
              <h3 style={{ fontSize: '16px', fontWeight: 600, marginBottom: '14px' }}>Application Inventory & Hierarchy</h3>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '16px' }}>
                {applications.map((app) => (
                  <div key={app.application_id} style={{ background: '#111827', border: '1px solid rgba(255,255,255,0.08)', borderRadius: '8px', padding: '16px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                      <div style={{ fontSize: '15px', fontWeight: 600, color: '#38bdf8' }}>{app.name}</div>
                      <span style={{ fontSize: '11px', background: '#1e293b', color: '#94a3b8', padding: '2px 8px', borderRadius: '4px' }}>
                        {app.primary_domain}
                      </span>
                    </div>
                    <div style={{ marginTop: '10px', fontSize: '12px', color: '#94a3b8' }}>
                      Spanning Hosts: {app.hosts?.join(', ')}
                    </div>
                    <div style={{ display: 'flex', gap: '12px', marginTop: '14px', fontSize: '12px', borderTop: '1px solid rgba(255,255,255,0.06)', paddingTop: '10px' }}>
                      <div><span style={{ color: '#38bdf8', fontWeight: 600 }}>{app.routes_count}</span> Routes</div>
                      <div><span style={{ color: '#34d399', fontWeight: 600 }}>{app.apis_count}</span> APIs</div>
                      <div><span style={{ color: '#eab308', fontWeight: 600 }}>{app.graphql_count}</span> GraphQL</div>
                      <div><span style={{ color: '#a855f7', fontWeight: 600 }}>{app.websockets_count}</span> WebSockets</div>
                    </div>
                  </div>
                ))}
              </div>

              {signals.length > 0 && (
                <div style={{ marginTop: '24px' }}>
                  <h4 style={{ fontSize: '14px', fontWeight: 600, marginBottom: '10px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <Zap size={16} color="#eab308" /> Investigation Priority Signals
                  </h4>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                    {signals.map((sig, idx) => (
                      <div key={idx} style={{ padding: '10px 14px', background: '#141c2e', borderLeft: '3px solid #eab308', borderRadius: '4px', fontSize: '13px' }}>
                        <div style={{ fontWeight: 600, color: '#f8fafc' }}>{sig.title}</div>
                        <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '2px' }}>{sig.description}</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* TAB: GRAPH */}
          {activeTab === 'GRAPH' && (
            <div>
              <h3 style={{ fontSize: '16px', fontWeight: 600, marginBottom: '14px' }}>Progressive Graph Hierarchy</h3>
              <div style={{ background: '#111827', border: '1px solid rgba(255,255,255,0.08)', borderRadius: '8px', padding: '16px' }}>
                {applications.map((app, aIdx) => (
                  <div key={app.application_id} style={{ marginBottom: '12px' }}>
                    <div
                      onClick={() => toggleNode(app.application_id)}
                      style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer', padding: '6px 8px', background: '#1a2333', borderRadius: '6px' }}
                    >
                      {expandedNodes[app.application_id] ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                      <Globe size={15} color="#38bdf8" />
                      <span style={{ fontWeight: 600 }}>{app.name}</span>
                      <span style={{ fontSize: '11px', color: '#94a3b8' }}>({app.hosts?.length} hosts)</span>
                    </div>

                    {expandedNodes[app.application_id] && (
                      <div style={{ paddingLeft: '24px', marginTop: '6px' }}>
                        {endpoints
                          .filter((e) => app.hosts?.includes(e.hostname))
                          .slice(0, 20)
                          .map((ep) => (
                            <div
                              key={ep.endpoint_id}
                              onClick={() => setSelectedEntity(ep)}
                              style={{
                                display: 'flex',
                                alignItems: 'center',
                                gap: '8px',
                                padding: '6px 8px',
                                fontSize: '12px',
                                cursor: 'pointer',
                                borderBottom: '1px solid rgba(255,255,255,0.04)',
                                background: selectedEntity?.endpoint_id === ep.endpoint_id ? 'rgba(56,189,248,0.15)' : 'transparent',
                              }}
                            >
                              <span style={{ fontWeight: 700, color: ep.method === 'POST' ? '#34d399' : '#38bdf8' }}>{ep.method}</span>
                              <span style={{ color: '#e2e8f0' }}>{ep.normalized_path}</span>
                              {ep.is_authenticated ? <Lock size={12} color="#f43f5e" /> : <Unlock size={12} color="#34d399" />}
                              <span style={{ fontSize: '10px', background: '#1e293b', padding: '1px 6px', borderRadius: '3px', color: '#94a3b8' }}>
                                {ep.endpoint_type}
                              </span>
                            </div>
                          ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* TAB: ROUTES & APIs */}
          {(activeTab === 'ROUTES' || activeTab === 'APIs') && (
            <div>
              <h3 style={{ fontSize: '16px', fontWeight: 600, marginBottom: '14px' }}>
                {activeTab === 'ROUTES' ? 'Web Routes' : 'API Operations'} ({activeTab === 'ROUTES' ? routes.length : apis.length})
              </h3>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {(activeTab === 'ROUTES' ? routes : apis).map((ep) => (
                  <div
                    key={ep.endpoint_id}
                    onClick={() => setSelectedEntity(ep)}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      padding: '10px 14px',
                      background: '#111827',
                      border: '1px solid rgba(255,255,255,0.06)',
                      borderRadius: '6px',
                      cursor: 'pointer',
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                      <span style={{ fontWeight: 700, fontSize: '12px', padding: '2px 8px', borderRadius: '4px', background: ep.method === 'POST' ? 'rgba(52,211,153,0.15)' : 'rgba(56,189,248,0.15)', color: ep.method === 'POST' ? '#34d399' : '#38bdf8' }}>
                        {ep.method}
                      </span>
                      <span style={{ fontSize: '13px', fontWeight: 500, color: '#f8fafc' }}>{ep.normalized_path}</span>
                      <span style={{ fontSize: '11px', color: '#64748b' }}>({ep.hostname})</span>
                    </div>

                    <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                      {ep.supporting_routes?.length > 0 && (
                        <span style={{ fontSize: '11px', color: '#38bdf8' }}>Used in {ep.supporting_routes.length} routes</span>
                      )}
                      {ep.is_authenticated ? (
                        <span style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '11px', color: '#f43f5e' }}><Lock size={12} /> AUTH</span>
                      ) : (
                        <span style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '11px', color: '#34d399' }}><Unlock size={12} /> PUBLIC</span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* TAB: CONFLICTS */}
          {activeTab === 'CONFLICTS' && (
            <div>
              <h3 style={{ fontSize: '16px', fontWeight: 600, marginBottom: '14px', color: '#f59e0b' }}>Correlation Conflicts & Drift</h3>
              {conflicts.length === 0 ? (
                <div style={{ padding: '20px', background: '#111827', borderRadius: '8px', color: '#34d399' }}>
                  ✓ No correlation conflicts or specification drift detected across sources.
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                  {conflicts.map((c) => (
                    <div key={c.conflict_id} style={{ padding: '14px', background: '#181e2e', borderLeft: '4px solid #f59e0b', borderRadius: '6px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                        <span style={{ fontWeight: 700, color: '#f59e0b', fontSize: '13px' }}>{c.conflict_type}</span>
                        <span style={{ fontSize: '11px', color: '#94a3b8' }}>Sources: {c.conflicting_sources?.join(', ')}</span>
                      </div>
                      <div style={{ fontSize: '13px', color: '#e2e8f0', marginTop: '6px' }}>{c.description}</div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* TAB: PARAMETERS */}
          {activeTab === 'PARAMETERS' && (
            <div>
              <h3 style={{ fontSize: '16px', fontWeight: 600, marginBottom: '14px' }}>Unified Parameters</h3>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                {endpoints.flatMap((e) => e.parameters.map((p) => ({ ...p, parentUri: e.canonical_uri }))).slice(0, 50).map((p, idx) => (
                  <div key={idx} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '8px 12px', background: '#111827', borderRadius: '6px', fontSize: '12px' }}>
                    <div>
                      <span style={{ fontWeight: 600, color: '#38bdf8' }}>{p.name}</span>
                      <span style={{ marginLeft: '8px', color: '#64748b' }}>in {p.parentUri}</span>
                    </div>
                    <div style={{ display: 'flex', gap: '8px' }}>
                      <span style={{ background: '#1e293b', padding: '2px 6px', borderRadius: '4px', color: '#eab308' }}>{p.location}</span>
                      <span style={{ background: '#1e293b', padding: '2px 6px', borderRadius: '4px', color: '#94a3b8' }}>{p.datatype}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* FALLBACK FOR OTHER TABS */}
          {!['OVERVIEW', 'GRAPH', 'ROUTES', 'APIs', 'CONFLICTS', 'PARAMETERS'].includes(activeTab) && (
            <div style={{ padding: '20px', background: '#111827', borderRadius: '8px', color: '#94a3b8' }}>
              Showing {activeTab} intelligence for {targetId}. (Detailed records available in inspector drawer).
            </div>
          )}
        </div>

        {/* Entity Inspector Drawer */}
        {selectedEntity && (
          <div style={{ width: '380px', borderLeft: '1px solid rgba(255,255,255,0.08)', background: '#0e1424', padding: '16px', overflowY: 'auto' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: '1px solid rgba(255,255,255,0.08)', paddingBottom: '10px' }}>
              <span style={{ fontWeight: 600, fontSize: '14px' }}>Entity Inspector</span>
              <button onClick={() => setSelectedEntity(null)} style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer' }}>✕</button>
            </div>

            <div style={{ marginTop: '14px' }}>
              <div style={{ fontSize: '11px', color: '#94a3b8' }}>CANONICAL URI</div>
              <div style={{ fontSize: '13px', fontWeight: 600, color: '#38bdf8', marginTop: '2px' }}>{selectedEntity.canonical_uri}</div>

              <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '12px' }}>ENDPOINT TYPE</div>
              <div style={{ fontSize: '12px', marginTop: '2px' }}>{selectedEntity.endpoint_type}</div>

              <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '12px' }}>AUTHENTICATION CONTEXT</div>
              <div style={{ fontSize: '12px', color: selectedEntity.is_authenticated ? '#f43f5e' : '#34d399', marginTop: '2px' }}>
                {selectedEntity.is_authenticated ? 'AUTHENTICATED' : 'ANONYMOUS / PUBLIC'}
              </div>

              <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '12px' }}>DISCOVERY SOURCES</div>
              <div style={{ fontSize: '12px', color: '#cbd5e1', marginTop: '2px' }}>
                {selectedEntity.sources?.join(', ')}
              </div>

              {selectedEntity.supporting_routes?.length > 0 && (
                <div style={{ marginTop: '12px' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>SUPPORTING ROUTES</div>
                  <div style={{ fontSize: '12px', color: '#38bdf8', marginTop: '2px' }}>
                    {selectedEntity.supporting_routes.join(', ')}
                  </div>
                </div>
              )}

              {selectedEntity.parameters?.length > 0 && (
                <div style={{ marginTop: '12px' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>PARAMETERS ({selectedEntity.parameters.length})</div>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', marginTop: '4px' }}>
                    {selectedEntity.parameters.map((p, pIdx) => (
                      <div key={pIdx} style={{ fontSize: '11px', background: '#161f36', padding: '4px 8px', borderRadius: '4px' }}>
                        <span style={{ fontWeight: 600, color: '#e2e8f0' }}>{p.name}</span> ({p.location})
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
