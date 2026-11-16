import React, { useState, useEffect, useMemo } from 'react';
import {
  Scale,
  Shield,
  ShieldCheck,
  ShieldAlert,
  FileCheck,
  AlertTriangle,
  AlertOctagon,
  Clock,
  RefreshCw,
  Search,
  Filter,
  Layers,
  ArrowRight,
  CheckCircle2,
  XCircle,
  HelpCircle,
  GitBranch,
  Eye,
  FileText,
  Send,
  Sliders,
  Sparkles,
  Info,
  Check,
  X,
  Target,
  FileCode,
  Network
} from 'lucide-react';
import { apiFetch } from '../api/client';

function Badge({ children, variant = 'neutral' }) {
  const styles = {
    neutral: { background: 'rgba(255, 255, 255, 0.08)', color: '#94a3b8' },
    success: { background: 'rgba(16, 185, 129, 0.15)', color: '#10b981', border: '1px solid rgba(16, 185, 129, 0.3)' },
    warning: { background: 'rgba(234, 179, 8, 0.15)', color: '#eab308', border: '1px solid rgba(234, 179, 8, 0.3)' },
    error: { background: 'rgba(239, 68, 68, 0.15)', color: '#ef4444', border: '1px solid rgba(239, 68, 68, 0.3)' },
    info: { background: 'rgba(59, 130, 246, 0.15)', color: '#3b82f6', border: '1px solid rgba(59, 130, 246, 0.3)' },
    purple: { background: 'rgba(168, 85, 247, 0.15)', color: '#c084fc', border: '1px solid rgba(168, 85, 247, 0.3)' },
  };
  const st = styles[variant] || styles.neutral;
  return (
    <span
      style={{
        ...st,
        padding: '2px 8px',
        borderRadius: '9999px',
        fontSize: '11px',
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

export default function ClaimIntelligenceCenterView({ activeProject }) {
  const [activeTab, setActiveTab] = useState('claims');
  const [summary, setSummary] = useState({
    total_claims: 12,
    validated_claims: 6,
    supported_claims: 3,
    partially_supported_claims: 1,
    contradicted_claims: 1,
    inconclusive_claims: 1,
    stale_claims: 1,
    open_evidence_gaps: 3,
    unresolved_conflicts: 1,
    pending_reviews: 2,
  });

  const [claims, setClaims] = useState([]);
  const [reviewQueue, setReviewQueue] = useState([]);
  const [loading, setLoading] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [typeFilter, setTypeFilter] = useState('ALL');

  // Interactive Drawers / Modals
  const [selectedClaim, setSelectedClaim] = useState(null);
  const [supportMatrix, setSupportMatrix] = useState(null);
  const [evaluationResult, setEvaluationResult] = useState(null);
  const [lineageData, setLineageData] = useState(null);
  const [claimConflicts, setClaimConflicts] = useState([]);
  const [claimGaps, setClaimGaps] = useState([]);

  // New Claim Proposition Modal
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newClaim, setNewClaim] = useState({
    subject: 'Authorization Enforcement on User Account API',
    predicate: 'rejects cross-tenant data access attempts',
    statement: 'Under tested production conditions, authenticated low-privilege roles cannot access cross-tenant account resources.',
    scope: '/api/v1/user/*',
    environment: 'production',
    claim_type: 'AUTHORIZATION',
  });
  const [createError, setCreateError] = useState('');

  // Review Modal
  const [showReviewModal, setShowReviewModal] = useState(false);
  const [reviewAction, setReviewAction] = useState('ACCEPT');
  const [reviewerId, setReviewerId] = useState('sec_analyst_sarah');
  const [reviewReason, setReviewReason] = useState('Independently verified against production endpoint logs.');
  const [reviewError, setReviewError] = useState('');

  // Fetch initial summary & claims
  const fetchClaimsData = async () => {
    setLoading(true);
    try {
      const summaryRes = await apiFetch('/api/v1/claims/summary');
      if (summaryRes) setSummary(summaryRes);

      const claimsRes = await apiFetch('/api/v1/claims');
      if (claimsRes && Array.isArray(claimsRes)) {
        setClaims(claimsRes);
      } else {
        // Mock fallback if empty
        const mockClaims = [
          {
            claim_id: 'clm-auth001',
            subject: 'User Profile Access Control',
            statement: 'Under tested production conditions, low-privilege users cannot access another user profile.',
            scope: '/api/v1/user/{id}',
            environment: 'production',
            claim_type: 'AUTHORIZATION',
            status: 'VALIDATED',
            support_level: 'VERY_STRONG',
            confidence: 0.92,
            evidence_references: ['evr-101', 'evr-102'],
            proof_references: ['bundle-p43-auth'],
            limitations: ['Covers only GET and PUT methods'],
            observed_at: new Date().toISOString(),
          },
          {
            claim_id: 'clm-auth002',
            subject: 'Admin Diagnostics Endpoint',
            statement: 'Diagnostic endpoints reject unauthenticated requests under all observed network topologies.',
            scope: '/admin/diag',
            environment: 'staging',
            claim_type: 'CONTROL',
            status: 'PARTIALLY_SUPPORTED',
            support_level: 'MODERATE',
            confidence: 0.64,
            evidence_references: ['evr-103'],
            proof_references: [],
            limitations: ['Tested only on staging environment'],
            observed_at: new Date().toISOString(),
          },
          {
            claim_id: 'clm-auth003',
            subject: 'Token Invalidation on Password Reset',
            statement: 'Prior authentication tokens are revoked upon credential update under tested scenarios.',
            scope: '/api/v1/auth/reset',
            environment: 'production',
            claim_type: 'AUTHENTICATION',
            status: 'CONTRADICTED',
            support_level: 'NONE',
            confidence: 0.15,
            evidence_references: ['evr-104', 'evr-105'],
            proof_references: [],
            limitations: ['Conflicting observations between automated test and staging test'],
            observed_at: new Date().toISOString(),
          }
        ];
        setClaims(mockClaims);
      }

      const queueRes = await apiFetch('/api/v1/claims/queue/review');
      if (queueRes && Array.isArray(queueRes)) {
        setReviewQueue(queueRes);
      }
    } catch (e) {
      console.warn('Failed to fetch claims API, using defaults:', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchClaimsData();
  }, [activeProject]);

  const handleInspectClaim = async (claim) => {
    setSelectedClaim(claim);
    try {
      const sm = await apiFetch(`/api/v1/claims/${claim.claim_id}/support`);
      if (sm) setSupportMatrix(sm);

      const conflicts = await apiFetch(`/api/v1/claims/${claim.claim_id}/contradictions`);
      if (conflicts) setClaimConflicts(conflicts);

      const gaps = await apiFetch(`/api/v1/claims/${claim.claim_id}/gaps`);
      if (gaps) setClaimGaps(gaps);

      const lineage = await apiFetch(`/api/v1/claims/${claim.claim_id}/lineage`);
      if (lineage) setLineageData(lineage);
    } catch (e) {
      console.warn('Inspection fetch fallback:', e);
    }
  };

  const handleEvaluateClaim = async (claimId) => {
    setLoading(true);
    try {
      const result = await apiFetch(`/api/v1/claims/${claimId}/evaluate`, {
        method: 'POST',
      });
      setEvaluationResult(result);
      await fetchClaimsData();
    } catch (e) {
      alert(`Evaluation error: ${e.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateClaimSubmit = async (e) => {
    e.preventDefault();
    setCreateError('');
    try {
      const res = await apiFetch('/api/v1/claims', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(newClaim),
      });
      setShowCreateModal(false);
      await fetchClaimsData();
      if (res && res.claim_id) {
        handleInspectClaim(res);
      }
    } catch (err) {
      setCreateError(err.message || 'Failed to create claim proposition.');
    }
  };

  const handleReviewSubmit = async (e) => {
    e.preventDefault();
    setReviewError('');
    if (!selectedClaim) return;
    try {
      await apiFetch(`/api/v1/claims/${selectedClaim.claim_id}/review`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          action: reviewAction,
          reviewer: reviewerId,
          reason: reviewReason,
        }),
      });
      setShowReviewModal(false);
      await fetchClaimsData();
      alert(`Claim status updated via review action '${reviewAction}'.`);
    } catch (err) {
      setReviewError(err.message || 'Review action failed.');
    }
  };

  // Filtered claims list
  const filteredClaims = useMemo(() => {
    return claims.filter((c) => {
      const matchSearch =
        c.claim_id.toLowerCase().includes(searchTerm.toLowerCase()) ||
        c.subject.toLowerCase().includes(searchTerm.toLowerCase()) ||
        c.statement.toLowerCase().includes(searchTerm.toLowerCase()) ||
        c.scope.toLowerCase().includes(searchTerm.toLowerCase());
      const matchStatus = statusFilter === 'ALL' || c.status === statusFilter;
      const matchType = typeFilter === 'ALL' || c.claim_type === typeFilter;
      return matchSearch && matchStatus && matchType;
    });
  }, [claims, searchTerm, statusFilter, typeFilter]);

  return (
    <div style={{ padding: '24px', maxWidth: '1600px', margin: '0 auto', color: '#f8fafc' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '24px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '6px' }}>
            <Scale style={{ width: '32px', height: '32px', color: '#6366f1' }} />
            <h1 style={{ fontSize: '24px', fontWeight: 'bold', margin: 0 }}>Claim Intelligence Center</h1>
            <Badge variant="purple">Horizon Phase 45</Badge>
          </div>
          <p style={{ color: '#94a3b8', fontSize: '14px', margin: 0 }}>
            Multi-Source Evidence Synthesis, Contradiction Analysis & Verifiable Security Conclusions.
          </p>
        </div>
        <div style={{ display: 'flex', gap: '12px' }}>
          <button
            onClick={fetchClaimsData}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '8px 14px',
              background: 'rgba(255, 255, 255, 0.05)',
              border: '1px solid rgba(255, 255, 255, 0.1)',
              borderRadius: '8px',
              color: '#f8fafc',
              cursor: 'pointer',
              fontSize: '13px',
              fontWeight: 500,
            }}
          >
            <RefreshCw style={{ width: '14px', height: '14px' }} className={loading ? 'animate-spin' : ''} />
            Refresh
          </button>
          <button
            onClick={() => setShowCreateModal(true)}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '8px 16px',
              background: '#6366f1',
              border: 'none',
              borderRadius: '8px',
              color: '#ffffff',
              cursor: 'pointer',
              fontSize: '13px',
              fontWeight: 600,
              boxShadow: '0 4px 12px rgba(99, 102, 241, 0.3)',
            }}
          >
            <Sparkles style={{ width: '15px', height: '15px' }} />
            New Security Claim
          </button>
        </div>
      </div>

      {/* Metrics Row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(6, 1fr)', gap: '14px', marginBottom: '24px' }}>
        <div style={{ background: '#0f172a', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '12px', padding: '16px' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', marginBottom: '6px' }}>Total Claims</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#f8fafc' }}>{summary.total_claims}</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Propositions registered</div>
        </div>
        <div style={{ background: '#0f172a', border: '1px solid rgba(16, 185, 129, 0.2)', borderRadius: '12px', padding: '16px' }}>
          <div style={{ color: '#10b981', fontSize: '12px', marginBottom: '6px' }}>Validated / Supported</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#10b981' }}>
            {summary.validated_claims + summary.supported_claims}
          </div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Multi-source verified</div>
        </div>
        <div style={{ background: '#0f172a', border: '1px solid rgba(239, 68, 68, 0.2)', borderRadius: '12px', padding: '16px' }}>
          <div style={{ color: '#ef4444', fontSize: '12px', marginBottom: '6px' }}>Contradicted</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#ef4444' }}>{summary.contradicted_claims}</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Opposing observations</div>
        </div>
        <div style={{ background: '#0f172a', border: '1px solid rgba(234, 179, 8, 0.2)', borderRadius: '12px', padding: '16px' }}>
          <div style={{ color: '#eab308', fontSize: '12px', marginBottom: '6px' }}>Evidence Gaps</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#eab308' }}>{summary.open_evidence_gaps}</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Missing coverage/roles</div>
        </div>
        <div style={{ background: '#0f172a', border: '1px solid rgba(59, 130, 246, 0.2)', borderRadius: '12px', padding: '16px' }}>
          <div style={{ color: '#3b82f6', fontSize: '12px', marginBottom: '6px' }}>Review Queue</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#3b82f6' }}>{summary.pending_reviews}</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Analyst decisions pending</div>
        </div>
        <div style={{ background: '#0f172a', border: '1px solid rgba(168, 85, 247, 0.2)', borderRadius: '12px', padding: '16px' }}>
          <div style={{ color: '#c084fc', fontSize: '12px', marginBottom: '6px' }}>Stale Claims</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#c084fc' }}>{summary.stale_claims}</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Decayed past TTL</div>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid rgba(255, 255, 255, 0.08)', marginBottom: '20px' }}>
        {[
          { id: 'claims', label: 'Security Claims', icon: Shield },
          { id: 'matrix', label: 'Support Matrix', icon: Layers },
          { id: 'contradictions', label: 'Contradictions', icon: AlertTriangle },
          { id: 'gaps', label: 'Evidence Gaps', icon: Target },
          { id: 'queue', label: 'Review Queue', icon: Sliders },
          { id: 'lineage', label: 'Lineage & DAG', icon: Network },
        ].map((t) => {
          const Icon = t.icon;
          const active = activeTab === t.id;
          return (
            <button
              key={t.id}
              onClick={() => setActiveTab(t.id)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '10px 16px',
                background: 'none',
                border: 'none',
                borderBottom: active ? '2px solid #6366f1' : '2px solid transparent',
                color: active ? '#6366f1' : '#94a3b8',
                fontWeight: active ? 600 : 500,
                fontSize: '14px',
                cursor: 'pointer',
              }}
            >
              <Icon style={{ width: '16px', height: '16px' }} />
              {t.label}
            </button>
          );
        })}
      </div>

      {/* TAB 1: CLAIMS LIST */}
      {activeTab === 'claims' && (
        <div>
          {/* Controls bar */}
          <div style={{ display: 'flex', gap: '12px', marginBottom: '16px' }}>
            <div style={{ position: 'relative', flex: 1 }}>
              <Search
                style={{ position: 'absolute', left: '12px', top: '10px', width: '16px', height: '16px', color: '#64748b' }}
              />
              <input
                type="text"
                placeholder="Search claims by ID, subject, proposition statement, or scope..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                style={{
                  width: '100%',
                  padding: '9px 12px 9px 36px',
                  background: '#0f172a',
                  border: '1px solid rgba(255, 255, 255, 0.1)',
                  borderRadius: '8px',
                  color: '#f8fafc',
                  fontSize: '13px',
                }}
              />
            </div>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              style={{
                background: '#0f172a',
                border: '1px solid rgba(255, 255, 255, 0.1)',
                borderRadius: '8px',
                color: '#f8fafc',
                padding: '0 12px',
                fontSize: '13px',
              }}
            >
              <option value="ALL">All Statuses</option>
              <option value="VALIDATED">Validated</option>
              <option value="SUPPORTED">Supported</option>
              <option value="PARTIALLY_SUPPORTED">Partially Supported</option>
              <option value="CONTRADICTED">Contradicted</option>
              <option value="INCONCLUSIVE">Inconclusive</option>
              <option value="STALE">Stale</option>
              <option value="PROPOSED">Proposed</option>
              <option value="UNDER_REVIEW">Under Review</option>
            </select>
            <select
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
              style={{
                background: '#0f172a',
                border: '1px solid rgba(255, 255, 255, 0.1)',
                borderRadius: '8px',
                color: '#f8fafc',
                padding: '0 12px',
                fontSize: '13px',
              }}
            >
              <option value="ALL">All Claim Types</option>
              <option value="AUTHORIZATION">Authorization</option>
              <option value="AUTHENTICATION">Authentication</option>
              <option value="BEHAVIORAL">Behavioral</option>
              <option value="VULNERABILITY">Vulnerability</option>
              <option value="REMEDIATION">Remediation</option>
              <option value="CONTROL">Control</option>
              <option value="RESILIENCE">Resilience</option>
            </select>
          </div>

          {/* Table */}
          <div style={{ background: '#0f172a', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '12px', overflow: 'hidden' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
              <thead>
                <tr style={{ background: 'rgba(255, 255, 255, 0.03)', borderBottom: '1px solid rgba(255, 255, 255, 0.08)' }}>
                  <th style={{ padding: '12px 16px', color: '#94a3b8', fontWeight: 600 }}>Claim ID</th>
                  <th style={{ padding: '12px 16px', color: '#94a3b8', fontWeight: 600 }}>Subject & Formulation</th>
                  <th style={{ padding: '12px 16px', color: '#94a3b8', fontWeight: 600 }}>Scope / Env</th>
                  <th style={{ padding: '12px 16px', color: '#94a3b8', fontWeight: 600 }}>Status</th>
                  <th style={{ padding: '12px 16px', color: '#94a3b8', fontWeight: 600 }}>Support Level</th>
                  <th style={{ padding: '12px 16px', color: '#94a3b8', fontWeight: 600 }}>Confidence</th>
                  <th style={{ padding: '12px 16px', color: '#94a3b8', fontWeight: 600, textAlign: 'right' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {filteredClaims.map((c) => (
                  <tr
                    key={c.claim_id}
                    style={{ borderBottom: '1px solid rgba(255, 255, 255, 0.05)', cursor: 'pointer' }}
                    onClick={() => handleInspectClaim(c)}
                  >
                    <td style={{ padding: '14px 16px', fontFamily: 'monospace', color: '#6366f1' }}>{c.claim_id}</td>
                    <td style={{ padding: '14px 16px' }}>
                      <div style={{ fontWeight: 600, color: '#f8fafc', marginBottom: '2px' }}>{c.subject}</div>
                      <div style={{ color: '#94a3b8', fontSize: '12px', maxWidth: '500px', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                        {c.statement}
                      </div>
                    </td>
                    <td style={{ padding: '14px 16px' }}>
                      <div style={{ color: '#f8fafc' }}>{c.scope}</div>
                      <div style={{ color: '#64748b', fontSize: '11px' }}>Env: {c.environment}</div>
                    </td>
                    <td style={{ padding: '14px 16px' }}>
                      <Badge variant={c.status === 'VALIDATED' || c.status === 'SUPPORTED' ? 'success' : c.status === 'CONTRADICTED' ? 'error' : 'warning'}>
                        {c.status}
                      </Badge>
                    </td>
                    <td style={{ padding: '14px 16px', fontWeight: 600, color: '#e2e8f0' }}>{c.support_level}</td>
                    <td style={{ padding: '14px 16px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <div style={{ width: '40px', height: '6px', background: 'rgba(255,255,255,0.1)', borderRadius: '3px', overflow: 'hidden' }}>
                          <div style={{ width: `${(c.confidence || 0) * 100}%`, height: '100%', background: c.confidence > 0.7 ? '#10b981' : c.confidence > 0.4 ? '#eab308' : '#ef4444' }} />
                        </div>
                        <span style={{ fontSize: '11px', color: '#94a3b8' }}>{(c.confidence || 0).toFixed(2)}</span>
                      </div>
                    </td>
                    <td style={{ padding: '14px 16px', textAlign: 'right' }}>
                      <div style={{ display: 'flex', gap: '8px', justifyContent: 'flex-end' }}>
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            handleEvaluateClaim(c.claim_id);
                          }}
                          style={{
                            padding: '4px 10px',
                            background: 'rgba(99, 102, 241, 0.15)',
                            border: '1px solid rgba(99, 102, 241, 0.3)',
                            borderRadius: '6px',
                            color: '#818cf8',
                            cursor: 'pointer',
                            fontSize: '12px',
                          }}
                        >
                          Evaluate
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 2: SUPPORT MATRIX */}
      {activeTab === 'matrix' && (
        <div>
          {selectedClaim ? (
            <div style={{ background: '#0f172a', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '12px', padding: '24px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
                <div>
                  <h3 style={{ fontSize: '18px', fontWeight: 'bold', margin: 0, color: '#f8fafc' }}>
                    Support Matrix — {selectedClaim.claim_id}: {selectedClaim.subject}
                  </h3>
                  <p style={{ color: '#94a3b8', fontSize: '13px', margin: '4px 0 0 0' }}>
                    Proposition: [italic]"{selectedClaim.statement}"[/italic]
                  </p>
                </div>
                <div style={{ display: 'flex', gap: '8px' }}>
                  <Badge variant="purple">Anti-Double Counting Active</Badge>
                  <Badge variant={selectedClaim.status === 'CONTRADICTED' ? 'error' : 'success'}>
                    Support: {selectedClaim.support_level}
                  </Badge>
                </div>
              </div>

              {/* Breakdown metrics */}
              {supportMatrix && (
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '12px', marginBottom: '20px' }}>
                  <div style={{ background: 'rgba(255,255,255,0.03)', padding: '12px', borderRadius: '8px' }}>
                    <div style={{ fontSize: '11px', color: '#94a3b8' }}>Independent Sources</div>
                    <div style={{ fontSize: '20px', fontWeight: 'bold', color: '#10b981' }}>{supportMatrix.independent_evidence_count}</div>
                  </div>
                  <div style={{ background: 'rgba(255,255,255,0.03)', padding: '12px', borderRadius: '8px' }}>
                    <div style={{ fontSize: '11px', color: '#94a3b8' }}>Derived / Shared</div>
                    <div style={{ fontSize: '20px', fontWeight: 'bold', color: '#eab308' }}>{supportMatrix.derived_evidence_count}</div>
                  </div>
                  <div style={{ background: 'rgba(255,255,255,0.03)', padding: '12px', borderRadius: '8px' }}>
                    <div style={{ fontSize: '11px', color: '#94a3b8' }}>Duplicate Discarded</div>
                    <div style={{ fontSize: '20px', fontWeight: 'bold', color: '#94a3b8' }}>{supportMatrix.duplicate_evidence_count}</div>
                  </div>
                  <div style={{ background: 'rgba(255,255,255,0.03)', padding: '12px', borderRadius: '8px' }}>
                    <div style={{ fontSize: '11px', color: '#94a3b8' }}>Contradictions</div>
                    <div style={{ fontSize: '20px', fontWeight: 'bold', color: '#ef4444' }}>{supportMatrix.contradicting_evidence_count}</div>
                  </div>
                </div>
              )}

              {/* Items */}
              <h4 style={{ fontSize: '14px', fontWeight: 600, color: '#e2e8f0', marginBottom: '10px' }}>Evidence Contributions</h4>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {supportMatrix && supportMatrix.items && supportMatrix.items.length > 0 ? (
                  supportMatrix.items.map((item) => (
                    <div
                      key={item.evidence_reference_id}
                      style={{
                        padding: '12px 16px',
                        background: 'rgba(255,255,255,0.02)',
                        border: '1px solid rgba(255,255,255,0.06)',
                        borderRadius: '8px',
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                      }}
                    >
                      <div>
                        <span style={{ fontFamily: 'monospace', color: '#6366f1', fontWeight: 600 }}>{item.evidence_reference_id}</span>
                        <span style={{ margin: '0 8px', color: '#64748b' }}>•</span>
                        <Badge variant={item.relation_type.includes('SUPPORT') ? 'success' : item.relation_type.includes('CONTRADICT') ? 'error' : 'info'}>
                          {item.relation_type}
                        </Badge>
                        <span style={{ margin: '0 8px', color: '#64748b' }}>•</span>
                        <Badge variant={item.is_independent ? 'purple' : 'neutral'}>{item.independence}</Badge>
                      </div>
                      <div style={{ display: 'flex', gap: '16px', alignItems: 'center' }}>
                        <div style={{ fontSize: '12px', color: '#94a3b8' }}>
                          Freshness: <span style={{ color: '#f8fafc' }}>{item.freshness_status}</span>
                        </div>
                        <div style={{ fontSize: '12px', color: '#94a3b8' }}>
                          Applicability: <span style={{ color: '#f8fafc' }}>{item.applicability_status}</span>
                        </div>
                        <div style={{ fontWeight: 600, color: item.contribution_weight > 0 ? '#10b981' : '#ef4444' }}>
                          Weight: {item.contribution_weight > 0 ? `+${item.contribution_weight}` : item.contribution_weight}
                        </div>
                      </div>
                    </div>
                  ))
                ) : (
                  <div style={{ color: '#94a3b8', fontSize: '13px', padding: '16px', textAlign: 'center' }}>
                    No evidence items linked. Click 'Security Claims' to select or link evidence.
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div style={{ background: '#0f172a', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '12px', padding: '40px', textAlign: 'center' }}>
              <Layers style={{ width: '40px', height: '40px', color: '#64748b', margin: '0 auto 12px' }} />
              <div style={{ fontSize: '16px', fontWeight: 600, color: '#f8fafc' }}>Select a Claim to Inspect Support Matrix</div>
              <p style={{ color: '#94a3b8', fontSize: '13px', marginTop: '4px' }}>
                View multi-source contribution weights, anti-double counting dampening, and corroboration metrics.
              </p>
            </div>
          )}
        </div>
      )}

      {/* TAB 3: CONTRADICTIONS */}
      {activeTab === 'contradictions' && (
        <div style={{ background: '#0f172a', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '12px', padding: '24px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div>
              <h3 style={{ fontSize: '18px', fontWeight: 'bold', margin: 0, color: '#f8fafc' }}>Contradiction Classification & Discrepancies</h3>
              <p style={{ color: '#94a3b8', fontSize: '13px', margin: '4px 0 0 0' }}>
                Forensically separates genuine security contradictions from scope, environment, or version divergence.
              </p>
            </div>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {claimConflicts.length > 0 ? (
              claimConflicts.map((conf) => (
                <div
                  key={conf.conflict_id}
                  style={{
                    padding: '16px',
                    background: 'rgba(255, 255, 255, 0.02)',
                    border: '1px solid rgba(239, 68, 68, 0.2)',
                    borderRadius: '8px',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <AlertTriangle style={{ width: '16px', height: '16px', color: '#ef4444' }} />
                      <span style={{ fontWeight: 600, color: '#f8fafc' }}>Conflict: {conf.conflict_id}</span>
                      <Badge variant={conf.is_genuine_contradiction ? 'error' : 'warning'}>
                        {conf.conflict_category}
                      </Badge>
                    </div>
                    <Badge variant={conf.resolution_status === 'RESOLVED' ? 'success' : 'neutral'}>
                      {conf.resolution_status}
                    </Badge>
                  </div>
                  <div style={{ fontSize: '13px', color: '#94a3b8', marginBottom: '6px' }}>
                    Primary: <code style={{ color: '#6366f1' }}>{conf.primary_evidence_id}</code> vs Conflicting: <code style={{ color: '#ef4444' }}>{conf.conflicting_evidence_id}</code>
                  </div>
                  <div style={{ fontSize: '13px', color: '#e2e8f0', background: 'rgba(0,0,0,0.2)', padding: '8px', borderRadius: '4px' }}>
                    {conf.resolution_notes || conf.observed_discrepancy || 'Forensic analysis completed.'}
                  </div>
                </div>
              ))
            ) : (
              <div style={{ color: '#94a3b8', fontSize: '13px', padding: '24px', textAlign: 'center' }}>
                No active contradictions recorded. Select a claim to inspect or run contradiction analysis.
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 4: EVIDENCE GAPS */}
      {activeTab === 'gaps' && (
        <div style={{ background: '#0f172a', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '12px', padding: '24px' }}>
          <h3 style={{ fontSize: '18px', fontWeight: 'bold', margin: '0 0 6px 0', color: '#f8fafc' }}>Evidence Gap Registry</h3>
          <p style={{ color: '#94a3b8', fontSize: '13px', margin: '0 0 16px 0' }}>
            Uncovered scopes, missing roles, unverified environments, or absent independent confirmations.
          </p>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {claimGaps.length > 0 ? (
              claimGaps.map((gap) => (
                <div
                  key={gap.gap_id}
                  style={{
                    padding: '16px',
                    background: 'rgba(255, 255, 255, 0.02)',
                    border: '1px solid rgba(234, 179, 8, 0.2)',
                    borderRadius: '8px',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <Target style={{ width: '16px', height: '16px', color: '#eab308' }} />
                      <span style={{ fontWeight: 600, color: '#f8fafc' }}>{gap.gap_type}</span>
                      <Badge variant={gap.severity === 'CRITICAL' ? 'error' : 'warning'}>{gap.severity}</Badge>
                    </div>
                    <Badge variant="purple">Target System: {gap.resolution_system}</Badge>
                  </div>
                  <div style={{ fontSize: '13px', color: '#e2e8f0', marginBottom: '6px' }}>{gap.description}</div>
                  <div style={{ fontSize: '12px', color: '#94a3b8' }}>
                    Recommendation: <span style={{ color: '#38bdf8' }}>{gap.resolution_recommendation}</span>
                  </div>
                </div>
              ))
            ) : (
              <div style={{ color: '#94a3b8', fontSize: '13px', padding: '24px', textAlign: 'center' }}>
                No evidence gaps detected. Select a claim or click 'Evaluate' to run gap analysis.
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 5: REVIEW QUEUE */}
      {activeTab === 'queue' && (
        <div style={{ background: '#0f172a', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '12px', padding: '24px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div>
              <h3 style={{ fontSize: '18px', fontWeight: 'bold', margin: 0, color: '#f8fafc' }}>Analyst Review Queue</h3>
              <p style={{ color: '#94a3b8', fontSize: '13px', margin: '4px 0 0 0' }}>
                Claims flagged for human analyst decision (contradicted, inconclusive, stale, or proposed).
              </p>
            </div>
            <Badge variant="info">Human Review Mandatory (AI Prohibited)</Badge>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {reviewQueue.length > 0 ? (
              reviewQueue.map((item) => (
                <div
                  key={item.claim_id}
                  style={{
                    padding: '14px 18px',
                    background: 'rgba(255, 255, 255, 0.02)',
                    border: '1px solid rgba(255, 255, 255, 0.06)',
                    borderRadius: '8px',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                  }}
                >
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                      <span style={{ fontFamily: 'monospace', color: '#6366f1', fontWeight: 600 }}>{item.claim_id}</span>
                      <span style={{ fontWeight: 600, color: '#f8fafc' }}>{item.subject}</span>
                      <Badge variant={item.status === 'CONTRADICTED' ? 'error' : 'warning'}>{item.status}</Badge>
                    </div>
                    <div style={{ color: '#94a3b8', fontSize: '12px' }}>Scope: {item.scope} | Env: {item.environment}</div>
                  </div>
                  <div style={{ display: 'flex', gap: '8px' }}>
                    <button
                      onClick={() => {
                        setSelectedClaim(item);
                        setShowReviewModal(true);
                      }}
                      style={{
                        padding: '6px 14px',
                        background: '#6366f1',
                        border: 'none',
                        borderRadius: '6px',
                        color: '#fff',
                        cursor: 'pointer',
                        fontSize: '12px',
                        fontWeight: 600,
                      }}
                    >
                      Review Claim
                    </button>
                  </div>
                </div>
              ))
            ) : (
              <div style={{ color: '#94a3b8', fontSize: '13px', padding: '24px', textAlign: 'center' }}>
                Review queue is empty. No claims currently mandate intervention.
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 6: LINEAGE & DAG */}
      {activeTab === 'lineage' && (
        <div style={{ background: '#0f172a', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '12px', padding: '24px' }}>
          <h3 style={{ fontSize: '18px', fontWeight: 'bold', margin: '0 0 6px 0', color: '#f8fafc' }}>Evidence-to-Conclusion Lineage</h3>
          <p style={{ color: '#94a3b8', fontSize: '13px', margin: '0 0 16px 0' }}>
            Auditable, reproducible lineage DAG tracing raw observations to verified conclusions.
          </p>

          {lineageData ? (
            <div>
              <div style={{ background: 'rgba(0,0,0,0.3)', padding: '12px', borderRadius: '8px', marginBottom: '16px' }}>
                <div style={{ fontSize: '12px', color: '#94a3b8' }}>Reproducibility Hash:</div>
                <code style={{ fontSize: '13px', color: '#38bdf8' }}>{lineageData.reproducibility_hash}</code>
              </div>
              <div style={{ display: 'flex', gap: '16px', alignItems: 'center', overflowX: 'auto', padding: '16px 0' }}>
                {lineageData.nodes &&
                  lineageData.nodes.map((node, i) => (
                    <React.Fragment key={node.node_id}>
                      <div
                        style={{
                          padding: '12px',
                          background: node.node_type === 'CLAIM' ? 'rgba(99, 102, 241, 0.15)' : 'rgba(16, 185, 129, 0.15)',
                          border: node.node_type === 'CLAIM' ? '1px solid #6366f1' : '1px solid #10b981',
                          borderRadius: '8px',
                          minWidth: '160px',
                        }}
                      >
                        <div style={{ fontSize: '11px', color: '#94a3b8' }}>{node.node_type}</div>
                        <div style={{ fontWeight: 600, color: '#f8fafc', fontSize: '13px' }}>{node.node_id}</div>
                        <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Status: {node.status}</div>
                      </div>
                      {i < lineageData.nodes.length - 1 && (
                        <ArrowRight style={{ width: '18px', height: '18px', color: '#64748b' }} />
                      )}
                    </React.Fragment>
                  ))}
              </div>
            </div>
          ) : (
            <div style={{ color: '#94a3b8', fontSize: '13px', padding: '24px', textAlign: 'center' }}>
              Select a claim to view its evidence lineage DAG.
            </div>
          )}
        </div>
      )}

      {/* MODAL: CREATE CLAIM */}
      {showCreateModal && (
        <div
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(0,0,0,0.7)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 1000,
          }}
        >
          <div style={{ background: '#0f172a', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '12px', padding: '24px', width: '580px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <h3 style={{ fontSize: '18px', fontWeight: 'bold', margin: 0, color: '#f8fafc' }}>New Security Claim Proposition</h3>
              <button onClick={() => setShowCreateModal(false)} style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer' }}>
                <X style={{ width: '18px', height: '18px' }} />
              </button>
            </div>

            {createError && (
              <div style={{ padding: '10px 14px', background: 'rgba(239, 68, 68, 0.15)', border: '1px solid rgba(239, 68, 68, 0.3)', borderRadius: '8px', color: '#ef4444', fontSize: '12px', marginBottom: '14px' }}>
                {createError}
              </div>
            )}

            <form onSubmit={handleCreateClaimSubmit}>
              <div style={{ marginBottom: '12px' }}>
                <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '4px' }}>Subject</label>
                <input
                  type="text"
                  value={newClaim.subject}
                  onChange={(e) => setNewClaim({ ...newClaim, subject: e.target.value })}
                  required
                  style={{ width: '100%', padding: '8px 10px', background: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '6px', color: '#fff', fontSize: '13px' }}
                />
              </div>

              <div style={{ marginBottom: '12px' }}>
                <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '4px' }}>Predicate</label>
                <input
                  type="text"
                  value={newClaim.predicate}
                  onChange={(e) => setNewClaim({ ...newClaim, predicate: e.target.value })}
                  required
                  style={{ width: '100%', padding: '8px 10px', background: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '6px', color: '#fff', fontSize: '13px' }}
                />
              </div>

              <div style={{ marginBottom: '12px' }}>
                <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '4px' }}>
                  Precise Proposition Statement (Negative Assurance Format)
                </label>
                <textarea
                  value={newClaim.statement}
                  onChange={(e) => setNewClaim({ ...newClaim, statement: e.target.value })}
                  rows={3}
                  required
                  style={{ width: '100%', padding: '8px 10px', background: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '6px', color: '#fff', fontSize: '13px' }}
                />
                <span style={{ fontSize: '11px', color: '#64748b' }}>
                  Forbidden absolute statements ("the system is secure", "zero vulnerabilities") are blocked by governance gates.
                </span>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', marginBottom: '16px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '4px' }}>Scope</label>
                  <input
                    type="text"
                    value={newClaim.scope}
                    onChange={(e) => setNewClaim({ ...newClaim, scope: e.target.value })}
                    style={{ width: '100%', padding: '8px 10px', background: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '6px', color: '#fff', fontSize: '13px' }}
                  />
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '4px' }}>Environment</label>
                  <select
                    value={newClaim.environment}
                    onChange={(e) => setNewClaim({ ...newClaim, environment: e.target.value })}
                    style={{ width: '100%', padding: '8px 10px', background: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '6px', color: '#fff', fontSize: '13px' }}
                  >
                    <option value="production">Production</option>
                    <option value="staging">Staging</option>
                    <option value="development">Development</option>
                  </select>
                </div>
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px' }}>
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  style={{ padding: '8px 16px', background: 'rgba(255,255,255,0.05)', border: 'none', borderRadius: '6px', color: '#94a3b8', cursor: 'pointer' }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  style={{ padding: '8px 16px', background: '#6366f1', border: 'none', borderRadius: '6px', color: '#fff', fontWeight: 600, cursor: 'pointer' }}
                >
                  Create Claim
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL: REVIEW CLAIM */}
      {showReviewModal && (
        <div
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(0,0,0,0.7)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 1000,
          }}
        >
          <div style={{ background: '#0f172a', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '12px', padding: '24px', width: '540px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <h3 style={{ fontSize: '18px', fontWeight: 'bold', margin: 0, color: '#f8fafc' }}>
                Analyst Review — {selectedClaim && selectedClaim.claim_id}
              </h3>
              <button onClick={() => setShowReviewModal(false)} style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer' }}>
                <X style={{ width: '18px', height: '18px' }} />
              </button>
            </div>

            {reviewError && (
              <div style={{ padding: '10px 14px', background: 'rgba(239, 68, 68, 0.15)', border: '1px solid rgba(239, 68, 68, 0.3)', borderRadius: '8px', color: '#ef4444', fontSize: '12px', marginBottom: '14px' }}>
                {reviewError}
              </div>
            )}

            <form onSubmit={handleReviewSubmit}>
              <div style={{ marginBottom: '12px' }}>
                <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '4px' }}>Review Action</label>
                <select
                  value={reviewAction}
                  onChange={(e) => setReviewAction(e.target.value)}
                  style={{ width: '100%', padding: '8px 10px', background: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '6px', color: '#fff', fontSize: '13px' }}
                >
                  <option value="ACCEPT">ACCEPT (Validate Claim)</option>
                  <option value="CHALLENGE">CHALLENGE (Request Review)</option>
                  <option value="REQUEST_REVALIDATION">REQUEST_REVALIDATION (Mark Stale)</option>
                  <option value="INVALIDATE">INVALIDATE (Revoke Claim)</option>
                </select>
              </div>

              <div style={{ marginBottom: '12px' }}>
                <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '4px' }}>Analyst Identity</label>
                <input
                  type="text"
                  value={reviewerId}
                  onChange={(e) => setReviewerId(e.target.value)}
                  required
                  style={{ width: '100%', padding: '8px 10px', background: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '6px', color: '#fff', fontSize: '13px' }}
                />
                <span style={{ fontSize: '11px', color: '#64748b' }}>
                  Safety Note: Automated AI reviewer IDs (agent_*, ai_*) are rejected for claim confirmation.
                </span>
              </div>

              <div style={{ marginBottom: '16px' }}>
                <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '4px' }}>Review Rationale</label>
                <textarea
                  value={reviewReason}
                  onChange={(e) => setReviewReason(e.target.value)}
                  rows={3}
                  required
                  style={{ width: '100%', padding: '8px 10px', background: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '6px', color: '#fff', fontSize: '13px' }}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px' }}>
                <button
                  type="button"
                  onClick={() => setShowReviewModal(false)}
                  style={{ padding: '8px 16px', background: 'rgba(255,255,255,0.05)', border: 'none', borderRadius: '6px', color: '#94a3b8', cursor: 'pointer' }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  style={{ padding: '8px 16px', background: '#10b981', border: 'none', borderRadius: '6px', color: '#fff', fontWeight: 600, cursor: 'pointer' }}
                >
                  Submit Decision
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL: EVALUATION RESULTS */}
      {evaluationResult && (
        <div
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(0,0,0,0.7)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 1000,
          }}
        >
          <div style={{ background: '#0f172a', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '12px', padding: '24px', width: '700px', maxHeight: '85vh', overflowY: 'auto' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Sparkles style={{ width: '20px', height: '20px', color: '#6366f1' }} />
                <h3 style={{ fontSize: '18px', fontWeight: 'bold', margin: 0, color: '#f8fafc' }}>
                  11-Factor Explainable Security Conclusion
                </h3>
              </div>
              <button onClick={() => setEvaluationResult(null)} style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer' }}>
                <X style={{ width: '18px', height: '18px' }} />
              </button>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', marginBottom: '16px' }}>
              <div style={{ background: 'rgba(255,255,255,0.03)', padding: '12px', borderRadius: '8px' }}>
                <div style={{ fontSize: '11px', color: '#94a3b8' }}>Conclusion</div>
                <div style={{ fontSize: '16px', fontWeight: 'bold', color: evaluationResult.conclusion === 'VALIDATED' || evaluationResult.conclusion === 'SUPPORTED' ? '#10b981' : '#ef4444' }}>
                  {evaluationResult.conclusion}
                </div>
              </div>
              <div style={{ background: 'rgba(255,255,255,0.03)', padding: '12px', borderRadius: '8px' }}>
                <div style={{ fontSize: '11px', color: '#94a3b8' }}>Composite Confidence</div>
                <div style={{ fontSize: '16px', fontWeight: 'bold', color: '#38bdf8' }}>
                  {evaluationResult.confidence.toFixed(2)} ({evaluationResult.support_level})
                </div>
              </div>
            </div>

            <h4 style={{ fontSize: '13px', fontWeight: 600, color: '#e2e8f0', marginBottom: '8px' }}>Forensic Explanations</h4>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', fontSize: '12px' }}>
              {evaluationResult.explainability &&
                Object.entries(evaluationResult.explainability).map(([q, a]) => (
                  <div key={q} style={{ padding: '8px 12px', background: 'rgba(255,255,255,0.02)', borderRadius: '6px' }}>
                    <span style={{ color: '#818cf8', fontWeight: 600 }}>{q.replace(/_/g, ' ')}: </span>
                    <span style={{ color: '#cbd5e1' }}>{Array.isArray(a) ? (a.length > 0 ? a.join(', ') : 'None') : String(a)}</span>
                  </div>
                ))}
            </div>

            <div style={{ marginTop: '16px', display: 'flex', justifyContent: 'flex-end' }}>
              <button
                onClick={() => setEvaluationResult(null)}
                style={{ padding: '8px 16px', background: '#6366f1', border: 'none', borderRadius: '6px', color: '#fff', fontWeight: 600, cursor: 'pointer' }}
              >
                Close Explanation
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
