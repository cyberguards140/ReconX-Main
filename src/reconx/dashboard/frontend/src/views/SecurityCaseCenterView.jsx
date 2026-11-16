import React, { useState, useEffect, useMemo } from 'react';
import {
  Layers,
  Shield,
  ShieldCheck,
  ShieldAlert,
  AlertTriangle,
  AlertOctagon,
  Clock,
  RefreshCw,
  Search,
  Filter,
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
  Check,
  X,
  Scale,
  Briefcase,
  Play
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

export default function SecurityCaseCenterView({ activeProject }) {
  const [activeTab, setActiveTab] = useState('cases');
  const [summary, setSummary] = useState({
    total_cases: 0,
    confirmed_cases: 0,
    supported_cases: 0,
    partially_supported_cases: 0,
    contradicted_cases: 0,
    inconclusive_cases: 0,
    stale_cases: 0,
    open_case_gaps: 0,
    pending_reviews: 0,
  });

  const [cases, setCases] = useState([]);
  const [reviewQueue, setReviewQueue] = useState([]);
  const [loading, setLoading] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [typeFilter, setTypeFilter] = useState('ALL');

  // Modals and Drawers
  const [selectedCase, setSelectedCase] = useState(null);
  const [argumentGraph, setArgumentGraph] = useState(null);
  const [evaluationResult, setEvaluationResult] = useState(null);
  const [coverageData, setCoverageData] = useState(null);
  const [gapsData, setGapsData] = useState([]);
  const [impactData, setImpactData] = useState(null);

  // New Case Modal
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newCase, setNewCase] = useState({
    title: 'Customer Authentication API Resilience Case',
    objective: 'Demonstrate that the customer authentication subsystem enforces multi-factor rate limiting and resists credential stuffing across all production ingress points.',
    case_type: 'CONTROL_VERIFICATION',
    scope: '/api/v1/auth/*',
    environment: 'production',
    owner: 'lead-analyst',
    authorization_reference: 'AUTH-CASE-2026-09',
  });

  // Link Claim Modal
  const [showLinkModal, setShowLinkModal] = useState(false);
  const [claimLinkData, setClaimLinkData] = useState({
    claim_id: '',
    necessity: 'REQUIRED',
    weight: 1.0,
    notes: 'Primary control claim for multi-factor enforcement.',
  });

  // Review Modal
  const [showReviewModal, setShowReviewModal] = useState(false);
  const [reviewAction, setReviewAction] = useState('APPROVE');
  const [reviewerName, setReviewerName] = useState('lead_analyst_jane');
  const [reviewNotes, setReviewNotes] = useState('');

  // Compare Modal
  const [compareCaseA, setCompareCaseA] = useState('');
  const [compareCaseB, setCompareCaseB] = useState('');
  const [compareResult, setCompareResult] = useState(null);

  const fetchSummary = async () => {
    try {
      const res = await apiFetch('/api/v1/cases/summary?org_id=org-default');
      if (res) setSummary(res);
    } catch (e) {
      console.error('Failed to fetch cases summary', e);
    }
  };

  const fetchCases = async () => {
    setLoading(true);
    try {
      const res = await apiFetch('/api/v1/cases?org_id=org-default');
      if (Array.isArray(res)) setCases(res);
    } catch (e) {
      console.error('Failed to fetch cases', e);
    } finally {
      setLoading(false);
    }
  };

  const fetchReviewQueue = async () => {
    try {
      const res = await apiFetch('/api/v1/cases/review-queue?org_id=org-default');
      if (Array.isArray(res)) setReviewQueue(res);
    } catch (e) {
      console.error('Failed to fetch review queue', e);
    }
  };

  useEffect(() => {
    fetchSummary();
    fetchCases();
    fetchReviewQueue();
  }, [activeProject]);

  const filteredCases = useMemo(() => {
    return cases.filter((c) => {
      const matchSearch =
        searchTerm === '' ||
        c.title?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        c.case_id?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        c.objective?.toLowerCase().includes(searchTerm.toLowerCase());
      const matchStatus = statusFilter === 'ALL' || c.status === statusFilter;
      const matchType = typeFilter === 'ALL' || c.case_type === typeFilter;
      return matchSearch && matchStatus && matchType;
    });
  }, [cases, searchTerm, statusFilter, typeFilter]);

  const handleCreateCase = async (e) => {
    e.preventDefault();
    try {
      const res = await apiFetch('/api/v1/cases', {
        method: 'POST',
        body: JSON.stringify({
          ...newCase,
          organization_id: 'org-default',
        }),
      });
      if (res && res.case_id) {
        setShowCreateModal(false);
        fetchCases();
        fetchSummary();
      }
    } catch (err) {
      alert(`Case creation failed: ${err.message || err}`);
    }
  };

  const handleLinkClaim = async (e) => {
    e.preventDefault();
    if (!selectedCase || !claimLinkData.claim_id) return;
    try {
      await apiFetch(`/api/v1/cases/${selectedCase.case_id}/claims`, {
        method: 'POST',
        body: JSON.stringify({
          ...claimLinkData,
          organization_id: 'org-default',
        }),
      });
      setShowLinkModal(false);
      fetchCases();
      // Reload selected case
      const updated = await apiFetch(`/api/v1/cases/${selectedCase.case_id}?org_id=org-default`);
      if (updated) setSelectedCase(updated);
    } catch (err) {
      alert(`Claim linking failed: ${err.message || err}`);
    }
  };

  const handleEvaluate = async (caseId) => {
    try {
      const res = await apiFetch(`/api/v1/cases/${caseId}/evaluate`, {
        method: 'POST',
        body: JSON.stringify({ evaluator_id: 'analyst_dashboard' }),
      });
      setEvaluationResult(res);
      fetchCases();
      fetchSummary();
    } catch (err) {
      alert(`Evaluation failed: ${err.message || err}`);
    }
  };

  const handleViewArguments = async (caseId) => {
    try {
      const res = await apiFetch(`/api/v1/cases/${caseId}/arguments-graph?org_id=org-default`);
      setArgumentGraph(res);
    } catch (err) {
      alert(`Failed to load arguments graph: ${err.message || err}`);
    }
  };

  const handleViewCoverage = async (caseId) => {
    try {
      const res = await apiFetch(`/api/v1/cases/${caseId}/coverage?org_id=org-default`);
      setCoverageData(res);
    } catch (err) {
      alert(`Failed to load coverage: ${err.message || err}`);
    }
  };

  const handleViewGaps = async (caseId) => {
    try {
      const res = await apiFetch(`/api/v1/cases/${caseId}/gaps?org_id=org-default`);
      setGapsData(res || []);
    } catch (err) {
      alert(`Failed to load gaps: ${err.message || err}`);
    }
  };

  const handleReviewSubmit = async (e) => {
    e.preventDefault();
    if (!selectedCase) return;
    try {
      await apiFetch(`/api/v1/cases/${selectedCase.case_id}/review`, {
        method: 'POST',
        body: JSON.stringify({
          organization_id: 'org-default',
          reviewer: reviewerName,
          action: reviewAction,
          notes: reviewNotes,
        }),
      });
      setShowReviewModal(false);
      fetchCases();
      fetchReviewQueue();
      fetchSummary();
      const updated = await apiFetch(`/api/v1/cases/${selectedCase.case_id}?org_id=org-default`);
      if (updated) setSelectedCase(updated);
    } catch (err) {
      alert(`Review action rejected: ${err.message || err}`);
    }
  };

  const handleCompare = async () => {
    if (!compareCaseA || !compareCaseB) {
      alert('Please select both Case A and Case B.');
      return;
    }
    try {
      const res = await apiFetch(
        `/api/v1/cases/compare?case_a_id=${compareCaseA}&case_b_id=${compareCaseB}&org_id=org-default`
      );
      setCompareResult(res);
    } catch (err) {
      alert(`Comparison failed: ${err.message || err}`);
    }
  };

  const getStatusBadge = (status) => {
    switch (status) {
      case 'CONFIRMED':
      case 'VALIDATED':
        return <Badge variant="success">{status}</Badge>;
      case 'SUPPORTED':
        return <Badge variant="info">{status}</Badge>;
      case 'PARTIALLY_SUPPORTED':
        return <Badge variant="warning">PARTIAL</Badge>;
      case 'CONTRADICTED':
        return <Badge variant="error">{status}</Badge>;
      case 'INVALIDATED':
        return <Badge variant="error">{status}</Badge>;
      case 'UNDER_REVIEW':
        return <Badge variant="purple">UNDER REVIEW</Badge>;
      default:
        return <Badge variant="neutral">{status || 'DRAFT'}</Badge>;
    }
  };

  return (
    <div style={{ padding: '24px', maxWidth: '1400px', margin: '0 auto', color: '#f8fafc' }}>
      {/* Header & Mission */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Layers size={28} color="#38bdf8" />
            <h1 style={{ fontSize: '24px', fontWeight: 700, margin: 0 }}>Security Assurance & Case Composition</h1>
            <Badge variant="purple">Phase 46</Badge>
          </div>
          <p style={{ color: '#94a3b8', margin: '6px 0 0 0', fontSize: '13px' }}>
            Multi-claim assurance reasoning, argument DAGs, 12-dimensional coverage matrices, and audit-grade conclusions.
          </p>
        </div>
        <div style={{ display: 'flex', gap: '12px' }}>
          <button
            onClick={() => {
              fetchSummary();
              fetchCases();
              fetchReviewQueue();
            }}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              background: '#1e293b',
              border: '1px solid #334155',
              color: '#cbd5e1',
              padding: '8px 14px',
              borderRadius: '6px',
              cursor: 'pointer',
              fontSize: '13px',
            }}
          >
            <RefreshCw size={14} /> Refresh
          </button>
          <button
            onClick={() => setShowCreateModal(true)}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              background: '#0284c7',
              border: 'none',
              color: '#fff',
              padding: '8px 16px',
              borderRadius: '6px',
              cursor: 'pointer',
              fontWeight: 600,
              fontSize: '13px',
            }}
          >
            <Sparkles size={14} /> New Security Case
          </button>
        </div>
      </div>

      {/* KPI Header Bar */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(7, 1fr)',
          gap: '12px',
          marginBottom: '24px',
        }}
      >
        <div style={{ background: '#0f172a', padding: '14px', borderRadius: '8px', border: '1px solid #1e293b' }}>
          <div style={{ color: '#94a3b8', fontSize: '11px', textTransform: 'uppercase', fontWeight: 600 }}>Total Cases</div>
          <div style={{ fontSize: '22px', fontWeight: 700, marginTop: '4px', color: '#38bdf8' }}>{summary.total_cases}</div>
        </div>
        <div style={{ background: '#0f172a', padding: '14px', borderRadius: '8px', border: '1px solid #1e293b' }}>
          <div style={{ color: '#94a3b8', fontSize: '11px', textTransform: 'uppercase', fontWeight: 600 }}>Confirmed</div>
          <div style={{ fontSize: '22px', fontWeight: 700, marginTop: '4px', color: '#10b981' }}>{summary.confirmed_cases}</div>
        </div>
        <div style={{ background: '#0f172a', padding: '14px', borderRadius: '8px', border: '1px solid #1e293b' }}>
          <div style={{ color: '#94a3b8', fontSize: '11px', textTransform: 'uppercase', fontWeight: 600 }}>Supported</div>
          <div style={{ fontSize: '22px', fontWeight: 700, marginTop: '4px', color: '#60a5fa' }}>{summary.supported_cases}</div>
        </div>
        <div style={{ background: '#0f172a', padding: '14px', borderRadius: '8px', border: '1px solid #1e293b' }}>
          <div style={{ color: '#94a3b8', fontSize: '11px', textTransform: 'uppercase', fontWeight: 600 }}>Partially Supported</div>
          <div style={{ fontSize: '22px', fontWeight: 700, marginTop: '4px', color: '#f59e0b' }}>{summary.partially_supported_cases}</div>
        </div>
        <div style={{ background: '#0f172a', padding: '14px', borderRadius: '8px', border: '1px solid #1e293b' }}>
          <div style={{ color: '#94a3b8', fontSize: '11px', textTransform: 'uppercase', fontWeight: 600 }}>Contradicted</div>
          <div style={{ fontSize: '22px', fontWeight: 700, marginTop: '4px', color: '#ef4444' }}>{summary.contradicted_cases}</div>
        </div>
        <div style={{ background: '#0f172a', padding: '14px', borderRadius: '8px', border: '1px solid #1e293b' }}>
          <div style={{ color: '#94a3b8', fontSize: '11px', textTransform: 'uppercase', fontWeight: 600 }}>Open Gaps</div>
          <div style={{ fontSize: '22px', fontWeight: 700, marginTop: '4px', color: '#ec4899' }}>{summary.open_case_gaps}</div>
        </div>
        <div style={{ background: '#0f172a', padding: '14px', borderRadius: '8px', border: '1px solid #1e293b' }}>
          <div style={{ color: '#94a3b8', fontSize: '11px', textTransform: 'uppercase', fontWeight: 600 }}>Pending Reviews</div>
          <div style={{ fontSize: '22px', fontWeight: 700, marginTop: '4px', color: '#c084fc' }}>{summary.pending_reviews}</div>
        </div>
      </div>

      {/* Main Tabs */}
      <div style={{ display: 'flex', borderBottom: '1px solid #1e293b', marginBottom: '20px', gap: '8px' }}>
        <button
          onClick={() => setActiveTab('cases')}
          style={{
            background: 'none',
            border: 'none',
            color: activeTab === 'cases' ? '#38bdf8' : '#94a3b8',
            borderBottom: activeTab === 'cases' ? '2px solid #38bdf8' : 'none',
            padding: '10px 16px',
            fontSize: '14px',
            fontWeight: 600,
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
          }}
        >
          <Layers size={16} /> Security Cases ({cases.length})
        </button>
        <button
          onClick={() => setActiveTab('queue')}
          style={{
            background: 'none',
            border: 'none',
            color: activeTab === 'queue' ? '#38bdf8' : '#94a3b8',
            borderBottom: activeTab === 'queue' ? '2px solid #38bdf8' : 'none',
            padding: '10px 16px',
            fontSize: '14px',
            fontWeight: 600,
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
          }}
        >
          <Clock size={16} /> Human Review Queue ({reviewQueue.length})
        </button>
        <button
          onClick={() => setActiveTab('compare')}
          style={{
            background: 'none',
            border: 'none',
            color: activeTab === 'compare' ? '#38bdf8' : '#94a3b8',
            borderBottom: activeTab === 'compare' ? '2px solid #38bdf8' : 'none',
            padding: '10px 16px',
            fontSize: '14px',
            fontWeight: 600,
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
          }}
        >
          <Scale size={16} /> Case Comparison & Delta
        </button>
      </div>

      {/* TAB 1: Cases Table & Filters */}
      {activeTab === 'cases' && (
        <div>
          {/* Filter Bar */}
          <div style={{ display: 'flex', gap: '12px', marginBottom: '16px', alignItems: 'center' }}>
            <div style={{ position: 'relative', flex: 1 }}>
              <Search size={16} style={{ position: 'absolute', left: '12px', top: '10px', color: '#64748b' }} />
              <input
                type="text"
                placeholder="Search security cases by ID, title, objective..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                style={{
                  width: '100%',
                  background: '#0f172a',
                  border: '1px solid #1e293b',
                  borderRadius: '6px',
                  padding: '8px 12px 8px 36px',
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
                border: '1px solid #1e293b',
                borderRadius: '6px',
                padding: '8px 12px',
                color: '#f8fafc',
                fontSize: '13px',
              }}
            >
              <option value="ALL">All Statuses</option>
              <option value="DRAFT">Draft</option>
              <option value="ASSEMBLING">Assembling</option>
              <option value="SUPPORTED">Supported</option>
              <option value="CONFIRMED">Confirmed</option>
              <option value="PARTIALLY_SUPPORTED">Partially Supported</option>
              <option value="CONTRADICTED">Contradicted</option>
              <option value="INCONCLUSIVE">Inconclusive</option>
              <option value="UNDER_REVIEW">Under Review</option>
            </select>
            <select
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
              style={{
                background: '#0f172a',
                border: '1px solid #1e293b',
                borderRadius: '6px',
                padding: '8px 12px',
                color: '#f8fafc',
                fontSize: '13px',
              }}
            >
              <option value="ALL">All Types</option>
              <option value="ASSURANCE">Assurance</option>
              <option value="CONTROL_VERIFICATION">Control Verification</option>
              <option value="VULNERABILITY_ABSENCE">Vulnerability Absence</option>
              <option value="SYSTEM_REDUCTION">System Reduction</option>
              <option value="INCIDENT_EXCLUSION">Incident Exclusion</option>
              <option value="REGULATORY_ALIGNMENT">Regulatory Alignment</option>
            </select>
          </div>

          {/* Cases List */}
          {loading ? (
            <div style={{ textAlign: 'center', padding: '40px', color: '#94a3b8' }}>Loading security cases...</div>
          ) : filteredCases.length === 0 ? (
            <div style={{ textAlign: 'center', padding: '60px', background: '#0f172a', borderRadius: '8px', border: '1px dashed #1e293b' }}>
              <Layers size={40} color="#64748b" style={{ margin: '0 auto 12px' }} />
              <div style={{ fontSize: '16px', fontWeight: 600, color: '#f8fafc' }}>No Security Cases Found</div>
              <p style={{ color: '#94a3b8', fontSize: '13px', maxWidth: '400px', margin: '8px auto 16px' }}>
                Construct auditable multi-claim security cases to prove security objectives without overreach.
              </p>
              <button
                onClick={() => setShowCreateModal(true)}
                style={{
                  background: '#0284c7',
                  border: 'none',
                  color: '#fff',
                  padding: '8px 16px',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  fontWeight: 600,
                  fontSize: '13px',
                }}
              >
                Create First Security Case
              </button>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {filteredCases.map((c) => (
                <div
                  key={c.id || c.case_id}
                  style={{
                    background: '#0f172a',
                    border: '1px solid #1e293b',
                    borderRadius: '8px',
                    padding: '16px',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '10px',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                        <span style={{ fontFamily: 'monospace', color: '#38bdf8', fontWeight: 600, fontSize: '13px' }}>
                          {c.case_id}
                        </span>
                        <span style={{ fontWeight: 600, fontSize: '15px' }}>{c.title}</span>
                        {getStatusBadge(c.status)}
                        <Badge variant="neutral">{c.case_type}</Badge>
                      </div>
                      <p style={{ margin: '6px 0 0 0', color: '#cbd5e1', fontSize: '13px', fontStyle: 'italic' }}>
                        "{c.objective}"
                      </p>
                    </div>
                    <div style={{ display: 'flex', gap: '8px' }}>
                      <button
                        onClick={() => handleEvaluate(c.case_id)}
                        title="Run Deterministic Evaluation"
                        style={{
                          background: '#0369a1',
                          border: 'none',
                          color: '#fff',
                          padding: '6px 10px',
                          borderRadius: '4px',
                          cursor: 'pointer',
                          fontSize: '12px',
                          display: 'flex',
                          alignItems: 'center',
                          gap: '4px',
                        }}
                      >
                        <Play size={12} /> Evaluate
                      </button>
                      <button
                        onClick={() => {
                          setSelectedCase(c);
                          handleViewArguments(c.case_id);
                          handleViewCoverage(c.case_id);
                          handleViewGaps(c.case_id);
                        }}
                        style={{
                          background: '#1e293b',
                          border: '1px solid #334155',
                          color: '#cbd5e1',
                          padding: '6px 12px',
                          borderRadius: '4px',
                          cursor: 'pointer',
                          fontSize: '12px',
                        }}
                      >
                        Inspect
                      </button>
                    </div>
                  </div>

                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '12px', color: '#94a3b8' }}>
                    <div style={{ display: 'flex', gap: '16px' }}>
                      <span>Scope: <strong style={{ color: '#cbd5e1' }}>{c.scope}</strong></span>
                      <span>Env: <strong style={{ color: '#cbd5e1' }}>{c.environment}</strong></span>
                      <span>Claims: <strong style={{ color: '#38bdf8' }}>{c.claim_references?.length || 0}</strong></span>
                      <span>Support Level: <strong style={{ color: '#f59e0b' }}>{c.support_level}</strong></span>
                      <span>Confidence: <strong style={{ color: '#10b981' }}>{(c.confidence * 100).toFixed(0)}%</strong></span>
                    </div>
                    <div>Owner: {c.owner}</div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* TAB 2: Review Queue */}
      {activeTab === 'queue' && (
        <div>
          <div style={{ marginBottom: '16px', color: '#94a3b8', fontSize: '13px' }}>
            Cases flagged as contradicted, inconclusive, stale, or awaiting human analyst certification.
          </div>
          {reviewQueue.length === 0 ? (
            <div style={{ textAlign: 'center', padding: '40px', background: '#0f172a', borderRadius: '8px' }}>
              <CheckCircle2 size={32} color="#10b981" style={{ margin: '0 auto 8px' }} />
              <div style={{ color: '#f8fafc', fontWeight: 600 }}>Review Queue is Clear</div>
              <div style={{ color: '#94a3b8', fontSize: '12px', marginTop: '4px' }}>No cases currently require analyst adjudication.</div>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {reviewQueue.map((q) => (
                <div
                  key={q.case_id}
                  style={{
                    background: '#0f172a',
                    border: '1px solid #1e293b',
                    borderRadius: '8px',
                    padding: '16px',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                  }}
                >
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                      <span style={{ fontFamily: 'monospace', color: '#38bdf8', fontWeight: 600 }}>{q.case_id}</span>
                      <span style={{ fontWeight: 600 }}>{q.title}</span>
                      {getStatusBadge(q.status)}
                    </div>
                    <div style={{ color: '#cbd5e1', fontSize: '13px', marginTop: '4px' }}>{q.objective}</div>
                  </div>
                  <button
                    onClick={() => {
                      setSelectedCase(q);
                      setShowReviewModal(true);
                    }}
                    style={{
                      background: '#7c3aed',
                      border: 'none',
                      color: '#fff',
                      padding: '8px 14px',
                      borderRadius: '6px',
                      cursor: 'pointer',
                      fontWeight: 600,
                      fontSize: '12px',
                    }}
                  >
                    Review Case
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* TAB 3: Case Comparison */}
      {activeTab === 'compare' && (
        <div>
          <div style={{ background: '#0f172a', padding: '18px', borderRadius: '8px', border: '1px solid #1e293b', marginBottom: '20px' }}>
            <h3 style={{ margin: '0 0 12px 0', fontSize: '15px' }}>Compare Two Security Cases</h3>
            <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
              <input
                type="text"
                placeholder="Case A ID (e.g. sc-1234567890)"
                value={compareCaseA}
                onChange={(e) => setCompareCaseA(e.target.value)}
                style={{
                  flex: 1,
                  background: '#1e293b',
                  border: '1px solid #334155',
                  padding: '8px 12px',
                  borderRadius: '6px',
                  color: '#fff',
                  fontSize: '13px',
                }}
              />
              <span style={{ color: '#64748b', fontWeight: 600 }}>VS</span>
              <input
                type="text"
                placeholder="Case B ID (e.g. sc-0987654321)"
                value={compareCaseB}
                onChange={(e) => setCompareCaseB(e.target.value)}
                style={{
                  flex: 1,
                  background: '#1e293b',
                  border: '1px solid #334155',
                  padding: '8px 12px',
                  borderRadius: '6px',
                  color: '#fff',
                  fontSize: '13px',
                }}
              />
              <button
                onClick={handleCompare}
                style={{
                  background: '#0284c7',
                  border: 'none',
                  color: '#fff',
                  padding: '8px 18px',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  fontWeight: 600,
                  fontSize: '13px',
                }}
              >
                Compare Cases
              </button>
            </div>
          </div>

          {compareResult && (
            <div style={{ background: '#0f172a', padding: '20px', borderRadius: '8px', border: '1px solid #1e293b' }}>
              <h4 style={{ margin: '0 0 14px 0', color: '#38bdf8' }}>Comparison Delta Results</h4>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '12px', marginBottom: '16px' }}>
                <div style={{ background: '#1e293b', padding: '12px', borderRadius: '6px' }}>
                  <div style={{ color: '#94a3b8', fontSize: '11px' }}>Conclusion Delta</div>
                  <div style={{ fontWeight: 600, marginTop: '4px' }}>{compareResult.conclusion_delta}</div>
                </div>
                <div style={{ background: '#1e293b', padding: '12px', borderRadius: '6px' }}>
                  <div style={{ color: '#94a3b8', fontSize: '11px' }}>Claims Delta</div>
                  <div style={{ fontWeight: 600, marginTop: '4px' }}>
                    +{compareResult.claims_delta?.added?.length || 0} / -{compareResult.claims_delta?.removed?.length || 0}
                  </div>
                </div>
                <div style={{ background: '#1e293b', padding: '12px', borderRadius: '6px' }}>
                  <div style={{ color: '#94a3b8', fontSize: '11px' }}>Contradictions Delta</div>
                  <div style={{ fontWeight: 600, marginTop: '4px' }}>{compareResult.contradictions_delta}</div>
                </div>
              </div>
              <div style={{ color: '#94a3b8', fontSize: '12px' }}>
                <strong>Remaining Uncertainty:</strong> {compareResult.remaining_uncertainty?.join(', ') || 'None identified'}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Case Details Drawer / Modal */}
      {selectedCase && (
        <div
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(0, 0, 0, 0.75)',
            display: 'flex',
            justifyContent: 'flex-end',
            zIndex: 1000,
          }}
        >
          <div
            style={{
              width: '720px',
              height: '100%',
              background: '#0b1329',
              borderLeft: '1px solid #1e293b',
              padding: '24px',
              overflowY: 'auto',
              display: 'flex',
              flexDirection: 'column',
              gap: '20px',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <span style={{ fontFamily: 'monospace', color: '#38bdf8', fontWeight: 700 }}>{selectedCase.case_id}</span>
                  {getStatusBadge(selectedCase.status)}
                </div>
                <h2 style={{ fontSize: '18px', fontWeight: 700, margin: '4px 0 0 0' }}>{selectedCase.title}</h2>
              </div>
              <button
                onClick={() => setSelectedCase(null)}
                style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
              >
                <X size={20} />
              </button>
            </div>

            {/* Objective & Metadata */}
            <div style={{ background: '#0f172a', padding: '14px', borderRadius: '8px', border: '1px solid #1e293b' }}>
              <div style={{ color: '#94a3b8', fontSize: '11px', textTransform: 'uppercase', fontWeight: 600 }}>Objective</div>
              <div style={{ color: '#f8fafc', fontSize: '13px', marginTop: '4px', fontStyle: 'italic' }}>
                "{selectedCase.objective}"
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '10px', marginTop: '12px', fontSize: '12px' }}>
                <div><span style={{ color: '#64748b' }}>Scope:</span> {selectedCase.scope}</div>
                <div><span style={{ color: '#64748b' }}>Environment:</span> {selectedCase.environment}</div>
                <div><span style={{ color: '#64748b' }}>Case Type:</span> {selectedCase.case_type}</div>
              </div>
            </div>

            {/* Action Buttons */}
            <div style={{ display: 'flex', gap: '8px' }}>
              <button
                onClick={() => setShowLinkModal(true)}
                style={{
                  flex: 1,
                  background: '#0284c7',
                  border: 'none',
                  color: '#fff',
                  padding: '8px',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  fontWeight: 600,
                  fontSize: '12px',
                }}
              >
                + Link Claim
              </button>
              <button
                onClick={() => handleEvaluate(selectedCase.case_id)}
                style={{
                  flex: 1,
                  background: '#059669',
                  border: 'none',
                  color: '#fff',
                  padding: '8px',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  fontWeight: 600,
                  fontSize: '12px',
                }}
              >
                Evaluate Case
              </button>
              <button
                onClick={() => setShowReviewModal(true)}
                style={{
                  flex: 1,
                  background: '#7c3aed',
                  border: 'none',
                  color: '#fff',
                  padding: '8px',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  fontWeight: 600,
                  fontSize: '12px',
                }}
              >
                Analyst Review
              </button>
            </div>

            {/* Argument DAG Section */}
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                <h3 style={{ fontSize: '14px', margin: 0, display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <GitBranch size={16} color="#38bdf8" /> Argument Structure & Graph
                </h3>
                {argumentGraph?.has_cycles ? (
                  <Badge variant="error">CIRCULAR DEPENDENCY DETECTED</Badge>
                ) : (
                  <Badge variant="success">ACYCLIC DAG</Badge>
                )}
              </div>
              <div style={{ background: '#0f172a', padding: '12px', borderRadius: '8px', border: '1px solid #1e293b', fontSize: '12px' }}>
                <div>Nodes: {argumentGraph?.nodes?.length || 0} | Edges: {argumentGraph?.edges?.length || 0}</div>
                {argumentGraph?.nodes?.length > 0 && (
                  <div style={{ marginTop: '8px', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                    {argumentGraph.nodes.map((n, idx) => (
                      <div key={idx} style={{ padding: '6px', background: '#1e293b', borderRadius: '4px' }}>
                        <span style={{ color: '#38bdf8', fontWeight: 600 }}>{n.node_id}</span> — {n.conclusion || n.type}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            {/* Coverage Matrix Section */}
            <div>
              <h3 style={{ fontSize: '14px', margin: '0 0 8px 0', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <Shield size={16} color="#10b981" /> 12-Dimensional Coverage Matrix
              </h3>
              {coverageData ? (
                <div style={{ background: '#0f172a', padding: '12px', borderRadius: '8px', border: '1px solid #1e293b' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px', fontSize: '13px' }}>
                    <span>Overall Coverage:</span>
                    <strong style={{ color: '#10b981' }}>{coverageData.overall_coverage_pct?.toFixed(1)}%</strong>
                  </div>
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '6px', fontSize: '11px' }}>
                    {Object.entries(coverageData.dimensions || {}).map(([dim, val]) => (
                      <div key={dim} style={{ background: '#1e293b', padding: '6px 8px', borderRadius: '4px', display: 'flex', justifyContent: 'space-between' }}>
                        <span>{dim}</span>
                        <strong style={{ color: val.coverage_pct >= 80 ? '#10b981' : '#f59e0b' }}>
                          {val.coverage_pct}%
                        </strong>
                      </div>
                    ))}
                  </div>
                </div>
              ) : (
                <div style={{ color: '#64748b', fontSize: '12px' }}>Coverage data not loaded.</div>
              )}
            </div>

            {/* Gaps Section */}
            <div>
              <h3 style={{ fontSize: '14px', margin: '0 0 8px 0', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <AlertTriangle size={16} color="#f59e0b" /> Identified Case Gaps ({gapsData.length})
              </h3>
              {gapsData.length === 0 ? (
                <div style={{ color: '#10b981', fontSize: '12px' }}>No gaps detected. Case arguments meet current sufficiency thresholds.</div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  {gapsData.map((g, idx) => (
                    <div key={idx} style={{ background: '#0f172a', border: '1px solid #1e293b', padding: '10px', borderRadius: '6px', fontSize: '12px' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                        <span style={{ color: '#f59e0b', fontWeight: 600 }}>{g.gap_type}</span>
                        <Badge variant="warning">{g.target_dimension}</Badge>
                      </div>
                      <div style={{ color: '#cbd5e1', marginTop: '4px' }}>{g.description}</div>
                      <div style={{ color: '#94a3b8', fontSize: '11px', marginTop: '4px' }}>Impact: {g.impact_on_case}</div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* New Case Modal */}
      {showCreateModal && (
        <div
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(0, 0, 0, 0.75)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 1100,
          }}
        >
          <div
            style={{
              background: '#0f172a',
              border: '1px solid #1e293b',
              borderRadius: '8px',
              padding: '24px',
              width: '560px',
              color: '#f8fafc',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <h3 style={{ margin: 0, fontSize: '16px' }}>Create New Security Case</h3>
              <button
                onClick={() => setShowCreateModal(false)}
                style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
              >
                <X size={18} />
              </button>
            </div>
            <form onSubmit={handleCreateCase} style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <div>
                <label style={{ fontSize: '12px', color: '#94a3b8' }}>Title</label>
                <input
                  type="text"
                  required
                  value={newCase.title}
                  onChange={(e) => setNewCase({ ...newCase, title: e.target.value })}
                  style={{ width: '100%', background: '#1e293b', border: '1px solid #334155', padding: '8px', borderRadius: '4px', color: '#fff', fontSize: '13px' }}
                />
              </div>
              <div>
                <label style={{ fontSize: '12px', color: '#94a3b8' }}>Objective (Precise, Non-Vague)</label>
                <textarea
                  required
                  rows={3}
                  value={newCase.objective}
                  onChange={(e) => setNewCase({ ...newCase, objective: e.target.value })}
                  style={{ width: '100%', background: '#1e293b', border: '1px solid #334155', padding: '8px', borderRadius: '4px', color: '#fff', fontSize: '13px' }}
                />
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '10px' }}>
                <div>
                  <label style={{ fontSize: '12px', color: '#94a3b8' }}>Case Type</label>
                  <select
                    value={newCase.case_type}
                    onChange={(e) => setNewCase({ ...newCase, case_type: e.target.value })}
                    style={{ width: '100%', background: '#1e293b', border: '1px solid #334155', padding: '8px', borderRadius: '4px', color: '#fff', fontSize: '13px' }}
                  >
                    <option value="ASSURANCE">Assurance</option>
                    <option value="CONTROL_VERIFICATION">Control Verification</option>
                    <option value="VULNERABILITY_ABSENCE">Vulnerability Absence</option>
                    <option value="SYSTEM_REDUCTION">System Reduction</option>
                    <option value="INCIDENT_EXCLUSION">Incident Exclusion</option>
                    <option value="REGULATORY_ALIGNMENT">Regulatory Alignment</option>
                  </select>
                </div>
                <div>
                  <label style={{ fontSize: '12px', color: '#94a3b8' }}>Scope</label>
                  <input
                    type="text"
                    required
                    value={newCase.scope}
                    onChange={(e) => setNewCase({ ...newCase, scope: e.target.value })}
                    style={{ width: '100%', background: '#1e293b', border: '1px solid #334155', padding: '8px', borderRadius: '4px', color: '#fff', fontSize: '13px' }}
                  />
                </div>
              </div>
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px', marginTop: '8px' }}>
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  style={{ background: '#1e293b', border: 'none', color: '#cbd5e1', padding: '8px 14px', borderRadius: '4px', cursor: 'pointer', fontSize: '13px' }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  style={{ background: '#0284c7', border: 'none', color: '#fff', padding: '8px 16px', borderRadius: '4px', cursor: 'pointer', fontWeight: 600, fontSize: '13px' }}
                >
                  Create Case
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Link Claim Modal */}
      {showLinkModal && selectedCase && (
        <div
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(0, 0, 0, 0.75)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 1100,
          }}
        >
          <div
            style={{
              background: '#0f172a',
              border: '1px solid #1e293b',
              borderRadius: '8px',
              padding: '24px',
              width: '480px',
              color: '#f8fafc',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <h3 style={{ margin: 0, fontSize: '16px' }}>Link Claim to {selectedCase.case_id}</h3>
              <button
                onClick={() => setShowLinkModal(false)}
                style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
              >
                <X size={18} />
              </button>
            </div>
            <form onSubmit={handleLinkClaim} style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <div>
                <label style={{ fontSize: '12px', color: '#94a3b8' }}>Claim ID (e.g. clm-1234567890)</label>
                <input
                  type="text"
                  required
                  placeholder="clm-..."
                  value={claimLinkData.claim_id}
                  onChange={(e) => setClaimLinkData({ ...claimLinkData, claim_id: e.target.value })}
                  style={{ width: '100%', background: '#1e293b', border: '1px solid #334155', padding: '8px', borderRadius: '4px', color: '#fff', fontSize: '13px' }}
                />
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '10px' }}>
                <div>
                  <label style={{ fontSize: '12px', color: '#94a3b8' }}>Necessity</label>
                  <select
                    value={claimLinkData.necessity}
                    onChange={(e) => setClaimLinkData({ ...claimLinkData, necessity: e.target.value })}
                    style={{ width: '100%', background: '#1e293b', border: '1px solid #334155', padding: '8px', borderRadius: '4px', color: '#fff', fontSize: '13px' }}
                  >
                    <option value="REQUIRED">REQUIRED (Failure invalidates case)</option>
                    <option value="SUPPORTING">SUPPORTING (Enhances confidence)</option>
                  </select>
                </div>
                <div>
                  <label style={{ fontSize: '12px', color: '#94a3b8' }}>Weight Multiplier</label>
                  <input
                    type="number"
                    step="0.1"
                    min="0.1"
                    max="1.0"
                    value={claimLinkData.weight}
                    onChange={(e) => setClaimLinkData({ ...claimLinkData, weight: parseFloat(e.target.value) })}
                    style={{ width: '100%', background: '#1e293b', border: '1px solid #334155', padding: '8px', borderRadius: '4px', color: '#fff', fontSize: '13px' }}
                  />
                </div>
              </div>
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px', marginTop: '8px' }}>
                <button
                  type="button"
                  onClick={() => setShowLinkModal(false)}
                  style={{ background: '#1e293b', border: 'none', color: '#cbd5e1', padding: '8px 14px', borderRadius: '4px', cursor: 'pointer', fontSize: '13px' }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  style={{ background: '#0284c7', border: 'none', color: '#fff', padding: '8px 16px', borderRadius: '4px', cursor: 'pointer', fontWeight: 600, fontSize: '13px' }}
                >
                  Link Claim
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Review Modal */}
      {showReviewModal && selectedCase && (
        <div
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(0, 0, 0, 0.75)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 1100,
          }}
        >
          <div
            style={{
              background: '#0f172a',
              border: '1px solid #1e293b',
              borderRadius: '8px',
              padding: '24px',
              width: '500px',
              color: '#f8fafc',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <h3 style={{ margin: 0, fontSize: '16px' }}>Analyst Review Certification</h3>
              <button
                onClick={() => setShowReviewModal(false)}
                style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
              >
                <X size={18} />
              </button>
            </div>
            <form onSubmit={handleReviewSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <div>
                <label style={{ fontSize: '12px', color: '#94a3b8' }}>Review Action</label>
                <select
                  value={reviewAction}
                  onChange={(e) => setReviewAction(e.target.value)}
                  style={{ width: '100%', background: '#1e293b', border: '1px solid #334155', padding: '8px', borderRadius: '4px', color: '#fff', fontSize: '13px' }}
                >
                  <option value="APPROVE">APPROVE (Confirm Case Support)</option>
                  <option value="CHALLENGE">CHALLENGE (Flag Contradiction or Flaw)</option>
                  <option value="INVALIDATE">INVALIDATE (Fatal Structural Defect)</option>
                  <option value="REQUEST_EVIDENCE">REQUEST EVIDENCE (Return to Assembling)</option>
                </select>
              </div>
              <div>
                <label style={{ fontSize: '12px', color: '#94a3b8' }}>Analyst ID / Signature (No Bots)</label>
                <input
                  type="text"
                  required
                  value={reviewerName}
                  onChange={(e) => setReviewerName(e.target.value)}
                  style={{ width: '100%', background: '#1e293b', border: '1px solid #334155', padding: '8px', borderRadius: '4px', color: '#fff', fontSize: '13px' }}
                />
              </div>
              <div>
                <label style={{ fontSize: '12px', color: '#94a3b8' }}>Review Notes & Justification</label>
                <textarea
                  rows={3}
                  required
                  placeholder="Document reasoning, evidence review findings, or challenge basis..."
                  value={reviewNotes}
                  onChange={(e) => setReviewNotes(e.target.value)}
                  style={{ width: '100%', background: '#1e293b', border: '1px solid #334155', padding: '8px', borderRadius: '4px', color: '#fff', fontSize: '13px' }}
                />
              </div>
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px', marginTop: '8px' }}>
                <button
                  type="button"
                  onClick={() => setShowReviewModal(false)}
                  style={{ background: '#1e293b', border: 'none', color: '#cbd5e1', padding: '8px 14px', borderRadius: '4px', cursor: 'pointer', fontSize: '13px' }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  style={{ background: '#7c3aed', border: 'none', color: '#fff', padding: '8px 16px', borderRadius: '4px', cursor: 'pointer', fontWeight: 600, fontSize: '13px' }}
                >
                  Submit Certification
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
