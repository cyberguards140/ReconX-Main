import React, { useState, useEffect } from 'react';
import {
  Brain,
  Shield,
  ShieldAlert,
  ShieldCheck,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Clock,
  RefreshCw,
  Plus,
  Play,
  Search,
  Filter,
  Layers,
  Activity,
  Zap,
  Check,
  TrendingUp,
  TrendingDown,
  ArrowRight,
  GitPullRequest,
  Sliders,
  HelpCircle,
  FileText,
} from 'lucide-react';
import { apiFetch } from '../api/client';

export default function SecurityDecisionIntelligenceView({ activeProject }) {
  const [activeTab, setActiveTab] = useState('queue');
  const [loading, setLoading] = useState(false);
  const [statusMessage, setStatusMessage] = useState(null);

  // Overview & Queue
  const [overview, setOverview] = useState(null);
  const [decisions, setDecisions] = useState([]);
  const [pendingApprovals, setPendingApprovals] = useState([]);
  const [activeConflicts, setActiveConflicts] = useState([]);
  const [selectedDecision, setSelectedDecision] = useState(null);

  // Risk Breakdown
  const [riskBreakdown, setRiskBreakdown] = useState(null);
  const [riskSubjectId, setRiskSubjectId] = useState('asset-api-gateway');
  const [riskTarget, setRiskTarget] = useState('https://api.example.com');

  // Remediation Opportunities
  const [opportunities, setOpportunities] = useState([]);

  // Posture & Deltas
  const [postureSnapshot, setPostureSnapshot] = useState(null);
  const [postureDelta, setPostureDelta] = useState(null);

  // Modals
  const [showEvaluateModal, setShowEvaluateModal] = useState(false);
  const [evalDecisionType, setEvalDecisionType] = useState('INVESTIGATE');
  const [evalSubjectType, setEvalSubjectType] = useState('ASSET');
  const [evalSubjectId, setEvalSubjectId] = useState('asset-prod-db');
  const [evalTarget, setEvalTarget] = useState('https://db.internal.example.com');

  const [showApprovalModal, setShowApprovalModal] = useState(false);
  const [approvalAction, setApprovalAction] = useState('APPROVE');
  const [approvalReason, setApprovalReason] = useState('Approved after risk and impact review.');
  const [targetDecisionId, setTargetDecisionId] = useState('');

  const projectId = activeProject?.id || 'default';

  const loadData = async () => {
    if (!projectId) return;
    setLoading(true);
    setStatusMessage(null);
    try {
      // 1. Overview
      const ovRes = await apiFetch(`/api/v1/projects/${projectId}/decisions/overview`);
      if (ovRes.ok) {
        setOverview(await ovRes.json());
      }

      // 2. Queue
      const qRes = await apiFetch(`/api/v1/projects/${projectId}/decisions/queue`);
      if (qRes.ok) {
        const qData = await qRes.json();
        setDecisions(qData.queued_decisions || []);
        setPendingApprovals(qData.pending_approvals || []);
        setActiveConflicts(qData.active_conflicts || []);
      }

      // 3. Remediation Opportunities
      const oppRes = await apiFetch(`/api/v1/projects/${projectId}/decisions/opportunities/remediation`);
      if (oppRes.ok) {
        setOpportunities(await oppRes.json());
      }

      // 4. Posture
      const postRes = await apiFetch(`/api/v1/projects/${projectId}/decisions/posture/capture`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ exposure_score: 72.0, vulnerability_score: 68.0 }),
      });
      if (postRes.ok) {
        const postData = await postRes.json();
        setPostureSnapshot(postData.snapshot);
        setPostureDelta(postData.delta);
      }

      // 5. Default Risk Breakdown
      const riskRes = await apiFetch(`/api/v1/projects/${projectId}/decisions/risk/breakdown?subject_id=${encodeURIComponent(riskSubjectId)}&target=${encodeURIComponent(riskTarget)}`);
      if (riskRes.ok) {
        setRiskBreakdown(await riskRes.json());
      }
    } catch (err) {
      console.error('Failed to load decision intelligence data:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [projectId]);

  const handleEvaluate = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await apiFetch(`/api/v1/projects/${projectId}/decisions/evaluate?decision_type=${evalDecisionType}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          subject_type: evalSubjectType,
          subject_id: evalSubjectId,
          target: evalTarget,
          context: {},
        }),
      });
      if (res.ok) {
        const newDec = await res.json();
        setStatusMessage({ type: 'success', text: `Decision ${newDec.decision_id} successfully evaluated!` });
        setShowEvaluateModal(false);
        loadData();
      } else {
        setStatusMessage({ type: 'error', text: 'Evaluation failed.' });
      }
    } catch (err) {
      setStatusMessage({ type: 'error', text: String(err) });
    } finally {
      setLoading(false);
    }
  };

  const handleDecisionAction = async () => {
    if (!targetDecisionId) return;
    setLoading(true);
    try {
      let endpoint = `/api/v1/projects/${projectId}/decisions/${targetDecisionId}/approve`;
      if (approvalAction === 'REJECT') endpoint = `/api/v1/projects/${projectId}/decisions/${targetDecisionId}/reject`;
      if (approvalAction === 'OVERRIDE') endpoint = `/api/v1/projects/${projectId}/decisions/${targetDecisionId}/override`;

      const res = await apiFetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          decision_id: targetDecisionId,
          action: approvalAction,
          reason: approvalReason,
          operator_id: 'CURRENT_ANALYST',
        }),
      });

      if (res.ok) {
        setStatusMessage({ type: 'success', text: `Decision ${targetDecisionId} ${approvalAction} action recorded!` });
        setShowApprovalModal(false);
        loadData();
      } else {
        setStatusMessage({ type: 'error', text: 'Action dispatch failed.' });
      }
    } catch (err) {
      setStatusMessage({ type: 'error', text: String(err) });
    } finally {
      setLoading(false);
    }
  };

  const handleFetchRisk = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await apiFetch(`/api/v1/projects/${projectId}/decisions/risk/breakdown?subject_id=${encodeURIComponent(riskSubjectId)}&target=${encodeURIComponent(riskTarget)}`);
      if (res.ok) {
        setRiskBreakdown(await res.json());
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-full overflow-y-auto bg-slate-950 text-slate-100 p-6 space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 border-b border-slate-800 pb-4">
        <div>
          <div className="flex items-center gap-3">
            <Brain className="w-8 h-8 text-blue-500" />
            <h1 className="text-2xl font-bold tracking-tight text-white">Security Decision Intelligence</h1>
            <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-blue-900/60 text-blue-300 border border-blue-700/50">
              Phase 14 Adaptive Engine
            </span>
          </div>
          <p className="text-sm text-slate-400 mt-1">
            Synthesizes continuous risk optimization, bounded exploration budgets, and human-gated security decisions.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={() => setShowEvaluateModal(true)}
            className="flex items-center gap-2 px-3.5 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded-lg text-sm font-medium transition shadow-sm"
          >
            <Plus className="w-4 h-4" />
            Evaluate Decision
          </button>
          <button
            onClick={loadData}
            disabled={loading}
            className="flex items-center gap-2 px-3.5 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-lg text-sm font-medium transition border border-slate-700"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
        </div>
      </div>

      {statusMessage && (
        <div className={`p-4 rounded-lg border text-sm flex items-center gap-2 ${
          statusMessage.type === 'success'
            ? 'bg-emerald-950/50 border-emerald-800/80 text-emerald-300'
            : 'bg-rose-950/50 border-rose-800/80 text-rose-300'
        }`}>
          {statusMessage.type === 'success' ? <CheckCircle2 className="w-4 h-4 shrink-0" /> : <AlertTriangle className="w-4 h-4 shrink-0" />}
          {statusMessage.text}
        </div>
      )}

      {/* Metric Cards Banner */}
      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-4">
        <div className="bg-slate-900/70 border border-slate-800 p-4 rounded-xl shadow-sm">
          <div className="text-xs text-slate-400 font-medium uppercase tracking-wider">Total Decisions</div>
          <div className="text-2xl font-bold text-white mt-1">{overview?.total_decisions ?? 0}</div>
          <div className="text-xs text-blue-400 mt-1 flex items-center gap-1">
            <Activity className="w-3.5 h-3.5" /> Synthesized
          </div>
        </div>

        <div className="bg-slate-900/70 border border-slate-800 p-4 rounded-xl shadow-sm">
          <div className="text-xs text-slate-400 font-medium uppercase tracking-wider">Pending Approvals</div>
          <div className="text-2xl font-bold text-amber-400 mt-1">{overview?.pending_approval_count ?? 0}</div>
          <div className="text-xs text-amber-500/90 mt-1 flex items-center gap-1">
            <ShieldAlert className="w-3.5 h-3.5" /> Human gate
          </div>
        </div>

        <div className="bg-slate-900/70 border border-slate-800 p-4 rounded-xl shadow-sm">
          <div className="text-xs text-slate-400 font-medium uppercase tracking-wider">Active Conflicts</div>
          <div className="text-2xl font-bold text-rose-400 mt-1">{overview?.active_conflicts_count ?? 0}</div>
          <div className="text-xs text-rose-400 mt-1 flex items-center gap-1">
            <AlertTriangle className="w-3.5 h-3.5" /> Operational friction
          </div>
        </div>

        <div className="bg-slate-900/70 border border-slate-800 p-4 rounded-xl shadow-sm">
          <div className="text-xs text-slate-400 font-medium uppercase tracking-wider">Remediation Clusters</div>
          <div className="text-2xl font-bold text-emerald-400 mt-1">{overview?.top_remediation_opportunities_count ?? 0}</div>
          <div className="text-xs text-emerald-400 mt-1 flex items-center gap-1">
            <GitPullRequest className="w-3.5 h-3.5" /> Root-cause fixes
          </div>
        </div>

        <div className="bg-slate-900/70 border border-slate-800 p-4 rounded-xl shadow-sm">
          <div className="text-xs text-slate-400 font-medium uppercase tracking-wider">Overall Risk Index</div>
          <div className="text-2xl font-bold text-cyan-400 mt-1">{overview?.overall_risk_score ?? 50.0}</div>
          <div className="text-xs text-cyan-400/90 mt-1">10-factor unified</div>
        </div>

        <div className="bg-slate-900/70 border border-slate-800 p-4 rounded-xl shadow-sm">
          <div className="text-xs text-slate-400 font-medium uppercase tracking-wider">Posture Trend</div>
          <div className="text-2xl font-bold text-indigo-300 mt-1">{postureDelta?.status ?? 'STABLE'}</div>
          <div className="text-xs text-indigo-400 mt-1 flex items-center gap-1">
            {postureDelta?.overall_delta >= 0 ? <TrendingUp className="w-3.5 h-3.5" /> : <TrendingDown className="w-3.5 h-3.5" />}
            {postureDelta?.overall_delta ? `${postureDelta.overall_delta > 0 ? '+' : ''}${postureDelta.overall_delta}` : '0.0'} pts
          </div>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex border-b border-slate-800 space-x-6 text-sm font-medium">
        <button
          onClick={() => setActiveTab('queue')}
          className={`pb-3 transition flex items-center gap-2 ${
            activeTab === 'queue'
              ? 'border-b-2 border-blue-500 text-blue-400'
              : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          <Layers className="w-4 h-4" />
          Decision Queue & Approvals ({decisions.length + pendingApprovals.length})
        </button>

        <button
          onClick={() => setActiveTab('risk')}
          className={`pb-3 transition flex items-center gap-2 ${
            activeTab === 'risk'
              ? 'border-b-2 border-blue-500 text-blue-400'
              : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          <Sliders className="w-4 h-4" />
          10-Factor Unified Risk Model
        </button>

        <button
          onClick={() => setActiveTab('opportunities')}
          className={`pb-3 transition flex items-center gap-2 ${
            activeTab === 'opportunities'
              ? 'border-b-2 border-blue-500 text-blue-400'
              : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          <GitPullRequest className="w-4 h-4" />
          Remediation Opportunities ({opportunities.length})
        </button>

        <button
          onClick={() => setActiveTab('posture')}
          className={`pb-3 transition flex items-center gap-2 ${
            activeTab === 'posture'
              ? 'border-b-2 border-blue-500 text-blue-400'
              : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          <TrendingUp className="w-4 h-4" />
          Security Posture & Deltas
        </button>
      </div>

      {/* Tab 1: Queue & Approvals */}
      {activeTab === 'queue' && (
        <div className="space-y-6">
          {/* Pending Approvals Section */}
          {pendingApprovals.length > 0 && (
            <div className="bg-amber-950/20 border border-amber-900/50 rounded-xl p-5 space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-amber-300 font-semibold text-base">
                  <ShieldAlert className="w-5 h-5 text-amber-400" />
                  Requires Human Approval ({pendingApprovals.length})
                </div>
                <span className="text-xs text-amber-400/80 bg-amber-900/40 px-2.5 py-1 rounded border border-amber-700/50">
                  Bypass Lock: AI Remains Advisory
                </span>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {pendingApprovals.map((d) => (
                  <div key={d.id} className="bg-slate-900/90 border border-amber-700/40 rounded-lg p-4 space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-xs text-amber-400">{d.decision_id}</span>
                      <span className="px-2 py-0.5 rounded text-xs font-bold bg-rose-950 border border-rose-800 text-rose-300">
                        {d.priority}
                      </span>
                    </div>

                    <div>
                      <div className="text-sm font-semibold text-white">{d.decision_type} on {d.target || d.subject_id}</div>
                      <div className="text-xs text-slate-400 mt-1">{d.recommendation}</div>
                    </div>

                    <div className="flex items-center gap-4 text-xs text-slate-300 bg-slate-950/60 p-2 rounded border border-slate-800">
                      <div>Risk: <span className="font-bold text-rose-400">{d.risk.toFixed(1)}/100</span></div>
                      <div>Expected Value: <span className="font-bold text-emerald-400">{d.expected_value.toFixed(1)}</span></div>
                      <div>Cost: <span className="font-bold text-slate-300">{d.cost.toFixed(1)}</span></div>
                    </div>

                    <div className="flex items-center gap-2 pt-1">
                      <button
                        onClick={() => {
                          setTargetDecisionId(d.decision_id);
                          setApprovalAction('APPROVE');
                          setShowApprovalModal(true);
                        }}
                        className="flex-1 py-1.5 bg-emerald-600 hover:bg-emerald-500 text-white rounded text-xs font-medium transition"
                      >
                        Approve
                      </button>
                      <button
                        onClick={() => {
                          setTargetDecisionId(d.decision_id);
                          setApprovalAction('REJECT');
                          setShowApprovalModal(true);
                        }}
                        className="flex-1 py-1.5 bg-rose-700 hover:bg-rose-600 text-white rounded text-xs font-medium transition"
                      >
                        Reject
                      </button>
                      <button
                        onClick={() => {
                          setTargetDecisionId(d.decision_id);
                          setApprovalAction('OVERRIDE');
                          setShowApprovalModal(true);
                        }}
                        className="py-1.5 px-3 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded text-xs font-medium border border-slate-700"
                      >
                        Override
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Actionable Decisions List */}
          <div className="bg-slate-900/60 border border-slate-800 rounded-xl overflow-hidden">
            <div className="px-5 py-4 border-b border-slate-800 flex items-center justify-between">
              <h3 className="text-base font-semibold text-white flex items-center gap-2">
                <Layers className="w-4 h-4 text-blue-400" />
                Active Decision Queue ({decisions.length})
              </h3>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm text-slate-300">
                <thead className="bg-slate-950/80 text-xs uppercase text-slate-400 border-b border-slate-800">
                  <tr>
                    <th className="px-4 py-3">Decision ID</th>
                    <th className="px-4 py-3">Type</th>
                    <th className="px-4 py-3">Target</th>
                    <th className="px-4 py-3">Risk</th>
                    <th className="px-4 py-3">Value</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {decisions.map((d) => (
                    <tr key={d.id} className="hover:bg-slate-800/30 transition">
                      <td className="px-4 py-3 font-mono text-xs text-blue-400">{d.decision_id}</td>
                      <td className="px-4 py-3 font-semibold text-white">{d.decision_type}</td>
                      <td className="px-4 py-3 text-slate-300">{d.target || d.subject_id}</td>
                      <td className="px-4 py-3 font-mono text-rose-400">{d.risk.toFixed(1)}</td>
                      <td className="px-4 py-3 font-mono text-emerald-400">{d.expected_value.toFixed(1)}</td>
                      <td className="px-4 py-3">
                        <span className="px-2 py-0.5 rounded text-xs font-semibold bg-slate-800 text-slate-300 border border-slate-700">
                          {d.status}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-right">
                        <button
                          onClick={() => setSelectedDecision(d)}
                          className="text-xs text-blue-400 hover:text-blue-300 font-medium"
                        >
                          View Details →
                        </button>
                      </td>
                    </tr>
                  ))}
                  {decisions.length === 0 && (
                    <tr>
                      <td colSpan="7" className="text-center py-8 text-slate-500">
                        No queued decisions available. Click "Evaluate Decision" to analyze security targets.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* Tab 2: 10-Factor Unified Risk Model */}
      {activeTab === 'risk' && (
        <div className="space-y-6">
          <form onSubmit={handleFetchRisk} className="bg-slate-900/60 border border-slate-800 p-4 rounded-xl flex flex-wrap gap-4 items-end">
            <div className="flex-1 min-w-[200px]">
              <label className="text-xs text-slate-400 font-medium">Subject ID</label>
              <input
                type="text"
                value={riskSubjectId}
                onChange={(e) => setRiskSubjectId(e.target.value)}
                className="w-full mt-1 px-3 py-1.5 bg-slate-950 border border-slate-800 rounded text-sm text-white focus:outline-none focus:border-blue-500"
              />
            </div>
            <div className="flex-1 min-w-[200px]">
              <label className="text-xs text-slate-400 font-medium">Target</label>
              <input
                type="text"
                value={riskTarget}
                onChange={(e) => setRiskTarget(e.target.value)}
                className="w-full mt-1 px-3 py-1.5 bg-slate-950 border border-slate-800 rounded text-sm text-white focus:outline-none focus:border-blue-500"
              />
            </div>
            <button
              type="submit"
              className="px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded text-sm font-medium transition"
            >
              Analyze Risk
            </button>
          </form>

          {riskBreakdown && (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-5 space-y-4">
                <h3 className="text-base font-semibold text-white">Unified Risk Score</h3>
                <div className="flex items-center justify-center py-6">
                  <div className="text-center">
                    <div className="text-5xl font-extrabold text-cyan-400">{riskBreakdown.overall_risk.toFixed(1)}</div>
                    <div className="text-xs text-slate-400 mt-2 uppercase tracking-wider">Out of 100</div>
                    <div className="text-xs text-emerald-400 mt-1">Confidence: {(riskBreakdown.confidence * 100).toFixed(0)}%</div>
                  </div>
                </div>
                <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg text-xs text-slate-300 leading-relaxed">
                  <span className="font-semibold text-white">Reasoning: </span>
                  {riskBreakdown.explanation}
                </div>
              </div>

              <div className="lg:col-span-2 bg-slate-900/60 border border-slate-800 rounded-xl p-5 space-y-4">
                <h3 className="text-base font-semibold text-white">10-Category Factor Breakdown</h3>
                <div className="space-y-3">
                  {Object.entries(riskBreakdown.category_scores || {}).map(([cat, score]) => (
                    <div key={cat} className="space-y-1">
                      <div className="flex justify-between text-xs font-medium">
                        <span className="text-slate-300">{cat.replace(/_/g, ' ')}</span>
                        <span className="font-mono text-cyan-300">{score.toFixed(1)}/100</span>
                      </div>
                      <div className="w-full bg-slate-950 rounded-full h-2 overflow-hidden border border-slate-800">
                        <div
                          className={`h-full rounded-full ${
                            score >= 70 ? 'bg-rose-500' : score >= 40 ? 'bg-amber-400' : 'bg-emerald-500'
                          }`}
                          style={{ width: `${score}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Tab 3: Remediation Opportunities */}
      {activeTab === 'opportunities' && (
        <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-semibold text-white flex items-center gap-2">
              <GitPullRequest className="w-4 h-4 text-emerald-400" />
              Systemic Remediation Opportunities
            </h3>
            <span className="text-xs text-slate-400">Prioritized by Expected Risk Reduction (ERR)</span>
          </div>

          <div className="space-y-3">
            {opportunities.map((opp) => (
              <div key={opp.id} className="p-4 bg-slate-950 border border-slate-800 rounded-lg flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-white text-sm">{opp.title}</span>
                    <span className="px-2 py-0.5 rounded text-xs font-mono bg-blue-950 border border-blue-800 text-blue-300">
                      {opp.estimated_effort} EFFORT
                    </span>
                  </div>
                  <div className="text-xs text-slate-400">{opp.recommended_action}</div>
                  <div className="text-xs text-slate-500">
                    Covers {opp.affected_issues?.length || 0} issues across {opp.affected_assets?.length || 0} assets.
                  </div>
                </div>

                <div className="flex items-center gap-6">
                  <div className="text-right">
                    <div className="text-xs text-slate-400">Current Risk</div>
                    <div className="font-mono font-bold text-rose-400">{opp.current_risk.toFixed(1)}</div>
                  </div>
                  <div className="text-right">
                    <div className="text-xs text-slate-400">Risk Reduction</div>
                    <div className="font-mono font-bold text-emerald-400">-{opp.potential_risk_reduction.toFixed(1)} pts</div>
                  </div>
                </div>
              </div>
            ))}
            {opportunities.length === 0 && (
              <div className="text-center py-8 text-slate-500">
                No open remediation opportunities recorded.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab 4: Security Posture & Deltas */}
      {activeTab === 'posture' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-5 space-y-4">
              <h3 className="text-base font-semibold text-white">Posture Snapshot Scores</h3>
              <div className="space-y-2 text-sm">
                <div className="flex justify-between py-1 border-b border-slate-800/50">
                  <span className="text-slate-400">Exposure Score</span>
                  <span className="font-mono text-white">{postureSnapshot?.exposure_score?.toFixed(1) ?? '70.0'}</span>
                </div>
                <div className="flex justify-between py-1 border-b border-slate-800/50">
                  <span className="text-slate-400">Vulnerability Health</span>
                  <span className="font-mono text-white">{postureSnapshot?.vulnerability_score?.toFixed(1) ?? '65.0'}</span>
                </div>
                <div className="flex justify-between py-1 border-b border-slate-800/50">
                  <span className="text-slate-400">Control Effectiveness</span>
                  <span className="font-mono text-white">{postureSnapshot?.control_effectiveness_score?.toFixed(1) ?? '75.0'}</span>
                </div>
                <div className="flex justify-between py-1 border-b border-slate-800/50">
                  <span className="text-slate-400">Detection Coverage</span>
                  <span className="font-mono text-white">{postureSnapshot?.detection_coverage_score?.toFixed(1) ?? '70.0'}</span>
                </div>
                <div className="flex justify-between py-1 border-b border-slate-800/50">
                  <span className="text-slate-400">Remediation Health</span>
                  <span className="font-mono text-white">{postureSnapshot?.remediation_health_score?.toFixed(1) ?? '80.0'}</span>
                </div>
                <div className="flex justify-between py-1 border-b border-slate-800/50">
                  <span className="text-slate-400">Regression Rate</span>
                  <span className="font-mono text-white">{postureSnapshot?.regression_rate_score?.toFixed(1) ?? '85.0'}</span>
                </div>
              </div>
            </div>

            <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-5 space-y-4">
              <h3 className="text-base font-semibold text-white">Posture Delta & Drivers</h3>
              <div className="p-4 bg-slate-950 border border-slate-800 rounded-lg">
                <div className="text-sm font-semibold text-white">
                  Trend: <span className="text-indigo-400">{postureDelta?.status ?? 'STABLE'}</span>
                </div>
                <div className="text-xs text-slate-400 mt-1">
                  Net change: {postureDelta?.overall_delta ? (postureDelta.overall_delta > 0 ? `+${postureDelta.overall_delta}` : postureDelta.overall_delta) : '0.0'} points
                </div>
              </div>

              <div className="space-y-2">
                <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Key Drivers</div>
                {postureDelta?.key_drivers?.map((d, i) => (
                  <div key={i} className="text-xs text-slate-300 flex items-center gap-2">
                    <span className="w-1.5 h-1.5 rounded-full bg-blue-500" />
                    {d}
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Evaluate Decision Modal */}
      {showEvaluateModal && (
        <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-slate-900 border border-slate-800 rounded-xl max-w-lg w-full p-6 space-y-5">
            <h3 className="text-lg font-bold text-white">Synthesize Security Decision</h3>
            <form onSubmit={handleEvaluate} className="space-y-4">
              <div>
                <label className="text-xs text-slate-400 font-medium">Decision Type</label>
                <select
                  value={evalDecisionType}
                  onChange={(e) => setEvalDecisionType(e.target.value)}
                  className="w-full mt-1 px-3 py-2 bg-slate-950 border border-slate-800 rounded text-sm text-white focus:outline-none focus:border-blue-500"
                >
                  <option value="INVESTIGATE">INVESTIGATE</option>
                  <option value="VALIDATE">VALIDATE</option>
                  <option value="RETEST">RETEST</option>
                  <option value="REMEDIATE">REMEDIATE</option>
                  <option value="ESCALATE">ESCALATE</option>
                  <option value="DEPRIORITIZE">DEPRIORITIZE</option>
                </select>
              </div>

              <div>
                <label className="text-xs text-slate-400 font-medium">Subject Type</label>
                <select
                  value={evalSubjectType}
                  onChange={(e) => setEvalSubjectType(e.target.value)}
                  className="w-full mt-1 px-3 py-2 bg-slate-950 border border-slate-800 rounded text-sm text-white focus:outline-none focus:border-blue-500"
                >
                  <option value="ASSET">ASSET</option>
                  <option value="FINDING">FINDING</option>
                  <option value="CONTROL">CONTROL</option>
                </select>
              </div>

              <div>
                <label className="text-xs text-slate-400 font-medium">Subject Identifier</label>
                <input
                  type="text"
                  value={evalSubjectId}
                  onChange={(e) => setEvalSubjectId(e.target.value)}
                  className="w-full mt-1 px-3 py-2 bg-slate-950 border border-slate-800 rounded text-sm text-white focus:outline-none focus:border-blue-500"
                  required
                />
              </div>

              <div>
                <label className="text-xs text-slate-400 font-medium">Target Endpoint or Hostname</label>
                <input
                  type="text"
                  value={evalTarget}
                  onChange={(e) => setEvalTarget(e.target.value)}
                  className="w-full mt-1 px-3 py-2 bg-slate-950 border border-slate-800 rounded text-sm text-white focus:outline-none focus:border-blue-500"
                />
              </div>

              <div className="flex justify-end gap-3 pt-3">
                <button
                  type="button"
                  onClick={() => setShowEvaluateModal(false)}
                  className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded text-sm"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={loading}
                  className="px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded text-sm font-medium"
                >
                  Synthesize
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Approval / Reject / Override Modal */}
      {showApprovalModal && (
        <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-slate-900 border border-slate-800 rounded-xl max-w-md w-full p-6 space-y-4">
            <h3 className="text-lg font-bold text-white">
              Confirm {approvalAction} on {targetDecisionId}
            </h3>
            <p className="text-xs text-slate-400">
              This action will update the decision lifecycle and trigger execution or record an analyst override disposition.
            </p>

            <div>
              <label className="text-xs text-slate-400 font-medium">Rationale / Notes</label>
              <textarea
                value={approvalReason}
                onChange={(e) => setApprovalReason(e.target.value)}
                rows={3}
                className="w-full mt-1 px-3 py-2 bg-slate-950 border border-slate-800 rounded text-sm text-white focus:outline-none focus:border-blue-500"
              />
            </div>

            <div className="flex justify-end gap-3 pt-2">
              <button
                type="button"
                onClick={() => setShowApprovalModal(false)}
                className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded text-sm"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleDecisionAction}
                disabled={loading}
                className={`px-4 py-2 text-white rounded text-sm font-medium ${
                  approvalAction === 'APPROVE'
                    ? 'bg-emerald-600 hover:bg-emerald-500'
                    : approvalAction === 'REJECT'
                    ? 'bg-rose-600 hover:bg-rose-500'
                    : 'bg-indigo-600 hover:bg-indigo-500'
                }`}
              >
                Confirm {approvalAction}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
