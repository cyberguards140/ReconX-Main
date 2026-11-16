import React, { useState } from 'react';
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  BarChart2,
  CheckCircle,
  Clock,
  Compass,
  Cpu,
  Database,
  ExternalLink,
  Eye,
  FileText,
  Filter,
  GitBranch,
  Layers,
  Lock,
  RefreshCw,
  RotateCcw,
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

export default function WorkflowGraphCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview'); // 'overview', 'sequences', 'leads', 'graph', 'simulator'
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedSequence, setSelectedSequence] = useState(null);
  const [selectedLead, setSelectedLead] = useState(null);
  const [isSimulating, setIsSimulating] = useState(false);

  // Engine status
  const [status, setStatus] = useState({
    stageId: "HZN-333-WORKFLOW-GRAPH",
    safetyInvariant: "HZN-333-WORKFLOW-INTEGRITY",
    engineStatus: "OPERATIONAL",
    targetId: activeProject?.name || "target-api.corp.local",
    totalNodes: 18,
    totalEdges: 24,
    totalSequences: 4,
    crossScanSequences: 1,
    totalSecurityLeads: 3,
    lastUpdated: new Date().toISOString(),
  });

  // Reconstructed workflow sequences
  const [sequences, setSequences] = useState([
    {
      sequence_id: "WSEQ-4f8a29b101c4",
      workflow_name: "Order Checkout & Payment Pipeline",
      target_id: "target-api.corp.local",
      is_cross_scan: false,
      overall_confidence: 0.95,
      has_cycle: false,
      cycle_count: 0,
      steps: [
        { step_index: 0, method: "POST", endpoint: "/api/cart/items", auth_state: "AUTHENTICATED_USER", role: "customer", status_code: 201 },
        { step_index: 1, method: "GET", endpoint: "/api/checkout/summary", auth_state: "AUTHENTICATED_USER", role: "customer", status_code: 200 },
        { step_index: 2, method: "POST", endpoint: "/api/checkout/payment", auth_state: "AUTHENTICATED_USER", role: "customer", status_code: 200 },
        { step_index: 3, method: "POST", endpoint: "/api/order/confirm", auth_state: "AUTHENTICATED_USER", role: "customer", status_code: 200 },
      ],
    },
    {
      sequence_id: "WSEQ-9c12e847aa3b",
      workflow_name: "Direct Order Confirmation Bypass",
      target_id: "target-api.corp.local",
      is_cross_scan: false,
      overall_confidence: 0.90,
      has_cycle: false,
      cycle_count: 0,
      steps: [
        { step_index: 0, method: "GET", endpoint: "/api/products/search", auth_state: "UNAUTHENTICATED", role: "guest", status_code: 200 },
        { step_index: 1, method: "POST", endpoint: "/api/order/confirm", auth_state: "UNAUTHENTICATED", role: "guest", status_code: 200 },
      ],
    },
    {
      sequence_id: "WSEQ-7103a8de9f52",
      workflow_name: "Post-Logout Session Persistence",
      target_id: "target-api.corp.local",
      is_cross_scan: false,
      overall_confidence: 0.88,
      has_cycle: false,
      cycle_count: 0,
      steps: [
        { step_index: 0, method: "POST", endpoint: "/api/auth/login", auth_state: "AUTHENTICATED_USER", role: "member", status_code: 200 },
        { step_index: 1, method: "POST", endpoint: "/api/auth/logout", auth_state: "INVALIDATED", role: "member", status_code: 204 },
        { step_index: 2, method: "GET", endpoint: "/api/account/profile", auth_state: "AUTHENTICATED_USER", role: "member", status_code: 200 },
      ],
    },
    {
      sequence_id: "WSEQ-bb54301988ef",
      workflow_name: "Cross-Scan Synthetic Administration Flow",
      target_id: "target-api.corp.local",
      is_cross_scan: true,
      overall_confidence: 0.54,
      has_cycle: false,
      cycle_count: 0,
      steps: [
        { step_index: 0, method: "GET", endpoint: "/api/admin/dashboard", auth_state: "AUTHENTICATED_USER", role: "user", status_code: 200, scan_id: "SCAN-2026-001" },
        { step_index: 1, method: "POST", endpoint: "/api/admin/users/export", auth_state: "AUTHENTICATED_USER", role: "user", status_code: 200, scan_id: "SCAN-2026-002" },
      ],
    },
  ]);

  // Security leads
  const [leads, setLeads] = useState([
    {
      lead_id: "WLEAD-789a421bce90",
      pattern_type: "PATTERN_STEP_ORDER_BYPASS",
      title: "Workflow Step Order Bypass: /api/order/confirm",
      description: "Action endpoint '/api/order/confirm' succeeded (status 200) without prior execution of payment prerequisite step '/api/checkout/payment'.",
      sequence_id: "WSEQ-9c12e847aa3b",
      security_relevance: 0.90,
      confidence: 0.765,
      benign_explanation: "The server may cache payment state across re-auths or allow zero-cost vouchers bypassing payment processing.",
      suggested_verification: "Invoke '/api/order/confirm' directly in a freshly initialized session with an arbitrary order ID to test for state enforcement failure.",
      affected_nodes: ["/api/order/confirm", "/api/checkout/payment"],
      created_at: new Date().toISOString(),
    },
    {
      lead_id: "WLEAD-3210ef89ab44",
      pattern_type: "PATTERN_SESSION_STATE_DESYNC",
      title: "Session State Desync: Active Step After Logout",
      description: "Endpoint '/api/account/profile' returned HTTP 200 in authenticated state following logout invocation at step 1.",
      sequence_id: "WSEQ-7103a8de9f52",
      security_relevance: 0.88,
      confidence: 0.792,
      benign_explanation: "Eventual consistency across distributed session caches or stateless JWT token with remaining valid lifespan without blacklist verification.",
      suggested_verification: "Verify whether the bearer token continues to function after the expected JWT exp claim expires.",
      affected_nodes: ["/api/auth/logout", "/api/account/profile"],
      created_at: new Date().toISOString(),
    },
    {
      lead_id: "WLEAD-56ef01823ab9",
      pattern_type: "PATTERN_PRIVILEGE_WORKFLOW_CROSSING",
      title: "Privilege Workflow Crossing: Role 'user' accessed /api/admin/dashboard",
      description: "Low-privilege role 'user' invoked administrative endpoint '/api/admin/dashboard' resulting in HTTP 200.",
      sequence_id: "WSEQ-bb54301988ef",
      security_relevance: 0.92,
      confidence: 0.486,
      benign_explanation: "Endpoint may implement fine-grained scoping returning user-specific dashboard data despite the admin URL prefix.",
      suggested_verification: "Compare response payload against tenant admin response to check for global configuration exposure.",
      affected_nodes: ["/api/admin/dashboard"],
      created_at: new Date().toISOString(),
    },
  ]);

  const handleSimulateTrace = () => {
    setIsSimulating(true);
    setTimeout(() => {
      setIsSimulating(false);
      setStatus(prev => ({
        ...prev,
        totalNodes: prev.totalNodes + 2,
        totalEdges: prev.totalEdges + 3,
        totalSequences: prev.totalSequences + 1,
        lastUpdated: new Date().toISOString(),
      }));
    }, 600);
  };

  return (
    <div style={{ padding: '24px', backgroundColor: '#0f172a', minHeight: '100vh', color: '#f8fafc' }}>
      {/* Top Banner */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <h1 style={{ fontSize: '24px', fontWeight: 'bold', margin: 0, color: '#f8fafc' }}>
              Workflow & Multi-Step State Graph
            </h1>
            <span style={{
              backgroundColor: '#1e293b',
              color: '#38bdf8',
              fontSize: '12px',
              padding: '4px 10px',
              borderRadius: '9999px',
              fontWeight: '600',
              border: '1px solid #0284c7'
            }}>
              {status.stageId}
            </span>
            <span style={{
              backgroundColor: '#064e3b',
              color: '#34d399',
              fontSize: '12px',
              padding: '4px 10px',
              borderRadius: '9999px',
              fontWeight: '600'
            }}>
              {status.engineStatus}
            </span>
          </div>
          <p style={{ color: '#94a3b8', margin: '4px 0 0 0', fontSize: '14px' }}>
            Reconstructs evidence-backed cross-endpoint workflows, auth states, and multi-step sequence vulnerabilities.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
          <button
            onClick={handleSimulateTrace}
            disabled={isSimulating}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              padding: '8px 16px',
              backgroundColor: '#2563eb',
              color: 'white',
              border: 'none',
              borderRadius: '6px',
              cursor: isSimulating ? 'not-allowed' : 'pointer',
              fontWeight: '500',
              fontSize: '14px',
            }}
          >
            <RefreshCw size={16} className={isSimulating ? 'animate-spin' : ''} />
            {isSimulating ? 'Ingesting Trace...' : 'Ingest Trace'}
          </button>
        </div>
      </div>

      {/* Safety Invariant Banner */}
      <div style={{
        backgroundColor: '#1e1b4b',
        border: '1px solid #4338ca',
        borderRadius: '8px',
        padding: '12px 16px',
        marginBottom: '24px',
        display: 'flex',
        alignItems: 'center',
        gap: '12px'
      }}>
        <ShieldCheck size={20} color="#a5b4fc" />
        <span style={{ fontSize: '13px', color: '#c7d2fe' }}>
          <strong>Safety Invariant ({status.safetyInvariant}):</strong> Workflow graphs represent observed or inferred behavior, never automatic proof of exploitability. Sequences spanning distinct scans are explicitly marked as synthetic (<code style={{ color: '#f43f5e' }}>is_cross_scan=True</code>).
        </span>
      </div>

      {/* Metrics Ribbon */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: '16px', marginBottom: '24px' }}>
        <div style={{ backgroundColor: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', color: '#94a3b8' }}>
            <span style={{ fontSize: '13px' }}>Graph Nodes</span>
            <Database size={16} color="#38bdf8" />
          </div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', marginTop: '8px', color: '#f8fafc' }}>{status.totalNodes}</div>
          <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>Endpoints, Requests, Auth States</div>
        </div>

        <div style={{ backgroundColor: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', color: '#94a3b8' }}>
            <span style={{ fontSize: '13px' }}>Graph Edges</span>
            <GitBranch size={16} color="#818cf8" />
          </div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', marginTop: '8px', color: '#f8fafc' }}>{status.totalEdges}</div>
          <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>Direct & Inferred Relationships</div>
        </div>

        <div style={{ backgroundColor: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', color: '#94a3b8' }}>
            <span style={{ fontSize: '13px' }}>Reconstructed Sequences</span>
            <Layers size={16} color="#34d399" />
          </div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', marginTop: '8px', color: '#f8fafc' }}>{status.totalSequences}</div>
          <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>Multi-Step Traversed Paths</div>
        </div>

        <div style={{ backgroundColor: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', color: '#94a3b8' }}>
            <span style={{ fontSize: '13px' }}>Cross-Scan Synthetic</span>
            <Clock size={16} color="#fbbf24" />
          </div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', marginTop: '8px', color: '#fbbf24' }}>{status.crossScanSequences}</div>
          <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>Discounted Confidence Paths</div>
        </div>

        <div style={{ backgroundColor: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', color: '#94a3b8' }}>
            <span style={{ fontSize: '13px' }}>Security Leads</span>
            <ShieldAlert size={16} color="#f87171" />
          </div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', marginTop: '8px', color: '#f87171' }}>{status.totalSecurityLeads}</div>
          <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>Investigative Hypotheses</div>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ borderBottom: '1px solid #334155', marginBottom: '20px', display: 'flex', gap: '8px' }}>
        {[
          { id: 'overview', label: 'Engine Overview', icon: Activity },
          { id: 'sequences', label: `Sequences (${sequences.length})`, icon: Layers },
          { id: 'leads', label: `Security Leads (${leads.length})`, icon: ShieldAlert },
          { id: 'graph', label: 'Graph Visualizer', icon: Compass },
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
                padding: '10px 16px',
                backgroundColor: 'transparent',
                color: isActive ? '#38bdf8' : '#94a3b8',
                border: 'none',
                borderBottom: isActive ? '2px solid #38bdf8' : '2px solid transparent',
                cursor: 'pointer',
                fontWeight: isActive ? '600' : '500',
                fontSize: '14px',
              }}
            >
              <Icon size={16} />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab 1: Engine Overview */}
      {activeTab === 'overview' && (
        <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '20px' }}>
          <div style={{ backgroundColor: '#1e293b', padding: '20px', borderRadius: '8px', border: '1px solid #334155' }}>
            <h3 style={{ fontSize: '16px', fontWeight: '600', marginBottom: '16px' }}>6 Core Security Workflow Patterns</h3>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '12px' }}>
              {[
                { name: "Unauthenticated Step in Workflow", desc: "Intermediate/terminal step accessible without authentication headers." },
                { name: "Workflow Step Order Bypass", desc: "Sensitive action executed without prior mandatory validation step." },
                { name: "Session State Desynchronization", desc: "Active authenticated access continues after logout invalidation." },
                { name: "Privilege Workflow Crossing", desc: "Low-privilege role successfully traversing administrative workflows." },
                { name: "Sensitive Data Exposure in Flow", desc: "Upstream POST body parameters leaked in downstream GET query URLs." },
                { name: "Security Header Degradation", desc: "Missing CSP or X-Frame-Options on critical workflow interaction steps." },
              ].map((p, idx) => (
                <div key={idx} style={{ backgroundColor: '#0f172a', padding: '12px', borderRadius: '6px', border: '1px solid #334155' }}>
                  <div style={{ fontWeight: '600', color: '#f1f5f9', fontSize: '13px' }}>{p.name}</div>
                  <div style={{ color: '#94a3b8', fontSize: '12px', marginTop: '4px' }}>{p.desc}</div>
                </div>
              ))}
            </div>
          </div>

          <div style={{ backgroundColor: '#1e293b', padding: '20px', borderRadius: '8px', border: '1px solid #334155' }}>
            <h3 style={{ fontSize: '16px', fontWeight: '600', marginBottom: '16px' }}>Graph Exploration Bounds</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', fontSize: '13px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid #334155', paddingBottom: '6px' }}>
                <span style={{ color: '#94a3b8' }}>Max Sequence Length</span>
                <span style={{ color: '#38bdf8', fontWeight: '600' }}>20 steps</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid #334155', paddingBottom: '6px' }}>
                <span style={{ color: '#94a3b8' }}>Max Graph Nodes</span>
                <span style={{ color: '#38bdf8', fontWeight: '600' }}>5,000</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid #334155', paddingBottom: '6px' }}>
                <span style={{ color: '#94a3b8' }}>Max Graph Edges</span>
                <span style={{ color: '#38bdf8', fontWeight: '600' }}>10,000</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid #334155', paddingBottom: '6px' }}>
                <span style={{ color: '#94a3b8' }}>Max Branches / Node</span>
                <span style={{ color: '#38bdf8', fontWeight: '600' }}>50 branches</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span style={{ color: '#94a3b8' }}>Cycle Handling</span>
                <span style={{ color: '#34d399', fontWeight: '600' }}>Bounded Loop Detection</span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tab 2: Reconstructed Sequences */}
      {activeTab === 'sequences' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {sequences.map(seq => (
            <div
              key={seq.sequence_id}
              style={{
                backgroundColor: '#1e293b',
                padding: '16px',
                borderRadius: '8px',
                border: seq.is_cross_scan ? '1px solid #b45309' : '1px solid #334155',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <span style={{ fontWeight: 'bold', fontSize: '15px', color: '#f8fafc' }}>{seq.workflow_name}</span>
                    <span style={{ fontSize: '12px', color: '#64748b' }}>({seq.sequence_id})</span>
                    {seq.is_cross_scan && (
                      <span style={{ backgroundColor: '#78350f', color: '#fde68a', fontSize: '11px', padding: '2px 8px', borderRadius: '4px' }}>
                        Cross-Scan Synthetic
                      </span>
                    )}
                  </div>
                </div>
                <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
                  <span style={{ fontSize: '13px', color: '#94a3b8' }}>Confidence: <strong style={{ color: seq.overall_confidence > 0.8 ? '#34d399' : '#fbbf24' }}>{seq.overall_confidence.toFixed(2)}</strong></span>
                </div>
              </div>

              {/* Step Flow Ribbon */}
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', overflowX: 'auto', padding: '8px 0' }}>
                {seq.steps.map((st, i) => (
                  <React.Fragment key={i}>
                    <div style={{
                      backgroundColor: '#0f172a',
                      padding: '8px 12px',
                      borderRadius: '6px',
                      border: '1px solid #334155',
                      minWidth: '160px',
                    }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '11px', color: '#94a3b8', marginBottom: '4px' }}>
                        <span>Step {st.step_index}</span>
                        <span style={{ color: st.status_code === 200 || st.status_code === 201 ? '#34d399' : '#f87171' }}>{st.status_code}</span>
                      </div>
                      <div style={{ fontSize: '12px', fontWeight: '600', color: '#f8fafc' }}>
                        <span style={{ color: st.method === 'POST' ? '#38bdf8' : '#a78bfa', marginRight: '6px' }}>{st.method}</span>
                        {st.endpoint}
                      </div>
                      <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>
                        {st.auth_state} | {st.role || 'anon'}
                      </div>
                    </div>
                    {i < seq.steps.length - 1 && <ArrowRight size={14} color="#64748b" />}
                  </React.Fragment>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Tab 3: Security Leads */}
      {activeTab === 'leads' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {leads.map(lead => (
            <div
              key={lead.lead_id}
              style={{
                backgroundColor: '#1e293b',
                padding: '20px',
                borderRadius: '8px',
                border: '1px solid #7f1d1d',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '12px' }}>
                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <ShieldAlert size={18} color="#f87171" />
                    <h4 style={{ fontSize: '16px', fontWeight: 'bold', color: '#f87171', margin: 0 }}>{lead.title}</h4>
                    <span style={{ backgroundColor: '#450a0a', color: '#fca5a5', fontSize: '11px', padding: '2px 8px', borderRadius: '4px' }}>
                      {lead.pattern_type}
                    </span>
                  </div>
                  <div style={{ color: '#64748b', fontSize: '12px', marginTop: '4px' }}>
                    Lead ID: {lead.lead_id} | Sequence: {lead.sequence_id}
                  </div>
                </div>

                <div style={{ display: 'flex', gap: '16px', alignItems: 'center' }}>
                  <div style={{ textAlign: 'right' }}>
                    <div style={{ fontSize: '11px', color: '#94a3b8' }}>Security Relevance</div>
                    <div style={{ fontSize: '14px', fontWeight: 'bold', color: '#f87171' }}>{lead.security_relevance.toFixed(2)}</div>
                  </div>
                  <div style={{ textAlign: 'right' }}>
                    <div style={{ fontSize: '11px', color: '#94a3b8' }}>Confidence</div>
                    <div style={{ fontSize: '14px', fontWeight: 'bold', color: '#38bdf8' }}>{lead.confidence.toFixed(2)}</div>
                  </div>
                </div>
              </div>

              <p style={{ color: '#e2e8f0', fontSize: '13px', lineHeight: '1.5', margin: '0 0 16px 0' }}>
                {lead.description}
              </p>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', backgroundColor: '#0f172a', padding: '12px', borderRadius: '6px', border: '1px solid #334155' }}>
                <div>
                  <div style={{ fontSize: '12px', fontWeight: '600', color: '#34d399', marginBottom: '4px' }}>Alternative Benign Explanation</div>
                  <div style={{ fontSize: '12px', color: '#94a3b8', lineHeight: '1.4' }}>{lead.benign_explanation}</div>
                </div>
                <div>
                  <div style={{ fontSize: '12px', fontWeight: '600', color: '#38bdf8', marginBottom: '4px' }}>Suggested Verification Action</div>
                  <div style={{ fontSize: '12px', color: '#94a3b8', lineHeight: '1.4' }}>{lead.suggested_verification}</div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Tab 4: Graph Visualizer */}
      {activeTab === 'graph' && (
        <div style={{ backgroundColor: '#1e293b', padding: '24px', borderRadius: '8px', border: '1px solid #334155', textAlign: 'center' }}>
          <Compass size={48} color="#38bdf8" style={{ margin: '0 auto 16px auto' }} />
          <h3 style={{ fontSize: '16px', fontWeight: 'bold', color: '#f8fafc', marginBottom: '8px' }}>Multi-Step Workflow Graph Visualizer</h3>
          <p style={{ color: '#94a3b8', fontSize: '14px', maxWidth: '600px', margin: '0 auto 24px auto' }}>
            Interactive node-link graph mapping HTTP Endpoints, Requests, Responses, and Auth Context Transitions.
          </p>
          <div style={{ display: 'inline-flex', gap: '12px', backgroundColor: '#0f172a', padding: '12px 20px', borderRadius: '6px', border: '1px solid #334155' }}>
            <span style={{ fontSize: '13px', color: '#38bdf8' }}>● Endpoints (8)</span>
            <span style={{ fontSize: '13px', color: '#34d399' }}>● Responses (8)</span>
            <span style={{ fontSize: '13px', color: '#a78bfa' }}>● Auth States (2)</span>
            <span style={{ fontSize: '13px', color: '#fbbf24' }}>● State Transitions (2)</span>
          </div>
        </div>
      )}
    </div>
  );
}
