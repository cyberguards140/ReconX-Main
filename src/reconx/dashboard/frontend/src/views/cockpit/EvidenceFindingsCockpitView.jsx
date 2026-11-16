import React, { useState, useEffect } from 'react';

export default function EvidenceFindingsCockpitView({ currentTarget }) {
  const [activeSubTab, setActiveSubTab] = useState('overview');
  const [findings, setFindings] = useState([]);
  const [selectedFinding, setSelectedFinding] = useState(null);
  const [graphData, setGraphData] = useState(null);
  const [mermaidGraph, setMermaidGraph] = useState('');
  const [validationReport, setValidationReport] = useState(null);
  const [duplicateMatches, setDuplicateMatches] = useState([]);
  const [duplicateGroups, setDuplicateGroups] = useState([]);
  const [historyRecords, setHistoryRecords] = useState([]);
  const [reportMarkdown, setReportMarkdown] = useState('');
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState(null);

  // Filters
  const [searchFilter, setSearchFilter] = useState('');
  const [stateFilter, setStateFilter] = useState('ALL');
  const [typeFilter, setTypeFilter] = useState('ALL');

  // Transition modal state
  const [showTransitionModal, setShowTransitionModal] = useState(false);
  const [targetState, setTargetState] = useState('SUPPORTED');
  const [transitionReason, setTransitionReason] = useState('');

  useEffect(() => {
    fetchFindings();
    fetchDuplicateGroups();
  }, []);

  const fetchFindings = async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await fetch('/api/v1/findings');
      if (res.ok) {
        const data = await res.json();
        setFindings(data || []);
        if (data && data.length > 0 && !selectedFinding) {
          fetchFindingDetails(data[0].finding_id);
        }
      }
    } catch (e) {
      console.warn("Could not fetch findings:", e);
    } finally {
      setLoading(false);
    }
  };

  const fetchDuplicateGroups = async () => {
    try {
      const res = await fetch('/api/v1/findings/duplicates');
      if (res.ok) {
        const data = await res.json();
        setDuplicateGroups(data || []);
      }
    } catch (e) {
      console.warn("Could not fetch duplicate groups:", e);
    }
  };

  const fetchFindingDetails = async (findingId) => {
    if (!findingId) return;
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await fetch(`/api/v1/findings/${findingId}`);
      if (res.ok) {
        const data = await res.json();
        setSelectedFinding(data);
        fetchGraph(findingId);
        fetchValidation(findingId);
        fetchHistory(findingId);
        fetchFindingDuplicates(findingId);
        fetchReportMarkdown(findingId);
      } else {
        setErrorMsg(`Failed to load finding '${findingId}'`);
      }
    } catch (e) {
      setErrorMsg(`Network error loading finding: ${e.message}`);
    } finally {
      setLoading(false);
    }
  };

  const fetchGraph = async (findingId) => {
    try {
      const res = await fetch(`/api/v1/findings/${findingId}/graph`);
      if (res.ok) {
        const g = await res.json();
        setGraphData(g);
      }
      const mRes = await fetch(`/api/v1/findings/${findingId}/graph?format=mermaid`);
      if (mRes.ok) {
        const text = await mRes.text();
        setMermaidGraph(text);
      }
    } catch (e) {
      console.warn("Could not load graph:", e);
    }
  };

  const fetchValidation = async (findingId) => {
    try {
      const res = await fetch(`/api/v1/findings/${findingId}/validation`);
      if (res.ok) {
        const v = await res.json();
        setValidationReport(v);
      }
    } catch (e) {
      console.warn("Could not load validation:", e);
    }
  };

  const fetchHistory = async (findingId) => {
    try {
      const res = await fetch(`/api/v1/findings/${findingId}/history`);
      if (res.ok) {
        const h = await res.json();
        setHistoryRecords(h || []);
      }
    } catch (e) {
      console.warn("Could not load history:", e);
    }
  };

  const fetchFindingDuplicates = async (findingId) => {
    try {
      const res = await fetch(`/api/v1/findings/${findingId}/duplicates`);
      if (res.ok) {
        const d = await res.json();
        setDuplicateMatches(d || []);
      }
    } catch (e) {
      console.warn("Could not load duplicates:", e);
    }
  };

  const fetchReportMarkdown = async (findingId) => {
    try {
      const res = await fetch(`/api/v1/findings/${findingId}/report?format=markdown`);
      if (res.ok) {
        const text = await res.text();
        setReportMarkdown(text);
      }
    } catch (e) {
      console.warn("Could not load report markdown:", e);
    }
  };

  const handleStateTransition = async () => {
    if (!selectedFinding) return;
    try {
      const res = await fetch(`/api/v1/findings/${selectedFinding.finding_id}/transition`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          to_state: targetState,
          actor: 'RESEARCHER',
          actor_type: 'HUMAN_EXPERT',
          reason: transitionReason || 'Manual researcher transition via Cockpit UI',
        }),
      });
      if (res.ok) {
        const updated = await res.json();
        setSelectedFinding(updated);
        setShowTransitionModal(false);
        setTransitionReason('');
        fetchFindings();
        fetchHistory(selectedFinding.finding_id);
      } else {
        const err = await res.json();
        alert(`Transition failed: ${err.detail || 'Invalid transition'}`);
      }
    } catch (e) {
      alert(`Error during transition: ${e.message}`);
    }
  };

  const handleReopen = async () => {
    if (!selectedFinding) return;
    const reason = prompt("Enter reason for reopening finding:", "New evidence discovered during verification");
    if (!reason) return;
    try {
      const res = await fetch(`/api/v1/findings/${selectedFinding.finding_id}/reopen`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          actor: 'RESEARCHER',
          actor_type: 'HUMAN_EXPERT',
          reason: reason,
        }),
      });
      if (res.ok) {
        const updated = await res.json();
        setSelectedFinding(updated);
        fetchFindings();
        fetchHistory(selectedFinding.finding_id);
      } else {
        const err = await res.json();
        alert(`Reopen failed: ${err.detail}`);
      }
    } catch (e) {
      alert(`Error reopening finding: ${e.message}`);
    }
  };

  const handleMarkStale = async () => {
    if (!selectedFinding) return;
    const reason = prompt("Enter reason for marking finding stale:", "Endpoint behavior changed in recent build");
    if (!reason) return;
    try {
      const res = await fetch(`/api/v1/findings/${selectedFinding.finding_id}/stale`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          actor: 'RESEARCHER',
          actor_type: 'HUMAN_EXPERT',
          reason: reason,
        }),
      });
      if (res.ok) {
        const updated = await res.json();
        setSelectedFinding(updated);
        fetchFindings();
        fetchHistory(selectedFinding.finding_id);
      } else {
        const err = await res.json();
        alert(`Mark stale failed: ${err.detail}`);
      }
    } catch (e) {
      alert(`Error marking stale: ${e.message}`);
    }
  };

  const getStateBadgeClass = (state) => {
    switch (state) {
      case 'VALIDATED':
        return 'bg-emerald-950/80 text-emerald-300 border-emerald-500/50';
      case 'SUPPORTED':
        return 'bg-cyan-950/80 text-cyan-300 border-cyan-500/50';
      case 'CANDIDATE':
        return 'bg-blue-950/80 text-blue-300 border-blue-500/50';
      case 'VALIDATION_REQUIRED':
        return 'bg-amber-950/80 text-amber-300 border-amber-500/50';
      case 'CONTRADICTED':
      case 'REJECTED':
        return 'bg-rose-950/80 text-rose-300 border-rose-500/50';
      case 'DUPLICATE':
        return 'bg-purple-950/80 text-purple-300 border-purple-500/50';
      case 'STALE':
        return 'bg-zinc-800 text-zinc-400 border-zinc-600';
      case 'INCONCLUSIVE':
      default:
        return 'bg-yellow-950/80 text-yellow-300 border-yellow-500/50';
    }
  };

  const filteredFindings = findings.filter(f => {
    if (stateFilter !== 'ALL' && f.state !== stateFilter) return false;
    if (typeFilter !== 'ALL' && f.finding_type !== typeFilter) return false;
    if (searchFilter) {
      const q = searchFilter.toLowerCase();
      const matchTitle = f.title?.toLowerCase().includes(q);
      const matchTarget = f.location?.target?.toLowerCase().includes(q);
      const matchPath = f.location?.path?.toLowerCase().includes(q);
      const matchId = f.finding_id?.toLowerCase().includes(q);
      if (!matchTitle && !matchTarget && !matchPath && !matchId) return false;
    }
    return true;
  });

  return (
    <div className="flex flex-col space-y-4 p-4 text-xs font-mono bg-zinc-950 text-zinc-100 min-h-screen">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center pb-4 border-b border-zinc-800 gap-2">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2 py-0.5 text-[10px] bg-cyan-950 text-cyan-400 border border-cyan-800 rounded font-semibold tracking-wider">
              PHASE 198
            </span>
            <h1 className="text-lg font-bold text-zinc-100">
              Evidence-Backed Finding Construction & Duplicate Intelligence
            </h1>
          </div>
          <p className="text-zinc-400 text-[11px] mt-1">
            Deterministic aggregation layer transforming multi-detector correlated observations into traceable, evidence-backed security findings with non-destructive deduplication.
          </p>
        </div>
        <div className="flex items-center space-x-2">
          <button
            onClick={() => { fetchFindings(); fetchDuplicateGroups(); }}
            className="px-3 py-1 bg-zinc-800 hover:bg-zinc-700 text-zinc-200 rounded border border-zinc-700 text-xs transition"
          >
            Refresh Findings
          </button>
        </div>
      </div>

      {/* Main Layout: Master-Detail Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        {/* Left Column: Finding List & Filters (5 cols) */}
        <div className="lg:col-span-4 flex flex-col space-y-3 bg-zinc-900/60 p-3 rounded-lg border border-zinc-800/80">
          <div className="flex justify-between items-center pb-2 border-b border-zinc-800">
            <span className="font-semibold text-zinc-200 uppercase tracking-wider text-[11px]">
              Findings Registry ({filteredFindings.length})
            </span>
            <span className="text-[10px] text-zinc-400">
              Total: {findings.length}
            </span>
          </div>

          {/* Search Box */}
          <input
            type="text"
            placeholder="Search ID, title, target, path..."
            value={searchFilter}
            onChange={(e) => setSearchFilter(e.target.value)}
            className="w-full px-2 py-1.5 bg-zinc-950 border border-zinc-700 rounded text-xs text-zinc-200 placeholder-zinc-500 focus:outline-none focus:border-cyan-500"
          />

          {/* State Filter Buttons */}
          <div className="flex flex-wrap gap-1">
            {['ALL', 'CANDIDATE', 'SUPPORTED', 'VALIDATION_REQUIRED', 'VALIDATED', 'CONTRADICTED', 'REJECTED', 'DUPLICATE', 'STALE'].map(st => (
              <button
                key={st}
                onClick={() => setStateFilter(st)}
                className={`px-1.5 py-0.5 text-[9px] rounded border transition ${
                  stateFilter === st
                    ? 'bg-cyan-900/80 border-cyan-500 text-cyan-200'
                    : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:border-zinc-700'
                }`}
              >
                {st}
              </button>
            ))}
          </div>

          {/* Findings Scroll List */}
          <div className="flex flex-col space-y-2 overflow-y-auto max-h-[calc(100vh-280px)] pr-1">
            {loading && findings.length === 0 ? (
              <div className="text-zinc-500 text-center py-6">Loading findings...</div>
            ) : filteredFindings.length === 0 ? (
              <div className="text-zinc-500 text-center py-6">No matching findings found.</div>
            ) : (
              filteredFindings.map((f) => {
                const isSelected = selectedFinding?.finding_id === f.finding_id;
                return (
                  <div
                    key={f.finding_id}
                    onClick={() => fetchFindingDetails(f.finding_id)}
                    className={`p-2.5 rounded border cursor-pointer transition ${
                      isSelected
                        ? 'bg-zinc-800/90 border-cyan-500/80 shadow-md'
                        : 'bg-zinc-950/60 border-zinc-800 hover:border-zinc-700 hover:bg-zinc-900/40'
                    }`}
                  >
                    <div className="flex justify-between items-start gap-1">
                      <span className="font-semibold text-zinc-200 text-xs truncate max-w-[200px]" title={f.title}>
                        {f.title || f.finding_id}
                      </span>
                      <span className={`px-1.5 py-0.5 text-[9px] rounded border font-mono ${getStateBadgeClass(f.state)}`}>
                        {f.state}
                      </span>
                    </div>

                    <div className="flex items-center space-x-2 text-[10px] text-zinc-400 mt-1">
                      <span className="text-cyan-400 font-semibold">{f.finding_type}</span>
                      <span>•</span>
                      <span className="text-zinc-400 truncate max-w-[140px]" title={f.location?.path}>
                        {f.location?.method} {f.location?.path || '/'}
                      </span>
                    </div>

                    <div className="flex justify-between items-center text-[9px] text-zinc-500 mt-2 pt-1 border-t border-zinc-800/60">
                      <span>Ev: {f.support_summary?.supporting_evidence_count ?? f.evidence_ids?.length ?? 0}</span>
                      <span>Dets: {f.support_summary?.trigger_count ?? f.detector_execution_ids?.length ?? 0}</span>
                      <span>Sources: {f.support_summary?.independent_source_count ?? 1}</span>
                      <span className="text-zinc-400">{f.finding_id.substring(0, 8)}...</span>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Right Column: Detailed Finding Inspector (8 cols) */}
        <div className="lg:col-span-8 flex flex-col space-y-3 bg-zinc-900/60 p-4 rounded-lg border border-zinc-800/80">
          {selectedFinding ? (
            <>
              {/* Finding Header Card */}
              <div className="p-3 bg-zinc-950/80 rounded border border-zinc-800 flex flex-col space-y-2">
                <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-2">
                  <div className="flex items-center space-x-2">
                    <span className={`px-2 py-0.5 text-[10px] rounded border font-mono font-bold ${getStateBadgeClass(selectedFinding.state)}`}>
                      {selectedFinding.state}
                    </span>
                    <span className="text-sm font-bold text-zinc-100">
                      {selectedFinding.title}
                    </span>
                  </div>

                  {/* Action Bar */}
                  <div className="flex items-center space-x-1.5">
                    <button
                      onClick={() => setShowTransitionModal(true)}
                      className="px-2 py-1 bg-cyan-950 text-cyan-300 border border-cyan-800 hover:bg-cyan-900 rounded text-[10px] transition"
                    >
                      Transition State
                    </button>
                    {(selectedFinding.state === 'REJECTED' || selectedFinding.state === 'CONTRADICTED' || selectedFinding.state === 'STALE') && (
                      <button
                        onClick={handleReopen}
                        className="px-2 py-1 bg-emerald-950 text-emerald-300 border border-emerald-800 hover:bg-emerald-900 rounded text-[10px] transition"
                      >
                        Reopen
                      </button>
                    )}
                    {selectedFinding.state !== 'STALE' && (
                      <button
                        onClick={handleMarkStale}
                        className="px-2 py-1 bg-zinc-800 text-zinc-300 border border-zinc-700 hover:bg-zinc-700 rounded text-[10px] transition"
                      >
                        Mark Stale
                      </button>
                    )}
                  </div>
                </div>

                <div className="text-[11px] text-zinc-300">
                  {selectedFinding.summary}
                </div>

                {/* Meta Attributes Bar */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-2 pt-2 border-t border-zinc-800/80 text-[10px]">
                  <div>
                    <span className="text-zinc-500">Target: </span>
                    <span className="text-zinc-200 font-mono">{selectedFinding.location?.target || 'N/A'}</span>
                  </div>
                  <div>
                    <span className="text-zinc-500">Endpoint: </span>
                    <span className="text-zinc-200 font-mono">{selectedFinding.location?.method} {selectedFinding.location?.path || '/'}</span>
                  </div>
                  <div>
                    <span className="text-zinc-500">Finding Type: </span>
                    <span className="text-cyan-400 font-mono">{selectedFinding.finding_type}</span>
                  </div>
                  <div>
                    <span className="text-zinc-500">Fingerprint: </span>
                    <span className="text-zinc-400 font-mono" title={selectedFinding.fingerprint}>
                      {selectedFinding.fingerprint?.substring(0, 12)}...
                    </span>
                  </div>
                </div>
              </div>

              {/* Subtabs Navigation */}
              <div className="flex border-b border-zinc-800 space-x-1 overflow-x-auto text-[11px]">
                {[
                  { id: 'overview', label: 'Support & Overview' },
                  { id: 'location', label: 'Location & Scope' },
                  { id: 'evidence', label: 'Observations & Evidence' },
                  { id: 'validation', label: 'Validation & Reproduction' },
                  { id: 'duplicates', label: `Duplicates (${duplicateMatches.length})` },
                  { id: 'history', label: `Audit Trail (${historyRecords.length})` },
                  { id: 'graph', label: 'Lineage Graph' },
                  { id: 'report', label: 'Report Artifact' },
                ].map(tab => (
                  <button
                    key={tab.id}
                    onClick={() => setActiveSubTab(tab.id)}
                    className={`px-3 py-1.5 font-medium rounded-t transition border-t border-l border-r ${
                      activeSubTab === tab.id
                        ? 'bg-zinc-900 border-zinc-700 text-cyan-400 font-semibold'
                        : 'border-transparent text-zinc-400 hover:text-zinc-200'
                    }`}
                  >
                    {tab.label}
                  </button>
                ))}
              </div>

              {/* Subtab 1: Support & Overview */}
              {activeSubTab === 'overview' && (
                <div className="flex flex-col space-y-3">
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
                    <div className="p-3 bg-zinc-950 rounded border border-zinc-800 flex flex-col">
                      <span className="text-[10px] text-zinc-500 uppercase">Detector Triggers</span>
                      <span className="text-lg font-bold text-zinc-100 mt-1">
                        {selectedFinding.support_summary?.trigger_count ?? selectedFinding.detector_execution_ids?.length ?? 0}
                      </span>
                      <span className="text-[9px] text-zinc-500">Independent executions</span>
                    </div>

                    <div className="p-3 bg-zinc-950 rounded border border-zinc-800 flex flex-col">
                      <span className="text-[10px] text-zinc-500 uppercase">Supporting Evidence</span>
                      <span className="text-lg font-bold text-cyan-400 mt-1">
                        {selectedFinding.support_summary?.supporting_evidence_count ?? selectedFinding.evidence_ids?.length ?? 0}
                      </span>
                      <span className="text-[9px] text-zinc-500">Verified evidence artifacts</span>
                    </div>

                    <div className="p-3 bg-zinc-950 rounded border border-zinc-800 flex flex-col">
                      <span className="text-[10px] text-zinc-500 uppercase">Contradictions</span>
                      <span className={`text-lg font-bold mt-1 ${
                        (selectedFinding.support_summary?.contradiction_count ?? 0) > 0 ? 'text-rose-400' : 'text-zinc-400'
                      }`}>
                        {selectedFinding.support_summary?.contradiction_count ?? 0}
                      </span>
                      <span className="text-[9px] text-zinc-500">Conflicting signals</span>
                    </div>

                    <div className="p-3 bg-zinc-950 rounded border border-zinc-800 flex flex-col">
                      <span className="text-[10px] text-zinc-500 uppercase">Independent Sources</span>
                      <span className="text-lg font-bold text-emerald-400 mt-1">
                        {selectedFinding.support_summary?.independent_source_count ?? 1}
                      </span>
                      <span className="text-[9px] text-zinc-500">Distinct detectors/tools</span>
                    </div>
                  </div>

                  {/* Fact-based support narrative */}
                  <div className="p-3 bg-zinc-950 rounded border border-zinc-800 flex flex-col space-y-1">
                    <span className="text-[10px] font-semibold text-zinc-400 uppercase">Factual Support Narrative</span>
                    <p className="text-zinc-300 text-xs leading-relaxed">
                      {selectedFinding.support_summary?.factual_summary || 'Evidence directly linked from underlying detector correlation.'}
                    </p>
                  </div>

                  {/* Limitations and Uncertainty */}
                  <div className="p-3 bg-zinc-950 rounded border border-amber-900/40 flex flex-col space-y-1">
                    <span className="text-[10px] font-semibold text-amber-400 uppercase">Limitations & Uncertainty Scope</span>
                    <ul className="list-disc pl-4 space-y-1 text-zinc-400 text-[11px]">
                      {(selectedFinding.limitations && selectedFinding.limitations.length > 0) ? (
                        selectedFinding.limitations.map((lim, idx) => (
                          <li key={idx}>{lim}</li>
                        ))
                      ) : (
                        <li>Automated trigger requires manual or orchestrated validation before production confirmation.</li>
                      )}
                    </ul>
                  </div>
                </div>
              )}

              {/* Subtab 2: Location & Scope */}
              {activeSubTab === 'location' && (
                <div className="p-3 bg-zinc-950 rounded border border-zinc-800 flex flex-col space-y-3">
                  <div className="text-xs font-semibold text-zinc-300 border-b border-zinc-800 pb-1">
                    Target Surface Location
                  </div>
                  <div className="grid grid-cols-2 gap-3 text-xs">
                    <div>
                      <span className="text-zinc-500">Target Host / Identifier:</span>
                      <div className="text-zinc-200 font-mono mt-0.5">{selectedFinding.location?.target || 'None'}</div>
                    </div>
                    <div>
                      <span className="text-zinc-500">Scheme & Port:</span>
                      <div className="text-zinc-200 font-mono mt-0.5">{selectedFinding.location?.scheme || 'https'} : {selectedFinding.location?.port || 443}</div>
                    </div>
                    <div>
                      <span className="text-zinc-500">HTTP Method:</span>
                      <div className="text-zinc-200 font-mono mt-0.5">{selectedFinding.location?.method || 'GET'}</div>
                    </div>
                    <div>
                      <span className="text-zinc-500">Endpoint Path:</span>
                      <div className="text-zinc-200 font-mono mt-0.5">{selectedFinding.location?.path || '/'}</div>
                    </div>
                    <div>
                      <span className="text-zinc-500">Target Parameter:</span>
                      <div className="text-zinc-200 font-mono mt-0.5">{selectedFinding.location?.parameter || '(None / Header / Path)'}</div>
                    </div>
                    <div>
                      <span className="text-zinc-500">Normalized URL:</span>
                      <div className="text-zinc-200 font-mono mt-0.5 truncate">{selectedFinding.location?.normalized_url || 'N/A'}</div>
                    </div>
                  </div>
                </div>
              )}

              {/* Subtab 3: Observations & Evidence */}
              {activeSubTab === 'evidence' && (
                <div className="flex flex-col space-y-3">
                  <div className="p-3 bg-zinc-950 rounded border border-zinc-800 flex flex-col space-y-2">
                    <span className="text-xs font-semibold text-zinc-300">Underlying Evidence References</span>
                    <div className="flex flex-wrap gap-1.5">
                      {selectedFinding.evidence_ids?.map((evId, idx) => (
                        <span key={idx} className="px-2 py-0.5 bg-zinc-900 border border-zinc-700 text-cyan-300 rounded font-mono text-[10px]">
                          {evId}
                        </span>
                      ))}
                    </div>
                  </div>

                  <div className="p-3 bg-zinc-950 rounded border border-zinc-800 flex flex-col space-y-2">
                    <span className="text-xs font-semibold text-zinc-300">Underlying Detector Executions</span>
                    <div className="flex flex-wrap gap-1.5">
                      {selectedFinding.detector_execution_ids?.map((detId, idx) => (
                        <span key={idx} className="px-2 py-0.5 bg-zinc-900 border border-zinc-700 text-purple-300 rounded font-mono text-[10px]">
                          {detId}
                        </span>
                      ))}
                    </div>
                  </div>

                  <div className="p-3 bg-zinc-950 rounded border border-zinc-800 flex flex-col space-y-2">
                    <span className="text-xs font-semibold text-zinc-300">Correlation References</span>
                    <div className="flex flex-wrap gap-1.5">
                      {selectedFinding.correlation_ids?.map((cId, idx) => (
                        <span key={idx} className="px-2 py-0.5 bg-zinc-900 border border-zinc-700 text-emerald-300 rounded font-mono text-[10px]">
                          {cId}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              )}

              {/* Subtab 4: Validation & Reproduction */}
              {activeSubTab === 'validation' && (
                <div className="flex flex-col space-y-3">
                  <div className="p-3 bg-zinc-950 rounded border border-zinc-800 flex flex-col space-y-2">
                    <span className="text-xs font-semibold text-zinc-300">Reproduction Command / Payload Template</span>
                    <pre className="p-2 bg-zinc-900 text-emerald-400 rounded text-[11px] overflow-x-auto whitespace-pre-wrap border border-zinc-800">
                      {selectedFinding.reproduction_plan?.curl_template || '# No curl template defined.'}
                    </pre>
                  </div>

                  <div className="p-3 bg-zinc-950 rounded border border-zinc-800 flex flex-col space-y-2">
                    <span className="text-xs font-semibold text-zinc-300">Preconditions & Expected Behavior</span>
                    <ul className="list-disc pl-4 space-y-1 text-zinc-300 text-xs">
                      {selectedFinding.reproduction_plan?.preconditions?.map((pc, idx) => (
                        <li key={idx}>{pc}</li>
                      )) || <li>Standard authorized research cockpit authentication token.</li>}
                    </ul>
                  </div>

                  {validationReport && (
                    <div className="p-3 bg-zinc-950 rounded border border-zinc-800 flex flex-col space-y-2">
                      <div className="flex justify-between items-center">
                        <span className="text-xs font-semibold text-zinc-300">Integrity Validation Audit</span>
                        <span className={`px-2 py-0.5 text-[9px] rounded font-mono ${
                          validationReport.is_valid ? 'bg-emerald-950 text-emerald-300 border border-emerald-700' : 'bg-rose-950 text-rose-300 border border-rose-700'
                        }`}>
                          {validationReport.is_valid ? 'VALIDATED' : 'INTEGRITY ISSUES'}
                        </span>
                      </div>
                      <div className="text-[10px] text-zinc-400">
                        Total Checks: {validationReport.total_checks} | Passed: {validationReport.passed_checks} | Failed: {validationReport.failed_checks}
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* Subtab 5: Duplicates & Duplicate Intelligence */}
              {activeSubTab === 'duplicates' && (
                <div className="flex flex-col space-y-3">
                  <div className="p-3 bg-zinc-950 rounded border border-zinc-800 flex flex-col space-y-2">
                    <div className="flex justify-between items-center border-b border-zinc-800 pb-1">
                      <span className="text-xs font-semibold text-zinc-300">Non-Destructive Duplicate Matches</span>
                      <span className="text-[10px] text-zinc-500">Policy: Original findings preserved on merge</span>
                    </div>

                    {duplicateMatches.length === 0 ? (
                      <div className="text-zinc-500 py-3 text-center">No duplicate findings identified for this finding.</div>
                    ) : (
                      duplicateMatches.map((m, idx) => (
                        <div key={idx} className="p-2 bg-zinc-900/60 rounded border border-zinc-800 flex justify-between items-center text-xs">
                          <div className="flex flex-col">
                            <span className="font-semibold text-zinc-200">{m.duplicate_finding_id}</span>
                            <span className="text-[10px] text-zinc-400">{m.explanation}</span>
                          </div>
                          <div className="flex items-center space-x-2">
                            <span className="px-1.5 py-0.5 text-[9px] bg-purple-950 text-purple-300 border border-purple-800 rounded font-mono">
                              {m.match_type}
                            </span>
                            <span className="text-zinc-400 font-mono text-[10px]">
                              {(m.similarity_score * 100).toFixed(0)}%
                            </span>
                          </div>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}

              {/* Subtab 6: Audit Trail & State Transitions */}
              {activeSubTab === 'history' && (
                <div className="p-3 bg-zinc-950 rounded border border-zinc-800 flex flex-col space-y-2">
                  <span className="text-xs font-semibold text-zinc-300 border-b border-zinc-800 pb-1">
                    Lifecycle State Transitions & Audit Trail
                  </span>
                  {historyRecords.length === 0 ? (
                    <div className="text-zinc-500 py-3 text-center">No transition records found.</div>
                  ) : (
                    <div className="flex flex-col space-y-2">
                      {historyRecords.map((rec, idx) => (
                        <div key={idx} className="p-2 bg-zinc-900/70 rounded border border-zinc-800 text-xs flex flex-col space-y-1">
                          <div className="flex justify-between items-center">
                            <div className="flex items-center space-x-1.5">
                              <span className="font-mono text-zinc-400">{rec.from_state || 'START'}</span>
                              <span className="text-zinc-600">→</span>
                              <span className={`px-1.5 py-0.2 rounded font-mono text-[10px] ${getStateBadgeClass(rec.to_state)}`}>
                                {rec.to_state}
                              </span>
                            </div>
                            <span className="text-[10px] text-zinc-500 font-mono">{rec.timestamp}</span>
                          </div>
                          <div className="text-[11px] text-zinc-300">
                            Reason: {rec.reason || 'No reason provided.'}
                          </div>
                          <div className="text-[9px] text-zinc-500">
                            Actor: {rec.actor} ({rec.actor_type})
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* Subtab 7: Lineage Graph */}
              {activeSubTab === 'graph' && (
                <div className="p-3 bg-zinc-950 rounded border border-zinc-800 flex flex-col space-y-2">
                  <span className="text-xs font-semibold text-zinc-300">Provenance & Lineage Graph (Mermaid)</span>
                  <pre className="p-3 bg-zinc-900 text-cyan-300 rounded text-[11px] font-mono overflow-x-auto whitespace-pre border border-zinc-800">
                    {mermaidGraph || 'graph TD\n  Finding --> Correlation --> DetectorExecution --> Evidence'}
                  </pre>
                </div>
              )}

              {/* Subtab 8: Report Artifact */}
              {activeSubTab === 'report' && (
                <div className="p-3 bg-zinc-950 rounded border border-zinc-800 flex flex-col space-y-2">
                  <span className="text-xs font-semibold text-zinc-300">Evidence Finding Report Artifact (Markdown)</span>
                  <pre className="p-3 bg-zinc-900 text-zinc-200 rounded text-[11px] font-mono overflow-x-auto whitespace-pre-wrap border border-zinc-800 max-h-[400px]">
                    {reportMarkdown || '# Finding Report\nLoading...'}
                  </pre>
                </div>
              )}
            </>
          ) : (
            <div className="flex flex-col items-center justify-center p-12 text-zinc-500">
              <span>Select a finding from the left panel to inspect details and evidence.</span>
            </div>
          )}
        </div>
      </div>

      {/* State Transition Modal */}
      {showTransitionModal && (
        <div className="fixed inset-0 bg-black/75 flex items-center justify-center z-50 p-4">
          <div className="bg-zinc-900 border border-zinc-700 rounded-lg p-5 max-w-md w-full flex flex-col space-y-3 font-mono text-xs text-zinc-200">
            <h3 className="text-sm font-bold text-zinc-100 border-b border-zinc-800 pb-2">
              Transition Finding Lifecycle State
            </h3>
            <p className="text-[11px] text-zinc-400">
              Current State: <span className="text-cyan-400 font-bold">{selectedFinding?.state}</span>
            </p>

            <label className="text-[10px] text-zinc-400">Target State:</label>
            <select
              value={targetState}
              onChange={(e) => setTargetState(e.target.value)}
              className="bg-zinc-950 border border-zinc-700 rounded p-1.5 text-xs text-zinc-200 focus:outline-none"
            >
              {['CANDIDATE', 'SUPPORTED', 'VALIDATION_REQUIRED', 'VALIDATED', 'CONTRADICTED', 'REJECTED', 'DUPLICATE', 'INCONCLUSIVE', 'STALE'].map(st => (
                <option key={st} value={st}>{st}</option>
              ))}
            </select>

            <label className="text-[10px] text-zinc-400">Audit Reason:</label>
            <textarea
              rows={3}
              value={transitionReason}
              onChange={(e) => setTransitionReason(e.target.value)}
              placeholder="State reason for manual review or validation outcome..."
              className="bg-zinc-950 border border-zinc-700 rounded p-2 text-xs text-zinc-200 focus:outline-none"
            />

            <div className="flex justify-end space-x-2 pt-2 border-t border-zinc-800">
              <button
                onClick={() => setShowTransitionModal(false)}
                className="px-3 py-1.5 bg-zinc-800 text-zinc-300 rounded hover:bg-zinc-700"
              >
                Cancel
              </button>
              <button
                onClick={handleStateTransition}
                className="px-3 py-1.5 bg-cyan-700 text-white rounded hover:bg-cyan-600 font-semibold"
              >
                Confirm Transition
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
