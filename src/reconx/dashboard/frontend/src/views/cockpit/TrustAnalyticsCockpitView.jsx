import React, { useState } from 'react';
import {
  Activity,
  AlertOctagon,
  AlertTriangle,
  ArrowRight,
  CheckCircle,
  Clock,
  Compass,
  Database,
  ExternalLink,
  Eye,
  FileCheck,
  FileText,
  Filter,
  Fingerprint,
  GitBranch,
  GitCommit,
  GitMerge,
  Hash,
  HelpCircle,
  Layers,
  Link,
  Lock,
  Network,
  RefreshCw,
  RotateCcw,
  Scale,
  Search,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Sliders,
  Terminal,
  TrendingDown,
  TrendingUp,
  XCircle,
  Zap,
} from 'lucide-react';

export default function TrustAnalyticsCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('incidents'); // 'incidents', 'correlation', 'hypotheses', 'timeline', 'blast_radius', 'resolution'
  const [searchQuery, setSearchQuery] = useState('');
  const [filterSeverity, setFilterSeverity] = useState('all');
  const [filterCategory, setFilterCategory] = useState('all');
  const [selectedIncidentId, setSelectedIncidentId] = useState('inc-9f20-a881');

  // KPI metadata
  const [kpiStats] = useState({
    stageId: 'HZN-353-TRUST-ANALYTICS',
    safetyInvariant: 'HZN-353-SAFE-CORRELATION',
    maxOfflineRequestsBudget: 0,
    executionAuthorized: false,
    totalIncidents: 3,
    criticalIncidents: 1,
    maxPriorityScore: 95.0,
    activeHypotheses: 6,
    totalBlastNodes: 4,
    recertificationRequired: true,
  });

  // Sample Incidents
  const [incidents, setIncidents] = useState([
    {
      id: 'inc-9f20-a881',
      title: 'Immutable Evidence Corruption in Canonical Registry',
      category: 'immutable_corruption',
      severity: 'critical',
      status: 'resolution_proposed',
      priorityScore: 95.0,
      priorityRationale:
        '[CRITICAL INVARIANT] Immutable corruption on canonical evidence (+50.0); Downstream blast radius of 3 nodes (+10.0); Requires recertification (+10.0); High hypothesis confidence 0.95 (+5.0) => Final Priority Score: 95.0/100.0',
      firstObserved: '2026-10-24 14:12:00 UTC',
      lastObserved: '2026-10-24 14:15:30 UTC',
      affectedEntities: ['evidence_record:ev-9901', 'finding_conclusion:fc-3301', 'workflow_certification:cert-8802'],
      rootEntity: 'evidence_record:ev-9901',
      linkedRepairId: 'prop-351-rep-04',
      resolutionMet: [
        "Stage 351 repair 'prop-351-rep-04' succeeded and verified",
        'All post-repair verification checks passed',
        'Downstream blast-radius nodes revalidated',
      ],
      remainingLimitations: [],
    },
    {
      id: 'inc-4c11-b219',
      title: 'Audit Chain Sequence Discontinuity in Scheduler Daemon',
      category: 'audit_discontinuity',
      severity: 'high',
      status: 'under_investigation',
      priorityScore: 78.5,
      priorityRationale:
        'High severity audit discontinuity (+35.0); Affected scope: 2 entities (+6.0); Core subsystem involvement (+10.0); Diagnostic hypothesis under investigation (+1.0) => Final Priority Score: 78.5/100.0',
      firstObserved: '2026-10-24 15:01:10 UTC',
      lastObserved: '2026-10-24 15:02:40 UTC',
      affectedEntities: ['scheduled_task:t-8120', 'runtime_event:re-109'],
      rootEntity: 'scheduled_task:t-8120',
      linkedRepairId: null,
      resolutionMet: [],
      remainingLimitations: ['Awaiting core daemon thread dump reconciliation'],
    },
    {
      id: 'inc-1e08-d442',
      title: 'State Transition Reconciliation Lag in Coverage Snapshot',
      category: 'state_inconsistency',
      severity: 'medium',
      status: 'open',
      priorityScore: 48.0,
      priorityRationale:
        'Moderate severity inconsistency (+20.0); Affected scope: 1 entity (+3.0); Peripheral subsystem (+5.0) => Final Priority Score: 48.0/100.0',
      firstObserved: '2026-10-24 15:45:00 UTC',
      lastObserved: '2026-10-24 15:46:12 UTC',
      affectedEntities: ['coverage_snapshot:cov-204'],
      rootEntity: 'coverage_snapshot:cov-204',
      linkedRepairId: null,
      resolutionMet: [],
      remainingLimitations: [],
    },
  ]);

  // Selected active incident
  const activeIncident = incidents.find((i) => i.id === selectedIncidentId) || incidents[0];

  // Competing Hypotheses for active incident
  const [hypotheses] = useState([
    {
      id: 'hyp-01-direct-write',
      incidentId: 'inc-9f20-a881',
      title: 'Unauthorized Out-of-Band Direct DB Mutation',
      explanation: 'A background batch maintenance task modified the evidence payload table bypassing entity validation hooks.',
      status: 'supported',
      confidenceScore: 0.95,
      supportingCount: 4,
      contradictoryCount: 0,
      discriminatingEvidence: 'Direct WAL record contains non-application connection IP',
    },
    {
      id: 'hyp-02-disk-rot',
      incidentId: 'inc-9f20-a881',
      title: 'Storage Layer Cryptographic Bit Rot / Truncation',
      explanation: 'Block-level corruption altered raw bytes on SSD partition.',
      status: 'rejected',
      confidenceScore: 0.12,
      supportingCount: 0,
      contradictoryCount: 3,
      discriminatingEvidence: 'Filesystem inode metadata and checksums confirmed uncorrupted',
    },
  ]);

  // Chronological Timeline Entries
  const [timelineEntries] = useState([
    {
      id: 'tl-1',
      time: '14:12:00.120',
      ingestTime: '14:12:00.180',
      subsystem: 'evidence_repo',
      entity: 'evidence_record:ev-9901',
      action: 'Observation: unexpected_immutable_change',
      authoritative: true,
      note: 'Initial anomalous SHA256 digest divergence detected',
    },
    {
      id: 'tl-2',
      time: '14:12:15.340',
      ingestTime: '14:12:15.390',
      subsystem: 'conclusion_engine',
      entity: 'finding_conclusion:fc-3301',
      action: 'Observation: integrity_mismatch',
      authoritative: true,
      note: 'Downstream finding marked suspicious due to corrupted backing evidence',
    },
    {
      id: 'tl-3',
      time: '14:13:00.000',
      ingestTime: '14:13:00.050',
      subsystem: 'certification_engine',
      entity: 'workflow_certification:cert-8802',
      action: 'Observation: integrity_failed',
      authoritative: true,
      note: 'Workflow certification revoked; recertification required',
    },
    {
      id: 'tl-4',
      time: '14:14:30.800',
      ingestTime: '14:14:30.820',
      subsystem: 'repair_bridge',
      entity: 'repair_proposal:prop-351-rep-04',
      action: 'Proposal Verified: Canonical state restored from authoritative event log',
      authoritative: true,
      note: 'Stage 351 repair executed and postconditions verified',
    },
  ]);

  // Downstream Blast Radius Nodes
  const [blastNodes] = useState([
    {
      entity: 'finding_conclusion:fc-3301',
      distance: 1,
      impactStatus: 'revalidated',
      trustState: 'verified',
      reason: 'Revalidated following Stage 351 canonical restoration',
    },
    {
      entity: 'coverage_snapshot:cov-901',
      distance: 1,
      impactStatus: 'revalidated',
      trustState: 'verified',
      reason: 'Coverage gap closed following evidence recomputation',
    },
    {
      entity: 'workflow_certification:cert-8802',
      distance: 2,
      impactStatus: 'revalidation_required',
      trustState: 'requires_review',
      reason: 'Workflow certification requires scheduled recertification pass',
    },
  ]);

  const getSeverityBadge = (sev) => {
    switch (sev) {
      case 'critical':
        return <span className="px-2 py-0.5 rounded text-xs font-bold bg-red-950 text-red-300 border border-red-800">CRITICAL</span>;
      case 'high':
        return <span className="px-2 py-0.5 rounded text-xs font-bold bg-amber-950 text-amber-300 border border-amber-800">HIGH</span>;
      case 'medium':
        return <span className="px-2 py-0.5 rounded text-xs font-bold bg-yellow-950 text-yellow-300 border border-yellow-800">MEDIUM</span>;
      default:
        return <span className="px-2 py-0.5 rounded text-xs font-bold bg-slate-800 text-slate-300">LOW</span>;
    }
  };

  const getStatusBadge = (st) => {
    switch (st) {
      case 'resolved':
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-emerald-950 text-emerald-300 border border-emerald-800">RESOLVED</span>;
      case 'resolved_with_limitations':
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-blue-950 text-blue-300 border border-blue-800">RESOLVED (W/ LIMITS)</span>;
      case 'resolution_proposed':
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-purple-950 text-purple-300 border border-purple-800">RESOLUTION PROPOSED</span>;
      case 'under_investigation':
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-cyan-950 text-cyan-300 border border-cyan-800">INVESTIGATING</span>;
      case 'reopened':
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-rose-950 text-rose-300 border border-rose-800">REOPENED</span>;
      default:
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-slate-800 text-slate-300 border border-slate-700">OPEN</span>;
    }
  };

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 font-sans">
      {/* Header Banner */}
      <div className="border-b border-slate-800 bg-slate-900/80 px-6 py-4 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <ShieldAlert className="w-6 h-6 text-indigo-400" />
            <h1 className="text-xl font-bold tracking-tight text-white">
              Investigation Trust Analytics & Incident Correlation Cockpit
            </h1>
            <span className="ml-2 px-2 py-0.5 text-xs font-mono bg-indigo-950 text-indigo-300 border border-indigo-800 rounded">
              STAGE 353
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Deterministic multi-signal correlation, competing root-cause hypotheses, timeline reconstruction, and controlled resolution.
          </p>
        </div>

        {/* Safety Invariant Badges */}
        <div className="flex flex-wrap items-center gap-2 text-xs font-mono">
          <div className="flex items-center gap-1.5 px-3 py-1 rounded bg-slate-800 border border-slate-700">
            <Lock className="w-3.5 h-3.5 text-emerald-400" />
            <span className="text-slate-400">Offline Budget:</span>
            <span className="font-bold text-emerald-400">{kpiStats.maxOfflineRequestsBudget}</span>
          </div>
          <div className="flex items-center gap-1.5 px-3 py-1 rounded bg-slate-800 border border-slate-700">
            <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
            <span className="text-slate-400">Execution Auth:</span>
            <span className="font-bold text-emerald-400">{kpiStats.executionAuthorized ? 'True' : 'False'}</span>
          </div>
          <div className="flex items-center gap-1.5 px-3 py-1 rounded bg-indigo-950/60 border border-indigo-800/80">
            <Activity className="w-3.5 h-3.5 text-indigo-400" />
            <span className="text-indigo-300 font-semibold">{kpiStats.safetyInvariant}</span>
          </div>
        </div>
      </div>

      {/* KPI Stats Strip */}
      <div className="grid grid-cols-2 md:grid-cols-6 gap-3 p-4 bg-slate-900/40 border-b border-slate-800/80 text-xs">
        <div className="bg-slate-900 p-3 rounded border border-slate-800">
          <span className="text-slate-400 block mb-1">Active Incidents</span>
          <span className="text-lg font-bold text-white">{kpiStats.totalIncidents}</span>
        </div>
        <div className="bg-slate-900 p-3 rounded border border-slate-800">
          <span className="text-slate-400 block mb-1">Critical Severity</span>
          <span className="text-lg font-bold text-red-400">{kpiStats.criticalIncidents}</span>
        </div>
        <div className="bg-slate-900 p-3 rounded border border-slate-800">
          <span className="text-slate-400 block mb-1">Max Priority Score</span>
          <span className="text-lg font-bold text-amber-400">{kpiStats.maxPriorityScore.toFixed(1)}/100</span>
        </div>
        <div className="bg-slate-900 p-3 rounded border border-slate-800">
          <span className="text-slate-400 block mb-1">Active Hypotheses</span>
          <span className="text-lg font-bold text-cyan-400">{kpiStats.activeHypotheses}</span>
        </div>
        <div className="bg-slate-900 p-3 rounded border border-slate-800">
          <span className="text-slate-400 block mb-1">Blast Radius Nodes</span>
          <span className="text-lg font-bold text-purple-400">{kpiStats.totalBlastNodes}</span>
        </div>
        <div className="bg-slate-900 p-3 rounded border border-slate-800">
          <span className="text-slate-400 block mb-1">Recertification Pass</span>
          <span className="text-lg font-bold text-rose-400">{kpiStats.recertificationRequired ? 'REQUIRED' : 'CLEAN'}</span>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex border-b border-slate-800 px-6 bg-slate-900/60">
        <button
          onClick={() => setActiveTab('incidents')}
          className={`flex items-center gap-2 py-3 px-4 text-xs font-semibold border-b-2 transition-colors ${
            activeTab === 'incidents'
              ? 'border-indigo-500 text-indigo-400 bg-slate-900'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <AlertOctagon className="w-4 h-4" />
          Integrity Incidents ({incidents.length})
        </button>
        <button
          onClick={() => setActiveTab('correlation')}
          className={`flex items-center gap-2 py-3 px-4 text-xs font-semibold border-b-2 transition-colors ${
            activeTab === 'correlation'
              ? 'border-indigo-500 text-indigo-400 bg-slate-900'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Network className="w-4 h-4" />
          Multi-Signal Correlation
        </button>
        <button
          onClick={() => setActiveTab('hypotheses')}
          className={`flex items-center gap-2 py-3 px-4 text-xs font-semibold border-b-2 transition-colors ${
            activeTab === 'hypotheses'
              ? 'border-indigo-500 text-indigo-400 bg-slate-900'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Compass className="w-4 h-4" />
          Competing Hypotheses
        </button>
        <button
          onClick={() => setActiveTab('timeline')}
          className={`flex items-center gap-2 py-3 px-4 text-xs font-semibold border-b-2 transition-colors ${
            activeTab === 'timeline'
              ? 'border-indigo-500 text-indigo-400 bg-slate-900'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Clock className="w-4 h-4" />
          Event Timeline
        </button>
        <button
          onClick={() => setActiveTab('blast_radius')}
          className={`flex items-center gap-2 py-3 px-4 text-xs font-semibold border-b-2 transition-colors ${
            activeTab === 'blast_radius'
              ? 'border-indigo-500 text-indigo-400 bg-slate-900'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <GitBranch className="w-4 h-4" />
          Blast Radius DAG
        </button>
        <button
          onClick={() => setActiveTab('resolution')}
          className={`flex items-center gap-2 py-3 px-4 text-xs font-semibold border-b-2 transition-colors ${
            activeTab === 'resolution'
              ? 'border-indigo-500 text-indigo-400 bg-slate-900'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <FileCheck className="w-4 h-4" />
          10-Point Resolution Contract
        </button>
      </div>

      {/* Main Content Viewport */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        {/* Tab 1: Incidents View */}
        {activeTab === 'incidents' && (
          <div className="space-y-4">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
              <div className="flex items-center gap-2 flex-1 max-w-md">
                <Search className="w-4 h-4 text-slate-500" />
                <input
                  type="text"
                  placeholder="Search incidents by entity, title, or category..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-800 rounded px-3 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div className="flex items-center gap-3 text-xs">
                <div className="flex items-center gap-1.5">
                  <Filter className="w-3.5 h-3.5 text-slate-400" />
                  <span className="text-slate-400">Severity:</span>
                  <select
                    value={filterSeverity}
                    onChange={(e) => setFilterSeverity(e.target.value)}
                    className="bg-slate-900 border border-slate-800 rounded px-2 py-1 text-slate-200 focus:outline-none"
                  >
                    <option value="all">All Severities</option>
                    <option value="critical">Critical</option>
                    <option value="high">High</option>
                    <option value="medium">Medium</option>
                  </select>
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-4">
              {incidents.map((inc) => (
                <div
                  key={inc.id}
                  onClick={() => setSelectedIncidentId(inc.id)}
                  className={`p-4 rounded border transition-all cursor-pointer ${
                    selectedIncidentId === inc.id
                      ? 'bg-slate-900/90 border-indigo-500 shadow-lg shadow-indigo-950/30'
                      : 'bg-slate-900/40 border-slate-800 hover:border-slate-700'
                  }`}
                >
                  <div className="flex flex-col md:flex-row md:items-center justify-between gap-2 mb-2">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-semibold text-slate-400">{inc.id}</span>
                      <h3 className="font-semibold text-sm text-white">{inc.title}</h3>
                    </div>
                    <div className="flex items-center gap-2">
                      {getSeverityBadge(inc.severity)}
                      {getStatusBadge(inc.status)}
                      <div className="px-2 py-0.5 rounded text-xs font-mono font-bold bg-amber-950/80 text-amber-300 border border-amber-800">
                        Score: {inc.priorityScore.toFixed(1)}
                      </div>
                    </div>
                  </div>

                  <p className="text-xs text-slate-300 mb-3 bg-slate-950/50 p-2.5 rounded border border-slate-800/80 font-mono">
                    {inc.priorityRationale}
                  </p>

                  <div className="flex flex-wrap items-center justify-between text-xs text-slate-400 border-t border-slate-800/60 pt-2">
                    <div className="flex items-center gap-4">
                      <span>
                        <span className="text-slate-500">Root:</span>{' '}
                        <span className="text-indigo-400 font-mono">{inc.rootEntity}</span>
                      </span>
                      <span>
                        <span className="text-slate-500">Scope:</span>{' '}
                        <span className="text-slate-300">{inc.affectedEntities.length} entities</span>
                      </span>
                      <span>
                        <span className="text-slate-500">Observed:</span> {inc.firstObserved}
                      </span>
                    </div>

                    <div className="flex items-center gap-1.5 text-indigo-400 font-semibold hover:underline">
                      <span>Investigate Incident</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Tab 2: Multi-Signal Correlation */}
        {activeTab === 'correlation' && (
          <div className="space-y-4">
            <div className="bg-slate-900 p-4 rounded border border-slate-800">
              <h3 className="text-sm font-semibold text-white mb-1">
                Deterministic Multi-Signal Correlation Ruleset (v1.0.0)
              </h3>
              <p className="text-xs text-slate-400 mb-4">
                Observations are clustered deterministically over 5 orthogonal signals. Causation is never asserted from temporal proximity alone.
              </p>

              <div className="grid grid-cols-1 md:grid-cols-5 gap-3 text-xs">
                <div className="p-3 rounded bg-slate-950 border border-slate-800">
                  <div className="flex items-center gap-1.5 font-bold text-indigo-400 mb-1">
                    <GitCommit className="w-3.5 h-3.5" /> Direct Lineage
                  </div>
                  <p className="text-slate-400">Shared transaction or authoritative event reference.</p>
                </div>
                <div className="p-3 rounded bg-slate-950 border border-slate-800">
                  <div className="flex items-center gap-1.5 font-bold text-cyan-400 mb-1">
                    <GitBranch className="w-3.5 h-3.5" /> DAG Dependencies
                  </div>
                  <p className="text-slate-400">Parent-child edges verified via MonitoredAssetRegistry.</p>
                </div>
                <div className="p-3 rounded bg-slate-950 border border-slate-800">
                  <div className="flex items-center gap-1.5 font-bold text-amber-400 mb-1">
                    <Clock className="w-3.5 h-3.5" /> Temporal Window
                  </div>
                  <p className="text-slate-400">Bounded sliding window (delta t &lt;= 60.0s).</p>
                </div>
                <div className="p-3 rounded bg-slate-950 border border-slate-800">
                  <div className="flex items-center gap-1.5 font-bold text-purple-400 mb-1">
                    <Layers className="w-3.5 h-3.5" /> Subsystem Context
                  </div>
                  <p className="text-slate-400">Coincident detections within shared subsystem boundary.</p>
                </div>
                <div className="p-3 rounded bg-slate-950 border border-slate-800">
                  <div className="flex items-center gap-1.5 font-bold text-red-400 mb-1">
                    <AlertTriangle className="w-3.5 h-3.5" /> Contradictory Authority
                  </div>
                  <p className="text-slate-400">Identifies conflicting state claims across subsystem authorities.</p>
                </div>
              </div>
            </div>

            {/* Active Incident Links Table */}
            <div className="bg-slate-900 p-4 rounded border border-slate-800">
              <h4 className="text-xs font-semibold text-slate-300 uppercase tracking-wider mb-3">
                Correlated Observation Links: {activeIncident.id}
              </h4>
              <div className="space-y-2 text-xs font-mono">
                <div className="p-2.5 rounded bg-slate-950 border border-slate-800 flex items-center justify-between">
                  <div>
                    <span className="text-indigo-400 font-bold">[DIRECT_LINEAGE]</span>{' '}
                    <span className="text-white">evidence_record:ev-9901</span> &rarr;{' '}
                    <span className="text-slate-300">finding_conclusion:fc-3301</span>
                    <p className="text-slate-500 text-[11px] mt-0.5">Shared event ref 'tx-9f20-commit-01'</p>
                  </div>
                  <span className="text-emerald-400 font-bold">Deterministic</span>
                </div>
                <div className="p-2.5 rounded bg-slate-950 border border-slate-800 flex items-center justify-between">
                  <div>
                    <span className="text-cyan-400 font-bold">[DEPENDENCY_LINKED]</span>{' '}
                    <span className="text-white">finding_conclusion:fc-3301</span> &rarr;{' '}
                    <span className="text-slate-300">workflow_certification:cert-8802</span>
                    <p className="text-slate-500 text-[11px] mt-0.5">Structural edge: Finding downstream to Certification</p>
                  </div>
                  <span className="text-emerald-400 font-bold">Deterministic</span>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Tab 3: Competing Hypotheses */}
        {activeTab === 'hypotheses' && (
          <div className="space-y-4">
            <div className="bg-slate-900 p-4 rounded border border-slate-800">
              <h3 className="text-sm font-semibold text-white mb-1">
                Competing Root-Cause Hypotheses for {activeIncident.id}
              </h3>
              <p className="text-xs text-slate-400 mb-4">
                Hypotheses must preserve uncertainty until discriminating evidence confirms causation.
              </p>

              <div className="space-y-3">
                {hypotheses.map((h) => (
                  <div
                    key={h.id}
                    className={`p-4 rounded border ${
                      h.status === 'supported'
                        ? 'bg-slate-950 border-emerald-800/80'
                        : 'bg-slate-950/60 border-slate-800'
                    }`}
                  >
                    <div className="flex flex-col md:flex-row md:items-center justify-between gap-2 mb-2">
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-xs font-semibold text-slate-400">{h.id}</span>
                        <h4 className="font-semibold text-sm text-white">{h.title}</h4>
                      </div>
                      <div className="flex items-center gap-2">
                        <span
                          className={`px-2 py-0.5 rounded text-xs font-bold ${
                            h.status === 'supported'
                              ? 'bg-emerald-950 text-emerald-300 border border-emerald-800'
                              : 'bg-slate-800 text-slate-400'
                          }`}
                        >
                          {h.status.toUpperCase()}
                        </span>
                        <span className="font-mono text-xs font-bold text-indigo-400 bg-indigo-950 px-2 py-0.5 rounded border border-indigo-800">
                          Confidence: {(h.confidenceScore * 100).toFixed(0)}%
                        </span>
                      </div>
                    </div>

                    <p className="text-xs text-slate-300 mb-3">{h.explanation}</p>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-xs bg-slate-900/60 p-2.5 rounded border border-slate-800/60">
                      <div>
                        <span className="text-slate-400 block mb-0.5 font-semibold">Evidence Ratio:</span>
                        <span className="text-emerald-400 font-mono">{h.supportingCount} Supporting</span>
                        <span className="text-slate-500 mx-2">/</span>
                        <span className="text-red-400 font-mono">{h.contradictoryCount} Contradictory</span>
                      </div>
                      <div>
                        <span className="text-slate-400 block mb-0.5 font-semibold">Discriminating Evidence:</span>
                        <span className="text-slate-300 font-mono text-[11px]">{h.discriminatingEvidence}</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Tab 4: Chronological Event Timeline */}
        {activeTab === 'timeline' && (
          <div className="space-y-4">
            <div className="bg-slate-900 p-4 rounded border border-slate-800">
              <div className="flex items-center justify-between mb-3">
                <h3 className="text-sm font-semibold text-white">Chronological Event Timeline</h3>
                <span className="text-xs font-mono text-slate-400">Preserving Ingestion vs Event Uncertainty</span>
              </div>

              <div className="space-y-3 relative before:absolute before:inset-0 before:left-3 before:w-0.5 before:bg-slate-800">
                {timelineEntries.map((e, idx) => (
                  <div key={e.id} className="relative pl-8 text-xs">
                    <div className="absolute left-1.5 top-1.5 w-3 h-3 rounded-full bg-indigo-500 border-2 border-slate-900" />
                    <div className="p-3 rounded bg-slate-950 border border-slate-800">
                      <div className="flex flex-col md:flex-row md:items-center justify-between gap-1 mb-1">
                        <span className="font-semibold text-white">{e.action}</span>
                        <div className="flex items-center gap-2 font-mono text-[11px] text-slate-400">
                          <span>Event: {e.time}</span>
                          <span>&bull;</span>
                          <span>Ingest: {e.ingestTime}</span>
                        </div>
                      </div>
                      <div className="flex items-center gap-3 text-slate-400 mb-1">
                        <span className="font-mono text-indigo-400">{e.entity}</span>
                        <span>&bull;</span>
                        <span className="text-slate-500">Subsystem: {e.subsystem}</span>
                      </div>
                      <p className="text-slate-300 text-[11px]">{e.note}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Tab 5: Blast Radius DAG */}
        {activeTab === 'blast_radius' && (
          <div className="space-y-4">
            <div className="bg-slate-900 p-4 rounded border border-slate-800">
              <div className="flex items-center justify-between mb-3">
                <div>
                  <h3 className="text-sm font-semibold text-white">
                    Downstream Blast Radius Impact Map ({blastNodes.length} Impacted Nodes)
                  </h3>
                  <p className="text-xs text-slate-400">
                    Bounded DAG traversal (max depth 15) tracking compromised findings and certification revocations.
                  </p>
                </div>
                <div className="px-3 py-1 rounded bg-rose-950 border border-rose-800 text-xs font-bold text-rose-300">
                  RECERTIFICATION REQUIRED
                </div>
              </div>

              <div className="space-y-2 text-xs">
                {blastNodes.map((n, idx) => (
                  <div key={idx} className="p-3 rounded bg-slate-950 border border-slate-800 flex flex-col md:flex-row md:items-center justify-between gap-2">
                    <div>
                      <div className="flex items-center gap-2 font-mono">
                        <span className="text-white font-bold">{n.entity}</span>
                        <span className="text-slate-500 font-semibold">(Hop Distance: {n.distance})</span>
                      </div>
                      <p className="text-slate-400 text-[11px] mt-0.5">{n.reason}</p>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="px-2 py-0.5 rounded text-[11px] font-mono font-semibold bg-indigo-950 text-indigo-300 border border-indigo-800">
                        {n.trustState.toUpperCase()}
                      </span>
                      <span
                        className={`px-2 py-0.5 rounded text-[11px] font-mono font-bold ${
                          n.impactStatus === 'revalidated'
                            ? 'bg-emerald-950 text-emerald-300 border border-emerald-800'
                            : 'bg-rose-950 text-rose-300 border border-rose-800'
                        }`}
                      >
                        {n.impactStatus.toUpperCase()}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Tab 6: 10-Point Resolution Contract */}
        {activeTab === 'resolution' && (
          <div className="space-y-4">
            <div className="bg-slate-900 p-4 rounded border border-slate-800">
              <h3 className="text-sm font-semibold text-white mb-1">
                Controlled Incident Lifecycle & 10-Point Resolution Contract
              </h3>
              <p className="text-xs text-slate-400 mb-4">
                An incident cannot transition to RESOLVED without satisfying all 10 invariant conditions.
              </p>

              <div className="space-y-2 text-xs">
                {[
                  { id: 'R1', name: 'State Eligibility', desc: 'Current state is RESOLUTION_PROPOSED or RESOLVED_WITH_LIMITATIONS', met: true },
                  { id: 'R2', name: 'Verified Repair Execution', desc: 'Stage 351 repair proposal succeeded and postconditions verified', met: true },
                  { id: 'R3', name: 'Root Entity Post-Repair Check', desc: 'Authoritative entity has verified passing integrity check', met: true },
                  { id: 'R4', name: 'Downstream Blast Radius Addressed', desc: 'All downstream findings and snapshots revalidated or documented', met: true },
                  { id: 'R5', name: 'Zero Unaddressed Discrepancies', desc: 'No active contradictory observations pending on affected records', met: true },
                  { id: 'R6', name: 'Recertification Pass Scheduled', desc: 'Workflow recertification scheduled following conclusion invalidations', met: true },
                  { id: 'R7', name: 'Authoritative Root-Cause Accepted', desc: 'Diagnostic hypothesis reached SUPPORTED status with confidence >= 0.7', met: true },
                  { id: 'R8', name: 'Explainable Rationale Documented', desc: 'Comprehensive priority and diagnostic rationale recorded', met: true },
                  { id: 'R9', name: 'Operator Sign-Off Attribution', desc: 'Explicit human operator approval recorded with audit trail', met: true },
                  { id: 'R10', name: 'Zero Offline Requests Budget', desc: 'Strict offline safety invariant maintained throughout resolution', met: true },
                ].map((crit) => (
                  <div key={crit.id} className="p-2.5 rounded bg-slate-950 border border-slate-800 flex items-center justify-between">
                    <div className="flex items-center gap-2.5">
                      <CheckCircle className="w-4 h-4 text-emerald-400" />
                      <div>
                        <span className="font-bold text-white">[{crit.id}] {crit.name}</span>
                        <p className="text-slate-400 text-[11px]">{crit.desc}</p>
                      </div>
                    </div>
                    <span className="font-mono text-emerald-400 font-bold text-[11px]">VERIFIED</span>
                  </div>
                ))}
              </div>

              <div className="mt-6 p-4 rounded bg-slate-950 border border-indigo-900/60 flex items-center justify-between">
                <div>
                  <h4 className="text-xs font-bold text-white mb-0.5">Final Resolution Status</h4>
                  <p className="text-xs text-slate-400">All 10 resolution criteria satisfied. Ready for operator finalization.</p>
                </div>
                <button className="px-4 py-2 rounded bg-indigo-600 hover:bg-indigo-500 text-white font-semibold text-xs shadow-md shadow-indigo-950 transition-colors">
                  Authorize & Finalize Resolution
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
