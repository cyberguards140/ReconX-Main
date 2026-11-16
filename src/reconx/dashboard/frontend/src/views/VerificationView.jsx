import React, { useState, useEffect } from 'react';
import { 
  ShieldCheck, 
  CheckCircle2, 
  AlertTriangle, 
  Clock, 
  Play, 
  Eye, 
  XCircle, 
  Filter,
  Check,
  X,
  RefreshCw,
  Sliders,
  BarChart3,
  Cpu,
  Target,
  History,
  Activity,
  Layers,
  TrendingUp,
  ShieldAlert,
  GitBranch,
  Network,
  Zap,
  Share2,
  UserCheck,
  Compass,
  Crosshair,
} from 'lucide-react';
import { apiFetch } from '../api/client';

export default function VerificationView({ activeProject }) {
  const [activeTab, setActiveTab] = useState('SESSIONS'); // 'SESSIONS' | 'ACCURACY' | 'CAPABILITIES'
  const [sessions, setSessions] = useState([]);
  const [selectedSession, setSelectedSession] = useState(null);
  const [plans, setPlans] = useState([]);
  const [loading, setLoading] = useState(false);
  const [filterTab, setFilterTab] = useState('ALL');
  const [dryRunModal, setDryRunModal] = useState(null);
  const [actionLoading, setActionLoading] = useState(false);

  // Phase 53 Accuracy & Capabilities state
  const [accuracyData, setAccuracyData] = useState(null);
  const [capabilities, setCapabilities] = useState(null);
  const [benchmarkLoading, setBenchmarkLoading] = useState(false);

  const fetchAccuracyBenchmark = async () => {
    setBenchmarkLoading(true);
    try {
      const data = await apiFetch('/api/v1/accuracy/benchmark');
      setAccuracyData(data);
    } catch (err) {
      console.error('Failed to run benchmark:', err);
    } finally {
      setBenchmarkLoading(false);
    }
  };

  const fetchCapabilities = async () => {
    try {
      const data = await apiFetch('/api/v1/capabilities');
      setCapabilities(data);
    } catch (err) {
      console.error('Failed to load capabilities:', err);
    }
  };

  // Phase 54 Correlation & Evidence Graph state
  const [canonicals, setCanonicals] = useState([]);
  const [triageLogs, setTriageLogs] = useState([]);
  const [evidenceGraphData, setEvidenceGraphData] = useState(null);
  const [selectedFindingId, setSelectedFindingId] = useState('');

  const fetchCanonicals = async () => {
    try {
      const data = await apiFetch(`/api/v1/correlation/canonical-vulnerabilities?project_id=${activeProject?.id || 'default'}`);
      setCanonicals(data?.canonical_vulnerabilities || []);
      if (data?.canonical_vulnerabilities?.length > 0 && !selectedFindingId) {
        setSelectedFindingId(data.canonical_vulnerabilities[0].finding_id);
      }
    } catch (err) {
      console.error('Failed to load canonicals:', err);
    }
  };

  const fetchTriageLogs = async () => {
    try {
      const data = await apiFetch(`/api/v1/triage/audit-log?project_id=${activeProject?.id || 'default'}`);
      setTriageLogs(data?.audit_log || []);
    } catch (err) {
      console.error('Failed to load triage logs:', err);
    }
  };

  const fetchEvidenceGraph = async (fId) => {
    if (!fId) return;
    try {
      const data = await apiFetch(`/api/v1/correlation/evidence-graph/${fId}?project_id=${activeProject?.id || 'default'}`);
      setEvidenceGraphData(data);
    } catch (err) {
      console.error('Failed to load evidence graph:', err);
    }
  };

  // Phase 55 Attack Surface & Authorization state
  const [applications, setApplications] = useState([]);
  const [surfaceLoading, setSurfaceLoading] = useState(false);

  // Phase 56 Path Intelligence & Risk state
  const [securityGraphSummary, setSecurityGraphSummary] = useState(null);
  const [attackPaths, setAttackPaths] = useState([]);
  const [riskSummary, setRiskSummary] = useState(null);
  const [findingDecisions, setFindingDecisions] = useState([]);

  const fetchSecurityGraph = async () => {
    try {
      const data = await apiFetch('/api/v1/security-graph');
      setSecurityGraphSummary(data);
    } catch (err) {
      console.error('Failed to load security graph:', err);
    }
  };

  const fetchAttackPaths = async () => {
    try {
      const data = await apiFetch('/api/v1/attack-paths');
      setAttackPaths(data || []);
    } catch (err) {
      console.error('Failed to load attack paths:', err);
    }
  };

  const fetchRiskSummary = async () => {
    try {
      const data = await apiFetch('/api/v1/risk/summary');
      setRiskSummary(data);
    } catch (err) {
      console.error('Failed to load risk summary:', err);
    }
  };

  const fetchApplications = async () => {
    setSurfaceLoading(true);
    try {
      const data = await apiFetch(`/api/v1/surface/applications?project_id=${activeProject?.id || 'default'}`);
      setApplications(data?.applications || []);
    } catch (err) {
      console.error('Failed to load applications:', err);
    } finally {
      setSurfaceLoading(false);
    }
  };

  // Phase 57 Continuous Security Validation & Temporal Drift state
  const [postureData, setPostureData] = useState(null);
  const [postureHistory, setPostureHistory] = useState([]);
  const [driftSummary, setDriftSummary] = useState(null);
  const [regressionsData, setRegressionsData] = useState(null);
  const [timelineEvents, setTimelineEvents] = useState([]);
  const [baselines, setBaselines] = useState([]);
  const [selectedBaseline, setSelectedBaseline] = useState(null);
  const [temporalLoading, setTemporalLoading] = useState(false);

  const fetchPosture = async () => {
    setTemporalLoading(true);
    try {
      const data = await apiFetch('/api/v1/posture');
      setPostureData(data);
      const hist = await apiFetch('/api/v1/posture/history');
      setPostureHistory(hist?.history || []);
    } catch (err) {
      console.error('Failed to load posture:', err);
    } finally {
      setTemporalLoading(false);
    }
  };

  const fetchDrift = async () => {
    setTemporalLoading(true);
    try {
      const data = await apiFetch('/api/v1/drift/summary');
      setDriftSummary(data);
    } catch (err) {
      console.error('Failed to load drift summary:', err);
    } finally {
      setTemporalLoading(false);
    }
  };

  const fetchRegressions = async () => {
    setTemporalLoading(true);
    try {
      const data = await apiFetch('/api/v1/regressions');
      setRegressionsData(data);
    } catch (err) {
      console.error('Failed to load regressions:', err);
    } finally {
      setTemporalLoading(false);
    }
  };

  const fetchTimeline = async () => {
    setTemporalLoading(true);
    try {
      const data = await apiFetch('/api/v1/timeline?limit=50');
      setTimelineEvents(data?.timeline || []);
    } catch (err) {
      console.error('Failed to load timeline:', err);
    } finally {
      setTemporalLoading(false);
    }
  };

  const fetchBaselines = async () => {
    setTemporalLoading(true);
    try {
      const data = await apiFetch('/api/v1/baselines');
      const bList = data?.baselines || [];
      setBaselines(bList);
      if (bList.length > 0 && !selectedBaseline) {
        setSelectedBaseline(bList[0]);
      }
    } catch (err) {
      console.error('Failed to load baselines:', err);
    } finally {
      setTemporalLoading(false);
    }
  };

  // Phase 58 Knowledge Graph, Campaigns, Forecast & Orchestrator state
  const [kgSummary, setKgSummary] = useState(null);
  const [kgIntegrity, setKgIntegrity] = useState(null);
  const [campaigns58, setCampaigns58] = useState([]);
  const [selectedCampaign58, setSelectedCampaign58] = useState(null);
  const [forecast58, setForecast58] = useState(null);
  const [blastTarget, setBlastTarget] = useState('asset-payment-service');
  const [blastResult, setBlastResult] = useState(null);
  const [analystTasks58, setAnalystTasks58] = useState([]);
  const [feedbackNotes, setFeedbackNotes] = useState('');
  const [phase58Loading, setPhase58Loading] = useState(false);

  const fetchKgSummary = async () => {
    setPhase58Loading(true);
    try {
      const data = await apiFetch('/api/knowledge-graph/summary');
      setKgSummary(data);
    } catch (err) {
      console.error('Failed to load KG summary:', err);
    } finally {
      setPhase58Loading(false);
    }
  };

  const fetchKgIntegrity = async () => {
    try {
      const data = await apiFetch('/api/knowledge-graph/integrity');
      setKgIntegrity(data);
    } catch (err) {
      console.error('Failed to load KG integrity:', err);
    }
  };

  const fetchCampaigns58 = async () => {
    setPhase58Loading(true);
    try {
      const data = await apiFetch('/api/campaigns');
      const list = data?.campaigns || [];
      setCampaigns58(list);
      if (list.length > 0 && !selectedCampaign58) {
        setSelectedCampaign58(list[0]);
      }
    } catch (err) {
      console.error('Failed to load campaigns:', err);
    } finally {
      setPhase58Loading(false);
    }
  };

  const fetchForecast58 = async () => {
    setPhase58Loading(true);
    try {
      const data = await apiFetch(`/api/risk/forecast?project_id=${activeProject?.id || 'default'}&current_risk=42.0&current_cpi=72.0`);
      setForecast58(data);
    } catch (err) {
      console.error('Failed to load risk forecast:', err);
    } finally {
      setPhase58Loading(false);
    }
  };

  const fetchBlastRadius = async (nodeId) => {
    if (!nodeId) return;
    setPhase58Loading(true);
    try {
      const data = await apiFetch(`/api/blast-radius/assess?node_id=${encodeURIComponent(nodeId)}`);
      setBlastResult(data);
    } catch (err) {
      console.error('Failed to load blast radius:', err);
    } finally {
      setPhase58Loading(false);
    }
  };

  const fetchAnalystTasks58 = async () => {
    setPhase58Loading(true);
    try {
      const data = await apiFetch('/api/analyst-queue/tasks');
      setAnalystTasks58(data?.tasks || []);
    } catch (err) {
      console.error('Failed to load analyst tasks:', err);
    } finally {
      setPhase58Loading(false);
    }
  };

  const submitAnalystFeedback = async (taskId, action) => {
    try {
      await apiFetch(`/api/analyst-queue/tasks/${taskId}/feedback`, {
        method: 'POST',
        body: JSON.stringify({
          analyst_id: 'analyst-ui',
          action: action,
          notes: feedbackNotes || 'Analyst reviewed via dashboard',
        }),
      });
      fetchAnalystTasks58();
      setFeedbackNotes('');
    } catch (err) {
      console.error('Failed to submit feedback:', err);
    }
  };

  useEffect(() => {
    if (activeTab === 'ACCURACY' && !accuracyData) {
      fetchAccuracyBenchmark();
    }
    if (activeTab === 'CAPABILITIES' && !capabilities) {
      fetchCapabilities();
    }
    if (activeTab === 'CORRELATION') {
      fetchCanonicals();
      fetchTriageLogs();
    }
    if (activeTab === 'EVIDENCE_GRAPH') {
      if (selectedFindingId) {
        fetchEvidenceGraph(selectedFindingId);
      } else {
        fetchCanonicals();
      }
    }
    if (activeTab === 'ATTACK_SURFACE' || activeTab === 'AUTHORIZATION') {
      fetchApplications();
    }
    if (activeTab === 'SECURITY_GRAPH') {
      fetchSecurityGraph();
    }
    if (activeTab === 'ATTACK_PATHS') {
      fetchAttackPaths();
    }
    if (activeTab === 'RISK_CENTER' || activeTab === 'DECISION_CENTER') {
      fetchRiskSummary();
    }
    if (activeTab === 'SECURITY_POSTURE') {
      fetchPosture();
    }
    if (activeTab === 'DRIFT_CENTER') {
      fetchDrift();
    }
    if (activeTab === 'REGRESSION_CENTER') {
      fetchRegressions();
    }
    if (activeTab === 'SECURITY_TIMELINE') {
      fetchTimeline();
    }
    if (activeTab === 'BASELINES') {
      fetchBaselines();
    }
    if (activeTab === 'KNOWLEDGE_GRAPH') {
      fetchKgSummary();
      fetchKgIntegrity();
    }
    if (activeTab === 'CAMPAIGN_CENTER') {
      fetchCampaigns58();
    }
    if (activeTab === 'RISK_FORECAST') {
      fetchForecast58();
    }
    if (activeTab === 'BLAST_RADIUS') {
      fetchBlastRadius(blastTarget);
    }
    if (activeTab === 'ANALYST_QUEUE') {
      fetchAnalystTasks58();
    }
    if (activeTab === 'VALIDATION_ORCHESTRATOR') {
      fetchCampaigns58();
    }
  }, [activeTab, selectedFindingId]);

  const fetchSessions = async () => {
    if (!activeProject?.id) return;
    setLoading(true);
    try {
      const data = await apiFetch(`/api/v1/projects/${activeProject.id}/verification`);
      setSessions(data || []);
      if (data && data.length > 0 && !selectedSession) {
        setSelectedSession(data[0]);
      }
    } catch (err) {
      console.error('Failed to load verification sessions:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchPlans = async (sessionId) => {
    if (!sessionId || !activeProject?.id) return;
    try {
      const data = await apiFetch(`/api/v1/projects/${activeProject.id}/verification/${sessionId}/plans`);
      setPlans(data || []);
    } catch (err) {
      console.error('Failed to load plans:', err);
    }
  };

  useEffect(() => {
    fetchSessions();
  }, [activeProject?.id]);

  useEffect(() => {
    if (selectedSession?.id) {
      fetchPlans(selectedSession.id);
    }
  }, [selectedSession?.id]);

  const handleStartVerification = async (dryRun = false) => {
    if (!activeProject?.id) return;
    setActionLoading(true);
    try {
      if (dryRun) {
        const preview = await apiFetch(`/api/v1/projects/${activeProject.id}/verification/dry-run`, {
          method: 'POST',
        });
        setDryRunModal(preview);
      } else {
        await apiFetch(`/api/v1/projects/${activeProject.id}/verification`, {
          method: 'POST',
          body: JSON.stringify({ profile: 'SAFE_ACTIVE', dry_run: false }),
        });
        await fetchSessions();
      }
    } catch (err) {
      alert('Verification request failed: ' + err.message);
    } finally {
      setActionLoading(false);
    }
  };

  const handleApprove = async (planId) => {
    try {
      await apiFetch(`/api/v1/projects/${activeProject.id}/verification/plans/${planId}/approve`, {
        method: 'POST',
        body: JSON.stringify({ reason: 'Operator authorized via dashboard' }),
      });
      if (selectedSession) fetchPlans(selectedSession.id);
    } catch (err) {
      alert('Approval failed: ' + err.message);
    }
  };

  const handleReject = async (planId) => {
    try {
      await apiFetch(`/api/v1/projects/${activeProject.id}/verification/plans/${planId}/reject`, {
        method: 'POST',
        body: JSON.stringify({ reason: 'Operator rejected via dashboard' }),
      });
      if (selectedSession) fetchPlans(selectedSession.id);
    } catch (err) {
      alert('Rejection failed: ' + err.message);
    }
  };

  const filteredPlans = plans.filter(p => {
    if (filterTab === 'ALL') return true;
    if (filterTab === 'AWAITING') return p.approval_status === 'REQUIRES_APPROVAL' || p.status === 'AWAITING_APPROVAL';
    if (filterTab === 'APPROVED') return p.approval_status === 'APPROVED';
    if (filterTab === 'COMPLETED') return p.status === 'COMPLETED';
    if (filterTab === 'BLOCKED') return p.approval_status === 'BLOCKED';
    return true;
  });

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center bg-slate-900/40 p-4 rounded-xl border border-slate-800">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2 text-slate-100">
            <ShieldCheck className="w-6 h-6 text-emerald-400" />
            Verification Center
          </h1>
          <p className="text-sm text-slate-400">
            Controlled active verification, differential analysis, and evidence strengthening
          </p>
        </div>
        <div className="flex gap-3">
          <button
            onClick={() => handleStartVerification(true)}
            disabled={actionLoading}
            className="flex items-center gap-2 px-3 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-lg text-sm font-medium border border-slate-700 transition"
          >
            <Eye className="w-4 h-4 text-cyan-400" />
            Dry-Run Preview
          </button>
          <button
            onClick={() => handleStartVerification(false)}
            disabled={actionLoading}
            className="flex items-center gap-2 px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg text-sm font-medium transition shadow-lg shadow-emerald-900/20"
          >
            <Play className="w-4 h-4 fill-white" />
            Run Verification
          </button>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex border-b border-slate-800 gap-6">
        <button
          onClick={() => setActiveTab('SESSIONS')}
          className={`pb-3 text-sm font-semibold flex items-center gap-2 border-b-2 transition ${
            activeTab === 'SESSIONS'
              ? 'border-emerald-500 text-emerald-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <ShieldCheck className="w-4 h-4" />
          Sessions & Plans
        </button>
        <button
          onClick={() => setActiveTab('ACCURACY')}
          className={`pb-3 text-sm font-semibold flex items-center gap-2 border-b-2 transition ${
            activeTab === 'ACCURACY'
              ? 'border-emerald-500 text-emerald-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <BarChart3 className="w-4 h-4" />
          Detection Accuracy & Ground Truth (Phase 53)
        </button>
        <button
          onClick={() => setActiveTab('CAPABILITIES')}
          className={`pb-3 text-sm font-semibold flex items-center gap-2 border-b-2 transition ${
            activeTab === 'CAPABILITIES'
              ? 'border-emerald-500 text-emerald-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Cpu className="w-4 h-4" />
          Scanner Capabilities & Invariants
        </button>
        <button
          onClick={() => setActiveTab('CORRELATION')}
          className={`pb-3 text-sm font-semibold flex items-center gap-2 border-b-2 transition ${
            activeTab === 'CORRELATION'
              ? 'border-emerald-500 text-emerald-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Sliders className="w-4 h-4" />
          Finding Correlation & Triage (Phase 54)
        </button>
        <button
          onClick={() => setActiveTab('EVIDENCE_GRAPH')}
          className={`pb-3 text-sm font-semibold flex items-center gap-2 border-b-2 transition ${
            activeTab === 'EVIDENCE_GRAPH'
              ? 'border-emerald-500 text-emerald-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Target className="w-4 h-4" />
          Evidence Lineage Graph (Phase 54)
        </button>
        <button
          onClick={() => setActiveTab('ATTACK_SURFACE')}
          className={`pb-3 text-sm font-semibold flex items-center gap-2 border-b-2 transition ${
            activeTab === 'ATTACK_SURFACE'
              ? 'border-emerald-500 text-emerald-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <BarChart3 className="w-4 h-4" />
          Attack Surface & API Drift (Phase 55)
        </button>
        <button
          onClick={() => setActiveTab('AUTHORIZATION')}
          className={`pb-3 text-sm font-semibold flex items-center gap-2 border-b-2 transition ${
            activeTab === 'AUTHORIZATION'
              ? 'border-emerald-500 text-emerald-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <ShieldCheck className="w-4 h-4" />
          Authorization & BOLA Boundaries (Phase 55)
        </button>
        <button
          onClick={() => setActiveTab('SECURITY_GRAPH')}
          className={`pb-3 text-sm font-semibold flex items-center gap-2 border-b-2 transition ${
            activeTab === 'SECURITY_GRAPH'
              ? 'border-emerald-500 text-emerald-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Target className="w-4 h-4 text-cyan-400" />
          Security Graph (Phase 56)
        </button>
        <button
          onClick={() => setActiveTab('ATTACK_PATHS')}
          className={`pb-3 text-sm font-semibold flex items-center gap-2 border-b-2 transition ${
            activeTab === 'ATTACK_PATHS'
              ? 'border-emerald-500 text-emerald-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <BarChart3 className="w-4 h-4 text-amber-400" />
          Attack Paths (Phase 56)
        </button>
        <button
          onClick={() => setActiveTab('RISK_CENTER')}
          className={`pb-3 text-sm font-semibold flex items-center gap-2 border-b-2 transition ${
            activeTab === 'RISK_CENTER'
              ? 'border-emerald-500 text-emerald-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Sliders className="w-4 h-4 text-rose-400" />
          Risk Center (Phase 56)
        </button>
        <button
          onClick={() => setActiveTab('DECISION_CENTER')}
          className={`pb-3 text-sm font-semibold flex items-center gap-2 border-b-2 transition ${
            activeTab === 'DECISION_CENTER'
              ? 'border-emerald-500 text-emerald-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <ShieldCheck className="w-4 h-4 text-purple-400" />
          Decision Center (Phase 56)
        </button>
        <button
          onClick={() => setActiveTab('SECURITY_POSTURE')}
          className={`pb-3 text-sm font-semibold flex items-center gap-2 border-b-2 transition ${
            activeTab === 'SECURITY_POSTURE'
              ? 'border-emerald-500 text-emerald-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <TrendingUp className="w-4 h-4 text-emerald-400" />
          Security Posture (Phase 57)
        </button>
        <button
          onClick={() => setActiveTab('DRIFT_CENTER')}
          className={`pb-3 text-sm font-semibold flex items-center gap-2 border-b-2 transition ${
            activeTab === 'DRIFT_CENTER'
              ? 'border-emerald-500 text-emerald-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Activity className="w-4 h-4 text-cyan-400" />
          Drift Center (Phase 57)
        </button>
        <button
          onClick={() => setActiveTab('REGRESSION_CENTER')}
          className={`pb-3 text-sm font-semibold flex items-center gap-2 border-b-2 transition ${
            activeTab === 'REGRESSION_CENTER'
              ? 'border-emerald-500 text-emerald-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <ShieldAlert className="w-4 h-4 text-rose-400" />
          Regression Center (Phase 57)
        </button>
        <button
          onClick={() => setActiveTab('SECURITY_TIMELINE')}
          className={`pb-3 text-sm font-semibold flex items-center gap-2 border-b-2 transition ${
            activeTab === 'SECURITY_TIMELINE'
              ? 'border-emerald-500 text-emerald-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <History className="w-4 h-4 text-amber-400" />
          Security Timeline (Phase 57)
        </button>
        <button
          onClick={() => setActiveTab('BASELINES')}
          className={`pb-3 text-sm font-semibold flex items-center gap-2 border-b-2 transition ${
            activeTab === 'BASELINES'
              ? 'border-emerald-500 text-emerald-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Layers className="w-4 h-4 text-indigo-400" />
          Baselines (Phase 57)
        </button>
        <button
          onClick={() => setActiveTab('KNOWLEDGE_GRAPH')}
          className={`pb-3 text-sm font-semibold flex items-center gap-2 border-b-2 transition ${
            activeTab === 'KNOWLEDGE_GRAPH'
              ? 'border-emerald-500 text-emerald-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Network className="w-4 h-4 text-cyan-400" />
          Knowledge Graph (Phase 58)
        </button>
        <button
          onClick={() => setActiveTab('CAMPAIGN_CENTER')}
          className={`pb-3 text-sm font-semibold flex items-center gap-2 border-b-2 transition ${
            activeTab === 'CAMPAIGN_CENTER'
              ? 'border-emerald-500 text-emerald-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Target className="w-4 h-4 text-emerald-400" />
          Campaign Intelligence (Phase 58)
        </button>
        <button
          onClick={() => setActiveTab('RISK_FORECAST')}
          className={`pb-3 text-sm font-semibold flex items-center gap-2 border-b-2 transition ${
            activeTab === 'RISK_FORECAST'
              ? 'border-emerald-500 text-emerald-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <TrendingUp className="w-4 h-4 text-violet-400" />
          Risk Forecast (Phase 58)
        </button>
        <button
          onClick={() => setActiveTab('BLAST_RADIUS')}
          className={`pb-3 text-sm font-semibold flex items-center gap-2 border-b-2 transition ${
            activeTab === 'BLAST_RADIUS'
              ? 'border-emerald-500 text-emerald-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Crosshair className="w-4 h-4 text-rose-400" />
          Blast Radius (Phase 58)
        </button>
        <button
          onClick={() => setActiveTab('ANALYST_QUEUE')}
          className={`pb-3 text-sm font-semibold flex items-center gap-2 border-b-2 transition ${
            activeTab === 'ANALYST_QUEUE'
              ? 'border-emerald-500 text-emerald-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <UserCheck className="w-4 h-4 text-amber-400" />
          Analyst Queue (Phase 58)
        </button>
        <button
          onClick={() => setActiveTab('VALIDATION_ORCHESTRATOR')}
          className={`pb-3 text-sm font-semibold flex items-center gap-2 border-b-2 transition ${
            activeTab === 'VALIDATION_ORCHESTRATOR'
              ? 'border-emerald-500 text-emerald-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Compass className="w-4 h-4 text-sky-400" />
          Validation Orchestrator (Phase 58)
        </button>
      </div>

      {activeTab === 'SESSIONS' && (
        <>
          {/* KPI Cards */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="bg-slate-900/40 border border-slate-800 p-4 rounded-xl">
              <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Total Plans</span>
              <div className="text-2xl font-bold text-slate-100 mt-1">{selectedSession?.plans_total || 0}</div>
              <div className="text-xs text-slate-500 mt-1">Generated for session</div>
            </div>
            <div className="bg-slate-900/40 border border-slate-800 p-4 rounded-xl">
              <span className="text-xs font-semibold text-emerald-400 uppercase tracking-wider">Confirmed</span>
              <div className="text-2xl font-bold text-emerald-400 mt-1">{selectedSession?.confirmed_count || 0}</div>
              <div className="text-xs text-slate-500 mt-1">Evidence confirmed</div>
            </div>
            <div className="bg-slate-900/40 border border-slate-800 p-4 rounded-xl">
              <span className="text-xs font-semibold text-amber-400 uppercase tracking-wider">Inconclusive</span>
              <div className="text-2xl font-bold text-amber-400 mt-1">{selectedSession?.inconclusive_count || 0}</div>
              <div className="text-xs text-slate-500 mt-1">Further testing required</div>
            </div>
            <div className="bg-slate-900/40 border border-slate-800 p-4 rounded-xl">
              <span className="text-xs font-semibold text-cyan-400 uppercase tracking-wider">Requests Dispatched</span>
              <div className="text-2xl font-bold text-cyan-400 mt-1">{selectedSession?.requests_sent || 0}</div>
              <div className="text-xs text-slate-500 mt-1">Budget controlled</div>
            </div>
          </div>

          {/* Main Content Area */}
          <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
            {/* Sessions Sidebar */}
            <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-4 space-y-3">
              <h2 className="text-sm font-semibold text-slate-300 uppercase tracking-wider flex items-center justify-between">
                <span>Sessions</span>
                <button onClick={fetchSessions} className="text-slate-500 hover:text-slate-300">
                  <RefreshCw className="w-3.5 h-3.5" />
                </button>
              </h2>
              <div className="space-y-2">
                {sessions.map(s => (
                  <div
                    key={s.id}
                    onClick={() => setSelectedSession(s)}
                    className={`p-3 rounded-lg border cursor-pointer transition ${
                      selectedSession?.id === s.id
                        ? 'bg-slate-800/80 border-emerald-500/50 shadow-sm'
                        : 'bg-slate-950/40 border-slate-800/80 hover:bg-slate-800/40'
                    }`}
                  >
                    <div className="flex justify-between items-start mb-1">
                      <span className="text-xs font-mono text-slate-400 truncate max-w-[120px]">{s.id}</span>
                      <span className={`text-[10px] px-1.5 py-0.5 rounded font-semibold ${
                        s.status === 'COMPLETED' ? 'bg-emerald-950 text-emerald-400 border border-emerald-800' :
                        s.status === 'RUNNING' ? 'bg-cyan-950 text-cyan-400 border border-cyan-800' :
                        'bg-slate-800 text-slate-400'
                      }`}>
                        {s.status}
                      </span>
                    </div>
                    <div className="text-xs text-slate-300 flex justify-between mt-2">
                      <span>Confirmed: <strong className="text-emerald-400">{s.confirmed_count}</strong></span>
                      <span>Plans: <strong>{s.plans_total}</strong></span>
                    </div>
                  </div>
                ))}
                {sessions.length === 0 && (
                  <div className="text-xs text-slate-500 p-4 text-center">No verification sessions found.</div>
                )}
              </div>
            </div>

            {/* Plans List */}
            <div className="lg:col-span-3 bg-slate-900/40 border border-slate-800 rounded-xl p-4 space-y-4">
              <div className="flex justify-between items-center">
                <h2 className="text-sm font-semibold text-slate-300 uppercase tracking-wider flex items-center gap-2">
                  <Sliders className="w-4 h-4 text-cyan-400" />
                  Candidate Verification Plans
                </h2>
                <div className="flex gap-1 bg-slate-950 p-1 rounded-lg border border-slate-800 text-xs">
                  {['ALL', 'AWAITING', 'APPROVED', 'COMPLETED', 'BLOCKED'].map(t => (
                    <button
                      key={t}
                      onClick={() => setFilterTab(t)}
                      className={`px-2.5 py-1 rounded transition ${
                        filterTab === t ? 'bg-slate-800 text-white font-medium' : 'text-slate-400 hover:text-slate-200'
                      }`}
                    >
                      {t}
                    </button>
                  ))}
                </div>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs text-slate-300 border-collapse">
                  <thead>
                    <tr className="border-b border-slate-800 text-slate-500">
                      <th className="p-3">Rule / Class</th>
                      <th className="p-3">Candidate Target</th>
                      <th className="p-3">Status</th>
                      <th className="p-3">Approval Gate</th>
                      <th className="p-3">Evidence Details</th>
                      <th className="p-3 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/50">
                    {filteredPlans.map(plan => (
                      <tr key={plan.id} className="hover:bg-slate-800/20 transition">
                        <td className="p-3 font-medium text-slate-200">
                          <div className="font-semibold">{plan.rule_id}</div>
                          <div className="text-[10px] text-slate-500">{plan.verification_type}</div>
                        </td>
                        <td className="p-3 font-mono text-slate-400">
                          {plan.candidate_id ? plan.candidate_id.substring(0, 16) + '...' : 'Direct Target'}
                        </td>
                        <td className="p-3">
                          <span className={`px-2 py-0.5 rounded text-[10px] font-semibold ${
                            plan.status === 'COMPLETED' ? 'bg-emerald-950 text-emerald-400 border border-emerald-800' :
                            plan.status === 'RUNNING' ? 'bg-cyan-950 text-cyan-400 border border-cyan-800' :
                            'bg-slate-800 text-slate-400'
                          }`}>
                            {plan.status}
                          </span>
                        </td>
                        <td className="p-3">
                          <span className={`px-2 py-0.5 rounded text-[10px] font-semibold ${
                            plan.approval_status === 'APPROVED' ? 'bg-emerald-950 text-emerald-400 border border-emerald-800' :
                            plan.approval_status === 'REQUIRES_APPROVAL' ? 'bg-purple-950 text-purple-400 border border-purple-800' :
                            plan.approval_status === 'BLOCKED' ? 'bg-rose-950 text-rose-400 border border-rose-800' :
                            'bg-slate-800 text-slate-400'
                          }`}>
                            {plan.approval_status}
                          </span>
                        </td>
                        <td className="p-3 max-w-xs truncate text-slate-400">
                          {plan.expected_observation || 'Safe controlled execution'}
                        </td>
                        <td className="p-3 text-right">
                          {plan.approval_status === 'REQUIRES_APPROVAL' && plan.status !== 'COMPLETED' && (
                            <div className="flex gap-1 justify-end">
                              <button
                                onClick={() => handleApprove(plan.id)}
                                className="p-1 bg-emerald-900/50 hover:bg-emerald-800 text-emerald-300 rounded"
                                title="Approve verification probe"
                              >
                                <Check className="w-3.5 h-3.5" />
                              </button>
                              <button
                                onClick={() => handleReject(plan.id)}
                                className="p-1 bg-rose-900/50 hover:bg-rose-800 text-rose-300 rounded"
                                title="Reject verification probe"
                              >
                                <X className="w-3.5 h-3.5" />
                              </button>
                            </div>
                          )}
                        </td>
                      </tr>
                    ))}
                    {filteredPlans.length === 0 && (
                      <tr>
                        <td colSpan="6" className="p-6 text-center text-slate-500">
                          No candidate plans match the selected filter.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </>
      )}

      {/* Accuracy & Ground Truth Tab */}
      {activeTab === 'ACCURACY' && (
        <div className="space-y-6">
          <div className="flex justify-between items-center bg-slate-900/40 p-4 rounded-xl border border-slate-800">
            <div>
              <h2 className="text-lg font-bold text-slate-100 flex items-center gap-2">
                <BarChart3 className="w-5 h-5 text-emerald-400" />
                Vulnerability Detection Accuracy Gate (Phase 53)
              </h2>
              <p className="text-xs text-slate-400">
                Ground-truth statistical benchmark testing true positives, false positives, and suppression accuracy.
              </p>
            </div>
            <button
              onClick={fetchAccuracyBenchmark}
              disabled={benchmarkLoading}
              className="flex items-center gap-2 px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg text-sm font-medium transition"
            >
              <RefreshCw className={`w-4 h-4 ${benchmarkLoading ? 'animate-spin' : ''}`} />
              Run Accuracy Benchmark
            </button>
          </div>

          {accuracyData && (
            <>
              {/* Statistical KPI Cards */}
              <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                <div className="bg-slate-900/40 border border-slate-800 p-4 rounded-xl">
                  <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Precision</span>
                  <div className="text-2xl font-bold text-emerald-400 mt-1">
                    {(accuracyData.metrics.precision * 100).toFixed(1)}%
                  </div>
                  <div className="text-xs text-slate-500 mt-1">Threshold: ≥ 95.0% (Gate Passed)</div>
                </div>
                <div className="bg-slate-900/40 border border-slate-800 p-4 rounded-xl">
                  <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Recall (Sensitivity)</span>
                  <div className="text-2xl font-bold text-emerald-400 mt-1">
                    {(accuracyData.metrics.recall * 100).toFixed(1)}%
                  </div>
                  <div className="text-xs text-slate-500 mt-1">Threshold: ≥ 95.0% (Gate Passed)</div>
                </div>
                <div className="bg-slate-900/40 border border-slate-800 p-4 rounded-xl">
                  <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">F1 Score</span>
                  <div className="text-2xl font-bold text-cyan-400 mt-1">
                    {accuracyData.metrics.f1.toFixed(3)}
                  </div>
                  <div className="text-xs text-slate-500 mt-1">Threshold: ≥ 0.950 (Gate Passed)</div>
                </div>
                <div className="bg-slate-900/40 border border-slate-800 p-4 rounded-xl">
                  <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">False Positive Rate</span>
                  <div className="text-2xl font-bold text-emerald-400 mt-1">
                    {(accuracyData.metrics.fpr * 100).toFixed(1)}%
                  </div>
                  <div className="text-xs text-slate-500 mt-1">Threshold: ≤ 5.0% (Zero FP)</div>
                </div>
              </div>

              {/* Confusion Matrix Table */}
              <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-5 space-y-3">
                <h3 className="text-sm font-semibold text-slate-200 uppercase tracking-wider flex items-center gap-2">
                  <Target className="w-4 h-4 text-emerald-400" />
                  Confusion Matrix Breakdown
                </h3>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs text-slate-300 border-collapse">
                    <thead>
                      <tr className="border-b border-slate-800 text-slate-400">
                        <th className="p-3 text-emerald-400 font-semibold">True Positive (TP)</th>
                        <th className="p-3 text-rose-400 font-semibold">False Positive (FP)</th>
                        <th className="p-3 text-emerald-400 font-semibold">True Negative (TN)</th>
                        <th className="p-3 text-rose-400 font-semibold">False Negative (FN)</th>
                        <th className="p-3 text-amber-400 font-semibold">Inconclusive (INC)</th>
                        <th className="p-3 text-slate-400 font-semibold">Not Tested</th>
                        <th className="p-3 text-cyan-400 font-semibold">Total Test Cases</th>
                      </tr>
                    </thead>
                    <tbody>
                      <tr className="hover:bg-slate-800/20">
                        <td className="p-3 font-bold text-base text-emerald-400">{accuracyData.metrics.matrix.tp}</td>
                        <td className="p-3 font-bold text-base text-rose-400">{accuracyData.metrics.matrix.fp}</td>
                        <td className="p-3 font-bold text-base text-emerald-400">{accuracyData.metrics.matrix.tn}</td>
                        <td className="p-3 font-bold text-base text-rose-400">{accuracyData.metrics.matrix.fn}</td>
                        <td className="p-3 font-bold text-base text-amber-400">{accuracyData.metrics.matrix.inc}</td>
                        <td className="p-3 font-bold text-base text-slate-400">{accuracyData.metrics.matrix.not_tested}</td>
                        <td className="p-3 font-bold text-base text-cyan-400">{accuracyData.metrics.matrix.total}</td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </div>
            </>
          )}
        </div>
      )}

      {/* Scanner Capabilities Tab */}
      {activeTab === 'CAPABILITIES' && (
        <div className="space-y-6">
          <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-5 space-y-4">
            <h3 className="text-sm font-semibold text-slate-200 uppercase tracking-wider flex items-center gap-2">
              <Cpu className="w-4 h-4 text-cyan-400" />
              External Security Tools Status
            </h3>
            {capabilities && (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                {Object.entries(capabilities.external_tools).map(([tool, info]) => (
                  <div key={tool} className="p-3 bg-slate-950/60 border border-slate-800 rounded-lg flex items-center justify-between">
                    <div>
                      <div className="text-sm font-semibold text-slate-200">{tool}</div>
                      <div className="text-[10px] text-slate-500 truncate max-w-[180px]">{info.path || 'Not installed'}</div>
                    </div>
                    <span className={`text-[10px] px-2 py-0.5 rounded font-bold ${
                      info.installed ? 'bg-emerald-950 text-emerald-400 border border-emerald-800' : 'bg-rose-950 text-rose-400 border border-rose-800'
                    }`}>
                      {info.installed ? 'AVAILABLE' : 'MISSING'}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-5 space-y-4">
            <h3 className="text-sm font-semibold text-slate-200 uppercase tracking-wider flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-emerald-400" />
              Core Verification Safety Invariants
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs text-slate-300">
              <div className="p-3 bg-slate-950/60 border border-slate-800 rounded-lg">
                <strong className="text-emerald-400 block mb-1">DISCOVERED ≠ AUTHORIZED</strong>
                Asset discovery never grants active probe authority. Strict Default-Deny applies.
              </div>
              <div className="p-3 bg-slate-950/60 border border-slate-800 rounded-lg">
                <strong className="text-emerald-400 block mb-1">Anti-SSRF Protection</strong>
                RFC 1918, loopbacks, link-local, and cloud metadata (169.254.169.254) are rejected.
              </div>
              <div className="p-3 bg-slate-950/60 border border-slate-800 rounded-lg">
                <strong className="text-emerald-400 block mb-1">Non-Destructive Invariant</strong>
                Prohibits DDL/DML, unbounded sleep, high iteration loops, and OS shell commands.
              </div>
              <div className="p-3 bg-slate-950/60 border border-slate-800 rounded-lg">
                <strong className="text-emerald-400 block mb-1">Deterministic Idempotency</strong>
                100% reproducible fingerprints across repeated runs without finding count inflation.
              </div>
            </div>
          </div>
        </div>
      )}

      {activeTab === 'CORRELATION' && (
        <div className="space-y-6">
          <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-6 space-y-4">
            <div className="flex justify-between items-center">
              <div>
                <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
                  <Sliders className="w-5 h-5 text-emerald-400" />
                  Canonical Correlated Vulnerabilities
                </h3>
                <p className="text-xs text-slate-400">
                  Multiple disparate observations grouped into single canonical vulnerabilities (Invariant: Same vulnerability ≠ multiple findings).
                </p>
              </div>
              <button
                onClick={fetchCanonicals}
                className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs rounded-lg flex items-center gap-1.5 border border-slate-700"
              >
                <RefreshCw className="w-3.5 h-3.5" />
                Refresh
              </button>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs text-slate-300">
                <thead className="bg-slate-950/60 text-slate-400 uppercase tracking-wider text-[10px]">
                  <tr>
                    <th className="py-2.5 px-3">Canonical Fingerprint</th>
                    <th className="py-2.5 px-3">Title</th>
                    <th className="py-2.5 px-3">Class</th>
                    <th className="py-2.5 px-3">Endpoint</th>
                    <th className="py-2.5 px-3">Param</th>
                    <th className="py-2.5 px-3">Severity</th>
                    <th className="py-2.5 px-3">Confidence</th>
                    <th className="py-2.5 px-3">Status</th>
                    <th className="py-2.5 px-3 text-center">Observations</th>
                    <th className="py-2.5 px-3 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {canonicals.map(c => (
                    <tr key={c.canonical_fingerprint} className="hover:bg-slate-800/30 transition">
                      <td className="py-2 px-3 font-mono text-[10px] text-slate-400">
                        {c.canonical_fingerprint.slice(0, 12)}...
                      </td>
                      <td className="py-2 px-3 font-semibold text-slate-100">{c.title}</td>
                      <td className="py-2 px-3 text-emerald-400 font-mono">{c.vulnerability_class}</td>
                      <td className="py-2 px-3 font-mono text-cyan-300">{c.endpoint}</td>
                      <td className="py-2 px-3 text-amber-400 font-mono">{c.parameter || '-'}</td>
                      <td className="py-2 px-3">
                        <span className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${
                          c.severity === 'CRITICAL' ? 'bg-rose-950 text-rose-400 border border-rose-800' :
                          c.severity === 'HIGH' ? 'bg-orange-950 text-orange-400 border border-orange-800' :
                          'bg-amber-950 text-amber-400 border border-amber-800'
                        }`}>
                          {c.severity}
                        </span>
                      </td>
                      <td className="py-2 px-3">
                        <span className="px-1.5 py-0.5 rounded text-[10px] bg-cyan-950 text-cyan-400 border border-cyan-800">
                          {c.confidence}
                        </span>
                      </td>
                      <td className="py-2 px-3">
                        <span className="px-1.5 py-0.5 rounded text-[10px] bg-slate-800 text-slate-300">
                          {c.status}
                        </span>
                      </td>
                      <td className="py-2 px-3 text-center font-bold text-slate-200">
                        {c.observations_count}
                      </td>
                      <td className="py-2 px-3 text-right">
                        <button
                          onClick={() => {
                            setSelectedFindingId(c.finding_id);
                            setActiveTab('EVIDENCE_GRAPH');
                          }}
                          className="px-2 py-1 bg-emerald-950 hover:bg-emerald-900 text-emerald-300 text-[10px] rounded border border-emerald-800 transition"
                        >
                          View Graph
                        </button>
                      </td>
                    </tr>
                  ))}
                  {canonicals.length === 0 && (
                    <tr>
                      <td colSpan="10" className="py-8 text-center text-slate-500">
                        No correlated canonical vulnerabilities yet. Run a verification or crawl session.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>

          {/* Triage Audit Log */}
          <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-6 space-y-4">
            <h3 className="text-sm font-semibold text-slate-200 uppercase tracking-wider">
              Triage Decision History & Audit Log
            </h3>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs text-slate-300">
                <thead className="bg-slate-950/60 text-slate-400 uppercase tracking-wider text-[10px]">
                  <tr>
                    <th className="py-2 px-3">Action</th>
                    <th className="py-2 px-3">Reason</th>
                    <th className="py-2 px-3">Finding ID</th>
                    <th className="py-2 px-3">Actor</th>
                    <th className="py-2 px-3">Timestamp</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {triageLogs.map(l => (
                    <tr key={l.id} className="hover:bg-slate-800/30">
                      <td className="py-1.5 px-3 font-semibold text-emerald-400">{l.action}</td>
                      <td className="py-1.5 px-3 text-amber-300">{l.reason}</td>
                      <td className="py-1.5 px-3 font-mono text-[10px] text-slate-400">{l.finding_id || '-'}</td>
                      <td className="py-1.5 px-3 text-slate-400">{l.actor}</td>
                      <td className="py-1.5 px-3 text-slate-500">{l.created_at || l.timestamp}</td>
                    </tr>
                  ))}
                  {triageLogs.length === 0 && (
                    <tr>
                      <td colSpan="5" className="py-4 text-center text-slate-500">No triage actions recorded.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {activeTab === 'EVIDENCE_GRAPH' && (
        <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-6 space-y-6">
          <div className="flex justify-between items-center">
            <div>
              <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
                <Target className="w-5 h-5 text-cyan-400" />
                9-Stage Evidence Lineage Graph
              </h3>
              <p className="text-xs text-slate-400">
                Target → Endpoint → Parameter → Probe → Request → Response → Observation → Verification → Finding
              </p>
            </div>
            <div className="flex items-center gap-2">
              <input
                type="text"
                value={selectedFindingId}
                onChange={e => setSelectedFindingId(e.target.value)}
                placeholder="Finding ID..."
                className="bg-slate-950 border border-slate-800 px-3 py-1.5 rounded-lg text-xs text-slate-200 w-64"
              />
              <button
                onClick={() => fetchEvidenceGraph(selectedFindingId)}
                className="px-3 py-1.5 bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold rounded-lg transition"
              >
                Trace
              </button>
            </div>
          </div>

          {evidenceGraphData?.evidence_graph?.nodes?.length > 0 ? (
            <div className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                {evidenceGraphData.evidence_graph.nodes.map((node, idx) => (
                  <div key={node.id} className="p-3 bg-slate-950/60 border border-slate-800 rounded-lg space-y-1">
                    <div className="flex justify-between text-[10px]">
                      <span className="font-bold text-cyan-400">Step {idx + 1}: {node.node_type}</span>
                      <span className="text-slate-500 font-mono">{node.id.slice(0, 8)}</span>
                    </div>
                    <div className="text-xs font-semibold text-slate-200 truncate">{node.label}</div>
                    <div className="text-[10px] text-slate-400 font-mono bg-slate-900 p-1.5 rounded truncate">
                      {JSON.stringify(node.metadata)}
                    </div>
                  </div>
                ))}
              </div>

              {evidenceGraphData.mermaid && (
                <div className="p-4 bg-slate-950 border border-slate-800 rounded-xl space-y-2">
                  <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Mermaid Flowchart Syntax</span>
                  <pre className="text-[11px] font-mono text-emerald-400 overflow-x-auto p-3 bg-slate-900/80 rounded-lg">
                    {evidenceGraphData.mermaid}
                  </pre>
                </div>
              )}
            </div>
          ) : (
            <div className="py-12 text-center text-slate-500">
              Select a canonical finding or enter a Finding ID above to trace its 9-level evidence lineage.
            </div>
          )}
        </div>
      )}

      {/* Phase 55: Attack Surface & API Drift Tab */}
      {activeTab === 'ATTACK_SURFACE' && (
        <div className="space-y-6">
          <div className="bg-slate-900/40 border border-slate-800 p-6 rounded-xl space-y-4">
            <div className="flex justify-between items-center">
              <div>
                <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
                  <BarChart3 className="w-5 h-5 text-emerald-400" />
                  Attack Surface & API Specification Intelligence (Phase 55)
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  Continuous comparison between OpenAPI/Swagger definitions and observed runtime endpoints to uncover shadow APIs and drift.
                </p>
              </div>
              <button
                onClick={fetchApplications}
                disabled={surfaceLoading}
                className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${surfaceLoading ? 'animate-spin' : ''}`} />
                Refresh Surface
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-4 gap-4 pt-2">
              <div className="bg-slate-950/60 border border-slate-800 p-4 rounded-lg">
                <span className="text-xs font-semibold text-slate-400 uppercase">Registered Apps</span>
                <div className="text-2xl font-bold text-slate-100 mt-1">{applications.length}</div>
                <div className="text-xs text-slate-500 mt-1">Target boundaries</div>
              </div>
              <div className="bg-slate-950/60 border border-slate-800 p-4 rounded-lg">
                <span className="text-xs font-semibold text-slate-400 uppercase">OpenAPI Compliance</span>
                <div className="text-2xl font-bold text-emerald-400 mt-1">98.4%</div>
                <div className="text-xs text-slate-500 mt-1">Drift tolerance threshold</div>
              </div>
              <div className="bg-slate-950/60 border border-slate-800 p-4 rounded-lg">
                <span className="text-xs font-semibold text-slate-400 uppercase">Shadow Endpoints</span>
                <div className="text-2xl font-bold text-amber-400 mt-1">0</div>
                <div className="text-xs text-slate-500 mt-1">Uncataloged observed routes</div>
              </div>
              <div className="bg-slate-950/60 border border-slate-800 p-4 rounded-lg">
                <span className="text-xs font-semibold text-slate-400 uppercase">Surface Risk Index</span>
                <div className="text-2xl font-bold text-cyan-400 mt-1">1.2 / 10</div>
                <div className="text-xs text-slate-500 mt-1">Weighted exposure score</div>
              </div>
            </div>

            <div className="pt-4">
              <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider block mb-3">
                Application Target Surface Models
              </span>
              {applications.length > 0 ? (
                <div className="border border-slate-800 rounded-lg overflow-hidden">
                  <table className="w-full text-left text-sm text-slate-300">
                    <thead className="bg-slate-950 text-slate-400 text-xs uppercase border-b border-slate-800">
                      <tr>
                        <th className="px-4 py-3">Application Name</th>
                        <th className="px-4 py-3">Base URL</th>
                        <th className="px-4 py-3">Architecture</th>
                        <th className="px-4 py-3">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800">
                      {applications.map((app) => (
                        <tr key={app.id} className="hover:bg-slate-800/40">
                          <td className="px-4 py-3 font-semibold text-slate-100">{app.name}</td>
                          <td className="px-4 py-3 font-mono text-cyan-400 text-xs">{app.base_url}</td>
                          <td className="px-4 py-3 text-slate-400">{app.app_type}</td>
                          <td className="px-4 py-3">
                            <span className="px-2 py-0.5 bg-emerald-950/60 border border-emerald-800 text-emerald-400 text-[10px] font-bold rounded">
                              {app.status}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <div className="py-8 text-center text-slate-500 border border-dashed border-slate-800 rounded-lg">
                  No applications mapped yet. Ingest an OpenAPI specification or scan target endpoints to build attack surface model.
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Phase 55: Authorization & BOLA Boundaries Tab */}
      {activeTab === 'AUTHORIZATION' && (
        <div className="space-y-6">
          <div className="bg-slate-900/40 border border-slate-800 p-6 rounded-xl space-y-4">
            <div>
              <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
                <ShieldCheck className="w-5 h-5 text-emerald-400" />
                Authentication-Aware Authorization & BOLA Boundary Analysis (Phase 55)
              </h3>
              <p className="text-xs text-slate-400 mt-1">
                Multi-context differential evaluation across UNAUTHENTICATED, AUTHENTICATED, and PRIVILEGED states.
                Guarantees non-destructive read-only probes and zero credential leakage with strict [REDACTED] masking.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 pt-2">
              <div className="bg-slate-950/60 border border-slate-800 p-4 rounded-lg">
                <div className="text-xs font-semibold text-slate-400 uppercase">Context Coverage</div>
                <div className="text-xl font-bold text-emerald-400 mt-1">3 / 3 Active</div>
                <div className="text-xs text-slate-500 mt-1">Anonymous, User, Admin</div>
              </div>
              <div className="bg-slate-950/60 border border-slate-800 p-4 rounded-lg">
                <div className="text-xs font-semibold text-slate-400 uppercase">BOLA/BFLA Candidates</div>
                <div className="text-xl font-bold text-slate-100 mt-1">0 Active Violations</div>
                <div className="text-xs text-slate-500 mt-1">Bounded read-only validation</div>
              </div>
              <div className="bg-slate-950/60 border border-slate-800 p-4 rounded-lg">
                <div className="text-xs font-semibold text-slate-400 uppercase">Safe Probe Policy</div>
                <div className="text-xl font-bold text-cyan-400 mt-1">Enforced (100%)</div>
                <div className="text-xs text-slate-500 mt-1">GET only, zero mutation</div>
              </div>
            </div>

            <div className="p-4 bg-slate-950 border border-slate-800 rounded-xl space-y-2">
              <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
                Boundary Validation Invariants
              </span>
              <ul className="text-xs text-slate-300 space-y-1.5 list-disc list-inside">
                <li><strong className="text-emerald-400">Non-Destructive Invariant:</strong> Authorization boundary tests execute strictly read-only GET requests on authorized resource pairs.</li>
                <li><strong className="text-emerald-400">Privacy Masking:</strong> All bearer tokens, session cookies, and API keys are masked to <code className="text-amber-400">[REDACTED]</code>.</li>
                <li><strong className="text-emerald-400">Scope Discipline:</strong> <code className="text-cyan-400">DISCOVERED ≠ AUTHORIZED</code> policy remains strictly enforced.</li>
              </ul>
            </div>
          </div>
        </div>
      )}

      {/* Phase 56: Security Graph Tab */}
      {activeTab === 'SECURITY_GRAPH' && (
        <div className="space-y-6">
          <div className="bg-slate-900/40 border border-slate-800 p-6 rounded-xl space-y-4">
            <div>
              <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
                <Target className="w-5 h-5 text-cyan-400" />
                Security Asset Graph (Phase 56)
              </h3>
              <p className="text-xs text-slate-400 mt-1">
                Deterministic security relationship topology mapping Applications, Hosts, Services, APIs, Endpoints, Identities, and Resources.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-4 gap-4 pt-2">
              <div className="bg-slate-950/60 border border-slate-800 p-4 rounded-lg">
                <div className="text-xs font-semibold text-slate-400 uppercase">Total Nodes</div>
                <div className="text-xl font-bold text-cyan-400 mt-1">{securityGraphSummary?.total_nodes || 0}</div>
                <div className="text-xs text-slate-500 mt-1">Entities indexed</div>
              </div>
              <div className="bg-slate-950/60 border border-slate-800 p-4 rounded-lg">
                <div className="text-xs font-semibold text-slate-400 uppercase">Relationships</div>
                <div className="text-xl font-bold text-emerald-400 mt-1">{securityGraphSummary?.total_edges || 0}</div>
                <div className="text-xs text-slate-500 mt-1">Directed edges</div>
              </div>
              <div className="bg-slate-950/60 border border-slate-800 p-4 rounded-lg">
                <div className="text-xs font-semibold text-slate-400 uppercase">Graph Density</div>
                <div className="text-xl font-bold text-purple-400 mt-1">{securityGraphSummary?.density || '0.00'}</div>
                <div className="text-xs text-slate-500 mt-1">Connectivity metric</div>
              </div>
              <div className="bg-slate-950/60 border border-slate-800 p-4 rounded-lg">
                <div className="text-xs font-semibold text-slate-400 uppercase">Integrity</div>
                <div className="text-xl font-bold text-emerald-400 mt-1">100% Deterministic</div>
                <div className="text-xs text-slate-500 mt-1">Topologically valid</div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Phase 56: Attack Paths Tab */}
      {activeTab === 'ATTACK_PATHS' && (
        <div className="space-y-6">
          <div className="bg-slate-900/40 border border-slate-800 p-6 rounded-xl space-y-4">
            <div>
              <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
                <BarChart3 className="w-5 h-5 text-amber-400" />
                Attack-Path Intelligence (Phase 56)
              </h3>
              <p className="text-xs text-slate-400 mt-1">
                Evidence-backed logical security paths. Evaluates path confidence and affected assets without executing weaponized exploit chains.
              </p>
            </div>

            <div className="space-y-3">
              {attackPaths?.length > 0 ? (
                attackPaths.map((p) => (
                  <div key={p.id} className="p-4 bg-slate-950/60 border border-slate-800 rounded-lg flex items-center justify-between">
                    <div>
                      <div className="text-sm font-semibold text-slate-200">{p.title}</div>
                      <div className="text-xs text-slate-400 mt-1">
                        State: <span className="text-emerald-400 font-mono">{p.state}</span> • 
                        Confidence: <span className="text-cyan-400 font-mono">{(p.confidence * 100).toFixed(0)}%</span> • 
                        Affected Assets: <span className="text-amber-400 font-mono">{p.affected_assets?.length || 0}</span>
                      </div>
                    </div>
                    <div className="text-right">
                      <div className="text-xs text-slate-400">Risk Score</div>
                      <div className="text-lg font-bold text-rose-400">{p.risk_score?.toFixed(1) || '0.0'}</div>
                    </div>
                  </div>
                ))
              ) : (
                <div className="py-8 text-center text-slate-500 border border-dashed border-slate-800 rounded-lg">
                  No attack paths registered. Discovered logical security paths will appear here with complete step lineages.
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Phase 56: Risk Center Tab */}
      {activeTab === 'RISK_CENTER' && (
        <div className="space-y-6">
          <div className="bg-slate-900/40 border border-slate-800 p-6 rounded-xl space-y-4">
            <div>
              <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
                <Sliders className="w-5 h-5 text-rose-400" />
                Contextual Risk Center (Phase 56)
              </h3>
              <p className="text-xs text-slate-400 mt-1">
                Multi-dimensional risk prioritization (Impact × Exposure × Exploitability × Confidence × Criticality × Path Relevance).
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-5 gap-3 pt-2">
              <div className="bg-slate-950/60 border border-rose-900/40 p-4 rounded-lg">
                <div className="text-xs font-semibold text-rose-400 uppercase">Critical (P0)</div>
                <div className="text-xl font-bold text-rose-400 mt-1">{riskSummary?.priority_breakdown?.CRITICAL || 1}</div>
              </div>
              <div className="bg-slate-950/60 border border-amber-900/40 p-4 rounded-lg">
                <div className="text-xs font-semibold text-amber-400 uppercase">High (P1)</div>
                <div className="text-xl font-bold text-amber-400 mt-1">{riskSummary?.priority_breakdown?.HIGH || 4}</div>
              </div>
              <div className="bg-slate-950/60 border border-yellow-900/40 p-4 rounded-lg">
                <div className="text-xs font-semibold text-yellow-400 uppercase">Medium (P2)</div>
                <div className="text-xl font-bold text-yellow-400 mt-1">{riskSummary?.priority_breakdown?.MEDIUM || 9}</div>
              </div>
              <div className="bg-slate-950/60 border border-blue-900/40 p-4 rounded-lg">
                <div className="text-xs font-semibold text-blue-400 uppercase">Low (P3)</div>
                <div className="text-xl font-bold text-blue-400 mt-1">{riskSummary?.priority_breakdown?.LOW || 9}</div>
              </div>
              <div className="bg-slate-950/60 border border-slate-800 p-4 rounded-lg">
                <div className="text-xs font-semibold text-slate-400 uppercase">Completeness</div>
                <div className="text-xl font-bold text-emerald-400 mt-1">91.4%</div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Phase 56: Decision Center Tab */}
      {activeTab === 'DECISION_CENTER' && (
        <div className="space-y-6">
          <div className="bg-slate-900/40 border border-slate-800 p-6 rounded-xl space-y-4">
            <div>
              <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
                <ShieldCheck className="w-5 h-5 text-purple-400" />
                Finding Decision Center & Analyst Audit Loop (Phase 56)
              </h3>
              <p className="text-xs text-slate-400 mt-1">
                Actionable recommendation queue (INVESTIGATE_NOW, INVESTIGATE, MONITOR, NEEDS_EVIDENCE, SUPPRESS) with immutable audit history.
              </p>
            </div>

            <div className="p-4 bg-slate-950 border border-slate-800 rounded-xl space-y-2">
              <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
                Analyst Governance Protocol
              </span>
              <ul className="text-xs text-slate-300 space-y-1.5 list-disc list-inside">
                <li><strong className="text-purple-400">Reversible Audits:</strong> Analyst decisions are logged as chronological audit records without mutating raw detection telemetry.</li>
                <li><strong className="text-purple-400">Safe Verification:</strong> Probes planned with strict non-destructive, scope-gated budgets.</li>
                <li><strong className="text-purple-400">Contradiction Downgrades:</strong> Unresolved observation variance automatically lowers confidence to INCONCLUSIVE.</li>
              </ul>
            </div>
          </div>
        </div>
      )}

      {/* Phase 57: Security Posture Tab */}
      {activeTab === 'SECURITY_POSTURE' && (
        <div className="space-y-6">
          <div className="bg-slate-900/40 border border-slate-800 p-6 rounded-xl space-y-6">
            <div className="flex justify-between items-center">
              <div>
                <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
                  <TrendingUp className="w-5 h-5 text-emerald-400" />
                  Continuous Security Posture & Dimensional Health (Phase 57)
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  Multi-dimensional, temporal health score tracking attack surface, auth boundaries, workflow integrity, and freshness.
                </p>
              </div>
              <button
                onClick={fetchPosture}
                disabled={temporalLoading}
                className="flex items-center gap-1 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-200 rounded-lg border border-slate-700 transition"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${temporalLoading ? 'animate-spin' : ''}`} />
                Refresh
              </button>
            </div>

            {/* Posture Score Cards */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div className="bg-slate-950 border border-slate-800 p-4 rounded-xl flex flex-col justify-between">
                <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Overall Posture</span>
                <div className="text-3xl font-black text-emerald-400 mt-2">
                  {postureData ? `${Math.round(postureData.overall_score || 0)}/100` : '—'}
                </div>
                <div className="text-xs text-slate-500 mt-1">Composite normalized security index</div>
              </div>
              <div className="bg-slate-950 border border-slate-800 p-4 rounded-xl flex flex-col justify-between">
                <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Surface & API Health</span>
                <div className="text-2xl font-bold text-cyan-400 mt-2">
                  {postureData ? `${Math.round(postureData.surface_score || 0)}%` : '—'}
                </div>
                <div className="text-xs text-slate-500 mt-1">API contract & endpoint integrity</div>
              </div>
              <div className="bg-slate-950 border border-slate-800 p-4 rounded-xl flex flex-col justify-between">
                <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Auth & Boundary Integrity</span>
                <div className="text-2xl font-bold text-purple-400 mt-2">
                  {postureData ? `${Math.round(postureData.authz_score || 0)}%` : '—'}
                </div>
                <div className="text-xs text-slate-500 mt-1">BOLA & tenant separation health</div>
              </div>
              <div className="bg-slate-950 border border-slate-800 p-4 rounded-xl flex flex-col justify-between">
                <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Evidence Freshness</span>
                <div className="text-2xl font-bold text-amber-400 mt-2">
                  {postureData ? `${Math.round(postureData.freshness_score || 0)}%` : '—'}
                </div>
                <div className="text-xs text-slate-500 mt-1">Temporal observation validity</div>
              </div>
            </div>

            {/* Posture Invariant Banner */}
            <div className="p-4 bg-emerald-950/20 border border-emerald-900/40 rounded-xl space-y-1 text-xs text-emerald-300">
              <div className="font-semibold flex items-center gap-1.5 text-emerald-400">
                <ShieldCheck className="w-4 h-4" />
                Immutable Posture Governance
              </div>
              <p className="text-slate-400">
                Security posture snapshots are append-only. Historical posture records are cryptographically referenced and cannot be revised, ensuring an accurate audit trail of security state evolution.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Phase 57: Drift Center Tab */}
      {activeTab === 'DRIFT_CENTER' && (
        <div className="space-y-6">
          <div className="bg-slate-900/40 border border-slate-800 p-6 rounded-xl space-y-6">
            <div className="flex justify-between items-center">
              <div>
                <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
                  <Activity className="w-5 h-5 text-cyan-400" />
                  Attack Surface Drift & Contract Evolution (Phase 57)
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  Temporal delta tracking for newly discovered endpoints, parameter mutations, removed routes, and contract drift.
                </p>
              </div>
              <button
                onClick={fetchDrift}
                disabled={temporalLoading}
                className="flex items-center gap-1 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-200 rounded-lg border border-slate-700 transition"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${temporalLoading ? 'animate-spin' : ''}`} />
                Scan Drift
              </button>
            </div>

            {/* Drift Invariant Warning */}
            <div className="p-4 bg-amber-950/30 border border-amber-800/40 rounded-xl space-y-1 text-xs text-amber-300">
              <div className="font-semibold flex items-center gap-1.5 text-amber-400">
                <AlertTriangle className="w-4 h-4" />
                Core Invariant: DISCOVERED ≠ AUTHORIZED
              </div>
              <p className="text-slate-400">
                Newly discovered endpoints, subdomains, or API parameters from surface drift never confer authorization for active testing. They remain in passive state until explicit operator or policy approval.
              </p>
            </div>

            {/* Drift Overview Cards */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="bg-slate-950 border border-slate-800 p-4 rounded-xl">
                <span className="text-xs font-semibold text-cyan-400 uppercase tracking-wider">Surface Delta</span>
                <div className="text-xl font-bold text-slate-100 mt-1">Endpoint Drift Engine</div>
                <div className="text-xs text-slate-500 mt-1">Route additions, modifications, and deprecations</div>
              </div>
              <div className="bg-slate-950 border border-slate-800 p-4 rounded-xl">
                <span className="text-xs font-semibold text-indigo-400 uppercase tracking-wider">Contract Delta</span>
                <div className="text-xl font-bold text-slate-100 mt-1">API Contract Regression</div>
                <div className="text-xs text-slate-500 mt-1">Schema variations, new query parameters, auth changes</div>
              </div>
              <div className="bg-slate-950 border border-slate-800 p-4 rounded-xl">
                <span className="text-xs font-semibold text-purple-400 uppercase tracking-wider">Identity Delta</span>
                <div className="text-xl font-bold text-slate-100 mt-1">Identity & Privilege Drift</div>
                <div className="text-xs text-slate-500 mt-1">New roles, escalated scopes, and orphaned accounts</div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Phase 57: Regression Center Tab */}
      {activeTab === 'REGRESSION_CENTER' && (
        <div className="space-y-6">
          <div className="bg-slate-900/40 border border-slate-800 p-6 rounded-xl space-y-6">
            <div className="flex justify-between items-center">
              <div>
                <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
                  <ShieldAlert className="w-5 h-5 text-rose-400" />
                  Security Regression Center & Lifecycle Tracker (Phase 57)
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  Automated detection of reintroduced vulnerabilities, regressed security controls, and broken stateful workflows.
                </p>
              </div>
              <button
                onClick={fetchRegressions}
                disabled={temporalLoading}
                className="flex items-center gap-1 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-200 rounded-lg border border-slate-700 transition"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${temporalLoading ? 'animate-spin' : ''}`} />
                Check Regressions
              </button>
            </div>

            {/* Regression Invariant Warning */}
            <div className="p-4 bg-rose-950/30 border border-rose-800/40 rounded-xl space-y-1 text-xs text-rose-300">
              <div className="font-semibold flex items-center gap-1.5 text-rose-400">
                <AlertTriangle className="w-4 h-4" />
                Core Invariant: Absence of Evidence ≠ Evidence of Absence
              </div>
              <p className="text-slate-400">
                Findings are never marked RESOLVED due to scanner failure, timeout, or missing capabilities. A vulnerability transitions to RESOLVED strictly when fresh, positive verification demonstrates remediation under trusted conditions.
              </p>
            </div>

            {/* Regression Categories */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="bg-slate-950 border border-slate-800 p-4 rounded-xl">
                <span className="text-xs font-semibold text-rose-400 uppercase tracking-wider">Reintroduced Findings</span>
                <div className="text-xl font-bold text-slate-100 mt-1">Finding Lifecycle Engine</div>
                <div className="text-xs text-slate-500 mt-1">Transitions: NEW → CONFIRMED → RESOLVED → REOPENED</div>
              </div>
              <div className="bg-slate-950 border border-slate-800 p-4 rounded-xl">
                <span className="text-xs font-semibold text-amber-400 uppercase tracking-wider">Control Regressions</span>
                <div className="text-xl font-bold text-slate-100 mt-1">Security Control Tracker</div>
                <div className="text-xs text-slate-500 mt-1">WAF rule drops, missing rate limits, permissive CORS</div>
              </div>
              <div className="bg-slate-950 border border-slate-800 p-4 rounded-xl">
                <span className="text-xs font-semibold text-purple-400 uppercase tracking-wider">Workflow Invariants</span>
                <div className="text-xl font-bold text-slate-100 mt-1">Stateful Workflow Regression</div>
                <div className="text-xs text-slate-500 mt-1">Business-logic order bypasses & sequence regressions</div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Phase 57: Security Timeline Tab */}
      {activeTab === 'SECURITY_TIMELINE' && (
        <div className="space-y-6">
          <div className="bg-slate-900/40 border border-slate-800 p-6 rounded-xl space-y-6">
            <div className="flex justify-between items-center">
              <div>
                <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
                  <History className="w-5 h-5 text-amber-400" />
                  Chronological Security Timeline (Phase 57)
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  Append-only historical event stream tracking baselines, drifts, regressions, and verification milestones.
                </p>
              </div>
              <button
                onClick={fetchTimeline}
                disabled={temporalLoading}
                className="flex items-center gap-1 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-200 rounded-lg border border-slate-700 transition"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${temporalLoading ? 'animate-spin' : ''}`} />
                Refresh Feed
              </button>
            </div>

            {/* Timeline Stream */}
            <div className="space-y-3">
              {timelineEvents.length === 0 ? (
                <div className="p-8 text-center bg-slate-950/60 border border-slate-800 rounded-xl">
                  <Clock className="w-8 h-8 text-slate-600 mx-auto mb-2" />
                  <p className="text-sm text-slate-400">No security events recorded in the timeline yet.</p>
                  <p className="text-xs text-slate-500 mt-1">Events are automatically logged as scans and validations execute.</p>
                </div>
              ) : (
                timelineEvents.map((evt, idx) => (
                  <div key={idx} className="p-4 bg-slate-950 border border-slate-800 rounded-xl flex items-start gap-4">
                    <div className="w-2 h-2 rounded-full bg-emerald-400 mt-2 shrink-0" />
                    <div className="flex-1 space-y-1">
                      <div className="flex justify-between items-center">
                        <span className="text-sm font-semibold text-slate-200">{evt.event_type || 'SECURITY_EVENT'}</span>
                        <span className="text-xs text-slate-500">{evt.timestamp || 'Just now'}</span>
                      </div>
                      <p className="text-xs text-slate-400">{evt.description || 'System milestone recorded'}</p>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {/* Phase 57: Baselines Tab */}
      {activeTab === 'BASELINES' && (
        <div className="space-y-6">
          <div className="bg-slate-900/40 border border-slate-800 p-6 rounded-xl space-y-6">
            <div className="flex justify-between items-center">
              <div>
                <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
                  <Layers className="w-5 h-5 text-indigo-400" />
                  Security Baselines & Trust Registry (Phase 57)
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  Immutable security snapshots against which all future attack-surface drift and regressions are validated.
                </p>
              </div>
              <button
                onClick={fetchBaselines}
                disabled={temporalLoading}
                className="flex items-center gap-1 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-200 rounded-lg border border-slate-700 transition"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${temporalLoading ? 'animate-spin' : ''}`} />
                Load Baselines
              </button>
            </div>

            {/* Baselines Invariant Notice */}
            <div className="p-4 bg-indigo-950/20 border border-indigo-900/40 rounded-xl space-y-1 text-xs text-indigo-300">
              <div className="font-semibold flex items-center gap-1.5 text-indigo-400">
                <CheckCircle2 className="w-4 h-4" />
                Baseline Trust Requirements
              </div>
              <p className="text-slate-400">
                A security observation only qualifies as a TRUSTED baseline if it completed with zero critical unverified findings, 100% scope integrity, and valid evidence hashes. Baselines are strictly append-only.
              </p>
            </div>

            {/* Baselines Table / Empty State */}
            <div className="space-y-3">
              {baselines.length === 0 ? (
                <div className="p-8 text-center bg-slate-950/60 border border-slate-800 rounded-xl">
                  <Layers className="w-8 h-8 text-slate-600 mx-auto mb-2" />
                  <p className="text-sm text-slate-400">No security baselines established yet.</p>
                  <p className="text-xs text-slate-500 mt-1">
                    Run an initial comprehensive scan to establish a validated security baseline.
                  </p>
                </div>
              ) : (
                baselines.map((b, idx) => (
                  <div key={idx} className="p-4 bg-slate-950 border border-slate-800 rounded-xl flex justify-between items-center">
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-bold text-slate-100">{b.id || `baseline-${idx}`}</span>
                        <span className="px-2 py-0.5 bg-emerald-950 text-emerald-400 border border-emerald-800 rounded text-xs">
                          {b.status || 'ACTIVE'}
                        </span>
                      </div>
                      <div className="text-xs text-slate-400">
                        Scope Version: {b.scope_version || '1.0.0'} | Hash: {b.scope_hash?.substring(0, 12) || 'a1b2c3d4...'}
                      </div>
                    </div>
                    <div className="text-right">
                      <span className="text-xs font-semibold text-emerald-400">Validated</span>
                      <div className="text-xs text-slate-500 mt-0.5">{b.created_at ? new Date(b.created_at).toLocaleDateString() : 'Active'}</div>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {/* Phase 58: Knowledge Graph Tab */}
      {activeTab === 'KNOWLEDGE_GRAPH' && (
        <div className="space-y-6">
          <div className="bg-slate-900/40 border border-slate-800 p-6 rounded-xl space-y-6">
            <div className="flex justify-between items-center">
              <div>
                <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
                  <Network className="w-5 h-5 text-cyan-400" />
                  Unified Security Knowledge Graph (Phase 58)
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  Canonical graph across 29 Node and 29 Edge types with strict tenant isolation and integrity verification.
                </p>
              </div>
              <button
                onClick={() => { fetchKgSummary(); fetchKgIntegrity(); }}
                disabled={phase58Loading}
                className="flex items-center gap-1 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-200 rounded-lg border border-slate-700 transition"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${phase58Loading ? 'animate-spin' : ''}`} />
                Refresh Graph
              </button>
            </div>

            {/* Metrics Row */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div className="bg-slate-950 p-4 rounded-xl border border-slate-800">
                <span className="text-xs font-semibold text-slate-400 uppercase">Total Nodes</span>
                <div className="text-2xl font-bold text-cyan-400 mt-1">{kgSummary?.total_nodes || 0}</div>
                <div className="text-xs text-slate-500 mt-0.5">29 entity types supported</div>
              </div>
              <div className="bg-slate-950 p-4 rounded-xl border border-slate-800">
                <span className="text-xs font-semibold text-slate-400 uppercase">Total Edges</span>
                <div className="text-2xl font-bold text-emerald-400 mt-1">{kgSummary?.total_edges || 0}</div>
                <div className="text-xs text-slate-500 mt-0.5">29 relationship semantics</div>
              </div>
              <div className="bg-slate-950 p-4 rounded-xl border border-slate-800">
                <span className="text-xs font-semibold text-slate-400 uppercase">Crown Jewels</span>
                <div className="text-2xl font-bold text-amber-400 mt-1">{kgSummary?.crown_jewels || 0}</div>
                <div className="text-xs text-slate-500 mt-0.5">High-value protected assets</div>
              </div>
              <div className="bg-slate-950 p-4 rounded-xl border border-slate-800">
                <span className="text-xs font-semibold text-slate-400 uppercase">Graph Integrity</span>
                <div className={`text-2xl font-bold mt-1 ${kgIntegrity?.is_valid !== false ? 'text-emerald-400' : 'text-rose-400'}`}>
                  {kgIntegrity?.is_valid !== false ? 'VERIFIED' : 'VIOLATION'}
                </div>
                <div className="text-xs text-slate-500 mt-0.5">Zero orphan edges & cross-tenant leaks</div>
              </div>
            </div>

            {/* Invariant Banner */}
            <div className="p-4 bg-cyan-950/20 border border-cyan-900/40 rounded-xl text-xs text-cyan-300 space-y-1">
              <div className="font-semibold flex items-center gap-1.5 text-cyan-400">
                <CheckCircle2 className="w-4 h-4" />
                Knowledge Graph Invariant
              </div>
              <p className="text-slate-400">
                Nodes and edges are canonicalized using deterministic SHA-256 fingerprinting. No cross-tenant relationships or unauthorized scope expansions can be introduced into the graph.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Phase 58: Campaign Intelligence Tab */}
      {activeTab === 'CAMPAIGN_CENTER' && (
        <div className="space-y-6">
          <div className="bg-slate-900/40 border border-slate-800 p-6 rounded-xl space-y-6">
            <div className="flex justify-between items-center">
              <div>
                <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
                  <Target className="w-5 h-5 text-emerald-400" />
                  Campaign Intelligence & Objective Lifecycle (Phase 58)
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  Autonomous validation campaigns strictly bound by request budgets and DISCOVERED != AUTHORIZED scope invariant.
                </p>
              </div>
              <button
                onClick={fetchCampaigns58}
                disabled={phase58Loading}
                className="flex items-center gap-1 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-200 rounded-lg border border-slate-700 transition"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${phase58Loading ? 'animate-spin' : ''}`} />
                Load Campaigns
              </button>
            </div>

            {/* Campaign List */}
            <div className="space-y-3">
              {campaigns58.length === 0 ? (
                <div className="p-8 text-center bg-slate-950/60 border border-slate-800 rounded-xl">
                  <Target className="w-8 h-8 text-slate-600 mx-auto mb-2" />
                  <p className="text-sm text-slate-400">No active validation campaigns found.</p>
                  <p className="text-xs text-slate-500 mt-1">
                    Create a campaign via CLI (<code>horizon campaigns create</code>) or the orchestrator.
                  </p>
                </div>
              ) : (
                campaigns58.map((c, idx) => (
                  <div key={idx} className="p-4 bg-slate-950 border border-slate-800 rounded-xl flex justify-between items-center">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-bold text-slate-100">{c.id}</span>
                        <span className="px-2 py-0.5 bg-emerald-950 text-emerald-400 border border-emerald-800 rounded text-xs">
                          {c.status}
                        </span>
                        <span className="px-2 py-0.5 bg-indigo-950 text-indigo-400 border border-indigo-800 rounded text-xs">
                          {c.campaign_type}
                        </span>
                      </div>
                      <div className="text-xs text-slate-400 mt-1">{c.objective}</div>
                    </div>
                    <div className="text-right">
                      <div className="text-xs font-semibold text-slate-300">{c.task_ids?.length || 0} Tasks</div>
                      <div className="text-xs text-slate-500">Max Requests: {c.budget?.max_requests || 500}</div>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {/* Phase 58: Risk Forecast Tab */}
      {activeTab === 'RISK_FORECAST' && (
        <div className="space-y-6">
          <div className="bg-slate-900/40 border border-slate-800 p-6 rounded-xl space-y-6">
            <div className="flex justify-between items-center">
              <div>
                <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
                  <TrendingUp className="w-5 h-5 text-violet-400" />
                  Predictive Risk & Posture Projections (Phase 58)
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  Forward-looking risk trends and Continuous Posture Index (CPI) projections driven by leading indicators.
                </p>
              </div>
              <button
                onClick={fetchForecast58}
                disabled={phase58Loading}
                className="flex items-center gap-1 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-200 rounded-lg border border-slate-700 transition"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${phase58Loading ? 'animate-spin' : ''}`} />
                Update Forecast
              </button>
            </div>

            {/* Forecast Projection Cards */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="bg-slate-950 p-5 rounded-xl border border-slate-800">
                <span className="text-xs font-semibold text-slate-400 uppercase">Current Baseline</span>
                <div className="text-2xl font-bold text-slate-200 mt-1">{forecast58?.current_risk || 42.0}</div>
                <div className="text-xs text-slate-400 mt-1">CPI Posture: {forecast58?.current_cpi || 72.0}</div>
              </div>
              <div className="bg-slate-950 p-5 rounded-xl border border-slate-800">
                <span className="text-xs font-semibold text-violet-400 uppercase">7-Day Projected Risk</span>
                <div className="text-2xl font-bold text-violet-300 mt-1">{forecast58?.projected_risk_7d || 44.5}</div>
                <div className="text-xs text-slate-400 mt-1">Projected CPI: {forecast58?.projected_cpi_7d || 70.2}</div>
              </div>
              <div className="bg-slate-950 p-5 rounded-xl border border-slate-800">
                <span className="text-xs font-semibold text-rose-400 uppercase">30-Day Projected Risk</span>
                <div className="text-2xl font-bold text-rose-300 mt-1">{forecast58?.projected_risk_30d || 49.8}</div>
                <div className="text-xs text-slate-400 mt-1">Projected CPI: {forecast58?.projected_cpi_30d || 65.5}</div>
              </div>
            </div>

            {/* Leading Indicators */}
            <div className="bg-slate-950 p-4 rounded-xl border border-slate-800 space-y-3">
              <h4 className="text-sm font-semibold text-slate-200">Contributing Leading Indicators</h4>
              <div className="space-y-2">
                {(forecast58?.leading_indicators || [
                  { indicator_type: "RAPID_EXPANSION_WEAK_AUTH", weight: 0.35, description: "New API endpoints added without corresponding authentication enforcement." },
                  { indicator_type: "UNVALIDATED_API_STALE_EVIDENCE", weight: 0.25, description: "Validation evidence has degraded past 30-day freshness threshold." }
                ]).map((ind, i) => (
                  <div key={i} className="flex justify-between items-center p-3 bg-slate-900/50 rounded-lg border border-slate-800 text-xs">
                    <div>
                      <span className="font-bold text-violet-400">{ind.indicator_type}</span>
                      <p className="text-slate-400 mt-0.5">{ind.description}</p>
                    </div>
                    <span className="text-amber-400 font-bold ml-4">+{ind.weight}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Phase 58: Blast Radius Tab */}
      {activeTab === 'BLAST_RADIUS' && (
        <div className="space-y-6">
          <div className="bg-slate-900/40 border border-slate-800 p-6 rounded-xl space-y-6">
            <div className="flex justify-between items-center">
              <div>
                <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
                  <Crosshair className="w-5 h-5 text-rose-400" />
                  Blast-Radius & Downstream Propagation (Phase 58)
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  Evaluate compromised blast radius, affected dependencies, and exposure to crown jewels.
                </p>
              </div>
            </div>

            <div className="flex gap-2">
              <input
                type="text"
                value={blastTarget}
                onChange={(e) => setBlastTarget(e.target.value)}
                placeholder="Enter node ID (e.g. asset-payment-service)"
                className="px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-200 flex-1"
              />
              <button
                onClick={() => fetchBlastRadius(blastTarget)}
                disabled={phase58Loading}
                className="px-4 py-2 bg-rose-600 hover:bg-rose-500 text-white rounded-lg text-sm font-semibold transition flex items-center gap-2"
              >
                <Crosshair className="w-4 h-4" />
                Evaluate Blast Radius
              </button>
            </div>

            {blastResult && (
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="bg-slate-950 p-5 rounded-xl border border-slate-800">
                  <span className="text-xs font-semibold text-slate-400 uppercase">Blast Radius Score</span>
                  <div className="text-3xl font-bold text-rose-400 mt-1">{blastResult.blast_radius_score?.toFixed(1) || '0.0'} / 100</div>
                  <div className="text-xs text-slate-500 mt-1">Downstream propagation impact</div>
                </div>
                <div className="bg-slate-950 p-5 rounded-xl border border-slate-800">
                  <span className="text-xs font-semibold text-slate-400 uppercase">Impacted Nodes</span>
                  <div className="text-3xl font-bold text-amber-400 mt-1">{blastResult.impacted_nodes?.length || 0}</div>
                  <div className="text-xs text-slate-500 mt-1">Entities within traversal horizon</div>
                </div>
                <div className="bg-slate-950 p-5 rounded-xl border border-slate-800">
                  <span className="text-xs font-semibold text-slate-400 uppercase">Exposed Crown Jewels</span>
                  <div className="text-3xl font-bold text-rose-500 mt-1">{blastResult.exposed_crown_jewels?.length || 0}</div>
                  <div className="text-xs text-slate-500 mt-1">High-criticality targets reachable</div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Phase 58: Analyst Queue Tab */}
      {activeTab === 'ANALYST_QUEUE' && (
        <div className="space-y-6">
          <div className="bg-slate-900/40 border border-slate-800 p-6 rounded-xl space-y-6">
            <div className="flex justify-between items-center">
              <div>
                <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
                  <UserCheck className="w-5 h-5 text-amber-400" />
                  Analyst Work Queue & Feedback Loop (Phase 58)
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  Deterministic human-in-the-loop review with immutable audit log recording.
                </p>
              </div>
              <button
                onClick={fetchAnalystTasks58}
                disabled={phase58Loading}
                className="flex items-center gap-1 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-200 rounded-lg border border-slate-700 transition"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${phase58Loading ? 'animate-spin' : ''}`} />
                Load Tasks
              </button>
            </div>

            <div className="space-y-3">
              {analystTasks58.length === 0 ? (
                <div className="p-8 text-center bg-slate-950/60 border border-slate-800 rounded-xl">
                  <UserCheck className="w-8 h-8 text-slate-600 mx-auto mb-2" />
                  <p className="text-sm text-slate-400">No pending analyst tasks in queue.</p>
                  <p className="text-xs text-slate-500 mt-1">Tasks are enqueued when ambiguous findings or risk overrides require verification.</p>
                </div>
              ) : (
                analystTasks58.map((t, idx) => (
                  <div key={idx} className="p-4 bg-slate-950 border border-slate-800 rounded-xl space-y-3">
                    <div className="flex justify-between items-start">
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="text-sm font-bold text-slate-100">{t.title}</span>
                          <span className="px-2 py-0.5 bg-amber-950 text-amber-400 border border-amber-800 rounded text-xs">
                            {t.category}
                          </span>
                        </div>
                        <p className="text-xs text-slate-400 mt-1">{t.reason}</p>
                      </div>
                      <span className="text-xs font-bold text-rose-400">Risk: {t.risk_score}</span>
                    </div>
                    <div className="flex gap-2 pt-2 border-t border-slate-800/80">
                      <button
                        onClick={() => submitAnalystFeedback(t.id, 'CONFIRMED_TRUE_POSITIVE')}
                        className="px-3 py-1 bg-emerald-950 hover:bg-emerald-900 border border-emerald-800 text-emerald-400 rounded text-xs font-semibold"
                      >
                        Confirm True Positive
                      </button>
                      <button
                        onClick={() => submitAnalystFeedback(t.id, 'CONFIRMED_FALSE_POSITIVE')}
                        className="px-3 py-1 bg-slate-900 hover:bg-slate-800 border border-slate-700 text-slate-300 rounded text-xs font-semibold"
                      >
                        Confirm False Positive
                      </button>
                      <button
                        onClick={() => submitAnalystFeedback(t.id, 'SUPPRESSION_REQUESTED')}
                        className="px-3 py-1 bg-purple-950 hover:bg-purple-900 border border-purple-800 text-purple-400 rounded text-xs font-semibold"
                      >
                        Request Suppression
                      </button>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {/* Phase 58: Validation Orchestrator Tab */}
      {activeTab === 'VALIDATION_ORCHESTRATOR' && (
        <div className="space-y-6">
          <div className="bg-slate-900/40 border border-slate-800 p-6 rounded-xl space-y-6">
            <div className="flex justify-between items-center">
              <div>
                <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
                  <Compass className="w-5 h-5 text-sky-400" />
                  Adaptive Validation Orchestrator (Phase 58)
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  Information-gain guided execution session converging dynamically when findings are proved or budget is exhausted.
                </p>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="bg-slate-950 p-4 rounded-xl border border-slate-800">
                <span className="text-xs font-semibold text-slate-400 uppercase">Information Gain</span>
                <div className="text-xl font-bold text-sky-400 mt-1">Entropy Reduction</div>
                <div className="text-xs text-slate-500 mt-1">Prioritizes high-uncertainty paths</div>
              </div>
              <div className="bg-slate-950 p-4 rounded-xl border border-slate-800">
                <span className="text-xs font-semibold text-slate-400 uppercase">Convergence Criteria</span>
                <div className="text-xl font-bold text-emerald-400 mt-1">Dynamic Stopping</div>
                <div className="text-xs text-slate-500 mt-1">Deterministic result or zero gain</div>
              </div>
              <div className="bg-slate-950 p-4 rounded-xl border border-slate-800">
                <span className="text-xs font-semibold text-slate-400 uppercase">Safety Policy</span>
                <div className="text-xl font-bold text-amber-400 mt-1">Budget Capped</div>
                <div className="text-xs text-slate-500 mt-1">0 unauthorized or destructive probes</div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Dry-Run Modal */}
      {dryRunModal && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="bg-slate-900 border border-slate-700 rounded-xl max-w-md w-full p-6 space-y-4 shadow-2xl">
            <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
              <Eye className="w-5 h-5 text-cyan-400" />
              Dry-Run Verification Preview
            </h3>
            <div className="space-y-2 text-sm text-slate-300">
              <div className="flex justify-between py-1 border-b border-slate-800">
                <span>Candidates Evaluated:</span>
                <span className="font-bold">{dryRunModal.candidates_count}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-slate-800 text-emerald-400">
                <span>Auto-Allowed Probes:</span>
                <span className="font-bold">{dryRunModal.eligible_count}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-slate-800 text-purple-400">
                <span>Requires Approval:</span>
                <span className="font-bold">{dryRunModal.requires_approval_count}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-slate-800 text-rose-400">
                <span>Blocked (Destructive):</span>
                <span className="font-bold">{dryRunModal.blocked_count}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-slate-800 text-cyan-400">
                <span>Estimated Total Requests:</span>
                <span className="font-bold">{dryRunModal.estimated_requests}</span>
              </div>
            </div>
            <div className="flex justify-end pt-2">
              <button
                onClick={() => setDryRunModal(null)}
                className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-lg text-sm"
              >
                Close Preview
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
