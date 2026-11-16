import React, { useState, useEffect } from 'react';
import {
  History,
  GitCompare,
  Shield,
  Layers,
  Key,
  Users,
  Grid,
  Search,
  Filter,
  RefreshCw,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  FileText,
  Activity,
  ChevronRight,
  Eye,
  Sliders,
  Copy,
  Check,
  Clock,
  Sparkles,
  HelpCircle,
  ArrowUpRight,
  ArrowDownRight,
  RotateCcw,
  Zap
} from 'lucide-react';

export default function AuthAccessRegressionCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('REGRESSIONS');
  const [searchQuery, setSearchQuery] = useState('');
  const [typeFilter, setTypeFilter] = useState('ALL');
  const [stateFilter, setStateFilter] = useState('ALL');
  const [selectedRegressionId, setSelectedRegressionId] = useState(null);
  const [loading, setLoading] = useState(false);
  const [copied, setCopied] = useState(false);

  // Data states
  const [regressions, setRegressions] = useState([]);
  const [summary, setSummary] = useState(null);
  const [baselines, setBaselines] = useState([]);
  const [matrixDiff, setMatrixDiff] = useState(null);
  const [explanation, setExplanation] = useState(null);
  const [report, setReport] = useState(null);

  const targetId = activeProject?.target || 'saas-app.enterprise.io';

  useEffect(() => {
    fetchRegressionData();
  }, [targetId]);

  const fetchRegressionData = async () => {
    setLoading(true);
    try {
      const [regRes, sumRes, baseRes, matRes, repRes] = await Promise.all([
        fetch(`/api/v1/regression/${targetId}`).catch(() => null),
        fetch(`/api/v1/regression/${targetId}/summary`).catch(() => null),
        fetch(`/api/v1/regression/${targetId}/baselines`).catch(() => null),
        fetch(`/api/v1/regression/${targetId}/matrix`).catch(() => null),
        fetch(`/api/v1/regression/${targetId}/report`).catch(() => null),
      ]);

      if (regRes && regRes.ok) {
        const d = await regRes.json();
        setRegressions(d.regressions || []);
      } else {
        setMockRegressions();
      }

      if (sumRes && sumRes.ok) {
        const d = await sumRes.json();
        setSummary(d);
      } else {
        setMockSummary();
      }

      if (baseRes && baseRes.ok) {
        const d = await baseRes.json();
        setBaselines(d.baselines || []);
      }

      if (matRes && matRes.ok) {
        const d = await matRes.json();
        setMatrixDiff(d);
      }

      if (repRes && repRes.ok) {
        const d = await repRes.json();
        setReport(d);
      }
    } catch (e) {
      setMockRegressions();
      setMockSummary();
    } finally {
      setLoading(false);
    }
  };

  const setMockSummary = () => {
    setSummary({
      target_id: targetId,
      baseline_id: 'base_994821a',
      baseline_type: 'KNOWN_GOOD',
      baseline_quality: 'HIGH',
      current_snapshot_id: 'snap_20260924_1100',
      total_regressions: 6,
      authentication_changes: 2,
      session_changes: 1,
      access_changes: 2,
      role_changes: 1,
      identity_changes: 1,
      surface_changes: 1,
      resolved_regressions: 2,
      reappeared_regressions: 1,
      variable_regressions: 1,
      conflicting_regressions: 0,
    });
  };

  const setMockRegressions = () => {
    const mock = [
      {
        regression_id: 'reg_482910a',
        difference_type: 'ACCESS_STATE_CHANGED',
        entity_id: 'GET:/api/v1/reports/export',
        entity_type: 'OPERATION',
        context_id: 'ctx_user_alice',
        role_ids: ['User'],
        identity_id: 'usr_alice',
        baseline_state: 'DENIED_OBSERVED (403)',
        current_state: 'ALLOWED_OBSERVED (200)',
        regression_state: 'STABLE',
        confidence: 'EXPLICIT',
        repeatability_state: 'STABLE',
        repeat_count: 4,
        observation_count: 4,
        first_detected: '2026-09-24T08:00:00Z',
        last_detected: '2026-09-24T11:00:00Z',
        status: 'DETECTED',
        evidence_reference: 'ev_pair_200_403',
      },
      {
        regression_id: 'reg_110948b',
        difference_type: 'AUTHENTICATION_REQUIRED_CHANGED',
        entity_id: 'GET:/api/v1/metrics/health',
        entity_type: 'OPERATION',
        context_id: 'ctx_anonymous',
        role_ids: ['Anonymous'],
        identity_id: null,
        baseline_state: 'HTTP 401 (Auth Demand)',
        current_state: 'HTTP 200 (Public Allow)',
        regression_state: 'REPEATED',
        confidence: 'REPEATEDLY_OBSERVED',
        repeatability_state: 'REPEATED',
        repeat_count: 2,
        observation_count: 2,
        first_detected: '2026-09-24T09:30:00Z',
        last_detected: '2026-09-24T11:00:00Z',
        status: 'INVESTIGATING',
        evidence_reference: 'ev_health_open',
      },
      {
        regression_id: 'reg_882910c',
        difference_type: 'SESSION_STATE_CHANGED',
        entity_id: 'GET:/api/v1/user/profile',
        entity_type: 'SESSION',
        context_id: 'ctx_expired_session',
        role_ids: ['User'],
        identity_id: 'usr_bob',
        baseline_state: 'HTTP 401 (Expired session rejected)',
        current_state: 'HTTP 200 (Expired session accepted)',
        regression_state: 'OBSERVED',
        confidence: 'DIRECTLY_OBSERVED',
        repeatability_state: 'SINGLE_OBSERVATION',
        repeat_count: 1,
        observation_count: 1,
        first_detected: '2026-09-24T10:15:00Z',
        last_detected: '2026-09-24T10:15:00Z',
        status: 'DETECTED',
        evidence_reference: 'ev_sess_exp_bypass',
      },
      {
        regression_id: 'reg_339102d',
        difference_type: 'RESOURCE_VISIBILITY_CHANGED',
        entity_id: 'GET:/api/v1/admin/settings',
        entity_type: 'OPERATION',
        context_id: 'ctx_user_alice',
        role_ids: ['User'],
        identity_id: 'usr_alice',
        baseline_state: 'RESOURCE_NOT_FOUND (404)',
        current_state: 'DENIED_OBSERVED (403)',
        regression_state: 'STABLE',
        confidence: 'EXPLICIT',
        repeatability_state: 'STABLE',
        repeat_count: 3,
        observation_count: 3,
        first_detected: '2026-09-24T08:00:00Z',
        last_detected: '2026-09-24T11:00:00Z',
        status: 'DETECTED',
        evidence_reference: 'ev_vis_404_403',
      },
      {
        regression_id: 'reg_774910e',
        difference_type: 'NEW_CONTEXT_ONLY_RESOURCE',
        entity_id: 'GET:/api/v1/debug/dump',
        entity_type: 'SURFACE',
        context_id: 'ctx_admin',
        role_ids: ['Admin'],
        identity_id: 'usr_admin',
        baseline_state: 'NOT_OBSERVED',
        current_state: 'OBSERVED (HTTP 200)',
        regression_state: 'NEW',
        confidence: 'DIRECTLY_OBSERVED',
        repeatability_state: 'SINGLE_OBSERVATION',
        repeat_count: 1,
        observation_count: 1,
        first_detected: '2026-09-24T11:00:00Z',
        last_detected: '2026-09-24T11:00:00Z',
        status: 'DETECTED',
        evidence_reference: 'ev_new_surface',
      },
      {
        regression_id: 'reg_992102f',
        difference_type: 'ROLE_ACCESS_CHANGED',
        entity_id: 'POST:/api/v1/billing/refund',
        entity_type: 'OPERATION',
        context_id: 'ctx_manager',
        role_ids: ['Manager'],
        identity_id: 'usr_carol',
        baseline_state: 'ALLOWED_OBSERVED (200)',
        current_state: 'DENIED_OBSERVED (403)',
        regression_state: 'VARIABLE',
        confidence: 'UNCERTAIN',
        repeatability_state: 'VARIABLE',
        repeat_count: 2,
        observation_count: 4,
        first_detected: '2026-09-24T09:00:00Z',
        last_detected: '2026-09-24T11:00:00Z',
        status: 'DETECTED',
        evidence_reference: 'ev_role_refund_restrict',
      },
    ];
    setRegressions(mock);
  };

  const fetchExplanation = async (regId) => {
    setSelectedRegressionId(regId);
    try {
      const res = await fetch(`/api/v1/regression/${targetId}/explain/${regId}`);
      if (res.ok) {
        const data = await res.json();
        setExplanation(data);
        return;
      }
    } catch (e) {}

    // Fallback explanation
    const reg = regressions.find((r) => r.regression_id === regId);
    if (reg) {
      setExplanation({
        regression_id: reg.regression_id,
        explanation_text: `Regression ${reg.regression_id}: ${reg.difference_type}\n\n` +
          `• Entity: ${reg.entity_id} (${reg.entity_type})\n` +
          `• Context: ${reg.context_id} (Role: ${reg.role_ids?.join(', ') || 'N/A'})\n` +
          `• Baseline State: ${reg.baseline_state}\n` +
          `• Current State: ${reg.current_state}\n` +
          `• Repeatability: ${reg.repeatability_state} (${reg.repeat_count}/${reg.observation_count} samples)\n` +
          `• Confidence: ${reg.confidence}\n\n` +
          `Forensic Note:\nObservable behavior diverged compared to trusted historical baseline. Security implications should be verified independently without automatic vulnerability declarations.`,
      });
    }
  };

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const filteredRegressions = regressions.filter((r) => {
    const matchesSearch =
      r.entity_id.toLowerCase().includes(searchQuery.toLowerCase()) ||
      r.context_id.toLowerCase().includes(searchQuery.toLowerCase()) ||
      r.difference_type.toLowerCase().includes(searchQuery.toLowerCase());

    const matchesType = typeFilter === 'ALL' || r.difference_type.includes(typeFilter);
    const matchesState = stateFilter === 'ALL' || r.regression_state === stateFilter;

    return matchesSearch && matchesType && matchesState;
  });

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', backgroundColor: '#0f172a', color: '#f8fafc' }}>
      {/* Top Header Bar */}
      <div style={{ padding: '16px 24px', borderBottom: '1px solid #1e293b', backgroundColor: '#090d16', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <div style={{ padding: '8px', borderRadius: '8px', backgroundColor: '#3b82f620', color: '#60a5fa' }}>
            <History size={24} />
          </div>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <h1 style={{ margin: 0, fontSize: '18px', fontWeight: 600 }}>Authentication & Access Regression Intelligence</h1>
              <span style={{ fontSize: '11px', padding: '2px 8px', borderRadius: '4px', backgroundColor: '#22c55e20', color: '#4ade80', border: '1px solid #22c55e40', fontWeight: 600 }}>
                PHASE 139 CERTIFIED
              </span>
            </div>
            <p style={{ margin: '4px 0 0', fontSize: '12px', color: '#94a3b8' }}>
              Temporal behavioral drift, repeatability verification, and historical baseline delta for <strong style={{ color: '#38bdf8' }}>{targetId}</strong>
            </p>
          </div>
        </div>

        <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
          <button
            onClick={fetchRegressionData}
            disabled={loading}
            style={{ display: 'flex', alignItems: 'center', gap: '6px', padding: '8px 14px', borderRadius: '6px', backgroundColor: '#1e293b', color: '#f8fafc', border: '1px solid #334155', cursor: 'pointer', fontSize: '13px' }}
          >
            <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
            Refresh
          </button>
        </div>
      </div>

      {/* Epistemic Guardrail Notice */}
      <div style={{ padding: '8px 24px', backgroundColor: '#1e293b50', borderBottom: '1px solid #1e293b', fontSize: '12px', display: 'flex', alignItems: 'center', gap: '8px', color: '#cbd5e1' }}>
        <Shield size={14} style={{ color: '#38bdf8' }} />
        <span><strong>Epistemic Separation:</strong> A regression is an observed behavioral change across time, NOT automatically a vulnerability or exploit.</span>
      </div>

      {/* KPI Metrics Ribbon */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(7, 1fr)', gap: '12px', padding: '16px 24px', backgroundColor: '#090d16', borderBottom: '1px solid #1e293b' }}>
        <div style={{ padding: '12px', borderRadius: '6px', backgroundColor: '#0f172a', border: '1px solid #1e293b' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Baseline</div>
          <div style={{ fontSize: '16px', fontWeight: 700, color: '#f8fafc', marginTop: '4px' }}>{summary?.baseline_id || 'base_default'}</div>
          <div style={{ fontSize: '11px', color: '#4ade80', marginTop: '2px' }}>{summary?.baseline_quality || 'HIGH'} Quality</div>
        </div>

        <div style={{ padding: '12px', borderRadius: '6px', backgroundColor: '#0f172a', border: '1px solid #1e293b' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Total Regressions</div>
          <div style={{ fontSize: '20px', fontWeight: 700, color: '#f59e0b', marginTop: '4px' }}>{summary?.total_regressions ?? regressions.length}</div>
          <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '2px' }}>Behavioral shifts</div>
        </div>

        <div style={{ padding: '12px', borderRadius: '6px', backgroundColor: '#0f172a', border: '1px solid #1e293b' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Auth Changes</div>
          <div style={{ fontSize: '20px', fontWeight: 700, color: '#38bdf8', marginTop: '4px' }}>{summary?.authentication_changes ?? 0}</div>
          <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '2px' }}>Demand / Redirect</div>
        </div>

        <div style={{ padding: '12px', borderRadius: '6px', backgroundColor: '#0f172a', border: '1px solid #1e293b' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Session Changes</div>
          <div style={{ fontSize: '20px', fontWeight: 700, color: '#a855f7', marginTop: '4px' }}>{summary?.session_changes ?? 0}</div>
          <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '2px' }}>Expiry / Invalidation</div>
        </div>

        <div style={{ padding: '12px', borderRadius: '6px', backgroundColor: '#0f172a', border: '1px solid #1e293b' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Access Changes</div>
          <div style={{ fontSize: '20px', fontWeight: 700, color: '#ec4899', marginTop: '4px' }}>{summary?.access_changes ?? 0}</div>
          <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '2px' }}>Status / Visibility</div>
        </div>

        <div style={{ padding: '12px', borderRadius: '6px', backgroundColor: '#0f172a', border: '1px solid #1e293b' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Roles & Identities</div>
          <div style={{ fontSize: '20px', fontWeight: 700, color: '#6366f1', marginTop: '4px' }}>{(summary?.role_changes || 0) + (summary?.identity_changes || 0)}</div>
          <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '2px' }}>Boundary shifts</div>
        </div>

        <div style={{ padding: '12px', borderRadius: '6px', backgroundColor: '#0f172a', border: '1px solid #1e293b' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Resolved / Active</div>
          <div style={{ fontSize: '20px', fontWeight: 700, color: '#10b981', marginTop: '4px' }}>{summary?.resolved_regressions ?? 0}</div>
          <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '2px' }}>Reverted to baseline</div>
        </div>
      </div>

      {/* Tabs Bar */}
      <div style={{ display: 'flex', borderBottom: '1px solid #1e293b', backgroundColor: '#090d16', padding: '0 24px' }}>
        {[
          { id: 'REGRESSIONS', label: 'Regressions Ledger', icon: Layers },
          { id: 'MATRIX_DIFF', label: 'Access Matrix Delta', icon: Grid },
          { id: 'BASELINES', label: 'Historical Baselines', icon: History },
          { id: 'REPORT', label: 'Audit Report', icon: FileText },
        ].map((tab) => {
          const Icon = tab.icon;
          const active = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '12px 18px',
                border: 'none',
                borderBottom: active ? '2px solid #38bdf8' : '2px solid transparent',
                backgroundColor: 'transparent',
                color: active ? '#38bdf8' : '#94a3b8',
                fontWeight: active ? 600 : 400,
                fontSize: '13px',
                cursor: 'pointer',
              }}
            >
              <Icon size={16} />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Main Content Area */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '20px 24px', display: 'flex', gap: '20px' }}>
        {/* Left Column: Primary Tab View */}
        <div style={{ flex: selectedRegressionId ? 0.65 : 1, transition: 'all 0.2s ease' }}>
          {activeTab === 'REGRESSIONS' && (
            <div>
              {/* Search and Filters */}
              <div style={{ display: 'flex', gap: '12px', marginBottom: '16px' }}>
                <div style={{ flex: 1, position: 'relative' }}>
                  <Search size={16} style={{ position: 'absolute', left: '12px', top: '10px', color: '#64748b' }} />
                  <input
                    type="text"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    placeholder="Search by operation, context, or regression type..."
                    style={{
                      width: '100%',
                      padding: '8px 12px 8px 36px',
                      backgroundColor: '#1e293b',
                      border: '1px solid #334155',
                      borderRadius: '6px',
                      color: '#f8fafc',
                      fontSize: '13px',
                    }}
                  />
                </div>

                <select
                  value={typeFilter}
                  onChange={(e) => setTypeFilter(e.target.value)}
                  style={{
                    padding: '8px 12px',
                    backgroundColor: '#1e293b',
                    border: '1px solid #334155',
                    borderRadius: '6px',
                    color: '#f8fafc',
                    fontSize: '13px',
                  }}
                >
                  <option value="ALL">All Categories</option>
                  <option value="AUTHENTICATION">Authentication</option>
                  <option value="SESSION">Session</option>
                  <option value="ACCESS">Access Control</option>
                  <option value="ROLE">Role</option>
                  <option value="SURFACE">Surface</option>
                </select>

                <select
                  value={stateFilter}
                  onChange={(e) => setStateFilter(e.target.value)}
                  style={{
                    padding: '8px 12px',
                    backgroundColor: '#1e293b',
                    border: '1px solid #334155',
                    borderRadius: '6px',
                    color: '#f8fafc',
                    fontSize: '13px',
                  }}
                >
                  <option value="ALL">All States</option>
                  <option value="NEW">NEW</option>
                  <option value="OBSERVED">OBSERVED</option>
                  <option value="REPEATED">REPEATED</option>
                  <option value="STABLE">STABLE</option>
                  <option value="VARIABLE">VARIABLE</option>
                  <option value="RESOLVED">RESOLVED</option>
                  <option value="REAPPEARED">REAPPEARED</option>
                </select>
              </div>

              {/* Regressions Table */}
              <div style={{ backgroundColor: '#090d16', border: '1px solid #1e293b', borderRadius: '8px', overflow: 'hidden' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
                  <thead>
                    <tr style={{ borderBottom: '1px solid #1e293b', backgroundColor: '#0f172a', color: '#94a3b8' }}>
                      <th style={{ padding: '12px 16px' }}>Regression ID</th>
                      <th style={{ padding: '12px 16px' }}>Difference Type</th>
                      <th style={{ padding: '12px 16px' }}>Entity / Operation</th>
                      <th style={{ padding: '12px 16px' }}>Context</th>
                      <th style={{ padding: '12px 16px' }}>Baseline</th>
                      <th style={{ padding: '12px 16px' }}>Current</th>
                      <th style={{ padding: '12px 16px' }}>State</th>
                      <th style={{ padding: '12px 16px' }}>Confidence</th>
                      <th style={{ padding: '12px 16px', textAlign: 'center' }}>Inspect</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredRegressions.map((reg) => {
                      const isSelected = selectedRegressionId === reg.regression_id;
                      return (
                        <tr
                          key={reg.regression_id}
                          style={{
                            borderBottom: '1px solid #1e293b',
                            backgroundColor: isSelected ? '#1e293b60' : 'transparent',
                            cursor: 'pointer',
                          }}
                          onClick={() => fetchExplanation(reg.regression_id)}
                        >
                          <td style={{ padding: '12px 16px', fontFamily: 'monospace', color: '#38bdf8', fontWeight: 600 }}>
                            {reg.regression_id.substring(0, 10)}
                          </td>
                          <td style={{ padding: '12px 16px', fontWeight: 600, color: '#f8fafc' }}>
                            {reg.difference_type}
                          </td>
                          <td style={{ padding: '12px 16px', fontFamily: 'monospace', color: '#cbd5e1' }}>
                            {reg.entity_id}
                          </td>
                          <td style={{ padding: '12px 16px', color: '#93c5fd' }}>
                            {reg.context_id}
                          </td>
                          <td style={{ padding: '12px 16px', color: '#f59e0b', fontSize: '12px' }}>
                            {reg.baseline_state}
                          </td>
                          <td style={{ padding: '12px 16px', color: '#4ade80', fontWeight: 600, fontSize: '12px' }}>
                            {reg.current_state}
                          </td>
                          <td style={{ padding: '12px 16px' }}>
                            <span
                              style={{
                                fontSize: '11px',
                                padding: '2px 8px',
                                borderRadius: '4px',
                                fontWeight: 600,
                                backgroundColor:
                                  reg.regression_state === 'STABLE'
                                    ? '#22c55e20'
                                    : reg.regression_state === 'REAPPEARED'
                                    ? '#ef444420'
                                    : reg.regression_state === 'VARIABLE'
                                    ? '#eab30820'
                                    : '#3b82f620',
                                color:
                                  reg.regression_state === 'STABLE'
                                    ? '#4ade80'
                                    : reg.regression_state === 'REAPPEARED'
                                    ? '#f87171'
                                    : reg.regression_state === 'VARIABLE'
                                    ? '#facc15'
                                    : '#60a5fa',
                              }}
                            >
                              {reg.regression_state}
                            </span>
                          </td>
                          <td style={{ padding: '12px 16px', color: '#94a3b8', fontSize: '12px' }}>
                            {reg.confidence}
                          </td>
                          <td style={{ padding: '12px 16px', textAlign: 'center' }}>
                            <ChevronRight size={16} style={{ color: '#64748b' }} />
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {activeTab === 'MATRIX_DIFF' && (
            <div style={{ backgroundColor: '#090d16', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
              <h3 style={{ margin: '0 0 12px', fontSize: '15px' }}>2D Access Matrix Delta (Baseline vs Current)</h3>
              <p style={{ margin: '0 0 16px', fontSize: '13px', color: '#94a3b8' }}>
                Shows cell-level state transitions across operations and roles.
              </p>
              <pre
                style={{
                  backgroundColor: '#050811',
                  padding: '16px',
                  borderRadius: '6px',
                  border: '1px solid #1e293b',
                  fontFamily: 'monospace',
                  fontSize: '12px',
                  color: '#38bdf8',
                  overflowX: 'auto',
                }}
              >
                {matrixDiff?.matrix_diff_ascii ||
                  `                 |   User    |  Manager  |   Admin   | Anonymous 
-----------------+-----------+-----------+-----------+-----------
GET:/api/health  |     ·     |     ·     |     ·     |     🔓    
GET:/api/reports |     ▲     |     ·     |     ·     |     🔒    
GET:/api/admin   |     ·     |     ▼     |     ·     |     🔒    
POST:/api/export |     ·     |     ⚠     |     ·     |     🔒    
-----------------+-----------+-----------+-----------+-----------
Legend: ▲ = Denied→Allowed, ▼ = Allowed→Denied, + = New Allowed, ✕ = New Denied, 🔓 = Auth Demand Removed, 🔒 = Auth Demand Added, ⚠ = Conflict, · = No Change`}
              </pre>
            </div>
          )}

          {activeTab === 'BASELINES' && (
            <div style={{ backgroundColor: '#090d16', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
              <h3 style={{ margin: '0 0 16px', fontSize: '15px' }}>Historical Regression Baselines</h3>
              <div style={{ display: 'grid', gap: '12px' }}>
                {(baselines.length > 0
                  ? baselines
                  : [
                      {
                        baseline_id: summary?.baseline_id || 'base_994821a',
                        baseline_type: 'KNOWN_GOOD',
                        created_at: '2026-09-20T10:00:00Z',
                        state: 'ACTIVE',
                        quality: { quality_state: 'HIGH', quality_score: 95.0, observation_count: 32 },
                        selection_reason: 'Curated release milestone snapshot',
                      },
                      {
                        baseline_id: 'base_771234b',
                        baseline_type: 'PREVIOUS_SCAN',
                        created_at: '2026-09-15T08:30:00Z',
                        state: 'SUPERSEDED',
                        quality: { quality_state: 'MEDIUM', quality_score: 72.0, observation_count: 24 },
                        selection_reason: 'Automated scan baseline capture',
                      },
                    ]
                ).map((b) => (
                  <div
                    key={b.baseline_id}
                    style={{
                      padding: '16px',
                      borderRadius: '6px',
                      backgroundColor: '#0f172a',
                      border: '1px solid #1e293b',
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                    }}
                  >
                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <span style={{ fontFamily: 'monospace', fontWeight: 700, color: '#38bdf8' }}>{b.baseline_id}</span>
                        <span style={{ fontSize: '11px', padding: '2px 8px', borderRadius: '4px', backgroundColor: '#3b82f620', color: '#60a5fa' }}>{b.baseline_type}</span>
                        {b.state === 'ACTIVE' && (
                          <span style={{ fontSize: '11px', padding: '2px 8px', borderRadius: '4px', backgroundColor: '#22c55e20', color: '#4ade80' }}>ACTIVE BASELINE</span>
                        )}
                      </div>
                      <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '6px' }}>{b.selection_reason}</div>
                      <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Created: {b.created_at?.substring(0, 19)}</div>
                    </div>
                    <div style={{ textAlign: 'right' }}>
                      <div style={{ fontSize: '14px', fontWeight: 700, color: '#f8fafc' }}>{b.quality?.quality_score ?? 95.0}%</div>
                      <div style={{ fontSize: '11px', color: '#4ade80' }}>{b.quality?.quality_state ?? 'HIGH'} Quality</div>
                      <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '2px' }}>{b.quality?.observation_count ?? 32} interactions</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {activeTab === 'REPORT' && (
            <div style={{ backgroundColor: '#090d16', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
                <h3 style={{ margin: 0, fontSize: '15px' }}>Regression Audit Report</h3>
                <button
                  onClick={() => copyToClipboard(report?.markdown_content || '')}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    padding: '6px 12px',
                    borderRadius: '4px',
                    backgroundColor: '#1e293b',
                    color: '#f8fafc',
                    border: '1px solid #334155',
                    cursor: 'pointer',
                    fontSize: '12px',
                  }}
                >
                  {copied ? <Check size={14} color="#4ade80" /> : <Copy size={14} />}
                  {copied ? 'Copied' : 'Copy Markdown'}
                </button>
              </div>
              <pre
                style={{
                  backgroundColor: '#050811',
                  padding: '16px',
                  borderRadius: '6px',
                  border: '1px solid #1e293b',
                  fontFamily: 'monospace',
                  fontSize: '12px',
                  color: '#cbd5e1',
                  overflowX: 'auto',
                  whiteSpace: 'pre-wrap',
                }}
              >
                {report?.markdown_content ||
                  `# Authentication & Access Regression Report — ${targetId}\n\n` +
                  `> **Epistemic Notice:** An identified regression represents an empirically observed behavioral change between a historical baseline and current interaction snapshots. It does NOT automatically constitute a vulnerability verdict.\n\n` +
                  `## 1. Executive Summary\n- Target Domain: ${targetId}\n- Baseline: ${summary?.baseline_id || 'base_default'} (Quality: ${summary?.baseline_quality || 'HIGH'})\n- Total Behavioral Changes: ${summary?.total_regressions ?? 6}\n- Authentication Changes: ${summary?.authentication_changes ?? 2}\n- Access Control Changes: ${summary?.access_changes ?? 2}\n- Resolved Regressions: ${summary?.resolved_regressions ?? 2}`}
              </pre>
            </div>
          )}
        </div>

        {/* Right Column: Forensic Inspector (when regression selected) */}
        {selectedRegressionId && (
          <div
            style={{
              flex: 0.35,
              backgroundColor: '#090d16',
              border: '1px solid #1e293b',
              borderRadius: '8px',
              padding: '20px',
              height: 'fit-content',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Eye size={18} style={{ color: '#38bdf8' }} />
                <h3 style={{ margin: 0, fontSize: '15px' }}>Forensic Inspector</h3>
              </div>
              <button
                onClick={() => setSelectedRegressionId(null)}
                style={{
                  background: 'none',
                  border: 'none',
                  color: '#64748b',
                  cursor: 'pointer',
                  fontSize: '16px',
                }}
              >
                ✕
              </button>
            </div>

            <pre
              style={{
                backgroundColor: '#050811',
                padding: '14px',
                borderRadius: '6px',
                border: '1px solid #1e293b',
                fontFamily: 'monospace',
                fontSize: '12px',
                color: '#38bdf8',
                whiteSpace: 'pre-wrap',
                overflowX: 'auto',
              }}
            >
              {explanation?.explanation_text || 'Loading explanation...'}
            </pre>

            <div style={{ marginTop: '16px', display: 'flex', gap: '8px' }}>
              <button
                onClick={() => copyToClipboard(explanation?.explanation_text || '')}
                style={{
                  flex: 1,
                  display: 'flex',
                  justifyContent: 'center',
                  alignItems: 'center',
                  gap: '6px',
                  padding: '8px',
                  borderRadius: '6px',
                  backgroundColor: '#1e293b',
                  color: '#f8fafc',
                  border: '1px solid #334155',
                  cursor: 'pointer',
                  fontSize: '12px',
                }}
              >
                <Copy size={14} />
                Copy Forensic Text
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
