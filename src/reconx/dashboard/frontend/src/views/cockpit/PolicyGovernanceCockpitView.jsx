import React, { useState, useEffect } from 'react';
import {
  Shield,
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  FileText,
  Search,
  Filter,
  CheckCircle,
  XCircle,
  Play,
  Download,
  Activity,
  RefreshCw,
  Layers,
  ArrowRight,
  GitBranch,
  Lock,
  Eye,
  Database,
  Clock,
  Link as LinkIcon,
  HelpCircle,
  Cpu,
  Sliders,
  RotateCcw,
  Plus,
  AlertOctagon,
  FileCode,
  Tag
} from 'lucide-react';

export default function PolicyGovernanceCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview');
  const [statusData, setStatusData] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [rules, setRules] = useState([]);
  const [selectedRule, setSelectedRule] = useState(null);
  const [revisions, setRevisions] = useState([]);
  const [selectedRevision, setSelectedRevision] = useState(null);
  const [exceptions, setExceptions] = useState([]);
  const [decisions, setDecisions] = useState([]);
  const [labResults, setLabResults] = useState(null);
  const [validationResult, setValidationResult] = useState(null);
  const [impactReport, setImpactReport] = useState(null);
  const [auditReportMd, setAuditReportMd] = useState(null);
  const [loading, setLoading] = useState(false);
  const [actionMessage, setActionMessage] = useState(null);
  const [filterCategory, setFilterCategory] = useState('');
  const [searchTerm, setSearchTerm] = useState('');

  // Form states
  const [newRuleId, setNewRuleId] = useState('');
  const [newRuleName, setNewRuleName] = useState('');
  const [newRuleCat, setNewRuleCat] = useState('FINDING_CLASSIFICATION');
  const [newRuleDesc, setNewRuleDesc] = useState('');

  const API_BASE = '/api/v1/policy/governance';

  const fetchData = async () => {
    setLoading(true);
    try {
      const [sRes, mRes, rRes, eRes, dRes] = await Promise.all([
        fetch(`${API_BASE}/status`).catch(() => null),
        fetch(`${API_BASE}/metrics`).catch(() => null),
        fetch(`${API_BASE}/rules`).catch(() => null),
        fetch(`${API_BASE}/exceptions?include_expired=true`).catch(() => null),
        fetch(`${API_BASE}/decisions`).catch(() => null),
      ]);

      if (sRes && sRes.ok) setStatusData(await sRes.json());
      if (mRes && mRes.ok) setMetrics(await mRes.json());
      if (rRes && rRes.ok) {
        const rList = await rRes.json();
        setRules(rList);
        if (rList.length > 0 && !selectedRule) {
          setSelectedRule(rList[0]);
          fetchRevisions(rList[0].rule_id);
        }
      }
      if (eRes && eRes.ok) setExceptions(await eRes.json());
      if (dRes && dRes.ok) setDecisions(await dRes.json());
    } catch (err) {
      console.error('Error fetching policy governance data:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchRevisions = async (ruleId) => {
    try {
      const res = await fetch(`${API_BASE}/rules/${ruleId}/revisions`);
      if (res.ok) {
        const revs = await res.json();
        setRevisions(revs);
        if (revs.length > 0) setSelectedRevision(revs[0]);
      }
    } catch (err) {
      console.error('Error fetching revisions:', err);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleSelectRule = (rule) => {
    setSelectedRule(rule);
    fetchRevisions(rule.rule_id);
  };

  const handleValidateRevision = async (revId) => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/revisions/${revId}/validate`, { method: 'POST' });
      if (res.ok) {
        const data = await res.json();
        setValidationResult(data);
        setActionMessage({ type: data.is_valid ? 'success' : 'error', text: `Validation ${data.is_valid ? 'Passed' : 'Failed'}` });
      }
    } catch (err) {
      setActionMessage({ type: 'error', text: `Validation error: ${err.message}` });
    } finally {
      setLoading(false);
    }
  };

  const handleActivateRevision = async (revId) => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/revisions/${revId}/activate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ actor_id: 'horizon.analyst', reason: 'Cockpit activation' })
      });
      if (res.ok) {
        setActionMessage({ type: 'success', text: `Revision ${revId} successfully activated!` });
        fetchData();
      } else {
        const err = await res.json();
        setActionMessage({ type: 'error', text: `Activation failed: ${err.detail || 'Error'}` });
      }
    } catch (err) {
      setActionMessage({ type: 'error', text: `Activation error: ${err.message}` });
    } finally {
      setLoading(false);
    }
  };

  const handleRunLab = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/lab/run`, { method: 'POST' });
      if (res.ok) {
        const data = await res.json();
        setLabResults(data);
        setActionMessage({ type: 'success', text: `Lab completed: ${data.passed_scenarios}/${data.total_scenarios} scenarios passed!` });
      }
    } catch (err) {
      setActionMessage({ type: 'error', text: `Lab run error: ${err.message}` });
    } finally {
      setLoading(false);
    }
  };

  const handleFetchReport = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/audit/report`);
      if (res.ok) {
        const text = await res.text();
        setAuditReportMd(text);
      }
    } catch (err) {
      setActionMessage({ type: 'error', text: `Report generation error: ${err.message}` });
    } finally {
      setLoading(false);
    }
  };

  const handleExportBundle = async () => {
    try {
      const res = await fetch(`${API_BASE}/workbench/export`);
      if (res.ok) {
        const data = await res.json();
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `horizon_policy_governance_bundle_${Date.now()}.json`;
        a.click();
      }
    } catch (err) {
      console.error('Export error:', err);
    }
  };

  const filteredRules = rules.filter(r => {
    const matchesCat = !filterCategory || r.category === filterCategory;
    const matchesSearch = !searchTerm || r.name.toLowerCase().includes(searchTerm.toLowerCase()) || r.rule_id.toLowerCase().includes(searchTerm.toLowerCase());
    return matchesCat && matchesSearch;
  });

  return (
    <div style={{ padding: '24px', backgroundColor: '#0b1120', minHeight: '100vh', color: '#e2e8f0', fontFamily: 'Inter, system-ui, sans-serif' }}>
      {/* Top Banner / Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px', borderBottom: '1px solid #1e293b', paddingBottom: '16px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Sliders size={26} color="#38bdf8" />
            <h1 style={{ fontSize: '22px', fontWeight: 700, margin: 0, color: '#f8fafc' }}>
              Phase 283: Security Intelligence Policy Governance & Controlled Change Management
            </h1>
            <span style={{ backgroundColor: '#0369a1', color: '#e0f2fe', padding: '3px 8px', borderRadius: '4px', fontSize: '11px', fontWeight: 600 }}>
              HZN-283-SAFE
            </span>
          </div>
          <p style={{ margin: '6px 0 0 0', color: '#94a3b8', fontSize: '13px' }}>
            Auditable lifecycle management, declarative semantic safety, passive change impact simulation & real-time expiring waivers
          </p>
        </div>
        <div style={{ display: 'flex', gap: '10px' }}>
          <button
            onClick={fetchData}
            style={{ display: 'flex', alignItems: 'center', gap: '6px', padding: '8px 14px', backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '6px', color: '#cbd5e1', cursor: 'pointer', fontSize: '12px' }}
          >
            <RefreshCw size={14} className={loading ? 'animate-spin' : ''} /> Refresh
          </button>
          <button
            onClick={handleRunLab}
            style={{ display: 'flex', alignItems: 'center', gap: '6px', padding: '8px 14px', backgroundColor: '#0284c7', border: 'none', borderRadius: '6px', color: '#ffffff', cursor: 'pointer', fontSize: '12px', fontWeight: 600 }}
          >
            <Play size={14} /> Run Synthetic Lab
          </button>
          <button
            onClick={handleExportBundle}
            style={{ display: 'flex', alignItems: 'center', gap: '6px', padding: '8px 14px', backgroundColor: '#0f766e', border: 'none', borderRadius: '6px', color: '#ffffff', cursor: 'pointer', fontSize: '12px', fontWeight: 600 }}
          >
            <Download size={14} /> Export Bundle
          </button>
        </div>
      </div>

      {actionMessage && (
        <div style={{
          padding: '10px 16px',
          marginBottom: '16px',
          borderRadius: '6px',
          backgroundColor: actionMessage.type === 'success' ? '#064e3b' : '#7f1d1d',
          color: actionMessage.type === 'success' ? '#6ee7b7' : '#fca5a5',
          fontSize: '13px',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center'
        }}>
          <span>{actionMessage.text}</span>
          <button onClick={() => setActionMessage(null)} style={{ background: 'none', border: 'none', color: 'inherit', cursor: 'pointer', fontSize: '14px' }}>✕</button>
        </div>
      )}

      {/* Primary Navigation Tabs */}
      <div style={{ display: 'flex', gap: '4px', borderBottom: '1px solid #1e293b', marginBottom: '20px' }}>
        {[
          { id: 'overview', label: 'Overview & Health', icon: Activity },
          { id: 'rules', label: 'Rule Inventory (15 Domains)', icon: Layers },
          { id: 'revisions', label: 'Revision Inspector', icon: Eye },
          { id: 'draft_editor', label: 'Draft Builder & Validator', icon: FileCode },
          { id: 'impact_sim', label: 'Change Impact Simulator', icon: AlertOctagon },
          { id: 'test_harness', label: 'Unit Test Harness', icon: CheckCircle },
          { id: 'exceptions', label: 'Scoped Waivers & Exceptions', icon: Lock },
          { id: 'audit_trail', label: 'Audit Trail & Provenance', icon: Database },
        ].map(tab => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => {
                setActiveTab(tab.id);
                if (tab.id === 'audit_trail' && !auditReportMd) handleFetchReport();
              }}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '10px 16px',
                border: 'none',
                borderBottom: isActive ? '2px solid #38bdf8' : '2px solid transparent',
                backgroundColor: isActive ? '#1e293b' : 'transparent',
                color: isActive ? '#38bdf8' : '#94a3b8',
                fontWeight: isActive ? 600 : 500,
                cursor: 'pointer',
                borderRadius: '6px 6px 0 0',
                fontSize: '13px'
              }}
            >
              <Icon size={16} /> {tab.label}
            </button>
          );
        })}
      </div>

      {/* TAB 1: OVERVIEW & HEALTH */}
      {activeTab === 'overview' && (
        <div>
          {/* Quick Stats Grid */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px', marginBottom: '24px' }}>
            <div style={{ backgroundColor: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
              <div style={{ color: '#94a3b8', fontSize: '12px', fontWeight: 500 }}>Total Governed Rules</div>
              <div style={{ fontSize: '28px', fontWeight: 700, color: '#f8fafc', marginTop: '6px' }}>{metrics?.total_rules || rules.length || 0}</div>
              <div style={{ color: '#38bdf8', fontSize: '12px', marginTop: '4px' }}>15 security categories active</div>
            </div>
            <div style={{ backgroundColor: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
              <div style={{ color: '#94a3b8', fontSize: '12px', fontWeight: 500 }}>Active Operational Revisions</div>
              <div style={{ fontSize: '28px', fontWeight: 700, color: '#34d399', marginTop: '6px' }}>{metrics?.active_rules_count || 0}</div>
              <div style={{ color: '#94a3b8', fontSize: '12px', marginTop: '4px' }}>Immutable SHA-256 locked</div>
            </div>
            <div style={{ backgroundColor: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
              <div style={{ color: '#94a3b8', fontSize: '12px', fontWeight: 500 }}>Active Scoped Waivers</div>
              <div style={{ fontSize: '28px', fontWeight: 700, color: '#fbbf24', marginTop: '6px' }}>{metrics?.active_exceptions_count || 0}</div>
              <div style={{ color: '#94a3b8', fontSize: '12px', marginTop: '4px' }}>Time-bound expiration enforced</div>
            </div>
            <div style={{ backgroundColor: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
              <div style={{ color: '#94a3b8', fontSize: '12px', fontWeight: 500 }}>Audit Chain Integrity</div>
              <div style={{ fontSize: '22px', fontWeight: 700, color: statusData?.audit_chain_verified ? '#34d399' : '#f87171', marginTop: '10px' }}>
                {statusData?.audit_chain_verified ? 'CRYPTOGRAPHIC VALID' : 'CHECK FAILED'}
              </div>
              <div style={{ color: '#94a3b8', fontSize: '12px', marginTop: '4px' }}>Hash-chained ledger</div>
            </div>
          </div>

          {/* Subsystem Invariants & Architecture */}
          <div style={{ backgroundColor: '#1e293b', padding: '20px', borderRadius: '8px', border: '1px solid #334155', marginBottom: '24px' }}>
            <h3 style={{ fontSize: '16px', fontWeight: 600, color: '#f8fafc', margin: '0 0 12px 0', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <ShieldCheck size={20} color="#34d399" /> Subsystem Operating Principles & Safety Invariant (HZN-283-SAFE)
            </h3>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px' }}>
              <div style={{ backgroundColor: '#0f172a', padding: '14px', borderRadius: '6px', border: '1px solid #1e293b' }}>
                <div style={{ fontWeight: 600, color: '#38bdf8', fontSize: '13px', marginBottom: '4px' }}>1. Immutable Revisions</div>
                <div style={{ fontSize: '12px', color: '#94a3b8' }}>
                  Once a rule revision is APPROVED or ACTIVE, its conditions and rationale cannot be modified in place. Any change requires a newly versioned DRAFT.
                </div>
              </div>
              <div style={{ backgroundColor: '#0f172a', padding: '14px', borderRadius: '6px', border: '1px solid #1e293b' }}>
                <div style={{ fontWeight: 600, color: '#38bdf8', fontSize: '13px', marginBottom: '4px' }}>2. Passive Change Impact</div>
                <div style={{ fontSize: '12px', color: '#94a3b8' }}>
                  Pre-activation simulation replays candidate revisions against stored normalized findings. Zero network calls, zero target requests, zero credential reuse.
                </div>
              </div>
              <div style={{ backgroundColor: '#0f172a', padding: '14px', borderRadius: '6px', border: '1px solid #1e293b' }}>
                <div style={{ fontWeight: 600, color: '#38bdf8', fontSize: '13px', marginBottom: '4px' }}>3. Real-Time Expiration Cut-Off</div>
                <div style={{ fontSize: '12px', color: '#94a3b8' }}>
                  Policy exceptions evaluate their expiration timestamp directly at decision time. Expired waivers immediately cease suppressing findings.
                </div>
              </div>
            </div>
          </div>

          {/* Synthetic Lab Results if available */}
          {labResults && (
            <div style={{ backgroundColor: '#1e293b', padding: '20px', borderRadius: '8px', border: '1px solid #334155' }}>
              <h3 style={{ fontSize: '15px', fontWeight: 600, color: '#f8fafc', margin: '0 0 12px 0' }}>
                Synthetic Governance Lab Scenarios ({labResults.passed_scenarios}/{labResults.total_scenarios} Passed)
              </h3>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '10px' }}>
                {labResults.scenarios.map((sc, i) => (
                  <div key={i} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', backgroundColor: '#0f172a', padding: '10px 14px', borderRadius: '6px' }}>
                    <span style={{ fontSize: '12px', color: '#cbd5e1' }}>{sc.scenario}</span>
                    <span style={{ color: sc.passed ? '#34d399' : '#f87171', fontWeight: 600, fontSize: '11px' }}>
                      {sc.passed ? '✓ PASSED' : '✗ FAILED'} ({sc.execution_time_ms}ms)
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 2: RULES INVENTORY */}
      {activeTab === 'rules' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 2fr', gap: '20px' }}>
          {/* Rules List Filter & List */}
          <div style={{ backgroundColor: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
            <div style={{ display: 'flex', gap: '8px', marginBottom: '14px' }}>
              <input
                type="text"
                placeholder="Search rules..."
                value={searchTerm}
                onChange={e => setSearchTerm(e.target.value)}
                style={{ flex: 1, backgroundColor: '#0f172a', border: '1px solid #334155', borderRadius: '6px', padding: '8px 12px', color: '#f8fafc', fontSize: '12px' }}
              />
              <select
                value={filterCategory}
                onChange={e => setFilterCategory(e.target.value)}
                style={{ backgroundColor: '#0f172a', border: '1px solid #334155', borderRadius: '6px', padding: '8px 10px', color: '#cbd5e1', fontSize: '12px' }}
              >
                <option value="">All Categories</option>
                {Array.from(new Set(rules.map(r => r.category))).map(cat => (
                  <option key={cat} value={cat}>{cat}</option>
                ))}
              </select>
            </div>

            <div style={{ maxHeight: '600px', overflowY: 'auto' }}>
              {filteredRules.map(rule => {
                const isSel = selectedRule?.rule_id === rule.rule_id;
                return (
                  <div
                    key={rule.rule_id}
                    onClick={() => handleSelectRule(rule)}
                    style={{
                      padding: '12px',
                      marginBottom: '8px',
                      backgroundColor: isSel ? '#0f172a' : '#1e293b',
                      borderLeft: isSel ? '3px solid #38bdf8' : '3px solid transparent',
                      borderRadius: '4px',
                      cursor: 'pointer',
                      border: '1px solid',
                      borderColor: isSel ? '#38bdf8' : '#334155'
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span style={{ fontWeight: 600, fontSize: '13px', color: '#f8fafc' }}>{rule.name}</span>
                      <span style={{ fontSize: '10px', backgroundColor: '#334155', padding: '2px 6px', borderRadius: '4px', color: '#94a3b8' }}>
                        {rule.active_revision_id || 'NO REV'}
                      </span>
                    </div>
                    <div style={{ fontSize: '11px', color: '#38bdf8', marginTop: '4px' }}>{rule.rule_id}</div>
                    <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px' }}>{rule.category}</div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Selected Rule Detail */}
          <div style={{ backgroundColor: '#1e293b', padding: '20px', borderRadius: '8px', border: '1px solid #334155' }}>
            {selectedRule ? (
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '16px' }}>
                  <div>
                    <h2 style={{ fontSize: '18px', fontWeight: 700, color: '#f8fafc', margin: 0 }}>{selectedRule.name}</h2>
                    <div style={{ fontSize: '12px', color: '#38bdf8', marginTop: '4px' }}>{selectedRule.rule_id}</div>
                  </div>
                  <span style={{ backgroundColor: '#0284c7', color: '#ffffff', padding: '4px 10px', borderRadius: '4px', fontSize: '12px', fontWeight: 600 }}>
                    {selectedRule.category}
                  </span>
                </div>

                <p style={{ color: '#94a3b8', fontSize: '13px', lineHeight: '1.5' }}>{selectedRule.description}</p>

                <div style={{ marginTop: '20px', borderTop: '1px solid #334155', paddingTop: '16px' }}>
                  <h4 style={{ fontSize: '14px', fontWeight: 600, color: '#cbd5e1', marginBottom: '12px' }}>
                    Revisions for this Rule ({revisions.length})
                  </h4>

                  {revisions.length === 0 ? (
                    <div style={{ color: '#94a3b8', fontSize: '13px' }}>No revisions registered yet.</div>
                  ) : (
                    revisions.map(rev => (
                      <div key={rev.revision_id} style={{ backgroundColor: '#0f172a', padding: '14px', borderRadius: '6px', marginBottom: '12px', border: '1px solid #334155' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                          <span style={{ fontWeight: 600, color: '#f8fafc', fontSize: '13px' }}>
                            {rev.revision_id} (v{rev.version_semver})
                          </span>
                          <span style={{
                            padding: '2px 8px',
                            borderRadius: '4px',
                            fontSize: '11px',
                            fontWeight: 600,
                            backgroundColor: rev.state === 'ACTIVE' ? '#065f46' : rev.state === 'APPROVED' ? '#075985' : '#713f12',
                            color: rev.state === 'ACTIVE' ? '#6ee7b7' : rev.state === 'APPROVED' ? '#7dd3fc' : '#fde047'
                          }}>
                            {rev.state}
                          </span>
                        </div>
                        <div style={{ fontSize: '11px', color: '#64748b', wordBreak: 'break-all', marginBottom: '8px' }}>
                          Checksum: {rev.checksum_sha256}
                        </div>
                        <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '8px' }}>
                          Impact: <strong style={{ color: '#e2e8f0' }}>{rev.decision_impact}</strong> | Conditions: <strong style={{ color: '#e2e8f0' }}>{rev.conditions?.length || 0}</strong>
                        </div>
                        <div style={{ display: 'flex', gap: '8px', marginTop: '10px' }}>
                          <button
                            onClick={() => handleValidateRevision(rev.revision_id)}
                            style={{ padding: '6px 12px', backgroundColor: '#334155', border: 'none', borderRadius: '4px', color: '#f8fafc', cursor: 'pointer', fontSize: '11px' }}
                          >
                            Validate
                          </button>
                          {rev.state === 'APPROVED' && (
                            <button
                              onClick={() => handleActivateRevision(rev.revision_id)}
                              style={{ padding: '6px 12px', backgroundColor: '#059669', border: 'none', borderRadius: '4px', color: '#ffffff', cursor: 'pointer', fontSize: '11px', fontWeight: 600 }}
                            >
                              Activate Revision
                            </button>
                          )}
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </div>
            ) : (
              <div style={{ color: '#94a3b8', textAlign: 'center', padding: '40px' }}>Select a rule to view details</div>
            )}
          </div>
        </div>
      )}

      {/* TAB 3: REVISION INSPECTOR */}
      {activeTab === 'revisions' && (
        <div style={{ backgroundColor: '#1e293b', padding: '20px', borderRadius: '8px', border: '1px solid #334155' }}>
          <h3 style={{ fontSize: '16px', fontWeight: 600, color: '#f8fafc', marginBottom: '16px' }}>Revision Deep Inspector</h3>
          {selectedRevision ? (
            <div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '14px', marginBottom: '20px' }}>
                <div style={{ backgroundColor: '#0f172a', padding: '12px', borderRadius: '6px' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>Revision Identifier</div>
                  <div style={{ fontSize: '14px', fontWeight: 600, color: '#f8fafc', marginTop: '4px' }}>{selectedRevision.revision_id}</div>
                </div>
                <div style={{ backgroundColor: '#0f172a', padding: '12px', borderRadius: '6px' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>Lifecycle State</div>
                  <div style={{ fontSize: '14px', fontWeight: 600, color: '#38bdf8', marginTop: '4px' }}>{selectedRevision.state}</div>
                </div>
                <div style={{ backgroundColor: '#0f172a', padding: '12px', borderRadius: '6px' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>Immutability Lock</div>
                  <div style={{ fontSize: '14px', fontWeight: 600, color: selectedRevision.is_immutable ? '#34d399' : '#f87171', marginTop: '4px' }}>
                    {selectedRevision.is_immutable ? 'LOCKED (Immutable)' : 'MUTABLE (Draft)'}
                  </div>
                </div>
              </div>

              <h4 style={{ fontSize: '14px', fontWeight: 600, color: '#cbd5e1', marginBottom: '10px' }}>Declarative Conditions ({selectedRevision.conditions?.length || 0})</h4>
              <div style={{ backgroundColor: '#0f172a', padding: '14px', borderRadius: '6px', border: '1px solid #334155' }}>
                {selectedRevision.conditions && selectedRevision.conditions.length > 0 ? (
                  selectedRevision.conditions.map((cond, i) => (
                    <div key={i} style={{ padding: '8px 0', borderBottom: i < selectedRevision.conditions.length - 1 ? '1px solid #1e293b' : 'none', display: 'flex', gap: '12px', alignItems: 'center' }}>
                      <span style={{ color: '#94a3b8', fontSize: '12px' }}>#{i+1}</span>
                      <span style={{ color: '#f8fafc', fontWeight: 600, fontSize: '12px' }}>{cond.field}</span>
                      <span style={{ backgroundColor: '#334155', padding: '2px 6px', borderRadius: '4px', fontSize: '10px', color: '#38bdf8' }}>{cond.operator}</span>
                      <span style={{ color: '#34d399', fontSize: '12px' }}>{JSON.stringify(cond.value)}</span>
                      {cond.is_negated && <span style={{ color: '#f87171', fontSize: '10px', fontWeight: 600 }}>NEGATED</span>}
                    </div>
                  ))
                ) : (
                  <div style={{ color: '#94a3b8', fontSize: '12px' }}>No conditions specified in this revision.</div>
                )}
              </div>
            </div>
          ) : (
            <div style={{ color: '#94a3b8' }}>No revision selected. Pick a rule from the Rule Inventory tab.</div>
          )}
        </div>
      )}

      {/* TAB 4: DRAFT BUILDER & VALIDATOR */}
      {activeTab === 'draft_editor' && (
        <div style={{ backgroundColor: '#1e293b', padding: '20px', borderRadius: '8px', border: '1px solid #334155' }}>
          <h3 style={{ fontSize: '16px', fontWeight: 600, color: '#f8fafc', marginBottom: '14px' }}>Draft Revision Safety & Contradiction Validator</h3>
          <p style={{ color: '#94a3b8', fontSize: '13px', marginBottom: '20px' }}>
            Tests candidate conditions for mutually contradictory logic, ReDoS regex patterns, or safety boundary tampering prior to review.
          </p>

          {validationResult && (
            <div style={{
              padding: '16px',
              borderRadius: '6px',
              backgroundColor: validationResult.is_valid ? '#064e3b' : '#7f1d1d',
              border: '1px solid',
              borderColor: validationResult.is_valid ? '#059669' : '#dc2626',
              marginBottom: '20px'
            }}>
              <div style={{ fontWeight: 700, fontSize: '14px', color: validationResult.is_valid ? '#6ee7b7' : '#fca5a5' }}>
                {validationResult.is_valid ? '✓ Static Safety Analysis Passed' : '✗ Static Safety Violations Detected'}
              </div>
              <div style={{ fontSize: '12px', color: '#cbd5e1', marginTop: '6px' }}>Complexity Score: {validationResult.complexity_score}</div>
              {validationResult.errors?.length > 0 && (
                <ul style={{ margin: '8px 0 0 16px', padding: 0, color: '#fecaca', fontSize: '12px' }}>
                  {validationResult.errors.map((e, idx) => <li key={idx}>{e}</li>)}
                </ul>
              )}
            </div>
          )}

          <div style={{ display: 'flex', gap: '10px' }}>
            <button
              onClick={() => selectedRevision && handleValidateRevision(selectedRevision.revision_id)}
              style={{ padding: '8px 16px', backgroundColor: '#0284c7', border: 'none', borderRadius: '6px', color: '#ffffff', cursor: 'pointer', fontSize: '12px', fontWeight: 600 }}
            >
              Validate Selected Revision
            </button>
          </div>
        </div>
      )}

      {/* TAB 5: CHANGE IMPACT SIMULATOR */}
      {activeTab === 'impact_sim' && (
        <div style={{ backgroundColor: '#1e293b', padding: '20px', borderRadius: '8px', border: '1px solid #334155' }}>
          <h3 style={{ fontSize: '16px', fontWeight: 600, color: '#f8fafc', marginBottom: '12px' }}>Pre-Activation Change Impact Simulation</h3>
          <p style={{ color: '#94a3b8', fontSize: '13px', marginBottom: '20px' }}>
            Simulates the proposed rule revisions against historical normalized findings. Verifies whether finding severities would be downgraded or findings suppressed.
          </p>

          <div style={{ backgroundColor: '#0f172a', padding: '16px', borderRadius: '6px', border: '1px solid #334155', marginBottom: '20px' }}>
            <div style={{ fontWeight: 600, color: '#f8fafc', fontSize: '13px', marginBottom: '8px' }}>Simulation Invariant Guarantees:</div>
            <ul style={{ color: '#94a3b8', fontSize: '12px', margin: 0, paddingLeft: '18px' }}>
              <li>Zero active network probes or target requests</li>
              <li>Zero credential reuse or telemetry leakage</li>
              <li>Automatic flagging of <strong style={{ color: '#f87171' }}>HIGH_RISK_WEAKENING</strong> if critical findings are downgraded</li>
            </ul>
          </div>
        </div>
      )}

      {/* TAB 6: UNIT TEST HARNESS */}
      {activeTab === 'test_harness' && (
        <div style={{ backgroundColor: '#1e293b', padding: '20px', borderRadius: '8px', border: '1px solid #334155' }}>
          <h3 style={{ fontSize: '16px', fontWeight: 600, color: '#f8fafc', marginBottom: '12px' }}>Isolated Policy Test Harness</h3>
          <p style={{ color: '#94a3b8', fontSize: '13px', marginBottom: '20px' }}>
            Executes unit, boundary, and negative test cases to guarantee that rules evaluate with 100% deterministic fidelity.
          </p>

          <div style={{ display: 'flex', gap: '10px' }}>
            <button
              onClick={handleRunLab}
              style={{ padding: '8px 16px', backgroundColor: '#0284c7', border: 'none', borderRadius: '6px', color: '#ffffff', cursor: 'pointer', fontSize: '12px', fontWeight: 600 }}
            >
              Run Lab Test Suites
            </button>
          </div>
        </div>
      )}

      {/* TAB 7: SCOPED EXCEPTIONS */}
      {activeTab === 'exceptions' && (
        <div style={{ backgroundColor: '#1e293b', padding: '20px', borderRadius: '8px', border: '1px solid #334155' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div>
              <h3 style={{ fontSize: '16px', fontWeight: 600, color: '#f8fafc', margin: 0 }}>Scoped Policy Exceptions & Finding Waivers</h3>
              <p style={{ color: '#94a3b8', fontSize: '13px', margin: '4px 0 0 0' }}>
                Time-bound suppressions evaluated on-the-fly with real-time expiration cut-off.
              </p>
            </div>
          </div>

          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '12px' }}>
            <thead>
              <tr style={{ borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                <th style={{ padding: '10px' }}>Exception ID</th>
                <th style={{ padding: '10px' }}>Scope Type</th>
                <th style={{ padding: '10px' }}>Target</th>
                <th style={{ padding: '10px' }}>Justification</th>
                <th style={{ padding: '10px' }}>Status</th>
                <th style={{ padding: '10px' }}>Expires At</th>
              </tr>
            </thead>
            <tbody>
              {exceptions.map(ex => (
                <tr key={ex.exception_id} style={{ borderBottom: '1px solid #1e293b' }}>
                  <td style={{ padding: '10px', color: '#38bdf8', fontWeight: 600 }}>{ex.exception_id}</td>
                  <td style={{ padding: '10px', color: '#f8fafc' }}>{ex.scope_type}</td>
                  <td style={{ padding: '10px', color: '#94a3b8' }}>{ex.target_finding_id || ex.target_rule_id || ex.target_asset || '-'}</td>
                  <td style={{ padding: '10px', color: '#cbd5e1' }}>{ex.justification}</td>
                  <td style={{ padding: '10px' }}>
                    <span style={{
                      padding: '2px 8px',
                      borderRadius: '4px',
                      fontSize: '10px',
                      fontWeight: 600,
                      backgroundColor: ex.status === 'ACTIVE' ? '#065f46' : '#7f1d1d',
                      color: ex.status === 'ACTIVE' ? '#6ee7b7' : '#fca5a5'
                    }}>
                      {ex.status}
                    </span>
                  </td>
                  <td style={{ padding: '10px', color: '#94a3b8' }}>{ex.expires_at || 'NEVER'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* TAB 8: AUDIT TRAIL */}
      {activeTab === 'audit_trail' && (
        <div style={{ backgroundColor: '#1e293b', padding: '20px', borderRadius: '8px', border: '1px solid #334155' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <h3 style={{ fontSize: '16px', fontWeight: 600, color: '#f8fafc', margin: 0 }}>
              16-Section Markdown Governance Audit Report
            </h3>
            <button
              onClick={handleFetchReport}
              style={{ display: 'flex', alignItems: 'center', gap: '6px', padding: '6px 12px', backgroundColor: '#334155', border: 'none', borderRadius: '4px', color: '#f8fafc', cursor: 'pointer', fontSize: '11px' }}
            >
              <RefreshCw size={12} /> Regenerate
            </button>
          </div>

          <pre style={{
            backgroundColor: '#0f172a',
            padding: '16px',
            borderRadius: '6px',
            border: '1px solid #334155',
            color: '#cbd5e1',
            fontSize: '12px',
            fontFamily: 'monospace',
            whiteSpace: 'pre-wrap',
            maxHeight: '600px',
            overflowY: 'auto'
          }}>
            {auditReportMd || 'Loading report...'}
          </pre>
        </div>
      )}
    </div>
  );
}
