import React, { useState, useEffect, useMemo } from 'react';
import {
  GitMerge,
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
  Play,
  Layers,
  Activity,
  Compass,
  Zap,
  TrendingUp,
  TrendingDown,
  Minus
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

export default function SecuritySynthesisCenterView({ activeProject }) {
  const [activeTab, setActiveTab] = useState('syntheses');
  const [summary, setSummary] = useState({
    total_syntheses: 0,
    confirmed_syntheses: 0,
    validated_syntheses: 0,
    supported_syntheses: 0,
    partially_supported_syntheses: 0,
    contradicted_syntheses: 0,
    inconclusive_syntheses: 0,
    stale_syntheses: 0,
    open_gaps_count: 0,
    pending_reviews_count: 0,
  });

  const [syntheses, setSyntheses] = useState([]);
  const [reviewQueue, setReviewQueue] = useState([]);
  const [loading, setLoading] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [typeFilter, setTypeFilter] = useState('ALL');

  // Modals and Drawers
  const [selectedSynthesis, setSelectedSynthesis] = useState(null);
  const [evaluationResult, setEvaluationResult] = useState(null);
  const [coverageData, setCoverageData] = useState(null);
  const [gapsData, setGapsData] = useState([]);
  const [graphData, setGraphData] = useState(null);

  // Posture Snapshots & Compare
  const [snapshots, setSnapshots] = useState([]);
  const [snapshotA, setSnapshotA] = useState('');
  const [snapshotB, setSnapshotB] = useState('');
  const [postureDelta, setPostureDelta] = useState(null);

  // Create Modal
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newSynth, setNewSynth] = useState({
    name: '',
    objective: '',
    scope: '*',
    synthesis_type: 'API_SECURITY',
    environment: 'production',
    versions: '1.0.0',
    logic: 'ALL',
    owner: 'security-analyst',
  });

  // Review Modal
  const [showReviewModal, setShowReviewModal] = useState(false);
  const [reviewAction, setReviewAction] = useState('CONFIRM');
  const [reviewerName, setReviewerName] = useState('');
  const [reviewNotes, setReviewNotes] = useState('');

  const loadAllData = async () => {
    setLoading(true);
    try {
      const org = activeProject?.organization_id || 'org-default';
      const sumRes = await apiFetch(`/api/v1/syntheses/summary?organization_id=${org}`);
      if (sumRes) setSummary(sumRes);

      const listRes = await apiFetch(`/api/v1/syntheses?organization_id=${org}&limit=100`);
      if (listRes) setSyntheses(listRes);

      const queueRes = await apiFetch(`/api/v1/syntheses/review-queue?organization_id=${org}`);
      if (queueRes) setReviewQueue(queueRes);
    } catch (err) {
      console.error('Failed to load synthesis data:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAllData();
  }, [activeProject]);

  const handleCreateSynthesis = async (e) => {
    e.preventDefault();
    try {
      const org = activeProject?.organization_id || 'org-default';
      const payload = {
        ...newSynth,
        organization_id: org,
        project_id: activeProject?.id || null,
      };
      const res = await apiFetch('/api/v1/syntheses', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      if (res) {
        setShowCreateModal(false);
        setNewSynth({
          name: '',
          objective: '',
          scope: '*',
          synthesis_type: 'API_SECURITY',
          environment: 'production',
          versions: '1.0.0',
          logic: 'ALL',
          owner: 'security-analyst',
        });
        loadAllData();
      }
    } catch (err) {
      alert(`Create failed: ${err.message || err}`);
    }
  };

  const handleEvaluate = async (synthesisId) => {
    try {
      const org = activeProject?.organization_id || 'org-default';
      const res = await apiFetch(`/api/v1/syntheses/${synthesisId}/evaluate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ organization_id: org, evaluator_id: 'analyst-interactive' }),
      });
      if (res) {
        setEvaluationResult(res);
        loadAllData();
      }
    } catch (err) {
      alert(`Evaluation failed: ${err.message || err}`);
    }
  };

  const handleReviewSubmit = async () => {
    if (!reviewerName.trim()) {
      alert('Analyst name is required. AI bots are strictly prohibited.');
      return;
    }
    try {
      const org = activeProject?.organization_id || 'org-default';
      const res = await apiFetch(`/api/v1/syntheses/${selectedSynthesis.synthesis_id}/review`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          organization_id: org,
          reviewer: reviewerName,
          action: reviewAction,
          notes: reviewNotes,
          is_automated: false,
        }),
      });
      if (res) {
        setShowReviewModal(false);
        setReviewerName('');
        setReviewNotes('');
        loadAllData();
      }
    } catch (err) {
      alert(`Review certification failed: ${err.message || err}`);
    }
  };

  const inspectSynthesis = async (s) => {
    setSelectedSynthesis(s);
    try {
      const org = activeProject?.organization_id || 'org-default';
      const cov = await apiFetch(`/api/v1/syntheses/${s.synthesis_id}/coverage?organization_id=${org}`);
      setCoverageData(cov);
      const gaps = await apiFetch(`/api/v1/syntheses/${s.synthesis_id}/gaps?organization_id=${org}`);
      setGapsData(gaps || []);
      const gr = await apiFetch(`/api/v1/syntheses/${s.synthesis_id}/graph?organization_id=${org}`);
      setGraphData(gr);
    } catch (e) {
      console.error('Error fetching synthesis details:', e);
    }
  };

  const handleCapturePosture = async () => {
    try {
      const org = activeProject?.organization_id || 'org-default';
      const res = await apiFetch('/api/v1/syntheses/posture/capture', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          organization_id: org,
          project_id: activeProject?.id || null,
          scope: '*',
          environment: 'production',
        }),
      });
      if (res) {
        alert(`Captured Posture Snapshot: ${res.snapshot_id}`);
        setSnapshots((prev) => [res, ...prev]);
      }
    } catch (e) {
      alert(`Posture capture failed: ${e.message || e}`);
    }
  };

  const handleCompareSnapshots = async () => {
    if (!snapshotA || !snapshotB) {
      alert('Select Snapshot A and Snapshot B to compare.');
      return;
    }
    try {
      const org = activeProject?.organization_id || 'org-default';
      const res = await apiFetch('/api/v1/syntheses/posture/compare', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          organization_id: org,
          snapshot_a_id: snapshotA,
          snapshot_b_id: snapshotB,
        }),
      });
      if (res) {
        setPostureDelta(res);
      }
    } catch (e) {
      alert(`Comparison failed: ${e.message || e}`);
    }
  };

  const filteredSyntheses = useMemo(() => {
    return syntheses.filter((s) => {
      const matchesSearch =
        s.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
        s.objective.toLowerCase().includes(searchTerm.toLowerCase()) ||
        s.synthesis_id.toLowerCase().includes(searchTerm.toLowerCase());
      const matchesStatus = statusFilter === 'ALL' || s.status === statusFilter;
      const matchesType = typeFilter === 'ALL' || s.synthesis_type === typeFilter;
      return matchesSearch && matchesStatus && matchesType;
    });
  }, [syntheses, searchTerm, statusFilter, typeFilter]);

  return (
    <div style={{ padding: '24px', background: '#0b0f17', minHeight: '100vh', color: '#f8fafc', fontFamily: 'system-ui, -apple-system, sans-serif' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <div style={{ padding: '8px', background: 'rgba(59, 130, 246, 0.15)', borderRadius: '8px', color: '#3b82f6' }}>
              <GitMerge size={24} />
            </div>
            <div>
              <h1 style={{ fontSize: '24px', fontWeight: 700, margin: 0, letterSpacing: '-0.02em' }}>
                Cross-Case Security Assurance Synthesis & Posture
              </h1>
              <p style={{ fontSize: '13px', color: '#94a3b8', margin: '4px 0 0 0' }}>
                Reason across independently evaluated security cases without turning local evidence into unjustified global conclusions.
              </p>
            </div>
          </div>
        </div>
        <div style={{ display: 'flex', gap: '12px' }}>
          <button
            onClick={loadAllData}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '8px 14px',
              background: '#1e293b',
              border: '1px solid #334155',
              borderRadius: '6px',
              color: '#cbd5e1',
              cursor: 'pointer',
              fontSize: '13px',
              fontWeight: 500,
            }}
          >
            <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
            Refresh
          </button>
          <button
            onClick={() => setShowCreateModal(true)}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '8px 16px',
              background: '#3b82f6',
              border: 'none',
              borderRadius: '6px',
              color: '#fff',
              cursor: 'pointer',
              fontSize: '13px',
              fontWeight: 600,
            }}
          >
            <GitMerge size={14} />
            New Synthesis
          </button>
        </div>
      </div>

      {/* Top KPI Metrics Banner */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(6, 1fr)', gap: '16px', marginBottom: '24px' }}>
        <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', fontWeight: 500, marginBottom: '6px' }}>Total Syntheses</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#f8fafc' }}>{summary.total_syntheses}</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Across active tenant</div>
        </div>

        <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', fontWeight: 500, marginBottom: '6px' }}>Confirmed / Validated</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#10b981' }}>{summary.confirmed_syntheses + summary.validated_syntheses}</div>
          <div style={{ fontSize: '11px', color: '#059669', marginTop: '4px' }}>Evidence-backed</div>
        </div>

        <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', fontWeight: 500, marginBottom: '6px' }}>Review Required</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#eab308' }}>{summary.pending_reviews_count}</div>
          <div style={{ fontSize: '11px', color: '#ca8a04', marginTop: '4px' }}>Human review gate</div>
        </div>

        <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', fontWeight: 500, marginBottom: '6px' }}>Contradictions</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: summary.contradicted_syntheses > 0 ? '#ef4444' : '#10b981' }}>
            {summary.contradicted_syntheses}
          </div>
          <div style={{ fontSize: '11px', color: summary.contradicted_syntheses > 0 ? '#dc2626' : '#64748b', marginTop: '4px' }}>
            Conflicting findings
          </div>
        </div>

        <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', fontWeight: 500, marginBottom: '6px' }}>Open Gaps</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#c084fc' }}>{summary.open_gaps_count}</div>
          <div style={{ fontSize: '11px', color: '#a855f7', marginTop: '4px' }}>Across 18 gap classes</div>
        </div>

        <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', fontWeight: 500, marginBottom: '6px' }}>Stale Cases</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: summary.stale_syntheses > 0 ? '#f97316' : '#10b981' }}>
            {summary.stale_syntheses}
          </div>
          <div style={{ fontSize: '11px', color: '#ea580c', marginTop: '4px' }}>Freshness drift</div>
        </div>
      </div>

      {/* Tabs Navigation */}
      <div style={{ display: 'flex', borderBottom: '1px solid #1e293b', marginBottom: '20px', gap: '8px' }}>
        {[
          { id: 'syntheses', label: 'Syntheses Dossier', icon: Layers },
          { id: 'posture', label: 'Security Posture Timeline', icon: Activity },
          { id: 'graph', label: 'Cross-Case DAG', icon: GitBranch },
          { id: 'coverage', label: '13D Coverage Matrix', icon: Compass },
          { id: 'review_queue', label: `Review Queue (${reviewQueue.length})`, icon: Clock },
          { id: 'compare', label: 'Temporal Comparison', icon: Scale },
        ].map((tab) => {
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
                borderBottom: isActive ? '2px solid #3b82f6' : '2px solid transparent',
                color: isActive ? '#3b82f6' : '#94a3b8',
                fontWeight: isActive ? 600 : 500,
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

      {/* Tab: Syntheses Dossier */}
      {activeTab === 'syntheses' && (
        <div>
          {/* Filters Bar */}
          <div style={{ display: 'flex', gap: '12px', marginBottom: '16px', alignItems: 'center' }}>
            <div style={{ position: 'relative', flex: 1 }}>
              <Search size={14} style={{ position: 'absolute', left: '12px', top: '10px', color: '#64748b' }} />
              <input
                type="text"
                placeholder="Search syntheses by name, objective, or ID..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                style={{
                  width: '100%',
                  padding: '8px 12px 8px 34px',
                  background: '#131c2e',
                  border: '1px solid #1e293b',
                  borderRadius: '6px',
                  color: '#f8fafc',
                  fontSize: '13px',
                  outline: 'none',
                }}
              />
            </div>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              style={{
                padding: '8px 12px',
                background: '#131c2e',
                border: '1px solid #1e293b',
                borderRadius: '6px',
                color: '#f8fafc',
                fontSize: '13px',
              }}
            >
              <option value="ALL">All Statuses</option>
              <option value="DRAFT">DRAFT</option>
              <option value="VALIDATED">VALIDATED</option>
              <option value="CONFIRMED">CONFIRMED</option>
              <option value="REVIEW_REQUIRED">REVIEW_REQUIRED</option>
              <option value="CONTRADICTED">CONTRADICTED</option>
              <option value="STALE">STALE</option>
            </select>
          </div>

          {/* Syntheses Table */}
          <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', overflow: 'hidden' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid #1e293b', background: 'rgba(255,255,255,0.02)', color: '#94a3b8' }}>
                  <th style={{ padding: '12px 16px' }}>Synthesis ID / Name</th>
                  <th style={{ padding: '12px 16px' }}>Type</th>
                  <th style={{ padding: '12px 16px' }}>Status</th>
                  <th style={{ padding: '12px 16px' }}>Conclusion</th>
                  <th style={{ padding: '12px 16px' }}>Confidence</th>
                  <th style={{ padding: '12px 16px' }}>Cases</th>
                  <th style={{ padding: '12px 16px', textAlign: 'right' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {filteredSyntheses.length === 0 ? (
                  <tr>
                    <td colSpan={7} style={{ padding: '32px', textAlign: 'center', color: '#64748b' }}>
                      No syntheses found matching criteria.
                    </td>
                  </tr>
                ) : (
                  filteredSyntheses.map((s) => (
                    <tr
                      key={s.synthesis_id}
                      style={{ borderBottom: '1px solid #1e293b', cursor: 'pointer' }}
                      onClick={() => inspectSynthesis(s)}
                    >
                      <td style={{ padding: '12px 16px' }}>
                        <div style={{ fontWeight: 600, color: '#f8fafc' }}>{s.name}</div>
                        <div style={{ fontSize: '11px', color: '#64748b' }}>{s.synthesis_id}</div>
                      </td>
                      <td style={{ padding: '12px 16px' }}>
                        <Badge variant="purple">{s.synthesis_type}</Badge>
                      </td>
                      <td style={{ padding: '12px 16px' }}>
                        <Badge variant={s.status === 'CONFIRMED' || s.status === 'VALIDATED' ? 'success' : s.status === 'CONTRADICTED' ? 'error' : 'warning'}>
                          {s.status}
                        </Badge>
                      </td>
                      <td style={{ padding: '12px 16px' }}>
                        <span style={{ fontWeight: 600, color: s.conclusion === 'CONTRADICTED' ? '#ef4444' : s.conclusion === 'CONFIRMED' ? '#10b981' : '#f8fafc' }}>
                          {s.conclusion}
                        </span>
                      </td>
                      <td style={{ padding: '12px 16px', fontWeight: 600 }}>
                        {(s.confidence * 100).toFixed(0)}%
                      </td>
                      <td style={{ padding: '12px 16px' }}>
                        <span style={{ color: '#94a3b8' }}>{s.case_references?.length || 0} linked</span>
                      </td>
                      <td style={{ padding: '12px 16px', textAlign: 'right' }}>
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            handleEvaluate(s.synthesis_id);
                          }}
                          style={{
                            padding: '6px 12px',
                            background: '#1e293b',
                            border: '1px solid #334155',
                            borderRadius: '4px',
                            color: '#3b82f6',
                            cursor: 'pointer',
                            fontSize: '12px',
                            fontWeight: 600,
                          }}
                        >
                          Evaluate
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab: Security Posture Timeline */}
      {activeTab === 'posture' && (
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <h3 style={{ margin: 0, fontSize: '16px', fontWeight: 600 }}>Evidence-Backed Posture Snapshots</h3>
            <button
              onClick={handleCapturePosture}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '8px 14px',
                background: '#10b981',
                border: 'none',
                borderRadius: '6px',
                color: '#fff',
                cursor: 'pointer',
                fontSize: '13px',
                fontWeight: 600,
              }}
            >
              <Activity size={14} />
              Capture Posture Snapshot
            </button>
          </div>

          <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
            <p style={{ fontSize: '13px', color: '#94a3b8', margin: '0 0 16px 0' }}>
              Posture snapshots record point-in-time evidence-backed conclusions without numeric risk scoring.
            </p>
            {snapshots.length === 0 ? (
              <div style={{ textAlign: 'center', padding: '32px', color: '#64748b' }}>
                No posture snapshots captured yet in this session. Click "Capture Posture Snapshot" above.
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {snapshots.map((snap) => (
                  <div key={snap.snapshot_id} style={{ padding: '14px', background: '#0b0f17', border: '1px solid #1e293b', borderRadius: '6px' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <div style={{ fontWeight: 600, color: '#3b82f6' }}>{snap.snapshot_id}</div>
                      <Badge variant="info">As of: {new Date(snap.as_of).toLocaleTimeString()}</Badge>
                    </div>
                    <div style={{ marginTop: '8px', fontSize: '12px', color: '#94a3b8' }}>
                      Scope: {snap.scope} | Env: {snap.environment} | Supported Cases: {snap.supported_cases?.length || 0}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab: Temporal Comparison */}
      {activeTab === 'compare' && (
        <div>
          <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px', marginBottom: '20px' }}>
            <h3 style={{ margin: '0 0 12px 0', fontSize: '16px', fontWeight: 600 }}>Compare Posture Across Time</h3>
            <p style={{ fontSize: '13px', color: '#94a3b8', margin: '0 0 16px 0' }}>
              Select Snapshot A (older baseline) and Snapshot B (current state) to categorize posture delta.
            </p>
            <div style={{ display: 'flex', gap: '16px', alignItems: 'center' }}>
              <input
                type="text"
                placeholder="Snapshot A ID (e.g. snap-123)"
                value={snapshotA}
                onChange={(e) => setSnapshotA(e.target.value)}
                style={{ flex: 1, padding: '8px 12px', background: '#0b0f17', border: '1px solid #1e293b', borderRadius: '6px', color: '#f8fafc' }}
              />
              <ArrowRight size={18} style={{ color: '#64748b' }} />
              <input
                type="text"
                placeholder="Snapshot B ID (e.g. snap-456)"
                value={snapshotB}
                onChange={(e) => setSnapshotB(e.target.value)}
                style={{ flex: 1, padding: '8px 12px', background: '#0b0f17', border: '1px solid #1e293b', borderRadius: '6px', color: '#f8fafc' }}
              />
              <button
                onClick={handleCompareSnapshots}
                style={{ padding: '8px 16px', background: '#3b82f6', border: 'none', borderRadius: '6px', color: '#fff', cursor: 'pointer', fontWeight: 600 }}
              >
                Compare
              </button>
            </div>
          </div>

          {postureDelta && (
            <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '12px' }}>
                <span style={{ fontSize: '18px', fontWeight: 700 }}>Posture Change Category:</span>
                <Badge variant={postureDelta.category === 'IMPROVED' ? 'success' : postureDelta.category === 'DEGRADED' ? 'error' : 'warning'}>
                  {postureDelta.category}
                </Badge>
              </div>
              <p style={{ fontSize: '14px', color: '#cbd5e1' }}>{postureDelta.analysis_summary}</p>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '12px', marginTop: '16px' }}>
                <div style={{ padding: '12px', background: '#0b0f17', borderRadius: '6px' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>New Verified Cases</div>
                  <div style={{ fontSize: '16px', fontWeight: 700, color: '#10b981' }}>{postureDelta.new_cases?.length || 0}</div>
                </div>
                <div style={{ padding: '12px', background: '#0b0f17', borderRadius: '6px' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>Expired Cases</div>
                  <div style={{ fontSize: '16px', fontWeight: 700, color: '#ef4444' }}>{postureDelta.expired_cases?.length || 0}</div>
                </div>
                <div style={{ padding: '12px', background: '#0b0f17', borderRadius: '6px' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>New Contradictions</div>
                  <div style={{ fontSize: '16px', fontWeight: 700, color: '#ef4444' }}>{postureDelta.new_contradictions?.length || 0}</div>
                </div>
                <div style={{ padding: '12px', background: '#0b0f17', borderRadius: '6px' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>Resolved Gaps</div>
                  <div style={{ fontSize: '16px', fontWeight: 700, color: '#10b981' }}>{postureDelta.resolved_gaps?.length || 0}</div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Tab: Review Queue */}
      {activeTab === 'review_queue' && (
        <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
          <h3 style={{ margin: '0 0 12px 0', fontSize: '16px', fontWeight: 600 }}>Human Analyst Review Queue</h3>
          <p style={{ fontSize: '13px', color: '#94a3b8', margin: '0 0 16px 0' }}>
            Syntheses requiring human certification. Automated bots and AI models are strictly prohibited from review actions.
          </p>
          {reviewQueue.length === 0 ? (
            <div style={{ textAlign: 'center', padding: '32px', color: '#64748b' }}>
              Zero syntheses currently awaiting review. All current claims validated.
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {reviewQueue.map((r) => (
                <div key={r.synthesis_id} style={{ padding: '14px', background: '#0b0f17', border: '1px solid #1e293b', borderRadius: '6px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div>
                    <div style={{ fontWeight: 600, color: '#f8fafc' }}>{r.name}</div>
                    <div style={{ fontSize: '12px', color: '#94a3b8' }}>{r.synthesis_id} | Objective: {r.objective}</div>
                  </div>
                  <button
                    onClick={() => {
                      setSelectedSynthesis(r);
                      setShowReviewModal(true);
                    }}
                    style={{ padding: '6px 14px', background: '#3b82f6', border: 'none', borderRadius: '4px', color: '#fff', cursor: 'pointer', fontWeight: 600 }}
                  >
                    Certify Review
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Synthesis Detail Drawer */}
      {selectedSynthesis && (
        <div
          style={{
            position: 'fixed',
            right: 0,
            top: 0,
            bottom: 0,
            width: '540px',
            background: '#0d1322',
            borderLeft: '1px solid #1e293b',
            boxShadow: '-10px 0 30px rgba(0,0,0,0.5)',
            zIndex: 1000,
            display: 'flex',
            flexDirection: 'column',
          }}
        >
          <div style={{ padding: '20px', borderBottom: '1px solid #1e293b', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div>
              <h2 style={{ fontSize: '18px', fontWeight: 700, margin: 0 }}>{selectedSynthesis.name}</h2>
              <div style={{ fontSize: '12px', color: '#94a3b8' }}>{selectedSynthesis.synthesis_id}</div>
            </div>
            <button
              onClick={() => setSelectedSynthesis(null)}
              style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
            >
              <X size={20} />
            </button>
          </div>

          <div style={{ padding: '20px', overflowY: 'auto', flex: 1, fontSize: '13px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <div>
              <div style={{ fontSize: '11px', color: '#94a3b8', fontWeight: 600, marginBottom: '4px' }}>OBJECTIVE</div>
              <div style={{ padding: '10px', background: '#131c2e', borderRadius: '6px', color: '#cbd5e1' }}>
                {selectedSynthesis.objective}
              </div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
              <div>
                <div style={{ fontSize: '11px', color: '#94a3b8', fontWeight: 600 }}>STATUS</div>
                <Badge variant={selectedSynthesis.status === 'CONFIRMED' ? 'success' : 'warning'}>
                  {selectedSynthesis.status}
                </Badge>
              </div>
              <div>
                <div style={{ fontSize: '11px', color: '#94a3b8', fontWeight: 600 }}>CONCLUSION</div>
                <div style={{ fontWeight: 600, color: '#f8fafc' }}>{selectedSynthesis.conclusion}</div>
              </div>
            </div>

            {coverageData && (
              <div>
                <div style={{ fontSize: '11px', color: '#94a3b8', fontWeight: 600, marginBottom: '6px' }}>
                  13D COVERAGE: {coverageData.overall_coverage_pct}%
                </div>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                  {Object.entries(coverageData.dimensions || {}).map(([k, v]) => (
                    <span key={k} style={{ padding: '3px 6px', background: '#1e293b', borderRadius: '4px', fontSize: '10px' }}>
                      {k}: {v.state}
                    </span>
                  ))}
                </div>
              </div>
            )}

            <div>
              <div style={{ fontSize: '11px', color: '#94a3b8', fontWeight: 600, marginBottom: '6px' }}>
                ACTIVE GAPS ({gapsData.length})
              </div>
              {gapsData.length === 0 ? (
                <div style={{ color: '#10b981' }}>Zero open gaps.</div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  {gapsData.map((g) => (
                    <div key={g.gap_id} style={{ padding: '8px', background: '#131c2e', borderRadius: '4px', borderLeft: '3px solid #eab308' }}>
                      <div style={{ fontWeight: 600, color: '#eab308' }}>{g.gap_type}</div>
                      <div style={{ color: '#94a3b8', fontSize: '11px' }}>{g.description}</div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div style={{ display: 'flex', gap: '10px', marginTop: '10px' }}>
              <button
                onClick={() => handleEvaluate(selectedSynthesis.synthesis_id)}
                style={{ flex: 1, padding: '10px', background: '#3b82f6', border: 'none', borderRadius: '6px', color: '#fff', fontWeight: 600, cursor: 'pointer' }}
              >
                Execute Evaluation
              </button>
              <button
                onClick={() => setShowReviewModal(true)}
                style={{ flex: 1, padding: '10px', background: '#10b981', border: 'none', borderRadius: '6px', color: '#fff', fontWeight: 600, cursor: 'pointer' }}
              >
                Analyst Certification
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Review Modal */}
      {showReviewModal && selectedSynthesis && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.7)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1100 }}>
          <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '24px', width: '480px' }}>
            <h3 style={{ margin: '0 0 16px 0', fontSize: '18px', fontWeight: 700 }}>Certify Security Synthesis</h3>
            <div style={{ marginBottom: '12px' }}>
              <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '4px' }}>Human Reviewer Name</label>
              <input
                type="text"
                placeholder="e.g. Alice Smith (Security Lead)"
                value={reviewerName}
                onChange={(e) => setReviewerName(e.target.value)}
                style={{ width: '100%', padding: '8px', background: '#0b0f17', border: '1px solid #334155', borderRadius: '6px', color: '#f8fafc' }}
              />
            </div>
            <div style={{ marginBottom: '12px' }}>
              <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '4px' }}>Action</label>
              <select
                value={reviewAction}
                onChange={(e) => setReviewAction(e.target.value)}
                style={{ width: '100%', padding: '8px', background: '#0b0f17', border: '1px solid #334155', borderRadius: '6px', color: '#f8fafc' }}
              >
                <option value="CONFIRM">CONFIRM</option>
                <option value="CHALLENGE">CHALLENGE</option>
                <option value="INVALIDATE">INVALIDATE</option>
                <option value="REVALIDATE">REVALIDATE</option>
              </select>
            </div>
            <div style={{ marginBottom: '16px' }}>
              <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '4px' }}>Certification Notes</label>
              <textarea
                rows={3}
                placeholder="Auditable justification for this certification decision..."
                value={reviewNotes}
                onChange={(e) => setReviewNotes(e.target.value)}
                style={{ width: '100%', padding: '8px', background: '#0b0f17', border: '1px solid #334155', borderRadius: '6px', color: '#f8fafc' }}
              />
            </div>
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
              <button onClick={() => setShowReviewModal(false)} style={{ padding: '8px 14px', background: '#1e293b', border: 'none', borderRadius: '6px', color: '#94a3b8', cursor: 'pointer' }}>
                Cancel
              </button>
              <button onClick={handleReviewSubmit} style={{ padding: '8px 16px', background: '#10b981', border: 'none', borderRadius: '6px', color: '#fff', fontWeight: 600, cursor: 'pointer' }}>
                Submit Certification
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Create Modal */}
      {showCreateModal && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.7)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1100 }}>
          <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '24px', width: '520px' }}>
            <h3 style={{ margin: '0 0 16px 0', fontSize: '18px', fontWeight: 700 }}>New Cross-Case Synthesis</h3>
            <form onSubmit={handleCreateSynthesis}>
              <div style={{ marginBottom: '12px' }}>
                <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '4px' }}>Synthesis Name</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Core API Authentication & Authorization Synthesis"
                  value={newSynth.name}
                  onChange={(e) => setNewSynth({ ...newSynth, name: e.target.value })}
                  style={{ width: '100%', padding: '8px', background: '#0b0f17', border: '1px solid #334155', borderRadius: '6px', color: '#f8fafc' }}
                />
              </div>
              <div style={{ marginBottom: '12px' }}>
                <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '4px' }}>Auditable Security Objective</label>
                <textarea
                  rows={2}
                  required
                  placeholder="Specific verifiable statement: e.g. Verify that all API endpoints require valid JWTs."
                  value={newSynth.objective}
                  onChange={(e) => setNewSynth({ ...newSynth, objective: e.target.value })}
                  style={{ width: '100%', padding: '8px', background: '#0b0f17', border: '1px solid #334155', borderRadius: '6px', color: '#f8fafc' }}
                />
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', marginBottom: '12px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '4px' }}>Scope</label>
                  <input
                    type="text"
                    value={newSynth.scope}
                    onChange={(e) => setNewSynth({ ...newSynth, scope: e.target.value })}
                    style={{ width: '100%', padding: '8px', background: '#0b0f17', border: '1px solid #334155', borderRadius: '6px', color: '#f8fafc' }}
                  />
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '4px' }}>Logic Rule</label>
                  <select
                    value={newSynth.logic}
                    onChange={(e) => setNewSynth({ ...newSynth, logic: e.target.value })}
                    style={{ width: '100%', padding: '8px', background: '#0b0f17', border: '1px solid #334155', borderRadius: '6px', color: '#f8fafc' }}
                  >
                    <option value="ALL">ALL (All required cases must confirm)</option>
                    <option value="ANY">ANY (At least one must confirm)</option>
                    <option value="AT_LEAST_N">AT_LEAST_N</option>
                    <option value="CONDITIONAL">CONDITIONAL</option>
                  </select>
                </div>
              </div>
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '20px' }}>
                <button type="button" onClick={() => setShowCreateModal(false)} style={{ padding: '8px 14px', background: '#1e293b', border: 'none', borderRadius: '6px', color: '#94a3b8', cursor: 'pointer' }}>
                  Cancel
                </button>
                <button type="submit" style={{ padding: '8px 16px', background: '#3b82f6', border: 'none', borderRadius: '6px', color: '#fff', fontWeight: 600, cursor: 'pointer' }}>
                  Create Synthesis
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
