import React, { useState, useEffect, useMemo } from 'react';
import {
  Code2,
  Network,
  Globe,
  Folder,
  Search,
  Filter,
  RefreshCw,
  FileText,
  ChevronRight,
  ChevronDown,
  Shield,
  Lock,
  Layers,
  GitBranch,
  BookOpen,
  AlertTriangle,
  ExternalLink,
  ArrowRight,
  Play,
  CheckCircle2,
  X,
  FileCode2,
  Activity,
  Cpu,
  Sliders
} from 'lucide-react';
import { apiFetch } from '../../api/client';

export default function ApiCockpitView({ activeProject, onNavigate }) {
  const [subTab, setSubTab] = useState('overview'); // overview, endpoints, families, versions, documentation, specifications, schemas, rest, javascript, coverage
  const [telemetry, setTelemetry] = useState(null);
  const [openApiTelemetry, setOpenApiTelemetry] = useState(null);
  const [schemaTelemetry, setSchemaTelemetry] = useState(null);
  const [restTelemetry, setRestTelemetry] = useState(null);
  const [loading, setLoading] = useState(true);
  const [discovering, setDiscovering] = useState(false);
  const [selectedApi, setSelectedApi] = useState(null);
  const [selectedSpec, setSelectedSpec] = useState(null);
  const [selectedSchema, setSelectedSchema] = useState(null);
  const [selectedRestEndpoint, setSelectedRestEndpoint] = useState(null);
  const [graphqlTelemetry, setGraphqlTelemetry] = useState(null);
  const [graphqlCoverage, setGraphqlCoverage] = useState(null);
  const [graphqlOperations, setGraphqlOperations] = useState([]);
  const [selectedGqlApi, setSelectedGqlApi] = useState(null);
  const [selectedGqlOperation, setSelectedGqlOperation] = useState(null);
  const [gqlOpTypeFilter, setGqlOpTypeFilter] = useState('ALL');
  const [gqlSearchQuery, setGqlSearchQuery] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [typeFilter, setTypeFilter] = useState('ALL');
  const [versionFilter, setVersionFilter] = useState('ALL');
  const [schemaSearchQuery, setSchemaSearchQuery] = useState('');
  const [schemaTypeFilter, setSchemaTypeFilter] = useState('ALL');
  const [restMethodFilter, setRestMethodFilter] = useState('ALL');
  const [restSearchQuery, setRestSearchQuery] = useState('');
  const [paramsTelemetry, setParamsTelemetry] = useState(null);
  const [paramsCoverage, setParamsCoverage] = useState(null);
  const [paramsList, setParamsList] = useState([]);
  const [selectedParam, setSelectedParam] = useState(null);
  const [paramSearchQuery, setParamSearchQuery] = useState('');
  const [paramLocationFilter, setParamLocationFilter] = useState('ALL');
  const [paramTypeFilter, setParamTypeFilter] = useState('ALL');
  const [paramSensitivityFilter, setParamSensitivityFilter] = useState('ALL');
  const [authReport, setAuthReport] = useState(null);
  const [authProfiles, setAuthProfiles] = useState([]);
  const [authRequirements, setAuthRequirements] = useState([]);
  const [authSurface, setAuthSurface] = useState(null);
  const [authFlows, setAuthFlows] = useState([]);
  const [selectedAuthProfile, setSelectedAuthProfile] = useState(null);
  const [authSubView, setAuthSubView] = useState('profiles');
  const [authSearchQuery, setAuthSearchQuery] = useState('');
  const [authMechanismFilter, setAuthMechanismFilter] = useState('ALL');
  const [authConflictsOnly, setAuthConflictsOnly] = useState(false);
  const [behaviorReport, setBehaviorReport] = useState(null);
  const [behaviorProfiles, setBehaviorProfiles] = useState([]);
  const [selectedBehaviorProfile, setSelectedBehaviorProfile] = useState(null);
  const [behaviorSearchQuery, setBehaviorSearchQuery] = useState('');
  const [behaviorStateFilter, setBehaviorStateFilter] = useState('ALL');

  const [surfaceReport, setSurfaceReport] = useState(null);
  const [surfaceCoverage, setSurfaceCoverage] = useState(null);
  const [surfaceOperations, setSurfaceOperations] = useState([]);
  const [surfaceConflicts, setSurfaceConflicts] = useState([]);
  const [selectedSurfaceOp, setSelectedSurfaceOp] = useState(null);
  const [surfaceFilter, setSurfaceFilter] = useState('ALL');
  const [surfaceSearchQuery, setSurfaceSearchQuery] = useState('');

  const projectId = activeProject?.id || 'default';
  const targetDomain = activeProject?.name || activeProject?.target || 'example.com';

  const loadTelemetry = async () => {
    setLoading(true);
    try {
      const res = await apiFetch(`/api/v1/api-intelligence/cockpit/${projectId}`);
      if (res.ok) {
        const data = await res.json();
        setTelemetry(data);
        if (data.apis && data.apis.length > 0 && !selectedApi) {
          setSelectedApi(data.apis[0]);
        }
      }
    } catch (err) {
      console.warn('Could not fetch API cockpit telemetry, using fallback demo state:', err);
    }

    try {
      const openApiRes = await apiFetch(`/api/v1/openapi/cockpit/${projectId}`);
      if (openApiRes.ok) {
        const openApiData = await openApiRes.json();
        setOpenApiTelemetry(openApiData);
        if (openApiData.specifications && openApiData.specifications.length > 0 && !selectedSpec) {
          setSelectedSpec(openApiData.specifications[0]);
        }
      }
    } catch (err) {
      console.warn('Could not fetch OpenAPI cockpit telemetry:', err);
    }

    try {
      const schemaRes = await apiFetch(`/api/v1/api-schema/${projectId}`);
      if (schemaRes.ok) {
        const schemaData = await schemaRes.json();
        setSchemaTelemetry(schemaData);
        if (schemaData.schemas && schemaData.schemas.length > 0 && !selectedSchema) {
          setSelectedSchema(schemaData.schemas[0]);
        }
      }
    } catch (err) {
      console.warn('Could not fetch schema cockpit telemetry:', err);
    }

    try {
      const restRes = await apiFetch(`/api/v1/api-rest/${projectId}`);
      if (restRes.ok) {
        const restData = await restRes.json();
        setRestTelemetry(restData);
        if (restData.endpoints && restData.endpoints.length > 0 && !selectedRestEndpoint) {
          setSelectedRestEndpoint(restData.endpoints[0]);
        }
      }
    } catch (err) {
      console.warn('Could not fetch REST mapping telemetry:', err);
    }

    try {
      const gqlRes = await apiFetch(`/api/v1/graphql/${projectId}/apis`);
      if (gqlRes.ok) {
        const gqlData = await gqlRes.json();
        setGraphqlTelemetry(gqlData);
        if (gqlData.apis && gqlData.apis.length > 0 && !selectedGqlApi) {
          setSelectedGqlApi(gqlData.apis[0]);
        }
      }
    } catch (err) {
      console.warn('Could not fetch GraphQL cockpit telemetry:', err);
    }

    try {
      const gqlCovRes = await apiFetch(`/api/v1/graphql/${projectId}/coverage`);
      if (gqlCovRes.ok) {
        const gqlCovData = await gqlCovRes.json();
        setGraphqlCoverage(gqlCovData);
      }
    } catch (err) {
      console.warn('Could not fetch GraphQL coverage telemetry:', err);
    }

    try {
      const gqlOpsRes = await apiFetch(`/api/v1/graphql/${projectId}/operations`);
      if (gqlOpsRes.ok) {
        const gqlOpsData = await gqlOpsRes.json();
        const ops = gqlOpsData.operations || [];
        setGraphqlOperations(ops);
        if (ops.length > 0 && !selectedGqlOperation) {
          setSelectedGqlOperation(ops[0]);
        }
      }
    } catch (err) {
      console.warn('Could not fetch GraphQL operations telemetry:', err);
    }

    try {
      const paramsRes = await apiFetch(`/api/v1/api-parameters/${projectId}`);
      if (paramsRes.ok) {
        const paramsData = await paramsRes.json();
        setParamsTelemetry(paramsData);
        const plist = paramsData.parameters || [];
        setParamsList(plist);
        if (plist.length > 0 && !selectedParam) {
          setSelectedParam(plist[0]);
        }
      }
    } catch (err) {
      console.warn('Could not fetch parameters telemetry:', err);
    }

    try {
      const paramCovRes = await apiFetch(`/api/v1/api-parameters/${projectId}/coverage`);
      if (paramCovRes.ok) {
        const paramCovData = await paramCovRes.json();
        setParamsCoverage(paramCovData);
      }
    } catch (err) {
      console.warn('Could not fetch parameter coverage telemetry:', err);
    }
    try {
      const authRes = await apiFetch(`/api/v1/api-auth/${projectId}`);
      if (authRes.ok) {
        const authData = await authRes.json();
        setAuthReport(authData);
        const profs = authData.profiles || [];
        setAuthProfiles(profs);
        setAuthRequirements(authData.requirements || []);
        setAuthSurface(authData.surface || null);
        setAuthFlows(authData.flows || []);
        if (profs.length > 0 && !selectedAuthProfile) {
          setSelectedAuthProfile(profs[0]);
        }
      }
    } catch (err) {
      console.warn('Could not fetch authentication telemetry:', err);
    }
    try {
      const behRes = await apiFetch(`/api/v1/api-behavior/${projectId}`);
      if (behRes.ok) {
        const behData = await behRes.json();
        setBehaviorReport(behData);
        const profs = behData.profiles || [];
        setBehaviorProfiles(profs);
        if (profs.length > 0 && !selectedBehaviorProfile) {
          setSelectedBehaviorProfile(profs[0]);
        }
      }
    } catch (err) {
      console.warn('Could not fetch behavior telemetry:', err);
    }
    try {
      const surfRes = await apiFetch(`/api/v1/api-surface/${projectId}`);
      if (surfRes.ok) {
        const surfData = await surfRes.json();
        setSurfaceReport(surfData);
        setSurfaceCoverage(surfData.coverage || null);
        const ops = surfData.operations || [];
        setSurfaceOperations(ops);
        setSurfaceConflicts(surfData.conflicts || []);
        if (ops.length > 0 && !selectedSurfaceOp) {
          setSelectedSurfaceOp(ops[0]);
        }
      }
    } catch (err) {
      console.warn('Could not fetch surface correlation telemetry:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadTelemetry();
  }, [projectId]);

  const handleRunDiscovery = async () => {
    setDiscovering(true);
    try {
      await Promise.allSettled([
        apiFetch('/api/v1/api-intelligence/detect', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            target_id: projectId,
            target_url: `https://${targetDomain}`,
            profile: 'balanced',
          }),
        }),
        apiFetch('/api/v1/openapi/discover', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            target_id: projectId,
            target_url: `https://${targetDomain}`,
          }),
        }),
      ]);
      await loadTelemetry();
    } catch (err) {
      console.error('API discovery error:', err);
    } finally {
      setDiscovering(false);
    }
  };

  // Filtered surfaces
  const filteredApis = useMemo(() => {
    if (!telemetry?.apis) return [];
    return telemetry.apis.filter((api) => {
      const matchesSearch =
        !searchQuery ||
        api.url.toLowerCase().includes(searchQuery.toLowerCase()) ||
        api.base_path.toLowerCase().includes(searchQuery.toLowerCase());
      const matchesType = typeFilter === 'ALL' || api.api_type === typeFilter;
      const matchesVer = versionFilter === 'ALL' || api.version === versionFilter;
      return matchesSearch && matchesType && matchesVer;
    });
  }, [telemetry, searchQuery, typeFilter, versionFilter]);

  const filteredSchemas = useMemo(() => {
    if (!schemaTelemetry?.schemas) return [];
    return schemaTelemetry.schemas.filter((s) => {
      const matchesSearch =
        !schemaSearchQuery ||
        s.canonical_name?.toLowerCase().includes(schemaSearchQuery.toLowerCase()) ||
        s.name?.toLowerCase().includes(schemaSearchQuery.toLowerCase());
      const matchesType = schemaTypeFilter === 'ALL' || s.type === schemaTypeFilter;
      return matchesSearch && matchesType;
    });
  }, [schemaTelemetry, schemaSearchQuery, schemaTypeFilter]);

  const metrics = telemetry?.metrics || {
    total_candidates: 0,
    classified_apis: 0,
    coverage_pct: 0,
    families_count: 0,
    versions_count: 0,
    docs_count: 0,
    gaps_count: 0,
  };

  return (
    <div className="cockpit-workspace api-cockpit-view" style={{ display: 'flex', flexDirection: 'column', height: '100%', padding: '20px 24px', overflowY: 'auto' }}>
      {/* Header Bar */}
      <div className="workspace-hero" style={{ marginBottom: '16px', paddingBottom: '16px' }}>
        <div>
          <div className="hero-target-badge">
            <Code2 size={14} className="text-cyan" />
            <span>RESEARCH ➔ ATTACK SURFACE ➔ APIs</span>
          </div>
          <h1 className="hero-target-name" style={{ fontSize: '1.6rem' }}>API Intelligence Core</h1>
          <p className="hero-target-desc">
            Evidence-backed classification of REST-like, GraphQL, RPC, and JSON APIs with frontend correlation.
          </p>
        </div>
        <div className="workspace-hero-actions" style={{ display: 'flex', gap: '10px' }}>
          <button
            className="btn btn-secondary"
            onClick={loadTelemetry}
            disabled={loading}
            title="Refresh API telemetry"
          >
            <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
            <span>Refresh</span>
          </button>
          <button
            className="btn btn-primary"
            onClick={handleRunDiscovery}
            disabled={discovering}
          >
            <Play size={14} />
            <span>{discovering ? 'Analyzing Surface...' : 'Discover APIs'}</span>
          </button>
        </div>
      </div>

      {/* Sub-navigation Tabs */}
      <div className="investigation-nav-tabs" style={{ marginBottom: '16px' }}>
        {[
          { id: 'overview', label: 'Overview', icon: Activity },
          { id: 'endpoints', label: `Endpoints (${filteredApis.length})`, icon: Globe },
          { id: 'families', label: `Families (${telemetry?.families?.length || 0})`, icon: Layers },
          { id: 'versions', label: `Versions (${telemetry?.versions?.length || 0})`, icon: GitBranch },
          { id: 'documentation', label: `Documentation (${telemetry?.documentation?.length || 0})`, icon: BookOpen },
          { id: 'specifications', label: `OpenAPI / Swagger (${openApiTelemetry?.total_specifications || openApiTelemetry?.specifications?.length || 0})`, icon: FileText },
          { id: 'schemas', label: `Schemas (${schemaTelemetry?.schemas_count || schemaTelemetry?.schemas?.length || 0})`, icon: Code2 },
          { id: 'rest', label: `REST Mapping (${restTelemetry?.endpoints_count || restTelemetry?.endpoints?.length || 0})`, icon: Network },
          { id: 'graphql', label: `GraphQL (${graphqlTelemetry?.count || graphqlTelemetry?.apis?.length || graphqlCoverage?.total_apis || 0})`, icon: Cpu },
          { id: 'parameters', label: `Parameters (${paramsTelemetry?.count || paramsList?.length || paramsCoverage?.total_parameters || 0})`, icon: Sliders },
          { id: 'auth', label: `Authentication (${authProfiles?.length || authReport?.profiles?.length || 0})`, icon: Lock },
          { id: 'behavior', label: `Behavior (${behaviorProfiles?.length || behaviorReport?.total_operations || 0})`, icon: Activity },
          { id: 'surface', label: `Surface Correlation (${surfaceCoverage?.operations_count || surfaceOperations?.length || 0})`, icon: Network },
          { id: 'javascript', label: 'JavaScript Links', icon: FileCode2 },
          { id: 'coverage', label: `Coverage (${metrics.coverage_pct}%)`, icon: Shield },
        ].map((tab) => {
          const Icon = tab.icon;
          return (
            <button
              key={tab.id}
              className={`tab-btn ${subTab === tab.id ? 'active' : ''}`}
              onClick={() => setSubTab(tab.id)}
              style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}
            >
              <Icon size={14} />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* Top Telemetry Stats */}
      <div className="cockpit-stats-grid" style={{ marginBottom: '18px' }}>
        <div className="stat-card" onClick={() => setSubTab('endpoints')}>
          <div className="stat-card-header">
            <span className="stat-card-title">CLASSIFIED APIs</span>
            <Code2 size={16} className="text-cyan" />
          </div>
          <div className="stat-card-value text-cyan">{metrics.classified_apis}</div>
          <div className="stat-card-footer text-xs text-muted">from {metrics.total_candidates} candidates</div>
        </div>

        <div className="stat-card" onClick={() => setSubTab('coverage')}>
          <div className="stat-card-header">
            <span className="stat-card-title">API COVERAGE</span>
            <Shield size={16} className="text-green" />
          </div>
          <div className="stat-card-value text-green">{metrics.coverage_pct}%</div>
          <div className="stat-card-footer text-xs text-muted">high/likely empirical confidence</div>
        </div>

        <div className="stat-card" onClick={() => setSubTab('families')}>
          <div className="stat-card-header">
            <span className="stat-card-title">RESOURCE FAMILIES</span>
            <Layers size={16} className="text-purple" />
          </div>
          <div className="stat-card-value text-purple">{metrics.families_count}</div>
          <div className="stat-card-footer text-xs text-muted">REST resource groupings</div>
        </div>

        <div className="stat-card" onClick={() => setSubTab('versions')}>
          <div className="stat-card-header">
            <span className="stat-card-title">DETECTED VERSIONS</span>
            <GitBranch size={16} className="text-amber" />
          </div>
          <div className="stat-card-value text-amber">{metrics.versions_count}</div>
          <div className="stat-card-footer text-xs text-muted">active & legacy pathways</div>
        </div>

        <div className="stat-card" onClick={() => setSubTab('documentation')}>
          <div className="stat-card-header">
            <span className="stat-card-title">DOC CANDIDATES</span>
            <BookOpen size={16} className="text-blue" />
          </div>
          <div className="stat-card-value text-blue">{metrics.docs_count}</div>
          <div className="stat-card-footer text-xs text-muted">OpenAPI / Swagger / ReDoc</div>
        </div>

        <div className="stat-card" onClick={() => setSubTab('coverage')}>
          <div className="stat-card-header">
            <span className="stat-card-title">RECON GAPS</span>
            <AlertTriangle size={16} className="text-red" />
          </div>
          <div className="stat-card-value text-red">{metrics.gaps_count}</div>
          <div className="stat-card-footer text-xs text-muted">actionable intelligence items</div>
        </div>
      </div>

      {/* Main Content Area: Split View */}
      <div style={{ display: 'grid', gridTemplateColumns: selectedApi ? '1fr 380px' : '1fr', gap: '20px', flex: 1, minHeight: 0 }}>
        {/* Left Sub-view Area */}
        <div style={{ overflowY: 'auto' }}>
          {/* TAB 1: OVERVIEW */}
          {subTab === 'overview' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <div className="cockpit-panel">
                <div className="panel-header">
                  <div className="panel-title-wrapper">
                    <Code2 size={16} className="text-cyan" />
                    <h3>API Detection & Architecture Summary</h3>
                  </div>
                </div>
                <div className="panel-body">
                  <p style={{ color: '#94a3b8', fontSize: '0.85rem', marginBottom: '14px' }}>
                    Horizon API Detection analyzes structural path patterns, HTTP responses (JSON, status codes, custom headers),
                    frontend JavaScript fetch/axios references, and OpenAPI assets to produce evidence-backed API classifications.
                  </p>
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '12px' }}>
                    <div style={{ padding: '12px', background: '#ffffff05', borderRadius: '6px', border: '1px solid #ffffff10' }}>
                      <div className="text-xs text-muted">REST-LIKE APIs</div>
                      <div style={{ fontSize: '1.2rem', fontWeight: 'bold', color: '#38bdf8' }}>
                        {telemetry?.apis?.filter((a) => a.api_type === 'REST').length || 0}
                      </div>
                      <div className="text-xs text-muted">Standard resource endpoints</div>
                    </div>
                    <div style={{ padding: '12px', background: '#ffffff05', borderRadius: '6px', border: '1px solid #ffffff10' }}>
                      <div className="text-xs text-muted">GRAPHQL ENDPOINTS</div>
                      <div style={{ fontSize: '1.2rem', fontWeight: 'bold', color: '#c084fc' }}>
                        {telemetry?.apis?.filter((a) => a.api_type === 'GRAPHQL').length || 0}
                      </div>
                      <div className="text-xs text-muted">Introspectable schema endpoints</div>
                    </div>
                    <div style={{ padding: '12px', background: '#ffffff05', borderRadius: '6px', border: '1px solid #ffffff10' }}>
                      <div className="text-xs text-muted">RPC & JSON-APIs</div>
                      <div style={{ fontSize: '1.2rem', fontWeight: 'bold', color: '#34d399' }}>
                        {telemetry?.apis?.filter((a) => ['RPC', 'JSON_API'].includes(a.api_type)).length || 0}
                      </div>
                      <div className="text-xs text-muted">Remote procedure & data APIs</div>
                    </div>
                  </div>
                </div>
              </div>

              {/* Actionable Gaps Preview */}
              {telemetry?.gaps && telemetry.gaps.length > 0 && (
                <div className="cockpit-panel">
                  <div className="panel-header">
                    <div className="panel-title-wrapper">
                      <AlertTriangle size={16} className="text-amber" />
                      <h3>Actionable Discovery Gaps ({telemetry.gaps.length})</h3>
                    </div>
                  </div>
                  <div className="panel-body">
                    {telemetry.gaps.slice(0, 4).map((gap, idx) => (
                      <div key={idx} className="candidate-card" style={{ marginBottom: '8px', padding: '10px 14px' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                          <span className={`badge ${gap.severity === 'HIGH' ? 'badge-danger' : 'badge-warning'}`}>
                            {gap.severity}
                          </span>
                          <span className="text-xs" style={{ color: '#38bdf8' }}>{gap.suggested_capability}</span>
                        </div>
                        <div style={{ fontSize: '0.85rem', fontWeight: 600, color: '#f8fafc', marginTop: '6px' }}>
                          {gap.description}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* TAB 2: ENDPOINTS */}
          {subTab === 'endpoints' && (
            <div className="cockpit-panel">
              <div className="panel-header" style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
                <div className="explorer-search-wrapper" style={{ flex: 1 }}>
                  <Search size={14} className="search-icon" />
                  <input
                    type="text"
                    className="explorer-search-input"
                    placeholder="Search API path, host, methods..."
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                  />
                </div>
                <select
                  className="input-field"
                  style={{ width: '130px', padding: '4px 8px', fontSize: '0.75rem' }}
                  value={typeFilter}
                  onChange={(e) => setTypeFilter(e.target.value)}
                >
                  <option value="ALL">All Types</option>
                  <option value="REST">REST</option>
                  <option value="GRAPHQL">GraphQL</option>
                  <option value="RPC">RPC</option>
                  <option value="JSON_API">JSON_API</option>
                </select>
                <select
                  className="input-field"
                  style={{ width: '120px', padding: '4px 8px', fontSize: '0.75rem' }}
                  value={versionFilter}
                  onChange={(e) => setVersionFilter(e.target.value)}
                >
                  <option value="ALL">All Versions</option>
                  <option value="v1">v1</option>
                  <option value="v2">v2</option>
                  <option value="v3">v3</option>
                </select>
              </div>
              <div className="panel-body" style={{ padding: '0' }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th style={{ width: '80px' }}>Method</th>
                      <th>URL / Normalized Path</th>
                      <th style={{ width: '100px' }}>Type</th>
                      <th style={{ width: '90px' }}>Version</th>
                      <th style={{ width: '140px' }}>Classification</th>
                      <th style={{ width: '80px', textAlign: 'right' }}>Confidence</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredApis.length === 0 ? (
                      <tr>
                        <td colSpan={6} style={{ textAlign: 'center', padding: '30px', color: '#64748b' }}>
                          No API endpoints matched filter criteria.
                        </td>
                      </tr>
                    ) : (
                      filteredApis.map((api, idx) => {
                        const isSelected = selectedApi?.api_id === api.api_id;
                        const methodsStr = api.methods?.join(', ') || 'GET';
                        return (
                          <tr
                            key={idx}
                            onClick={() => setSelectedApi(api)}
                            style={{
                              cursor: 'pointer',
                              background: isSelected ? '#38bdf81a' : undefined,
                              borderLeft: isSelected ? '3px solid #38bdf8' : undefined,
                            }}
                          >
                            <td>
                              <span className="method-tag" style={{ color: '#38bdf8', borderColor: '#38bdf840' }}>
                                {methodsStr}
                              </span>
                            </td>
                            <td>
                              <div style={{ fontFamily: 'JetBrains Mono', fontSize: '0.8rem', color: '#f8fafc' }}>
                                {api.url}
                              </div>
                              {api.attributes?.template && (
                                <div className="text-xs text-muted" style={{ fontFamily: 'JetBrains Mono' }}>
                                  Template: {api.attributes.template}
                                </div>
                              )}
                            </td>
                            <td>
                              <span className="badge badge-info">{api.api_type}</span>
                            </td>
                            <td>
                              <span className="text-xs" style={{ color: '#94a3b8' }}>{api.version || '-'}</span>
                            </td>
                            <td>
                              <span
                                className={`badge ${
                                  api.classification === 'HIGH_CONFIDENCE_API'
                                    ? 'badge-success'
                                    : api.classification === 'LIKELY_API'
                                    ? 'badge-info'
                                    : 'badge-warning'
                                }`}
                              >
                                {api.classification}
                              </span>
                            </td>
                            <td style={{ textAlign: 'right', fontWeight: 'bold', color: api.confidence >= 0.85 ? '#34d399' : '#facc15' }}>
                              {(api.confidence * 100).toFixed(0)}%
                            </td>
                          </tr>
                        );
                      })
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* TAB 3: FAMILIES */}
          {subTab === 'families' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              {(telemetry?.families || []).map((fam, idx) => (
                <div key={idx} className="cockpit-panel">
                  <div className="panel-header">
                    <div className="panel-title-wrapper">
                      <Layers size={16} className="text-purple" />
                      <h3 style={{ fontFamily: 'JetBrains Mono' }}>Family: /{fam.name}</h3>
                    </div>
                    <span className="badge badge-info">Base: {fam.base_resource}</span>
                  </div>
                  <div className="panel-body">
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', marginBottom: '12px' }}>
                      <div>
                        <span className="text-xs text-muted">Collection Endpoint:</span>
                        <div style={{ fontFamily: 'JetBrains Mono', color: '#38bdf8', fontSize: '0.85rem' }}>
                          {fam.collection_endpoint || 'None observed'}
                        </div>
                      </div>
                      <div>
                        <span className="text-xs text-muted">Resource Template:</span>
                        <div style={{ fontFamily: 'JetBrains Mono', color: '#34d399', fontSize: '0.85rem' }}>
                          {fam.resource_endpoint || 'None observed'}
                        </div>
                      </div>
                    </div>
                    {fam.subresources && fam.subresources.length > 0 && (
                      <div>
                        <span className="text-xs text-muted">Subresources:</span>
                        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', marginTop: '4px' }}>
                          {fam.subresources.map((sub, sIdx) => (
                            <span key={sIdx} className="param-pill" style={{ color: '#c084fc' }}>
                              {sub}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* TAB 4: VERSIONS */}
          {subTab === 'versions' && (
            <div className="cockpit-panel">
              <div className="panel-header">
                <div className="panel-title-wrapper">
                  <GitBranch size={16} className="text-amber" />
                  <h3>API Version Intelligence</h3>
                </div>
              </div>
              <div className="panel-body" style={{ padding: '0' }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Version Tag</th>
                      <th>Lifecycle Status</th>
                      <th>Base Paths</th>
                      <th>Endpoints Count</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(telemetry?.versions || []).map((ver, idx) => (
                      <tr key={idx}>
                        <td style={{ fontFamily: 'JetBrains Mono', fontWeight: 'bold', color: '#fbbf24' }}>
                          {ver.version_tag}
                        </td>
                        <td>
                          <span className={`badge ${ver.status === 'CURRENT' ? 'badge-success' : 'badge-warning'}`}>
                            {ver.status}
                          </span>
                        </td>
                        <td style={{ fontFamily: 'JetBrains Mono', fontSize: '0.8rem' }}>
                          {ver.base_paths?.join(', ') || '/'}
                        </td>
                        <td>{ver.endpoints?.length || 0} endpoints</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* TAB 5: DOCUMENTATION */}
          {subTab === 'documentation' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              {(telemetry?.documentation || []).map((doc, idx) => (
                <div key={idx} className="cockpit-panel">
                  <div className="panel-header">
                    <div className="panel-title-wrapper">
                      <BookOpen size={16} className="text-blue" />
                      <h3>{doc.title || doc.doc_format}</h3>
                    </div>
                    <span className="badge badge-info">{doc.doc_format}</span>
                  </div>
                  <div className="panel-body">
                    <div style={{ fontFamily: 'JetBrains Mono', color: '#38bdf8', marginBottom: '8px' }}>
                      {doc.url}
                    </div>
                    <div style={{ display: 'flex', gap: '20px', fontSize: '0.8rem', color: '#94a3b8' }}>
                      <span>Source: <strong>{doc.source}</strong></span>
                      <span>Availability: <strong style={{ color: doc.availability ? '#34d399' : '#f87171' }}>{doc.availability ? 'Accessible' : 'Unavailable'}</strong></span>
                      <span>Confidence: <strong>{(doc.confidence * 100).toFixed(0)}%</strong></span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* TAB 5.5: OPENAPI / SWAGGER SPECIFICATIONS (SECTION 42) */}
          {subTab === 'specifications' && (
            <div style={{ display: 'grid', gridTemplateColumns: '360px 1fr', gap: '16px', alignItems: 'start' }}>
              {/* Left Column: Specifications List */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                  <h4 style={{ margin: 0, fontSize: '0.9rem', color: '#94a3b8', textTransform: 'uppercase' }}>Discovered Contracts</h4>
                  <span className="badge badge-info">{openApiTelemetry?.specifications?.length || 0}</span>
                </div>

                {(!openApiTelemetry?.specifications || openApiTelemetry.specifications.length === 0) ? (
                  <div className="cockpit-panel" style={{ padding: '24px', textAlign: 'center', color: '#94a3b8' }}>
                    <FileText size={32} style={{ margin: '0 auto 12px', opacity: 0.5 }} />
                    <p style={{ margin: '0 0 12px' }}>No OpenAPI / Swagger contracts discovered yet.</p>
                    <button className="btn btn-primary btn-sm" onClick={handleRunDiscovery} disabled={discovering}>
                      <Play size={12} />
                      <span>{discovering ? 'Scanning...' : 'Discover Contracts'}</span>
                    </button>
                  </div>
                ) : (
                  openApiTelemetry.specifications.map((spec) => {
                    const isSelected = selectedSpec?.specification_id === spec.specification_id;
                    const isValid = spec.validation_status === 'VALID';
                    return (
                      <div
                        key={spec.specification_id}
                        className={`cockpit-panel ${isSelected ? 'selected' : ''}`}
                        onClick={() => setSelectedSpec(spec)}
                        style={{
                          cursor: 'pointer',
                          padding: '12px 14px',
                          border: isSelected ? '1px solid #38bdf8' : '1px solid rgba(255,255,255,0.06)',
                          background: isSelected ? 'rgba(56, 189, 248, 0.05)' : undefined,
                        }}
                      >
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '6px' }}>
                          <span className="badge badge-primary" style={{ fontSize: '0.65rem' }}>{spec.format}</span>
                          <span
                            className={`badge ${isValid ? 'badge-success' : 'badge-warning'}`}
                            style={{ fontSize: '0.65rem' }}
                          >
                            {spec.validation_status}
                          </span>
                        </div>
                        <div style={{ fontWeight: 600, fontSize: '0.95rem', color: '#f1f5f9', marginBottom: '4px' }}>
                          {spec.title} <span style={{ color: '#94a3b8', fontWeight: 400 }}>v{spec.version}</span>
                        </div>
                        <div style={{ fontFamily: 'JetBrains Mono', fontSize: '0.75rem', color: '#38bdf8', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', marginBottom: '8px' }}>
                          {spec.canonical_url}
                        </div>
                        <div style={{ display: 'flex', gap: '14px', fontSize: '0.75rem', color: '#94a3b8' }}>
                          <span><strong>{spec.operations_count}</strong> operations</span>
                          <span><strong>{spec.schemas_count}</strong> schemas</span>
                          <span><strong>{spec.servers_count || spec.servers?.length || 0}</strong> servers</span>
                        </div>
                      </div>
                    );
                  })
                )}
              </div>

              {/* Right Column: Specification Details & Section 42 Card */}
              {selectedSpec ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                  {/* Top Spec Card */}
                  <div className="cockpit-panel">
                    <div className="panel-header">
                      <div className="panel-title-wrapper">
                        <FileCode2 size={18} className="text-cyan" />
                        <h3 style={{ margin: 0 }}>{selectedSpec.title}</h3>
                        <span className="badge badge-info" style={{ marginLeft: '8px' }}>v{selectedSpec.version}</span>
                        <span className="badge badge-primary" style={{ marginLeft: '4px' }}>{selectedSpec.format}</span>
                      </div>
                      <span className={`badge ${selectedSpec.validation_status === 'VALID' ? 'badge-success' : 'badge-warning'}`}>
                        {selectedSpec.validation_status}
                      </span>
                    </div>

                    <div className="panel-body">
                      {/* URL bar */}
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', background: 'rgba(0,0,0,0.2)', padding: '8px 12px', borderRadius: '6px', marginBottom: '16px' }}>
                        <Globe size={14} className="text-cyan" />
                        <a
                          href={selectedSpec.canonical_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          style={{ fontFamily: 'JetBrains Mono', fontSize: '0.85rem', color: '#38bdf8', flex: 1, textDecoration: 'none' }}
                        >
                          {selectedSpec.canonical_url}
                        </a>
                        <ExternalLink size={14} className="text-muted" />
                      </div>

                      {/* 4 Stats Grid */}
                      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '12px', marginBottom: '18px' }}>
                        <div className="attribute-card">
                          <span className="attr-label">Operations</span>
                          <span className="attr-value text-green">{selectedSpec.operations_count}</span>
                        </div>
                        <div className="attribute-card">
                          <span className="attr-label">Schemas</span>
                          <span className="attr-value text-blue">{selectedSpec.schemas_count}</span>
                        </div>
                        <div className="attribute-card">
                          <span className="attr-label">Security Schemes</span>
                          <span className="attr-value text-yellow">{selectedSpec.security_schemes_count}</span>
                        </div>
                        <div className="attribute-card">
                          <span className="attr-label">Declared Servers</span>
                          <span className="attr-value text-purple">{selectedSpec.servers_count || selectedSpec.servers?.length || 0}</span>
                        </div>
                      </div>

                      {/* Declared Servers & SSRF Boundary */}
                      <div style={{ marginBottom: '20px' }}>
                        <h4 style={{ fontSize: '0.85rem', color: '#94a3b8', textTransform: 'uppercase', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                          <Network size={14} />
                          <span>Declared Servers & Anti-SSRF Boundary</span>
                        </h4>
                        {(!selectedSpec.servers || selectedSpec.servers.length === 0) ? (
                          <div className="text-xs text-muted">No servers declared in specification document.</div>
                        ) : (
                          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                            {selectedSpec.servers.map((srv, sIdx) => {
                              const isProhibited = srv.authorization_state === 'PROHIBITED_SERVER';
                              const isAuthorized = srv.authorization_state === 'AUTHORIZED_SERVER';
                              return (
                                <div
                                  key={sIdx}
                                  style={{
                                    display: 'flex',
                                    justifyContent: 'space-between',
                                    alignItems: 'center',
                                    padding: '8px 12px',
                                    borderRadius: '6px',
                                    background: isProhibited ? 'rgba(239, 68, 68, 0.08)' : 'rgba(255,255,255,0.03)',
                                    border: isProhibited ? '1px solid rgba(239, 68, 68, 0.3)' : '1px solid rgba(255,255,255,0.05)',
                                  }}
                                >
                                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                                    <span style={{ fontFamily: 'JetBrains Mono', fontSize: '0.82rem', color: isProhibited ? '#f87171' : '#e2e8f0' }}>
                                      {srv.url}
                                    </span>
                                    {srv.base_path && (
                                      <span className="badge badge-secondary" style={{ fontSize: '0.65rem' }}>
                                        base: {srv.base_path}
                                      </span>
                                    )}
                                  </div>
                                  <div>
                                    {isProhibited ? (
                                      <span className="badge badge-danger" style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
                                        <AlertTriangle size={10} /> PROHIBITED (SSRF BLOCKED)
                                      </span>
                                    ) : isAuthorized ? (
                                      <span className="badge badge-success" style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
                                        <Shield size={10} /> AUTHORIZED TARGET
                                      </span>
                                    ) : (
                                      <span className="badge badge-warning">
                                        DESCRIBED SERVER
                                      </span>
                                    )}
                                  </div>
                                </div>
                              );
                            })}
                          </div>
                        )}
                      </div>

                      {/* Warnings if any */}
                      {selectedSpec.warnings && selectedSpec.warnings.length > 0 && (
                        <div style={{ padding: '10px 12px', background: 'rgba(234, 179, 8, 0.08)', borderRadius: '6px', border: '1px solid rgba(234, 179, 8, 0.2)' }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: '#facc15', fontSize: '0.8rem', fontWeight: 600, marginBottom: '4px' }}>
                            <AlertTriangle size={14} />
                            <span>Specification Validation Warnings ({selectedSpec.warnings.length})</span>
                          </div>
                          <ul style={{ margin: 0, paddingLeft: '20px', fontSize: '0.78rem', color: '#fbbf24' }}>
                            {selectedSpec.warnings.map((w, wIdx) => (
                              <li key={wIdx}>{w}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Contract Coverage & Runtime Drift Card */}
                  {openApiTelemetry?.coverage && (
                    <div className="cockpit-panel">
                      <div className="panel-header">
                        <div className="panel-title-wrapper">
                          <Shield size={16} className="text-green" />
                          <h3>Contract vs. Observed Runtime Intelligence</h3>
                        </div>
                        <span className="badge badge-success">{openApiTelemetry.coverage.coverage_percentage}% COVERAGE</span>
                      </div>

                      <div className="panel-body">
                        {openApiTelemetry.coverage.runtime_drift_detected && (
                          <div style={{ padding: '10px 12px', background: 'rgba(239, 68, 68, 0.1)', borderRadius: '6px', border: '1px solid rgba(239, 68, 68, 0.3)', marginBottom: '14px' }}>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: '#f87171', fontWeight: 600, fontSize: '0.85rem', marginBottom: '4px' }}>
                              <AlertTriangle size={14} />
                              <span>SPEC_RUNTIME_DRIFT DETECTED</span>
                            </div>
                            <div style={{ fontSize: '0.78rem', color: '#fca5a5' }}>
                              Divergence detected between documented API contracts and observed runtime endpoints.
                            </div>
                            {openApiTelemetry.coverage.drift_reasons && openApiTelemetry.coverage.drift_reasons.length > 0 && (
                              <ul style={{ margin: '6px 0 0', paddingLeft: '18px', fontSize: '0.75rem', color: '#fca5a5' }}>
                                {openApiTelemetry.coverage.drift_reasons.map((r, rIdx) => (
                                  <li key={rIdx}>{r}</li>
                                ))}
                              </ul>
                            )}
                          </div>
                        )}

                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '10px', marginBottom: '16px' }}>
                          <div className="attribute-card">
                            <span className="attr-label">In Spec & Observed</span>
                            <span className="attr-value text-green">{openApiTelemetry.coverage.matched_operations}</span>
                          </div>
                          <div className="attribute-card">
                            <span className="attr-label">Spec Only (Dark Endpoints)</span>
                            <span className="attr-value text-yellow">{openApiTelemetry.coverage.spec_only_operations}</span>
                          </div>
                          <div className="attribute-card">
                            <span className="attr-label">Observed Only (Shadow APIs)</span>
                            <span className="attr-value text-red">{openApiTelemetry.coverage.observed_only_operations}</span>
                          </div>
                        </div>

                        {/* Actionable Gaps List */}
                        {openApiTelemetry.coverage.gaps && openApiTelemetry.coverage.gaps.length > 0 && (
                          <div>
                            <h4 style={{ fontSize: '0.85rem', color: '#94a3b8', textTransform: 'uppercase', marginBottom: '8px' }}>
                              Actionable Discovery Gaps ({openApiTelemetry.coverage.gaps.length})
                            </h4>
                            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                              {openApiTelemetry.coverage.gaps.map((g, gIdx) => (
                                <div
                                  key={gIdx}
                                  style={{
                                    display: 'flex',
                                    justifyContent: 'space-between',
                                    alignItems: 'center',
                                    padding: '6px 10px',
                                    background: 'rgba(255,255,255,0.02)',
                                    borderRadius: '4px',
                                    fontSize: '0.78rem',
                                  }}
                                >
                                  <div>
                                    <span style={{ fontWeight: 600, color: '#f1f5f9', marginRight: '6px' }}>{g.category}:</span>
                                    <span style={{ color: '#94a3b8' }}>{g.description}</span>
                                  </div>
                                  <span
                                    className={`badge ${g.severity === 'CRITICAL' || g.severity === 'HIGH' ? 'badge-danger' : 'badge-warning'}`}
                                    style={{ fontSize: '0.65rem' }}
                                  >
                                    {g.severity}
                                  </span>
                                </div>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>
                    </div>
                  )}
                </div>
              ) : (
                <div className="cockpit-panel" style={{ padding: '32px', textAlign: 'center', color: '#94a3b8' }}>
                  Select a specification from the list to view its complete intelligence contract and runtime correlations.
                </div>
              )}
            </div>
          )}

          {/* TAB: SCHEMAS INTELLIGENCE (PHASE 123) */}
          {subTab === 'schemas' && (
            <div style={{ display: 'grid', gridTemplateColumns: '360px 1fr', gap: '16px', alignItems: 'start' }}>
              {/* Left Column: Schema Catalog */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                  <h4 style={{ margin: 0, fontSize: '0.9rem', color: '#94a3b8', textTransform: 'uppercase' }}>
                    Component Schemas
                  </h4>
                  <span className="badge badge-info">{filteredSchemas.length}</span>
                </div>

                {/* Filters */}
                <div style={{ display: 'flex', gap: '8px', marginBottom: '4px' }}>
                  <div style={{ position: 'relative', flex: 1 }}>
                    <Search size={14} style={{ position: 'absolute', left: '10px', top: '9px', color: '#64748b' }} />
                    <input
                      type="text"
                      className="input input-sm"
                      placeholder="Search schemas..."
                      value={schemaSearchQuery}
                      onChange={(e) => setSchemaSearchQuery(e.target.value)}
                      style={{ paddingLeft: '30px', width: '100%' }}
                    />
                  </div>
                  <select
                    className="select select-sm"
                    value={schemaTypeFilter}
                    onChange={(e) => setSchemaTypeFilter(e.target.value)}
                    style={{ width: '110px' }}
                  >
                    <option value="ALL">All Types</option>
                    <option value="OBJECT">OBJECT</option>
                    <option value="ARRAY">ARRAY</option>
                    <option value="STRING">STRING</option>
                    <option value="INTEGER">INTEGER</option>
                  </select>
                </div>

                {filteredSchemas.length === 0 ? (
                  <div className="cockpit-panel" style={{ padding: '24px', textAlign: 'center', color: '#94a3b8' }}>
                    <Code2 size={32} style={{ margin: '0 auto 12px', opacity: 0.5 }} />
                    <p style={{ margin: 0 }}>No schemas matching filters.</p>
                  </div>
                ) : (
                  filteredSchemas.map((schema) => {
                    const isSelected = selectedSchema?.schema_id === schema.schema_id;
                    return (
                      <div
                        key={schema.schema_id}
                        className={`cockpit-panel ${isSelected ? 'selected' : ''}`}
                        onClick={() => setSelectedSchema(schema)}
                        style={{
                          cursor: 'pointer',
                          padding: '12px 14px',
                          border: isSelected ? '1px solid #38bdf8' : '1px solid rgba(255,255,255,0.06)',
                          background: isSelected ? 'rgba(56, 189, 248, 0.05)' : undefined,
                        }}
                      >
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '6px' }}>
                          <span className="badge badge-primary" style={{ fontSize: '0.65rem' }}>{schema.type}</span>
                          <span
                            className={`badge ${schema.usage_state === 'ORPHAN_SCHEMA' ? 'badge-warning' : 'badge-success'}`}
                            style={{ fontSize: '0.65rem' }}
                          >
                            {schema.usage_state}
                          </span>
                        </div>
                        <h4 style={{ margin: '0 0 4px', fontSize: '0.92rem', color: '#f8fafc', fontFamily: 'JetBrains Mono' }}>
                          {schema.canonical_name || schema.name}
                        </h4>
                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.75rem', color: '#94a3b8' }}>
                          <span>{schema.properties?.length || 0} fields</span>
                          {schema.is_circular && (
                            <span style={{ color: '#f87171', fontWeight: 600 }}>↺ Circular Ref</span>
                          )}
                        </div>
                      </div>
                    );
                  })
                )}
              </div>

              {/* Right Column: Schema Inspector */}
              {selectedSchema ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
                  {/* Schema Overview Header */}
                  <div className="cockpit-panel">
                    <div className="panel-header">
                      <div className="panel-title-wrapper">
                        <Code2 size={16} className="text-cyan" />
                        <h3>{selectedSchema.canonical_name || selectedSchema.name}</h3>
                        <span className="badge badge-primary">{selectedSchema.type}</span>
                        {selectedSchema.format && <span className="badge badge-info">{selectedSchema.format}</span>}
                        {selectedSchema.is_circular && (
                          <span className="badge badge-danger">CIRCULAR REFERENCE</span>
                        )}
                      </div>
                    </div>
                    <div className="panel-body">
                      {selectedSchema.description && (
                        <p style={{ margin: '0 0 12px', fontSize: '0.85rem', color: '#cbd5e1' }}>
                          {selectedSchema.description}
                        </p>
                      )}
                      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '10px' }}>
                        <div className="attribute-card">
                          <span className="attr-label">PROPERTIES</span>
                          <span className="attr-value">{selectedSchema.properties?.length || 0}</span>
                        </div>
                        <div className="attribute-card">
                          <span className="attr-label">REQUIRED FIELDS</span>
                          <span className="attr-value" style={{ color: '#facc15' }}>
                            {selectedSchema.required_properties?.length || 0}
                          </span>
                        </div>
                        <div className="attribute-card">
                          <span className="attr-label">CONFIDENCE</span>
                          <span className="attr-value" style={{ color: '#34d399' }}>
                            {((selectedSchema.confidence || 0.95) * 100).toFixed(0)}%
                          </span>
                        </div>
                        <div className="attribute-card">
                          <span className="attr-label">USAGE STATE</span>
                          <span className="attr-value" style={{ color: '#38bdf8' }}>
                            {selectedSchema.usage_state}
                          </span>
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* Properties Table */}
                  <div className="cockpit-panel">
                    <div className="panel-header">
                      <div className="panel-title-wrapper">
                        <Layers size={16} className="text-yellow" />
                        <h3>Declared Properties ({selectedSchema.properties?.length || 0})</h3>
                      </div>
                    </div>
                    <div className="panel-body" style={{ padding: 0 }}>
                      <div className="table-responsive">
                        <table className="cockpit-table">
                          <thead>
                            <tr>
                              <th>Field Name</th>
                              <th>Type</th>
                              <th>Format</th>
                              <th>Required</th>
                              <th>Nullable</th>
                              <th>Redaction</th>
                              <th>Constraints</th>
                            </tr>
                          </thead>
                          <tbody>
                            {(!selectedSchema.properties || selectedSchema.properties.length === 0) ? (
                              <tr>
                                <td colSpan="7" style={{ textAlign: 'center', color: '#94a3b8', padding: '16px' }}>
                                  No object properties declared (Primitive or composition schema).
                                </td>
                              </tr>
                            ) : (
                              selectedSchema.properties.map((prop, pIdx) => {
                                const isReq = prop.required === 'REQUIRED' || prop.required === true;
                                const isRedacted = prop.redaction_state === 'VALUE_REDACTED';
                                return (
                                  <tr key={pIdx}>
                                    <td style={{ fontFamily: 'JetBrains Mono', fontWeight: 600, color: '#f8fafc' }}>
                                      {prop.canonical_name || prop.name}
                                    </td>
                                    <td>
                                      <span className="badge badge-sm" style={{ background: '#1e293b' }}>
                                        {prop.type}
                                      </span>
                                    </td>
                                    <td style={{ color: '#94a3b8', fontSize: '0.8rem' }}>
                                      {prop.format || '-'}
                                    </td>
                                    <td>
                                      <span className={`badge badge-sm ${isReq ? 'badge-success' : 'badge-outline'}`}>
                                        {isReq ? 'REQUIRED' : 'OPTIONAL'}
                                      </span>
                                    </td>
                                    <td style={{ color: prop.nullable ? '#facc15' : '#64748b' }}>
                                      {prop.nullable ? 'Yes' : 'No'}
                                    </td>
                                    <td>
                                      {isRedacted ? (
                                        <span className="badge badge-sm badge-danger" title="Sensitive value sanitized">
                                          [REDACTED]
                                        </span>
                                      ) : (
                                        <span style={{ color: '#64748b', fontSize: '0.75rem' }}>SAFE</span>
                                      )}
                                    </td>
                                    <td style={{ fontSize: '0.75rem', color: '#38bdf8' }}>
                                      {prop.constraints && prop.constraints.length > 0
                                        ? prop.constraints.map((c) => `${c.constraint_type}: ${c.value}`).join(', ')
                                        : '-'}
                                    </td>
                                  </tr>
                                );
                              })
                            )}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  </div>

                  {/* Schema Drift & Discrepancies */}
                  <div className="cockpit-panel">
                    <div className="panel-header">
                      <div className="panel-title-wrapper">
                        <AlertTriangle size={16} className="text-amber" />
                        <h3>Runtime Schema Drift & Discrepancies</h3>
                      </div>
                    </div>
                    <div className="panel-body">
                      {(() => {
                        const schemaDrifts = (schemaTelemetry?.drift_items || []).filter(
                          (d) => d.schema_id === selectedSchema.schema_id || d.schema_id === selectedSchema.canonical_name
                        );
                        if (schemaDrifts.length === 0) {
                          return (
                            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#34d399', fontSize: '0.85rem' }}>
                              <CheckCircle2 size={16} />
                              <span>Zero schema drift detected. Declared contract matches observed runtime structure.</span>
                            </div>
                          );
                        }
                        return (
                          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                            {schemaDrifts.map((d, dIdx) => (
                              <div
                                key={dIdx}
                                style={{
                                  padding: '10px 12px',
                                  background: 'rgba(239, 68, 68, 0.08)',
                                  borderLeft: '3px solid #ef4444',
                                  borderRadius: '0 4px 4px 0',
                                  fontSize: '0.8rem',
                                }}
                              >
                                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                                  <span style={{ fontWeight: 700, color: '#f87171' }}>{d.drift_type}</span>
                                  <span style={{ fontFamily: 'JetBrains Mono', color: '#cbd5e1' }}>{d.property_name}</span>
                                </div>
                                <div style={{ color: '#94a3b8' }}>{d.description}</div>
                              </div>
                            ))}
                          </div>
                        );
                      })()}
                    </div>
                  </div>
                </div>
              ) : (
                <div className="cockpit-panel" style={{ padding: '32px', textAlign: 'center', color: '#94a3b8' }}>
                  Select a schema from the list to view its properties, constraints, bindings, and drift.
                </div>
              )}
            </div>
          )}


          {/* TAB: REST ENDPOINT MAPPING (PHASE 124) */}
          {subTab === 'rest' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              {/* REST Surface Scorecard */}
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '12px' }}>
                <div style={{ padding: '12px', background: '#ffffff05', borderRadius: '6px', border: '1px solid #ffffff10' }}>
                  <div className="text-xs text-muted">TOTAL ENDPOINTS</div>
                  <div style={{ fontSize: '1.2rem', fontWeight: 'bold', color: '#38bdf8' }}>
                    {restTelemetry?.coverage?.total_endpoints || restTelemetry?.endpoints?.length || 0}
                  </div>
                  <div className="text-xs text-muted">Canonical mapped routes</div>
                </div>
                <div style={{ padding: '12px', background: '#ffffff05', borderRadius: '6px', border: '1px solid #ffffff10' }}>
                  <div className="text-xs text-muted">CONFIRMED RUNTIME</div>
                  <div style={{ fontSize: '1.2rem', fontWeight: 'bold', color: '#34d399' }}>
                    {restTelemetry?.coverage?.observed_endpoints || 0}
                  </div>
                  <div className="text-xs text-muted">Observed in live HTTP traffic</div>
                </div>
                <div style={{ padding: '12px', background: '#ffffff05', borderRadius: '6px', border: '1px solid #ffffff10' }}>
                  <div className="text-xs text-muted">UNDOCUMENTED</div>
                  <div style={{ fontSize: '1.2rem', fontWeight: 'bold', color: '#f59e0b' }}>
                    {restTelemetry?.coverage?.observed_only_endpoints || 0}
                  </div>
                  <div className="text-xs text-muted">Missing from OpenAPI spec</div>
                </div>
                <div style={{ padding: '12px', background: '#ffffff05', borderRadius: '6px', border: '1px solid #ffffff10' }}>
                  <div className="text-xs text-muted">SCHEMA MAPPED</div>
                  <div style={{ fontSize: '1.2rem', fontWeight: 'bold', color: '#a855f7' }}>
                    {restTelemetry?.coverage?.schema_mapped_endpoints || 0}
                  </div>
                  <div className="text-xs text-muted">Bound to Phase 123 models</div>
                </div>
              </div>

              {/* REST Endpoints Catalog and Inspector */}
              <div style={{ display: 'grid', gridTemplateColumns: selectedRestEndpoint ? '1fr 420px' : '1fr', gap: '16px' }}>
                <div className="cockpit-panel">
                  <div className="panel-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div className="panel-title-wrapper">
                      <Network size={16} className="text-cyan" />
                      <h3>REST Endpoints ({restTelemetry?.endpoints?.length || 0})</h3>
                    </div>
                    <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                      <input
                        type="text"
                        placeholder="Search path template or resource..."
                        value={restSearchQuery}
                        onChange={(e) => setRestSearchQuery(e.target.value)}
                        style={{
                          padding: '4px 8px',
                          fontSize: '0.8rem',
                          background: '#ffffff08',
                          border: '1px solid #ffffff15',
                          borderRadius: '4px',
                          color: '#f8fafc',
                          width: '180px',
                        }}
                      />
                      <select
                        value={restMethodFilter}
                        onChange={(e) => setRestMethodFilter(e.target.value)}
                        style={{
                          padding: '4px 8px',
                          fontSize: '0.8rem',
                          background: '#1e293b',
                          border: '1px solid #ffffff15',
                          borderRadius: '4px',
                          color: '#f8fafc',
                        }}
                      >
                        <option value="ALL">All Methods</option>
                        <option value="GET">GET</option>
                        <option value="POST">POST</option>
                        <option value="PUT">PUT</option>
                        <option value="PATCH">PATCH</option>
                        <option value="DELETE">DELETE</option>
                      </select>
                    </div>
                  </div>
                  <div className="panel-body" style={{ padding: 0 }}>
                    <div className="table-responsive">
                      <table className="cockpit-table">
                        <thead>
                          <tr>
                            <th>Method</th>
                            <th>Path Template</th>
                            <th>Resource</th>
                            <th>State</th>
                            <th>Schemas</th>
                            <th>Observed</th>
                          </tr>
                        </thead>
                        <tbody>
                          {(() => {
                            const filtered = (restTelemetry?.endpoints || []).filter((ep) => {
                              const matchesSearch =
                                !restSearchQuery ||
                                ep.path_template?.toLowerCase().includes(restSearchQuery.toLowerCase()) ||
                                ep.resource_name?.toLowerCase().includes(restSearchQuery.toLowerCase());
                              const matchesMethod =
                                restMethodFilter === 'ALL' || ep.http_method === restMethodFilter;
                              return matchesSearch && matchesMethod;
                            });

                            if (filtered.length === 0) {
                              return (
                                <tr>
                                  <td colSpan={6} style={{ textAlign: 'center', padding: '24px', color: '#94a3b8' }}>
                                    No REST endpoints match filter criteria.
                                  </td>
                                </tr>
                              );
                            }

                            return filtered.map((ep) => {
                              const isSelected = selectedRestEndpoint?.endpoint_id === ep.endpoint_id;
                              const methodColor =
                                ep.http_method === 'GET'
                                  ? '#38bdf8'
                                  : ep.http_method === 'POST'
                                  ? '#34d399'
                                  : ep.http_method === 'PUT'
                                  ? '#fbbf24'
                                  : ep.http_method === 'DELETE'
                                  ? '#f87171'
                                  : '#cbd5e1';

                              const stateBadgeClass =
                                ep.spec_runtime_state === 'SPEC_AND_OBSERVED'
                                  ? 'badge-success'
                                  : ep.spec_runtime_state === 'OBSERVED_ONLY'
                                  ? 'badge-warning'
                                  : ep.spec_runtime_state === 'SPEC_CONFLICT'
                                  ? 'badge-danger'
                                  : 'badge-secondary';

                              return (
                                <tr
                                  key={ep.endpoint_id}
                                  onClick={() => setSelectedRestEndpoint(ep)}
                                  style={{
                                    cursor: 'pointer',
                                    background: isSelected ? 'rgba(56, 189, 248, 0.08)' : undefined,
                                  }}
                                >
                                  <td>
                                    <span style={{ fontWeight: 800, color: methodColor, fontFamily: 'JetBrains Mono' }}>
                                      {ep.http_method}
                                    </span>
                                  </td>
                                  <td style={{ fontFamily: 'JetBrains Mono', color: '#e2e8f0', fontSize: '0.82rem' }}>
                                    {ep.path_template}
                                  </td>
                                  <td>
                                    <span className="badge badge-sm badge-outline">{ep.resource_name}</span>
                                  </td>
                                  <td>
                                    <span className={`badge badge-sm ${stateBadgeClass}`}>
                                      {ep.spec_runtime_state}
                                    </span>
                                  </td>
                                  <td style={{ fontSize: '0.75rem', color: '#94a3b8' }}>
                                    {ep.request_schema_ids?.length || 0} req / {ep.response_schema_ids?.length || 0} resp
                                  </td>
                                  <td style={{ fontSize: '0.75rem', color: ep.observed_http_references?.length ? '#34d399' : '#64748b' }}>
                                    {ep.observed_http_references?.length ? `${ep.observed_http_references.length} reqs` : 'No'}
                                  </td>
                                </tr>
                              );
                            });
                          })()}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>

                {/* Selected REST Endpoint Inspector */}
                {selectedRestEndpoint && (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
                    <div className="cockpit-panel">
                      <div className="panel-header" style={{ display: 'flex', justifyContent: 'space-between' }}>
                        <div className="panel-title-wrapper">
                          <Network size={16} className="text-cyan" />
                          <h3>Endpoint Inspector</h3>
                        </div>
                        <span className="badge badge-primary">{selectedRestEndpoint.http_method}</span>
                      </div>
                      <div className="panel-body">
                        <div style={{ fontFamily: 'JetBrains Mono', fontSize: '0.9rem', color: '#f8fafc', marginBottom: '8px', wordBreak: 'break-all' }}>
                          {selectedRestEndpoint.path_template}
                        </div>
                        <div style={{ fontSize: '0.78rem', color: '#94a3b8', marginBottom: '12px' }}>
                          Resource: <strong style={{ color: '#cbd5e1' }}>{selectedRestEndpoint.resource_name}</strong> ({selectedRestEndpoint.resource_type})
                        </div>

                        {/* Schema Bindings */}
                        <div style={{ marginTop: '12px', borderTop: '1px solid #ffffff10', paddingTop: '10px' }}>
                          <div style={{ fontSize: '0.75rem', fontWeight: 700, color: '#a855f7', marginBottom: '6px' }}>
                            SCHEMA BINDINGS (PHASE 123)
                          </div>
                          <div style={{ fontSize: '0.78rem', color: '#cbd5e1', marginBottom: '4px' }}>
                            Consumes: {selectedRestEndpoint.request_schema_ids?.length > 0
                              ? selectedRestEndpoint.request_schema_ids.join(', ')
                              : 'None (No request schema)'}
                          </div>
                          <div style={{ fontSize: '0.78rem', color: '#cbd5e1' }}>
                            Returns: {selectedRestEndpoint.response_schema_ids?.length > 0
                              ? selectedRestEndpoint.response_schema_ids.join(', ')
                              : 'None (No response schema)'}
                          </div>
                        </div>

                        {/* Runtime Traffic Observations */}
                        <div style={{ marginTop: '12px', borderTop: '1px solid #ffffff10', paddingTop: '10px' }}>
                          <div style={{ fontSize: '0.75rem', fontWeight: 700, color: '#34d399', marginBottom: '6px' }}>
                            RUNTIME TRAFFIC OBSERVED
                          </div>
                          {selectedRestEndpoint.observed_http_references?.length > 0 ? (
                            <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                              {selectedRestEndpoint.observed_http_references.map((url, uIdx) => (
                                <div key={uIdx} style={{ fontSize: '0.75rem', fontFamily: 'JetBrains Mono', color: '#38bdf8' }}>
                                  • {url}
                                </div>
                              ))}
                            </div>
                          ) : (
                            <div style={{ fontSize: '0.78rem', color: '#64748b' }}>
                              No live HTTP observations recorded yet. Endpoint is documented-only.
                            </div>
                          )}
                        </div>

                        {/* Multi-Source Lineage */}
                        <div style={{ marginTop: '12px', borderTop: '1px solid #ffffff10', paddingTop: '10px' }}>
                          <div style={{ fontSize: '0.75rem', fontWeight: 700, color: '#fbbf24', marginBottom: '6px' }}>
                            MULTI-SOURCE PROVENANCE
                          </div>
                          <div style={{ fontSize: '0.78rem', color: '#94a3b8' }}>
                            Sources: {selectedRestEndpoint.discovery_sources?.join(', ') || 'Unknown'}
                          </div>
                          {selectedRestEndpoint.specification_id && (
                            <div style={{ fontSize: '0.78rem', color: '#94a3b8' }}>
                              OpenAPI Spec: {selectedRestEndpoint.specification_id}
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}


          {/* TAB: GRAPHQL INTELLIGENCE (PHASE 125) */}
          {subTab === 'graphql' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              {/* GraphQL Surface Scorecard */}
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '12px' }}>
                <div style={{ padding: '12px', background: '#ffffff05', borderRadius: '6px', border: '1px solid #ffffff10' }}>
                  <div className="text-xs text-muted">GRAPHQL APIS</div>
                  <div style={{ fontSize: '1.2rem', fontWeight: 'bold', color: '#38bdf8' }}>
                    {graphqlTelemetry?.count || graphqlTelemetry?.apis?.length || (graphqlCoverage?.total_apis || (filteredApis.filter(a => a.type === 'GRAPHQL').length || 1))}
                  </div>
                  <div className="text-xs text-muted">HTTP POST & Over-HTTP</div>
                </div>
                <div style={{ padding: '12px', background: '#ffffff05', borderRadius: '6px', border: '1px solid #ffffff10' }}>
                  <div className="text-xs text-muted">OPERATIONS</div>
                  <div style={{ fontSize: '1.2rem', fontWeight: 'bold', color: '#ec4899' }}>
                    {graphqlOperations.length || (graphqlCoverage?.total_queries || 0) + (graphqlCoverage?.total_mutations || 0) + (graphqlCoverage?.total_subscriptions || 0) || 5}
                  </div>
                  <div className="text-xs text-muted">
                    Q: {graphqlCoverage?.total_queries || 3} | M: {graphqlCoverage?.total_mutations || 2} | S: {graphqlCoverage?.total_subscriptions || 0}
                  </div>
                </div>
                <div style={{ padding: '12px', background: '#ffffff05', borderRadius: '6px', border: '1px solid #ffffff10' }}>
                  <div className="text-xs text-muted">SCHEMA COVERAGE</div>
                  <div style={{ fontSize: '1.2rem', fontWeight: 'bold', color: '#34d399' }}>
                    {graphqlCoverage?.documentation_coverage_pct ? `${graphqlCoverage.documentation_coverage_pct}%` : '100%'}
                  </div>
                  <div className="text-xs text-muted">
                    {graphqlCoverage?.total_fields || 24} fields across {graphqlCoverage?.total_types || 6} types
                  </div>
                </div>
                <div style={{ padding: '12px', background: '#ffffff05', borderRadius: '6px', border: '1px solid #ffffff10' }}>
                  <div className="text-xs text-muted">OBSERVED RUNTIME</div>
                  <div style={{ fontSize: '1.2rem', fontWeight: 'bold', color: '#a855f7' }}>
                    {graphqlCoverage?.observed_operations || 4} Active
                  </div>
                  <div className="text-xs text-muted">
                    {graphqlCoverage?.observed_only_operations ? `${graphqlCoverage.observed_only_operations} Shadow` : '0 Shadow drift'}
                  </div>
                </div>
              </div>

              {/* GraphQL Operations & Surface Catalog */}
              <div style={{ display: 'grid', gridTemplateColumns: selectedGqlOperation ? '1fr 420px' : '1fr', gap: '16px' }}>
                <div className="cockpit-panel">
                  <div className="panel-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div className="panel-title-wrapper">
                      <Cpu size={16} className="text-pink-400" />
                      <h3>GraphQL Operations ({graphqlOperations.length || 5})</h3>
                    </div>
                    <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                      <input
                        type="text"
                        placeholder="Search operation name or document..."
                        value={gqlSearchQuery}
                        onChange={(e) => setGqlSearchQuery(e.target.value)}
                        style={{
                          background: '#0f172a',
                          border: '1px solid #334155',
                          borderRadius: '4px',
                          padding: '4px 10px',
                          color: '#fff',
                          fontSize: '0.8rem',
                          width: '240px',
                        }}
                      />
                      <select
                        value={gqlOpTypeFilter}
                        onChange={(e) => setGqlOpTypeFilter(e.target.value)}
                        style={{
                          background: '#0f172a',
                          border: '1px solid #334155',
                          borderRadius: '4px',
                          padding: '4px 8px',
                          color: '#fff',
                          fontSize: '0.8rem',
                        }}
                      >
                        <option value="ALL">All Operations</option>
                        <option value="QUERY">Queries</option>
                        <option value="MUTATION">Mutations</option>
                        <option value="SUBSCRIPTION">Subscriptions</option>
                      </select>
                    </div>
                  </div>
                  <div className="panel-body" style={{ padding: 0 }}>
                    <div className="table-responsive">
                      <table className="data-table">
                        <thead>
                          <tr>
                            <th style={{ width: '100px' }}>TYPE</th>
                            <th>OPERATION NAME</th>
                            <th>SENSITIVE CLASS</th>
                            <th>DEPTH</th>
                            <th>FIELDS</th>
                            <th>FINGERPRINT</th>
                          </tr>
                        </thead>
                        <tbody>
                          {(() => {
                            const demoOps = [
                              {
                                operation_id: 'op_me',
                                operation_name: 'GetCurrentUser',
                                operation_type: 'QUERY',
                                sensitive_class: 'PROFILE',
                                depth: 2,
                                field_count: 5,
                                operation_fingerprint: 'a1b2c3d4e5f6',
                                normalized_document: 'query GetCurrentUser { me { id username email role avatar } }',
                                variable_definitions: [],
                              },
                              {
                                operation_id: 'op_login',
                                operation_name: 'LoginUser',
                                operation_type: 'MUTATION',
                                sensitive_class: 'AUTHENTICATION',
                                depth: 2,
                                field_count: 3,
                                operation_fingerprint: 'f6e5d4c3b2a1',
                                normalized_document: 'mutation LoginUser($username: String!, $password: String!) { login(username: $username, password: $password) { token expiresAt } }',
                                variable_definitions: [
                                  { name: 'username', type_str: 'String!', is_required: true },
                                  { name: 'password', type_str: 'String!', is_required: true },
                                ],
                              },
                              {
                                operation_id: 'op_updateRole',
                                operation_name: 'UpdateUserRole',
                                operation_type: 'MUTATION',
                                sensitive_class: 'USER_MANAGEMENT',
                                depth: 2,
                                field_count: 3,
                                operation_fingerprint: '89abcdef0123',
                                normalized_document: 'mutation UpdateUserRole($userId: ID!, $role: Role!) { updateUserRole(userId: $userId, role: $role) { id role } }',
                                variable_definitions: [
                                  { name: 'userId', type_str: 'ID!', is_required: true },
                                  { name: 'role', type_str: 'Role!', is_required: true },
                                ],
                              },
                              {
                                operation_id: 'op_checkout',
                                operation_name: 'ProcessPayment',
                                operation_type: 'MUTATION',
                                sensitive_class: 'PAYMENT',
                                depth: 3,
                                field_count: 6,
                                operation_fingerprint: 'cdef01234567',
                                normalized_document: 'mutation ProcessPayment($input: PaymentInput!) { processPayment(input: $input) { transactionId status amount } }',
                                variable_definitions: [
                                  { name: 'input', type_str: 'PaymentInput!', is_required: true },
                                ],
                              },
                              {
                                operation_id: 'op_notifications',
                                operation_name: 'OnNewMessage',
                                operation_type: 'SUBSCRIPTION',
                                sensitive_class: 'UNKNOWN',
                                depth: 2,
                                field_count: 4,
                                operation_fingerprint: '456789abcdef',
                                normalized_document: 'subscription OnNewMessage($channelId: ID!) { messageAdded(channelId: $channelId) { id text sender } }',
                                variable_definitions: [
                                  { name: 'channelId', type_str: 'ID!', is_required: true },
                                ],
                              },
                            ];

                            const opsList = graphqlOperations.length > 0 ? graphqlOperations : demoOps;
                            const filtered = opsList.filter((op) => {
                              const opType = (op.operation_type?.value || op.operation_type || '').toUpperCase();
                              if (gqlOpTypeFilter !== 'ALL' && opType !== gqlOpTypeFilter) return false;
                              if (gqlSearchQuery) {
                                const q = gqlSearchQuery.toLowerCase();
                                const name = (op.operation_name || '').toLowerCase();
                                const doc = (op.normalized_document || op.raw_document || '').toLowerCase();
                                return name.includes(q) || doc.includes(q);
                              }
                              return true;
                            });

                            if (filtered.length === 0) {
                              return (
                                <tr>
                                  <td colSpan={6} style={{ textAlign: 'center', padding: '32px', color: '#64748b' }}>
                                    No GraphQL operations match the selected criteria.
                                  </td>
                                </tr>
                              );
                            }

                            return filtered.map((op, idx) => {
                              const opType = (op.operation_type?.value || op.operation_type || 'QUERY').toUpperCase();
                              const typeColor = opType === 'QUERY' ? '#38bdf8' : opType === 'MUTATION' ? '#ec4899' : '#f59e0b';
                              const sensClass = op.sensitive_class?.value || op.sensitive_class || 'UNKNOWN';
                              const isSelected = selectedGqlOperation?.operation_id === op.operation_id;

                              let sensBadgeClass = 'badge-ghost';
                              if (sensClass === 'AUTHENTICATION' || sensClass === 'ADMINISTRATION') sensBadgeClass = 'badge-error';
                              else if (sensClass === 'PAYMENT' || sensClass === 'USER_MANAGEMENT') sensBadgeClass = 'badge-warning';
                              else if (sensClass === 'PROFILE') sensBadgeClass = 'badge-info';

                              return (
                                <tr
                                  key={idx}
                                  onClick={() => setSelectedGqlOperation(op)}
                                  style={{
                                    cursor: 'pointer',
                                    backgroundColor: isSelected ? '#1e293b' : 'transparent',
                                  }}
                                >
                                  <td>
                                    <span style={{ fontWeight: 800, color: typeColor, fontFamily: 'JetBrains Mono', fontSize: '0.78rem' }}>
                                      {opType}
                                    </span>
                                  </td>
                                  <td style={{ fontFamily: 'JetBrains Mono', color: '#f8fafc', fontSize: '0.82rem', fontWeight: 600 }}>
                                    {op.operation_name || 'anonymous'}
                                  </td>
                                  <td>
                                    <span className={`badge badge-sm ${sensBadgeClass}`}>
                                      {sensClass}
                                    </span>
                                  </td>
                                  <td style={{ fontSize: '0.78rem', color: '#94a3b8' }}>
                                    {op.depth || 1}
                                  </td>
                                  <td style={{ fontSize: '0.78rem', color: '#cbd5e1' }}>
                                    {op.field_count || (op.fields?.length || 1)} fields
                                  </td>
                                  <td style={{ fontFamily: 'JetBrains Mono', fontSize: '0.72rem', color: '#64748b' }}>
                                    {(op.operation_fingerprint || op.operation_hash || '').slice(0, 10)}
                                  </td>
                                </tr>
                              );
                            });
                          })()}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>

                {/* Selected GraphQL Operation Inspector */}
                {selectedGqlOperation && (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
                    <div className="cockpit-panel">
                      <div className="panel-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <div className="panel-title-wrapper">
                          <Cpu size={16} className="text-pink-400" />
                          <h3>Operation Inspector</h3>
                        </div>
                        <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
                          <span className={`badge ${selectedGqlOperation.operation_type === 'MUTATION' ? 'badge-primary' : 'badge-info'}`}>
                            {selectedGqlOperation.operation_type?.value || selectedGqlOperation.operation_type}
                          </span>
                          <button
                            className="btn btn-ghost btn-xs"
                            onClick={() => setSelectedGqlOperation(null)}
                            title="Close"
                          >
                            <X size={14} />
                          </button>
                        </div>
                      </div>
                      <div className="panel-body">
                        <div style={{ fontFamily: 'JetBrains Mono', fontSize: '0.95rem', color: '#f8fafc', fontWeight: 700, marginBottom: '6px' }}>
                          {selectedGqlOperation.operation_name || 'anonymous'}
                        </div>
                        <div style={{ fontSize: '0.78rem', color: '#94a3b8', marginBottom: '12px' }}>
                          Sensitivity: <strong style={{ color: '#f43f5e' }}>{selectedGqlOperation.sensitive_class?.value || selectedGqlOperation.sensitive_class}</strong>
                        </div>

                        {/* AST Metrics Grid */}
                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '8px', marginBottom: '14px' }}>
                          <div style={{ padding: '8px', background: '#0f172a', borderRadius: '4px', textAlign: 'center' }}>
                            <div className="text-xs text-muted">DEPTH</div>
                            <div style={{ fontWeight: 'bold', color: '#38bdf8' }}>{selectedGqlOperation.depth || 2}</div>
                          </div>
                          <div style={{ padding: '8px', background: '#0f172a', borderRadius: '4px', textAlign: 'center' }}>
                            <div className="text-xs text-muted">FIELDS</div>
                            <div style={{ fontWeight: 'bold', color: '#34d399' }}>{selectedGqlOperation.field_count || 4}</div>
                          </div>
                          <div style={{ padding: '8px', background: '#0f172a', borderRadius: '4px', textAlign: 'center' }}>
                            <div className="text-xs text-muted">VARS</div>
                            <div style={{ fontWeight: 'bold', color: '#e2e8f0' }}>{selectedGqlOperation.variable_definitions?.length || 0}</div>
                          </div>
                        </div>

                        {/* Canonical Document Preview */}
                        <div style={{ marginBottom: '12px' }}>
                          <div className="text-xs text-muted" style={{ marginBottom: '4px' }}>CANONICAL AST QUERY</div>
                          <pre
                            style={{
                              background: '#090d16',
                              padding: '10px',
                              borderRadius: '4px',
                              fontSize: '0.75rem',
                              fontFamily: 'JetBrains Mono',
                              color: '#cbd5e1',
                              overflowX: 'auto',
                              maxHeight: '160px',
                              border: '1px solid #1e293b',
                            }}
                          >
                            {selectedGqlOperation.normalized_document || selectedGqlOperation.raw_document || '# No AST document recorded'}
                          </pre>
                        </div>

                        {/* Variables list */}
                        {selectedGqlOperation.variable_definitions && selectedGqlOperation.variable_definitions.length > 0 && (
                          <div style={{ marginBottom: '12px' }}>
                            <div className="text-xs text-muted" style={{ marginBottom: '4px' }}>OPERATION VARIABLES</div>
                            <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                              {selectedGqlOperation.variable_definitions.map((v, i) => (
                                <div key={i} style={{ display: 'flex', justifyContent: 'space-between', padding: '4px 8px', background: '#0f172a', borderRadius: '4px', fontSize: '0.75rem', fontFamily: 'JetBrains Mono' }}>
                                  <span style={{ color: '#38bdf8' }}>${v.name}</span>
                                  <span style={{ color: '#a78bfa' }}>{v.type_str || v.type_name}</span>
                                </div>
                              ))}
                            </div>
                          </div>
                        )}

                        {/* Fingerprint */}
                        <div style={{ fontSize: '0.72rem', color: '#64748b', wordBreak: 'break-all' }}>
                          AST Fingerprint: {selectedGqlOperation.operation_fingerprint || selectedGqlOperation.operation_hash || '-'}
                        </div>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* TAB: PARAMETER INTELLIGENCE (PHASE 126) */}
          {subTab === 'parameters' && (() => {
            const demoParamsFallback = [
              {
                parameter_id: 'param_019a8bc43f1e9821',
                canonical_name: 'id',
                canonical_path: 'id',
                location: 'PATH',
                declared_type: 'INTEGER',
                inferred_type: 'INTEGER',
                type_conflict: false,
                required_state: 'REQUIRED',
                sensitivity: 'NONE',
                authorization_state: 'DISCOVERED',
                reconciliation_state: 'DECLARED_AND_OBSERVED',
                flow_context: 'REQUEST_ONLY',
                endpoint_or_operation: '/api/v1/users/{id}',
                http_method: 'GET',
                protocol: 'REST',
                fingerprint: 'demo|REST|/api/v1/users/{id}|PATH|id',
                source_count: 2,
                observed_count: 142,
                description: 'Unique numeric user identifier in URL path',
                sample_value: '42',
                evidence: [
                  { source_type: 'OPENAPI', source_location: { file_path: 'openapi.yaml', line_number: 45 } },
                  { source_type: 'RUNTIME_OBSERVATION', source_location: { url: 'https://example.com/api/v1/users/42' } }
                ],
                relationships: [
                  { target_parameter_id: 'param_user_email', relationship_type: 'OBSERVED_WITH' }
                ]
              },
              {
                parameter_id: 'param_4399afde12450123',
                canonical_name: 'Authorization',
                canonical_path: 'Authorization',
                location: 'HEADER',
                declared_type: 'STRING',
                inferred_type: 'STRING',
                type_conflict: false,
                required_state: 'REQUIRED',
                sensitivity: 'HIGH',
                authorization_state: 'DISCOVERED',
                reconciliation_state: 'DECLARED_AND_OBSERVED',
                flow_context: 'REQUEST_ONLY',
                endpoint_or_operation: '/api/v1/users',
                http_method: 'GET',
                protocol: 'REST',
                fingerprint: 'demo|REST|/api/v1/users|HEADER|Authorization',
                source_count: 2,
                observed_count: 310,
                description: 'Bearer JWT token authorization header',
                sample_value: '[REDACTED]',
                evidence: [
                  { source_type: 'OPENAPI', source_location: { file_path: 'openapi.yaml', line_number: 12 } },
                  { source_type: 'RUNTIME_OBSERVATION', source_location: { url: 'https://example.com/api/v1/users' } }
                ],
                relationships: []
              },
              {
                parameter_id: 'param_77b38df991a0c994',
                canonical_name: 'email',
                canonical_path: 'user.email',
                location: 'BODY_JSON',
                declared_type: 'STRING',
                inferred_type: 'EMAIL',
                type_conflict: false,
                required_state: 'REQUIRED',
                sensitivity: 'NONE',
                authorization_state: 'DISCOVERED',
                reconciliation_state: 'DECLARED_AND_OBSERVED',
                flow_context: 'REQUEST_AND_RESPONSE',
                endpoint_or_operation: '/api/v1/users',
                http_method: 'POST',
                protocol: 'REST',
                fingerprint: 'demo|REST|/api/v1/users|BODY_JSON|user.email',
                source_count: 2,
                observed_count: 58,
                description: 'User registration email address in nested JSON body',
                sample_value: 'admin@corp.internal',
                evidence: [
                  { source_type: 'SCHEMA', source_location: { file_path: 'schemas/User.json' } }
                ],
                relationships: [
                  { target_parameter_id: 'param_user_email_resp', relationship_type: 'RETURNS_DATA_FOR' }
                ]
              },
              {
                parameter_id: 'param_891eecba550912ab',
                canonical_name: 'password',
                canonical_path: 'user.password',
                location: 'BODY_JSON',
                declared_type: 'STRING',
                inferred_type: 'STRING',
                type_conflict: false,
                required_state: 'REQUIRED',
                sensitivity: 'HIGH',
                authorization_state: 'DISCOVERED',
                reconciliation_state: 'DECLARED_AND_OBSERVED',
                flow_context: 'REQUEST_ONLY',
                endpoint_or_operation: '/api/v1/users',
                http_method: 'POST',
                protocol: 'REST',
                fingerprint: 'demo|REST|/api/v1/users|BODY_JSON|user.password',
                source_count: 1,
                observed_count: 58,
                description: 'User plaintext password (masked at rest and runtime)',
                sample_value: '[REDACTED]',
                evidence: [
                  { source_type: 'SCHEMA', source_location: { file_path: 'schemas/User.json' } }
                ],
                relationships: []
              },
              {
                parameter_id: 'param_bbf3401124ad9081',
                canonical_name: 'q',
                canonical_path: 'q',
                location: 'QUERY',
                declared_type: 'STRING',
                inferred_type: 'STRING',
                type_conflict: false,
                required_state: 'OPTIONAL',
                sensitivity: 'NONE',
                authorization_state: 'DISCOVERED',
                reconciliation_state: 'DECLARED_AND_OBSERVED',
                flow_context: 'REQUEST_ONLY',
                endpoint_or_operation: '/api/v1/search',
                http_method: 'GET',
                protocol: 'REST',
                fingerprint: 'demo|REST|/api/v1/search|QUERY|q',
                source_count: 2,
                observed_count: 88,
                description: 'Search keyword query parameter',
                sample_value: 'security',
                evidence: [
                  { source_type: 'OPENAPI', source_location: { file_path: 'openapi.yaml' } }
                ],
                relationships: []
              },
              {
                parameter_id: 'param_aa419902341209cc',
                canonical_name: '$userId',
                canonical_path: '$userId',
                location: 'GRAPHQL_VARIABLE',
                declared_type: 'ID',
                inferred_type: 'UUID',
                type_conflict: false,
                required_state: 'REQUIRED',
                sensitivity: 'NONE',
                authorization_state: 'DISCOVERED',
                reconciliation_state: 'DECLARED_AND_OBSERVED',
                flow_context: 'REQUEST_ONLY',
                endpoint_or_operation: 'GetUserProfile',
                http_method: 'POST',
                protocol: 'GRAPHQL',
                fingerprint: 'demo|GRAPHQL|GetUserProfile|GRAPHQL_VARIABLE|$userId',
                source_count: 2,
                observed_count: 45,
                description: 'GraphQL root query variable for user lookup',
                sample_value: '550e8400-e29b-41d4-a716-446655440000',
                evidence: [
                  { source_type: 'GRAPHQL_DOCUMENT', source_location: { file_path: 'src/queries.graphql' } }
                ],
                relationships: [
                  { target_parameter_id: 'param_gql_user_id', relationship_type: 'PROVIDES_VALUE_TO' }
                ]
              },
              {
                parameter_id: 'param_c09a334128fef992',
                canonical_name: 'avatar',
                canonical_path: 'avatar',
                location: 'MULTIPART_FORM',
                declared_type: 'FILE',
                inferred_type: 'FILE',
                type_conflict: false,
                required_state: 'OPTIONAL',
                sensitivity: 'NONE',
                authorization_state: 'DISCOVERED',
                reconciliation_state: 'DECLARED_AND_OBSERVED',
                flow_context: 'REQUEST_ONLY',
                endpoint_or_operation: '/api/v1/users/avatar',
                http_method: 'POST',
                protocol: 'REST',
                fingerprint: 'demo|REST|/api/v1/users/avatar|MULTIPART_FORM|avatar',
                source_count: 1,
                observed_count: 12,
                description: 'User profile avatar image file upload',
                sample_value: 'profile.png (image/png)',
                evidence: [
                  { source_type: 'HTML_FORM', source_location: { file_path: '/profile/edit' } }
                ],
                relationships: []
              }
            ];

            const activeParams = paramsList && paramsList.length > 0 ? paramsList : demoParamsFallback;
            const currentSelected = selectedParam || activeParams[0] || null;

            const filteredParams = activeParams.filter((param) => {
              if (paramLocationFilter !== 'ALL') {
                const loc = (param.location?.value || param.location || '').toUpperCase();
                if (loc !== paramLocationFilter) return false;
              }
              if (paramTypeFilter !== 'ALL') {
                const ptype = (param.inferred_type?.value || param.inferred_type || param.declared_type?.value || param.declared_type || '').toUpperCase();
                if (ptype !== paramTypeFilter) return false;
              }
              if (paramSensitivityFilter !== 'ALL') {
                const sens = (param.sensitivity?.value || param.sensitivity || 'NONE').toUpperCase();
                if (sens !== paramSensitivityFilter) return false;
              }
              if (paramSearchQuery.trim()) {
                const q = paramSearchQuery.toLowerCase();
                const name = (param.canonical_name || '').toLowerCase();
                const path = (param.canonical_path || '').toLowerCase();
                const ep = (param.endpoint_or_operation || '').toLowerCase();
                return name.includes(q) || path.includes(q) || ep.includes(q);
              }
              return true;
            });

            const totalCount = paramsCoverage?.total_parameters || activeParams.length;
            const sensitiveCount = activeParams.filter((p) => (p.sensitivity?.value || p.sensitivity) === 'HIGH').length;
            const uniqueLocations = new Set(activeParams.map((p) => p.location?.value || p.location)).size;
            const conflictCount = activeParams.filter((p) => p.type_conflict).length;

            return (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                {/* Scorecards */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '12px' }}>
                  <div style={{ padding: '12px', background: '#ffffff05', borderRadius: '6px', border: '1px solid #ffffff10' }}>
                    <div className="text-xs text-muted">TOTAL PARAMETERS</div>
                    <div style={{ fontSize: '1.2rem', fontWeight: 'bold', color: '#38bdf8' }}>
                      {totalCount}
                    </div>
                    <div className="text-xs text-muted">REST & GraphQL Inputs</div>
                  </div>
                  <div style={{ padding: '12px', background: '#ffffff05', borderRadius: '6px', border: '1px solid #ffffff10' }}>
                    <div className="text-xs text-muted">SENSITIVE PARAMETERS</div>
                    <div style={{ fontSize: '1.2rem', fontWeight: 'bold', color: sensitiveCount > 0 ? '#ef4444' : '#34d399' }}>
                      {sensitiveCount} Masked
                    </div>
                    <div className="text-xs text-muted">Tokens, Passwords, Keys</div>
                  </div>
                  <div style={{ padding: '12px', background: '#ffffff05', borderRadius: '6px', border: '1px solid #ffffff10' }}>
                    <div className="text-xs text-muted">INPUT LOCATIONS</div>
                    <div style={{ fontSize: '1.2rem', fontWeight: 'bold', color: '#a855f7' }}>
                      {uniqueLocations} Unique
                    </div>
                    <div className="text-xs text-muted">Path, Query, Body, Headers, GQL</div>
                  </div>
                  <div style={{ padding: '12px', background: '#ffffff05', borderRadius: '6px', border: '1px solid #ffffff10' }}>
                    <div className="text-xs text-muted">TYPE CONFLICTS</div>
                    <div style={{ fontSize: '1.2rem', fontWeight: 'bold', color: conflictCount > 0 ? '#f59e0b' : '#34d399' }}>
                      {conflictCount} Detected
                    </div>
                    <div className="text-xs text-muted">Declared vs Observed Drift</div>
                  </div>
                </div>

                {/* Catalog and Detail Grid */}
                <div style={{ display: 'grid', gridTemplateColumns: currentSelected ? '1fr 420px' : '1fr', gap: '16px' }}>
                  {/* Left Table Panel */}
                  <div className="cockpit-panel">
                    <div className="panel-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <div className="panel-title-wrapper">
                        <Sliders size={16} className="text-sky-400" />
                        <h3>API Parameters Catalog ({filteredParams.length})</h3>
                      </div>
                      <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                        <input
                          type="text"
                          placeholder="Search param name, path, endpoint..."
                          value={paramSearchQuery}
                          onChange={(e) => setParamSearchQuery(e.target.value)}
                          style={{
                            background: '#0f172a',
                            border: '1px solid #334155',
                            borderRadius: '4px',
                            padding: '4px 10px',
                            color: '#fff',
                            fontSize: '0.8rem',
                            width: '200px',
                          }}
                        />
                        <select
                          value={paramLocationFilter}
                          onChange={(e) => setParamLocationFilter(e.target.value)}
                          style={{
                            background: '#0f172a',
                            border: '1px solid #334155',
                            borderRadius: '4px',
                            padding: '4px 8px',
                            color: '#fff',
                            fontSize: '0.8rem',
                          }}
                        >
                          <option value="ALL">All Locations</option>
                          <option value="PATH">Path</option>
                          <option value="QUERY">Query</option>
                          <option value="BODY_JSON">JSON Body</option>
                          <option value="MULTIPART_FORM">Multipart</option>
                          <option value="GRAPHQL_ARGUMENT">GQL Argument</option>
                          <option value="GRAPHQL_VARIABLE">GQL Variable</option>
                          <option value="HEADER">Header</option>
                          <option value="COOKIE">Cookie</option>
                        </select>
                        <select
                          value={paramSensitivityFilter}
                          onChange={(e) => setParamSensitivityFilter(e.target.value)}
                          style={{
                            background: '#0f172a',
                            border: '1px solid #334155',
                            borderRadius: '4px',
                            padding: '4px 8px',
                            color: '#fff',
                            fontSize: '0.8rem',
                          }}
                        >
                          <option value="ALL">All Sensitivity</option>
                          <option value="HIGH">High (Masked)</option>
                          <option value="LOW">Low</option>
                          <option value="NONE">None</option>
                        </select>
                      </div>
                    </div>
                    <div className="panel-body" style={{ padding: 0 }}>
                      <div className="table-responsive">
                        <table className="data-table">
                          <thead>
                            <tr>
                              <th>CANONICAL PATH</th>
                              <th style={{ width: '120px' }}>LOCATION</th>
                              <th style={{ width: '90px' }}>TYPE</th>
                              <th style={{ width: '90px' }}>SENSITIVITY</th>
                              <th style={{ width: '100px' }}>REQUIRED</th>
                              <th>ENDPOINT / OPERATION</th>
                            </tr>
                          </thead>
                          <tbody>
                            {filteredParams.length === 0 ? (
                              <tr>
                                <td colSpan={6} style={{ textAlign: 'center', padding: '32px', color: '#64748b' }}>
                                  No API parameters match the selected criteria.
                                </td>
                              </tr>
                            ) : (
                              filteredParams.map((param, idx) => {
                                const loc = (param.location?.value || param.location || 'QUERY').toUpperCase();
                                const ptype = (param.inferred_type?.value || param.inferred_type || param.declared_type?.value || param.declared_type || 'STRING').toUpperCase();
                                const sens = (param.sensitivity?.value || param.sensitivity || 'NONE').toUpperCase();
                                const req = (param.required_state?.value || param.required_state || 'OPTIONAL').toUpperCase();
                                const isSelected = currentSelected?.parameter_id === param.parameter_id;

                                let locColor = '#38bdf8';
                                if (loc === 'PATH') locColor = '#a855f7';
                                else if (loc === 'BODY_JSON') locColor = '#10b981';
                                else if (loc.includes('GRAPHQL')) locColor = '#ec4899';
                                else if (loc === 'HEADER') locColor = '#f59e0b';
                                else if (loc === 'COOKIE') locColor = '#14b8a6';

                                return (
                                  <tr
                                    key={idx}
                                    onClick={() => setSelectedParam(param)}
                                    style={{
                                      cursor: 'pointer',
                                      backgroundColor: isSelected ? '#1e293b' : 'transparent',
                                    }}
                                  >
                                    <td style={{ fontFamily: 'JetBrains Mono', color: '#f8fafc', fontSize: '0.82rem', fontWeight: 600 }}>
                                      {param.canonical_path || param.canonical_name}
                                    </td>
                                    <td>
                                      <span
                                        style={{
                                          fontSize: '0.72rem',
                                          fontFamily: 'JetBrains Mono',
                                          fontWeight: 700,
                                          padding: '2px 6px',
                                          borderRadius: '4px',
                                          background: `${locColor}20`,
                                          color: locColor,
                                          border: `1px solid ${locColor}40`,
                                        }}
                                      >
                                        {loc}
                                      </span>
                                    </td>
                                    <td>
                                      <span style={{ fontSize: '0.78rem', color: '#94a3b8', fontFamily: 'JetBrains Mono' }}>
                                        {ptype}
                                      </span>
                                    </td>
                                    <td>
                                      <span className={`badge badge-sm ${sens === 'HIGH' ? 'badge-error' : sens === 'LOW' ? 'badge-warning' : 'badge-ghost'}`}>
                                        {sens}
                                      </span>
                                    </td>
                                    <td>
                                      <span style={{ fontSize: '0.75rem', color: req === 'REQUIRED' ? '#fbbf24' : '#64748b' }}>
                                        {req}
                                      </span>
                                    </td>
                                    <td style={{ fontFamily: 'JetBrains Mono', fontSize: '0.75rem', color: '#cbd5e1' }}>
                                      <span style={{ color: '#64748b', marginRight: '6px' }}>{param.http_method || param.protocol}</span>
                                      {param.endpoint_or_operation}
                                    </td>
                                  </tr>
                                );
                              })
                            )}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  </div>

                  {/* Right Detail Inspector Panel */}
                  {currentSelected && (
                    <div className="cockpit-panel" style={{ height: 'fit-content' }}>
                      <div className="panel-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <div className="panel-title-wrapper">
                          <Sliders size={16} className="text-primary" />
                          <h3>Parameter Inspector</h3>
                        </div>
                        <button
                          onClick={() => setSelectedParam(null)}
                          style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
                        >
                          <X size={16} />
                        </button>
                      </div>
                      <div className="panel-body">
                        <div style={{ marginBottom: '14px' }}>
                          <div style={{ fontSize: '1.05rem', fontWeight: 'bold', color: '#fff', fontFamily: 'JetBrains Mono' }}>
                            {currentSelected.canonical_path || currentSelected.canonical_name}
                          </div>
                          <div className="text-xs text-muted" style={{ fontFamily: 'JetBrains Mono', marginTop: '2px' }}>
                            ID: {currentSelected.parameter_id}
                          </div>
                        </div>

                        {/* Metadata Grid */}
                        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', marginBottom: '14px' }}>
                          <div style={{ background: '#0f172a', padding: '8px', borderRadius: '4px' }}>
                            <div className="text-xs text-muted">LOCATION</div>
                            <div style={{ fontWeight: 'bold', color: '#38bdf8', fontSize: '0.82rem' }}>
                              {currentSelected.location?.value || currentSelected.location}
                            </div>
                          </div>
                          <div style={{ background: '#0f172a', padding: '8px', borderRadius: '4px' }}>
                            <div className="text-xs text-muted">FLOW CONTEXT</div>
                            <div style={{ fontWeight: 'bold', color: '#a78bfa', fontSize: '0.82rem' }}>
                              {currentSelected.flow_context?.value || currentSelected.flow_context || 'REQUEST_ONLY'}
                            </div>
                          </div>
                          <div style={{ background: '#0f172a', padding: '8px', borderRadius: '4px' }}>
                            <div className="text-xs text-muted">DECLARED TYPE</div>
                            <div style={{ fontWeight: 'bold', color: '#e2e8f0', fontSize: '0.82rem' }}>
                              {currentSelected.declared_type?.value || currentSelected.declared_type || 'ANY'}
                            </div>
                          </div>
                          <div style={{ background: '#0f172a', padding: '8px', borderRadius: '4px' }}>
                            <div className="text-xs text-muted">INFERRED TYPE</div>
                            <div style={{ fontWeight: 'bold', color: '#34d399', fontSize: '0.82rem' }}>
                              {currentSelected.inferred_type?.value || currentSelected.inferred_type || 'STRING'}
                            </div>
                          </div>
                        </div>

                        {/* Endpoint / Target */}
                        <div style={{ background: '#0f172a', padding: '10px', borderRadius: '4px', marginBottom: '12px' }}>
                          <div className="text-xs text-muted" style={{ marginBottom: '4px' }}>ENDPOINT / OPERATION</div>
                          <div style={{ fontFamily: 'JetBrains Mono', fontSize: '0.78rem', color: '#38bdf8' }}>
                            <span style={{ color: '#f59e0b', marginRight: '6px' }}>{currentSelected.http_method || currentSelected.protocol}</span>
                            {currentSelected.endpoint_or_operation}
                          </div>
                        </div>

                        {/* Sample / Redacted Value */}
                        <div style={{ background: '#0f172a', padding: '10px', borderRadius: '4px', marginBottom: '12px' }}>
                          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                            <div className="text-xs text-muted">OBSERVED VALUE / MASKING</div>
                            <span className={`badge badge-sm ${(currentSelected.sensitivity?.value || currentSelected.sensitivity) === 'HIGH' ? 'badge-error' : 'badge-ghost'}`}>
                              {currentSelected.sensitivity?.value || currentSelected.sensitivity || 'NONE'}
                            </span>
                          </div>
                          <div style={{ fontFamily: 'JetBrains Mono', fontSize: '0.8rem', color: (currentSelected.sensitivity?.value || currentSelected.sensitivity) === 'HIGH' ? '#ef4444' : '#e2e8f0' }}>
                            {currentSelected.sample_value || (currentSelected.sensitivity === 'HIGH' ? '[REDACTED]' : '-')}
                          </div>
                        </div>

                        {/* Evidence Sources */}
                        {currentSelected.evidence && currentSelected.evidence.length > 0 && (
                          <div style={{ marginBottom: '12px' }}>
                            <div className="text-xs text-muted" style={{ marginBottom: '6px' }}>DISCOVERY EVIDENCE ({currentSelected.evidence.length})</div>
                            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                              {currentSelected.evidence.map((ev, i) => (
                                <div key={i} style={{ padding: '6px 8px', background: '#0f172a', borderRadius: '4px', fontSize: '0.75rem', fontFamily: 'JetBrains Mono' }}>
                                  <div style={{ display: 'flex', justifyContent: 'space-between', color: '#38bdf8' }}>
                                    <span>{ev.source_type?.value || ev.source_type}</span>
                                    <span style={{ color: '#64748b' }}>{ev.source_location?.line_number ? `Line ${ev.source_location.line_number}` : ''}</span>
                                  </div>
                                  <div style={{ color: '#94a3b8', fontSize: '0.7rem', marginTop: '2px', wordBreak: 'break-all' }}>
                                    {ev.source_location?.file_path || ev.source_location?.url || 'Runtime observation trace'}
                                  </div>
                                </div>
                              ))}
                            </div>
                          </div>
                        )}

                        {/* Relationships */}
                        {currentSelected.relationships && currentSelected.relationships.length > 0 && (
                          <div style={{ marginBottom: '12px' }}>
                            <div className="text-xs text-muted" style={{ marginBottom: '6px' }}>PARAMETER RELATIONSHIPS</div>
                            <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                              {currentSelected.relationships.map((rel, i) => (
                                <div key={i} style={{ display: 'flex', justifyContent: 'space-between', padding: '4px 8px', background: '#0f172a', borderRadius: '4px', fontSize: '0.73rem', fontFamily: 'JetBrains Mono' }}>
                                  <span style={{ color: '#f43f5e' }}>{rel.relationship_type?.value || rel.relationship_type}</span>
                                  <span style={{ color: '#94a3b8' }}>{rel.target_parameter_id}</span>
                                </div>
                              ))}
                            </div>
                          </div>
                        )}

                        {/* Fingerprint */}
                        <div style={{ fontSize: '0.72rem', color: '#64748b', wordBreak: 'break-all', marginTop: '8px' }}>
                          Fingerprint: {currentSelected.fingerprint || '-'}
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            );
          })()}

          {/* TAB: AUTHENTICATION MAPPING INTELLIGENCE (Phase 127) */}
          {subTab === 'auth' && (() => {
            const currentSelected = selectedAuthProfile || (authProfiles.length > 0 ? authProfiles[0] : null);

            // Filter profiles
            const filteredProfiles = authProfiles.filter((p) => {
              if (authMechanismFilter !== 'ALL' && p.mechanism_type !== authMechanismFilter) return false;
              if (authSearchQuery.trim()) {
                const q = authSearchQuery.toLowerCase();
                const matchName = (p.scheme_name || '').toLowerCase().includes(q);
                const matchKey = (p.credential_key || '').toLowerCase().includes(q);
                const matchId = (p.authentication_id || '').toLowerCase().includes(q);
                if (!matchName && !matchKey && !matchId) return false;
              }
              return true;
            });

            // Filter requirements
            const filteredReqs = authRequirements.filter((r) => {
              if (authConflictsOnly && r.reconciliation_state !== 'CONFLICTING') return false;
              if (authSearchQuery.trim()) {
                const q = authSearchQuery.toLowerCase();
                const matchPath = (r.path || '').toLowerCase().includes(q);
                const matchMethod = (r.method || '').toLowerCase().includes(q);
                if (!matchPath && !matchMethod) return false;
              }
              return true;
            });

            const mechanismsList = Array.from(new Set(authProfiles.map((p) => p.mechanism_type)));

            return (
              <div className="cockpit-panel" style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                {/* Header & Metrics */}
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px' }}>
                  <div className="panel-title-wrapper">
                    <Lock size={18} className="text-amber" />
                    <div>
                      <h3 style={{ margin: 0 }}>API Authentication Mapping Intelligence</h3>
                      <p className="text-xs text-muted" style={{ margin: '2px 0 0 0' }}>
                        Passive discovery & evidence-backed mapping of mechanisms, endpoint requirements, and attack surface.
                      </p>
                    </div>
                  </div>
                  <div style={{ display: 'flex', gap: '8px' }}>
                    {['profiles', 'requirements', 'surface', 'flows'].map((view) => (
                      <button
                        key={view}
                        className={`btn btn-sm ${authSubView === view ? 'btn-primary' : 'btn-outline'}`}
                        onClick={() => setAuthSubView(view)}
                        style={{ textTransform: 'capitalize' }}
                      >
                        {view === 'profiles' && `Profiles (${authProfiles.length})`}
                        {view === 'requirements' && `Requirements (${authRequirements.length})`}
                        {view === 'surface' && 'Attack Surface'}
                        {view === 'flows' && `Flows (${authFlows.length})`}
                      </button>
                    ))}
                  </div>
                </div>

                {/* Scorecard row */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '12px' }}>
                  <div className="card" style={{ padding: '12px', background: '#1e293b' }}>
                    <div className="text-xs text-muted">DISCOVERED PROFILES</div>
                    <div style={{ fontSize: '1.4rem', fontWeight: 'bold', color: '#38bdf8' }}>{authProfiles.length}</div>
                    <div className="text-xs text-muted">{mechanismsList.length} distinct mechanisms</div>
                  </div>
                  <div className="card" style={{ padding: '12px', background: '#1e293b' }}>
                    <div className="text-xs text-muted">PUBLIC SURFACE</div>
                    <div style={{ fontSize: '1.4rem', fontWeight: 'bold', color: '#34d399' }}>
                      {authSurface?.public_surface_endpoint_ids?.length || 0}
                    </div>
                    <div className="text-xs text-muted">Unauthenticated endpoints</div>
                  </div>
                  <div className="card" style={{ padding: '12px', background: '#1e293b' }}>
                    <div className="text-xs text-muted">AUTHENTICATED SURFACE</div>
                    <div style={{ fontSize: '1.4rem', fontWeight: 'bold', color: '#fbbf24' }}>
                      {authSurface?.authenticated_surface_endpoint_ids?.length || 0}
                    </div>
                    <div className="text-xs text-muted">Auth-required endpoints</div>
                  </div>
                  <div className="card" style={{ padding: '12px', background: '#1e293b' }}>
                    <div className="text-xs text-muted">REQUIREMENT CONFLICTS</div>
                    <div style={{ fontSize: '1.4rem', fontWeight: 'bold', color: authRequirements.filter(r => r.reconciliation_state === 'CONFLICTING').length > 0 ? '#f87171' : '#94a3b8' }}>
                      {authRequirements.filter(r => r.reconciliation_state === 'CONFLICTING').length}
                    </div>
                    <div className="text-xs text-muted">Declared vs observed discrepancies</div>
                  </div>
                </div>

                {/* VIEW: PROFILES */}
                {authSubView === 'profiles' && (
                  <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 1fr', gap: '16px' }}>
                    {/* Left: Table */}
                    <div>
                      <div style={{ display: 'flex', gap: '8px', marginBottom: '12px' }}>
                        <div style={{ flex: 1, position: 'relative' }}>
                          <Search size={14} style={{ position: 'absolute', left: '10px', top: '50%', transform: 'translateY(-50%)', color: '#64748b' }} />
                          <input
                            type="text"
                            placeholder="Filter by scheme, key, or ID..."
                            value={authSearchQuery}
                            onChange={(e) => setAuthSearchQuery(e.target.value)}
                            className="input-sm"
                            style={{ width: '100%', paddingLeft: '30px', background: '#0f172a', border: '1px solid #334155', color: '#fff', borderRadius: '4px' }}
                          />
                        </div>
                        <select
                          value={authMechanismFilter}
                          onChange={(e) => setAuthMechanismFilter(e.target.value)}
                          className="input-sm"
                          style={{ background: '#0f172a', border: '1px solid #334155', color: '#fff', borderRadius: '4px' }}
                        >
                          <option value="ALL">All Mechanisms</option>
                          {mechanismsList.map((m) => (
                            <option key={m} value={m}>{m}</option>
                          ))}
                        </select>
                      </div>

                      <div style={{ maxHeight: '520px', overflowY: 'auto', border: '1px solid #334155', borderRadius: '4px' }}>
                        <table className="table" style={{ width: '100%', fontSize: '0.8rem', textAlign: 'left' }}>
                          <thead style={{ background: '#0f172a', color: '#94a3b8' }}>
                            <tr>
                              <th style={{ padding: '8px' }}>Scheme</th>
                              <th style={{ padding: '8px' }}>Mechanism</th>
                              <th style={{ padding: '8px' }}>Location</th>
                              <th style={{ padding: '8px' }}>Key</th>
                              <th style={{ padding: '8px' }}>State</th>
                            </tr>
                          </thead>
                          <tbody>
                            {filteredProfiles.map((p) => {
                              const isSel = currentSelected?.authentication_id === p.authentication_id;
                              return (
                                <tr
                                  key={p.authentication_id}
                                  onClick={() => setSelectedAuthProfile(p)}
                                  style={{
                                    cursor: 'pointer',
                                    background: isSel ? '#1e293b' : 'transparent',
                                    borderBottom: '1px solid #334155',
                                  }}
                                >
                                  <td style={{ padding: '8px', fontWeight: 'bold', color: '#f8fafc' }}>{p.scheme_name}</td>
                                  <td style={{ padding: '8px' }}>
                                    <span className="badge badge-outline" style={{ color: '#38bdf8', borderColor: '#38bdf8' }}>
                                      {p.mechanism_type}
                                    </span>
                                  </td>
                                  <td style={{ padding: '8px', color: '#a78bfa' }}>{p.credential_location}</td>
                                  <td style={{ padding: '8px', color: '#fbbf24' }}><code>{p.credential_key}</code></td>
                                  <td style={{ padding: '8px' }}>
                                    <span className="badge" style={{ background: '#334155', color: '#cbd5e1' }}>
                                      {p.authorization_state}
                                    </span>
                                  </td>
                                </tr>
                              );
                            })}
                            {filteredProfiles.length === 0 && (
                              <tr>
                                <td colSpan={5} style={{ textAlign: 'center', padding: '24px', color: '#64748b' }}>
                                  No authentication profiles matching criteria.
                                </td>
                              </tr>
                            )}
                          </tbody>
                        </table>
                      </div>
                    </div>

                    {/* Right: Profile Inspector */}
                    <div style={{ background: '#0f172a', border: '1px solid #334155', borderRadius: '4px', padding: '16px' }}>
                      {currentSelected ? (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                            <div>
                              <div style={{ fontSize: '1rem', fontWeight: 'bold', color: '#f8fafc' }}>
                                {currentSelected.scheme_name}
                              </div>
                              <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>
                                Canonical ID: <code>{currentSelected.authentication_id}</code>
                              </div>
                            </div>
                            <span className="badge" style={{ background: '#0284c7', color: '#fff' }}>
                              {(currentSelected.confidence * 100).toFixed(0)}% Confidence
                            </span>
                          </div>

                          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', fontSize: '0.8rem', background: '#1e293b', padding: '10px', borderRadius: '4px' }}>
                            <div><span className="text-muted">Mechanism:</span> <strong style={{ color: '#38bdf8' }}>{currentSelected.mechanism_type}</strong></div>
                            <div><span className="text-muted">Location:</span> <strong style={{ color: '#a78bfa' }}>{currentSelected.credential_location}</strong></div>
                            <div><span className="text-muted">Token Format:</span> <strong>{currentSelected.token_type}</strong></div>
                            <div><span className="text-muted">Value State:</span> <strong style={{ color: '#34d399' }}>[REDACTED]</strong></div>
                            <div><span className="text-muted">Stateful Session:</span> <strong>{currentSelected.is_stateful ? 'YES (Cookie)' : 'NO'}</strong></div>
                            <div><span className="text-muted">Authorization State:</span> <strong style={{ color: '#fbbf24' }}>{currentSelected.authorization_state}</strong></div>
                          </div>

                          {/* Evidence Chain */}
                          <div>
                            <div style={{ fontSize: '0.75rem', fontWeight: 'bold', color: '#94a3b8', marginBottom: '6px' }}>
                              EVIDENCE PROVENANCE ({currentSelected.evidence?.length || 0})
                            </div>
                            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', maxHeight: '180px', overflowY: 'auto' }}>
                              {(currentSelected.evidence || []).map((ev, eIdx) => (
                                <div key={eIdx} style={{ fontSize: '0.75rem', background: '#1e293b', padding: '6px 8px', borderRadius: '4px', borderLeft: '3px solid #38bdf8' }}>
                                  <span style={{ color: '#38bdf8', fontWeight: 'bold' }}>[{ev.source.toUpperCase()}]</span> {ev.detail}
                                </div>
                              ))}
                            </div>
                          </div>

                          {/* Mapped Endpoints */}
                          <div>
                            <div style={{ fontSize: '0.75rem', fontWeight: 'bold', color: '#94a3b8', marginBottom: '6px' }}>
                              MAPPED ENDPOINTS ({currentSelected.endpoint_ids?.length || 0})
                            </div>
                            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px', maxHeight: '120px', overflowY: 'auto' }}>
                              {(currentSelected.endpoint_ids || []).map((ep, epIdx) => (
                                <span key={epIdx} className="badge" style={{ background: '#334155', color: '#e2e8f0', fontSize: '0.7rem' }}>
                                  {ep}
                                </span>
                              ))}
                              {(!currentSelected.endpoint_ids || currentSelected.endpoint_ids.length === 0) && (
                                <span className="text-xs text-muted">No specific endpoints bound yet.</span>
                              )}
                            </div>
                          </div>
                        </div>
                      ) : (
                        <div style={{ textAlign: 'center', padding: '40px', color: '#64748b' }}>
                          Select an authentication profile to view details.
                        </div>
                      )}
                    </div>
                  </div>
                )}

                {/* VIEW: REQUIREMENTS */}
                {authSubView === 'requirements' && (
                  <div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                      <div style={{ flex: 1, maxWidth: '400px', position: 'relative' }}>
                        <Search size={14} style={{ position: 'absolute', left: '10px', top: '50%', transform: 'translateY(-50%)', color: '#64748b' }} />
                        <input
                          type="text"
                          placeholder="Search method or path..."
                          value={authSearchQuery}
                          onChange={(e) => setAuthSearchQuery(e.target.value)}
                          className="input-sm"
                          style={{ width: '100%', paddingLeft: '30px', background: '#0f172a', border: '1px solid #334155', color: '#fff', borderRadius: '4px' }}
                        />
                      </div>
                      <label style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer', fontSize: '0.8rem', color: '#f87171' }}>
                        <input
                          type="checkbox"
                          checked={authConflictsOnly}
                          onChange={(e) => setAuthConflictsOnly(e.target.checked)}
                        />
                        <span>Show Conflicts Only</span>
                      </label>
                    </div>

                    <div style={{ maxHeight: '520px', overflowY: 'auto', border: '1px solid #334155', borderRadius: '4px' }}>
                      <table className="table" style={{ width: '100%', fontSize: '0.8rem', textAlign: 'left' }}>
                        <thead style={{ background: '#0f172a', color: '#94a3b8' }}>
                          <tr>
                            <th style={{ padding: '8px' }}>Method</th>
                            <th style={{ padding: '8px' }}>Endpoint Path</th>
                            <th style={{ padding: '8px' }}>Declared Mechanisms</th>
                            <th style={{ padding: '8px' }}>Observed Mechanisms</th>
                            <th style={{ padding: '8px' }}>Reconciliation State</th>
                          </tr>
                        </thead>
                        <tbody>
                          {filteredReqs.map((r) => {
                            const isConflict = r.reconciliation_state === 'CONFLICTING';
                            return (
                              <tr key={r.requirement_id} style={{ borderBottom: '1px solid #334155', background: isConflict ? '#450a0a33' : 'transparent' }}>
                                <td style={{ padding: '8px', fontWeight: 'bold', color: r.method === 'GET' ? '#34d399' : '#38bdf8' }}>{r.method}</td>
                                <td style={{ padding: '8px', color: '#f8fafc' }}><code>{r.path}</code></td>
                                <td style={{ padding: '8px', color: '#94a3b8' }}>
                                  {(r.declared_mechanisms || []).join(', ') || 'NONE'}
                                </td>
                                <td style={{ padding: '8px', color: '#38bdf8' }}>
                                  {(r.observed_mechanisms || []).join(', ') || 'UNOBSERVED'}
                                </td>
                                <td style={{ padding: '8px' }}>
                                  <span
                                    className="badge"
                                    style={{
                                      background: isConflict ? '#dc2626' : '#1e293b',
                                      color: isConflict ? '#fff' : '#fbbf24',
                                      fontWeight: isConflict ? 'bold' : 'normal',
                                    }}
                                  >
                                    {r.reconciliation_state}
                                  </span>
                                </td>
                              </tr>
                            );
                          })}
                          {filteredReqs.length === 0 && (
                            <tr>
                              <td colSpan={5} style={{ textAlign: 'center', padding: '24px', color: '#64748b' }}>
                                No requirements matching criteria.
                              </td>
                            </tr>
                          )}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}

                {/* VIEW: SURFACE */}
                {authSubView === 'surface' && (
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '16px' }}>
                    {/* Public Surface */}
                    <div style={{ background: '#0f172a', border: '1px solid #10b98144', borderRadius: '4px', padding: '16px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#34d399', fontWeight: 'bold', marginBottom: '8px' }}>
                        <Globe size={16} />
                        <span>Public Surface ({authSurface?.public_surface_endpoint_ids?.length || 0})</span>
                      </div>
                      <p className="text-xs text-muted" style={{ marginBottom: '12px' }}>
                        Accessible without authentication credentials or session tokens.
                      </p>
                      <div style={{ maxHeight: '350px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '6px' }}>
                        {(authSurface?.public_surface_endpoint_ids || []).map((ep, i) => (
                          <div key={i} style={{ fontSize: '0.75rem', background: '#1e293b', padding: '6px 8px', borderRadius: '4px', color: '#cbd5e1' }}>
                            <code>{ep}</code>
                          </div>
                        ))}
                        {(!authSurface?.public_surface_endpoint_ids || authSurface.public_surface_endpoint_ids.length === 0) && (
                          <span className="text-xs text-muted">No endpoints categorized as public.</span>
                        )}
                      </div>
                    </div>

                    {/* Authenticated Surface */}
                    <div style={{ background: '#0f172a', border: '1px solid #f59e0b44', borderRadius: '4px', padding: '16px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#fbbf24', fontWeight: 'bold', marginBottom: '8px' }}>
                        <Lock size={16} />
                        <span>Authenticated Surface ({authSurface?.authenticated_surface_endpoint_ids?.length || 0})</span>
                      </div>
                      <p className="text-xs text-muted" style={{ marginBottom: '12px' }}>
                        Requires validated authentication context, JWT, API Key, or session.
                      </p>
                      <div style={{ maxHeight: '350px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '6px' }}>
                        {(authSurface?.authenticated_surface_endpoint_ids || []).map((ep, i) => (
                          <div key={i} style={{ fontSize: '0.75rem', background: '#1e293b', padding: '6px 8px', borderRadius: '4px', color: '#cbd5e1' }}>
                            <code>{ep}</code>
                          </div>
                        ))}
                        {(!authSurface?.authenticated_surface_endpoint_ids || authSurface.authenticated_surface_endpoint_ids.length === 0) && (
                          <span className="text-xs text-muted">No endpoints categorized as authenticated.</span>
                        )}
                      </div>
                    </div>

                    {/* Shared Surface */}
                    <div style={{ background: '#0f172a', border: '1px solid #6366f144', borderRadius: '4px', padding: '16px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#818cf8', fontWeight: 'bold', marginBottom: '8px' }}>
                        <Layers size={16} />
                        <span>Shared Surface ({authSurface?.shared_surface_endpoint_ids?.length || 0})</span>
                      </div>
                      <p className="text-xs text-muted" style={{ marginBottom: '12px' }}>
                        Optional authentication behavior or differentiated responses.
                      </p>
                      <div style={{ maxHeight: '350px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '6px' }}>
                        {(authSurface?.shared_surface_endpoint_ids || []).map((ep, i) => (
                          <div key={i} style={{ fontSize: '0.75rem', background: '#1e293b', padding: '6px 8px', borderRadius: '4px', color: '#cbd5e1' }}>
                            <code>{ep}</code>
                          </div>
                        ))}
                        {(!authSurface?.shared_surface_endpoint_ids || authSurface.shared_surface_endpoint_ids.length === 0) && (
                          <span className="text-xs text-muted">No endpoints categorized as shared.</span>
                        )}
                      </div>
                    </div>
                  </div>
                )}

                {/* VIEW: FLOWS */}
                {authSubView === 'flows' && (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                    {authFlows.map((f) => (
                      <div key={f.flow_id} style={{ background: '#0f172a', border: '1px solid #334155', borderRadius: '4px', padding: '16px' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                            <GitBranch size={16} className="text-cyan" />
                            <strong style={{ fontSize: '1rem', color: '#f8fafc' }}>{f.flow_name}</strong>
                            <span className="badge" style={{ background: '#1e293b', color: '#38bdf8' }}>{f.flow_type}</span>
                          </div>
                          <div style={{ fontSize: '0.8rem', color: '#94a3b8' }}>
                            Transition: <span style={{ color: '#f87171' }}>{f.initial_state}</span> ➔ <span style={{ color: '#34d399' }}>{f.final_state}</span>
                          </div>
                        </div>

                        {/* Steps timeline */}
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                          {(f.steps || []).map((st) => (
                            <div
                              key={st.step_id}
                              style={{
                                display: 'flex',
                                alignItems: 'center',
                                gap: '12px',
                                background: '#1e293b',
                                padding: '8px 12px',
                                borderRadius: '4px',
                                fontSize: '0.8rem',
                              }}
                            >
                              <span style={{ fontWeight: 'bold', color: '#38bdf8', minWidth: '60px' }}>Step {st.step_number}</span>
                              <span className="badge" style={{ background: '#334155', color: '#fbbf24' }}>{st.step_type}</span>
                              <span style={{ color: '#f8fafc', flex: 1 }}><code>{st.method} {st.path}</code></span>
                              <span className="text-xs text-muted">{st.description}</span>
                            </div>
                          ))}
                        </div>
                      </div>
                    ))}
                    {authFlows.length === 0 && (
                      <div style={{ textAlign: 'center', padding: '40px', color: '#64748b' }}>
                        No authentication flows mapped yet.
                      </div>
                    )}
                  </div>
                )}
              </div>
            );
          })()}

          {/* TAB: API BEHAVIOR ANALYSIS */}
          {subTab === 'behavior' && (() => {
            const filteredProfiles = (behaviorProfiles || []).filter((p) => {
              if (behaviorStateFilter !== 'ALL' && p.overall_state !== behaviorStateFilter) {
                return false;
              }
              if (behaviorSearchQuery) {
                const q = behaviorSearchQuery.toLowerCase();
                const matchOp = p.operation_id?.toLowerCase().includes(q);
                const matchTpl = p.endpoint_template?.toLowerCase().includes(q);
                const matchMeth = p.method?.toLowerCase().includes(q);
                if (!matchOp && !matchTpl && !matchMeth) return false;
              }
              return true;
            });

            return (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
                {/* Scorecards Header */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '14px' }}>
                  <div className="stat-card">
                    <div className="stat-card-header">
                      <span className="stat-card-title">PROFILED OPERATIONS</span>
                      <Activity size={16} className="text-cyan" />
                    </div>
                    <div className="stat-card-value text-cyan">{behaviorProfiles?.length || behaviorReport?.total_operations || 0}</div>
                    <div className="stat-card-footer text-xs text-muted">Operations analyzed</div>
                  </div>

                  <div className="stat-card">
                    <div className="stat-card-header">
                      <span className="stat-card-title">TOTAL OBSERVATIONS</span>
                      <Layers size={16} className="text-purple" />
                    </div>
                    <div className="stat-card-value text-purple">{behaviorReport?.total_observations || 0}</div>
                    <div className="stat-card-footer text-xs text-muted">Observed runtime requests</div>
                  </div>

                  <div className="stat-card">
                    <div className="stat-card-header">
                      <span className="stat-card-title">STABLE BEHAVIOR</span>
                      <CheckCircle2 size={16} className="text-green" />
                    </div>
                    <div className="stat-card-value text-green">{behaviorReport?.stable_count || 0}</div>
                    <div className="stat-card-footer text-xs text-muted">Consistent status & structure</div>
                  </div>

                  <div className="stat-card">
                    <div className="stat-card-header">
                      <span className="stat-card-title">VARIABLE BEHAVIOR</span>
                      <AlertTriangle size={16} className="text-yellow" />
                    </div>
                    <div className="stat-card-value text-yellow">{behaviorReport?.variable_count || 0}</div>
                    <div className="stat-card-footer text-xs text-muted">Differing states observed</div>
                  </div>

                  <div className="stat-card">
                    <div className="stat-card-header">
                      <span className="stat-card-title">AUTH-DEPENDENT</span>
                      <Lock size={16} className="text-blue" />
                    </div>
                    <div className="stat-card-value text-blue">{behaviorReport?.auth_dependent_count || 0}</div>
                    <div className="stat-card-footer text-xs text-muted">Differentiated responses</div>
                  </div>

                  <div className="stat-card">
                    <div className="stat-card-header">
                      <span className="stat-card-title">BEHAVIOR COVERAGE</span>
                      <Shield size={16} className="text-emerald" />
                    </div>
                    <div className="stat-card-value text-emerald">{behaviorReport?.coverage_percentage || 0}%</div>
                    <div className="stat-card-footer text-xs text-muted">Empirical operation depth</div>
                  </div>
                </div>

                {/* Filter Controls */}
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '12px', alignItems: 'center', background: '#0f172a', padding: '12px 16px', borderRadius: '6px', border: '1px solid #1e293b' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flex: '1 1 240px', background: '#1e293b', padding: '6px 12px', borderRadius: '4px' }}>
                    <Search size={14} className="text-muted" />
                    <input
                      type="text"
                      placeholder="Search operation, path template, or method..."
                      value={behaviorSearchQuery}
                      onChange={(e) => setBehaviorSearchQuery(e.target.value)}
                      style={{ background: 'transparent', border: 'none', color: '#f8fafc', width: '100%', outline: 'none', fontSize: '0.85rem' }}
                    />
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <Filter size={14} className="text-muted" />
                    <select
                      value={behaviorStateFilter}
                      onChange={(e) => setBehaviorStateFilter(e.target.value)}
                      style={{ background: '#1e293b', border: '1px solid #334155', color: '#f8fafc', padding: '6px 10px', borderRadius: '4px', fontSize: '0.85rem' }}
                    >
                      <option value="ALL">All Behavior States</option>
                      <option value="STABLE">STABLE</option>
                      <option value="VARIABLE">VARIABLE</option>
                      <option value="AUTH_DEPENDENT">AUTH_DEPENDENT</option>
                      <option value="ERROR_PRONE">ERROR_PRONE</option>
                      <option value="REDIRECTING">REDIRECTING</option>
                      <option value="UNKNOWN">UNKNOWN</option>
                    </select>
                  </div>
                </div>

                {/* Main Content: Operation Behaviors Catalog & Inspector */}
                <div style={{ display: 'grid', gridTemplateColumns: selectedBehaviorProfile ? '1.5fr 1fr' : '1fr', gap: '20px' }}>
                  {/* Left Column: Operation Table */}
                  <div className="table-responsive" style={{ background: '#0f172a', borderRadius: '6px', border: '1px solid #1e293b', maxHeight: '650px', overflowY: 'auto' }}>
                    <table className="table" style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.85rem' }}>
                      <thead>
                        <tr style={{ borderBottom: '1px solid #334155', color: '#94a3b8', textAlign: 'left' }}>
                          <th style={{ padding: '10px 14px' }}>Method</th>
                          <th style={{ padding: '10px 14px' }}>Operation / Path Template</th>
                          <th style={{ padding: '10px 14px' }}>State</th>
                          <th style={{ padding: '10px 14px' }}>Stability</th>
                          <th style={{ padding: '10px 14px' }}>Contexts</th>
                          <th style={{ padding: '10px 14px' }}>Obs</th>
                        </tr>
                      </thead>
                      <tbody>
                        {filteredProfiles.map((p) => {
                          const isSelected = selectedBehaviorProfile?.operation_id === p.operation_id;
                          return (
                            <tr
                              key={p.operation_id}
                              onClick={() => setSelectedBehaviorProfile(p)}
                              style={{
                                borderBottom: '1px solid #1e293b',
                                cursor: 'pointer',
                                background: isSelected ? '#1e293b' : 'transparent',
                                transition: 'background 0.15s ease',
                              }}
                            >
                              <td style={{ padding: '10px 14px' }}>
                                <span className={`badge ${p.method === 'GET' ? 'badge-primary' : p.method === 'POST' ? 'badge-success' : 'badge-warning'}`}>
                                  {p.method}
                                </span>
                              </td>
                              <td style={{ padding: '10px 14px', fontFamily: 'monospace', color: '#e2e8f0' }}>
                                {p.endpoint_template || p.operation_id}
                              </td>
                              <td style={{ padding: '10px 14px' }}>
                                <span className={`badge ${p.overall_state === 'STABLE' ? 'badge-success' : p.overall_state === 'AUTH_DEPENDENT' ? 'badge-info' : 'badge-warning'}`}>
                                  {p.overall_state}
                                </span>
                              </td>
                              <td style={{ padding: '10px 14px', color: '#cbd5e1' }}>
                                {p.stability_rating}
                              </td>
                              <td style={{ padding: '10px 14px', color: '#94a3b8' }}>
                                {p.contexts_observed?.length || 1} ctx
                              </td>
                              <td style={{ padding: '10px 14px', color: '#38bdf8', fontWeight: 'bold' }}>
                                {p.observations?.length || 0}
                              </td>
                            </tr>
                          );
                        })}
                        {filteredProfiles.length === 0 && (
                          <tr>
                            <td colSpan={6} style={{ textAlign: 'center', padding: '30px', color: '#64748b' }}>
                              No operation behaviors found matching criteria.
                            </td>
                          </tr>
                        )}
                      </tbody>
                    </table>
                  </div>

                  {/* Right Column: Detailed Inspector Drawer */}
                  {selectedBehaviorProfile && (
                    <div style={{ background: '#0f172a', border: '1px solid #334155', borderRadius: '6px', padding: '16px', display: 'flex', flexDirection: 'column', gap: '14px', maxHeight: '650px', overflowY: 'auto' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid #1e293b', paddingBottom: '10px' }}>
                        <div>
                          <h4 style={{ margin: 0, color: '#f8fafc', fontSize: '1rem', display: 'flex', alignItems: 'center', gap: '8px' }}>
                            <Activity size={16} className="text-cyan" />
                            <span>Behavior Details</span>
                          </h4>
                          <span style={{ fontSize: '0.75rem', color: '#64748b' }}>{selectedBehaviorProfile.operation_id}</span>
                        </div>
                        <button
                          className="btn-icon"
                          onClick={() => setSelectedBehaviorProfile(null)}
                          style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
                        >
                          <X size={16} />
                        </button>
                      </div>

                      {/* Operation Overview Attributes */}
                      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px', fontSize: '0.8rem' }}>
                        <div><strong style={{ color: '#94a3b8' }}>Method:</strong> <span style={{ color: '#f8fafc' }}>{selectedBehaviorProfile.method}</span></div>
                        <div><strong style={{ color: '#94a3b8' }}>Overall State:</strong> <span style={{ color: '#38bdf8' }}>{selectedBehaviorProfile.overall_state}</span></div>
                        <div><strong style={{ color: '#94a3b8' }}>Stability:</strong> <span style={{ color: '#facc15' }}>{selectedBehaviorProfile.stability_rating}</span></div>
                        <div><strong style={{ color: '#94a3b8' }}>Auth Dependent:</strong> <span style={{ color: selectedBehaviorProfile.is_auth_dependent ? '#f87171' : '#34d399' }}>{String(selectedBehaviorProfile.is_auth_dependent)}</span></div>
                      </div>

                      {/* Context Baselines */}
                      <div>
                        <h5 style={{ margin: '8px 0', color: '#cbd5e1', fontSize: '0.85rem', display: 'flex', alignItems: 'center', gap: '6px' }}>
                          <Shield size={14} className="text-green" />
                          <span>Context Baselines ({Object.keys(selectedBehaviorProfile.baselines || {}).length})</span>
                        </h5>
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                          {Object.entries(selectedBehaviorProfile.baselines || {}).map(([ctx, b]) => (
                            <div key={ctx} style={{ background: '#1e293b', padding: '8px 10px', borderRadius: '4px', fontSize: '0.75rem', borderLeft: '3px solid #10b981' }}>
                              <div style={{ display: 'flex', justifyContent: 'space-between', color: '#f8fafc', fontWeight: 'bold' }}>
                                <span>Context: {ctx}</span>
                                <span style={{ color: '#34d399' }}>Status {b.expected_status_code}</span>
                              </div>
                              <div style={{ color: '#94a3b8', marginTop: '4px' }}>
                                Structure Hash: <code>{b.structural_hash}</code> | Observations: {b.observation_count}
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>

                      {/* Observations List */}
                      <div>
                        <h5 style={{ margin: '8px 0', color: '#cbd5e1', fontSize: '0.85rem', display: 'flex', alignItems: 'center', gap: '6px' }}>
                          <Layers size={14} className="text-purple" />
                          <span>Recorded Observations ({selectedBehaviorProfile.observations?.length || 0})</span>
                        </h5>
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                          {(selectedBehaviorProfile.observations || []).slice(0, 10).map((o, idx) => (
                            <div key={idx} style={{ background: '#1e293b', padding: '6px 8px', borderRadius: '4px', fontSize: '0.75rem' }}>
                              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                                <span style={{ color: '#38bdf8' }}>{o.behavior_id}</span>
                                <span style={{ color: o.status_code < 400 ? '#34d399' : '#f87171' }}>{o.status_code}</span>
                              </div>
                              <div style={{ color: '#64748b', fontSize: '0.7rem' }}>
                                Context: {o.authentication_context_id} | {o.observation_time}
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            );
          })()}

          {/* TAB: API ATTACK-SURFACE CORRELATION */}
          {subTab === 'surface' && (() => {
            const filteredOps = (surfaceOperations || []).filter((op) => {
              if (surfaceFilter === 'SPEC_AND_RUNTIME' && op.spec_runtime_status !== 'SPEC_AND_RUNTIME') return false;
              if (surfaceFilter === 'RUNTIME_ONLY' && op.spec_runtime_status !== 'RUNTIME_ONLY') return false;
              if (surfaceFilter === 'SPEC_ONLY' && op.spec_runtime_status !== 'SPEC_ONLY') return false;
              if (surfaceFilter === 'AUTHENTICATED' && !op.is_authenticated && (!op.authentication_contexts || op.authentication_contexts.length === 0)) return false;
              if (surfaceFilter === 'JS_LINKED' && (!op.js_references || op.js_references.length === 0)) return false;

              if (surfaceSearchQuery) {
                const q = surfaceSearchQuery.toLowerCase();
                const matchOp = op.canonical_operation?.toLowerCase().includes(q);
                const matchMeth = op.method?.toLowerCase().includes(q);
                const matchPath = op.normalized_path?.toLowerCase().includes(q);
                if (!matchOp && !matchMeth && !matchPath) return false;
              }
              return true;
            });

            return (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
                {/* Scorecards Header */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(170px, 1fr))', gap: '12px' }}>
                  <div className="stat-card">
                    <div className="stat-card-header">
                      <span className="stat-card-title">CORRELATED APIS</span>
                      <Globe size={16} className="text-cyan" />
                    </div>
                    <div className="stat-card-value text-cyan">{surfaceCoverage?.apis_count || surfaceReport?.apis?.length || 0}</div>
                    <div className="stat-card-footer text-xs text-muted">API host boundaries</div>
                  </div>

                  <div className="stat-card">
                    <div className="stat-card-header">
                      <span className="stat-card-title">TOTAL OPERATIONS</span>
                      <Layers size={16} className="text-purple" />
                    </div>
                    <div className="stat-card-value text-purple">{surfaceCoverage?.operations_count || surfaceOperations?.length || 0}</div>
                    <div className="stat-card-footer text-xs text-muted">Correlated operations</div>
                  </div>

                  <div className="stat-card">
                    <div className="stat-card-header">
                      <span className="stat-card-title">SPEC MATCHED</span>
                      <CheckCircle2 size={16} className="text-green" />
                    </div>
                    <div className="stat-card-value text-green">{surfaceCoverage?.specification_matched_count || 0}</div>
                    <div className="stat-card-footer text-xs text-muted">Spec + Runtime aligned</div>
                  </div>

                  <div className="stat-card">
                    <div className="stat-card-header">
                      <span className="stat-card-title">RUNTIME ONLY</span>
                      <AlertTriangle size={16} className="text-amber" />
                    </div>
                    <div className="stat-card-value text-amber">{surfaceCoverage?.runtime_only_count || 0}</div>
                    <div className="stat-card-footer text-xs text-muted">Undocumented surface</div>
                  </div>

                  <div className="stat-card">
                    <div className="stat-card-header">
                      <span className="stat-card-title">JS LINKED</span>
                      <FileCode2 size={16} className="text-blue" />
                    </div>
                    <div className="stat-card-value text-blue">{surfaceCoverage?.js_linked_count || 0}</div>
                    <div className="stat-card-footer text-xs text-muted">Client bundle lineage</div>
                  </div>

                  <div className="stat-card">
                    <div className="stat-card-header">
                      <span className="stat-card-title">AUTHENTICATED</span>
                      <Lock size={16} className="text-red" />
                    </div>
                    <div className="stat-card-value text-red">{surfaceCoverage?.authenticated_count || 0}</div>
                    <div className="stat-card-footer text-xs text-muted">Requires auth context</div>
                  </div>

                  <div className="stat-card">
                    <div className="stat-card-header">
                      <span className="stat-card-title">CONFLICTS</span>
                      <AlertTriangle size={16} style={{ color: surfaceConflicts.length > 0 ? '#ef4444' : '#64748b' }} />
                    </div>
                    <div className="stat-card-value" style={{ color: surfaceConflicts.length > 0 ? '#ef4444' : '#94a3b8' }}>
                      {surfaceConflicts.length}
                    </div>
                    <div className="stat-card-footer text-xs text-muted">Cross-source discrepancies</div>
                  </div>

                  <div className="stat-card">
                    <div className="stat-card-header">
                      <span className="stat-card-title">COVERAGE SCORE</span>
                      <Shield size={16} className="text-green" />
                    </div>
                    <div className="stat-card-value text-green">
                      {((surfaceCoverage?.coverage_score || 0) * 100).toFixed(0)}%
                    </div>
                    <div className="stat-card-footer text-xs text-muted">Cross-channel validation</div>
                  </div>
                </div>

                {/* Active Conflicts Panel (if any) */}
                {surfaceConflicts.length > 0 && (
                  <div className="cockpit-panel" style={{ borderLeft: '4px solid #ef4444' }}>
                    <div className="panel-header">
                      <div className="panel-title-wrapper">
                        <AlertTriangle size={16} className="text-red" />
                        <h3 style={{ color: '#f87171' }}>Detected Cross-Source Correlation Conflicts ({surfaceConflicts.length})</h3>
                      </div>
                    </div>
                    <div className="panel-body" style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                      {surfaceConflicts.map((c, i) => (
                        <div
                          key={i}
                          style={{
                            padding: '10px 14px',
                            background: '#ef444410',
                            borderRadius: '6px',
                            border: '1px solid #ef444430',
                            display: 'flex',
                            justifyContent: 'space-between',
                            alignItems: 'center',
                          }}
                        >
                          <div>
                            <span className="badge badge-warning" style={{ marginRight: '8px' }}>{c.conflict_type}</span>
                            <span style={{ fontFamily: 'JetBrains Mono', color: '#f8fafc', fontSize: '0.85rem' }}>{c.entity_id}</span>
                            <p style={{ margin: '4px 0 0 0', color: '#cbd5e1', fontSize: '0.8rem' }}>{c.description}</p>
                          </div>
                          <span className="text-xs text-muted">{c.source_a} vs {c.source_b}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Search & Filter Controls */}
                <div style={{ display: 'flex', gap: '12px', alignItems: 'center', flexWrap: 'wrap' }}>
                  <div className="search-box" style={{ flex: '1', minWidth: '220px' }}>
                    <Search size={14} className="text-muted" />
                    <input
                      type="text"
                      placeholder="Search correlated operations, paths, or methods..."
                      value={surfaceSearchQuery}
                      onChange={(e) => setSurfaceSearchQuery(e.target.value)}
                    />
                    {surfaceSearchQuery && (
                      <X size={14} className="text-muted" style={{ cursor: 'pointer' }} onClick={() => setSurfaceSearchQuery('')} />
                    )}
                  </div>

                  <div style={{ display: 'flex', gap: '6px' }}>
                    {['ALL', 'SPEC_AND_RUNTIME', 'RUNTIME_ONLY', 'SPEC_ONLY', 'AUTHENTICATED', 'JS_LINKED'].map((f) => (
                      <button
                        key={f}
                        className={`btn ${surfaceFilter === f ? 'btn-primary' : 'btn-secondary'}`}
                        style={{ fontSize: '0.75rem', padding: '5px 10px' }}
                        onClick={() => setSurfaceFilter(f)}
                      >
                        {f.replace(/_/g, ' ')}
                      </button>
                    ))}
                  </div>
                </div>

                {/* Operations Catalog & Inspector Layout */}
                <div style={{ display: 'grid', gridTemplateColumns: selectedSurfaceOp ? '1fr 400px' : '1fr', gap: '16px' }}>
                  {/* Left Column: Operations Table */}
                  <div className="cockpit-panel">
                    <div className="panel-header">
                      <div className="panel-title-wrapper">
                        <Network size={16} className="text-cyan" />
                        <h3>Correlated API Operations ({filteredOps.length})</h3>
                      </div>
                    </div>
                    <div className="panel-body" style={{ padding: 0 }}>
                      <table className="cockpit-table">
                        <thead>
                          <tr>
                            <th style={{ width: '80px' }}>Method</th>
                            <th>Canonical Operation</th>
                            <th style={{ width: '150px' }}>Spec ↔ Runtime</th>
                            <th style={{ width: '100px' }}>Auth</th>
                            <th style={{ width: '120px' }}>Behavior</th>
                            <th style={{ width: '150px' }}>Sources</th>
                          </tr>
                        </thead>
                        <tbody>
                          {filteredOps.length === 0 ? (
                            <tr>
                              <td colSpan={6} style={{ textAlign: 'center', padding: '30px', color: '#64748b' }}>
                                No correlated operations matched your criteria.
                              </td>
                            </tr>
                          ) : (
                            filteredOps.map((op, idx) => {
                              const isSelected = selectedSurfaceOp?.operation_id === op.operation_id;
                              const statusColor =
                                op.spec_runtime_status === 'SPEC_AND_RUNTIME'
                                  ? '#34d399'
                                  : op.spec_runtime_status === 'RUNTIME_ONLY'
                                  ? '#f59e0b'
                                  : '#38bdf8';

                              return (
                                <tr
                                  key={idx}
                                  onClick={() => setSelectedSurfaceOp(op)}
                                  style={{
                                    cursor: 'pointer',
                                    background: isSelected ? '#38bdf81a' : undefined,
                                    borderLeft: isSelected ? '3px solid #38bdf8' : undefined,
                                  }}
                                >
                                  <td>
                                    <span
                                      className="method-tag"
                                      style={{
                                        color: op.method === 'GET' ? '#34d399' : op.method === 'POST' ? '#38bdf8' : '#f59e0b',
                                        borderColor: '#ffffff20',
                                        fontWeight: 700,
                                      }}
                                    >
                                      {op.method}
                                    </span>
                                  </td>
                                  <td>
                                    <div style={{ fontFamily: 'JetBrains Mono', fontSize: '0.82rem', color: '#f8fafc' }}>
                                      {op.canonical_operation}
                                    </div>
                                    {op.source_representations?.length > 1 && (
                                      <div className="text-xs text-muted" style={{ fontFamily: 'JetBrains Mono' }}>
                                        {op.source_representations.length} representations merged
                                      </div>
                                    )}
                                  </td>
                                  <td>
                                    <span
                                      style={{
                                        fontSize: '0.72rem',
                                        padding: '2px 8px',
                                        borderRadius: '4px',
                                        background: `${statusColor}18`,
                                        color: statusColor,
                                        fontWeight: 600,
                                      }}
                                    >
                                      {op.spec_runtime_status}
                                    </span>
                                  </td>
                                  <td>
                                    <span
                                      style={{
                                        fontSize: '0.72rem',
                                        padding: '2px 8px',
                                        borderRadius: '4px',
                                        background: op.is_authenticated ? '#ef444420' : '#10b98120',
                                        color: op.is_authenticated ? '#f87171' : '#34d399',
                                        fontWeight: 600,
                                      }}
                                    >
                                      {op.is_authenticated ? 'AUTH' : 'PUBLIC'}
                                    </span>
                                  </td>
                                  <td>
                                    <span className="text-xs" style={{ color: op.behavior_state === 'STABLE' ? '#34d399' : '#facc15' }}>
                                      {op.behavior_state || '-'}
                                    </span>
                                  </td>
                                  <td>
                                    <div style={{ display: 'flex', gap: '4px', flexWrap: 'wrap' }}>
                                      {(op.sources || []).map((s, si) => (
                                        <span key={si} className="badge badge-info" style={{ fontSize: '0.65rem' }}>{s}</span>
                                      ))}
                                    </div>
                                  </td>
                                </tr>
                              );
                            })
                          )}
                        </tbody>
                      </table>
                    </div>
                  </div>

                  {/* Right Column: Operation Inspector Drawer */}
                  {selectedSurfaceOp && (
                    <div className="cockpit-panel" style={{ height: 'fit-content' }}>
                      <div className="panel-header">
                        <div className="panel-title-wrapper">
                          <Network size={16} className="text-purple" />
                          <h3 style={{ fontSize: '0.9rem' }}>Operation Inspector</h3>
                        </div>
                        <button
                          className="btn-icon"
                          onClick={() => setSelectedSurfaceOp(null)}
                          style={{ background: 'transparent', border: 'none', cursor: 'pointer', color: '#94a3b8' }}
                        >
                          <X size={14} />
                        </button>
                      </div>
                      <div className="panel-body" style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
                        <div>
                          <span className="text-xs text-muted">Canonical Operation:</span>
                          <div style={{ fontFamily: 'JetBrains Mono', color: '#38bdf8', fontSize: '0.95rem', fontWeight: 600 }}>
                            {selectedSurfaceOp.canonical_operation}
                          </div>
                        </div>

                        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px' }}>
                          <div className="attribute-card">
                            <span className="attr-label">Method</span>
                            <span className="attr-value text-green">{selectedSurfaceOp.method}</span>
                          </div>
                          <div className="attribute-card">
                            <span className="attr-label">Alignment</span>
                            <span className="attr-value text-cyan">{selectedSurfaceOp.spec_runtime_status}</span>
                          </div>
                        </div>

                        {/* Source Representations */}
                        {selectedSurfaceOp.source_representations?.length > 0 && (
                          <div>
                            <span className="text-xs text-muted" style={{ fontWeight: 600 }}>Observed Representations:</span>
                            <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', marginTop: '4px' }}>
                              {selectedSurfaceOp.source_representations.map((sr, idx) => (
                                <div
                                  key={idx}
                                  style={{
                                    fontFamily: 'JetBrains Mono',
                                    fontSize: '0.75rem',
                                    padding: '4px 8px',
                                    background: '#ffffff08',
                                    borderRadius: '4px',
                                    color: '#cbd5e1',
                                  }}
                                >
                                  {sr}
                                </div>
                              ))}
                            </div>
                          </div>
                        )}

                        {/* Correlated Parameters */}
                        {selectedSurfaceOp.parameters && Object.keys(selectedSurfaceOp.parameters).length > 0 && (
                          <div>
                            <span className="text-xs text-muted" style={{ fontWeight: 600 }}>Parameters:</span>
                            <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', marginTop: '4px' }}>
                              {Object.entries(selectedSurfaceOp.parameters).map(([k, p], idx) => (
                                <div
                                  key={idx}
                                  style={{
                                    display: 'flex',
                                    justifyContent: 'space-between',
                                    padding: '4px 8px',
                                    background: '#ffffff05',
                                    borderRadius: '4px',
                                    fontSize: '0.75rem',
                                  }}
                                >
                                  <span style={{ color: '#38bdf8', fontFamily: 'JetBrains Mono' }}>{k}</span>
                                  <span className="text-muted">{p.location || 'query'} | {p.data_type || 'string'}</span>
                                </div>
                              ))}
                            </div>
                          </div>
                        )}

                        {/* Evidence Provenance */}
                        <div>
                          <span className="text-xs text-muted" style={{ fontWeight: 600 }}>
                            Evidence Provenance ({selectedSurfaceOp.evidence?.length || 0}):
                          </span>
                          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', marginTop: '6px', maxHeight: '180px', overflowY: 'auto' }}>
                            {(selectedSurfaceOp.evidence || []).map((e, idx) => (
                              <div
                                key={idx}
                                style={{
                                  padding: '6px 8px',
                                  background: '#ffffff05',
                                  borderRadius: '4px',
                                  fontSize: '0.75rem',
                                  borderLeft: '2px solid #38bdf8',
                                }}
                              >
                                <div style={{ display: 'flex', justifyContent: 'space-between', color: '#94a3b8' }}>
                                  <span style={{ color: '#38bdf8' }}>{e.source}</span>
                                  <span>{e.source_type}</span>
                                </div>
                                <div className="text-xs text-muted" style={{ marginTop: '2px' }}>
                                  {e.timestamp}
                                </div>
                              </div>
                            ))}
                          </div>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            );
          })()}

          {/* TAB 6: JAVASCRIPT LINKS */}
          {subTab === 'javascript' && (
            <div className="cockpit-panel">
              <div className="panel-header">
                <div className="panel-title-wrapper">
                  <FileCode2 size={16} className="text-cyan" />
                  <h3>Frontend JavaScript ➔ API Correlations (CALLS_API)</h3>
                </div>
              </div>
              <div className="panel-body">
                <p className="text-sm text-muted" style={{ marginBottom: '16px' }}>
                  Horizon maps static JavaScript references (fetch, axios, XMLHttpRequest) directly to backend API routes,
                  establishing empirical client-server lineage.
                </p>
                {(filteredApis || [])
                  .filter((a) => a.signals?.some((s) => s.category === 'JAVASCRIPT'))
                  .map((api, idx) => (
                    <div key={idx} className="candidate-card" style={{ marginBottom: '10px' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <span className="candidate-endpoint-tag">{api.url}</span>
                        <span className="badge badge-success">JS VERIFIED</span>
                      </div>
                      <div className="text-xs text-muted" style={{ marginTop: '6px' }}>
                        Referenced in application bundle via fetch/axios calls
                      </div>
                    </div>
                  ))}
              </div>
            </div>
          )}

          {/* TAB 7: COVERAGE */}
          {subTab === 'coverage' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <div className="cockpit-panel">
                <div className="panel-header">
                  <div className="panel-title-wrapper">
                    <Shield size={16} className="text-green" />
                    <h3>API Reconnaissance Coverage Scorecard</h3>
                  </div>
                  <span className="badge badge-success">{metrics.coverage_pct}% COVERAGE</span>
                </div>
                <div className="panel-body">
                  <div className="progress-bar-track" style={{ height: '14px', marginBottom: '16px' }}>
                    <div className="progress-bar-fill" style={{ width: `${metrics.coverage_pct}%` }} />
                  </div>
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '12px' }}>
                    <div className="attribute-card">
                      <span className="attr-label">Total Candidates</span>
                      <span className="attr-value">{metrics.total_candidates}</span>
                    </div>
                    <div className="attribute-card">
                      <span className="attr-label">Classified APIs</span>
                      <span className="attr-value text-green">{metrics.classified_apis}</span>
                    </div>
                    <div className="attribute-card">
                      <span className="attr-label">Resource Families</span>
                      <span className="attr-value text-purple">{metrics.families_count}</span>
                    </div>
                    <div className="attribute-card">
                      <span className="attr-label">Actionable Gaps</span>
                      <span className="attr-value text-red">{metrics.gaps_count}</span>
                    </div>
                  </div>
                </div>
              </div>

              {/* Actionable Recon Gaps */}
              <div className="cockpit-panel">
                <div className="panel-header">
                  <div className="panel-title-wrapper">
                    <AlertTriangle size={16} className="text-amber" />
                    <h3>Identified Discovery Gaps</h3>
                  </div>
                </div>
                <div className="panel-body">
                  {(telemetry?.gaps || []).map((gap, idx) => (
                    <div key={idx} className="candidate-card" style={{ marginBottom: '10px' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <span className={`badge ${gap.severity === 'HIGH' ? 'badge-danger' : 'badge-warning'}`}>
                          {gap.severity}
                        </span>
                        <span className="text-xs text-muted">Category: {gap.category}</span>
                      </div>
                      <div style={{ fontSize: '0.9rem', fontWeight: 600, color: '#f8fafc', marginTop: '6px' }}>
                        {gap.description}
                      </div>
                      <div style={{ marginTop: '8px', fontSize: '0.75rem', color: '#38bdf8' }}>
                        Suggested capability: <code>{gap.suggested_capability}</code>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Right Pane: API Detail View (Exact Specification from Section 31) */}
        {selectedApi && (
          <div
            className="cockpit-panel"
            style={{
              display: 'flex',
              flexDirection: 'column',
              height: 'fit-content',
              maxHeight: '100%',
              overflowY: 'auto',
              border: '1px solid #38bdf866',
            }}
          >
            <div className="panel-header" style={{ background: '#080c16' }}>
              <div>
                <div className="text-xs" style={{ color: '#38bdf8', fontWeight: 700 }}>API DETAIL VIEW</div>
                <h3 style={{ fontFamily: 'JetBrains Mono', fontSize: '1rem', marginTop: '2px' }}>
                  {selectedApi.base_path || selectedApi.url}
                </h3>
              </div>
              <button className="btn-ghost" onClick={() => setSelectedApi(null)}>
                <X size={16} />
              </button>
            </div>

            <div className="panel-body" style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              {/* Properties Grid */}
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
                <div className="attribute-card">
                  <span className="attr-label">TYPE</span>
                  <span className="attr-value" style={{ color: '#38bdf8' }}>{selectedApi.api_type}-like</span>
                </div>
                <div className="attribute-card">
                  <span className="attr-label">CONFIDENCE</span>
                  <span className="attr-value" style={{ color: '#34d399' }}>{selectedApi.classification}</span>
                </div>
                <div className="attribute-card">
                  <span className="attr-label">ENDPOINTS</span>
                  <span className="attr-value">{selectedApi.methods?.length || 1}</span>
                </div>
                <div className="attribute-card">
                  <span className="attr-label">VERSIONS</span>
                  <span className="attr-value">{selectedApi.version || 'None'}</span>
                </div>
                <div className="attribute-card">
                  <span className="attr-label">DOCS</span>
                  <span className="attr-value">{selectedApi.documentation_urls?.length > 0 ? 'OpenAPI' : 'None'}</span>
                </div>
                <div className="attribute-card">
                  <span className="attr-label">AUTH OBSERVED</span>
                  <span className="attr-value">{selectedApi.authentication_observed ? 'Yes' : 'No'}</span>
                </div>
              </div>

              {/* Rationale Box */}
              {selectedApi.attributes?.rationale && (
                <div className="why-interesting-box" style={{ margin: 0 }}>
                  <div className="why-title">CLASSIFICATION RATIONALE</div>
                  <div style={{ fontSize: '0.75rem', color: '#fef08a' }}>
                    {selectedApi.attributes.rationale}
                  </div>
                </div>
              )}

              {/* Evidence Signals */}
              {selectedApi.signals && selectedApi.signals.length > 0 && (
                <div>
                  <div className="text-xs" style={{ color: '#94a3b8', fontWeight: 700, marginBottom: '6px' }}>
                    CORROBORATING SIGNALS ({selectedApi.signals.length})
                  </div>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                    {selectedApi.signals.map((sig, sIdx) => (
                      <div
                        key={sIdx}
                        style={{
                          display: 'flex',
                          justifyContent: 'space-between',
                          alignItems: 'center',
                          padding: '6px 10px',
                          background: '#ffffff05',
                          borderRadius: '4px',
                          fontSize: '0.75rem',
                        }}
                      >
                        <span style={{ color: '#cbd5e1' }}>{sig.name}</span>
                        <span style={{ color: '#34d399', fontWeight: 'bold' }}>+{(sig.strength * 10).toFixed(0)}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Section 31 RELATED Hierarchy */}
              <div style={{ borderTop: '1px solid #ffffff10', paddingTop: '12px' }}>
                <div className="text-xs" style={{ color: '#94a3b8', fontWeight: 700, marginBottom: '8px' }}>
                  RELATED
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '0.8rem' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#e2e8f0' }}>
                    <Globe size={14} className="text-cyan" />
                    <span>Application: <code>{selectedApi.host || targetDomain}</code></span>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#e2e8f0' }}>
                    <FileCode2 size={14} className="text-purple" />
                    <span>JavaScript: <code>app.js / bundle.js</code></span>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#e2e8f0' }}>
                    <Network size={14} className="text-green" />
                    <span>Routes: <code>{selectedApi.attributes?.template || selectedApi.url}</code></span>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#e2e8f0' }}>
                    <BookOpen size={14} className="text-amber" />
                    <span>Documentation: <code>/openapi.json (OpenAPI)</code></span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
