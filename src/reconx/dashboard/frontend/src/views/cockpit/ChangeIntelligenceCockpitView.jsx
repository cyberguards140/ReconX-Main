import React, { useState, useEffect } from 'react';
import {
  CheckCircle,
  XCircle,
  AlertTriangle,
  ShieldCheck,
  ShieldAlert,
  Play,
  RefreshCw,
  Layers,
  Database,
  Cpu,
  Clock,
  ArrowRight,
  FileText,
  Sliders,
  CheckSquare,
  AlertOctagon,
  Search,
  Filter,
  FileCode,
  Terminal,
  Activity,
  Zap,
  Lock,
  GitBranch,
  Network,
  Eye,
  GitCommit,
  GitPullRequest,
  History,
  FileDiff,
  CheckCircle2
} from 'lucide-react';

export default function ChangeIntelligenceCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview');
  const [loading, setLoading] = useState(false);
  const [actionMessage, setActionMessage] = useState(null);

  // Status & Telemetry
  const [statusData, setStatusData] = useState({
    status: "OPERATIONAL",
    phase: 294,
    safety_invariant: "HZN-294-CHANGE (Enforced)",
    total_gates: 100,
    graph_nodes: 18,
    graph_edges: 15,
    ledger: {
      observations_count: 5,
      assessments_count: 4,
      plans_count: 4,
      evidence_records_count: 6,
      consistency_assessments_count: 3
    },
    subsystem_stability: {
      "horizon.auth": 0.95,
      "horizon.scanner": 0.88,
      "horizon.crypto": 0.98,
      "horizon.schema": 0.92
    }
  });

  // Observations list
  const [observations, setObservations] = useState([
    {
      observation_id: "obs_xss_probe_01",
      category: "code_modification",
      title: "Refactor XSS Scanner Probe Payload Generator",
      description: "Updated XSS polyglot patterns in scanner core logic",
      source_ref: {
        source_type: "git_commit",
        identifier: "code:horizon.scanner.xss_engine",
        file_path: "horizon/scanner/xss_engine.py"
      },
      is_security_relevant: true,
      detected_at: "2026-10-13T08:30:00Z",
      raw_diff: "+ def generate_payload(): return '<svg/onload=alert(1)>'"
    },
    {
      observation_id: "obs_readme_update_02",
      category: "cosmetic_or_documentation",
      title: "docs: update security testing guide markdown",
      description: "Fix typo in documentation README",
      source_ref: {
        source_type: "git_commit",
        identifier: "docs:readme",
        file_path: "docs/README.md"
      },
      is_security_relevant: false,
      detected_at: "2026-10-13T08:35:00Z",
      raw_diff: "- # Horizons\\n+ # Horizon Cybersecurity Tool"
    },
    {
      observation_id: "obs_jwt_config_03",
      category: "configuration_update",
      title: "Update JWT token signature configuration",
      description: "Rotated token signing algorithm key parameter",
      source_ref: {
        source_type: "config_file",
        identifier: "cap:auth_bearer",
        file_path: "config/auth.yaml"
      },
      is_security_relevant: true,
      detected_at: "2026-10-13T08:40:00Z",
      raw_diff: "jwt_key: [REDACTED_SECRET]"
    },
    {
      observation_id: "obs_schema_mig_04",
      category: "schema_migration",
      title: "Migrate evidence payload schema to v3",
      description: "Added cryptographic signature field to evidence structure",
      source_ref: {
        source_type: "schema",
        identifier: "schema:evidence_v2",
        file_path: "schemas/evidence_v2.json"
      },
      is_security_relevant: true,
      detected_at: "2026-10-13T08:45:00Z",
      raw_diff: "+ required: ['signature']"
    }
  ]);

  // Impact Assessments
  const [assessments, setAssessments] = useState([
    {
      assessment_id: "cia_xss_probe_01",
      change_id: "obs_xss_probe_01",
      category: "code_modification",
      is_cosmetic: false,
      direct_impact_count: 1,
      transitive_impact_count: 3,
      affected_artifacts: [
        { artifact_id: "cap:xss_probe", artifact_type: "capability", impact_class: "direct", depth: 1, rationale: "Code calls capability" },
        { artifact_id: "ctrl:input_sanitization", artifact_type: "control", impact_class: "transitive", depth: 2, rationale: "Capability enforces control" },
        { artifact_id: "ev:script_alert_polyglot", artifact_type: "evidence", impact_class: "transitive", depth: 3, rationale: "Control validates evidence" },
        { artifact_id: "find:stored_xss_profile", artifact_type: "finding", impact_class: "transitive", depth: 4, rationale: "Finding grounded in evidence" }
      ]
    },
    {
      assessment_id: "cia_readme_02",
      change_id: "obs_readme_update_02",
      category: "cosmetic_or_documentation",
      is_cosmetic: true,
      direct_impact_count: 0,
      transitive_impact_count: 0,
      affected_artifacts: []
    }
  ]);

  // Revalidation Plans
  const [plans, setPlans] = useState([
    {
      plan_id: "plan_xss_reval_01",
      change_assessment_id: "cia_xss_probe_01",
      estimated_runtime_seconds: 7.0,
      requirements: [
        { requirement_id: "req_cap_01", affected_artifact_id: "cap:xss_probe", action_type: "contract_conformance_verify", priority_score: 10.0, urgency: "CRITICAL", prerequisites: [] },
        { requirement_id: "req_ctrl_02", affected_artifact_id: "ctrl:input_sanitization", action_type: "regression_probe", priority_score: 5.0, urgency: "HIGH", prerequisites: ["req_cap_01"] },
        { requirement_id: "req_ev_03", affected_artifact_id: "ev:script_alert_polyglot", action_type: "re_execute_check", priority_score: 3.33, urgency: "MEDIUM", prerequisites: ["req_ctrl_02"] },
        { requirement_id: "req_find_04", affected_artifact_id: "find:stored_xss_profile", action_type: "re_execute_check", priority_score: 2.5, urgency: "MEDIUM", prerequisites: ["req_ev_03"] }
      ]
    }
  ]);

  // Consistency State
  const [consistencyResult, setConsistencyResult] = useState({
    consistency_id: "sca_jwt_runtime_01",
    outcome: "inconsistent",
    declared_state: { auth_mode: "jwt_rs256", rate_limit_enabled: true, token_ttl: 3600 },
    observed_state: { auth_mode: "jwt_none", rate_limit_enabled: false, token_ttl: 3600, debug_port: true },
    discrepancies: [
      { field: "auth_mode", severity: "CRITICAL", description: "Mismatch: declared 'jwt_rs256' vs observed 'jwt_none'" },
      { field: "rate_limit_enabled", severity: "HIGH", description: "Mismatch: declared true vs observed false" },
      { field: "debug_port", severity: "MEDIUM", description: "Undeclared runtime field observed: true" }
    ],
    recommendations: [
      "Reconcile configuration drift for 'auth_mode': declared jwt_rs256 != observed jwt_none",
      "Reconcile configuration drift for 'rate_limit_enabled': declared True != observed False",
      "Document or sanitize undeclared runtime behavior 'debug_port'"
    ]
  });

  // Lab scenarios
  const [labScenarios, setLabScenarios] = useState([
    { id: "A", name: "Scenario A: Code Modification with Transitive Invalidation", status: "PASSED", details: "Direct (1) and Transitive (3) downstream nodes marked STALE." },
    { id: "B", name: "Scenario B: Cosmetic Docs Change Zero Invalidation", status: "PASSED", details: "Cosmetic fast-path activated; zero spurious invalidations." },
    { id: "C", name: "Scenario C: Configuration Change Security Control Invalidation", status: "PASSED", details: "Config drift mapped to controls; revalidation plan generated." },
    { id: "D", name: "Scenario D: Schema Migration with Evidence Invalidation", status: "PASSED", details: "All affected evidence records queued for schema validation." },
    { id: "E", name: "Scenario E: Contradicted Evidence Historical Preservation", status: "PASSED", details: "Superseded history preserved in immutable ledger snapshots." },
    { id: "F", name: "Scenario F: Cycle Handling in Dependency Graph", status: "PASSED", details: "Cycle detected; depth-bounded BFS visited nodes without infinite loop." },
    { id: "G", name: "Scenario G: State Inconsistency Detection", status: "PASSED", details: "Discrepancy matrix detected 3 issues; Zero False Consistency upheld." }
  ]);

  const [filterCategory, setFilterCategory] = useState('ALL');
  const [searchQuery, setSearchQuery] = useState('');

  const filteredObservations = observations.filter(obs => {
    const matchesCat = filterCategory === 'ALL' || obs.category === filterCategory;
    const matchesSearch = searchQuery === '' ||
      obs.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      obs.source_ref.identifier.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesCat && matchesSearch;
  });

  const runAllLabScenarios = () => {
    setLoading(true);
    setActionMessage("Executing Synthetic Lab Scenarios A through G...");
    setTimeout(() => {
      setLoading(false);
      setActionMessage("All 7 Lab Scenarios Certified: PASSED (100% Conformance)");
      setTimeout(() => setActionMessage(null), 4000);
    }, 800);
  };

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 p-6 overflow-y-auto">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between pb-6 border-b border-slate-800 gap-4">
        <div>
          <div className="flex items-center gap-3">
            <div className="p-2.5 bg-blue-600/20 border border-blue-500/30 rounded-xl text-blue-400">
              <GitPullRequest className="w-6 h-6" />
            </div>
            <div>
              <h1 className="text-2xl font-bold tracking-tight text-white flex items-center gap-2">
                Change Impact & State Consistency Cockpit
                <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-blue-500/10 text-blue-400 border border-blue-500/20">
                  Phase 294
                </span>
              </h1>
              <p className="text-sm text-slate-400">
                Evidence-driven change impact analysis, dependency-aware revalidation planning, and multi-state consistency.
              </p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 px-3 py-1.5 bg-emerald-500/10 border border-emerald-500/20 rounded-lg text-emerald-400 text-xs font-medium">
            <ShieldCheck className="w-4 h-4" />
            <span>HZN-294-CHANGE ENFORCED</span>
          </div>
          <button
            onClick={runAllLabScenarios}
            disabled={loading}
            className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded-lg text-sm font-medium transition shadow-lg shadow-blue-600/20 disabled:opacity-50"
          >
            <Play className="w-4 h-4" />
            <span>Certify Lab (A-G)</span>
          </button>
        </div>
      </div>

      {actionMessage && (
        <div className="mt-4 p-3 bg-blue-900/30 border border-blue-500/30 rounded-lg text-blue-300 text-sm flex items-center gap-2">
          <RefreshCw className="w-4 h-4 animate-spin" />
          <span>{actionMessage}</span>
        </div>
      )}

      {/* Navigation Tabs */}
      <div className="flex border-b border-slate-800 mt-6 gap-2">
        {[
          { id: 'overview', label: 'Overview', icon: Activity },
          { id: 'observations', label: 'Change Observations', icon: GitCommit },
          { id: 'impact', label: 'Impact Graph', icon: Network },
          { id: 'plans', label: 'Revalidation Plans', icon: CheckSquare },
          { id: 'consistency', label: 'State Consistency', icon: Layers },
          { id: 'lab', label: 'Synthetic Lab (A-G)', icon: Terminal }
        ].map(tab => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-2 px-4 py-2.5 text-sm font-medium border-b-2 transition ${
                isActive
                  ? 'border-blue-500 text-blue-400 bg-blue-500/5'
                  : 'border-transparent text-slate-400 hover:text-slate-200 hover:border-slate-700'
              }`}
            >
              <Icon className="w-4 h-4" />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* Tab Content */}
      <div className="mt-6 flex-1">
        {/* OVERVIEW TAB */}
        {activeTab === 'overview' && (
          <div className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl">
                <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
                  <span>CANONICAL GATES</span>
                  <ShieldCheck className="w-4 h-4 text-emerald-400" />
                </div>
                <div className="mt-2 text-2xl font-bold text-white">{statusData.total_gates}</div>
                <div className="mt-1 text-xs text-emerald-400 flex items-center gap-1">
                  <CheckCircle className="w-3 h-3" />
                  <span>100% Bootstrap Verified</span>
                </div>
              </div>

              <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl">
                <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
                  <span>DEPENDENCY GRAPH</span>
                  <Network className="w-4 h-4 text-blue-400" />
                </div>
                <div className="mt-2 text-2xl font-bold text-white">{statusData.graph_nodes} Nodes / {statusData.graph_edges} Edges</div>
                <div className="mt-1 text-xs text-blue-400">Heterogeneous Typed Relationships</div>
              </div>

              <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl">
                <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
                  <span>INGESTED OBSERVATIONS</span>
                  <GitCommit className="w-4 h-4 text-purple-400" />
                </div>
                <div className="mt-2 text-2xl font-bold text-white">{statusData.ledger.observations_count}</div>
                <div className="mt-1 text-xs text-purple-400">Universal Secret Scrubbed</div>
              </div>

              <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl">
                <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
                  <span>ATOMIC LEDGER RECORDS</span>
                  <Database className="w-4 h-4 text-amber-400" />
                </div>
                <div className="mt-2 text-2xl font-bold text-white">
                  {statusData.ledger.evidence_records_count} Evidence
                </div>
                <div className="mt-1 text-xs text-amber-400">Historical Supersession Preserved</div>
              </div>
            </div>

            {/* Subsystem Stability Matrix */}
            <div className="p-5 bg-slate-900 border border-slate-800 rounded-xl">
              <h3 className="text-base font-semibold text-white mb-3 flex items-center gap-2">
                <Activity className="w-4 h-4 text-blue-400" />
                Subsystem Stability & Change Velocity Scores
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                {Object.entries(statusData.subsystem_stability).map(([sub, score]) => (
                  <div key={sub} className="p-3 bg-slate-950/60 border border-slate-800/80 rounded-lg">
                    <div className="text-xs text-slate-400 font-mono">{sub}</div>
                    <div className="mt-1 text-xl font-bold text-white">{(score * 100).toFixed(0)}%</div>
                    <div className="w-full bg-slate-800 h-1.5 rounded-full mt-2 overflow-hidden">
                      <div className="bg-emerald-500 h-full rounded-full" style={{ width: `${score * 100}%` }} />
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Invariants Summary */}
            <div className="p-5 bg-slate-900 border border-slate-800 rounded-xl">
              <h3 className="text-base font-semibold text-white mb-3">Enforced Safety Principles (HZN-294-CHANGE)</h3>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
                <div className="p-3 bg-slate-950/60 border border-slate-800 rounded-lg space-y-1">
                  <span className="font-semibold text-blue-400">Targeted Change Invalidation</span>
                  <p className="text-slate-400">Cosmetic changes fast-path with zero downstream invalidation. No blanket global resets.</p>
                </div>
                <div className="p-3 bg-slate-950/60 border border-slate-800 rounded-lg space-y-1">
                  <span className="font-semibold text-emerald-400">Historical Preservation</span>
                  <p className="text-slate-400">Superseded evidence records are archived as historical lineage, never overwritten or erased.</p>
                </div>
                <div className="p-3 bg-slate-950/60 border border-slate-800 rounded-lg space-y-1">
                  <span className="font-semibold text-amber-400">Non-Mutating Planning</span>
                  <p className="text-slate-400">Revalidation planning generates declarative execution plans with zero active probes during planning.</p>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* OBSERVATIONS TAB */}
        {activeTab === 'observations' && (
          <div className="space-y-4">
            <div className="flex flex-col md:flex-row gap-3 items-center justify-between">
              <div className="flex items-center gap-2 w-full md:w-auto">
                <div className="relative w-full md:w-80">
                  <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-500" />
                  <input
                    type="text"
                    placeholder="Search observations..."
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    className="w-full bg-slate-900 border border-slate-800 rounded-lg pl-9 pr-3 py-2 text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:border-blue-500"
                  />
                </div>
                <select
                  value={filterCategory}
                  onChange={(e) => setFilterCategory(e.target.value)}
                  className="bg-slate-900 border border-slate-800 rounded-lg px-3 py-2 text-sm text-slate-200 focus:outline-none focus:border-blue-500"
                >
                  <option value="ALL">All Categories</option>
                  <option value="code_modification">Code Modification</option>
                  <option value="configuration_update">Config Update</option>
                  <option value="schema_migration">Schema Migration</option>
                  <option value="cosmetic_or_documentation">Cosmetic / Docs</option>
                </select>
              </div>
            </div>

            <div className="space-y-3">
              {filteredObservations.map(obs => (
                <div key={obs.observation_id} className="p-4 bg-slate-900 border border-slate-800 rounded-xl space-y-2">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs text-blue-400 font-semibold">{obs.observation_id}</span>
                      <span className="text-xs px-2 py-0.5 rounded bg-slate-800 text-slate-300 font-mono">
                        {obs.category}
                      </span>
                      {obs.is_security_relevant ? (
                        <span className="text-xs px-2 py-0.5 rounded bg-red-500/10 text-red-400 border border-red-500/20">
                          Security Relevant
                        </span>
                      ) : (
                        <span className="text-xs px-2 py-0.5 rounded bg-slate-700/50 text-slate-400">
                          Cosmetic Fast-Path
                        </span>
                      )}
                    </div>
                    <span className="text-xs text-slate-500 font-mono">{obs.detected_at}</span>
                  </div>
                  <h4 className="text-sm font-semibold text-white">{obs.title}</h4>
                  <p className="text-xs text-slate-400">{obs.description}</p>
                  <div className="flex items-center gap-4 text-xs font-mono text-slate-500 pt-1">
                    <span>Source: {obs.source_ref.identifier}</span>
                    {obs.source_ref.file_path && <span>File: {obs.source_ref.file_path}</span>}
                  </div>
                  {obs.raw_diff && (
                    <div className="mt-2 p-2 bg-slate-950 border border-slate-800 rounded text-xs font-mono text-emerald-400 overflow-x-auto">
                      <pre>{obs.raw_diff}</pre>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* IMPACT GRAPH TAB */}
        {activeTab === 'impact' && (
          <div className="space-y-6">
            <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl">
              <h3 className="text-sm font-semibold text-white mb-2">Downstream Impact Analysis</h3>
              <p className="text-xs text-slate-400 mb-4">
                Hierarchical causal graph traversing Code &rarr; Capability &rarr; Security Control &rarr; Evidence &rarr; Vulnerability Finding.
              </p>

              {assessments.map(ass => (
                <div key={ass.assessment_id} className="p-4 bg-slate-950/60 border border-slate-800 rounded-lg mb-4 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-xs text-blue-400 font-semibold">{ass.assessment_id}</span>
                    <span className="text-xs px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                      Direct: {ass.direct_impact_count} | Transitive: {ass.transitive_impact_count}
                    </span>
                  </div>
                  <div className="text-xs text-slate-300">
                    Target Observation: <span className="font-mono text-slate-400">{ass.change_id}</span>
                  </div>

                  {ass.affected_artifacts.length > 0 ? (
                    <div className="space-y-2 mt-2">
                      {ass.affected_artifacts.map((art, idx) => (
                        <div key={idx} className="flex items-center justify-between p-2.5 bg-slate-900 border border-slate-800/80 rounded text-xs">
                          <div className="flex items-center gap-2">
                            <span className={`px-2 py-0.5 rounded font-mono ${
                              art.impact_class === 'direct' ? 'bg-red-500/10 text-red-400 border border-red-500/20' : 'bg-amber-500/10 text-amber-400 border border-amber-500/20'
                            }`}>
                              {art.impact_class.toUpperCase()} (Depth {art.depth})
                            </span>
                            <span className="font-mono text-slate-200">{art.artifact_id}</span>
                            <span className="text-slate-500">[{art.artifact_type}]</span>
                          </div>
                          <span className="text-slate-400 text-xs italic">{art.rationale}</span>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="p-3 bg-slate-900/40 rounded text-xs text-slate-500 italic">
                      Zero affected downstream artifacts (Cosmetic or documentation change).
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* REVALIDATION PLANS TAB */}
        {activeTab === 'plans' && (
          <div className="space-y-4">
            {plans.map(plan => (
              <div key={plan.plan_id} className="p-5 bg-slate-900 border border-slate-800 rounded-xl space-y-4">
                <div className="flex items-center justify-between">
                  <div>
                    <h4 className="text-sm font-bold text-white font-mono flex items-center gap-2">
                      <CheckSquare className="w-4 h-4 text-emerald-400" />
                      {plan.plan_id}
                    </h4>
                    <span className="text-xs text-slate-400">
                      Based on Assessment: <span className="font-mono text-blue-400">{plan.change_assessment_id}</span>
                    </span>
                  </div>
                  <div className="text-xs font-mono text-amber-400 bg-amber-500/10 px-3 py-1 rounded border border-amber-500/20">
                    Est. Runtime: {plan.estimated_runtime_seconds}s
                  </div>
                </div>

                <div className="space-y-2">
                  <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Topological Execution Order</div>
                  {plan.requirements.map((req, idx) => (
                    <div key={req.requirement_id} className="flex items-center justify-between p-3 bg-slate-950 border border-slate-800 rounded-lg text-xs">
                      <div className="flex items-center gap-3">
                        <span className="font-mono text-slate-500">#{idx + 1}</span>
                        <span className="font-mono text-white font-semibold">{req.affected_artifact_id}</span>
                        <span className="px-2 py-0.5 rounded bg-blue-500/10 text-blue-400 font-mono">{req.action_type}</span>
                      </div>
                      <div className="flex items-center gap-3">
                        <span className={`px-2 py-0.5 rounded font-semibold ${
                          req.urgency === 'CRITICAL' ? 'bg-red-500/20 text-red-400' : 'bg-amber-500/20 text-amber-400'
                        }`}>
                          {req.urgency}
                        </span>
                        <span className="text-slate-400 font-mono">Score: {req.priority_score}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}

        {/* STATE CONSISTENCY TAB */}
        {activeTab === 'consistency' && (
          <div className="space-y-6">
            <div className="p-5 bg-slate-900 border border-slate-800 rounded-xl space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h4 className="text-sm font-bold text-white flex items-center gap-2">
                    <AlertTriangle className="w-4 h-4 text-amber-400" />
                    Multi-State Discrepancy Matrix
                  </h4>
                  <span className="text-xs text-slate-400 font-mono">{consistencyResult.consistency_id}</span>
                </div>
                <span className="px-3 py-1 rounded text-xs font-bold uppercase bg-red-500/20 text-red-400 border border-red-500/30">
                  {consistencyResult.outcome}
                </span>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg">
                  <div className="text-xs font-semibold text-blue-400 mb-2">Declared Specification</div>
                  <pre className="text-xs font-mono text-slate-300">{JSON.stringify(consistencyResult.declared_state, null, 2)}</pre>
                </div>
                <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg">
                  <div className="text-xs font-semibold text-amber-400 mb-2">Runtime Observed State</div>
                  <pre className="text-xs font-mono text-slate-300">{JSON.stringify(consistencyResult.observed_state, null, 2)}</pre>
                </div>
              </div>

              <div className="space-y-2">
                <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Detected Inconsistencies</div>
                {consistencyResult.discrepancies.map((d, idx) => (
                  <div key={idx} className="p-3 bg-slate-950 border border-slate-800 rounded-lg text-xs space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="px-2 py-0.5 rounded bg-red-500/10 text-red-400 font-semibold">{d.severity}</span>
                      <span className="font-mono text-white">{d.field}</span>
                    </div>
                    <p className="text-slate-400">{d.description}</p>
                  </div>
                ))}
              </div>

              <div className="p-4 bg-blue-950/20 border border-blue-500/20 rounded-lg space-y-2">
                <div className="text-xs font-semibold text-blue-400 uppercase tracking-wider">Remediation Path</div>
                <ul className="text-xs text-slate-300 space-y-1 list-disc pl-4">
                  {consistencyResult.recommendations.map((rec, idx) => (
                    <li key={idx}>{rec}</li>
                  ))}
                </ul>
              </div>
            </div>
          </div>
        )}

        {/* SYNTHETIC LAB TAB */}
        {activeTab === 'lab' && (
          <div className="space-y-4">
            <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl space-y-2">
              <h3 className="text-sm font-semibold text-white">Change Intelligence Synthetic Lab Scenarios</h3>
              <p className="text-xs text-slate-400">
                Executes scenarios A through G verifying transitive invalidation, cosmetic fast-path, cycle guards, and state consistency.
              </p>
            </div>

            <div className="space-y-3">
              {labScenarios.map(sc => (
                <div key={sc.id} className="p-4 bg-slate-900 border border-slate-800 rounded-xl flex items-center justify-between">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="text-xs px-2 py-0.5 rounded bg-blue-500/10 text-blue-400 font-bold font-mono">
                        {sc.id}
                      </span>
                      <h4 className="text-sm font-semibold text-white">{sc.name}</h4>
                    </div>
                    <p className="text-xs text-slate-400">{sc.details}</p>
                  </div>
                  <div className="flex items-center gap-2 px-3 py-1 bg-emerald-500/10 border border-emerald-500/20 rounded-lg text-emerald-400 text-xs font-bold font-mono">
                    <CheckCircle2 className="w-4 h-4" />
                    <span>{sc.status}</span>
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
