import React, { useState, useEffect } from 'react';
import {
  Layers,
  Search,
  Filter,
  ShieldCheck,
  ShieldAlert,
  AlertTriangle,
  HelpCircle,
  RefreshCw,
  ChevronRight,
  Database,
  Code2,
  Lock,
  GitFork,
  Activity,
  Sliders,
  CheckCircle,
  XCircle,
  Eye,
  Info,
  Clock,
  Play,
  Share2,
  FileText
} from 'lucide-react';

const API_BASE = '/api/v1/context';

export default function ContextAwareDetectionCockpitView({ activeProject, onNavigate }) {
  const targetId = activeProject?.id || activeProject?.target || 'default';

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Data states
  const [interpretations, setInterpretations] = useState([]);
  const [rules, setRules] = useState([]);
  const [selectedInterp, setSelectedInterp] = useState(null);
  const [activeTab, setActiveTab] = useState('interpretations');

  // Filters
  const [searchTerm, setSearchTerm] = useState('');
  const [classificationFilter, setClassificationFilter] = useState('');

  // Interactive Evaluator form state
  const [evalForm, setEvalForm] = useState({
    endpoint_url: 'https://app.target.local/api/v1/admin/users',
    http_method: 'POST',
    parameter: 'role_id',
    parameter_location: 'BODY',
    auth_state: 'AUTHENTICATED',
    response_status: 200,
    has_behavior_diff: true,
    change_type: 'ERROR_BEHAVIOR_CHANGE',
    is_cross_tenant: false,
  });
  const [evalResult, setEvalResult] = useState(null);
  const [evalLoading, setEvalLoading] = useState(false);

  // Fetch rules
  const fetchRules = async () => {
    try {
      const res = await fetch(`${API_BASE}/rules`);
      if (res.ok) {
        const data = await res.json();
        setRules(data.rules || []);
      }
    } catch (err) {
      console.error('Failed to load rules:', err);
    }
  };

  useEffect(() => {
    fetchRules();
    // Pre-populate with sample interpretations if empty
    setInterpretations([
      {
        interpretation_id: 'interp_01',
        detection_id: 'det_sql_01',
        target_id: targetId,
        classification: 'CONTEXTUALLY_RELEVANT',
        interpretation_label: 'REPEATABLE_SQL_ANOMALY',
        rationale: 'Reliable 3/3 database behavior differential detected at /api/v1/orders on parameter order_id against PostgreSQL.',
        matched_rules: ['CTX_COMP_REPEATABLE_SQL_ANOMALY'],
        missing_context: [],
        conflicts: [],
        completeness: { score: 0.8, ratio: '8/10' },
        priority_signal: 'ELEVATED',
        timestamp: new Date().toISOString(),
        endpoint: '/api/v1/orders',
        method: 'POST',
        parameter: 'order_id'
      },
      {
        interpretation_id: 'interp_02',
        detection_id: 'det_auth_02',
        target_id: targetId,
        classification: 'CONTEXTUALLY_IRRELEVANT',
        interpretation_label: 'EXPECTED_AUTH_ENFORCEMENT',
        rationale: 'Access to /admin/settings was properly rejected with UNAUTHENTICATED status 401; expected access control behavior.',
        matched_rules: ['CTX_SPEC_EXPECTED_AUTH_REJECTION'],
        missing_context: [],
        conflicts: [],
        completeness: { score: 0.9, ratio: '9/10' },
        priority_signal: 'SUPPRESSED',
        timestamp: new Date().toISOString(),
        endpoint: '/admin/settings',
        method: 'GET',
        parameter: null
      },
      {
        interpretation_id: 'interp_03',
        detection_id: 'det_refl_03',
        target_id: targetId,
        classification: 'CONTEXTUALLY_IRRELEVANT',
        interpretation_label: 'STATIC_ASSET_BENIGN_CONTEXT',
        rationale: 'Target endpoint /assets/app.js is a static resource; observed signals are contextually irrelevant.',
        matched_rules: ['CTX_SPEC_STATIC_ASSET_BENIGN'],
        missing_context: [],
        conflicts: [],
        completeness: { score: 0.7, ratio: '7/10' },
        priority_signal: 'SUPPRESSED',
        timestamp: new Date().toISOString(),
        endpoint: '/assets/app.js',
        method: 'GET',
        parameter: 'v'
      },
      {
        interpretation_id: 'interp_04',
        detection_id: 'det_tenant_04',
        target_id: targetId,
        classification: 'CONTEXTUALLY_RELEVANT',
        interpretation_label: 'CROSS_TENANT_ACCESS_RELEVANT',
        rationale: 'Observed successful GET request on /api/v1/tenants/data crossed tenant boundary (tenant_id); highly relevant in multi-tenant context.',
        matched_rules: ['CTX_SPEC_CROSS_TENANT_LEAK'],
        missing_context: [],
        conflicts: [],
        completeness: { score: 0.9, ratio: '9/10' },
        priority_signal: 'ELEVATED',
        timestamp: new Date().toISOString(),
        endpoint: '/api/v1/tenants/data',
        method: 'GET',
        parameter: 'tenant_id'
      },
      {
        interpretation_id: 'interp_05',
        detection_id: 'det_vol_05',
        target_id: targetId,
        classification: 'NEEDS_MORE_OBSERVATION',
        interpretation_label: 'UNSTABLE_BEHAVIORAL_DIFFERENTIAL',
        rationale: 'Behavior differential at /search displayed instability (1/3); requires further observation before confidence.',
        matched_rules: ['CTX_PROTO_VOLATILE_BEHAVIOR'],
        missing_context: ['behavior'],
        conflicts: [],
        completeness: { score: 0.5, ratio: '5/10' },
        priority_signal: 'DEFERRED',
        timestamp: new Date().toISOString(),
        endpoint: '/search',
        method: 'GET',
        parameter: 'q'
      }
    ]);
  }, [targetId]);

  // Execute interactive evaluation
  const handleRunEvaluation = async (e) => {
    e.preventDefault();
    setEvalLoading(true);
    setEvalResult(null);
    try {
      const payload = {
        target_id: targetId,
        endpoint_url: evalForm.endpoint_url,
        http_method: evalForm.http_method,
        parameter: evalForm.parameter,
        parameter_location: evalForm.parameter_location,
        response_status: parseInt(evalForm.response_status, 10),
        environment: {
          auth_info: { auth_state: evalForm.auth_state },
          role_info: { is_cross_tenant: evalForm.is_cross_tenant },
          diff_data: {
            has_change: evalForm.has_behavior_diff,
            change_type: evalForm.change_type,
            repeatability: '3/3'
          }
        },
        metadata: {
          has_behavior_diff: evalForm.has_behavior_diff
        }
      };

      const res = await fetch(`${API_BASE}/evaluate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });

      if (!res.ok) throw new Error(`HTTP error ${res.status}`);
      const data = await res.json();
      setEvalResult(data);

      // Append to local interpretations table
      if (data.interpretation) {
        const newInterp = {
          ...data.interpretation,
          endpoint: evalForm.endpoint_url,
          method: evalForm.http_method,
          parameter: evalForm.parameter
        };
        setInterpretations(prev => [newInterp, ...prev]);
        setSelectedInterp(newInterp);
      }
    } catch (err) {
      console.error('Evaluation failed:', err);
      alert('Evaluation failed: ' + err.message);
    } finally {
      setEvalLoading(false);
    }
  };

  // Metrics
  const relevantCount = interpretations.filter(i => i.classification === 'CONTEXTUALLY_RELEVANT').length;
  const irrelevantCount = interpretations.filter(i => i.classification === 'CONTEXTUALLY_IRRELEVANT').length;
  const ambiguousCount = interpretations.filter(i => i.classification === 'CONTEXTUALLY_AMBIGUOUS' || i.classification === 'NEEDS_MORE_OBSERVATION').length;
  const conflictCount = interpretations.filter(i => i.classification === 'CONTEXT_CONFLICT' || i.classification === 'INSUFFICIENT_CONTEXT').length;

  const filtered = interpretations.filter(i => {
    if (classificationFilter && i.classification !== classificationFilter) return false;
    if (searchTerm) {
      const term = searchTerm.toLowerCase();
      const matchEp = (i.endpoint || '').toLowerCase().includes(term);
      const matchParam = (i.parameter || '').toLowerCase().includes(term);
      const matchLabel = (i.interpretation_label || '').toLowerCase().includes(term);
      const matchRationale = (i.rationale || '').toLowerCase().includes(term);
      return matchEp || matchParam || matchLabel || matchRationale;
    }
    return true;
  });

  const getBadgeStyle = (classification) => {
    switch (classification) {
      case 'CONTEXTUALLY_RELEVANT':
        return 'bg-red-950/60 text-red-400 border border-red-800';
      case 'CONTEXTUALLY_IRRELEVANT':
        return 'bg-emerald-950/60 text-emerald-400 border border-emerald-800';
      case 'CONTEXTUALLY_AMBIGUOUS':
      case 'NEEDS_MORE_OBSERVATION':
        return 'bg-amber-950/60 text-amber-400 border border-amber-800';
      case 'INSUFFICIENT_CONTEXT':
      case 'CONTEXT_CONFLICT':
        return 'bg-purple-950/60 text-purple-400 border border-purple-800';
      default:
        return 'bg-slate-800 text-slate-300 border border-slate-700';
    }
  };

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 p-6 overflow-y-auto">
      {/* Header */}
      <div className="flex items-center justify-between pb-6 border-b border-slate-800">
        <div className="flex items-center space-x-3">
          <div className="p-2.5 bg-cyan-950/80 border border-cyan-800 rounded-lg text-cyan-400">
            <Layers className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-xl font-bold tracking-tight text-white flex items-center space-x-2">
              <span>Context-Aware Detection Engine</span>
              <span className="text-xs px-2 py-0.5 bg-cyan-950 text-cyan-400 border border-cyan-800 rounded">
                Generation 5 • Layer 7
              </span>
            </h1>
            <p className="text-xs text-slate-400 mt-0.5">
              Multi-dimensional operational interpretation: What does this detection mean in context?
            </p>
          </div>
        </div>

        <div className="flex items-center space-x-2">
          <button
            onClick={() => setActiveTab('evaluator')}
            className={`px-3 py-1.5 rounded-md text-xs font-medium flex items-center space-x-1.5 transition ${
              activeTab === 'evaluator'
                ? 'bg-cyan-600 text-white'
                : 'bg-slate-900 text-slate-300 border border-slate-800 hover:bg-slate-800'
            }`}
          >
            <Play className="w-3.5 h-3.5" />
            <span>Interactive Evaluator</span>
          </button>
        </div>
      </div>

      {/* Metrics Row */}
      <div className="grid grid-cols-4 gap-4 my-6">
        <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-4 flex items-center justify-between">
          <div>
            <span className="text-xs text-slate-400 uppercase tracking-wider font-semibold">Contextually Relevant</span>
            <div className="text-2xl font-bold text-red-400 mt-1">{relevantCount}</div>
            <span className="text-[11px] text-slate-500">Actionable operational anomalies</span>
          </div>
          <ShieldAlert className="w-8 h-8 text-red-500/30" />
        </div>

        <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-4 flex items-center justify-between">
          <div>
            <span className="text-xs text-slate-400 uppercase tracking-wider font-semibold">Contextually Irrelevant</span>
            <div className="text-2xl font-bold text-emerald-400 mt-1">{irrelevantCount}</div>
            <span className="text-[11px] text-slate-500">Benign static & auth defenses</span>
          </div>
          <ShieldCheck className="w-8 h-8 text-emerald-500/30" />
        </div>

        <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-4 flex items-center justify-between">
          <div>
            <span className="text-xs text-slate-400 uppercase tracking-wider font-semibold">Ambiguous / Observation</span>
            <div className="text-2xl font-bold text-amber-400 mt-1">{ambiguousCount}</div>
            <span className="text-[11px] text-slate-500">Volatile or multi-modal patterns</span>
          </div>
          <AlertTriangle className="w-8 h-8 text-amber-500/30" />
        </div>

        <div className="bg-slate-900/80 border border-slate-800 rounded-lg p-4 flex items-center justify-between">
          <div>
            <span className="text-xs text-slate-400 uppercase tracking-wider font-semibold">Conflicts & Incomplete</span>
            <div className="text-2xl font-bold text-purple-400 mt-1">{conflictCount}</div>
            <span className="text-[11px] text-slate-500">Contradictory claims / missing info</span>
          </div>
          <HelpCircle className="w-8 h-8 text-purple-500/30" />
        </div>
      </div>

      {/* Tabs */}
      <div className="flex items-center space-x-4 border-b border-slate-800 pb-3 mb-4">
        <button
          onClick={() => setActiveTab('interpretations')}
          className={`pb-2 px-1 text-sm font-medium border-b-2 transition ${
            activeTab === 'interpretations'
              ? 'border-cyan-500 text-cyan-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          Interpretations ({interpretations.length})
        </button>
        <button
          onClick={() => setActiveTab('rules')}
          className={`pb-2 px-1 text-sm font-medium border-b-2 transition ${
            activeTab === 'rules'
              ? 'border-cyan-500 text-cyan-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          Rules Catalog ({rules.length})
        </button>
        <button
          onClick={() => setActiveTab('evaluator')}
          className={`pb-2 px-1 text-sm font-medium border-b-2 transition ${
            activeTab === 'evaluator'
              ? 'border-cyan-500 text-cyan-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          Interactive Evaluator
        </button>
      </div>

      {/* Tab 1: Interpretations Explorer */}
      {activeTab === 'interpretations' && (
        <div className="grid grid-cols-12 gap-6 flex-1">
          {/* List View */}
          <div className="col-span-7 flex flex-col space-y-4">
            {/* Search and Filters */}
            <div className="flex items-center space-x-3">
              <div className="relative flex-1">
                <Search className="w-4 h-4 text-slate-500 absolute left-3 top-2.5" />
                <input
                  type="text"
                  placeholder="Search endpoint, parameter, label, or rationale..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="w-full pl-9 pr-3 py-1.5 bg-slate-900 border border-slate-800 rounded-md text-xs text-slate-200 focus:outline-none focus:border-cyan-600"
                />
              </div>
              <select
                value={classificationFilter}
                onChange={(e) => setClassificationFilter(e.target.value)}
                className="bg-slate-900 border border-slate-800 rounded-md px-3 py-1.5 text-xs text-slate-300 focus:outline-none focus:border-cyan-600"
              >
                <option value="">All Classifications</option>
                <option value="CONTEXTUALLY_RELEVANT">Relevant</option>
                <option value="CONTEXTUALLY_IRRELEVANT">Irrelevant</option>
                <option value="CONTEXTUALLY_AMBIGUOUS">Ambiguous</option>
                <option value="NEEDS_MORE_OBSERVATION">Needs Observation</option>
                <option value="CONTEXT_CONFLICT">Conflict</option>
                <option value="INSUFFICIENT_CONTEXT">Insufficient</option>
              </select>
            </div>

            {/* List */}
            <div className="flex flex-col space-y-2.5 overflow-y-auto max-h-[550px]">
              {filtered.map((item) => (
                <div
                  key={item.interpretation_id}
                  onClick={() => setSelectedInterp(item)}
                  className={`p-3.5 rounded-lg border cursor-pointer transition ${
                    selectedInterp?.interpretation_id === item.interpretation_id
                      ? 'bg-slate-850 border-cyan-500/80 shadow-md'
                      : 'bg-slate-900/60 border-slate-800 hover:border-slate-700'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-2">
                      <span className={`text-[10px] font-bold px-2 py-0.5 rounded ${getBadgeStyle(item.classification)}`}>
                        {item.classification}
                      </span>
                      <span className="text-xs font-semibold text-slate-200">
                        {item.interpretation_label}
                      </span>
                    </div>
                    <span className="text-[10px] font-mono text-slate-500">
                      Completeness: {item.completeness?.ratio || '8/10'}
                    </span>
                  </div>

                  <div className="mt-2 text-xs text-slate-300 flex items-center space-x-2">
                    <span className="font-mono text-cyan-400 font-semibold">{item.method || 'GET'}</span>
                    <span className="font-mono text-slate-200 truncate max-w-sm">{item.endpoint}</span>
                    {item.parameter && (
                      <span className="text-[11px] px-1.5 py-0.2 bg-slate-800 text-amber-300 rounded font-mono">
                        {item.parameter}
                      </span>
                    )}
                  </div>

                  <p className="mt-2 text-xs text-slate-400 line-clamp-2">
                    {item.rationale}
                  </p>
                </div>
              ))}
            </div>
          </div>

          {/* Details Drawer */}
          <div className="col-span-5 bg-slate-900/80 border border-slate-800 rounded-lg p-5 flex flex-col space-y-4">
            {selectedInterp ? (
              <>
                <div className="border-b border-slate-800 pb-3">
                  <span className="text-[10px] uppercase font-bold text-slate-500">Interpretation Details</span>
                  <h3 className="text-base font-bold text-white mt-1">
                    {selectedInterp.interpretation_label}
                  </h3>
                  <div className="flex items-center space-x-2 mt-2">
                    <span className={`text-[11px] font-semibold px-2 py-0.5 rounded ${getBadgeStyle(selectedInterp.classification)}`}>
                      {selectedInterp.classification}
                    </span>
                    <span className="text-xs text-slate-400 font-mono">
                      Priority: {selectedInterp.priority_signal}
                    </span>
                  </div>
                </div>

                {/* Rationale */}
                <div>
                  <h4 className="text-xs font-semibold text-slate-300 mb-1 flex items-center space-x-1.5">
                    <Info className="w-3.5 h-3.5 text-cyan-400" />
                    <span>Contextual Rationale</span>
                  </h4>
                  <div className="p-3 bg-slate-950/60 border border-slate-800 rounded text-xs text-slate-300 leading-relaxed font-sans">
                    {selectedInterp.rationale}
                  </div>
                </div>

                {/* Matched Rules */}
                <div>
                  <h4 className="text-xs font-semibold text-slate-300 mb-1 flex items-center space-x-1.5">
                    <CheckCircle className="w-3.5 h-3.5 text-emerald-400" />
                    <span>Matched Rules</span>
                  </h4>
                  <div className="flex flex-wrap gap-1.5">
                    {(selectedInterp.matched_rules || []).map((r) => (
                      <span key={r} className="text-[11px] font-mono px-2 py-0.5 bg-slate-800 text-emerald-300 rounded border border-slate-700">
                        {r}
                      </span>
                    ))}
                  </div>
                </div>

                {/* Dimensional Completeness Grid */}
                <div>
                  <h4 className="text-xs font-semibold text-slate-300 mb-2 flex items-center space-x-1.5">
                    <Sliders className="w-3.5 h-3.5 text-amber-400" />
                    <span>Dimensional Telemetry</span>
                  </h4>
                  <div className="grid grid-cols-2 gap-2 text-xs">
                    <div className="p-2 bg-slate-950/40 border border-slate-800 rounded">
                      <span className="text-slate-500 block text-[10px]">Endpoint</span>
                      <span className="font-mono text-slate-200 font-medium">AVAILABLE</span>
                    </div>
                    <div className="p-2 bg-slate-950/40 border border-slate-800 rounded">
                      <span className="text-slate-500 block text-[10px]">Authentication</span>
                      <span className="font-mono text-slate-200 font-medium">AVAILABLE</span>
                    </div>
                    <div className="p-2 bg-slate-950/40 border border-slate-800 rounded">
                      <span className="text-slate-500 block text-[10px]">Role Context</span>
                      <span className="font-mono text-slate-200 font-medium">AVAILABLE</span>
                    </div>
                    <div className="p-2 bg-slate-950/40 border border-slate-800 rounded">
                      <span className="text-slate-500 block text-[10px]">Behavior Diff</span>
                      <span className="font-mono text-slate-200 font-medium">AVAILABLE</span>
                    </div>
                  </div>
                </div>

                {/* Requested Observations or Conflicts */}
                {selectedInterp.requested_observations?.length > 0 && (
                  <div>
                    <h4 className="text-xs font-semibold text-amber-400 mb-1 flex items-center space-x-1.5">
                      <AlertTriangle className="w-3.5 h-3.5" />
                      <span>Requested Observations</span>
                    </h4>
                    <ul className="text-xs text-slate-300 list-disc list-inside space-y-0.5">
                      {selectedInterp.requested_observations.map((obs, idx) => (
                        <li key={idx} className="font-mono text-[11px]">{obs}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </>
            ) : (
              <div className="flex flex-col items-center justify-center h-full text-slate-500 py-12">
                <Layers className="w-12 h-12 stroke-1 mb-2" />
                <p className="text-xs">Select an interpretation to inspect contextual details</p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab 2: Rules Catalog */}
      {activeTab === 'rules' && (
        <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-5">
          <div className="mb-4">
            <h3 className="text-sm font-bold text-white">Declarative Context Rules Engine</h3>
            <p className="text-xs text-slate-400 mt-0.5">
              Strict priority ordering: SPECIFIC (Priority 10) &gt; COMPONENT (Priority 20) &gt; PROTOCOL (Priority 30) &gt; GENERIC (Priority 40+)
            </p>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-950/80 text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="p-2.5 font-semibold">Priority</th>
                  <th className="p-2.5 font-semibold">Scope</th>
                  <th className="p-2.5 font-semibold">Rule ID</th>
                  <th className="p-2.5 font-semibold">Classification</th>
                  <th className="p-2.5 font-semibold">Description</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-850">
                {rules.map((rule) => (
                  <tr key={rule.rule_id} className="hover:bg-slate-900/80 transition">
                    <td className="p-2.5 font-mono font-bold text-amber-400">{rule.priority}</td>
                    <td className="p-2.5 font-mono text-cyan-400">{rule.scope}</td>
                    <td className="p-2.5 font-mono text-slate-200 font-semibold">{rule.rule_id}</td>
                    <td className="p-2.5">
                      <span className={`text-[10px] font-semibold px-2 py-0.5 rounded ${getBadgeStyle(rule.classification)}`}>
                        {rule.classification}
                      </span>
                    </td>
                    <td className="p-2.5 text-slate-400">{rule.description}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab 3: Interactive Evaluator */}
      {activeTab === 'evaluator' && (
        <div className="grid grid-cols-12 gap-6">
          <form onSubmit={handleRunEvaluation} className="col-span-6 bg-slate-900/60 border border-slate-800 rounded-lg p-5 space-y-4">
            <div>
              <h3 className="text-sm font-bold text-white flex items-center space-x-2">
                <Play className="w-4 h-4 text-cyan-400" />
                <span>Simulate Context Evaluation</span>
              </h3>
              <p className="text-xs text-slate-400 mt-0.5">
                Feed candidate observations into Phase 147 engine and observe deterministic contextual interpretation.
              </p>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-xs text-slate-400 block mb-1">HTTP Method</label>
                <select
                  value={evalForm.http_method}
                  onChange={(e) => setEvalForm({ ...evalForm, http_method: e.target.value })}
                  className="w-full bg-slate-950 border border-slate-800 rounded px-2.5 py-1.5 text-xs text-slate-200"
                >
                  <option value="GET">GET</option>
                  <option value="POST">POST</option>
                  <option value="PUT">PUT</option>
                  <option value="DELETE">DELETE</option>
                </select>
              </div>
              <div>
                <label className="text-xs text-slate-400 block mb-1">Response Status Code</label>
                <input
                  type="number"
                  value={evalForm.response_status}
                  onChange={(e) => setEvalForm({ ...evalForm, response_status: e.target.value })}
                  className="w-full bg-slate-950 border border-slate-800 rounded px-2.5 py-1.5 text-xs text-slate-200 font-mono"
                />
              </div>
            </div>

            <div>
              <label className="text-xs text-slate-400 block mb-1">Endpoint URL</label>
              <input
                type="text"
                value={evalForm.endpoint_url}
                onChange={(e) => setEvalForm({ ...evalForm, endpoint_url: e.target.value })}
                className="w-full bg-slate-950 border border-slate-800 rounded px-2.5 py-1.5 text-xs text-slate-200 font-mono"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-xs text-slate-400 block mb-1">Parameter Name</label>
                <input
                  type="text"
                  value={evalForm.parameter}
                  onChange={(e) => setEvalForm({ ...evalForm, parameter: e.target.value })}
                  className="w-full bg-slate-950 border border-slate-800 rounded px-2.5 py-1.5 text-xs text-slate-200 font-mono"
                />
              </div>
              <div>
                <label className="text-xs text-slate-400 block mb-1">Parameter Location</label>
                <select
                  value={evalForm.parameter_location}
                  onChange={(e) => setEvalForm({ ...evalForm, parameter_location: e.target.value })}
                  className="w-full bg-slate-950 border border-slate-800 rounded px-2.5 py-1.5 text-xs text-slate-200"
                >
                  <option value="QUERY">QUERY</option>
                  <option value="BODY">BODY</option>
                  <option value="HEADER">HEADER</option>
                  <option value="PATH">PATH</option>
                </select>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-xs text-slate-400 block mb-1">Authentication State</label>
                <select
                  value={evalForm.auth_state}
                  onChange={(e) => setEvalForm({ ...evalForm, auth_state: e.target.value })}
                  className="w-full bg-slate-950 border border-slate-800 rounded px-2.5 py-1.5 text-xs text-slate-200"
                >
                  <option value="AUTHENTICATED">AUTHENTICATED</option>
                  <option value="UNAUTHENTICATED">UNAUTHENTICATED</option>
                  <option value="AUTHENTICATION_TRANSITION">AUTHENTICATION_TRANSITION</option>
                  <option value="UNKNOWN">UNKNOWN</option>
                </select>
              </div>
              <div>
                <label className="text-xs text-slate-400 block mb-1">Behavior Change Type</label>
                <select
                  value={evalForm.change_type}
                  onChange={(e) => setEvalForm({ ...evalForm, change_type: e.target.value })}
                  className="w-full bg-slate-950 border border-slate-800 rounded px-2.5 py-1.5 text-xs text-slate-200"
                >
                  <option value="NO_MEANINGFUL_CHANGE">NO_MEANINGFUL_CHANGE</option>
                  <option value="ERROR_BEHAVIOR_CHANGE">ERROR_BEHAVIOR_CHANGE</option>
                  <option value="STRUCTURAL_CHANGE">STRUCTURAL_CHANGE</option>
                  <option value="STATUS_CHANGE">STATUS_CHANGE</option>
                </select>
              </div>
            </div>

            <div className="flex items-center space-x-4 pt-2">
              <label className="flex items-center space-x-2 text-xs text-slate-300 cursor-pointer">
                <input
                  type="checkbox"
                  checked={evalForm.is_cross_tenant}
                  onChange={(e) => setEvalForm({ ...evalForm, is_cross_tenant: e.target.checked })}
                  className="rounded border-slate-700 bg-slate-950 text-cyan-600 focus:ring-0"
                />
                <span>Cross-Tenant Boundary Crossing</span>
              </label>
              <label className="flex items-center space-x-2 text-xs text-slate-300 cursor-pointer">
                <input
                  type="checkbox"
                  checked={evalForm.has_behavior_diff}
                  onChange={(e) => setEvalForm({ ...evalForm, has_behavior_diff: e.target.checked })}
                  className="rounded border-slate-700 bg-slate-950 text-cyan-600 focus:ring-0"
                />
                <span>Behavioral Differential Present</span>
              </label>
            </div>

            <div className="pt-3 border-t border-slate-800 flex justify-end">
              <button
                type="submit"
                disabled={evalLoading}
                className="px-4 py-2 bg-cyan-600 hover:bg-cyan-500 text-white rounded text-xs font-semibold flex items-center space-x-1.5 transition disabled:opacity-50"
              >
                {evalLoading ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
                <span>Evaluate Detection Context</span>
              </button>
            </div>
          </form>

          {/* Results Panel */}
          <div className="col-span-6 bg-slate-900/60 border border-slate-800 rounded-lg p-5">
            <h3 className="text-sm font-bold text-white mb-2">Live Evaluation Outcome</h3>
            {evalResult ? (
              <div className="space-y-4">
                <div className="p-3 bg-slate-950/70 border border-slate-800 rounded">
                  <div className="flex items-center justify-between">
                    <span className={`text-xs font-bold px-2.5 py-1 rounded ${getBadgeStyle(evalResult.interpretation.classification)}`}>
                      {evalResult.interpretation.classification}
                    </span>
                    <span className="text-xs font-mono text-cyan-400">
                      Priority: {evalResult.interpretation.priority_signal}
                    </span>
                  </div>
                  <h4 className="text-sm font-bold text-slate-100 mt-2">
                    {evalResult.interpretation.interpretation_label}
                  </h4>
                  <p className="text-xs text-slate-300 mt-1 leading-relaxed">
                    {evalResult.interpretation.rationale}
                  </p>
                </div>

                <div>
                  <span className="text-[10px] text-slate-500 uppercase font-bold block mb-1">Completeness Score</span>
                  <div className="w-full bg-slate-950 rounded-full h-2 overflow-hidden border border-slate-800">
                    <div
                      className="bg-cyan-500 h-full rounded-full transition-all duration-500"
                      style={{ width: `${(evalResult.interpretation.completeness?.score || 0.8) * 100}%` }}
                    />
                  </div>
                  <span className="text-[10px] text-slate-400 font-mono mt-1 block">
                    Ratio: {evalResult.interpretation.completeness?.ratio || '8/10'}
                  </span>
                </div>

                <div>
                  <span className="text-[10px] text-slate-500 uppercase font-bold block mb-1">Downstream Confidence Modifier</span>
                  <div className="p-2.5 bg-slate-950/40 border border-slate-800 rounded font-mono text-xs text-slate-200">
                    Multiplier: <span className="text-cyan-400 font-bold">{evalResult.confidence_input.context_weight_modifier}x</span> (Suppressed: {evalResult.confidence_input.is_suppressed ? 'Yes' : 'No'})
                  </div>
                </div>
              </div>
            ) : (
              <div className="flex flex-col items-center justify-center h-64 text-slate-500">
                <Sliders className="w-10 h-10 stroke-1 mb-2" />
                <p className="text-xs">Adjust parameters and click Evaluate to execute live context analysis</p>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
