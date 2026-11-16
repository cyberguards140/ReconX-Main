import React, { useState } from 'react';
import {
  Activity,
  AlertOctagon,
  AlertTriangle,
  ArrowRight,
  BarChart2,
  CheckCircle,
  Clock,
  Cpu,
  Database,
  ExternalLink,
  Eye,
  FileText,
  Filter,
  GitBranch,
  GitCommit,
  Hash,
  Layers,
  Lock,
  Pause,
  Play,
  RefreshCw,
  RotateCcw,
  Scale,
  Search,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Sliders,
  Terminal,
  TrendingUp,
  XCircle,
  Zap,
} from 'lucide-react';

export default function OutcomeReconciliationCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('outcomes'); // 'outcomes', 'gaps', 'contradictions', 'history', 'learning'
  const [searchQuery, setSearchQuery] = useState('');
  const [isProcessing, setIsProcessing] = useState(false);
  const [actionMessage, setActionMessage] = useState(null);

  // Stats KPI
  const [stats, setStats] = useState({
    totalOutcomes: 12,
    verifiedClean: 9,
    inconclusive: 2,
    gapsResolved: 7,
    activeContradictions: 1,
    staleDecisions: 1,
  });

  // Outcomes list
  const [outcomes, setOutcomes] = useState([
    {
      outcomeId: 'out-891a2',
      taskId: 'task-admin-authz-probe',
      target: 'api.horizon.local',
      endpoint: '/api/v1/admin/roles',
      executionStatus: 'COMPLETED',
      securityConclusion: 'SUPPORTED',
      verificationStatus: 'VERIFIED',
      gapDisposition: 'RESOLVED',
      evidenceCount: 3,
      contextMatch: true,
      question: 'Verify admin role boundary enforced on sensitive mutation',
      timestamp: '2026-10-23T15:10:00Z',
    },
    {
      outcomeId: 'out-432b1',
      taskId: 'task-token-replay',
      target: 'api.horizon.local',
      endpoint: '/api/v1/auth/refresh',
      executionStatus: 'COMPLETED',
      securityConclusion: 'CONTRADICTED',
      verificationStatus: 'VERIFIED',
      gapDisposition: 'REOPENED',
      evidenceCount: 2,
      contextMatch: true,
      question: 'Verify single-use refresh token revocation invariant',
      timestamp: '2026-10-23T15:14:00Z',
    },
    {
      outcomeId: 'out-119c4',
      taskId: 'task-scanner-injection',
      target: 'api.horizon.local',
      endpoint: '/api/v1/catalog/search',
      executionStatus: 'COMPLETED',
      securityConclusion: 'INCONCLUSIVE',
      verificationStatus: 'VERIFIED_WITH_LIMITATIONS',
      gapDisposition: 'PARTIALLY_RESOLVED',
      evidenceCount: 1,
      contextMatch: true,
      question: 'Automated injection fuzzing on query parameter',
      timestamp: '2026-10-23T14:50:00Z',
    },
    {
      outcomeId: 'out-772d5',
      taskId: 'task-internal-export-probe',
      target: 'api.horizon.local',
      endpoint: '/internal/data/export',
      executionStatus: 'BLOCKED',
      securityConclusion: 'NOT_EVALUATED',
      verificationStatus: 'NOT_EVALUATED',
      gapDisposition: 'BLOCKED',
      evidenceCount: 0,
      contextMatch: false,
      question: 'Deep probe on internal data export gateway',
      timestamp: '2026-10-23T14:35:00Z',
    },
  ]);

  // Contradictions list
  const [contradictions, setContradictions] = useState([
    {
      id: 'cntr-01a',
      gapId: 'gap-refresh-token-single-use',
      type: 'INCOMPATIBLE_FINDINGS',
      competingOutcomes: ['out-432b1', 'out-prior-eval'],
      isGenuine: true,
      status: 'UNRESOLVED',
      recommendation: 'Execute controlled hypothesis discrimination probe under identical context; do NOT resolve by recency alone.',
      detectedAt: '2026-10-23T15:14:10Z',
    },
  ]);

  // Transitions Audit Ledger
  const [transitions, setTransitions] = useState([
    {
      id: 'trans-01',
      gapId: 'gap-admin-role-boundary',
      previous: 'REMAINS_OPEN',
      newDisposition: 'RESOLVED',
      outcomeId: 'out-891a2',
      actor: 'system',
      explanation: 'All 7 closure safeguards satisfied. Gap marked RESOLVED based on verified outcome out-891a2.',
      timestamp: '2026-10-23T15:10:05Z',
    },
    {
      id: 'trans-02',
      gapId: 'gap-refresh-token-single-use',
      previous: 'RESOLVED',
      newDisposition: 'REOPENED',
      outcomeId: 'out-432b1',
      actor: 'system',
      explanation: 'Reopened (CONTRADICTION_EMERGED): Conflicting observation out-432b1 demonstrated token replay vulnerability.',
      timestamp: '2026-10-23T15:14:15Z',
    },
  ]);

  const handleRunReconciliation = () => {
    setIsProcessing(true);
    setActionMessage('Running deterministic coverage reconciliation pass across stored outcomes...');
    setTimeout(() => {
      setIsProcessing(false);
      setActionMessage('Reconciliation pass complete. Verified 12 outcomes, detected 1 contradiction, 0 replan loops.');
    }, 800);
  };

  const handleReopenGap = (gapId) => {
    setIsProcessing(true);
    setActionMessage(`Reopening gap ${gapId} with full audit history preservation...`);
    setTimeout(() => {
      setTransitions((prev) => [
        {
          id: `trans-manual-${Date.now().toString().slice(-4)}`,
          gapId,
          previous: 'RESOLVED',
          newDisposition: 'REOPENED',
          outcomeId: 'manual-action',
          actor: 'local-analyst',
          explanation: 'Manual analyst review requested evidence refresh and re-evaluation.',
          timestamp: new Date().toISOString(),
        },
        ...prev,
      ]);
      setIsProcessing(false);
      setActionMessage(`Gap ${gapId} successfully reopened and recorded in audit ledger.`);
    }, 600);
  };

  return (
    <div style={{ padding: '24px', backgroundColor: '#0f172a', minHeight: '100vh', color: '#f8fafc', fontFamily: 'sans-serif' }}>
      {/* Header Banner */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '24px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <h1 style={{ fontSize: '24px', fontWeight: 'bold', margin: 0, color: '#f8fafc' }}>
              Investigation Outcome Verification & Coverage Reconciliation
            </h1>
            <span style={{ backgroundColor: '#064e3b', color: '#34d399', fontSize: '11px', fontWeight: 'bold', padding: '4px 8px', borderRadius: '4px', border: '1px solid #059669' }}>
              HZN-343-SAFE-RECONCILIATION
            </span>
          </div>
          <p style={{ margin: '6px 0 0', color: '#94a3b8', fontSize: '13px' }}>
            Stage 343: Orthogonal 4D verification, anti-inflation reconciliation, 7-safeguard gap closure, and non-destructive audit ledger.
          </p>
        </div>
        <div style={{ display: 'flex', gap: '12px' }}>
          <button
            onClick={handleRunReconciliation}
            disabled={isProcessing}
            style={{
              backgroundColor: '#2563eb',
              color: '#ffffff',
              border: 'none',
              borderRadius: '6px',
              padding: '8px 16px',
              fontSize: '13px',
              fontWeight: 'bold',
              cursor: isProcessing ? 'not-allowed' : 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
            }}
          >
            <RefreshCw size={14} className={isProcessing ? 'animate-spin' : ''} />
            {isProcessing ? 'Reconciling...' : 'Run Reconciliation Pass'}
          </button>
        </div>
      </div>

      {actionMessage && (
        <div style={{ backgroundColor: '#1e293b', border: '1px solid #3b82f6', borderRadius: '6px', padding: '10px 16px', marginBottom: '20px', color: '#60a5fa', fontSize: '13px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <span>{actionMessage}</span>
          <button onClick={() => setActionMessage(null)} style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer' }}>×</button>
        </div>
      )}

      {/* KPI Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(6, 1fr)', gap: '16px', marginBottom: '24px' }}>
        <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', padding: '16px', border: '1px solid #334155' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', fontWeight: '500' }}>Total Outcomes</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#f8fafc', marginTop: '4px' }}>{stats.totalOutcomes}</div>
        </div>
        <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', padding: '16px', border: '1px solid #334155' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', fontWeight: '500' }}>Verified Clean</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#34d399', marginTop: '4px' }}>{stats.verifiedClean}</div>
        </div>
        <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', padding: '16px', border: '1px solid #334155' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', fontWeight: '500' }}>Inconclusive / Weak</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#fbbf24', marginTop: '4px' }}>{stats.inconclusive}</div>
        </div>
        <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', padding: '16px', border: '1px solid #334155' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', fontWeight: '500' }}>Gaps Resolved</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#38bdf8', marginTop: '4px' }}>{stats.gapsResolved}</div>
        </div>
        <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', padding: '16px', border: '1px solid #334155' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', fontWeight: '500' }}>Contradictions</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#f87171', marginTop: '4px' }}>{stats.activeContradictions}</div>
        </div>
        <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', padding: '16px', border: '1px solid #334155' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', fontWeight: '500' }}>Stale Decisions</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#a78bfa', marginTop: '4px' }}>{stats.staleDecisions}</div>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid #334155', marginBottom: '20px' }}>
        {[
          { id: 'outcomes', label: 'Investigation Outcomes', icon: Activity },
          { id: 'contradictions', label: 'Contradiction Center', icon: AlertTriangle },
          { id: 'history', label: 'Disposition Audit Ledger', icon: Clock },
          { id: 'learning', label: 'Strategy Learning Telemetry', icon: Zap },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              style={{
                backgroundColor: 'transparent',
                border: 'none',
                borderBottom: isActive ? '2px solid #38bdf8' : '2px solid transparent',
                color: isActive ? '#38bdf8' : '#94a3b8',
                fontWeight: isActive ? 'bold' : 'normal',
                padding: '10px 16px',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                fontSize: '13px',
              }}
            >
              <Icon size={16} />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab: Outcomes */}
      {activeTab === 'outcomes' && (
        <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', border: '1px solid #334155', overflow: 'hidden' }}>
          <div style={{ padding: '16px', borderBottom: '1px solid #334155', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span style={{ fontWeight: 'bold', fontSize: '14px' }}>Recorded Task Outcomes (Orthogonal Dimensions)</span>
            <span style={{ fontSize: '12px', color: '#94a3b8' }}>Execution ≠ Security Conclusion ≠ Gap Resolution</span>
          </div>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px', textAlign: 'left' }}>
            <thead>
              <tr style={{ backgroundColor: '#0f172a', color: '#94a3b8', borderBottom: '1px solid #334155' }}>
                <th style={{ padding: '12px 16px' }}>Outcome / Task</th>
                <th style={{ padding: '12px 16px' }}>Target & Endpoint</th>
                <th style={{ padding: '12px 16px' }}>Execution ($E$)</th>
                <th style={{ padding: '12px 16px' }}>Conclusion ($S$)</th>
                <th style={{ padding: '12px 16px' }}>Evidence ($V$)</th>
                <th style={{ padding: '12px 16px' }}>Gap Disposition ($D$)</th>
                <th style={{ padding: '12px 16px' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {outcomes.map((o) => (
                <tr key={o.outcomeId} style={{ borderBottom: '1px solid #334155' }}>
                  <td style={{ padding: '12px 16px' }}>
                    <div style={{ fontWeight: 'bold', color: '#f8fafc' }}>{o.outcomeId}</div>
                    <div style={{ fontSize: '11px', color: '#94a3b8' }}>{o.taskId}</div>
                  </td>
                  <td style={{ padding: '12px 16px' }}>
                    <div>{o.target}</div>
                    <div style={{ fontSize: '11px', color: '#38bdf8' }}>{o.endpoint}</div>
                  </td>
                  <td style={{ padding: '12px 16px' }}>
                    <span style={{
                      padding: '2px 8px', borderRadius: '4px', fontSize: '11px', fontWeight: 'bold',
                      backgroundColor: o.executionStatus === 'COMPLETED' ? '#064e3b' : '#7f1d1d',
                      color: o.executionStatus === 'COMPLETED' ? '#34d399' : '#f87171'
                    }}>
                      {o.executionStatus}
                    </span>
                  </td>
                  <td style={{ padding: '12px 16px' }}>
                    <span style={{
                      padding: '2px 8px', borderRadius: '4px', fontSize: '11px', fontWeight: 'bold',
                      backgroundColor: o.securityConclusion === 'SUPPORTED' ? '#0c4a6e' : '#451a03',
                      color: o.securityConclusion === 'SUPPORTED' ? '#38bdf8' : '#fbbf24'
                    }}>
                      {o.securityConclusion}
                    </span>
                  </td>
                  <td style={{ padding: '12px 16px' }}>
                    <span style={{
                      padding: '2px 8px', borderRadius: '4px', fontSize: '11px', fontWeight: 'bold',
                      backgroundColor: o.verificationStatus === 'VERIFIED' ? '#064e3b' : '#451a03',
                      color: o.verificationStatus === 'VERIFIED' ? '#34d399' : '#fbbf24'
                    }}>
                      {o.verificationStatus}
                    </span>
                    <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '2px' }}>{o.evidenceCount} hashes</div>
                  </td>
                  <td style={{ padding: '12px 16px' }}>
                    <span style={{
                      padding: '2px 8px', borderRadius: '4px', fontSize: '11px', fontWeight: 'bold',
                      backgroundColor: o.gapDisposition === 'RESOLVED' ? '#064e3b' : o.gapDisposition === 'REOPENED' ? '#7f1d1d' : '#1e293b',
                      color: o.gapDisposition === 'RESOLVED' ? '#34d399' : o.gapDisposition === 'REOPENED' ? '#f87171' : '#94a3b8',
                      border: '1px solid #334155'
                    }}>
                      {o.gapDisposition}
                    </span>
                  </td>
                  <td style={{ padding: '12px 16px' }}>
                    {o.gapDisposition === 'RESOLVED' && (
                      <button
                        onClick={() => handleReopenGap(o.taskId)}
                        style={{ backgroundColor: '#7f1d1d', color: '#fca5a5', border: '1px solid #ef4444', padding: '4px 8px', borderRadius: '4px', fontSize: '11px', cursor: 'pointer' }}
                      >
                        Reopen
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab: Contradiction Center */}
      {activeTab === 'contradictions' && (
        <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', border: '1px solid #334155', padding: '20px' }}>
          <h3 style={{ fontSize: '16px', fontWeight: 'bold', margin: '0 0 16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <AlertTriangle color="#f87171" size={18} />
            Detected Epistemic Contradictions (Non-Recency Guard)
          </h3>
          <p style={{ fontSize: '13px', color: '#94a3b8', margin: '0 0 20px' }}>
            Stage 343 prohibits silently resolving contradictions by recency alone. Competing observations trigger explicit investigation goals.
          </p>
          {contradictions.map((c) => (
            <div key={c.id} style={{ backgroundColor: '#0f172a', border: '1px solid #7f1d1d', borderRadius: '6px', padding: '16px', marginBottom: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                <span style={{ fontWeight: 'bold', color: '#f87171', fontSize: '14px' }}>{c.type}: {c.gapId}</span>
                <span style={{ backgroundColor: '#7f1d1d', color: '#fca5a5', fontSize: '11px', padding: '2px 8px', borderRadius: '4px', fontWeight: 'bold' }}>
                  {c.status}
                </span>
              </div>
              <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '8px' }}>
                Competing Outcomes: <span style={{ color: '#38bdf8' }}>{c.competingOutcomes.join(' vs ')}</span> | Genuine Conflict: <span style={{ color: '#fbbf24' }}>{c.isGenuine ? 'YES' : 'NO (Context Differed)'}</span>
              </div>
              <div style={{ backgroundColor: '#1e293b', padding: '10px', borderRadius: '4px', fontSize: '12px', color: '#cbd5e1' }}>
                <strong style={{ color: '#38bdf8' }}>Recommended Action:</strong> {c.recommendation}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Tab: Audit Ledger */}
      {activeTab === 'history' && (
        <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', border: '1px solid #334155', padding: '20px' }}>
          <h3 style={{ fontSize: '16px', fontWeight: 'bold', margin: '0 0 16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Clock color="#38bdf8" size={18} />
            Gap Disposition Immutable Audit Ledger
          </h3>
          <p style={{ fontSize: '13px', color: '#94a3b8', margin: '0 0 20px' }}>
            Every transition, closure, and reopening event is recorded transactionally with full justification and actor attribution.
          </p>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {transitions.map((t) => (
              <div key={t.id} style={{ backgroundColor: '#0f172a', border: '1px solid #334155', borderRadius: '6px', padding: '14px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                  <span style={{ fontWeight: 'bold', color: '#f8fafc', fontSize: '13px' }}>{t.gapId}</span>
                  <span style={{ fontSize: '11px', color: '#64748b' }}>{t.timestamp}</span>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '12px', marginBottom: '8px' }}>
                  <span style={{ color: '#94a3b8' }}>{t.previous}</span>
                  <ArrowRight size={12} color="#94a3b8" />
                  <span style={{ color: t.newDisposition === 'RESOLVED' ? '#34d399' : '#f87171', fontWeight: 'bold' }}>{t.newDisposition}</span>
                  <span style={{ color: '#64748b' }}>by {t.actor}</span>
                </div>
                <div style={{ fontSize: '12px', color: '#cbd5e1' }}>{t.explanation}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab: Learning Telemetry */}
      {activeTab === 'learning' && (
        <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', border: '1px solid #334155', padding: '20px' }}>
          <h3 style={{ fontSize: '16px', fontWeight: 'bold', margin: '0 0 16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Zap color="#fbbf24" size={18} />
            Historical Strategy Learning & Anti-Poisoning Quarantine
          </h3>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px', marginBottom: '20px' }}>
            <div style={{ backgroundColor: '#0f172a', padding: '14px', borderRadius: '6px', border: '1px solid #334155' }}>
              <div style={{ fontSize: '12px', color: '#94a3b8' }}>Execution Success Rate</div>
              <div style={{ fontSize: '20px', fontWeight: 'bold', color: '#34d399', marginTop: '4px' }}>100.0%</div>
            </div>
            <div style={{ backgroundColor: '#0f172a', padding: '14px', borderRadius: '6px', border: '1px solid #334155' }}>
              <div style={{ fontSize: '12px', color: '#94a3b8' }}>Hypothesis Discrimination Rate</div>
              <div style={{ fontSize: '20px', fontWeight: 'bold', color: '#38bdf8', marginTop: '4px' }}>83.3%</div>
            </div>
            <div style={{ backgroundColor: '#0f172a', padding: '14px', borderRadius: '6px', border: '1px solid #334155' }}>
              <div style={{ fontSize: '12px', color: '#94a3b8' }}>Synthetic QA Quarantined</div>
              <div style={{ fontSize: '20px', fontWeight: 'bold', color: '#fbbf24', marginTop: '4px' }}>0 (Clean)</div>
            </div>
          </div>
          <p style={{ fontSize: '13px', color: '#94a3b8' }}>
            Only cryptographically verified outcomes from compatible contexts contribute to strategy weights in Stage 339. Synthetic QA evaluations and unverified tasks are quarantined.
          </p>
        </div>
      )}
    </div>
  );
}
