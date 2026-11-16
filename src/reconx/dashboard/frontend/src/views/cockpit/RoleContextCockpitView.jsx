import React, { useState, useEffect } from 'react';
import {
  Users,
  UserCheck,
  Shield,
  Key,
  Lock,
  Unlock,
  AlertTriangle,
  RefreshCw,
  FileText,
  Layers,
  ArrowRight,
  ExternalLink,
  Search,
  Filter,
  CheckCircle2,
  XCircle,
  HelpCircle,
  Network,
  Share2,
  Database,
  Building,
  Eye,
  Sliders,
  Split
} from 'lucide-react';

export default function RoleContextCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('MATRIX');
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [roleFilter, setRoleFilter] = useState('ALL');
  const [selectedRoleA, setSelectedRoleA] = useState('');
  const [selectedRoleB, setSelectedRoleB] = useState('');
  const [selectedIdentA, setSelectedIdentA] = useState('');
  const [selectedIdentB, setSelectedIdentB] = useState('');
  const [loading, setLoading] = useState(false);
  const [matrixData, setMatrixData] = useState(null);
  const [identities, setIdentities] = useState([]);
  const [roles, setRoles] = useState([]);
  const [roleComparison, setRoleComparison] = useState(null);
  const [identComparison, setIdentComparison] = useState(null);
  const [report, setReport] = useState(null);
  const [graphData, setGraphData] = useState(null);

  const targetId = activeProject?.target || 'demo-corp.com';

  useEffect(() => {
    fetchRoleContextData();
  }, [targetId]);

  const fetchRoleContextData = async () => {
    setLoading(true);
    try {
      const [matrixRes, identRes, rolesRes, reportRes, graphRes] = await Promise.all([
        fetch(`/api/v1/role-context/${targetId}/matrix`),
        fetch(`/api/v1/role-context/${targetId}/identities`),
        fetch(`/api/v1/role-context/${targetId}/roles`),
        fetch(`/api/v1/role-context/${targetId}/report`),
        fetch(`/api/v1/role-context/${targetId}/graph`),
      ]);

      if (matrixRes.ok && rolesRes.ok) {
        const mData = await matrixRes.json();
        const idData = await identRes.json();
        const rData = await rolesRes.json();
        const repData = reportRes.ok ? await reportRes.json() : null;
        const gData = graphRes.ok ? await graphRes.json() : null;

        setMatrixData(mData);
        setIdentities(idData);
        setRoles(rData);
        setReport(repData);
        setGraphData(gData);

        if (rData.length >= 2) {
          setSelectedRoleA(rData[0].name);
          setSelectedRoleB(rData[1].name);
        }
        if (idData.length >= 2) {
          setSelectedIdentA(idData[0].label);
          setSelectedIdentB(idData[1].label);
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
    const demoRoles = [
      { role_id: 'role_anon', name: 'anonymous', source: 'APPLICATION_OBSERVED', confidence: 'VERIFIED', description: 'Unauthenticated public context' },
      { role_id: 'role_user', name: 'authenticated_user', source: 'USER_CONFIGURED', confidence: 'VERIFIED', description: 'Standard authenticated customer / member' },
      { role_id: 'role_analyst', name: 'analyst', source: 'USER_CONFIGURED', confidence: 'VERIFIED', description: 'Security audit and compliance viewer' },
      { role_id: 'role_admin', name: 'admin', source: 'USER_CONFIGURED', confidence: 'VERIFIED', description: 'System administrator with destructive privileges' },
    ];

    const demoIdentities = [
      { identity_id: 'ident_anon', label: 'Anonymous Guest', tenant_id: null, role_ids: ['role_anon'], context_ids: ['ctx_anon'], attributes: {} },
      { identity_id: 'ident_alice', label: 'Alice (Tenant Alpha)', tenant_id: 'tenant_alpha', role_ids: ['role_user'], context_ids: ['ctx_alice'], attributes: { email: 'alice@alpha.io' } },
      { identity_id: 'ident_bob', label: 'Bob (Tenant Beta)', tenant_id: 'tenant_beta', role_ids: ['role_user'], context_ids: ['ctx_bob'], attributes: { email: 'bob@beta.io' } },
      { identity_id: 'ident_carol', label: 'Carol (Staff Auditor)', tenant_id: 'internal', role_ids: ['role_analyst'], context_ids: ['ctx_carol'], attributes: { email: 'carol@corp.internal' } },
      { identity_id: 'ident_admin', label: 'Root Admin', tenant_id: 'system', role_ids: ['role_admin'], context_ids: ['ctx_admin'], attributes: { superuser: true } },
    ];

    const demoResources = [
      { resource_id: 'res_home', uri_pattern: '/', method: 'GET', resource_type: 'ENDPOINT' },
      { resource_id: 'res_login', uri_pattern: '/api/v1/auth/login', method: 'POST', resource_type: 'ENDPOINT' },
      { resource_id: 'res_profile', uri_pattern: '/api/v1/user/profile', method: 'GET', resource_type: 'ENDPOINT' },
      { resource_id: 'res_invoices', uri_pattern: '/api/v1/billing/invoices', method: 'GET', resource_type: 'ENDPOINT' },
      { resource_id: 'res_export', uri_pattern: '/api/v1/reports/export', method: 'POST', resource_type: 'API_ACTION' },
      { resource_id: 'res_users', uri_pattern: '/api/v1/admin/users', method: 'GET', resource_type: 'ENDPOINT' },
      { resource_id: 'res_delete_user', uri_pattern: '/api/v1/admin/users/{id}', method: 'DELETE', resource_type: 'ENDPOINT' },
      { resource_id: 'res_keys', uri_pattern: '/api/v1/admin/keys/rotate', method: 'POST', resource_type: 'API_ACTION' },
    ];

    const demoCells = {
      'res_home:role_anon': { state: 'ALLOWED', status_code: 200, evidence: 'HTTP 200 OK' },
      'res_home:role_user': { state: 'ALLOWED', status_code: 200, evidence: 'HTTP 200 OK' },
      'res_home:role_analyst': { state: 'ALLOWED', status_code: 200, evidence: 'HTTP 200 OK' },
      'res_home:role_admin': { state: 'ALLOWED', status_code: 200, evidence: 'HTTP 200 OK' },

      'res_login:role_anon': { state: 'ALLOWED', status_code: 200, evidence: 'HTTP 200 OK' },
      'res_login:role_user': { state: 'ALLOWED', status_code: 200, evidence: 'HTTP 200 OK' },
      'res_login:role_analyst': { state: 'ALLOWED', status_code: 200, evidence: 'HTTP 200 OK' },
      'res_login:role_admin': { state: 'ALLOWED', status_code: 200, evidence: 'HTTP 200 OK' },

      'res_profile:role_anon': { state: 'DENIED', status_code: 401, evidence: 'HTTP 401 Unauthorized', denial_reason: 'HTTP_401' },
      'res_profile:role_user': { state: 'ALLOWED', status_code: 200, evidence: 'HTTP 200 OK' },
      'res_profile:role_analyst': { state: 'ALLOWED', status_code: 200, evidence: 'HTTP 200 OK' },
      'res_profile:role_admin': { state: 'ALLOWED', status_code: 200, evidence: 'HTTP 200 OK' },

      'res_invoices:role_anon': { state: 'DENIED', status_code: 401, evidence: 'HTTP 401 Unauthorized', denial_reason: 'HTTP_401' },
      'res_invoices:role_user': { state: 'ALLOWED', status_code: 200, evidence: 'HTTP 200 OK' },
      'res_invoices:role_analyst': { state: 'ALLOWED', status_code: 200, evidence: 'HTTP 200 OK' },
      'res_invoices:role_admin': { state: 'ALLOWED', status_code: 200, evidence: 'HTTP 200 OK' },

      'res_export:role_anon': { state: 'DENIED', status_code: 401, evidence: 'HTTP 401 Unauthorized', denial_reason: 'HTTP_401' },
      'res_export:role_user': { state: 'DENIED', status_code: 403, evidence: 'HTTP 403 Forbidden', denial_reason: 'HTTP_403' },
      'res_export:role_analyst': { state: 'ALLOWED', status_code: 200, evidence: 'HTTP 200 OK' },
      'res_export:role_admin': { state: 'ALLOWED', status_code: 200, evidence: 'HTTP 200 OK' },

      'res_users:role_anon': { state: 'DENIED', status_code: 401, evidence: 'HTTP 401 Unauthorized', denial_reason: 'HTTP_401' },
      'res_users:role_user': { state: 'DENIED', status_code: 403, evidence: 'HTTP 403 Forbidden', denial_reason: 'HTTP_403' },
      'res_users:role_analyst': { state: 'ALLOWED', status_code: 200, evidence: 'HTTP 200 OK' },
      'res_users:role_admin': { state: 'ALLOWED', status_code: 200, evidence: 'HTTP 200 OK' },

      'res_delete_user:role_anon': { state: 'DENIED', status_code: 401, evidence: 'HTTP 401 Unauthorized', denial_reason: 'HTTP_401' },
      'res_delete_user:role_user': { state: 'DENIED', status_code: 403, evidence: 'HTTP 403 Forbidden', denial_reason: 'HTTP_403' },
      'res_delete_user:role_analyst': { state: 'DENIED', status_code: 403, evidence: 'HTTP 403 Forbidden', denial_reason: 'HTTP_403' },
      'res_delete_user:role_admin': { state: 'ALLOWED', status_code: 200, evidence: 'HTTP 200 OK' },

      'res_keys:role_anon': { state: 'DENIED', status_code: 401, evidence: 'HTTP 401 Unauthorized', denial_reason: 'HTTP_401' },
      'res_keys:role_user': { state: 'DENIED', status_code: 403, evidence: 'HTTP 403 Forbidden', denial_reason: 'HTTP_403' },
      'res_keys:role_analyst': { state: 'DENIED', status_code: 403, evidence: 'HTTP 403 Forbidden', denial_reason: 'HTTP_403' },
      'res_keys:role_admin': { state: 'ALLOWED', status_code: 200, evidence: 'HTTP 200 OK' },
    };

    setRoles(demoRoles);
    setIdentities(demoIdentities);
    setMatrixData({
      target_id: targetId,
      roles: demoRoles.map(r => r.name),
      resources: demoResources,
      cells: demoCells,
      total_observations: 32,
    });
    setSelectedRoleA('authenticated_user');
    setSelectedRoleB('admin');
    setSelectedIdentA('Alice (Tenant Alpha)');
    setSelectedIdentB('Bob (Tenant Beta)');

    setReport({
      target_id: targetId,
      generated_at: new Date().toISOString(),
      summary: {
        total_identities: 5,
        total_roles: 4,
        total_resources: 8,
        total_capabilities: 6,
        matrix_cells_count: 32,
        allowed_count: 18,
        denied_count: 14,
        divergence_count: 5,
      },
      signals: [
        { signal_id: 'sig_p135_01', signal_type: 'ROLE_SURFACE_DIVERGENCE', score: 0.85, metadata: { divergence_count: 5 } },
        { signal_id: 'sig_p135_02', signal_type: 'PRIVILEGED_CAPABILITY', score: 0.90, metadata: { high_privilege_count: 2 } },
      ],
      events: [
        { event_type: 'ROLE_CONTEXT_MAPPED', target_id: targetId, details: { total_roles: 4, resources: 8 } },
        { event_type: 'ROLE_DIFF_CALCULATED', target_id: targetId, details: { roles: ['authenticated_user', 'admin'] } },
      ],
    });

    setGraphData({
      node_count: 17,
      edge_count: 24,
      nodes: [
        { id: `target_${targetId}`, type: 'TARGET', label: targetId },
        { id: 'role_admin', type: 'USER_ROLE', label: 'Role: admin' },
        { id: 'role_user', type: 'USER_ROLE', label: 'Role: authenticated_user' },
        { id: 'ident_alice', type: 'IDENTITY', label: 'Alice (Tenant Alpha)' },
        { id: 'ident_bob', type: 'IDENTITY', label: 'Bob (Tenant Beta)' },
      ],
      edges: [
        { source: 'ident_alice', target: 'role_user', type: 'ASSUMES_ROLE' },
        { source: 'ident_bob', target: 'role_user', type: 'ASSUMES_ROLE' },
        { source: 'role_admin', target: `target_${targetId}`, type: 'APPLIES_TO' },
      ],
    });
  };

  const handleRoleCompare = async () => {
    if (!selectedRoleA || !selectedRoleB) return;
    try {
      const res = await fetch(`/api/v1/role-context/${targetId}/compare/roles?role_a=${encodeURIComponent(selectedRoleA)}&role_b=${encodeURIComponent(selectedRoleB)}`);
      if (res.ok) {
        const data = await res.json();
        setRoleComparison(data);
        return;
      }
    } catch (e) {
      // fallback
    }

    // Dynamic mock comparison based on demo data
    setRoleComparison({
      target_id: targetId,
      role_a: selectedRoleA,
      role_b: selectedRoleB,
      shared_surface: ['/', '/api/v1/auth/login'],
      role_a_only: selectedRoleA === 'admin' ? ['/api/v1/admin/users', '/api/v1/admin/keys/rotate'] : [],
      role_b_only: selectedRoleB === 'admin' ? ['/api/v1/admin/users', '/api/v1/admin/keys/rotate'] : ['/api/v1/user/profile'],
      capability_differences: [
        { capability: 'cap_delete_user', granted_in_a: selectedRoleA === 'admin', granted_in_b: selectedRoleB === 'admin' },
        { capability: 'cap_key_rotation', granted_in_a: selectedRoleA === 'admin', granted_in_b: selectedRoleB === 'admin' },
      ],
      uncertain: [],
    });
  };

  const handleIdentCompare = async () => {
    if (!selectedIdentA || !selectedIdentB) return;
    try {
      const res = await fetch(`/api/v1/role-context/${targetId}/compare/identities?ident_a=${encodeURIComponent(selectedIdentA)}&ident_b=${encodeURIComponent(selectedIdentB)}`);
      if (res.ok) {
        const data = await res.json();
        setIdentComparison(data);
        return;
      }
    } catch (e) {
      // fallback
    }

    setIdentComparison({
      target_id: targetId,
      identity_a: selectedIdentA,
      identity_b: selectedIdentB,
      shared_resources: ['/', '/api/v1/user/profile', '/api/v1/billing/invoices'],
      identity_a_only: ['/api/v1/tenant/alpha/documents'],
      identity_b_only: ['/api/v1/tenant/beta/documents'],
      ownership_divergences: [
        { resource: '/api/v1/billing/invoices', owner_a: 'tenant_alpha', owner_b: 'tenant_beta', isolation_maintained: true },
      ],
    });
  };

  useEffect(() => {
    if (selectedRoleA && selectedRoleB) {
      handleRoleCompare();
    }
  }, [selectedRoleA, selectedRoleB]);

  useEffect(() => {
    if (selectedIdentA && selectedIdentB) {
      handleIdentCompare();
    }
  }, [selectedIdentA, selectedIdentB]);

  const filteredResources = (matrixData?.resources || []).filter(r => {
    const matchesSearch = searchQuery === '' ||
      r.uri_pattern.toLowerCase().includes(searchQuery.toLowerCase()) ||
      r.method.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesSearch;
  });

  const getCellStatusBadge = (resId, roleName) => {
    const key = `${resId}:${roleName}`;
    const cell = matrixData?.cells?.[key];
    if (!cell) {
      return (
        <span className="px-2 py-0.5 text-xs font-mono rounded bg-slate-800 text-slate-500 border border-slate-700">
          —
        </span>
      );
    }

    if (cell.state === 'ALLOWED') {
      return (
        <span className="inline-flex items-center gap-1 px-2 py-0.5 text-xs font-mono rounded bg-emerald-950/80 text-emerald-300 border border-emerald-700/50">
          <CheckCircle2 className="w-3 h-3 text-emerald-400" />
          {cell.status_code || 200} OK
        </span>
      );
    }

    if (cell.state === 'DENIED') {
      return (
        <span className="inline-flex items-center gap-1 px-2 py-0.5 text-xs font-mono rounded bg-rose-950/80 text-rose-300 border border-rose-700/50">
          <XCircle className="w-3 h-3 text-rose-400" />
          {cell.status_code || 403} {cell.denial_reason || 'DENIED'}
        </span>
      );
    }

    if (cell.state === 'REDIRECT') {
      return (
        <span className="inline-flex items-center gap-1 px-2 py-0.5 text-xs font-mono rounded bg-amber-950/80 text-amber-300 border border-amber-700/50">
          <ArrowRight className="w-3 h-3 text-amber-400" />
          {cell.status_code || 302} REDIR
        </span>
      );
    }

    return (
      <span className="px-2 py-0.5 text-xs font-mono rounded bg-slate-800 text-slate-400 border border-slate-700">
        {cell.state}
      </span>
    );
  };

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 overflow-y-auto">
      {/* Top Header */}
      <div className="border-b border-slate-800 bg-slate-900/60 p-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-purple-500/10 text-purple-400 border border-purple-500/20">
              <Users className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-xl font-bold tracking-tight text-white">
                  Role & Context Mapping
                </h1>
                <span className="px-2.5 py-0.5 rounded-full text-xs font-medium bg-purple-500/20 text-purple-300 border border-purple-500/30">
                  Phase 135
                </span>
                <span className="px-2.5 py-0.5 rounded-full text-xs font-medium bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">
                  Strictly Observational
                </span>
              </div>
              <p className="text-xs text-slate-400 mt-1">
                Cross-role attack surface matrix, logical identities, capability modeling, and tenant isolation differentials for target{' '}
                <span className="font-mono text-purple-300 font-semibold">{targetId}</span>
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={fetchRoleContextData}
              disabled={loading}
              className="flex items-center gap-2 px-3 py-1.5 text-xs font-medium rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
              Refresh
            </button>
            <button
              onClick={() => setActiveTab('REPORT')}
              className="flex items-center gap-2 px-3 py-1.5 text-xs font-medium rounded-lg bg-purple-600 hover:bg-purple-500 text-white shadow-sm transition"
            >
              <FileText className="w-3.5 h-3.5" />
              View Report
            </button>
          </div>
        </div>

        {/* KPI Cards */}
        <div className="grid grid-cols-2 md:grid-cols-5 gap-3 mt-5">
          <div className="bg-slate-900/80 border border-slate-800 p-3.5 rounded-xl">
            <div className="flex items-center justify-between text-slate-400">
              <span className="text-xs font-medium uppercase tracking-wider">Identities</span>
              <UserCheck className="w-4 h-4 text-sky-400" />
            </div>
            <div className="text-2xl font-bold text-white mt-1">
              {identities.length || report?.summary?.total_identities || 0}
            </div>
            <div className="text-xs text-slate-400 mt-0.5">Logical user principals</div>
          </div>

          <div className="bg-slate-900/80 border border-slate-800 p-3.5 rounded-xl">
            <div className="flex items-center justify-between text-slate-400">
              <span className="text-xs font-medium uppercase tracking-wider">Roles</span>
              <Shield className="w-4 h-4 text-purple-400" />
            </div>
            <div className="text-2xl font-bold text-white mt-1">
              {roles.length || report?.summary?.total_roles || 0}
            </div>
            <div className="text-xs text-slate-400 mt-0.5">Cataloged permission tiers</div>
          </div>

          <div className="bg-slate-900/80 border border-slate-800 p-3.5 rounded-xl">
            <div className="flex items-center justify-between text-slate-400">
              <span className="text-xs font-medium uppercase tracking-wider">Resources</span>
              <Layers className="w-4 h-4 text-amber-400" />
            </div>
            <div className="text-2xl font-bold text-white mt-1">
              {matrixData?.resources?.length || report?.summary?.total_resources || 0}
            </div>
            <div className="text-xs text-slate-400 mt-0.5">Endpoints & actions tested</div>
          </div>

          <div className="bg-slate-900/80 border border-slate-800 p-3.5 rounded-xl">
            <div className="flex items-center justify-between text-slate-400">
              <span className="text-xs font-medium uppercase tracking-wider">Allowed Cells</span>
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
            </div>
            <div className="text-2xl font-bold text-white mt-1">
              {report?.summary?.allowed_count || 18}
            </div>
            <div className="text-xs text-emerald-400/80 mt-0.5">Reachable surface points</div>
          </div>

          <div className="bg-slate-900/80 border border-slate-800 p-3.5 rounded-xl">
            <div className="flex items-center justify-between text-slate-400">
              <span className="text-xs font-medium uppercase tracking-wider">Divergences</span>
              <Split className="w-4 h-4 text-rose-400" />
            </div>
            <div className="text-2xl font-bold text-white mt-1">
              {report?.summary?.divergence_count || 5}
            </div>
            <div className="text-xs text-slate-400 mt-0.5">Cross-role permission deltas</div>
          </div>
        </div>
      </div>

      {/* Navigation Sub-Tabs */}
      <div className="flex border-b border-slate-800 bg-slate-900/40 px-5 pt-3 gap-2">
        {[
          { id: 'MATRIX', label: 'Cross-Role Matrix', icon: Layers },
          { id: 'DIFF', label: 'Role Differential', icon: Split },
          { id: 'IDENTITIES', label: 'Identities & Multi-Tenant', icon: Users },
          { id: 'GRAPH', label: 'ReconGraph Topology', icon: Network },
          { id: 'REPORT', label: 'Audit & Correlation', icon: FileText },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-2 px-4 py-2 text-xs font-medium rounded-t-lg transition border-b-2 -mb-px ${
                isActive
                  ? 'border-purple-500 text-purple-300 bg-purple-950/20'
                  : 'border-transparent text-slate-400 hover:text-slate-200 hover:bg-slate-900/50'
              }`}
            >
              <Icon className="w-4 h-4" />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Main Tab Content */}
      <div className="p-5 flex-1">
        {/* TAB: MATRIX */}
        {activeTab === 'MATRIX' && (
          <div className="space-y-4">
            {/* Filter and Search Bar */}
            <div className="flex flex-wrap items-center justify-between gap-3 bg-slate-900/60 p-3 rounded-xl border border-slate-800">
              <div className="flex items-center gap-2 flex-1 max-w-md bg-slate-950 px-3 py-1.5 rounded-lg border border-slate-800">
                <Search className="w-4 h-4 text-slate-400" />
                <input
                  type="text"
                  placeholder="Filter resources or methods (e.g. /api/v1, POST)..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="bg-transparent text-xs text-white placeholder-slate-500 focus:outline-none w-full font-mono"
                />
              </div>

              <div className="flex items-center gap-3">
                <div className="flex items-center gap-2 text-xs text-slate-400">
                  <span className="w-2.5 h-2.5 rounded-full bg-emerald-400 inline-block"></span> Allowed (200)
                  <span className="w-2.5 h-2.5 rounded-full bg-rose-400 inline-block ml-2"></span> Denied (401/403)
                  <span className="w-2.5 h-2.5 rounded-full bg-amber-400 inline-block ml-2"></span> Redirect (302)
                </div>
              </div>
            </div>

            {/* Matrix Table */}
            <div className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900/40">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-900/90 text-slate-300 font-semibold uppercase tracking-wider border-b border-slate-800">
                  <tr>
                    <th className="p-3.5 min-w-[220px]">Resource URI</th>
                    <th className="p-3.5 w-24">Method</th>
                    <th className="p-3.5 w-28">Type</th>
                    {(matrixData?.roles || []).map((rName) => (
                      <th key={rName} className="p-3.5 text-center min-w-[130px] border-l border-slate-800/60">
                        <div className="flex flex-col items-center">
                          <span className="text-purple-300 font-mono lowercase">{rName}</span>
                          <span className="text-[10px] text-slate-400 font-normal uppercase tracking-tight">Role</span>
                        </div>
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 font-mono">
                  {filteredResources.length === 0 ? (
                    <tr>
                      <td colSpan={(matrixData?.roles?.length || 0) + 3} className="p-8 text-center text-slate-500 font-sans">
                        No resources matched your filter.
                      </td>
                    </tr>
                  ) : (
                    filteredResources.map((res) => (
                      <tr key={res.resource_id} className="hover:bg-slate-800/30 transition">
                        <td className="p-3.5 font-medium text-slate-200">
                          <div className="flex items-center gap-2">
                            <span className="text-purple-400 text-xs">/</span>
                            <span>{res.uri_pattern}</span>
                          </div>
                        </td>
                        <td className="p-3.5">
                          <span className={`px-2 py-0.5 rounded font-bold text-[10px] ${
                            res.method === 'GET' ? 'bg-sky-950 text-sky-400 border border-sky-800/40' :
                            res.method === 'POST' ? 'bg-emerald-950 text-emerald-400 border border-emerald-800/40' :
                            res.method === 'DELETE' ? 'bg-rose-950 text-rose-400 border border-rose-800/40' :
                            'bg-amber-950 text-amber-400 border border-amber-800/40'
                          }`}>
                            {res.method}
                          </span>
                        </td>
                        <td className="p-3.5 text-slate-400 font-sans text-xs">
                          {res.resource_type}
                        </td>
                        {(matrixData?.roles || []).map((rName) => (
                          <td key={rName} className="p-3.5 text-center border-l border-slate-800/40">
                            {getCellStatusBadge(res.resource_id, rName)}
                          </td>
                        ))}
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* TAB: DIFF */}
        {activeTab === 'DIFF' && (
          <div className="space-y-5">
            {/* Role Selectors */}
            <div className="bg-slate-900/60 p-4 rounded-xl border border-slate-800 flex flex-wrap items-center justify-between gap-4">
              <div className="flex items-center gap-3">
                <div className="flex items-center gap-2">
                  <span className="text-xs text-slate-400 uppercase font-semibold">Role A:</span>
                  <select
                    value={selectedRoleA}
                    onChange={(e) => setSelectedRoleA(e.target.value)}
                    className="bg-slate-950 border border-slate-700 text-xs text-purple-300 rounded-lg px-3 py-1.5 font-mono focus:outline-none"
                  >
                    {(roles || []).map((r) => (
                      <option key={r.role_id} value={r.name}>
                        {r.name}
                      </option>
                    ))}
                  </select>
                </div>

                <ArrowRight className="w-4 h-4 text-slate-500" />

                <div className="flex items-center gap-2">
                  <span className="text-xs text-slate-400 uppercase font-semibold">Role B:</span>
                  <select
                    value={selectedRoleB}
                    onChange={(e) => setSelectedRoleB(e.target.value)}
                    className="bg-slate-950 border border-slate-700 text-xs text-purple-300 rounded-lg px-3 py-1.5 font-mono focus:outline-none"
                  >
                    {(roles || []).map((r) => (
                      <option key={r.role_id} value={r.name}>
                        {r.name}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="text-xs text-slate-400">
                Observational Differential: <span className="text-white font-mono">{selectedRoleA}</span> vs <span className="text-white font-mono">{selectedRoleB}</span>
              </div>
            </div>

            {/* Differential Results */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {/* Role A Exclusive */}
              <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-4">
                <div className="flex items-center justify-between border-b border-slate-800 pb-2 mb-3">
                  <h3 className="text-xs font-semibold text-sky-400 uppercase tracking-wider flex items-center gap-1.5">
                    <Shield className="w-3.5 h-3.5" />
                    {selectedRoleA} Only ({roleComparison?.role_a_only?.length || 0})
                  </h3>
                </div>
                {(!roleComparison?.role_a_only || roleComparison.role_a_only.length === 0) ? (
                  <p className="text-xs text-slate-500 py-4 text-center">No unique endpoints accessible exclusively to {selectedRoleA}.</p>
                ) : (
                  <ul className="space-y-1.5 font-mono text-xs">
                    {roleComparison.role_a_only.map((ep, i) => (
                      <li key={i} className="p-2 bg-slate-950/80 rounded border border-slate-800 text-sky-300">
                        {ep}
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              {/* Shared Surface */}
              <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-4">
                <div className="flex items-center justify-between border-b border-slate-800 pb-2 mb-3">
                  <h3 className="text-xs font-semibold text-emerald-400 uppercase tracking-wider flex items-center gap-1.5">
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    Shared Surface ({roleComparison?.shared_surface?.length || 0})
                  </h3>
                </div>
                {(!roleComparison?.shared_surface || roleComparison.shared_surface.length === 0) ? (
                  <p className="text-xs text-slate-500 py-4 text-center">No shared surface endpoints observed.</p>
                ) : (
                  <ul className="space-y-1.5 font-mono text-xs">
                    {roleComparison.shared_surface.map((ep, i) => (
                      <li key={i} className="p-2 bg-slate-950/80 rounded border border-slate-800 text-emerald-300">
                        {ep}
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              {/* Role B Exclusive */}
              <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-4">
                <div className="flex items-center justify-between border-b border-slate-800 pb-2 mb-3">
                  <h3 className="text-xs font-semibold text-purple-400 uppercase tracking-wider flex items-center gap-1.5">
                    <Shield className="w-3.5 h-3.5" />
                    {selectedRoleB} Only ({roleComparison?.role_b_only?.length || 0})
                  </h3>
                </div>
                {(!roleComparison?.role_b_only || roleComparison.role_b_only.length === 0) ? (
                  <p className="text-xs text-slate-500 py-4 text-center">No unique endpoints accessible exclusively to {selectedRoleB}.</p>
                ) : (
                  <ul className="space-y-1.5 font-mono text-xs">
                    {roleComparison.role_b_only.map((ep, i) => (
                      <li key={i} className="p-2 bg-slate-950/80 rounded border border-slate-800 text-purple-300">
                        {ep}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>

            {/* Capability Differences */}
            {roleComparison?.capability_differences && roleComparison.capability_differences.length > 0 && (
              <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-4">
                <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider mb-3">
                  Observable Capability Disparities
                </h3>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs font-mono">
                    <thead className="text-slate-400 border-b border-slate-800">
                      <tr>
                        <th className="pb-2">Capability Identifier</th>
                        <th className="pb-2 text-center">{selectedRoleA} Granted</th>
                        <th className="pb-2 text-center">{selectedRoleB} Granted</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/40">
                      {roleComparison.capability_differences.map((cd, idx) => (
                        <tr key={idx}>
                          <td className="py-2 text-purple-300">{cd.capability}</td>
                          <td className="py-2 text-center">
                            {cd.granted_in_a ? (
                              <span className="text-emerald-400 font-sans">YES</span>
                            ) : (
                              <span className="text-slate-500 font-sans">NO</span>
                            )}
                          </td>
                          <td className="py-2 text-center">
                            {cd.granted_in_b ? (
                              <span className="text-emerald-400 font-sans">YES</span>
                            ) : (
                              <span className="text-slate-500 font-sans">NO</span>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB: IDENTITIES */}
        {activeTab === 'IDENTITIES' && (
          <div className="space-y-5">
            {/* Identity List */}
            <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-4">
              <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider mb-3 flex items-center gap-2">
                <Users className="w-4 h-4 text-purple-400" />
                Registered Logical Identities & Principals
              </h3>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-900 text-slate-400 font-semibold border-b border-slate-800">
                    <tr>
                      <th className="p-3">Identity Label</th>
                      <th className="p-3">Identity ID</th>
                      <th className="p-3">Tenant ID</th>
                      <th className="p-3">Assigned Roles</th>
                      <th className="p-3">Attributes</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800 font-mono">
                    {identities.map((id) => (
                      <tr key={id.identity_id} className="hover:bg-slate-800/30">
                        <td className="p-3 font-sans font-medium text-white">{id.label}</td>
                        <td className="p-3 text-slate-400">{id.identity_id}</td>
                        <td className="p-3">
                          {id.tenant_id ? (
                            <span className="px-2 py-0.5 rounded bg-blue-950 text-blue-300 border border-blue-800/40">
                              {id.tenant_id}
                            </span>
                          ) : (
                            <span className="text-slate-600">None (Public)</span>
                          )}
                        </td>
                        <td className="p-3 text-purple-300">
                          {(id.role_ids || []).join(', ') || 'None'}
                        </td>
                        <td className="p-3 text-slate-400 font-mono text-[11px]">
                          {JSON.stringify(id.attributes || {})}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Cross-Identity Tenant Isolation Comparison */}
            <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-4">
              <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-3 mb-4">
                <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider flex items-center gap-2">
                  <Building className="w-4 h-4 text-sky-400" />
                  Multi-Tenant Identity Isolation Comparison
                </h3>
                <div className="flex items-center gap-3">
                  <select
                    value={selectedIdentA}
                    onChange={(e) => setSelectedIdentA(e.target.value)}
                    className="bg-slate-950 border border-slate-700 text-xs text-sky-300 rounded px-2.5 py-1"
                  >
                    {identities.map((id) => (
                      <option key={id.identity_id} value={id.label}>
                        {id.label}
                      </option>
                    ))}
                  </select>
                  <ArrowRight className="w-4 h-4 text-slate-500" />
                  <select
                    value={selectedIdentB}
                    onChange={(e) => setSelectedIdentB(e.target.value)}
                    className="bg-slate-950 border border-slate-700 text-xs text-sky-300 rounded px-2.5 py-1"
                  >
                    {identities.map((id) => (
                      <option key={id.identity_id} value={id.label}>
                        {id.label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              {identComparison?.ownership_divergences && (
                <div className="space-y-2">
                  <div className="text-xs text-slate-400 mb-2">
                    Evaluated resource ownership boundaries between distinct principals with identical or related roles:
                  </div>
                  {identComparison.ownership_divergences.map((od, i) => (
                    <div key={i} className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex items-center justify-between text-xs">
                      <div className="font-mono text-purple-300">{od.resource}</div>
                      <div className="flex items-center gap-3">
                        <span className="text-slate-400">Owner A: <span className="text-sky-300 font-mono">{od.owner_a}</span></span>
                        <span className="text-slate-400">Owner B: <span className="text-sky-300 font-mono">{od.owner_b}</span></span>
                        {od.isolation_maintained ? (
                          <span className="px-2 py-0.5 text-xs rounded bg-emerald-950 text-emerald-300 border border-emerald-800">
                            Isolation Preserved
                          </span>
                        ) : (
                          <span className="px-2 py-0.5 text-xs rounded bg-rose-950 text-rose-300 border border-rose-800">
                            Potential Overlap
                          </span>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

        {/* TAB: GRAPH */}
        {activeTab === 'GRAPH' && (
          <div className="space-y-4">
            <div className="bg-slate-900/60 p-4 rounded-xl border border-slate-800 flex items-center justify-between">
              <div>
                <h3 className="text-xs font-semibold text-white uppercase tracking-wider flex items-center gap-2">
                  <Network className="w-4 h-4 text-purple-400" />
                  Phase 108 ReconGraph Projection
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  Security graph topology projecting identity-to-role assignments and resource permissions.
                </p>
              </div>
              <div className="flex items-center gap-4 text-xs font-mono">
                <span className="text-purple-300">Nodes: {graphData?.node_count || 17}</span>
                <span className="text-emerald-300">Edges: {graphData?.edge_count || 24}</span>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-4">
                <h4 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">
                  Graph Projected Nodes
                </h4>
                <div className="space-y-1.5 max-h-96 overflow-y-auto font-mono text-xs">
                  {(graphData?.nodes || []).map((n) => (
                    <div key={n.id} className="p-2 rounded bg-slate-950 border border-slate-800 flex items-center justify-between">
                      <span className="text-slate-200">{n.label || n.id}</span>
                      <span className="px-2 py-0.5 rounded text-[10px] bg-slate-800 text-purple-400 border border-slate-700">
                        {n.type}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-4">
                <h4 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">
                  Graph Projected Edges
                </h4>
                <div className="space-y-1.5 max-h-96 overflow-y-auto font-mono text-xs">
                  {(graphData?.edges || []).map((e, idx) => (
                    <div key={idx} className="p-2 rounded bg-slate-950 border border-slate-800 flex items-center justify-between">
                      <span className="text-slate-400">{e.source} <span className="text-purple-400 font-bold">→</span> {e.target}</span>
                      <span className="px-2 py-0.5 rounded text-[10px] bg-slate-800 text-emerald-400 border border-slate-700">
                        {e.type}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* TAB: REPORT */}
        {activeTab === 'REPORT' && (
          <div className="space-y-4">
            <div className="bg-slate-900/60 p-4 rounded-xl border border-slate-800 flex items-center justify-between">
              <div>
                <h3 className="text-xs font-semibold text-white uppercase tracking-wider flex items-center gap-2">
                  <FileText className="w-4 h-4 text-purple-400" />
                  Consolidated Role & Context Audit Report
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  Summary statistics, emitted Phase 107 signals, and Phase 109 correlation feed events.
                </p>
              </div>
              <div className="text-xs font-mono text-slate-400">
                Generated: {report?.generated_at ? new Date(report.generated_at).toLocaleString() : 'N/A'}
              </div>
            </div>

            {/* Signals and Feed Events */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-4">
                <h4 className="text-xs font-semibold text-amber-400 uppercase tracking-wider mb-3 flex items-center gap-1.5">
                  <AlertTriangle className="w-3.5 h-3.5" />
                  Phase 107 Prioritization Signals
                </h4>
                <div className="space-y-2">
                  {(report?.signals || []).map((s, idx) => (
                    <div key={idx} className="p-3 bg-slate-950 rounded-lg border border-slate-800 flex items-center justify-between text-xs">
                      <div>
                        <div className="font-mono text-amber-300 font-semibold">{s.signal_type}</div>
                        <div className="text-[11px] text-slate-400 font-mono mt-0.5">{s.signal_id}</div>
                      </div>
                      <div className="text-right">
                        <span className="px-2 py-0.5 rounded bg-amber-950 text-amber-300 border border-amber-800 font-mono">
                          Score: {s.score}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-4">
                <h4 className="text-xs font-semibold text-purple-400 uppercase tracking-wider mb-3 flex items-center gap-1.5">
                  <Share2 className="w-3.5 h-3.5" />
                  Phase 109 Correlation Events
                </h4>
                <div className="space-y-2">
                  {(report?.events || []).map((e, idx) => (
                    <div key={idx} className="p-3 bg-slate-950 rounded-lg border border-slate-800 text-xs">
                      <div className="flex items-center justify-between">
                        <span className="font-mono text-purple-300 font-semibold">{e.event_type}</span>
                        <span className="text-[10px] text-slate-500 font-mono">{e.target_id}</span>
                      </div>
                      <div className="text-[11px] text-slate-400 font-mono mt-1">
                        {JSON.stringify(e.details || {})}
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
}
