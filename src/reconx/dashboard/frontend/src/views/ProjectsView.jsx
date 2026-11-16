import React, { useState, useEffect } from 'react';
import { 
  FolderPlus, 
  CheckCircle, 
  Shield, 
  ShieldCheck, 
  ShieldAlert, 
  HelpCircle, 
  Trash2, 
  ArrowRight, 
  Crosshair, 
  Sliders, 
  CheckSquare, 
  XSquare, 
  Play 
} from 'lucide-react';
import { apiFetch } from '../api/client';

export default function ProjectsView({ activeProjectId, onSelectProject }) {
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [name, setName] = useState('');
  const [desc, setDesc] = useState('');
  const [slug, setSlug] = useState('');
  
  // Selected project details
  const [activeTab, setActiveTab] = useState('targets'); // 'targets' | 'scope' | 'evaluator'
  const [targets, setTargets] = useState([]);
  const [scopeRules, setScopeRules] = useState([]);
  
  // New target form
  const [targetInput, setTargetInput] = useState('');
  const [targetType, setTargetType] = useState('');
  
  // New scope rule form
  const [rulePattern, setRulePattern] = useState('');
  const [ruleType, setRuleType] = useState('INCLUDE');
  const [ruleResourceType, setRuleResourceType] = useState('DOMAIN');
  const [ruleDesc, setRuleDesc] = useState('');

  // Scope evaluator form
  const [evalInput, setEvalInput] = useState('');
  const [evalResult, setEvalResult] = useState(null);
  const [evaluating, setEvaluating] = useState(false);

  const fetchProjects = async () => {
    try {
      const res = await apiFetch('/api/v1/projects');
      if (res.ok) {
        const data = await res.json();
        setProjects(data);
        if (!activeProjectId && data.length > 0) {
          onSelectProject(data[0].id);
        }
      }
    } catch (e) {
      console.error("Failed to fetch projects", e);
    } finally {
      setLoading(false);
    }
  };

  const fetchTargets = async (projId) => {
    if (!projId) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${projId}/targets`);
      if (res.ok) {
        setTargets(await res.json());
      }
    } catch (e) {
      console.error("Failed to fetch targets", e);
    }
  };

  const fetchScopeRules = async (projId) => {
    if (!projId) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${projId}/scope`);
      if (res.ok) {
        setScopeRules(await res.json());
      }
    } catch (e) {
      console.error("Failed to fetch scope rules", e);
    }
  };

  useEffect(() => {
    fetchProjects();
  }, []);

  useEffect(() => {
    if (activeProjectId) {
      fetchTargets(activeProjectId);
      fetchScopeRules(activeProjectId);
      setEvalResult(null);
    }
  }, [activeProjectId]);

  const handleCreateProject = async (e) => {
    e.preventDefault();
    if (!name.trim()) return;
    try {
      const res = await apiFetch('/api/v1/projects', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          name: name.trim(), 
          description: desc.trim() || undefined,
          slug: slug.trim() || undefined
        }),
      });
      if (res.ok) {
        const newProj = await res.json();
        setName('');
        setDesc('');
        setSlug('');
        await fetchProjects();
        onSelectProject(newProj.id);
      }
    } catch (e) {
      alert("Error creating project: " + e.message);
    }
  };

  const handleAddTarget = async (e) => {
    e.preventDefault();
    if (!targetInput.trim() || !activeProjectId) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProjectId}/targets`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          target: targetInput.trim(),
          target_type: targetType || undefined,
          in_scope: true,
        }),
      });
      if (res.ok) {
        setTargetInput('');
        setTargetType('');
        await fetchTargets(activeProjectId);
        await fetchScopeRules(activeProjectId);
      } else {
        const err = await res.json();
        alert(err.detail?.message || err.detail || "Validation error adding target");
      }
    } catch (e) {
      alert("Error adding target: " + e.message);
    }
  };

  const handleRemoveTarget = async (targetId) => {
    if (!confirm("Remove this target?")) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProjectId}/targets/${targetId}`, {
        method: 'DELETE'
      });
      if (res.ok) {
        fetchTargets(activeProjectId);
      }
    } catch (e) {
      alert("Failed to remove target: " + e.message);
    }
  };

  const handleAddScopeRule = async (e) => {
    e.preventDefault();
    if (!rulePattern.trim() || !activeProjectId) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProjectId}/scope`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          rule_type: ruleType,
          pattern: rulePattern.trim(),
          resource_type: ruleResourceType,
          description: ruleDesc.trim() || undefined,
        }),
      });
      if (res.ok) {
        setRulePattern('');
        setRuleDesc('');
        fetchScopeRules(activeProjectId);
      } else {
        const err = await res.json();
        alert(err.detail?.message || err.detail || "Error adding scope rule");
      }
    } catch (e) {
      alert("Error adding scope rule: " + e.message);
    }
  };

  const handleRemoveScopeRule = async (ruleId) => {
    if (!confirm("Delete this scope rule? Project assets will be automatically re-evaluated.")) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProjectId}/scope/${ruleId}`, {
        method: 'DELETE'
      });
      if (res.ok) {
        fetchScopeRules(activeProjectId);
      }
    } catch (e) {
      alert("Failed to remove scope rule: " + e.message);
    }
  };

  const handleEvaluateTarget = async (e) => {
    e.preventDefault();
    if (!evalInput.trim() || !activeProjectId) return;
    setEvaluating(true);
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProjectId}/scope/evaluate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ target: evalInput.trim() }),
      });
      if (res.ok) {
        setEvalResult(await res.json());
      } else {
        const err = await res.json();
        alert(err.detail?.message || err.detail || "Scope evaluation error");
      }
    } catch (e) {
      alert("Evaluation failed: " + e.message);
    } finally {
      setEvaluating(false);
    }
  };

  const activeProject = projects.find(p => p.id === activeProjectId);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <h2>Project & Scope Authorization Control</h2>
          <p className="text-sm">Manage authorized security boundaries, scope exclusion rules, and target ledgers.</p>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '24px' }}>
        {/* Create Project Card */}
        <div className="glass-panel" style={{ padding: '20px' }}>
          <h3 style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '16px' }}>
            <FolderPlus size={20} color="#3b82f6" /> New Assessment Project
          </h3>
          <form onSubmit={handleCreateProject} style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            <input
              className="input-field"
              placeholder="Project Name (e.g., Example Corp Pentest)"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
            />
            <input
              className="input-field"
              placeholder="Custom slug (optional, e.g., example-corp)"
              value={slug}
              onChange={(e) => setSlug(e.target.value)}
            />
            <textarea
              className="input-field"
              placeholder="Description, rules of engagement, client scope..."
              value={desc}
              onChange={(e) => setDesc(e.target.value)}
              rows={2}
            />
            <button type="submit" className="btn btn-primary" style={{ alignSelf: 'flex-start' }}>
              Create Project
            </button>
          </form>
        </div>

        {/* Selected Project Quick Summary */}
        <div className="glass-panel" style={{ padding: '20px' }}>
          <h3 style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '16px' }}>
            <Shield size={20} color="#10b981" /> Active Project Overview
          </h3>
          {activeProject ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              <div><strong style={{ color: 'white' }}>{activeProject.name}</strong> <span className="badge badge-info">{activeProject.slug || 'no-slug'}</span></div>
              <p className="text-sm" style={{ margin: 0 }}>{activeProject.description || 'No description provided.'}</p>
              <div style={{ display: 'flex', gap: '16px', marginTop: '10px' }}>
                <span className="text-sm"><strong>Targets:</strong> {targets.length}</span>
                <span className="text-sm"><strong>Scope Rules:</strong> {scopeRules.length}</span>
                <span className="text-sm"><strong>Status:</strong> <span className="badge badge-success">{activeProject.status}</span></span>
              </div>
            </div>
          ) : (
            <p className="text-sm">Select or create a project below to manage its scope and targets.</p>
          )}
        </div>
      </div>

      {/* Projects List */}
      <div className="glass-panel" style={{ padding: '20px' }}>
        <h3 style={{ marginBottom: '16px' }}>Registered Projects</h3>
        {projects.length === 0 ? (
          <p className="text-sm">No projects found. Create your first project above to begin.</p>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>Active</th>
                <th>Name</th>
                <th>Slug</th>
                <th>Status</th>
                <th>Created</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {projects.map((p) => {
                const isActive = p.id === activeProjectId;
                return (
                  <tr key={p.id} style={{ background: isActive ? 'rgba(59, 130, 246, 0.08)' : 'transparent' }}>
                    <td>
                      {isActive ? (
                        <CheckCircle size={18} color="#3b82f6" />
                      ) : (
                        <button
                          className="btn btn-secondary"
                          style={{ padding: '4px 8px', fontSize: '0.75rem' }}
                          onClick={() => onSelectProject(p.id)}
                        >
                          Select
                        </button>
                      )}
                    </td>
                    <td style={{ fontWeight: 'bold' }}>{p.name}</td>
                    <td className="text-sm">{p.slug || '—'}</td>
                    <td>
                      <span className="badge badge-success">{p.status}</span>
                    </td>
                    <td className="text-sm">{p.created_at ? p.created_at.slice(0, 10) : '—'}</td>
                    <td>
                      <button
                        className="btn btn-secondary"
                        style={{ padding: '4px 8px', fontSize: '0.75rem', display: 'inline-flex', alignItems: 'center', gap: '4px' }}
                        onClick={() => onSelectProject(p.id)}
                      >
                        Manage Scope <ArrowRight size={14} />
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>

      {/* Active Project Management Tabs */}
      {activeProjectId && (
        <div className="glass-panel" style={{ padding: '20px' }}>
          <div style={{ display: 'flex', gap: '12px', borderBottom: '1px solid rgba(255,255,255,0.1)', paddingBottom: '12px', marginBottom: '20px' }}>
            <button 
              className={`btn ${activeTab === 'targets' ? 'btn-primary' : 'btn-secondary'}`}
              onClick={() => setActiveTab('targets')}
              style={{ display: 'flex', alignItems: 'center', gap: '6px' }}
            >
              <Crosshair size={16} /> Targets ({targets.length})
            </button>
            <button 
              className={`btn ${activeTab === 'scope' ? 'btn-primary' : 'btn-secondary'}`}
              onClick={() => setActiveTab('scope')}
              style={{ display: 'flex', alignItems: 'center', gap: '6px' }}
            >
              <Sliders size={16} /> Scope Rules ({scopeRules.length})
            </button>
            <button 
              className={`btn ${activeTab === 'evaluator' ? 'btn-primary' : 'btn-secondary'}`}
              onClick={() => setActiveTab('evaluator')}
              style={{ display: 'flex', alignItems: 'center', gap: '6px' }}
            >
              <Play size={16} /> Scope Evaluator
            </button>
          </div>

          {/* TAB 1: TARGETS */}
          {activeTab === 'targets' && (
            <div>
              <form onSubmit={handleAddTarget} style={{ display: 'flex', gap: '12px', marginBottom: '20px', alignItems: 'center' }}>
                <input
                  className="input-field"
                  style={{ flex: 1 }}
                  placeholder="Target domain, IP, CIDR, or URL (e.g., example.com, 192.168.1.0/24)"
                  value={targetInput}
                  onChange={(e) => setTargetInput(e.target.value)}
                  required
                />
                <select 
                  className="input-field" 
                  style={{ width: '160px' }}
                  value={targetType}
                  onChange={(e) => setTargetType(e.target.value)}
                >
                  <option value="">Auto Detect Type</option>
                  <option value="domain">Domain</option>
                  <option value="subdomain">Subdomain</option>
                  <option value="url">URL</option>
                  <option value="ip">IP Address</option>
                  <option value="cidr">CIDR</option>
                </select>
                <button type="submit" className="btn btn-primary">
                  Add Target
                </button>
              </form>

              {targets.length === 0 ? (
                <p className="text-sm">No targets configured for this project. Add one above.</p>
              ) : (
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Target</th>
                      <th>Type</th>
                      <th>Canonical / Normalized</th>
                      <th>Scope</th>
                      <th>Created</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {targets.map((t) => (
                      <tr key={t.id}>
                        <td style={{ fontWeight: '600' }}>{t.target}</td>
                        <td><span className="badge badge-info">{t.target_type}</span></td>
                        <td className="text-sm" style={{ color: '#94a3b8' }}>{t.normalized_value}</td>
                        <td>
                          <span className={t.in_scope ? "badge badge-success" : "badge badge-danger"}>
                            {t.in_scope ? "In Scope" : "Out of Scope"}
                          </span>
                        </td>
                        <td className="text-sm">{t.created_at ? t.created_at.slice(0, 10) : '—'}</td>
                        <td>
                          <button 
                            className="btn btn-secondary" 
                            style={{ padding: '4px 8px', color: '#ef4444' }}
                            onClick={() => handleRemoveTarget(t.id)}
                          >
                            <Trash2 size={14} />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          )}

          {/* TAB 2: SCOPE RULES */}
          {activeTab === 'scope' && (
            <div>
              <form onSubmit={handleAddScopeRule} style={{ display: 'flex', gap: '12px', marginBottom: '20px', flexWrap: 'wrap', alignItems: 'center' }}>
                <select 
                  className="input-field" 
                  style={{ width: '140px' }}
                  value={ruleType}
                  onChange={(e) => setRuleType(e.target.value)}
                >
                  <option value="INCLUDE">INCLUDE</option>
                  <option value="EXCLUDE">EXCLUDE</option>
                </select>
                <input
                  className="input-field"
                  style={{ flex: 1, minWidth: '220px' }}
                  placeholder="Scope pattern (e.g., *.example.com, admin.example.com)"
                  value={rulePattern}
                  onChange={(e) => setRulePattern(e.target.value)}
                  required
                />
                <input
                  className="input-field"
                  style={{ flex: 1, minWidth: '180px' }}
                  placeholder="Rationale / Description (optional)"
                  value={ruleDesc}
                  onChange={(e) => setRuleDesc(e.target.value)}
                />
                <button type="submit" className="btn btn-primary">
                  Add Scope Rule
                </button>
              </form>

              {scopeRules.length === 0 ? (
                <p className="text-sm">No explicit scope rules added yet. Targets marked in-scope will govern default boundaries.</p>
              ) : (
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Rule Type</th>
                      <th>Pattern</th>
                      <th>Normalized Pattern</th>
                      <th>Resource Type</th>
                      <th>Description</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {scopeRules.map((r) => (
                      <tr key={r.id}>
                        <td>
                          {r.rule_type === 'INCLUDE' ? (
                            <span className="badge badge-success" style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
                              <CheckSquare size={12} /> INCLUDE
                            </span>
                          ) : (
                            <span className="badge badge-danger" style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
                              <XSquare size={12} /> EXCLUDE
                            </span>
                          )}
                        </td>
                        <td style={{ fontWeight: '600' }}>{r.pattern}</td>
                        <td className="text-sm" style={{ color: '#94a3b8' }}>{r.normalized_pattern}</td>
                        <td><span className="badge badge-info">{r.resource_type}</span></td>
                        <td className="text-sm">{r.description || '—'}</td>
                        <td>
                          <button 
                            className="btn btn-secondary" 
                            style={{ padding: '4px 8px', color: '#ef4444' }}
                            onClick={() => handleRemoveScopeRule(r.id)}
                          >
                            <Trash2 size={14} />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          )}

          {/* TAB 3: LIVE SCOPE EVALUATOR */}
          {activeTab === 'evaluator' && (
            <div>
              <p className="text-sm" style={{ marginBottom: '16px' }}>
                Test any candidate domain, subdomain, IP, or URL against this project's active scope boundaries (Precedence: <code>EXCLUDE &gt; INCLUDE</code>).
              </p>
              <form onSubmit={handleEvaluateTarget} style={{ display: 'flex', gap: '12px', marginBottom: '20px' }}>
                <input
                  className="input-field"
                  style={{ flex: 1 }}
                  placeholder="Enter target string (e.g. api.targetbounty.com, admin.targetbounty.com, evil-targetbounty.com)"
                  value={evalInput}
                  onChange={(e) => setEvalInput(e.target.value)}
                  required
                />
                <button type="submit" className="btn btn-primary" disabled={evaluating}>
                  {evaluating ? "Evaluating..." : "Evaluate Scope"}
                </button>
              </form>

              {evalResult && (
                <div style={{
                  padding: '20px',
                  borderRadius: '8px',
                  border: evalResult.status === 'IN_SCOPE' 
                    ? '1px solid rgba(16, 185, 129, 0.4)' 
                    : evalResult.status === 'OUT_OF_SCOPE'
                      ? '1px solid rgba(239, 68, 68, 0.4)'
                      : '1px solid rgba(234, 179, 8, 0.4)',
                  background: evalResult.status === 'IN_SCOPE'
                    ? 'rgba(16, 185, 129, 0.08)'
                    : evalResult.status === 'OUT_OF_SCOPE'
                      ? 'rgba(239, 68, 68, 0.08)'
                      : 'rgba(234, 179, 8, 0.08)',
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '12px' }}>
                    {evalResult.status === 'IN_SCOPE' && <ShieldCheck size={24} color="#10b981" />}
                    {evalResult.status === 'OUT_OF_SCOPE' && <ShieldAlert size={24} color="#ef4444" />}
                    {evalResult.status === 'UNKNOWN' && <HelpCircle size={24} color="#eab308" />}
                    <h3 style={{ margin: 0 }}>
                      Decision: <span style={{
                        color: evalResult.status === 'IN_SCOPE' ? '#10b981' : evalResult.status === 'OUT_OF_SCOPE' ? '#ef4444' : '#eab308'
                      }}>{evalResult.status}</span>
                    </h3>
                  </div>

                  <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', fontSize: '0.875rem' }}>
                    <div><strong>Target:</strong> {evalResult.target}</div>
                    <div><strong>Normalized:</strong> {evalResult.normalized_target} ({evalResult.target_type})</div>
                    <div><strong>Matched Rule:</strong> {evalResult.matched_rule_pattern || 'None'}</div>
                    <div><strong>Reason:</strong> {evalResult.reason}</div>
                    <div style={{ marginTop: '8px', fontWeight: 'bold' }}>
                      Operational Action: {evalResult.status === 'IN_SCOPE' 
                        ? <span style={{ color: '#10b981' }}>AUTHORIZED — Active reconnaissance and testing permitted</span>
                        : <span style={{ color: '#ef4444' }}>BLOCKED — Do not execute active security operations</span>
                      }
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
