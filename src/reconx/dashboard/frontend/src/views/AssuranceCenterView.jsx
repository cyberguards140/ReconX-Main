import React, { useState, useEffect } from 'react';
import {
  Award,
  ShieldCheck,
  TrendingUp,
  AlertTriangle,
  Layers,
  FileCheck,
  Clock,
  CheckCircle2,
  XCircle,
  AlertCircle,
  RefreshCw,
  Eye,
  Crosshair,
  FileText,
  Activity,
  Sliders,
  Shield,
  HelpCircle,
  ArrowRight
} from 'lucide-react';
import { apiFetch } from '../api/client';

export default function AssuranceCenterView({ activeProject }) {
  const [scorecard, setScorecard] = useState(null);
  const [claims, setClaims] = useState([]);
  const [outcomes, setOutcomes] = useState([]);
  const [controlsSummary, setControlsSummary] = useState(null);
  const [remediationsSummary, setRemediationsSummary] = useState(null);
  const [gaps, setGaps] = useState([]);
  const [profiles, setProfiles] = useState([]);
  const [proofBundles, setProofBundles] = useState([]);
  const [revalidations, setRevalidations] = useState([]);
  const [summary, setSummary] = useState(null);
  const [activeTab, setActiveTab] = useState('scorecard'); // 'scorecard', 'profiles', 'proofs', 'claims', 'revalidations', 'outcomes', 'controls', 'gaps'
  const [viewMode, setViewMode] = useState('executive'); // 'executive' or 'analyst'
  const [loading, setLoading] = useState(false);
  const [selectedClaim, setSelectedClaim] = useState(null);
  const [selectedProfile, setSelectedProfile] = useState(null);
  const [selectedBundle, setSelectedBundle] = useState(null);

  const orgId = 'org-default';

  const fetchData = async () => {
    setLoading(true);
    try {
      const projParam = activeProject?.id ? `&project_id=${activeProject.id}` : '';

      // 1. Scorecard
      const scRes = await apiFetch(`/api/v1/assurance/scorecard?organization_id=${orgId}${projParam}`);
      if (scRes.ok) {
        setScorecard(await scRes.json());
      }

      // 2. Claims
      const clRes = await apiFetch(`/api/v1/assurance/claims?organization_id=${orgId}${projParam}`);
      if (clRes.ok) {
        setClaims(await clRes.json());
      }

      // 3. Outcomes
      const outRes = await apiFetch(`/api/v1/assurance/outcomes?organization_id=${orgId}${projParam}`);
      if (outRes.ok) {
        setOutcomes(await outRes.json());
      }

      // 4. Controls
      const ctrlRes = await apiFetch(`/api/v1/assurance/controls?organization_id=${orgId}${projParam}`);
      if (ctrlRes.ok) {
        setControlsSummary(await ctrlRes.json());
      }

      // 5. Remediations
      const remRes = await apiFetch(`/api/v1/assurance/remediations?organization_id=${orgId}${projParam}`);
      if (remRes.ok) {
        setRemediationsSummary(await remRes.json());
      }

      // 6. Gaps
      const gapRes = await apiFetch(`/api/v1/assurance/gaps?organization_id=${orgId}${projParam}`);
      if (gapRes.ok) {
        setGaps(await gapRes.json());
      }

      // 7. Phase 43 Profiles
      const profRes = await apiFetch(`/api/v1/mission-assurance/profiles?organization_id=${orgId}${projParam}`);
      if (profRes.ok) {
        setProfiles(await profRes.json());
      }

      // 8. Phase 43 Proof Bundles
      const pbRes = await apiFetch(`/api/v1/mission-assurance/proof-bundles?organization_id=${orgId}`);
      if (pbRes.ok) {
        setProofBundles(await pbRes.json());
      }

      // 9. Phase 43 Revalidations
      const revRes = await apiFetch(`/api/v1/mission-assurance/revalidations?organization_id=${orgId}`);
      if (revRes.ok) {
        setRevalidations(await revRes.json());
      }

      // 10. Phase 43 Summary
      const sumRes = await apiFetch(`/api/v1/mission-assurance/summary?organization_id=${orgId}`);
      if (sumRes.ok) {
        setSummary(await sumRes.json());
      }
    } catch (e) {
      console.error('Failed to load assurance data', e);
    } finally {
      setLoading(false);
    }
  };

  const handleReviewRevalidation = async (requestId, decision) => {
    try {
      const res = await apiFetch(`/api/v1/mission-assurance/revalidations/${requestId}/review`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          decision,
          reviewer: 'dashboard_operator',
          comments: `Reviewed via Assurance Center Dashboard (${decision})`,
        }),
      });
      if (res.ok) {
        fetchData();
      }
    } catch (err) {
      console.error('Failed to review revalidation', err);
    }
  };

  useEffect(() => {
    fetchData();
  }, [activeProject?.id]);

  const getGradeColor = (grade) => {
    if (!grade) return '#94a3b8';
    const g = String(grade);
    if (g.startsWith('A')) return '#10b981';
    if (g.startsWith('B')) return '#3b82f6';
    if (g.startsWith('C')) return '#f59e0b';
    return '#ef4444';
  };

  const getStatusBadgeClass = (status) => {
    switch (status) {
      case 'CONFIRMED':
      case 'ACHIEVED':
      case 'VALIDATED_FIXED':
      case 'CONTROL_ASSURED':
        return 'badge-success';
      case 'VALIDATED':
      case 'PARTIALLY_ACHIEVED':
      case 'PARTIALLY_VALIDATED':
        return 'badge-info';
      case 'SUPPORTED':
      case 'IN_PROGRESS':
      case 'CLAIMED_FIXED':
        return 'badge-warning';
      case 'DISPUTED':
      case 'REGRESSED':
      case 'REVOKED':
        return 'badge-danger';
      case 'STALE':
      case 'EXPIRED':
        return 'badge-secondary';
      default:
        return 'badge-outline';
    }
  };

  return (
    <div className="view-container" style={{ padding: '24px', maxWidth: '1400px', margin: '0 auto' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Award size={28} color="#06b6d4" />
            <h1 style={{ fontSize: '1.75rem', fontWeight: 700, margin: 0, color: '#f8fafc' }}>
              Continuous Mission Assurance & Security Proof
            </h1>
            <span style={{ fontSize: '0.75rem', background: '#0891b2', color: '#fff', padding: '2px 8px', borderRadius: '12px', fontWeight: 600 }}>
              Phase 43
            </span>
          </div>
          <p style={{ margin: '6px 0 0 0', color: '#94a3b8', fontSize: '0.9rem' }}>
            Post-mission continuous security proof, multidimensional evidence decay, reproducible proof bundles, and governed revalidations.
          </p>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          {/* View Mode Toggle */}
          <div style={{ display: 'flex', background: '#1e293b', padding: '3px', borderRadius: '8px', border: '1px solid #334155' }}>
            <button
              onClick={() => setViewMode('executive')}
              style={{
                background: viewMode === 'executive' ? '#0ea5e9' : 'transparent',
                color: viewMode === 'executive' ? '#fff' : '#94a3b8',
                border: 'none',
                padding: '6px 14px',
                borderRadius: '6px',
                fontSize: '0.8rem',
                fontWeight: 600,
                cursor: 'pointer',
              }}
            >
              Executive
            </button>
            <button
              onClick={() => setViewMode('analyst')}
              style={{
                background: viewMode === 'analyst' ? '#0ea5e9' : 'transparent',
                color: viewMode === 'analyst' ? '#fff' : '#94a3b8',
                border: 'none',
                padding: '6px 14px',
                borderRadius: '6px',
                fontSize: '0.8rem',
                fontWeight: 600,
                cursor: 'pointer',
              }}
            >
              Analyst
            </button>
          </div>

          <button
            onClick={fetchData}
            className="btn btn-secondary"
            style={{ display: 'flex', alignItems: 'center', gap: '6px', padding: '6px 14px', fontSize: '0.85rem' }}
          >
            <RefreshCw size={14} className={loading ? 'spin' : ''} /> Refresh
          </button>
        </div>
      </div>

      {/* Primary KPI Ribbon */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px', marginBottom: '24px' }}>
        <div style={{ background: '#1e293b', padding: '16px', borderRadius: '12px', border: '1px solid #334155' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span style={{ color: '#94a3b8', fontSize: '0.8rem', fontWeight: 600 }}>COMPOSITE ASSURANCE</span>
            <Award size={18} color="#06b6d4" />
          </div>
          <div style={{ display: 'flex', alignItems: 'baseline', gap: '10px', marginTop: '8px' }}>
            <span style={{ fontSize: '2rem', fontWeight: 700, color: '#f8fafc' }}>
              {scorecard?.overall_score ?? '--'}
            </span>
            <span style={{ fontSize: '1rem', fontWeight: 700, color: getGradeColor(scorecard?.grade) }}>
              Grade: {scorecard?.grade ?? '--'}
            </span>
          </div>
          <span style={{ color: '#64748b', fontSize: '0.75rem' }}>8 Dimensions Evaluated</span>
        </div>

        <div style={{ background: '#1e293b', padding: '16px', borderRadius: '12px', border: '1px solid #334155' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span style={{ color: '#94a3b8', fontSize: '0.8rem', fontWeight: 600 }}>MISSION PROFILES</span>
            <Shield size={18} color="#06b6d4" />
          </div>
          <div style={{ display: 'flex', alignItems: 'baseline', gap: '10px', marginTop: '8px' }}>
            <span style={{ fontSize: '2rem', fontWeight: 700, color: '#f8fafc' }}>
              {profiles.length}
            </span>
            <span style={{ fontSize: '0.8rem', color: '#10b981' }}>
              {profiles.filter(p => p.status === 'ACTIVE').length} Active
            </span>
          </div>
          <span style={{ color: '#64748b', fontSize: '0.75rem' }}>Phase 42 Mission Linked</span>
        </div>

        <div style={{ background: '#1e293b', padding: '16px', borderRadius: '12px', border: '1px solid #334155' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span style={{ color: '#94a3b8', fontSize: '0.8rem', fontWeight: 600 }}>PROOF BUNDLES</span>
            <Layers size={18} color="#8b5cf6" />
          </div>
          <div style={{ display: 'flex', alignItems: 'baseline', gap: '10px', marginTop: '8px' }}>
            <span style={{ fontSize: '2rem', fontWeight: 700, color: '#f8fafc' }}>
              {proofBundles.length}
            </span>
            <span style={{ fontSize: '0.8rem', color: '#8b5cf6' }}>
              {proofBundles.filter(p => p.proof_quality === 'HIGH' || p.proof_quality === 'MEDIUM').length} High/Med
            </span>
          </div>
          <span style={{ color: '#64748b', fontSize: '0.75rem' }}>Cryptographic Proof</span>
        </div>

        <div style={{ background: '#1e293b', padding: '16px', borderRadius: '12px', border: '1px solid #334155' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span style={{ color: '#94a3b8', fontSize: '0.8rem', fontWeight: 600 }}>ACTIVE CLAIMS</span>
            <FileCheck size={18} color="#10b981" />
          </div>
          <div style={{ display: 'flex', alignItems: 'baseline', gap: '10px', marginTop: '8px' }}>
            <span style={{ fontSize: '2rem', fontWeight: 700, color: '#f8fafc' }}>
              {claims.length}
            </span>
            <span style={{ fontSize: '0.8rem', color: '#10b981' }}>
              {claims.filter(c => c.status === 'CONFIRMED' || c.status === 'VALIDATED').length} Verified
            </span>
          </div>
          <span style={{ color: '#64748b', fontSize: '0.75rem' }}>LEVEL_0 to LEVEL_5</span>
        </div>

        <div style={{ background: '#1e293b', padding: '16px', borderRadius: '12px', border: '1px solid #334155' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span style={{ color: '#94a3b8', fontSize: '0.8rem', fontWeight: 600 }}>REVALIDATION QUEUE</span>
            <RefreshCw size={18} color="#f59e0b" />
          </div>
          <div style={{ display: 'flex', alignItems: 'baseline', gap: '10px', marginTop: '8px' }}>
            <span style={{ fontSize: '2rem', fontWeight: 700, color: '#f8fafc' }}>
              {revalidations.filter(r => r.status === 'REQUESTED' || r.status === 'REVIEW' || r.status === 'QUEUED').length}
            </span>
            <span style={{ fontSize: '0.8rem', color: '#f59e0b' }}>
              Human Review Req.
            </span>
          </div>
          <span style={{ color: '#64748b', fontSize: '0.75rem' }}>Fail-Closed Safety</span>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div style={{ display: 'flex', borderBottom: '1px solid #334155', marginBottom: '20px', gap: '8px', overflowX: 'auto' }}>
        {[
          { id: 'scorecard', label: 'Assurance Scorecard', icon: Award },
          { id: 'profiles', label: `Mission Profiles (${profiles.length})`, icon: Shield },
          { id: 'proofs', label: `Proof Bundles (${proofBundles.length})`, icon: Layers },
          { id: 'claims', label: `Claims (${claims.length})`, icon: FileCheck },
          { id: 'revalidations', label: `Revalidations (${revalidations.length})`, icon: RefreshCw },
          { id: 'outcomes', label: `Outcomes (${outcomes.length})`, icon: TrendingUp },
          { id: 'controls', label: 'Controls & Remediations', icon: ShieldCheck },
          { id: 'gaps', label: `Assurance Gaps (${gaps.length})`, icon: AlertTriangle },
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
                background: 'transparent',
                border: 'none',
                borderBottom: isActive ? '2px solid #06b6d4' : '2px solid transparent',
                color: isActive ? '#06b6d4' : '#94a3b8',
                fontWeight: isActive ? 600 : 500,
                fontSize: '0.9rem',
                cursor: 'pointer',
              }}
            >
              <Icon size={16} /> {tab.label}
            </button>
          );
        })}
      </div>

      {/* TAB 1: Scorecard */}
      {activeTab === 'scorecard' && scorecard && (
        <div>
          <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '20px' }}>
            {/* Dimensions Grid */}
            <div style={{ background: '#1e293b', padding: '20px', borderRadius: '12px', border: '1px solid #334155' }}>
              <h3 style={{ margin: '0 0 16px 0', fontSize: '1.1rem', fontWeight: 600, color: '#f8fafc' }}>
                Multi-Factor Dimension Performance
              </h3>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '16px' }}>
                {Object.entries(scorecard.dimensions || {}).map(([dim, score]) => (
                  <div key={dim} style={{ background: '#0f172a', padding: '12px', borderRadius: '8px', border: '1px solid #1e293b' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px' }}>
                      <span style={{ fontSize: '0.8rem', color: '#94a3b8', textTransform: 'capitalize' }}>
                        {dim.replace(/_/g, ' ')}
                      </span>
                      <span style={{ fontSize: '0.85rem', fontWeight: 700, color: score >= 80 ? '#10b981' : score >= 60 ? '#f59e0b' : '#ef4444' }}>
                        {score}%
                      </span>
                    </div>
                    <div style={{ background: '#334155', height: '6px', borderRadius: '3px', overflow: 'hidden' }}>
                      <div
                        style={{
                          width: `${score}%`,
                          height: '100%',
                          background: score >= 80 ? '#10b981' : score >= 60 ? '#f59e0b' : '#ef4444',
                        }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Regression Alerts & Gaps Side Panel */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <div style={{ background: '#1e293b', padding: '16px', borderRadius: '12px', border: '1px solid #334155' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#f59e0b', marginBottom: '12px' }}>
                  <AlertTriangle size={18} />
                  <h4 style={{ margin: 0, fontSize: '0.95rem', fontWeight: 600 }}>Active Regressions ({scorecard.active_regressions?.length || 0})</h4>
                </div>
                {scorecard.active_regressions?.length === 0 ? (
                  <p style={{ margin: 0, fontSize: '0.85rem', color: '#10b981' }}>Zero metric regressions detected.</p>
                ) : (
                  scorecard.active_regressions.map((reg, idx) => (
                    <div key={idx} style={{ background: '#0f172a', padding: '8px 12px', borderRadius: '6px', marginBottom: '8px', borderLeft: '3px solid #ef4444' }}>
                      <span style={{ fontSize: '0.85rem', fontWeight: 600, color: '#f8fafc' }}>{reg.name}</span>
                      <span style={{ fontSize: '0.75rem', color: '#ef4444', display: 'block' }}>{reg.regressions} regressions detected</span>
                    </div>
                  ))
                )}
              </div>

              <div style={{ background: '#1e293b', padding: '16px', borderRadius: '12px', border: '1px solid #334155' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#06b6d4', marginBottom: '12px' }}>
                  <HelpCircle size={18} />
                  <h4 style={{ margin: 0, fontSize: '0.95rem', fontWeight: 600 }}>Decayed or Disputed Claims</h4>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.85rem', color: '#94a3b8' }}>
                  <span>Disputed Claims:</span>
                  <span style={{ color: '#ef4444', fontWeight: 600 }}>{scorecard.summary?.disputed_claims ?? 0}</span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.85rem', color: '#94a3b8', marginTop: '6px' }}>
                  <span>Stale Claims:</span>
                  <span style={{ color: '#f59e0b', fontWeight: 600 }}>{scorecard.summary?.stale_claims ?? 0}</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* TAB: Mission Assurance Profiles */}
      {activeTab === 'profiles' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          <div style={{ background: '#1e293b', padding: '20px', borderRadius: '12px', border: '1px solid #334155' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <div>
                <h3 style={{ margin: 0, fontSize: '1.1rem', fontWeight: 600, color: '#f8fafc' }}>
                  Continuous Mission Assurance Profiles
                </h3>
                <p style={{ margin: '4px 0 0 0', color: '#94a3b8', fontSize: '0.85rem' }}>
                  Governed security profiles ensuring verified objectives continue earning validity post-mission.
                </p>
              </div>
            </div>

            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.85rem' }}>
                <thead>
                  <tr style={{ borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                    <th style={{ padding: '10px 12px' }}>Profile ID</th>
                    <th style={{ padding: '10px 12px' }}>Name</th>
                    <th style={{ padding: '10px 12px' }}>Objective</th>
                    <th style={{ padding: '10px 12px' }}>Level</th>
                    <th style={{ padding: '10px 12px' }}>Status</th>
                    <th style={{ padding: '10px 12px' }}>Scope</th>
                    <th style={{ padding: '10px 12px' }}>Mission ID</th>
                    <th style={{ padding: '10px 12px' }}>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {profiles.length === 0 ? (
                    <tr>
                      <td colSpan={8} style={{ padding: '20px', textAlign: 'center', color: '#94a3b8' }}>
                        No continuous mission assurance profiles found.
                      </td>
                    </tr>
                  ) : (
                    profiles.map(p => (
                      <tr
                        key={p.assurance_profile_id}
                        style={{
                          borderBottom: '1px solid #334155',
                          background: selectedProfile?.assurance_profile_id === p.assurance_profile_id ? '#0f172a' : 'transparent',
                        }}
                      >
                        <td style={{ padding: '10px 12px', color: '#06b6d4', fontFamily: 'monospace' }}>
                          {p.assurance_profile_id}
                        </td>
                        <td style={{ padding: '10px 12px', color: '#f8fafc', fontWeight: 600 }}>
                          {p.name}
                        </td>
                        <td style={{ padding: '10px 12px', color: '#94a3b8' }}>
                          {p.objective}
                        </td>
                        <td style={{ padding: '10px 12px' }}>
                          <span style={{ background: '#3b82f6', color: '#fff', padding: '2px 8px', borderRadius: '4px', fontSize: '0.75rem', fontWeight: 600 }}>
                            {p.assurance_level}
                          </span>
                        </td>
                        <td style={{ padding: '10px 12px' }}>
                          <span className={`badge ${getStatusBadgeClass(p.status)}`} style={{ padding: '2px 8px', borderRadius: '4px', fontSize: '0.75rem' }}>
                            {p.status}
                          </span>
                        </td>
                        <td style={{ padding: '10px 12px', color: '#94a3b8', fontFamily: 'monospace' }}>
                          {p.scope}
                        </td>
                        <td style={{ padding: '10px 12px', color: '#64748b', fontSize: '0.75rem' }}>
                          {p.mission_id || 'N/A'}
                        </td>
                        <td style={{ padding: '10px 12px' }}>
                          <button
                            onClick={() => setSelectedProfile(selectedProfile?.assurance_profile_id === p.assurance_profile_id ? null : p)}
                            className="btn btn-secondary"
                            style={{ padding: '4px 10px', fontSize: '0.75rem', display: 'flex', alignItems: 'center', gap: '4px' }}
                          >
                            <Eye size={12} /> {selectedProfile?.assurance_profile_id === p.assurance_profile_id ? 'Close' : 'Inspect'}
                          </button>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>

            {selectedProfile && (
              <div style={{ marginTop: '20px', padding: '16px', background: '#0f172a', borderRadius: '8px', border: '1px solid #334155' }}>
                <h4 style={{ margin: '0 0 10px 0', color: '#06b6d4', fontSize: '0.95rem' }}>
                  Profile Detail: {selectedProfile.name} ({selectedProfile.assurance_profile_id})
                </h4>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '12px', fontSize: '0.85rem' }}>
                  <div>
                    <span style={{ color: '#94a3b8' }}>Description: </span>
                    <span style={{ color: '#f8fafc' }}>{selectedProfile.description || 'No description provided'}</span>
                  </div>
                  <div>
                    <span style={{ color: '#94a3b8' }}>Owner: </span>
                    <span style={{ color: '#f8fafc' }}>{selectedProfile.owner}</span>
                  </div>
                  <div>
                    <span style={{ color: '#94a3b8' }}>Freshness Policy: </span>
                    <pre style={{ margin: '4px 0 0 0', background: '#1e293b', padding: '6px', borderRadius: '4px', fontSize: '0.75rem', color: '#cbd5e1' }}>
                      {JSON.stringify(selectedProfile.freshness_policy, null, 2)}
                    </pre>
                  </div>
                  <div>
                    <span style={{ color: '#94a3b8' }}>Validation Requirements: </span>
                    <pre style={{ margin: '4px 0 0 0', background: '#1e293b', padding: '6px', borderRadius: '4px', fontSize: '0.75rem', color: '#cbd5e1' }}>
                      {JSON.stringify(selectedProfile.validation_requirements, null, 2)}
                    </pre>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB: Security Proof Bundles */}
      {activeTab === 'proofs' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          <div style={{ background: '#1e293b', padding: '20px', borderRadius: '12px', border: '1px solid #334155' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <div>
                <h3 style={{ margin: 0, fontSize: '1.1rem', fontWeight: 600, color: '#f8fafc' }}>
                  Reproducible Security Proof Bundles
                </h3>
                <p style={{ margin: '4px 0 0 0', color: '#94a3b8', fontSize: '0.85rem' }}>
                  Cryptographically hashed, secret-redacted execution artifacts supporting verified claims.
                </p>
              </div>
            </div>

            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.85rem' }}>
                <thead>
                  <tr style={{ borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                    <th style={{ padding: '10px 12px' }}>Bundle ID</th>
                    <th style={{ padding: '10px 12px' }}>Claim</th>
                    <th style={{ padding: '10px 12px' }}>Quality</th>
                    <th style={{ padding: '10px 12px' }}>Conclusion</th>
                    <th style={{ padding: '10px 12px' }}>Scope</th>
                    <th style={{ padding: '10px 12px' }}>Reproducibility Hash</th>
                    <th style={{ padding: '10px 12px' }}>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {proofBundles.length === 0 ? (
                    <tr>
                      <td colSpan={7} style={{ padding: '20px', textAlign: 'center', color: '#94a3b8' }}>
                        No security proof bundles generated yet.
                      </td>
                    </tr>
                  ) : (
                    proofBundles.map(b => (
                      <tr
                        key={b.bundle_id}
                        style={{
                          borderBottom: '1px solid #334155',
                          background: selectedBundle?.bundle_id === b.bundle_id ? '#0f172a' : 'transparent',
                        }}
                      >
                        <td style={{ padding: '10px 12px', color: '#06b6d4', fontFamily: 'monospace' }}>
                          {b.bundle_id}
                        </td>
                        <td style={{ padding: '10px 12px', color: '#f8fafc', maxWidth: '300px' }}>
                          {b.claim}
                        </td>
                        <td style={{ padding: '10px 12px' }}>
                          <span style={{
                            background: b.proof_quality === 'HIGH' ? '#10b981' : b.proof_quality === 'MEDIUM' ? '#3b82f6' : '#f59e0b',
                            color: '#fff',
                            padding: '2px 8px',
                            borderRadius: '4px',
                            fontSize: '0.75rem',
                            fontWeight: 600,
                          }}>
                            {b.proof_quality}
                          </span>
                        </td>
                        <td style={{ padding: '10px 12px' }}>
                          <span className={`badge ${getStatusBadgeClass(b.conclusion)}`} style={{ padding: '2px 8px', borderRadius: '4px', fontSize: '0.75rem' }}>
                            {b.conclusion}
                          </span>
                        </td>
                        <td style={{ padding: '10px 12px', color: '#94a3b8', fontFamily: 'monospace' }}>
                          {b.scope}
                        </td>
                        <td style={{ padding: '10px 12px', color: '#64748b', fontFamily: 'monospace', fontSize: '0.75rem' }}>
                          {b.reproducibility_hash ? `${b.reproducibility_hash.substring(0, 12)}...` : 'N/A'}
                        </td>
                        <td style={{ padding: '10px 12px' }}>
                          <button
                            onClick={() => setSelectedBundle(selectedBundle?.bundle_id === b.bundle_id ? null : b)}
                            className="btn btn-secondary"
                            style={{ padding: '4px 10px', fontSize: '0.75rem', display: 'flex', alignItems: 'center', gap: '4px' }}
                          >
                            <Eye size={12} /> {selectedBundle?.bundle_id === b.bundle_id ? 'Close' : 'Inspect'}
                          </button>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>

            {selectedBundle && (
              <div style={{ marginTop: '20px', padding: '16px', background: '#0f172a', borderRadius: '8px', border: '1px solid #334155' }}>
                <h4 style={{ margin: '0 0 10px 0', color: '#8b5cf6', fontSize: '0.95rem' }}>
                  Proof Bundle Detail: {selectedBundle.bundle_id} (Conclusion: {selectedBundle.conclusion})
                </h4>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '12px', fontSize: '0.85rem' }}>
                  <div>
                    <span style={{ color: '#94a3b8' }}>Method: </span>
                    <span style={{ color: '#f8fafc' }}>{selectedBundle.method}</span>
                  </div>
                  <div>
                    <span style={{ color: '#94a3b8' }}>Authorization: </span>
                    <span style={{ color: '#f8fafc' }}>{selectedBundle.authorization}</span>
                  </div>
                  <div>
                    <span style={{ color: '#94a3b8' }}>Tool Versions: </span>
                    <pre style={{ margin: '4px 0 0 0', background: '#1e293b', padding: '6px', borderRadius: '4px', fontSize: '0.75rem', color: '#cbd5e1' }}>
                      {JSON.stringify(selectedBundle.tool_versions, null, 2)}
                    </pre>
                  </div>
                  <div>
                    <span style={{ color: '#94a3b8' }}>Validation State: </span>
                    <pre style={{ margin: '4px 0 0 0', background: '#1e293b', padding: '6px', borderRadius: '4px', fontSize: '0.75rem', color: '#cbd5e1' }}>
                      {JSON.stringify(selectedBundle.validation, null, 2)}
                    </pre>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 2: Assurance Claims */}
      {activeTab === 'claims' && (
        <div style={{ background: '#1e293b', padding: '20px', borderRadius: '12px', border: '1px solid #334155' }}>
          <h3 style={{ margin: '0 0 16px 0', fontSize: '1.1rem', fontWeight: 600, color: '#f8fafc' }}>
            Enterprise Security Assurance Claims
          </h3>
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.85rem' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                  <th style={{ padding: '10px 12px' }}>Scope</th>
                  <th style={{ padding: '10px 12px' }}>Claim Statement</th>
                  <th style={{ padding: '10px 12px' }}>Level</th>
                  <th style={{ padding: '10px 12px' }}>Status</th>
                  <th style={{ padding: '10px 12px' }}>Confidence</th>
                  <th style={{ padding: '10px 12px' }}>Freshness</th>
                </tr>
              </thead>
              <tbody>
                {claims.map(c => (
                  <tr
                    key={c.id}
                    onClick={() => setSelectedClaim(c)}
                    style={{
                      borderBottom: '1px solid #334155',
                      cursor: 'pointer',
                      background: selectedClaim?.id === c.id ? '#0f172a' : 'transparent',
                    }}
                  >
                    <td style={{ padding: '10px 12px', color: '#06b6d4', fontWeight: 500 }}>{c.scope}</td>
                    <td style={{ padding: '10px 12px', color: '#f8fafc', maxWidth: '350px' }}>{c.statement}</td>
                    <td style={{ padding: '10px 12px' }}>
                      <span style={{ background: '#3b82f6', color: '#fff', padding: '2px 8px', borderRadius: '4px', fontSize: '0.75rem', fontWeight: 600 }}>
                        {c.assurance_level}
                      </span>
                    </td>
                    <td style={{ padding: '10px 12px' }}>
                      <span className={`badge ${getStatusBadgeClass(c.status)}`} style={{ padding: '2px 8px', borderRadius: '4px', fontSize: '0.75rem' }}>
                        {c.status}
                      </span>
                    </td>
                    <td style={{ padding: '10px 12px', color: '#e2e8f0' }}>{Math.round(c.confidence * 100)}%</td>
                    <td style={{ padding: '10px 12px', color: '#94a3b8' }}>{Math.round(c.freshness_hours)}h</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB: Governed Revalidations */}
      {activeTab === 'revalidations' && (
        <div style={{ background: '#1e293b', padding: '20px', borderRadius: '12px', border: '1px solid #334155' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div>
              <h3 style={{ margin: 0, fontSize: '1.1rem', fontWeight: 600, color: '#f8fafc' }}>
                Governed Revalidation Queue (Human-in-the-Loop)
              </h3>
              <p style={{ margin: '4px 0 0 0', color: '#94a3b8', fontSize: '0.85rem' }}>
                Governed revalidation pipeline enforcing fail-closed autonomy constraints and zero privilege escalation.
              </p>
            </div>
          </div>

          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.85rem' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                  <th style={{ padding: '10px 12px' }}>Request ID</th>
                  <th style={{ padding: '10px 12px' }}>Claim / Profile</th>
                  <th style={{ padding: '10px 12px' }}>Trigger</th>
                  <th style={{ padding: '10px 12px' }}>Priority</th>
                  <th style={{ padding: '10px 12px' }}>Status</th>
                  <th style={{ padding: '10px 12px' }}>Requested By</th>
                  <th style={{ padding: '10px 12px' }}>Governance Review</th>
                </tr>
              </thead>
              <tbody>
                {revalidations.length === 0 ? (
                  <tr>
                    <td colSpan={7} style={{ padding: '20px', textAlign: 'center', color: '#94a3b8' }}>
                      Revalidation queue is empty. All claims are actively fresh.
                    </td>
                  </tr>
                ) : (
                  revalidations.map(r => (
                    <tr key={r.request_id} style={{ borderBottom: '1px solid #334155' }}>
                      <td style={{ padding: '10px 12px', color: '#06b6d4', fontFamily: 'monospace' }}>
                        {r.request_id}
                      </td>
                      <td style={{ padding: '10px 12px', color: '#f8fafc' }}>
                        {r.claim_id || r.profile_id}
                      </td>
                      <td style={{ padding: '10px 12px' }}>
                        <span style={{ background: '#334155', color: '#cbd5e1', padding: '2px 8px', borderRadius: '4px', fontSize: '0.75rem' }}>
                          {r.trigger}
                        </span>
                      </td>
                      <td style={{ padding: '10px 12px' }}>
                        <span style={{
                          color: r.priority === 'CRITICAL' ? '#ef4444' : r.priority === 'HIGH' ? '#f59e0b' : '#38bdf8',
                          fontWeight: 600,
                          fontSize: '0.75rem',
                        }}>
                          {r.priority}
                        </span>
                      </td>
                      <td style={{ padding: '10px 12px' }}>
                        <span className={`badge ${getStatusBadgeClass(r.status)}`} style={{ padding: '2px 8px', borderRadius: '4px', fontSize: '0.75rem' }}>
                          {r.status}
                        </span>
                      </td>
                      <td style={{ padding: '10px 12px', color: '#94a3b8', fontSize: '0.8rem' }}>
                        {r.requested_by}
                      </td>
                      <td style={{ padding: '10px 12px' }}>
                        {r.status === 'REQUESTED' || r.status === 'REVIEW' ? (
                          <div style={{ display: 'flex', gap: '8px' }}>
                            <button
                              onClick={() => handleReviewRevalidation(r.request_id, 'APPROVED')}
                              style={{
                                background: '#10b981',
                                color: '#fff',
                                border: 'none',
                                padding: '4px 10px',
                                borderRadius: '4px',
                                fontSize: '0.75rem',
                                fontWeight: 600,
                                cursor: 'pointer',
                              }}
                            >
                              Approve
                            </button>
                            <button
                              onClick={() => handleReviewRevalidation(r.request_id, 'REJECTED')}
                              style={{
                                background: '#ef4444',
                                color: '#fff',
                                border: 'none',
                                padding: '4px 10px',
                                borderRadius: '4px',
                                fontSize: '0.75rem',
                                fontWeight: 600,
                                cursor: 'pointer',
                              }}
                            >
                              Reject
                            </button>
                          </div>
                        ) : (
                          <span style={{ color: '#64748b', fontSize: '0.75rem' }}>
                            {r.reviewed_by ? `Reviewed by ${r.reviewed_by}` : 'Processed'}
                          </span>
                        )}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 3: Security Outcomes */}
      {activeTab === 'outcomes' && (
        <div style={{ background: '#1e293b', padding: '20px', borderRadius: '12px', border: '1px solid #334155' }}>
          <h3 style={{ margin: '0 0 16px 0', fontSize: '1.1rem', fontWeight: 600, color: '#f8fafc' }}>
            Tracked Measurable Outcomes
          </h3>
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.85rem' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                  <th style={{ padding: '10px 12px' }}>Outcome</th>
                  <th style={{ padding: '10px 12px' }}>Type</th>
                  <th style={{ padding: '10px 12px' }}>Baseline</th>
                  <th style={{ padding: '10px 12px' }}>Current</th>
                  <th style={{ padding: '10px 12px' }}>Target</th>
                  <th style={{ padding: '10px 12px' }}>Status</th>
                  <th style={{ padding: '10px 12px' }}>Durability Score</th>
                </tr>
              </thead>
              <tbody>
                {outcomes.map(o => (
                  <tr key={o.id} style={{ borderBottom: '1px solid #334155' }}>
                    <td style={{ padding: '10px 12px', fontWeight: 600, color: '#f8fafc' }}>{o.name}</td>
                    <td style={{ padding: '10px 12px', color: '#94a3b8' }}>{o.outcome_type}</td>
                    <td style={{ padding: '10px 12px', color: '#94a3b8' }}>{o.baseline_value}</td>
                    <td style={{ padding: '10px 12px', fontWeight: 700, color: '#06b6d4' }}>{o.current_value}</td>
                    <td style={{ padding: '10px 12px', color: '#10b981' }}>{o.target_value}</td>
                    <td style={{ padding: '10px 12px' }}>
                      <span className={`badge ${getStatusBadgeClass(o.status)}`} style={{ padding: '2px 8px', borderRadius: '4px', fontSize: '0.75rem' }}>
                        {o.status}
                      </span>
                    </td>
                    <td style={{ padding: '10px 12px', color: '#a855f7' }}>{Math.round(o.durability_score * 100)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 4: Controls & Remediations */}
      {activeTab === 'controls' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
          {/* Defensive Controls */}
          <div style={{ background: '#1e293b', padding: '20px', borderRadius: '12px', border: '1px solid #334155' }}>
            <h3 style={{ margin: '0 0 16px 0', fontSize: '1.1rem', fontWeight: 600, color: '#f8fafc' }}>
              Defensive Control Assurance
            </h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {controlsSummary?.controls?.map((ctrl, idx) => (
                <div key={idx} style={{ background: '#0f172a', padding: '12px', borderRadius: '8px', border: '1px solid #334155' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontWeight: 600, color: '#f8fafc', fontSize: '0.9rem' }}>{ctrl.name}</span>
                    <span className={`badge ${getStatusBadgeClass(ctrl.status)}`} style={{ padding: '2px 8px', borderRadius: '4px', fontSize: '0.75rem' }}>
                      {ctrl.status}
                    </span>
                  </div>
                  <span style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Category: {ctrl.category}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Remediation Validation */}
          <div style={{ background: '#1e293b', padding: '20px', borderRadius: '12px', border: '1px solid #334155' }}>
            <h3 style={{ margin: '0 0 16px 0', fontSize: '1.1rem', fontWeight: 600, color: '#f8fafc' }}>
              Remediation Empirical Verification
            </h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {remediationsSummary?.items?.map((item, idx) => (
                <div key={idx} style={{ background: '#0f172a', padding: '12px', borderRadius: '8px', border: '1px solid #334155' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontWeight: 600, color: '#f8fafc', fontSize: '0.9rem' }}>{item.title}</span>
                    <span className={`badge ${getStatusBadgeClass(item.status)}`} style={{ padding: '2px 8px', borderRadius: '4px', fontSize: '0.75rem' }}>
                      {item.status}
                    </span>
                  </div>
                  <span style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Task ID: {item.task_id}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* TAB 5: Assurance Gaps */}
      {activeTab === 'gaps' && (
        <div style={{ background: '#1e293b', padding: '20px', borderRadius: '12px', border: '1px solid #334155' }}>
          <h3 style={{ margin: '0 0 16px 0', fontSize: '1.1rem', fontWeight: 600, color: '#f8fafc' }}>
            Identified Assurance Blind Spots & Unevidenced Objectives
          </h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {gaps.map(g => (
              <div key={g.gap_id} style={{ background: '#0f172a', padding: '16px', borderRadius: '8px', borderLeft: '4px solid #ef4444' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                  <span style={{ fontSize: '0.95rem', fontWeight: 600, color: '#f8fafc' }}>{g.title}</span>
                  <span style={{ background: '#ef4444', color: '#fff', padding: '2px 8px', borderRadius: '4px', fontSize: '0.75rem', fontWeight: 600 }}>
                    {g.severity}
                  </span>
                </div>
                <p style={{ margin: '4px 0 8px 0', color: '#94a3b8', fontSize: '0.85rem' }}>{g.description}</p>
                <div style={{ fontSize: '0.8rem', color: '#06b6d4' }}>
                  <strong>Recommendation:</strong> {g.remediation_recommendation}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
