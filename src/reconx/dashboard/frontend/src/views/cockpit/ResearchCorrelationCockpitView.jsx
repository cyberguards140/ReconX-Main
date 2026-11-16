import React, { useState, useEffect } from 'react';
import {
  Activity,
  AlertCircle,
  AlertTriangle,
  Award,
  BookOpen,
  Bot,
  BrainCircuit,
  CheckCircle,
  ChevronRight,
  Clock,
  Compass,
  Database,
  ExternalLink,
  Eye,
  FileCheck,
  FileSearch,
  FileText,
  Filter,
  Fingerprint,
  GitBranch,
  GitCommit,
  GitPullRequest,
  Hash,
  HelpCircle,
  History,
  Info,
  Layers,
  Link2,
  Lock,
  MessageSquare,
  Network,
  Play,
  RefreshCw,
  Search,
  Server,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Split,
  Tag,
  Terminal,
  ThumbsDown,
  ThumbsUp,
  XCircle,
  Zap,
} from 'lucide-react';

export default function ResearchCorrelationCockpitView({ targetId = 'default' }) {
  const [activeTab, setActiveTab] = useState('hypotheses');
  const [selectedTarget, setSelectedTarget] = useState(targetId || 'default');
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [actionSuccess, setActionSuccess] = useState('');

  // Domain states
  const [correlations, setCorrelations] = useState([]);
  const [candidates, setCandidates] = useState([]);
  const [patterns, setPatterns] = useState([]);
  const [hypotheses, setHypotheses] = useState([]);
  const [selectedHypothesis, setSelectedHypothesis] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [paths, setPaths] = useState([]);
  const [activeSession, setActiveSession] = useState(null);
  const [sessionJournal, setSessionJournal] = useState(null);

  // Filter states
  const [categoryFilter, setCategoryFilter] = useState('ALL');
  const [statusFilter, setStatusFilter] = useState('ALL');

  // Modal / Transition state
  const [transitioningHypothesis, setTransitioningHypothesis] = useState(null);
  const [targetState, setTargetState] = useState('UNDER_INVESTIGATION');
  const [transitionJustification, setTransitionJustification] = useState('');

  const fetchData = async () => {
    setLoading(true);
    setErrorMsg('');
    try {
      // 1. Hypotheses
      const hypRes = await fetch(`/api/research/hypotheses?target_id=${encodeURIComponent(selectedTarget)}`);
      if (hypRes.ok) {
        const data = await hypRes.json();
        setHypotheses(Array.isArray(data) ? data : []);
      }

      // 2. Correlations
      const corrRes = await fetch(`/api/research/correlations?target_id=${encodeURIComponent(selectedTarget)}`);
      if (corrRes.ok) {
        const data = await corrRes.json();
        setCorrelations(Array.isArray(data) ? data : []);
      }

      // 3. Candidates
      const candRes = await fetch(`/api/research/correlations/candidates?target_id=${encodeURIComponent(selectedTarget)}`);
      if (candRes.ok) {
        const data = await candRes.json();
        setCandidates(Array.isArray(data) ? data : []);
      }

      // 4. Patterns
      const patRes = await fetch(`/api/research/patterns?target_id=${encodeURIComponent(selectedTarget)}`);
      if (patRes.ok) {
        const data = await patRes.json();
        setPatterns(Array.isArray(data) ? data : []);
      }

      // 5. Questions & Paths
      const qRes = await fetch(`/api/research/questions?target_id=${encodeURIComponent(selectedTarget)}`);
      if (qRes.ok) {
        const data = await qRes.json();
        setQuestions(Array.isArray(data) ? data : []);
      }

      const pathRes = await fetch(`/api/research/paths?target_id=${encodeURIComponent(selectedTarget)}`);
      if (pathRes.ok) {
        const data = await pathRes.json();
        setPaths(Array.isArray(data) ? data : []);
      }

      // 6. Session
      const sessRes = await fetch('/api/research/sessions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ target_id: selectedTarget }),
      });
      if (sessRes.ok) {
        const data = await sessRes.json();
        setActiveSession(data);
      }
    } catch (err) {
      setErrorMsg(`Failed to connect to research correlation API: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [selectedTarget]);

  // Actions
  const runCorrelationAnalysis = async () => {
    setLoading(true);
    setErrorMsg('');
    setActionSuccess('');
    try {
      const res = await fetch('/api/research/correlations/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ target_id: selectedTarget }),
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Correlation analysis failed');
      }
      const data = await res.json();
      setActionSuccess(`Analyzed evidence: discovered ${data.correlations_count} correlations and ${data.patterns_count} patterns.`);
      await fetchData();
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setLoading(false);
    }
  };

  const synthesizeHypotheses = async () => {
    setLoading(true);
    setErrorMsg('');
    setActionSuccess('');
    try {
      const res = await fetch('/api/research/hypotheses/synthesize', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ target_id: selectedTarget }),
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Hypothesis synthesis failed');
      }
      const data = await res.json();
      setActionSuccess(`Synthesized ${data.length} testable research hypotheses grounded in evidence.`);
      await fetchData();
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setLoading(false);
    }
  };

  const reviewCandidate = async (candidateId, reviewState) => {
    setErrorMsg('');
    try {
      const res = await fetch(`/api/research/correlations/candidates/${candidateId}/review?target_id=${encodeURIComponent(selectedTarget)}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ review_state: reviewState, notes: `Reviewed via Cockpit` }),
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Review action failed');
      }
      setActionSuccess(`Candidate ${candidateId} set to ${reviewState}`);
      await fetchData();
    } catch (err) {
      setErrorMsg(err.message);
    }
  };

  const handleTransitionSubmit = async (e) => {
    e.preventDefault();
    if (!transitioningHypothesis) return;
    setErrorMsg('');
    try {
      const res = await fetch(
        `/api/research/hypotheses/${transitioningHypothesis.hypothesis_id}/transition?target_id=${encodeURIComponent(selectedTarget)}`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            target_state: targetState,
            actor: 'RESEARCHER',
            justification: transitionJustification,
          }),
        }
      );
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'State transition failed');
      }
      setActionSuccess(`Hypothesis transitioned to ${targetState}`);
      setTransitioningHypothesis(null);
      setTransitionJustification('');
      await fetchData();
    } catch (err) {
      setErrorMsg(err.message);
    }
  };

  const formulateInquiries = async (hypothesisId) => {
    setLoading(true);
    setErrorMsg('');
    try {
      const res = await fetch(
        `/api/research/hypotheses/${hypothesisId}/inquiries?target_id=${encodeURIComponent(selectedTarget)}`,
        { method: 'POST' }
      );
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Inquiry generation failed');
      }
      const data = await res.json();
      setActionSuccess(`Derived ${data.questions_count} questions, ${data.requirements_count} requirements, and ${data.tests_count} verification tests.`);
      await fetchData();
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setLoading(false);
    }
  };

  const generateJournal = async () => {
    if (!activeSession) return;
    setLoading(true);
    setErrorMsg('');
    try {
      const res = await fetch(
        `/api/research/sessions/${activeSession.session_id}/journal?target_id=${encodeURIComponent(selectedTarget)}`
      );
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Journal synthesis failed');
      }
      const data = await res.json();
      setSessionJournal(data);
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setLoading(false);
    }
  };

  // Filtered Hypotheses
  const filteredHypotheses = hypotheses.filter((h) => {
    if (categoryFilter !== 'ALL' && h.category !== categoryFilter) return false;
    if (statusFilter !== 'ALL' && h.status !== statusFilter) return false;
    return true;
  });

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 p-6 space-y-6 overflow-y-auto">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4 border-b border-slate-800 pb-4">
        <div>
          <div className="flex items-center gap-2">
            <BrainCircuit className="w-7 h-7 text-indigo-400" />
            <h1 className="text-2xl font-bold tracking-tight bg-gradient-to-r from-indigo-400 via-purple-300 to-pink-400 bg-clip-text text-transparent">
              AI Research Correlation & Hypothesis Cockpit
            </h1>
            <span className="text-xs px-2 py-0.5 rounded-full font-mono bg-indigo-950 text-indigo-300 border border-indigo-700">
              Phase 173
            </span>
          </div>
          <p className="text-sm text-slate-400 mt-1">
            Synthesize multi-evidence correlations, detect behavioral patterns, and construct testable competing hypotheses with falsification boundaries.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <div className="flex items-center bg-slate-900 border border-slate-800 rounded-lg px-3 py-1.5">
            <TargetSelectorIcon className="w-4 h-4 text-slate-400 mr-2" />
            <input
              type="text"
              value={selectedTarget}
              onChange={(e) => setSelectedTarget(e.target.value)}
              placeholder="Target ID"
              className="bg-transparent border-none text-sm text-slate-200 focus:outline-none w-32"
            />
          </div>

          <button
            onClick={fetchData}
            disabled={loading}
            className="flex items-center gap-1.5 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 text-sm font-medium rounded-lg transition"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
        </div>
      </div>

      {/* Alerts & Epistemic Banner */}
      {errorMsg && (
        <div className="p-3 bg-red-950/80 border border-red-800 rounded-lg flex items-center gap-2 text-sm text-red-200">
          <AlertCircle className="w-4 h-4 text-red-400 flex-shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}
      {actionSuccess && (
        <div className="p-3 bg-emerald-950/80 border border-emerald-800 rounded-lg flex items-center gap-2 text-sm text-emerald-200">
          <CheckCircle className="w-4 h-4 text-emerald-400 flex-shrink-0" />
          <span>{actionSuccess}</span>
        </div>
      )}

      {/* Epistemic Invariant Ribbon */}
      <div className="bg-slate-900/60 border border-indigo-900/40 rounded-lg p-3 text-xs flex flex-wrap items-center justify-between gap-3 text-slate-400">
        <div className="flex items-center gap-2">
          <ShieldAlert className="w-4 h-4 text-amber-400" />
          <span className="font-semibold text-slate-300">Epistemic Invariant:</span>
          <span>Observation ≠ Interpretation ≠ Hypothesis ≠ Verification.</span>
        </div>
        <div className="flex items-center gap-4 text-slate-400">
          <span>• Hypotheses are testable possibilities, never automatic findings</span>
          <span>• Confirmation strictly requires reproducible verification</span>
          <span>• Non-autonomous planning only</span>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex items-center gap-2 border-b border-slate-800 pb-2">
        <button
          onClick={() => setActiveTab('hypotheses')}
          className={`flex items-center gap-2 px-3 py-2 text-sm font-medium rounded-lg transition ${
            activeTab === 'hypotheses'
              ? 'bg-indigo-600 text-white'
              : 'text-slate-400 hover:bg-slate-800 hover:text-slate-200'
          }`}
        >
          <Sparkles className="w-4 h-4" />
          Hypotheses Matrix ({hypotheses.length})
        </button>

        <button
          onClick={() => setActiveTab('correlations')}
          className={`flex items-center gap-2 px-3 py-2 text-sm font-medium rounded-lg transition ${
            activeTab === 'correlations'
              ? 'bg-indigo-600 text-white'
              : 'text-slate-400 hover:bg-slate-800 hover:text-slate-200'
          }`}
        >
          <Link2 className="w-4 h-4" />
          Correlations ({correlations.length}) & Review ({candidates.filter(c => c.review_state === 'PENDING').length})
        </button>

        <button
          onClick={() => setActiveTab('patterns')}
          className={`flex items-center gap-2 px-3 py-2 text-sm font-medium rounded-lg transition ${
            activeTab === 'patterns'
              ? 'bg-indigo-600 text-white'
              : 'text-slate-400 hover:bg-slate-800 hover:text-slate-200'
          }`}
        >
          <Fingerprint className="w-4 h-4" />
          Behavioral Patterns ({patterns.length})
        </button>

        <button
          onClick={() => setActiveTab('inquiries')}
          className={`flex items-center gap-2 px-3 py-2 text-sm font-medium rounded-lg transition ${
            activeTab === 'inquiries'
              ? 'bg-indigo-600 text-white'
              : 'text-slate-400 hover:bg-slate-800 hover:text-slate-200'
          }`}
        >
          <HelpCircle className="w-4 h-4" />
          Inquiries ({questions.length}) & Paths ({paths.length})
        </button>

        <button
          onClick={() => setActiveTab('journal')}
          className={`flex items-center gap-2 px-3 py-2 text-sm font-medium rounded-lg transition ${
            activeTab === 'journal'
              ? 'bg-indigo-600 text-white'
              : 'text-slate-400 hover:bg-slate-800 hover:text-slate-200'
          }`}
        >
          <BookOpen className="w-4 h-4" />
          Research Journal
        </button>
      </div>

      {/* TAB 1: HYPOTHESES MATRIX */}
      {activeTab === 'hypotheses' && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3 bg-slate-900/60 p-3 rounded-lg border border-slate-800">
            <div className="flex items-center gap-3">
              <span className="text-xs text-slate-400 font-semibold uppercase">Filters:</span>
              <select
                value={categoryFilter}
                onChange={(e) => setCategoryFilter(e.target.value)}
                className="bg-slate-800 border border-slate-700 text-xs rounded px-2 py-1 text-slate-300 focus:outline-none"
              >
                <option value="ALL">All Categories</option>
                <option value="BEHAVIORAL">Behavioral</option>
                <option value="AUTHENTICATION">Authentication</option>
                <option value="AUTHORIZATION">Authorization</option>
                <option value="INPUT_HANDLING">Input Handling</option>
                <option value="ARCHITECTURAL">Architectural</option>
                <option value="API">API</option>
              </select>

              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="bg-slate-800 border border-slate-700 text-xs rounded px-2 py-1 text-slate-300 focus:outline-none"
              >
                <option value="ALL">All States</option>
                <option value="PROPOSED">Proposed</option>
                <option value="UNDER_INVESTIGATION">Under Investigation</option>
                <option value="SUPPORTED">Supported</option>
                <option value="CONFIRMED">Confirmed</option>
                <option value="REJECTED">Rejected</option>
                <option value="CONTRADICTED">Contradicted</option>
              </select>
            </div>

            <button
              onClick={synthesizeHypotheses}
              disabled={loading}
              className="flex items-center gap-1.5 px-3 py-1.5 bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-500 hover:to-purple-500 text-white text-xs font-semibold rounded-lg shadow transition"
            >
              <Sparkles className="w-3.5 h-3.5" />
              Synthesize Competing Hypotheses
            </button>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            {/* Hypotheses List */}
            <div className="lg:col-span-2 space-y-3">
              {filteredHypotheses.length === 0 ? (
                <div className="p-8 text-center bg-slate-900/40 border border-slate-800 rounded-lg text-slate-500 text-sm">
                  No research hypotheses formulated matching filters. Click "Synthesize Competing Hypotheses" to analyze evidence.
                </div>
              ) : (
                filteredHypotheses.map((h) => (
                  <div
                    key={h.hypothesis_id}
                    onClick={() => setSelectedHypothesis(h)}
                    className={`p-4 rounded-lg border transition cursor-pointer ${
                      selectedHypothesis?.hypothesis_id === h.hypothesis_id
                        ? 'bg-slate-800/90 border-indigo-500 ring-1 ring-indigo-500'
                        : 'bg-slate-900/50 border-slate-800 hover:border-slate-700'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="text-xs px-2 py-0.5 rounded font-mono bg-slate-800 text-indigo-300 border border-indigo-800/40">
                            {h.category}
                          </span>
                          <h3 className="font-semibold text-slate-200 text-sm">{h.title}</h3>
                        </div>
                        <p className="text-xs text-slate-400 mt-1 line-clamp-2">{h.statement}</p>
                      </div>

                      <span
                        className={`text-xs px-2 py-0.5 rounded-full font-semibold border ${
                          h.status === 'CONFIRMED'
                            ? 'bg-emerald-950 text-emerald-400 border-emerald-800'
                            : h.status === 'SUPPORTED'
                            ? 'bg-blue-950 text-blue-400 border-blue-800'
                            : h.status === 'PROPOSED'
                            ? 'bg-indigo-950 text-indigo-300 border-indigo-800'
                            : h.status === 'REJECTED' || h.status === 'CONTRADICTED'
                            ? 'bg-red-950 text-red-400 border-red-800'
                            : 'bg-amber-950 text-amber-300 border-amber-800'
                        }`}
                      >
                        {h.status}
                      </span>
                    </div>

                    <div className="flex items-center justify-between mt-3 pt-2 border-t border-slate-800/60 text-xs text-slate-400">
                      <div className="flex items-center gap-3">
                        <span>Supporting: <strong className="text-emerald-400">{h.supporting_evidence.length}</strong></span>
                        <span>Contradicting: <strong className="text-red-400">{h.contradicting_evidence.length}</strong></span>
                        <span>Version: <strong className="text-slate-300">v{h.version}</strong></span>
                      </div>
                      <span className="text-slate-500 font-mono text-[11px]">{h.hypothesis_id}</span>
                    </div>
                  </div>
                ))
              )}
            </div>

            {/* Selected Hypothesis Inspector */}
            <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-4 space-y-4">
              <h2 className="text-sm font-semibold text-slate-300 uppercase tracking-wider flex items-center gap-2">
                <Info className="w-4 h-4 text-indigo-400" />
                Hypothesis Details & Actions
              </h2>

              {selectedHypothesis ? (
                <div className="space-y-4 text-xs">
                  <div>
                    <span className="text-slate-500 uppercase font-semibold">Title</span>
                    <p className="text-slate-200 font-medium text-sm mt-0.5">{selectedHypothesis.title}</p>
                  </div>

                  <div>
                    <span className="text-slate-500 uppercase font-semibold">Testable Statement</span>
                    <p className="text-slate-300 bg-slate-950/80 p-2.5 rounded border border-slate-800 mt-1">
                      {selectedHypothesis.statement}
                    </p>
                  </div>

                  <div>
                    <span className="text-slate-500 uppercase font-semibold">Associated Entities</span>
                    <div className="flex flex-wrap gap-1 mt-1">
                      {selectedHypothesis.entity_refs.map((e, idx) => (
                        <span key={idx} className="bg-slate-800 px-2 py-0.5 rounded text-slate-300 font-mono">
                          {e}
                        </span>
                      ))}
                    </div>
                  </div>

                  {selectedHypothesis.alternative_hypothesis_refs.length > 0 && (
                    <div>
                      <span className="text-slate-500 uppercase font-semibold">Competing Alternative Hypotheses</span>
                      <div className="flex flex-wrap gap-1 mt-1">
                        {selectedHypothesis.alternative_hypothesis_refs.map((alt, idx) => (
                          <span key={idx} className="bg-purple-950/80 text-purple-300 border border-purple-800 px-2 py-0.5 rounded font-mono">
                            {alt}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Actions: Inquiries & Transition */}
                  <div className="pt-3 border-t border-slate-800 space-y-2">
                    <button
                      onClick={() => formulateInquiries(selectedHypothesis.hypothesis_id)}
                      className="w-full flex items-center justify-center gap-1.5 px-3 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded font-medium transition"
                    >
                      <HelpCircle className="w-3.5 h-3.5" />
                      Derive Research Inquiries & Path
                    </button>

                    <button
                      onClick={() => setTransitioningHypothesis(selectedHypothesis)}
                      className="w-full flex items-center justify-center gap-1.5 px-3 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded font-medium transition"
                    >
                      <Split className="w-3.5 h-3.5" />
                      Transition Hypothesis Lifecycle State
                    </button>
                  </div>
                </div>
              ) : (
                <p className="text-xs text-slate-500 italic">Select a hypothesis to inspect details, evidence matrix, and derive verification paths.</p>
              )}
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: CORRELATIONS & REVIEW */}
      {activeTab === 'correlations' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between bg-slate-900/60 p-3 rounded-lg border border-slate-800">
            <span className="text-xs text-slate-400">
              Deterministic correlations are identified via strict syntactic, environmental, and temporal matching.
            </span>
            <button
              onClick={runCorrelationAnalysis}
              disabled={loading}
              className="flex items-center gap-1.5 px-3 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold rounded-lg shadow transition"
            >
              <Play className="w-3.5 h-3.5" />
              Run Evidence Correlation Analysis
            </button>
          </div>

          {/* AI Candidates for Review */}
          <div className="bg-slate-900/50 border border-amber-900/40 rounded-lg p-4 space-y-3">
            <h2 className="text-sm font-semibold text-amber-300 uppercase tracking-wider flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-amber-400" />
              AI Correlation Candidates Awaiting Researcher Review ({candidates.filter(c => c.review_state === 'PENDING').length})
            </h2>

            {candidates.filter(c => c.review_state === 'PENDING').length === 0 ? (
              <p className="text-xs text-slate-500 italic">No correlation candidates pending researcher review.</p>
            ) : (
              <div className="space-y-2">
                {candidates
                  .filter((c) => c.review_state === 'PENDING')
                  .map((cand) => (
                    <div key={cand.candidate_id} className="p-3 bg-slate-950 border border-slate-800 rounded flex items-center justify-between gap-4 text-xs">
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="font-mono text-indigo-400 font-bold">{cand.relationship_type}</span>
                          <span className="text-slate-400">between</span>
                          <span className="text-slate-200 font-medium">{cand.entity_a}</span>
                          <span className="text-slate-400">and</span>
                          <span className="text-slate-200 font-medium">{cand.entity_b}</span>
                        </div>
                        <p className="text-slate-400 mt-1">{cand.reason}</p>
                      </div>

                      <div className="flex items-center gap-2">
                        <button
                          onClick={() => reviewCandidate(cand.candidate_id, 'ACCEPTED')}
                          className="flex items-center gap-1 px-2.5 py-1 bg-emerald-600 hover:bg-emerald-500 text-white rounded font-medium"
                        >
                          <ThumbsUp className="w-3 h-3" />
                          Accept
                        </button>
                        <button
                          onClick={() => reviewCandidate(cand.candidate_id, 'REJECTED')}
                          className="flex items-center gap-1 px-2.5 py-1 bg-red-600 hover:bg-red-500 text-white rounded font-medium"
                        >
                          <ThumbsDown className="w-3 h-3" />
                          Reject
                        </button>
                      </div>
                    </div>
                  ))}
              </div>
            )}
          </div>

          {/* Confirmed Correlations */}
          <div className="bg-slate-900/50 border border-slate-800 rounded-lg p-4 space-y-3">
            <h2 className="text-sm font-semibold text-slate-300 uppercase tracking-wider flex items-center gap-2">
              <Link2 className="w-4 h-4 text-indigo-400" />
              Discovered Deterministic Correlations ({correlations.length})
            </h2>

            {correlations.length === 0 ? (
              <p className="text-xs text-slate-500 italic">No correlations discovered yet. Run correlation analysis to discover relationships.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-800/80 text-slate-400 uppercase font-semibold">
                    <tr>
                      <th className="p-2.5">Correlation ID</th>
                      <th className="p-2.5">Relationship Type</th>
                      <th className="p-2.5">Entities</th>
                      <th className="p-2.5">Strength</th>
                      <th className="p-2.5">Origin</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60 text-slate-300">
                    {correlations.map((c) => (
                      <tr key={c.correlation_id} className="hover:bg-slate-800/30">
                        <td className="p-2.5 font-mono text-slate-400">{c.correlation_id}</td>
                        <td className="p-2.5 text-indigo-300 font-semibold">{c.relationship_type}</td>
                        <td className="p-2.5">{c.entity_refs.join(', ')}</td>
                        <td className="p-2.5 font-mono font-bold text-emerald-400">{c.strength.composite_score?.toFixed(2) || '1.00'}</td>
                        <td className="p-2.5 text-slate-400">{c.created_by}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 3: BEHAVIORAL PATTERNS */}
      {activeTab === 'patterns' && (
        <div className="space-y-4">
          <div className="bg-slate-900/50 border border-slate-800 rounded-lg p-4 space-y-3">
            <h2 className="text-sm font-semibold text-slate-300 uppercase tracking-wider flex items-center gap-2">
              <Fingerprint className="w-4 h-4 text-indigo-400" />
              Detected Behavioral & Structural Patterns ({patterns.length})
            </h2>

            {patterns.length === 0 ? (
              <p className="text-xs text-slate-500 italic">No behavioral patterns detected. Run correlation analysis on empirical evidence.</p>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {patterns.map((p) => (
                  <div key={p.pattern_id} className="p-3 bg-slate-950 border border-slate-800 rounded space-y-2 text-xs">
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-purple-400 font-semibold">{p.pattern_type}</span>
                      <span className="text-[11px] px-2 py-0.5 bg-slate-800 rounded text-slate-400">{p.status}</span>
                    </div>
                    <p className="text-slate-200 font-medium">{p.description}</p>
                    <div className="pt-2 border-t border-slate-800/60 flex items-center justify-between text-slate-400 text-[11px]">
                      <span>Entities: {p.entity_refs.length}</span>
                      <span>Observed: {new Date(p.observed_at).toLocaleTimeString()}</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 4: INQUIRIES & PATHS */}
      {activeTab === 'inquiries' && (
        <div className="space-y-4">
          {/* Research Questions */}
          <div className="bg-slate-900/50 border border-slate-800 rounded-lg p-4 space-y-3">
            <h2 className="text-sm font-semibold text-slate-300 uppercase tracking-wider flex items-center gap-2">
              <HelpCircle className="w-4 h-4 text-emerald-400" />
              Derived Falsifiable Research Questions ({questions.length})
            </h2>

            {questions.length === 0 ? (
              <p className="text-xs text-slate-500 italic">No research questions derived yet. Select a hypothesis and click "Derive Research Inquiries".</p>
            ) : (
              <div className="space-y-2">
                {questions.map((q) => (
                  <div key={q.question_id} className="p-3 bg-slate-950 border border-slate-800 rounded flex items-center justify-between gap-4 text-xs">
                    <div>
                      <p className="text-slate-200 font-medium">{q.question}</p>
                      <span className="text-slate-500 font-mono text-[11px] mt-1 block">Scope: {q.scope}</span>
                    </div>
                    <span className="text-xs px-2 py-0.5 rounded font-mono bg-emerald-950 text-emerald-300 border border-emerald-800">
                      {q.status}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Investigation Paths */}
          <div className="bg-slate-900/50 border border-slate-800 rounded-lg p-4 space-y-3">
            <h2 className="text-sm font-semibold text-slate-300 uppercase tracking-wider flex items-center gap-2">
              <Compass className="w-4 h-4 text-purple-400" />
              Planned Investigation Trajectories ({paths.length})
            </h2>

            {paths.length === 0 ? (
              <p className="text-xs text-slate-500 italic">No investigation paths planned yet.</p>
            ) : (
              <div className="space-y-2">
                {paths.map((pth) => (
                  <div key={pth.path_id} className="p-3 bg-slate-950 border border-slate-800 rounded space-y-2 text-xs">
                    <div className="flex items-center justify-between">
                      <h4 className="font-semibold text-slate-200">{pth.title}</h4>
                      <span className="text-xs px-2 py-0.5 rounded font-mono bg-purple-950 text-purple-300 border border-purple-800">
                        {pth.status}
                      </span>
                    </div>
                    <p className="text-slate-400">{pth.description}</p>
                    <div className="text-[11px] text-slate-500">
                      <strong>Focus Question:</strong> {pth.research_question}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 5: RESEARCH JOURNAL */}
      {activeTab === 'journal' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between bg-slate-900/60 p-3 rounded-lg border border-slate-800">
            <div>
              <span className="text-xs font-semibold text-slate-300">Active Research Session: </span>
              <span className="text-xs font-mono text-indigo-400">{activeSession?.session_id || 'None'}</span>
            </div>
            <button
              onClick={generateJournal}
              disabled={loading || !activeSession}
              className="flex items-center gap-1.5 px-3 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold rounded-lg shadow transition"
            >
              <BookOpen className="w-3.5 h-3.5" />
              Synthesize Research Journal
            </button>
          </div>

          {sessionJournal ? (
            <div className="bg-slate-900/50 border border-slate-800 rounded-lg p-5 space-y-4 text-xs">
              <div>
                <h3 className="text-sm font-bold text-slate-200 uppercase tracking-wide">Investigation Narrative</h3>
                <p className="text-slate-300 mt-1 leading-relaxed">{sessionJournal.investigation_narrative}</p>
              </div>

              <div className="grid grid-cols-2 md:grid-cols-4 gap-3 pt-3 border-t border-slate-800">
                <div className="bg-slate-950 p-3 rounded border border-slate-800">
                  <span className="text-slate-500 uppercase font-semibold">Total Hypotheses</span>
                  <p className="text-lg font-bold text-slate-200 mt-0.5">{sessionJournal.summary_metrics.total_hypotheses}</p>
                </div>
                <div className="bg-slate-950 p-3 rounded border border-slate-800">
                  <span className="text-slate-500 uppercase font-semibold">Open Questions</span>
                  <p className="text-lg font-bold text-emerald-400 mt-0.5">{sessionJournal.open_questions.length}</p>
                </div>
                <div className="bg-slate-950 p-3 rounded border border-slate-800">
                  <span className="text-slate-500 uppercase font-semibold">Confirmed Findings</span>
                  <p className="text-lg font-bold text-indigo-400 mt-0.5">{sessionJournal.confirmed_findings_count}</p>
                </div>
                <div className="bg-slate-950 p-3 rounded border border-slate-800">
                  <span className="text-slate-500 uppercase font-semibold">Refuted Hypotheses</span>
                  <p className="text-lg font-bold text-red-400 mt-0.5">{sessionJournal.refuted_hypotheses_count}</p>
                </div>
              </div>

              <div className="pt-3 border-t border-slate-800">
                <h4 className="font-semibold text-slate-400 uppercase tracking-wider mb-2">Audit Event Log</h4>
                <div className="space-y-1 max-h-48 overflow-y-auto font-mono text-[11px] text-slate-400">
                  {sessionJournal.chronological_events.map((evt, idx) => (
                    <div key={idx} className="flex items-center gap-2">
                      <span className="text-slate-600">[{new Date(evt.timestamp).toLocaleTimeString()}]</span>
                      <span className="text-indigo-400 font-semibold">{evt.event_type}</span>
                      <span className="text-slate-500">{JSON.stringify(evt.details)}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            <p className="text-xs text-slate-500 italic">Click "Synthesize Research Journal" to generate audit narrative and metrics.</p>
          )}
        </div>
      )}

      {/* State Transition Modal */}
      {transitioningHypothesis && (
        <div className="fixed inset-0 bg-black/70 flex items-center justify-center p-4 z-50">
          <div className="bg-slate-900 border border-slate-800 rounded-lg max-w-md w-full p-5 space-y-4">
            <h3 className="font-bold text-slate-200 text-sm">
              Transition Lifecycle State: {transitioningHypothesis.title}
            </h3>

            <div className="text-xs bg-amber-950/60 border border-amber-800/60 p-2.5 rounded text-amber-200">
              <strong>Epistemic Warning:</strong> Confirming a hypothesis requires empirical reproducible verification and explicit researcher sign-off.
            </div>

            <form onSubmit={handleTransitionSubmit} className="space-y-3 text-xs">
              <div>
                <label className="text-slate-400 font-semibold block mb-1">Target State</label>
                <select
                  value={targetState}
                  onChange={(e) => setTargetState(e.target.value)}
                  className="w-full bg-slate-800 border border-slate-700 rounded p-2 text-slate-200 focus:outline-none"
                >
                  <option value="UNDER_INVESTIGATION">UNDER_INVESTIGATION</option>
                  <option value="SUPPORTED">SUPPORTED</option>
                  <option value="WEAKENED">WEAKENED</option>
                  <option value="CONFIRMED">CONFIRMED (Researcher Sign-off Required)</option>
                  <option value="CONTRADICTED">CONTRADICTED</option>
                  <option value="REJECTED">REJECTED</option>
                </select>
              </div>

              <div>
                <label className="text-slate-400 font-semibold block mb-1">Epistemic Justification</label>
                <textarea
                  value={transitionJustification}
                  onChange={(e) => setTransitionJustification(e.target.value)}
                  placeholder="Rationale and citation of empirical traffic..."
                  className="w-full bg-slate-800 border border-slate-700 rounded p-2 text-slate-200 h-20 focus:outline-none"
                  required
                />
              </div>

              <div className="flex items-center justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setTransitioningHypothesis(null)}
                  className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded font-medium"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-3 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded font-medium"
                >
                  Submit Transition
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

function TargetSelectorIcon(props) {
  return (
    <svg
      {...props}
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      viewBox="0 0 24 24"
    >
      <circle cx="12" cy="12" r="10" />
      <circle cx="12" cy="12" r="6" />
      <circle cx="12" cy="12" r="2" />
    </svg>
  );
}
