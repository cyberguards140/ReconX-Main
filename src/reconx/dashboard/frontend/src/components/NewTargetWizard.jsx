import React, { useState } from 'react';
import { 
  Plus, 
  Check, 
  ArrowRight, 
  ArrowLeft, 
  ShieldCheck, 
  Target, 
  Play, 
  X, 
  AlertTriangle 
} from 'lucide-react';
import { apiFetch } from '../api/client';

export default function NewTargetWizard({
  isOpen,
  onClose,
  projects = [],
  activeProjectId,
  onProjectCreated,
  onAssessmentLaunched,
}) {
  const [step, setStep] = useState(1); // 1: Project, 2: Scope & Auth, 3: Target, 4: Profile, 5: Launch
  const [selectedProjId, setSelectedProjId] = useState(activeProjectId || (projects[0]?.id || ''));
  const [newProjectName, setNewProjectName] = useState('');
  const [isCreatingNewProj, setIsCreatingNewProj] = useState(false);

  // Scope & Auth State
  const [authorizedChecked, setAuthorizedChecked] = useState(false);
  const [scopeRulePattern, setScopeRulePattern] = useState('');

  // Target State
  const [targetValue, setTargetValue] = useState('');
  const [targetType, setTargetType] = useState('domain'); // domain, url, ip

  // Profile State
  const [profile, setProfile] = useState('basic'); // passive, basic, deep, web
  const [isDryRun, setIsDryRun] = useState(false);

  // Submission Status
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  if (!isOpen) return null;

  const handleCreateProject = async () => {
    if (!newProjectName.trim()) return;
    setLoading(true);
    setError('');
    try {
      const res = await apiFetch('/api/v1/projects', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: newProjectName.trim(), description: 'Created via New Target Wizard' }),
      });
      if (res.ok) {
        const created = await res.json();
        onProjectCreated(created);
        setSelectedProjId(created.id);
        setIsCreatingNewProj(false);
        setStep(2);
      } else {
        const err = await res.json().catch(() => ({ detail: 'Failed to create project' }));
        setError(err.detail || 'Failed to create project');
      }
    } catch (e) {
      setError(e.message || 'Project creation failed');
    } finally {
      setLoading(false);
    }
  };

  const handleAddTargetAndLaunch = async () => {
    setLoading(true);
    setError('');
    try {
      // 1. Ingest target
      const targetRes = await apiFetch(`/api/v1/projects/${selectedProjId}/targets`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          target: targetValue.trim(),
          value: targetValue.trim(),
          target_type: targetType,
          in_scope: true,
          is_scope_rule: false,
        }),
      });

      if (!targetRes.ok) {
        const err = await targetRes.json().catch(() => ({ detail: 'Failed to ingest target' }));
        throw new Error(err.detail || 'Target ingestion failed (check SSRF / scope constraints)');
      }

      const targetData = await targetRes.json();

      // 2. Launch assessment scan
      const scanRes = await apiFetch('/api/v1/scans', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          project_id: selectedProjId,
          target_ids: [targetData.id],
          profile: profile,
        }),
      });

      if (!scanRes.ok) {
        const err = await scanRes.json().catch(() => ({ detail: 'Failed to launch scan' }));
        throw new Error(err.detail || 'Assessment scan dispatch failed');
      }

      const scanData = await scanRes.json();
      onAssessmentLaunched(scanData);
      onClose();
    } catch (e) {
      setError(e.message || 'Launch failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{
      position: 'fixed',
      top: 0, left: 0, right: 0, bottom: 0,
      background: 'rgba(0, 0, 0, 0.8)',
      backdropFilter: 'blur(8px)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      zIndex: 2200,
    }}>
      <div className="glass-panel" style={{ width: '560px', borderRadius: '12px', padding: '24px', display: 'flex', flexDirection: 'column', gap: '20px' }}>
        {/* Wizard Header */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Target size={20} color="#3b82f6" />
              <h3 style={{ margin: 0, fontSize: '1.15rem' }}>New Target Wizard (Workflow A)</h3>
            </div>
            <span className="text-xs" style={{ color: '#94a3b8' }}>
              Guided security onboarding from project to active assessment
            </span>
          </div>
          <button className="btn btn-ghost" onClick={onClose} style={{ padding: '4px' }}>
            <X size={16} />
          </button>
        </div>

        {/* Step Indicator */}
        <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid rgba(255,255,255,0.08)', paddingBottom: '12px' }}>
          {[
            { num: 1, label: 'Project' },
            { num: 2, label: 'Scope & Auth' },
            { num: 3, label: 'Target' },
            { num: 4, label: 'Profile' },
          ].map((s) => (
            <div key={s.num} style={{ display: 'flex', alignItems: 'center', gap: '6px', opacity: step >= s.num ? 1 : 0.4 }}>
              <span style={{
                width: '22px',
                height: '22px',
                borderRadius: '50%',
                background: step === s.num ? '#3b82f6' : (step > s.num ? '#10b981' : 'rgba(255,255,255,0.1)'),
                color: 'white',
                fontSize: '0.75rem',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontWeight: 'bold',
              }}>
                {step > s.num ? <Check size={12} /> : s.num}
              </span>
              <span style={{ fontSize: '0.78rem', color: step === s.num ? '#60a5fa' : '#94a3b8' }}>{s.label}</span>
            </div>
          ))}
        </div>

        {error && (
          <div style={{
            background: 'rgba(239, 68, 68, 0.15)',
            border: '1px solid rgba(239, 68, 68, 0.3)',
            borderRadius: '6px',
            padding: '10px 14px',
            color: '#f87171',
            fontSize: '0.8rem',
          }}>
            {error}
          </div>
        )}

        {/* Step 1: Project Selection */}
        {step === 1 && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
            <div style={{ fontSize: '0.875rem', color: '#f1f5f9', fontWeight: 500 }}>
              Step 1: Select or create target project
            </div>

            {!isCreatingNewProj ? (
              <div>
                <label className="text-xs" style={{ display: 'block', marginBottom: '6px', color: '#94a3b8' }}>Existing Projects</label>
                <select
                  className="input-field"
                  style={{ width: '100%' }}
                  value={selectedProjId}
                  onChange={(e) => setSelectedProjId(e.target.value)}
                >
                  {projects.map((p) => (
                    <option key={p.id} value={p.id}>{p.name}</option>
                  ))}
                </select>

                <div style={{ marginTop: '12px', textAlign: 'right' }}>
                  <button 
                    type="button" 
                    className="btn btn-ghost" 
                    style={{ fontSize: '0.78rem', color: '#60a5fa' }}
                    onClick={() => setIsCreatingNewProj(true)}
                  >
                    + Create New Project
                  </button>
                </div>
              </div>
            ) : (
              <div>
                <label className="text-xs" style={{ display: 'block', marginBottom: '6px', color: '#94a3b8' }}>New Project Name</label>
                <input
                  className="input-field"
                  style={{ width: '100%' }}
                  placeholder="e.g. Acme Corp Assessment"
                  value={newProjectName}
                  onChange={(e) => setNewProjectName(e.target.value)}
                />

                <div style={{ display: 'flex', gap: '8px', marginTop: '10px', justifyContent: 'flex-end' }}>
                  <button 
                    type="button" 
                    className="btn btn-secondary" 
                    onClick={() => setIsCreatingNewProj(false)}
                    style={{ fontSize: '0.78rem' }}
                  >
                    Cancel
                  </button>
                  <button 
                    type="button" 
                    className="btn btn-primary" 
                    onClick={handleCreateProject}
                    disabled={loading || !newProjectName.trim()}
                    style={{ fontSize: '0.78rem' }}
                  >
                    {loading ? 'Creating...' : 'Save & Continue'}
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        {/* Step 2: Scope & Authorization */}
        {step === 2 && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
            <div style={{ fontSize: '0.875rem', color: '#f1f5f9', fontWeight: 500 }}>
              Step 2: Validate scope rules & testing authorization
            </div>

            <div style={{
              background: 'rgba(59, 130, 246, 0.08)',
              border: '1px solid rgba(59, 130, 246, 0.25)',
              borderRadius: '8px',
              padding: '12px',
              fontSize: '0.8rem',
              color: '#93c5fd',
              lineHeight: '1.45',
            }}>
              Horizon requires explicit authorization confirmation prior to active testing or automated assessment orchestration.
            </div>

            <div>
              <label className="text-xs" style={{ display: 'block', marginBottom: '4px', color: '#94a3b8' }}>
                Optional Domain Scope Rule (e.g. *.example.com)
              </label>
              <input
                className="input-field"
                style={{ width: '100%' }}
                placeholder="e.g. *.target.org"
                value={scopeRulePattern}
                onChange={(e) => setScopeRulePattern(e.target.value)}
              />
            </div>

            <label style={{ display: 'flex', alignItems: 'flex-start', gap: '10px', cursor: 'pointer', marginTop: '6px' }}>
              <input
                type="checkbox"
                checked={authorizedChecked}
                onChange={(e) => setAuthorizedChecked(e.target.checked)}
                style={{ marginTop: '3px' }}
              />
              <span style={{ fontSize: '0.8rem', color: '#e2e8f0', lineHeight: '1.4' }}>
                I certify that I have legal authorization, written permission, or bug-bounty program safe-harbor eligibility to assess this target scope.
              </span>
            </label>
          </div>
        )}

        {/* Step 3: Target Ingestion */}
        {step === 3 && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
            <div style={{ fontSize: '0.875rem', color: '#f1f5f9', fontWeight: 500 }}>
              Step 3: Define target entity
            </div>

            <div>
              <label className="text-xs" style={{ display: 'block', marginBottom: '4px', color: '#94a3b8' }}>Target Type</label>
              <select
                className="input-field"
                style={{ width: '100%' }}
                value={targetType}
                onChange={(e) => setTargetType(e.target.value)}
              >
                <option value="domain">Domain Name (e.g. example.com)</option>
                <option value="url">HTTP / HTTPS URL (e.g. https://api.example.com)</option>
                <option value="ip">Public IP Address (e.g. 203.0.113.195)</option>
              </select>
            </div>

            <div>
              <label className="text-xs" style={{ display: 'block', marginBottom: '4px', color: '#94a3b8' }}>Target Value</label>
              <input
                className="input-field"
                style={{ width: '100%' }}
                placeholder={targetType === 'domain' ? 'example.com' : (targetType === 'url' ? 'https://example.com' : '203.0.113.10')}
                value={targetValue}
                onChange={(e) => setTargetValue(e.target.value)}
              />
              <span className="text-xs" style={{ color: '#64748b', marginTop: '4px', display: 'block' }}>
                Note: Localhost, private RFC-1918 subnets, and cloud metadata endpoints are strictly rejected.
              </span>
            </div>
          </div>
        )}

        {/* Step 4: Assessment Profile */}
        {step === 4 && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
            <div style={{ fontSize: '0.875rem', color: '#f1f5f9', fontWeight: 500 }}>
              Step 4: Select assessment profile
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
              {[
                { id: 'passive', title: 'Passive Recon', desc: 'Zero active probes, inspects DNS, certificates, and external intel' },
                { id: 'basic', title: 'Standard Basic', desc: 'Passive recon + safe automated endpoint enumeration & tech profiling' },
                { id: 'web', title: 'Web Surface Crawl', desc: 'Headless crawl + parameter discovery + rule candidate analysis' },
                { id: 'deep', title: 'Deep Differential', desc: 'Comprehensive full spectrum assessment with active verification' },
              ].map((p) => (
                <div
                  key={p.id}
                  onClick={() => setProfile(p.id)}
                  style={{
                    padding: '12px',
                    borderRadius: '8px',
                    border: `1px solid ${profile === p.id ? '#3b82f6' : 'rgba(255,255,255,0.08)'}`,
                    background: profile === p.id ? 'rgba(59, 130, 246, 0.15)' : 'rgba(255,255,255,0.02)',
                    cursor: 'pointer',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '4px',
                  }}
                >
                  <strong style={{ fontSize: '0.85rem', color: profile === p.id ? '#60a5fa' : '#f8fafc' }}>{p.title}</strong>
                  <span className="text-xs" style={{ color: '#94a3b8' }}>{p.desc}</span>
                </div>
              ))}
            </div>

            <div style={{
              background: 'rgba(255,255,255,0.03)',
              padding: '10px 14px',
              borderRadius: '6px',
              fontSize: '0.78rem',
              color: '#cbd5e1',
            }}>
              <strong>Ready to execute:</strong> Launching profile <code>{profile.toUpperCase()}</code> against <code>{targetValue}</code> in project.
            </div>
          </div>
        )}

        {/* Wizard Controls */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '10px' }}>
          {step > 1 ? (
            <button className="btn btn-secondary" onClick={() => setStep(step - 1)}>
              <ArrowLeft size={14} /> Back
            </button>
          ) : <div />}

          {step < 4 ? (
            <button
              className="btn btn-primary"
              disabled={
                (step === 1 && !selectedProjId) ||
                (step === 2 && !authorizedChecked) ||
                (step === 3 && !targetValue.trim())
              }
              onClick={() => setStep(step + 1)}
            >
              <span>Next</span>
              <ArrowRight size={14} />
            </button>
          ) : (
            <button
              className="btn btn-primary"
              disabled={loading || !targetValue.trim()}
              onClick={handleAddTargetAndLaunch}
              style={{ background: '#16a34a' }}
            >
              <Play size={14} />
              <span>{loading ? 'Launching Assessment...' : 'Launch Assessment'}</span>
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
