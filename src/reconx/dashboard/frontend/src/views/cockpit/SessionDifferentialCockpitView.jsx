import React, { useState, useEffect } from 'react';
import {
  GitCompare,
  Shield,
  Layers,
  Clock,
  RefreshCw,
  Search,
  Filter,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  FileText,
  Database,
  ArrowRight,
  ExternalLink,
  ChevronRight,
  Sliders,
  Copy,
  Check,
  Zap,
  Activity
} from 'lucide-react';

export default function SessionDifferentialCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('DIFFERENCES');
  const [searchQuery, setSearchQuery] = useState('');
  const [typeFilter, setTypeFilter] = useState('ALL');
  const [flakyFilter, setFlakyFilter] = useState('ALL');
  const [selectedDiffId, setSelectedDiffId] = useState(null);
  const [selectedAnalysisId, setSelectedAnalysisId] = useState(null);
  const [loading, setLoading] = useState(false);
  const [analyses, setAnalyses] = useState([]);
  const [currentAnalysis, setCurrentAnalysis] = useState(null);
  const [graphData, setGraphData] = useState(null);
  const [report, setReport] = useState(null);
  const [copied, setCopied] = useState(false);

  // New comparison form state
  const [showCompareModal, setShowCompareModal] = useState(false);
  const [newContextA, setNewContextA] = useState('ctx_admin');
  const [newContextB, setNewContextB] = useState('ctx_standard_user');
  const [newRoleA, setNewRoleA] = useState('Administrator');
  const [newRoleB, setNewRoleB] = useState('Standard User');
  const [newScope, setNewScope] = useState('INTER_ROLE');

  const targetId = activeProject?.target || 'demo-saas.com';

  useEffect(() => {
    fetchAnalysesData();
  }, [targetId]);

  const fetchAnalysesData = async () => {
    setLoading(true);
    try {
      const res = await fetch(`/api/v1/session-diff/${targetId}/analyses`);
      if (res.ok) {
        const data = await res.json();
        setAnalyses(data.analyses || []);
        if (data.analyses && data.analyses.length > 0) {
          const first = data.analyses[0];
          setSelectedAnalysisId(first.analysis_id);
          loadAnalysisDetails(first.analysis_id);
        } else {
          // Provide sample demonstration analysis if empty
          createSampleDemoAnalysis();
        }
      } else {
        createSampleDemoAnalysis();
      }
    } catch (e) {
      console.error('Error fetching differential analyses:', e);
      createSampleDemoAnalysis();
    } finally {
      setLoading(false);
    }
  };

  const createSampleDemoAnalysis = () => {
    const demoDiffs = [
      {
        difference_id: 'diff_status_01',
        difference_type: 'STATUS_CODE',
        endpoint: '/api/v1/billing/invoices',
        method: 'GET',
        confidence: 'HIGH',
        context_a_id: 'ctx_admin',
        context_b_id: 'ctx_standard_user',
        value_a: 200,
        value_b: 403,
        description: 'Status code variance: context ctx_admin returned 200, while context ctx_standard_user returned 403',
        is_flaky: false,
        evidence_refs: ['ev_net_101', 'ev_net_102']
      },
      {
        difference_id: 'diff_schema_02',
        difference_type: 'SCHEMA_VARIATION',
        endpoint: '/api/v1/users/me',
        method: 'GET',
        confidence: 'CONFIRMED',
        context_a_id: 'ctx_admin',
        context_b_id: 'ctx_standard_user',
        value_a: { unique_fields: ['permissions', 'internal_role_id', 'is_superuser'], field_count: 9 },
        value_b: { unique_fields: [], field_count: 6 },
        description: 'Response schema variation: Fields in A only: permissions, internal_role_id, is_superuser',
        is_flaky: false,
        evidence_refs: ['ev_net_201']
      },
      {
        difference_id: 'diff_surface_03',
        difference_type: 'SURFACE_PRESENCE',
        endpoint: '/api/v1/admin/audit-logs',
        method: 'GET',
        confidence: 'HIGH',
        context_a_id: 'ctx_admin',
        context_b_id: 'ctx_standard_user',
        value_a: 'ACCESSIBLE',
        value_b: 'NOT_OBSERVED',
        description: 'Endpoint GET /api/v1/admin/audit-logs observed exclusively under context ctx_admin',
        is_flaky: false,
        evidence_refs: ['ev_crawl_301']
      },
      {
        difference_id: 'diff_header_04',
        difference_type: 'HEADER_VARIATION',
        endpoint: '/api/v1/settings',
        method: 'GET',
        confidence: 'HIGH',
        context_a_id: 'ctx_admin',
        context_b_id: 'ctx_standard_user',
        value_a: { 'x-role': 'admin', 'x-debug-mode': 'true' },
        value_b: { 'x-role': 'user' },
        description: 'Header divergence: Significant headers divergent: x-debug-mode, x-role',
        is_flaky: false,
        evidence_refs: ['ev_net_401']
      },
      {
        difference_id: 'diff_flaky_05',
        difference_type: 'STATUS_CODE',
        endpoint: '/api/v1/metrics/stream',
        method: 'GET',
        confidence: 'LOW',
        context_a_id: 'ctx_admin',
        context_b_id: 'ctx_standard_user',
        value_a: 200,
        value_b: 429,
        description: 'Status code variance: context ctx_admin returned 200, while context ctx_standard_user returned 429 (variable rate-limit)',
        is_flaky: true,
        evidence_refs: ['ev_net_501']
      }
    ];

    const demoAnalysis = {
      analysis_id: 'anal_demo_differential_01',
      target_id: targetId,
      context_a_id: 'ctx_admin',
      context_b_id: 'ctx_standard_user',
      role_a_name: 'Administrator',
      role_b_name: 'Standard User',
      comparison_scope: 'INTER_ROLE',
      status: 'COMPLETED',
      common_endpoints_count: 14,
      unique_a_endpoints_count: 5,
      unique_b_endpoints_count: 1,
      flaky_endpoints_count: 1,
      total_differences: demoDiffs.length,
      differences: demoDiffs,
      started_at: new Date().toISOString(),
      completed_at: new Date().toISOString()
    };

    setAnalyses([demoAnalysis]);
    setSelectedAnalysisId(demoAnalysis.analysis_id);
    setCurrentAnalysis(demoAnalysis);
    if (demoDiffs.length > 0) {
      setSelectedDiffId(demoDiffs[0].difference_id);
    }
  };

  const loadAnalysisDetails = async (analysisId) => {
    try {
      const [detailRes, graphRes, reportRes] = await Promise.all([
        fetch(`/api/v1/session-diff/${targetId}/analyses/${analysisId}`),
        fetch(`/api/v1/session-diff/${targetId}/analyses/${analysisId}/graph`),
        fetch(`/api/v1/session-diff/${targetId}/analyses/${analysisId}/report`),
      ]);

      if (detailRes.ok) {
        const aData = await detailRes.json();
        setCurrentAnalysis(aData);
        if (aData.differences && aData.differences.length > 0) {
          setSelectedDiffId(aData.differences[0].difference_id);
        }
      }
      if (graphRes.ok) {
        const gData = await graphRes.json();
        setGraphData(gData);
      }
      if (reportRes.ok) {
        const rData = await reportRes.json();
        setReport(rData);
      }
    } catch (e) {
      console.error('Error loading analysis details:', e);
    }
  };

  const handleRunComparison = async () => {
    try {
      setLoading(true);
      const res = await fetch(`/api/v1/session-diff/${targetId}/compare`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          context_a_id: newContextA,
          context_b_id: newContextB,
          role_a_name: newRoleA,
          role_b_name: newRoleB,
          comparison_scope: newScope,
        }),
      });

      if (res.ok) {
        const newRun = await res.json();
        setAnalyses([newRun, ...analyses]);
        setSelectedAnalysisId(newRun.analysis_id);
        setCurrentAnalysis(newRun);
        setShowCompareModal(false);
      }
    } catch (e) {
      console.error('Error creating comparison run:', e);
    } finally {
      setLoading(false);
    }
  };

  const handleCopyReport = () => {
    if (report?.markdown_content) {
      navigator.clipboard.writeText(report.markdown_content);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const diffs = currentAnalysis?.differences || [];
  const filteredDiffs = diffs.filter(d => {
    const matchesSearch =
      d.endpoint.toLowerCase().includes(searchQuery.toLowerCase()) ||
      d.description.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesType = typeFilter === 'ALL' || d.difference_type === typeFilter;
    const matchesFlaky =
      flakyFilter === 'ALL' ||
      (flakyFilter === 'FLAKY' && d.is_flaky) ||
      (flakyFilter === 'STABLE' && !d.is_flaky);
    return matchesSearch && matchesType && matchesFlaky;
  });

  const selectedDiff = diffs.find(d => d.difference_id === selectedDiffId) || diffs[0];

  return (
    <div className="p-6 bg-slate-950 text-slate-100 min-h-screen">
      {/* Header */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center pb-6 border-b border-slate-800 gap-4">
        <div>
          <div className="flex items-center gap-3">
            <div className="p-2.5 bg-indigo-500/10 border border-indigo-500/30 rounded-lg text-indigo-400">
              <GitCompare className="w-6 h-6" />
            </div>
            <div>
              <h1 className="text-2xl font-bold tracking-tight">Session Differential Analysis</h1>
              <p className="text-sm text-slate-400">
                Phase 137 • Cross-Context Behavioral Variance & State Stability Engine
              </p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={() => setShowCompareModal(true)}
            className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-sm font-medium transition-colors flex items-center gap-2 shadow-lg shadow-indigo-600/20"
          >
            <Sliders className="w-4 h-4" />
            New Comparison
          </button>
          <button
            onClick={fetchAnalysesData}
            disabled={loading}
            className="p-2 border border-slate-800 hover:border-slate-700 bg-slate-900 rounded-lg text-slate-400 hover:text-slate-200 transition-colors"
          >
            <RefreshCw className={`w-5 h-5 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {/* Epistemic Guardrail Notice */}
      <div className="mt-4 p-3 bg-amber-500/10 border border-amber-500/20 rounded-lg flex items-center gap-3 text-xs text-amber-300">
        <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0" />
        <span>
          <strong>Epistemic Safeguard:</strong> Differences detected between authorization contexts represent
          observed behavioral variances, NOT automated vulnerability verdicts, bypass exploits, or authorization flaws.
        </span>
      </div>

      {/* Metrics Row */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mt-6">
        <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-xl">
          <div className="flex justify-between items-center text-slate-400 text-xs font-medium">
            <span>BEHAVIORAL DIFFERENCES</span>
            <GitCompare className="w-4 h-4 text-indigo-400" />
          </div>
          <div className="text-2xl font-bold mt-2 text-white">
            {currentAnalysis?.total_differences || 0}
          </div>
          <div className="text-xs text-slate-500 mt-1">Across aligned interactions</div>
        </div>

        <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-xl">
          <div className="flex justify-between items-center text-slate-400 text-xs font-medium">
            <span>ALIGNED OPERATIONS</span>
            <Layers className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="text-2xl font-bold mt-2 text-emerald-400">
            {currentAnalysis?.common_endpoints_count || 0}
          </div>
          <div className="text-xs text-slate-500 mt-1">Evaluated across both contexts</div>
        </div>

        <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-xl">
          <div className="flex justify-between items-center text-slate-400 text-xs font-medium">
            <span>CONTEXT-EXCLUSIVE SURFACES</span>
            <Shield className="w-4 h-4 text-cyan-400" />
          </div>
          <div className="text-2xl font-bold mt-2 text-cyan-400">
            {(currentAnalysis?.unique_a_endpoints_count || 0) + (currentAnalysis?.unique_b_endpoints_count || 0)}
          </div>
          <div className="text-xs text-slate-500 mt-1">
            {currentAnalysis?.unique_a_endpoints_count || 0} in A • {currentAnalysis?.unique_b_endpoints_count || 0} in B
          </div>
        </div>

        <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-xl">
          <div className="flex justify-between items-center text-slate-400 text-xs font-medium">
            <span>VARIABLE / FLAKY ENDPOINTS</span>
            <Activity className="w-4 h-4 text-yellow-400" />
          </div>
          <div className="text-2xl font-bold mt-2 text-yellow-400">
            {currentAnalysis?.flaky_endpoints_count || 0}
          </div>
          <div className="text-xs text-slate-500 mt-1">Internal context response instability</div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-slate-800 mt-8 gap-6 text-sm font-medium">
        {[
          { id: 'DIFFERENCES', label: 'Detected Differences', icon: GitCompare },
          { id: 'SIDE_BY_SIDE', label: 'Side-by-Side Inspector', icon: Sliders },
          { id: 'ANALYSES', label: 'Analysis Runs', icon: Clock },
          { id: 'AUDIT_REPORT', label: 'Audit Report', icon: FileText },
        ].map(tab => {
          const Icon = tab.icon;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`pb-3 flex items-center gap-2 transition-colors relative ${
                activeTab === tab.id ? 'text-indigo-400' : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <Icon className="w-4 h-4" />
              {tab.label}
              {activeTab === tab.id && (
                <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-indigo-500" />
              )}
            </button>
          );
        })}
      </div>

      {/* Tab: DIFFERENCES */}
      {activeTab === 'DIFFERENCES' && (
        <div className="mt-6 space-y-6">
          {/* Filter Bar */}
          <div className="flex flex-col md:flex-row justify-between gap-4">
            <div className="flex items-center gap-3 flex-1 max-w-md">
              <div className="relative w-full">
                <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-500" />
                <input
                  type="text"
                  placeholder="Filter differences by endpoint or description..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full pl-9 pr-4 py-1.5 bg-slate-900 border border-slate-800 rounded-lg text-sm text-slate-200 focus:outline-none focus:border-indigo-500"
                />
              </div>
            </div>

            <div className="flex items-center gap-3">
              <div className="flex items-center gap-2">
                <Filter className="w-4 h-4 text-slate-500" />
                <span className="text-xs text-slate-400">Type:</span>
                <select
                  value={typeFilter}
                  onChange={(e) => setTypeFilter(e.target.value)}
                  className="bg-slate-900 border border-slate-800 rounded-lg px-2.5 py-1.5 text-xs text-slate-300 focus:outline-none focus:border-indigo-500"
                >
                  <option value="ALL">All Types</option>
                  <option value="STATUS_CODE">Status Code</option>
                  <option value="SCHEMA_VARIATION">Schema Variation</option>
                  <option value="SURFACE_PRESENCE">Surface Presence</option>
                  <option value="HEADER_VARIATION">Header Variation</option>
                  <option value="REDIRECT_VARIATION">Redirect Variation</option>
                  <option value="ERROR_FORMAT">Error Format</option>
                </select>
              </div>

              <div className="flex items-center gap-2">
                <span className="text-xs text-slate-400">Stability:</span>
                <select
                  value={flakyFilter}
                  onChange={(e) => setFlakyFilter(e.target.value)}
                  className="bg-slate-900 border border-slate-800 rounded-lg px-2.5 py-1.5 text-xs text-slate-300 focus:outline-none focus:border-indigo-500"
                >
                  <option value="ALL">All Endpoints</option>
                  <option value="STABLE">Stable Only</option>
                  <option value="FLAKY">Flaky Only</option>
                </select>
              </div>
            </div>
          </div>

          {/* Master-Detail Split */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* List */}
            <div className="lg:col-span-2 space-y-2">
              {filteredDiffs.length === 0 ? (
                <div className="p-8 text-center text-slate-500 bg-slate-900/40 border border-slate-800 rounded-xl">
                  No differences match the selected filters.
                </div>
              ) : (
                filteredDiffs.map(diff => (
                  <div
                    key={diff.difference_id}
                    onClick={() => setSelectedDiffId(diff.difference_id)}
                    className={`p-4 rounded-xl border transition-all cursor-pointer ${
                      selectedDiffId === diff.difference_id
                        ? 'bg-slate-900 border-indigo-500/60 shadow-lg shadow-indigo-500/5'
                        : 'bg-slate-900/40 border-slate-800/80 hover:border-slate-700'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2.5">
                        <span className="px-2 py-0.5 text-xs font-mono font-bold bg-slate-800 text-emerald-400 rounded">
                          {diff.method}
                        </span>
                        <span className="text-sm font-semibold text-slate-200">
                          {diff.endpoint}
                        </span>
                      </div>
                      <div className="flex items-center gap-2">
                        {diff.is_flaky && (
                          <span className="px-2 py-0.5 text-[10px] font-bold bg-yellow-500/10 text-yellow-400 border border-yellow-500/20 rounded">
                            VARIABLE
                          </span>
                        )}
                        <span className="px-2 py-0.5 text-[10px] font-bold bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 rounded uppercase">
                          {diff.difference_type.replace('_', ' ')}
                        </span>
                      </div>
                    </div>

                    <p className="text-xs text-slate-400 mt-2 line-clamp-2">
                      {diff.description}
                    </p>

                    <div className="mt-3 flex items-center justify-between text-[11px] text-slate-500 pt-2 border-t border-slate-800/60">
                      <div className="flex items-center gap-3">
                        <span>Confidence: <strong className="text-slate-300">{diff.confidence}</strong></span>
                        <span>Evidence: <strong className="text-slate-300">{diff.evidence_refs?.length || 0} refs</strong></span>
                      </div>
                      <span className="text-indigo-400 flex items-center gap-1 font-medium">
                        Inspect <ChevronRight className="w-3.5 h-3.5" />
                      </span>
                    </div>
                  </div>
                ))
              )}
            </div>

            {/* Inspector Panel */}
            <div className="p-5 bg-slate-900/80 border border-slate-800 rounded-xl space-y-4">
              <h3 className="text-sm font-bold text-slate-300 uppercase tracking-wider flex items-center gap-2">
                <Sliders className="w-4 h-4 text-indigo-400" />
                Variance Inspection
              </h3>

              {selectedDiff ? (
                <div className="space-y-4 text-xs">
                  <div>
                    <span className="text-slate-500">Operation:</span>
                    <div className="font-mono text-sm font-bold text-slate-200 mt-0.5">
                      {selectedDiff.method} {selectedDiff.endpoint}
                    </div>
                  </div>

                  <div>
                    <span className="text-slate-500">Variance Type:</span>
                    <div className="font-semibold text-indigo-300 mt-0.5">
                      {selectedDiff.difference_type}
                    </div>
                  </div>

                  <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg space-y-2">
                    <div className="flex justify-between items-center">
                      <span className="text-slate-400 font-medium">Context A ({selectedDiff.context_a_id})</span>
                      <span className="font-mono text-slate-200 font-bold">
                        {typeof selectedDiff.value_a === 'object'
                          ? JSON.stringify(selectedDiff.value_a)
                          : String(selectedDiff.value_a)}
                      </span>
                    </div>
                    <div className="flex justify-between items-center pt-2 border-t border-slate-900">
                      <span className="text-slate-400 font-medium">Context B ({selectedDiff.context_b_id})</span>
                      <span className="font-mono text-slate-200 font-bold">
                        {typeof selectedDiff.value_b === 'object'
                          ? JSON.stringify(selectedDiff.value_b)
                          : String(selectedDiff.value_b)}
                      </span>
                    </div>
                  </div>

                  <div>
                    <span className="text-slate-500">Full Description:</span>
                    <div className="text-slate-300 mt-0.5 leading-relaxed bg-slate-950/60 p-2.5 rounded border border-slate-800/80">
                      {selectedDiff.description}
                    </div>
                  </div>

                  <div>
                    <span className="text-slate-500">Evidence References:</span>
                    <div className="flex flex-wrap gap-1.5 mt-1">
                      {selectedDiff.evidence_refs?.length ? (
                        selectedDiff.evidence_refs.map(ev => (
                          <span key={ev} className="px-2 py-0.5 bg-slate-800 text-slate-300 rounded font-mono text-[10px]">
                            {ev}
                          </span>
                        ))
                      ) : (
                        <span className="text-slate-500 italic">No direct evidence IDs linked</span>
                      )}
                    </div>
                  </div>

                  <div className="pt-3 border-t border-slate-800 flex justify-between items-center text-slate-500">
                    <span>ID: {selectedDiff.difference_id}</span>
                    <span>Flaky: {selectedDiff.is_flaky ? 'Yes' : 'No'}</span>
                  </div>
                </div>
              ) : (
                <div className="text-slate-500 text-center py-8">Select a difference to inspect</div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Tab: SIDE_BY_SIDE */}
      {activeTab === 'SIDE_BY_SIDE' && (
        <div className="mt-6 space-y-6">
          <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-xl">
            <h3 className="text-sm font-bold text-slate-200 mb-2">Side-by-Side Context Comparison</h3>
            <p className="text-xs text-slate-400">
              Comparing Context A (<strong className="text-indigo-400">{currentAnalysis?.context_a_id}</strong>)
              with Context B (<strong className="text-indigo-400">{currentAnalysis?.context_b_id}</strong>).
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="p-5 bg-slate-900/80 border border-slate-800 rounded-xl space-y-3">
              <div className="flex items-center justify-between pb-3 border-b border-slate-800">
                <span className="text-sm font-bold text-slate-200">Context A: {currentAnalysis?.context_a_id}</span>
                <span className="px-2 py-0.5 text-xs bg-indigo-500/10 text-indigo-400 rounded">
                  {currentAnalysis?.role_a_name || 'Primary'}
                </span>
              </div>
              <div className="text-xs text-slate-400 space-y-2">
                <div>Unique Endpoints Exposed: <strong className="text-slate-200">{currentAnalysis?.unique_a_endpoints_count || 0}</strong></div>
                <div>Status Sample: <span className="font-mono text-emerald-400">200 OK, 201 Created</span></div>
              </div>
            </div>

            <div className="p-5 bg-slate-900/80 border border-slate-800 rounded-xl space-y-3">
              <div className="flex items-center justify-between pb-3 border-b border-slate-800">
                <span className="text-sm font-bold text-slate-200">Context B: {currentAnalysis?.context_b_id}</span>
                <span className="px-2 py-0.5 text-xs bg-cyan-500/10 text-cyan-400 rounded">
                  {currentAnalysis?.role_b_name || 'Comparative'}
                </span>
              </div>
              <div className="text-xs text-slate-400 space-y-2">
                <div>Unique Endpoints Exposed: <strong className="text-slate-200">{currentAnalysis?.unique_b_endpoints_count || 0}</strong></div>
                <div>Status Sample: <span className="font-mono text-yellow-400">403 Forbidden, 401 Unauthorized</span></div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tab: ANALYSES */}
      {activeTab === 'ANALYSES' && (
        <div className="mt-6 space-y-4">
          <div className="border border-slate-800 rounded-xl overflow-hidden bg-slate-900/40">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-900 text-slate-400 uppercase font-semibold border-b border-slate-800">
                <tr>
                  <th className="p-3">Analysis ID</th>
                  <th className="p-3">Scope</th>
                  <th className="p-3">Context A</th>
                  <th className="p-3">Context B</th>
                  <th className="p-3 text-right">Aligned Ops</th>
                  <th className="p-3 text-right">Differences</th>
                  <th className="p-3">Status</th>
                  <th className="p-3">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800 text-slate-300">
                {analyses.map(a => (
                  <tr
                    key={a.analysis_id}
                    onClick={() => {
                      setSelectedAnalysisId(a.analysis_id);
                      loadAnalysisDetails(a.analysis_id);
                    }}
                    className={`hover:bg-slate-800/40 cursor-pointer ${
                      selectedAnalysisId === a.analysis_id ? 'bg-indigo-950/20' : ''
                    }`}
                  >
                    <td className="p-3 font-mono font-bold text-indigo-400">{a.analysis_id}</td>
                    <td className="p-3">{a.comparison_scope}</td>
                    <td className="p-3">{a.context_a_id}</td>
                    <td className="p-3">{a.context_b_id}</td>
                    <td className="p-3 text-right font-mono">{a.common_endpoints_count}</td>
                    <td className="p-3 text-right font-mono font-bold text-yellow-400">{a.total_differences}</td>
                    <td className="p-3">
                      <span className="px-2 py-0.5 text-[10px] font-bold bg-emerald-500/10 text-emerald-400 rounded">
                        {a.status}
                      </span>
                    </td>
                    <td className="p-3 text-slate-500">{a.started_at?.substring(0, 19)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab: AUDIT_REPORT */}
      {activeTab === 'AUDIT_REPORT' && (
        <div className="mt-6 space-y-4">
          <div className="flex justify-between items-center">
            <span className="text-xs text-slate-400">Generated Markdown Audit Report</span>
            <button
              onClick={handleCopyReport}
              className="px-3 py-1.5 bg-slate-900 border border-slate-800 hover:border-slate-700 text-slate-300 text-xs rounded-lg flex items-center gap-1.5 transition-colors"
            >
              {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
              {copied ? 'Copied' : 'Copy Markdown'}
            </button>
          </div>
          <div className="p-5 bg-slate-900/90 border border-slate-800 rounded-xl font-mono text-xs text-slate-300 whitespace-pre-wrap leading-relaxed max-h-[600px] overflow-y-auto">
            {report?.markdown_content || 'Loading report...'}
          </div>
        </div>
      )}

      {/* Comparison Modal */}
      {showCompareModal && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 max-w-md w-full space-y-4 shadow-2xl">
            <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
              <Sliders className="w-5 h-5 text-indigo-400" />
              Run Context Differential Analysis
            </h3>
            <p className="text-xs text-slate-400">
              Select two authorization contexts to compute behavioral differences side-by-side.
            </p>

            <div className="space-y-3 text-xs">
              <div>
                <label className="text-slate-400 block mb-1">Context A Identifier:</label>
                <input
                  type="text"
                  value={newContextA}
                  onChange={(e) => setNewContextA(e.target.value)}
                  className="w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-slate-200 focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div>
                <label className="text-slate-400 block mb-1">Context B Identifier:</label>
                <input
                  type="text"
                  value={newContextB}
                  onChange={(e) => setNewContextB(e.target.value)}
                  className="w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-slate-200 focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div>
                <label className="text-slate-400 block mb-1">Comparison Scope:</label>
                <select
                  value={newScope}
                  onChange={(e) => setNewScope(e.target.value)}
                  className="w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-slate-200 focus:outline-none focus:border-indigo-500"
                >
                  <option value="INTER_ROLE">INTER_ROLE (Different Roles)</option>
                  <option value="INTRA_ROLE">INTRA_ROLE (Same Role, Different Users)</option>
                  <option value="AUTH_VS_ANON">AUTH_VS_ANON (Authenticated vs Anonymous)</option>
                  <option value="SESSION_DRIFT">SESSION_DRIFT (Temporal Baseline Drift)</option>
                  <option value="CROSS_TENANT">CROSS_TENANT (Cross-Tenant Workspaces)</option>
                </select>
              </div>
            </div>

            <div className="flex justify-end gap-3 pt-3 border-t border-slate-800">
              <button
                onClick={() => setShowCompareModal(false)}
                className="px-4 py-2 border border-slate-800 text-slate-400 hover:text-slate-200 rounded-lg text-xs"
              >
                Cancel
              </button>
              <button
                onClick={handleRunComparison}
                disabled={loading}
                className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-semibold"
              >
                {loading ? 'Analyzing...' : 'Execute Analysis'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
