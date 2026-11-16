import React, { useState, useEffect } from 'react';
import {
  Activity,
  AlertOctagon,
  AlertTriangle,
  ArrowRight,
  Check,
  CheckCircle,
  ChevronDown,
  ChevronRight,
  Clock,
  Code,
  Copy,
  Cpu,
  Database,
  Eye,
  FileText,
  Filter,
  Fingerprint,
  GitBranch,
  GitCommit,
  Globe,
  Info,
  Layers,
  Link,
  Lock,
  Package,
  Play,
  RefreshCw,
  Search,
  Server,
  Share2,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Sliders,
  Sparkles,
  StopCircle,
  Tag,
  Target,
  Terminal,
  Upload,
  X,
  XCircle,
  Zap,
} from 'lucide-react';

const API_BASE = '/api/v1';

export default function CoverageVerificationView({ activeProject }) {
  const projectId = activeProject?.id || activeProject?.target || 'default';

  // Sub-tabs: 'overview' | 'dimensions' | 'gaps' | 'verification' | 'matrix' | 'objectives' | 'snapshots'
  const [subTab, setSubTab] = useState('overview');

  // Overview / summary state
  const [overview, setOverview] = useState(null);
  const [loadingOverview, setLoadingOverview] = useState(false);
  const [evaluating, setEvaluating] = useState(false);

  // Coverage Records state
  const [records, setRecords] = useState([]);
  const [loadingRecords, setLoadingRecords] = useState(false);
  const [dimensionFilter, setDimensionFilter] = useState('');
  const [stateFilter, setStateFilter] = useState('');
  const [searchEntity, setSearchEntity] = useState('');

  // Gaps state
  const [gaps, setGaps] = useState([]);
  const [loadingGaps, setLoadingGaps] = useState(false);
  const [gapStatusFilter, setGapStatusFilter] = useState('OPEN');
  const [gapCategoryFilter, setGapCategoryFilter] = useState('');
  const [selectedGap, setSelectedGap] = useState(null);
  const [transitionNotes, setTransitionNotes] = useState('');

  // Verifications state
  const [verifications, setVerifications] = useState([]);
  const [loadingVerifications, setLoadingVerifications] = useState(false);
  const [verStateFilter, setVerStateFilter] = useState('');
  const [selectedFinding, setSelectedFinding] = useState(null);
  const [reviewNotes, setReviewNotes] = useState('');
  const [reviewerName, setReviewerName] = useState('lead_researcher');

  // Matrix & Objectives
  const [matrix, setMatrix] = useState(null);
  const [objectives, setObjectives] = useState(null);

  // Snapshots & Diff
  const [snapshots, setSnapshots] = useState([]);
  const [snapshotA, setSnapshotA] = useState('');
  const [snapshotB, setSnapshotB] = useState('');
  const [diffResult, setDiffResult] = useState(null);
  const [diffLoading, setDiffLoading] = useState(false);

  // Fetch overview
  const fetchOverview = async () => {
    setLoadingOverview(true);
    try {
      const res = await fetch(`${API_BASE}/coverage/overview?project_id=${projectId}`);
      if (res.ok) {
        const data = await res.json();
        setOverview(data);
      }
    } catch (e) {
      console.error('Failed to fetch coverage overview', e);
    } finally {
      setLoadingOverview(false);
    }
  };

  // Fetch records
  const fetchRecords = async () => {
    setLoadingRecords(true);
    try {
      let url = `${API_BASE}/coverage/records?project_id=${projectId}`;
      if (dimensionFilter) url += `&dimension=${dimensionFilter}`;
      if (stateFilter) url += `&state=${stateFilter}`;
      const res = await fetch(url);
      if (res.ok) {
        const data = await res.json();
        setRecords(data);
      }
    } catch (e) {
      console.error('Failed to fetch coverage records', e);
    } finally {
      setLoadingRecords(false);
    }
  };

  // Fetch gaps
  const fetchGaps = async () => {
    setLoadingGaps(true);
    try {
      let url = `${API_BASE}/coverage/gaps?project_id=${projectId}`;
      if (gapStatusFilter) url += `&status=${gapStatusFilter}`;
      if (gapCategoryFilter) url += `&category=${gapCategoryFilter}`;
      const res = await fetch(url);
      if (res.ok) {
        const data = await res.json();
        setGaps(data);
      }
    } catch (e) {
      console.error('Failed to fetch research gaps', e);
    } finally {
      setLoadingGaps(false);
    }
  };

  // Fetch verifications
  const fetchVerifications = async () => {
    setLoadingVerifications(true);
    try {
      let url = `${API_BASE}/coverage/verification/findings?project_id=${projectId}`;
      if (verStateFilter) url += `&state=${verStateFilter}`;
      const res = await fetch(url);
      if (res.ok) {
        const data = await res.json();
        setVerifications(data);
      }
    } catch (e) {
      console.error('Failed to fetch verifications', e);
    } finally {
      setLoadingVerifications(false);
    }
  };

  // Fetch matrix & objectives
  const fetchMatrixAndObjectives = async () => {
    try {
      const [mRes, oRes] = await Promise.all([
        fetch(`${API_BASE}/coverage/matrix?project_id=${projectId}`),
        fetch(`${API_BASE}/coverage/objectives?project_id=${projectId}`),
      ]);
      if (mRes.ok) setMatrix(await mRes.json());
      if (oRes.ok) setObjectives(await oRes.json());
    } catch (e) {
      console.error('Failed to fetch matrix or objectives', e);
    }
  };

  // Fetch snapshots
  const fetchSnapshots = async () => {
    try {
      const res = await fetch(`${API_BASE}/coverage/snapshots?project_id=${projectId}`);
      if (res.ok) {
        const data = await res.json();
        setSnapshots(data);
        if (data.length >= 2 && !snapshotA && !snapshotB) {
          setSnapshotA(data[1].snapshot_id);
          setSnapshotB(data[0].snapshot_id);
        }
      }
    } catch (e) {
      console.error('Failed to fetch snapshots', e);
    }
  };

  useEffect(() => {
    fetchOverview();
  }, [projectId]);

  useEffect(() => {
    if (subTab === 'overview') fetchOverview();
    else if (subTab === 'dimensions') fetchRecords();
    else if (subTab === 'gaps') fetchGaps();
    else if (subTab === 'verification') fetchVerifications();
    else if (subTab === 'matrix' || subTab === 'objectives') fetchMatrixAndObjectives();
    else if (subTab === 'snapshots') fetchSnapshots();
  }, [subTab, projectId, dimensionFilter, stateFilter, gapStatusFilter, gapCategoryFilter, verStateFilter]);

  // Run evaluation
  const handleTriggerEvaluation = async () => {
    setEvaluating(true);
    try {
      const res = await fetch(`${API_BASE}/coverage/evaluate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          scope: projectId,
          project_id: projectId,
          assets: [],
          endpoints: [],
          api_routes: [],
          technologies: [],
          findings: [],
          conflicts: [],
        }),
      });
      if (res.ok) {
        await fetchOverview();
      }
    } catch (e) {
      console.error('Failed to trigger coverage evaluation', e);
    } finally {
      setEvaluating(false);
    }
  };

  // Transition gap
  const handleTransitionGap = async (newStatus) => {
    if (!selectedGap) return;
    try {
      const res = await fetch(`${API_BASE}/coverage/gaps/${selectedGap.gap_id}/transition`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          status: newStatus,
          notes: transitionNotes || `Researcher transitioned to ${newStatus}`,
        }),
      });
      if (res.ok) {
        setSelectedGap(null);
        setTransitionNotes('');
        await fetchGaps();
        await fetchOverview();
      }
    } catch (e) {
      console.error('Failed to transition gap', e);
    }
  };

  // Record Manual Review
  const handleRecordReview = async (approved) => {
    if (!selectedFinding) return;
    try {
      const res = await fetch(`${API_BASE}/coverage/verification/findings/${selectedFinding.finding_id}/review`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          reviewer: reviewerName,
          notes: reviewNotes || 'Human verification signed off in Cockpit',
          approved,
        }),
      });
      if (res.ok) {
        setSelectedFinding(null);
        setReviewNotes('');
        await fetchVerifications();
        await fetchOverview();
      }
    } catch (e) {
      console.error('Failed to record manual review', e);
    }
  };

  // Create Snapshot
  const handleCreateSnapshot = async () => {
    try {
      const res = await fetch(`${API_BASE}/coverage/snapshots`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          scope: projectId,
          project_id: projectId,
        }),
      });
      if (res.ok) {
        await fetchSnapshots();
        alert('Historical coverage snapshot created successfully.');
      }
    } catch (e) {
      console.error('Failed to create snapshot', e);
    }
  };

  // Compare Snapshots
  const handleCompareSnapshots = async () => {
    if (!snapshotA || !snapshotB) return;
    setDiffLoading(true);
    try {
      const res = await fetch(`${API_BASE}/coverage/snapshots/diff`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          snapshot_a_id: snapshotA,
          snapshot_b_id: snapshotB,
        }),
      });
      if (res.ok) {
        const data = await res.json();
        setDiffResult(data);
      }
    } catch (e) {
      console.error('Failed to diff snapshots', e);
    } finally {
      setDiffLoading(false);
    }
  };

  const filteredRecords = records.filter((r) => {
    if (searchEntity && !r.entity_id.toLowerCase().includes(searchEntity.toLowerCase())) {
      return false;
    }
    return true;
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-border pb-4">
        <div>
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-6 w-6 text-primary" />
            <h1 className="text-2xl font-bold tracking-tight text-text">
              Coverage & Verification Intelligence
            </h1>
            <span className="text-xs bg-primary/20 text-primary px-2 py-0.5 rounded font-mono font-semibold">
              Phase 169
            </span>
          </div>
          <p className="text-sm text-text-secondary mt-1">
            Empirical multi-dimensional coverage accounting, evidence independence evaluation,
            corroboration, research gaps, and engagement closure.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={handleTriggerEvaluation}
            disabled={evaluating}
            className="flex items-center gap-2 px-3 py-1.5 bg-primary text-black font-semibold text-xs rounded hover:bg-primary/90 transition-colors disabled:opacity-50"
          >
            <RefreshCw className={`h-4 w-4 ${evaluating ? 'animate-spin' : ''}`} />
            {evaluating ? 'Recalculating...' : 'Recalculate Coverage'}
          </button>
          <button
            onClick={handleCreateSnapshot}
            className="flex items-center gap-2 px-3 py-1.5 bg-surface border border-border text-xs rounded text-text hover:bg-surface-hover transition-colors"
          >
            <GitCommit className="h-4 w-4 text-primary" />
            Take Snapshot
          </button>
        </div>
      </div>

      {/* Epistemic Invariants Warning Banner */}
      <div className="p-3 bg-primary/5 border border-primary/20 rounded-md flex items-center justify-between text-xs text-text-secondary">
        <div className="flex items-center gap-4 flex-wrap">
          <span className="font-semibold text-primary flex items-center gap-1">
            <AlertOctagon className="h-3.5 w-3.5" /> Epistemic Invariants:
          </span>
          <span className="font-mono bg-surface px-1.5 py-0.5 rounded border border-border">
            DISCOVERED ≠ VERIFIED
          </span>
          <span className="font-mono bg-surface px-1.5 py-0.5 rounded border border-border">
            OBSERVED ≠ PROVEN
          </span>
          <span className="font-mono bg-surface px-1.5 py-0.5 rounded border border-border">
            CORRELATED ≠ VERIFIED
          </span>
          <span className="font-mono bg-surface px-1.5 py-0.5 rounded border border-border">
            GAP ≠ AUTO EXEC
          </span>
          <span className="font-mono bg-surface px-1.5 py-0.5 rounded border border-border">
            ZERO OPAQUE SCORES
          </span>
        </div>
      </div>

      {/* Main Metric Cards */}
      <div className="grid grid-cols-2 md:grid-cols-6 gap-3">
        <div className="bg-surface border border-border rounded-lg p-3">
          <div className="text-xs text-text-secondary uppercase font-semibold">Total Entities</div>
          <div className="text-2xl font-bold text-text mt-1">
            {overview?.total_entities ?? 0}
          </div>
        </div>
        <div className="bg-surface border border-border rounded-lg p-3">
          <div className="text-xs text-text-secondary uppercase font-semibold">Exercised</div>
          <div className="text-2xl font-bold text-primary mt-1">
            {overview?.exercised_entities ?? 0}
          </div>
        </div>
        <div className="bg-surface border border-border rounded-lg p-3">
          <div className="text-xs text-text-secondary uppercase font-semibold">Corroborated</div>
          <div className="text-2xl font-bold text-green-400 mt-1">
            {overview?.corroborated_entities ?? 0}
          </div>
        </div>
        <div className="bg-surface border border-border rounded-lg p-3">
          <div className="text-xs text-text-secondary uppercase font-semibold">Conflicted</div>
          <div className={`text-2xl font-bold mt-1 ${overview?.conflicted_entities > 0 ? 'text-red-400' : 'text-text'}`}>
            {overview?.conflicted_entities ?? 0}
          </div>
        </div>
        <div className="bg-surface border border-border rounded-lg p-3">
          <div className="text-xs text-text-secondary uppercase font-semibold">Open Gaps</div>
          <div className="text-2xl font-bold text-yellow-400 mt-1">
            {overview?.open_gaps_count ?? 0}
          </div>
        </div>
        <div className="bg-surface border border-border rounded-lg p-3">
          <div className="text-xs text-text-secondary uppercase font-semibold">Closure State</div>
          <div className="text-xs font-bold mt-2 font-mono">
            <span
              className={`px-2 py-0.5 rounded ${
                overview?.closure_state === 'COVERAGE_COMPLETE'
                  ? 'bg-green-500/20 text-green-400'
                  : overview?.closure_state === 'BLOCKED'
                  ? 'bg-red-500/20 text-red-400'
                  : 'bg-yellow-500/20 text-yellow-400'
              }`}
            >
              {overview?.closure_state || 'OPEN'}
            </span>
          </div>
        </div>
      </div>

      {/* Sub-tab Navigation */}
      <div className="flex border-b border-border space-x-1 overflow-x-auto pb-px">
        {[
          { id: 'overview', label: 'Overview & Closure', icon: ShieldCheck },
          { id: 'dimensions', label: '7 Coverage Dimensions', icon: Layers },
          { id: 'gaps', label: `Research Gaps (${overview?.open_gaps_count ?? 0})`, icon: AlertTriangle },
          { id: 'verification', label: 'Finding Verification', icon: CheckCircle },
          { id: 'matrix', label: 'Tool Matrix', icon: Cpu },
          { id: 'objectives', label: '9 Research Objectives', icon: Target },
          { id: 'snapshots', label: 'Historical Snapshots & Diff', icon: GitBranch },
        ].map((tab) => {
          const Icon = tab.icon;
          return (
            <button
              key={tab.id}
              onClick={() => setSubTab(tab.id)}
              className={`flex items-center gap-2 px-3 py-2 text-xs md:text-sm font-medium border-b-2 whitespace-nowrap transition-colors ${
                subTab === tab.id
                  ? 'border-primary text-primary'
                  : 'border-transparent text-text-secondary hover:text-text hover:border-border'
              }`}
            >
              <Icon className="h-4 w-4" />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Sub-tab 1: Overview & Closure */}
      {subTab === 'overview' && (
        <div className="space-y-6">
          <div className="bg-surface border border-border rounded-lg p-5">
            <div className="flex items-center justify-between border-b border-border pb-3 mb-4">
              <div>
                <h2 className="text-base font-semibold text-text">Engagement Research Closure Audit</h2>
                <p className="text-xs text-text-secondary mt-0.5">
                  Scope-level epistemic completeness assessment based on observed evidence, open gaps, and verified findings.
                </p>
              </div>
              <span
                className={`text-xs px-2.5 py-1 rounded font-mono font-semibold ${
                  overview?.closure_state === 'COVERAGE_COMPLETE'
                    ? 'bg-green-500/20 text-green-400 border border-green-500/30'
                    : overview?.closure_state === 'BLOCKED'
                    ? 'bg-red-500/20 text-red-400 border border-red-500/30'
                    : 'bg-yellow-500/20 text-yellow-400 border border-yellow-500/30'
                }`}
              >
                {overview?.closure_state || 'OPEN'}
              </span>
            </div>

            <div className="p-3 bg-surface-secondary border border-border rounded mb-4 text-xs font-mono">
              <span className="text-text-secondary uppercase font-semibold block mb-1">
                Assessment Rationale
              </span>
              <p className="text-text font-sans text-sm">
                {overview?.closure_rationale || 'No closure rationale computed yet.'}
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
              <div className="p-3 border border-border rounded bg-surface-secondary">
                <span className="text-text-secondary font-semibold block mb-1">Finding Status</span>
                <div className="flex items-center gap-4 text-sm mt-1">
                  <span className="text-green-400 font-bold">
                    {overview?.findings_verified ?? 0} Verified
                  </span>
                  <span className="text-yellow-400 font-bold">
                    {overview?.findings_unverified ?? 0} Unverified / Suspected
                  </span>
                </div>
              </div>
              <div className="p-3 border border-border rounded bg-surface-secondary">
                <span className="text-text-secondary font-semibold block mb-1">Active Gaps</span>
                <div className="text-sm font-bold text-yellow-400 mt-1">
                  {overview?.open_gaps_count ?? 0} Open Research Deficits
                </div>
              </div>
              <div className="p-3 border border-border rounded bg-surface-secondary">
                <span className="text-text-secondary font-semibold block mb-1">Conflict Status</span>
                <div className={`text-sm font-bold mt-1 ${overview?.conflicted_entities > 0 ? 'text-red-400' : 'text-green-400'}`}>
                  {overview?.conflicted_entities ?? 0} Active Contradictions
                </div>
              </div>
            </div>
          </div>

          {/* Dimension Distribution Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {overview?.dimensions &&
              Object.entries(overview.dimensions).map(([dim, counts]) => (
                <div key={dim} className="bg-surface border border-border rounded-lg p-4">
                  <div className="flex items-center justify-between border-b border-border pb-2 mb-3">
                    <span className="text-xs font-semibold uppercase text-text font-mono">
                      {dim.replace(/_/g, ' ')}
                    </span>
                    <span className="text-xs bg-surface-secondary px-2 py-0.5 rounded text-text-secondary font-mono">
                      {Object.values(counts).reduce((a, b) => a + b, 0)} Entities
                    </span>
                  </div>
                  <div className="space-y-1.5 text-xs">
                    {Object.entries(counts).map(([st, cnt]) => (
                      <div key={st} className="flex justify-between items-center text-text-secondary">
                        <span className="font-mono">{st}</span>
                        <span className="font-semibold text-text">{cnt}</span>
                      </div>
                    ))}
                    {Object.keys(counts).length === 0 && (
                      <div className="text-text-secondary text-center py-2 italic">
                        No observations recorded
                      </div>
                    )}
                  </div>
                </div>
              ))}
          </div>
        </div>
      )}

      {/* Sub-tab 2: 7 Coverage Dimensions */}
      {subTab === 'dimensions' && (
        <div className="space-y-4">
          <div className="flex flex-col md:flex-row gap-3 items-center justify-between">
            <div className="flex items-center gap-2 flex-wrap w-full md:w-auto">
              <select
                value={dimensionFilter}
                onChange={(e) => setDimensionFilter(e.target.value)}
                className="bg-surface border border-border text-xs rounded px-2.5 py-1.5 text-text"
              >
                <option value="">All Dimensions</option>
                <option value="HOST_AND_INFRASTRUCTURE">Host & Infrastructure</option>
                <option value="WEB_SURFACE">Web Surface</option>
                <option value="API_SURFACE">API Surface</option>
                <option value="TECHNOLOGY_STACK">Technology Stack</option>
                <option value="EVIDENCE_DEPTH">Evidence Depth</option>
                <option value="FINDING_VERIFICATION">Finding Verification</option>
              </select>

              <select
                value={stateFilter}
                onChange={(e) => setStateFilter(e.target.value)}
                className="bg-surface border border-border text-xs rounded px-2.5 py-1.5 text-text"
              >
                <option value="">All States</option>
                <option value="DISCOVERED">Discovered</option>
                <option value="PROBED">Probed</option>
                <option value="EXERCISED">Exercised</option>
                <option value="CORROBORATED">Corroborated</option>
                <option value="CONFLICTED">Conflicted</option>
                <option value="STALE">Stale</option>
              </select>

              <input
                type="text"
                placeholder="Search entity..."
                value={searchEntity}
                onChange={(e) => setSearchEntity(e.target.value)}
                className="bg-surface border border-border text-xs rounded px-2.5 py-1.5 text-text placeholder-text-secondary w-48"
              />
            </div>
            <span className="text-xs text-text-secondary font-mono">
              {filteredRecords.length} Records Found
            </span>
          </div>

          <div className="border border-border rounded-lg overflow-x-auto bg-surface">
            <table className="w-full text-left text-xs">
              <thead className="bg-surface-secondary text-text-secondary uppercase font-semibold border-b border-border">
                <tr>
                  <th className="p-3">Entity ID</th>
                  <th className="p-3">Dimension</th>
                  <th className="p-3">Coverage State</th>
                  <th className="p-3">Sources</th>
                  <th className="p-3">Independent Sources</th>
                  <th className="p-3">Observations</th>
                  <th className="p-3">Freshness</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {filteredRecords.map((r) => (
                  <tr key={r.record_id} className="hover:bg-surface-hover transition-colors">
                    <td className="p-3 font-mono font-medium text-text">{r.entity_id}</td>
                    <td className="p-3">
                      <span className="font-mono text-primary text-2xs bg-primary/10 px-1.5 py-0.5 rounded">
                        {r.dimension}
                      </span>
                    </td>
                    <td className="p-3">
                      <span
                        className={`px-2 py-0.5 rounded text-2xs font-semibold font-mono ${
                          r.state === 'CORROBORATED'
                            ? 'bg-green-500/20 text-green-400'
                            : r.state === 'CONFLICTED'
                            ? 'bg-red-500/20 text-red-400'
                            : r.state === 'EXERCISED'
                            ? 'bg-primary/20 text-primary'
                            : 'bg-surface-secondary text-text-secondary'
                        }`}
                      >
                        {r.state}
                      </span>
                    </td>
                    <td className="p-3 text-text-secondary font-mono">
                      {r.sources.length > 0 ? r.sources.join(', ') : 'None'}
                    </td>
                    <td className="p-3 text-center font-bold text-text">
                      {r.independent_sources_count}
                    </td>
                    <td className="p-3 text-center text-text-secondary">
                      {r.observation_count}
                    </td>
                    <td className="p-3">
                      <span className="text-2xs text-text-secondary font-mono">
                        {r.freshness}
                      </span>
                    </td>
                  </tr>
                ))}
                {filteredRecords.length === 0 && (
                  <tr>
                    <td colSpan="7" className="p-6 text-center text-text-secondary">
                      No coverage records matching current filters.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Sub-tab 3: Research Gaps */}
      {subTab === 'gaps' && (
        <div className="space-y-4">
          <div className="flex flex-col md:flex-row gap-3 items-center justify-between">
            <div className="flex items-center gap-2 flex-wrap">
              <select
                value={gapStatusFilter}
                onChange={(e) => setGapStatusFilter(e.target.value)}
                className="bg-surface border border-border text-xs rounded px-2.5 py-1.5 text-text"
              >
                <option value="">All Statuses</option>
                <option value="OPEN">Open</option>
                <option value="ACKNOWLEDGED">Acknowledged</option>
                <option value="DEFERRED">Deferred</option>
                <option value="RESOLVED">Resolved</option>
              </select>

              <select
                value={gapCategoryFilter}
                onChange={(e) => setGapCategoryFilter(e.target.value)}
                className="bg-surface border border-border text-xs rounded px-2.5 py-1.5 text-text"
              >
                <option value="">All Categories</option>
                <option value="UNEXERCISED_ENDPOINT">Unexercised Endpoint</option>
                <option value="UNTESTED_PARAMETER">Untested Parameter</option>
                <option value="MISSING_AUTHENTICATED_SURFACE">Missing Authenticated Surface</option>
                <option value="SINGLE_TOOL_OBSERVATION">Single Tool Observation</option>
                <option value="UNRESOLVED_CONFLICT">Unresolved Conflict</option>
                <option value="STALE_COVERAGE">Stale Coverage</option>
                <option value="BLOCKED_CAPABILITY">Blocked Capability</option>
                <option value="UNVERIFIED_CRITICAL_FINDING">Unverified Critical Finding</option>
              </select>
            </div>
            <span className="text-xs text-text-secondary font-mono">
              {gaps.length} Deficits Detected
            </span>
          </div>

          <div className="border border-border rounded-lg overflow-x-auto bg-surface">
            <table className="w-full text-left text-xs">
              <thead className="bg-surface-secondary text-text-secondary uppercase font-semibold border-b border-border">
                <tr>
                  <th className="p-3">Gap ID</th>
                  <th className="p-3">Category</th>
                  <th className="p-3">Target / Entity</th>
                  <th className="p-3">Missing Capability</th>
                  <th className="p-3">Suggested Tools</th>
                  <th className="p-3">Priority</th>
                  <th className="p-3">Status</th>
                  <th className="p-3">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {gaps.map((g) => (
                  <tr key={g.gap_id} className="hover:bg-surface-hover transition-colors">
                    <td className="p-3 font-mono text-text-secondary">{g.gap_id}</td>
                    <td className="p-3 font-medium text-text">{g.category}</td>
                    <td className="p-3 font-mono text-primary">{g.target_or_entity_id}</td>
                    <td className="p-3 font-mono text-text-secondary">{g.missing_capability}</td>
                    <td className="p-3 font-mono text-2xs text-text-secondary">
                      {g.suggested_tools.join(', ')}
                    </td>
                    <td className="p-3">
                      <span
                        className={`px-2 py-0.5 rounded text-2xs font-semibold font-mono ${
                          g.priority_context === 'CRITICAL' || g.priority_context === 'HIGH'
                            ? 'bg-red-500/20 text-red-400'
                            : 'bg-yellow-500/20 text-yellow-400'
                        }`}
                      >
                        {g.priority_context}
                      </span>
                    </td>
                    <td className="p-3 font-mono text-2xs font-semibold">{g.status}</td>
                    <td className="p-3">
                      <button
                        onClick={() => setSelectedGap(g)}
                        className="px-2 py-1 bg-surface-secondary hover:bg-border rounded text-text text-2xs transition-colors"
                      >
                        Manage
                      </button>
                    </td>
                  </tr>
                ))}
                {gaps.length === 0 && (
                  <tr>
                    <td colSpan="8" className="p-6 text-center text-text-secondary">
                      No research gaps found matching criteria.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          {/* Gap Management Modal */}
          {selectedGap && (
            <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4 z-50">
              <div className="bg-surface border border-border rounded-lg max-w-lg w-full p-5 space-y-4">
                <div className="flex items-center justify-between border-b border-border pb-2">
                  <h3 className="text-sm font-bold text-text">
                    Transition Gap: {selectedGap.gap_id}
                  </h3>
                  <button onClick={() => setSelectedGap(null)} className="text-text-secondary hover:text-text">
                    <X className="h-4 w-4" />
                  </button>
                </div>
                <div className="space-y-2 text-xs">
                  <div>
                    <span className="text-text-secondary font-semibold">Description:</span>
                    <p className="text-text mt-0.5">{selectedGap.description}</p>
                  </div>
                  <div>
                    <span className="text-text-secondary font-semibold">Missing Capability:</span>
                    <p className="text-primary font-mono mt-0.5">{selectedGap.missing_capability}</p>
                  </div>
                  <div>
                    <span className="text-text-secondary font-semibold">Transition Notes:</span>
                    <textarea
                      value={transitionNotes}
                      onChange={(e) => setTransitionNotes(e.target.value)}
                      placeholder="Add justification or execution notes..."
                      className="w-full bg-surface-secondary border border-border rounded p-2 text-xs text-text mt-1"
                      rows="3"
                    />
                  </div>
                </div>
                <div className="flex items-center justify-end gap-2 pt-2 border-t border-border">
                  <button
                    onClick={() => handleTransitionGap('ACKNOWLEDGED')}
                    className="px-3 py-1.5 bg-yellow-500/20 text-yellow-400 border border-yellow-500/30 rounded text-xs hover:bg-yellow-500/30"
                  >
                    Acknowledge
                  </button>
                  <button
                    onClick={() => handleTransitionGap('DEFERRED')}
                    className="px-3 py-1.5 bg-surface-secondary text-text-secondary border border-border rounded text-xs hover:bg-border"
                  >
                    Defer
                  </button>
                  <button
                    onClick={() => handleTransitionGap('RESOLVED')}
                    className="px-3 py-1.5 bg-green-500/20 text-green-400 border border-green-500/30 rounded text-xs hover:bg-green-500/30"
                  >
                    Resolve
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Sub-tab 4: Finding Verification */}
      {subTab === 'verification' && (
        <div className="space-y-4">
          <div className="flex flex-col md:flex-row gap-3 items-center justify-between">
            <div className="flex items-center gap-2">
              <select
                value={verStateFilter}
                onChange={(e) => setVerStateFilter(e.target.value)}
                className="bg-surface border border-border text-xs rounded px-2.5 py-1.5 text-text"
              >
                <option value="">All Verification States</option>
                <option value="NOT_ASSESSED">Not Assessed</option>
                <option value="UNVERIFIED">Unverified</option>
                <option value="SUSPECTED">Suspected</option>
                <option value="PARTIALLY_CORROBORATED">Partially Corroborated</option>
                <option value="REPRODUCED">Reproduced</option>
                <option value="VERIFIED">Verified</option>
                <option value="CONFLICTED">Conflicted</option>
              </select>
            </div>
            <span className="text-xs text-text-secondary font-mono">
              {verifications.length} Findings Tracked
            </span>
          </div>

          <div className="border border-border rounded-lg overflow-x-auto bg-surface">
            <table className="w-full text-left text-xs">
              <thead className="bg-surface-secondary text-text-secondary uppercase font-semibold border-b border-border">
                <tr>
                  <th className="p-3">Finding ID</th>
                  <th className="p-3">Verification State</th>
                  <th className="p-3">Independent Tools</th>
                  <th className="p-3">Missing Requirements</th>
                  <th className="p-3">Reviewer</th>
                  <th className="p-3">Explanation</th>
                  <th className="p-3">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {verifications.map((v) => (
                  <tr key={v.verification_id} className="hover:bg-surface-hover transition-colors">
                    <td className="p-3 font-mono font-medium text-text">{v.finding_id}</td>
                    <td className="p-3">
                      <span
                        className={`px-2 py-0.5 rounded text-2xs font-semibold font-mono ${
                          v.verification_state === 'VERIFIED'
                            ? 'bg-green-500/20 text-green-400'
                            : v.verification_state === 'CONFLICTED'
                            ? 'bg-red-500/20 text-red-400'
                            : 'bg-yellow-500/20 text-yellow-400'
                        }`}
                      >
                        {v.verification_state}
                      </span>
                    </td>
                    <td className="p-3 text-center font-bold text-text">
                      {v.independent_source_count}
                    </td>
                    <td className="p-3 text-text-secondary font-mono text-2xs">
                      {v.missing_requirements.length > 0 ? v.missing_requirements.join(', ') : 'None'}
                    </td>
                    <td className="p-3 text-text-secondary font-mono">
                      {v.reviewer || 'Pending'}
                    </td>
                    <td className="p-3 text-text-secondary max-w-xs truncate">
                      {v.explanation}
                    </td>
                    <td className="p-3">
                      <button
                        onClick={() => setSelectedFinding(v)}
                        className="px-2 py-1 bg-primary/20 text-primary hover:bg-primary/30 rounded text-2xs transition-colors font-semibold"
                      >
                        Manual Review
                      </button>
                    </td>
                  </tr>
                ))}
                {verifications.length === 0 && (
                  <tr>
                    <td colSpan="7" className="p-6 text-center text-text-secondary">
                      No finding verification records found.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          {/* Finding Manual Review Modal */}
          {selectedFinding && (
            <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4 z-50">
              <div className="bg-surface border border-border rounded-lg max-w-lg w-full p-5 space-y-4">
                <div className="flex items-center justify-between border-b border-border pb-2">
                  <h3 className="text-sm font-bold text-text">
                    Manual Researcher Review: {selectedFinding.finding_id}
                  </h3>
                  <button onClick={() => setSelectedFinding(null)} className="text-text-secondary hover:text-text">
                    <X className="h-4 w-4" />
                  </button>
                </div>
                <div className="space-y-3 text-xs">
                  <div>
                    <span className="text-text-secondary font-semibold">Reviewer Username:</span>
                    <input
                      type="text"
                      value={reviewerName}
                      onChange={(e) => setReviewerName(e.target.value)}
                      className="w-full bg-surface-secondary border border-border rounded p-1.5 text-xs text-text mt-1"
                    />
                  </div>
                  <div>
                    <span className="text-text-secondary font-semibold">Review Notes & Justification:</span>
                    <textarea
                      value={reviewNotes}
                      onChange={(e) => setReviewNotes(e.target.value)}
                      placeholder="Empirical evidence reviewed, reproducible payload confirmed..."
                      className="w-full bg-surface-secondary border border-border rounded p-2 text-xs text-text mt-1"
                      rows="3"
                    />
                  </div>
                </div>
                <div className="flex items-center justify-end gap-2 pt-2 border-t border-border">
                  <button
                    onClick={() => handleRecordReview(false)}
                    className="px-3 py-1.5 bg-red-500/20 text-red-400 border border-red-500/30 rounded text-xs hover:bg-red-500/30"
                  >
                    Reject Finding
                  </button>
                  <button
                    onClick={() => handleRecordReview(true)}
                    className="px-3 py-1.5 bg-green-500/20 text-green-400 border border-green-500/30 rounded text-xs hover:bg-green-500/30 font-semibold"
                  >
                    Sign Off & Verify
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Sub-tab 5: Tool Matrix */}
      {subTab === 'matrix' && (
        <div className="space-y-4">
          <div className="bg-surface border border-border rounded-lg p-5">
            <h2 className="text-base font-semibold text-text mb-2">Synthesized External Tool Coverage Matrix</h2>
            <p className="text-xs text-text-secondary mb-4">
              Cross-tool capability alignment across Nuclei, Burp Suite, httpx, Katana, Nmap, Subfinder, and FFUF.
            </p>
            {matrix ? (
              <div className="space-y-4 text-xs font-mono">
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  {Object.entries(matrix.tool_totals || {}).map(([tool, count]) => (
                    <div key={tool} className="p-3 border border-border rounded bg-surface-secondary">
                      <span className="text-text-secondary uppercase">{tool}</span>
                      <div className="text-lg font-bold text-primary mt-0.5">{count} Actions</div>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <div className="text-center py-8 text-text-secondary text-xs">
                No matrix data generated yet. Recalculate coverage to synthesize.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Sub-tab 6: Objectives */}
      {subTab === 'objectives' && (
        <div className="space-y-4">
          <div className="bg-surface border border-border rounded-lg p-5">
            <h2 className="text-base font-semibold text-text mb-2">Security Research Objectives Audit</h2>
            <p className="text-xs text-text-secondary mb-4">
              Independent evaluation across the 9 formal security research objectives.
            </p>
            {objectives?.evaluations ? (
              <div className="space-y-3">
                {Object.entries(objectives.evaluations).map(([obj, details]) => (
                  <div key={obj} className="p-3 border border-border rounded-lg bg-surface-secondary text-xs flex items-center justify-between">
                    <div>
                      <div className="font-semibold text-text uppercase font-mono">{obj.replace(/_/g, ' ')}</div>
                      <div className="text-text-secondary mt-0.5">{details.explanation}</div>
                    </div>
                    <span
                      className={`px-2.5 py-1 rounded text-2xs font-bold font-mono ${
                        details.status === 'SATISFIED'
                          ? 'bg-green-500/20 text-green-400'
                          : details.status === 'BLOCKED'
                          ? 'bg-red-500/20 text-red-400'
                          : 'bg-yellow-500/20 text-yellow-400'
                      }`}
                    >
                      {details.status}
                    </span>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-8 text-text-secondary text-xs">
                No research objectives evaluated yet.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Sub-tab 7: Snapshots & Diff */}
      {subTab === 'snapshots' && (
        <div className="space-y-6">
          <div className="bg-surface border border-border rounded-lg p-5">
            <h2 className="text-base font-semibold text-text mb-2">Historical Snapshot Comparative Diff</h2>
            <p className="text-xs text-text-secondary mb-4">
              Select two point-in-time snapshots to determine research progress, newly emerged gaps, and verification changes.
            </p>

            <div className="flex flex-col md:flex-row gap-3 items-center mb-4">
              <select
                value={snapshotA}
                onChange={(e) => setSnapshotA(e.target.value)}
                className="bg-surface-secondary border border-border text-xs rounded px-3 py-2 text-text w-full md:w-1/2"
              >
                <option value="">Select Baseline Snapshot (A)</option>
                {snapshots.map((s) => (
                  <option key={s.snapshot_id} value={s.snapshot_id}>
                    {s.snapshot_id} ({new Date(s.timestamp).toLocaleTimeString()}) - {s.closure_state}
                  </option>
                ))}
              </select>

              <select
                value={snapshotB}
                onChange={(e) => setSnapshotB(e.target.value)}
                className="bg-surface-secondary border border-border text-xs rounded px-3 py-2 text-text w-full md:w-1/2"
              >
                <option value="">Select Comparison Snapshot (B)</option>
                {snapshots.map((s) => (
                  <option key={s.snapshot_id} value={s.snapshot_id}>
                    {s.snapshot_id} ({new Date(s.timestamp).toLocaleTimeString()}) - {s.closure_state}
                  </option>
                ))}
              </select>

              <button
                onClick={handleCompareSnapshots}
                disabled={diffLoading || !snapshotA || !snapshotB}
                className="px-4 py-2 bg-primary text-black font-semibold text-xs rounded hover:bg-primary/90 transition-colors whitespace-nowrap disabled:opacity-50"
              >
                {diffLoading ? 'Comparing...' : 'Compare Snapshots'}
              </button>
            </div>

            {diffResult && (
              <div className="p-4 bg-surface-secondary border border-border rounded-lg space-y-3 text-xs">
                <span className="font-semibold text-text block">Comparative Summary:</span>
                <p className="text-text-secondary">{diffResult.summary}</p>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-2">
                  <div className="p-2 border border-border rounded bg-surface">
                    <span className="font-semibold text-green-400">Resolved Gaps:</span>
                    <ul className="mt-1 list-disc list-inside text-text-secondary">
                      {diffResult.resolved_gaps.map((g) => (
                        <li key={g}>{g}</li>
                      ))}
                      {diffResult.resolved_gaps.length === 0 && <li>None</li>}
                    </ul>
                  </div>
                  <div className="p-2 border border-border rounded bg-surface">
                    <span className="font-semibold text-yellow-400">New Gaps:</span>
                    <ul className="mt-1 list-disc list-inside text-text-secondary">
                      {diffResult.new_gaps.map((g) => (
                        <li key={g}>{g}</li>
                      ))}
                      {diffResult.new_gaps.length === 0 && <li>None</li>}
                    </ul>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
