import React, { useState, useEffect } from 'react';

// Reusable micro-components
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

export default function ResearchPortfolioCockpitView({ currentPortfolioId = 'port-auth-matrix' }) {
  const [activeSubTab, setActiveSubTab] = useState('overview');
  const [selectedEdge, setSelectedEdge] = useState(null);
  const [comparisonTargetA, setComparisonTargetA] = useState('camp-auth-v1');
  const [comparisonTargetB, setComparisonTargetB] = useState('camp-auth-v2');

  // Interactive mock / state entities
  const [portfolio, setPortfolio] = useState({
    id: currentPortfolioId,
    name: 'Longitudinal Authentication Research Portfolio',
    objective: 'Systematic analysis of token lifetimes, tenant boundary isolation, and OAuth/SAML divergence across distributed environments.',
    status: 'ACTIVE',
    version: 3,
    campaigns: ['camp-auth-v1', 'camp-auth-v2', 'camp-lab-repro', 'camp-oauth-ext'],
    limitations: [
      'Lab environments may not mirror real-world multi-region clock skews.',
      'SAML assertions limited to synthetic IdP configurations.',
    ],
  });

  const [health, setHealth] = useState({
    overall_status: 'HEALTHY',
    active_campaigns: 2,
    open_conflicts: 1,
    open_gaps: 2,
    unresolved_relationships: 1,
    duplicate_candidates: 1,
  });

  const [relationships, setRelationships] = useState([
    {
      id: 'crel-01',
      source: 'camp-auth-v1',
      target: 'camp-auth-v2',
      type: 'FOLLOW_UP',
      reason: 'Version 2 follows version 1 after deployment of PKCE enforcement patch.',
      confidence: 'CONFIRMED',
      provenance: 'RESEARCHER',
      created_at: '2026-09-20 14:10:00',
    },
    {
      id: 'crel-02',
      source: 'camp-auth-v1',
      target: 'camp-lab-repro',
      type: 'REPRODUCES',
      reason: 'Controlled local docker reproduction of session fixation behavior.',
      confidence: 'CONFIRMED',
      provenance: 'RESEARCHER',
      created_at: '2026-09-22 10:15:00',
    },
    {
      id: 'crel-03',
      source: 'camp-auth-v2',
      target: 'camp-oauth-ext',
      type: 'COMPARES_WITH',
      reason: 'Candidate comparative evaluation of external identity provider integration.',
      confidence: 'CANDIDATE',
      provenance: 'AI_ADVISORY',
      created_at: '2026-09-28 16:30:00',
    },
  ]);

  const [duplicates, setDuplicates] = useState([
    {
      id: 'dupc-101',
      campaign_a: 'camp-auth-v1',
      campaign_b: 'camp-auth-v2',
      category: 'HIGH_OVERLAP',
      confidence: 0.85,
      matching_objective: true,
      matching_target: true,
      matching_tech: true,
      differences: ['Application release version 1.2 vs 2.0', 'PKCE configuration flags'],
      action_taken: 'NONE',
    },
  ]);

  const [conflicts, setConflicts] = useState([
    {
      id: 'conf-201',
      campaigns: ['camp-auth-v1', 'camp-auth-v2'],
      claims: {
        'camp-auth-v1': 'RefreshToken replay succeeds indefinitely without rotation revocation.',
        'camp-auth-v2': 'RefreshToken reuse immediately revokes child access token family.',
      },
      contexts: {
        'camp-auth-v1': { environment: 'Legacy Staging (v1.2)', idp: 'Local Keycloak' },
        'camp-auth-v2': { environment: 'Hardened Production Candidate (v2.0)', idp: 'Keycloak with Family Revocation' },
      },
      status: 'CONTEXTUALIZED',
      resolution: 'Difference explained by backend family-revocation security feature rollout in v2.0.',
    },
  ]);

  const [gaps, setGaps] = useState([
    {
      id: 'pgap-301',
      title: 'Missing comparison between Okta and AzureAD session lifetimes',
      gap_type: 'COMPARISON',
      status: 'OPEN',
      source_campaigns: ['camp-auth-v2', 'camp-oauth-ext'],
    },
    {
      id: 'pgap-302',
      title: 'Unverified reproduction of token revocation race condition in production cluster',
      gap_type: 'REPRODUCTION',
      status: 'OPEN',
      source_campaigns: ['camp-lab-repro'],
    },
  ]);

  const [queueItems, setQueueItems] = useState([
    {
      id: 'pq-401',
      type: 'RELATIONSHIP_REVIEW',
      priority: 'HIGH',
      title: 'Review Candidate Relationship crel-03 (AI suggested)',
      explanation: 'Unverified cross-campaign edge linking v2 and external OAuth.',
      status: 'PENDING',
    },
    {
      id: 'pq-402',
      type: 'DUPLICATE_REVIEW',
      priority: 'NORMAL',
      title: 'Evaluate overlap between Auth v1 and Auth v2',
      explanation: 'High overlap candidate requires researcher determination (MERGE_CONCEPTUALLY vs KEEP_SEPARATE).',
      status: 'PENDING',
    },
  ]);

  const handleDuplicateAction = (dupId, action) => {
    setDuplicates((prev) =>
      prev.map((d) => (d.id === dupId ? { ...d, action_taken: action } : d))
    );
  };

  const handleConfirmRelationship = (relId) => {
    setRelationships((prev) =>
      prev.map((r) => (r.id === relId ? { ...r, confidence: 'CONFIRMED' } : r))
    );
  };

  return (
    <div className="space-y-6">
      {/* Top Banner / Disclaimer */}
      <div className="bg-surface border border-border rounded-lg p-5">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-xl font-bold tracking-tight text-text">Research Portfolio Cockpit</h2>
              <Badge variant="purple">Phase 182</Badge>
              <Badge variant={portfolio.status === 'ACTIVE' ? 'success' : 'neutral'}>
                {portfolio.status}
              </Badge>
            </div>
            <p className="text-xs text-text-secondary mt-1 max-w-3xl">
              {portfolio.objective}
            </p>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => alert('Snapshot captured: SHA-256 c4f89d...')}
              className="px-3 py-1.5 bg-blue-600 hover:bg-blue-700 text-white rounded text-xs font-semibold shadow"
            >
              Capture Portfolio Snapshot
            </button>
          </div>
        </div>

        {/* Epistemic Safety Boundary Disclaimer */}
        <div className="mt-4 p-3 bg-surface-secondary border border-border rounded text-[11px] text-text-secondary flex items-start gap-2">
          <span className="text-yellow-400 font-bold">INVARIANT:</span>
          <span>
            A Portfolio is strictly an organizational and analytical layer. Portfolio membership NEVER grants execution scope,
            authorization, credentials, or target permissions. Evidence remains case-owned. SIMILAR ≠ SAME.
          </span>
        </div>
      </div>

      {/* Navigation Sub-Tabs */}
      <div className="flex border-b border-border gap-2 overflow-x-auto text-xs font-medium">
        {[
          { id: 'overview', label: 'Overview & Health' },
          { id: 'graph', label: 'Research Lineage DAG' },
          { id: 'compare', label: 'Campaign Compare (Similar vs Same)' },
          { id: 'duplicates', label: 'Duplicate Review' },
          { id: 'conflicts', label: 'Conflicts & Contradictions' },
          { id: 'continuity', label: 'Continuity & Follow-Ups' },
          { id: 'knowledge', label: 'Knowledge Reuse' },
          { id: 'queue', label: 'Work Queue & Gaps' },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveSubTab(tab.id)}
            className={`pb-2.5 px-3 whitespace-nowrap transition-colors border-b-2 ${
              activeSubTab === tab.id
                ? 'border-blue-500 text-blue-400 font-bold'
                : 'border-transparent text-text-secondary hover:text-text hover:border-border'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* SUB-PANEL 1: Overview & Health */}
      {activeSubTab === 'overview' && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 md:grid-cols-6 gap-3">
            <div className="bg-surface border border-border rounded-lg p-3">
              <div className="text-[11px] text-text-secondary uppercase font-mono">Status</div>
              <div className="text-lg font-bold text-green-400 mt-1">{health.overall_status}</div>
            </div>
            <div className="bg-surface border border-border rounded-lg p-3">
              <div className="text-[11px] text-text-secondary uppercase font-mono">Campaigns</div>
              <div className="text-lg font-bold text-text mt-1">{portfolio.campaigns.length}</div>
            </div>
            <div className="bg-surface border border-border rounded-lg p-3">
              <div className="text-[11px] text-text-secondary uppercase font-mono">Relationships</div>
              <div className="text-lg font-bold text-blue-400 mt-1">{relationships.length}</div>
            </div>
            <div className="bg-surface border border-border rounded-lg p-3">
              <div className="text-[11px] text-text-secondary uppercase font-mono">Open Conflicts</div>
              <div className="text-lg font-bold text-yellow-400 mt-1">{health.open_conflicts}</div>
            </div>
            <div className="bg-surface border border-border rounded-lg p-3">
              <div className="text-[11px] text-text-secondary uppercase font-mono">Open Gaps</div>
              <div className="text-lg font-bold text-purple-400 mt-1">{health.open_gaps}</div>
            </div>
            <div className="bg-surface border border-border rounded-lg p-3">
              <div className="text-[11px] text-text-secondary uppercase font-mono">Duplicate Alert</div>
              <div className="text-lg font-bold text-orange-400 mt-1">{health.duplicate_candidates}</div>
            </div>
          </div>

          <div className="bg-surface border border-border rounded-lg p-4 space-y-3">
            <h3 className="text-sm font-semibold text-text">Attached Research Campaigns</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {portfolio.campaigns.map((cid) => (
                <div key={cid} className="p-3 bg-surface-secondary border border-border rounded text-xs flex justify-between items-center">
                  <div>
                    <span className="font-bold text-blue-400">{cid}</span>
                    <p className="text-[11px] text-text-secondary mt-0.5">Role: Primary Campaign Member</p>
                  </div>
                  <Badge variant="neutral">ATTACHED</Badge>
                </div>
              ))}
            </div>
          </div>

          <div className="bg-surface border border-border rounded-lg p-4 space-y-2">
            <h3 className="text-sm font-semibold text-text">Portfolio Scope Limitations</h3>
            <ul className="list-disc list-inside text-xs text-text-secondary space-y-1">
              {portfolio.limitations.map((lim, idx) => (
                <li key={idx}>{lim}</li>
              ))}
            </ul>
          </div>
        </div>
      )}

      {/* SUB-PANEL 2: Research Lineage DAG */}
      {activeSubTab === 'graph' && (
        <div className="space-y-4">
          <div className="flex justify-between items-center">
            <div>
              <h3 className="text-sm font-semibold text-text">Cross-Campaign Lineage & Evolution Graph</h3>
              <p className="text-xs text-text-secondary">Chronological follow-up and reproduction DAG preserving provenance.</p>
            </div>
            <Badge variant="info">3 Nodes | 3 Directed Edges</Badge>
          </div>

          <div className="bg-surface border border-border rounded-lg p-6 flex flex-col md:flex-row items-center justify-around gap-6">
            <div className="p-4 bg-surface-secondary border-2 border-blue-500 rounded-lg text-center w-52 shadow">
              <div className="text-xs font-bold text-text">camp-auth-v1</div>
              <div className="text-[10px] text-text-secondary mt-1">Initial Auth Baseline</div>
              <Badge variant="neutral" size="sm">COMPLETED</Badge>
            </div>

            <div className="flex flex-col items-center">
              <span className="text-[10px] font-mono text-text-secondary">FOLLOW_UP (PKCE rollout)</span>
              <span className="text-blue-400 font-bold text-xl">➔</span>
              <button
                onClick={() => setSelectedEdge(relationships[0])}
                className="text-[10px] text-blue-400 underline hover:text-blue-300 mt-1"
              >
                Inspect Edge
              </button>
            </div>

            <div className="p-4 bg-surface-secondary border-2 border-green-500 rounded-lg text-center w-52 shadow">
              <div className="text-xs font-bold text-text">camp-auth-v2</div>
              <div className="text-[10px] text-text-secondary mt-1">Post-Update Hardening</div>
              <Badge variant="success" size="sm">ACTIVE</Badge>
            </div>

            <div className="flex flex-col items-center">
              <span className="text-[10px] font-mono text-text-secondary">COMPARES_WITH</span>
              <span className="text-purple-400 font-bold text-xl">➔</span>
              <button
                onClick={() => setSelectedEdge(relationships[2])}
                className="text-[10px] text-purple-400 underline hover:text-purple-300 mt-1"
              >
                Inspect Edge
              </button>
            </div>

            <div className="p-4 bg-surface-secondary border-2 border-purple-500 rounded-lg text-center w-52 shadow">
              <div className="text-xs font-bold text-text">camp-oauth-ext</div>
              <div className="text-[10px] text-text-secondary mt-1">External IdP Integration</div>
              <Badge variant="warning" size="sm">REVIEW</Badge>
            </div>
          </div>

          {selectedEdge && (
            <div className="p-4 bg-surface-secondary border border-blue-500/40 rounded-lg text-xs space-y-2">
              <div className="flex justify-between items-center">
                <span className="font-bold text-blue-400">Edge Inspector: {selectedEdge.id}</span>
                <Badge variant={selectedEdge.confidence === 'CONFIRMED' ? 'success' : 'warning'}>
                  {selectedEdge.confidence}
                </Badge>
              </div>
              <div><span className="font-semibold text-text">Source:</span> {selectedEdge.source} ➔ <span className="font-semibold text-text">Target:</span> {selectedEdge.target}</div>
              <div><span className="font-semibold text-text">Type:</span> {selectedEdge.type}</div>
              <div><span className="font-semibold text-text">Reason:</span> {selectedEdge.reason}</div>
              <div className="text-[11px] text-text-secondary font-mono">Provenance: {selectedEdge.provenance} | Timestamp: {selectedEdge.created_at}</div>
              {selectedEdge.confidence === 'CANDIDATE' && (
                <button
                  onClick={() => handleConfirmRelationship(selectedEdge.id)}
                  className="px-3 py-1 bg-green-600 hover:bg-green-700 text-white rounded text-xs font-semibold mt-2"
                >
                  Researcher Confirm Relationship
                </button>
              )}
            </div>
          )}
        </div>
      )}

      {/* SUB-PANEL 3: Campaign Comparison Matrix (SIMILAR vs SAME) */}
      {activeSubTab === 'compare' && (
        <div className="space-y-4">
          <div className="flex justify-between items-center">
            <div>
              <h3 className="text-sm font-semibold text-text">Campaign Deep Comparison Matrix</h3>
              <p className="text-xs text-text-secondary">Side-by-side attribute diff explicitly separating SIMILAR from SAME.</p>
            </div>
            <div className="flex gap-2">
              <select
                value={comparisonTargetA}
                onChange={(e) => setComparisonTargetA(e.target.value)}
                className="bg-surface-secondary border border-border text-xs rounded px-2 py-1 text-text"
              >
                <option value="camp-auth-v1">camp-auth-v1</option>
                <option value="camp-auth-v2">camp-auth-v2</option>
                <option value="camp-lab-repro">camp-lab-repro</option>
              </select>
              <span className="text-text-secondary text-xs self-center">vs</span>
              <select
                value={comparisonTargetB}
                onChange={(e) => setComparisonTargetB(e.target.value)}
                className="bg-surface-secondary border border-border text-xs rounded px-2 py-1 text-text"
              >
                <option value="camp-auth-v2">camp-auth-v2</option>
                <option value="camp-auth-v1">camp-auth-v1</option>
                <option value="camp-oauth-ext">camp-oauth-ext</option>
              </select>
            </div>
          </div>

          <div className="p-4 bg-surface border border-yellow-500/30 rounded-lg text-xs space-y-1">
            <span className="font-bold text-yellow-400">CRITICAL DISTINCTION:</span>
            <p className="text-text-secondary">
              These campaigns share HIGH objective and technology similarity (0.85), but are <strong className="text-text">NOT THE SAME</strong>.
              Scope targets differ by version deployment boundaries, and execution credentials remain strictly non-interchangeable.
            </p>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-text">
              <thead className="bg-surface-secondary text-text-secondary uppercase font-mono text-[10px]">
                <tr>
                  <th className="py-2.5 px-3">Attribute</th>
                  <th className="py-2.5 px-3">{comparisonTargetA}</th>
                  <th className="py-2.5 px-3">{comparisonTargetB}</th>
                  <th className="py-2.5 px-3">Comparison Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                <tr className="hover:bg-surface-hover">
                  <td className="py-2.5 px-3 font-semibold">Objective</td>
                  <td className="py-2.5 px-3">Evaluate OAuth token lifecycle and session fixation vulnerabilities</td>
                  <td className="py-2.5 px-3">Evaluate OAuth token refresh rotation after PKCE deployment</td>
                  <td className="py-2.5 px-3"><Badge variant="info">SIMILAR (0.82)</Badge></td>
                </tr>
                <tr className="hover:bg-surface-hover">
                  <td className="py-2.5 px-3 font-semibold">Scope Reference</td>
                  <td className="py-2.5 px-3">Target: /api/v1/auth/* (Legacy staging cluster)</td>
                  <td className="py-2.5 px-3">Target: /api/v2/auth/* (Hardened RC cluster)</td>
                  <td className="py-2.5 px-3"><Badge variant="warning">DISTINCT SCOPES</Badge></td>
                </tr>
                <tr className="hover:bg-surface-hover">
                  <td className="py-2.5 px-3 font-semibold">Technology Stack</td>
                  <td className="py-2.5 px-3">Keycloak 21, Spring Boot, JWT, Redis</td>
                  <td className="py-2.5 px-3">Keycloak 23, Spring Boot, JWT, Redis</td>
                  <td className="py-2.5 px-3"><Badge variant="success">SAME TECH BASE</Badge></td>
                </tr>
                <tr className="hover:bg-surface-hover">
                  <td className="py-2.5 px-3 font-semibold">Execution Authority</td>
                  <td className="py-2.5 px-3">Auth Context: Staging-Researcher-Role</td>
                  <td className="py-2.5 px-3">Auth Context: ProdRC-Researcher-Role</td>
                  <td className="py-2.5 px-3"><Badge variant="error">ISOLATED PERM</Badge></td>
                </tr>
                <tr className="hover:bg-surface-hover">
                  <td className="py-2.5 px-3 font-semibold">Evidence Baseline</td>
                  <td className="py-2.5 px-3">14 case-owned evidence items</td>
                  <td className="py-2.5 px-3">6 case-owned evidence items</td>
                  <td className="py-2.5 px-3"><Badge variant="neutral">INDEPENDENT</Badge></td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* SUB-PANEL 4: Duplicate Review */}
      {activeSubTab === 'duplicates' && (
        <div className="space-y-4">
          <div className="flex justify-between items-center">
            <div>
              <h3 className="text-sm font-semibold text-text">Duplicate Research Candidates</h3>
              <p className="text-xs text-text-secondary">Explainable overlap detection with non-destructive researcher resolution.</p>
            </div>
            <Badge variant="warning">{duplicates.length} Candidate</Badge>
          </div>

          {duplicates.map((dup) => (
            <div key={dup.id} className="p-4 bg-surface border border-border rounded-lg space-y-3 text-xs">
              <div className="flex justify-between items-center">
                <div className="font-bold text-text text-sm">
                  {dup.campaign_a} <span className="text-text-secondary">vs</span> {dup.campaign_b}
                </div>
                <Badge variant="warning">{dup.category} ({Math.round(dup.confidence * 100)}%)</Badge>
              </div>

              <div className="grid grid-cols-2 gap-3 text-text-secondary">
                <div>
                  <span className="font-semibold text-text">Matching Attributes:</span>
                  <ul className="list-disc list-inside mt-1 space-y-0.5">
                    {dup.matching_objective && <li>Objective phrasing aligns heavily</li>}
                    {dup.matching_target && <li>Identical target domain context</li>}
                    {dup.matching_tech && <li>Identical identity stack (Keycloak/JWT)</li>}
                  </ul>
                </div>
                <div>
                  <span className="font-semibold text-text">Observed Differences:</span>
                  <ul className="list-disc list-inside mt-1 space-y-0.5">
                    {dup.differences.map((d, i) => (
                      <li key={i}>{d}</li>
                    ))}
                  </ul>
                </div>
              </div>

              <div className="pt-2 border-t border-border flex items-center justify-between">
                <span className="text-[11px] text-text-secondary">
                  Action Status: <strong className="text-text">{dup.action_taken}</strong>
                </span>
                <div className="flex gap-2">
                  <button
                    onClick={() => handleDuplicateAction(dup.id, 'MERGE_CONCEPTUALLY')}
                    className="px-2.5 py-1 bg-surface-secondary hover:bg-surface-hover text-text rounded text-xs font-semibold"
                  >
                    Merge Conceptually
                  </button>
                  <button
                    onClick={() => handleDuplicateAction(dup.id, 'KEEP_SEPARATE')}
                    className="px-2.5 py-1 bg-blue-600 hover:bg-blue-700 text-white rounded text-xs font-semibold"
                  >
                    Keep Separate
                  </button>
                  <button
                    onClick={() => handleDuplicateAction(dup.id, 'LINK')}
                    className="px-2.5 py-1 bg-surface-secondary hover:bg-surface-hover text-text rounded text-xs font-semibold"
                  >
                    Link Campaigns
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* SUB-PANEL 5: Conflicts & Contradictions */}
      {activeSubTab === 'conflicts' && (
        <div className="space-y-4">
          <div className="flex justify-between items-center">
            <div>
              <h3 className="text-sm font-semibold text-text">Cross-Campaign Empirical Contradictions</h3>
              <p className="text-xs text-text-secondary">Preserves divergent findings from both sides without deleting evidence.</p>
            </div>
            <Badge variant="warning">{conflicts.length} Tracked Conflict</Badge>
          </div>

          {conflicts.map((conf) => (
            <div key={conf.id} className="p-4 bg-surface border border-border rounded-lg space-y-3 text-xs">
              <div className="flex justify-between items-center">
                <span className="font-bold text-blue-400">{conf.id}</span>
                <Badge variant="info">{conf.status}</Badge>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="p-3 bg-surface-secondary rounded border border-border space-y-1">
                  <span className="font-bold text-text">Claim: camp-auth-v1</span>
                  <p className="text-text-secondary italic">"{conf.claims['camp-auth-v1']}"</p>
                  <div className="text-[10px] text-text-secondary font-mono mt-1">Context: Legacy Staging v1.2</div>
                </div>
                <div className="p-3 bg-surface-secondary rounded border border-border space-y-1">
                  <span className="font-bold text-text">Claim: camp-auth-v2</span>
                  <p className="text-text-secondary italic">"{conf.claims['camp-auth-v2']}"</p>
                  <div className="text-[10px] text-text-secondary font-mono mt-1">Context: Hardened RC v2.0</div>
                </div>
              </div>

              <div className="p-3 bg-blue-950/20 border border-blue-500/20 rounded space-y-1">
                <span className="font-semibold text-blue-400">Contextual Resolution Rationale:</span>
                <p className="text-text-secondary">{conf.resolution}</p>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* SUB-PANEL 6: Continuity & Follow-Ups */}
      {activeSubTab === 'continuity' && (
        <div className="space-y-4">
          <div>
            <h3 className="text-sm font-semibold text-text">Research Continuity & Evolution</h3>
            <p className="text-xs text-text-secondary">Tracks temporal sequences, follow-ups, and reproductions.</p>
          </div>

          <div className="p-4 bg-surface border border-border rounded-lg space-y-3 text-xs">
            <div className="flex justify-between items-center">
              <div>
                <span className="font-bold text-text">camp-auth-v2</span>
                <span className="text-text-secondary"> chronologically follows </span>
                <span className="font-bold text-text">camp-auth-v1</span>
              </div>
              <Badge variant="success">FOLLOW_UP</Badge>
            </div>
            <p className="text-text-secondary">
              Follow-up executed 8.5 days after deployment of the PKCE patch. Re-evaluated session binding.
            </p>
            <div className="p-3 bg-surface-secondary rounded space-y-1 text-[11px]">
              <span className="font-semibold text-text">Continuity Signals:</span>
              <div>• Shared Target Context: /api/v1/auth and /api/v2/auth (weight: 0.35)</div>
              <div>• Shared Technology: Keycloak / Redis (weight: 0.25)</div>
              <div>• Temporal Sequence: 8.5 days separation (weight: 0.15)</div>
            </div>
          </div>
        </div>
      )}

      {/* SUB-PANEL 7: Knowledge Reuse */}
      {activeSubTab === 'knowledge' && (
        <div className="space-y-4">
          <div>
            <h3 className="text-sm font-semibold text-text">Cross-Campaign Knowledge Reuse</h3>
            <p className="text-xs text-text-secondary">
              Reusable heuristics, patterns, and research methodologies with strict applicability bounds.
            </p>
          </div>

          <div className="p-4 bg-surface border border-border rounded-lg space-y-3 text-xs">
            <div className="flex justify-between items-center">
              <span className="font-bold text-text">Pattern: JWT Alg:None Invalidation Drift</span>
              <Badge variant="info">CONTEXTUALLY_RELEVANT</Badge>
            </div>
            <p className="text-text-secondary">
              Source: camp-auth-v1 ➔ Candidate Target: camp-oauth-ext. Heuristic suggests testing header validation divergence.
            </p>
            <div className="p-3 bg-surface-secondary rounded text-[11px] text-yellow-400/90 border border-yellow-500/20">
              <strong>Limitation:</strong> Reused knowledge is NOT empirical evidence. External IdP implementations handle RS256/HS256 differently.
            </div>
          </div>
        </div>
      )}

      {/* SUB-PANEL 8: Work Queue, Gaps & Snapshots */}
      {activeSubTab === 'queue' && (
        <div className="space-y-6">
          <div className="space-y-3">
            <div className="flex justify-between items-center">
              <h3 className="text-sm font-semibold text-text">Prioritized Portfolio Review Queue</h3>
              <Badge variant="info">{queueItems.length} Pending Items</Badge>
            </div>

            {queueItems.map((item) => (
              <div key={item.id} className="p-3 bg-surface border border-border rounded-lg text-xs space-y-1">
                <div className="flex justify-between items-center">
                  <span className="font-bold text-text">{item.title}</span>
                  <Badge variant={item.priority === 'HIGH' ? 'warning' : 'neutral'}>{item.priority}</Badge>
                </div>
                <p className="text-text-secondary">{item.explanation}</p>
              </div>
            ))}
          </div>

          <div className="space-y-3">
            <div className="flex justify-between items-center">
              <h3 className="text-sm font-semibold text-text">Cross-Campaign Research Gaps</h3>
              <Badge variant="purple">{gaps.length} Open Gaps</Badge>
            </div>

            {gaps.map((gap) => (
              <div key={gap.id} className="p-3 bg-surface border border-border rounded-lg text-xs space-y-1">
                <div className="flex justify-between items-center">
                  <span className="font-bold text-text">{gap.title}</span>
                  <Badge variant="info">{gap.gap_type}</Badge>
                </div>
                <div className="text-[11px] text-text-secondary">
                  Source Campaigns: {gap.source_campaigns.join(', ')}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
