import React, { useState, useEffect } from 'react';
import {
  Award,
  Plus,
  Shield,
  Layers,
  Activity,
  GitCompare,
  CheckCircle2,
  AlertTriangle,
  RefreshCw,
  Eye,
  FileCheck,
  ExternalLink
} from 'lucide-react';
import { apiFetch } from '../api/client';

export default function ProgramManagementView({ activeProject }) {
  const [programs, setPrograms] = useState([]);
  const [selectedProgram, setSelectedProgram] = useState(null);
  const [scopeRules, setScopeRules] = useState([]);
  const [coverage, setCoverage] = useState(null);
  const [health, setHealth] = useState(null);
  const [scopeDiff, setScopeDiff] = useState(null);
  const [diffFromVer, setDiffFromVer] = useState(1);
  const [diffToVer, setDiffToVer] = useState(1);
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState('scope'); // 'scope', 'coverage', 'diff'

  // New Program modal state
  const [showCreateProgramModal, setShowCreateProgramModal] = useState(false);
  const [progName, setProgName] = useState('');
  const [progPlatform, setProgPlatform] = useState('HackerOne');
  const [progOrg, setProgOrg] = useState('');
  const [progDesc, setProgDesc] = useState('');

  // New Scope Rule modal state
  const [showAddRuleModal, setShowAddRuleModal] = useState(false);
  const [rulePattern, setRulePattern] = useState('');
  const [ruleType, setRuleType] = useState('WILDCARD');
  const [ruleClassification, setRuleClassification] = useState('IN_SCOPE');
  const [ruleMaxSeverity, setRuleMaxSeverity] = useState('CRITICAL');

  const fetchPrograms = async () => {
    if (!activeProject?.id) return;
    setLoading(true);
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/programs`);
      if (res.ok) {
        const data = await res.json();
        setPrograms(data);
        if (data.length > 0 && (!selectedProgram || !data.some(p => p.id === selectedProgram.id))) {
          setSelectedProgram(data[0]);
        }
      }
    } catch (err) {
      console.error('Failed to load programs:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchProgramDetails = async (progId) => {
    if (!progId || !activeProject?.id) return;
    try {
      const [rulesRes, covRes, healthRes] = await Promise.all([
        apiFetch(`/api/v1/projects/${activeProject.id}/programs/${progId}/scope`),
        apiFetch(`/api/v1/projects/${activeProject.id}/programs/${progId}/coverage`),
        apiFetch(`/api/v1/projects/${activeProject.id}/programs/${progId}/health`),
      ]);
      if (rulesRes.ok) setScopeRules(await rulesRes.json());
      if (covRes.ok) setCoverage(await covRes.json());
      if (healthRes.ok) setHealth(await healthRes.json());
    } catch (err) {
      console.error('Failed to load program details:', err);
    }
  };

  useEffect(() => {
    fetchPrograms();
  }, [activeProject?.id]);

  useEffect(() => {
    if (selectedProgram?.id) {
      fetchProgramDetails(selectedProgram.id);
      setDiffFromVer(1);
      setDiffToVer(selectedProgram.scope_version || 1);
    }
  }, [selectedProgram?.id]);

  const handleCreateProgram = async (e) => {
    e.preventDefault();
    if (!progName.trim() || !activeProject?.id) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/programs`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: progName,
          platform: progPlatform,
          organization: progOrg,
          description: progDesc,
          status: 'ACTIVE',
        }),
      });
      if (res.ok) {
        const created = await res.json();
        setPrograms([created, ...programs]);
        setSelectedProgram(created);
        setShowCreateProgramModal(false);
        setProgName('');
        setProgOrg('');
        setProgDesc('');
      }
    } catch (err) {
      console.error('Error creating program:', err);
    }
  };

  const handleAddScopeRule = async (e) => {
    e.preventDefault();
    if (!rulePattern.trim() || !selectedProgram?.id || !activeProject?.id) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/programs/${selectedProgram.id}/scope`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          target_pattern: rulePattern,
          target_type: ruleType,
          classification: ruleClassification,
          max_severity: ruleMaxSeverity,
        }),
      });
      if (res.ok) {
        const newRule = await res.json();
        setScopeRules([newRule, ...scopeRules]);
        setShowAddRuleModal(false);
        setRulePattern('');
        fetchProgramDetails(selectedProgram.id);
      }
    } catch (err) {
      console.error('Error adding scope rule:', err);
    }
  };

  const handleFetchDiff = async () => {
    if (!selectedProgram?.id || !activeProject?.id) return;
    try {
      const res = await apiFetch(
        `/api/v1/projects/${activeProject.id}/programs/${selectedProgram.id}/scope/diff?from_version=${diffFromVer}&to_version=${diffToVer}`
      );
      if (res.ok) {
        setScopeDiff(await res.json());
      }
    } catch (err) {
      console.error('Error fetching scope diff:', err);
    }
  };

  return (
    <div style={{ display: 'flex', height: '100%', width: '100%', gap: '16px', padding: '16px', boxSizing: 'border-box' }}>
      {/* Left Sidebar: Program List */}
      <div className="glass-panel" style={{ width: '320px', display: 'flex', flexDirection: 'column', height: '100%' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Award size={18} color="#3b82f6" />
            <h2 style={{ fontSize: '1rem', fontWeight: 600, margin: 0 }}>Programs</h2>
          </div>
          <button
            className="btn btn-primary"
            style={{ padding: '4px 8px', fontSize: '0.75rem' }}
            onClick={() => setShowCreateProgramModal(true)}
          >
            <Plus size={14} /> New
          </button>
        </div>

        <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '8px' }}>
          {programs.map((p) => {
            const isSelected = selectedProgram?.id === p.id;
            return (
              <div
                key={p.id}
                onClick={() => setSelectedProgram(p)}
                style={{
                  padding: '10px 12px',
                  borderRadius: '6px',
                  background: isSelected ? 'rgba(59, 130, 246, 0.15)' : 'rgba(255, 255, 255, 0.03)',
                  border: isSelected ? '1px solid #3b82f6' : '1px solid rgba(255, 255, 255, 0.05)',
                  cursor: 'pointer',
                  transition: 'all 0.15s ease',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontWeight: 600, fontSize: '0.85rem', color: isSelected ? '#60a5fa' : '#f1f5f9' }}>
                    {p.name}
                  </span>
                  <span className={`badge ${p.status === 'ACTIVE' ? 'badge-success' : 'badge-warning'}`} style={{ fontSize: '0.65rem' }}>
                    {p.status}
                  </span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '6px', fontSize: '0.75rem', color: '#94a3b8' }}>
                  <span>{p.platform}</span>
                  <span>Scope v{p.scope_version}</span>
                </div>
              </div>
            );
          })}
          {programs.length === 0 && !loading && (
            <div style={{ textAlign: 'center', color: '#64748b', marginTop: '40px', fontSize: '0.85rem' }}>
              No bug bounty programs configured.
            </div>
          )}
        </div>
      </div>

      {/* Right Content Area: Program Workspace */}
      <div className="glass-panel" style={{ flex: 1, display: 'flex', flexDirection: 'column', height: '100%', overflow: 'hidden' }}>
        {selectedProgram ? (
          <>
            {/* Header / Health strip */}
            <div style={{ borderBottom: '1px solid rgba(255, 255, 255, 0.08)', paddingBottom: '12px', marginBottom: '14px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div>
                  <h1 style={{ fontSize: '1.25rem', fontWeight: 600, margin: '0 0 4px 0', color: '#f8fafc' }}>
                    {selectedProgram.name}
                  </h1>
                  <div style={{ display: 'flex', gap: '12px', fontSize: '0.8rem', color: '#94a3b8' }}>
                    <span>Platform: <strong style={{ color: '#e2e8f0' }}>{selectedProgram.platform}</strong></span>
                    <span>Org: <strong style={{ color: '#e2e8f0' }}>{selectedProgram.organization || 'N/A'}</strong></span>
                    <span>Scope Version: <strong style={{ color: '#60a5fa' }}>v{selectedProgram.scope_version}</strong></span>
                    <span>Policy: <strong style={{ color: selectedProgram.policy_status === 'ACTIVE' ? '#4ade80' : '#fbbf24' }}>{selectedProgram.policy_status}</strong></span>
                  </div>
                </div>
                {health && (
                  <div style={{ display: 'flex', gap: '10px' }}>
                    <div className="card" style={{ padding: '6px 12px', background: 'rgba(59, 130, 246, 0.08)', border: '1px solid rgba(59, 130, 246, 0.2)' }}>
                      <div className="text-xs" style={{ color: '#94a3b8' }}>HEALTH SCORE</div>
                      <div style={{ fontWeight: 700, fontSize: '1.1rem', color: health.health_score > 70 ? '#4ade80' : '#fbbf24' }}>
                        {health.health_score?.toFixed(0) || 100}%
                      </div>
                    </div>
                    <div className="card" style={{ padding: '6px 12px', background: 'rgba(59, 130, 246, 0.08)', border: '1px solid rgba(59, 130, 246, 0.2)' }}>
                      <div className="text-xs" style={{ color: '#94a3b8' }}>COVERAGE</div>
                      <div style={{ fontWeight: 700, fontSize: '1.1rem', color: '#38bdf8' }}>
                        {coverage?.coverage_percentage?.toFixed(1) || '0.0'}%
                      </div>
                    </div>
                  </div>
                )}
              </div>

              {/* Subtabs */}
              <div style={{ display: 'flex', gap: '8px', marginTop: '14px' }}>
                <button
                  className={`btn ${activeTab === 'scope' ? 'btn-primary' : 'btn-secondary'}`}
                  style={{ padding: '4px 12px', fontSize: '0.8rem' }}
                  onClick={() => setActiveTab('scope')}
                >
                  <Shield size={14} /> Scope Rules ({scopeRules.length})
                </button>
                <button
                  className={`btn ${activeTab === 'coverage' ? 'btn-primary' : 'btn-secondary'}`}
                  style={{ padding: '4px 12px', fontSize: '0.8rem' }}
                  onClick={() => setActiveTab('coverage')}
                >
                  <Activity size={14} /> Attack Surface Coverage
                </button>
                <button
                  className={`btn ${activeTab === 'diff' ? 'btn-primary' : 'btn-secondary'}`}
                  style={{ padding: '4px 12px', fontSize: '0.8rem' }}
                  onClick={() => setActiveTab('diff')}
                >
                  <GitCompare size={14} /> Scope Version Diff
                </button>
              </div>
            </div>

            {/* Tab: Scope Rules */}
            {activeTab === 'scope' && (
              <div style={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '10px' }}>
                  <span className="text-xs" style={{ color: '#94a3b8' }}>Target boundaries and rules of engagement</span>
                  <button
                    className="btn btn-primary"
                    style={{ padding: '4px 8px', fontSize: '0.75rem' }}
                    onClick={() => setShowAddRuleModal(true)}
                  >
                    <Plus size={14} /> Add Target Rule
                  </button>
                </div>
                <div style={{ flex: 1, overflowY: 'auto' }}>
                  <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.8rem' }}>
                    <thead>
                      <tr style={{ borderBottom: '1px solid rgba(255, 255, 255, 0.1)', color: '#94a3b8', textAlign: 'left' }}>
                        <th style={{ padding: '8px' }}>Target Pattern</th>
                        <th style={{ padding: '8px' }}>Type</th>
                        <th style={{ padding: '8px' }}>Classification</th>
                        <th style={{ padding: '8px' }}>Max Severity</th>
                      </tr>
                    </thead>
                    <tbody>
                      {scopeRules.map((rule) => {
                        const isInScope = rule.classification === 'IN_SCOPE';
                        return (
                          <tr key={rule.id} style={{ borderBottom: '1px solid rgba(255, 255, 255, 0.05)' }}>
                            <td style={{ padding: '8px', fontWeight: 600, color: '#f1f5f9' }}>{rule.target_pattern}</td>
                            <td style={{ padding: '8px', color: '#94a3b8' }}>{rule.target_type}</td>
                            <td style={{ padding: '8px' }}>
                              <span className={`badge ${isInScope ? 'badge-success' : 'badge-danger'}`} style={{ fontSize: '0.7rem' }}>
                                {rule.classification}
                              </span>
                            </td>
                            <td style={{ padding: '8px', color: '#ef4444', fontWeight: 600 }}>{rule.max_severity || 'CRITICAL'}</td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                  {scopeRules.length === 0 && (
                    <div style={{ textAlign: 'center', color: '#64748b', marginTop: '30px' }}>
                      No scope rules defined yet. Add wildcard domains, CIDRs, or URL targets.
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Tab: Attack Surface Coverage */}
            {activeTab === 'coverage' && coverage && (
              <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '16px' }}>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '12px' }}>
                  <div className="card" style={{ padding: '12px', background: 'rgba(255, 255, 255, 0.03)' }}>
                    <div className="text-xs" style={{ color: '#94a3b8' }}>IN-SCOPE TARGETS</div>
                    <div style={{ fontSize: '1.4rem', fontWeight: 700, color: '#f8fafc' }}>{coverage.total_in_scope_targets}</div>
                  </div>
                  <div className="card" style={{ padding: '12px', background: 'rgba(255, 255, 255, 0.03)' }}>
                    <div className="text-xs" style={{ color: '#94a3b8' }}>TESTED TARGETS</div>
                    <div style={{ fontSize: '1.4rem', fontWeight: 700, color: '#4ade80' }}>{coverage.tested_targets}</div>
                  </div>
                  <div className="card" style={{ padding: '12px', background: 'rgba(255, 255, 255, 0.03)' }}>
                    <div className="text-xs" style={{ color: '#94a3b8' }}>UNTESTED GAPS</div>
                    <div style={{ fontSize: '1.4rem', fontWeight: 700, color: '#fbbf24' }}>{coverage.untested_targets}</div>
                  </div>
                  <div className="card" style={{ padding: '12px', background: 'rgba(255, 255, 255, 0.03)' }}>
                    <div className="text-xs" style={{ color: '#94a3b8' }}>OPEN FINDINGS</div>
                    <div style={{ fontSize: '1.4rem', fontWeight: 700, color: '#ef4444' }}>{coverage.open_findings_count}</div>
                  </div>
                </div>

                <div className="card" style={{ padding: '16px', background: 'rgba(255, 255, 255, 0.02)' }}>
                  <h3 style={{ fontSize: '0.9rem', fontWeight: 600, margin: '0 0 8px 0', color: '#e2e8f0' }}>
                    Coverage Progress: {coverage.coverage_percentage?.toFixed(1)}%
                  </h3>
                  <div style={{ height: '8px', width: '100%', background: 'rgba(255, 255, 255, 0.1)', borderRadius: '4px', overflow: 'hidden' }}>
                    <div style={{ height: '100%', width: `${coverage.coverage_percentage || 0}%`, background: '#3b82f6', borderRadius: '4px' }} />
                  </div>
                  <p className="text-xs" style={{ color: '#94a3b8', marginTop: '10px' }}>
                    {coverage.untested_targets > 0
                      ? `${coverage.untested_targets} targets remain untested or have not been assessed within the freshness SLA threshold.`
                      : 'All known in-scope assets have verified assessment coverage.'}
                  </p>
                </div>
              </div>
            )}

            {/* Tab: Scope Diff */}
            {activeTab === 'diff' && (
              <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '14px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                  <span className="text-xs" style={{ color: '#94a3b8' }}>Compare From Version:</span>
                  <input
                    type="number"
                    className="input-field"
                    style={{ width: '60px', padding: '4px' }}
                    value={diffFromVer}
                    onChange={(e) => setDiffFromVer(parseInt(e.target.value) || 1)}
                  />
                  <span className="text-xs" style={{ color: '#94a3b8' }}>To Version:</span>
                  <input
                    type="number"
                    className="input-field"
                    style={{ width: '60px', padding: '4px' }}
                    value={diffToVer}
                    onChange={(e) => setDiffToVer(parseInt(e.target.value) || 1)}
                  />
                  <button className="btn btn-secondary" style={{ padding: '4px 10px', fontSize: '0.8rem' }} onClick={handleFetchDiff}>
                    <GitCompare size={14} /> Calculate Diff
                  </button>
                </div>

                {scopeDiff && (
                  <div className="card" style={{ padding: '16px', background: 'rgba(255, 255, 255, 0.02)' }}>
                    <h3 style={{ fontSize: '0.9rem', fontWeight: 600, color: '#f8fafc', marginBottom: '8px' }}>
                      Diff: v{scopeDiff.from_version} → v{scopeDiff.to_version}
                    </h3>
                    <div style={{ display: 'flex', gap: '16px', fontSize: '0.8rem', color: '#94a3b8' }}>
                      <span>Added Rules: <strong style={{ color: '#4ade80' }}>{scopeDiff.added?.length || 0}</strong></span>
                      <span>Removed Rules: <strong style={{ color: '#ef4444' }}>{scopeDiff.removed?.length || 0}</strong></span>
                      <span>Impacted Assets: <strong style={{ color: '#38bdf8' }}>{scopeDiff.impacted_asset_ids?.length || 0}</strong></span>
                      <span>Impacted Findings: <strong style={{ color: '#fbbf24' }}>{scopeDiff.impacted_finding_ids?.length || 0}</strong></span>
                    </div>
                  </div>
                )}
              </div>
            )}
          </>
        ) : (
          <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%', color: '#64748b' }}>
            Select or create a program from the left sidebar.
          </div>
        )}
      </div>

      {/* Modal: Create Program */}
      {showCreateProgramModal && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.7)', display: 'flex', justifyContent: 'center', alignItems: 'center', zIndex: 100 }}>
          <form onSubmit={handleCreateProgram} className="glass-panel" style={{ width: '400px', background: '#0d1322', padding: '20px' }}>
            <h3 style={{ margin: '0 0 14px 0', fontSize: '1.1rem' }}>Create Bug Bounty Program</h3>
            <div style={{ marginBottom: '10px' }}>
              <label className="text-xs" style={{ color: '#94a3b8' }}>Program Name</label>
              <input
                className="input-field"
                style={{ width: '100%' }}
                placeholder="e.g. Acme Corp VDP"
                value={progName}
                onChange={(e) => setProgName(e.target.value)}
                required
              />
            </div>
            <div style={{ marginBottom: '10px' }}>
              <label className="text-xs" style={{ color: '#94a3b8' }}>Platform</label>
              <select className="input-field" style={{ width: '100%' }} value={progPlatform} onChange={(e) => setProgPlatform(e.target.value)}>
                <option value="HackerOne">HackerOne</option>
                <option value="Bugcrowd">Bugcrowd</option>
                <option value="Intigriti">Intigriti</option>
                <option value="Direct / Private">Direct / Private VDP</option>
              </select>
            </div>
            <div style={{ marginBottom: '10px' }}>
              <label className="text-xs" style={{ color: '#94a3b8' }}>Organization</label>
              <input
                className="input-field"
                style={{ width: '100%' }}
                placeholder="e.g. Acme Inc"
                value={progOrg}
                onChange={(e) => setProgOrg(e.target.value)}
              />
            </div>
            <div style={{ marginBottom: '14px' }}>
              <label className="text-xs" style={{ color: '#94a3b8' }}>Description</label>
              <textarea
                className="input-field"
                style={{ width: '100%', height: '60px' }}
                placeholder="Brief description of program engagement..."
                value={progDesc}
                onChange={(e) => setProgDesc(e.target.value)}
              />
            </div>
            <div style={{ display: 'flex', gap: '8px', justifyContent: 'flex-end' }}>
              <button type="button" className="btn btn-secondary" onClick={() => setShowCreateProgramModal(false)}>
                Cancel
              </button>
              <button type="submit" className="btn btn-primary">
                Create Program
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Modal: Add Scope Rule */}
      {showAddRuleModal && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.7)', display: 'flex', justifyContent: 'center', alignItems: 'center', zIndex: 100 }}>
          <form onSubmit={handleAddScopeRule} className="glass-panel" style={{ width: '400px', background: '#0d1322', padding: '20px' }}>
            <h3 style={{ margin: '0 0 14px 0', fontSize: '1.1rem' }}>Add Scope Rule</h3>
            <div style={{ marginBottom: '10px' }}>
              <label className="text-xs" style={{ color: '#94a3b8' }}>Target Pattern</label>
              <input
                className="input-field"
                style={{ width: '100%' }}
                placeholder="e.g. *.example.com, 10.0.0.0/24, api.corp.com"
                value={rulePattern}
                onChange={(e) => setRulePattern(e.target.value)}
                required
              />
            </div>
            <div style={{ marginBottom: '10px' }}>
              <label className="text-xs" style={{ color: '#94a3b8' }}>Target Type</label>
              <select className="input-field" style={{ width: '100%' }} value={ruleType} onChange={(e) => setRuleType(e.target.value)}>
                <option value="WILDCARD">Wildcard Domain (*.example.com)</option>
                <option value="DOMAIN">Exact Domain (example.com)</option>
                <option value="CIDR">CIDR Subnet (192.168.1.0/24)</option>
                <option value="IP">Exact IP (1.2.3.4)</option>
                <option value="URL">Full URL / Path</option>
              </select>
            </div>
            <div style={{ marginBottom: '10px' }}>
              <label className="text-xs" style={{ color: '#94a3b8' }}>Classification</label>
              <select className="input-field" style={{ width: '100%' }} value={ruleClassification} onChange={(e) => setRuleClassification(e.target.value)}>
                <option value="IN_SCOPE">IN_SCOPE</option>
                <option value="OUT_OF_SCOPE">OUT_OF_SCOPE</option>
                <option value="CONDITIONAL">CONDITIONAL</option>
              </select>
            </div>
            <div style={{ display: 'flex', gap: '8px', justifyContent: 'flex-end', marginTop: '14px' }}>
              <button type="button" className="btn btn-secondary" onClick={() => setShowAddRuleModal(false)}>
                Cancel
              </button>
              <button type="submit" className="btn btn-primary">
                Add Rule
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
