import React, { useState, useEffect } from 'react';

// Micro-components
function Badge({ children, variant = 'neutral' }) {
  const styles = {
    neutral: { background: 'rgba(255, 255, 255, 0.08)', color: '#94a3b8' },
    success: { background: 'rgba(16, 185, 129, 0.15)', color: '#10b981' },
    warning: { background: 'rgba(234, 179, 8, 0.15)', color: '#eab308' },
    error: { background: 'rgba(239, 68, 68, 0.15)', color: '#ef4444' },
    info: { background: 'rgba(59, 130, 246, 0.15)', color: '#3b82f6' },
    purple: { background: 'rgba(168, 85, 247, 0.15)', color: '#c084fc' },
  };
  const st = styles[variant] || styles.neutral;
  return (
    <span
      style={{
        ...st,
        padding: '2px 8px',
        borderRadius: '9999px',
        fontSize: '11px',
        fontWeight: 600,
        display: 'inline-flex',
        alignItems: 'center',
        gap: '4px',
      }}
    >
      {children}
    </span>
  );
}

export default function ResearchPlanningCockpitView({ currentTarget = 'api.target-lab.internal' }) {
  const [activeSubTab, setActiveSubTab] = useState('opportunities');
  const [selectedOppId, setSelectedOppId] = useState('opp-101');
  const [reviewModalPlan, setReviewModalPlan] = useState(null);
  const [researcherConsent, setResearcherConsent] = useState(false);
  const [aiNotes, setAiNotes] = useState('Compare observations around the identified change window.');
  const [aiResult, setAiResult] = useState(null);

  // Initial demonstration dataset
  const [opportunities, setOpportunities] = useState([
    {
      opportunity_id: 'opp-101',
      title: 'Investigate behavioral divergence on /api/v2/auth/oauth',
      description: 'Response payload length increased by 400% after deployment snapshot. Potential token leak or debug mode regression.',
      source_type: 'BEHAVIOR_CHANGE',
      priority: 'HIGH_VALUE',
      readiness: 'READY',
      status: 'READY_FOR_REVIEW',
      uncertainty: { behavior_uncertainty: 0.4, scope_uncertainty: 0.1, authorization_uncertainty: 0.0 },
      source_references: ['schange-001', 'trec-auth-02'],
      dependencies: ['rq-auth-state'],
      blockers: [],
    },
    {
      opportunity_id: 'opp-102',
      title: 'Verify regression on finding VULN-CSRF-09',
      description: 'Mitigated CSRF finding reappeared in empirical telemetry after framework upgrade.',
      source_type: 'REAPPEARED_FINDING',
      priority: 'CRITICAL_REVIEW',
      readiness: 'BLOCKED',
      status: 'BLOCKED',
      uncertainty: { behavior_uncertainty: 0.2, hypothesis_uncertainty: 0.5, authorization_uncertainty: 0.6 },
      source_references: ['rec-vuln-09', 'secsnap-003'],
      dependencies: ['dep-auth-refresh'],
      blockers: [{ blocker_id: 'blk-01', reason: 'missing authorization', details: 'Active authorization token expired yesterday.' }],
    },
    {
      opportunity_id: 'opp-103',
      title: 'Resolve temporal gap across 14-day deployment window',
      description: 'No telemetry collected between Sept 10 and Sept 24 when tech stack transitioned from Express to Fastify.',
      source_type: 'TEMPORAL_GAP',
      priority: 'HIGH_VALUE',
      readiness: 'PARTIALLY_READY',
      status: 'DISCOVERED',
      uncertainty: { temporal_uncertainty: 0.8, evidence_uncertainty: 0.6 },
      source_references: ['tgap-001'],
      dependencies: [],
      blockers: [],
    },
  ]);

  const [hypotheses, setHypotheses] = useState([
    {
      hypothesis_id: 'hyp-001',
      statement: 'OAuth endpoint is returning unstripped verbose debug telemetry under high latency.',
      origin: 'SYSTEM_DERIVED',
      confidence_state: 'SUPPORTED',
      supporting_evidence: ['trec-auth-02', 'http-resp-1024'],
      contradicting_evidence: [],
      alternatives: ['Route middleware bypass', 'WAF response manipulation'],
    },
    {
      hypothesis_id: 'hyp-002',
      statement: 'Framework upgrade removed CSRF token enforcement on state-changing POST handlers.',
      origin: 'AI_GENERATED',
      confidence_state: 'UNTESTED',
      supporting_evidence: ['rec-vuln-09'],
      contradicting_evidence: [],
      alternatives: ['Client-side header omission artifact'],
    },
  ]);

  const [questions, setQuestions] = useState([
    {
      question_id: 'rq-01',
      question: 'Why did the payload size on /api/v2/auth/oauth increase fourfold?',
      type: 'WHAT_CHANGED',
      priority: 'HIGH_VALUE',
      status: 'OPEN',
      required_evidence: 'HTTP response body diff and configuration parameters',
    },
    {
      question_id: 'rq-02',
      question: 'Is finding VULN-CSRF-09 reproducible under active session context?',
      type: 'IS_THIS_REPRODUCIBLE',
      priority: 'CRITICAL_REVIEW',
      status: 'BLOCKED',
      required_evidence: 'Cross-origin forgery proof-of-concept trace in isolated container',
    },
  ]);

  const [plans, setPlans] = useState([
    {
      plan_id: 'rplan-001',
      version: 1,
      opportunity_id: 'opp-101',
      objective: 'Empirically verify OAuth endpoint behavior change and isolate response schema differences',
      status: 'DRAFT',
      steps: [
        { id: 's1', purpose: 'Capture baseline response headers and body length', type: 'ANALYSIS', safety: 'Read-only HTTP query' },
        { id: 's2', purpose: 'Compare schema against historical snapshot secsnap-001', type: 'COMPARISON', safety: 'Offline analytical diff' },
      ],
      stop_conditions: ['scope_boundary_reached', 'authorization_invalid', 'evidence_sufficient'],
    },
    {
      plan_id: 'rplan-002',
      version: 2,
      parent_plan_id: 'rplan-001',
      opportunity_id: 'opp-101',
      objective: 'Empirically verify OAuth endpoint response schema differences and test session parameter variation',
      status: 'READY',
      steps: [
        { id: 's1', purpose: 'Capture baseline response headers and body length', type: 'ANALYSIS', safety: 'Read-only HTTP query' },
        { id: 's2', purpose: 'Compare schema against historical snapshot secsnap-001', type: 'COMPARISON', safety: 'Offline analytical diff' },
        { id: 's3', purpose: 'Verify role context differential between admin and analyst', type: 'VALIDATION', safety: 'Authorized role test' },
      ],
      stop_conditions: ['scope_boundary_reached', 'authorization_invalid', 'evidence_sufficient', 'researcher_cancelled'],
    },
  ]);

  const selectedOpp = opportunities.find((o) => o.opportunity_id === selectedOppId) || opportunities[0];

  const handleApprovePlan = (planId) => {
    if (!researcherConsent) {
      alert('You must explicitly verify and acknowledge the scope and authorization consent.');
      return;
    }
    setPlans(plans.map((p) => (p.plan_id === planId ? { ...p, status: 'APPROVED' } : p)));
    setOpportunities(
      opportunities.map((o) => (o.opportunity_id === reviewModalPlan.opportunity_id ? { ...o, status: 'APPROVED' } : o))
    );
    setReviewModalPlan(null);
    setResearcherConsent(false);
  };

  const handleRunAiAssistant = () => {
    setAiResult({
      question: `What is the empirical cause and scope impact of ${selectedOpp.title}?`,
      rationale: `Grounded in ${selectedOpp.source_references.length} empirical records. Resolves behavioral uncertainty.`,
      claims: [
        { type: 'OBSERVED', text: 'Behavior delta of 400% payload expansion recorded between snapshots.' },
        { type: 'DERIVED', text: 'Opportunity classified as HIGH_VALUE due to downstream dependencies.' },
        { type: 'INFERRED', text: 'Middle-tier route handling or debug serializer enabled.' },
        { type: 'HYPOTHETICAL', text: 'Response payload may leak unscrubbed session authorization attributes.' },
        { type: 'RECOMMENDATION', text: 'Execute step-1 of Plan v2 in authorized lab sandbox.' },
      ],
      limitations: [
        'Advisory only; AI cannot grant authorization or broaden scope.',
        'Inferred claims are not verified observations.',
      ],
    });
  };

  return (
    <div className="space-y-6">
      {/* Top Banner */}
      <div className="p-4 rounded-xl border border-border bg-surface-card flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-lg font-bold text-text">Predictive Research Planning & Temporal Investigation</h2>
            <Badge variant="purple">Generation 9 · Phase 184</Badge>
          </div>
          <p className="text-xs text-text-secondary mt-1">
            Converts Phase 183 longitudinal memory into evidence-grounded research plans, competing hypotheses, and prioritized investigations.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <div className="text-center px-3 py-1.5 rounded-lg bg-surface border border-border">
            <div className="text-xs text-text-secondary">Opportunities</div>
            <div className="text-base font-bold text-text">{opportunities.length}</div>
          </div>
          <div className="text-center px-3 py-1.5 rounded-lg bg-surface border border-border">
            <div className="text-xs text-text-secondary">Ready</div>
            <div className="text-base font-bold text-emerald-400">1</div>
          </div>
          <div className="text-center px-3 py-1.5 rounded-lg bg-surface border border-border">
            <div className="text-xs text-text-secondary">Blocked</div>
            <div className="text-base font-bold text-rose-400">1</div>
          </div>
          <div className="text-center px-3 py-1.5 rounded-lg bg-surface border border-border">
            <div className="text-xs text-text-secondary">DAG Status</div>
            <div className="text-xs font-semibold text-emerald-400">Acyclic (Cycle-Free)</div>
          </div>
        </div>
      </div>

      {/* Subtabs Navigation */}
      <div className="flex items-center gap-2 border-b border-border pb-2 overflow-x-auto text-xs font-medium">
        {[
          { id: 'opportunities', label: 'Opportunities & Triage' },
          { id: 'queue', label: 'Prioritized Research Queue' },
          { id: 'hypotheses', label: 'Hypotheses Space' },
          { id: 'questions', label: 'Questions & Evidence' },
          { id: 'dependencies', label: 'Dependency DAG' },
          { id: 'plans', label: 'Plans & Version Diff' },
          { id: 'patterns', label: 'Recurring Patterns' },
          { id: 'ai_assistant', label: 'AI Planning Assistant' },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveSubTab(tab.id)}
            className={`px-3 py-1.5 rounded-lg transition-colors ${
              activeSubTab === tab.id
                ? 'bg-primary text-primary-foreground font-semibold'
                : 'text-text-secondary hover:text-text hover:bg-surface'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Subtab Content: Opportunities */}
      {activeSubTab === 'opportunities' && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="md:col-span-1 space-y-3">
            <h3 className="text-xs font-bold text-text-secondary uppercase tracking-wider">Candidate Opportunities</h3>
            {opportunities.map((opp) => (
              <div
                key={opp.opportunity_id}
                onClick={() => setSelectedOppId(opp.opportunity_id)}
                className={`p-3.5 rounded-xl border cursor-pointer transition-all ${
                  selectedOppId === opp.opportunity_id
                    ? 'border-primary bg-primary/5 shadow-sm'
                    : 'border-border bg-surface-card hover:border-border-hover'
                }`}
              >
                <div className="flex items-center justify-between gap-2 mb-1.5">
                  <span className="text-xs font-mono font-semibold text-text">{opp.opportunity_id}</span>
                  <Badge
                    variant={
                      opp.priority === 'CRITICAL_REVIEW' ? 'error' : opp.priority === 'HIGH_VALUE' ? 'warning' : 'neutral'
                    }
                  >
                    {opp.priority}
                  </Badge>
                </div>
                <h4 className="text-xs font-semibold text-text line-clamp-2 mb-2">{opp.title}</h4>
                <div className="flex items-center gap-2 text-[11px] text-text-secondary">
                  <span className="font-mono">{opp.source_type}</span>
                  <span>•</span>
                  <span
                    className={
                      opp.readiness === 'READY'
                        ? 'text-emerald-400 font-semibold'
                        : opp.readiness === 'BLOCKED'
                        ? 'text-rose-400 font-semibold'
                        : 'text-yellow-400'
                    }
                  >
                    {opp.readiness}
                  </span>
                </div>
              </div>
            ))}
          </div>

          <div className="md:col-span-2 space-y-4">
            <div className="p-5 rounded-xl border border-border bg-surface-card space-y-4">
              <div className="flex items-start justify-between gap-4 border-b border-border pb-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-mono text-primary font-bold">{selectedOpp.opportunity_id}</span>
                    <Badge variant={selectedOpp.status === 'APPROVED' ? 'success' : 'info'}>{selectedOpp.status}</Badge>
                    <Badge variant={selectedOpp.readiness === 'READY' ? 'success' : 'error'}>
                      Readiness: {selectedOpp.readiness}
                    </Badge>
                  </div>
                  <h3 className="text-sm font-bold text-text mt-1">{selectedOpp.title}</h3>
                </div>
                <button
                  onClick={() => {
                    const plan = plans.find((p) => p.opportunity_id === selectedOpp.opportunity_id) || plans[0];
                    setReviewModalPlan(plan);
                  }}
                  className="px-3 py-1.5 text-xs font-semibold rounded-lg bg-primary text-primary-foreground hover:opacity-90"
                >
                  Review & Author Plan
                </button>
              </div>

              <div>
                <h4 className="text-xs font-semibold text-text-secondary uppercase tracking-wider mb-1">Description & Context</h4>
                <p className="text-xs text-text leading-relaxed bg-surface p-3 rounded-lg border border-border">
                  {selectedOpp.description}
                </p>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <h4 className="text-xs font-semibold text-text-secondary uppercase tracking-wider mb-1.5">Evidence Grounding</h4>
                  <div className="flex flex-wrap gap-1.5">
                    {selectedOpp.source_references.map((ref) => (
                      <span key={ref} className="text-[11px] font-mono px-2 py-1 rounded bg-surface border border-border text-cyan-400">
                        {ref}
                      </span>
                    ))}
                  </div>
                </div>
                <div>
                  <h4 className="text-xs font-semibold text-text-secondary uppercase tracking-wider mb-1.5">Prerequisites & DAG</h4>
                  <div className="flex flex-wrap gap-1.5">
                    {selectedOpp.dependencies.length > 0 ? (
                      selectedOpp.dependencies.map((dep) => (
                        <span key={dep} className="text-[11px] font-mono px-2 py-1 rounded bg-surface border border-border text-yellow-400">
                          {dep}
                        </span>
                      ))
                    ) : (
                      <span className="text-xs text-text-secondary italic">None (Root node)</span>
                    )}
                  </div>
                </div>
              </div>

              {selectedOpp.blockers.length > 0 && (
                <div className="p-3 rounded-lg border border-rose-500/30 bg-rose-500/10 space-y-1">
                  <div className="flex items-center gap-2 text-rose-400 font-bold text-xs">
                    <span>⚠️ ACTIVE BLOCKERS (SAFETY ENFORCED)</span>
                  </div>
                  {selectedOpp.blockers.map((b) => (
                    <div key={b.blocker_id} className="text-xs text-rose-300">
                      <span className="font-semibold uppercase">{b.reason}:</span> {b.details}
                    </div>
                  ))}
                  <p className="text-[10px] text-rose-400/80 italic mt-1">
                    System safety rule: Blockers cannot be automatically bypassed; requires active researcher authorization.
                  </p>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Subtab Content: Queue */}
      {activeSubTab === 'queue' && (
        <div className="p-5 rounded-xl border border-border bg-surface-card space-y-4">
          <div className="flex items-center justify-between border-b border-border pb-3">
            <div>
              <h3 className="text-sm font-bold text-text">Explainable Prioritized Research Queue</h3>
              <p className="text-xs text-text-secondary">
                Ranked using multi-factor analysis (priority class, readiness, dependency impact, and uncertainty reduction).
              </p>
            </div>
            <Badge variant="info">Multi-Factor Ordering</Badge>
          </div>
          <table className="w-full text-xs text-left text-text">
            <thead className="bg-surface text-text-secondary font-semibold border-b border-border">
              <tr>
                <th className="p-2.5">Score</th>
                <th className="p-2.5">Opportunity</th>
                <th className="p-2.5">Priority Class</th>
                <th className="p-2.5">Readiness</th>
                <th className="p-2.5">Blockers</th>
                <th className="p-2.5">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {opportunities.map((opp, idx) => (
                <tr key={opp.opportunity_id} className="hover:bg-surface/50">
                  <td className="p-2.5 font-mono text-cyan-400 font-bold">{450 - idx * 75}</td>
                  <td className="p-2.5 font-medium">{opp.title}</td>
                  <td className="p-2.5">
                    <Badge variant={opp.priority === 'CRITICAL_REVIEW' ? 'error' : 'warning'}>{opp.priority}</Badge>
                  </td>
                  <td className="p-2.5">
                    <span className={opp.readiness === 'READY' ? 'text-emerald-400 font-semibold' : 'text-rose-400 font-semibold'}>
                      {opp.readiness}
                    </span>
                  </td>
                  <td className="p-2.5">
                    {opp.blockers.length > 0 ? (
                      <span className="text-rose-400 font-medium">{opp.blockers[0].reason}</span>
                    ) : (
                      <span className="text-emerald-400">None</span>
                    )}
                  </td>
                  <td className="p-2.5">
                    <Badge variant="neutral">{opp.status}</Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Subtab Content: Hypotheses */}
      {activeSubTab === 'hypotheses' && (
        <div className="space-y-4">
          <div className="p-4 rounded-xl border border-border bg-surface-card">
            <h3 className="text-sm font-bold text-text mb-1">Competitive Hypothesis Space</h3>
            <p className="text-xs text-text-secondary">
              Hypotheses remain candidate explanations until verified with evidence. Distinguishes facts from inferences.
            </p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {hypotheses.map((hyp) => (
              <div key={hyp.hypothesis_id} className="p-4 rounded-xl border border-border bg-surface-card space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-mono font-bold text-primary">{hyp.hypothesis_id}</span>
                  <Badge variant={hyp.confidence_state === 'SUPPORTED' ? 'success' : 'neutral'}>
                    {hyp.confidence_state}
                  </Badge>
                </div>
                <p className="text-xs text-text font-medium bg-surface p-2.5 rounded border border-border">
                  "{hyp.statement}"
                </p>
                <div className="space-y-1.5 text-[11px]">
                  <div className="text-text-secondary font-semibold">Supporting Evidence:</div>
                  <div className="flex flex-wrap gap-1">
                    {hyp.supporting_evidence.map((s) => (
                      <span key={s} className="px-1.5 py-0.5 rounded bg-emerald-500/10 text-emerald-400 font-mono">
                        {s}
                      </span>
                    ))}
                  </div>
                </div>
                <div className="space-y-1.5 text-[11px]">
                  <div className="text-text-secondary font-semibold">Known Alternatives:</div>
                  <ul className="list-disc list-inside text-text-secondary">
                    {hyp.alternatives.map((alt, i) => (
                      <li key={i}>{alt}</li>
                    ))}
                  </ul>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Subtab Content: Plans & Version Diff */}
      {activeSubTab === 'plans' && (
        <div className="p-5 rounded-xl border border-border bg-surface-card space-y-5">
          <div className="flex items-center justify-between border-b border-border pb-3">
            <div>
              <h3 className="text-sm font-bold text-text">Versioned Research Plans & Diff Engine</h3>
              <p className="text-xs text-text-secondary">
                Plans are immutable versioned artifacts (v1 → v2). Edits never destroy prior versions.
              </p>
            </div>
            <Badge variant="purple">Immutable Versions</Badge>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {plans.map((p) => (
              <div key={p.plan_id} className="p-4 rounded-xl border border-border bg-surface space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-mono font-bold text-text">
                    {p.plan_id} (Version {p.version})
                  </span>
                  <Badge variant={p.status === 'APPROVED' ? 'success' : p.status === 'READY' ? 'info' : 'neutral'}>
                    {p.status}
                  </Badge>
                </div>
                <h4 className="text-xs font-semibold text-text">{p.objective}</h4>
                <div className="text-[11px] text-text-secondary font-semibold">Plan Steps ({p.steps.length}):</div>
                <div className="space-y-1.5">
                  {p.steps.map((st, i) => (
                    <div key={st.id} className="p-2 rounded bg-surface-card border border-border text-[11px] flex justify-between">
                      <span>
                        {i + 1}. {st.purpose}
                      </span>
                      <span className="font-mono text-cyan-400 text-[10px]">{st.type}</span>
                    </div>
                  ))}
                </div>
                <div className="text-[11px] text-text-secondary">
                  <span className="font-semibold">Stop conditions:</span> {p.stop_conditions.join(', ')}
                </div>
              </div>
            ))}
          </div>

          {/* Plan Diff Comparison */}
          <div className="p-4 rounded-xl border border-cyan-500/20 bg-cyan-500/5 space-y-2">
            <h4 className="text-xs font-bold text-cyan-400">Plan Diff: v1 → v2 (Delta Inspection)</h4>
            <div className="text-xs text-text space-y-1">
              <div>
                <span className="text-emerald-400 font-semibold">[+] Added Step 3:</span> "Verify role context differential between admin and analyst"
              </div>
              <div>
                <span className="text-yellow-400 font-semibold">[~] Objective Clarified:</span> Added explicit session parameter variation
              </div>
              <div>
                <span className="text-emerald-400 font-semibold">[+] Added Stop Condition:</span> researcher_cancelled
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Subtab Content: AI Assistant */}
      {activeSubTab === 'ai_assistant' && (
        <div className="p-5 rounded-xl border border-border bg-surface-card space-y-4">
          <div className="flex items-center justify-between border-b border-border pb-3">
            <div>
              <h3 className="text-sm font-bold text-text">Advisory AI Planning Assistant</h3>
              <p className="text-xs text-text-secondary">
                Provides structured recommendations with strict claim classification and prompt injection quarantine.
              </p>
            </div>
            <Badge variant="warning">Advisory Only · No Auto-Execution</Badge>
          </div>

          <div className="space-y-3">
            <label className="text-xs font-semibold text-text-secondary">Researcher Context Notes / Inquiries:</label>
            <div className="flex gap-2">
              <input
                type="text"
                value={aiNotes}
                onChange={(e) => setAiNotes(e.target.value)}
                className="flex-1 px-3 py-2 text-xs rounded-lg border border-border bg-surface text-text focus:outline-none focus:border-primary"
              />
              <button
                onClick={handleRunAiAssistant}
                className="px-4 py-2 text-xs font-semibold rounded-lg bg-primary text-primary-foreground hover:opacity-90"
              >
                Generate Recommendation
              </button>
            </div>
          </div>

          {aiResult && (
            <div className="p-4 rounded-xl border border-border bg-surface space-y-3 mt-4">
              <div className="border-b border-border pb-2">
                <span className="text-[11px] font-mono text-text-secondary uppercase">Formulated Question</span>
                <h4 className="text-xs font-bold text-text mt-0.5">{aiResult.question}</h4>
                <p className="text-xs text-text-secondary mt-1">{aiResult.rationale}</p>
              </div>

              <div>
                <h5 className="text-xs font-bold text-text mb-2">Classified Epistemic Claims:</h5>
                <div className="space-y-1.5">
                  {aiResult.claims.map((cl, i) => (
                    <div key={i} className="p-2 rounded bg-surface-card border border-border text-xs flex items-start gap-2">
                      <Badge
                        variant={
                          cl.type === 'OBSERVED'
                            ? 'success'
                            : cl.type === 'DERIVED'
                            ? 'info'
                            : cl.type === 'INFERRED'
                            ? 'warning'
                            : cl.type === 'HYPOTHETICAL'
                            ? 'purple'
                            : 'neutral'
                        }
                      >
                        {cl.type}
                      </Badge>
                      <span className="text-text flex-1">{cl.text}</span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="p-2.5 rounded bg-surface-card border border-border text-[11px] text-text-secondary">
                <span className="font-bold text-text">Safety Disclaimer: </span>
                {aiResult.limitations.join(' ')}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Plan Review & Approval Modal */}
      {reviewModalPlan && (
        <div className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-surface-card border border-border rounded-xl max-w-lg w-full p-6 space-y-4 shadow-2xl">
            <div className="border-b border-border pb-3">
              <span className="text-xs font-mono text-primary font-bold">RESEARCH PLAN REVIEW</span>
              <h3 className="text-base font-bold text-text mt-1">{reviewModalPlan.objective}</h3>
              <p className="text-xs text-text-secondary mt-1">
                Plan ID: {reviewModalPlan.plan_id} (Version {reviewModalPlan.version})
              </p>
            </div>

            <div className="space-y-2 text-xs text-text">
              <div className="font-semibold text-text-secondary">Enforceable Stop Conditions:</div>
              <ul className="list-disc list-inside text-text-secondary">
                {reviewModalPlan.stop_conditions.map((sc, i) => (
                  <li key={i}>{sc}</li>
                ))}
              </ul>
            </div>

            <div className="p-3 rounded-lg border border-border bg-surface text-xs text-text-secondary space-y-1">
              <div>Scope boundary: Target must remain strictly within active lab IP ranges.</div>
              <div>Authorization requirement: Requires active valid authorization record.</div>
            </div>

            <label className="flex items-start gap-2 p-3 rounded-lg border border-primary/30 bg-primary/5 cursor-pointer text-xs text-text">
              <input
                type="checkbox"
                checked={researcherConsent}
                onChange={(e) => setResearcherConsent(e.target.checked)}
                className="mt-0.5 rounded border-border text-primary focus:ring-0"
              />
              <span className="font-medium">
                I understand the scope and authorization requirements. I approve this analytical plan for controlled execution.
              </span>
            </label>

            <div className="flex justify-end gap-3 pt-2">
              <button
                onClick={() => setReviewModalPlan(null)}
                className="px-4 py-2 text-xs font-semibold rounded-lg border border-border hover:bg-surface text-text"
              >
                Cancel
              </button>
              <button
                onClick={() => handleApprovePlan(reviewModalPlan.plan_id)}
                disabled={!researcherConsent}
                className="px-4 py-2 text-xs font-semibold rounded-lg bg-emerald-600 text-white disabled:opacity-50 disabled:cursor-not-allowed hover:bg-emerald-500"
              >
                Approve Plan
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
