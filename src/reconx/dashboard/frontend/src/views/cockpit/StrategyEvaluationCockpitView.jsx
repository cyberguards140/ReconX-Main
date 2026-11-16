import React, { useState } from 'react';
import {
  Activity,
  AlertOctagon,
  AlertTriangle,
  ArrowRight,
  BarChart2,
  CheckCircle,
  Clock,
  Cpu,
  Database,
  ExternalLink,
  Eye,
  FileText,
  Filter,
  GitBranch,
  GitCommit,
  Hash,
  Layers,
  Lock,
  Network,
  RefreshCw,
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

export default function StrategyEvaluationCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('evaluations'); // 'evaluations', 'comparisons', 'selections', 'predictions', 'attributions', 'profiles'
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedEvaluation, setSelectedEvaluation] = useState(null);
  const [selectedShortlist, setSelectedShortlist] = useState(null);
  const [selectedAttribution, setSelectedAttribution] = useState(null);

  // Stats KPI
  const [stats] = useState({
    evaluationsCount: 18,
    eligibleCount: 13,
    ineligibleCount: 5,
    comparisonsCount: 12,
    redundanciesDetected: 4,
    shortlistsCount: 3,
    predictionsLocked: 6,
    attributionsCount: 8,
    learnedProfilesCount: 5,
    offlineRequestsBudget: 0,
    maxAllowedBudget: 5,
  });

  // Mock Evaluations
  const [evaluations] = useState([
    {
      evaluation_id: 'eval_auth_01',
      candidate_strategy_id: 'strat-auth-bypass-01',
      source_pattern_id: 'PAT-AUTH-001',
      template_version: '1.2.0',
      target_host: 'api.target.local',
      target_scope_id: 'SCOPE-LAB-01',
      hypothesis: 'Exposes unauthenticated admin debug route via missing Authorization header validation',
      eligibility_state: 'ELIGIBLE',
      composite_utility_score: 0.88,
      expected_info_gain: 0.85,
      estimated_request_cost: 2,
      dimension_scores: {
        hypothesis_relevance: { score: 0.95, rating: 'HIGH', rationale: 'Direct keyword and endpoint token match' },
        discriminating_power: { score: 0.90, rating: 'HIGH', rationale: 'Both supporting (200 JSON) and refuting (401) defined' },
        evidence_quality: { score: 0.85, rating: 'HIGH', rationale: 'Verified 2 sha256 evidence hashes' },
        coverage_contribution: { score: 0.90, rating: 'HIGH', rationale: 'Addresses unresolved gap gap:PAT-AUTH-001' },
        operational_cost: { score: 0.84, rating: 'HIGH', rationale: 'Bounded to 2 requests' },
        risk_and_disruption: { score: 1.00, rating: 'HIGH', rationale: 'Strictly read-only safe operation' },
        historical_reliability: { score: 0.83, rating: 'HIGH', rationale: 'Calibrated from 4 verified cases in microservice-api' },
      },
      content_digest: 'sha256:d8ee1e833a61f00b215a5a948736be03417707296f88219460298a0028a011ef',
    },
    {
      evaluation_id: 'eval_idor_01',
      candidate_strategy_id: 'strat-idor-profile-01',
      source_pattern_id: 'PAT-IDOR-001',
      template_version: '1.0.0',
      target_host: 'api.target.local',
      target_scope_id: 'SCOPE-LAB-01',
      hypothesis: 'User object reference lacks tenant authorization check on sequential identifiers',
      eligibility_state: 'ELIGIBLE',
      composite_utility_score: 0.82,
      expected_info_gain: 0.80,
      estimated_request_cost: 2,
      dimension_scores: {
        hypothesis_relevance: { score: 0.90, rating: 'HIGH', rationale: 'Matches tenant access hypothesis' },
        discriminating_power: { score: 0.85, rating: 'HIGH', rationale: 'Contradicting observation defined' },
        evidence_quality: { score: 0.80, rating: 'HIGH', rationale: '1 verified provenance hash' },
        coverage_contribution: { score: 0.85, rating: 'HIGH', rationale: 'Addresses IDOR coverage gap' },
        operational_cost: { score: 0.84, rating: 'HIGH', rationale: '2 requests' },
        risk_and_disruption: { score: 1.00, rating: 'HIGH', rationale: 'Read-only parameter query' },
        historical_reliability: { score: 0.75, rating: 'MEDIUM', rationale: 'Calibrated from 3 cases' },
      },
      content_digest: 'sha256:4a8c9823f001928bcdea10928471203984128938472918239084120938401928',
    },
    {
      evaluation_id: 'eval_idor_dup',
      candidate_strategy_id: 'strat-idor-profile-clone',
      source_pattern_id: 'PAT-IDOR-001',
      template_version: '1.0.0',
      target_host: 'api.target.local',
      target_scope_id: 'SCOPE-LAB-01',
      hypothesis: 'Sequential IDOR parameter exposure on user profile',
      eligibility_state: 'ELIGIBLE',
      composite_utility_score: 0.68,
      expected_info_gain: 0.60,
      estimated_request_cost: 4,
      dimension_scores: {
        hypothesis_relevance: { score: 0.85, rating: 'HIGH', rationale: 'Duplicate hypothesis' },
        discriminating_power: { score: 0.50, rating: 'MEDIUM', rationale: 'Lacks refuting signals' },
        operational_cost: { score: 0.68, rating: 'MEDIUM', rationale: 'Costs 4 requests' },
      },
      content_digest: 'sha256:7721ab9283749102837401928374019283740192837401928374019283740192',
    },
    {
      evaluation_id: 'eval_sqli_blocked',
      candidate_strategy_id: 'strat-sqli-01',
      source_pattern_id: 'PAT-SQLI-001',
      template_version: '1.0.0',
      target_host: 'api.target.local',
      target_scope_id: 'SCOPE-LAB-01',
      hypothesis: 'Time-based SQL injection in search filter',
      eligibility_state: 'INELIGIBLE',
      composite_utility_score: null,
      expected_info_gain: null,
      estimated_request_cost: 2,
      dimension_scores: {},
      eligibility_reasons: ["Source pattern is CONTRADICTED by target framework database abstraction layer"],
      content_digest: 'sha256:0000000000000000000000000000000000000000000000000000000000000000',
    },
  ]);

  // Mock Comparisons
  const [comparisons] = useState([
    {
      comparison_id: 'comp_01',
      strategy_a_id: 'strat-idor-profile-01',
      strategy_b_id: 'strat-idor-profile-clone',
      relationship: 'REDUNDANT_WITH',
      overlap_ratio: 0.88,
      preferable_strategy_id: 'strat-idor-profile-01',
      cost_delta: -2,
      utility_delta: 0.14,
      selection_rationale: "Preferred 'strat-idor-profile-01' over redundant 'strat-idor-profile-clone' due to lower operational request cost (2 vs 4) and superior discriminating power (0.85 vs 0.50)",
      tradeoffs: [
        "Request budget cost delta: 'strat-idor-profile-01' uses 2 fewer requests",
        "Discriminating power: 'strat-idor-profile-01' includes verified refuting signals",
      ],
    },
    {
      comparison_id: 'comp_02',
      strategy_a_id: 'strat-auth-bypass-01',
      strategy_b_id: 'strat-idor-profile-01',
      relationship: 'COMPLEMENTARY_TO',
      overlap_ratio: 0.35,
      preferable_strategy_id: null,
      cost_delta: 0,
      utility_delta: 0.06,
      selection_rationale: "Strategies test complementary facets: auth header validation vs object authorization",
      tradeoffs: [
        "Utility delta: 'strat-auth-bypass-01' has slightly higher expected info gain",
      ],
    },
  ]);

  // Mock Selections
  const [selections] = useState([
    {
      selection_id: 'sel_target_local_01',
      investigation_id: 'inv-target-local-api',
      target_host: 'api.target.local',
      target_scope_id: 'SCOPE-LAB-01',
      status: 'RECOMMENDED',
      selected_candidate_ids: ['strat-auth-bypass-01', 'strat-idor-profile-01'],
      total_estimated_budget: 4,
      recommends_execution_permission: false,
      selection_rationale: {
        'strat-auth-bypass-01': 'Selected: Composite utility 0.88, request budget 2. Addresses unauthenticated debug endpoint.',
        'strat-idor-profile-01': 'Selected: Composite utility 0.82, request budget 2. Non-redundant tenant authorization test.',
      },
      exclusion_rationale: {
        'strat-idor-profile-clone': "Excluded as redundant with 'strat-idor-profile-01': Inferior cost efficiency and discriminating power.",
        'strat-sqli-01': "Ineligible (INELIGIBLE): Source pattern is CONTRADICTED by target framework database abstraction layer.",
      },
      unresolved_coverage_gaps_addressed: ['gap:PAT-AUTH-001', 'gap:PAT-IDOR-001'],
      remaining_uncertainties: ['Rate limiting behavior unverified under burst probes'],
      content_digest: 'sha256:9182374918237491823749182374918237491823749182374918237491823749',
    },
  ]);

  // Mock Predictions
  const [predictions] = useState([
    {
      prediction_id: 'pred_auth_01',
      selection_id: 'sel_target_local_01',
      candidate_strategy_id: 'strat-auth-bypass-01',
      target_host: 'api.target.local',
      predicted_supporting_signals: ['HTTP 200 with admin debug dashboard JSON payload'],
      predicted_refuting_signals: ['HTTP 401 Unauthorized redirect to login page'],
      expected_resource_cost: 2,
      locked_prior_to_execution: true,
      content_digest: 'sha256:dd9dc5df67b8039c04425a88a6fd060859565bff537904ca7ada699d36a26b12',
    },
  ]);

  // Mock Attributions
  const [attributions] = useState([
    {
      attribution_id: 'attr_auth_01',
      prediction_id: 'pred_auth_01',
      candidate_strategy_id: 'strat-auth-bypass-01',
      task_id: 'task-auth-exec-001',
      target_host: 'api.target.local',
      execution_status: 'COMPLETED',
      observational_outcome: 'SUPPORTS_HYPOTHESIS',
      prediction_matched: true,
      observed_signals: ['Received HTTP 200 with admin debug dashboard JSON payload'],
      detected_confounders: [],
      attribution_status: 'DIRECT_ATTRIBUTION',
      confidence_score: 0.90,
      eligible_for_learning: true,
      attribution_rationale: 'Observed signals directly matched 1 predicted supporting criterion without environmental interference.',
    },
    {
      attribution_id: 'attr_waf_confounded',
      prediction_id: 'pred_auth_01',
      candidate_strategy_id: 'strat-auth-bypass-01',
      task_id: 'task-auth-waf-002',
      target_host: 'api.target.local',
      execution_status: 'COMPLETED',
      observational_outcome: 'INCONCLUSIVE',
      prediction_matched: null,
      observed_signals: ['HTTP 429 Too Many Requests from edge rate limiter'],
      detected_confounders: ['Environmental interference: 429 Too Many Requests'],
      attribution_status: 'CONFOUNDED_ATTRIBUTION',
      confidence_score: 0.20,
      eligible_for_learning: false,
      attribution_rationale: 'Identified 1 confounder(s). Environmental interference prevents reliable attribution to strategy design.',
    },
  ]);

  // Mock Learned Profiles
  const [profiles] = useState([
    {
      profile_id: 'prof_auth_01',
      strategy_template_id: 'strat-auth-bypass-01',
      context_archetype: 'microservice-api',
      sample_size: 4,
      reproducible_executions_count: 4,
      successful_discriminations_count: 4,
      contradicted_outcomes_count: 0,
      historical_reliability_score: 0.833,
      is_stale: false,
      policy_version: '1.0.0',
    },
    {
      profile_id: 'prof_idor_01',
      strategy_template_id: 'strat-idor-profile-01',
      context_archetype: 'microservice-api',
      sample_size: 3,
      reproducible_executions_count: 3,
      successful_discriminations_count: 2,
      contradicted_outcomes_count: 1,
      historical_reliability_score: 0.600,
      is_stale: false,
      policy_version: '1.0.0',
    },
  ]);

  return (
    <div style={{ padding: '24px', backgroundColor: '#0b1120', minHeight: '100vh', color: '#f8fafc', fontFamily: 'Inter, sans-serif' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
            <span style={{ fontSize: '11px', fontWeight: 'bold', textTransform: 'uppercase', letterSpacing: '0.05em', color: '#38bdf8', backgroundColor: 'rgba(56, 189, 248, 0.1)', padding: '2px 8px', borderRadius: '4px' }}>
              Stage 347 Engine
            </span>
            <span style={{ fontSize: '11px', fontWeight: 'bold', color: '#10b981', backgroundColor: 'rgba(16, 185, 129, 0.1)', padding: '2px 8px', borderRadius: '4px' }}>
              HZN-347-SAFE-EVALUATION
            </span>
          </div>
          <h1 style={{ fontSize: '24px', fontWeight: 'bold', color: '#ffffff', margin: 0 }}>
            Adaptive Validation Strategy Evaluation & Selection
          </h1>
          <p style={{ fontSize: '13px', color: '#94a3b8', margin: '4px 0 0 0' }}>
            Evidence-driven utility evaluation, redundancy elimination, constrained shortlist selection, and conservative attribution.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
          <div style={{ textAlign: 'right' }}>
            <div style={{ fontSize: '11px', color: '#64748b' }}>OFFLINE NETWORK BUDGET</div>
            <div style={{ fontSize: '13px', fontWeight: 'bold', color: '#10b981' }}>
              {stats.offlineRequestsBudget} / {stats.offlineRequestsBudget} REQS (STRICT 0)
            </div>
          </div>
          <div style={{ height: '24px', width: '1px', backgroundColor: '#334155' }} />
          <div style={{ textAlign: 'right' }}>
            <div style={{ fontSize: '11px', color: '#64748b' }}>BUDGET CEILING</div>
            <div style={{ fontSize: '13px', fontWeight: 'bold', color: '#38bdf8' }}>
              &le; {stats.maxAllowedBudget} REQS / SHORTLIST
            </div>
          </div>
        </div>
      </div>

      {/* Governance & Safety Banner */}
      <div style={{ backgroundColor: 'rgba(15, 23, 42, 0.8)', border: '1px solid rgba(56, 189, 248, 0.2)', borderRadius: '8px', padding: '12px 16px', marginBottom: '20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <ShieldAlert size={20} color="#38bdf8" />
          <div style={{ fontSize: '12px', color: '#cbd5e1' }}>
            <span style={{ fontWeight: 'bold', color: '#38bdf8' }}>Safety Governance Invariant:</span> Strategy evaluation and shortlist recommendations do <span style={{ fontWeight: 'bold', color: '#ef4444' }}>NOT</span> constitute execution permission. Planning and execution privileges remain strictly segregated. Zero target substitution enforced.
          </div>
        </div>
        <div style={{ display: 'flex', gap: '8px' }}>
          <span style={{ fontSize: '11px', padding: '3px 8px', borderRadius: '4px', backgroundColor: '#1e293b', color: '#94a3b8', border: '1px solid #334155' }}>
            Read-Only Required
          </span>
          <span style={{ fontSize: '11px', padding: '3px 8px', borderRadius: '4px', backgroundColor: '#1e293b', color: '#94a3b8', border: '1px solid #334155' }}>
            SHA-256 Provenance
          </span>
        </div>
      </div>

      {/* KPI Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: '16px', marginBottom: '24px' }}>
        <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
            <span style={{ fontSize: '12px', color: '#94a3b8' }}>Evaluated Candidates</span>
            <FileText size={16} color="#38bdf8" />
          </div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#ffffff' }}>{stats.evaluationsCount}</div>
          <div style={{ fontSize: '11px', color: '#10b981', marginTop: '4px' }}>{stats.eligibleCount} Eligible &bull; {stats.ineligibleCount} Ineligible</div>
        </div>

        <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
            <span style={{ fontSize: '12px', color: '#94a3b8' }}>Redundancies Filtered</span>
            <Scale size={16} color="#f59e0b" />
          </div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#ffffff' }}>{stats.redundanciesDetected}</div>
          <div style={{ fontSize: '11px', color: '#f59e0b', marginTop: '4px' }}>{stats.comparisonsCount} Pairwise Comparisons</div>
        </div>

        <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
            <span style={{ fontSize: '12px', color: '#94a3b8' }}>Recommended Shortlists</span>
            <Sliders size={16} color="#10b981" />
          </div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#ffffff' }}>{stats.shortlistsCount}</div>
          <div style={{ fontSize: '11px', color: '#10b981', marginTop: '4px' }}>Budget Capped (&le; 5 reqs)</div>
        </div>

        <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
            <span style={{ fontSize: '12px', color: '#94a3b8' }}>Predictions Locked</span>
            <Lock size={16} color="#a855f7" />
          </div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#ffffff' }}>{stats.predictionsLocked}</div>
          <div style={{ fontSize: '11px', color: '#a855f7', marginTop: '4px' }}>Pre-Execution Locked Digits</div>
        </div>

        <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
            <span style={{ fontSize: '12px', color: '#94a3b8' }}>Learned Profiles</span>
            <TrendingUp size={16} color="#06b6d4" />
          </div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#ffffff' }}>{stats.learnedProfilesCount}</div>
          <div style={{ fontSize: '11px', color: '#06b6d4', marginTop: '4px' }}>{stats.attributionsCount} Verified Attributions</div>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ borderBottom: '1px solid #334155', display: 'flex', gap: '8px', marginBottom: '20px' }}>
        {[
          { id: 'evaluations', label: 'Utility Evaluations', icon: FileText, count: evaluations.length },
          { id: 'comparisons', label: 'Pairwise Comparisons', icon: Scale, count: comparisons.length },
          { id: 'selections', label: 'Constrained Shortlists', icon: Sliders, count: selections.length },
          { id: 'predictions', label: 'Locked Predictions', icon: Lock, count: predictions.length },
          { id: 'attributions', label: 'Conservative Attributions', icon: ShieldCheck, count: attributions.length },
          { id: 'profiles', label: 'Learned Profiles', icon: TrendingUp, count: profiles.length },
        ].map(t => {
          const Icon = t.icon;
          const isSelected = activeTab === t.id;
          return (
            <button
              key={t.id}
              onClick={() => setActiveTab(t.id)}
              style={{
                backgroundColor: 'transparent',
                border: 'none',
                borderBottom: isSelected ? '2px solid #38bdf8' : '2px solid transparent',
                padding: '10px 16px',
                color: isSelected ? '#38bdf8' : '#94a3b8',
                fontSize: '13px',
                fontWeight: isSelected ? 'bold' : 'normal',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
              }}
            >
              <Icon size={16} />
              {t.label}
              <span style={{ fontSize: '11px', backgroundColor: isSelected ? 'rgba(56, 189, 248, 0.2)' : '#1e293b', padding: '1px 6px', borderRadius: '10px' }}>
                {t.count}
              </span>
            </button>
          );
        })}
      </div>

      {/* Tab 1: Evaluations */}
      {activeTab === 'evaluations' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 1.8fr', gap: '20px' }}>
          <div>
            <div style={{ marginBottom: '12px', display: 'flex', gap: '8px' }}>
              <div style={{ position: 'relative', flex: 1 }}>
                <Search size={14} style={{ position: 'absolute', left: '10px', top: '10px', color: '#64748b' }} />
                <input
                  type="text"
                  placeholder="Filter candidate strategies..."
                  value={searchQuery}
                  onChange={e => setSearchQuery(e.target.value)}
                  style={{
                    width: '100%',
                    backgroundColor: '#1e293b',
                    border: '1px solid #334155',
                    borderRadius: '6px',
                    padding: '8px 10px 8px 32px',
                    color: '#ffffff',
                    fontSize: '12px',
                  }}
                />
              </div>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {evaluations
                .filter(e => !searchQuery || e.candidate_strategy_id.toLowerCase().includes(searchQuery.toLowerCase()) || e.hypothesis.toLowerCase().includes(searchQuery.toLowerCase()))
                .map(ev => {
                  const isSelected = selectedEvaluation?.evaluation_id === ev.evaluation_id;
                  const isEligible = ev.eligibility_state === 'ELIGIBLE';
                  return (
                    <div
                      key={ev.evaluation_id}
                      onClick={() => setSelectedEvaluation(ev)}
                      style={{
                        backgroundColor: isSelected ? '#1e293b' : '#0f172a',
                        border: isSelected ? '1px solid #38bdf8' : '1px solid #1e293b',
                        borderRadius: '6px',
                        padding: '14px',
                        cursor: 'pointer',
                        transition: 'all 0.15s ease',
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '6px' }}>
                        <span style={{ fontSize: '13px', fontWeight: 'bold', color: '#ffffff' }}>
                          {ev.candidate_strategy_id}
                        </span>
                        <span style={{
                          fontSize: '11px',
                          fontWeight: 'bold',
                          padding: '2px 6px',
                          borderRadius: '4px',
                          backgroundColor: isEligible ? 'rgba(16, 185, 129, 0.1)' : 'rgba(239, 68, 68, 0.1)',
                          color: isEligible ? '#10b981' : '#ef4444',
                        }}>
                          {ev.eligibility_state}
                        </span>
                      </div>
                      <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '10px', lineHeight: '1.4' }}>
                        {ev.hypothesis}
                      </div>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '11px', color: '#64748b' }}>
                        <span>Target: {ev.target_host}</span>
                        {isEligible ? (
                          <span style={{ color: '#38bdf8', fontWeight: 'bold' }}>Utility: {ev.composite_utility_score} &bull; Budget: {ev.estimated_request_cost} req</span>
                        ) : (
                          <span style={{ color: '#ef4444' }}>Ineligible</span>
                        )}
                      </div>
                    </div>
                  );
                })}
            </div>
          </div>

          {/* Details Pane */}
          <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '20px' }}>
            {selectedEvaluation ? (
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '16px' }}>
                  <div>
                    <span style={{ fontSize: '11px', color: '#64748b', textTransform: 'uppercase' }}>Strategy Candidate Detail</span>
                    <h2 style={{ fontSize: '18px', fontWeight: 'bold', color: '#ffffff', margin: '2px 0 0 0' }}>
                      {selectedEvaluation.candidate_strategy_id}
                    </h2>
                  </div>
                  <div style={{ textAlign: 'right' }}>
                    <div style={{ fontSize: '11px', color: '#94a3b8' }}>COMPOSITE UTILITY</div>
                    <div style={{ fontSize: '20px', fontWeight: 'bold', color: selectedEvaluation.composite_utility_score ? '#38bdf8' : '#ef4444' }}>
                      {selectedEvaluation.composite_utility_score !== null ? selectedEvaluation.composite_utility_score : 'N/A'}
                    </div>
                  </div>
                </div>

                <div style={{ backgroundColor: '#0f172a', padding: '12px', borderRadius: '6px', marginBottom: '16px' }}>
                  <div style={{ fontSize: '11px', color: '#64748b', marginBottom: '4px' }}>INVESTIGATION HYPOTHESIS</div>
                  <div style={{ fontSize: '13px', color: '#e2e8f0' }}>{selectedEvaluation.hypothesis}</div>
                </div>

                {selectedEvaluation.eligibility_reasons && selectedEvaluation.eligibility_reasons.length > 0 && (
                  <div style={{ backgroundColor: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.3)', padding: '12px', borderRadius: '6px', marginBottom: '16px' }}>
                    <div style={{ fontSize: '11px', fontWeight: 'bold', color: '#ef4444', marginBottom: '4px' }}>ELIGIBILITY BLOCKING RULES</div>
                    <ul style={{ margin: 0, paddingLeft: '18px', fontSize: '12px', color: '#fca5a5' }}>
                      {selectedEvaluation.eligibility_reasons.map((r, i) => <li key={i}>{r}</li>)}
                    </ul>
                  </div>
                )}

                <div style={{ marginBottom: '16px' }}>
                  <div style={{ fontSize: '12px', fontWeight: 'bold', color: '#94a3b8', marginBottom: '8px' }}>
                    11-DIMENSIONAL TRANSPARENT UTILITY SCORES
                  </div>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                    {Object.entries(selectedEvaluation.dimension_scores).map(([dim, val]) => (
                      <div key={dim} style={{ backgroundColor: '#0f172a', padding: '8px 12px', borderRadius: '4px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <div>
                          <div style={{ fontSize: '12px', fontWeight: 'bold', color: '#ffffff', textTransform: 'capitalize' }}>
                            {dim.replace(/_/g, ' ')}
                          </div>
                          <div style={{ fontSize: '11px', color: '#64748b' }}>{val.rationale}</div>
                        </div>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                          <span style={{ fontSize: '11px', fontWeight: 'bold', color: val.rating === 'HIGH' ? '#10b981' : (val.rating === 'MEDIUM' ? '#f59e0b' : '#94a3b8') }}>
                            {val.rating}
                          </span>
                          <span style={{ fontSize: '13px', fontWeight: 'bold', color: '#38bdf8' }}>
                            {val.score}
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                <div style={{ fontSize: '11px', color: '#64748b', wordBreak: 'break-all' }}>
                  <span style={{ fontWeight: 'bold' }}>Cryptographic Digest:</span> {selectedEvaluation.content_digest}
                </div>
              </div>
            ) : (
              <div style={{ textAlign: 'center', padding: '60px 20px', color: '#64748b' }}>
                <FileText size={40} style={{ margin: '0 auto 12px auto', opacity: 0.5 }} />
                <div>Select an evaluation from the list to inspect transparent dimension metrics</div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab 2: Comparisons */}
      {activeTab === 'comparisons' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {comparisons.map(comp => (
            <div key={comp.comparison_id} style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                  <span style={{ fontSize: '14px', fontWeight: 'bold', color: '#38bdf8' }}>{comp.strategy_a_id}</span>
                  <span style={{ fontSize: '11px', color: '#64748b' }}>VS</span>
                  <span style={{ fontSize: '14px', fontWeight: 'bold', color: '#94a3b8' }}>{comp.strategy_b_id}</span>
                </div>
                <span style={{
                  fontSize: '11px',
                  fontWeight: 'bold',
                  padding: '3px 8px',
                  borderRadius: '4px',
                  backgroundColor: comp.relationship === 'REDUNDANT_WITH' ? 'rgba(245, 158, 11, 0.1)' : 'rgba(56, 189, 248, 0.1)',
                  color: comp.relationship === 'REDUNDANT_WITH' ? '#f59e0b' : '#38bdf8',
                }}>
                  {comp.relationship}
                </span>
              </div>
              <div style={{ backgroundColor: '#0f172a', padding: '10px 14px', borderRadius: '6px', marginBottom: '12px', fontSize: '12px', color: '#cbd5e1' }}>
                <span style={{ fontWeight: 'bold', color: '#f59e0b' }}>Preference & Rationale: </span>
                {comp.selection_rationale}
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '11px', color: '#64748b' }}>
                <span>Overlap Ratio: {(comp.overlap_ratio * 100).toFixed(0)}%</span>
                <span>Utility Delta: {comp.utility_delta > 0 ? `+${comp.utility_delta}` : comp.utility_delta}</span>
                <span>Request Cost Delta: {comp.cost_delta} reqs</span>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Tab 3: Selections */}
      {activeTab === 'selections' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {selections.map(sel => (
            <div key={sel.selection_id} style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '20px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '16px' }}>
                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <span style={{ fontSize: '11px', fontWeight: 'bold', color: '#10b981', backgroundColor: 'rgba(16, 185, 129, 0.1)', padding: '2px 6px', borderRadius: '4px' }}>
                      {sel.status}
                    </span>
                    <h3 style={{ fontSize: '16px', fontWeight: 'bold', color: '#ffffff', margin: 0 }}>
                      {sel.selection_id}
                    </h3>
                  </div>
                  <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '4px' }}>
                    Target: {sel.target_host} &bull; Investigation: {sel.investigation_id}
                  </div>
                </div>
                <div style={{ textAlign: 'right' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>TOTAL REQUEST BUDGET</div>
                  <div style={{ fontSize: '18px', fontWeight: 'bold', color: sel.total_estimated_budget <= 5 ? '#10b981' : '#ef4444' }}>
                    {sel.total_estimated_budget} / 5 REQS
                  </div>
                </div>
              </div>

              <div style={{ marginBottom: '16px' }}>
                <div style={{ fontSize: '12px', fontWeight: 'bold', color: '#94a3b8', marginBottom: '8px' }}>
                  RECOMMENDED SHORTLIST ({sel.selected_candidate_ids.length} Candidates)
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  {sel.selected_candidate_ids.map(cid => (
                    <div key={cid} style={{ backgroundColor: '#0f172a', padding: '10px 14px', borderRadius: '6px', borderLeft: '3px solid #10b981' }}>
                      <div style={{ fontSize: '13px', fontWeight: 'bold', color: '#ffffff' }}>{cid}</div>
                      <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '2px' }}>{sel.selection_rationale[cid]}</div>
                    </div>
                  ))}
                </div>
              </div>

              <div>
                <div style={{ fontSize: '12px', fontWeight: 'bold', color: '#94a3b8', marginBottom: '8px' }}>
                  EXCLUSION RATIONALE
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  {Object.entries(sel.exclusion_rationale).map(([cid, reason]) => (
                    <div key={cid} style={{ fontSize: '11px', color: '#64748b', backgroundColor: '#0f172a', padding: '6px 10px', borderRadius: '4px' }}>
                      <span style={{ fontWeight: 'bold', color: '#94a3b8' }}>{cid}: </span>
                      {reason}
                    </div>
                  ))}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Tab 4: Predictions */}
      {activeTab === 'predictions' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {predictions.map(pred => (
            <div key={pred.prediction_id} style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                <div>
                  <div style={{ fontSize: '14px', fontWeight: 'bold', color: '#ffffff' }}>{pred.candidate_strategy_id}</div>
                  <div style={{ fontSize: '11px', color: '#64748b' }}>Prediction ID: {pred.prediction_id}</div>
                </div>
                <span style={{ fontSize: '11px', fontWeight: 'bold', color: '#a855f7', backgroundColor: 'rgba(168, 85, 247, 0.1)', padding: '2px 8px', borderRadius: '4px' }}>
                  LOCKED SNAPSHOT
                </span>
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', marginBottom: '12px' }}>
                <div style={{ backgroundColor: '#0f172a', padding: '10px', borderRadius: '6px' }}>
                  <div style={{ fontSize: '11px', fontWeight: 'bold', color: '#10b981', marginBottom: '4px' }}>PREDICTED SUPPORTING SIGNALS</div>
                  {pred.predicted_supporting_signals.map((s, i) => <div key={i} style={{ fontSize: '11px', color: '#cbd5e1' }}>&bull; {s}</div>)}
                </div>
                <div style={{ backgroundColor: '#0f172a', padding: '10px', borderRadius: '6px' }}>
                  <div style={{ fontSize: '11px', fontWeight: 'bold', color: '#ef4444', marginBottom: '4px' }}>PREDICTED REFUTING SIGNALS</div>
                  {pred.predicted_refuting_signals.map((s, i) => <div key={i} style={{ fontSize: '11px', color: '#cbd5e1' }}>&bull; {s}</div>)}
                </div>
              </div>
              <div style={{ fontSize: '11px', color: '#64748b', wordBreak: 'break-all' }}>
                SHA-256 Digest: {pred.content_digest}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Tab 5: Attributions */}
      {activeTab === 'attributions' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {attributions.map(attr => (
            <div key={attr.attribution_id} style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
                <div>
                  <span style={{ fontSize: '14px', fontWeight: 'bold', color: '#ffffff' }}>{attr.candidate_strategy_id}</span>
                  <span style={{ fontSize: '11px', color: '#64748b', marginLeft: '8px' }}>Task: {attr.task_id}</span>
                </div>
                <span style={{
                  fontSize: '11px',
                  fontWeight: 'bold',
                  padding: '2px 8px',
                  borderRadius: '4px',
                  backgroundColor: attr.attribution_status === 'DIRECT_ATTRIBUTION' ? 'rgba(16, 185, 129, 0.1)' : 'rgba(245, 158, 11, 0.1)',
                  color: attr.attribution_status === 'DIRECT_ATTRIBUTION' ? '#10b981' : '#f59e0b',
                }}>
                  {attr.attribution_status}
                </span>
              </div>
              <div style={{ fontSize: '12px', color: '#cbd5e1', marginBottom: '10px' }}>
                {attr.attribution_rationale}
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '11px', color: '#64748b' }}>
                <span>Outcome: {attr.observational_outcome}</span>
                <span>Confidence: {(attr.confidence_score * 100).toFixed(0)}%</span>
                <span style={{ color: attr.eligible_for_learning ? '#10b981' : '#ef4444' }}>
                  {attr.eligible_for_learning ? 'Eligible for Learning' : 'Ineligible for Learning'}
                </span>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Tab 6: Profiles */}
      {activeTab === 'profiles' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px' }}>
          {profiles.map(prof => (
            <div key={prof.profile_id} style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '12px' }}>
                <div>
                  <div style={{ fontSize: '14px', fontWeight: 'bold', color: '#ffffff' }}>{prof.strategy_template_id}</div>
                  <div style={{ fontSize: '11px', color: '#38bdf8' }}>Archetype: {prof.context_archetype}</div>
                </div>
                <div style={{ textAlign: 'right' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>RELIABILITY SCORE</div>
                  <div style={{ fontSize: '20px', fontWeight: 'bold', color: '#10b981' }}>
                    {prof.historical_reliability_score.toFixed(3)}
                  </div>
                </div>
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '8px', backgroundColor: '#0f172a', padding: '10px', borderRadius: '6px', textAlign: 'center', fontSize: '11px' }}>
                <div>
                  <div style={{ color: '#64748b' }}>Sample Size</div>
                  <div style={{ fontWeight: 'bold', color: '#ffffff', fontSize: '13px' }}>{prof.sample_size}</div>
                </div>
                <div>
                  <div style={{ color: '#64748b' }}>Successful</div>
                  <div style={{ fontWeight: 'bold', color: '#10b981', fontSize: '13px' }}>{prof.successful_discriminations_count}</div>
                </div>
                <div>
                  <div style={{ color: '#64748b' }}>Contradicted</div>
                  <div style={{ fontWeight: 'bold', color: '#ef4444', fontSize: '13px' }}>{prof.contradicted_outcomes_count}</div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
