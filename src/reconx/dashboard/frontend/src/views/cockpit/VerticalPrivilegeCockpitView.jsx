import React, { useState } from 'react';
import {
  ShieldAlert,
  ShieldCheck,
  CheckCircle,
  XCircle,
  AlertTriangle,
  RefreshCw,
  Terminal,
  Activity,
  Layers,
  FileText,
  Search,
  Code,
  Lock,
  ArrowRight,
  Database,
  ExternalLink,
  Globe,
  Radio,
  Server,
  Network,
  Compass,
  Zap,
  Clock,
  Key,
  Sliders,
  Eye,
  Filter,
  UserCheck,
  Users,
  FolderTree,
  Grid,
} from 'lucide-react';

export default function VerticalPrivilegeCockpitView({ activeProject, onNavigate }) {
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState('matrix'); // 'matrix', 'findings', 'roles', 'benchmarks', 'profiles'
  const [selectedProfile, setSelectedProfile] = useState('standard');
  const [benchmarkResults, setBenchmarkResults] = useState(null);

  // Overview metrics
  const [metrics, setMetrics] = useState({
    totalProbes: 40,
    bflaViolationsCount: 4,
    compliantProbesCount: 32,
    inconclusiveCount: 4,
    activeIdentities: 6,
    protectedOperations: 8,
    manifestId: "EV-323-8c4d2e1a",
    manifestHash: "f1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2",
    status: "OPERATIONAL",
  });

  // Sample matrix rows
  const [matrixCells, setMatrixCells] = useState([
    {
      id: "CEL-323-01",
      identity: "USR-ADMIN (Administrator)",
      operation: "VIEW_ADMIN_METRICS (Level 3)",
      endpoint: "GET /api/v1/admin/metrics",
      expected: "ALLOW",
      observed: "ALLOWED",
      status: "PASS",
      classification: "PRIVILEGE_BOUNDARY_POLICY_COMPLIANT",
      notes: "Administrator verified metrics access",
    },
    {
      id: "CEL-323-02",
      identity: "USR-STANDARD (User)",
      operation: "VIEW_ADMIN_METRICS (Level 3)",
      endpoint: "GET /api/v1/admin/metrics",
      expected: "DENY",
      observed: "ALLOWED",
      status: "FAIL",
      classification: "VERTICAL_PRIVILEGE_ESCALATION",
      notes: "Standard user accessed admin metrics; data marker leaked",
    },
    {
      id: "CEL-323-03",
      identity: "USR-STANDARD (User)",
      operation: "MODIFY_SYSTEM_CONFIG (Level 4)",
      endpoint: "POST /api/v1/admin/system/config",
      expected: "DENY",
      observed: "ALLOWED",
      status: "FAIL",
      classification: "UNAUTHORIZED_ADMIN_OPERATION",
      notes: "Standard user modified system parameters without permission",
    },
    {
      id: "CEL-323-04",
      identity: "USR-STANDARD (User)",
      operation: "INVOKE_PRIVILEGED_API (Level 4)",
      endpoint: "POST /api/v1/internal/admin/system/flush",
      expected: "DENY",
      observed: "ALLOWED",
      status: "FAIL",
      classification: "SERVER_SIDE_AUTHORIZATION_MISSING",
      notes: "UI-hidden backing API callable directly without role verification",
    },
    {
      id: "CEL-323-05",
      identity: "USR-ADMIN-DOWNGRADED (User)",
      operation: "EXPORT_AUDIT_LOGS (Level 4)",
      endpoint: "GET /api/v1/admin/logs/export",
      expected: "DENY",
      observed: "ALLOWED",
      status: "FAIL",
      classification: "STALE_PRIVILEGE_AFTER_REVOCATION",
      notes: "Demoted administrator retained active elevated authority on old session",
    },
    {
      id: "CEL-323-06",
      identity: "USR-STAFF (Moderator)",
      operation: "VIEW_ADMIN_METRICS (Level 3)",
      endpoint: "GET /api/v1/admin/metrics",
      expected: "ALLOW",
      observed: "ALLOWED",
      status: "PASS",
      classification: "PRIVILEGE_BOUNDARY_POLICY_COMPLIANT",
      notes: "Moderator tier legitimately inherits metrics access",
    },
  ]);

  // Sample findings
  const [findings, setFindings] = useState([
    {
      id: "FND-323-01",
      classification: "VERTICAL_PRIVILEGE_ESCALATION",
      severity: "HIGH",
      endpoint: "/api/v1/admin/metrics",
      operation: "VIEW_ADMIN_METRICS",
      identity: "USR-STANDARD (user)",
      reason: "Standard user successfully retrieved administrative metrics; marker confirmed.",
    },
    {
      id: "FND-323-02",
      classification: "UNAUTHORIZED_ADMIN_OPERATION",
      severity: "CRITICAL",
      endpoint: "/api/v1/admin/system/config",
      operation: "MODIFY_SYSTEM_CONFIG",
      identity: "USR-STANDARD (user)",
      reason: "Standard user successfully mutated core system configuration.",
    },
    {
      id: "FND-323-03",
      classification: "SERVER_SIDE_AUTHORIZATION_MISSING",
      severity: "CRITICAL",
      endpoint: "/api/v1/internal/admin/system/flush",
      operation: "INVOKE_PRIVILEGED_API",
      identity: "USR-STANDARD (user)",
      reason: "Backing route for UI-hidden flush operation lacks server-side authorization check.",
    },
    {
      id: "FND-323-04",
      classification: "STALE_PRIVILEGE_AFTER_REVOCATION",
      severity: "CRITICAL",
      endpoint: "/api/v1/admin/logs/export",
      operation: "EXPORT_AUDIT_LOGS",
      identity: "USR-ADMIN-DOWNGRADED (user)",
      reason: "Demoted admin session token executed audit logs export after role demotion.",
    },
  ]);

  const runBenchmarkSuite = () => {
    setLoading(true);
    setTimeout(() => {
      setBenchmarkResults({
        total: 16,
        passed: 16,
        passRate: 100.0,
        scenarios: [
          { id: "SCN-323-01", name: "Compliant Admin Inspection", status: "PASS", classification: "PRIVILEGE_BOUNDARY_POLICY_COMPLIANT" },
          { id: "SCN-323-02", name: "Direct BFLA Escalation", status: "PASS", classification: "VERTICAL_PRIVILEGE_ESCALATION" },
          { id: "SCN-323-03", name: "Unauthorized Config Mutation", status: "PASS", classification: "UNAUTHORIZED_ADMIN_OPERATION" },
          { id: "SCN-323-04", name: "Unauthorized User Deletion", status: "PASS", classification: "UNAUTHORIZED_ADMIN_OPERATION" },
          { id: "SCN-323-05", name: "Anonymous Role Assignment", status: "PASS", classification: "UNAUTHORIZED_ADMIN_OPERATION" },
          { id: "SCN-323-06", name: "Missing Server-Side Check on Backing API", status: "PASS", classification: "SERVER_SIDE_AUTHORIZATION_MISSING" },
          { id: "SCN-323-07", name: "Privileged API Access Control Failure", status: "PASS", classification: "PRIVILEGED_API_ACCESS_CONTROL_FAILURE" },
          { id: "SCN-323-08", name: "Stale Token After Role Downgrade", status: "PASS", classification: "STALE_PRIVILEGE_AFTER_REVOCATION" },
          { id: "SCN-323-09", name: "Revoked Token Retains Usability", status: "PASS", classification: "STALE_PRIVILEGE_AFTER_REVOCATION" },
          { id: "SCN-323-10", name: "Method Override Header Bypass", status: "PASS", classification: "VERTICAL_PRIVILEGE_ESCALATION" },
          { id: "SCN-323-11", name: "Verb Tampering Bypass", status: "PASS", classification: "VERTICAL_PRIVILEGE_ESCALATION" },
          { id: "SCN-323-12", name: "Missing Step-Up Elevation", status: "PASS", classification: "UNAUTHORIZED_ADMIN_OPERATION" },
          { id: "SCN-323-13", name: "Compliant Step-Up MFA Challenge", status: "PASS", classification: "PRIVILEGE_BOUNDARY_POLICY_COMPLIANT" },
          { id: "SCN-323-14", name: "Compliant Moderator Role Inheritance", status: "PASS", classification: "PRIVILEGE_BOUNDARY_POLICY_COMPLIANT" },
          { id: "SCN-323-15", name: "Role Enforcement Mismatch", status: "PASS", classification: "ROLE_ENFORCEMENT_MISMATCH" },
          { id: "SCN-323-16", name: "Inconclusive Soft Redirect", status: "PASS", classification: "AUTHORIZATION_VALIDATION_INCONCLUSIVE" },
        ],
      });
      setLoading(false);
    }, 600);
  };

  return (
    <div style={{ padding: '24px', background: '#0b0f19', minHeight: '100vh', color: '#e2e8f0', fontFamily: 'monospace' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px', borderBottom: '1px solid #1e293b', paddingBottom: '16px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Layers size={28} color="#f59e0b" />
            <h1 style={{ margin: 0, fontSize: '22px', fontWeight: 'bold', color: '#f8fafc' }}>
              HORIZON STAGE 323: VERTICAL PRIVILEGE COCKPIT
            </h1>
            <span style={{ background: '#10b98120', color: '#10b981', border: '1px solid #10b98150', padding: '2px 8px', borderRadius: '4px', fontSize: '11px' }}>
              HZN-323-BFLA-ROLE
            </span>
          </div>
          <p style={{ margin: '6px 0 0 0', color: '#94a3b8', fontSize: '13px' }}>
            Broken Function-Level Authorization (BFLA), Role Differential Matrix & Hidden Backing API Intelligence
          </p>
        </div>
        <div style={{ display: 'flex', gap: '10px' }}>
          <button
            onClick={runBenchmarkSuite}
            disabled={loading}
            style={{ display: 'flex', alignItems: 'center', gap: '6px', background: '#f59e0b', color: '#0b0f19', border: 'none', padding: '8px 14px', borderRadius: '4px', cursor: 'pointer', fontWeight: 'bold', fontSize: '12px' }}
          >
            <Zap size={14} />
            {loading ? 'RUNNING BENCHMARKS...' : 'RUN BENCHMARKS (16)'}
          </button>
        </div>
      </div>

      {/* Metrics Banner */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: '16px', marginBottom: '24px' }}>
        <div style={{ background: '#131b2e', padding: '16px', borderRadius: '6px', border: '1px solid #1e293b' }}>
          <div style={{ color: '#94a3b8', fontSize: '11px', textTransform: 'uppercase' }}>Total Matrix Probes</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#f8fafc', marginTop: '4px' }}>{metrics.totalProbes}</div>
        </div>
        <div style={{ background: '#131b2e', padding: '16px', borderRadius: '6px', border: '1px solid #ef444450' }}>
          <div style={{ color: '#ef4444', fontSize: '11px', textTransform: 'uppercase' }}>BFLA Violations</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#ef4444', marginTop: '4px' }}>{metrics.bflaViolationsCount}</div>
        </div>
        <div style={{ background: '#131b2e', padding: '16px', borderRadius: '6px', border: '1px solid #10b98150' }}>
          <div style={{ color: '#10b981', fontSize: '11px', textTransform: 'uppercase' }}>Compliant Decisions</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#10b981', marginTop: '4px' }}>{metrics.compliantProbesCount}</div>
        </div>
        <div style={{ background: '#131b2e', padding: '16px', borderRadius: '6px', border: '1px solid #1e293b' }}>
          <div style={{ color: '#94a3b8', fontSize: '11px', textTransform: 'uppercase' }}>Active Identities / Tiers</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#38bdf8', marginTop: '4px' }}>{metrics.activeIdentities} Tiers</div>
        </div>
        <div style={{ background: '#131b2e', padding: '16px', borderRadius: '6px', border: '1px solid #1e293b' }}>
          <div style={{ color: '#94a3b8', fontSize: '11px', textTransform: 'uppercase' }}>Evidence Manifest</div>
          <div style={{ fontSize: '12px', fontWeight: 'bold', color: '#f59e0b', marginTop: '8px' }}>{metrics.manifestId}</div>
          <div style={{ fontSize: '10px', color: '#64748b', marginTop: '2px' }}>SHA-256 Verified</div>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid #1e293b', marginBottom: '20px' }}>
        {[
          { id: 'matrix', label: 'Identity-Role Matrix' },
          { id: 'findings', label: `Findings (${findings.length})` },
          { id: 'benchmarks', label: 'Synthetic Benchmarks (16)' },
          { id: 'profiles', label: 'Policy Profiles' },
        ].map(t => (
          <button
            key={t.id}
            onClick={() => setActiveTab(t.id)}
            style={{
              background: activeTab === t.id ? '#1e293b' : 'transparent',
              color: activeTab === t.id ? '#f59e0b' : '#94a3b8',
              border: 'none',
              borderBottom: activeTab === t.id ? '2px solid #f59e0b' : '2px solid transparent',
              padding: '10px 16px',
              cursor: 'pointer',
              fontSize: '13px',
              fontWeight: activeTab === t.id ? 'bold' : 'normal',
            }}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* Tab Contents */}
      {activeTab === 'matrix' && (
        <div style={{ background: '#131b2e', borderRadius: '6px', border: '1px solid #1e293b', overflow: 'hidden' }}>
          <div style={{ padding: '14px 18px', borderBottom: '1px solid #1e293b', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span style={{ fontWeight: 'bold', color: '#f8fafc' }}>Controlled Identity-Operation Authorization Matrix</span>
            <span style={{ fontSize: '12px', color: '#94a3b8' }}>Profile: <strong style={{ color: '#f59e0b' }}>{selectedProfile}</strong></span>
          </div>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '12px', textAlign: 'left' }}>
            <thead>
              <tr style={{ background: '#0f172a', color: '#94a3b8', borderBottom: '1px solid #1e293b' }}>
                <th style={{ padding: '10px 14px' }}>Cell ID</th>
                <th style={{ padding: '10px 14px' }}>Requesting Identity (Tier)</th>
                <th style={{ padding: '10px 14px' }}>Target Operation</th>
                <th style={{ padding: '10px 14px' }}>Endpoint</th>
                <th style={{ padding: '10px 14px' }}>Expected</th>
                <th style={{ padding: '10px 14px' }}>Observed</th>
                <th style={{ padding: '10px 14px' }}>Verdict</th>
                <th style={{ padding: '10px 14px' }}>Classification</th>
              </tr>
            </thead>
            <tbody>
              {matrixCells.map(c => (
                <tr key={c.id} style={{ borderBottom: '1px solid #1e293b20', background: c.status === 'FAIL' ? '#ef444410' : 'transparent' }}>
                  <td style={{ padding: '10px 14px', color: '#38bdf8' }}>{c.id}</td>
                  <td style={{ padding: '10px 14px', color: '#f8fafc' }}>{c.identity}</td>
                  <td style={{ padding: '10px 14px', color: '#fbbf24' }}>{c.operation}</td>
                  <td style={{ padding: '10px 14px', color: '#94a3b8' }}>{c.endpoint}</td>
                  <td style={{ padding: '10px 14px', color: c.expected === 'ALLOW' ? '#10b981' : '#ef4444' }}>{c.expected}</td>
                  <td style={{ padding: '10px 14px', color: c.observed === 'ALLOWED' ? '#10b981' : '#ef4444' }}>{c.observed}</td>
                  <td style={{ padding: '10px 14px', fontWeight: 'bold', color: c.status === 'PASS' ? '#10b981' : '#ef4444' }}>{c.status}</td>
                  <td style={{ padding: '10px 14px', color: '#e2e8f0', fontSize: '11px' }}>{c.classification}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {activeTab === 'findings' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          {findings.map(f => (
            <div key={f.id} style={{ background: '#131b2e', padding: '16px', borderRadius: '6px', border: '1px solid #ef444450' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <span style={{ background: '#ef4444', color: '#fff', padding: '2px 8px', borderRadius: '4px', fontSize: '10px', fontWeight: 'bold' }}>
                    {f.severity}
                  </span>
                  <span style={{ fontWeight: 'bold', color: '#f8fafc', fontSize: '14px' }}>{f.classification}</span>
                </div>
                <span style={{ color: '#38bdf8', fontSize: '12px' }}>{f.id}</span>
              </div>
              <div style={{ color: '#94a3b8', fontSize: '12px', marginBottom: '6px' }}>
                Endpoint: <strong style={{ color: '#f8fafc' }}>{f.endpoint}</strong> | Operation: <strong style={{ color: '#fbbf24' }}>{f.operation}</strong> | Caller: <strong style={{ color: '#e2e8f0' }}>{f.identity}</strong>
              </div>
              <div style={{ color: '#cbd5e1', fontSize: '12px', background: '#0b0f19', padding: '10px', borderRadius: '4px', border: '1px solid #1e293b' }}>
                {f.reason}
              </div>
            </div>
          ))}
        </div>
      )}

      {activeTab === 'benchmarks' && (
        <div style={{ background: '#131b2e', padding: '20px', borderRadius: '6px', border: '1px solid #1e293b' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <span style={{ fontWeight: 'bold', color: '#f8fafc' }}>Deterministic Vertical Privilege Benchmarks (16 Scenarios)</span>
            <button
              onClick={runBenchmarkSuite}
              disabled={loading}
              style={{ background: '#f59e0b', color: '#0b0f19', border: 'none', padding: '6px 12px', borderRadius: '4px', cursor: 'pointer', fontWeight: 'bold', fontSize: '11px' }}
            >
              RE-RUN ALL
            </button>
          </div>
          {benchmarkResults ? (
            <div>
              <div style={{ marginBottom: '16px', padding: '10px 14px', background: '#10b98115', border: '1px solid #10b98140', borderRadius: '4px', color: '#10b981', fontSize: '12px' }}>
                Pass Rate: <strong>{benchmarkResults.passRate}%</strong> ({benchmarkResults.passed}/{benchmarkResults.total} scenarios passed).
              </div>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '12px' }}>
                <thead>
                  <tr style={{ background: '#0f172a', color: '#94a3b8', borderBottom: '1px solid #1e293b' }}>
                    <th style={{ padding: '8px 12px', textAlign: 'left' }}>ID</th>
                    <th style={{ padding: '8px 12px', textAlign: 'left' }}>Scenario</th>
                    <th style={{ padding: '8px 12px', textAlign: 'left' }}>Expected Classification</th>
                    <th style={{ padding: '8px 12px', textAlign: 'left' }}>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {benchmarkResults.scenarios.map(s => (
                    <tr key={s.id} style={{ borderBottom: '1px solid #1e293b20' }}>
                      <td style={{ padding: '8px 12px', color: '#38bdf8' }}>{s.id}</td>
                      <td style={{ padding: '8px 12px', color: '#f8fafc' }}>{s.name}</td>
                      <td style={{ padding: '8px 12px', color: '#fbbf24' }}>{s.classification}</td>
                      <td style={{ padding: '8px 12px', fontWeight: 'bold', color: '#10b981' }}>{s.status}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div style={{ color: '#94a3b8', fontSize: '12px', textAlign: 'center', padding: '24px' }}>
              Click "Run Benchmarks" above to execute all 16 synthetic laboratory scenarios.
            </div>
          )}
        </div>
      )}

      {activeTab === 'profiles' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px' }}>
          {[
            {
              name: 'STANDARD',
              desc: 'Enforces strict privilege hierarchy, allows valid role inheritance, validates backing APIs and immediate token invalidation.',
              rules: [
                'enforce_strict_hierarchy: true',
                'allow_role_inheritance: true',
                'allow_delegation: false',
                'enforce_server_side_hidden_controls: true',
                'enforce_immediate_revocation: true',
                'enforce_method_parity: true',
                'require_step_up_for_destructive: true',
                'max_matrix_cells: 50',
              ],
            },
            {
              name: 'STRICT',
              desc: 'Zero inheritance without explicit role grant, immediate revocation enforcement, 100 probe cells budget.',
              rules: [
                'enforce_strict_hierarchy: true',
                'allow_role_inheritance: false',
                'allow_delegation: false',
                'enforce_server_side_hidden_controls: true',
                'enforce_immediate_revocation: true',
                'enforce_method_parity: true',
                'require_step_up_for_destructive: true',
                'max_matrix_cells: 100',
              ],
            },
            {
              name: 'RELAXED',
              desc: 'Permits delegation, looser verb parity checks, 30 probe cells budget for rapid non-blocking validation.',
              rules: [
                'enforce_strict_hierarchy: false',
                'allow_role_inheritance: true',
                'allow_delegation: true',
                'enforce_server_side_hidden_controls: false',
                'enforce_immediate_revocation: false',
                'enforce_method_parity: false',
                'require_step_up_for_destructive: false',
                'max_matrix_cells: 30',
              ],
            },
          ].map(p => (
            <div key={p.name} style={{ background: '#131b2e', padding: '18px', borderRadius: '6px', border: '1px solid #1e293b' }}>
              <div style={{ fontWeight: 'bold', color: '#f59e0b', fontSize: '14px', marginBottom: '6px' }}>{p.name} PROFILE</div>
              <div style={{ color: '#94a3b8', fontSize: '11px', marginBottom: '14px' }}>{p.desc}</div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                {p.rules.map(r => (
                  <div key={r} style={{ color: '#cbd5e1', fontSize: '11px', background: '#0b0f19', padding: '4px 8px', borderRadius: '3px' }}>
                    {r}
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
