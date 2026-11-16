import React, { useState, useEffect } from 'react';

export default function InvestigationCockpitView() {
  const [activeTab, setActiveTab] = useState('overview');
  const [statusData, setStatusData] = useState(null);
  const [cases, setCases] = useState([]);
  const [selectedCase, setSelectedCase] = useState(null);
  const [caseEvidence, setCaseEvidence] = useState([]);
  const [caseTimeline, setCaseTimeline] = useState([]);
  const [caseHypotheses, setCaseHypotheses] = useState([]);
  const [caseCustody, setCaseCustody] = useState([]);
  const [selectedEvidence, setSelectedEvidence] = useState(null);
  const [verifyResult, setVerifyResult] = useState(null);
  const [reportPreview, setReportPreview] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [caseSubTab, setCaseSubTab] = useState('summary');
  const [redactionEnabled, setRedactionEnabled] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('');

  useEffect(() => {
    fetchStatus();
    fetchCases();
  }, []);

  const fetchStatus = async () => {
    try {
      setLoading(true);
      const res = await fetch('/api/v1/investigations/status');
      if (res.ok) {
        const data = await res.json();
        setStatusData(data);
      }
    } catch (err) {
      setError('Failed to connect to investigation status endpoint.');
    } finally {
      setLoading(false);
    }
  };

  const fetchCases = async () => {
    try {
      const res = await fetch('/api/v1/investigations/cases');
      if (res.ok) {
        const data = await res.json();
        setCases(data);
        if (data.length > 0 && !selectedCase) {
          selectCase(data[0]);
        }
      }
    } catch (err) {
      console.error(err);
    }
  };

  const selectCase = async (c) => {
    setSelectedCase(c);
    setVerifyResult(null);
    setReportPreview(null);
    try {
      // Fetch evidence, timeline, hypotheses
      const [evRes, timeRes, hypRes] = await Promise.all([
        fetch(`/api/v1/investigations/cases/${c.case_id}/evidence`),
        fetch(`/api/v1/investigations/cases/${c.case_id}/timeline`),
        fetch(`/api/v1/investigations/cases/${c.case_id}/hypotheses`),
      ]);

      if (evRes.ok) setCaseEvidence(await evRes.json());
      if (timeRes.ok) setCaseTimeline(await timeRes.json());
      if (hypRes.ok) setCaseHypotheses(await hypRes.json());
    } catch (err) {
      console.error('Error fetching case details:', err);
    }
  };

  const handleVerify = async (evidenceId) => {
    try {
      setLoading(true);
      const res = await fetch(`/api/v1/investigations/evidence/${evidenceId}/verify`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ actor: 'cockpit_analyst' }),
      });
      if (res.ok) {
        const data = await res.json();
        setVerifyResult(data);
        // Refresh evidence list
        if (selectedCase) {
          const evRes = await fetch(`/api/v1/investigations/cases/${selectedCase.case_id}/evidence`);
          if (evRes.ok) setCaseEvidence(await evRes.json());
        }
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleFetchCustody = async (evidenceId) => {
    try {
      const res = await fetch(`/api/v1/investigations/evidence/${evidenceId}/custody`);
      if (res.ok) {
        setCaseCustody(await res.json());
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleGenerateReport = async (fmt = 'MARKDOWN') => {
    if (!selectedCase) return;
    try {
      setLoading(true);
      const res = await fetch(`/api/v1/investigations/cases/${selectedCase.case_id}/reports`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ format: fmt, redact: redactionEnabled }),
      });
      if (res.ok) {
        const data = await res.json();
        setReportPreview(data);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const filteredCases = cases.filter((c) => {
    const matchesSearch = !searchQuery || c.title.toLowerCase().includes(searchQuery.toLowerCase()) || c.case_id.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesStatus = !statusFilter || c.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 font-sans p-6 overflow-y-auto">
      {/* Top Header */}
      <div className="flex items-center justify-between border-b border-slate-800 pb-4 mb-6">
        <div>
          <div className="flex items-center space-x-3">
            <span className="text-xl font-bold tracking-tight text-white">Incident Investigation & Forensic Timelines</span>
            <span className="px-2.5 py-0.5 rounded text-xs font-semibold bg-emerald-950 text-emerald-400 border border-emerald-800">
              PHASE 270 ACTIVE
            </span>
            <span className="px-2 py-0.5 rounded text-xs font-mono bg-slate-900 text-slate-400 border border-slate-800">
              HZN-270-SAFE
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Deterministic evidence preservation, cryptographic SHA-256 integrity verification, and auditable hypothesis analysis.
          </p>
        </div>
        <div className="flex items-center space-x-3">
          <button
            onClick={() => { fetchStatus(); fetchCases(); }}
            className="px-3 py-1.5 rounded text-xs font-medium bg-slate-900 hover:bg-slate-800 border border-slate-700 text-slate-200"
          >
            Refresh Telemetry
          </button>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex border-b border-slate-800 space-x-6 mb-6">
        {[
          { id: 'overview', label: 'Case Overview' },
          { id: 'cases', label: `Cases (${cases.length})` },
          { id: 'workspace', label: 'Case Workspace' },
          { id: 'evidence', label: 'Evidence Browser' },
          { id: 'timeline', label: 'Timeline Explorer' },
          { id: 'hypotheses', label: 'Hypothesis Review' },
          { id: 'integrity', label: 'Integrity & Custody' },
          { id: 'reports', label: 'Report Generation' },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`pb-3 text-sm font-medium transition-colors border-b-2 -mb-px ${
              activeTab === tab.id
                ? 'border-indigo-500 text-indigo-400'
                : 'border-transparent text-slate-400 hover:text-slate-200 hover:border-slate-700'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Error Banner */}
      {error && (
        <div className="p-4 mb-6 rounded-lg bg-red-950/60 border border-red-800 text-red-200 text-xs">
          {error}
        </div>
      )}

      {/* Tab: Overview */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="p-4 rounded-lg bg-slate-900/80 border border-slate-800">
              <div className="text-xs text-slate-400 uppercase font-mono">Open Cases</div>
              <div className="text-2xl font-bold text-white mt-1">{statusData?.open_cases ?? cases.length}</div>
              <div className="text-xs text-slate-500 mt-1">Active investigations under review</div>
            </div>
            <div className="p-4 rounded-lg bg-slate-900/80 border border-slate-800">
              <div className="text-xs text-slate-400 uppercase font-mono">Preserved Evidence Items</div>
              <div className="text-2xl font-bold text-emerald-400 mt-1">{statusData?.total_evidence_items ?? caseEvidence.length}</div>
              <div className="text-xs text-slate-500 mt-1">Cryptographically hashed (SHA-256)</div>
            </div>
            <div className="p-4 rounded-lg bg-slate-900/80 border border-slate-800">
              <div className="text-xs text-slate-400 uppercase font-mono">Unresolved Hypotheses</div>
              <div className="text-2xl font-bold text-amber-400 mt-1">{statusData?.unresolved_hypotheses ?? caseHypotheses.length}</div>
              <div className="text-xs text-slate-500 mt-1">Requiring evidence evaluation</div>
            </div>
            <div className="p-4 rounded-lg bg-slate-900/80 border border-slate-800">
              <div className="text-xs text-slate-400 uppercase font-mono">Integrity Mismatches</div>
              <div className="text-2xl font-bold text-red-400 mt-1">{statusData?.integrity_mismatches ?? 0}</div>
              <div className="text-xs text-slate-500 mt-1">Tamper alerts (audit logged)</div>
            </div>
          </div>

          <div className="p-5 rounded-lg bg-slate-900/60 border border-slate-800">
            <h3 className="text-sm font-semibold text-slate-200 mb-3">Forensic Invariants & Security Baseline</h3>
            <ul className="text-xs text-slate-400 space-y-2 list-disc list-inside">
              <li>Original evidence artifacts are immutable once ingested; raw bytes are preserved with SHA-256 digests.</li>
              <li>Integrity verification failures are transparently recorded and never silently overwritten.</li>
              <li>Timeline analysis preserves 5 distinct timestamps (event, source, ingestion, import, processing) and explicit ambiguity flags.</li>
              <li>Hypotheses support competing claims, alternative benign explanations, and auditable status revisions.</li>
              <li>Multi-phase correlation seamlessly links Phase 267 telemetry, Phase 268 threat intelligence, and Phase 269 attack chains.</li>
            </ul>
          </div>
        </div>
      )}

      {/* Tab: Cases List */}
      {activeTab === 'cases' && (
        <div className="space-y-4">
          <div className="flex items-center space-x-3">
            <input
              type="text"
              placeholder="Search by case title or ID..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="px-3 py-2 bg-slate-900 border border-slate-800 rounded text-xs text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500 w-80"
            />
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="px-3 py-2 bg-slate-900 border border-slate-800 rounded text-xs text-white focus:outline-none focus:border-indigo-500"
            >
              <option value="">All Statuses</option>
              <option value="OPEN">OPEN</option>
              <option value="INVESTIGATING">INVESTIGATING</option>
              <option value="TRIAGE">TRIAGE</option>
              <option value="RESOLVED">RESOLVED</option>
              <option value="CLOSED">CLOSED</option>
            </select>
          </div>

          <div className="border border-slate-800 rounded-lg overflow-hidden">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-900/80 text-slate-400 font-mono uppercase border-b border-slate-800">
                <tr>
                  <th className="p-3">Case ID</th>
                  <th className="p-3">Title</th>
                  <th className="p-3">Priority</th>
                  <th className="p-3">Status</th>
                  <th className="p-3">Lead Owner</th>
                  <th className="p-3">Scope</th>
                  <th className="p-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {filteredCases.map((c) => (
                  <tr key={c.case_id} className="hover:bg-slate-900/50">
                    <td className="p-3 font-mono text-cyan-400">{c.case_id}</td>
                    <td className="p-3 font-medium text-white">{c.title}</td>
                    <td className="p-3">
                      <span className={`px-2 py-0.5 rounded text-xs font-semibold ${
                        c.priority === 'CRITICAL' ? 'bg-red-950 text-red-400 border border-red-800' :
                        c.priority === 'HIGH' ? 'bg-amber-950 text-amber-400 border border-amber-800' :
                        'bg-blue-950 text-blue-400 border border-blue-800'
                      }`}>
                        {c.priority}
                      </span>
                    </td>
                    <td className="p-3">
                      <span className="px-2 py-0.5 rounded text-xs bg-slate-800 text-slate-300 font-mono">
                        {c.status}
                      </span>
                    </td>
                    <td className="p-3 text-slate-400">{c.owner}</td>
                    <td className="p-3 font-mono text-slate-400">{c.authorized_scope}</td>
                    <td className="p-3 text-right">
                      <button
                        onClick={() => { selectCase(c); setActiveTab('workspace'); }}
                        className="px-2.5 py-1 rounded bg-indigo-950 hover:bg-indigo-900 text-indigo-300 border border-indigo-800 text-xs font-medium"
                      >
                        Open Workspace
                      </button>
                    </td>
                  </tr>
                ))}
                {filteredCases.length === 0 && (
                  <tr>
                    <td colSpan="7" className="p-6 text-center text-slate-500">
                      No investigation cases match the current filter.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab: Case Workspace */}
      {activeTab === 'workspace' && selectedCase && (
        <div className="space-y-6">
          {/* Case Header Card */}
          <div className="p-4 rounded-lg bg-slate-900 border border-slate-800 flex items-center justify-between">
            <div>
              <div className="flex items-center space-x-3">
                <h2 className="text-base font-bold text-white">{selectedCase.title}</h2>
                <span className="font-mono text-xs text-cyan-400">[{selectedCase.case_id}]</span>
                <span className="px-2 py-0.5 rounded text-xs font-semibold bg-indigo-950 text-indigo-400 border border-indigo-800">
                  {selectedCase.status}
                </span>
              </div>
              <p className="text-xs text-slate-400 mt-1">{selectedCase.description || 'Investigation into suspicious telemetry activity.'}</p>
            </div>
            <div className="flex space-x-2">
              <button
                onClick={() => handleGenerateReport('MARKDOWN')}
                className="px-3 py-1.5 rounded text-xs bg-emerald-950 hover:bg-emerald-900 text-emerald-300 border border-emerald-800 font-medium"
              >
                Export Report
              </button>
            </div>
          </div>

          {/* Sub Navigation */}
          <div className="flex border-b border-slate-800 space-x-4">
            {['summary', 'evidence', 'timeline', 'hypotheses', 'custody'].map((sub) => (
              <button
                key={sub}
                onClick={() => setCaseSubTab(sub)}
                className={`pb-2 text-xs font-semibold uppercase tracking-wider ${
                  caseSubTab === sub ? 'text-indigo-400 border-b-2 border-indigo-500' : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                {sub}
              </button>
            ))}
          </div>

          {/* Workspace Subtabs */}
          {caseSubTab === 'summary' && (
            <div className="grid grid-cols-2 gap-4 text-xs">
              <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 space-y-2">
                <div className="font-semibold text-slate-300">Case Metadata</div>
                <div className="text-slate-400"><span className="text-slate-500">Lead Investigator:</span> {selectedCase.owner}</div>
                <div className="text-slate-400"><span className="text-slate-500">Authorized Scope:</span> {selectedCase.authorized_scope}</div>
                <div className="text-slate-400"><span className="text-slate-500">Priority:</span> {selectedCase.priority}</div>
                <div className="text-slate-400"><span className="text-slate-500">Linked Assets:</span> {selectedCase.linked_asset_ids?.join(', ') || 'srv-prod-auth-01'}</div>
                <div className="text-slate-400"><span className="text-slate-500">Linked Identities:</span> {selectedCase.linked_identity_ids?.join(', ') || 'user-alice'}</div>
              </div>
              <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 space-y-2">
                <div className="font-semibold text-slate-300">Known Limitations & Outstanding Questions</div>
                <ul className="list-disc list-inside text-slate-400 space-y-1">
                  {selectedCase.known_limitations?.map((l, i) => <li key={i}>{l}</li>) || <li>Local-first telemetry boundaries apply.</li>}
                  {selectedCase.unanswered_questions?.map((q, i) => <li key={i}>{q}</li>) || <li>Awaiting confirmation on secondary log sources.</li>}
                </ul>
              </div>
            </div>
          )}

          {caseSubTab === 'evidence' && (
            <div className="border border-slate-800 rounded-lg overflow-hidden text-xs">
              <table className="w-full text-left">
                <thead className="bg-slate-900 text-slate-400 font-mono uppercase">
                  <tr>
                    <th className="p-3">Evidence ID</th>
                    <th className="p-3">Format</th>
                    <th className="p-3">Size</th>
                    <th className="p-3">Digest (SHA-256)</th>
                    <th className="p-3">Integrity</th>
                    <th className="p-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {caseEvidence.map((e) => (
                    <tr key={e.evidence_id} className="hover:bg-slate-900/40">
                      <td className="p-3 font-mono text-cyan-400">{e.evidence_id}</td>
                      <td className="p-3">{e.evidence_format}</td>
                      <td className="p-3">{e.size_bytes} B</td>
                      <td className="p-3 font-mono text-slate-500">{e.calculated_digest.slice(0, 16)}...</td>
                      <td className="p-3">
                        <span className={`px-2 py-0.5 rounded text-xs font-semibold ${
                          e.integrity_status === 'VERIFIED_MATCH' ? 'bg-emerald-950 text-emerald-400' :
                          e.integrity_status === 'MISMATCH' ? 'bg-red-950 text-red-400' :
                          'bg-slate-800 text-slate-400'
                        }`}>
                          {e.integrity_status}
                        </span>
                      </td>
                      <td className="p-3 text-right space-x-2">
                        <button
                          onClick={() => handleVerify(e.evidence_id)}
                          className="px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs"
                        >
                          Verify Digest
                        </button>
                        <button
                          onClick={() => { setSelectedEvidence(e); handleFetchCustody(e.evidence_id); }}
                          className="px-2 py-1 rounded bg-indigo-950 hover:bg-indigo-900 text-indigo-300 text-xs"
                        >
                          View Custody
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {caseSubTab === 'timeline' && (
            <div className="space-y-3">
              {caseTimeline.map((t, idx) => (
                <div key={idx} className="p-3 rounded-lg bg-slate-900/60 border border-slate-800 flex items-start justify-between text-xs">
                  <div>
                    <div className="flex items-center space-x-2">
                      <span className="font-mono text-slate-400">
                        {t.event_occurrence_time ? new Date(t.event_occurrence_time * 1000).toISOString() : 'UNKNOWN'}
                      </span>
                      {t.is_temporally_ambiguous && (
                        <span className="px-1.5 py-0.5 rounded text-xs font-semibold bg-amber-950 text-amber-400 border border-amber-800">
                          Ambiguous Ordering
                        </span>
                      )}
                      {t.clock_skew_seconds > 0 && (
                        <span className="text-slate-500">Skew: {t.clock_skew_seconds.toFixed(1)}s</span>
                      )}
                    </div>
                    <div className="font-semibold text-white mt-1">{t.title}</div>
                    <div className="text-slate-400">{t.description}</div>
                  </div>
                  <span className="font-mono text-slate-500">{t.source_provenance}</span>
                </div>
              ))}
            </div>
          )}

          {caseSubTab === 'hypotheses' && (
            <div className="space-y-4">
              {caseHypotheses.map((h) => (
                <div key={h.hypothesis_id} className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 text-xs space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-white text-sm">{h.claim}</span>
                    <span className="px-2 py-0.5 rounded font-mono font-semibold bg-slate-800 text-indigo-400">
                      {h.status}
                    </span>
                  </div>
                  <div className="text-slate-400">
                    <span className="font-semibold text-slate-300">Confidence:</span> {h.confidence} — {h.confidence_rationale || 'Evaluation in progress.'}
                  </div>
                  {h.alternative_explanations?.length > 0 && (
                    <div className="text-slate-400">
                      <span className="font-semibold text-slate-300">Alternative Explanations:</span> {h.alternative_explanations.join('; ')}
                    </div>
                  )}
                  <div className="text-slate-500 font-mono">
                    Supporting: {h.supporting_evidence_ids?.length || 0} items | Contradicting: {h.contradicting_evidence_ids?.length || 0} items
                  </div>
                </div>
              ))}
            </div>
          )}

          {caseSubTab === 'custody' && (
            <div className="border border-slate-800 rounded-lg overflow-hidden text-xs">
              <table className="w-full text-left">
                <thead className="bg-slate-900 text-slate-400 font-mono uppercase">
                  <tr>
                    <th className="p-3">UTC Timestamp</th>
                    <th className="p-3">Evidence ID</th>
                    <th className="p-3">Event Type</th>
                    <th className="p-3">Actor</th>
                    <th className="p-3">Chained Digest</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {caseCustody.map((c, i) => (
                    <tr key={i} className="hover:bg-slate-900/40">
                      <td className="p-3 font-mono text-slate-400">{new Date(c.timestamp * 1000).toISOString()}</td>
                      <td className="p-3 font-mono text-cyan-400">{c.evidence_id}</td>
                      <td className="p-3 font-semibold text-indigo-400">{c.event_type}</td>
                      <td className="p-3 text-slate-300">{c.actor}</td>
                      <td className="p-3 font-mono text-slate-500">{c.current_digest.slice(0, 12)}...</td>
                    </tr>
                  ))}
                  {caseCustody.length === 0 && (
                    <tr>
                      <td colSpan="5" className="p-4 text-center text-slate-500">
                        Select an evidence item to load its chain of custody log.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* Tab: Evidence Browser */}
      {activeTab === 'evidence' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-white">Preserved Evidence Artifacts</h3>
          </div>
          <div className="border border-slate-800 rounded-lg overflow-hidden text-xs">
            <table className="w-full text-left">
              <thead className="bg-slate-900 text-slate-400 font-mono uppercase">
                <tr>
                  <th className="p-3">Evidence ID</th>
                  <th className="p-3">Type</th>
                  <th className="p-3">Format</th>
                  <th className="p-3">Size</th>
                  <th className="p-3">Recorded SHA-256 Digest</th>
                  <th className="p-3">Status</th>
                  <th className="p-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {caseEvidence.map((e) => (
                  <tr key={e.evidence_id} className="hover:bg-slate-900/40">
                    <td className="p-3 font-mono text-cyan-400">{e.evidence_id}</td>
                    <td className="p-3">{e.evidence_type}</td>
                    <td className="p-3">{e.evidence_format}</td>
                    <td className="p-3">{e.size_bytes} B</td>
                    <td className="p-3 font-mono text-slate-500">{e.calculated_digest}</td>
                    <td className="p-3">
                      <span className={`px-2 py-0.5 rounded text-xs font-semibold ${
                        e.integrity_status === 'VERIFIED_MATCH' ? 'bg-emerald-950 text-emerald-400' :
                        e.integrity_status === 'MISMATCH' ? 'bg-red-950 text-red-400' :
                        'bg-slate-800 text-slate-400'
                      }`}>
                        {e.integrity_status}
                      </span>
                    </td>
                    <td className="p-3 text-right">
                      <button
                        onClick={() => handleVerify(e.evidence_id)}
                        className="px-2.5 py-1 rounded bg-indigo-950 hover:bg-indigo-900 text-indigo-300 text-xs"
                      >
                        Verify
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab: Timeline Explorer */}
      {activeTab === 'timeline' && (
        <div className="space-y-4">
          <h3 className="text-sm font-semibold text-white">Forensic Timeline Synthesis</h3>
          <div className="space-y-2">
            {caseTimeline.map((t, i) => (
              <div key={i} className="p-3 rounded-lg bg-slate-900/60 border border-slate-800 flex items-center justify-between text-xs">
                <div>
                  <span className="font-mono text-slate-400 mr-3">
                    {t.event_occurrence_time ? new Date(t.event_occurrence_time * 1000).toISOString() : 'AMBIGUOUS'}
                  </span>
                  <span className="font-semibold text-white mr-2">{t.title}</span>
                  {t.is_temporally_ambiguous && (
                    <span className="px-1.5 py-0.5 rounded text-xs bg-amber-950 text-amber-400 border border-amber-800">
                      Ambiguous Ordering
                    </span>
                  )}
                </div>
                <span className="text-slate-500 font-mono">{t.source_provenance}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab: Hypothesis Review */}
      {activeTab === 'hypotheses' && (
        <div className="space-y-4">
          <h3 className="text-sm font-semibold text-white">Hypothesis Analysis & Competing Explanations</h3>
          <div className="space-y-3">
            {caseHypotheses.map((h) => (
              <div key={h.hypothesis_id} className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 text-xs space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-white text-sm">{h.claim}</span>
                  <span className="px-2.5 py-0.5 rounded font-mono font-semibold bg-indigo-950 text-indigo-400 border border-indigo-800">
                    {h.status}
                  </span>
                </div>
                <div className="text-slate-400">{h.confidence_rationale || 'Evaluation in progress.'}</div>
                {h.alternative_explanations?.length > 0 && (
                  <div className="text-slate-400">
                    <span className="font-semibold text-slate-300">Alternative Explanations:</span> {h.alternative_explanations.join('; ')}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab: Integrity & Custody */}
      {activeTab === 'integrity' && (
        <div className="space-y-4">
          <h3 className="text-sm font-semibold text-white">Cryptographic Content Integrity & Append-Only Custody</h3>
          {verifyResult && (
            <div className={`p-4 rounded-lg border text-xs ${
              verifyResult.status === 'VERIFIED_MATCH'
                ? 'bg-emerald-950/60 border-emerald-800 text-emerald-200'
                : 'bg-red-950/60 border-red-800 text-red-200'
            }`}>
              <div className="font-bold">Verification Result: {verifyResult.status}</div>
              <div className="mt-1 font-mono text-xs">Recorded: {verifyResult.recorded_digest}</div>
              <div className="font-mono text-xs">Computed: {verifyResult.computed_digest || 'NONE'}</div>
              <div className="mt-1">{verifyResult.message}</div>
            </div>
          )}
          <div className="p-4 rounded-lg bg-slate-900 border border-slate-800 text-xs text-slate-400">
            Click "Verify" on any evidence item in the workspace to test cryptographic consistency against the stored SHA-256 hash.
          </div>
        </div>
      )}

      {/* Tab: Report Generation */}
      {activeTab === 'reports' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-white">17-Section Forensic Report Generation</h3>
            <div className="flex items-center space-x-3">
              <label className="flex items-center space-x-2 text-xs text-slate-300">
                <input
                  type="checkbox"
                  checked={redactionEnabled}
                  onChange={(e) => setRedactionEnabled(e.target.checked)}
                  className="rounded bg-slate-800 border-slate-700"
                />
                <span>Enable Secret Redaction</span>
              </label>
              <button
                onClick={() => handleGenerateReport('MARKDOWN')}
                className="px-3 py-1.5 rounded text-xs bg-indigo-950 hover:bg-indigo-900 text-indigo-300 border border-indigo-800 font-medium"
              >
                Generate Markdown
              </button>
              <button
                onClick={() => handleGenerateReport('WORKBENCH_JSON')}
                className="px-3 py-1.5 rounded text-xs bg-slate-800 hover:bg-slate-700 text-slate-200 font-medium"
              >
                Generate JSON
              </button>
            </div>
          </div>

          {reportPreview && (
            <div className="p-4 rounded-lg bg-slate-900 border border-slate-800 overflow-x-auto text-xs font-mono text-slate-300 whitespace-pre-wrap max-h-96">
              {reportPreview.content || JSON.stringify(reportPreview.data, null, 2)}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
