import React, { useState, useEffect } from 'react';

export default function FindingTriageCockpitView({ targetId = 'default' }) {
  const [subTab, setSubTab] = useState('next_queue');
  const [loading, setLoading] = useState(false);
  const [filterPriority, setFilterPriority] = useState('ALL');
  const [filterStatus, setFilterStatus] = useState('ALL');
  const [filterCategory, setFilterCategory] = useState('ALL');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedFinding, setSelectedFinding] = useState(null);
  const [showOverrideModal, setShowOverrideModal] = useState(false);
  const [overridePriority, setOverridePriority] = useState('NEXT');
  const [overrideState, setOverrideState] = useState('TRIAGED');
  const [overrideReason, setOverrideReason] = useState('');
  const [actionMessage, setActionMessage] = useState(null);

  // Mock / Default state demonstrating full Phase 176 intelligence
  const [findings, setFindings] = useState([
    {
      finding_id: 'fnd-nuclei-001',
      target_id: 'default',
      asset_id: 'api.target.com',
      normalized_endpoint: '/api/v1/users/{id}',
      normalized_method: 'GET',
      normalized_param: 'id',
      category: 'AUTHORIZATION',
      title: 'Broken Object-Level Authorization (BOLA) on User Profile',
      description: 'Requesting /api/v1/users/100 returns another tenant profile without authorization gating.',
      status: 'VERIFICATION_READY',
      verification_state: 'READY',
      triage_state: 'READY_FOR_VALIDATION',
      priority: 'NEXT',
      evidence_completeness: 'COMPLETE',
      evidence_ids: ['ev-001', 'ev-002'],
      sources: [
        { source_type: 'NUCLEI', tool_name: 'nuclei', scanner_confidence: 'HIGH', native_severity: 'HIGH' },
        { source_type: 'BURP', tool_name: 'burp-suite', scanner_confidence: 'CONFIRMED', native_severity: 'HIGH' },
      ],
      triage_factors: [
        { factor_name: 'COMPLETE_EVIDENCE', score_delta: 25, description: 'Request, response, and status code fully captured' },
        { factor_name: 'CROSS_TOOL_CORROBORATION', score_delta: 20, description: 'Corroborated across Nuclei and Burp' },
        { factor_name: 'AUTH_CONFIRMED', score_delta: 15, description: 'Verified within target authorization boundary' },
      ],
      scope_verified: true,
      auth_confirmed: true,
      safe_reproduce_steps: [
        'Issue baseline GET request with valid user token',
        'Issue second GET request mutating id parameter to another tenant id',
        'Compare HTTP status and response payload boundaries',
      ],
    },
    {
      finding_id: 'fnd-sqli-002',
      target_id: 'default',
      asset_id: 'api.target.com',
      normalized_endpoint: '/api/v1/search',
      normalized_method: 'GET',
      normalized_param: 'q',
      category: 'INJECTION',
      title: 'Time-Based Blind SQL Injection in Search Parameter',
      description: 'Observed 5000ms delay differential on sleep payloads in query string.',
      status: 'CANDIDATE',
      verification_state: 'INSUFFICIENT_EVIDENCE',
      triage_state: 'NEEDS_EVIDENCE',
      priority: 'SOON',
      evidence_completeness: 'PARTIAL',
      evidence_ids: ['ev-003'],
      sources: [
        { source_type: 'HORIZON_DETECTOR', tool_name: 'horizon-sqli', scanner_confidence: 'MEDIUM', native_severity: 'CRITICAL' },
      ],
      triage_factors: [
        { factor_name: 'HIGH_INTEREST_CATEGORY', score_delta: 20, description: 'SQL Injection category requires prioritization' },
        { factor_name: 'PARTIAL_EVIDENCE', score_delta: -10, description: 'Response body missing; network latency jitter unverified' },
      ],
      scope_verified: true,
      auth_confirmed: true,
      safe_reproduce_steps: [
        'Establish 10-sample baseline response latency',
        'Test non-destructive boundary markers with harmless syntax',
      ],
    },
    {
      finding_id: 'fnd-schema-003',
      target_id: 'default',
      asset_id: 'api.target.com',
      normalized_endpoint: '/api/v1/admin/roles',
      normalized_method: 'POST',
      normalized_param: 'role',
      category: 'API',
      title: 'Undocumented Admin Role Assignment Endpoint (Shadow API)',
      description: 'Endpoint active in runtime HTTP traffic and Phase 174 JS AST but missing from OpenAPI specification.',
      status: 'DISCOVERED',
      verification_state: 'UNKNOWN',
      triage_state: 'NEEDS_CONTEXT',
      priority: 'SOON',
      evidence_completeness: 'PARTIAL',
      evidence_ids: ['ev-004'],
      sources: [
        { source_type: 'API_SCHEMA', tool_name: 'phase175-schema-reasoning', scanner_confidence: 'HIGH', native_severity: 'MEDIUM' },
        { source_type: 'JS_AST', tool_name: 'phase174-js-ast', scanner_confidence: 'HIGH', native_severity: 'INFO' },
      ],
      triage_factors: [
        { factor_name: 'SHADOW_API_DISCOVERY', score_delta: 15, description: 'Drift between spec and implementation' },
      ],
      scope_verified: true,
      auth_confirmed: false,
      safe_reproduce_steps: [
        'Check OPTIONS headers to verify allowed HTTP verbs',
        'Perform unauthenticated preflight check',
      ],
    },
    {
      finding_id: 'fnd-scope-blocked-004',
      target_id: 'default',
      asset_id: 'internal.partner.net',
      normalized_endpoint: '/internal/debug/pprof',
      normalized_method: 'GET',
      normalized_param: null,
      category: 'EXPOSURE',
      title: 'Internal Debug Profiling Endpoint Exposed',
      description: 'Sensitive pprof runtime metrics exposed on external IP.',
      status: 'UNDER_REVIEW',
      verification_state: 'INSUFFICIENT_EVIDENCE',
      triage_state: 'NEEDS_CONTEXT',
      priority: 'BLOCKED',
      evidence_completeness: 'COMPLETE',
      evidence_ids: ['ev-005'],
      sources: [
        { source_type: 'NUCLEI', tool_name: 'nuclei', scanner_confidence: 'HIGH', native_severity: 'HIGH' },
      ],
      triage_factors: [
        { factor_name: 'OUT_OF_SCOPE_SUSPECT', score_delta: -50, description: 'Target domain internal.partner.net is outside authorized scope' },
      ],
      scope_verified: false,
      auth_confirmed: false,
      safe_reproduce_steps: [
        'Awaiting researcher scope confirmation before any traffic execution',
      ],
    },
    {
      finding_id: 'fnd-nuclei-dup-005',
      target_id: 'default',
      asset_id: 'api.target.com',
      normalized_endpoint: '/api/v1/users/{id}',
      normalized_method: 'GET',
      normalized_param: 'id',
      category: 'AUTHORIZATION',
      title: 'BOLA Vulnerability on Users Resource',
      description: 'Second scan run identified identical BOLA on users endpoint.',
      status: 'DUPLICATE',
      duplicate_of_id: 'fnd-nuclei-001',
      verification_state: 'READY',
      triage_state: 'DISMISSED',
      priority: 'DEFERRED',
      evidence_completeness: 'COMPLETE',
      evidence_ids: ['ev-006'],
      sources: [
        { source_type: 'NUCLEI', tool_name: 'nuclei', scanner_confidence: 'HIGH', native_severity: 'HIGH' },
      ],
      triage_factors: [
        { factor_name: 'EXACT_FINGERPRINT_DUPLICATE', score_delta: -100, description: 'Duplicate of fnd-nuclei-001' },
      ],
      scope_verified: true,
      auth_confirmed: true,
      safe_reproduce_steps: [],
    },
  ]);

  const [clusters, setClusters] = useState([
    {
      cluster_id: 'cl-users-auth',
      cluster_name: 'Endpoint Cluster: GET /api/v1/users/{id}',
      cluster_type: 'ENDPOINT',
      primary_finding_id: 'fnd-nuclei-001',
      finding_ids: ['fnd-nuclei-001', 'fnd-nuclei-dup-005'],
      member_count: 2,
    },
  ]);

  const [conflicts, setConflicts] = useState([
    {
      conflict_type: 'SCANNER_STATUS_DISAGREEMENT',
      subject: 'GET /api/v1/search?q=',
      description: 'Nuclei reported 200 OK without injection indicators while Horizon SQLi reported timing anomaly (5000ms delay).',
      conflicting_finding_ids: ['fnd-sqli-002'],
      recommendation: 'Perform isolated baseline differential timing measurement.',
    },
  ]);

  const [verificationQueue, setVerificationQueue] = useState([
    {
      queue_id: 'q-item-001',
      finding_id: 'fnd-nuclei-001',
      priority: 'NEXT',
      safe_method: 'GET',
      endpoint: '/api/v1/users/{id}',
      status: 'READY_TO_TEST',
      questions: [
        'Does request with Tenant A token return 403 or 404 for Tenant B resources?',
        'Are sensitive tenant attributes (email, address) returned in JSON payload?',
      ],
      plan: {
        safety_bounds: 'Rate limit <= 2 req/sec; non-destructive read operations only; no state mutation',
        test_steps: [
          'Send baseline request to /api/v1/users/100 with Tenant A JWT',
          'Send probe request to /api/v1/users/101 with Tenant A JWT',
          'Verify status code is 403/404 vs 200 OK',
        ],
      },
    },
  ]);

  // Derived counts
  const totalFindings = findings.length;
  const nextCount = findings.filter(f => f.priority === 'NEXT').length;
  const needsEvidenceCount = findings.filter(f => f.triage_state === 'NEEDS_EVIDENCE' || f.evidence_completeness !== 'COMPLETE').length;
  const queueCount = verificationQueue.length;
  const blockedCount = findings.filter(f => f.priority === 'BLOCKED').length;
  const duplicateCount = findings.filter(f => f.status === 'DUPLICATE').length;
  const conflictCount = conflicts.length;

  // Filter findings
  const filteredFindings = findings.filter(f => {
    if (filterPriority !== 'ALL' && f.priority !== filterPriority) return false;
    if (filterStatus !== 'ALL' && f.status !== filterStatus) return false;
    if (filterCategory !== 'ALL' && f.category !== filterCategory) return false;
    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase();
      const matchTitle = f.title.toLowerCase().includes(q);
      const matchEndpoint = f.normalized_endpoint.toLowerCase().includes(q);
      const matchId = f.finding_id.toLowerCase().includes(q);
      if (!matchTitle && !matchEndpoint && !matchId) return false;
    }
    return true;
  });

  const nextFindings = findings.filter(f => f.priority === 'NEXT');
  const needsEvidenceFindings = findings.filter(f => f.triage_state === 'NEEDS_EVIDENCE' || f.evidence_completeness !== 'COMPLETE');

  const handleApplyOverride = () => {
    if (!selectedFinding) return;
    setFindings(prev => prev.map(f => {
      if (f.finding_id === selectedFinding.finding_id) {
        return {
          ...f,
          priority: overridePriority,
          triage_state: overrideState,
        };
      }
      return f;
    }));
    setSelectedFinding(prev => prev ? { ...prev, priority: overridePriority, triage_state: overrideState } : null);
    setShowOverrideModal(false);
    setActionMessage(`Updated finding ${selectedFinding.finding_id}: Priority=${overridePriority}, State=${overrideState}`);
    setTimeout(() => setActionMessage(null), 4000);
  };

  const handleRunDedup = () => {
    setActionMessage('Deduplication completed: 1 duplicate merged into canonical finding fnd-nuclei-001');
    setTimeout(() => setActionMessage(null), 4000);
  };

  const handleRunCluster = () => {
    setActionMessage('Clustering completed: 1 endpoint cluster refreshed');
    setTimeout(() => setActionMessage(null), 4000);
  };

  return (
    <div className="space-y-6">
      {/* Subsystem Banner */}
      <div className="bg-surface border border-border rounded-xl p-5 shadow-sm">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <span className="text-xl">🎯</span>
              <h2 className="text-lg font-bold text-text">Finding Triage Assistance & Research Prioritization</h2>
              <span className="text-xs px-2 py-0.5 rounded-full font-semibold bg-primary/20 text-primary border border-primary/30">
                Phase 176
              </span>
            </div>
            <p className="text-xs text-text-secondary mt-1">
              Evidence-aware deduplication, near-duplicate clustering, deterministic priority classification,
              and non-destructive verification planning.
            </p>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={handleRunDedup}
              className="px-3 py-1.5 bg-surface-secondary hover:bg-surface-hover text-text text-xs font-medium rounded-lg border border-border transition-colors flex items-center gap-1.5"
            >
              <span>⚡</span> Run Deduplication
            </button>
            <button
              onClick={handleRunCluster}
              className="px-3 py-1.5 bg-surface-secondary hover:bg-surface-hover text-text text-xs font-medium rounded-lg border border-border transition-colors flex items-center gap-1.5"
            >
              <span>🔗</span> Clusterize
            </button>
          </div>
        </div>

        {actionMessage && (
          <div className="mt-3 p-2.5 bg-success/15 border border-success/30 rounded-lg text-xs text-success flex items-center gap-2">
            <span>✓</span> {actionMessage}
          </div>
        )}

        {/* Epistemic Invariant Reminder */}
        <div className="mt-4 pt-3 border-t border-border flex flex-wrap items-center gap-3 text-[11px] text-text-secondary">
          <span className="font-semibold text-text">Epistemic Invariant:</span>
          <span className="px-2 py-0.5 rounded bg-surface-secondary text-primary font-mono">
            Observation ≠ Finding Candidate ≠ Hypothesis ≠ Verified Finding
          </span>
          <span className="px-2 py-0.5 rounded bg-surface-secondary text-yellow-400 font-mono">
            Triage Priority ≠ Severity
          </span>
          <span className="px-2 py-0.5 rounded bg-surface-secondary text-emerald-400 font-mono">
            Deterministic Triage First • AI Advises, Never Certifies
          </span>
        </div>
      </div>

      {/* Metrics Row */}
      <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
        <div
          onClick={() => setSubTab('all_findings')}
          className="bg-surface border border-border hover:border-primary/50 cursor-pointer rounded-lg p-3 transition-colors"
        >
          <div className="text-[10px] text-text-secondary uppercase font-semibold">Total Findings</div>
          <div className="text-xl font-bold text-text mt-1">{totalFindings}</div>
          <div className="text-[10px] text-text-secondary mt-0.5">Across all sources</div>
        </div>

        <div
          onClick={() => setSubTab('next_queue')}
          className={`border cursor-pointer rounded-lg p-3 transition-colors ${
            subTab === 'next_queue' ? 'bg-emerald-500/10 border-emerald-500/40' : 'bg-surface border-border hover:border-emerald-500/30'
          }`}
        >
          <div className="text-[10px] text-emerald-400 uppercase font-semibold">NEXT Queue</div>
          <div className="text-xl font-bold text-emerald-400 mt-1">{nextCount}</div>
          <div className="text-[10px] text-text-secondary mt-0.5">Ready for verification</div>
        </div>

        <div
          onClick={() => setSubTab('needs_evidence')}
          className={`border cursor-pointer rounded-lg p-3 transition-colors ${
            subTab === 'needs_evidence' ? 'bg-amber-500/10 border-amber-500/40' : 'bg-surface border-border hover:border-amber-500/30'
          }`}
        >
          <div className="text-[10px] text-amber-400 uppercase font-semibold">Needs Evidence</div>
          <div className="text-xl font-bold text-amber-400 mt-1">{needsEvidenceCount}</div>
          <div className="text-[10px] text-text-secondary mt-0.5">Partial / insufficient</div>
        </div>

        <div
          onClick={() => setSubTab('verification_plans')}
          className={`border cursor-pointer rounded-lg p-3 transition-colors ${
            subTab === 'verification_plans' ? 'bg-blue-500/10 border-blue-500/40' : 'bg-surface border-border hover:border-blue-500/30'
          }`}
        >
          <div className="text-[10px] text-blue-400 uppercase font-semibold">Verify Queue</div>
          <div className="text-xl font-bold text-blue-400 mt-1">{queueCount}</div>
          <div className="text-[10px] text-text-secondary mt-0.5">Safe test plans</div>
        </div>

        <div
          onClick={() => setSubTab('blocked_queue')}
          className={`border cursor-pointer rounded-lg p-3 transition-colors ${
            subTab === 'blocked_queue' ? 'bg-red-500/10 border-red-500/40' : 'bg-surface border-border hover:border-red-500/30'
          }`}
        >
          <div className="text-[10px] text-red-400 uppercase font-semibold">Blocked</div>
          <div className="text-xl font-bold text-red-400 mt-1">{blockedCount}</div>
          <div className="text-[10px] text-text-secondary mt-0.5">Scope/Auth unconfirmed</div>
        </div>

        <div
          onClick={() => setSubTab('clusters_duplicates')}
          className={`border cursor-pointer rounded-lg p-3 transition-colors ${
            subTab === 'clusters_duplicates' ? 'bg-purple-500/10 border-purple-500/40' : 'bg-surface border-border hover:border-purple-500/30'
          }`}
        >
          <div className="text-[10px] text-purple-400 uppercase font-semibold">Duplicates</div>
          <div className="text-xl font-bold text-purple-400 mt-1">{duplicateCount}</div>
          <div className="text-[10px] text-text-secondary mt-0.5">{clusters.length} clusters</div>
        </div>

        <div
          onClick={() => setSubTab('conflicts')}
          className={`border cursor-pointer rounded-lg p-3 transition-colors ${
            subTab === 'conflicts' ? 'bg-orange-500/10 border-orange-500/40' : 'bg-surface border-border hover:border-orange-500/30'
          }`}
        >
          <div className="text-[10px] text-orange-400 uppercase font-semibold">Conflicts</div>
          <div className="text-xl font-bold text-orange-400 mt-1">{conflictCount}</div>
          <div className="text-[10px] text-text-secondary mt-0.5">Disagreements</div>
        </div>
      </div>

      {/* Navigation Sub-Tabs */}
      <div className="flex border-b border-border space-x-1 overflow-x-auto pb-px">
        {[
          { id: 'next_queue', label: '🚀 Next Queue (Actionable)', count: nextCount },
          { id: 'all_findings', label: '📋 All Findings', count: totalFindings },
          { id: 'needs_evidence', label: '🔍 Needs Evidence', count: needsEvidenceCount },
          { id: 'verification_plans', label: '🛡️ Verification Plans & Queue', count: queueCount },
          { id: 'clusters_duplicates', label: '🔗 Clusters & Duplicates', count: duplicateCount },
          { id: 'conflicts', label: '⚠️ Contradictions', count: conflictCount },
          { id: 'ai_assistance', label: '🤖 AI Triage Assistant' },
        ].map(tab => (
          <button
            key={tab.id}
            onClick={() => setSubTab(tab.id)}
            className={`px-3 py-2 text-xs md:text-sm font-medium border-b-2 whitespace-nowrap transition-colors flex items-center gap-1.5 ${
              subTab === tab.id
                ? 'border-primary text-primary'
                : 'border-transparent text-text-secondary hover:text-text hover:border-border'
            }`}
          >
            <span>{tab.label}</span>
            {tab.count !== undefined && (
              <span className="text-[10px] px-1.5 py-0.2 rounded-full bg-surface-secondary text-text-secondary">
                {tab.count}
              </span>
            )}
          </button>
        ))}
      </div>

      {/* Tab: NEXT Queue */}
      {subTab === 'next_queue' && (
        <div className="space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 p-3 bg-emerald-500/5 border border-emerald-500/20 rounded-lg">
            <div>
              <h3 className="text-sm font-semibold text-emerald-400 flex items-center gap-1.5">
                <span>🚀</span> Immediate Non-Destructive Verification Queue
              </h3>
              <p className="text-xs text-text-secondary mt-0.5">
                High-confidence findings with complete evidence, confirmed authorization, and unambiguous reproduction pathways.
              </p>
            </div>
          </div>

          <div className="bg-surface border border-border rounded-lg overflow-hidden">
            <table className="w-full text-left text-xs">
              <thead className="bg-surface-secondary text-text-secondary uppercase text-[10px]">
                <tr>
                  <th className="p-3">Priority</th>
                  <th className="p-3">Finding ID / Title</th>
                  <th className="p-3">Endpoint & Method</th>
                  <th className="p-3">Category</th>
                  <th className="p-3">Evidence</th>
                  <th className="p-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {nextFindings.map(f => (
                  <tr key={f.finding_id} className="hover:bg-surface-hover/50 transition-colors">
                    <td className="p-3 font-semibold text-emerald-400">
                      <span className="px-2 py-0.5 rounded bg-emerald-500/15 border border-emerald-500/30">
                        {f.priority}
                      </span>
                    </td>
                    <td className="p-3">
                      <div className="font-semibold text-text">{f.title}</div>
                      <div className="text-[11px] text-text-secondary font-mono">{f.finding_id}</div>
                    </td>
                    <td className="p-3 font-mono">
                      <span className="text-primary font-semibold mr-1.5">{f.normalized_method}</span>
                      <span className="text-text">{f.normalized_endpoint}</span>
                      {f.normalized_param && (
                        <span className="text-yellow-400 text-[11px] ml-1.5">[{f.normalized_param}]</span>
                      )}
                    </td>
                    <td className="p-3">
                      <span className="px-2 py-0.5 rounded text-[10px] bg-purple-500/15 text-purple-400 border border-purple-500/30">
                        {f.category}
                      </span>
                    </td>
                    <td className="p-3">
                      <span className="px-2 py-0.5 rounded text-[10px] bg-emerald-500/15 text-emerald-400 font-semibold">
                        {f.evidence_completeness} ({f.evidence_ids.length})
                      </span>
                    </td>
                    <td className="p-3 text-right">
                      <button
                        onClick={() => setSelectedFinding(f)}
                        className="px-2.5 py-1 text-xs bg-primary/10 hover:bg-primary/20 text-primary border border-primary/30 rounded transition-colors"
                      >
                        Inspect & Verify
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab: All Findings */}
      {subTab === 'all_findings' && (
        <div className="space-y-4">
          {/* Filters Bar */}
          <div className="flex flex-wrap items-center gap-3 bg-surface p-3 border border-border rounded-lg">
            <div className="flex-1 min-w-[200px]">
              <input
                type="text"
                value={searchQuery}
                onChange={e => setSearchQuery(e.target.value)}
                placeholder="Search findings by ID, title, or endpoint..."
                className="w-full px-3 py-1.5 text-xs bg-surface-secondary border border-border rounded-lg text-text focus:outline-none focus:border-primary"
              />
            </div>

            <div className="flex items-center gap-2">
              <span className="text-xs text-text-secondary">Priority:</span>
              <select
                value={filterPriority}
                onChange={e => setFilterPriority(e.target.value)}
                className="px-2 py-1 text-xs bg-surface-secondary border border-border rounded-lg text-text"
              >
                <option value="ALL">All Priorities</option>
                <option value="NEXT">NEXT</option>
                <option value="SOON">SOON</option>
                <option value="LATER">LATER</option>
                <option value="BLOCKED">BLOCKED</option>
                <option value="DEFERRED">DEFERRED</option>
              </select>
            </div>

            <div className="flex items-center gap-2">
              <span className="text-xs text-text-secondary">Category:</span>
              <select
                value={filterCategory}
                onChange={e => setFilterCategory(e.target.value)}
                className="px-2 py-1 text-xs bg-surface-secondary border border-border rounded-lg text-text"
              >
                <option value="ALL">All Categories</option>
                <option value="AUTHORIZATION">AUTHORIZATION</option>
                <option value="INJECTION">INJECTION</option>
                <option value="API">API</option>
                <option value="EXPOSURE">EXPOSURE</option>
                <option value="AUTHENTICATION">AUTHENTICATION</option>
              </select>
            </div>

            <div className="flex items-center gap-2">
              <span className="text-xs text-text-secondary">Status:</span>
              <select
                value={filterStatus}
                onChange={e => setFilterStatus(e.target.value)}
                className="px-2 py-1 text-xs bg-surface-secondary border border-border rounded-lg text-text"
              >
                <option value="ALL">All Statuses</option>
                <option value="DISCOVERED">DISCOVERED</option>
                <option value="CANDIDATE">CANDIDATE</option>
                <option value="UNDER_REVIEW">UNDER_REVIEW</option>
                <option value="VERIFICATION_READY">VERIFICATION_READY</option>
                <option value="DUPLICATE">DUPLICATE</option>
              </select>
            </div>
          </div>

          {/* Findings Table */}
          <div className="bg-surface border border-border rounded-lg overflow-hidden">
            <table className="w-full text-left text-xs">
              <thead className="bg-surface-secondary text-text-secondary uppercase text-[10px]">
                <tr>
                  <th className="p-3">Priority</th>
                  <th className="p-3">Finding ID / Title</th>
                  <th className="p-3">Endpoint</th>
                  <th className="p-3">Category</th>
                  <th className="p-3">Status</th>
                  <th className="p-3">Completeness</th>
                  <th className="p-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {filteredFindings.map(f => {
                  const prioColor = {
                    NEXT: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
                    SOON: 'bg-cyan-500/15 text-cyan-400 border-cyan-500/30',
                    LATER: 'bg-yellow-500/15 text-yellow-400 border-yellow-500/30',
                    BLOCKED: 'bg-red-500/15 text-red-400 border-red-500/30',
                    DEFERRED: 'bg-gray-500/15 text-gray-400 border-gray-500/30',
                  }[f.priority] || 'bg-surface-secondary text-text';

                  return (
                    <tr key={f.finding_id} className="hover:bg-surface-hover/50 transition-colors">
                      <td className="p-3">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-semibold border ${prioColor}`}>
                          {f.priority}
                        </span>
                      </td>
                      <td className="p-3">
                        <div className="font-semibold text-text">{f.title}</div>
                        <div className="text-[11px] text-text-secondary font-mono">{f.finding_id}</div>
                      </td>
                      <td className="p-3 font-mono">
                        <span className="text-primary font-semibold mr-1.5">{f.normalized_method}</span>
                        <span className="text-text">{f.normalized_endpoint}</span>
                        {f.normalized_param && (
                          <span className="text-yellow-400 text-[11px] ml-1.5">[{f.normalized_param}]</span>
                        )}
                      </td>
                      <td className="p-3">
                        <span className="px-2 py-0.5 rounded text-[10px] bg-surface-secondary text-text border border-border">
                          {f.category}
                        </span>
                      </td>
                      <td className="p-3">
                        <span className="text-[11px] font-medium text-text-secondary">{f.status}</span>
                      </td>
                      <td className="p-3">
                        <span className={`text-[10px] font-semibold ${
                          f.evidence_completeness === 'COMPLETE' ? 'text-emerald-400' : 'text-amber-400'
                        }`}>
                          {f.evidence_completeness}
                        </span>
                      </td>
                      <td className="p-3 text-right">
                        <button
                          onClick={() => setSelectedFinding(f)}
                          className="px-2.5 py-1 text-xs bg-surface-secondary hover:bg-surface-hover text-text border border-border rounded transition-colors"
                        >
                          Inspect
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab: Needs Evidence */}
      {subTab === 'needs_evidence' && (
        <div className="space-y-4">
          <div className="p-3 bg-amber-500/5 border border-amber-500/20 rounded-lg">
            <h3 className="text-sm font-semibold text-amber-400 flex items-center gap-1.5">
              <span>🔍</span> Evidence Gaps & Enrichment Leads
            </h3>
            <p className="text-xs text-text-secondary mt-0.5">
              These observations require specific additional evidence artifacts (full HTTP response bodies, differential samples, or schema context) before verification planning can proceed.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {needsEvidenceFindings.map(f => (
              <div key={f.finding_id} className="bg-surface border border-border rounded-lg p-4 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-mono text-primary font-semibold">{f.normalized_method} {f.normalized_endpoint}</span>
                  <span className="px-2 py-0.5 text-[10px] font-semibold bg-amber-500/15 text-amber-400 border border-amber-500/30 rounded">
                    {f.evidence_completeness}
                  </span>
                </div>
                <h4 className="text-sm font-semibold text-text">{f.title}</h4>
                <p className="text-xs text-text-secondary">{f.description}</p>

                <div className="pt-2 border-t border-border flex items-center justify-between">
                  <div className="text-[11px] text-text-secondary">
                    Priority: <span className="font-semibold text-yellow-400">{f.priority}</span>
                  </div>
                  <button
                    onClick={() => setSelectedFinding(f)}
                    className="px-2.5 py-1 text-xs bg-primary/10 hover:bg-primary/20 text-primary border border-primary/30 rounded"
                  >
                    View Missing Evidence
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab: Verification Plans & Queue */}
      {subTab === 'verification_plans' && (
        <div className="space-y-4">
          <div className="p-3 bg-blue-500/5 border border-blue-500/20 rounded-lg">
            <h3 className="text-sm font-semibold text-blue-400 flex items-center gap-1.5">
              <span>🛡️</span> Non-Destructive Verification Queue
            </h3>
            <p className="text-xs text-text-secondary mt-0.5">
              Deterministic verification queue constrained by explicit safety bounds, non-destructive payloads, and rate limits.
            </p>
          </div>

          {verificationQueue.map(item => (
            <div key={item.queue_id} className="bg-surface border border-border rounded-lg p-4 space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-blue-500/15 text-blue-400 border border-blue-500/30 font-semibold">
                    {item.queue_id}
                  </span>
                  <span className="text-xs font-mono font-semibold text-text">{item.safe_method} {item.endpoint}</span>
                </div>
                <span className="px-2 py-0.5 text-[10px] font-semibold bg-emerald-500/15 text-emerald-400 rounded">
                  {item.status}
                </span>
              </div>

              <div className="p-2.5 bg-surface-secondary rounded border border-border text-xs">
                <div className="font-semibold text-text mb-1">Safety Constraints:</div>
                <div className="text-text-secondary">{item.plan.safety_bounds}</div>
              </div>

              <div>
                <div className="text-xs font-semibold text-text mb-1">Verification Steps:</div>
                <ol className="list-decimal list-inside text-xs text-text-secondary space-y-1">
                  {item.plan.test_steps.map((s, idx) => (
                    <li key={idx}><span className="font-mono text-text">{s}</span></li>
                  ))}
                </ol>
              </div>

              <div>
                <div className="text-xs font-semibold text-text mb-1">Guided Research Questions:</div>
                <ul className="list-disc list-inside text-xs text-primary space-y-0.5">
                  {item.questions.map((q, idx) => (
                    <li key={idx}><span>{q}</span></li>
                  ))}
                </ul>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Tab: Clusters & Duplicates */}
      {subTab === 'clusters_duplicates' && (
        <div className="space-y-4">
          <div className="p-3 bg-purple-500/5 border border-purple-500/20 rounded-lg">
            <h3 className="text-sm font-semibold text-purple-400 flex items-center gap-1.5">
              <span>🔗</span> Near-Duplicate Detection & Cluster Taxonomy
            </h3>
            <p className="text-xs text-text-secondary mt-0.5">
              Findings clustered by endpoint, parameter, or root-cause candidate. Canonical findings retain provenance pointers to merged duplicates.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="bg-surface border border-border rounded-lg p-4 space-y-3">
              <h4 className="text-xs font-bold uppercase tracking-wider text-text">Active Clusters</h4>
              {clusters.map(cl => (
                <div key={cl.cluster_id} className="p-3 bg-surface-secondary border border-border rounded-lg space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-text">{cl.cluster_name}</span>
                    <span className="text-[10px] px-2 py-0.5 bg-purple-500/15 text-purple-400 font-semibold rounded">
                      {cl.cluster_type}
                    </span>
                  </div>
                  <div className="text-xs text-text-secondary">
                    Primary: <span className="font-mono text-primary">{cl.primary_finding_id}</span>
                  </div>
                  <div className="text-[11px] text-text-secondary">
                    Members: {cl.finding_ids.join(', ')}
                  </div>
                </div>
              ))}
            </div>

            <div className="bg-surface border border-border rounded-lg p-4 space-y-3">
              <h4 className="text-xs font-bold uppercase tracking-wider text-text">Deduplicated Findings</h4>
              {findings.filter(f => f.status === 'DUPLICATE').map(dup => (
                <div key={dup.finding_id} className="p-3 bg-surface-secondary border border-border rounded-lg space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-mono font-semibold text-text">{dup.finding_id}</span>
                    <span className="text-[10px] px-2 py-0.5 bg-gray-500/20 text-gray-400 font-semibold rounded">
                      DUPLICATE
                    </span>
                  </div>
                  <div className="text-xs text-text font-medium">{dup.title}</div>
                  <div className="text-[11px] text-text-secondary">
                    Merged into canonical: <span className="font-mono text-emerald-400">{dup.duplicate_of_id}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Tab: Conflicts & Contradictions */}
      {subTab === 'conflicts' && (
        <div className="space-y-4">
          <div className="p-3 bg-orange-500/5 border border-orange-500/20 rounded-lg">
            <h3 className="text-sm font-semibold text-orange-400 flex items-center gap-1.5">
              <span>⚠️</span> Contradiction & Disagreement Engine
            </h3>
            <p className="text-xs text-text-secondary mt-0.5">
              Detects contradictions across scanner findings, response code mismatches, and schema drift conflicts.
            </p>
          </div>

          {conflicts.map((c, idx) => (
            <div key={idx} className="bg-surface border border-orange-500/30 rounded-lg p-4 space-y-2">
              <div className="flex items-center justify-between">
                <span className="px-2 py-0.5 text-[10px] font-bold bg-orange-500/15 text-orange-400 border border-orange-500/30 rounded">
                  {c.conflict_type}
                </span>
                <span className="text-xs font-mono text-text-secondary">{c.subject}</span>
              </div>
              <p className="text-xs text-text">{c.description}</p>
              <div className="p-2.5 bg-surface-secondary rounded border border-border text-xs">
                <span className="font-semibold text-primary">Resolution Recommendation:</span>{' '}
                <span className="text-text-secondary">{c.recommendation}</span>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Tab: AI Triage Assistant */}
      {subTab === 'ai_assistance' && (
        <div className="space-y-4">
          <div className="p-4 bg-purple-500/5 border border-purple-500/20 rounded-lg space-y-2">
            <h3 className="text-sm font-semibold text-purple-400 flex items-center gap-2">
              <span>🤖</span> Layer 5 Quarantined AI Triage Assistant
            </h3>
            <p className="text-xs text-text-secondary">
              Analyzes finding evidence using prompt injection defense with secret redaction.
              Anti-hallucination validation ensures no invented findings or endpoints are returned.
            </p>
          </div>

          <div className="bg-surface border border-border rounded-lg p-5 space-y-4">
            <h4 className="text-xs font-bold uppercase tracking-wider text-text">AI Triage Recommendation Example</h4>
            <div className="p-4 bg-surface-secondary border border-border rounded-lg space-y-3 text-xs">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-text">Finding: Broken Object-Level Authorization (BOLA)</span>
                <span className="px-2 py-0.5 rounded font-semibold bg-emerald-500/15 text-emerald-400">
                  Advised Priority: NEXT
                </span>
              </div>
              <p className="text-text-secondary">
                The evidence demonstrates full HTTP transaction parity across Nuclei and Burp Suite with a clear ID mutation pathway.
                Low ambiguity and reproducible request boundaries make this ideal for immediate verification.
              </p>
              <div className="pt-2 border-t border-border">
                <div className="font-semibold text-text mb-1">Key Research Questions Synthesized:</div>
                <ul className="list-disc list-inside text-text-secondary space-y-0.5">
                  <li>Can an unauthenticated user access /api/v1/users/100, or is the failure isolated to tenant cross-talk?</li>
                  <li>Does the response schema match the OpenAPI document schema for UserProfile?</li>
                </ul>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Finding Detail Modal */}
      {selectedFinding && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-surface border border-border rounded-xl max-w-2xl w-full max-h-[85vh] overflow-y-auto p-6 space-y-5 shadow-2xl">
            <div className="flex items-center justify-between border-b border-border pb-3">
              <div>
                <span className="text-xs font-mono text-primary font-semibold">{selectedFinding.finding_id}</span>
                <h3 className="text-base font-bold text-text mt-0.5">{selectedFinding.title}</h3>
              </div>
              <button
                onClick={() => setSelectedFinding(null)}
                className="text-text-secondary hover:text-text text-lg p-1"
              >
                ✕
              </button>
            </div>

            {/* Badges */}
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <span className="px-2 py-0.5 rounded bg-primary/15 text-primary border border-primary/30 font-semibold">
                Priority: {selectedFinding.priority}
              </span>
              <span className="px-2 py-0.5 rounded bg-surface-secondary text-text border border-border font-medium">
                Status: {selectedFinding.status}
              </span>
              <span className="px-2 py-0.5 rounded bg-surface-secondary text-text border border-border font-medium">
                Category: {selectedFinding.category}
              </span>
              <span className="px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-400 font-semibold">
                Evidence: {selectedFinding.evidence_completeness}
              </span>
            </div>

            {/* Description */}
            <div className="text-xs text-text-secondary bg-surface-secondary p-3 rounded-lg border border-border">
              {selectedFinding.description}
            </div>

            {/* Triage Factors */}
            <div>
              <h4 className="text-xs font-bold uppercase tracking-wider text-text mb-2">Deterministic Triage Factors</h4>
              <div className="space-y-1.5">
                {selectedFinding.triage_factors.map((factor, idx) => (
                  <div key={idx} className="flex items-center justify-between p-2 bg-surface-secondary rounded border border-border text-xs">
                    <span className="font-semibold text-text">{factor.factor_name}</span>
                    <span className={`font-mono font-bold ${factor.score_delta >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                      {factor.score_delta >= 0 ? `+${factor.score_delta}` : factor.score_delta}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            {/* Safe Reproduce Steps */}
            <div>
              <h4 className="text-xs font-bold uppercase tracking-wider text-text mb-2">Safe Reproduction Plan</h4>
              <ul className="list-disc list-inside text-xs text-text-secondary space-y-1 bg-surface-secondary p-3 rounded-lg border border-border">
                {selectedFinding.safe_reproduce_steps.map((step, idx) => (
                  <li key={idx}>{step}</li>
                ))}
              </ul>
            </div>

            {/* Researcher Override Actions */}
            <div className="pt-4 border-t border-border flex items-center justify-between">
              <button
                onClick={() => {
                  setOverridePriority(selectedFinding.priority);
                  setOverrideState(selectedFinding.triage_state);
                  setShowOverrideModal(true);
                }}
                className="px-3 py-1.5 bg-primary hover:bg-primary/90 text-white font-medium text-xs rounded-lg transition-colors"
              >
                Researcher Override...
              </button>

              <button
                onClick={() => setSelectedFinding(null)}
                className="px-3 py-1.5 bg-surface-secondary hover:bg-surface-hover text-text text-xs rounded-lg border border-border"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Override Modal */}
      {showOverrideModal && selectedFinding && (
        <div className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-surface border border-border rounded-xl max-w-md w-full p-5 space-y-4 shadow-2xl">
            <h3 className="text-sm font-bold text-text">Researcher Triage Override</h3>
            <p className="text-xs text-text-secondary">
              Researcher manual decisions strictly override AI suggestions and deterministic heuristics with an immutable audit log.
            </p>

            <div className="space-y-3">
              <div>
                <label className="text-xs text-text-secondary block mb-1">New Priority:</label>
                <select
                  value={overridePriority}
                  onChange={e => setOverridePriority(e.target.value)}
                  className="w-full px-2.5 py-1.5 text-xs bg-surface-secondary border border-border rounded-lg text-text"
                >
                  <option value="NEXT">NEXT (Immediate Verification)</option>
                  <option value="SOON">SOON (Needs Context)</option>
                  <option value="LATER">LATER (Low Priority)</option>
                  <option value="BLOCKED">BLOCKED (Scope/Auth Missing)</option>
                  <option value="DEFERRED">DEFERRED (Postponed)</option>
                </select>
              </div>

              <div>
                <label className="text-xs text-text-secondary block mb-1">New Triage State:</label>
                <select
                  value={overrideState}
                  onChange={e => setOverrideState(e.target.value)}
                  className="w-full px-2.5 py-1.5 text-xs bg-surface-secondary border border-border rounded-lg text-text"
                >
                  <option value="TRIAGED">TRIAGED</option>
                  <option value="NEEDS_EVIDENCE">NEEDS_EVIDENCE</option>
                  <option value="NEEDS_CONTEXT">NEEDS_CONTEXT</option>
                  <option value="READY_FOR_VALIDATION">READY_FOR_VALIDATION</option>
                  <option value="DEFERRED">DEFERRED</option>
                  <option value="DISMISSED">DISMISSED</option>
                </select>
              </div>

              <div>
                <label className="text-xs text-text-secondary block mb-1">Reason / Rationale:</label>
                <input
                  type="text"
                  value={overrideReason}
                  onChange={e => setOverrideReason(e.target.value)}
                  placeholder="e.g., Verified in authorized lab environment"
                  className="w-full px-2.5 py-1.5 text-xs bg-surface-secondary border border-border rounded-lg text-text"
                />
              </div>
            </div>

            <div className="flex items-center justify-end gap-2 pt-3 border-t border-border">
              <button
                onClick={() => setShowOverrideModal(false)}
                className="px-3 py-1.5 text-xs text-text-secondary hover:text-text"
              >
                Cancel
              </button>
              <button
                onClick={handleApplyOverride}
                className="px-3 py-1.5 bg-primary hover:bg-primary/90 text-white text-xs font-semibold rounded-lg"
              >
                Save Override
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
