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
  Pause,
  Play,
  RefreshCw,
  RotateCcw,
  Scale,
  Search,
  Share2,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Sliders,
  Terminal,
  TrendingUp,
  XCircle,
  Zap,
} from 'lucide-react';

export default function StrategySynthesisCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('templates'); // 'templates', 'drafts', 'reviews', 'integrations', 'audit'
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedTemplate, setSelectedTemplate] = useState(null);
  const [selectedDraft, setSelectedDraft] = useState(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [actionMessage, setActionMessage] = useState(null);

  // Stats KPI
  const [stats, setStats] = useState({
    templatesCount: 14,
    validatedTemplates: 11,
    staleTemplates: 2,
    invalidatedTemplates: 1,
    draftsCount: 9,
    approvedDrafts: 5,
    needsContextDrafts: 3,
    rejectedDrafts: 1,
    offlineRequestsBudget: 0,
    maxAllowedBudget: 5,
  });

  // Reusable Strategy Templates
  const [templates, setTemplates] = useState([
    {
      template_id: 'strat_tmpl_jwt_confusion_01',
      title: 'JWT Public Key HMAC Confusion Probe',
      security_hypothesis: 'Verification handler interprets RSA public key PEM as HMAC secret',
      source_pattern_id: 'pat_jwt_confusion_01',
      source_validation_state: 'SUPPORTED_WITHIN_CONTEXT',
      lifecycle_state: 'VALIDATED',
      max_requests_budget: 2,
      steps_count: 2,
      content_digest: 'a8f7c9e0123456789abcdef0123456789abcdef0123456789abcdef012345678',
      applicable_technologies: ['node', 'express', 'python'],
      applicable_auth_mechanisms: ['bearer_jwt'],
      source_limitations: ['Requires endpoint exposing HS256 algorithm fallback'],
      supporting_observations: ['200 OK received with HMAC signed token using server public key'],
      contradicting_observations: ['401 Signature verification error with algorithm whitelist enforcement'],
      weakening_observations: ['400 Bad request indicating malformed token payload'],
    },
    {
      template_id: 'strat_tmpl_oauth_entropy_02',
      title: 'Predictable OAuth State PRNG Entropy Probe',
      security_hypothesis: 'OAuth state parameter uses low-entropy timestamp PRNG seed',
      source_pattern_id: 'pat_oauth_entropy_01',
      source_validation_state: 'SUPPORTED_WITHIN_CONTEXT',
      lifecycle_state: 'VALIDATED',
      max_requests_budget: 3,
      steps_count: 2,
      content_digest: 'b7e6d5c40123456789abcdef0123456789abcdef0123456789abcdef012345678',
      applicable_technologies: ['oauth2', 'django'],
      applicable_auth_mechanisms: ['oauth_code'],
      source_limitations: ['Only applies to OAuth2 authorization endpoints without PKCE enforcement'],
      supporting_observations: ['Successive authorization requests emit predictable state tokens'],
      contradicting_observations: ['Entropy calculation exceeds 7.9 bits/byte on state parameters'],
      weakening_observations: ['State parameter length < 16 characters'],
    },
    {
      template_id: 'strat_tmpl_idor_uuid_03',
      title: 'Sequential UUIDv1 Profile Resource Differential',
      security_hypothesis: 'User profile endpoint accepts sequential UUIDv1 cross-tenant references',
      source_pattern_id: 'pat_idor_uuid_01',
      source_validation_state: 'SUPPORTED_WITH_LIMITATIONS',
      lifecycle_state: 'VALIDATED',
      max_requests_budget: 2,
      steps_count: 2,
      content_digest: 'c6d5e4f30123456789abcdef0123456789abcdef0123456789abcdef012345678',
      applicable_technologies: ['fastapi', 'postgresql'],
      applicable_auth_mechanisms: ['bearer_jwt', 'session_cookie'],
      source_limitations: ['Target database must generate sequential timestamp-based UUIDv1'],
      supporting_observations: ['Cross-tenant profile data returned without 403 Forbidden'],
      contradicting_observations: ['403 Forbidden or tenant boundary isolation enforced'],
      weakening_observations: ['404 Not Found returned for adjacent UUIDv1 references'],
    },
    {
      template_id: 'strat_tmpl_cors_creds_04',
      title: 'Dynamic Wildcard Origin Reflection with Credentials',
      security_hypothesis: 'CORS handler reflects arbitrary Origin header with Allow-Credentials: true',
      source_pattern_id: 'pat_cors_wildcard_01',
      source_validation_state: 'SUPPORTED_WITHIN_CONTEXT',
      lifecycle_state: 'VALIDATED',
      max_requests_budget: 2,
      steps_count: 2,
      content_digest: 'd5e4f3a20123456789abcdef0123456789abcdef0123456789abcdef012345678',
      applicable_technologies: ['express', 'nginx'],
      applicable_auth_mechanisms: ['session_cookie'],
      source_limitations: [],
      supporting_observations: ['Access-Control-Allow-Origin dynamically matches arbitrary probe domain'],
      contradicting_observations: ['Access-Control-Allow-Origin restricted to authorized domain whitelist'],
      weakening_observations: ['No CORS headers emitted on unauthenticated preflight requests'],
    },
    {
      template_id: 'strat_tmpl_sqli_time_05',
      title: 'Time-Based Blind Differential Query Probe',
      security_hypothesis: 'Database query evaluation exhibits sleep latency differential',
      source_pattern_id: 'pat_sqli_time_01',
      source_validation_state: 'CONTRADICTED',
      lifecycle_state: 'INVALIDATED',
      max_requests_budget: 2,
      steps_count: 2,
      content_digest: 'e4f3a2b10123456789abcdef0123456789abcdef0123456789abcdef012345678',
      applicable_technologies: ['mysql'],
      applicable_auth_mechanisms: [],
      source_limitations: ['Invalidated: Upstream Stage 345 pattern refuted by baseline jitter confounder'],
      supporting_observations: ['Response time aligns with injected delay function'],
      contradicting_observations: ['Uniform response latency regardless of query parameters'],
      weakening_observations: ['Network jitter exceeds 350ms obscuring differential signal'],
    },
  ]);

  // Context Adaptation Drafts
  const [drafts, setDrafts] = useState([
    {
      draft_id: 'draft_jwt_staging_01',
      source_template_id: 'strat_tmpl_jwt_confusion_01',
      target_host: 'api.auth-staging.internal',
      target_scope_id: 'scope_staging_auth',
      draft_lifecycle_state: 'APPROVED_FOR_PLANNING',
      overall_compatibility: 'COMPATIBLE',
      matched_technologies: ['node', 'express'],
      missing_prerequisites: [],
      allocated_budget: 2,
      read_only: true,
      substitutes_target_evidence: false,
      marks_criterion_covered: false,
      concrete_steps: [
        { step_number: 1, method: 'HEAD', path: '/api/v1/auth/jwks', purpose: 'Probe JWKS endpoint availability' },
        { step_number: 2, method: 'GET', path: '/api/v1/auth/user', purpose: 'Read-only verification of token signature enforcement' },
      ],
    },
    {
      draft_id: 'draft_oauth_lab_02',
      source_template_id: 'strat_tmpl_oauth_entropy_02',
      target_host: 'oauth.lab-target.local',
      target_scope_id: 'scope_lab_oauth',
      draft_lifecycle_state: 'READY_FOR_REVIEW',
      overall_compatibility: 'COMPATIBLE',
      matched_technologies: ['django', 'oauth2'],
      missing_prerequisites: [],
      allocated_budget: 2,
      read_only: true,
      substitutes_target_evidence: false,
      marks_criterion_covered: false,
      concrete_steps: [
        { step_number: 1, method: 'GET', path: '/oauth/authorize?response_type=code&client_id=lab_test', purpose: 'Inspect baseline state generation' },
      ],
    },
    {
      draft_id: 'draft_idor_prod_03',
      source_template_id: 'strat_tmpl_idor_uuid_03',
      target_host: 'api.profile.company.test',
      target_scope_id: 'scope_prod_profile',
      draft_lifecycle_state: 'NEEDS_CONTEXT',
      overall_compatibility: 'NEEDS_CONTEXT',
      matched_technologies: ['fastapi'],
      missing_prerequisites: ['Confirmed secondary test user account UUID for differential evaluation'],
      allocated_budget: 2,
      read_only: true,
      substitutes_target_evidence: false,
      marks_criterion_covered: false,
      concrete_steps: [
        { step_number: 1, method: 'GET', path: '/v1/users/profile', purpose: 'Baseline self-profile lookup' },
      ],
    },
  ]);

  // Audit Log
  const [auditLog, setAuditLog] = useState([
    {
      transition_id: 'trans_001',
      target_id: 'strat_tmpl_jwt_confusion_01',
      target_type: 'TEMPLATE',
      from_state: 'SYNTHESIZED',
      to_state: 'VALIDATED',
      triggered_by: 'STRATEGY_SYNTHESIS_ENGINE',
      reason: 'Deterministic validation passed with 8/8 checks satisfied',
      timestamp: '2026-10-24 08:35:10',
    },
    {
      transition_id: 'trans_002',
      target_id: 'draft_jwt_staging_01',
      target_type: 'DRAFT',
      from_state: 'READY_FOR_REVIEW',
      to_state: 'APPROVED_FOR_PLANNING',
      triggered_by: 'REVIEWER:lead_researcher_alice',
      reason: 'Verified lab scope, read-only constraints, and 2-request budget ceiling',
      timestamp: '2026-10-24 08:42:00',
    },
    {
      transition_id: 'trans_003',
      target_id: 'strat_tmpl_sqli_time_05',
      target_type: 'TEMPLATE',
      from_state: 'VALIDATED',
      to_state: 'INVALIDATED',
      triggered_by: 'PATTERN_INVALIDATION_CASCADE',
      reason: 'Upstream Stage 345 pattern pat_sqli_time_01 marked CONTRADICTED',
      timestamp: '2026-10-24 08:50:22',
    },
  ]);

  const handleReviewDecision = (draftId, outcome) => {
    setIsProcessing(true);
    setTimeout(() => {
      setDrafts((prev) =>
        prev.map((d) => {
          if (d.draft_id === draftId) {
            return {
              ...d,
              draft_lifecycle_state: outcome,
            };
          }
          return d;
        })
      );
      setAuditLog((prev) => [
        {
          transition_id: `trans_${Date.now()}`,
          target_id: draftId,
          target_type: 'DRAFT',
          from_state: 'READY_FOR_REVIEW',
          to_state: outcome,
          triggered_by: 'ANALYST_COCKPIT',
          reason: `Human review decision recorded: ${outcome}`,
          timestamp: new Date().toISOString().replace('T', ' ').slice(0, 19),
        },
        ...prev,
      ]);
      setActionMessage({
        type: 'success',
        text: `Draft ${draftId} transitioned to ${outcome}. Notice: Planning approval does not authorize test execution.`,
      });
      setIsProcessing(false);
    }, 400);
  };

  return (
    <div className="flex-1 bg-slate-950 text-slate-100 flex flex-col h-full overflow-hidden">
      {/* Top Header */}
      <div className="border-b border-slate-800 bg-slate-900/60 p-4 px-6 flex items-center justify-between">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
              <ShieldCheck className="w-5 h-5 text-indigo-400" />
              Evidence-Guided Test Strategy Synthesis & Context-Safe Adaptation
            </h1>
            <span className="bg-indigo-950/80 text-indigo-300 border border-indigo-700/60 text-xs px-2.5 py-0.5 rounded-full font-mono font-medium">
              HZN-346-STRATEGY-SYNTHESIS
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1 flex items-center gap-2">
            <span>Safety Invariant: <strong className="text-emerald-400">HZN-346-SAFE-STRATEGY</strong></span>
            <span>•</span>
            <span>Local Cockpit</span>
            <span>•</span>
            <span>Zero Offline Requests (<strong className="text-slate-300">Budget: 0</strong>)</span>
            <span>•</span>
            <span>Max Request Budget Ceiling (<strong className="text-amber-400">≤ 5</strong>)</span>
            <span>•</span>
            <span>Planning Approval ≠ Test Execution</span>
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={() => {
              setActionMessage({ type: 'info', text: 'Strategy templates and adaptation drafts refreshed.' });
              setTimeout(() => setActionMessage(null), 3000);
            }}
            className="flex items-center gap-1.5 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg text-xs font-medium border border-slate-700 transition"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Refresh Engine
          </button>
        </div>
      </div>

      {/* Action Notification Banner */}
      {actionMessage && (
        <div
          className={`px-6 py-2.5 text-xs flex items-center justify-between border-b ${
            actionMessage.type === 'success'
              ? 'bg-emerald-950/60 border-emerald-800/80 text-emerald-300'
              : 'bg-indigo-950/60 border-indigo-800/80 text-indigo-300'
          }`}
        >
          <div className="flex items-center gap-2">
            <CheckCircle className="w-4 h-4" />
            <span>{actionMessage.text}</span>
          </div>
          <button onClick={() => setActionMessage(null)} className="text-slate-400 hover:text-white">
            <XCircle className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* KPI Stats Bar */}
      <div className="grid grid-cols-6 gap-3 p-4 px-6 bg-slate-900/30 border-b border-slate-800/60">
        <div className="bg-slate-900/90 border border-slate-800 rounded-lg p-3">
          <div className="text-[11px] font-medium text-slate-400 uppercase tracking-wider">Validation Templates</div>
          <div className="text-xl font-bold text-white mt-1">{stats.templatesCount}</div>
          <div className="text-[11px] text-emerald-400 mt-0.5">{stats.validatedTemplates} Validated • {stats.staleTemplates} Stale</div>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-lg p-3">
          <div className="text-[11px] font-medium text-slate-400 uppercase tracking-wider">Adaptation Drafts</div>
          <div className="text-xl font-bold text-indigo-400 mt-1">{stats.draftsCount}</div>
          <div className="text-[11px] text-slate-400 mt-0.5">{stats.approvedDrafts} Approved • {stats.needsContextDrafts} Pending</div>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-lg p-3">
          <div className="text-[11px] font-medium text-slate-400 uppercase tracking-wider">Approved For Planning</div>
          <div className="text-xl font-bold text-emerald-400 mt-1">{stats.approvedDrafts}</div>
          <div className="text-[11px] text-slate-400 mt-0.5">Audited by Human Analyst</div>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-lg p-3">
          <div className="text-[11px] font-medium text-slate-400 uppercase tracking-wider">Needs Target Context</div>
          <div className="text-xl font-bold text-amber-400 mt-1">{stats.needsContextDrafts}</div>
          <div className="text-[11px] text-slate-400 mt-0.5">Missing Prerequisites</div>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-lg p-3">
          <div className="text-[11px] font-medium text-slate-400 uppercase tracking-wider">Cascade Invalidations</div>
          <div className="text-xl font-bold text-rose-400 mt-1">{stats.invalidatedTemplates}</div>
          <div className="text-[11px] text-slate-400 mt-0.5">Pattern Refuted Upstream</div>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-lg p-3">
          <div className="text-[11px] font-medium text-slate-400 uppercase tracking-wider">Offline Execution</div>
          <div className="text-xl font-bold text-emerald-400 mt-1">0 Requests</div>
          <div className="text-[11px] text-slate-400 mt-0.5">Zero Network Traffic</div>
        </div>
      </div>

      {/* Tabs Bar */}
      <div className="flex items-center gap-1 px-6 border-b border-slate-800 bg-slate-900/40 text-xs">
        <button
          onClick={() => setActiveTab('templates')}
          className={`py-3 px-4 font-medium border-b-2 flex items-center gap-2 transition ${
            activeTab === 'templates'
              ? 'border-indigo-500 text-indigo-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Layers className="w-3.5 h-3.5" />
          Reusable Strategy Templates ({templates.length})
        </button>

        <button
          onClick={() => setActiveTab('drafts')}
          className={`py-3 px-4 font-medium border-b-2 flex items-center gap-2 transition ${
            activeTab === 'drafts'
              ? 'border-indigo-500 text-indigo-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <GitBranch className="w-3.5 h-3.5" />
          Context Adaptation Drafts ({drafts.length})
        </button>

        <button
          onClick={() => setActiveTab('reviews')}
          className={`py-3 px-4 font-medium border-b-2 flex items-center gap-2 transition ${
            activeTab === 'reviews'
              ? 'border-indigo-500 text-indigo-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Lock className="w-3.5 h-3.5" />
          Human Review & Planning Gate
        </button>

        <button
          onClick={() => setActiveTab('integrations')}
          className={`py-3 px-4 font-medium border-b-2 flex items-center gap-2 transition ${
            activeTab === 'integrations'
              ? 'border-indigo-500 text-indigo-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Network className="w-3.5 h-3.5" />
          Multi-Stage Integration Bridge
        </button>

        <button
          onClick={() => setActiveTab('audit')}
          className={`py-3 px-4 font-medium border-b-2 flex items-center gap-2 transition ${
            activeTab === 'audit'
              ? 'border-indigo-500 text-indigo-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Clock className="w-3.5 h-3.5" />
          Audit Log & Provenance ({auditLog.length})
        </button>
      </div>

      {/* Main Content Area */}
      <div className="flex-1 overflow-y-auto p-6">
        {activeTab === 'templates' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between gap-4">
              <div className="relative flex-1 max-w-md">
                <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-500" />
                <input
                  type="text"
                  placeholder="Search templates by title, hypothesis, or pattern ID..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-800 rounded-lg pl-9 pr-4 py-2 text-xs text-slate-200 focus:outline-none focus:border-indigo-500"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 gap-3">
              {templates
                .filter(
                  (t) =>
                    !searchQuery ||
                    t.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
                    t.source_pattern_id.toLowerCase().includes(searchQuery.toLowerCase()) ||
                    t.security_hypothesis.toLowerCase().includes(searchQuery.toLowerCase())
                )
                .map((tmpl) => (
                  <div
                    key={tmpl.template_id}
                    className="bg-slate-900/80 border border-slate-800 rounded-lg p-4 hover:border-slate-700 transition"
                  >
                    <div className="flex items-start justify-between">
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="font-semibold text-sm text-white">{tmpl.title}</span>
                          <span
                            className={`text-[10px] px-2 py-0.5 rounded-full font-mono uppercase font-bold ${
                              tmpl.lifecycle_state === 'VALIDATED'
                                ? 'bg-emerald-950 text-emerald-400 border border-emerald-800'
                                : 'bg-rose-950 text-rose-400 border border-rose-800'
                            }`}
                          >
                            {tmpl.lifecycle_state}
                          </span>
                          <span className="text-xs text-slate-400 font-mono">[{tmpl.template_id}]</span>
                        </div>
                        <p className="text-xs text-slate-300 mt-1.5">
                          <strong className="text-slate-400">Hypothesis:</strong> {tmpl.security_hypothesis}
                        </p>
                      </div>

                      <div className="text-right">
                        <span className="text-xs bg-slate-800 text-slate-300 px-2 py-1 rounded border border-slate-700 font-mono">
                          Budget: {tmpl.max_requests_budget} reqs (Read-Only)
                        </span>
                      </div>
                    </div>

                    <div className="mt-3 pt-3 border-t border-slate-800/60 grid grid-cols-3 gap-2 text-xs">
                      <div>
                        <span className="text-slate-400">Source Pattern:</span>{' '}
                        <span className="font-mono text-indigo-300">{tmpl.source_pattern_id}</span>
                      </div>
                      <div>
                        <span className="text-slate-400">Applicable Tech:</span>{' '}
                        <span className="text-slate-200">
                          {tmpl.applicable_technologies.join(', ') || 'Any'}
                        </span>
                      </div>
                      <div>
                        <span className="text-slate-400">Content Digest:</span>{' '}
                        <span className="font-mono text-slate-400">{tmpl.content_digest.slice(0, 16)}...</span>
                      </div>
                    </div>

                    <div className="mt-3 grid grid-cols-3 gap-2 text-[11px] bg-slate-950/60 p-2.5 rounded border border-slate-800/80">
                      <div>
                        <span className="text-emerald-400 font-medium">Supporting Signals:</span>
                        <p className="text-slate-400 mt-0.5">{tmpl.supporting_observations[0]}</p>
                      </div>
                      <div>
                        <span className="text-rose-400 font-medium">Contradicting Signals:</span>
                        <p className="text-slate-400 mt-0.5">{tmpl.contradicting_observations[0]}</p>
                      </div>
                      <div>
                        <span className="text-amber-400 font-medium">Boundary Limitations:</span>
                        <p className="text-slate-400 mt-0.5">
                          {tmpl.source_limitations[0] || 'Universal applicability within verified context'}
                        </p>
                      </div>
                    </div>
                  </div>
                ))}
            </div>
          </div>
        )}

        {activeTab === 'drafts' && (
          <div className="space-y-4">
            <div className="text-xs text-slate-400 bg-slate-900/60 p-3 rounded-lg border border-slate-800">
              <strong className="text-indigo-400">Context-Safe Adaptation Rules:</strong> Target context must match
              technology and auth constraints without scope expansion. Missing prerequisites lock status to{' '}
              <span className="text-amber-400 font-mono">NEEDS_CONTEXT</span>. Direct execution is prohibited.
            </div>

            <div className="grid grid-cols-1 gap-3">
              {drafts.map((d) => (
                <div
                  key={d.draft_id}
                  className="bg-slate-900/80 border border-slate-800 rounded-lg p-4 hover:border-slate-700 transition"
                >
                  <div className="flex items-start justify-between">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-semibold text-sm text-white">{d.draft_id}</span>
                        <span
                          className={`text-[10px] px-2 py-0.5 rounded-full font-mono uppercase font-bold ${
                            d.draft_lifecycle_state === 'APPROVED_FOR_PLANNING'
                              ? 'bg-emerald-950 text-emerald-400 border border-emerald-800'
                              : d.draft_lifecycle_state === 'READY_FOR_REVIEW'
                              ? 'bg-indigo-950 text-indigo-400 border border-indigo-800'
                              : 'bg-amber-950 text-amber-400 border border-amber-800'
                          }`}
                        >
                          {d.draft_lifecycle_state}
                        </span>
                        <span className="text-xs text-slate-400">Target: <strong className="text-slate-200">{d.target_host}</strong></span>
                      </div>
                      <p className="text-xs text-slate-400 mt-1 font-mono">
                        Source Template: <span className="text-indigo-300">{d.source_template_id}</span>
                      </p>
                    </div>

                    <div className="text-right flex items-center gap-2">
                      <span className="text-xs bg-slate-800 text-slate-300 px-2 py-1 rounded border border-slate-700 font-mono">
                        Locked Budget: {d.allocated_budget} reqs (Read-Only)
                      </span>
                    </div>
                  </div>

                  <div className="mt-3 pt-3 border-t border-slate-800/60">
                    <span className="text-xs font-medium text-slate-300">Concrete Validation Steps:</span>
                    <div className="space-y-1.5 mt-2">
                      {d.concrete_steps.map((st) => (
                        <div
                          key={st.step_number}
                          className="flex items-center gap-3 text-xs bg-slate-950/80 p-2 rounded border border-slate-800 font-mono"
                        >
                          <span className="bg-indigo-950 text-indigo-400 px-1.5 py-0.5 rounded text-[10px] font-bold">
                            Step {st.step_number}
                          </span>
                          <span className="text-amber-400 font-bold">{st.method}</span>
                          <span className="text-slate-300">{st.path}</span>
                          <span className="text-slate-500 font-sans ml-auto text-[11px]">{st.purpose}</span>
                        </div>
                      ))}
                    </div>
                  </div>

                  {d.missing_prerequisites.length > 0 && (
                    <div className="mt-3 p-2 bg-amber-950/40 border border-amber-800/60 rounded text-xs text-amber-300">
                      <strong>Missing Prerequisites:</strong> {d.missing_prerequisites.join('; ')}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === 'reviews' && (
          <div className="space-y-4">
            <div className="bg-indigo-950/30 border border-indigo-800/60 p-4 rounded-lg text-xs text-indigo-200">
              <div className="flex items-center gap-2 font-bold text-sm text-indigo-300">
                <Shield className="w-4 h-4" />
                Human Reviewer Governance Invariant
              </div>
              <p className="mt-1 leading-relaxed">
                Stage 346 strictly segregates planning approval from execution authorization. An{' '}
                <strong className="text-emerald-300">APPROVED_FOR_PLANNING</strong> decision authorizes the strategy
                to be passed as a recommendation to Stage 342 / Stage 338. It does <em>NOT</em> grant autonomous
                test execution privileges or bypass rate-limiting controls.
              </p>
            </div>

            <div className="space-y-3">
              {drafts.map((d) => (
                <div
                  key={d.draft_id}
                  className="bg-slate-900 border border-slate-800 rounded-lg p-4 flex items-center justify-between"
                >
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-sm text-white">{d.draft_id}</span>
                      <span className="text-xs text-slate-400">Target: <strong className="text-slate-200">{d.target_host}</strong></span>
                      <span className="text-xs bg-slate-800 text-slate-400 px-2 py-0.5 rounded font-mono">
                        State: {d.draft_lifecycle_state}
                      </span>
                    </div>
                    <div className="text-xs text-slate-400 mt-1">
                      Template: {d.source_template_id} • Budget: {d.allocated_budget} requests • Read-Only: True
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    {d.draft_lifecycle_state === 'READY_FOR_REVIEW' ? (
                      <>
                        <button
                          disabled={isProcessing}
                          onClick={() => handleReviewDecision(d.draft_id, 'APPROVED_FOR_PLANNING')}
                          className="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-500 text-white rounded text-xs font-medium transition"
                        >
                          Approve For Planning
                        </button>
                        <button
                          disabled={isProcessing}
                          onClick={() => handleReviewDecision(d.draft_id, 'REJECTED')}
                          className="px-3 py-1.5 bg-rose-900/80 hover:bg-rose-800 text-rose-200 rounded text-xs font-medium transition"
                        >
                          Reject
                        </button>
                      </>
                    ) : (
                      <span className="text-xs font-mono text-slate-500 px-3 py-1 bg-slate-950 rounded border border-slate-800">
                        {d.draft_lifecycle_state}
                      </span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === 'integrations' && (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="bg-slate-900 border border-slate-800 rounded-lg p-4">
                <div className="text-sm font-semibold text-white flex items-center gap-2">
                  <ArrowRight className="w-4 h-4 text-indigo-400" />
                  Upstream Bridges (Stage 345 & 344)
                </div>
                <div className="mt-3 space-y-2 text-xs text-slate-300">
                  <div className="p-2.5 bg-slate-950 rounded border border-slate-800">
                    <span className="text-indigo-300 font-medium">Stage 345 (Pattern Validation):</span>
                    <p className="text-slate-400 mt-0.5">
                      Only patterns in <code className="text-emerald-400">SUPPORTED_WITHIN_CONTEXT</code> or{' '}
                      <code className="text-emerald-400">SUPPORTED_WITH_LIMITATIONS</code> can generate strategy templates.
                    </p>
                  </div>
                  <div className="p-2.5 bg-slate-950 rounded border border-slate-800">
                    <span className="text-indigo-300 font-medium">Cascade Invalidation:</span>
                    <p className="text-slate-400 mt-0.5">
                      If an upstream pattern transitions to CONTRADICTED, all derived templates and drafts immediately cascade to INVALIDATED.
                    </p>
                  </div>
                </div>
              </div>

              <div className="bg-slate-900 border border-slate-800 rounded-lg p-4">
                <div className="text-sm font-semibold text-white flex items-center gap-2">
                  <ArrowRight className="w-4 h-4 text-emerald-400" />
                  Downstream Bridges (Stage 341, 342, 343)
                </div>
                <div className="mt-3 space-y-2 text-xs text-slate-300">
                  <div className="p-2.5 bg-slate-950 rounded border border-slate-800">
                    <span className="text-emerald-300 font-medium">Stage 341 Coverage Bridge:</span>
                    <p className="text-slate-400 mt-0.5">
                      Advisory hypothesis export only. <strong className="text-amber-300">marks_criterion_covered = false</strong> is strictly enforced.
                    </p>
                  </div>
                  <div className="p-2.5 bg-slate-950 rounded border border-slate-800">
                    <span className="text-emerald-300 font-medium">Stage 342 Remediation Planning:</span>
                    <p className="text-slate-400 mt-0.5">
                      Provides approved strategies for gap dependencies with request budgets locked ≤ 5.
                    </p>
                  </div>
                  <div className="p-2.5 bg-slate-950 rounded border border-slate-800">
                    <span className="text-emerald-300 font-medium">Stage 343 Outcome Reconciliation:</span>
                    <p className="text-slate-400 mt-0.5">
                      Exports discriminative expected observations (supporting, refuting, weakening) for objective evidence closure.
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {activeTab === 'audit' && (
          <div className="space-y-3">
            <div className="text-xs text-slate-400 bg-slate-900/60 p-3 rounded-lg border border-slate-800">
              <strong className="text-white">Immutable Lifecycle Audit Trail:</strong> Every state change across
              templates and drafts is cryptographically tracked with timestamp, trigger actor, and justification.
            </div>

            <div className="bg-slate-900 border border-slate-800 rounded-lg overflow-hidden">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-950 text-slate-400 border-b border-slate-800">
                  <tr>
                    <th className="py-2.5 px-4 font-medium">Timestamp</th>
                    <th className="py-2.5 px-4 font-medium">Target ID</th>
                    <th className="py-2.5 px-4 font-medium">Type</th>
                    <th className="py-2.5 px-4 font-medium">Transition</th>
                    <th className="py-2.5 px-4 font-medium">Triggered By</th>
                    <th className="py-2.5 px-4 font-medium">Reason</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 font-mono">
                  {auditLog.map((log) => (
                    <tr key={log.transition_id} className="hover:bg-slate-800/40 transition">
                      <td className="py-2 px-4 text-slate-400">{log.timestamp}</td>
                      <td className="py-2 px-4 text-indigo-300">{log.target_id}</td>
                      <td className="py-2 px-4 text-slate-300">{log.target_type}</td>
                      <td className="py-2 px-4">
                        <span className="text-slate-400">{log.from_state}</span>
                        <span className="text-slate-500 mx-1.5">→</span>
                        <span className="text-emerald-400 font-bold">{log.to_state}</span>
                      </td>
                      <td className="py-2 px-4 text-slate-400">{log.triggered_by}</td>
                      <td className="py-2 px-4 text-slate-300 font-sans">{log.reason}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
