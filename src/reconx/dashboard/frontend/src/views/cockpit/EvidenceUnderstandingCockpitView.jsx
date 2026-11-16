import React, { useState, useEffect } from 'react';
import {
  Activity,
  AlertCircle,
  AlertTriangle,
  Award,
  Bot,
  BrainCircuit,
  CheckCircle,
  Clock,
  Compass,
  Database,
  ExternalLink,
  Eye,
  FileCheck,
  FileCode,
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

export default function EvidenceUnderstandingCockpitView({ targetId = 'default' }) {
  const [activeTab, setActiveTab] = useState('evidence');
  const [selectedTarget, setSelectedTarget] = useState(targetId || 'default');
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [actionSuccess, setActionSuccess] = useState('');

  // Domain states
  const [evidenceList, setEvidenceList] = useState([]);
  const [selectedEvidence, setSelectedEvidence] = useState(null);
  const [evidenceAssessment, setEvidenceAssessment] = useState(null);
  const [conflicts, setConflicts] = useState([]);
  const [gaps, setGaps] = useState([]);
  const [claims, setClaims] = useState([]);
  const [candidateClaims, setCandidateClaims] = useState([]);
  const [timeline, setTimeline] = useState([]);
  const [graphData, setGraphData] = useState({ nodes: [], edges: [] });
  const [snapshots, setSnapshots] = useState([]);
  const [understandingResult, setUnderstandingResult] = useState(null);
  const [interpreting, setInterpreting] = useState(false);

  // Scrubber state
  const [scrubTimestamp, setScrubTimestamp] = useState('');
  const [scrubResult, setScrubResult] = useState(null);

  // Conflict resolution modal state
  const [resolvingConflict, setResolvingConflict] = useState(null);
  const [resolutionRationale, setResolutionRationale] = useState('');

  const fetchData = async () => {
    setLoading(true);
    setErrorMsg('');
    try {
      const [evRes, cnfRes, gapRes, clmRes, candRes, timeRes, graphRes] = await Promise.all([
        fetch(`/api/v1/evidence/items?target_id=${selectedTarget}`).then((r) => (r.ok ? r.json() : [])),
        fetch(`/api/v1/evidence/conflicts?target_id=${selectedTarget}`).then((r) => (r.ok ? r.json() : [])),
        fetch(`/api/v1/evidence/gaps?target_id=${selectedTarget}`).then((r) => (r.ok ? r.json() : [])),
        fetch(`/api/v1/evidence/claims?target_id=${selectedTarget}`).then((r) => (r.ok ? r.json() : [])),
        fetch(`/api/v1/evidence/candidate-claims?target_id=${selectedTarget}`).then((r) => (r.ok ? r.json() : [])),
        fetch(`/api/v1/evidence/timeline?target_id=${selectedTarget}`).then((r) => (r.ok ? r.json() : [])),
        fetch('/api/v1/evidence/graph').then((r) => (r.ok ? r.json() : { nodes: [], edges: [] })),
      ]);

      setEvidenceList(evRes || []);
      setConflicts(cnfRes || []);
      setGaps(gapRes || []);
      setClaims(clmRes || []);
      setCandidateClaims(candRes || []);
      setTimeline(timeRes || []);
      setGraphData(graphRes || { nodes: [], edges: [] });

      if (evRes && evRes.length > 0 && !selectedEvidence) {
        inspectEvidence(evRes[0]);
      }
    } catch (err) {
      setErrorMsg(`Failed to synchronize evidence intelligence: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [selectedTarget]);

  const inspectEvidence = async (item) => {
    setSelectedEvidence(item);
    setUnderstandingResult(null);
    try {
      const res = await fetch(`/api/v1/evidence/items/${item.evidence_id}/assessment`);
      if (res.ok) {
        const asm = await res.json();
        setEvidenceAssessment(asm);
      }
    } catch (e) {
      console.warn('Failed to load assessment', e);
    }
  };

  const handleInterpretEvidence = async (evidenceId) => {
    setInterpreting(true);
    setErrorMsg('');
    try {
      const res = await fetch('/api/v1/evidence/interpret', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ evidence_id: evidenceId }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const und = await res.json();
      setUnderstandingResult(und);
      setActionSuccess(`Synthesized AI understanding for ${evidenceId}`);
      // Refresh candidate claims
      const candRes = await fetch(`/api/v1/evidence/candidate-claims?target_id=${selectedTarget}`).then((r) => r.json());
      setCandidateClaims(candRes || []);
    } catch (err) {
      setErrorMsg(`AI Interpretation failed: ${err.message}`);
    } finally {
      setInterpreting(false);
    }
  };

  const handleAcceptCandidateClaim = async (candidateId) => {
    try {
      const res = await fetch(`/api/v1/evidence/candidate-claims/${candidateId}/accept`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reviewer_notes: 'Researcher verified and promoted to authoritative claim.' }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      setActionSuccess(`Candidate claim ${candidateId} promoted to Authoritative Claim.`);
      fetchData();
    } catch (err) {
      setErrorMsg(`Acceptance failed: ${err.message}`);
    }
  };

  const handleRejectCandidateClaim = async (candidateId) => {
    try {
      const res = await fetch(`/api/v1/evidence/candidate-claims/${candidateId}/reject`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reviewer_notes: 'Rejected by lead researcher.' }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      setActionSuccess(`Candidate claim ${candidateId} rejected.`);
      fetchData();
    } catch (err) {
      setErrorMsg(`Rejection failed: ${err.message}`);
    }
  };

  const handleRunConflictDetection = async () => {
    setLoading(true);
    try {
      const res = await fetch(`/api/v1/evidence/conflicts/detect?target_id=${selectedTarget}`, { method: 'POST' });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const detected = await res.json();
      setConflicts(detected || []);
      setActionSuccess(`Detection complete: ${detected.length} conflict(s) discovered.`);
    } catch (err) {
      setErrorMsg(`Conflict detection error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleResolveConflict = async () => {
    if (!resolvingConflict || !resolutionRationale.trim()) return;
    try {
      const res = await fetch(`/api/v1/evidence/conflicts/${resolvingConflict.conflict_id}/resolve`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ resolution: resolutionRationale }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      setActionSuccess(`Conflict ${resolvingConflict.conflict_id} resolved.`);
      setResolvingConflict(null);
      setResolutionRationale('');
      fetchData();
    } catch (err) {
      setErrorMsg(`Resolution error: ${err.message}`);
    }
  };

  const handleCaptureSnapshot = async () => {
    try {
      const res = await fetch(`/api/v1/evidence/snapshots?target_id=${selectedTarget}`, { method: 'POST' });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const snap = await res.json();
      setActionSuccess(`Captured cryptographic snapshot ${snap.snapshot_id} (${snap.snapshot_hash.slice(0, 16)}...)`);
      fetchData();
    } catch (err) {
      setErrorMsg(`Snapshot error: ${err.message}`);
    }
  };

  const handleScrubHistory = async () => {
    if (!scrubTimestamp) return;
    try {
      const res = await fetch(`/api/v1/evidence/scrub?timestamp=${encodeURIComponent(scrubTimestamp)}&target_id=${selectedTarget}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setScrubResult(data);
    } catch (err) {
      setErrorMsg(`Scrubbing error: ${err.message}`);
    }
  };

  return (
    <div className="space-y-6 text-slate-100">
      {/* Top Banner / Invariant Bar */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 shadow-sm">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-lg bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
              <BrainCircuit className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-xl font-bold tracking-tight text-white">Research Context & Evidence Understanding</h1>
                <span className="px-2 py-0.5 text-xs font-semibold rounded-full bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
                  Phase 172
                </span>
                <span className="px-2 py-0.5 text-xs font-semibold rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                  Deterministic First
                </span>
              </div>
              <p className="text-xs text-slate-400 mt-0.5">
                Epistemic Grounding: Evidence is Authoritative &bull; Not Observed &ne; Non-Existent &bull; Human-Reviewed Claims
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="flex items-center gap-2 bg-slate-950 px-3 py-1.5 rounded-lg border border-slate-800">
              <Compass className="w-4 h-4 text-slate-400" />
              <input
                type="text"
                value={selectedTarget}
                onChange={(e) => setSelectedTarget(e.target.value)}
                placeholder="Target ID..."
                className="bg-transparent text-xs text-white outline-none w-28"
              />
            </div>
            <button
              onClick={handleCaptureSnapshot}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition"
              title="Capture Cryptographic Snapshot"
            >
              <GitCommit className="w-3.5 h-3.5 text-indigo-400" />
              Snapshot
            </button>
            <button
              onClick={fetchData}
              disabled={loading}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-indigo-600 hover:bg-indigo-500 text-white shadow-sm transition disabled:opacity-50"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
              Sync
            </button>
          </div>
        </div>

        {/* Action alerts */}
        {actionSuccess && (
          <div className="mt-3 p-2.5 rounded-lg bg-emerald-950/40 border border-emerald-500/30 text-emerald-400 text-xs flex items-center justify-between">
            <div className="flex items-center gap-2">
              <CheckCircle className="w-4 h-4" />
              <span>{actionSuccess}</span>
            </div>
            <button onClick={() => setActionSuccess('')} className="text-slate-400 hover:text-white">✕</button>
          </div>
        )}
        {errorMsg && (
          <div className="mt-3 p-2.5 rounded-lg bg-rose-950/40 border border-rose-500/30 text-rose-400 text-xs flex items-center justify-between">
            <div className="flex items-center gap-2">
              <AlertCircle className="w-4 h-4" />
              <span>{errorMsg}</span>
            </div>
            <button onClick={() => setErrorMsg('')} className="text-slate-400 hover:text-white">✕</button>
          </div>
        )}
      </div>

      {/* Navigation Tabs */}
      <div className="flex items-center gap-1 border-b border-slate-800 pb-1 overflow-x-auto text-xs font-medium">
        <button
          onClick={() => setActiveTab('evidence')}
          className={`flex items-center gap-2 px-3 py-2 rounded-t-lg transition ${
            activeTab === 'evidence'
              ? 'bg-slate-800/80 text-indigo-400 border-b-2 border-indigo-500 font-semibold'
              : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          <Database className="w-4 h-4" />
          Evidence Artifacts ({evidenceList.length})
        </button>

        <button
          onClick={() => setActiveTab('conflicts')}
          className={`flex items-center gap-2 px-3 py-2 rounded-t-lg transition ${
            activeTab === 'conflicts'
              ? 'bg-slate-800/80 text-rose-400 border-b-2 border-rose-500 font-semibold'
              : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          <Split className="w-4 h-4" />
          Contradictions & Conflicts ({conflicts.length})
        </button>

        <button
          onClick={() => setActiveTab('gaps')}
          className={`flex items-center gap-2 px-3 py-2 rounded-t-lg transition ${
            activeTab === 'gaps'
              ? 'bg-slate-800/80 text-amber-400 border-b-2 border-amber-500 font-semibold'
              : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          <HelpCircle className="w-4 h-4" />
          Verification Gaps ({gaps.length})
        </button>

        <button
          onClick={() => setActiveTab('claims')}
          className={`flex items-center gap-2 px-3 py-2 rounded-t-lg transition ${
            activeTab === 'claims'
              ? 'bg-slate-800/80 text-emerald-400 border-b-2 border-emerald-500 font-semibold'
              : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          <ShieldCheck className="w-4 h-4" />
          Factual & Candidate Claims ({claims.length + candidateClaims.length})
        </button>

        <button
          onClick={() => setActiveTab('timeline')}
          className={`flex items-center gap-2 px-3 py-2 rounded-t-lg transition ${
            activeTab === 'timeline'
              ? 'bg-slate-800/80 text-cyan-400 border-b-2 border-cyan-500 font-semibold'
              : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          <History className="w-4 h-4" />
          Timeline & Scrubber ({timeline.length})
        </button>

        <button
          onClick={() => setActiveTab('graph')}
          className={`flex items-center gap-2 px-3 py-2 rounded-t-lg transition ${
            activeTab === 'graph'
              ? 'bg-slate-800/80 text-purple-400 border-b-2 border-purple-500 font-semibold'
              : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          <Network className="w-4 h-4" />
          Evidence Graph ({graphData.node_count || 0})
        </button>
      </div>

      {/* Tab 1: Evidence Artifacts & Deep Inspector */}
      {activeTab === 'evidence' && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Evidence Table */}
          <div className="lg:col-span-6 bg-slate-900 border border-slate-800 rounded-xl p-4 shadow-sm">
            <div className="flex items-center justify-between pb-3 border-b border-slate-800 mb-3">
              <div className="flex items-center gap-2">
                <FileSearch className="w-4 h-4 text-indigo-400" />
                <h2 className="text-sm font-semibold text-white">Empirical Evidence Repository</h2>
              </div>
              <span className="text-xs text-slate-400">Total: {evidenceList.length}</span>
            </div>

            {evidenceList.length === 0 ? (
              <div className="p-8 text-center text-xs text-slate-500">
                No normalized evidence artifacts found for target '{selectedTarget}'.
              </div>
            ) : (
              <div className="overflow-x-auto max-h-[640px]">
                <table className="w-full text-left text-xs">
                  <thead className="text-slate-400 uppercase bg-slate-950/50 sticky top-0">
                    <tr>
                      <th className="py-2.5 px-3">Evidence ID</th>
                      <th className="py-2.5 px-3">Type</th>
                      <th className="py-2.5 px-3">Tool</th>
                      <th className="py-2.5 px-3">Freshness</th>
                      <th className="py-2.5 px-3">Reliability</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800">
                    {evidenceList.map((ev) => {
                      const isSelected = selectedEvidence?.evidence_id === ev.evidence_id;
                      return (
                        <tr
                          key={ev.evidence_id}
                          onClick={() => inspectEvidence(ev)}
                          className={`cursor-pointer transition ${
                            isSelected ? 'bg-indigo-950/40 text-white' : 'hover:bg-slate-800/50 text-slate-300'
                          }`}
                        >
                          <td className="py-2.5 px-3 font-mono text-indigo-400 font-medium">
                            {ev.evidence_id}
                          </td>
                          <td className="py-2.5 px-3">
                            <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-200 text-[10px]">
                              {ev.evidence_type}
                            </span>
                          </td>
                          <td className="py-2.5 px-3 capitalize text-slate-300">
                            {ev.provenance?.tool_name || 'horizon'}
                          </td>
                          <td className="py-2.5 px-3">
                            <span
                              className={`px-1.5 py-0.5 rounded text-[10px] font-semibold ${
                                ev.freshness === 'CURRENT'
                                  ? 'bg-emerald-500/10 text-emerald-400'
                                  : ev.freshness === 'AGING'
                                  ? 'bg-amber-500/10 text-amber-400'
                                  : 'bg-rose-500/10 text-rose-400'
                              }`}
                            >
                              {ev.freshness}
                            </span>
                          </td>
                          <td className="py-2.5 px-3">
                            <span
                              className={`px-1.5 py-0.5 rounded text-[10px] font-semibold ${
                                ev.reliability === 'DIRECT'
                                  ? 'bg-indigo-500/10 text-indigo-400'
                                  : ev.reliability === 'DERIVED'
                                  ? 'bg-purple-500/10 text-purple-400'
                                  : 'bg-amber-500/10 text-amber-400'
                              }`}
                            >
                              {ev.reliability}
                            </span>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {/* Deep Evidence Inspector */}
          <div className="lg:col-span-6 space-y-4">
            {selectedEvidence ? (
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 shadow-sm space-y-4">
                <div className="flex items-center justify-between pb-3 border-b border-slate-800">
                  <div className="flex items-center gap-2">
                    <Fingerprint className="w-4 h-4 text-emerald-400" />
                    <h3 className="text-sm font-semibold text-white">
                      Authoritative Evidence Inspector: <span className="font-mono text-indigo-400">{selectedEvidence.evidence_id}</span>
                    </h3>
                  </div>
                  <button
                    onClick={() => handleInterpretEvidence(selectedEvidence.evidence_id)}
                    disabled={interpreting}
                    className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-indigo-600 hover:bg-indigo-500 text-white shadow-sm transition disabled:opacity-50"
                  >
                    <Sparkles className={`w-3.5 h-3.5 ${interpreting ? 'animate-spin' : ''}`} />
                    {interpreting ? 'Interpreting...' : 'Explain with AI'}
                  </button>
                </div>

                {/* Provenance & Hashes */}
                <div className="grid grid-cols-2 gap-3 text-xs">
                  <div className="p-3 bg-slate-950 rounded-lg border border-slate-800 space-y-1">
                    <span className="text-slate-500 block uppercase font-mono text-[10px]">Provenance Lineage</span>
                    <div className="text-slate-200">
                      <strong>Tool:</strong> {selectedEvidence.provenance?.tool_name} ({selectedEvidence.provenance?.source_type})
                    </div>
                    <div className="text-slate-400 font-mono text-[11px]">
                      Source ID: {selectedEvidence.provenance?.source_id}
                    </div>
                    <div className="text-slate-400 text-[11px]">
                      Captured: {new Date(selectedEvidence.captured_at).toLocaleString()}
                    </div>
                  </div>

                  <div className="p-3 bg-slate-950 rounded-lg border border-slate-800 space-y-1">
                    <span className="text-slate-500 block uppercase font-mono text-[10px]">Cryptographic Integrity</span>
                    <div className="text-slate-400 font-mono text-[11px] truncate" title={selectedEvidence.raw_hash}>
                      Raw: {selectedEvidence.raw_hash}
                    </div>
                    <div className="text-emerald-400 font-mono text-[11px] truncate" title={selectedEvidence.normalized_hash}>
                      Normalized: {selectedEvidence.normalized_hash}
                    </div>
                    <div className="text-indigo-400 font-mono text-[11px] truncate" title={selectedEvidence.redacted_hash}>
                      Redacted: {selectedEvidence.redacted_hash || 'Verified'}
                    </div>
                  </div>
                </div>

                {/* Multi-Dimensional Assessment */}
                {evidenceAssessment && (
                  <div className="p-3 bg-slate-950 rounded-lg border border-slate-800 space-y-2 text-xs">
                    <div className="flex items-center justify-between">
                      <span className="text-slate-400 font-semibold uppercase text-[10px]">Multi-Dimensional Assessment</span>
                      <span className="text-emerald-400 font-mono">Consistency: {evidenceAssessment.consistency_score * 100}%</span>
                    </div>
                    <div className="grid grid-cols-3 gap-2">
                      <div className="p-2 rounded bg-slate-900 border border-slate-800">
                        <span className="text-slate-500 block text-[10px]">Directness</span>
                        <span className="font-semibold text-slate-200">{evidenceAssessment.directness}</span>
                      </div>
                      <div className="p-2 rounded bg-slate-900 border border-slate-800">
                        <span className="text-slate-500 block text-[10px]">Specificity</span>
                        <span className="font-semibold text-slate-200">{evidenceAssessment.specificity}</span>
                      </div>
                      <div className="p-2 rounded bg-slate-900 border border-slate-800">
                        <span className="text-slate-500 block text-[10px]">Corroboration</span>
                        <span className="font-semibold text-slate-200">{evidenceAssessment.corroboration_count} Source(s)</span>
                      </div>
                    </div>
                    {evidenceAssessment.limitations?.length > 0 && (
                      <div className="text-amber-400/90 text-[11px]">
                        <strong>Limitations:</strong> {evidenceAssessment.limitations.join('; ')}
                      </div>
                    )}
                  </div>
                )}

                {/* AI Interpretation Output */}
                {understandingResult && (
                  <div className="p-4 bg-indigo-950/20 border border-indigo-500/30 rounded-lg space-y-2">
                    <div className="flex items-center gap-2 text-indigo-400 text-xs font-semibold">
                      <Bot className="w-4 h-4" />
                      AI Grounded Evidence Understanding
                    </div>
                    <p className="text-xs text-slate-300 leading-relaxed whitespace-pre-line">
                      {understandingResult.interpretation}
                    </p>
                    {understandingResult.candidate_claims?.length > 0 && (
                      <div className="mt-3 pt-2 border-t border-indigo-500/20">
                        <span className="text-amber-400 text-[11px] font-semibold block mb-1">
                          Generated Candidate Claims (Requires Human Review):
                        </span>
                        {understandingResult.candidate_claims.map((cand) => (
                          <div key={cand.candidate_id} className="p-2 bg-slate-950 rounded border border-slate-800 flex items-center justify-between gap-2 text-xs">
                            <span className="text-slate-300">{cand.claim_text}</span>
                            <div className="flex items-center gap-1.5 shrink-0">
                              <button
                                onClick={() => handleAcceptCandidateClaim(cand.candidate_id)}
                                className="px-2 py-1 bg-emerald-600 hover:bg-emerald-500 text-white rounded text-[10px] font-medium"
                              >
                                Accept
                              </button>
                              <button
                                onClick={() => handleRejectCandidateClaim(cand.candidate_id)}
                                className="px-2 py-1 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded text-[10px]"
                              >
                                Reject
                              </button>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}

                {/* Quarantined Payload Content */}
                <div className="space-y-1.5 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="text-slate-400 font-semibold uppercase text-[10px]">
                      Quarantined Redacted Payload
                    </span>
                    <span className="text-[10px] text-emerald-400">Tokens & Secrets Neutralized</span>
                  </div>
                  <pre className="p-3 bg-slate-950 border border-slate-800 rounded-lg text-[11px] font-mono text-slate-300 max-h-64 overflow-y-auto">
                    {JSON.stringify(selectedEvidence.content, null, 2)}
                  </pre>
                </div>
              </div>
            ) : (
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-8 text-center text-xs text-slate-500">
                Select an evidence artifact from the table to view provenance, cryptographic hashes, and assessment.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab 2: Contradictions & Conflicts */}
      {activeTab === 'conflicts' && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 shadow-sm space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-slate-800">
            <div>
              <h2 className="text-sm font-semibold text-white flex items-center gap-2">
                <Split className="w-4 h-4 text-rose-400" />
                Cross-Evidence Contradictions & Conflicts
              </h2>
              <p className="text-xs text-slate-400 mt-0.5">
                Surfaces divergent observations across HTTP status codes, technology stacks, auth states, and port states.
              </p>
            </div>
            <button
              onClick={handleRunConflictDetection}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-rose-600 hover:bg-rose-500 text-white shadow-sm transition"
            >
              <Zap className="w-3.5 h-3.5" />
              Detect Conflicts
            </button>
          </div>

          {conflicts.length === 0 ? (
            <div className="p-12 text-center text-xs text-slate-500 space-y-1">
              <CheckCircle className="w-8 h-8 text-emerald-400/50 mx-auto mb-2" />
              <div className="text-slate-300 font-medium">No Active Contradictions</div>
              <div>All empirical evidence artifacts for '{selectedTarget}' exhibit mutual consistency.</div>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {conflicts.map((cnf) => (
                <div
                  key={cnf.conflict_id}
                  className="p-4 bg-slate-950 border border-rose-500/20 rounded-xl space-y-3"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-xs text-rose-400 font-semibold">{cnf.conflict_id}</span>
                    <div className="flex items-center gap-2">
                      <span className="px-2 py-0.5 text-[10px] font-semibold rounded bg-rose-500/10 text-rose-400 border border-rose-500/20">
                        {cnf.conflict_type}
                      </span>
                      <span className="px-2 py-0.5 text-[10px] font-semibold rounded bg-slate-800 text-slate-300">
                        {cnf.status}
                      </span>
                    </div>
                  </div>

                  <p className="text-xs text-slate-200">{cnf.explanation}</p>

                  <div className="text-[11px] text-slate-400 space-y-1 font-mono">
                    <div>Entities: {cnf.entity_refs?.join(', ') || 'N/A'}</div>
                    <div>Conflicting Evidence: {cnf.evidence_refs?.join(', ') || 'N/A'}</div>
                  </div>

                  {cnf.status === 'OPEN' && (
                    <div className="pt-2 border-t border-slate-800 flex justify-end">
                      <button
                        onClick={() => {
                          setResolvingConflict(cnf);
                          setResolutionRationale('');
                        }}
                        className="px-3 py-1 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded text-xs font-medium"
                      >
                        Resolve Contradiction
                      </button>
                    </div>
                  )}

                  {cnf.resolution && (
                    <div className="p-2 rounded bg-slate-900 border border-slate-800 text-[11px] text-emerald-400">
                      <strong>Resolution:</strong> {cnf.resolution}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}

          {/* Conflict Resolution Modal */}
          {resolvingConflict && (
            <div className="fixed inset-0 bg-black/70 flex items-center justify-center p-4 z-50">
              <div className="bg-slate-900 border border-slate-800 rounded-xl max-w-md w-full p-5 space-y-4 shadow-xl">
                <h3 className="text-sm font-bold text-white flex items-center gap-2">
                  <Split className="w-4 h-4 text-rose-400" />
                  Resolve Contradiction: {resolvingConflict.conflict_id}
                </h3>
                <p className="text-xs text-slate-300">{resolvingConflict.explanation}</p>
                <div>
                  <label className="text-xs text-slate-400 block mb-1">Resolution Rationale / Grounding:</label>
                  <textarea
                    value={resolutionRationale}
                    onChange={(e) => setResolutionRationale(e.target.value)}
                    placeholder="e.g. Probed endpoint with refreshed cookie; confirmed 401 was due to transient token expiry."
                    rows={3}
                    className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-white outline-none focus:border-indigo-500"
                  />
                </div>
                <div className="flex justify-end gap-2 pt-2">
                  <button
                    onClick={() => setResolvingConflict(null)}
                    className="px-3 py-1.5 rounded-lg text-xs bg-slate-800 text-slate-300 hover:bg-slate-700"
                  >
                    Cancel
                  </button>
                  <button
                    onClick={handleResolveConflict}
                    disabled={!resolutionRationale.trim()}
                    className="px-3 py-1.5 rounded-lg text-xs font-medium bg-indigo-600 hover:bg-indigo-500 text-white disabled:opacity-50"
                  >
                    Confirm Resolution
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Tab 3: Verification Gaps */}
      {activeTab === 'gaps' && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 shadow-sm space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-slate-800">
            <div>
              <h2 className="text-sm font-semibold text-white flex items-center gap-2">
                <HelpCircle className="w-4 h-4 text-amber-400" />
                Missing Information & Verification Gaps
              </h2>
              <p className="text-xs text-slate-400 mt-0.5">
                Surfaces unprobed crawler endpoints, empty response payloads, and unverified assumptions blocking closure.
              </p>
            </div>
          </div>

          {gaps.length === 0 ? (
            <div className="p-12 text-center text-xs text-slate-500 space-y-1">
              <CheckCircle className="w-8 h-8 text-emerald-400/50 mx-auto mb-2" />
              <div className="text-slate-300 font-medium">No Evidentiary Gaps Detected</div>
              <div>All observed entities have complete and conclusive response profiles.</div>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {gaps.map((gap) => (
                <div
                  key={gap.gap_id}
                  className="p-4 bg-slate-950 border border-amber-500/20 rounded-xl space-y-2.5"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-xs text-amber-400 font-semibold">{gap.gap_id}</span>
                    <span className="px-2 py-0.5 text-[10px] font-semibold rounded bg-amber-500/10 text-amber-400 border border-amber-500/20">
                      {gap.suggested_capability}
                    </span>
                  </div>

                  <div className="text-xs font-medium text-white">{gap.target_entity}</div>
                  <p className="text-xs text-slate-300">{gap.reason}</p>
                  <div className="text-[11px] text-slate-400">
                    <strong>Missing:</strong> {gap.missing_information}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab 4: Claims & Human-in-the-Loop Review */}
      {activeTab === 'claims' && (
        <div className="space-y-6">
          {/* Section: Candidate Claims Requiring Human Review */}
          <div className="bg-slate-900 border border-amber-500/30 rounded-xl p-4 shadow-sm space-y-3">
            <div className="flex items-center justify-between pb-3 border-b border-slate-800">
              <div className="flex items-center gap-2">
                <Bot className="w-4 h-4 text-amber-400" />
                <h2 className="text-sm font-semibold text-white">
                  AI-Proposed Candidate Claims (Requires Human Review)
                </h2>
              </div>
              <span className="px-2 py-0.5 text-[10px] font-semibold rounded bg-amber-500/10 text-amber-400 border border-amber-500/20">
                Epistemic Safety Gate
              </span>
            </div>

            {candidateClaims.length === 0 ? (
              <div className="p-8 text-center text-xs text-slate-500">
                No pending candidate claims. Explain an evidence item to generate reviewable candidate assertions.
              </div>
            ) : (
              <div className="space-y-3">
                {candidateClaims.map((cand) => (
                  <div
                    key={cand.candidate_id}
                    className="p-3.5 bg-slate-950 border border-slate-800 rounded-lg flex flex-col md:flex-row md:items-center justify-between gap-3 text-xs"
                  >
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-amber-400 font-semibold">{cand.candidate_id}</span>
                        <span className="px-1.5 py-0.5 rounded text-[10px] bg-slate-800 text-slate-300">
                          {cand.uncertainty}
                        </span>
                        <span className={`px-1.5 py-0.5 rounded text-[10px] font-semibold ${
                          cand.review_state === 'PENDING' ? 'bg-amber-500/10 text-amber-400' :
                          cand.review_state === 'ACCEPTED' ? 'bg-emerald-500/10 text-emerald-400' : 'bg-rose-500/10 text-rose-400'
                        }`}>
                          {cand.review_state}
                        </span>
                      </div>
                      <div className="text-slate-200 font-medium">{cand.claim_text}</div>
                      <div className="text-slate-400 text-[11px] font-mono">
                        Citations: {cand.source_refs?.join(', ') || 'N/A'}
                      </div>
                    </div>

                    {cand.review_state === 'PENDING' && (
                      <div className="flex items-center gap-2 shrink-0">
                        <button
                          onClick={() => handleAcceptCandidateClaim(cand.candidate_id)}
                          className="flex items-center gap-1 px-3 py-1.5 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg text-xs font-medium shadow-sm transition"
                        >
                          <CheckCircle className="w-3.5 h-3.5" />
                          Accept & Promote
                        </button>
                        <button
                          onClick={() => handleRejectCandidateClaim(cand.candidate_id)}
                          className="flex items-center gap-1 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg text-xs transition"
                        >
                          <XCircle className="w-3.5 h-3.5" />
                          Reject
                        </button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Section: Authoritative Claims */}
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 shadow-sm space-y-3">
            <div className="flex items-center justify-between pb-3 border-b border-slate-800">
              <div className="flex items-center gap-2">
                <ShieldCheck className="w-4 h-4 text-emerald-400" />
                <h2 className="text-sm font-semibold text-white">Authoritative Empirical Claims</h2>
              </div>
              <span className="text-xs text-slate-400">Total: {claims.length}</span>
            </div>

            {claims.length === 0 ? (
              <div className="p-8 text-center text-xs text-slate-500">
                No authoritative claims registered yet.
              </div>
            ) : (
              <div className="space-y-2">
                {claims.map((clm) => (
                  <div
                    key={clm.claim_id}
                    className="p-3 bg-slate-950 border border-slate-800 rounded-lg flex items-center justify-between gap-3 text-xs"
                  >
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-emerald-400 font-semibold">{clm.claim_id}</span>
                        <span
                          className={`px-1.5 py-0.5 rounded text-[10px] font-semibold ${
                            clm.state === 'SUPPORTED'
                              ? 'bg-emerald-500/10 text-emerald-400'
                              : clm.state === 'CONTRADICTED'
                              ? 'bg-rose-500/10 text-rose-400'
                              : 'bg-amber-500/10 text-amber-400'
                          }`}
                        >
                          {clm.state}
                        </span>
                        <span className="text-slate-400 text-[11px] font-mono">
                          Evidence: {clm.evidence_refs?.length || 0}
                        </span>
                      </div>
                      <div className="text-slate-200 mt-1">{clm.claim_text}</div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab 5: Timeline & Historical Scrubber */}
      {activeTab === 'timeline' && (
        <div className="space-y-6">
          {/* Historical Scrubber Panel */}
          <div className="bg-slate-900 border border-cyan-500/30 rounded-xl p-4 shadow-sm space-y-3">
            <div className="flex items-center justify-between pb-3 border-b border-slate-800">
              <div className="flex items-center gap-2">
                <Clock className="w-4 h-4 text-cyan-400" />
                <h2 className="text-sm font-semibold text-white">Historical Knowledge Scrubber (Time Travel)</h2>
              </div>
              <span className="text-xs text-slate-400">Reconstruct Horizon's state at any historical moment</span>
            </div>

            <div className="flex flex-col sm:flex-row items-center gap-3">
              <input
                type="datetime-local"
                value={scrubTimestamp}
                onChange={(e) => setScrubTimestamp(e.target.value)}
                className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-xs text-white outline-none focus:border-cyan-500 w-full sm:w-auto"
              />
              <button
                onClick={handleScrubHistory}
                disabled={!scrubTimestamp}
                className="px-4 py-1.5 bg-cyan-600 hover:bg-cyan-500 text-white rounded-lg text-xs font-medium transition disabled:opacity-50"
              >
                Scrub to Timestamp
              </button>
            </div>

            {scrubResult && (
              <div className="p-3 bg-slate-950 border border-cyan-500/20 rounded-lg text-xs space-y-1">
                <div className="text-cyan-400 font-semibold">Knowledge State at {scrubResult.scrubbed_at}:</div>
                <div className="text-slate-300">
                  Known Evidence Count: <strong>{scrubResult.evidence_count}</strong> &bull; Historical Events: <strong>{scrubResult.timeline_event_count}</strong>
                </div>
                <div className="text-slate-400 font-mono text-[11px]">
                  Known Evidence IDs: {scrubResult.evidence_ids?.join(', ') || 'None'}
                </div>
              </div>
            )}
          </div>

          {/* Chronological Event Stream */}
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 shadow-sm space-y-3">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2 pb-3 border-b border-slate-800">
              <History className="w-4 h-4 text-slate-400" />
              Chronological Observation Stream
            </h3>

            {timeline.length === 0 ? (
              <div className="p-8 text-center text-xs text-slate-500">
                No events recorded in the timeline yet.
              </div>
            ) : (
              <div className="relative pl-6 space-y-4 before:absolute before:left-2 before:top-2 before:bottom-2 before:w-0.5 before:bg-slate-800">
                {timeline.map((ev, idx) => (
                  <div key={idx} className="relative group text-xs">
                    <div className="absolute -left-6 top-1 w-2.5 h-2.5 rounded-full bg-cyan-500 ring-4 ring-slate-900" />
                    <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg space-y-1">
                      <div className="flex items-center justify-between">
                        <span className="font-mono text-cyan-400 font-semibold">{ev.event_type}</span>
                        <span className="text-[10px] text-slate-500">{new Date(ev.timestamp).toLocaleString()}</span>
                      </div>
                      <div className="text-slate-200">{ev.summary}</div>
                      <div className="text-[11px] font-mono text-slate-400">Item: {ev.item_id}</div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab 6: Evidence Graph */}
      {activeTab === 'graph' && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 shadow-sm space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-slate-800">
            <div>
              <h2 className="text-sm font-semibold text-white flex items-center gap-2">
                <Network className="w-4 h-4 text-purple-400" />
                Directed Evidence Context Graph
              </h2>
              <p className="text-xs text-slate-400 mt-0.5">
                Models directed relationships: SUPPORTS, CONTRADICTS, CORROBORATES, and DERIVED_FROM.
              </p>
            </div>
            <div className="text-xs text-slate-400">
              Nodes: {graphData.node_count || 0} &bull; Edges: {graphData.edge_count || 0}
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Graph Nodes */}
            <div className="p-4 bg-slate-950 border border-slate-800 rounded-lg space-y-2">
              <span className="text-xs text-purple-400 font-semibold uppercase block">Graph Nodes (Evidence)</span>
              <div className="max-h-80 overflow-y-auto space-y-1.5">
                {graphData.nodes?.map((n) => (
                  <div key={n.id} className="p-2 bg-slate-900 rounded border border-slate-800 text-xs flex items-center justify-between">
                    <div>
                      <span className="font-mono text-indigo-400 font-medium">{n.id}</span>
                      <div className="text-slate-400 text-[11px]">{n.label}</div>
                    </div>
                    <span className="px-1.5 py-0.5 rounded text-[10px] bg-slate-800 text-slate-300">{n.tool}</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Graph Edges */}
            <div className="p-4 bg-slate-950 border border-slate-800 rounded-lg space-y-2">
              <span className="text-xs text-purple-400 font-semibold uppercase block">Directed Relationships (Edges)</span>
              <div className="max-h-80 overflow-y-auto space-y-1.5">
                {graphData.edges?.map((e) => (
                  <div key={e.id} className="p-2 bg-slate-900 rounded border border-slate-800 text-xs space-y-0.5">
                    <div className="flex items-center gap-1.5 font-mono text-[11px]">
                      <span className="text-slate-300">{e.source}</span>
                      <span className={`px-1.5 py-0.2 rounded text-[9px] font-bold ${
                        e.type === 'CONTRADICTS' ? 'bg-rose-500/10 text-rose-400' :
                        e.type === 'CORROBORATES' ? 'bg-purple-500/10 text-purple-400' : 'bg-emerald-500/10 text-emerald-400'
                      }`}>
                        {`--[${e.type}]-->`}
                      </span>
                      <span className="text-slate-300">{e.target}</span>
                    </div>
                    {e.rationale && <div className="text-slate-500 text-[10px]">{e.rationale}</div>}
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
