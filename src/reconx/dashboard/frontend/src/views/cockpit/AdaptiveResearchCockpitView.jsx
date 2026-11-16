import React, { useState, useEffect } from 'react';

// Helper Badge Component
function Badge({ children, variant = 'neutral', size = 'md' }) {
  const styles = {
    neutral: { background: 'rgba(255, 255, 255, 0.08)', color: '#94a3b8' },
    success: { background: 'rgba(16, 185, 129, 0.15)', color: '#10b981', border: '1px solid rgba(16, 185, 129, 0.3)' },
    warning: { background: 'rgba(234, 179, 8, 0.15)', color: '#eab308', border: '1px solid rgba(234, 179, 8, 0.3)' },
    error: { background: 'rgba(239, 68, 68, 0.15)', color: '#ef4444', border: '1px solid rgba(239, 68, 68, 0.3)' },
    info: { background: 'rgba(59, 130, 246, 0.15)', color: '#3b82f6', border: '1px solid rgba(59, 130, 246, 0.3)' },
    purple: { background: 'rgba(168, 85, 247, 0.15)', color: '#c084fc', border: '1px solid rgba(168, 85, 247, 0.3)' },
    outline: { background: 'transparent', border: '1px solid rgba(255, 255, 255, 0.2)', color: '#cbd5e1' },
  };
  const sizeStyles = {
    sm: { padding: '1px 6px', fontSize: '10px' },
    md: { padding: '2px 8px', fontSize: '11px' },
    lg: { padding: '4px 12px', fontSize: '12px' },
  };
  const st = styles[variant] || styles.neutral;
  const sz = sizeStyles[size] || sizeStyles.md;
  return (
    <span
      style={{
        ...st,
        ...sz,
        borderRadius: '9999px',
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

export default function AdaptiveResearchCockpitView({ targetId = 'default' }) {
  const [activeTab, setActiveTab] = useState('proposals');
  const [selectedCase, setSelectedCase] = useState('case-101');
  const [feedback, setFeedback] = useState(null);

  // Core Demo / Lab State
  const [hypotheses, setHypotheses] = useState([
    {
      id: 'hyp-1',
      version: 2,
      title: 'Object-level ownership boundary bypass',
      statement: 'Endpoint /api/v1/tenant/101/documents permits cross-tenant ID enumeration when request header is mutated.',
      status: 'SUPPORTED',
      confidence: 0.82,
      supportingEvidence: ['ev-01', 'ev-02'],
      contradictingEvidence: [],
      lineage: 'REVISED_FROM: hyp-1:v1',
    },
    {
      id: 'hyp-2',
      version: 1,
      title: 'Session Desync Fallback Artifact',
      statement: 'Differential status 200 vs 403 is an artifact of proxy cache expiration rather than access bypass.',
      status: 'WEAKLY_SUPPORTED',
      confidence: 0.35,
      supportingEvidence: ['ev-03'],
      contradictingEvidence: ['ev-01'],
      lineage: 'ALTERNATIVE_TO: hyp-1',
    },
  ]);

  const [assumptions, setAssumptions] = useState([
    {
      id: 'asmp-01',
      statement: 'Target backend requires Bearer authentication for all sub-resources under /api/v1/tenant/.',
      status: 'SUPPORTED',
      confidence: 0.9,
      source: 'RESEARCHER',
    },
    {
      id: 'asmp-02',
      statement: 'Resource ID 204 exists and belongs to a distinct tenant organization.',
      status: 'CONTRADICTED',
      confidence: 0.3,
      source: 'INFERRED',
      invalidatedReason: 'Response body confirms resource ID 204 returned HTTP 404 (non-existent).',
    },
    {
      id: 'asmp-03',
      statement: 'Rate limiting threshold is > 60 requests per minute on export endpoints.',
      status: 'UNTESTED',
      confidence: 0.5,
      source: 'AI_PROPOSAL',
    },
  ]);

  const [gaps, setGaps] = useState([
    {
      id: 'gap-01',
      type: 'MISSING_BASELINE',
      title: 'Missing authenticated baseline for Tenant B user',
      description: 'Requires baseline response for Tenant B credentials to isolate differential status 403.',
      priority: 'HIGH',
      blocking: true,
      resolved: false,
    },
    {
      id: 'gap-02',
      type: 'UNVERIFIED_ENDPOINT',
      title: 'Unverified administrative path /api/v1/admin/export',
      description: 'Step targets an endpoint not confirmed in verified discovery assets.',
      priority: 'HIGH',
      blocking: true,
      resolved: false,
    },
    {
      id: 'gap-03',
      type: 'UNANSWERED_QUESTION',
      title: 'Question: Does token expiry affect tenant parameter?',
      description: 'Open investigative inquiry without pending execution step.',
      priority: 'MEDIUM',
      blocking: false,
      resolved: false,
    },
  ]);

  const [proposals, setProposals] = useState([
    {
      id: 'prop-701',
      planId: 'plan-tenant-eval',
      planVersion: 2,
      reason: 'ASSUMPTION_INVALIDATED',
      rationale: 'Assumption asmp-02 was contradicted (resource 204 is 404). Replacing invalid resource ID with confirmed target ID 202.',
      status: 'READY_FOR_REVIEW',
      addedSteps: [
        { id: 'step-new-1', title: 'Capture Baseline for Tenant B (ID 202)', endpoint: '/api/v1/tenant/202/profile', requests: 1 },
      ],
      removedStepIds: ['step-03'],
      modifiedSteps: [],
      budgetDelta: 0,
      safetyLevelChanged: false,
      newEndpoints: ['/api/v1/tenant/202/profile'],
    },
  ]);

  const [branches, setBranches] = useState([
    {
      id: 'br-101',
      name: 'Branch: Cache Replay Testing',
      hypothesisId: 'hyp-2',
      status: 'ACTIVE',
      rationale: 'Isolate upstream varnish/cdn caching behavior on differential responses.',
    },
  ]);

  const [checkpoints, setCheckpoints] = useState([
    {
      id: 'adchk-01',
      caseId: 'case-101',
      planId: 'plan-tenant-eval',
      planVersion: 1,
      proposalId: 'prop-700',
      timestamp: '2026-09-29 07:15:00 UTC',
    },
  ]);

  const [timeline, setTimeline] = useState([
    { id: 'aev-01', type: 'ASSUMPTION_INVALIDATED', actor: 'researcher', details: 'asmp-02 marked CONTRADICTED', time: '07:18:22' },
    { id: 'aev-02', type: 'HYPOTHESIS_REVISED', actor: 'researcher', details: 'hyp-1 evolved to v2', time: '07:19:04' },
    { id: 'aev-03', type: 'ADAPTATION_PROPOSED', actor: 'adaptive_engine', details: 'Proposal prop-701 drafted', time: '07:20:11' },
    { id: 'aev-04', type: 'ADAPTATION_VALIDATED', actor: 'system', details: 'Scope and budget gates passed', time: '07:20:15' },
  ]);

  const showFeedback = (msg) => {
    setFeedback(msg);
    setTimeout(() => setFeedback(null), 4000);
  };

  // Handlers
  const handleApproveProposal = (propId) => {
    setProposals((prev) =>
      prev.map((p) => (p.id === propId ? { ...p, status: 'APPROVED' } : p))
    );
    setTimeline((prev) => [
      { id: `aev-${Date.now()}`, type: 'ADAPTATION_APPROVED', actor: 'researcher', details: `Proposal ${propId} approved; Plan v3 minted`, time: new Date().toLocaleTimeString() },
      ...prev,
    ]);
    showFeedback(`Proposal ${propId} approved! New Plan version 3 minted.`);
  };

  const handleRejectProposal = (propId) => {
    setProposals((prev) =>
      prev.map((p) => (p.id === propId ? { ...p, status: 'REJECTED' } : p))
    );
    setTimeline((prev) => [
      { id: `aev-${Date.now()}`, type: 'ADAPTATION_REJECTED', actor: 'researcher', details: `Proposal ${propId} rejected`, time: new Date().toLocaleTimeString() },
      ...prev,
    ]);
    showFeedback(`Proposal ${propId} rejected.`);
  };

  const handleToggleAssumption = (asmpId) => {
    setAssumptions((prev) =>
      prev.map((a) => {
        if (a.id === asmpId) {
          const nextStatus = a.status === 'SUPPORTED' ? 'CONTRADICTED' : 'SUPPORTED';
          return { ...a, status: nextStatus };
        }
        return a;
      })
    );
    showFeedback(`Assumption ${asmpId} status updated. Impact analysis triggered.`);
  };

  return (
    <div className="space-y-6 text-text">
      {/* Top Banner & Safety Status */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-border pb-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-bold tracking-tight text-text">Adaptive Research Planning & Hypothesis Evolution</h1>
            <Badge variant="purple" size="sm">Phase 178</Badge>
          </div>
          <p className="text-xs text-text-secondary mt-1">
            Epistemic feedback loop: Evidence changes research plans, but never silently changes execution authority.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="success" size="sm">Loop State: STABLE</Badge>
          <Badge variant="info" size="sm">Budget: 14/50 Requests</Badge>
          <Badge variant="outline" size="sm">Scope: IN_SCOPE_CONFIRMED</Badge>
          <button
            onClick={() => showFeedback('Captured State Snapshot snap-8842 (Plan v2)')}
            className="px-3 py-1.5 bg-surface-secondary hover:bg-surface-hover border border-border rounded text-xs font-semibold text-text"
          >
            Capture Snapshot
          </button>
        </div>
      </div>

      {feedback && (
        <div className="p-3 bg-primary/10 border border-primary/30 rounded text-xs text-primary font-medium flex items-center justify-between">
          <span>{feedback}</span>
          <button onClick={() => setFeedback(null)} className="text-xs opacity-60 hover:opacity-100">✕</button>
        </div>
      )}

      {/* Epistemic Invariant Alert */}
      <div className="p-3 bg-surface-secondary border border-border rounded-lg text-xs flex items-center gap-3">
        <span className="text-warning text-base font-bold">⚠️</span>
        <div className="text-text-secondary">
          <strong className="text-text">Non-Autonomous Execution Invariant:</strong> Proposed plan adaptations, candidate steps, and rival hypotheses are decision-support recommendations only. New endpoints require verified discovery data; modifications require explicit researcher authorization.
        </div>
      </div>

      {/* Navigation Sub-Tabs */}
      <div className="flex border-b border-border space-x-1 overflow-x-auto pb-px">
        {[
          { id: 'proposals', label: 'Plan Adaptation Proposals & Diff', count: proposals.filter(p => p.status === 'READY_FOR_REVIEW').length },
          { id: 'hypotheses', label: 'Hypothesis Evolution & Lineage DAG', count: hypotheses.length },
          { id: 'assumptions', label: 'Assumptions & Impact Analysis', count: assumptions.length },
          { id: 'gaps', label: 'Contradictions & Research Gaps', count: gaps.length },
          { id: 'branches', label: 'Branches & Checkpoints', count: branches.length },
          { id: 'timeline', label: 'Audit Timeline', count: timeline.length },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`px-3 py-2 text-xs font-medium border-b-2 whitespace-nowrap transition-colors flex items-center gap-2 ${
              activeTab === tab.id
                ? 'border-primary text-primary'
                : 'border-transparent text-text-secondary hover:text-text hover:border-border'
            }`}
          >
            {tab.label}
            {tab.count !== undefined && (
              <span className={`px-1.5 py-0.5 rounded-full text-[10px] ${activeTab === tab.id ? 'bg-primary/20 text-primary' : 'bg-surface-secondary text-text-secondary'}`}>
                {tab.count}
              </span>
            )}
          </button>
        ))}
      </div>

      {/* Tab: Plan Adaptation Proposals & Diff */}
      {activeTab === 'proposals' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold uppercase tracking-wider text-text-secondary">Adaptation Proposals Queue</h2>
            <div className="text-xs text-text-secondary">Renewed validation gates: <span className="text-success font-semibold">Active</span></div>
          </div>

          <div className="space-y-4">
            {proposals.map((p) => (
              <div key={p.id} className="p-4 border border-border rounded-lg bg-surface space-y-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-sm font-bold text-primary">{p.id}</span>
                    <Badge variant={p.status === 'READY_FOR_REVIEW' ? 'warning' : (p.status === 'APPROVED' ? 'success' : 'error')} size="sm">
                      {p.status}
                    </Badge>
                    <Badge variant="outline" size="sm">Reason: {p.reason}</Badge>
                  </div>
                  <div className="text-xs text-text-secondary font-mono">
                    Target Plan: {p.planId} (v{p.planVersion} → v{p.planVersion + 1})
                  </div>
                </div>

                <p className="text-xs text-text-secondary bg-surface-secondary p-2.5 rounded border border-border">
                  <strong>Rationale:</strong> {p.rationale}
                </p>

                {/* Diff Viewer */}
                <div className="p-3 bg-surface-secondary/50 border border-border rounded text-xs space-y-2 font-mono">
                  <div className="font-bold text-text text-[11px] uppercase tracking-wider">Visual Plan Diff:</div>
                  <div className="text-success">+ [ADD] {p.addedSteps[0]?.title} (Endpoint: {p.addedSteps[0]?.endpoint})</div>
                  <div className="text-error">- [DEL] Step {p.removedStepIds.join(', ')} (Contradicted resource reference)</div>
                  <div className="text-text-secondary text-[11px] pt-1 border-t border-border flex gap-4">
                    <span>Budget Delta: <strong className="text-text">{p.budgetDelta > 0 ? `+${p.budgetDelta}` : p.budgetDelta} requests</strong></span>
                    <span>Safety Profile: <strong className="text-text">PASSIVE (No Elevation)</strong></span>
                  </div>
                </div>

                {/* Actions */}
                {p.status === 'READY_FOR_REVIEW' && (
                  <div className="flex items-center justify-end gap-2 pt-2 border-t border-border">
                    <button
                      onClick={() => handleRejectProposal(p.id)}
                      className="px-3 py-1.5 bg-surface-secondary hover:bg-surface-hover border border-border text-error rounded text-xs font-semibold"
                    >
                      Reject Adaptation
                    </button>
                    <button
                      onClick={() => handleApproveProposal(p.id)}
                      className="px-4 py-1.5 bg-primary hover:bg-primary/90 text-white rounded text-xs font-bold shadow-sm"
                    >
                      Approve Adaptation (Mint Plan v{p.planVersion + 1})
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab: Hypothesis Evolution & Lineage DAG */}
      {activeTab === 'hypotheses' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold uppercase tracking-wider text-text-secondary">Hypothesis Evolution & DAG Lineage</h2>
            <button
              onClick={() => showFeedback('Alternative rival hypothesis generated: Rival Explanation (Endpoint Default Fallback)')}
              className="px-3 py-1 bg-surface-secondary hover:bg-surface-hover border border-border rounded text-xs font-semibold"
            >
              + Generate Rival Hypothesis
            </button>
          </div>

          <div className="space-y-3">
            {hypotheses.map((h) => (
              <div key={h.id} className="p-4 border border-border rounded-lg bg-surface space-y-2 text-xs">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-text text-sm">{h.title}</span>
                    <Badge variant="purple" size="sm">v{h.version}</Badge>
                    <Badge variant={h.status === 'SUPPORTED' ? 'success' : 'warning'} size="sm">{h.status}</Badge>
                  </div>
                  <div className="text-text-secondary font-mono">Confidence: {(h.confidence * 100).toFixed(0)}%</div>
                </div>
                <div className="text-text-secondary font-mono bg-surface-secondary p-2 rounded">{h.statement}</div>
                <div className="flex items-center justify-between text-[11px] text-text-secondary pt-1">
                  <span>Lineage Edge: <strong className="text-primary font-mono">{h.lineage}</strong></span>
                  <div className="flex items-center gap-2">
                    <span className="text-success">Evidence ({h.supportingEvidence.length})</span>
                    <span className="text-error">Contradicting ({h.contradictingEvidence.length})</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab: Assumptions & Impact Analysis */}
      {activeTab === 'assumptions' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold uppercase tracking-wider text-text-secondary">Explicit Research Assumptions</h2>
            <div className="text-xs text-text-secondary">Contradictions trigger automated impact evaluation</div>
          </div>

          <div className="space-y-3">
            {assumptions.map((a) => (
              <div key={a.id} className="p-4 border border-border rounded-lg bg-surface space-y-2 text-xs">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-primary font-bold">{a.id}</span>
                    <Badge variant={a.status === 'SUPPORTED' ? 'success' : (a.status === 'CONTRADICTED' ? 'error' : 'warning')} size="sm">
                      {a.status}
                    </Badge>
                    <Badge variant="outline" size="sm">Source: {a.source}</Badge>
                  </div>
                  <button
                    onClick={() => handleToggleAssumption(a.id)}
                    className="px-2 py-1 bg-surface-secondary hover:bg-surface-hover border border-border rounded text-[11px] font-semibold"
                  >
                    Toggle Status
                  </button>
                </div>
                <div className="text-text font-medium">{a.statement}</div>
                {a.invalidatedReason && (
                  <div className="p-2 bg-error/10 border border-error/20 rounded text-error text-[11px]">
                    <strong>Contradiction Rationale:</strong> {a.invalidatedReason}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab: Gaps & Contradictions */}
      {activeTab === 'gaps' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold uppercase tracking-wider text-text-secondary">Investigative Gaps & Prioritization</h2>
            <button
              onClick={() => showFeedback('Gaps scanned: 3 open items prioritized by blocking status')}
              className="px-3 py-1 bg-surface-secondary hover:bg-surface-hover border border-border rounded text-xs font-semibold"
            >
              Rescan Gaps
            </button>
          </div>

          <div className="space-y-3">
            {gaps.map((g) => (
              <div key={g.id} className="p-4 border border-border rounded-lg bg-surface space-y-2 text-xs">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Badge variant="error" size="sm">{g.type}</Badge>
                    <span className="font-bold text-text">{g.title}</span>
                    {g.blocking && <Badge variant="error" size="sm">BLOCKING</Badge>}
                  </div>
                  <Badge variant={g.priority === 'HIGH' ? 'warning' : 'neutral'} size="sm">{g.priority}</Badge>
                </div>
                <div className="text-text-secondary">{g.description}</div>
                <div className="flex items-center justify-end pt-2 border-t border-border">
                  <button
                    onClick={() => showFeedback(`Synthesized candidate step for ${g.id}`)}
                    className="px-2.5 py-1 bg-surface-secondary hover:bg-surface-hover border border-border rounded text-[11px] font-semibold text-primary"
                  >
                    Propose Resolving Candidate Step →
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab: Branches & Checkpoints */}
      {activeTab === 'branches' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="space-y-3">
            <h2 className="text-sm font-bold uppercase tracking-wider text-text-secondary">Divergent Branches</h2>
            {branches.map((b) => (
              <div key={b.id} className="p-4 border border-border rounded bg-surface space-y-2 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-text">{b.name}</span>
                  <Badge variant="success" size="sm">{b.status}</Badge>
                </div>
                <div className="text-text-secondary">{b.rationale}</div>
                <div className="text-[11px] text-text-secondary font-mono">Hypothesis: {b.hypothesisId}</div>
              </div>
            ))}
          </div>

          <div className="space-y-3">
            <h2 className="text-sm font-bold uppercase tracking-wider text-text-secondary">Adaptation Checkpoints</h2>
            {checkpoints.map((c) => (
              <div key={c.id} className="p-4 border border-border rounded bg-surface space-y-2 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-primary font-bold">{c.id}</span>
                  <span className="text-[11px] text-text-secondary font-mono">{c.timestamp}</span>
                </div>
                <div className="text-text-secondary">Plan: {c.planId} (v{c.planVersion})</div>
                <div className="pt-2 border-t border-border flex justify-end">
                  <button
                    onClick={() => showFeedback(`Restored research plan state from checkpoint ${c.id}`)}
                    className="px-2.5 py-1 bg-surface-secondary hover:bg-surface-hover border border-border text-[11px] font-semibold text-warning rounded"
                  >
                    Restore Plan State
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab: Audit Timeline */}
      {activeTab === 'timeline' && (
        <div className="space-y-3">
          <h2 className="text-sm font-bold uppercase tracking-wider text-text-secondary">Append-Only Audit Timeline</h2>
          <div className="border border-border rounded bg-surface divide-y divide-border text-xs">
            {timeline.map((evt) => (
              <div key={evt.id} className="p-3 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <span className="font-mono text-text-secondary text-[11px]">{evt.time}</span>
                  <Badge variant="info" size="sm">{evt.type}</Badge>
                  <span className="text-text">{evt.details}</span>
                </div>
                <span className="text-text-secondary font-mono text-[11px]">{evt.actor}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
