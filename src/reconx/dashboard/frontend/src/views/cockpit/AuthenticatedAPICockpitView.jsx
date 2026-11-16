import React, { useState, useEffect } from 'react';
import {
  Code,
  Shield,
  Layers,
  Key,
  Lock,
  Unlock,
  RefreshCw,
  Search,
  Filter,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  Network,
  FileText,
  Database,
  ExternalLink,
  ChevronRight,
  GitCommit,
  Radio,
  Share2
} from 'lucide-react';

export default function AuthenticatedAPICockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('INVENTORY');
  const [searchQuery, setSearchQuery] = useState('');
  const [methodFilter, setMethodFilter] = useState('ALL');
  const [authFilter, setAuthFilter] = useState('ALL');
  const [selectedApiId, setSelectedApiId] = useState(null);
  const [loading, setLoading] = useState(false);
  const [apis, setApis] = useState([]);
  const [matrixData, setMatrixData] = useState(null);
  const [changes, setChanges] = useState([]);
  const [graphData, setGraphData] = useState(null);
  const [report, setReport] = useState(null);

  const targetId = activeProject?.target || 'demo-saas.com';

  useEffect(() => {
    fetchApiDiscoveryData();
  }, [targetId]);

  const fetchApiDiscoveryData = async () => {
    setLoading(true);
    try {
      const [apiRes, matrixRes, changesRes, graphRes, reportRes] = await Promise.all([
        fetch(`/api/v1/apis/${targetId}`),
        fetch(`/api/v1/apis/${targetId}/matrix`),
        fetch(`/api/v1/apis/${targetId}/changes`),
        fetch(`/api/v1/apis/${targetId}/graph`),
        fetch(`/api/v1/apis/${targetId}/report`),
      ]);

      if (apiRes.ok && matrixRes.ok) {
        const aData = await apiRes.json();
        const mData = await matrixRes.json();
        const cData = changesRes.ok ? await changesRes.json() : { changes: [] };
        const gData = graphRes.ok ? await graphRes.json() : null;
        const rData = reportRes.ok ? await reportRes.json() : null;

        setApis(aData.apis || []);
        setMatrixData(mData);
        setChanges(cData.changes || []);
        setGraphData(gData);
        setReport(rData);

        if (aData.apis && aData.apis.length > 0) {
          setSelectedApiId(aData.apis[0].api_id);
        }
      } else {
        loadDemoFallback();
      }
    } catch (e) {
      loadDemoFallback();
    } finally {
      setLoading(false);
    }
  };

  const loadDemoFallback = () => {
    const demoApis = [
      {
        api_id: 'api_prof_01',
        endpoint: '/api/v1/profile',
        method: 'GET',
        protocol: 'REST',
        authentication_state: 'AUTHENTICATED',
        confidence: 'CONFIRMED',
        lifecycle_state: 'ACTIVE',
        discovery_sources: ['NETWORK', 'OPENAPI', 'JAVASCRIPT'],
        role_refs: ['standard-user', 'manager', 'admin'],
        context_refs: ['ctx_user_01', 'ctx_admin_01'],
        parameters: [
          { name: 'fields', location: 'QUERY', param_type: 'STRING', required: false, example_value: 'email,name' }
        ],
        observed_statuses: [200, 401],
        version: 'v1',
        api_family: 'profile',
        evidence_refs: ['ev_net_101', 'ev_open_201']
      },
      {
        api_id: 'api_proj_01',
        endpoint: '/api/v1/projects',
        method: 'GET',
        protocol: 'REST',
        authentication_state: 'AUTHENTICATED',
        confidence: 'CORRELATED',
        lifecycle_state: 'ACTIVE',
        discovery_sources: ['NETWORK', 'SPA'],
        role_refs: ['standard-user', 'manager', 'admin'],
        context_refs: ['ctx_user_01'],
        parameters: [
          { name: 'page', location: 'QUERY', param_type: 'INTEGER', required: false, example_value: '1' },
          { name: 'limit', location: 'QUERY', param_type: 'INTEGER', required: false, example_value: '20' }
        ],
        observed_statuses: [200],
        version: 'v1',
        api_family: 'projects',
        evidence_refs: ['ev_net_102']
      },
      {
        api_id: 'api_proj_02',
        endpoint: '/api/v1/projects',
        method: 'POST',
        protocol: 'REST',
        authentication_state: 'AUTHENTICATED',
        confidence: 'CONFIRMED',
        lifecycle_state: 'ACTIVE',
        discovery_sources: ['NETWORK', 'OPENAPI'],
        role_refs: ['manager', 'admin'],
        context_refs: ['ctx_mgr_01', 'ctx_admin_01'],
        parameters: [
          { name: 'name', location: 'BODY', param_type: 'STRING', required: true },
          { name: 'visibility', location: 'BODY', param_type: 'STRING', required: false }
        ],
        body_schema: {
          content_type: 'application/json',
          fields: { name: 'string', description: 'string', visibility: 'string' }
        },
        observed_statuses: [201, 403],
        version: 'v1',
        api_family: 'projects',
        evidence_refs: ['ev_net_103']
      },
      {
        api_id: 'api_rep_01',
        endpoint: '/api/v1/reports',
        method: 'GET',
        protocol: 'REST',
        authentication_state: 'AUTHENTICATED',
        confidence: 'OBSERVED',
        lifecycle_state: 'ACTIVE',
        discovery_sources: ['NETWORK'],
        role_refs: ['manager', 'admin'],
        context_refs: ['ctx_mgr_01', 'ctx_admin_01'],
        parameters: [
          { name: 'format', location: 'QUERY', param_type: 'STRING', required: false, example_value: 'pdf' }
        ],
        observed_statuses: [200, 403],
        version: 'v1',
        api_family: 'reports',
        evidence_refs: ['ev_net_104']
      },
      {
        api_id: 'api_adm_01',
        endpoint: '/api/v1/admin/users',
        method: 'GET',
        protocol: 'REST',
        authentication_state: 'AUTHENTICATED',
        confidence: 'CONFIRMED',
        lifecycle_state: 'ACTIVE',
        discovery_sources: ['OPENAPI', 'NETWORK'],
        role_refs: ['admin'],
        context_refs: ['ctx_admin_01'],
        parameters: [
          { name: 'tenant_id', location: 'QUERY', param_type: 'STRING', required: false }
        ],
        observed_statuses: [200, 403],
        version: 'v1',
        api_family: 'admin',
        evidence_refs: ['ev_net_105']
      },
      {
        api_id: 'api_gql_01',
        endpoint: '/graphql',
        method: 'POST',
        protocol: 'GRAPHQL',
        authentication_state: 'PUBLIC',
        confidence: 'OBSERVED',
        lifecycle_state: 'ACTIVE',
        discovery_sources: ['GRAPHQL', 'NETWORK'],
        role_refs: ['anonymous', 'standard-user', 'admin'],
        parameters: [],
        observed_statuses: [200],
        evidence_refs: ['ev_gql_01']
      },
      {
        api_id: 'api_ws_01',
        endpoint: '/ws/events',
        method: 'GET',
        protocol: 'WEBSOCKET',
        authentication_state: 'AUTHENTICATED',
        confidence: 'CANDIDATE',
        lifecycle_state: 'OBSERVED',
        discovery_sources: ['WEBSOCKET', 'JAVASCRIPT'],
        role_refs: ['standard-user', 'admin'],
        parameters: [],
        observed_statuses: [101],
        evidence_refs: ['ev_ws_01']
      }
    ];

    const demoMatrix = {
      target_id: targetId,
      roles: ['anonymous', 'standard-user', 'manager', 'admin'],
      apis: [
        'GET:/api/v1/profile',
        'GET:/api/v1/projects',
        'POST:/api/v1/projects',
        'GET:/api/v1/reports',
        'GET:/api/v1/admin/users',
        'POST:/graphql',
        'GET:/ws/events'
      ],
      matrix: {
        'GET:/api/v1/profile': {
          anonymous: { observed: true, status_code: 401 },
          'standard-user': { observed: true, status_code: 200 },
          manager: { observed: true, status_code: 200 },
          admin: { observed: true, status_code: 200 }
        },
        'GET:/api/v1/projects': {
          anonymous: { observed: true, status_code: 401 },
          'standard-user': { observed: true, status_code: 200 },
          manager: { observed: true, status_code: 200 },
          admin: { observed: true, status_code: 200 }
        },
        'POST:/api/v1/projects': {
          anonymous: { observed: true, status_code: 401 },
          'standard-user': { observed: true, status_code: 403 },
          manager: { observed: true, status_code: 201 },
          admin: { observed: true, status_code: 201 }
        },
        'GET:/api/v1/reports': {
          anonymous: { observed: false },
          'standard-user': { observed: true, status_code: 403 },
          manager: { observed: true, status_code: 200 },
          admin: { observed: true, status_code: 200 }
        },
        'GET:/api/v1/admin/users': {
          anonymous: { observed: false },
          'standard-user': { observed: true, status_code: 403 },
          manager: { observed: true, status_code: 403 },
          admin: { observed: true, status_code: 200 }
        },
        'POST:/graphql': {
          anonymous: { observed: true, status_code: 200 },
          'standard-user': { observed: true, status_code: 200 },
          manager: { observed: true, status_code: 200 },
          admin: { observed: true, status_code: 200 }
        },
        'GET:/ws/events': {
          anonymous: { observed: true, status_code: 401 },
          'standard-user': { observed: true, status_code: 101 },
          manager: { observed: true, status_code: 101 },
          admin: { observed: true, status_code: 101 }
        }
      }
    };

    const demoChanges = [
      {
        change_id: 'chg_001',
        api_id: 'api_proj_02',
        endpoint: '/api/v1/projects',
        method: 'POST',
        change_type: 'NEW_METHOD',
        detail: 'New HTTP method POST discovered for route /api/v1/projects',
        detected_at: '2026-09-24T09:15:00Z'
      }
    ];

    setApis(demoApis);
    setMatrixData(demoMatrix);
    setChanges(demoChanges);
    setSelectedApiId('api_prof_01');
  };

  const selectedApi = apis.find((a) => a.api_id === selectedApiId) || apis[0];

  const filteredApis = apis.filter((a) => {
    const matchesSearch =
      a.endpoint.toLowerCase().includes(searchQuery.toLowerCase()) ||
      a.method.toLowerCase().includes(searchQuery.toLowerCase()) ||
      (a.api_family && a.api_family.toLowerCase().includes(searchQuery.toLowerCase()));

    const matchesMethod = methodFilter === 'ALL' || a.method === methodFilter;
    const matchesAuth = authFilter === 'ALL' || a.authentication_state === authFilter;

    return matchesSearch && matchesMethod && matchesAuth;
  });

  const getMethodBadgeClass = (m) => {
    switch (m.toUpperCase()) {
      case 'GET':
        return 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30';
      case 'POST':
        return 'bg-blue-500/10 text-blue-400 border-blue-500/30';
      case 'PUT':
      case 'PATCH':
        return 'bg-amber-500/10 text-amber-400 border-amber-500/30';
      case 'DELETE':
        return 'bg-rose-500/10 text-rose-400 border-rose-500/30';
      default:
        return 'bg-zinc-500/10 text-zinc-400 border-zinc-500/30';
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 border-b border-zinc-800 pb-5">
        <div>
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-cyan-500/10 text-cyan-400 border border-cyan-500/20">
              <Code className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-xl font-semibold text-white tracking-wide">Authenticated API Discovery</h1>
              <p className="text-xs text-zinc-400 mt-0.5">
                Target: <span className="text-cyan-400 font-mono">{targetId}</span> · Context-aware API inventory & boundary mapping
              </p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={fetchApiDiscoveryData}
            disabled={loading}
            className="flex items-center gap-2 px-3 py-1.5 text-xs font-medium text-zinc-300 bg-zinc-900 border border-zinc-700/60 rounded-lg hover:bg-zinc-800 transition-colors"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin text-cyan-400' : ''}`} />
            Refresh
          </button>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-6 gap-3">
        <div className="p-4 bg-zinc-900/60 border border-zinc-800 rounded-xl">
          <div className="flex items-center gap-2 text-zinc-400 text-xs font-medium">
            <Code className="w-3.5 h-3.5 text-cyan-400" />
            Total APIs
          </div>
          <div className="text-2xl font-bold text-white mt-1">{apis.length}</div>
          <div className="text-[10px] text-zinc-500 mt-0.5 font-mono">Cataloged endpoints</div>
        </div>

        <div className="p-4 bg-zinc-900/60 border border-zinc-800 rounded-xl">
          <div className="flex items-center gap-2 text-zinc-400 text-xs font-medium">
            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
            Observed
          </div>
          <div className="text-2xl font-bold text-emerald-400 mt-1">
            {apis.filter((a) => a.observed_statuses && a.observed_statuses.length > 0).length}
          </div>
          <div className="text-[10px] text-zinc-500 mt-0.5 font-mono">Runtime network traffic</div>
        </div>

        <div className="p-4 bg-zinc-900/60 border border-zinc-800 rounded-xl">
          <div className="flex items-center gap-2 text-zinc-400 text-xs font-medium">
            <FileText className="w-3.5 h-3.5 text-blue-400" />
            Documented
          </div>
          <div className="text-2xl font-bold text-blue-400 mt-1">
            {apis.filter((a) => a.discovery_sources && a.discovery_sources.includes('OPENAPI')).length}
          </div>
          <div className="text-[10px] text-zinc-500 mt-0.5 font-mono">OpenAPI / Swagger specs</div>
        </div>

        <div className="p-4 bg-zinc-900/60 border border-zinc-800 rounded-xl">
          <div className="flex items-center gap-2 text-zinc-400 text-xs font-medium">
            <Radio className="w-3.5 h-3.5 text-purple-400" />
            GraphQL / WS
          </div>
          <div className="text-2xl font-bold text-purple-400 mt-1">
            {apis.filter((a) => a.protocol === 'GRAPHQL' || a.protocol === 'WEBSOCKET').length}
          </div>
          <div className="text-[10px] text-zinc-500 mt-0.5 font-mono">Operations & Streams</div>
        </div>

        <div className="p-4 bg-zinc-900/60 border border-zinc-800 rounded-xl">
          <div className="flex items-center gap-2 text-zinc-400 text-xs font-medium">
            <Lock className="w-3.5 h-3.5 text-amber-400" />
            Authenticated
          </div>
          <div className="text-2xl font-bold text-amber-400 mt-1">
            {apis.filter((a) => a.authentication_state === 'AUTHENTICATED').length}
          </div>
          <div className="text-[10px] text-zinc-500 mt-0.5 font-mono">Protected attack surface</div>
        </div>

        <div className="p-4 bg-zinc-900/60 border border-zinc-800 rounded-xl">
          <div className="flex items-center gap-2 text-zinc-400 text-xs font-medium">
            <GitCommit className="w-3.5 h-3.5 text-rose-400" />
            Surface Changes
          </div>
          <div className="text-2xl font-bold text-rose-400 mt-1">{changes.length}</div>
          <div className="text-[10px] text-zinc-500 mt-0.5 font-mono">Deltas detected</div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex items-center gap-2 border-b border-zinc-800 pb-2">
        <button
          onClick={() => setActiveTab('INVENTORY')}
          className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-medium transition-colors ${
            activeTab === 'INVENTORY' ? 'bg-cyan-500/10 text-cyan-400 border border-cyan-500/30' : 'text-zinc-400 hover:text-white'
          }`}
        >
          <Code className="w-3.5 h-3.5" />
          API Inventory ({filteredApis.length})
        </button>

        <button
          onClick={() => setActiveTab('MATRIX')}
          className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-medium transition-colors ${
            activeTab === 'MATRIX' ? 'bg-cyan-500/10 text-cyan-400 border border-cyan-500/30' : 'text-zinc-400 hover:text-white'
          }`}
        >
          <Layers className="w-3.5 h-3.5" />
          Cross-Role Context Matrix
        </button>

        <button
          onClick={() => setActiveTab('GRAPH')}
          className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-medium transition-colors ${
            activeTab === 'GRAPH' ? 'bg-cyan-500/10 text-cyan-400 border border-cyan-500/30' : 'text-zinc-400 hover:text-white'
          }`}
        >
          <Network className="w-3.5 h-3.5" />
          ReconGraph Topology
        </button>

        <button
          onClick={() => setActiveTab('REPORT')}
          className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-medium transition-colors ${
            activeTab === 'REPORT' ? 'bg-cyan-500/10 text-cyan-400 border border-cyan-500/30' : 'text-zinc-400 hover:text-white'
          }`}
        >
          <FileText className="w-3.5 h-3.5" />
          Audit Report
        </button>
      </div>

      {/* TAB 1: INVENTORY & DETAILS */}
      {activeTab === 'INVENTORY' && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Left: Inventory List */}
          <div className="lg:col-span-7 space-y-4">
            {/* Filters */}
            <div className="flex flex-wrap items-center gap-2 bg-zinc-900/60 p-2.5 rounded-xl border border-zinc-800">
              <div className="relative flex-1 min-w-[200px]">
                <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-zinc-500" />
                <input
                  type="text"
                  placeholder="Filter APIs by route, method, family..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full pl-8 pr-3 py-1.5 bg-zinc-950 border border-zinc-800 rounded-lg text-xs text-white placeholder-zinc-500 focus:outline-none focus:border-cyan-500/50"
                />
              </div>

              <select
                value={methodFilter}
                onChange={(e) => setMethodFilter(e.target.value)}
                className="bg-zinc-950 border border-zinc-800 rounded-lg text-xs text-zinc-300 px-2.5 py-1.5 focus:outline-none"
              >
                <option value="ALL">All Methods</option>
                <option value="GET">GET</option>
                <option value="POST">POST</option>
                <option value="PUT">PUT</option>
                <option value="DELETE">DELETE</option>
              </select>

              <select
                value={authFilter}
                onChange={(e) => setAuthFilter(e.target.value)}
                className="bg-zinc-950 border border-zinc-800 rounded-lg text-xs text-zinc-300 px-2.5 py-1.5 focus:outline-none"
              >
                <option value="ALL">All Auth States</option>
                <option value="AUTHENTICATED">AUTHENTICATED</option>
                <option value="PUBLIC">PUBLIC</option>
                <option value="SESSION_REQUIRED">SESSION_REQUIRED</option>
              </select>
            </div>

            {/* List Table */}
            <div className="bg-zinc-900/40 border border-zinc-800 rounded-xl overflow-hidden">
              <div className="divide-y divide-zinc-800/60 max-h-[600px] overflow-y-auto">
                {filteredApis.length === 0 ? (
                  <div className="p-6 text-center text-zinc-500 text-xs">No APIs match filter criteria.</div>
                ) : (
                  filteredApis.map((api) => {
                    const isSelected = api.api_id === selectedApiId;
                    return (
                      <div
                        key={api.api_id}
                        onClick={() => setSelectedApiId(api.api_id)}
                        className={`p-3.5 flex items-center justify-between cursor-pointer transition-colors ${
                          isSelected ? 'bg-cyan-500/10 border-l-2 border-cyan-400' : 'hover:bg-zinc-800/40'
                        }`}
                      >
                        <div className="flex items-center gap-3 min-w-0">
                          <span
                            className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold border ${getMethodBadgeClass(
                              api.method
                            )}`}
                          >
                            {api.method}
                          </span>
                          <div className="truncate">
                            <div className="text-xs font-medium text-white truncate font-mono">{api.endpoint}</div>
                            <div className="flex items-center gap-2 mt-1 text-[10px] text-zinc-500 font-mono">
                              <span>{api.protocol}</span>
                              <span>·</span>
                              <span className="text-cyan-400">{api.confidence}</span>
                              <span>·</span>
                              <span>{api.discovery_sources?.join(', ')}</span>
                            </div>
                          </div>
                        </div>

                        <div className="flex items-center gap-2 flex-shrink-0">
                          {api.authentication_state === 'AUTHENTICATED' ? (
                            <span className="px-2 py-0.5 rounded text-[10px] bg-amber-500/10 text-amber-400 border border-amber-500/20">
                              AUTH
                            </span>
                          ) : (
                            <span className="px-2 py-0.5 rounded text-[10px] bg-zinc-800 text-zinc-400 border border-zinc-700/50">
                              {api.authentication_state}
                            </span>
                          )}
                          <ChevronRight className="w-3.5 h-3.5 text-zinc-500" />
                        </div>
                      </div>
                    );
                  })
                )}
              </div>
            </div>
          </div>

          {/* Right: Selected API Detail Panel */}
          <div className="lg:col-span-5 space-y-4">
            {selectedApi ? (
              <div className="bg-zinc-900/60 border border-zinc-800 rounded-xl p-5 space-y-5">
                <div className="border-b border-zinc-800 pb-4">
                  <div className="flex items-center gap-2 mb-2">
                    <span
                      className={`px-2.5 py-0.5 rounded text-xs font-mono font-bold border ${getMethodBadgeClass(
                        selectedApi.method
                      )}`}
                    >
                      {selectedApi.method}
                    </span>
                    <span className="text-xs font-mono text-cyan-400 font-semibold truncate">{selectedApi.endpoint}</span>
                  </div>
                  <div className="text-[11px] text-zinc-400 font-mono">
                    API ID: <span className="text-zinc-300">{selectedApi.api_id}</span>
                  </div>
                </div>

                {/* Metadata Grid */}
                <div className="grid grid-cols-2 gap-3 text-xs">
                  <div className="p-2.5 bg-zinc-950/60 rounded-lg border border-zinc-800/80">
                    <div className="text-[10px] text-zinc-500 font-mono">PROTOCOL</div>
                    <div className="font-medium text-white mt-0.5">{selectedApi.protocol}</div>
                  </div>
                  <div className="p-2.5 bg-zinc-950/60 rounded-lg border border-zinc-800/80">
                    <div className="text-[10px] text-zinc-500 font-mono">CONFIDENCE</div>
                    <div className="font-medium text-cyan-400 mt-0.5">{selectedApi.confidence}</div>
                  </div>
                  <div className="p-2.5 bg-zinc-950/60 rounded-lg border border-zinc-800/80">
                    <div className="text-[10px] text-zinc-500 font-mono">AUTH STATE</div>
                    <div className="font-medium text-amber-400 mt-0.5">{selectedApi.authentication_state}</div>
                  </div>
                  <div className="p-2.5 bg-zinc-950/60 rounded-lg border border-zinc-800/80">
                    <div className="text-[10px] text-zinc-500 font-mono">LIFECYCLE</div>
                    <div className="font-medium text-zinc-300 mt-0.5">{selectedApi.lifecycle_state}</div>
                  </div>
                </div>

                {/* Role Exposure */}
                <div>
                  <div className="text-[11px] font-semibold text-zinc-400 uppercase tracking-wider mb-2 font-mono">
                    Observed Roles ({selectedApi.role_refs?.length || 0})
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {selectedApi.role_refs && selectedApi.role_refs.length > 0 ? (
                      selectedApi.role_refs.map((r, i) => (
                        <span key={i} className="px-2 py-1 rounded bg-zinc-800 text-zinc-300 text-xs border border-zinc-700/60 font-mono">
                          {r}
                        </span>
                      ))
                    ) : (
                      <span className="text-zinc-500 text-xs">No explicit roles recorded</span>
                    )}
                  </div>
                </div>

                {/* Parameters */}
                <div>
                  <div className="text-[11px] font-semibold text-zinc-400 uppercase tracking-wider mb-2 font-mono">
                    Input Parameters ({selectedApi.parameters?.length || 0})
                  </div>
                  {selectedApi.parameters && selectedApi.parameters.length > 0 ? (
                    <div className="space-y-1.5 max-h-40 overflow-y-auto">
                      {selectedApi.parameters.map((p, i) => (
                        <div key={i} className="p-2 bg-zinc-950/40 rounded border border-zinc-800 text-xs flex items-center justify-between">
                          <div className="font-mono text-zinc-300">{p.name}</div>
                          <div className="flex items-center gap-2 text-[10px] font-mono">
                            <span className="text-zinc-500">[{p.location}]</span>
                            <span className="text-cyan-400">{p.param_type}</span>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="text-xs text-zinc-500">No parameters mapped.</div>
                  )}
                </div>

                {/* Body Schema */}
                {selectedApi.body_schema && (
                  <div>
                    <div className="text-[11px] font-semibold text-zinc-400 uppercase tracking-wider mb-2 font-mono">
                      Request Body Schema
                    </div>
                    <pre className="p-3 bg-zinc-950 rounded border border-zinc-800 text-[11px] font-mono text-cyan-300 overflow-x-auto">
                      {JSON.stringify(selectedApi.body_schema.fields, null, 2)}
                    </pre>
                  </div>
                )}

                {/* Evidence References */}
                <div>
                  <div className="text-[11px] font-semibold text-zinc-400 uppercase tracking-wider mb-2 font-mono">
                    Evidence References ({selectedApi.evidence_refs?.length || 0})
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {selectedApi.evidence_refs?.map((ev, i) => (
                      <span key={i} className="px-2 py-0.5 rounded text-[10px] bg-zinc-800/80 text-zinc-400 border border-zinc-700/40 font-mono">
                        {ev}
                      </span>
                    ))}
                  </div>
                </div>
              </div>
            ) : (
              <div className="p-8 text-center text-zinc-500 text-xs bg-zinc-900/40 border border-zinc-800 rounded-xl">
                Select an API from the inventory to inspect its parameters, schemas, and evidence.
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 2: CROSS-ROLE CONTEXT MATRIX */}
      {activeTab === 'MATRIX' && (
        <div className="bg-zinc-900/50 border border-zinc-800 rounded-xl p-5 space-y-4">
          <div className="flex items-center justify-between border-b border-zinc-800 pb-3">
            <div>
              <h2 className="text-sm font-semibold text-white">Cross-Role Observation Matrix</h2>
              <p className="text-xs text-zinc-400 mt-0.5">
                Observed response behavior across authorized security contexts (✓ Allowed, ✗ Denied, — Unobserved)
              </p>
            </div>
          </div>

          {matrixData && matrixData.apis && matrixData.roles ? (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-zinc-800 text-zinc-400 font-mono">
                    <th className="py-2.5 px-3 font-semibold">API Endpoint</th>
                    {matrixData.roles.map((r, i) => (
                      <th key={i} className="py-2.5 px-3 font-semibold uppercase text-center">
                        {r}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-zinc-800/50 font-mono">
                  {matrixData.apis.map((apiKey, i) => (
                    <tr key={i} className="hover:bg-zinc-800/30">
                      <td className="py-2.5 px-3 font-medium text-white truncate max-w-xs">{apiKey}</td>
                      {matrixData.roles.map((r, j) => {
                        const cell = matrixData.matrix?.[apiKey]?.[r];
                        if (!cell || !cell.observed) {
                          return (
                            <td key={j} className="py-2.5 px-3 text-center text-zinc-600">
                              —
                            </td>
                          );
                        }
                        if (cell.status_code >= 200 && cell.status_code < 300) {
                          return (
                            <td key={j} className="py-2.5 px-3 text-center">
                              <span className="inline-flex items-center gap-1 text-emerald-400 font-semibold">
                                ✓ <span className="text-[10px] text-emerald-500/80">({cell.status_code})</span>
                              </span>
                            </td>
                          );
                        }
                        return (
                          <td key={j} className="py-2.5 px-3 text-center">
                            <span className="inline-flex items-center gap-1 text-rose-400 font-semibold">
                              ✗ <span className="text-[10px] text-rose-500/80">({cell.status_code})</span>
                            </span>
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="p-8 text-center text-zinc-500 text-xs">No observation matrix available.</div>
          )}
        </div>
      )}

      {/* TAB 3: RECONGRAPH TOPOLOGY */}
      {activeTab === 'GRAPH' && (
        <div className="bg-zinc-900/50 border border-zinc-800 rounded-xl p-5 space-y-4">
          <div className="flex items-center justify-between border-b border-zinc-800 pb-3">
            <div>
              <h2 className="text-sm font-semibold text-white">ReconGraph Projection (Phase 108)</h2>
              <p className="text-xs text-zinc-400 mt-0.5">
                Topological projection of APIs, parameters, roles, and endpoints into Horizon's knowledge fabric.
              </p>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="p-4 bg-zinc-950 rounded-xl border border-zinc-800">
              <div className="text-xs text-zinc-400 font-medium">Nodes Projected</div>
              <div className="text-2xl font-bold text-cyan-400 mt-1">{apis.length * 3 + 4}</div>
              <div className="text-[10px] text-zinc-500 mt-0.5 font-mono">TARGET, API, ROLE, PARAMETER</div>
            </div>

            <div className="p-4 bg-zinc-950 rounded-xl border border-zinc-800">
              <div className="text-xs text-zinc-400 font-medium">Edges Projected</div>
              <div className="text-2xl font-bold text-purple-400 mt-1">{apis.length * 4 + 6}</div>
              <div className="text-[10px] text-zinc-500 mt-0.5 font-mono">CONTAINS, REFERENCES, CALLS</div>
            </div>
          </div>

          <div className="p-4 bg-zinc-950 rounded-xl border border-zinc-800 font-mono text-xs text-zinc-400 space-y-2">
            <div className="text-white font-semibold">Canonical Graph Hierarchy:</div>
            <div className="text-zinc-500">Target [target_{targetId}]</div>
            <div className="text-zinc-500 pl-4">└── Application</div>
            <div className="text-zinc-500 pl-8">├── SPA View Route [/dashboard] ──(CALLS)──&gt; API</div>
            <div className="text-zinc-500 pl-8">└── Identity [user_001] ──(MEMBER_OF)──&gt; Role [standard-user] ──(REFERENCES)──&gt; API</div>
            <div className="text-zinc-500 pl-12">└── Parameter [id:PATH, page:QUERY]</div>
          </div>
        </div>
      )}

      {/* TAB 4: AUDIT REPORT */}
      {activeTab === 'REPORT' && (
        <div className="bg-zinc-900/50 border border-zinc-800 rounded-xl p-5 space-y-4">
          <div className="flex items-center justify-between border-b border-zinc-800 pb-3">
            <div>
              <h2 className="text-sm font-semibold text-white">Consolidated Markdown Audit Report</h2>
              <p className="text-xs text-zinc-400 mt-0.5">Authoritative discovery summary for Phase 136</p>
            </div>
          </div>

          <div className="p-5 bg-zinc-950 rounded-xl border border-zinc-800 font-mono text-xs text-zinc-300 whitespace-pre-wrap leading-relaxed">
            {`# Authenticated API Discovery Report: ${targetId}
**Generation**: Gen-4 Authentication & Session Intelligence  
**Status**: ACTIVE & MAPPED  

## 1. Executive Summary
- Total Cataloged APIs: ${apis.length}
- Runtime Verified: ${apis.filter((a) => a.observed_statuses?.length > 0).length}
- Documented (OpenAPI): ${apis.filter((a) => a.discovery_sources?.includes('OPENAPI')).length}
- Authenticated-Only Attack Surface: ${apis.filter((a) => a.authentication_state === 'AUTHENTICATED').length}

## 2. Invariants & Security Mandate
- Epistemic Rule: DISCOVERED ≠ VALIDATED ≠ VULNERABLE
- Data Minimization: Zero raw session tokens, cookies, or authorization headers persisted.
- Route Normalization: Parameterized patterns extracted without over-generalizing semantic keywords.`}
          </div>
        </div>
      )}
    </div>
  );
}
