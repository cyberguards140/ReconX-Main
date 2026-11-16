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

export default function InvestigationKnowledgeCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('patterns'); // 'patterns', 'graph', 'relationships', 'fixtures', 'recommendations'
  const [searchQuery, setSearchQuery] = useState('');
  const [isProcessing, setIsProcessing] = useState(false);
  const [actionMessage, setActionMessage] = useState(null);

  // Stats KPI
  const [stats, setStats] = useState({
    totalNodes: 34,
    totalEdges: 58,
    discoveredPatterns: 6,
    reusableFixtures: 8,
    crossCaseLinks: 14,
    offlineRequests: 0,
  });

  // Patterns list
  const [patterns, setPatterns] = useState([
    {
      patternId: 'pat-authz-inconsistency-01',
      title: 'Inconsistent Object Authorization on Numerical Path Parameters',
      category: 'AUTHORIZATION_INCONSISTENCY',
      lifecycleState: 'SUPPORTED',
      supportingCount: 4,
      contradictoryCount: 0,
      confidence: 0.92,
      targetArchetype: '/api/v1/orders/{id}',
      observedContext: { framework: 'FastAPI', language: 'Python', authRole: 'user' },
      description: 'Numeric path parameter identifiers bypass object-level ownership checks across tenant boundaries.',
      revalidationAdvice: 'Acquire direct HTTP response evidence with cross-tenant session credentials.',
    },
    {
      patternId: 'pat-param-pollution-02',
      title: 'HTTP Parameter Handling Anomaly in Search Pagination',
      category: 'PARAMETER_HANDLING_ANOMALY',
      lifecycleState: 'SUPPORTED',
      supportingCount: 3,
      contradictoryCount: 0,
      confidence: 0.88,
      targetArchetype: '/api/v1/search?page={id}&size={id}',
      observedContext: { framework: 'Express', language: 'Node.js', authRole: 'unauthenticated' },
      description: 'Duplicate array parameters override internal offset calculations triggering uncaught exceptions.',
      revalidationAdvice: 'Verify JSON vs query string array parsing behavior on target endpoint.',
    },
    {
      patternId: 'pat-workflow-bypass-03',
      title: 'Workflow Invariant Bypass via Direct State POST',
      category: 'WORKFLOW_INVARIANT_VIOLATION',
      lifecycleState: 'SUPPORTED_WITH_LIMITATIONS',
      supportingCount: 2,
      contradictoryCount: 0,
      confidence: 0.75,
      targetArchetype: '/api/v1/checkout/confirm',
      observedContext: { framework: 'Spring', language: 'Java', authRole: 'user' },
      description: 'Skipping checkout validation step allowed payment completion in historical Spring microservices.',
      revalidationAdvice: 'Verify target workflow state machine enforcement with replay sequence.',
    },
  ]);

  // Fixtures list
  const [fixtures, setFixtures] = useState([
    {
      templateId: 'tmpl-bola-account-01',
      name: 'Safe Cross-Tenant Account Isolation Probe',
      category: 'AUTHORIZATION',
      maxRequests: 2,
      isReadOnly: true,
      requiresApproval: true,
      testPurpose: 'Confirm tenant boundary enforcement on /api/v1/accounts/{id}',
      expectedBehavior: 'HTTP 403 or 404 when requested by unassociated user role',
    },
    {
      templateId: 'tmpl-header-cors-02',
      name: 'Passive CORS Reflection Verifier',
      category: 'SECURITY_HEADER_DEFICIT',
      maxRequests: 1,
      isReadOnly: true,
      requiresApproval: true,
      testPurpose: 'Inspect Access-Control-Allow-Origin response header against untrusted origin',
      expectedBehavior: 'Origin rejected or null reflection with Credentials flag false',
    },
  ]);

  // Relationships list
  const [relationships, setRelationships] = useState([
    {
      resultId: 'ccr-8491a',
      sourceEntity: 'obs-order-auth-01 (api.target.local)',
      matchedEntity: 'obs-hist-order-99 (api.previous.local)',
      score: 0.94,
      comparability: 'COMPATIBLE_WITH_LIMITATIONS',
      explanation: 'Cross-target match: identical endpoint template /api/v1/orders/{id} and auth role user.',
      revalidationNeeded: 'Target architecture differences must be verified empirically.',
    },
    {
      resultId: 'ccr-7213b',
      sourceEntity: 'obs-param-query-02 (api.target.local)',
      matchedEntity: 'obs-hist-query-42 (api.search.local)',
      score: 0.81,
      comparability: 'PARTIALLY_COMPARABLE',
      explanation: 'Same vulnerability category PARAMETER across differing endpoints.',
      revalidationNeeded: 'Parameter parsing logic must be verified on current target.',
    },
  ]);

  // Recommendations list
  const [recommendations, setRecommendations] = useState([
    {
      recId: 'rec-9011',
      patternId: 'pat-authz-inconsistency-01',
      patternTitle: 'Inconsistent Object Authorization on Numerical Path Parameters',
      priorityWeight: 0.85,
      rationale: 'Historical pattern matches FastAPI context. High likelihood of authorization gap on numeric IDs.',
      boundaries: { maxRequests: 2, readOnly: true },
      substitutesEvidence: false,
    },
  ]);

  const triggerDiscovery = () => {
    setIsProcessing(true);
    setActionMessage('Executing deterministic pattern discovery across indexed observations...');
    setTimeout(() => {
      setIsProcessing(false);
      setActionMessage('Pattern discovery complete: 6 recurring patterns verified, 0 network requests generated.');
    }, 600);
  };

  return (
    <div style={{ padding: '24px', backgroundColor: '#0B0F19', minHeight: '100vh', color: '#E2E8F0', fontFamily: 'system-ui, -apple-system, sans-serif' }}>
      {/* Top Banner: Invariant & Safety Metadata */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px', borderBottom: '1px solid #1E293B', paddingBottom: '16px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Network style={{ color: '#06B6D4', width: '28px', height: '28px' }} />
            <h1 style={{ fontSize: '22px', fontWeight: 'bold', margin: 0, color: '#F8FAFC' }}>
              Security Investigation Knowledge Graph
            </h1>
            <span style={{ fontSize: '11px', backgroundColor: '#0E7490', color: '#E0F2FE', padding: '2px 8px', borderRadius: '4px', fontWeight: 'bold' }}>
              STAGE 344
            </span>
          </div>
          <p style={{ margin: '4px 0 0 0', fontSize: '13px', color: '#94A3B8' }}>
            Cross-Case Learning, Recurring Pattern Discovery & Reusable Safe Fixtures (Local-First Cockpit)
          </p>
        </div>

        {/* Safety Invariant Badges */}
        <div style={{ display: 'flex', gap: '8px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', backgroundColor: '#132034', border: '1px solid #0284C7', padding: '6px 12px', borderRadius: '6px' }}>
            <ShieldCheck style={{ width: '16px', height: '16px', color: '#38BDF8' }} />
            <span style={{ fontSize: '11px', fontWeight: 'bold', color: '#E0F2FE' }}>HZN-344-SAFE-KNOWLEDGE</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', backgroundColor: '#064E3B', border: '1px solid #059669', padding: '6px 12px', borderRadius: '6px' }}>
            <Lock style={{ width: '16px', height: '16px', color: '#34D399' }} />
            <span style={{ fontSize: '11px', fontWeight: 'bold', color: '#ECFDF5' }}>0 Offline Requests</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', backgroundColor: '#1E1B4B', border: '1px solid #6366F1', padding: '6px 12px', borderRadius: '6px' }}>
            <Scale style={{ width: '16px', height: '16px', color: '#A5B4FC' }} />
            <span style={{ fontSize: '11px', fontWeight: 'bold', color: '#EEF2FF' }}>Zero Evidence Substitution</span>
          </div>
        </div>
      </div>

      {/* KPI Cards Row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(6, 1fr)', gap: '14px', marginBottom: '22px' }}>
        <div style={{ backgroundColor: '#1E293B', borderRadius: '8px', padding: '14px', border: '1px solid #334155' }}>
          <div style={{ fontSize: '11px', color: '#94A3B8', textTransform: 'uppercase', fontWeight: 'bold' }}>Indexed Nodes</div>
          <div style={{ fontSize: '22px', fontWeight: 'bold', color: '#38BDF8', marginTop: '4px' }}>{stats.totalNodes}</div>
          <div style={{ fontSize: '11px', color: '#64748B', marginTop: '2px' }}>Graph Entities</div>
        </div>
        <div style={{ backgroundColor: '#1E293B', borderRadius: '8px', padding: '14px', border: '1px solid #334155' }}>
          <div style={{ fontSize: '11px', color: '#94A3B8', textTransform: 'uppercase', fontWeight: 'bold' }}>Graph Edges</div>
          <div style={{ fontSize: '22px', fontWeight: 'bold', color: '#C084FC', marginTop: '4px' }}>{stats.totalEdges}</div>
          <div style={{ fontSize: '11px', color: '#64748B', marginTop: '2px' }}>Explicit Relationships</div>
        </div>
        <div style={{ backgroundColor: '#1E293B', borderRadius: '8px', padding: '14px', border: '1px solid #334155' }}>
          <div style={{ fontSize: '11px', color: '#94A3B8', textTransform: 'uppercase', fontWeight: 'bold' }}>Discovered Patterns</div>
          <div style={{ fontSize: '22px', fontWeight: 'bold', color: '#34D399', marginTop: '4px' }}>{stats.discoveredPatterns}</div>
          <div style={{ fontSize: '11px', color: '#64748B', marginTop: '2px' }}>Evidence-Backed</div>
        </div>
        <div style={{ backgroundColor: '#1E293B', borderRadius: '8px', padding: '14px', border: '1px solid #334155' }}>
          <div style={{ fontSize: '11px', color: '#94A3B8', textTransform: 'uppercase', fontWeight: 'bold' }}>Safe Test Fixtures</div>
          <div style={{ fontSize: '22px', fontWeight: 'bold', color: '#FCD34D', marginTop: '4px' }}>{stats.reusableFixtures}</div>
          <div style={{ fontSize: '11px', color: '#64748B', marginTop: '2px' }}>≤ 2 Req / Read-Only</div>
        </div>
        <div style={{ backgroundColor: '#1E293B', borderRadius: '8px', padding: '14px', border: '1px solid #334155' }}>
          <div style={{ fontSize: '11px', color: '#94A3B8', textTransform: 'uppercase', fontWeight: 'bold' }}>Cross-Case Links</div>
          <div style={{ fontSize: '22px', fontWeight: 'bold', color: '#60A5FA', marginTop: '4px' }}>{stats.crossCaseLinks}</div>
          <div style={{ fontSize: '11px', color: '#64748B', marginTop: '2px' }}>Context Attributed</div>
        </div>
        <div style={{ backgroundColor: '#1E293B', borderRadius: '8px', padding: '14px', border: '1px solid #334155' }}>
          <div style={{ fontSize: '11px', color: '#94A3B8', textTransform: 'uppercase', fontWeight: 'bold' }}>Offline Traffic</div>
          <div style={{ fontSize: '22px', fontWeight: 'bold', color: '#4ADE80', marginTop: '4px' }}>0 Req</div>
          <div style={{ fontSize: '11px', color: '#64748B', marginTop: '2px' }}>Private & Local-First</div>
        </div>
      </div>

      {/* Action Notification Message */}
      {actionMessage && (
        <div style={{ backgroundColor: '#0C4A6E', border: '1px solid #0284C7', borderRadius: '6px', padding: '10px 14px', marginBottom: '16px', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <span style={{ fontSize: '13px', color: '#E0F2FE' }}>{actionMessage}</span>
          <button onClick={() => setActionMessage(null)} style={{ background: 'none', border: 'none', color: '#BAE6FD', cursor: 'pointer', fontSize: '12px' }}>Dismiss</button>
        </div>
      )}

      {/* Tabs Navigation */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid #1E293B', paddingBottom: '12px', marginBottom: '18px' }}>
        {[
          { id: 'patterns', label: 'Discovered Patterns', icon: Zap },
          { id: 'graph', label: 'Knowledge Graph & Search', icon: Network },
          { id: 'relationships', label: 'Cross-Case Relationships', icon: Share2 },
          { id: 'fixtures', label: 'Reusable Safe Fixtures', icon: Shield },
          { id: 'recommendations', label: 'Advisory Gap Planning', icon: Layers },
        ].map(tab => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '8px 14px',
                borderRadius: '6px',
                fontSize: '13px',
                fontWeight: isActive ? 'bold' : 'normal',
                backgroundColor: isActive ? '#0284C7' : '#1E293B',
                color: isActive ? '#FFFFFF' : '#94A3B8',
                border: '1px solid',
                borderColor: isActive ? '#38BDF8' : '#334155',
                cursor: 'pointer',
              }}
            >
              <Icon style={{ width: '15px', height: '15px' }} />
              {tab.label}
            </button>
          );
        })}

        <div style={{ marginLeft: 'auto' }}>
          <button
            onClick={triggerDiscovery}
            disabled={isProcessing}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '8px 14px',
              borderRadius: '6px',
              fontSize: '13px',
              backgroundColor: '#059669',
              color: '#FFFFFF',
              border: 'none',
              cursor: isProcessing ? 'wait' : 'pointer',
              fontWeight: 'bold',
            }}
          >
            <RefreshCw style={{ width: '14px', height: '14px', animation: isProcessing ? 'spin 1s linear infinite' : 'none' }} />
            Discover Patterns
          </button>
        </div>
      </div>

      {/* Tab 1: Discovered Patterns */}
      {activeTab === 'patterns' && (
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
            <h3 style={{ margin: 0, fontSize: '15px', color: '#F1F5F9' }}>Evidence-Backed Recurring Security Patterns</h3>
            <span style={{ fontSize: '12px', color: '#94A3B8' }}>Minimum 2 independent evidence records required for promotion</span>
          </div>

          <div style={{ display: 'grid', gap: '14px' }}>
            {patterns.map(pat => (
              <div key={pat.patternId} style={{ backgroundColor: '#1E293B', border: '1px solid #334155', borderRadius: '8px', padding: '16px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                      <span style={{ fontSize: '14px', fontWeight: 'bold', color: '#38BDF8' }}>{pat.title}</span>
                      <span style={{ fontSize: '11px', backgroundColor: '#0284C7', color: '#FFFFFF', padding: '2px 8px', borderRadius: '4px' }}>
                        {pat.category}
                      </span>
                      <span style={{ fontSize: '11px', backgroundColor: '#065F46', color: '#A7F3D0', padding: '2px 8px', borderRadius: '4px', fontWeight: 'bold' }}>
                        {pat.lifecycleState}
                      </span>
                    </div>
                    <p style={{ margin: '8px 0', fontSize: '13px', color: '#CBD5E1' }}>{pat.description}</p>
                  </div>
                  <div style={{ textAlign: 'right' }}>
                    <div style={{ fontSize: '12px', color: '#94A3B8' }}>Confidence</div>
                    <div style={{ fontSize: '18px', fontWeight: 'bold', color: '#34D399' }}>{(pat.confidence * 100).toFixed(0)}%</div>
                  </div>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '10px', marginTop: '12px', backgroundColor: '#0F172A', padding: '10px', borderRadius: '6px', fontSize: '12px' }}>
                  <div>
                    <span style={{ color: '#64748B' }}>Target Archetype:</span>
                    <div style={{ color: '#F8FAFC', fontWeight: '500' }}>{pat.targetArchetype}</div>
                  </div>
                  <div>
                    <span style={{ color: '#64748B' }}>Supporting Evidence:</span>
                    <div style={{ color: '#34D399', fontWeight: '500' }}>{pat.supportingCount} independent hashes</div>
                  </div>
                  <div>
                    <span style={{ color: '#64748B' }}>Context Profile:</span>
                    <div style={{ color: '#F8FAFC' }}>{pat.observedContext.framework} / {pat.observedContext.language}</div>
                  </div>
                  <div>
                    <span style={{ color: '#64748B' }}>Contradictions:</span>
                    <div style={{ color: pat.contradictoryCount > 0 ? '#F87171' : '#34D399' }}>{pat.contradictoryCount} active</div>
                  </div>
                </div>

                <div style={{ marginTop: '10px', display: 'flex', alignItems: 'center', gap: '8px', fontSize: '12px', color: '#CBD5E1' }}>
                  <AlertTriangle style={{ width: '14px', height: '14px', color: '#FBBF24' }} />
                  <span><strong>Revalidation Mandate:</strong> {pat.revalidationAdvice}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab 2: Graph & Search */}
      {activeTab === 'graph' && (
        <div>
          <div style={{ display: 'flex', gap: '10px', marginBottom: '16px' }}>
            <div style={{ position: 'relative', flex: 1 }}>
              <Search style={{ position: 'absolute', left: '12px', top: '10px', width: '16px', height: '16px', color: '#64748B' }} />
              <input
                type="text"
                placeholder="Deterministic lexical and ID search across nodes, patterns, and fixtures..."
                value={searchQuery}
                onChange={e => setSearchQuery(e.target.value)}
                style={{
                  width: '100%',
                  padding: '9px 12px 9px 38px',
                  backgroundColor: '#1E293B',
                  border: '1px solid #334155',
                  borderRadius: '6px',
                  color: '#FFFFFF',
                  fontSize: '13px',
                }}
              />
            </div>
            <button style={{ padding: '9px 16px', backgroundColor: '#0284C7', color: '#FFFFFF', border: 'none', borderRadius: '6px', fontWeight: 'bold', fontSize: '13px', cursor: 'pointer' }}>
              Search Knowledge
            </button>
          </div>

          <div style={{ backgroundColor: '#1E293B', borderRadius: '8px', padding: '16px', border: '1px solid #334155' }}>
            <h4 style={{ margin: '0 0 12px 0', fontSize: '14px', color: '#F1F5F9' }}>BFS Subgraph Topology (Root: pat-authz-inconsistency-01)</h4>
            <div style={{ backgroundColor: '#0F172A', padding: '16px', borderRadius: '6px', fontFamily: 'monospace', fontSize: '12px', color: '#38BDF8' }}>
              <div>[ROOT] Pattern: pat-authz-inconsistency-01 (Lifecycle: SUPPORTED)</div>
              <div style={{ paddingLeft: '20px', color: '#94A3B8' }}>└── (SUPPORTED_BY) ──&gt; Node: obs-api-01 [/api/v1/orders/101] (Depth: 1)</div>
              <div style={{ paddingLeft: '20px', color: '#94A3B8' }}>└── (SUPPORTED_BY) ──&gt; Node: obs-api-02 [/api/v1/orders/202] (Depth: 1)</div>
              <div style={{ paddingLeft: '40px', color: '#64748B' }}>└── (VALIDATED_BY) ──&gt; Fixture: tmpl-bola-account-01 (Depth: 2)</div>
            </div>
            <div style={{ marginTop: '10px', fontSize: '12px', color: '#64748B' }}>
              Cycle detection active. Inferred relationships explicitly distinguished from direct observations.
            </div>
          </div>
        </div>
      )}

      {/* Tab 3: Cross-Case Relationships */}
      {activeTab === 'relationships' && (
        <div>
          <div style={{ marginBottom: '14px', fontSize: '13px', color: '#94A3B8' }}>
            Bounded cross-investigation relationship matches with explainable attribution and revalidation requirements.
          </div>
          <div style={{ display: 'grid', gap: '12px' }}>
            {relationships.map(rel => (
              <div key={rel.resultId} style={{ backgroundColor: '#1E293B', border: '1px solid #334155', borderRadius: '8px', padding: '14px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <span style={{ fontSize: '13px', fontWeight: 'bold', color: '#F8FAFC' }}>{rel.sourceEntity}</span>
                    <ArrowRight style={{ width: '14px', height: '14px', color: '#64748B' }} />
                    <span style={{ fontSize: '13px', fontWeight: 'bold', color: '#38BDF8' }}>{rel.matchedEntity}</span>
                  </div>
                  <span style={{ fontSize: '11px', backgroundColor: '#1E3A8A', color: '#BFDBFE', padding: '2px 8px', borderRadius: '4px', fontWeight: 'bold' }}>
                    {rel.comparability}
                  </span>
                </div>
                <p style={{ margin: '4px 0', fontSize: '13px', color: '#CBD5E1' }}>{rel.explanation}</p>
                <div style={{ marginTop: '8px', fontSize: '12px', color: '#FCD34D' }}>
                  <strong>Revalidation:</strong> {rel.revalidationNeeded}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab 4: Reusable Fixtures */}
      {activeTab === 'fixtures' && (
        <div>
          <div style={{ marginBottom: '14px', fontSize: '13px', color: '#94A3B8' }}>
            Abstracted validation templates extracted from verified findings. Strictly bound to ≤ 2 requests, read-only default, with zero stored secrets.
          </div>
          <div style={{ display: 'grid', gap: '12px' }}>
            {fixtures.map(fix => (
              <div key={fix.templateId} style={{ backgroundColor: '#1E293B', border: '1px solid #334155', borderRadius: '8px', padding: '14px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <span style={{ fontSize: '14px', fontWeight: 'bold', color: '#F8FAFC' }}>{fix.name}</span>
                    <span style={{ fontSize: '11px', backgroundColor: '#0284C7', color: '#FFFFFF', padding: '2px 6px', borderRadius: '4px' }}>
                      {fix.category}
                    </span>
                  </div>
                  <div style={{ display: 'flex', gap: '6px' }}>
                    <span style={{ fontSize: '11px', backgroundColor: '#065F46', color: '#A7F3D0', padding: '2px 8px', borderRadius: '4px', fontWeight: 'bold' }}>
                      Max {fix.maxRequests} Requests
                    </span>
                    <span style={{ fontSize: '11px', backgroundColor: '#1E1B4B', color: '#C7D2FE', padding: '2px 8px', borderRadius: '4px', fontWeight: 'bold' }}>
                      Read-Only
                    </span>
                  </div>
                </div>
                <div style={{ fontSize: '13px', color: '#CBD5E1', marginBottom: '6px' }}><strong>Purpose:</strong> {fix.testPurpose}</div>
                <div style={{ fontSize: '12px', color: '#94A3B8' }}><strong>Expected:</strong> {fix.expectedBehavior}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab 5: Advisory Recommendations */}
      {activeTab === 'recommendations' && (
        <div>
          <div style={{ marginBottom: '14px', fontSize: '13px', color: '#94A3B8' }}>
            Investigation hypotheses suggested to Stage 341 and Stage 342. Invariant: Historical patterns never substitute for target evidence.
          </div>
          <div style={{ display: 'grid', gap: '12px' }}>
            {recommendations.map(rec => (
              <div key={rec.recId} style={{ backgroundColor: '#1E293B', border: '1px solid #334155', borderRadius: '8px', padding: '14px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                  <span style={{ fontSize: '14px', fontWeight: 'bold', color: '#38BDF8' }}>{rec.patternTitle}</span>
                  <span style={{ fontSize: '11px', backgroundColor: '#064E3B', color: '#A7F3D0', padding: '2px 8px', borderRadius: '4px', fontWeight: 'bold' }}>
                    Weight: {rec.priorityWeight}
                  </span>
                </div>
                <p style={{ margin: '6px 0', fontSize: '13px', color: '#CBD5E1' }}>{rec.rationale}</p>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginTop: '8px', fontSize: '12px', color: '#34D399' }}>
                  <CheckCircle style={{ width: '14px', height: '14px' }} />
                  <span>Requires affirmative analyst authorization before scheduling validation probe.</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
