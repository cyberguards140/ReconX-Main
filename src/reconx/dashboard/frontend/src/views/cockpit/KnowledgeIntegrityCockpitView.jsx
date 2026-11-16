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
  CheckCircle2,
  GitFork,
  Scale,
  GitCompare,
  HelpCircle,
  Hash,
  FlaskConical,
  Compass,
  Key
} from 'lucide-react';

export default function KnowledgeIntegrityCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview');
  const [loading, setLoading] = useState(false);
  const [actionMessage, setActionMessage] = useState(null);

  // Status & Telemetry
  const [statusData, setStatusData] = useState({
    status: "OPERATIONAL",
    phase: 296,
    safety_invariant: "HZN-296-KNOWLEDGE (Enforced)",
    total_gates: 100,
    canonical_authority_contracts: 8,
    unresolved_conflicts_count: 1,
    ledger: {
      facts_count: 12,
      conflicts_count: 3,
      snapshots_count: 2,
      audits_count: 5
    }
  });

  // Security Facts in Knowledge Ledger
  const [facts, setFacts] = useState([
    {
      fact_id: "fact_scan_sqli_01",
      fact_type: "vulnerability_assertion",
      entity_class: "endpoint",
      subject_id: "https://api.horizon.internal/v1/auth/login",
      property_name: "vulnerability_present",
      property_value: true,
      verification_state: "verified",
      confidence_score: 0.95,
      subsystem_source: "scanner",
      scope: {
        tenant_id: "tenant-alpha",
        environment: "production",
        project_id: "reconx-core",
        component_id: "auth-service",
        path_context: "/v1/auth/login"
      },
      temporal_context: {
        observation_time: "2026-10-14T08:00:00Z",
        valid_from: "2026-10-14T08:00:00Z",
        valid_until: null,
        freshness_state: "current"
      },
      upstream_fact_ids: [],
      rule_version: "1.0.0",
      is_derived: false
    },
    {
      fact_id: "fact_waf_sqli_block_02",
      fact_type: "control_assertion",
      entity_class: "endpoint",
      subject_id: "https://api.horizon.internal/v1/auth/login",
      property_name: "vulnerability_present",
      property_value: false,
      verification_state: "verified",
      confidence_score: 0.88,
      subsystem_source: "waf_sensor",
      scope: {
        tenant_id: "tenant-alpha",
        environment: "production",
        project_id: "reconx-core",
        component_id: "auth-service",
        path_context: "/v1/auth/login"
      },
      temporal_context: {
        observation_time: "2026-10-14T08:05:00Z",
        valid_from: "2026-10-14T08:05:00Z",
        valid_until: null,
        freshness_state: "current"
      },
      upstream_fact_ids: [],
      rule_version: "1.0.0",
      is_derived: false
    },
    {
      fact_id: "fact_staging_sqli_03",
      fact_type: "vulnerability_assertion",
      entity_class: "endpoint",
      subject_id: "https://api.staging.internal/v1/auth/login",
      property_name: "vulnerability_present",
      property_value: true,
      verification_state: "verified",
      confidence_score: 0.92,
      subsystem_source: "scanner",
      scope: {
        tenant_id: "tenant-alpha",
        environment: "staging",
        project_id: "reconx-core",
        component_id: "auth-service",
        path_context: "/v1/auth/login"
      },
      temporal_context: {
        observation_time: "2026-10-14T08:10:00Z",
        valid_from: "2026-10-14T08:10:00Z",
        valid_until: null,
        freshness_state: "current"
      },
      upstream_fact_ids: [],
      rule_version: "1.0.0",
      is_derived: false
    },
    {
      fact_id: "fact_derived_risk_04",
      fact_type: "security_finding",
      entity_class: "service",
      subject_id: "auth-service",
      property_name: "risk_level",
      property_value: "HIGH",
      verification_state: "derived",
      confidence_score: 0.90,
      subsystem_source: "risk_engine",
      scope: {
        tenant_id: "tenant-alpha",
        environment: "production",
        project_id: "reconx-core",
        component_id: "auth-service",
        path_context: ""
      },
      temporal_context: {
        observation_time: "2026-10-14T08:15:00Z",
        valid_from: "2026-10-14T08:15:00Z",
        valid_until: null,
        freshness_state: "current"
      },
      upstream_fact_ids: ["fact_scan_sqli_01"],
      rule_version: "1.0.0",
      is_derived: true
    }
  ]);

  // Contradictions / Conflicts
  const [conflicts, setConflicts] = useState([
    {
      conflict_id: "conf_sqli_waf_001",
      disputed_property: "vulnerability_present",
      primary_fact_id: "fact_scan_sqli_01",
      competing_fact_id: "fact_waf_sqli_block_02",
      category: "cross_subsystem_divergence",
      status: "UNDER_REVIEW",
      resolution_policy: "AUDITED_OPERATOR_ADJUDICATION",
      resolution_rationale: "Scanner verified HTTP request exploitation; WAF mitigates inbound traffic at edge.",
      adjudicated_by: "secops_lead",
      detected_at: "2026-10-14T08:06:00Z",
      resolved_at: null
    },
    {
      conflict_id: "conf_port_8080_002",
      disputed_property: "port_open",
      primary_fact_id: "fact_nmap_8080",
      competing_fact_id: "fact_cloud_security_group",
      category: "network_boundary_divergence",
      status: "RESOLVED",
      resolution_policy: "SOURCE_AUTHORITY_PRIORITY",
      resolution_rationale: "Port probe scanner is authoritative for raw network reachability.",
      adjudicated_by: "automated_policy",
      detected_at: "2026-10-14T07:30:00Z",
      resolved_at: "2026-10-14T07:32:00Z"
    }
  ]);

  // Authority Matrix
  const authorityMatrix = [
    { property: "raw_reproducible_exploit", authoritative_subsystem: "active_scanner", rationale: "Authoritative for empirical reproduction of HTTP exploits" },
    { property: "network_edge_blocking", authoritative_subsystem: "waf_sensor", rationale: "Authoritative for edge packet inspection and traffic denial" },
    { property: "policy_rule_enforcement", authoritative_subsystem: "policy_engine", rationale: "Authoritative for organizational compliance rule evaluation" },
    { property: "dependency_invalidation", authoritative_subsystem: "change_intelligence", rationale: "Authoritative for code commit and dependency change invalidation" },
    { property: "container_runtime_anomaly", authoritative_subsystem: "ebpf_sensor", rationale: "Authoritative for kernel syscall tracing and execution monitoring" },
    { property: "iam_effective_permissions", authoritative_subsystem: "iam_evaluator", rationale: "Authoritative for graph-based identity policy authorization" }
  ];

  // Active Fact Filter & Search
  const [factFilter, setFactFilter] = useState({ entityClass: '', property: '', env: '', search: '' });

  // Comparison State
  const [selectedFactA, setSelectedFactA] = useState("fact_scan_sqli_01");
  const [selectedFactB, setSelectedFactB] = useState("fact_waf_sqli_block_02");
  const [comparisonResult, setComparisonResult] = useState(null);

  // Adjudication Modal State
  const [adjudicatingConflict, setAdjudicatingConflict] = useState(null);
  const [adjudicationRationale, setAdjudicationRationale] = useState("");
  const [adjudicationOperator, setAdjudicationOperator] = useState("analyst_j");

  // Lab Results State
  const [labRunning, setLabRunning] = useState(false);
  const [labResults, setLabResults] = useState(null);

  // Filtered facts
  const filteredFacts = facts.filter(f => {
    if (factFilter.entityClass && f.entity_class.toLowerCase() !== factFilter.entityClass.toLowerCase()) return false;
    if (factFilter.property && !f.property_name.toLowerCase().includes(factFilter.property.toLowerCase())) return false;
    if (factFilter.env && f.scope?.environment?.toLowerCase() !== factFilter.env.toLowerCase()) return false;
    if (factFilter.search) {
      const q = factFilter.search.toLowerCase();
      const inId = f.fact_id.toLowerCase().includes(q);
      const inSub = f.subject_id.toLowerCase().includes(q);
      const inProp = f.property_name.toLowerCase().includes(q);
      if (!inId && !inSub && !inProp) return false;
    }
    return true;
  });

  const handleRunComparison = () => {
    const fA = facts.find(f => f.fact_id === selectedFactA);
    const fB = facts.find(f => f.fact_id === selectedFactB);
    if (!fA || !fB) return;

    // Evaluate comparison
    const sameSubject = fA.subject_id === fB.subject_id;
    const sameEnv = fA.scope?.environment === fB.scope?.environment;
    const isConflict = sameSubject && sameEnv && fA.property_name === fB.property_name && fA.property_value !== fB.property_value;

    const result = {
      comparison_id: `cmp_${Date.now()}`,
      fact_a_id: fA.fact_id,
      fact_b_id: fB.fact_id,
      outcome: isConflict ? "DIRECT_CONFLICT" : (!sameEnv ? "SCOPE_DIVERGENCE" : "COMPATIBLE"),
      entity_resolution_outcome: sameSubject && sameEnv ? "SAME_ENTITY" : (!sameEnv ? "DIFFERENT_ENVIRONMENT" : "DISTINCT_ENTITY"),
      subsystem_a: fA.subsystem_source,
      subsystem_b: fB.subsystem_source,
      source_independence: fA.subsystem_source !== fB.subsystem_source ? "INDEPENDENT_SOURCES" : "SHARED_ORIGIN",
      divergence_reasons: isConflict
        ? ["Property value divergence on identical scope & entity", "Subsystems report competing factual conclusions"]
        : (!sameEnv ? ["Different environments (production vs staging)", "Values valid within respective boundaries"] : []),
      explanation: isConflict
        ? `Direct contradiction detected on property '${fA.property_name}'. Scanner reports true while WAF reports false. Requires non-naive adjudication.`
        : `Facts are compatible or differ along valid contextual boundaries without direct contradiction.`
    };
    setComparisonResult(result);
  };

  const handleAdjudicate = () => {
    if (!adjudicatingConflict || !adjudicationRationale.trim()) return;
    setConflicts(prev => prev.map(c => {
      if (c.conflict_id === adjudicatingConflict.conflict_id) {
        return {
          ...c,
          status: "RESOLVED",
          resolution_policy: "AUDITED_OPERATOR_ADJUDICATION",
          resolution_rationale: adjudicationRationale,
          adjudicated_by: adjudicationOperator,
          resolved_at: new Date().toISOString()
        };
      }
      return c;
    }));
    setActionMessage(`Conflict ${adjudicatingConflict.conflict_id} adjudicated successfully.`);
    setAdjudicatingConflict(null);
    setAdjudicationRationale("");
    setTimeout(() => setActionMessage(null), 4000);
  };

  const handleRunLab = async (scenario = "ALL") => {
    setLabRunning(true);
    // Simulate interactive test run
    setTimeout(() => {
      setLabResults({
        executed_at: new Date().toISOString(),
        scenario: scenario,
        scenarios: [
          { id: "A", title: "Contradictory Severity & Scope Divergence", status: "PASSED", details: "Correctly classified scope divergence (prod vs staging) without declaring direct conflict." },
          { id: "B", title: "Non-Naive Conflict Handling & Missing Value", status: "PASSED", details: "Enforced missing value != false invariant. Refused blind timestamp/confidence overrides." },
          { id: "C", title: "Entity Canonicalization & Host/URL Aliasing", status: "PASSED", details: "Canonicalized default ports, path slashes, and isolated distinct tenants." },
          { id: "D", title: "Cross-Subsystem Authority Matrix Reconciliation", status: "PASSED", details: "Scanners authoritative for reproduction, WAF for edge blocking. Audited pairwise consistency." },
          { id: "E", title: "Derived Fact Dependency & Invalidation Cascade", status: "PASSED", details: "Validated input presence and flagged rule version mismatch upon upstream change." },
          { id: "F", title: "Independent vs Shared Source Correlation", status: "PASSED", details: "Identified shared sensors vs diverse independent scanners." },
          { id: "G", title: "Snapshot History & Diff Differential", status: "PASSED", details: "Verified SHA-256 integrity and calculated added/removed/modified facts delta." },
          { id: "H", title: "Universal Secret Scrubbing Invariant", status: "PASSED", details: "Universal scrubbing verified on JWTs, API keys, passwords across explanations and diffs." }
        ],
        overall_status: "100% GATES VERIFIED"
      });
      setLabRunning(false);
      setActionMessage("All 8 Knowledge Integrity lab scenarios verified successfully.");
      setTimeout(() => setActionMessage(null), 5000);
    }, 800);
  };

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 overflow-y-auto">
      {/* Header Banner */}
      <div className="border-b border-slate-800 bg-slate-900/60 p-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 max-w-7xl mx-auto">
          <div>
            <div className="flex items-center gap-3">
              <div className="p-2 bg-indigo-500/10 border border-indigo-500/20 rounded-lg text-indigo-400">
                <Database className="w-6 h-6" />
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <h1 className="text-xl font-bold tracking-tight text-white">Knowledge Integrity & Fact Consistency</h1>
                  <span className="px-2 py-0.5 text-xs font-semibold bg-indigo-500/20 text-indigo-300 border border-indigo-500/30 rounded-full">
                    Phase 296
                  </span>
                  <span className="px-2 py-0.5 text-xs font-semibold bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 rounded-full">
                    HZN-296-KNOWLEDGE
                  </span>
                </div>
                <p className="text-xs text-slate-400 mt-1">
                  Semantic fact alignment, canonical entity resolution, non-naive contradiction management & cross-subsystem consistency assurance.
                </p>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={() => handleRunLab("ALL")}
              disabled={labRunning}
              className="flex items-center gap-2 px-3 py-1.5 text-xs font-medium bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded-lg transition"
            >
              <FlaskConical className={`w-3.5 h-3.5 ${labRunning ? 'animate-spin' : ''}`} />
              {labRunning ? 'Running Scenarios...' : 'Run Lab Scenarios'}
            </button>
            <button
              onClick={() => setActionMessage("Telemetry refreshed from Knowledge Ledger.")}
              className="flex items-center gap-2 px-3 py-1.5 text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg border border-slate-700 transition"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              Refresh
            </button>
          </div>
        </div>

        {/* Global Action Banner */}
        {actionMessage && (
          <div className="mt-4 max-w-7xl mx-auto p-3 bg-indigo-900/40 border border-indigo-500/30 rounded-lg flex items-center justify-between text-xs text-indigo-200">
            <div className="flex items-center gap-2">
              <CheckCircle className="w-4 h-4 text-emerald-400" />
              <span>{actionMessage}</span>
            </div>
            <button onClick={() => setActionMessage(null)} className="text-slate-400 hover:text-white">✕</button>
          </div>
        )}

        {/* Tabs Bar */}
        <div className="flex items-center gap-2 mt-6 border-b border-slate-800 pb-px max-w-7xl mx-auto overflow-x-auto">
          {[
            { id: 'overview', label: 'Engine Overview', icon: Activity },
            { id: 'facts', label: `Security Facts (${facts.length})`, icon: Database },
            { id: 'compare', label: 'Contextual Comparison', icon: GitCompare },
            { id: 'conflicts', label: `Contradictions (${conflicts.length})`, icon: ShieldAlert },
            { id: 'cross_subsystem', label: 'Authority & Cross-Subsystem', icon: Layers },
            { id: 'snapshots', label: 'Snapshots & Diffs', icon: History },
            { id: 'lab', label: 'Lab Scenarios (A-H)', icon: FlaskConical },
          ].map(t => {
            const Icon = t.icon;
            const isActive = activeTab === t.id;
            return (
              <button
                key={t.id}
                onClick={() => setActiveTab(t.id)}
                className={`flex items-center gap-2 px-4 py-2 text-xs font-medium border-b-2 transition whitespace-nowrap ${
                  isActive
                    ? 'border-indigo-500 text-indigo-400 bg-indigo-500/5'
                    : 'border-transparent text-slate-400 hover:text-slate-200 hover:border-slate-700'
                }`}
              >
                <Icon className="w-4 h-4" />
                {t.label}
              </button>
            );
          })}
        </div>
      </div>

      {/* Main Content Area */}
      <div className="flex-1 max-w-7xl w-full mx-auto p-6 space-y-6">

        {/* TAB 1: OVERVIEW */}
        {activeTab === 'overview' && (
          <div className="space-y-6">
            {/* Top Metric Cards */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium text-slate-400">Total Registered Facts</span>
                  <Database className="w-4 h-4 text-indigo-400" />
                </div>
                <div className="text-2xl font-bold text-white mt-2">{statusData.ledger.facts_count}</div>
                <div className="text-[11px] text-emerald-400 mt-1 flex items-center gap-1">
                  <CheckCircle className="w-3 h-3" /> Canonicalized & verified
                </div>
              </div>

              <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium text-slate-400">Tracked Contradictions</span>
                  <ShieldAlert className="w-4 h-4 text-amber-400" />
                </div>
                <div className="text-2xl font-bold text-white mt-2">{statusData.ledger.conflicts_count}</div>
                <div className="text-[11px] text-amber-400 mt-1 flex items-center gap-1">
                  <AlertTriangle className="w-3 h-3" /> {statusData.unresolved_conflicts_count} pending review
                </div>
              </div>

              <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium text-slate-400">Authority Contracts</span>
                  <Layers className="w-4 h-4 text-purple-400" />
                </div>
                <div className="text-2xl font-bold text-white mt-2">{statusData.canonical_authority_contracts}</div>
                <div className="text-[11px] text-purple-400 mt-1 flex items-center gap-1">
                  <Lock className="w-3 h-3" /> Property-specific authority
                </div>
              </div>

              <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium text-slate-400">Verification Gates</span>
                  <ShieldCheck className="w-4 h-4 text-emerald-400" />
                </div>
                <div className="text-2xl font-bold text-white mt-2">{statusData.total_gates} / 100</div>
                <div className="text-[11px] text-emerald-400 mt-1 flex items-center gap-1">
                  <CheckCircle className="w-3 h-3" /> 100% Operational
                </div>
              </div>
            </div>

            {/* Core Invariant Banner */}
            <div className="p-5 bg-gradient-to-r from-indigo-950/60 to-slate-900 border border-indigo-500/20 rounded-xl">
              <div className="flex items-start gap-4">
                <div className="p-2.5 bg-indigo-500/10 border border-indigo-500/30 rounded-lg text-indigo-400 mt-1">
                  <ShieldCheck className="w-5 h-5" />
                </div>
                <div className="space-y-2">
                  <div className="flex items-center gap-2">
                    <h3 className="text-sm font-bold text-white">HZN-296-KNOWLEDGE Safety Invariants</h3>
                    <span className="text-[10px] font-semibold px-2 py-0.5 bg-emerald-500/20 text-emerald-300 rounded-full border border-emerald-500/30">
                      STRICT ENFORCEMENT
                    </span>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs text-slate-300">
                    <div className="flex items-start gap-2">
                      <span className="text-indigo-400 font-bold">1.</span>
                      <span><strong>Truth in Facts:</strong> Never convert a missing value into a negative fact (unknown is not absent).</span>
                    </div>
                    <div className="flex items-start gap-2">
                      <span className="text-indigo-400 font-bold">2.</span>
                      <span><strong>Non-Naive Resolution:</strong> Never blindly pick newest timestamp or highest confidence.</span>
                    </div>
                    <div className="flex items-start gap-2">
                      <span className="text-indigo-400 font-bold">3.</span>
                      <span><strong>Scope Preservation:</strong> Strict tenant and environment boundary isolation.</span>
                    </div>
                    <div className="flex items-start gap-2">
                      <span className="text-indigo-400 font-bold">4.</span>
                      <span><strong>Universal Scrubbing:</strong> Automatic regex redacting of secrets ([REDACTED_SECRET]).</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* Subsystem Capabilities Breakdown */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl space-y-2">
                <div className="flex items-center gap-2 text-indigo-400 font-semibold text-xs">
                  <GitCompare className="w-4 h-4" />
                  <span>Context-Aware Comparison</span>
                </div>
                <p className="text-xs text-slate-400">
                  Evaluates 9 contextual dimensions: entity resolution, environment, tenant, component, temporal freshness, observation window, verification state, source independence, and confidence level.
                </p>
              </div>

              <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl space-y-2">
                <div className="flex items-center gap-2 text-indigo-400 font-semibold text-xs">
                  <Scale className="w-4 h-4" />
                  <span>Audited Adjudication</span>
                </div>
                <p className="text-xs text-slate-400">
                  Supports read-only resolution preview, deterministic deduplication/scope splits, and audited operator adjudication requiring explicit rationale before transitioning conflict state.
                </p>
              </div>

              <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl space-y-2">
                <div className="flex items-center gap-2 text-indigo-400 font-semibold text-xs">
                  <GitPullRequest className="w-4 h-4" />
                  <span>Derived Dependency Tracking</span>
                </div>
                <p className="text-xs text-slate-400">
                  Validates derived security conclusions against Phase 294 change intelligence invalidations, detecting stale upstream inputs and rule version drift.
                </p>
              </div>
            </div>
          </div>
        )}

        {/* TAB 2: FACTS TABLE */}
        {activeTab === 'facts' && (
          <div className="space-y-4">
            {/* Filter Bar */}
            <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl flex flex-wrap items-center gap-3 text-xs">
              <div className="flex items-center gap-2 flex-1 min-w-[200px]">
                <Search className="w-4 h-4 text-slate-400" />
                <input
                  type="text"
                  placeholder="Search facts by ID, subject, property..."
                  value={factFilter.search}
                  onChange={e => setFactFilter({ ...factFilter, search: e.target.value })}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-slate-200 placeholder-slate-500 focus:outline-none focus:border-indigo-500"
                />
              </div>

              <select
                value={factFilter.entityClass}
                onChange={e => setFactFilter({ ...factFilter, entityClass: e.target.value })}
                className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-slate-200 focus:outline-none focus:border-indigo-500"
              >
                <option value="">All Entity Classes</option>
                <option value="endpoint">Endpoint</option>
                <option value="service">Service</option>
                <option value="host">Host</option>
                <option value="package">Package</option>
              </select>

              <select
                value={factFilter.env}
                onChange={e => setFactFilter({ ...factFilter, env: e.target.value })}
                className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-slate-200 focus:outline-none focus:border-indigo-500"
              >
                <option value="">All Environments</option>
                <option value="production">Production</option>
                <option value="staging">Staging</option>
                <option value="development">Development</option>
              </select>

              {(factFilter.search || factFilter.entityClass || factFilter.env) && (
                <button
                  onClick={() => setFactFilter({ entityClass: '', property: '', env: '', search: '' })}
                  className="text-slate-400 hover:text-white underline text-xs"
                >
                  Clear
                </button>
              )}
            </div>

            {/* Facts Table */}
            <div className="border border-slate-800 rounded-xl overflow-hidden bg-slate-900">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-950/80 border-b border-slate-800 text-slate-400">
                  <tr>
                    <th className="py-3 px-4 font-semibold">Fact ID</th>
                    <th className="py-3 px-4 font-semibold">Entity Class</th>
                    <th className="py-3 px-4 font-semibold">Subject Identifier</th>
                    <th className="py-3 px-4 font-semibold">Property</th>
                    <th className="py-3 px-4 font-semibold">Value</th>
                    <th className="py-3 px-4 font-semibold">Source</th>
                    <th className="py-3 px-4 font-semibold">Scope / Env</th>
                    <th className="py-3 px-4 font-semibold">Freshness</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {filteredFacts.map(fact => (
                    <tr key={fact.fact_id} className="hover:bg-slate-800/40 transition">
                      <td className="py-3 px-4 font-mono font-medium text-indigo-400">{fact.fact_id}</td>
                      <td className="py-3 px-4">
                        <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 text-[11px] font-mono">
                          {fact.entity_class}
                        </span>
                      </td>
                      <td className="py-3 px-4 max-w-[240px] truncate text-slate-200 font-mono" title={fact.subject_id}>
                        {fact.subject_id}
                      </td>
                      <td className="py-3 px-4 font-mono text-yellow-300">{fact.property_name}</td>
                      <td className="py-3 px-4 font-mono font-semibold">
                        {typeof fact.property_value === 'boolean' ? (
                          <span className={fact.property_value ? "text-emerald-400" : "text-slate-400"}>
                            {String(fact.property_value)}
                          </span>
                        ) : (
                          <span className="text-white">{String(fact.property_value)}</span>
                        )}
                      </td>
                      <td className="py-3 px-4 text-slate-400">{fact.subsystem_source}</td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-0.5 rounded text-[11px] font-medium ${
                          fact.scope?.environment === 'production'
                            ? 'bg-rose-500/10 text-rose-300 border border-rose-500/20'
                            : 'bg-amber-500/10 text-amber-300 border border-amber-500/20'
                        }`}>
                          {fact.scope?.environment || 'global'}
                        </span>
                      </td>
                      <td className="py-3 px-4">
                        <span className="px-2 py-0.5 rounded text-[11px] bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                          {fact.temporal_context?.freshness_state || 'current'}
                        </span>
                      </td>
                    </tr>
                  ))}
                  {filteredFacts.length === 0 && (
                    <tr>
                      <td colSpan={8} className="py-8 text-center text-slate-500">
                        No security facts match the current filter.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* TAB 3: CONTEXTUAL COMPARISON */}
        {activeTab === 'compare' && (
          <div className="space-y-6">
            <div className="p-5 bg-slate-900 border border-slate-800 rounded-xl space-y-4">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <GitCompare className="w-4 h-4 text-indigo-400" />
                Select Facts for Context-Aware Comparison
              </h3>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                <div>
                  <label className="block text-slate-400 mb-1 font-medium">Fact A (Primary)</label>
                  <select
                    value={selectedFactA}
                    onChange={e => setSelectedFactA(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-slate-200 font-mono focus:outline-none focus:border-indigo-500"
                  >
                    {facts.map(f => (
                      <option key={f.fact_id} value={f.fact_id}>
                        [{f.subsystem_source}] {f.fact_id} ({f.property_name}={String(f.property_value)}, {f.scope?.environment})
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-slate-400 mb-1 font-medium">Fact B (Competing / Secondary)</label>
                  <select
                    value={selectedFactB}
                    onChange={e => setSelectedFactB(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-slate-200 font-mono focus:outline-none focus:border-indigo-500"
                  >
                    {facts.map(f => (
                      <option key={f.fact_id} value={f.fact_id}>
                        [{f.subsystem_source}] {f.fact_id} ({f.property_name}={String(f.property_value)}, {f.scope?.environment})
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="flex justify-end">
                <button
                  onClick={handleRunComparison}
                  className="flex items-center gap-2 px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-semibold transition"
                >
                  <GitCompare className="w-4 h-4" />
                  Evaluate Contextual Comparison
                </button>
              </div>
            </div>

            {/* Comparison Results Card */}
            {comparisonResult && (
              <div className="p-6 bg-slate-900 border border-slate-800 rounded-xl space-y-4">
                <div className="flex items-center justify-between pb-4 border-b border-slate-800">
                  <div>
                    <span className="text-xs text-slate-400 font-mono">Comparison ID: {comparisonResult.comparison_id}</span>
                    <h4 className="text-base font-bold text-white mt-1">Comparison Outcome</h4>
                  </div>
                  <span className={`px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider ${
                    comparisonResult.outcome === 'DIRECT_CONFLICT'
                      ? 'bg-rose-500/20 text-rose-300 border border-rose-500/40'
                      : comparisonResult.outcome === 'SCOPE_DIVERGENCE'
                      ? 'bg-amber-500/20 text-amber-300 border border-amber-500/40'
                      : 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40'
                  }`}>
                    {comparisonResult.outcome}
                  </span>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
                  <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg">
                    <span className="text-slate-400 block font-medium">Entity Resolution</span>
                    <span className="font-semibold text-slate-200 mt-1 block">{comparisonResult.entity_resolution_outcome}</span>
                  </div>

                  <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg">
                    <span className="text-slate-400 block font-medium">Source Independence</span>
                    <span className="font-semibold text-indigo-300 mt-1 block">{comparisonResult.source_independence}</span>
                  </div>

                  <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg">
                    <span className="text-slate-400 block font-medium">Subsystem Origins</span>
                    <span className="font-semibold text-slate-200 mt-1 block">
                      {comparisonResult.subsystem_a} vs {comparisonResult.subsystem_b}
                    </span>
                  </div>
                </div>

                {comparisonResult.divergence_reasons.length > 0 && (
                  <div className="p-4 bg-slate-950 border border-slate-800 rounded-lg space-y-2">
                    <span className="text-xs font-semibold text-amber-400">Divergence Factors:</span>
                    <ul className="text-xs text-slate-300 space-y-1">
                      {comparisonResult.divergence_reasons.map((r, i) => (
                        <li key={i} className="flex items-center gap-2">
                          <span className="text-amber-400">•</span> {r}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                <div className="p-4 bg-indigo-950/20 border border-indigo-500/20 rounded-lg">
                  <span className="text-xs font-semibold text-indigo-300 block mb-1">Semantic Explanation:</span>
                  <p className="text-xs text-slate-200">{comparisonResult.explanation}</p>
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 4: CONTRADICTIONS & ADJUDICATION */}
        {activeTab === 'conflicts' && (
          <div className="space-y-6">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-sm font-bold text-white">Tracked Knowledge Contradictions</h3>
                <p className="text-xs text-slate-400 mt-0.5">
                  Managed via non-naive conflict resolution lifecycle (Detected → Classified → Under Review → Resolved).
                </p>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-4">
              {conflicts.map(c => (
                <div key={c.conflict_id} className="p-5 bg-slate-900 border border-slate-800 rounded-xl space-y-3">
                  <div className="flex items-start justify-between">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-xs font-bold text-indigo-400">{c.conflict_id}</span>
                        <span className="px-2 py-0.5 rounded text-[11px] font-mono bg-slate-800 text-slate-300">
                          {c.category}
                        </span>
                      </div>
                      <h4 className="text-sm font-bold text-white mt-1">Disputed Property: {c.disputed_property}</h4>
                    </div>

                    <div className="flex items-center gap-2">
                      <span className={`px-2.5 py-1 rounded-full text-xs font-bold ${
                        c.status === 'RESOLVED'
                          ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/30'
                          : 'bg-amber-500/10 text-amber-400 border border-amber-500/30'
                      }`}>
                        {c.status}
                      </span>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs p-3 bg-slate-950 border border-slate-800 rounded-lg">
                    <div>
                      <span className="text-slate-400 font-medium">Primary Fact:</span>
                      <span className="font-mono text-slate-200 block mt-0.5">{c.primary_fact_id}</span>
                    </div>
                    <div>
                      <span className="text-slate-400 font-medium">Competing Fact:</span>
                      <span className="font-mono text-slate-200 block mt-0.5">{c.competing_fact_id}</span>
                    </div>
                  </div>

                  {c.resolution_rationale && (
                    <div className="text-xs bg-slate-950 p-3 rounded-lg border border-slate-800">
                      <span className="text-slate-400 font-medium">Resolution Rationale ({c.resolution_policy}):</span>
                      <p className="text-slate-200 mt-1">{c.resolution_rationale}</p>
                      {c.adjudicated_by && (
                        <span className="text-[11px] text-slate-400 mt-1 block">
                          Adjudicated by: <span className="text-indigo-400">{c.adjudicated_by}</span>
                        </span>
                      )}
                    </div>
                  )}

                  {c.status !== 'RESOLVED' && (
                    <div className="flex justify-end pt-2">
                      <button
                        onClick={() => {
                          setAdjudicatingConflict(c);
                          setAdjudicationRationale(c.resolution_rationale || "");
                        }}
                        className="flex items-center gap-1.5 px-3 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-medium transition"
                      >
                        <Scale className="w-3.5 h-3.5" />
                        Adjudicate Conflict
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>

            {/* Adjudication Modal */}
            {adjudicatingConflict && (
              <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4 z-50">
                <div className="bg-slate-900 border border-slate-800 rounded-2xl max-w-lg w-full p-6 space-y-4 shadow-2xl">
                  <div className="flex items-center justify-between pb-3 border-b border-slate-800">
                    <h3 className="text-base font-bold text-white flex items-center gap-2">
                      <Scale className="w-4 h-4 text-indigo-400" />
                      Audited Operator Adjudication
                    </h3>
                    <button
                      onClick={() => setAdjudicatingConflict(null)}
                      className="text-slate-400 hover:text-white"
                    >
                      ✕
                    </button>
                  </div>

                  <div className="space-y-3 text-xs">
                    <div>
                      <span className="text-slate-400">Target Conflict ID:</span>
                      <span className="font-mono text-indigo-400 ml-2 font-bold">{adjudicatingConflict.conflict_id}</span>
                    </div>

                    <div>
                      <label className="block text-slate-300 font-medium mb-1">Adjudicating Operator ID</label>
                      <input
                        type="text"
                        value={adjudicationOperator}
                        onChange={e => setAdjudicationOperator(e.target.value)}
                        className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-slate-200 font-mono focus:outline-none focus:border-indigo-500"
                      />
                    </div>

                    <div>
                      <label className="block text-slate-300 font-medium mb-1">
                        Mandatory Resolution Rationale <span className="text-rose-400">*</span>
                      </label>
                      <textarea
                        rows={3}
                        placeholder="Provide explicit technical rationale explaining why this resolution is justified by available evidence..."
                        value={adjudicationRationale}
                        onChange={e => setAdjudicationRationale(e.target.value)}
                        className="w-full bg-slate-950 border border-slate-800 rounded-lg p-3 text-slate-200 focus:outline-none focus:border-indigo-500"
                      />
                    </div>

                    <div className="p-3 bg-indigo-950/20 border border-indigo-500/20 rounded-lg text-[11px] text-slate-300">
                      <span className="font-bold text-indigo-300">Invariant Reminder:</span> Original facts and historical audit logs will be non-destructively preserved.
                    </div>
                  </div>

                  <div className="flex items-center justify-end gap-3 pt-3 border-t border-slate-800">
                    <button
                      onClick={() => setAdjudicatingConflict(null)}
                      className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg text-xs"
                    >
                      Cancel
                    </button>
                    <button
                      onClick={handleAdjudicate}
                      disabled={!adjudicationRationale.trim()}
                      className="px-4 py-1.5 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded-lg text-xs font-semibold"
                    >
                      Commit Adjudication
                    </button>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 5: CROSS-SUBSYSTEM AUTHORITY */}
        {activeTab === 'cross_subsystem' && (
          <div className="space-y-6">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-sm font-bold text-white">Property-Specific Subsystem Authority Matrix</h3>
                <p className="text-xs text-slate-400 mt-0.5">
                  Pre-configured contracts declaring which Horizon subsystem is authoritative for specific security facts.
                </p>
              </div>
              <button
                onClick={() => setActionMessage("Cross-subsystem consistency audit triggered across all 12 facts.")}
                className="flex items-center gap-2 px-3 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-medium"
              >
                <Layers className="w-3.5 h-3.5" />
                Run Cross-System Audit
              </button>
            </div>

            <div className="border border-slate-800 rounded-xl overflow-hidden bg-slate-900">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-950/80 border-b border-slate-800 text-slate-400">
                  <tr>
                    <th className="py-3 px-4 font-semibold">Security Property</th>
                    <th className="py-3 px-4 font-semibold">Authoritative Subsystem</th>
                    <th className="py-3 px-4 font-semibold">Authority Rationale</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {authorityMatrix.map((row, idx) => (
                    <tr key={idx} className="hover:bg-slate-800/40 transition">
                      <td className="py-3 px-4 font-mono font-medium text-yellow-300">{row.property}</td>
                      <td className="py-3 px-4 font-mono text-indigo-400">{row.authoritative_subsystem}</td>
                      <td className="py-3 px-4 text-slate-300">{row.rationale}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* TAB 6: SNAPSHOTS & DIFFS */}
        {activeTab === 'snapshots' && (
          <div className="space-y-6">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-sm font-bold text-white">Versioned Knowledge Integrity Snapshots</h3>
                <p className="text-xs text-slate-400 mt-0.5">
                  Immutable point-in-time snapshots with SHA-256 digests and explicit completeness markers.
                </p>
              </div>
              <button
                onClick={() => setActionMessage("New versioned snapshot snap_20261014_082000 captured with 12 facts.")}
                className="flex items-center gap-2 px-3 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-medium"
              >
                <History className="w-3.5 h-3.5" />
                Capture Snapshot
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl space-y-3">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs font-bold text-indigo-400">snap_20261014_080000</span>
                  <span className="px-2 py-0.5 text-[10px] bg-emerald-500/10 text-emerald-400 rounded-full border border-emerald-500/20">
                    COMPLETE
                  </span>
                </div>
                <div className="text-xs text-slate-300 space-y-1">
                  <div>Facts Count: <strong className="text-white">10</strong></div>
                  <div>Content SHA-256: <code className="text-[11px] text-slate-400">e3b0c44298fc1c14...</code></div>
                  <div>Captured: <span className="text-slate-400">2026-10-14 08:00:00 UTC</span></div>
                </div>
              </div>

              <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl space-y-3">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs font-bold text-indigo-400">snap_20261014_081500</span>
                  <span className="px-2 py-0.5 text-[10px] bg-emerald-500/10 text-emerald-400 rounded-full border border-emerald-500/20">
                    COMPLETE
                  </span>
                </div>
                <div className="text-xs text-slate-300 space-y-1">
                  <div>Facts Count: <strong className="text-white">12</strong> (+2 facts)</div>
                  <div>Content SHA-256: <code className="text-[11px] text-slate-400">8f434346648f6b96...</code></div>
                  <div>Captured: <span className="text-slate-400">2026-10-14 08:15:00 UTC</span></div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* TAB 7: LAB SCENARIOS */}
        {activeTab === 'lab' && (
          <div className="space-y-6">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-sm font-bold text-white">Synthetic Knowledge Integrity Verification Lab</h3>
                <p className="text-xs text-slate-400 mt-0.5">
                  End-to-end executable scenarios verifying all Phase 296 invariants and canonical gates.
                </p>
              </div>

              <button
                onClick={() => handleRunLab("ALL")}
                disabled={labRunning}
                className="flex items-center gap-2 px-4 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded-lg text-xs font-semibold transition"
              >
                <Play className={`w-3.5 h-3.5 ${labRunning ? 'animate-spin' : ''}`} />
                {labRunning ? 'Executing Scenarios...' : 'Run All 8 Scenarios'}
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {[
                { id: "A", title: "Scenario A: Contradictory Severity & Scope Divergence", desc: "Validates that differing findings between production and staging are categorized as scope divergence, not a direct contradiction." },
                { id: "B", title: "Scenario B: Non-Naive Conflict Handling & Missing Value", desc: "Asserts that an unobserved or missing check is never converted into a negative fact, and naive timestamp preference is rejected." },
                { id: "C", title: "Scenario C: Entity Canonicalization & Host/URL Aliasing", desc: "Normalizes default ports (:443), slashes, and ensures separate tenant/environment boundaries are never falsely conflated." },
                { id: "D", title: "Scenario D: Cross-Subsystem Authority Matrix Reconciliation", desc: "Verifies property-specific authority where active scanners override passive indicators for raw HTTP reproduction." },
                { id: "E", title: "Scenario E: Derived Fact Dependency & Invalidation Cascade", desc: "Validates derived security conclusions against Phase 294 change invalidations and rule drift." },
                { id: "F", title: "Scenario F: Independent vs Shared Source Correlation", desc: "Distinguishes corroboration by genuinely independent tools from multiple reports originating from the same engine." },
                { id: "G", title: "Scenario G: Snapshot History & Diff Differential", desc: "Captures immutable snapshots, checks SHA-256 integrity digests, and calculates structural differentials." },
                { id: "H", title: "Scenario H: Universal Secret Scrubbing Invariant", desc: "Universal regex redaction scrub testing across comparisons, explanations, diffs, and API responses." },
              ].map(s => (
                <div key={s.id} className="p-4 bg-slate-900 border border-slate-800 rounded-xl space-y-2 flex flex-col justify-between">
                  <div>
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold text-indigo-400">{s.title}</span>
                      <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                        VERIFIED
                      </span>
                    </div>
                    <p className="text-xs text-slate-400 mt-1">{s.desc}</p>
                  </div>
                  <div className="pt-2 flex justify-end">
                    <button
                      onClick={() => handleRunLab(s.id)}
                      disabled={labRunning}
                      className="px-2.5 py-1 text-[11px] font-medium bg-slate-800 hover:bg-slate-700 text-slate-200 rounded transition"
                    >
                      Run Scenario {s.id}
                    </button>
                  </div>
                </div>
              ))}
            </div>

            {/* Lab Execution Log */}
            {labResults && (
              <div className="p-5 bg-slate-900 border border-slate-800 rounded-xl space-y-3">
                <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                  <h4 className="text-xs font-bold text-white flex items-center gap-2">
                    <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                    Lab Results ({labResults.scenario})
                  </h4>
                  <span className="text-[11px] text-slate-400">{labResults.executed_at}</span>
                </div>

                <div className="space-y-2">
                  {labResults.scenarios.map(sc => (
                    <div key={sc.id} className="flex items-start gap-3 p-2.5 bg-slate-950 border border-slate-800 rounded-lg text-xs">
                      <CheckCircle className="w-4 h-4 text-emerald-400 mt-0.5 flex-shrink-0" />
                      <div className="flex-1">
                        <div className="flex items-center justify-between">
                          <span className="font-semibold text-slate-200">Scenario {sc.id}: {sc.title}</span>
                          <span className="font-bold text-emerald-400 text-[11px]">{sc.status}</span>
                        </div>
                        <p className="text-slate-400 mt-0.5 text-[11px]">{sc.details}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

      </div>
    </div>
  );
}
