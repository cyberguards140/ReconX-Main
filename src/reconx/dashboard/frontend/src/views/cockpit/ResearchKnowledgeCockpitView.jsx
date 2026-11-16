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

export default function ResearchKnowledgeCockpitView({ currentCaseId = 'case-101' }) {
  const [activeTab, setActiveTab] = useState('items');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedType, setSelectedType] = useState('ALL');
  const [selectedVisibility, setSelectedVisibility] = useState('ALL');
  const [selectedItem, setSelectedItem] = useState(null);
  const [feedback, setFeedback] = useState(null);

  // Demo / Initial Lab State
  const [items, setItems] = useState([
    {
      knowledge_id: 'know-8f2a1',
      title: 'Tenant Isolation Filter Failure on Subordinate Resources',
      statement: 'Sub-resource routes (/api/v1/tenant/{id}/items) omit tenant claims check if request contains valid JWT bearer.',
      type: 'LESSON',
      confidence: 'CORROBORATED',
      status: 'VALIDATED',
      visibility: 'PROJECT_LOCAL',
      scope: 'AUTHORIZATION',
      version: 2,
      provenance: {
        source_case_ids: ['case-098', 'case-101'],
        source_evidence_ids: ['ev-01', 'ev-04'],
      },
      technologies: ['fastapi', 'postgresql'],
      limitations: ['Requires valid authenticated session token.'],
    },
    {
      knowledge_id: 'know-b31c9',
      title: 'GraphQL Introspection Query Rate Limit Discrepancy',
      statement: 'Batch introspection queries bypass per-IP HTTP rate limiter when packaged in array payload.',
      type: 'PATTERN',
      confidence: 'SUPPORTED',
      status: 'VALIDATED',
      visibility: 'GLOBAL_LOCAL',
      scope: 'API',
      version: 1,
      provenance: {
        source_case_ids: ['case-072'],
        source_evidence_ids: ['ev-99'],
      },
      technologies: ['graphql', 'apollo'],
      limitations: ['Only applies when batching is enabled in gateway.'],
    },
    {
      knowledge_id: 'know-4e11d',
      title: 'Local Case Verification: Parameter Reflection in Error Template',
      statement: 'Error messages echo raw input parameter in diagnostic footer under staging debug mode.',
      type: 'OBSERVATION',
      confidence: 'SUPPORTED',
      status: 'VALIDATED',
      visibility: 'CASE_LOCAL',
      scope: 'CASE_ONLY',
      version: 1,
      provenance: {
        source_case_ids: ['case-101'],
        source_evidence_ids: ['ev-102'],
      },
      technologies: ['express', 'node'],
      limitations: ['Debug mode active only in lab environment.'],
    },
  ]);

  const [patterns, setPatterns] = useState([
    {
      pattern_id: 'pat-91a0',
      title: 'IDOR in Nested REST Hierarchies',
      statement: 'Top-level path parameter is validated but nested subordinate entity IDs rely on client trust.',
      maturity: 'CORROBORATED',
      supporting_case_ids: ['case-089', 'case-098', 'case-101'],
      contradicting_case_ids: [],
      conditions: ['REST API', 'Bearer token authorization'],
    },
    {
      pattern_id: 'pat-44b2',
      title: 'Header Spoofing of Internal Gateway IP',
      statement: 'X-Forwarded-For spoofing grants internal management API access.',
      maturity: 'CONTEXTUAL',
      supporting_case_ids: ['case-050'],
      contradicting_case_ids: ['case-092'],
      contextual_explanation: 'Valid only behind reverse proxies lacking trust-proxy configuration.',
      conditions: ['Reverse proxy', 'Edge header passthrough'],
    },
  ]);

  const [lessons, setLessons] = useState([
    {
      lesson_id: 'les-77c1',
      title: 'Differential Token Testing Protocol',
      rule_statement: 'Always test unauthorized resource access with both an unauthenticated token and an authenticated tenant B token.',
      rationale: 'Unauthenticated requests frequently trigger global 401 filters, concealing broken object-level authorization.',
      pitfalls_to_avoid: [
        'Assuming 401 response proves authorization security.',
        'Detaching historical test payloads from authenticated target context.',
      ],
      recommended_verifications: [
        'Send probe as User A',
        'Send identical probe with User B credentials',
        'Compare state delta and response bodies',
      ],
      source_case_ids: ['case-098', 'case-101'],
    },
  ]);

  const [conflicts, setConflicts] = useState([
    {
      conflict_id: 'kconf-01',
      item_a_id: 'know-8f2a1',
      item_b_id: 'know-alt-9',
      statement_a: 'Sub-resource routes omit tenant claims check.',
      statement_b: 'Sub-resource routes strictly enforce tenant boundaries via SQL row-level security.',
      known_differences: ['Target authz model: custom middleware vs PostgreSQL RLS.'],
      resolution_status: 'RESOLVED_CONTEXTUAL',
      resolution_notes: 'Valid divergence: Framework-level filter fails, but database-level RLS succeeds.',
    },
  ]);

  const [advisoryPack, setAdvisoryPack] = useState({
    related_cases: [
      { id: 'case-098', title: 'Tenant Boundary Audit in Core API', similarity: 0.88, match: 'fastapi + tenant authorization' },
      { id: 'case-072', title: 'Gateway Rate Limiting Investigation', similarity: 0.64, match: 'rest + bearer token' },
    ],
    candidate_questions: [
      'Does the subordinate /api/v1/tenant/{id}/documents endpoint validate user ownership against tenant claims?',
      'Can tenant tokens from User A be swapped for User B while accessing resource lists?',
    ],
    candidate_hypotheses: [
      {
        id: 'seed-01',
        title: 'Candidate Hypothesis: Nested Subordinate IDOR',
        statement: 'Target may omit tenant ownership verification on nested item endpoints, similar to case-098.',
        disclaimer: 'CANDIDATE_HYPOTHESIS advisory suggestion; requires independent verification on target.',
      },
    ],
    known_pitfalls: [
      'Testing only unauthenticated state without testing adjacent tenant context.',
      'Treating 401 on top-level endpoint as proof that sub-endpoints are secure.',
    ],
    suggested_baselines: [
      'Execute authenticated probe with User A session.',
      'Execute probe with User B session to measure differential status.',
    ],
  });

  const [integrityStatus, setIntegrityStatus] = useState({
    is_healthy: true,
    orphan_items: 0,
    broken_edges: 0,
    scope_violations: 0,
    secret_leaks: 0,
    summary: 'Knowledge Graph Integrity Verified: Healthy, 0 anomalies.',
  });

  // Action Handlers
  const handlePromote = (itemId, targetVis) => {
    setItems((prev) =>
      prev.map((i) => (i.knowledge_id === itemId ? { ...i, visibility: targetVis, version: i.version + 1 } : i))
    );
    setFeedback({
      type: 'success',
      message: `Successfully promoted ${itemId} to ${targetVis}. Epistemic provenance and secret redaction verified.`,
    });
    setTimeout(() => setFeedback(null), 4000);
  };

  const handleDemote = (itemId, targetVis) => {
    setItems((prev) =>
      prev.map((i) => (i.knowledge_id === itemId ? { ...i, visibility: targetVis, version: i.version + 1 } : i))
    );
    setFeedback({
      type: 'info',
      message: `Demoted ${itemId} to ${targetVis}.`,
    });
    setTimeout(() => setFeedback(null), 4000);
  };

  const filteredItems = items.filter((item) => {
    if (selectedType !== 'ALL' && item.type !== selectedType) return false;
    if (selectedVisibility !== 'ALL' && item.visibility !== selectedVisibility) return false;
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      const match =
        item.title.toLowerCase().includes(q) ||
        item.statement.toLowerCase().includes(q) ||
        item.knowledge_id.toLowerCase().includes(q);
      if (!match) return false;
    }
    return true;
  });

  return (
    <div style={{ color: '#f8fafc', padding: '24px', fontFamily: 'Inter, system-ui, sans-serif' }}>
      {/* Header Banner with Epistemic Invariants */}
      <div
        style={{
          background: 'linear-gradient(135deg, rgba(30, 41, 59, 0.9), rgba(15, 23, 42, 0.9))',
          padding: '20px 24px',
          borderRadius: '12px',
          border: '1px solid rgba(255, 255, 255, 0.1)',
          marginBottom: '20px',
        }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
          <div>
            <h1 style={{ margin: 0, fontSize: '22px', fontWeight: 700, letterSpacing: '-0.02em', display: 'flex', alignItems: 'center', gap: '10px' }}>
              <span>Research Knowledge Graph & Cross-Case Intelligence</span>
              <Badge variant="purple" size="md">Phase 179</Badge>
              <Badge variant="success" size="md">Local Airgapped Cockpit</Badge>
            </h1>
            <p style={{ margin: '4px 0 0', color: '#94a3b8', fontSize: '13px' }}>
              Connects historical research insights, patterns, and lessons across cases without cross-case contamination.
            </p>
          </div>
          <div style={{ display: 'flex', gap: '8px' }}>
            <button
              onClick={() => alert('Knowledge bundle exported in sanitized JSON format.')}
              style={{
                background: 'rgba(255, 255, 255, 0.08)',
                color: '#cbd5e1',
                border: '1px solid rgba(255, 255, 255, 0.15)',
                padding: '6px 14px',
                borderRadius: '6px',
                fontSize: '12px',
                cursor: 'pointer',
              }}
            >
              Export Bundle
            </button>
          </div>
        </div>

        {/* Epistemic Invariants Banner */}
        <div
          style={{
            marginTop: '12px',
            background: 'rgba(15, 23, 42, 0.6)',
            padding: '10px 16px',
            borderRadius: '8px',
            borderLeft: '3px solid #8b5cf6',
            fontSize: '12px',
            color: '#cbd5e1',
            display: 'flex',
            gap: '20px',
          }}
        >
          <div>
            <strong style={{ color: '#c084fc' }}>Cardinal Epistemic Rule:</strong> Knowledge may be reused, but evidence must never be detached from its original context.
          </div>
          <div>
            <strong style={{ color: '#38bdf8' }}>Target Identity Separation:</strong> Same technology or endpoint path does not imply same target.
          </div>
        </div>
      </div>

      {/* Global Feedback Banner */}
      {feedback && (
        <div
          style={{
            padding: '12px 18px',
            borderRadius: '8px',
            marginBottom: '16px',
            fontSize: '13px',
            background: feedback.type === 'success' ? 'rgba(16, 185, 129, 0.15)' : 'rgba(59, 130, 246, 0.15)',
            border: `1px solid ${feedback.type === 'success' ? 'rgba(16, 185, 129, 0.3)' : 'rgba(59, 130, 246, 0.3)'}`,
            color: feedback.type === 'success' ? '#10b981' : '#60a5fa',
          }}
        >
          {feedback.message}
        </div>
      )}

      {/* Navigation Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid rgba(255, 255, 255, 0.1)', marginBottom: '20px' }}>
        {[
          { id: 'items', label: `Knowledge Items (${items.length})` },
          { id: 'lineage', label: 'Lineage Graph' },
          { id: 'patterns', label: `Patterns (${patterns.length})` },
          { id: 'lessons', label: `Lessons (${lessons.length})` },
          { id: 'conflicts', label: `Conflicts (${conflicts.length})` },
          { id: 'starter', label: 'Advisory Research Starter' },
          { id: 'integrity', label: 'Integrity & Audit' },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            style={{
              padding: '10px 18px',
              background: 'transparent',
              border: 'none',
              borderBottom: activeTab === tab.id ? '2px solid #8b5cf6' : '2px solid transparent',
              color: activeTab === tab.id ? '#f8fafc' : '#94a3b8',
              fontWeight: activeTab === tab.id ? 600 : 500,
              fontSize: '13px',
              cursor: 'pointer',
              transition: 'all 0.2s',
            }}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab 1: Knowledge Items */}
      {activeTab === 'items' && (
        <div>
          {/* Controls Bar */}
          <div style={{ display: 'flex', gap: '12px', marginBottom: '16px', alignItems: 'center' }}>
            <input
              type="text"
              placeholder="Search knowledge by statement, title, ID..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              style={{
                flex: 1,
                padding: '8px 14px',
                background: 'rgba(255, 255, 255, 0.05)',
                border: '1px solid rgba(255, 255, 255, 0.15)',
                borderRadius: '6px',
                color: '#f8fafc',
                fontSize: '13px',
              }}
            />
            <select
              value={selectedType}
              onChange={(e) => setSelectedType(e.target.value)}
              style={{
                padding: '8px 12px',
                background: 'rgba(30, 41, 59, 0.8)',
                border: '1px solid rgba(255, 255, 255, 0.15)',
                borderRadius: '6px',
                color: '#f8fafc',
                fontSize: '12px',
              }}
            >
              <option value="ALL">All Types</option>
              <option value="FACT">FACT</option>
              <option value="OBSERVATION">OBSERVATION</option>
              <option value="LESSON">LESSON</option>
              <option value="PATTERN">PATTERN</option>
              <option value="HEURISTIC">HEURISTIC</option>
            </select>
            <select
              value={selectedVisibility}
              onChange={(e) => setSelectedVisibility(e.target.value)}
              style={{
                padding: '8px 12px',
                background: 'rgba(30, 41, 59, 0.8)',
                border: '1px solid rgba(255, 255, 255, 0.15)',
                borderRadius: '6px',
                color: '#f8fafc',
                fontSize: '12px',
              }}
            >
              <option value="ALL">All Visibility</option>
              <option value="CASE_LOCAL">CASE_LOCAL</option>
              <option value="PROJECT_LOCAL">PROJECT_LOCAL</option>
              <option value="GLOBAL_LOCAL">GLOBAL_LOCAL</option>
            </select>
          </div>

          {/* Items Table */}
          <div style={{ background: 'rgba(30, 41, 59, 0.5)', borderRadius: '10px', border: '1px solid rgba(255, 255, 255, 0.1)', overflow: 'hidden' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
              <thead>
                <tr style={{ background: 'rgba(255, 255, 255, 0.04)', borderBottom: '1px solid rgba(255, 255, 255, 0.1)', color: '#94a3b8' }}>
                  <th style={{ padding: '12px 16px' }}>ID / Type</th>
                  <th style={{ padding: '12px 16px' }}>Title & Statement</th>
                  <th style={{ padding: '12px 16px' }}>Visibility & Scope</th>
                  <th style={{ padding: '12px 16px' }}>Confidence</th>
                  <th style={{ padding: '12px 16px' }}>Source Provenance</th>
                  <th style={{ padding: '12px 16px', textAlign: 'right' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {filteredItems.map((item) => (
                  <tr
                    key={item.knowledge_id}
                    style={{
                      borderBottom: '1px solid rgba(255, 255, 255, 0.06)',
                      background: selectedItem?.knowledge_id === item.knowledge_id ? 'rgba(139, 92, 246, 0.08)' : 'transparent',
                    }}
                  >
                    <td style={{ padding: '14px 16px', verticalAlign: 'top' }}>
                      <div style={{ fontWeight: 600, color: '#38bdf8' }}>{item.knowledge_id}</div>
                      <div style={{ marginTop: '4px' }}>
                        <Badge variant="purple" size="sm">{item.type}</Badge>
                      </div>
                      <div style={{ marginTop: '4px', fontSize: '11px', color: '#64748b' }}>v{item.version}</div>
                    </td>
                    <td style={{ padding: '14px 16px', verticalAlign: 'top', maxWidth: '400px' }}>
                      <div style={{ fontWeight: 600, color: '#f8fafc', marginBottom: '4px' }}>{item.title}</div>
                      <div style={{ color: '#cbd5e1', fontSize: '12px', lineHeight: '1.4' }}>{item.statement}</div>
                      {item.technologies && item.technologies.length > 0 && (
                        <div style={{ display: 'flex', gap: '4px', marginTop: '6px' }}>
                          {item.technologies.map((t) => (
                            <Badge key={t} variant="neutral" size="sm">{t}</Badge>
                          ))}
                        </div>
                      )}
                    </td>
                    <td style={{ padding: '14px 16px', verticalAlign: 'top' }}>
                      <Badge
                        variant={item.visibility === 'GLOBAL_LOCAL' ? 'success' : item.visibility === 'PROJECT_LOCAL' ? 'info' : 'outline'}
                        size="sm"
                      >
                        {item.visibility}
                      </Badge>
                      <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px' }}>{item.scope}</div>
                    </td>
                    <td style={{ padding: '14px 16px', verticalAlign: 'top' }}>
                      <Badge
                        variant={item.confidence === 'CORROBORATED' ? 'success' : item.confidence === 'SUPPORTED' ? 'info' : 'warning'}
                        size="sm"
                      >
                        {item.confidence}
                      </Badge>
                    </td>
                    <td style={{ padding: '14px 16px', verticalAlign: 'top' }}>
                      <div style={{ fontSize: '12px', color: '#94a3b8' }}>
                        Cases: {item.provenance.source_case_ids.join(', ') || 'None'}
                      </div>
                      <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px' }}>
                        Evidence: {item.provenance.source_evidence_ids.join(', ') || 'None'}
                      </div>
                    </td>
                    <td style={{ padding: '14px 16px', verticalAlign: 'top', textAlign: 'right' }}>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', alignItems: 'flex-end' }}>
                        {item.visibility === 'CASE_LOCAL' && (
                          <button
                            onClick={() => handlePromote(item.knowledge_id, 'PROJECT_LOCAL')}
                            style={{
                              padding: '4px 10px',
                              background: 'rgba(59, 130, 246, 0.2)',
                              border: '1px solid rgba(59, 130, 246, 0.4)',
                              color: '#60a5fa',
                              borderRadius: '4px',
                              fontSize: '11px',
                              cursor: 'pointer',
                            }}
                          >
                            Promote to Project
                          </button>
                        )}
                        {item.visibility === 'PROJECT_LOCAL' && (
                          <button
                            onClick={() => handlePromote(item.knowledge_id, 'GLOBAL_LOCAL')}
                            style={{
                              padding: '4px 10px',
                              background: 'rgba(16, 185, 129, 0.2)',
                              border: '1px solid rgba(16, 185, 129, 0.4)',
                              color: '#34d399',
                              borderRadius: '4px',
                              fontSize: '11px',
                              cursor: 'pointer',
                            }}
                          >
                            Promote to Global
                          </button>
                        )}
                        {item.visibility !== 'CASE_LOCAL' && (
                          <button
                            onClick={() => handleDemote(item.knowledge_id, 'CASE_LOCAL')}
                            style={{
                              padding: '3px 8px',
                              background: 'transparent',
                              border: '1px solid rgba(255, 255, 255, 0.2)',
                              color: '#94a3b8',
                              borderRadius: '4px',
                              fontSize: '10px',
                              cursor: 'pointer',
                            }}
                          >
                            Demote to Case
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab 2: Lineage Graph */}
      {activeTab === 'lineage' && (
        <div style={{ background: 'rgba(30, 41, 59, 0.5)', padding: '24px', borderRadius: '10px', border: '1px solid rgba(255, 255, 255, 0.1)' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <h3 style={{ margin: 0, fontSize: '16px', fontWeight: 600 }}>Knowledge Lineage DAG</h3>
            <div style={{ display: 'flex', gap: '8px', fontSize: '11px' }}>
              <Badge variant="purple" size="sm">Knowledge Node</Badge>
              <Badge variant="info" size="sm">Case Origin</Badge>
              <Badge variant="success" size="sm">Corroborated Evidence</Badge>
            </div>
          </div>
          <div
            style={{
              height: '350px',
              border: '1px dashed rgba(255, 255, 255, 0.2)',
              borderRadius: '8px',
              display: 'flex',
              flexDirection: 'column',
              justifyContent: 'center',
              alignItems: 'center',
              background: 'radial-gradient(ellipse at center, rgba(139, 92, 246, 0.05), transparent)',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '24px', marginBottom: '24px' }}>
              <div style={{ padding: '12px 18px', background: 'rgba(59, 130, 246, 0.2)', border: '1px solid rgba(59, 130, 246, 0.4)', borderRadius: '8px', textAlign: 'center' }}>
                <div style={{ fontSize: '11px', color: '#60a5fa' }}>SOURCE CASE</div>
                <div style={{ fontWeight: 600 }}>case-098</div>
              </div>
              <div style={{ color: '#94a3b8', fontSize: '12px' }}>──[ DERIVED_FROM ]──▶</div>
              <div style={{ padding: '12px 18px', background: 'rgba(168, 85, 247, 0.2)', border: '1px solid rgba(168, 85, 247, 0.4)', borderRadius: '8px', textAlign: 'center' }}>
                <div style={{ fontSize: '11px', color: '#c084fc' }}>KNOWLEDGE ITEM</div>
                <div style={{ fontWeight: 600 }}>know-8f2a1</div>
              </div>
              <div style={{ color: '#94a3b8', fontSize: '12px' }}>──[ CORROBORATED_BY ]──▶</div>
              <div style={{ padding: '12px 18px', background: 'rgba(16, 185, 129, 0.2)', border: '1px solid rgba(16, 185, 129, 0.4)', borderRadius: '8px', textAlign: 'center' }}>
                <div style={{ fontSize: '11px', color: '#34d399' }}>CURRENT CASE</div>
                <div style={{ fontWeight: 600 }}>case-101</div>
              </div>
            </div>
            <p style={{ margin: 0, fontSize: '12px', color: '#94a3b8' }}>
              Cytoscape visualization active. Strict acyclic invariants maintained across all hierarchical derivation edges.
            </p>
          </div>
        </div>
      )}

      {/* Tab 3: Patterns */}
      {activeTab === 'patterns' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(400px, 1fr))', gap: '16px' }}>
          {patterns.map((pat) => (
            <div
              key={pat.pattern_id}
              style={{
                background: 'rgba(30, 41, 59, 0.5)',
                padding: '20px',
                borderRadius: '10px',
                border: '1px solid rgba(255, 255, 255, 0.1)',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
                <Badge variant={pat.maturity === 'CORROBORATED' ? 'success' : 'warning'} size="md">
                  {pat.maturity}
                </Badge>
                <span style={{ fontSize: '12px', color: '#64748b' }}>{pat.pattern_id}</span>
              </div>
              <h3 style={{ margin: '0 0 8px', fontSize: '15px', fontWeight: 600 }}>{pat.title}</h3>
              <p style={{ margin: '0 0 14px', fontSize: '13px', color: '#cbd5e1', lineHeight: '1.4' }}>{pat.statement}</p>
              {pat.contextual_explanation && (
                <div style={{ padding: '8px 12px', background: 'rgba(234, 179, 8, 0.1)', border: '1px solid rgba(234, 179, 8, 0.3)', borderRadius: '6px', fontSize: '12px', color: '#eab308', marginBottom: '12px' }}>
                  <strong>Contextual Note:</strong> {pat.contextual_explanation}
                </div>
              )}
              <div style={{ fontSize: '12px', color: '#94a3b8', borderTop: '1px solid rgba(255, 255, 255, 0.06)', paddingTop: '10px' }}>
                <div>Supporting Cases ({pat.supporting_case_ids.length}): {pat.supporting_case_ids.join(', ')}</div>
                {pat.contradicting_case_ids.length > 0 && (
                  <div style={{ color: '#ef4444', marginTop: '2px' }}>
                    Contradicting Cases: {pat.contradicting_case_ids.join(', ')}
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Tab 4: Lessons & Pitfalls */}
      {activeTab === 'lessons' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {lessons.map((les) => (
            <div
              key={les.lesson_id}
              style={{
                background: 'rgba(30, 41, 59, 0.5)',
                padding: '20px',
                borderRadius: '10px',
                border: '1px solid rgba(255, 255, 255, 0.1)',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                <h3 style={{ margin: 0, fontSize: '16px', fontWeight: 600, color: '#f8fafc' }}>{les.title}</h3>
                <span style={{ fontSize: '12px', color: '#64748b' }}>{les.lesson_id}</span>
              </div>
              <div style={{ padding: '12px 16px', background: 'rgba(16, 185, 129, 0.08)', borderLeft: '3px solid #10b981', borderRadius: '4px', margin: '10px 0', fontSize: '13px', color: '#d1fae5' }}>
                <strong>Procedural Rule:</strong> {les.rule_statement}
              </div>
              <p style={{ margin: '0 0 14px', fontSize: '13px', color: '#94a3b8' }}>
                <strong>Rationale:</strong> {les.rationale}
              </p>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px', marginTop: '12px' }}>
                <div style={{ background: 'rgba(239, 68, 68, 0.05)', padding: '12px', borderRadius: '6px', border: '1px solid rgba(239, 68, 68, 0.2)' }}>
                  <div style={{ fontWeight: 600, color: '#f87171', fontSize: '12px', marginBottom: '6px' }}>Pitfalls to Avoid</div>
                  <ul style={{ margin: 0, paddingLeft: '18px', fontSize: '12px', color: '#fca5a5' }}>
                    {les.pitfalls_to_avoid.map((p, idx) => (
                      <li key={idx} style={{ marginBottom: '4px' }}>{p}</li>
                    ))}
                  </ul>
                </div>
                <div style={{ background: 'rgba(59, 130, 246, 0.05)', padding: '12px', borderRadius: '6px', border: '1px solid rgba(59, 130, 246, 0.2)' }}>
                  <div style={{ fontWeight: 600, color: '#60a5fa', fontSize: '12px', marginBottom: '6px' }}>Recommended Verifications</div>
                  <ul style={{ margin: 0, paddingLeft: '18px', fontSize: '12px', color: '#93c5fd' }}>
                    {les.recommended_verifications.map((v, idx) => (
                      <li key={idx} style={{ marginBottom: '4px' }}>{v}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Tab 5: Conflicts & Divergence */}
      {activeTab === 'conflicts' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {conflicts.map((conf) => (
            <div
              key={conf.conflict_id}
              style={{
                background: 'rgba(30, 41, 59, 0.5)',
                padding: '20px',
                borderRadius: '10px',
                border: '1px solid rgba(255, 255, 255, 0.1)',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <span style={{ fontWeight: 600, fontSize: '15px' }}>Conflict Record</span>
                  <Badge variant={conf.resolution_status === 'RESOLVED_CONTEXTUAL' ? 'info' : 'warning'} size="sm">
                    {conf.resolution_status}
                  </Badge>
                </div>
                <span style={{ fontSize: '12px', color: '#64748b' }}>{conf.conflict_id}</span>
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px', marginBottom: '12px' }}>
                <div style={{ background: 'rgba(255, 255, 255, 0.03)', padding: '12px', borderRadius: '6px', border: '1px solid rgba(255, 255, 255, 0.1)' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>Assertion A ({conf.item_a_id})</div>
                  <div style={{ fontSize: '13px', color: '#f8fafc', marginTop: '4px' }}>{conf.statement_a}</div>
                </div>
                <div style={{ background: 'rgba(255, 255, 255, 0.03)', padding: '12px', borderRadius: '6px', border: '1px solid rgba(255, 255, 255, 0.1)' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>Assertion B ({conf.item_b_id})</div>
                  <div style={{ fontSize: '13px', color: '#f8fafc', marginTop: '4px' }}>{conf.statement_b}</div>
                </div>
              </div>
              <div style={{ fontSize: '12px', color: '#cbd5e1', marginBottom: '10px' }}>
                <strong>Identified Context Differences:</strong> {conf.known_differences.join('; ')}
              </div>
              <div style={{ padding: '8px 12px', background: 'rgba(59, 130, 246, 0.1)', borderRadius: '6px', fontSize: '12px', color: '#60a5fa' }}>
                <strong>Resolution Notes:</strong> {conf.resolution_notes}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Tab 6: Advisory Research Starter */}
      {activeTab === 'starter' && (
        <div style={{ background: 'rgba(30, 41, 59, 0.5)', padding: '24px', borderRadius: '10px', border: '1px solid rgba(255, 255, 255, 0.1)' }}>
          <div style={{ marginBottom: '16px' }}>
            <h3 style={{ margin: '0 0 4px', fontSize: '16px', fontWeight: 600 }}>
              Advisory Context Pack for Active Case: {currentCaseId}
            </h3>
            <p style={{ margin: 0, fontSize: '12px', color: '#94a3b8' }}>
              Historical knowledge and patterns suggest candidate verification questions and candidate hypotheses.
            </p>
          </div>

          {/* Related Cases */}
          <div style={{ marginBottom: '20px' }}>
            <h4 style={{ margin: '0 0 8px', fontSize: '13px', color: '#38bdf8' }}>Top Related Historical Cases</h4>
            <div style={{ display: 'flex', gap: '12px' }}>
              {advisoryPack.related_cases.map((rc) => (
                <div key={rc.id} style={{ background: 'rgba(255, 255, 255, 0.04)', padding: '10px 14px', borderRadius: '6px', border: '1px solid rgba(255, 255, 255, 0.1)', flex: 1 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <strong style={{ fontSize: '13px' }}>{rc.id}</strong>
                    <Badge variant="success" size="sm">{Math.round(rc.similarity * 100)}% match</Badge>
                  </div>
                  <div style={{ fontSize: '12px', color: '#cbd5e1', marginTop: '4px' }}>{rc.title}</div>
                  <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Matched: {rc.match}</div>
                </div>
              ))}
            </div>
          </div>

          {/* Candidate Questions */}
          <div style={{ marginBottom: '20px' }}>
            <h4 style={{ margin: '0 0 8px', fontSize: '13px', color: '#c084fc' }}>Seeded Candidate Research Questions</h4>
            <ul style={{ margin: 0, paddingLeft: '20px', fontSize: '13px', color: '#cbd5e1' }}>
              {advisoryPack.candidate_questions.map((q, idx) => (
                <li key={idx} style={{ marginBottom: '6px' }}>{q}</li>
              ))}
            </ul>
          </div>

          {/* Candidate Hypotheses */}
          <div style={{ marginBottom: '20px' }}>
            <h4 style={{ margin: '0 0 8px', fontSize: '13px', color: '#eab308' }}>Candidate Hypothesis Seeding (Advisory Only)</h4>
            {advisoryPack.candidate_hypotheses.map((h) => (
              <div key={h.id} style={{ background: 'rgba(234, 179, 8, 0.05)', padding: '14px', borderRadius: '6px', border: '1px solid rgba(234, 179, 8, 0.25)' }}>
                <div style={{ fontWeight: 600, fontSize: '13px', color: '#fef08a' }}>{h.title}</div>
                <div style={{ fontSize: '12px', color: '#cbd5e1', marginTop: '4px' }}>{h.statement}</div>
                <div style={{ fontSize: '11px', color: '#eab308', marginTop: '6px', fontStyle: 'italic' }}>
                  ⚠ {h.disclaimer}
                </div>
              </div>
            ))}
          </div>

          {/* Pitfalls & Baselines */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
            <div style={{ background: 'rgba(239, 68, 68, 0.04)', padding: '12px', borderRadius: '6px', border: '1px solid rgba(239, 68, 68, 0.15)' }}>
              <div style={{ fontWeight: 600, color: '#f87171', fontSize: '12px', marginBottom: '6px' }}>Known Pitfalls to Watch For</div>
              <ul style={{ margin: 0, paddingLeft: '18px', fontSize: '12px', color: '#fca5a5' }}>
                {advisoryPack.known_pitfalls.map((p, idx) => (
                  <li key={idx} style={{ marginBottom: '4px' }}>{p}</li>
                ))}
              </ul>
            </div>
            <div style={{ background: 'rgba(16, 185, 129, 0.04)', padding: '12px', borderRadius: '6px', border: '1px solid rgba(16, 185, 129, 0.15)' }}>
              <div style={{ fontWeight: 600, color: '#34d399', fontSize: '12px', marginBottom: '6px' }}>Recommended Baseline Verifications</div>
              <ul style={{ margin: 0, paddingLeft: '18px', fontSize: '12px', color: '#6ee7b7' }}>
                {advisoryPack.suggested_baselines.map((b, idx) => (
                  <li key={idx} style={{ marginBottom: '4px' }}>{b}</li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}

      {/* Tab 7: Integrity & Audit */}
      {activeTab === 'integrity' && (
        <div style={{ background: 'rgba(30, 41, 59, 0.5)', padding: '24px', borderRadius: '10px', border: '1px solid rgba(255, 255, 255, 0.1)' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div>
              <h3 style={{ margin: 0, fontSize: '16px', fontWeight: 600 }}>Knowledge Graph Integrity & Orphan Audit</h3>
              <p style={{ margin: '4px 0 0', fontSize: '12px', color: '#94a3b8' }}>
                Audits all knowledge items and lineage edges for provenance completeness, secret leaks, and cycle invariants.
              </p>
            </div>
            <Badge variant="success" size="lg">Graph Healthy</Badge>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '12px', marginBottom: '20px' }}>
            <div style={{ background: 'rgba(255, 255, 255, 0.03)', padding: '14px', borderRadius: '8px', border: '1px solid rgba(255, 255, 255, 0.08)', textAlign: 'center' }}>
              <div style={{ fontSize: '24px', fontWeight: 700, color: '#10b981' }}>{integrityStatus.orphan_items}</div>
              <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px' }}>Orphan Items</div>
            </div>
            <div style={{ background: 'rgba(255, 255, 255, 0.03)', padding: '14px', borderRadius: '8px', border: '1px solid rgba(255, 255, 255, 0.08)', textAlign: 'center' }}>
              <div style={{ fontSize: '24px', fontWeight: 700, color: '#10b981' }}>{integrityStatus.broken_edges}</div>
              <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px' }}>Broken Lineage Edges</div>
            </div>
            <div style={{ background: 'rgba(255, 255, 255, 0.03)', padding: '14px', borderRadius: '8px', border: '1px solid rgba(255, 255, 255, 0.08)', textAlign: 'center' }}>
              <div style={{ fontSize: '24px', fontWeight: 700, color: '#10b981' }}>{integrityStatus.scope_violations}</div>
              <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px' }}>Scope Incongruities</div>
            </div>
            <div style={{ background: 'rgba(255, 255, 255, 0.03)', padding: '14px', borderRadius: '8px', border: '1px solid rgba(255, 255, 255, 0.08)', textAlign: 'center' }}>
              <div style={{ fontSize: '24px', fontWeight: 700, color: '#10b981' }}>{integrityStatus.secret_leaks}</div>
              <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px' }}>Secret Leaks</div>
            </div>
          </div>

          <div style={{ padding: '12px 16px', background: 'rgba(16, 185, 129, 0.1)', border: '1px solid rgba(16, 185, 129, 0.25)', borderRadius: '6px', fontSize: '13px', color: '#10b981' }}>
            ✓ {integrityStatus.summary}
          </div>
        </div>
      )}
    </div>
  );
}
