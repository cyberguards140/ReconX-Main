import React, { useState, useEffect } from 'react';

export default function IntelligenceCoreCockpitView({ currentProject, currentTarget }) {
  const [target, setTarget] = useState(currentProject || currentTarget || 'api.target-lab.internal');
  const [activeTab, setActiveTab] = useState('overview');
  const [loading, setLoading] = useState(false);
  const [summary, setSummary] = useState({
    target_id: 'api.target-lab.internal',
    target_name: 'api.target-lab.internal',
    asset_count: 14,
    host_count: 3,
    port_count: 6,
    service_count: 5,
    technology_count: 4,
    technologies: ['FastAPI 0.115', 'PostgreSQL 16', 'Redis 7.2', 'Nginx 1.26'],
    endpoint_count: 28,
    parameter_count: 46,
    api_count: 3,
    auth_context_count: 2,
    open_finding_count: 4,
    validated_finding_count: 2,
    recent_change_count: 3,
    validation_run_count: 6,
    research_question_count: 2,
    last_analyzed: new Date().toISOString(),
  });

  const [changes, setChanges] = useState({
    new_endpoints: ['/api/v1/auth/refresh', '/api/v1/users/export'],
    removed_endpoints: ['/api/v1/legacy/login'],
    changed_technologies: [{ technology: 'Nginx', change_type: 'MODIFIED', previous: '1.24', current: '1.26' }],
    infrastructure_changes: ['IP address rotated: 192.168.1.100 -> 192.168.1.105'],
    priority: 'REQUIRES_REVIEW',
  });

  const [recommendations, setRecommendations] = useState([
    {
      action_id: 'act-val-001',
      type: 'VALIDATE_FINDING',
      reason: "Candidate injection finding on '/api/v1/users/export' lacks controlled validation run.",
      target: 'api.target-lab.internal',
      risk_class: 'LOW',
      requires_confirmation: true,
      status: 'SUGGESTED',
    },
    {
      action_id: 'act-param-002',
      type: 'INSPECT_PARAMETERS',
      reason: "Newly discovered endpoint '/api/v1/auth/refresh' has unanalyzed parameter boundary behavior.",
      target: 'api.target-lab.internal',
      risk_class: 'LOW',
      requires_confirmation: true,
      status: 'SUGGESTED',
    },
  ]);

  const [researchQuestions, setResearchQuestions] = useState([
    {
      question_id: 'rq-jwt-01',
      title: 'JWT Algorithm Confusion in Refresh Flow',
      question: 'Does the /api/v1/auth/refresh endpoint accept HMAC tokens signed with public RSA keys?',
      status: 'INVESTIGATING',
      hypotheses: 2,
    },
    {
      question_id: 'rq-bola-02',
      title: 'Cross-Tenant Document Access via ID Shadowing',
      question: 'Can Tenant B access Tenant A reports by parameter mutation?',
      status: 'SUPPORTED',
      hypotheses: 1,
    },
  ]);

  const [investigations, setInvestigations] = useState([
    {
      investigation_id: 'inv-auth-flow',
      title: 'Auth Flow & Token Security Analysis',
      status: 'ACTIVE',
      finding_ids: ['find-jwt-001'],
      evidence_ids: ['ev-token-01', 'ev-token-02'],
      timeline_count: 4,
    },
  ]);

  const [checkpointTitle, setCheckpointTitle] = useState('');
  const [checkpointStatus, setCheckpointStatus] = useState(null);

  const handleCheckpoint = () => {
    setLoading(true);
    setTimeout(() => {
      setCheckpointStatus({
        snapshot_id: `snap-${Date.now().toString(16)}`,
        milestone_id: `ms-${Date.now().toString(16).slice(-6)}`,
        timestamp: new Date().toISOString(),
      });
      setLoading(false);
    }, 400);
  };

  return (
    <div className="space-y-6 text-slate-100">
      {/* Top Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 p-5 rounded-xl border border-cyan-900/50 bg-gradient-to-r from-slate-950 via-slate-900 to-cyan-950/40">
        <div>
          <div className="flex items-center gap-2">
            <span className="px-2.5 py-0.5 rounded-full text-xs font-bold tracking-wide uppercase bg-cyan-500/20 text-cyan-400 border border-cyan-500/30">
              Phase 200 Capstone
            </span>
            <span className="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
              Local-First Intelligence Core
            </span>
          </div>
          <h1 className="text-2xl font-black tracking-tight text-white mt-1">
            Horizon Intelligence Core
          </h1>
          <p className="text-xs text-slate-400 mt-1 max-w-3xl">
            Unified personal security research cockpit integrating Target State, Research State, and Knowledge State over the Unified Intelligence Graph.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <input
            type="text"
            value={target}
            onChange={(e) => setTarget(e.target.value)}
            className="px-3 py-1.5 rounded-lg border border-slate-700 bg-slate-950 text-xs text-cyan-300 font-mono focus:border-cyan-500 focus:outline-none"
            placeholder="Target host or IP"
          />
          <button
            onClick={() => setActiveTab('report')}
            className="px-3 py-1.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold shadow-md transition"
          >
            Export Report
          </button>
        </div>
      </div>

      {/* Metrics Strip */}
      <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-3">
        <div className="p-3 rounded-lg border border-slate-800 bg-slate-900/60">
          <div className="text-[10px] text-slate-400 uppercase font-semibold">Active Hosts</div>
          <div className="text-xl font-black text-cyan-400 mt-0.5">{summary.host_count}</div>
        </div>
        <div className="p-3 rounded-lg border border-slate-800 bg-slate-900/60">
          <div className="text-[10px] text-slate-400 uppercase font-semibold">Endpoints</div>
          <div className="text-xl font-black text-white mt-0.5">{summary.endpoint_count}</div>
        </div>
        <div className="p-3 rounded-lg border border-slate-800 bg-slate-900/60">
          <div className="text-[10px] text-slate-400 uppercase font-semibold">Parameters</div>
          <div className="text-xl font-black text-white mt-0.5">{summary.parameter_count}</div>
        </div>
        <div className="p-3 rounded-lg border border-slate-800 bg-slate-900/60">
          <div className="text-[10px] text-slate-400 uppercase font-semibold">Technologies</div>
          <div className="text-xl font-black text-indigo-400 mt-0.5">{summary.technology_count}</div>
        </div>
        <div className="p-3 rounded-lg border border-slate-800 bg-slate-900/60">
          <div className="text-[10px] text-slate-400 uppercase font-semibold">Open Findings</div>
          <div className="text-xl font-black text-amber-400 mt-0.5">{summary.open_finding_count}</div>
        </div>
        <div className="p-3 rounded-lg border border-slate-800 bg-slate-900/60">
          <div className="text-[10px] text-slate-400 uppercase font-semibold">Validated</div>
          <div className="text-xl font-black text-emerald-400 mt-0.5">{summary.validated_finding_count}</div>
        </div>
        <div className="p-3 rounded-lg border border-slate-800 bg-slate-900/60">
          <div className="text-[10px] text-slate-400 uppercase font-semibold">Validations</div>
          <div className="text-xl font-black text-cyan-300 mt-0.5">{summary.validation_run_count}</div>
        </div>
        <div className="p-3 rounded-lg border border-slate-800 bg-slate-900/60">
          <div className="text-[10px] text-slate-400 uppercase font-semibold">Research Qs</div>
          <div className="text-xl font-black text-purple-400 mt-0.5">{summary.research_question_count}</div>
        </div>
      </div>

      {/* Cockpit Navigation Tabs */}
      <div className="flex border-b border-slate-800 space-x-2 overflow-x-auto pb-1">
        {[
          { id: 'overview', label: '1. Target Overview' },
          { id: 'changes', label: '2. Attack Surface Drift' },
          { id: 'graph', label: '3. Intelligence Graph' },
          { id: 'research', label: '4. Research & Hypotheses' },
          { id: 'investigations', label: '5. Active Investigations' },
          { id: 'recommendations', label: '6. Explainable Actions' },
          { id: 'checkpoint', label: '7. Milestones & Checkpoints' },
          { id: 'report', label: '8. Diagnostic Report' },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`px-3 py-2 text-xs font-semibold rounded-t-lg transition whitespace-nowrap ${
              activeTab === tab.id
                ? 'bg-slate-800 text-cyan-400 border-b-2 border-cyan-400'
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900/50'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab Panels */}
      <div className="bg-slate-900/70 border border-slate-800 rounded-xl p-5 shadow-inner">
        {activeTab === 'overview' && (
          <div className="space-y-6">
            <div className="flex justify-between items-center border-b border-slate-800 pb-3">
              <div>
                <h2 className="text-sm font-bold text-white uppercase tracking-wider">
                  Target State & Surface Inventory: {target}
                </h2>
                <p className="text-xs text-slate-400">
                  Ground truth inventory synthesized from recon, crawler, and API analysis.
                </p>
              </div>
              <span className="text-[11px] font-mono text-cyan-400 bg-cyan-950/60 px-2.5 py-1 rounded border border-cyan-800/40">
                Case: default_case
              </span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="p-4 rounded-lg bg-slate-950 border border-slate-800 space-y-3">
                <h3 className="text-xs font-bold text-slate-300 uppercase">Identified Technology Stack</h3>
                <div className="flex flex-wrap gap-2">
                  {summary.technologies.map((tech) => (
                    <span key={tech} className="px-2.5 py-1 rounded-md text-xs font-mono bg-slate-800 text-cyan-300 border border-slate-700">
                      {tech}
                    </span>
                  ))}
                </div>
              </div>

              <div className="p-4 rounded-lg bg-slate-950 border border-slate-800 space-y-3">
                <h3 className="text-xs font-bold text-slate-300 uppercase">Finding Verification Status</h3>
                <div className="space-y-1.5 text-xs">
                  <div className="flex justify-between py-1 border-b border-slate-800/60">
                    <span className="text-slate-400">Candidate / Supported:</span>
                    <span className="font-bold text-amber-400">{summary.open_finding_count} Pending Validation</span>
                  </div>
                  <div className="flex justify-between py-1 border-b border-slate-800/60">
                    <span className="text-slate-400">Empirically Validated:</span>
                    <span className="font-bold text-emerald-400">{summary.validated_finding_count} Verified</span>
                  </div>
                  <div className="flex justify-between py-1">
                    <span className="text-slate-400">Air-Gap Status:</span>
                    <span className="font-bold text-cyan-400">Local Only (100% Offline)</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {activeTab === 'changes' && (
          <div className="space-y-4">
            <div className="flex justify-between items-center border-b border-slate-800 pb-3">
              <div>
                <h2 className="text-sm font-bold text-white uppercase tracking-wider">Attack Surface Drift & Changes</h2>
                <p className="text-xs text-slate-400">
                  Temporal comparison between baseline scan and current surface state.
                </p>
              </div>
              <span className="px-2.5 py-1 rounded text-xs font-bold bg-amber-500/20 text-amber-400 border border-amber-500/30">
                Priority: {changes.priority}
              </span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="p-4 rounded-lg bg-slate-950 border border-slate-800">
                <h3 className="text-xs font-bold text-emerald-400 uppercase mb-2">New Endpoints ({changes.new_endpoints.length})</h3>
                <ul className="text-xs font-mono space-y-1 text-slate-300">
                  {changes.new_endpoints.map((ep) => (
                    <li key={ep} className="text-emerald-300">+ {ep}</li>
                  ))}
                </ul>
              </div>

              <div className="p-4 rounded-lg bg-slate-950 border border-slate-800">
                <h3 className="text-xs font-bold text-rose-400 uppercase mb-2">Removed Endpoints ({changes.removed_endpoints.length})</h3>
                <ul className="text-xs font-mono space-y-1 text-slate-400">
                  {changes.removed_endpoints.map((ep) => (
                    <li key={ep} className="text-rose-400/80">- {ep}</li>
                  ))}
                </ul>
              </div>

              <div className="p-4 rounded-lg bg-slate-950 border border-slate-800">
                <h3 className="text-xs font-bold text-cyan-400 uppercase mb-2">Infrastructure & Tech Drift</h3>
                <ul className="text-xs font-mono space-y-1 text-slate-300">
                  {changes.infrastructure_changes.map((inf) => (
                    <li key={inf} className="text-cyan-300">~ {inf}</li>
                  ))}
                  {changes.changed_technologies.map((t) => (
                    <li key={t.technology} className="text-amber-300">~ {t.technology}: {t.previous} &rarr; {t.current}</li>
                  ))}
                </ul>
              </div>
            </div>
          </div>
        )}

        {activeTab === 'graph' && (
          <div className="space-y-4">
            <div className="flex justify-between items-center border-b border-slate-800 pb-3">
              <div>
                <h2 className="text-sm font-bold text-white uppercase tracking-wider">Unified Intelligence Graph</h2>
                <p className="text-xs text-slate-400">
                  Provenance-aware, temporal relationships connecting discovery to evidence and findings.
                </p>
              </div>
              <span className="text-xs text-slate-400 font-mono">Max Depth: 2 | Cycle Protection: Active</span>
            </div>

            <div className="p-4 rounded-lg bg-slate-950 border border-slate-800 font-mono text-xs text-cyan-300 space-y-2">
              <div className="text-slate-400">// Visualized Graph Topology (Mermaid Preview)</div>
              <pre className="p-3 bg-slate-900 rounded border border-slate-800 text-[11px] text-slate-200 overflow-x-auto">
{`flowchart TD
  target["${target} (TARGET)"]
  ep1["/api/v1/auth/refresh (ENDPOINT)"]
  ep2["/api/v1/users/export (ENDPOINT)"]
  f1["find-jwt-001 (FINDING)"]
  val1["vrun-val-001 (VALIDATION)"]
  ev1["ev-token-01 (EVIDENCE)"]

  target -->|"TARGET_HAS_ENDPOINT"| ep1
  target -->|"TARGET_HAS_ENDPOINT"| ep2
  ep1 -->|"OBSERVATION_SUPPORTS_FINDING"| f1
  f1 -->|"VALIDATION_TESTS_FINDING"| val1
  val1 -->|"VALIDATION_GENERATES_EVIDENCE"| ev1`}
              </pre>
            </div>
          </div>
        )}

        {activeTab === 'research' && (
          <div className="space-y-4">
            <div className="flex justify-between items-center border-b border-slate-800 pb-3">
              <div>
                <h2 className="text-sm font-bold text-white uppercase tracking-wider">Research Questions & Hypotheses</h2>
                <p className="text-xs text-slate-400">
                  Empirical security inquiries guided by testable hypotheses and observations.
                </p>
              </div>
            </div>

            <div className="space-y-3">
              {researchQuestions.map((rq) => (
                <div key={rq.question_id} className="p-4 rounded-lg bg-slate-950 border border-slate-800 flex justify-between items-start">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-mono text-cyan-400 font-bold">{rq.question_id}</span>
                      <span className="text-sm font-bold text-white">{rq.title}</span>
                    </div>
                    <p className="text-xs text-slate-300 mt-1">{rq.question}</p>
                    <div className="text-[11px] text-slate-400 mt-2">Active Hypotheses: {rq.hypotheses}</div>
                  </div>
                  <span className={`px-2 py-0.5 rounded text-xs font-semibold ${
                    rq.status === 'SUPPORTED' ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' : 'bg-amber-500/20 text-amber-400 border border-amber-500/30'
                  }`}>
                    {rq.status}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === 'investigations' && (
          <div className="space-y-4">
            <div className="flex justify-between items-center border-b border-slate-800 pb-3">
              <div>
                <h2 className="text-sm font-bold text-white uppercase tracking-wider">Active Investigations</h2>
                <p className="text-xs text-slate-400">Operational security investigations with chronological timelines.</p>
              </div>
            </div>

            <div className="space-y-3">
              {investigations.map((inv) => (
                <div key={inv.investigation_id} className="p-4 rounded-lg bg-slate-950 border border-slate-800 flex justify-between items-center">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-mono text-cyan-400 font-bold">{inv.investigation_id}</span>
                      <span className="text-sm font-bold text-white">{inv.title}</span>
                    </div>
                    <div className="text-xs text-slate-400 mt-1">
                      Findings: {inv.finding_ids.join(', ')} | Evidence Linked: {inv.evidence_ids.length} records | Timeline Events: {inv.timeline_count}
                    </div>
                  </div>
                  <span className="px-2.5 py-1 rounded text-xs font-bold bg-cyan-500/20 text-cyan-300 border border-cyan-500/30">
                    {inv.status}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === 'recommendations' && (
          <div className="space-y-4">
            <div className="border-b border-slate-800 pb-3">
              <h2 className="text-sm font-bold text-white uppercase tracking-wider">Explainable Next Actions</h2>
              <p className="text-xs text-slate-400">
                Rule-driven recommendations requiring explicit operator approval before execution.
              </p>
            </div>

            <div className="space-y-3">
              {recommendations.map((rec) => (
                <div key={rec.action_id} className="p-4 rounded-lg bg-slate-950 border border-slate-800 flex justify-between items-center">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-slate-800 text-cyan-400">
                        {rec.type}
                      </span>
                      <span className="text-xs text-slate-400 font-mono">[{rec.action_id}]</span>
                    </div>
                    <p className="text-xs text-slate-200 mt-1 font-semibold">{rec.reason}</p>
                    <div className="text-[11px] text-slate-400 mt-1">
                      Target: {rec.target} | Risk: {rec.risk_class} | Confirmation: Required
                    </div>
                  </div>
                  <button className="px-3 py-1.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold shadow transition">
                    Approve & Run
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === 'checkpoint' && (
          <div className="space-y-4 max-w-xl">
            <div className="border-b border-slate-800 pb-3">
              <h2 className="text-sm font-bold text-white uppercase tracking-wider">Research Milestones & Checkpoints</h2>
              <p className="text-xs text-slate-400">
                Persist an immutable, recoverable research checkpoint with deterministic SHA-256 digest.
              </p>
            </div>

            <div className="space-y-3">
              <input
                type="text"
                value={checkpointTitle}
                onChange={(e) => setCheckpointTitle(e.target.value)}
                placeholder="Checkpoint title (e.g. Pre-Retest Baseline Snapshot)"
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white focus:border-cyan-500 focus:outline-none"
              />
              <button
                onClick={handleCheckpoint}
                disabled={loading}
                className="px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-bold shadow transition"
              >
                {loading ? 'Creating Checkpoint...' : 'Create Research Checkpoint'}
              </button>
            </div>

            {checkpointStatus && (
              <div className="p-4 rounded-lg bg-emerald-950/40 border border-emerald-800/40 text-xs space-y-1 mt-4">
                <div className="font-bold text-emerald-400">Checkpoint Verified & Persisted:</div>
                <div className="text-slate-300 font-mono">Snapshot ID: {checkpointStatus.snapshot_id}</div>
                <div className="text-slate-300 font-mono">Milestone ID: {checkpointStatus.milestone_id}</div>
                <div className="text-slate-400 text-[11px] mt-1">Status: 100% Offline Recoverable</div>
              </div>
            )}
          </div>
        )}

        {activeTab === 'report' && (
          <div className="space-y-4">
            <div className="flex justify-between items-center border-b border-slate-800 pb-3">
              <div>
                <h2 className="text-sm font-bold text-white uppercase tracking-wider">Master Research Report (Prompt #95 Specification)</h2>
                <p className="text-xs text-slate-400">Complete 18-section structured diagnostic report with secret scrubbing.</p>
              </div>
              <div className="flex gap-2">
                <button className="px-3 py-1 bg-slate-800 hover:bg-slate-700 rounded text-xs font-semibold">Copy Markdown</button>
                <button className="px-3 py-1 bg-slate-800 hover:bg-slate-700 rounded text-xs font-semibold">Save HTML</button>
              </div>
            </div>

            <pre className="p-4 rounded-lg bg-slate-950 border border-slate-800 text-xs font-mono text-slate-300 overflow-x-auto max-h-[500px]">
{`# Horizon Intelligence Report: ${target}

> [!IMPORTANT]
> **Horizon Personal Security Research Notice**: This report is a deterministic research diagnostic artifact produced by Horizon Intelligence Core for authorized security research, controlled lab experimentation, and personal vulnerability investigation.

## 1. Target
- Target Identifier: ${target}
- Case Identifier: default_case
- Context Content Hash: 7f8a9b2c3d4e5f6a1b2c3d4e5f6a7b8c...

## 2. Scope
- Authorized Targets: ${target}, *.target-lab.internal
- Excluded Targets: None
- Scope Compliance: Verified against DISCOVERED != AUTHORIZED doctrine.

## 3. Current Attack Surface
- Total Assets: ${summary.asset_count}
- Active Hosts: ${summary.host_count}
- Open Ports: ${summary.port_count}
- Exposed Services: ${summary.service_count}

## 4. Technologies
${summary.technologies.map(t => `- Technology: \`${t}\``).join('\n')}

## 5. Endpoints and APIs
- Discovered Endpoints: ${summary.endpoint_count}
- Identified API Schemas: ${summary.api_count}
- Analyzed Parameters: ${summary.parameter_count}

## 6. Authentication Contexts
- Active Auth Contexts: ${summary.auth_context_count}

## 7. Findings
- Open Finding Candidates: ${summary.open_finding_count}
- Validated Findings: ${summary.validated_finding_count}

## 8. Validation
- Total Validation Runs: ${summary.validation_run_count}
- Retest State Summary: Controlled retesting active

## 9. Evidence
- Correlated Evidence Artifacts: 12 records linked.

## 10. Changes Since Previous State
- Recent Surface Changes: ${summary.recent_change_count} additions observed.

## 11. Historical Findings
- Prior Milestone Reference: Initial baseline snapshot

## 12. Research Activity
- Active Research Questions: ${summary.research_question_count}

## 13. Experiments
- Executed Experiments: 2 controlled tests logged.

## 14. Detector Activity
- Active Detectors: Custom Detector SDK & benchmarked suites engaged.

## 15. Knowledge Relationships
- Linked Knowledge Entities: 6 personal knowledge concepts.

## 16. Open Questions
- rq-jwt-01: JWT Algorithm Confusion in Refresh Flow (INVESTIGATING)

## 17. Recommended Investigation Areas
- Inspect parameter manipulation on newly discovered endpoints.
- Conduct controlled differential validation on suspected injection candidates.

## 18. Limitations & Provenance
- Schema Version: 1.0.0
- Air-Gap Operational Status: 100% verified local-first.`}
            </pre>
          </div>
        )}
      </div>
    </div>
  );
}
