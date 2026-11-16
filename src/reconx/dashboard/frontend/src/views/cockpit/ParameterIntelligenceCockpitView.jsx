import React, { useState, useEffect } from 'react';
import {
  Sliders,
  Search,
  Filter,
  Shield,
  Eye,
  Lock,
  Globe,
  Database,
  Code2,
  GitCompare,
  FileText,
  AlertTriangle,
  CheckCircle2,
  Clock,
  Layers,
  Sparkles,
  Download,
  Terminal,
  ExternalLink,
  ChevronRight,
  Crosshair,
  RefreshCw,
  Zap,
  Tag,
  Key,
  Users
} from 'lucide-react';

export default function ParameterIntelligenceCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('ALL_PARAMETERS');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedLocation, setSelectedLocation] = useState('ALL');
  const [selectedRole, setSelectedRole] = useState('ALL');
  const [selectedContext, setSelectedContext] = useState('ALL');
  const [sensitiveOnly, setSensitiveOnly] = useState(false);
  const [urlLikeOnly, setUrlLikeOnly] = useState(false);
  const [selectedParam, setSelectedParam] = useState(null);
  const [loading, setLoading] = useState(false);

  // Data states
  const [parameters, setParameters] = useState([]);
  const [scorecard, setScorecard] = useState(null);
  const [conflicts, setConflicts] = useState([]);
  const [signals, setSignals] = useState([]);
  const [relationships, setRelationships] = useState([]);

  const targetId = activeProject?.target || 'saas-app.enterprise.io';

  useEffect(() => {
    fetchData();
  }, [targetId]);

  const fetchData = async () => {
    setLoading(true);
    try {
      // 1. Fetch parameters
      const paramsRes = await fetch(`/api/v1/parameter-intel/${targetId}/list`);
      if (paramsRes.ok) {
        const data = await paramsRes.json();
        setParameters(data.parameters || []);
      }

      // 2. Fetch coverage scorecard
      const scoreRes = await fetch(`/api/v1/parameter-intel/${targetId}/coverage`);
      if (scoreRes.ok) {
        const scoreData = await scoreRes.json();
        setScorecard(scoreData);
      }

      // 3. Fetch schema conflicts
      const confRes = await fetch(`/api/v1/parameter-intel/${targetId}/conflicts`);
      if (confRes.ok) {
        const confData = await confRes.json();
        setConflicts(confData.conflicts || []);
      }

      // 4. Fetch signals
      const sigRes = await fetch(`/api/v1/parameter-intel/${targetId}/signals`);
      if (sigRes.ok) {
        const sigData = await sigRes.json();
        setSignals(sigData.signals || []);
      }

      // 5. Fetch relationships
      const relRes = await fetch(`/api/v1/parameter-intel/${targetId}/relationships`);
      if (relRes.ok) {
        const relData = await relRes.json();
        setRelationships(relData.relationships || []);
      }
    } catch (err) {
      console.error('Failed to load parameter intelligence:', err);
    } finally {
      setLoading(false);
    }
  };

  // Filtered parameters
  const filteredParameters = parameters.filter((p) => {
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      const matchName = p.normalized_name?.toLowerCase().includes(q) || p.raw_name?.toLowerCase().includes(q);
      const matchEp = p.endpoint_url?.toLowerCase().includes(q);
      const matchRole = p.role?.toLowerCase().includes(q);
      if (!matchName && !matchEp && !matchRole) return false;
    }
    if (selectedLocation !== 'ALL' && p.location !== selectedLocation.toLowerCase()) {
      return false;
    }
    if (selectedRole !== 'ALL' && p.role !== selectedRole.toLowerCase()) {
      return false;
    }
    if (selectedContext !== 'ALL' && !p.observed_contexts?.includes(selectedContext.toLowerCase())) {
      return false;
    }
    if (sensitiveOnly && !p.value_metadata?.is_sensitive) {
      return false;
    }
    if (urlLikeOnly && !p.value_metadata?.is_url_like) {
      return false;
    }
    return true;
  });

  // Group by endpoint for Endpoint tab
  const endpointGroups = {};
  filteredParameters.forEach((p) => {
    const key = `${p.http_method} ${p.endpoint_url}`;
    if (!endpointGroups[key]) endpointGroups[key] = [];
    endpointGroups[key].push(p);
  });

  const exportData = (format) => {
    window.open(`/api/v1/parameter-intel/${targetId}/export?format=${format}`, '_blank');
  };

  return (
    <div className="flex flex-col h-full bg-[#0a0c10] text-gray-200">
      {/* Header */}
      <div className="border-b border-gray-800 bg-[#0d1117] px-6 py-4 flex items-center justify-between">
        <div className="flex items-center space-x-3">
          <div className="p-2.5 bg-blue-500/10 border border-blue-500/30 rounded-lg text-blue-400">
            <Sliders className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <h1 className="text-lg font-bold text-white tracking-wide">Universal Parameter Intelligence</h1>
              <span className="text-xs px-2 py-0.5 rounded-full bg-blue-900/40 text-blue-300 border border-blue-700/50 font-mono">
                GEN 5 FOUNDATION
              </span>
            </div>
            <p className="text-xs text-gray-400 mt-0.5">
              Input attack surface mapping across queries, paths, forms, JSON, XML, headers & session contexts
            </p>
          </div>
        </div>

        <div className="flex items-center space-x-3">
          <button
            onClick={() => fetchData()}
            disabled={loading}
            className="flex items-center space-x-1.5 px-3 py-1.5 bg-gray-800 hover:bg-gray-700 border border-gray-700 rounded-md text-xs font-medium text-gray-300 transition-colors"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>

          <div className="flex items-center space-x-1 bg-gray-800/80 border border-gray-700 rounded-md p-0.5">
            <button
              onClick={() => exportData('json')}
              className="px-2.5 py-1 text-xs text-gray-300 hover:text-white hover:bg-gray-700 rounded transition-colors"
            >
              JSON
            </button>
            <button
              onClick={() => exportData('csv')}
              className="px-2.5 py-1 text-xs text-gray-300 hover:text-white hover:bg-gray-700 rounded transition-colors"
            >
              CSV
            </button>
            <button
              onClick={() => exportData('md')}
              className="px-2.5 py-1 text-xs text-gray-300 hover:text-white hover:bg-gray-700 rounded transition-colors"
            >
              MD
            </button>
          </div>
        </div>
      </div>

      {/* Metric Quick Strip */}
      <div className="grid grid-cols-6 gap-3 px-6 py-3 bg-[#0d1117]/60 border-b border-gray-800 text-xs">
        <div className="bg-[#161b22] p-2.5 rounded border border-gray-800">
          <div className="text-gray-400 text-[11px]">Total Inputs</div>
          <div className="text-lg font-bold text-white mt-0.5">{scorecard?.total_parameters || parameters.length}</div>
        </div>
        <div className="bg-[#161b22] p-2.5 rounded border border-gray-800">
          <div className="text-gray-400 text-[11px]">Unique Endpoints</div>
          <div className="text-lg font-bold text-cyan-400 mt-0.5">{scorecard?.total_endpoints || Object.keys(endpointGroups).length}</div>
        </div>
        <div className="bg-[#161b22] p-2.5 rounded border border-gray-800">
          <div className="text-gray-400 text-[11px]">Runtime Observed</div>
          <div className="text-lg font-bold text-green-400 mt-0.5">{scorecard?.runtime_observed_count || 0}</div>
        </div>
        <div className="bg-[#161b22] p-2.5 rounded border border-gray-800">
          <div className="text-gray-400 text-[11px]">Sensitive Inputs</div>
          <div className="text-lg font-bold text-red-400 mt-0.5">{scorecard?.sensitive_parameters_count || 0}</div>
        </div>
        <div className="bg-[#161b22] p-2.5 rounded border border-gray-800">
          <div className="text-gray-400 text-[11px]">SSRF Candidates</div>
          <div className="text-lg font-bold text-amber-400 mt-0.5">{scorecard?.url_like_parameters_count || 0}</div>
        </div>
        <div className="bg-[#161b22] p-2.5 rounded border border-gray-800">
          <div className="text-gray-400 text-[11px]">Schema Conflicts</div>
          <div className="text-lg font-bold text-purple-400 mt-0.5">{conflicts.length}</div>
        </div>
      </div>

      {/* Tabs Bar */}
      <div className="border-b border-gray-800 bg-[#0d1117] px-6 flex items-center space-x-6 text-sm">
        {[
          { id: 'ALL_PARAMETERS', label: 'All Inputs', count: filteredParameters.length },
          { id: 'BY_ENDPOINT', label: 'By Endpoint', count: Object.keys(endpointGroups).length },
          { id: 'BY_CONTEXT', label: 'Context Visibility', icon: Users },
          { id: 'SCHEMA_VS_RUNTIME', label: 'Schema vs Runtime', count: conflicts.length },
          { id: 'RELATIONSHIPS', label: 'Relationships', count: relationships.length },
          { id: 'COVERAGE_SCORECARD', label: 'Surface Scorecard', icon: Sparkles },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`py-3 font-medium transition-colors flex items-center space-x-1.5 border-b-2 ${
              activeTab === tab.id
                ? 'border-blue-500 text-blue-400'
                : 'border-transparent text-gray-400 hover:text-gray-200'
            }`}
          >
            <span>{tab.label}</span>
            {tab.count !== undefined && (
              <span className={`text-[11px] px-1.5 py-0.2 rounded-full ${
                activeTab === tab.id ? 'bg-blue-500/20 text-blue-300' : 'bg-gray-800 text-gray-400'
              }`}>
                {tab.count}
              </span>
            )}
          </button>
        ))}
      </div>

      {/* Main Content Area */}
      <div className="flex-1 overflow-y-auto p-6">
        {/* TAB 1: ALL PARAMETERS */}
        {activeTab === 'ALL_PARAMETERS' && (
          <div className="space-y-4">
            {/* Filter Bar */}
            <div className="flex flex-wrap items-center justify-between gap-3 bg-[#161b22] p-3 rounded-lg border border-gray-800 text-xs">
              <div className="flex items-center space-x-2 flex-1 min-w-[280px]">
                <Search className="w-4 h-4 text-gray-400" />
                <input
                  type="text"
                  placeholder="Search input name, endpoint, or role..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="bg-gray-900 border border-gray-700 rounded px-2.5 py-1 text-gray-200 placeholder-gray-500 w-full focus:outline-none focus:border-blue-500"
                />
              </div>

              <div className="flex items-center space-x-2">
                <span className="text-gray-400">Location:</span>
                <select
                  value={selectedLocation}
                  onChange={(e) => setSelectedLocation(e.target.value)}
                  className="bg-gray-900 border border-gray-700 rounded px-2 py-1 text-gray-200 focus:outline-none"
                >
                  <option value="ALL">All Locations</option>
                  <option value="QUERY">Query</option>
                  <option value="PATH">Path</option>
                  <option value="JSON">JSON</option>
                  <option value="FORM">Form</option>
                  <option value="MULTIPART">Multipart</option>
                  <option value="HEADER">Header</option>
                  <option value="COOKIE">Cookie</option>
                </select>
              </div>

              <div className="flex items-center space-x-2">
                <span className="text-gray-400">Role:</span>
                <select
                  value={selectedRole}
                  onChange={(e) => setSelectedRole(e.target.value)}
                  className="bg-gray-900 border border-gray-700 rounded px-2 py-1 text-gray-200 focus:outline-none"
                >
                  <option value="ALL">All Roles</option>
                  <option value="IDENTIFIER">Identifier</option>
                  <option value="SEARCH">Search</option>
                  <option value="FILTER">Filter</option>
                  <option value="SORT">Sort</option>
                  <option value="PAGINATION">Pagination</option>
                  <option value="AUTHENTICATION">Authentication</option>
                  <option value="REDIRECT">Redirect</option>
                </select>
              </div>

              <div className="flex items-center space-x-4 pl-2 border-l border-gray-700">
                <label className="flex items-center space-x-1.5 cursor-pointer text-gray-300">
                  <input
                    type="checkbox"
                    checked={sensitiveOnly}
                    onChange={(e) => setSensitiveOnly(e.target.checked)}
                    className="rounded bg-gray-900 border-gray-700 text-red-500 focus:ring-0"
                  />
                  <span>🔒 Sensitive</span>
                </label>

                <label className="flex items-center space-x-1.5 cursor-pointer text-gray-300">
                  <input
                    type="checkbox"
                    checked={urlLikeOnly}
                    onChange={(e) => setUrlLikeOnly(e.target.checked)}
                    className="rounded bg-gray-900 border-gray-700 text-amber-500 focus:ring-0"
                  />
                  <span>🌐 URL-Like (SSRF)</span>
                </label>
              </div>
            </div>

            {/* Parameters Table */}
            <div className="bg-[#161b22] rounded-lg border border-gray-800 overflow-hidden">
              <table className="w-full text-left text-xs border-collapse">
                <thead>
                  <tr className="bg-gray-900/60 border-b border-gray-800 text-gray-400 font-semibold">
                    <th className="py-2.5 px-3">Input Name</th>
                    <th className="py-2.5 px-3">Location</th>
                    <th className="py-2.5 px-3">Endpoint & Method</th>
                    <th className="py-2.5 px-3">Role</th>
                    <th className="py-2.5 px-3">Data Type</th>
                    <th className="py-2.5 px-3">Sample (Redacted)</th>
                    <th className="py-2.5 px-3">Observation</th>
                    <th className="py-2.5 px-3">Confidence</th>
                    <th className="py-2.5 px-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-800">
                  {filteredParameters.length === 0 ? (
                    <tr>
                      <td colSpan={9} className="py-8 text-center text-gray-500">
                        No parameters match the selected criteria.
                      </td>
                    </tr>
                  ) : (
                    filteredParameters.map((param) => (
                      <tr key={param.id} className="hover:bg-gray-800/40 transition-colors">
                        <td className="py-2.5 px-3 font-mono font-medium text-cyan-300">
                          <div className="flex items-center space-x-1.5">
                            <span>{param.normalized_name}</span>
                            {param.value_metadata?.is_sensitive && (
                              <span className="text-red-400 text-[10px]" title="Sensitive Credential">🔒</span>
                            )}
                            {param.value_metadata?.is_url_like && (
                              <span className="text-amber-400 text-[10px]" title="URL-Like Input">🌐</span>
                            )}
                          </div>
                          {param.raw_name !== param.normalized_name && (
                            <div className="text-[10px] text-gray-500 font-sans">raw: {param.raw_name}</div>
                          )}
                        </td>
                        <td className="py-2.5 px-3">
                          <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-blue-950 text-blue-300 border border-blue-800/50">
                            {param.location}
                          </span>
                        </td>
                        <td className="py-2.5 px-3 font-mono">
                          <div className="flex items-center space-x-1.5">
                            <span className="text-purple-400 font-semibold text-[10px]">{param.http_method}</span>
                            <span className="text-gray-300 truncate max-w-xs">{param.endpoint_url}</span>
                          </div>
                        </td>
                        <td className="py-2.5 px-3">
                          <span className="text-gray-300 capitalize">{param.role}</span>
                        </td>
                        <td className="py-2.5 px-3 font-mono text-gray-400">
                          {param.value_metadata?.data_type || 'unknown'}
                          {param.value_metadata?.is_array && '[]'}
                        </td>
                        <td className="py-2.5 px-3 font-mono text-gray-400 truncate max-w-[140px]">
                          {param.value_metadata?.sample_value_redacted || '—'}
                        </td>
                        <td className="py-2.5 px-3">
                          <span className={`px-2 py-0.5 rounded text-[10px] ${
                            param.observation_state === 'observed'
                              ? 'bg-green-950 text-green-300 border border-green-800/50'
                              : 'bg-yellow-950 text-yellow-300 border border-yellow-800/50'
                          }`}>
                            {param.observation_state}
                          </span>
                        </td>
                        <td className="py-2.5 px-3">
                          <span className="text-blue-400 font-medium capitalize">
                            {param.confidence_level} ({Math.round(param.confidence_score * 100)}%)
                          </span>
                        </td>
                        <td className="py-2.5 px-3 text-right">
                          <button
                            onClick={() => setSelectedParam(param)}
                            className="px-2 py-1 text-xs text-blue-400 hover:text-blue-300 hover:bg-blue-500/10 rounded transition-colors"
                          >
                            Inspect
                          </button>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* TAB 2: BY ENDPOINT */}
        {activeTab === 'BY_ENDPOINT' && (
          <div className="space-y-4">
            {Object.keys(endpointGroups).map((epKey) => (
              <div key={epKey} className="bg-[#161b22] rounded-lg border border-gray-800 p-4">
                <div className="flex items-center justify-between pb-3 border-b border-gray-800">
                  <div className="flex items-center space-x-2">
                    <span className="px-2 py-0.5 rounded text-xs font-mono font-bold bg-purple-950 text-purple-300 border border-purple-800/50">
                      {epKey.split(' ')[0]}
                    </span>
                    <span className="text-sm font-mono text-white font-semibold">{epKey.split(' ').slice(1).join(' ')}</span>
                  </div>
                  <span className="text-xs text-gray-400 bg-gray-900 px-2 py-0.5 rounded-full border border-gray-800">
                    {endpointGroups[epKey].length} inputs
                  </span>
                </div>

                <div className="grid grid-cols-3 gap-2.5 mt-3">
                  {endpointGroups[epKey].map((p) => (
                    <div
                      key={p.id}
                      onClick={() => setSelectedParam(p)}
                      className="bg-gray-900/60 p-2.5 rounded border border-gray-800 hover:border-blue-500/50 cursor-pointer transition-all flex flex-col justify-between"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-mono text-cyan-300 font-semibold text-xs">{p.normalized_name}</span>
                        <span className="text-[10px] font-mono text-gray-500">{p.location}</span>
                      </div>
                      <div className="flex items-center justify-between text-[11px] text-gray-400 mt-2">
                        <span className="capitalize">{p.role}</span>
                        <span className="font-mono text-gray-500">{p.value_metadata?.data_type}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}

        {/* TAB 3: CONTEXT VISIBILITY */}
        {activeTab === 'BY_CONTEXT' && (
          <div className="bg-[#161b22] rounded-lg border border-gray-800 p-6 space-y-6">
            <div>
              <h2 className="text-base font-bold text-white">Multi-Context Input Visibility Matrix</h2>
              <p className="text-xs text-gray-400 mt-1">
                Shows which session roles and authentication tiers observe specific input parameters
              </p>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs border-collapse">
                <thead>
                  <tr className="bg-gray-900/80 border-b border-gray-800 text-gray-400 font-semibold">
                    <th className="py-2.5 px-3">Parameter Name</th>
                    <th className="py-2.5 px-3">Endpoint</th>
                    <th className="py-2.5 px-3 text-center">Anonymous</th>
                    <th className="py-2.5 px-3 text-center">User</th>
                    <th className="py-2.5 px-3 text-center">Manager</th>
                    <th className="py-2.5 px-3 text-center">Admin</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-800">
                  {parameters.slice(0, 25).map((p) => {
                    const ctx = p.observed_contexts || [];
                    return (
                      <tr key={p.id} className="hover:bg-gray-800/40">
                        <td className="py-2.5 px-3 font-mono font-medium text-cyan-300">{p.normalized_name}</td>
                        <td className="py-2.5 px-3 font-mono text-gray-400 truncate max-w-xs">{p.endpoint_url}</td>
                        <td className="py-2.5 px-3 text-center">
                          {ctx.includes('anonymous') ? (
                            <span className="text-green-400 font-bold">✓</span>
                          ) : (
                            <span className="text-gray-600">—</span>
                          )}
                        </td>
                        <td className="py-2.5 px-3 text-center">
                          {ctx.includes('user') ? (
                            <span className="text-green-400 font-bold">✓</span>
                          ) : (
                            <span className="text-gray-600">—</span>
                          )}
                        </td>
                        <td className="py-2.5 px-3 text-center">
                          {ctx.includes('manager') ? (
                            <span className="text-green-400 font-bold">✓</span>
                          ) : (
                            <span className="text-gray-600">—</span>
                          )}
                        </td>
                        <td className="py-2.5 px-3 text-center">
                          {ctx.includes('admin') ? (
                            <span className="text-green-400 font-bold">✓</span>
                          ) : (
                            <span className="text-gray-600">—</span>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* TAB 4: SCHEMA VS RUNTIME */}
        {activeTab === 'SCHEMA_VS_RUNTIME' && (
          <div className="space-y-4">
            <div className="bg-[#161b22] p-4 rounded-lg border border-gray-800">
              <h2 className="text-base font-bold text-white">Schema vs Runtime Discrepancies</h2>
              <p className="text-xs text-gray-400 mt-1">
                Discrepancies highlight shadow inputs (undeclared in API schemas) and dormant inputs (declared but unobserved)
              </p>
            </div>

            {conflicts.length === 0 ? (
              <div className="bg-[#161b22] p-8 text-center rounded-lg border border-gray-800 text-gray-400 text-xs">
                Zero schema vs runtime discrepancies observed.
              </div>
            ) : (
              <div className="space-y-3">
                {conflicts.map((c, idx) => (
                  <div key={idx} className="bg-[#161b22] p-4 rounded-lg border border-purple-900/40 space-y-2">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center space-x-2">
                        <span className="px-2 py-0.5 rounded text-[10px] font-mono uppercase bg-purple-950 text-purple-300 border border-purple-800">
                          {c.discrepancy_type}
                        </span>
                        <span className="font-mono text-cyan-300 font-semibold text-xs">{c.parameter_name}</span>
                      </div>
                      <span className="text-[11px] font-mono text-gray-400">{c.endpoint_url}</span>
                    </div>
                    <p className="text-xs text-gray-300">{c.explanation}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* TAB 5: RELATIONSHIPS */}
        {activeTab === 'RELATIONSHIPS' && (
          <div className="space-y-4">
            <div className="bg-[#161b22] p-4 rounded-lg border border-gray-800">
              <h2 className="text-base font-bold text-white">Input Co-Occurrence & Semantic Groups</h2>
              <p className="text-xs text-gray-400 mt-1">
                Parameters that travel together or perform coordinated functions (e.g. pagination, sorting)
              </p>
            </div>

            <div className="grid grid-cols-2 gap-3">
              {relationships.map((rel, idx) => (
                <div key={idx} className="bg-[#161b22] p-3 rounded-lg border border-gray-800 space-y-2 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-blue-950 text-blue-300 border border-blue-800/50">
                      {rel.relation_type}
                    </span>
                    <span className="text-[11px] text-gray-400">weight: {rel.weight}</span>
                  </div>
                  <div className="flex items-center space-x-2 font-mono text-xs">
                    <span className="text-cyan-300">{rel.source_param_id}</span>
                    <span className="text-gray-500">↔</span>
                    <span className="text-cyan-300">{rel.target_param_id}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* TAB 6: COVERAGE SCORECARD */}
        {activeTab === 'COVERAGE_SCORECARD' && scorecard && (
          <div className="space-y-6">
            <div className="bg-[#161b22] p-6 rounded-lg border border-gray-800 space-y-4">
              <h2 className="text-base font-bold text-white">Surface Discovery Depth</h2>
              <div className="grid grid-cols-4 gap-4 text-xs">
                <div className="bg-gray-900 p-3 rounded border border-gray-800">
                  <div className="text-gray-400">Total Inputs Discovered</div>
                  <div className="text-xl font-bold text-white mt-1">{scorecard.total_parameters}</div>
                </div>
                <div className="bg-gray-900 p-3 rounded border border-gray-800">
                  <div className="text-gray-400">Endpoints Covered</div>
                  <div className="text-xl font-bold text-cyan-400 mt-1">{scorecard.total_endpoints}</div>
                </div>
                <div className="bg-gray-900 p-3 rounded border border-gray-800">
                  <div className="text-gray-400">Runtime Confirmation Rate</div>
                  <div className="text-xl font-bold text-green-400 mt-1">
                    {Math.round(scorecard.runtime_confirmation_ratio * 100)}%
                  </div>
                </div>
                <div className="bg-gray-900 p-3 rounded border border-gray-800">
                  <div className="text-gray-400">Schema Documented Rate</div>
                  <div className="text-xl font-bold text-purple-400 mt-1">
                    {Math.round(scorecard.schema_documented_ratio * 100)}%
                  </div>
                </div>
              </div>

              <div className="mt-6">
                <h3 className="text-xs font-semibold text-gray-300 uppercase tracking-wider mb-2">Location Breakdown</h3>
                <div className="grid grid-cols-4 gap-2 text-xs">
                  {Object.entries(scorecard.by_location || {}).map(([loc, cnt]) => (
                    <div key={loc} className="flex justify-between items-center bg-gray-900 px-3 py-2 rounded border border-gray-800">
                      <span className="font-mono text-gray-300 uppercase">{loc}</span>
                      <span className="font-bold text-blue-400">{cnt}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Parameter Inspection Modal / Drawer */}
      {selectedParam && (
        <div className="fixed inset-0 bg-black/70 flex items-center justify-center p-4 z-50">
          <div className="bg-[#161b22] border border-gray-700 rounded-lg max-w-2xl w-full p-6 space-y-4 shadow-2xl">
            <div className="flex items-center justify-between border-b border-gray-800 pb-3">
              <div className="flex items-center space-x-2">
                <span className="text-base font-bold text-white font-mono">{selectedParam.normalized_name}</span>
                <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-blue-950 text-blue-300 border border-blue-800">
                  {selectedParam.location}
                </span>
              </div>
              <button
                onClick={() => setSelectedParam(null)}
                className="text-gray-400 hover:text-white text-sm"
              >
                ✕
              </button>
            </div>

            <div className="grid grid-cols-2 gap-4 text-xs font-mono">
              <div>
                <span className="text-gray-500">ID:</span>
                <div className="text-gray-300 truncate">{selectedParam.id}</div>
              </div>
              <div>
                <span className="text-gray-500">Endpoint:</span>
                <div className="text-gray-300">{selectedParam.http_method} {selectedParam.endpoint_url}</div>
              </div>
              <div>
                <span className="text-gray-500">Data Type:</span>
                <div className="text-gray-300">{selectedParam.value_metadata?.data_type}</div>
              </div>
              <div>
                <span className="text-gray-500">Role:</span>
                <div className="text-gray-300 capitalize">{selectedParam.role}</div>
              </div>
              <div>
                <span className="text-gray-500">Observation State:</span>
                <div className="text-gray-300 capitalize">{selectedParam.observation_state}</div>
              </div>
              <div>
                <span className="text-gray-500">Confidence:</span>
                <div className="text-gray-300 capitalize">{selectedParam.confidence_level} ({selectedParam.confidence_score})</div>
              </div>
              <div>
                <span className="text-gray-500">Sample Value (Redacted):</span>
                <div className="text-gray-300 truncate">{selectedParam.value_metadata?.sample_value_redacted || 'None'}</div>
              </div>
              <div>
                <span className="text-gray-500">Observed Contexts:</span>
                <div className="text-gray-300">{selectedParam.observed_contexts?.join(', ') || 'None'}</div>
              </div>
            </div>

            <div className="pt-2 flex justify-end">
              <button
                onClick={() => setSelectedParam(null)}
                className="px-4 py-1.5 bg-gray-800 hover:bg-gray-700 text-gray-200 rounded text-xs font-medium"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
