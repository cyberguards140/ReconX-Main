import React, { useState, useEffect } from 'react';
import {
  Activity,
  AlertCircle,
  AlertTriangle,
  Award,
  BookOpen,
  Bot,
  BrainCircuit,
  CheckCircle,
  ChevronRight,
  Code,
  Compass,
  Cpu,
  Database,
  ExternalLink,
  Eye,
  FileCode,
  FileSearch,
  FileText,
  Filter,
  Fingerprint,
  GitBranch,
  GitCommit,
  GitPullRequest,
  Globe,
  Hash,
  HelpCircle,
  History,
  Info,
  Layers,
  Link2,
  Lock,
  Maximize2,
  MessageSquare,
  Network,
  Play,
  RefreshCw,
  Search,
  Server,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Split,
  Tag,
  Terminal,
  Upload,
  Workflow,
  XCircle,
  Zap,
} from 'lucide-react';

export default function JavaScriptSemanticCockpitView({ targetId = 'default' }) {
  const [activeTab, setActiveTab] = useState('endpoints');
  const [selectedTarget, setSelectedTarget] = useState(targetId || 'default');
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [actionSuccess, setActionSuccess] = useState('');

  // Domain state
  const [assets, setAssets] = useState([]);
  const [endpoints, setEndpoints] = useState([]);
  const [flows, setFlows] = useState([]);
  const [patterns, setPatterns] = useState([]);
  const [reports, setReports] = useState([]);
  const [selectedAsset, setSelectedAsset] = useState(null);
  const [hypotheses, setHypotheses] = useState([]);

  // Modal / Manual analysis state
  const [showAnalyzeModal, setShowAnalyzeModal] = useState(false);
  const [inputUrl, setInputUrl] = useState('');
  const [inputContent, setInputContent] = useState('');

  // Filters
  const [searchQuery, setSearchQuery] = useState('');
  const [severityFilter, setSeverityFilter] = useState('ALL');
  const [methodFilter, setMethodFilter] = useState('ALL');

  useEffect(() => {
    loadData();
  }, [selectedTarget]);

  const loadData = async () => {
    setLoading(true);
    setErrorMsg('');
    try {
      const [assetsRes, endpointsRes, flowsRes, patternsRes, reportsRes] = await Promise.all([
        fetch(`/api/v1/javascript/assets?target_id=${encodeURIComponent(selectedTarget)}`).then(r => r.ok ? r.json() : []),
        fetch(`/api/v1/javascript/endpoints?target_id=${encodeURIComponent(selectedTarget)}`).then(r => r.ok ? r.json() : []),
        fetch(`/api/v1/javascript/flows?target_id=${encodeURIComponent(selectedTarget)}`).then(r => r.ok ? r.json() : []),
        fetch(`/api/v1/javascript/patterns?target_id=${encodeURIComponent(selectedTarget)}`).then(r => r.ok ? r.json() : []),
        fetch(`/api/v1/javascript/reports?target_id=${encodeURIComponent(selectedTarget)}`).then(r => r.ok ? r.json() : []),
      ]);

      setAssets(Array.isArray(assetsRes) ? assetsRes : []);
      setEndpoints(Array.isArray(endpointsRes) ? endpointsRes : []);
      setFlows(Array.isArray(flowsRes) ? flowsRes : []);
      setPatterns(Array.isArray(patternsRes) ? patternsRes : []);
      setReports(Array.isArray(reportsRes) ? reportsRes : []);

      if (Array.isArray(assetsRes) && assetsRes.length > 0 && !selectedAsset) {
        setSelectedAsset(assetsRes[0]);
      }
    } catch (err) {
      console.error('Failed loading JS semantic intelligence data:', err);
      setErrorMsg('Failed loading JavaScript semantic analysis data. Ensure backend is running.');
    } finally {
      setLoading(false);
    }
  };

  const handleAnalyzeScript = async () => {
    if (!inputUrl || !inputContent) {
      setErrorMsg('Please specify both script URL and code content');
      return;
    }
    setLoading(true);
    setErrorMsg('');
    setActionSuccess('');
    try {
      const res = await fetch('/api/v1/javascript/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          target_id: selectedTarget,
          url: inputUrl,
          content: inputContent,
          source_type: 'EXTERNAL_SCRIPT',
        }),
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Analysis request failed');
      }
      const newReport = await res.json();
      setActionSuccess(`Analyzed asset ${newReport.asset.id} successfully! Discovered ${newReport.endpoints.length} endpoints, ${newReport.security_patterns.length} patterns.`);
      setShowAnalyzeModal(false);
      setInputUrl('');
      setInputContent('');
      await loadData();
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleSynthesizeHypotheses = async (assetId) => {
    setLoading(true);
    setErrorMsg('');
    try {
      const res = await fetch('/api/v1/javascript/hypotheses', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          target_id: selectedTarget,
          asset_id: assetId,
        }),
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Hypothesis formulation failed');
      }
      const data = await res.json();
      setHypotheses(Array.isArray(data) ? data : []);
      setActiveTab('hypotheses');
      setActionSuccess(`Formulated ${data.length} testable research hypotheses grounded in JS findings.`);
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setLoading(false);
    }
  };

  // Filtered views
  const filteredEndpoints = endpoints.filter(ep => {
    const matchesSearch = !searchQuery || ep.normalized_pattern.toLowerCase().includes(searchQuery.toLowerCase()) || ep.client_library.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesMethod = methodFilter === 'ALL' || ep.http_method === methodFilter;
    return matchesSearch && matchesMethod;
  });

  const filteredPatterns = patterns.filter(pat => {
    const matchesSearch = !searchQuery || pat.title.toLowerCase().includes(searchQuery.toLowerCase()) || pat.category.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesSev = severityFilter === 'ALL' || pat.severity === severityFilter;
    return matchesSearch && matchesSev;
  });

  const filteredFlows = flows.filter(fl => {
    return !searchQuery || fl.source.expression.toLowerCase().includes(searchQuery.toLowerCase()) || fl.sink.expression.toLowerCase().includes(searchQuery.toLowerCase());
  });

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 p-6 space-y-6 overflow-y-auto">
      {/* Header & Epistemic Banner */}
      <div className="flex flex-col space-y-3 border-b border-slate-800 pb-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="p-2.5 bg-amber-500/10 border border-amber-500/30 rounded-xl text-amber-400">
              <FileCode className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <h1 className="text-xl font-bold text-slate-100 tracking-tight">JavaScript Semantic Intelligence</h1>
                <span className="px-2 py-0.5 text-xs font-semibold bg-amber-500/10 text-amber-300 border border-amber-500/30 rounded-full">Phase 174</span>
              </div>
              <p className="text-xs text-slate-400">
                Safe static ECMAScript AST analysis, endpoints, candidate DOM flows, storage operations, and deterministic security patterns.
              </p>
            </div>
          </div>

          <div className="flex items-center space-x-3">
            <div className="flex items-center space-x-2 bg-slate-900 border border-slate-800 px-3 py-1.5 rounded-lg text-xs">
              <span className="text-slate-400">Target:</span>
              <input
                type="text"
                value={selectedTarget}
                onChange={(e) => setSelectedTarget(e.target.value)}
                className="bg-transparent text-slate-200 font-mono focus:outline-none w-28"
              />
            </div>
            <button
              onClick={() => setShowAnalyzeModal(true)}
              className="flex items-center space-x-1.5 px-3 py-1.5 bg-amber-600 hover:bg-amber-500 text-white rounded-lg text-xs font-medium transition"
            >
              <Upload className="w-3.5 h-3.5" />
              <span>Ingest & Analyze</span>
            </button>
            <button
              onClick={loadData}
              disabled={loading}
              className="p-2 bg-slate-900 hover:bg-slate-800 border border-slate-800 rounded-lg text-slate-400 hover:text-slate-200 transition"
              title="Refresh Intelligence"
            >
              <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            </button>
          </div>
        </div>

        {/* Epistemic Invariant Disclaimer */}
        <div className="flex items-center space-x-2 bg-slate-900/80 border border-slate-800 px-3 py-2 rounded-lg text-xs text-slate-400">
          <ShieldAlert className="w-4 h-4 text-amber-400 shrink-0" />
          <span>
            <strong className="text-slate-300 font-semibold">Strict Epistemic Invariant: </strong>
            Observed Code &ne; Inferred Behavior &ne; Research Hypothesis &ne; Verified Vulnerability. Client UI gating does not confirm server-side authorization bypass.
          </span>
        </div>

        {/* Notifications */}
        {errorMsg && (
          <div className="flex items-center space-x-2 bg-rose-500/10 border border-rose-500/30 text-rose-300 px-3 py-2 rounded-lg text-xs">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{errorMsg}</span>
          </div>
        )}
        {actionSuccess && (
          <div className="flex items-center space-x-2 bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 px-3 py-2 rounded-lg text-xs">
            <CheckCircle className="w-4 h-4 shrink-0" />
            <span>{actionSuccess}</span>
          </div>
        )}
      </div>

      {/* Summary KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-6 gap-3">
        <div className="bg-slate-900/60 border border-slate-800/80 p-3 rounded-xl flex flex-col">
          <span className="text-xs text-slate-400">Assets</span>
          <span className="text-2xl font-bold text-slate-100 mt-1 font-mono">{assets.length}</span>
          <span className="text-[10px] text-slate-500 mt-1">Parsed & Deduplicated</span>
        </div>
        <div className="bg-slate-900/60 border border-slate-800/80 p-3 rounded-xl flex flex-col">
          <span className="text-xs text-slate-400">Extracted Endpoints</span>
          <span className="text-2xl font-bold text-cyan-400 mt-1 font-mono">{endpoints.length}</span>
          <span className="text-[10px] text-slate-500 mt-1">Templates & Routes</span>
        </div>
        <div className="bg-slate-900/60 border border-slate-800/80 p-3 rounded-xl flex flex-col">
          <span className="text-xs text-slate-400">DOM Flows</span>
          <span className="text-2xl font-bold text-amber-400 mt-1 font-mono">{flows.length}</span>
          <span className="text-[10px] text-slate-500 mt-1">Source &rarr; Sink Paths</span>
        </div>
        <div className="bg-slate-900/60 border border-slate-800/80 p-3 rounded-xl flex flex-col">
          <span className="text-xs text-slate-400">Security Patterns</span>
          <span className="text-2xl font-bold text-rose-400 mt-1 font-mono">{patterns.length}</span>
          <span className="text-[10px] text-slate-500 mt-1">14 Pattern Detectors</span>
        </div>
        <div className="bg-slate-900/60 border border-slate-800/80 p-3 rounded-xl flex flex-col">
          <span className="text-xs text-slate-400">Feature Flags</span>
          <span className="text-2xl font-bold text-indigo-400 mt-1 font-mono">
            {reports.reduce((acc, r) => acc + (r.feature_flags?.length || 0), 0)}
          </span>
          <span className="text-[10px] text-slate-500 mt-1">UI Role & Debug Flags</span>
        </div>
        <div className="bg-slate-900/60 border border-slate-800/80 p-3 rounded-xl flex flex-col">
          <span className="text-xs text-slate-400">Testable Hypotheses</span>
          <span className="text-2xl font-bold text-emerald-400 mt-1 font-mono">{hypotheses.length}</span>
          <span className="text-[10px] text-slate-500 mt-1">Phase 173 Bridge</span>
        </div>
      </div>

      {/* Tabs Header */}
      <div className="flex border-b border-slate-800 space-x-1">
        {[
          { id: 'endpoints', label: 'Endpoints & Routes', count: endpoints.length, icon: Globe },
          { id: 'patterns', label: 'Security Patterns', count: patterns.length, icon: ShieldAlert },
          { id: 'dom_flows', label: 'DOM Data Flows', count: flows.length, icon: Workflow },
          { id: 'assets', label: 'JavaScript Assets', count: assets.length, icon: FileCode },
          { id: 'hypotheses', label: 'Testable Hypotheses', count: hypotheses.length, icon: BrainCircuit },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center space-x-2 px-4 py-2.5 text-xs font-medium border-b-2 transition -mb-px ${
                isActive
                  ? 'border-amber-400 text-amber-400 bg-amber-500/5'
                  : 'border-transparent text-slate-400 hover:text-slate-200 hover:border-slate-700'
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              <span>{tab.label}</span>
              <span className={`px-1.5 py-0.2 rounded-full text-[10px] ${
                isActive ? 'bg-amber-500/20 text-amber-300' : 'bg-slate-800 text-slate-400'
              }`}>
                {tab.count}
              </span>
            </button>
          );
        })}
      </div>

      {/* Tab Content Panels */}
      <div className="flex-1 min-h-0 flex flex-col">
        {/* Tab 1: Endpoints & Routes */}
        {activeTab === 'endpoints' && (
          <div className="flex flex-col space-y-3">
            <div className="flex items-center justify-between gap-3">
              <div className="relative flex-1">
                <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-slate-500" />
                <input
                  type="text"
                  placeholder="Filter endpoint patterns or libraries..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-800 rounded-lg pl-9 pr-3 py-1.5 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-slate-700"
                />
              </div>
              <div className="flex items-center space-x-2">
                <span className="text-xs text-slate-500">Method:</span>
                <select
                  value={methodFilter}
                  onChange={(e) => setMethodFilter(e.target.value)}
                  className="bg-slate-900 border border-slate-800 rounded-lg px-2.5 py-1.5 text-xs text-slate-300 focus:outline-none"
                >
                  <option value="ALL">All Methods</option>
                  <option value="GET">GET</option>
                  <option value="POST">POST</option>
                  <option value="PUT">PUT</option>
                  <option value="DELETE">DELETE</option>
                </select>
              </div>
            </div>

            <div className="bg-slate-900/60 border border-slate-800 rounded-xl overflow-hidden">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-900/90 text-slate-400 uppercase text-[10px] border-b border-slate-800">
                  <tr>
                    <th className="px-4 py-2.5">Method</th>
                    <th className="px-4 py-2.5">Normalized Pattern</th>
                    <th className="px-4 py-2.5">Library</th>
                    <th className="px-4 py-2.5">Type</th>
                    <th className="px-4 py-2.5">Location</th>
                    <th className="px-4 py-2.5 text-right">Confidence</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {filteredEndpoints.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="px-4 py-8 text-center text-slate-500">
                        No endpoint templates match the current filter.
                      </td>
                    </tr>
                  ) : (
                    filteredEndpoints.map((ep) => (
                      <tr key={ep.id} className="hover:bg-slate-800/40 transition">
                        <td className="px-4 py-2.5">
                          <span className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold ${
                            ep.http_method === 'GET' ? 'bg-blue-500/10 text-blue-400 border border-blue-500/20' :
                            ep.http_method === 'POST' ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20' :
                            ep.http_method === 'PUT' ? 'bg-amber-500/10 text-amber-400 border border-amber-500/20' :
                            ep.http_method === 'DELETE' ? 'bg-rose-500/10 text-rose-400 border border-rose-500/20' :
                            'bg-slate-800 text-slate-400'
                          }`}>
                            {ep.http_method}
                          </span>
                        </td>
                        <td className="px-4 py-2.5 font-mono text-cyan-300 font-medium">
                          {ep.normalized_pattern}
                        </td>
                        <td className="px-4 py-2.5 text-slate-300 font-mono text-[11px]">
                          {ep.client_library}
                        </td>
                        <td className="px-4 py-2.5 text-slate-400">
                          {ep.endpoint_type}
                        </td>
                        <td className="px-4 py-2.5 font-mono text-slate-400 text-[11px]">
                          {ep.loc.line}:{ep.loc.column}
                        </td>
                        <td className="px-4 py-2.5 text-right font-mono text-emerald-400">
                          {(ep.confidence * 100).toFixed(0)}%
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Tab 2: Security Patterns */}
        {activeTab === 'patterns' && (
          <div className="flex flex-col space-y-3">
            <div className="flex items-center justify-between gap-3">
              <div className="relative flex-1">
                <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-slate-500" />
                <input
                  type="text"
                  placeholder="Filter security patterns..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-800 rounded-lg pl-9 pr-3 py-1.5 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-slate-700"
                />
              </div>
              <div className="flex items-center space-x-2">
                <span className="text-xs text-slate-500">Severity:</span>
                <select
                  value={severityFilter}
                  onChange={(e) => setSeverityFilter(e.target.value)}
                  className="bg-slate-900 border border-slate-800 rounded-lg px-2.5 py-1.5 text-xs text-slate-300 focus:outline-none"
                >
                  <option value="ALL">All Severities</option>
                  <option value="HIGH">HIGH</option>
                  <option value="MEDIUM">MEDIUM</option>
                  <option value="LOW">LOW</option>
                  <option value="INFORMATIONAL">INFORMATIONAL</option>
                </select>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {filteredPatterns.length === 0 ? (
                <div className="col-span-2 py-8 text-center text-slate-500 bg-slate-900/40 border border-slate-800 rounded-xl">
                  No security research patterns detected matching criteria.
                </div>
              ) : (
                filteredPatterns.map((pat) => (
                  <div key={pat.id} className="bg-slate-900/60 border border-slate-800 rounded-xl p-4 flex flex-col space-y-2.5 hover:border-slate-700 transition">
                    <div className="flex items-center justify-between">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                        pat.severity === 'HIGH' ? 'bg-rose-500/10 text-rose-400 border border-rose-500/20' :
                        pat.severity === 'MEDIUM' ? 'bg-amber-500/10 text-amber-400 border border-amber-500/20' :
                        pat.severity === 'LOW' ? 'bg-blue-500/10 text-blue-400 border border-blue-500/20' :
                        'bg-slate-800 text-slate-400'
                      }`}>
                        {pat.severity}
                      </span>
                      <span className="text-[11px] font-mono text-slate-500">
                        {pat.loc.line}:{pat.loc.column}
                      </span>
                    </div>

                    <h3 className="text-sm font-semibold text-slate-200">{pat.title}</h3>
                    <p className="text-xs text-slate-400 leading-relaxed">{pat.description}</p>

                    <div className="bg-slate-950 p-2 rounded border border-slate-800/80 font-mono text-[11px] text-amber-300/90 truncate">
                      {pat.matched_code_snippet}
                    </div>

                    <div className="pt-2 border-t border-slate-800/60 flex flex-col space-y-1 text-[11px]">
                      <span className="text-slate-400">
                        <strong className="text-slate-300">Verification Requirement: </strong>
                        {pat.verification_requirement}
                      </span>
                      <span className="text-slate-500">
                        <strong className="text-slate-400">Falsifiable Test: </strong>
                        {pat.falsifiable_test}
                      </span>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        )}

        {/* Tab 3: DOM Data Flows */}
        {activeTab === 'dom_flows' && (
          <div className="flex flex-col space-y-3">
            <div className="relative">
              <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-slate-500" />
              <input
                type="text"
                placeholder="Filter source or sink expressions..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full bg-slate-900 border border-slate-800 rounded-lg pl-9 pr-3 py-1.5 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-slate-700"
              />
            </div>

            <div className="bg-slate-900/60 border border-slate-800 rounded-xl overflow-hidden">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-900/90 text-slate-400 uppercase text-[10px] border-b border-slate-800">
                  <tr>
                    <th className="px-4 py-2.5">DOM Source</th>
                    <th className="px-4 py-2.5">HTML / Script Sink</th>
                    <th className="px-4 py-2.5">Confidence</th>
                    <th className="px-4 py-2.5">Research Assessment</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {filteredFlows.length === 0 ? (
                    <tr>
                      <td colSpan={4} className="px-4 py-8 text-center text-slate-500">
                        No candidate DOM flows identified.
                      </td>
                    </tr>
                  ) : (
                    filteredFlows.map((fl) => (
                      <tr key={fl.id} className="hover:bg-slate-800/40 transition">
                        <td className="px-4 py-2.5 font-mono text-amber-300">
                          {fl.source.expression}
                        </td>
                        <td className="px-4 py-2.5 font-mono text-rose-300">
                          {fl.sink.expression}
                        </td>
                        <td className="px-4 py-2.5">
                          <span className="px-2 py-0.5 rounded text-[10px] bg-slate-800 text-slate-300 font-mono">
                            {fl.confidence}
                          </span>
                        </td>
                        <td className="px-4 py-2.5 text-slate-400 text-xs">
                          {fl.research_note}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Tab 4: JavaScript Assets */}
        {activeTab === 'assets' && (
          <div className="flex flex-col space-y-3">
            <div className="bg-slate-900/60 border border-slate-800 rounded-xl overflow-hidden">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-900/90 text-slate-400 uppercase text-[10px] border-b border-slate-800">
                  <tr>
                    <th className="px-4 py-2.5">Asset ID</th>
                    <th className="px-4 py-2.5">Source URL</th>
                    <th className="px-4 py-2.5">Size</th>
                    <th className="px-4 py-2.5">Parse Status</th>
                    <th className="px-4 py-2.5">Obfuscated</th>
                    <th className="px-4 py-2.5 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {assets.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="px-4 py-8 text-center text-slate-500">
                        No JavaScript assets ingested for target '{selectedTarget}'.
                      </td>
                    </tr>
                  ) : (
                    assets.map((a) => (
                      <tr key={a.id} className="hover:bg-slate-800/40 transition">
                        <td className="px-4 py-2.5 font-mono text-cyan-400 font-medium">
                          {a.id}
                        </td>
                        <td className="px-4 py-2.5 font-mono text-slate-300 truncate max-w-xs" title={a.url}>
                          {a.url}
                        </td>
                        <td className="px-4 py-2.5 text-slate-400">
                          {a.size_bytes} B
                        </td>
                        <td className="px-4 py-2.5 font-mono text-emerald-400 text-[11px]">
                          {a.parse_status}
                        </td>
                        <td className="px-4 py-2.5 text-slate-400">
                          {a.is_obfuscated ? `Yes (${a.obfuscation_score.toFixed(2)})` : 'No'}
                        </td>
                        <td className="px-4 py-2.5 text-right space-x-2">
                          <button
                            onClick={() => handleSynthesizeHypotheses(a.id)}
                            className="px-2.5 py-1 bg-indigo-600/30 hover:bg-indigo-600/50 text-indigo-300 border border-indigo-500/30 rounded text-xs transition"
                          >
                            Hypotheses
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

        {/* Tab 5: Testable Hypotheses */}
        {activeTab === 'hypotheses' && (
          <div className="flex flex-col space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-200">Grounded Research Hypotheses (Phase 173 Bridge)</h2>
              <span className="text-xs text-slate-500">{hypotheses.length} Active Hypotheses</span>
            </div>

            {hypotheses.length === 0 ? (
              <div className="p-8 text-center text-slate-500 bg-slate-900/40 border border-slate-800 rounded-xl flex flex-col items-center justify-center space-y-2">
                <BrainCircuit className="w-8 h-8 text-slate-600" />
                <p className="text-xs">No research hypotheses synthesized yet.</p>
                <p className="text-[11px] text-slate-600">Select an asset from the Assets tab and click 'Hypotheses' to bridge findings to Phase 173.</p>
              </div>
            ) : (
              <div className="space-y-3">
                {hypotheses.map((h) => (
                  <div key={h.hypothesis_id} className="bg-slate-900/60 border border-slate-800 rounded-xl p-4 flex flex-col space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-indigo-500/10 text-indigo-300 border border-indigo-500/20">
                        {h.category}
                      </span>
                      <span className="text-[10px] font-mono text-slate-500">{h.hypothesis_id}</span>
                    </div>

                    <h3 className="text-sm font-semibold text-slate-200">{h.title}</h3>
                    <p className="text-xs text-slate-300 leading-relaxed">{h.statement}</p>

                    <div className="bg-slate-950 p-2.5 rounded border border-slate-800/80 text-[11px] text-slate-400 space-y-1">
                      <div>
                        <strong className="text-amber-400">Missing Verification Evidence: </strong>
                        {h.missing_evidence.join('; ') || 'None required'}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Ingest Script Modal */}
      {showAnalyzeModal && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-lg p-6 space-y-4 shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="text-base font-bold text-slate-100 flex items-center space-x-2">
                <FileCode className="w-5 h-5 text-amber-400" />
                <span>Ingest & Analyze JavaScript</span>
              </h3>
              <button
                onClick={() => setShowAnalyzeModal(false)}
                className="text-slate-400 hover:text-slate-200 text-sm"
              >
                &times;
              </button>
            </div>

            <div className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-slate-400 mb-1">Script URL or Path</label>
                <input
                  type="text"
                  placeholder="https://example.com/assets/app.js"
                  value={inputUrl}
                  onChange={(e) => setInputUrl(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-slate-700"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-400 mb-1">JavaScript Source Code</label>
                <textarea
                  rows={8}
                  placeholder="Paste JavaScript source code here..."
                  value={inputContent}
                  onChange={(e) => setInputContent(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg p-3 text-xs font-mono text-slate-200 focus:outline-none focus:border-slate-700"
                />
              </div>
            </div>

            <div className="flex justify-end space-x-2 pt-2 border-t border-slate-800">
              <button
                onClick={() => setShowAnalyzeModal(false)}
                className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg text-xs font-medium transition"
              >
                Cancel
              </button>
              <button
                onClick={handleAnalyzeScript}
                disabled={loading}
                className="px-4 py-1.5 bg-amber-600 hover:bg-amber-500 text-white rounded-lg text-xs font-medium transition flex items-center space-x-1.5"
              >
                {loading && <RefreshCw className="w-3.5 h-3.5 animate-spin" />}
                <span>Start Static Analysis</span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
