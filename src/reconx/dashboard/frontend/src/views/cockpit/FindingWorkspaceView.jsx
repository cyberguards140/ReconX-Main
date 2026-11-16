import React, { useState, useEffect } from 'react';
import {
  Shield,
  Layers,
  GitBranch,
  Clock,
  CheckCircle2,
  AlertTriangle,
  FileText,
  Search,
  ChevronRight,
  ExternalLink,
  Share2,
  Download,
  Filter,
  RefreshCw,
  GitMerge,
  Sparkles,
} from 'lucide-react';
import { apiFetch } from '../../api/client';

export default function FindingWorkspaceView({ activeProject, onNavigate }) {
  const [findings, setFindings] = useState([]);
  const [selectedFinding, setSelectedFinding] = useState(null);
  const [activeTab, setActiveTab] = useState('overview');
  const [filterState, setFilterState] = useState('ALL');
  const [searchQuery, setSearchQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [historicalTimestamp, setHistoricalTimestamp] = useState(null);
  const [explanation, setExplanation] = useState(null);
  const [clusters, setClusters] = useState([]);

  const targetId = activeProject?.id || 'target_default';

  useEffect(() => {
    let isMounted = true;
    async function loadData() {
      setLoading(true);
      try {
        const res = await apiFetch(`/api/v1/findings/${targetId}`);
        if (res.ok && isMounted) {
          const data = await res.json();
          const items = data.findings || [];
          setFindings(items);
          if (items.length > 0 && !selectedFinding) {
            setSelectedFinding(items[0]);
          }
        }
        // Load clusters
        const cRes = await apiFetch(`/api/v1/findings/${targetId}/clusters`);
        if (cRes.ok && isMounted) {
          const cData = await cRes.json();
          setClusters(cData.clusters || []);
        }
      } catch (err) {
        console.error('Failed to load unified findings', err);
      } finally {
        if (isMounted) setLoading(false);
      }
    }
    loadData();
    return () => { isMounted = false; };
  }, [targetId]);

  // Load explanation when selected finding changes
  useEffect(() => {
    if (!selectedFinding) return;
    let isMounted = true;
    async function loadExplain() {
      try {
        const res = await apiFetch(`/api/v1/findings/${targetId}/${selectedFinding.finding_id}/explain`);
        if (res.ok && isMounted) {
          const data = await res.json();
          setExplanation(data);
        }
      } catch (err) {
        console.error('Failed to load explanation', err);
      }
    }
    loadExplain();
    return () => { isMounted = false; };
  }, [selectedFinding, targetId]);

  const filteredFindings = findings.filter(f => {
    if (filterState !== 'ALL' && f.state !== filterState) return false;
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      const matchTitle = f.title.toLowerCase().includes(q);
      const matchEndpoint = f.canonical_identity?.endpoint?.toLowerCase().includes(q);
      if (!matchTitle && !matchEndpoint) return false;
    }
    return true;
  });

  const handleExport = async (format) => {
    if (!selectedFinding) return;
    try {
      const res = await apiFetch(`/api/v1/findings/${targetId}/${selectedFinding.finding_id}/export?format=${format}`);
      if (res.ok) {
        const data = await res.json();
        const blob = new Blob([data.content], { type: 'text/plain;charset=utf-8' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${selectedFinding.finding_id}.${format === 'markdown' ? 'md' : format}`;
        a.click();
      }
    } catch (err) {
      console.error('Failed to export finding', err);
    }
  };

  return (
    <div className="flex h-full w-full bg-slate-950 text-slate-100 overflow-hidden font-sans">
      {/* Sidebar: Findings Master List */}
      <div className="w-80 border-r border-slate-800 flex flex-col bg-slate-900/60">
        <div className="p-4 border-b border-slate-800">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-semibold tracking-wider text-emerald-400">UNIFIED FINDINGS</span>
            <span className="text-xs bg-slate-800 px-2 py-0.5 rounded text-slate-400">Phase 160</span>
          </div>
          <div className="relative mb-2">
            <Search className="w-4 h-4 absolute left-2.5 top-2.5 text-slate-400" />
            <input
              type="text"
              placeholder="Search findings..."
              value={searchQuery}
              onChange={e => setSearchQuery(e.target.value)}
              className="w-full bg-slate-800/80 border border-slate-700 rounded pl-8 pr-3 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-emerald-500"
            />
          </div>
          <div className="flex gap-1 overflow-x-auto text-[11px]">
            {['ALL', 'CONFIRMED', 'CORROBORATED', 'SUPPORTED', 'REAPPEARED'].map(st => (
              <button
                key={st}
                onClick={() => setFilterState(st)}
                className={`px-2 py-1 rounded transition-colors ${
                  filterState === st ? 'bg-emerald-600 text-white font-medium' : 'bg-slate-800/50 text-slate-400 hover:bg-slate-800'
                }`}
              >
                {st}
              </button>
            ))}
          </div>
        </div>

        {/* Finding Items */}
        <div className="flex-1 overflow-y-auto divide-y divide-slate-800/50">
          {loading ? (
            <div className="p-6 text-center text-xs text-slate-500">Loading unified findings...</div>
          ) : filteredFindings.length === 0 ? (
            <div className="p-6 text-center text-xs text-slate-500">No findings match query</div>
          ) : (
            filteredFindings.map(f => (
              <div
                key={f.finding_id}
                onClick={() => setSelectedFinding(f)}
                className={`p-3.5 cursor-pointer transition-all ${
                  selectedFinding?.finding_id === f.finding_id
                    ? 'bg-slate-800/80 border-l-2 border-emerald-500'
                    : 'hover:bg-slate-800/30'
                }`}
              >
                <div className="flex items-center justify-between text-[11px] mb-1">
                  <span className="font-mono text-slate-400">{f.finding_id}</span>
                  <span className={`px-1.5 py-0.5 rounded font-medium text-[10px] ${
                    f.state === 'CONFIRMED' ? 'bg-emerald-500/20 text-emerald-300' :
                    f.state === 'CORROBORATED' ? 'bg-blue-500/20 text-blue-300' :
                    f.state === 'REAPPEARED' ? 'bg-rose-500/20 text-rose-300' :
                    'bg-amber-500/20 text-amber-300'
                  }`}>
                    {f.state}
                  </span>
                </div>
                <div className="font-medium text-xs text-slate-200 line-clamp-1 mb-1">{f.title}</div>
                <div className="flex items-center justify-between text-[11px] text-slate-400 font-mono">
                  <span>{f.canonical_identity?.endpoint}</span>
                  <span className="text-emerald-400 font-sans">{f.confidence?.overall_level}</span>
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Main Workspace: Unified Finding Inspector */}
      {selectedFinding ? (
        <div className="flex-1 flex flex-col overflow-hidden bg-slate-950">
          {/* Top Inspector Bar */}
          <div className="p-4 border-b border-slate-800 bg-slate-900/40 flex items-center justify-between">
            <div>
              <div className="flex items-center gap-2 mb-1">
                <h1 className="text-base font-semibold text-white">{selectedFinding.title}</h1>
                <span className="text-xs font-mono bg-slate-800 text-slate-300 px-2 py-0.5 rounded">
                  {selectedFinding.finding_id}
                </span>
                <span className="text-xs bg-rose-500/20 text-rose-300 px-2 py-0.5 rounded font-medium">
                  {selectedFinding.severity}
                </span>
              </div>
              <div className="text-xs text-slate-400 font-mono flex items-center gap-3">
                <span>{selectedFinding.canonical_identity?.http_method} {selectedFinding.canonical_identity?.endpoint}</span>
                <span>• Parameter: {selectedFinding.canonical_identity?.parameter || 'None'}</span>
                <span>• Classification: {selectedFinding.classification}</span>
              </div>
            </div>

            {/* Quick Actions & Export */}
            <div className="flex items-center gap-2">
              <button
                onClick={() => handleExport('markdown')}
                className="flex items-center gap-1.5 px-2.5 py-1.5 text-xs bg-slate-800 hover:bg-slate-700 text-slate-200 rounded border border-slate-700"
              >
                <Download className="w-3.5 h-3.5" /> Markdown
              </button>
              <button
                onClick={() => handleExport('json')}
                className="flex items-center gap-1.5 px-2.5 py-1.5 text-xs bg-slate-800 hover:bg-slate-700 text-slate-200 rounded border border-slate-700"
              >
                <Download className="w-3.5 h-3.5" /> JSON
              </button>
            </div>
          </div>

          {/* Navigation Tabs */}
          <div className="flex border-b border-slate-800 bg-slate-900/20 px-4 text-xs font-medium">
            {[
              { id: 'overview', label: 'Overview', icon: Shield },
              { id: 'evidence', label: 'Evidence & Corroboration', icon: Layers },
              { id: 'relationships', label: 'Relationships', icon: GitBranch },
              { id: 'rootcause', label: 'Root Cause', icon: GitMerge },
              { id: 'timeline', label: 'Timeline & Replay', icon: Clock },
              { id: 'explanation', label: 'Why Horizon Believes', icon: Sparkles },
            ].map(tab => {
              const Icon = tab.icon;
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`flex items-center gap-2 py-3 px-3.5 border-b-2 transition-all ${
                    activeTab === tab.id
                      ? 'border-emerald-500 text-emerald-400 font-semibold bg-emerald-500/5'
                      : 'border-transparent text-slate-400 hover:text-slate-200'
                  }`}
                >
                  <Icon className="w-3.5 h-3.5" />
                  {tab.label}
                </button>
              );
            })}
          </div>

          {/* Tab Content Panes */}
          <div className="flex-1 overflow-y-auto p-6 space-y-6">
            {activeTab === 'overview' && (
              <div className="grid grid-cols-3 gap-6">
                {/* Confidence Card */}
                <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-5">
                  <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider mb-4 flex items-center gap-2">
                    <Shield className="w-4 h-4 text-emerald-400" /> Multi-Dimensional Confidence
                  </h3>
                  <div className="space-y-3 text-xs">
                    {[
                      { label: 'Detection', dim: selectedFinding.confidence?.detection_confidence },
                      { label: 'Evidence', dim: selectedFinding.confidence?.evidence_confidence },
                      { label: 'Classification', dim: selectedFinding.confidence?.classification_confidence },
                      { label: 'Root Cause', dim: selectedFinding.confidence?.root_cause_confidence },
                      { label: 'Reproducibility', dim: selectedFinding.confidence?.reproducibility_confidence },
                    ].map(row => (
                      <div key={row.label} className="space-y-1">
                        <div className="flex justify-between text-slate-400">
                          <span>{row.label}</span>
                          <span className="font-mono text-slate-200">{row.dim?.level} ({row.dim?.score?.toFixed(2)})</span>
                        </div>
                        <div className="w-full bg-slate-800 rounded-full h-1.5 overflow-hidden">
                          <div
                            className="bg-emerald-500 h-full rounded-full transition-all"
                            style={{ width: `${(row.dim?.score || 0) * 100}%` }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Evidence Snapshot */}
                <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-5">
                  <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider mb-4 flex items-center gap-2">
                    <Layers className="w-4 h-4 text-blue-400" /> Evidence Summary
                  </h3>
                  <div className="grid grid-cols-2 gap-3 text-xs mb-4">
                    <div className="bg-slate-800/50 p-2.5 rounded border border-slate-700/50">
                      <div className="text-slate-400 text-[10px]">TOTAL UNITS</div>
                      <div className="text-lg font-bold text-slate-100">{selectedFinding.evidence_summary?.total_evidence}</div>
                    </div>
                    <div className="bg-slate-800/50 p-2.5 rounded border border-slate-700/50">
                      <div className="text-slate-400 text-[10px]">INDEPENDENT</div>
                      <div className="text-lg font-bold text-emerald-400">{selectedFinding.evidence_summary?.independent}</div>
                    </div>
                    <div className="bg-slate-800/50 p-2.5 rounded border border-slate-700/50">
                      <div className="text-slate-400 text-[10px]">SUPPORTING</div>
                      <div className="text-lg font-bold text-slate-100">{selectedFinding.evidence_summary?.supporting}</div>
                    </div>
                    <div className="bg-slate-800/50 p-2.5 rounded border border-slate-700/50">
                      <div className="text-slate-400 text-[10px]">CONTRADICTING</div>
                      <div className="text-lg font-bold text-rose-400">{selectedFinding.evidence_summary?.contradicting}</div>
                    </div>
                  </div>
                  <div className="text-xs text-slate-400">
                    <span className="font-medium text-slate-300">Sufficiency: </span>
                    <span className="font-mono text-emerald-400">{selectedFinding.evidence_sufficiency}</span>
                  </div>
                </div>

                {/* Root Cause & Topology */}
                <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-5">
                  <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider mb-4 flex items-center gap-2">
                    <GitMerge className="w-4 h-4 text-purple-400" /> Root Cause & Lineage
                  </h3>
                  <div className="space-y-3 text-xs">
                    <div>
                      <div className="text-slate-400 text-[11px] mb-0.5">Primary Hypothesis:</div>
                      <div className="font-mono text-purple-300 bg-purple-950/40 p-2 rounded border border-purple-800/40">
                        {selectedFinding.root_cause_summary?.primary_candidate?.root_cause_id || 'No Candidate Established'}
                      </div>
                    </div>
                    <div>
                      <div className="text-slate-400 text-[11px] mb-0.5">Related Architecture:</div>
                      <div className="text-slate-300">
                        {selectedFinding.relationship_summary?.related_endpoints?.length || 0} endpoint(s),{' '}
                        {selectedFinding.relationship_summary?.related_components?.length || 0} component(s)
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            )}

            {activeTab === 'explanation' && (
              <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-6 max-w-4xl space-y-6">
                <div className="border-b border-slate-800 pb-4">
                  <div className="text-xs font-semibold text-emerald-400 tracking-wider mb-1">DETERMINISTIC VERDICT</div>
                  <div className="text-sm text-slate-200 font-medium">{explanation?.headline_verdict}</div>
                </div>
                <div className="space-y-4">
                  {explanation?.reasoning_steps?.map((step, idx) => (
                    <div key={idx} className="flex gap-4 p-3.5 bg-slate-800/30 rounded border border-slate-800">
                      <div className="w-6 h-6 rounded-full bg-slate-800 text-emerald-400 flex items-center justify-center font-bold text-xs">
                        {step.step}
                      </div>
                      <div>
                        <div className="text-xs font-semibold text-slate-200 mb-0.5">{step.title}</div>
                        <div className="text-xs text-slate-400">{step.description}</div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {activeTab === 'evidence' && (
              <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-5">
                <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider mb-4">Evidence References</h3>
                <div className="space-y-2">
                  {selectedFinding.evidence_summary?.evidence_refs?.map((ref, i) => (
                    <div key={i} className="flex items-center justify-between p-2.5 bg-slate-800/40 rounded border border-slate-700/40 font-mono text-xs">
                      <span className="text-slate-300">{ref}</span>
                      <span className="text-emerald-400 font-sans text-[11px]">Primary Unit</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {activeTab === 'relationships' && (
              <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-5 space-y-4">
                <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider">Connected Findings & Topology</h3>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <h4 className="text-xs font-medium text-slate-400 mb-2">Corroborating Findings:</h4>
                    {selectedFinding.relationship_summary?.corroborating_findings?.length ? (
                      selectedFinding.relationship_summary.corroborating_findings.map((c, i) => (
                        <div key={i} className="p-2 bg-slate-800/40 rounded border border-slate-700/40 font-mono text-xs mb-1">
                          {c.peer_id}
                        </div>
                      ))
                    ) : (
                      <div className="text-xs text-slate-500">None</div>
                    )}
                  </div>
                  <div>
                    <h4 className="text-xs font-medium text-slate-400 mb-2">Contradicting Findings:</h4>
                    {selectedFinding.relationship_summary?.contradicting_findings?.length ? (
                      selectedFinding.relationship_summary.contradicting_findings.map((c, i) => (
                        <div key={i} className="p-2 bg-rose-950/20 text-rose-300 rounded border border-rose-900/30 font-mono text-xs mb-1">
                          {c.peer_id}
                        </div>
                      ))
                    ) : (
                      <div className="text-xs text-slate-500">None</div>
                    )}
                  </div>
                </div>
              </div>
            )}

            {activeTab === 'timeline' && (
              <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-5 space-y-4">
                <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider">Timeline Evolution & Replay</h3>
                <div className="text-xs text-slate-400">
                  First Seen: {selectedFinding.timeline_summary?.first_seen} | Last Seen: {selectedFinding.timeline_summary?.last_seen}
                </div>
                <div className="space-y-2 mt-4">
                  {selectedFinding.timeline_summary?.confidence_changes?.map((cc, i) => (
                    <div key={i} className="p-2.5 bg-slate-800/40 rounded border border-slate-700/40 text-xs flex justify-between">
                      <span>Confidence changed to {cc.new_tier} ({cc.reason})</span>
                      <span className="font-mono text-slate-500">{cc.timestamp}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="flex-1 flex items-center justify-center text-slate-500 text-sm">
          Select a finding to inspect unified intelligence.
        </div>
      )}
    </div>
  );
}
