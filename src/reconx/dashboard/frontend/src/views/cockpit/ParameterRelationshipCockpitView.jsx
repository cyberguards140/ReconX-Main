import React, { useState, useEffect } from 'react';
import {
  GitFork,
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
  Users,
  Network,
  Share2,
  ArrowRight,
  Sliders,
  Check,
  Info
} from 'lucide-react';

export default function ParameterRelationshipCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('ALL_RELATIONSHIPS');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedType, setSelectedType] = useState('ALL');
  const [selectedDirection, setSelectedDirection] = useState('ALL');
  const [selectedConfidence, setSelectedConfidence] = useState('ALL');
  const [selectedRelationship, setSelectedRelationship] = useState(null);
  const [loading, setLoading] = useState(false);
  const [isDiscovering, setIsDiscovering] = useState(false);

  // Data states
  const [relationships, setRelationships] = useState([]);
  const [signals, setSignals] = useState([]);
  const [conflicts, setConflicts] = useState([]);
  const [graphTopology, setGraphTopology] = useState(null);

  const targetId = activeProject?.target || 'saas-app.enterprise.io';

  useEffect(() => {
    fetchData();
  }, [targetId]);

  const fetchData = async () => {
    setLoading(true);
    try {
      // 1. Fetch relationships
      const relRes = await fetch(`/api/v1/relationships/${targetId}/list?limit=300`);
      if (relRes.ok) {
        const data = await relRes.json();
        setRelationships(data.relationships || []);
      }

      // 2. Fetch investigation signals
      const sigRes = await fetch(`/api/v1/relationships/${targetId}/signals`);
      if (sigRes.ok) {
        const sigData = await sigRes.json();
        setSignals(sigData.signals || []);
      }

      // 3. Fetch contradictory observations
      const confRes = await fetch(`/api/v1/relationships/${targetId}/conflicts`);
      if (confRes.ok) {
        const confData = await confRes.json();
        setConflicts(confData.conflicts || []);
      }

      // 4. Fetch ReconGraph topology
      const graphRes = await fetch(`/api/v1/relationships/${targetId}/recon-graph`);
      if (graphRes.ok) {
        const gData = await graphRes.json();
        setGraphTopology(gData);
      }
    } catch (err) {
      console.error('Error fetching parameter relationship data:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleRunDiscovery = async () => {
    setIsDiscovering(true);
    try {
      const res = await fetch(`/api/v1/relationships/${targetId}/discover`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({}),
      });
      if (res.ok) {
        await fetchData();
      }
    } catch (err) {
      console.error('Failed to trigger discovery:', err);
    } finally {
      setIsDiscovering(false);
    }
  };

  const handleExport = (format = 'json') => {
    window.open(`/api/v1/relationships/${targetId}/export?format=${format}`, '_blank');
  };

  // Filtered relationships
  const filteredRelationships = relationships.filter((r) => {
    const matchesQuery =
      searchQuery === '' ||
      r.source_parameter_id?.toLowerCase().includes(searchQuery.toLowerCase()) ||
      r.target_parameter_id?.toLowerCase().includes(searchQuery.toLowerCase()) ||
      r.relationship_id?.toLowerCase().includes(searchQuery.toLowerCase()) ||
      r.metadata?.source_param_name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
      r.metadata?.target_param_name?.toLowerCase().includes(searchQuery.toLowerCase());

    const matchesType = selectedType === 'ALL' || r.relationship_type === selectedType;
    const matchesDir = selectedDirection === 'ALL' || r.direction === selectedDirection;
    const matchesConf = selectedConfidence === 'ALL' || r.confidence_level === selectedConfidence;

    return matchesQuery && matchesType && matchesDir && matchesConf;
  });

  // Structural relationships
  const structuralRels = relationships.filter(
    (r) => r.relationship_type === 'structurally_related' || r.relationship_type === 'array_element_of'
  );

  // Conditional / Dependency relationships
  const conditionalRels = relationships.filter(
    (r) => r.relationship_type === 'conditional_on' || r.relationship_type === 'depends_on' || r.relationship_type === 'precedes'
  );

  // Cross-endpoint candidate equivalents
  const candidateEquivalents = relationships.filter((r) => r.relationship_type === 'candidate_equivalent');

  const confirmedCount = relationships.filter(
    (r) => r.confidence_level === 'confirmed' || r.confidence_level === 'high'
  ).length;

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 overflow-y-auto">
      {/* Top Header Bar */}
      <div className="border-b border-slate-800 bg-slate-900/80 px-6 py-4 backdrop-blur sticky top-0 z-20">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center space-x-3">
            <div className="p-2.5 bg-indigo-500/10 border border-indigo-500/30 rounded-xl text-indigo-400">
              <GitFork className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <h1 className="text-xl font-bold tracking-tight text-white">Parameter Relationship Mapping</h1>
                <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-indigo-900/60 border border-indigo-700/60 text-indigo-300">
                  Gen 5 Layer 2
                </span>
                <span className="text-xs px-2 py-0.5 rounded-full bg-slate-800 text-slate-400 font-mono">
                  {targetId}
                </span>
              </div>
              <p className="text-xs text-slate-400 mt-0.5">
                Multi-dimensional input correlation across endpoints, schemas, nesting, session contexts, and dependencies
              </p>
            </div>
          </div>

          <div className="flex items-center space-x-2.5">
            <button
              onClick={handleRunDiscovery}
              disabled={isDiscovering}
              className="flex items-center space-x-1.5 px-3 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-medium transition disabled:opacity-50 shadow-sm shadow-indigo-900/40"
            >
              <Zap className={`w-3.5 h-3.5 ${isDiscovering ? 'animate-spin' : ''}`} />
              <span>{isDiscovering ? 'Mapping Relationships...' : 'Run Relationship Discovery'}</span>
            </button>

            <button
              onClick={() => handleExport('json')}
              className="flex items-center space-x-1.5 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 rounded-lg text-xs font-medium transition"
              title="Export JSON"
            >
              <Download className="w-3.5 h-3.5" />
              <span>JSON</span>
            </button>

            <button
              onClick={() => handleExport('dot')}
              className="flex items-center space-x-1.5 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 rounded-lg text-xs font-medium transition"
              title="Export Graphviz DOT"
            >
              <Network className="w-3.5 h-3.5" />
              <span>DOT</span>
            </button>

            <button
              onClick={fetchData}
              disabled={loading}
              className="p-1.5 bg-slate-800 hover:bg-slate-700 border border-slate-700 rounded-lg text-slate-400 hover:text-slate-200 transition"
              title="Refresh Data"
            >
              <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            </button>
          </div>
        </div>

        {/* Metric Cards Row */}
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-5 gap-3 mt-4">
          <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-3">
            <div className="flex items-center justify-between text-slate-400 text-xs mb-1">
              <span>Total Relationships</span>
              <Share2 className="w-3.5 h-3.5 text-indigo-400" />
            </div>
            <div className="text-xl font-bold text-white tracking-tight">{relationships.length}</div>
            <div className="text-[10px] text-slate-400 mt-1">
              {confirmedCount} confirmed / high confidence
            </div>
          </div>

          <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-3">
            <div className="flex items-center justify-between text-slate-400 text-xs mb-1">
              <span>Cross-Endpoint Reuse</span>
              <GitCompare className="w-3.5 h-3.5 text-cyan-400" />
            </div>
            <div className="text-xl font-bold text-cyan-400 tracking-tight">{candidateEquivalents.length}</div>
            <div className="text-[10px] text-slate-400 mt-1">Candidate identical concepts</div>
          </div>

          <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-3">
            <div className="flex items-center justify-between text-slate-400 text-xs mb-1">
              <span>Structural Hierarchies</span>
              <Layers className="w-3.5 h-3.5 text-emerald-400" />
            </div>
            <div className="text-xl font-bold text-emerald-400 tracking-tight">{structuralRels.length}</div>
            <div className="text-[10px] text-slate-400 mt-1">Dot-paths & array elements</div>
          </div>

          <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-3">
            <div className="flex items-center justify-between text-slate-400 text-xs mb-1">
              <span>Dependencies & Order</span>
              <ArrowRight className="w-3.5 h-3.5 text-amber-400" />
            </div>
            <div className="text-xl font-bold text-amber-400 tracking-tight">{conditionalRels.length}</div>
            <div className="text-[10px] text-slate-400 mt-1">Conditional & ordering rules</div>
          </div>

          <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-3">
            <div className="flex items-center justify-between text-slate-400 text-xs mb-1">
              <span>Conflicts & Signals</span>
              <AlertTriangle className="w-3.5 h-3.5 text-rose-400" />
            </div>
            <div className="text-xl font-bold text-rose-400 tracking-tight">
              {conflicts.length} / {signals.length}
            </div>
            <div className="text-[10px] text-slate-400 mt-1">Contradictions / Signals</div>
          </div>
        </div>

        {/* Tab Navigation */}
        <div className="flex items-center space-x-1 mt-4 border-b border-slate-800/80 -mb-4 pb-0 text-xs font-medium">
          {[
            { id: 'ALL_RELATIONSHIPS', label: 'All Relationships', icon: GitFork, count: relationships.length },
            { id: 'TOPOLOGY_GRAPH', label: 'Topology Graph', icon: Network, count: graphTopology?.node_count || 0 },
            { id: 'STRUCTURAL_HIERARCHIES', label: 'Structural Trees', icon: Layers, count: structuralRels.length },
            { id: 'DEPENDENCY_CHAINS', label: 'Dependencies', icon: ArrowRight, count: conditionalRels.length },
            { id: 'CROSS_ENDPOINT', label: 'Candidate Equivalents', icon: GitCompare, count: candidateEquivalents.length },
            { id: 'SIGNALS_CONFLICTS', label: 'Signals & Conflicts', icon: AlertTriangle, count: signals.length + conflicts.length },
          ].map((tab) => {
            const Icon = tab.icon;
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`flex items-center space-x-2 px-3 py-2 border-b-2 font-medium transition ${
                  isActive
                    ? 'border-indigo-500 text-white bg-indigo-500/5'
                    : 'border-transparent text-slate-400 hover:text-slate-200 hover:border-slate-700'
                }`}
              >
                <Icon className={`w-3.5 h-3.5 ${isActive ? 'text-indigo-400' : 'text-slate-500'}`} />
                <span>{tab.label}</span>
                <span
                  className={`text-[10px] px-1.5 py-0.2 rounded-full font-mono ${
                    isActive ? 'bg-indigo-500/20 text-indigo-300' : 'bg-slate-800 text-slate-500'
                  }`}
                >
                  {tab.count}
                </span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Main Content Body */}
      <div className="flex-1 p-6 space-y-4">
        {/* Tab 1: ALL_RELATIONSHIPS */}
        {activeTab === 'ALL_RELATIONSHIPS' && (
          <div className="space-y-4">
            {/* Filter Bar */}
            <div className="flex flex-wrap items-center justify-between gap-3 bg-slate-900/60 p-3 rounded-xl border border-slate-800">
              <div className="flex items-center space-x-3 flex-1 min-w-[280px]">
                <div className="relative flex-1">
                  <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-500" />
                  <input
                    type="text"
                    placeholder="Search by parameter ID or name..."
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 rounded-lg pl-9 pr-3 py-1.5 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-indigo-500"
                  />
                </div>
              </div>

              <div className="flex items-center space-x-2 text-xs">
                {/* Type Filter */}
                <select
                  value={selectedType}
                  onChange={(e) => setSelectedType(e.target.value)}
                  className="bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1.5 text-slate-300 text-xs focus:outline-none focus:border-indigo-500"
                >
                  <option value="ALL">All Types</option>
                  <option value="co_occurs_with">Co-Occurs With</option>
                  <option value="similar_name">Similar Name</option>
                  <option value="same_endpoint">Same Endpoint</option>
                  <option value="same_schema">Same Schema</option>
                  <option value="same_context">Same Context</option>
                  <option value="structurally_related">Structurally Related</option>
                  <option value="array_element_of">Array Element Of</option>
                  <option value="conditional_on">Conditional On</option>
                  <option value="depends_on">Depends On</option>
                  <option value="candidate_equivalent">Candidate Equivalent</option>
                  <option value="conflicting_observations">Conflicting Observations</option>
                </select>

                {/* Direction Filter */}
                <select
                  value={selectedDirection}
                  onChange={(e) => setSelectedDirection(e.target.value)}
                  className="bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1.5 text-slate-300 text-xs focus:outline-none focus:border-indigo-500"
                >
                  <option value="ALL">All Directions</option>
                  <option value="undirected">Undirected (&lt;-&gt;)</option>
                  <option value="directed">Directed (-&gt;)</option>
                </select>

                {/* Confidence Filter */}
                <select
                  value={selectedConfidence}
                  onChange={(e) => setSelectedConfidence(e.target.value)}
                  className="bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1.5 text-slate-300 text-xs focus:outline-none focus:border-indigo-500"
                >
                  <option value="ALL">All Confidences</option>
                  <option value="confirmed">Confirmed</option>
                  <option value="high">High</option>
                  <option value="medium">Medium</option>
                  <option value="low">Low</option>
                </select>
              </div>
            </div>

            {/* Relationships Table */}
            <div className="bg-slate-900/60 border border-slate-800 rounded-xl overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-950/80 border-b border-slate-800 text-slate-400 font-medium">
                    <tr>
                      <th className="py-2.5 px-4">Relationship ID</th>
                      <th className="py-2.5 px-4">Source Parameter</th>
                      <th className="py-2.5 px-2 text-center">Dir</th>
                      <th className="py-2.5 px-4">Target Parameter</th>
                      <th className="py-2.5 px-4">Relationship Type</th>
                      <th className="py-2.5 px-4 text-center">Confidence</th>
                      <th className="py-2.5 px-4 text-center">Evidence</th>
                      <th className="py-2.5 px-4 text-center">Frequency</th>
                      <th className="py-2.5 px-4 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60 font-mono">
                    {filteredRelationships.length === 0 ? (
                      <tr>
                        <td colSpan={9} className="py-8 text-center text-slate-500 font-sans">
                          No parameter relationships match the selected filters.
                        </td>
                      </tr>
                    ) : (
                      filteredRelationships.map((r) => {
                        const isDir = r.direction === 'directed';
                        const confBadgeColor =
                          r.confidence_level === 'confirmed'
                            ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20'
                            : r.confidence_level === 'high'
                            ? 'bg-blue-500/10 text-blue-400 border-blue-500/20'
                            : 'bg-amber-500/10 text-amber-400 border-amber-500/20';

                        const srcName = r.metadata?.source_param_name || r.source_parameter_id;
                        const tgtName = r.metadata?.target_param_name || r.target_parameter_id;

                        return (
                          <tr key={r.relationship_id} className="hover:bg-slate-800/40 transition">
                            <td className="py-2.5 px-4 text-slate-500">{r.relationship_id.substring(0, 12)}...</td>
                            <td className="py-2.5 px-4 font-semibold text-slate-200">
                              <span className="text-cyan-400 font-sans">{srcName}</span>
                              <div className="text-[10px] text-slate-500">{r.source_parameter_id}</div>
                            </td>
                            <td className="py-2.5 px-2 text-center text-slate-400">
                              {isDir ? <ArrowRight className="w-3.5 h-3.5 inline text-amber-400" /> : <Share2 className="w-3 h-3 inline text-slate-400" />}
                            </td>
                            <td className="py-2.5 px-4 font-semibold text-slate-200">
                              <span className="text-cyan-400 font-sans">{tgtName}</span>
                              <div className="text-[10px] text-slate-500">{r.target_parameter_id}</div>
                            </td>
                            <td className="py-2.5 px-4 font-sans">
                              <span className="px-2 py-0.5 rounded bg-slate-800 border border-slate-700 text-slate-300 text-[11px]">
                                {r.relationship_type}
                              </span>
                            </td>
                            <td className="py-2.5 px-4 text-center font-sans">
                              <span className={`px-2 py-0.5 rounded-full border text-[10px] font-medium ${confBadgeColor}`}>
                                {r.confidence_level} ({(r.confidence_score * 100).toFixed(0)}%)
                              </span>
                            </td>
                            <td className="py-2.5 px-4 text-center text-slate-400 font-sans">
                              <span className="px-1.5 py-0.5 rounded bg-slate-800 text-[11px]">
                                {r.evidence_ids?.length || 0}
                              </span>
                            </td>
                            <td className="py-2.5 px-4 text-center text-slate-400 font-sans">
                              {r.observed_count}x
                            </td>
                            <td className="py-2.5 px-4 text-right font-sans">
                              <button
                                onClick={() => setSelectedRelationship(r)}
                                className="px-2 py-1 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded text-xs transition"
                              >
                                View
                              </button>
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
        )}

        {/* Tab 2: TOPOLOGY_GRAPH */}
        {activeTab === 'TOPOLOGY_GRAPH' && (
          <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-5 space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-sm font-semibold text-white">ReconGraph Parameter Topology</h3>
                <p className="text-xs text-slate-400 mt-0.5">
                  Topology contains {graphTopology?.node_count || 0} parameter nodes and {graphTopology?.edge_count || 0} relationship edges.
                </p>
              </div>
              <button
                onClick={() => handleExport('dot')}
                className="flex items-center space-x-1 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-lg text-xs"
              >
                <Download className="w-3.5 h-3.5" />
                <span>Export DOT File</span>
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="md:col-span-2 bg-slate-950 border border-slate-800/80 rounded-lg p-4 font-mono text-xs text-slate-400 max-h-96 overflow-y-auto">
                <div className="text-indigo-400 font-semibold mb-2">Topology Graph Edges:</div>
                {graphTopology?.edges?.length > 0 ? (
                  graphTopology.edges.map((e, idx) => (
                    <div key={idx} className="py-1 border-b border-slate-900 flex items-center justify-between">
                      <div>
                        <span className="text-cyan-400">{e.source_node_id.substring(0, 16)}</span>
                        <span className="text-slate-500 mx-2">{e.direction === 'directed' ? '-->' : '<-->'}</span>
                        <span className="text-cyan-400">{e.target_node_id.substring(0, 16)}</span>
                      </div>
                      <span className="px-2 py-0.5 rounded bg-slate-800 text-[10px] text-yellow-400 font-sans">
                        {e.relationship_type}
                      </span>
                    </div>
                  ))
                ) : (
                  <div className="text-slate-500">Zero topology edges loaded. Run discovery to populate.</div>
                )}
              </div>

              <div className="bg-slate-950 border border-slate-800/80 rounded-lg p-4 text-xs space-y-3">
                <div className="text-white font-semibold flex items-center space-x-1.5">
                  <Info className="w-4 h-4 text-indigo-400" />
                  <span>Graph Integrity Bounds</span>
                </div>
                <div className="text-slate-400 text-xs space-y-2">
                  <p>• Max BFS depth is bounded to <strong>5</strong> to prevent combinatorial explosions.</p>
                  <p>• Node traversal caps at <strong>500 nodes</strong> per neighborhood query.</p>
                  <p>• Symmetrical relationships (<code className="text-indigo-300">co_occurs_with</code>, <code className="text-indigo-300">similar_name</code>) are undirected; dependency & structural relationships are strictly directed.</p>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Tab 3: STRUCTURAL_HIERARCHIES */}
        {activeTab === 'STRUCTURAL_HIERARCHIES' && (
          <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-5 space-y-4">
            <h3 className="text-sm font-semibold text-white">Hierarchical Object & Container Mappings</h3>
            <p className="text-xs text-slate-400">
              Discovered parent-child relationships linking root objects to nested dot-paths and array fields.
            </p>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {structuralRels.map((r) => (
                <div key={r.relationship_id} className="p-3 bg-slate-950 border border-slate-800 rounded-lg flex items-center justify-between text-xs">
                  <div>
                    <div className="text-slate-400 text-[10px]">Container Parent:</div>
                    <div className="font-semibold text-emerald-400 font-mono">{r.source_parameter_id}</div>
                    <div className="text-slate-400 text-[10px] mt-1">Nested Field / Element:</div>
                    <div className="font-semibold text-cyan-400 font-mono">{r.target_parameter_id}</div>
                  </div>
                  <div className="text-right">
                    <span className="px-2 py-0.5 rounded bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 text-[10px]">
                      {r.relationship_type}
                    </span>
                    <div className="text-[10px] text-slate-500 mt-1 font-mono">{r.observed_count} observed</div>
                  </div>
                </div>
              ))}
              {structuralRels.length === 0 && (
                <div className="col-span-2 text-center py-8 text-slate-500 text-xs">
                  No nested dot-path or array element parameters discovered yet.
                </div>
              )}
            </div>
          </div>
        )}

        {/* Tab 4: DEPENDENCY_CHAINS */}
        {activeTab === 'DEPENDENCY_CHAINS' && (
          <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-5 space-y-4">
            <h3 className="text-sm font-semibold text-white">Conditional Prerequisites & Dependency Ordering</h3>
            <p className="text-xs text-slate-400">
              Directed dependencies where presence or behavior of one parameter depends on another input.
            </p>

            <div className="space-y-3">
              {conditionalRels.map((r) => (
                <div key={r.relationship_id} className="p-3 bg-slate-950 border border-slate-800 rounded-lg flex items-center justify-between text-xs">
                  <div className="flex items-center space-x-3">
                    <div className="font-mono text-cyan-400">{r.source_parameter_id}</div>
                    <ArrowRight className="w-4 h-4 text-amber-400" />
                    <div className="font-mono text-cyan-400">{r.target_parameter_id}</div>
                  </div>
                  <div className="flex items-center space-x-2">
                    <span className="px-2 py-0.5 rounded bg-amber-500/10 border border-amber-500/20 text-amber-400 text-[10px]">
                      {r.relationship_type}
                    </span>
                    <span className="text-slate-400 text-[10px]">{r.confidence_level}</span>
                  </div>
                </div>
              ))}
              {conditionalRels.length === 0 && (
                <div className="text-center py-8 text-slate-500 text-xs">
                  No conditional or parameter ordering rules recorded yet.
                </div>
              )}
            </div>
          </div>
        )}

        {/* Tab 5: CROSS_ENDPOINT */}
        {activeTab === 'CROSS_ENDPOINT' && (
          <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-5 space-y-4">
            <h3 className="text-sm font-semibold text-white">Candidate Equivalent Parameters Across Endpoints</h3>
            <p className="text-xs text-slate-400">
              Hypothesized identical input concepts shared across endpoints, revealing API standardization or subtle horizontal exposure.
            </p>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {candidateEquivalents.map((r) => (
                <div key={r.relationship_id} className="p-3 bg-slate-950 border border-slate-800 rounded-lg text-xs space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-cyan-400">
                      {r.metadata?.source_param_name || r.source_parameter_id}
                    </span>
                    <span className="px-2 py-0.5 rounded bg-cyan-500/10 border border-cyan-500/20 text-cyan-400 text-[10px]">
                      {r.confidence_level}
                    </span>
                  </div>
                  <div className="text-slate-400 text-[11px]">
                    Candidate equivalent between endpoints:
                  </div>
                  <div className="font-mono text-[10px] text-slate-500">
                    Source: {r.source_parameter_id}<br />
                    Target: {r.target_parameter_id}
                  </div>
                </div>
              ))}
              {candidateEquivalents.length === 0 && (
                <div className="col-span-2 text-center py-8 text-slate-500 text-xs">
                  No candidate equivalent parameters found across endpoints.
                </div>
              )}
            </div>
          </div>
        )}

        {/* Tab 6: SIGNALS_CONFLICTS */}
        {activeTab === 'SIGNALS_CONFLICTS' && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Contradictory Observations */}
            <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-5 space-y-3">
              <h3 className="text-sm font-semibold text-rose-400 flex items-center space-x-2">
                <AlertTriangle className="w-4 h-4" />
                <span>Contradictory Observations ({conflicts.length})</span>
              </h3>
              <p className="text-xs text-slate-400">
                Incompatible schemas, validation discrepancies, or state behaviors observed across sources.
              </p>
              <div className="space-y-2">
                {conflicts.map((c) => (
                  <div key={c.relationship_id} className="p-3 bg-rose-950/20 border border-rose-800/40 rounded-lg text-xs space-y-1">
                    <div className="font-semibold text-rose-200">
                      Conflict between {c.source_parameter_id} and {c.target_parameter_id}
                    </div>
                    <div className="text-rose-300 text-[11px]">
                      {c.contradiction_details?.conflict_reason || 'Discrepancy observed across sources'}
                    </div>
                  </div>
                ))}
                {conflicts.length === 0 && (
                  <div className="text-center py-6 text-slate-500 text-xs">
                    Zero contradictory parameter observations recorded.
                  </div>
                )}
              </div>
            </div>

            {/* Prioritized Signals */}
            <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-5 space-y-3">
              <h3 className="text-sm font-semibold text-amber-400 flex items-center space-x-2">
                <Sparkles className="w-4 h-4" />
                <span>Prioritized Investigation Signals ({signals.length})</span>
              </h3>
              <p className="text-xs text-slate-400">
                Emitted signals for Phase 107 security investigation prioritizing high-interest parameter connections.
              </p>
              <div className="space-y-2">
                {signals.map((s) => (
                  <div key={s.signal_id} className="p-3 bg-slate-950 border border-slate-800 rounded-lg text-xs space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-cyan-400">{s.signal_type}</span>
                      <span className="px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 text-[10px] font-bold">
                        Score: {s.priority_score}
                      </span>
                    </div>
                    <div className="text-slate-300 text-[11px]">{s.reason}</div>
                  </div>
                ))}
                {signals.length === 0 && (
                  <div className="text-center py-6 text-slate-500 text-xs">
                    Zero relationship investigation signals pending.
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Selected Relationship Detail Modal */}
      {selectedRelationship && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-xl max-w-xl w-full p-5 space-y-4 max-h-[85vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div className="flex items-center space-x-2">
                <GitFork className="w-4 h-4 text-indigo-400" />
                <h3 className="text-sm font-semibold text-white">Relationship Details</h3>
              </div>
              <button
                onClick={() => setSelectedRelationship(null)}
                className="text-slate-400 hover:text-slate-200 text-xs px-2 py-1 bg-slate-800 rounded"
              >
                Close
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div className="grid grid-cols-2 gap-3 bg-slate-950 p-3 rounded-lg border border-slate-800/80">
                <div>
                  <div className="text-slate-400 text-[10px]">Relationship ID:</div>
                  <div className="font-mono text-slate-200">{selectedRelationship.relationship_id}</div>
                </div>
                <div>
                  <div className="text-slate-400 text-[10px]">Type:</div>
                  <div className="font-semibold text-yellow-400">{selectedRelationship.relationship_type}</div>
                </div>
                <div>
                  <div className="text-slate-400 text-[10px]">Direction:</div>
                  <div className="font-semibold text-slate-200">{selectedRelationship.direction}</div>
                </div>
                <div>
                  <div className="text-slate-400 text-[10px]">Confidence:</div>
                  <div className="font-semibold text-emerald-400">
                    {selectedRelationship.confidence_level} ({(selectedRelationship.confidence_score * 100).toFixed(0)}%)
                  </div>
                </div>
              </div>

              <div>
                <div className="text-slate-400 text-[11px] mb-1">Source & Target Parameters:</div>
                <div className="p-2.5 bg-slate-950 rounded-lg border border-slate-800 font-mono text-[11px] space-y-1">
                  <div>Source: <span className="text-cyan-400">{selectedRelationship.source_parameter_id}</span></div>
                  <div>Target: <span className="text-cyan-400">{selectedRelationship.target_parameter_id}</span></div>
                </div>
              </div>

              {selectedRelationship.confidence_factors?.length > 0 && (
                <div>
                  <div className="text-slate-400 text-[11px] mb-1">Confidence Factors:</div>
                  <div className="p-2.5 bg-slate-950 rounded-lg border border-slate-800 space-y-1">
                    {selectedRelationship.confidence_factors.map((f, i) => (
                      <div key={i} className="text-slate-300 text-[11px]">• {f}</div>
                    ))}
                  </div>
                </div>
              )}

              {selectedRelationship.evidence_ids?.length > 0 && (
                <div>
                  <div className="text-slate-400 text-[11px] mb-1">Evidence Records:</div>
                  <div className="p-2.5 bg-slate-950 rounded-lg border border-slate-800 space-y-1">
                    {selectedRelationship.evidence_ids.map((ev, i) => (
                      <div key={i} className="text-slate-300 font-mono text-[10px]">• {ev}</div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
