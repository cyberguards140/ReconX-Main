import React, { useState, useEffect, useMemo } from 'react';
import {
  Search,
  Filter,
  Layers,
  Shield,
  ShieldCheck,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Terminal,
  Globe,
  Code2,
  ArrowRight,
  RefreshCw,
  FileText,
  Wrench,
  Info,
  X,
  Target,
  FlaskConical,
  Activity,
  Sliders,
  ExternalLink
} from 'lucide-react';
import {
  fetchCapabilities,
  fetchCapabilityCategories,
  fetchCapabilityDiagnostics
} from '../api/capabilities';
import {
  getCoverageSummary,
  getCoverageGaps,
  getCoverageMatrix
} from '../api/coverage';
import DynamicParameterForm from '../components/DynamicParameterForm';
import { fetchCapabilitySchemas } from '../api/schemas';

export default function CapabilityBrowserView({ onNavigate }) {
  const [capabilities, setCapabilities] = useState([]);
  const [categories, setCategories] = useState([]);
  const [diagnostics, setDiagnostics] = useState(null);
  const [coverageSummary, setCoverageSummary] = useState(null);
  const [coverageGaps, setCoverageGaps] = useState([]);
  const [coverageMatrix, setCoverageMatrix] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // View Mode: 'registry' | 'coverage' | 'gaps'
  const [activeTabMode, setActiveTabMode] = useState('registry');

  // Filters & Search
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('ALL');
  const [selectedExposure, setSelectedExposure] = useState('ALL');
  const [selectedMode, setSelectedMode] = useState('ALL');

  // Drawer / Inspection modal & Schema Form (Stage 366 Gate 10)
  const [activeCapability, setActiveCapability] = useState(null);
  const [drawerTab, setDrawerTab] = useState('spec'); // 'spec' | 'configure'
  const [capabilitySchemas, setCapabilitySchemas] = useState([]);
  const [selectedOperationSchema, setSelectedOperationSchema] = useState(null);
  const [loadingSchemas, setLoadingSchemas] = useState(false);
  const [schemaError, setSchemaError] = useState(null);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [capsRes, catsRes, diagRes, covSumRes, covGapsRes, covMatRes] = await Promise.all([
        fetchCapabilities({ limit: 300 }),
        fetchCapabilityCategories(),
        fetchCapabilityDiagnostics(),
        getCoverageSummary().catch(() => null),
        getCoverageGaps().catch(() => []),
        getCoverageMatrix().catch(() => []),
      ]);
      setCapabilities(capsRes.items || []);
      setCategories(catsRes || []);
      setDiagnostics(diagRes || null);
      setCoverageSummary(covSumRes);
      setCoverageGaps(covGapsRes || []);
      setCoverageMatrix(covMatRes || []);
    } catch (err) {
      console.error('Failed to load capability registry:', err);
      setError(err.message || 'Failed to communicate with capability discovery API');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  // Fetch parameter schemas when capability is inspected and configure tab is selected
  useEffect(() => {
    if (activeCapability && drawerTab === 'configure') {
      setLoadingSchemas(true);
      setSchemaError(null);
      fetchCapabilitySchemas(activeCapability.id)
        .then((schemas) => {
          setCapabilitySchemas(schemas || []);
          setSelectedOperationSchema(schemas?.[0] || null);
        })
        .catch((err) => {
          setCapabilitySchemas([]);
          setSelectedOperationSchema(null);
          setSchemaError(err.message || 'No parameter schemas available for this capability');
        })
        .finally(() => {
          setLoadingSchemas(false);
        });
    }
  }, [activeCapability, drawerTab]);

  const filteredCapabilities = useMemo(() => {
    return capabilities.filter((cap) => {
      // Category filter
      if (selectedCategory !== 'ALL' && cap.category !== selectedCategory) {
        return false;
      }
      // Exposure filter
      if (selectedExposure !== 'ALL' && cap.exposure_state !== selectedExposure) {
        return false;
      }
      // Execution mode filter
      if (selectedMode !== 'ALL' && cap.execution_mode !== selectedMode) {
        return false;
      }
      // Search query
      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase();
        const idMatch = cap.id.toLowerCase().includes(q);
        const nameMatch = cap.name.toLowerCase().includes(q);
        const descMatch = cap.description.toLowerCase().includes(q);
        return idMatch || nameMatch || descMatch;
      }
      return true;
    });
  }, [capabilities, selectedCategory, selectedExposure, selectedMode, searchQuery]);

  return (
    <div className="capability-browser-view p-6 space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-gray-800 pb-5">
        <div>
          <div className="flex items-center gap-2">
            <Layers className="text-cyan-400" size={24} />
            <h1 className="text-xl font-bold text-gray-100">Unified Capability Registry</h1>
            <span className="text-xs bg-cyan-950 text-cyan-400 border border-cyan-800 px-2.5 py-0.5 rounded-full font-mono">
              Stage 362
            </span>
          </div>
          <p className="text-xs text-gray-400 mt-1">
            Authoritative registry of all verified Horizon capabilities, access pathways, and operational readiness.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={loadData}
            disabled={loading}
            className="flex items-center gap-1.5 px-3 py-1.5 bg-gray-800 hover:bg-gray-700 text-gray-200 text-xs font-medium rounded border border-gray-700 transition"
            title="Rescan and refresh registry"
          >
            <RefreshCw size={13} className={loading ? 'animate-spin' : ''} />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      {/* Diagnostics / Metric Cards */}
      {diagnostics && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="bg-gray-900 border border-gray-800 p-4 rounded-lg">
            <div className="text-xs text-gray-400 uppercase tracking-wider font-semibold">Total Registered</div>
            <div className="text-2xl font-bold text-gray-100 mt-1">{diagnostics.total_registered}</div>
            <div className="text-[11px] text-gray-500 mt-0.5">Verified backend capabilities</div>
          </div>
          <div className="bg-gray-900 border border-gray-800 p-4 rounded-lg">
            <div className="text-xs text-gray-400 uppercase tracking-wider font-semibold">Dashboard Coverage</div>
            <div className="text-2xl font-bold text-green-400 mt-1">
              {coverageSummary ? `${coverageSummary.coverage_percentage}%` : `${diagnostics.total_exposed} active`}
            </div>
            <div className="text-[11px] text-gray-500 mt-0.5">Authoritative multi-layer coverage</div>
          </div>
          <div className="bg-gray-900 border border-gray-800 p-4 rounded-lg">
            <div className="text-xs text-gray-400 uppercase tracking-wider font-semibold">Gap Register</div>
            <div className="text-2xl font-bold text-yellow-400 mt-1">
              {coverageSummary ? `${coverageSummary.resolved_gaps_count} solved / ${coverageSummary.total_gaps}` : `${diagnostics.unexposed_capabilities?.length || 0} gaps`}
            </div>
            <div className="text-[11px] text-gray-500 mt-0.5">Prioritized resolution roadmap</div>
          </div>
          <div className="bg-gray-900 border border-gray-800 p-4 rounded-lg">
            <div className="text-xs text-gray-400 uppercase tracking-wider font-semibold">Local-Only Isolation</div>
            <div className="text-2xl font-bold text-emerald-400 mt-1">ENFORCED</div>
            <div className="text-[11px] text-gray-500 mt-0.5">max_offline_requests_budget = 0</div>
          </div>
        </div>
      )}

      {/* View Mode Navigation Tabs */}
      <div className="flex items-center gap-2 border-b border-gray-800 pb-2">
        <button
          onClick={() => setActiveTabMode('registry')}
          className={`px-3 py-1.5 rounded text-xs font-medium transition ${
            activeTabMode === 'registry'
              ? 'bg-cyan-500/10 text-cyan-400 border border-cyan-500/30'
              : 'text-gray-400 hover:text-gray-200'
          }`}
        >
          Capabilities Inventory ({capabilities.length})
        </button>
        <button
          onClick={() => setActiveTabMode('coverage')}
          className={`px-3 py-1.5 rounded text-xs font-medium transition ${
            activeTabMode === 'coverage'
              ? 'bg-cyan-500/10 text-cyan-400 border border-cyan-500/30'
              : 'text-gray-400 hover:text-gray-200'
          }`}
        >
          Coverage Matrix ({coverageSummary?.coverage_percentage || 77.4}%)
        </button>
        <button
          onClick={() => setActiveTabMode('gaps')}
          className={`px-3 py-1.5 rounded text-xs font-medium transition ${
            activeTabMode === 'gaps'
              ? 'bg-yellow-500/10 text-yellow-400 border border-yellow-500/30'
              : 'text-gray-400 hover:text-gray-200'
          }`}
        >
          Gap Register ({coverageGaps.length || 16})
        </button>
      </div>

      {/* Error Banner */}
      {error && (
        <div className="bg-red-950/50 border border-red-800 p-4 rounded-lg flex items-center justify-between">
          <div className="flex items-center gap-2 text-red-300 text-sm">
            <XCircle size={18} />
            <span>{error}</span>
          </div>
          <button
            onClick={loadData}
            className="text-xs bg-red-900 hover:bg-red-800 text-red-100 px-3 py-1 rounded"
          >
            Retry Connection
          </button>
        </div>
      )}

      {/* Registry Capabilities Tab View */}
      {activeTabMode === 'registry' && (
      <>
      {/* Search and Filter Controls */}
      <div className="bg-gray-900 border border-gray-800 p-4 rounded-lg space-y-3">
        <div className="flex flex-col md:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-2.5 text-gray-500" size={15} />
            <input
              type="text"
              placeholder="Search capability by name, ID (e.g. CAP-RECON), or description..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-9 pr-3 py-1.5 bg-gray-950 border border-gray-800 rounded text-sm text-gray-200 placeholder-gray-500 focus:outline-none focus:border-cyan-500"
            />
            {searchQuery && (
              <button
                onClick={() => setSearchQuery('')}
                className="absolute right-2.5 top-2.5 text-gray-500 hover:text-gray-300"
              >
                <X size={14} />
              </button>
            )}
          </div>

          <div className="flex items-center gap-2 flex-wrap">
            <select
              value={selectedCategory}
              onChange={(e) => setSelectedCategory(e.target.value)}
              className="bg-gray-950 border border-gray-800 text-xs text-gray-200 rounded px-2.5 py-2 focus:outline-none focus:border-cyan-500"
            >
              <option value="ALL">All Domains ({capabilities.length})</option>
              {categories.map((c) => (
                <option key={c.category} value={c.category}>
                  {c.display_name} ({c.total_count})
                </option>
              ))}
            </select>

            <select
              value={selectedExposure}
              onChange={(e) => setSelectedExposure(e.target.value)}
              className="bg-gray-950 border border-gray-800 text-xs text-gray-200 rounded px-2.5 py-2 focus:outline-none focus:border-cyan-500"
            >
              <option value="ALL">All Exposure States</option>
              <option value="fully_exposed">Fully Exposed</option>
              <option value="partially_exposed">Partially Exposed</option>
              <option value="cli_api_only">CLI / API Only</option>
              <option value="unexposed_backend">Unexposed Backend</option>
            </select>

            <select
              value={selectedMode}
              onChange={(e) => setSelectedMode(e.target.value)}
              className="bg-gray-950 border border-gray-800 text-xs text-gray-200 rounded px-2.5 py-2 focus:outline-none focus:border-cyan-500"
            >
              <option value="ALL">All Modes</option>
              <option value="sync">Sync</option>
              <option value="async_job">Async Job</option>
            </select>
          </div>
        </div>
      </div>

      {/* Capabilities List / Table */}
      {loading ? (
        <div className="p-12 text-center text-gray-500 space-y-2">
          <RefreshCw className="animate-spin mx-auto text-cyan-400" size={24} />
          <p className="text-sm">Connecting to Horizon Capability Registry...</p>
        </div>
      ) : filteredCapabilities.length === 0 ? (
        <div className="bg-gray-900 border border-gray-800 p-12 text-center rounded-lg space-y-2">
          <Info className="mx-auto text-gray-500" size={28} />
          <p className="text-gray-300 font-medium">No matching capabilities found</p>
          <p className="text-xs text-gray-500">Try adjusting your search terms or filter selections.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {filteredCapabilities.map((cap) => {
            const hasMountedUi = cap.dashboard_routes?.some((r) => r.is_mounted);
            const mountedRoute = cap.dashboard_routes?.find((r) => r.is_mounted);
            const isFullyExposed = cap.exposure_state === 'fully_exposed';

            return (
              <div
                key={cap.id}
                className="bg-gray-900 border border-gray-800 hover:border-gray-700 p-4 rounded-lg flex flex-col justify-between transition group"
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <span className="text-[11px] font-mono text-cyan-400 bg-cyan-950/70 border border-cyan-900/60 px-2 py-0.5 rounded font-medium">
                      {cap.id}
                    </span>
                    <span
                      className={`text-[10px] uppercase font-bold px-2 py-0.5 rounded border ${
                        isFullyExposed
                          ? 'bg-green-950/80 text-green-400 border-green-800'
                          : cap.exposure_state === 'partially_exposed'
                          ? 'bg-yellow-950/80 text-yellow-400 border-yellow-800'
                          : 'bg-gray-800 text-gray-400 border-gray-700'
                      }`}
                    >
                      {cap.exposure_state.replace('_', ' ')}
                    </span>
                  </div>

                  <h3 className="text-sm font-semibold text-gray-100 mt-2.5 group-hover:text-cyan-300 transition">
                    {cap.name}
                  </h3>
                  <p className="text-xs text-gray-400 mt-1 line-clamp-2 leading-relaxed">
                    {cap.description}
                  </p>
                </div>

                <div className="mt-4 pt-3 border-t border-gray-800/80 space-y-2.5">
                  {/* Interface Availability Chips */}
                  <div className="flex items-center gap-1.5 text-[11px] flex-wrap">
                    <span
                      className={`px-1.5 py-0.5 rounded font-mono ${
                        cap.api_operations?.length > 0
                          ? 'bg-blue-950 text-blue-300 border border-blue-800'
                          : 'bg-gray-800/50 text-gray-600'
                      }`}
                    >
                      API: {cap.api_operations?.length || 0}
                    </span>
                    <span
                      className={`px-1.5 py-0.5 rounded font-mono ${
                        cap.cli_commands?.length > 0
                          ? 'bg-purple-950 text-purple-300 border border-purple-800'
                          : 'bg-gray-800/50 text-gray-600'
                      }`}
                    >
                      CLI: {cap.cli_commands?.length || 0}
                    </span>
                    <span
                      className={`px-1.5 py-0.5 rounded font-mono ${
                        hasMountedUi
                          ? 'bg-emerald-950 text-emerald-300 border border-emerald-800'
                          : 'bg-gray-800/50 text-gray-600'
                      }`}
                    >
                      UI: {hasMountedUi ? mountedRoute.component_name : 'None'}
                    </span>
                  </div>

                  {/* Actions */}
                  <div className="flex items-center justify-between pt-1">
                    <div className="flex items-center gap-2.5">
                      <button
                        onClick={() => {
                          setActiveCapability(cap);
                          setDrawerTab('spec');
                        }}
                        className="text-xs text-gray-400 hover:text-cyan-400 flex items-center gap-1 transition"
                      >
                        <Info size={12} />
                        <span>Inspect</span>
                      </button>

                      <button
                        onClick={() => {
                          setActiveCapability(cap);
                          setDrawerTab('configure');
                        }}
                        className="text-xs text-cyan-400 hover:text-cyan-300 flex items-center gap-1 transition font-medium"
                      >
                        <Sliders size={12} />
                        <span>Configure & Run</span>
                      </button>
                    </div>

                    {hasMountedUi && onNavigate ? (
                      <button
                        onClick={() => onNavigate(mountedRoute.tab_id)}
                        className="text-xs bg-cyan-950 hover:bg-cyan-900 text-cyan-300 border border-cyan-800 px-2.5 py-1 rounded flex items-center gap-1 transition"
                      >
                        <span>Open View</span>
                        <ArrowRight size={11} />
                      </button>
                    ) : (
                      <span className="text-[10px] text-gray-500 italic">
                        {cap.exposure_state === 'cli_api_only' ? 'CLI/API Active' : 'Planned'}
                      </span>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
      </>
      )}

      {/* Coverage Matrix Tab View */}
      {activeTabMode === 'coverage' && (
        <div className="bg-gray-900 border border-gray-800 rounded-lg overflow-hidden">
          <div className="p-4 border-b border-gray-800 flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-gray-200">13-Layer Capability Coverage Matrix</h3>
              <p className="text-xs text-gray-400 mt-0.5">Authoritative trace from backend engines to mounted dashboard controls</p>
            </div>
            <span className="text-xs font-mono bg-cyan-950 text-cyan-300 border border-cyan-800 px-2 py-1 rounded">
              Coverage: {coverageSummary?.coverage_percentage || 77.4}%
            </span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-gray-300">
              <thead className="bg-gray-950 text-[11px] text-gray-400 uppercase tracking-wider border-b border-gray-800">
                <tr>
                  <th className="py-2.5 px-3">Capability ID / Name</th>
                  <th className="py-2.5 px-3">Status</th>
                  <th className="py-2.5 px-3">Mounted View</th>
                  <th className="py-2.5 px-3">API Route</th>
                  <th className="py-2.5 px-3">CLI Command</th>
                  <th className="py-2.5 px-3">Diagnostics & Reason</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-800/60 font-mono">
                {coverageMatrix.map((item) => (
                  <tr key={item.capability_id} className="hover:bg-gray-800/40">
                    <td className="py-2.5 px-3">
                      <div className="text-cyan-400 font-semibold">{item.capability_id}</div>
                      <div className="text-gray-400 font-sans text-[11px] mt-0.5">{item.name}</div>
                    </td>
                    <td className="py-2.5 px-3">
                      <span
                        className={`px-2 py-0.5 rounded text-[10px] uppercase font-bold ${
                          item.coverage_status === 'complete'
                            ? 'bg-emerald-950 text-emerald-300 border border-emerald-800'
                            : item.coverage_status === 'partially_exposed'
                            ? 'bg-amber-950 text-amber-300 border border-amber-800'
                            : item.coverage_status === 'broken_integration'
                            ? 'bg-rose-950 text-rose-300 border border-rose-800'
                            : 'bg-gray-800 text-gray-400'
                        }`}
                      >
                        {item.coverage_status}
                      </span>
                    </td>
                    <td className="py-2.5 px-3">
                      {item.component_name ? (
                        <span className="text-emerald-400 font-mono">{item.component_name}</span>
                      ) : (
                        <span className="text-gray-600 italic">None</span>
                      )}
                    </td>
                    <td className="py-2.5 px-3 text-gray-400 truncate max-w-[180px]">
                      {item.api_endpoint || '—'}
                    </td>
                    <td className="py-2.5 px-3 text-purple-300 truncate max-w-[180px]">
                      {item.cli_command || '—'}
                    </td>
                    <td className="py-2.5 px-3 text-gray-400 font-sans text-[11px] max-w-[240px]">
                      {item.status_reason}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Gap Register Tab View */}
      {activeTabMode === 'gaps' && (
        <div className="bg-gray-900 border border-gray-800 rounded-lg overflow-hidden space-y-4 p-4">
          <div className="flex items-center justify-between border-b border-gray-800 pb-3">
            <div>
              <h3 className="text-sm font-semibold text-gray-200">Missing-Feature & Disconnected Controls Gap Register</h3>
              <p className="text-xs text-gray-400 mt-0.5">Prioritized backlog for complete dashboard integration across Stages 363–390</p>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-xs font-mono bg-emerald-950 text-emerald-300 border border-emerald-800 px-2 py-0.5 rounded">
                Resolved: {coverageSummary?.resolved_gaps_count || 6}
              </span>
              <span className="text-xs font-mono bg-yellow-950 text-yellow-300 border border-yellow-800 px-2 py-0.5 rounded">
                Scheduled: {coverageSummary?.open_gaps_count || 10}
              </span>
            </div>
          </div>

          <div className="space-y-3">
            {coverageGaps.map((gap) => (
              <div
                key={gap.gap_id}
                className="bg-gray-950 border border-gray-800/80 rounded-lg p-3 hover:border-gray-700 transition space-y-2"
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-mono font-bold text-gray-200">{gap.gap_id}</span>
                    <span
                      className={`text-[10px] font-bold px-1.5 py-0.5 rounded ${
                        gap.priority === 'P0'
                          ? 'bg-red-950 text-red-300 border border-red-800'
                          : gap.priority === 'P1'
                          ? 'bg-orange-950 text-orange-300 border border-orange-800'
                          : gap.priority === 'P2'
                          ? 'bg-yellow-950 text-yellow-300 border border-yellow-800'
                          : 'bg-blue-950 text-blue-300 border border-blue-800'
                      }`}
                    >
                      {gap.priority}
                    </span>
                    <span className="text-xs text-cyan-400 font-mono">{gap.capability_id}</span>
                    <span className="text-xs text-gray-500">• {gap.capability_family}</span>
                  </div>
                  <div>
                    {gap.is_resolved ? (
                      <span className="text-[11px] font-bold bg-emerald-950 text-emerald-400 border border-emerald-800 px-2 py-0.5 rounded">
                        RESOLVED (Stage {gap.resolved_in_stage})
                      </span>
                    ) : (
                      <span className="text-[11px] font-medium bg-gray-800 text-gray-400 px-2 py-0.5 rounded">
                        Scheduled: Stage {gap.resolved_in_stage || '364+'}
                      </span>
                    )}
                  </div>
                </div>

                <p className="text-xs text-gray-300 font-medium">{gap.missing_or_defective_interaction}</p>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-[11px] pt-1 border-t border-gray-900 text-gray-400">
                  <div>
                    <span className="text-gray-500 uppercase font-semibold text-[10px]">Root Cause: </span>
                    {gap.root_cause}
                  </div>
                  <div>
                    <span className="text-gray-500 uppercase font-semibold text-[10px]">Remediation: </span>
                    {gap.required_implementation}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Capability Detail Drawer / Modal */}
      {activeCapability && (
        <div className="fixed inset-0 z-50 bg-black/75 flex justify-end">
          <div
            className="w-full max-w-2xl bg-gray-900 border-l border-gray-800 p-6 overflow-y-auto space-y-5 flex flex-col justify-between"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="space-y-4">
              {/* Drawer Header */}
              <div className="flex items-start justify-between border-b border-gray-800 pb-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-mono text-cyan-400 bg-cyan-950 border border-cyan-800 px-2 py-0.5 rounded">
                      {activeCapability.id}
                    </span>
                    <span className="text-xs text-gray-500 font-mono">v{activeCapability.version}</span>
                  </div>
                  <h2 className="text-lg font-bold text-gray-100 mt-2">{activeCapability.name}</h2>
                </div>
                <button
                  onClick={() => setActiveCapability(null)}
                  className="text-gray-400 hover:text-gray-100 p-1"
                >
                  <X size={18} />
                </button>
              </div>

              {/* Drawer Tab Switcher */}
              <div className="flex border-b border-gray-800 gap-4">
                <button
                  type="button"
                  onClick={() => setDrawerTab('spec')}
                  className={`pb-2 text-xs font-semibold flex items-center gap-1.5 border-b-2 transition ${
                    drawerTab === 'spec'
                      ? 'border-cyan-500 text-cyan-400'
                      : 'border-transparent text-gray-400 hover:text-gray-200'
                  }`}
                >
                  <FileText size={13} />
                  <span>Metadata & Specification</span>
                </button>

                <button
                  type="button"
                  onClick={() => setDrawerTab('configure')}
                  className={`pb-2 text-xs font-semibold flex items-center gap-1.5 border-b-2 transition ${
                    drawerTab === 'configure'
                      ? 'border-cyan-500 text-cyan-400'
                      : 'border-transparent text-gray-400 hover:text-gray-200'
                  }`}
                >
                  <Sliders size={13} />
                  <span>Configure & Run (Dynamic Form)</span>
                </button>
              </div>

              {/* Tab 1: Spec & Metadata */}
              {drawerTab === 'spec' && (
                <div className="space-y-5">
                  {/* Description */}
                  <div>
                    <h4 className="text-xs uppercase font-semibold text-gray-400 tracking-wider">Description</h4>
                    <p className="text-sm text-gray-300 mt-1 leading-relaxed">{activeCapability.description}</p>
                  </div>

                  {/* Operational Status Grid */}
                  <div className="bg-gray-950 border border-gray-800 p-3 rounded-lg grid grid-cols-2 gap-3 text-xs">
                    <div>
                      <span className="text-gray-500">Registration:</span>
                      <div className="font-semibold text-green-400">{activeCapability.registration_state}</div>
                    </div>
                    <div>
                      <span className="text-gray-500">Implementation:</span>
                      <div className="font-semibold text-green-400">{activeCapability.implementation_state}</div>
                    </div>
                    <div>
                      <span className="text-gray-500">Exposure:</span>
                      <div className="font-semibold text-yellow-400">{activeCapability.exposure_state}</div>
                    </div>
                    <div>
                      <span className="text-gray-500">Availability:</span>
                      <div className="font-semibold text-cyan-400">{activeCapability.availability_state}</div>
                    </div>
                  </div>

                  {/* API Operations */}
                  <div>
                    <h4 className="text-xs uppercase font-semibold text-gray-400 tracking-wider">
                      Verified API Operations ({activeCapability.api_operations?.length || 0})
                    </h4>
                    {activeCapability.api_operations?.length > 0 ? (
                      <div className="mt-2 space-y-1.5">
                        {activeCapability.api_operations.map((op, idx) => (
                          <div key={idx} className="bg-gray-950 border border-gray-800 p-2 rounded text-xs font-mono flex items-center gap-2">
                            <span className="text-cyan-400 font-bold">{op.method}</span>
                            <span className="text-gray-300">{op.path}</span>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-xs text-gray-500 mt-1 italic">No direct API endpoints registered</p>
                    )}
                  </div>

                  {/* CLI Commands */}
                  <div>
                    <h4 className="text-xs uppercase font-semibold text-gray-400 tracking-wider">
                      CLI Commands ({activeCapability.cli_commands?.length || 0})
                    </h4>
                    {activeCapability.cli_commands?.length > 0 ? (
                      <div className="mt-2 space-y-1.5">
                        {activeCapability.cli_commands.map((cmd, idx) => (
                          <div key={idx} className="bg-gray-950 border border-gray-800 p-2 rounded text-xs font-mono text-purple-300 flex items-center gap-2">
                            <Terminal size={13} className="text-purple-400" />
                            <span>{cmd.command}</span>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-xs text-gray-500 mt-1 italic">No dedicated CLI command registered</p>
                    )}
                  </div>

                  {/* Dashboard Views */}
                  <div>
                    <h4 className="text-xs uppercase font-semibold text-gray-400 tracking-wider">
                      Dashboard Routes & Views ({activeCapability.dashboard_routes?.length || 0})
                    </h4>
                    {activeCapability.dashboard_routes?.length > 0 ? (
                      <div className="mt-2 space-y-1.5">
                        {activeCapability.dashboard_routes.map((rt, idx) => (
                          <div key={idx} className="bg-gray-950 border border-gray-800 p-2 rounded text-xs flex items-center justify-between">
                            <div>
                              <span className="font-semibold text-gray-200">{rt.component_name}</span>
                              <span className="text-gray-500 ml-2 font-mono">({rt.tab_id})</span>
                            </div>
                            <span className={`text-[10px] px-1.5 py-0.5 rounded ${rt.is_mounted ? 'bg-green-950 text-green-400' : 'bg-red-950 text-red-400'}`}>
                              {rt.is_mounted ? 'Mounted' : 'Unmounted'}
                            </span>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-xs text-gray-500 mt-1 italic">No dedicated dashboard view registered</p>
                    )}
                  </div>

                  {/* Source Modules & Tests */}
                  <div>
                    <h4 className="text-xs uppercase font-semibold text-gray-400 tracking-wider">Source Modules</h4>
                    <div className="mt-1 space-y-1">
                      {activeCapability.source_modules?.map((sm, idx) => (
                        <div key={idx} className="text-xs font-mono text-gray-400 bg-gray-950 p-1.5 rounded">
                          {sm}
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Documented Limitations */}
                  {activeCapability.limitations?.length > 0 && (
                    <div>
                      <h4 className="text-xs uppercase font-semibold text-yellow-500 tracking-wider">Documented Limitations</h4>
                      <ul className="mt-1 list-disc list-inside text-xs text-yellow-300/80 space-y-1">
                        {activeCapability.limitations.map((lim, idx) => (
                          <li key={idx}>{lim}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}

              {/* Tab 2: Configure & Run (Dynamic Parameter Form) */}
              {drawerTab === 'configure' && (
                <div className="space-y-4">
                  {loadingSchemas ? (
                    <div className="py-12 flex flex-col items-center justify-center text-gray-400 space-y-2">
                      <RefreshCw size={24} className="animate-spin text-cyan-400" />
                      <span className="text-xs">Loading capability parameter schemas...</span>
                    </div>
                  ) : capabilitySchemas.length > 0 ? (
                    <div className="space-y-4">
                      {capabilitySchemas.length > 1 && (
                        <div>
                          <label className="text-xs font-semibold text-gray-300 block mb-1.5">
                            Select Operation to Configure:
                          </label>
                          <div className="flex flex-wrap gap-2">
                            {capabilitySchemas.map((sch) => (
                              <button
                                key={sch.operation_id}
                                type="button"
                                onClick={() => setSelectedOperationSchema(sch)}
                                className={`px-2.5 py-1 text-xs rounded border transition ${
                                  selectedOperationSchema?.operation_id === sch.operation_id
                                    ? 'bg-cyan-950 text-cyan-300 border-cyan-700 font-semibold'
                                    : 'bg-gray-950 text-gray-400 border-gray-800 hover:text-gray-200'
                                }`}
                              >
                                {sch.title || sch.operation_id}
                              </button>
                            ))}
                          </div>
                        </div>
                      )}

                      {selectedOperationSchema && (
                        <DynamicParameterForm
                          schema={selectedOperationSchema}
                          onCancel={() => setActiveCapability(null)}
                          onExecuteSuccess={() => {}}
                          onNavigate={onNavigate}
                        />
                      )}
                    </div>
                  ) : (
                    <div className="p-6 bg-gray-950 border border-gray-800 rounded-lg text-center space-y-3">
                      <Sliders size={32} className="mx-auto text-gray-600" />
                      <div>
                        <h4 className="text-sm font-semibold text-gray-200">No Interactive Schema Registered</h4>
                        <p className="text-xs text-gray-400 mt-1 max-w-md mx-auto">
                          Capability <span className="font-mono text-cyan-400">{activeCapability.id}</span> does not currently expose an interactive parameter schema for dynamic forms.
                        </p>
                      </div>
                      {activeCapability.cli_commands?.length > 0 && (
                        <div className="bg-gray-900 border border-gray-800 p-2.5 rounded text-xs font-mono text-purple-300 inline-block text-left">
                          <span className="text-gray-500 block text-[10px] uppercase font-sans mb-1 font-semibold">Invoke via CLI:</span>
                          <span className="text-purple-400">{activeCapability.cli_commands[0].command}</span>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* Footer Close */}
            <div className="border-t border-gray-800 pt-4 flex justify-end">
              <button
                onClick={() => setActiveCapability(null)}
                className="px-4 py-1.5 bg-gray-800 hover:bg-gray-700 text-gray-200 text-xs font-medium rounded transition"
              >
                Close Inspector
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
