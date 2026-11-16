import React, { useState } from 'react';
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  BarChart2,
  CheckCircle,
  Clock,
  Compass,
  Cpu,
  Database,
  ExternalLink,
  Eye,
  FileText,
  Filter,
  GitBranch,
  Layers,
  Lock,
  RefreshCw,
  RotateCcw,
  Scale,
  Search,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Sliders,
  Terminal,
  TrendingUp,
  XCircle,
  Zap,
} from 'lucide-react';

export default function StateTransitionCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview'); // 'overview', 'transitions', 'graph', 'cycles'
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedTransition, setSelectedTransition] = useState(null);
  const [categoryFilter, setCategoryFilter] = useState('ALL');
  const [securityOnly, setSecurityOnly] = useState(false);
  const [isComparing, setIsComparing] = useState(false);
  const [isBootstrapping, setIsBootstrapping] = useState(false);

  // Engine status state
  const [status, setStatus] = useState({
    stageId: "HZN-332-STATE-TRANSITION",
    safetyInvariant: "HZN-332-TRANSITION-INTEGRITY",
    engineStatus: "OPERATIONAL",
    totalTransitions: 8,
    securityRelevantCount: 3,
    graphNodes: 12,
    graphEdges: 8,
    cyclesDetected: 1,
    lastUpdated: new Date().toISOString(),
  });

  // Sample recorded transitions
  const [transitions, setTransitions] = useState([
    {
      transition_id: "STRAN-STAT-01",
      target_id: "example.com",
      endpoint_id: "EP-ADMIN-01",
      route: "/admin/dashboard",
      method: "GET",
      category: "AUTHZ_BEHAVIOR_CHANGED",
      source_scan_id: "SCAN-SYNTH-01",
      destination_scan_id: "SCAN-SYNTH-02",
      previous_value: 403,
      current_value: 200,
      explanation: "HTTP status code shifted from 403 Forbidden to 200 OK under comparable authentication context.",
      compatibility_outcome: "COMPARABLE",
      novelty_score: 0.90,
      comparison_confidence: 0.95,
      security_relevance: 0.92,
      composite_priority: 0.93,
      is_security_relevant: true,
      alternative_explanations: [
        "Intentional public exposure of previously restricted route.",
        "Role permissions were legitimately expanded in a recent RBAC configuration update.",
      ],
      recommended_action: "Perform a non-intrusive unauthenticated GET request and compare response structure against authenticated administrative sessions.",
      created_at: "2026-10-20T08:15:00Z",
    },
    {
      transition_id: "STRAN-SECHDR-02",
      target_id: "example.com",
      endpoint_id: "EP-ADMIN-01",
      route: "/admin/dashboard",
      method: "GET",
      category: "SECURITY_HEADER_CHANGED",
      source_scan_id: "SCAN-SYNTH-01",
      destination_scan_id: "SCAN-SYNTH-02",
      previous_value: { "content-security-policy": "default-src 'self'" },
      current_value: {},
      explanation: "Previously present security headers missing or disabled: content-security-policy.",
      compatibility_outcome: "COMPARABLE",
      novelty_score: 0.75,
      comparison_confidence: 0.95,
      security_relevance: 0.80,
      composite_priority: 0.81,
      is_security_relevant: true,
      alternative_explanations: [
        "Reverse proxy or CDN configuration reload omitted header injection directives.",
      ],
      recommended_action: "Audit reverse proxy header configurations to restore CSP policy.",
      created_at: "2026-10-20T08:15:02Z",
    },
    {
      transition_id: "STRAN-PTYPE-03",
      target_id: "example.com",
      endpoint_id: "EP-USER-02",
      route: "/api/v1/profile",
      method: "GET",
      category: "PARAM_TYPE_CHANGED",
      parameter_name: "account_id",
      parameter_location: "QUERY",
      source_scan_id: "SCAN-SYNTH-01",
      destination_scan_id: "SCAN-SYNTH-02",
      previous_value: "INTEGER",
      current_value: "STRING",
      explanation: "Parameter 'account_id' observed type changed from INTEGER to STRING.",
      compatibility_outcome: "COMPARABLE",
      novelty_score: 0.70,
      comparison_confidence: 0.90,
      security_relevance: 0.75,
      composite_priority: 0.76,
      is_security_relevant: true,
      alternative_explanations: [
        "Backend introduced support for alphanumeric account GUIDs.",
      ],
      recommended_action: "Test parameter with boundary values and unexpected strings to verify type-juggling defenses.",
      created_at: "2026-10-20T08:15:05Z",
    },
    {
      transition_id: "STRAN-CTYPE-04",
      target_id: "example.com",
      endpoint_id: "EP-ABOUT-03",
      route: "/about",
      method: "GET",
      category: "RESPONSE_CONTENT_TYPE_CHANGED",
      source_scan_id: "SCAN-SYNTH-01",
      destination_scan_id: "SCAN-SYNTH-02",
      previous_value: "text/html",
      current_value: "application/json",
      explanation: "Response Content-Type changed from 'text/html' to 'application/json'.",
      compatibility_outcome: "COMPARABLE",
      novelty_score: 0.65,
      comparison_confidence: 0.90,
      security_relevance: 0.40,
      composite_priority: 0.55,
      is_security_relevant: false,
      alternative_explanations: ["Endpoint migrated to SPA JSON API."],
      recommended_action: "Verify client consuming endpoint properly handles JSON format.",
      created_at: "2026-10-20T08:15:10Z",
    },
  ]);

  // Detected cycles
  const [cycles, setCycles] = useState([
    ["SNODE-200-OK (SCAN-1)", "SNODE-500-ERR (SCAN-2)", "SNODE-200-OK (SCAN-3)"],
  ]);

  const handleBootstrap = () => {
    setIsBootstrapping(true);
    setTimeout(() => {
      setIsBootstrapping(false);
      setStatus(prev => ({
        ...prev,
        totalTransitions: prev.totalTransitions + 4,
        securityRelevantCount: prev.securityRelevantCount + 2,
        graphNodes: prev.graphNodes + 4,
        graphEdges: prev.graphEdges + 4,
      }));
    }, 600);
  };

  const handleRunCompare = () => {
    setIsComparing(true);
    setTimeout(() => {
      setIsComparing(false);
    }, 500);
  };

  const filteredTransitions = transitions.filter(t => {
    if (securityOnly && !t.is_security_relevant) return false;
    if (categoryFilter !== 'ALL' && t.category !== categoryFilter) return false;
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      return (
        t.route.toLowerCase().includes(q) ||
        t.category.toLowerCase().includes(q) ||
        t.explanation.toLowerCase().includes(q) ||
        (t.parameter_name && t.parameter_name.toLowerCase().includes(q))
      );
    }
    return true;
  });

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 overflow-y-auto">
      {/* Top Header */}
      <div className="border-b border-slate-800 bg-slate-900/60 p-6 backdrop-blur">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-3">
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
                {status.stageId}
              </span>
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-indigo-500/20 text-indigo-400 border border-indigo-500/30">
                Milestone 2
              </span>
              <span className="flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium bg-emerald-950 text-emerald-400 border border-emerald-800">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"></span>
                {status.engineStatus}
              </span>
            </div>
            <h1 className="text-2xl font-bold mt-2 text-white flex items-center gap-2">
              <GitBranch className="w-6 h-6 text-emerald-400" />
              Endpoint & Parameter State Transition Intelligence
            </h1>
            <p className="text-sm text-slate-400 mt-1">
              Deterministic state comparison across scans, coverage-certified absence, parameter location tracking & transition graphs.
            </p>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={handleBootstrap}
              disabled={isBootstrapping}
              className="flex items-center gap-2 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-lg text-sm font-medium border border-slate-700 transition"
            >
              <RefreshCw className={`w-4 h-4 ${isBootstrapping ? 'animate-spin text-emerald-400' : ''}`} />
              Bootstrap Scans
            </button>
            <button
              onClick={handleRunCompare}
              disabled={isComparing}
              className="flex items-center gap-2 px-4 py-1.5 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg text-sm font-medium shadow-lg shadow-emerald-900/40 transition"
            >
              <Activity className={`w-4 h-4 ${isComparing ? 'animate-spin' : ''}`} />
              Compare Scans
            </button>
          </div>
        </div>

        {/* Safety Invariant Banner */}
        <div className="mt-4 p-3 bg-slate-900/90 border border-emerald-500/30 rounded-lg flex items-center justify-between text-xs text-slate-300">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-emerald-400 shrink-0" />
            <span>
              <strong className="text-emerald-400">Safety Invariant: {status.safetyInvariant}</strong> — An observed state transition is an empirical signal, never converted to a vulnerability finding or severity score without independent verification.
            </span>
          </div>
          <span className="text-slate-500">Local-First Cockpit</span>
        </div>
      </div>

      {/* Main Content Area */}
      <div className="p-6 space-y-6 flex-1">
        {/* Metric Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="p-4 bg-slate-900/50 border border-slate-800 rounded-xl">
            <div className="flex items-center justify-between text-slate-400">
              <span className="text-xs uppercase font-semibold">Total Transitions</span>
              <Activity className="w-4 h-4 text-indigo-400" />
            </div>
            <div className="mt-2 text-2xl font-bold text-white">{status.totalTransitions}</div>
            <div className="text-xs text-slate-500 mt-1">Across historical runs</div>
          </div>

          <div className="p-4 bg-slate-900/50 border border-slate-800 rounded-xl">
            <div className="flex items-center justify-between text-slate-400">
              <span className="text-xs uppercase font-semibold">Security Relevant Leads</span>
              <ShieldAlert className="w-4 h-4 text-amber-400" />
            </div>
            <div className="mt-2 text-2xl font-bold text-amber-400">{status.securityRelevantCount}</div>
            <div className="text-xs text-slate-500 mt-1">Access & schema shifts</div>
          </div>

          <div className="p-4 bg-slate-900/50 border border-slate-800 rounded-xl">
            <div className="flex items-center justify-between text-slate-400">
              <span className="text-xs uppercase font-semibold">Graph Nodes</span>
              <Layers className="w-4 h-4 text-emerald-400" />
            </div>
            <div className="mt-2 text-2xl font-bold text-white">{status.graphNodes}</div>
            <div className="text-xs text-slate-500 mt-1">Endpoint state snapshots</div>
          </div>

          <div className="p-4 bg-slate-900/50 border border-slate-800 rounded-xl">
            <div className="flex items-center justify-between text-slate-400">
              <span className="text-xs uppercase font-semibold">State Cycles</span>
              <RotateCcw className="w-4 h-4 text-blue-400" />
            </div>
            <div className="mt-2 text-2xl font-bold text-blue-400">{status.cyclesDetected}</div>
            <div className="text-xs text-slate-500 mt-1">Cyclical state reversions</div>
          </div>
        </div>

        {/* Tab Navigation */}
        <div className="flex items-center gap-2 border-b border-slate-800 pb-2">
          <button
            onClick={() => setActiveTab('overview')}
            className={`px-3 py-1.5 rounded-lg text-sm font-medium transition ${
              activeTab === 'overview'
                ? 'bg-slate-800 text-white border border-slate-700'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            Overview
          </button>
          <button
            onClick={() => setActiveTab('transitions')}
            className={`px-3 py-1.5 rounded-lg text-sm font-medium transition ${
              activeTab === 'transitions'
                ? 'bg-slate-800 text-white border border-slate-700'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            State Transitions ({filteredTransitions.length})
          </button>
          <button
            onClick={() => setActiveTab('graph')}
            className={`px-3 py-1.5 rounded-lg text-sm font-medium transition ${
              activeTab === 'graph'
                ? 'bg-slate-800 text-white border border-slate-700'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            Transition Graph
          </button>
          <button
            onClick={() => setActiveTab('cycles')}
            className={`px-3 py-1.5 rounded-lg text-sm font-medium transition ${
              activeTab === 'cycles'
                ? 'bg-slate-800 text-white border border-slate-700'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            Cycle Detection ({cycles.length})
          </button>
        </div>

        {/* Tab 1: Overview */}
        {activeTab === 'overview' && (
          <div className="space-y-6">
            <div className="p-6 bg-slate-900/40 border border-slate-800 rounded-xl space-y-4">
              <h2 className="text-lg font-semibold text-white">State Transition Intelligence Capabilities</h2>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm text-slate-300">
                <div className="p-4 bg-slate-950/60 border border-slate-800/80 rounded-lg space-y-2">
                  <div className="font-semibold text-emerald-400 flex items-center gap-2">
                    <Shield className="w-4 h-4" /> 4-Valued Presence Semantics
                  </div>
                  <p className="text-xs text-slate-400">
                    Replaces binary flags with OBSERVED_PRESENT, OBSERVED_ABSENT (coverage ≥ 85%), UNKNOWN, and NOT_COMPARABLE.
                  </p>
                </div>

                <div className="p-4 bg-slate-950/60 border border-slate-800/80 rounded-lg space-y-2">
                  <div className="font-semibold text-indigo-400 flex items-center gap-2">
                    <Sliders className="w-4 h-4" /> Parameter Location & Schema
                  </div>
                  <p className="text-xs text-slate-400">
                    Detects parameter relocations (e.g. body to query string), type conversions, and requiredness shifts with strict secret redaction.
                  </p>
                </div>

                <div className="p-4 bg-slate-950/60 border border-slate-800/80 rounded-lg space-y-2">
                  <div className="font-semibold text-amber-400 flex items-center gap-2">
                    <AlertTriangle className="w-4 h-4" /> Explainable Security Rules
                  </div>
                  <p className="text-xs text-slate-400">
                    Formulates alternative benign hypotheses and non-intrusive follow-up actions for 403→200 regressions and missing headers.
                  </p>
                </div>
              </div>
            </div>

            {/* Quick Transition Highlights */}
            <div className="p-6 bg-slate-900/40 border border-slate-800 rounded-xl space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-white uppercase tracking-wider">Top Priority Security Leads</h3>
                <button
                  onClick={() => setActiveTab('transitions')}
                  className="text-xs text-emerald-400 hover:text-emerald-300 flex items-center gap-1"
                >
                  View All <ArrowRight className="w-3.5 h-3.5" />
                </button>
              </div>

              <div className="space-y-3">
                {transitions.filter(t => t.is_security_relevant).slice(0, 3).map(t => (
                  <div
                    key={t.transition_id}
                    onClick={() => { setSelectedTransition(t); setActiveTab('transitions'); }}
                    className="p-3.5 bg-slate-950/60 hover:bg-slate-800/60 border border-slate-800/80 hover:border-slate-700 rounded-lg cursor-pointer transition flex items-center justify-between gap-4"
                  >
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-xs text-emerald-400">{t.method} {t.route}</span>
                        <span className="text-xs px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 border border-amber-500/30">
                          {t.category}
                        </span>
                      </div>
                      <p className="text-xs text-slate-400 mt-1">{t.explanation}</p>
                    </div>

                    <div className="text-right shrink-0">
                      <div className="text-xs font-semibold text-emerald-400">Priority: {t.composite_priority.toFixed(2)}</div>
                      <div className="text-[11px] text-slate-500">{t.source_scan_id} → {t.destination_scan_id}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Tab 2: Transitions List */}
        {activeTab === 'transitions' && (
          <div className="space-y-4">
            {/* Filter Bar */}
            <div className="flex flex-col md:flex-row items-center justify-between gap-4 p-4 bg-slate-900/40 border border-slate-800 rounded-xl">
              <div className="flex items-center gap-3 w-full md:w-auto">
                <div className="relative flex-1 md:w-64">
                  <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-500" />
                  <input
                    type="text"
                    placeholder="Search route, category, param..."
                    value={searchQuery}
                    onChange={e => setSearchQuery(e.target.value)}
                    className="w-full pl-9 pr-3 py-1.5 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:border-emerald-500"
                  />
                </div>

                <select
                  value={categoryFilter}
                  onChange={e => setCategoryFilter(e.target.value)}
                  className="px-3 py-1.5 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-200 focus:outline-none focus:border-emerald-500"
                >
                  <option value="ALL">All Categories</option>
                  <option value="AUTHZ_BEHAVIOR_CHANGED">AUTHZ_BEHAVIOR_CHANGED</option>
                  <option value="SECURITY_HEADER_CHANGED">SECURITY_HEADER_CHANGED</option>
                  <option value="PARAM_TYPE_CHANGED">PARAM_TYPE_CHANGED</option>
                  <option value="PARAM_LOCATION_CHANGED">PARAM_LOCATION_CHANGED</option>
                  <option value="RESPONSE_CONTENT_TYPE_CHANGED">RESPONSE_CONTENT_TYPE_CHANGED</option>
                </select>
              </div>

              <div className="flex items-center gap-2">
                <label className="flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={securityOnly}
                    onChange={e => setSecurityOnly(e.target.checked)}
                    className="rounded bg-slate-950 border-slate-700 text-emerald-500 focus:ring-0"
                  />
                  Security-Relevant Leads Only
                </label>
              </div>
            </div>

            {/* Transitions Table */}
            <div className="border border-slate-800 rounded-xl overflow-hidden bg-slate-900/30">
              <table className="w-full text-left text-sm">
                <thead className="bg-slate-900/80 border-b border-slate-800 text-xs text-slate-400">
                  <tr>
                    <th className="p-3">Route & Method</th>
                    <th className="p-3">Category</th>
                    <th className="p-3">Security</th>
                    <th className="p-3">Priority</th>
                    <th className="p-3">Scan Transition</th>
                    <th className="p-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {filteredTransitions.map(t => (
                    <tr key={t.transition_id} className="hover:bg-slate-800/30 transition">
                      <td className="p-3 font-mono text-xs">
                        <span className="font-bold text-white">{t.method}</span>{' '}
                        <span className="text-slate-300">{t.route}</span>
                        {t.parameter_name && (
                          <div className="text-[11px] text-indigo-400 font-mono mt-0.5">
                            param: {t.parameter_name} ({t.parameter_location})
                          </div>
                        )}
                      </td>
                      <td className="p-3">
                        <span className="px-2 py-0.5 rounded text-xs bg-slate-800 text-slate-300 border border-slate-700 font-mono">
                          {t.category}
                        </span>
                      </td>
                      <td className="p-3">
                        {t.is_security_relevant ? (
                          <span className="px-2 py-0.5 rounded text-xs bg-red-500/20 text-red-400 border border-red-500/30 font-semibold">
                            YES
                          </span>
                        ) : (
                          <span className="px-2 py-0.5 rounded text-xs bg-slate-800 text-slate-500">
                            NO
                          </span>
                        )}
                      </td>
                      <td className="p-3">
                        <div className="flex items-center gap-2">
                          <div className="w-12 h-1.5 bg-slate-800 rounded-full overflow-hidden">
                            <div
                              className="h-full bg-emerald-400"
                              style={{ width: `${Math.round(t.composite_priority * 100)}%` }}
                            ></div>
                          </div>
                          <span className="text-xs text-slate-300 font-mono">{t.composite_priority.toFixed(2)}</span>
                        </div>
                      </td>
                      <td className="p-3 text-xs text-slate-400">
                        {t.source_scan_id} <ArrowRight className="w-3 h-3 inline text-slate-600" /> {t.destination_scan_id}
                      </td>
                      <td className="p-3 text-right">
                        <button
                          onClick={() => setSelectedTransition(t)}
                          className="px-2.5 py-1 text-xs bg-slate-800 hover:bg-slate-700 text-slate-200 rounded border border-slate-700 transition"
                        >
                          Inspect
                        </button>
                      </td>
                    </tr>
                  ))}
                  {filteredTransitions.length === 0 && (
                    <tr>
                      <td colSpan="6" className="p-6 text-center text-slate-500 text-xs">
                        No state transitions match the active filter criteria.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>

            {/* Detail Drawer */}
            {selectedTransition && (
              <div className="p-6 bg-slate-900/90 border border-emerald-500/30 rounded-xl space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="font-semibold text-white flex items-center gap-2">
                    <Eye className="w-4 h-4 text-emerald-400" />
                    Transition Detail: {selectedTransition.transition_id}
                  </h3>
                  <button
                    onClick={() => setSelectedTransition(null)}
                    className="text-slate-400 hover:text-slate-200 text-xs"
                  >
                    Close
                  </button>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                  <div className="space-y-2 p-3 bg-slate-950/70 border border-slate-800 rounded-lg">
                    <div><strong className="text-slate-400">Route:</strong> {selectedTransition.method} {selectedTransition.route}</div>
                    <div><strong className="text-slate-400">Category:</strong> {selectedTransition.category}</div>
                    <div><strong className="text-slate-400">Compatibility:</strong> {selectedTransition.compatibility_outcome}</div>
                    <div><strong className="text-slate-400">Before:</strong> {JSON.stringify(selectedTransition.previous_value)}</div>
                    <div><strong className="text-slate-400">After:</strong> {JSON.stringify(selectedTransition.current_value)}</div>
                  </div>

                  <div className="space-y-2 p-3 bg-slate-950/70 border border-slate-800 rounded-lg">
                    <div><strong className="text-slate-400">Security Relevance:</strong> {selectedTransition.security_relevance.toFixed(2)}</div>
                    <div><strong className="text-slate-400">Comparison Confidence:</strong> {selectedTransition.comparison_confidence.toFixed(2)}</div>
                    <div><strong className="text-slate-400">Novelty Score:</strong> {selectedTransition.novelty_score.toFixed(2)}</div>
                    <div><strong className="text-slate-400">Composite Priority:</strong> {selectedTransition.composite_priority.toFixed(2)}</div>
                  </div>
                </div>

                <div className="space-y-1 text-xs">
                  <strong className="text-amber-400">Alternative Benign Hypotheses:</strong>
                  <ul className="list-disc pl-5 text-slate-300 space-y-0.5">
                    {selectedTransition.alternative_explanations.map((alt, idx) => (
                      <li key={idx}>{alt}</li>
                    ))}
                  </ul>
                </div>

                {selectedTransition.recommended_action && (
                  <div className="p-3 bg-emerald-950/30 border border-emerald-500/20 rounded-lg text-xs">
                    <strong className="text-emerald-400">Recommended Next Step:</strong>
                    <p className="text-slate-300 mt-0.5">{selectedTransition.recommended_action}</p>
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {/* Tab 3: Transition Graph */}
        {activeTab === 'graph' && (
          <div className="p-6 bg-slate-900/40 border border-slate-800 rounded-xl space-y-4">
            <h3 className="font-semibold text-white">Directed State Transition Graph</h3>
            <p className="text-xs text-slate-400">
              Visualizes endpoint state nodes and observed transition edges. Bounded to 5,000 nodes and 10,000 edges.
            </p>
            <div className="p-8 bg-slate-950 border border-slate-800/80 rounded-lg text-center space-y-3">
              <Layers className="w-12 h-12 text-slate-600 mx-auto" />
              <div className="text-sm text-slate-300 font-medium">Graph Network Topology</div>
              <div className="text-xs text-slate-500 max-w-md mx-auto">
                Nodes represent behavioral states (route, method, status code, response fingerprint) while directed edges represent observed transitions between scan runs.
              </div>
              <div className="flex justify-center gap-6 text-xs text-slate-400 pt-2">
                <div>Nodes: <strong className="text-white">{status.graphNodes}</strong></div>
                <div>Edges: <strong className="text-white">{status.graphEdges}</strong></div>
                <div>Security Edges: <strong className="text-amber-400">{status.securityRelevantCount}</strong></div>
              </div>
            </div>
          </div>
        )}

        {/* Tab 4: Cycle Detection */}
        {activeTab === 'cycles' && (
          <div className="p-6 bg-slate-900/40 border border-slate-800 rounded-xl space-y-4">
            <h3 className="font-semibold text-white">Cyclical State Transitions</h3>
            <p className="text-xs text-slate-400">
              Detects applications reverting to prior behaviors (e.g. State A → State B → State A) across deployments or rollback events.
            </p>

            <div className="space-y-3">
              {cycles.map((c, idx) => (
                <div key={idx} className="p-4 bg-slate-950/70 border border-slate-800 rounded-lg text-xs space-y-2">
                  <div className="font-semibold text-blue-400 flex items-center gap-2">
                    <RotateCcw className="w-4 h-4" /> Cycle #{idx + 1} (Length: {c.length})
                  </div>
                  <div className="font-mono text-slate-300 flex items-center flex-wrap gap-2">
                    {c.map((step, sIdx) => (
                      <React.Fragment key={sIdx}>
                        <span className="px-2 py-1 bg-slate-900 border border-slate-800 rounded text-slate-200">
                          {step}
                        </span>
                        {sIdx < c.length - 1 && <ArrowRight className="w-3 h-3 text-slate-600" />}
                      </React.Fragment>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
