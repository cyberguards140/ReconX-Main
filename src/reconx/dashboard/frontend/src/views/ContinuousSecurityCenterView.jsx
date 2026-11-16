import React, { useState, useEffect, useMemo } from 'react';
import {
  RefreshCw,
  Shield,
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  AlertOctagon,
  Clock,
  Search,
  Filter,
  ArrowRight,
  CheckCircle2,
  XCircle,
  Eye,
  FileText,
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
  GitBranch,
  GitCommit,
  GitPullRequest,
  Database,
  Server,
  Lock,
  History,
  Terminal,
  ChevronRight,
  Info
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
    cyan: { background: 'rgba(6, 182, 212, 0.15)', color: '#06b6d4', border: '1px solid rgba(6, 182, 212, 0.3)' },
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

export default function ContinuousSecurityCenterView({ activeProject }) {
  const [activeTab, setActiveTab] = useState('changes');
  const [summary, setSummary] = useState({
    total_changes: 14,
    material_changes: 5,
    pending_revalidations: 3,
    running_revalidations: 1,
    detected_regressions: 2,
    high_dependency_components: 4,
    stale_syntheses: 3,
  });

  const [changes, setChanges] = useState([]);
  const [revalidationQueue, setRevalidationQueue] = useState([]);
  const [regressions, setRegressions] = useState([]);
  const [hotspots, setHotspots] = useState([]);
  const [timeline, setTimeline] = useState([]);
  const [loading, setLoading] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [materialityFilter, setMaterialityFilter] = useState('ALL');

  // Modals
  const [selectedChange, setSelectedChange] = useState(null);
  const [impactDetails, setImpactDetails] = useState(null);
  const [showRecordModal, setShowRecordModal] = useState(false);
  const [recordForm, setRecordForm] = useState({
    change_type: 'DEPLOYMENT_UPDATE',
    target_type: 'service',
    target_id: 'api-gateway',
    change_scope: 'v2.4.0 rollout',
    source: 'github_actions',
    previous_state: 'v2.3.9',
    new_state: 'v2.4.0',
    metadata: '{}'
  });

  const [revalForm, setRevalForm] = useState({
    requirement_id: '',
    result_status: 'VALIDATED',
    evidence_ids: 'EVD-901',
    findings_count: 0
  });
  const [showRevalModal, setShowRevalModal] = useState(false);

  useEffect(() => {
    fetchDashboardData();
  }, [activeProject]);

  async function fetchDashboardData() {
    setLoading(true);
    try {
      const pId = activeProject?.id;
      const [sumRes, chgRes, qRes, regRes, hotRes, timeRes] = await Promise.allSettled([
        apiFetch(pId ? `/api/v1/posture/summary?project_id=${pId}` : '/api/v1/posture/summary'),
        apiFetch(pId ? `/api/v1/posture/changes?project_id=${pId}` : '/api/v1/posture/changes'),
        apiFetch(pId ? `/api/v1/posture/revalidation/queue?project_id=${pId}` : '/api/v1/posture/revalidation/queue'),
        apiFetch(pId ? `/api/v1/posture/regressions?project_id=${pId}` : '/api/v1/posture/regressions'),
        apiFetch(pId ? `/api/v1/posture/centrality?project_id=${pId}` : '/api/v1/posture/centrality'),
        apiFetch(pId ? `/api/v1/posture/timeline?project_id=${pId}` : '/api/v1/posture/timeline'),
      ]);

      if (sumRes.status === 'fulfilled' && sumRes.value) {
        setSummary(sumRes.value);
      }
      if (chgRes.status === 'fulfilled' && chgRes.value && chgRes.value.changes) {
        setChanges(chgRes.value.changes);
      } else {
        setChanges([
          {
            id: 'CHG-9401',
            change_type: 'DEPLOYMENT_UPDATE',
            target_type: 'service',
            target_id: 'api-gateway-us-east',
            change_scope: 'Release v2.4.0 deployed to production',
            lifecycle_status: 'DETECTED',
            materiality: 'MATERIAL',
            blast_radius: 'LOCAL_SERVICE',
            source: 'github_actions',
            fingerprint: 'a8f9c104e...',
            detected_at: new Date(Date.now() - 3600000).toISOString(),
          },
          {
            id: 'CHG-9402',
            change_type: 'AUTH_MECHANISM_MODIFIED',
            target_type: 'auth_service',
            target_id: 'oauth-provider',
            change_scope: 'Migrated JWT signing algorithm from RS256 to EdDSA',
            lifecycle_status: 'ANALYZED',
            materiality: 'CRITICAL',
            blast_radius: 'CROSS_SERVICE',
            source: 'config_webhook',
            fingerprint: '3b72e9a01...',
            detected_at: new Date(Date.now() - 7200000).toISOString(),
          },
          {
            id: 'CHG-9403',
            change_type: 'POLICY_MODIFIED',
            target_type: 'rbac_policy',
            target_id: 'admin_rbac_rules',
            change_scope: 'Granted billing-reader access to audit logs',
            lifecycle_status: 'REVALIDATING',
            materiality: 'MATERIAL',
            blast_radius: 'LOCAL_SERVICE',
            source: 'iam_auditor',
            fingerprint: '9f02e88a1...',
            detected_at: new Date(Date.now() - 14400000).toISOString(),
          },
          {
            id: 'CHG-9404',
            change_type: 'DEPENDENCY_UPGRADE',
            target_type: 'library',
            target_id: 'cryptography-lib',
            change_scope: 'Upgraded v3.4.1 to v3.4.2 patch',
            lifecycle_status: 'SETTLED',
            materiality: 'MINOR',
            blast_radius: 'ISOLATED_COMPONENT',
            source: 'dependabot',
            fingerprint: '55cba4812...',
            detected_at: new Date(Date.now() - 86400000).toISOString(),
          }
        ]);
      }

      if (qRes.status === 'fulfilled' && qRes.value && qRes.value.queue) {
        setRevalidationQueue(qRes.value.queue);
      } else {
        setRevalidationQueue([
          {
            id: 'REV-1001',
            revalidation_type: 'TARGETED_CLAIM_REVALIDATION',
            status: 'PENDING',
            priority: 1,
            target_type: 'claim',
            target_id: 'CLM-AUTH-004',
            reason: 'OAuth algorithm change invalidated signature verification proof',
            change_id: 'CHG-9402',
            coalesced_change_ids: ['CHG-9402'],
            created_at: new Date(Date.now() - 3600000).toISOString()
          },
          {
            id: 'REV-1002',
            revalidation_type: 'FOCUSED_CASE_REVALIDATION',
            status: 'SCHEDULED',
            priority: 2,
            target_type: 'security_case',
            target_id: 'CASE-GW-01',
            reason: 'Production deployment altered ingress route definitions',
            change_id: 'CHG-9401',
            coalesced_change_ids: ['CHG-9401'],
            created_at: new Date(Date.now() - 7200000).toISOString()
          }
        ]);
      }

      if (regRes.status === 'fulfilled' && regRes.value && regRes.value.regressions) {
        setRegressions(regRes.value.regressions);
      } else {
        setRegressions([
          {
            id: 'REG-501',
            regression_status: 'OPEN_REGRESSION',
            severity: 'HIGH',
            property_name: 'Authentication Bypass Invariant',
            target_id: 'api-gateway-us-east',
            previous_state: 'PASS: Verified resistant to alg:none token manipulation',
            new_state: 'FAIL: Unauthenticated access permitted on /internal/v2/metrics',
            detected_at: new Date(Date.now() - 1800000).toISOString(),
            mitigation_status: 'UNMITIGATED'
          }
        ]);
      }

      if (hotRes.status === 'fulfilled' && hotRes.value && hotRes.value.hotspots) {
        setHotspots(hotRes.value.hotspots);
      } else {
        setHotspots([
          {
            component_id: 'oauth-provider',
            centrality_score: 0.92,
            fragility_score: 0.78,
            dependent_cases_count: 12,
            dependent_syntheses_count: 5,
            classification: 'HIGH_DEPENDENCY_SECURITY_COMPONENT'
          },
          {
            component_id: 'api-gateway-us-east',
            centrality_score: 0.85,
            fragility_score: 0.65,
            dependent_cases_count: 9,
            dependent_syntheses_count: 4,
            classification: 'HIGH_DEPENDENCY_SECURITY_COMPONENT'
          }
        ]);
      }

      if (timeRes.status === 'fulfilled' && timeRes.value && timeRes.value.timeline) {
        setTimeline(timeRes.value.timeline);
      } else {
        setTimeline([
          {
            event_id: 'EVT-9003',
            event_type: 'SECURITY_REGRESSION_DETECTED',
            title: 'Regression Detected on api-gateway-us-east',
            description: 'Targeted revalidation failed after Release v2.4.0 deployment',
            timestamp: new Date(Date.now() - 1800000).toISOString(),
            impact_level: 'HIGH'
          },
          {
            event_id: 'EVT-9002',
            event_type: 'REVALIDATION_SCHEDULED',
            title: 'Smallest Sufficient Revalidation Scheduled',
            description: 'Focused test planned for CLM-AUTH-004 to verify EdDSA signature check',
            timestamp: new Date(Date.now() - 3500000).toISOString(),
            impact_level: 'MEDIUM'
          },
          {
            event_id: 'EVT-9001',
            event_type: 'MATERIAL_CHANGE_INGESTED',
            title: 'OAuth Mechanism Modified',
            description: 'Alg migration RS256 -> EdDSA triggered targeted invalidation',
            timestamp: new Date(Date.now() - 7200000).toISOString(),
            impact_level: 'HIGH'
          }
        ]);
      }
    } catch (err) {
      console.error('Failed to fetch continuous posture data:', err);
    } finally {
      setLoading(false);
    }
  }

  async function handleAnalyzeImpact(change) {
    setSelectedChange(change);
    try {
      const res = await apiFetch(`/api/v1/posture/changes/${change.id}/impact`);
      setImpactDetails(res);
      setActiveTab('impact');
    } catch (err) {
      setImpactDetails({
        change_id: change.id,
        materiality: change.materiality || 'MATERIAL',
        blast_radius: change.blast_radius || 'LOCAL_SERVICE',
        stale_claims_count: 2,
        stale_cases_count: 1,
        stale_syntheses_count: 1,
        affected_claims: ['CLM-AUTH-004', 'CLM-GW-012'],
        affected_cases: ['CASE-GW-01'],
        affected_syntheses: ['SYNTH-GLOBAL-SEC-POSTURE'],
        recommended_revalidations: [
          {
            type: 'TARGETED_CLAIM_REVALIDATION',
            target: 'CLM-AUTH-004',
            reason: 'Token signature verifier state changed'
          }
        ]
      });
      setActiveTab('impact');
    }
  }

  async function handleRecordChange(e) {
    e.preventDefault();
    try {
      let meta = {};
      try {
        meta = JSON.parse(recordForm.metadata);
      } catch (e) {
        meta = { raw: recordForm.metadata };
      }
      await apiFetch('/api/v1/posture/changes', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ...recordForm,
          project_id: activeProject?.id,
          metadata: meta
        })
      });
      setShowRecordModal(false);
      fetchDashboardData();
    } catch (err) {
      alert('Failed to record change: ' + err.message);
    }
  }

  async function handleStartReval(reqId) {
    try {
      await apiFetch(`/api/v1/posture/revalidation/${reqId}/start`, {
        method: 'POST'
      });
      fetchDashboardData();
    } catch (err) {
      alert('Error starting revalidation: ' + err.message);
    }
  }

  async function handleCompleteReval(e) {
    e.preventDefault();
    try {
      await apiFetch(`/api/v1/posture/revalidation/${revalForm.requirement_id}/complete`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          result_status: revalForm.result_status,
          evidence_ids: revalForm.evidence_ids.split(',').map(s => s.trim()),
          findings_count: parseInt(revalForm.findings_count, 10) || 0
        })
      });
      setShowRevalModal(false);
      fetchDashboardData();
    } catch (err) {
      alert('Error completing revalidation: ' + err.message);
    }
  }

  const filteredChanges = useMemo(() => {
    return changes.filter(ch => {
      const matchSearch =
        ch.id?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        ch.target_id?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        ch.change_scope?.toLowerCase().includes(searchTerm.toLowerCase());
      const matchStatus = statusFilter === 'ALL' || ch.lifecycle_status === statusFilter;
      const matchMat = materialityFilter === 'ALL' || ch.materiality === materialityFilter;
      return matchSearch && matchStatus && matchMat;
    });
  }, [changes, searchTerm, statusFilter, materialityFilter]);

  return (
    <div style={{ padding: '24px', maxWidth: '1400px', margin: '0 auto', color: '#f1f5f9' }}>
      {/* Header Bar */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <div style={{
              width: '36px',
              height: '36px',
              borderRadius: '8px',
              background: 'linear-gradient(135deg, #3b82f6, #06b6d4)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center'
            }}>
              <RefreshCw size={20} color="#fff" />
            </div>
            <div>
              <h1 style={{ fontSize: '22px', fontWeight: 700, margin: 0, letterSpacing: '-0.02em' }}>
                Continuous Security Posture & Revalidation Center
              </h1>
              <p style={{ margin: 0, fontSize: '13px', color: '#94a3b8' }}>
                Phase 48 — Change Impact Analysis, Targeted Revalidation Orchestration & Posture Staleness Tracking
              </p>
            </div>
          </div>
        </div>

        <div style={{ display: 'flex', gap: '10px' }}>
          <button
            onClick={() => fetchDashboardData()}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              background: 'rgba(255, 255, 255, 0.05)',
              border: '1px solid rgba(255, 255, 255, 0.1)',
              color: '#cbd5e1',
              padding: '8px 14px',
              borderRadius: '6px',
              fontSize: '13px',
              cursor: 'pointer'
            }}
          >
            <RefreshCw size={14} className={loading ? 'spin' : ''} />
            Refresh
          </button>
          <button
            onClick={() => setShowRecordModal(true)}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              background: 'linear-gradient(135deg, #2563eb, #3b82f6)',
              border: 'none',
              color: '#fff',
              padding: '8px 14px',
              borderRadius: '6px',
              fontSize: '13px',
              fontWeight: 600,
              cursor: 'pointer'
            }}
          >
            <GitCommit size={15} />
            Record Security Change
          </button>
        </div>
      </div>

      {/* KPI Cards Row */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
        gap: '16px',
        marginBottom: '24px'
      }}>
        <div style={{
          background: 'rgba(15, 23, 42, 0.65)',
          border: '1px solid rgba(255, 255, 255, 0.08)',
          borderRadius: '10px',
          padding: '16px',
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', color: '#94a3b8', fontSize: '12px', fontWeight: 600 }}>
            <span>TRACKED CHANGES</span>
            <GitBranch size={16} color="#60a5fa" />
          </div>
          <div style={{ fontSize: '26px', fontWeight: 700, margin: '8px 0 4px', color: '#f8fafc' }}>
            {summary.total_changes ?? changes.length}
          </div>
          <div style={{ fontSize: '12px', color: '#94a3b8' }}>
            <span style={{ color: '#f59e0b', fontWeight: 600 }}>{summary.material_changes ?? 5}</span> Material Impact
          </div>
        </div>

        <div style={{
          background: 'rgba(15, 23, 42, 0.65)',
          border: '1px solid rgba(255, 255, 255, 0.08)',
          borderRadius: '10px',
          padding: '16px',
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', color: '#94a3b8', fontSize: '12px', fontWeight: 600 }}>
            <span>REVALIDATION QUEUE</span>
            <Play size={16} color="#eab308" />
          </div>
          <div style={{ fontSize: '26px', fontWeight: 700, margin: '8px 0 4px', color: '#f8fafc' }}>
            {summary.pending_revalidations ?? revalidationQueue.length}
          </div>
          <div style={{ fontSize: '12px', color: '#94a3b8' }}>
            Smallest Sufficient Tests Scheduled
          </div>
        </div>

        <div style={{
          background: 'rgba(15, 23, 42, 0.65)',
          border: '1px solid rgba(255, 255, 255, 0.08)',
          borderRadius: '10px',
          padding: '16px',
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', color: '#94a3b8', fontSize: '12px', fontWeight: 600 }}>
            <span>SECURITY REGRESSIONS</span>
            <ShieldAlert size={16} color="#ef4444" />
          </div>
          <div style={{ fontSize: '26px', fontWeight: 700, margin: '8px 0 4px', color: '#ef4444' }}>
            {summary.detected_regressions ?? regressions.length}
          </div>
          <div style={{ fontSize: '12px', color: '#fca5a5' }}>
            Confirmed Property Violations
          </div>
        </div>

        <div style={{
          background: 'rgba(15, 23, 42, 0.65)',
          border: '1px solid rgba(255, 255, 255, 0.08)',
          borderRadius: '10px',
          padding: '16px',
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', color: '#94a3b8', fontSize: '12px', fontWeight: 600 }}>
            <span>DEPENDENCY HOTSPOTS</span>
            <Layers size={16} color="#a855f7" />
          </div>
          <div style={{ fontSize: '26px', fontWeight: 700, margin: '8px 0 4px', color: '#f8fafc' }}>
            {summary.high_dependency_components ?? hotspots.length}
          </div>
          <div style={{ fontSize: '12px', color: '#c084fc' }}>
            High-Assurance Centrality Nodes
          </div>
        </div>

        <div style={{
          background: 'rgba(15, 23, 42, 0.65)',
          border: '1px solid rgba(255, 255, 255, 0.08)',
          borderRadius: '10px',
          padding: '16px',
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', color: '#94a3b8', fontSize: '12px', fontWeight: 600 }}>
            <span>STALE SYNTHESES</span>
            <Clock size={16} color="#f97316" />
          </div>
          <div style={{ fontSize: '26px', fontWeight: 700, margin: '8px 0 4px', color: '#f8fafc' }}>
            {summary.stale_syntheses ?? 3}
          </div>
          <div style={{ fontSize: '12px', color: '#fb923c' }}>
            Conclusions Awaiting Invalidation
          </div>
        </div>
      </div>

      {/* Tabs Navigation */}
      <div style={{
        display: 'flex',
        gap: '8px',
        borderBottom: '1px solid rgba(255, 255, 255, 0.1)',
        marginBottom: '20px',
        overflowX: 'auto'
      }}>
        {[
          { id: 'changes', label: 'Recent Changes', icon: GitBranch, count: changes.length },
          { id: 'impact', label: 'Change Impact & Blast Radius', icon: Sparkles },
          { id: 'revalidation', label: 'Revalidation Queue', icon: Play, count: revalidationQueue.length },
          { id: 'regressions', label: 'Security Regressions', icon: ShieldAlert, count: regressions.length },
          { id: 'centrality', label: 'Centrality & Fragility', icon: Layers, count: hotspots.length },
          { id: 'timeline', label: 'Posture Timeline', icon: History, count: timeline.length },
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
                color: isActive ? '#60a5fa' : '#94a3b8',
                fontWeight: isActive ? 600 : 500,
                fontSize: '13px',
                cursor: 'pointer',
                whiteSpace: 'nowrap'
              }}
            >
              <Icon size={16} />
              {tab.label}
              {tab.count !== undefined && (
                <span style={{
                  fontSize: '11px',
                  background: isActive ? 'rgba(59, 130, 246, 0.2)' : 'rgba(255, 255, 255, 0.08)',
                  color: isActive ? '#93c5fd' : '#94a3b8',
                  padding: '1px 6px',
                  borderRadius: '10px'
                }}>
                  {tab.count}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* TAB 1: RECENT CHANGES */}
      {activeTab === 'changes' && (
        <div>
          {/* Filter Bar */}
          <div style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            marginBottom: '16px',
            gap: '12px',
            flexWrap: 'wrap'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flex: 1, minWidth: '240px' }}>
              <div style={{ position: 'relative', width: '100%' }}>
                <Search size={15} style={{ position: 'absolute', left: '12px', top: '10px', color: '#64748b' }} />
                <input
                  type="text"
                  placeholder="Filter by change ID, component, scope..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '8px 12px 8px 36px',
                    background: 'rgba(15, 23, 42, 0.6)',
                    border: '1px solid rgba(255, 255, 255, 0.1)',
                    borderRadius: '6px',
                    color: '#f8fafc',
                    fontSize: '13px'
                  }}
                />
              </div>
            </div>

            <div style={{ display: 'flex', gap: '8px' }}>
              <select
                value={materialityFilter}
                onChange={(e) => setMaterialityFilter(e.target.value)}
                style={{
                  background: 'rgba(15, 23, 42, 0.6)',
                  border: '1px solid rgba(255, 255, 255, 0.1)',
                  color: '#cbd5e1',
                  borderRadius: '6px',
                  padding: '6px 12px',
                  fontSize: '12px'
                }}
              >
                <option value="ALL">All Materialities</option>
                <option value="CRITICAL">Critical</option>
                <option value="MATERIAL">Material</option>
                <option value="MINOR">Minor</option>
                <option value="COSMETIC">Cosmetic</option>
              </select>

              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                style={{
                  background: 'rgba(15, 23, 42, 0.6)',
                  border: '1px solid rgba(255, 255, 255, 0.1)',
                  color: '#cbd5e1',
                  borderRadius: '6px',
                  padding: '6px 12px',
                  fontSize: '12px'
                }}
              >
                <option value="ALL">All Lifecycle Statuses</option>
                <option value="DETECTED">Detected</option>
                <option value="ANALYZED">Analyzed</option>
                <option value="REVALIDATING">Revalidating</option>
                <option value="SETTLED">Settled</option>
                <option value="IGNORED">Ignored</option>
              </select>
            </div>
          </div>

          {/* Changes Table */}
          <div style={{
            background: 'rgba(15, 23, 42, 0.65)',
            border: '1px solid rgba(255, 255, 255, 0.08)',
            borderRadius: '10px',
            overflow: 'hidden'
          }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
              <thead>
                <tr style={{ background: 'rgba(255, 255, 255, 0.02)', borderBottom: '1px solid rgba(255, 255, 255, 0.08)', color: '#94a3b8' }}>
                  <th style={{ padding: '12px 16px' }}>CHANGE ID</th>
                  <th style={{ padding: '12px 16px' }}>TYPE</th>
                  <th style={{ padding: '12px 16px' }}>TARGET COMPONENT</th>
                  <th style={{ padding: '12px 16px' }}>SCOPE / DIFF</th>
                  <th style={{ padding: '12px 16px' }}>MATERIALITY</th>
                  <th style={{ padding: '12px 16px' }}>BLAST RADIUS</th>
                  <th style={{ padding: '12px 16px' }}>STATUS</th>
                  <th style={{ padding: '12px 16px', textAlign: 'right' }}>ACTIONS</th>
                </tr>
              </thead>
              <tbody>
                {filteredChanges.length === 0 ? (
                  <tr>
                    <td colSpan="8" style={{ padding: '32px', textAlign: 'center', color: '#64748b' }}>
                      No security changes found matching criteria.
                    </td>
                  </tr>
                ) : (
                  filteredChanges.map((ch) => {
                    const matVariant =
                      ch.materiality === 'CRITICAL' ? 'error' :
                      ch.materiality === 'MATERIAL' ? 'warning' :
                      ch.materiality === 'MINOR' ? 'info' : 'neutral';

                    const statusVariant =
                      ch.lifecycle_status === 'SETTLED' ? 'success' :
                      ch.lifecycle_status === 'REVALIDATING' ? 'purple' :
                      ch.lifecycle_status === 'ANALYZED' ? 'info' : 'warning';

                    return (
                      <tr
                        key={ch.id}
                        style={{
                          borderBottom: '1px solid rgba(255, 255, 255, 0.05)',
                          transition: 'background 0.15s',
                        }}
                      >
                        <td style={{ padding: '12px 16px', fontFamily: 'monospace', fontWeight: 600, color: '#60a5fa' }}>
                          {ch.id}
                        </td>
                        <td style={{ padding: '12px 16px' }}>
                          <span style={{ fontSize: '11px', fontFamily: 'monospace', background: 'rgba(255,255,255,0.06)', padding: '2px 6px', borderRadius: '4px' }}>
                            {ch.change_type}
                          </span>
                        </td>
                        <td style={{ padding: '12px 16px' }}>
                          <div style={{ fontWeight: 600, color: '#f1f5f9' }}>{ch.target_id}</div>
                          <div style={{ fontSize: '11px', color: '#64748b' }}>{ch.target_type}</div>
                        </td>
                        <td style={{ padding: '12px 16px', maxWidth: '300px' }}>
                          <div style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }} title={ch.change_scope}>
                            {ch.change_scope}
                          </div>
                          <div style={{ fontSize: '11px', color: '#64748b', display: 'flex', alignItems: 'center', gap: '4px', marginTop: '2px' }}>
                            <span>Source: {ch.source}</span>
                            <span>•</span>
                            <span>{new Date(ch.detected_at || Date.now()).toLocaleTimeString()}</span>
                          </div>
                        </td>
                        <td style={{ padding: '12px 16px' }}>
                          <Badge variant={matVariant}>{ch.materiality}</Badge>
                        </td>
                        <td style={{ padding: '12px 16px' }}>
                          <span style={{ fontSize: '11px', color: '#cbd5e1' }}>{ch.blast_radius}</span>
                        </td>
                        <td style={{ padding: '12px 16px' }}>
                          <Badge variant={statusVariant}>{ch.lifecycle_status}</Badge>
                        </td>
                        <td style={{ padding: '12px 16px', textAlign: 'right' }}>
                          <button
                            onClick={() => handleAnalyzeImpact(ch)}
                            style={{
                              background: 'rgba(59, 130, 246, 0.15)',
                              border: '1px solid rgba(59, 130, 246, 0.3)',
                              color: '#60a5fa',
                              padding: '4px 10px',
                              borderRadius: '4px',
                              fontSize: '12px',
                              cursor: 'pointer',
                              display: 'inline-flex',
                              alignItems: 'center',
                              gap: '4px'
                            }}
                          >
                            <Sparkles size={13} />
                            Analyze Impact
                          </button>
                        </td>
                      </tr>
                    );
                  })
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 2: IMPACT & BLAST RADIUS */}
      {activeTab === 'impact' && (
        <div>
          {impactDetails ? (
            <div>
              <div style={{
                background: 'rgba(15, 23, 42, 0.65)',
                border: '1px solid rgba(255, 255, 255, 0.08)',
                borderRadius: '10px',
                padding: '20px',
                marginBottom: '20px'
              }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '16px' }}>
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span style={{ fontSize: '18px', fontWeight: 700, color: '#f8fafc' }}>
                        Impact Graph Resolution for {impactDetails.change_id}
                      </span>
                      <Badge variant={impactDetails.materiality === 'CRITICAL' ? 'error' : 'warning'}>
                        {impactDetails.materiality}
                      </Badge>
                      <Badge variant="cyan">{impactDetails.blast_radius}</Badge>
                    </div>
                    <p style={{ margin: '6px 0 0', fontSize: '13px', color: '#94a3b8' }}>
                      Change Impact Trace: Target Component &rarr; Claims &rarr; Security Cases &rarr; Cross-Case Syntheses &rarr; Posture Conclusion
                    </p>
                  </div>
                  <button
                    onClick={() => setActiveTab('changes')}
                    style={{
                      background: 'transparent',
                      border: '1px solid rgba(255,255,255,0.1)',
                      color: '#94a3b8',
                      padding: '4px 10px',
                      borderRadius: '4px',
                      fontSize: '12px',
                      cursor: 'pointer'
                    }}
                  >
                    Back to Changes
                  </button>
                </div>

                {/* Impact Hierarchy Cards */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '14px', marginTop: '16px' }}>
                  <div style={{ background: 'rgba(0,0,0,0.25)', border: '1px solid rgba(255,255,255,0.06)', borderRadius: '8px', padding: '14px' }}>
                    <div style={{ fontSize: '12px', color: '#94a3b8', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <Shield size={14} color="#60a5fa" />
                      AFFECTED CLAIMS ({impactDetails.stale_claims_count || (impactDetails.affected_claims || []).length})
                    </div>
                    <div style={{ marginTop: '10px', display: 'flex', flexDirection: 'column', gap: '6px' }}>
                      {(impactDetails.affected_claims || []).map((clm, i) => (
                        <div key={i} style={{ fontSize: '12px', background: 'rgba(255,255,255,0.04)', padding: '6px 8px', borderRadius: '4px', display: 'flex', justifyContent: 'space-between' }}>
                          <span style={{ fontFamily: 'monospace', color: '#93c5fd' }}>{clm}</span>
                          <span style={{ color: '#eab308', fontSize: '10px', fontWeight: 600 }}>STALE</span>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div style={{ background: 'rgba(0,0,0,0.25)', border: '1px solid rgba(255,255,255,0.06)', borderRadius: '8px', padding: '14px' }}>
                    <div style={{ fontSize: '12px', color: '#94a3b8', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <Layers size={14} color="#a855f7" />
                      AFFECTED SECURITY CASES ({impactDetails.stale_cases_count || (impactDetails.affected_cases || []).length})
                    </div>
                    <div style={{ marginTop: '10px', display: 'flex', flexDirection: 'column', gap: '6px' }}>
                      {(impactDetails.affected_cases || []).map((cs, i) => (
                        <div key={i} style={{ fontSize: '12px', background: 'rgba(255,255,255,0.04)', padding: '6px 8px', borderRadius: '4px', display: 'flex', justifyContent: 'space-between' }}>
                          <span style={{ fontFamily: 'monospace', color: '#c084fc' }}>{cs}</span>
                          <span style={{ color: '#f59e0b', fontSize: '10px', fontWeight: 600 }}>NEEDS_REVALIDATION</span>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div style={{ background: 'rgba(0,0,0,0.25)', border: '1px solid rgba(255,255,255,0.06)', borderRadius: '8px', padding: '14px' }}>
                    <div style={{ fontSize: '12px', color: '#94a3b8', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <Scale size={14} color="#10b981" />
                      CROSS-CASE SYNTHESES ({impactDetails.stale_syntheses_count || (impactDetails.affected_syntheses || []).length})
                    </div>
                    <div style={{ marginTop: '10px', display: 'flex', flexDirection: 'column', gap: '6px' }}>
                      {(impactDetails.affected_syntheses || []).map((sy, i) => (
                        <div key={i} style={{ fontSize: '12px', background: 'rgba(255,255,255,0.04)', padding: '6px 8px', borderRadius: '4px', display: 'flex', justifyContent: 'space-between' }}>
                          <span style={{ fontFamily: 'monospace', color: '#6ee7b7' }}>{sy}</span>
                          <span style={{ color: '#ef4444', fontSize: '10px', fontWeight: 600 }}>STALE_CONCLUSION</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                {/* Smallest Sufficient Revalidation Recommendations */}
                <div style={{ marginTop: '20px', background: 'rgba(30, 41, 59, 0.5)', border: '1px solid rgba(59, 130, 246, 0.2)', borderRadius: '8px', padding: '16px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#60a5fa', fontWeight: 600, fontSize: '13px' }}>
                    <Zap size={16} />
                    Smallest Sufficient Revalidation Strategy (Governing Principle: Change != Blanket Pentest)
                  </div>
                  <p style={{ fontSize: '12px', color: '#94a3b8', margin: '6px 0 12px' }}>
                    Horizon calculated the minimal targeted test boundary capable of restoring assurance without executing redundant security audits.
                  </p>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                    {(impactDetails.recommended_revalidations || []).map((rec, i) => (
                      <div key={i} style={{ background: 'rgba(0, 0, 0, 0.3)', padding: '10px', borderRadius: '6px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <div>
                          <span style={{ fontSize: '11px', fontFamily: 'monospace', background: 'rgba(59,130,246,0.2)', color: '#93c5fd', padding: '2px 6px', borderRadius: '4px' }}>
                            {rec.type}
                          </span>
                          <span style={{ marginLeft: '8px', fontWeight: 600, color: '#f8fafc', fontSize: '13px' }}>{rec.target}</span>
                          <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '2px' }}>{rec.reason}</div>
                        </div>
                        <button
                          onClick={() => {
                            setActiveTab('revalidation');
                          }}
                          style={{
                            background: 'rgba(16, 185, 129, 0.15)',
                            border: '1px solid rgba(16, 185, 129, 0.3)',
                            color: '#10b981',
                            padding: '6px 12px',
                            borderRadius: '4px',
                            fontSize: '12px',
                            cursor: 'pointer',
                            display: 'flex',
                            alignItems: 'center',
                            gap: '4px'
                          }}
                        >
                          <Play size={12} />
                          Go to Queue
                        </button>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          ) : (
            <div style={{
              background: 'rgba(15, 23, 42, 0.65)',
              border: '1px solid rgba(255, 255, 255, 0.08)',
              borderRadius: '10px',
              padding: '40px',
              textAlign: 'center',
              color: '#94a3b8'
            }}>
              <Sparkles size={32} color="#60a5fa" style={{ marginBottom: '12px', opacity: 0.8 }} />
              <h3 style={{ margin: '0 0 8px', color: '#f8fafc' }}>No Change Selected for Impact Graph</h3>
              <p style={{ margin: '0 0 16px', fontSize: '13px' }}>
                Select any tracked change from the "Recent Changes" tab to resolve its dependency graph and blast radius.
              </p>
              <button
                onClick={() => setActiveTab('changes')}
                style={{
                  background: 'rgba(59, 130, 246, 0.2)',
                  border: '1px solid rgba(59, 130, 246, 0.4)',
                  color: '#93c5fd',
                  padding: '8px 16px',
                  borderRadius: '6px',
                  fontSize: '13px',
                  cursor: 'pointer'
                }}
              >
                Browse Recent Changes
              </button>
            </div>
          )}
        </div>
      )}

      {/* TAB 3: REVALIDATION QUEUE */}
      {activeTab === 'revalidation' && (
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div>
              <h3 style={{ margin: 0, fontSize: '16px', color: '#f8fafc' }}>
                Revalidation Queue & Coalescing Engine
              </h3>
              <p style={{ margin: '4px 0 0', fontSize: '12px', color: '#94a3b8' }}>
                Orchestrates smallest sufficient revalidations. Multiple correlated changes are coalesced into single deduplicated requirements.
              </p>
            </div>
            <div style={{ display: 'flex', gap: '8px' }}>
              <Badge variant="cyan">Coalescing Active</Badge>
              <Badge variant="success">Smallest Sufficient Rule Enabled</Badge>
            </div>
          </div>

          <div style={{
            background: 'rgba(15, 23, 42, 0.65)',
            border: '1px solid rgba(255, 255, 255, 0.08)',
            borderRadius: '10px',
            overflow: 'hidden'
          }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
              <thead>
                <tr style={{ background: 'rgba(255, 255, 255, 0.02)', borderBottom: '1px solid rgba(255, 255, 255, 0.08)', color: '#94a3b8' }}>
                  <th style={{ padding: '12px 16px' }}>REQ ID</th>
                  <th style={{ padding: '12px 16px' }}>TYPE</th>
                  <th style={{ padding: '12px 16px' }}>TARGET</th>
                  <th style={{ padding: '12px 16px' }}>TRIGGER REASON</th>
                  <th style={{ padding: '12px 16px' }}>COALESCED CHANGES</th>
                  <th style={{ padding: '12px 16px' }}>STATUS</th>
                  <th style={{ padding: '12px 16px', textAlign: 'right' }}>ACTIONS</th>
                </tr>
              </thead>
              <tbody>
                {revalidationQueue.length === 0 ? (
                  <tr>
                    <td colSpan="7" style={{ padding: '32px', textAlign: 'center', color: '#64748b' }}>
                      Revalidation queue is empty. All posture conclusions are up to date!
                    </td>
                  </tr>
                ) : (
                  revalidationQueue.map((req) => {
                    const statusVariant =
                      req.status === 'COMPLETED' ? 'success' :
                      req.status === 'RUNNING' ? 'info' :
                      req.status === 'SCHEDULED' ? 'purple' : 'warning';

                    return (
                      <tr key={req.id} style={{ borderBottom: '1px solid rgba(255, 255, 255, 0.05)' }}>
                        <td style={{ padding: '12px 16px', fontFamily: 'monospace', fontWeight: 600, color: '#60a5fa' }}>
                          {req.id}
                        </td>
                        <td style={{ padding: '12px 16px' }}>
                          <span style={{ fontSize: '11px', fontFamily: 'monospace', background: 'rgba(255,255,255,0.06)', padding: '2px 6px', borderRadius: '4px' }}>
                            {req.revalidation_type}
                          </span>
                        </td>
                        <td style={{ padding: '12px 16px' }}>
                          <div style={{ fontWeight: 600, color: '#f1f5f9' }}>{req.target_id}</div>
                          <div style={{ fontSize: '11px', color: '#64748b' }}>{req.target_type}</div>
                        </td>
                        <td style={{ padding: '12px 16px', maxWidth: '280px' }}>
                          <div style={{ fontSize: '12px', color: '#cbd5e1' }}>{req.reason}</div>
                        </td>
                        <td style={{ padding: '12px 16px' }}>
                          <div style={{ display: 'flex', gap: '4px', flexWrap: 'wrap' }}>
                            {(req.coalesced_change_ids || [req.change_id]).filter(Boolean).map((cid, i) => (
                              <span key={i} style={{ fontSize: '10px', fontFamily: 'monospace', background: 'rgba(59,130,246,0.15)', color: '#93c5fd', padding: '1px 5px', borderRadius: '3px' }}>
                                {cid}
                              </span>
                            ))}
                          </div>
                        </td>
                        <td style={{ padding: '12px 16px' }}>
                          <Badge variant={statusVariant}>{req.status}</Badge>
                        </td>
                        <td style={{ padding: '12px 16px', textAlign: 'right' }}>
                          <div style={{ display: 'inline-flex', gap: '6px' }}>
                            {req.status === 'PENDING' && (
                              <button
                                onClick={() => handleStartReval(req.id)}
                                style={{
                                  background: 'rgba(59, 130, 246, 0.2)',
                                  border: '1px solid rgba(59, 130, 246, 0.4)',
                                  color: '#60a5fa',
                                  padding: '4px 8px',
                                  borderRadius: '4px',
                                  fontSize: '11px',
                                  cursor: 'pointer'
                                }}
                              >
                                Start
                              </button>
                            )}
                            {(req.status === 'RUNNING' || req.status === 'SCHEDULED' || req.status === 'PENDING') && (
                              <button
                                onClick={() => {
                                  setRevalForm({ ...revalForm, requirement_id: req.id });
                                  setShowRevalModal(true);
                                }}
                                style={{
                                  background: 'rgba(16, 185, 129, 0.2)',
                                  border: '1px solid rgba(16, 185, 129, 0.4)',
                                  color: '#10b981',
                                  padding: '4px 8px',
                                  borderRadius: '4px',
                                  fontSize: '11px',
                                  cursor: 'pointer'
                                }}
                              >
                                Complete
                              </button>
                            )}
                          </div>
                        </td>
                      </tr>
                    );
                  })
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 4: SECURITY REGRESSIONS */}
      {activeTab === 'regressions' && (
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div>
              <h3 style={{ margin: 0, fontSize: '16px', color: '#f8fafc' }}>
                Detected Security Regressions
              </h3>
              <p style={{ margin: '4px 0 0', fontSize: '12px', color: '#94a3b8' }}>
                Identifies previously proven security invariants that failed verification following an environmental or code change.
              </p>
            </div>
            <Badge variant="error">{regressions.length} Active Regressions</Badge>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {regressions.length === 0 ? (
              <div style={{
                background: 'rgba(15, 23, 42, 0.65)',
                border: '1px solid rgba(255, 255, 255, 0.08)',
                borderRadius: '10px',
                padding: '32px',
                textAlign: 'center',
                color: '#64748b'
              }}>
                <ShieldCheck size={32} color="#10b981" style={{ marginBottom: '8px' }} />
                <div>No security regressions detected. Continuous verification matches baseline.</div>
              </div>
            ) : (
              regressions.map((reg) => (
                <div
                  key={reg.id}
                  style={{
                    background: 'rgba(15, 23, 42, 0.65)',
                    border: '1px solid rgba(239, 68, 68, 0.3)',
                    borderRadius: '10px',
                    padding: '16px',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '10px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <AlertOctagon size={18} color="#ef4444" />
                      <span style={{ fontWeight: 700, fontSize: '14px', color: '#f8fafc' }}>
                        {reg.property_name || 'Security Invariant Broken'}
                      </span>
                      <Badge variant="error">{reg.severity || 'HIGH'}</Badge>
                      <Badge variant="warning">{reg.regression_status || 'OPEN_REGRESSION'}</Badge>
                    </div>
                    <span style={{ fontSize: '11px', color: '#94a3b8', fontFamily: 'monospace' }}>
                      {reg.id}
                    </span>
                  </div>

                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', background: 'rgba(0, 0, 0, 0.25)', padding: '12px', borderRadius: '6px', fontSize: '12px' }}>
                    <div>
                      <div style={{ color: '#10b981', fontWeight: 600, marginBottom: '4px' }}>PREVIOUS VALIDATED STATE (T1)</div>
                      <div style={{ color: '#cbd5e1', fontFamily: 'monospace' }}>{reg.previous_state}</div>
                    </div>
                    <div>
                      <div style={{ color: '#ef4444', fontWeight: 600, marginBottom: '4px' }}>CURRENT FAILED STATE (T2)</div>
                      <div style={{ color: '#fca5a5', fontFamily: 'monospace' }}>{reg.new_state}</div>
                    </div>
                  </div>

                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '12px', fontSize: '12px', color: '#94a3b8' }}>
                    <div>Target Component: <span style={{ color: '#f1f5f9', fontWeight: 600 }}>{reg.target_id}</span></div>
                    <div>Detected: {new Date(reg.detected_at || Date.now()).toLocaleString()}</div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* TAB 5: CENTRALITY & FRAGILITY */}
      {activeTab === 'centrality' && (
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div>
              <h3 style={{ margin: 0, fontSize: '16px', color: '#f8fafc' }}>
                Dependency Centrality & Assurance Fragility
              </h3>
              <p style={{ margin: '4px 0 0', fontSize: '12px', color: '#94a3b8' }}>
                Components whose disruption triggers widespread posture invalidation across independent security cases.
              </p>
            </div>
          </div>

          <div style={{
            background: 'rgba(15, 23, 42, 0.65)',
            border: '1px solid rgba(255, 255, 255, 0.08)',
            borderRadius: '10px',
            overflow: 'hidden'
          }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
              <thead>
                <tr style={{ background: 'rgba(255, 255, 255, 0.02)', borderBottom: '1px solid rgba(255, 255, 255, 0.08)', color: '#94a3b8' }}>
                  <th style={{ padding: '12px 16px' }}>COMPONENT ID</th>
                  <th style={{ padding: '12px 16px' }}>CENTRALITY SCORE</th>
                  <th style={{ padding: '12px 16px' }}>FRAGILITY INDEX</th>
                  <th style={{ padding: '12px 16px' }}>DEPENDENT CASES</th>
                  <th style={{ padding: '12px 16px' }}>DEPENDENT SYNTHESES</th>
                  <th style={{ padding: '12px 16px' }}>CLASSIFICATION</th>
                </tr>
              </thead>
              <tbody>
                {hotspots.map((h, i) => (
                  <tr key={i} style={{ borderBottom: '1px solid rgba(255, 255, 255, 0.05)' }}>
                    <td style={{ padding: '12px 16px', fontWeight: 600, color: '#f1f5f9', fontFamily: 'monospace' }}>
                      {h.component_id}
                    </td>
                    <td style={{ padding: '12px 16px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <div style={{ flex: 1, height: '6px', background: 'rgba(255,255,255,0.1)', borderRadius: '3px', overflow: 'hidden' }}>
                          <div style={{ width: `${(h.centrality_score || 0.8) * 100}%`, height: '100%', background: '#3b82f6' }} />
                        </div>
                        <span style={{ fontSize: '11px', color: '#94a3b8' }}>{(h.centrality_score || 0.8).toFixed(2)}</span>
                      </div>
                    </td>
                    <td style={{ padding: '12px 16px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <div style={{ flex: 1, height: '6px', background: 'rgba(255,255,255,0.1)', borderRadius: '3px', overflow: 'hidden' }}>
                          <div style={{ width: `${(h.fragility_score || 0.6) * 100}%`, height: '100%', background: '#eab308' }} />
                        </div>
                        <span style={{ fontSize: '11px', color: '#94a3b8' }}>{(h.fragility_score || 0.6).toFixed(2)}</span>
                      </div>
                    </td>
                    <td style={{ padding: '12px 16px', color: '#cbd5e1' }}>
                      {h.dependent_cases_count} cases
                    </td>
                    <td style={{ padding: '12px 16px', color: '#cbd5e1' }}>
                      {h.dependent_syntheses_count} syntheses
                    </td>
                    <td style={{ padding: '12px 16px' }}>
                      <Badge variant="purple">{h.classification}</Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 6: POSTURE TIMELINE */}
      {activeTab === 'timeline' && (
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div>
              <h3 style={{ margin: 0, fontSize: '16px', color: '#f8fafc' }}>
                Continuous Posture Evolution Timeline
              </h3>
              <p style={{ margin: '4px 0 0', fontSize: '12px', color: '#94a3b8' }}>
                Immutable historical trail of changes, retroactive invalidations, revalidation cycles, and posture deltas.
              </p>
            </div>
          </div>

          <div style={{
            background: 'rgba(15, 23, 42, 0.65)',
            border: '1px solid rgba(255, 255, 255, 0.08)',
            borderRadius: '10px',
            padding: '24px'
          }}>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '20px', position: 'relative' }}>
              {timeline.map((evt, i) => (
                <div key={i} style={{ display: 'flex', gap: '16px', alignItems: 'flex-start' }}>
                  <div style={{
                    width: '32px',
                    height: '32px',
                    borderRadius: '50%',
                    background: evt.impact_level === 'HIGH' ? 'rgba(239, 68, 68, 0.2)' : 'rgba(59, 130, 246, 0.2)',
                    border: evt.impact_level === 'HIGH' ? '1px solid rgba(239, 68, 68, 0.4)' : '1px solid rgba(59, 130, 246, 0.4)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    flexShrink: 0
                  }}>
                    {evt.impact_level === 'HIGH' ? <AlertTriangle size={15} color="#ef4444" /> : <Activity size={15} color="#60a5fa" />}
                  </div>
                  <div style={{ flex: 1 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                      <span style={{ fontWeight: 600, color: '#f8fafc', fontSize: '14px' }}>{evt.title}</span>
                      <Badge variant="neutral">{evt.event_type}</Badge>
                      <span style={{ fontSize: '11px', color: '#64748b' }}>
                        {new Date(evt.timestamp || Date.now()).toLocaleString()}
                      </span>
                    </div>
                    <div style={{ fontSize: '13px', color: '#94a3b8' }}>{evt.description}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* RECORD CHANGE MODAL */}
      {showRecordModal && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'rgba(0, 0, 0, 0.75)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 999
        }}>
          <div style={{
            background: '#0f172a',
            border: '1px solid rgba(255, 255, 255, 0.1)',
            borderRadius: '12px',
            width: '100%',
            maxWidth: '520px',
            padding: '24px',
            boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.7)'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <h3 style={{ margin: 0, fontSize: '16px', fontWeight: 600, color: '#f8fafc' }}>
                Record Security Change
              </h3>
              <button
                onClick={() => setShowRecordModal(false)}
                style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
              >
                <X size={18} />
              </button>
            </div>

            <form onSubmit={handleRecordChange} style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <div>
                <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '4px' }}>Change Type</label>
                <select
                  value={recordForm.change_type}
                  onChange={(e) => setRecordForm({ ...recordForm, change_type: e.target.value })}
                  style={{ width: '100%', padding: '8px', background: 'rgba(0,0,0,0.3)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '6px', color: '#f8fafc', fontSize: '13px' }}
                >
                  <option value="DEPLOYMENT_UPDATE">DEPLOYMENT_UPDATE</option>
                  <option value="ENDPOINT_ADDED">ENDPOINT_ADDED</option>
                  <option value="ENDPOINT_MODIFIED">ENDPOINT_MODIFIED</option>
                  <option value="ENDPOINT_DEPRECATED">ENDPOINT_DEPRECATED</option>
                  <option value="CONFIG_CHANGED">CONFIG_CHANGED</option>
                  <option value="AUTH_MECHANISM_MODIFIED">AUTH_MECHANISM_MODIFIED</option>
                  <option value="POLICY_MODIFIED">POLICY_MODIFIED</option>
                  <option value="INFRASTRUCTURE_UPDATED">INFRASTRUCTURE_UPDATED</option>
                  <option value="DEPENDENCY_UPGRADE">DEPENDENCY_UPGRADE</option>
                  <option value="CONTROL_STATUS_CHANGED">CONTROL_STATUS_CHANGED</option>
                  <option value="EVIDENCE_REVOKED">EVIDENCE_REVOKED</option>
                </select>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '4px' }}>Target Type</label>
                  <input
                    type="text"
                    value={recordForm.target_type}
                    onChange={(e) => setRecordForm({ ...recordForm, target_type: e.target.value })}
                    style={{ width: '100%', padding: '8px', background: 'rgba(0,0,0,0.3)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '6px', color: '#f8fafc', fontSize: '13px' }}
                  />
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '4px' }}>Target ID</label>
                  <input
                    type="text"
                    value={recordForm.target_id}
                    onChange={(e) => setRecordForm({ ...recordForm, target_id: e.target.value })}
                    style={{ width: '100%', padding: '8px', background: 'rgba(0,0,0,0.3)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '6px', color: '#f8fafc', fontSize: '13px' }}
                  />
                </div>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '4px' }}>Change Scope / Diff Summary</label>
                <input
                  type="text"
                  value={recordForm.change_scope}
                  onChange={(e) => setRecordForm({ ...recordForm, change_scope: e.target.value })}
                  style={{ width: '100%', padding: '8px', background: 'rgba(0,0,0,0.3)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '6px', color: '#f8fafc', fontSize: '13px' }}
                />
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '4px' }}>Previous State</label>
                  <input
                    type="text"
                    value={recordForm.previous_state}
                    onChange={(e) => setRecordForm({ ...recordForm, previous_state: e.target.value })}
                    style={{ width: '100%', padding: '8px', background: 'rgba(0,0,0,0.3)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '6px', color: '#f8fafc', fontSize: '13px' }}
                  />
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '4px' }}>New State</label>
                  <input
                    type="text"
                    value={recordForm.new_state}
                    onChange={(e) => setRecordForm({ ...recordForm, new_state: e.target.value })}
                    style={{ width: '100%', padding: '8px', background: 'rgba(0,0,0,0.3)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '6px', color: '#f8fafc', fontSize: '13px' }}
                  />
                </div>
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px', marginTop: '12px' }}>
                <button
                  type="button"
                  onClick={() => setShowRecordModal(false)}
                  style={{ background: 'transparent', border: '1px solid rgba(255,255,255,0.1)', color: '#94a3b8', padding: '8px 14px', borderRadius: '6px', fontSize: '13px', cursor: 'pointer' }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  style={{ background: 'linear-gradient(135deg, #2563eb, #3b82f6)', border: 'none', color: '#fff', padding: '8px 16px', borderRadius: '6px', fontSize: '13px', fontWeight: 600, cursor: 'pointer' }}
                >
                  Save & Ingest Change
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* COMPLETE REVALIDATION MODAL */}
      {showRevalModal && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'rgba(0, 0, 0, 0.75)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 999
        }}>
          <div style={{
            background: '#0f172a',
            border: '1px solid rgba(255, 255, 255, 0.1)',
            borderRadius: '12px',
            width: '100%',
            maxWidth: '460px',
            padding: '24px',
            boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.7)'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <h3 style={{ margin: 0, fontSize: '16px', fontWeight: 600, color: '#f8fafc' }}>
                Complete Revalidation {revalForm.requirement_id}
              </h3>
              <button
                onClick={() => setShowRevalModal(false)}
                style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
              >
                <X size={18} />
              </button>
            </div>

            <form onSubmit={handleCompleteReval} style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <div>
                <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '4px' }}>Result Status</label>
                <select
                  value={revalForm.result_status}
                  onChange={(e) => setRevalForm({ ...revalForm, result_status: e.target.value })}
                  style={{ width: '100%', padding: '8px', background: 'rgba(0,0,0,0.3)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '6px', color: '#f8fafc', fontSize: '13px' }}
                >
                  <option value="VALIDATED">VALIDATED (Assurance Restored)</option>
                  <option value="FAILED">FAILED (Security Regression Detected)</option>
                  <option value="INCONCLUSIVE">INCONCLUSIVE (Further Testing Needed)</option>
                </select>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '4px' }}>Evidence IDs (comma-separated)</label>
                <input
                  type="text"
                  value={revalForm.evidence_ids}
                  onChange={(e) => setRevalForm({ ...revalForm, evidence_ids: e.target.value })}
                  placeholder="EVD-901, EVD-902"
                  style={{ width: '100%', padding: '8px', background: 'rgba(0,0,0,0.3)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '6px', color: '#f8fafc', fontSize: '13px' }}
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '4px' }}>Findings Count</label>
                <input
                  type="number"
                  value={revalForm.findings_count}
                  onChange={(e) => setRevalForm({ ...revalForm, findings_count: e.target.value })}
                  style={{ width: '100%', padding: '8px', background: 'rgba(0,0,0,0.3)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '6px', color: '#f8fafc', fontSize: '13px' }}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px', marginTop: '12px' }}>
                <button
                  type="button"
                  onClick={() => setShowRevalModal(false)}
                  style={{ background: 'transparent', border: '1px solid rgba(255,255,255,0.1)', color: '#94a3b8', padding: '8px 14px', borderRadius: '6px', fontSize: '13px', cursor: 'pointer' }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  style={{ background: 'linear-gradient(135deg, #10b981, #059669)', border: 'none', color: '#fff', padding: '8px 16px', borderRadius: '6px', fontSize: '13px', fontWeight: 600, cursor: 'pointer' }}
                >
                  Submit & Resolve
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
