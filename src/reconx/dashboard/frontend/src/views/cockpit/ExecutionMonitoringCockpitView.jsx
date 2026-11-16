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
  Network,
  PauseCircle,
  PlayCircle,
  RefreshCw,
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

export default function ExecutionMonitoringCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview'); // 'overview', 'checkpoints', 'deviations', 'health', 'replanning'
  const [searchQuery, setSearchQuery] = useState('');

  // Stats KPI
  const [stats] = useState({
    investigationId: 'inv-349-live-01',
    portfolioId: 'port-e8a1-42b9',
    overallHealth: 'HEALTHY',
    planValidity: 'VALID',
    compositeHealthScore: 0.94,
    approvedRequestBudget: 10,
    actualRequestsConsumed: 4,
    reservedRequests: 2,
    remainingCapacity: 4,
    maxOfflineBudget: 0,
    activeCheckpointsCount: 6,
    activeDeviationsCount: 1,
    replanningAttempts: 1,
    isPaused: false,
  });

  // Mock Checkpoints
  const [checkpoints] = useState([
    {
      task_id: 'task-auth-bypass-01',
      candidate_id: 'cand-auth-01',
      strategy_id: 'strat-tmpl-oauth',
      state: 'completed',
      actual_requests: 2,
      elapsed_time_sec: 1.45,
      security_conclusion: 'supported',
      evidence_hashes: ['sha256-e91b...'],
      prerequisites_satisfied: true,
    },
    {
      task_id: 'task-jwt-none-alg-02',
      candidate_id: 'cand-jwt-02',
      strategy_id: 'strat-tmpl-jwt',
      state: 'running',
      actual_requests: 1,
      elapsed_time_sec: 0.85,
      security_conclusion: 'not_evaluated',
      evidence_hashes: [],
      prerequisites_satisfied: true,
    },
    {
      task_id: 'task-idor-profile-03',
      candidate_id: 'cand-idor-03',
      strategy_id: 'strat-tmpl-idor',
      state: 'pending',
      actual_requests: 0,
      elapsed_time_sec: 0.0,
      security_conclusion: 'not_evaluated',
      evidence_hashes: [],
      prerequisites_satisfied: false,
    },
  ]);

  // Mock Deviations
  const [deviations] = useState([
    {
      deviation_id: 'dev-budget-warn-01',
      category: 'budget_deviation',
      severity: 'medium',
      expected_condition: 'requests <= 2 for task-jwt-none-alg-02',
      observed_condition: 'consumed 1 request, 1 reserved',
      recommended_action: 'continue',
      requires_human_review: false,
    },
  ]);

  // Mock Health Dimensions
  const [healthDimensions] = useState([
    { name: 'authorization_validity', score: 1.0, status: 'HEALTHY', desc: 'Active JWT session unexpired & verified' },
    { name: 'scope_consistency', score: 1.0, status: 'HEALTHY', desc: 'All targets strictly within authorized wildcards' },
    { name: 'budget_feasibility', score: 0.85, status: 'HEALTHY', desc: '4/10 requests used, capacity sufficient' },
    { name: 'dependency_readiness', score: 0.90, status: 'HEALTHY', desc: 'Downstream DAG prerequisites resolved' },
    { name: 'task_progress', score: 0.95, status: 'HEALTHY', desc: 'Telemetry active; no stalls > 30s' },
    { name: 'evidence_integrity', score: 1.0, status: 'HEALTHY', desc: 'SHA-256 hashes cryptographically confirmed' },
    { name: 'coverage_progress', score: 0.88, status: 'HEALTHY', desc: 'CRIT-AUTH-01 resolved with positive proof' },
    { name: 'monitoring_completeness', score: 1.0, status: 'HEALTHY', desc: 'Zero corrupted or missing events' },
    { name: 'cleanup_obligations', score: 1.0, status: 'HEALTHY', desc: 'Zero orphaned test artifacts' },
    { name: 'pending_reviews', score: 0.90, status: 'HEALTHY', desc: 'Operator review queue clear' },
  ]);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-bold text-white tracking-tight">Execution Monitoring Cockpit</h1>
            <span className="px-2.5 py-0.5 rounded-full text-xs font-medium bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              Stage 349 Active
            </span>
            <span className="px-2.5 py-0.5 rounded-full text-xs font-mono bg-blue-500/10 text-blue-400 border border-blue-500/20">
              HZN-349-EXECUTION-MONITORING
            </span>
          </div>
          <p className="text-sm text-slate-400 mt-1">
            Live telemetry monitoring, dynamic resource reconciliation, deterministic deviation analysis & safe replanning.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button className="flex items-center gap-2 px-3 py-1.5 rounded-lg border border-slate-700 bg-slate-800 text-sm font-medium text-slate-200 hover:bg-slate-700 transition-colors">
            <RefreshCw className="w-4 h-4 text-slate-400" />
            Refresh Telemetry
          </button>
          <button className="flex items-center gap-2 px-3 py-1.5 rounded-lg border border-amber-500/30 bg-amber-500/10 text-sm font-medium text-amber-400 hover:bg-amber-500/20 transition-colors">
            <PauseCircle className="w-4 h-4 text-amber-400" />
            Guard Pause
          </button>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="p-4 rounded-xl border border-slate-800 bg-slate-900/50">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-400">Investigation Health</span>
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-2xl font-bold text-emerald-400">{stats.overallHealth}</span>
            <span className="text-xs text-slate-400">{(stats.compositeHealthScore * 100).toFixed(0)}% score</span>
          </div>
          <p className="text-xs text-slate-400 mt-1">Non-masking invariant enforced</p>
        </div>

        <div className="p-4 rounded-xl border border-slate-800 bg-slate-900/50">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-400">Request Budget</span>
            <Zap className="w-4 h-4 text-amber-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-2xl font-bold text-white">{stats.actualRequestsConsumed} / {stats.approvedRequestBudget}</span>
            <span className="text-xs text-emerald-400">{stats.remainingCapacity} avail</span>
          </div>
          <p className="text-xs text-slate-400 mt-1">Ceiling &le; 10 | Offline budget = 0</p>
        </div>

        <div className="p-4 rounded-xl border border-slate-800 bg-slate-900/50">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-400">Active Checkpoints</span>
            <Activity className="w-4 h-4 text-blue-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-2xl font-bold text-white">{stats.activeCheckpointsCount}</span>
            <span className="text-xs text-slate-400">tasks monitored</span>
          </div>
          <p className="text-xs text-slate-400 mt-1">Deduplicated event stream</p>
        </div>

        <div className="p-4 rounded-xl border border-slate-800 bg-slate-900/50">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-400">Runtime Deviations</span>
            <AlertTriangle className="w-4 h-4 text-yellow-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-2xl font-bold text-yellow-400">{stats.activeDeviationsCount}</span>
            <span className="text-xs text-slate-400">under control</span>
          </div>
          <p className="text-xs text-slate-400 mt-1">Anti-oscillation guard &le; 3</p>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="border-b border-slate-800 flex gap-6">
        {[
          { id: 'overview', label: 'Live Telemetry' },
          { id: 'checkpoints', label: 'Task Checkpoints' },
          { id: 'deviations', label: 'Deviations Feed' },
          { id: 'health', label: '10D Health Breakdown' },
          { id: 'replanning', label: 'Safe Replanning Review' },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`pb-3 text-sm font-medium transition-colors relative ${
              activeTab === tab.id ? 'text-white' : 'text-slate-400 hover:text-slate-300'
            }`}
          >
            {tab.label}
            {activeTab === tab.id && (
              <span className="absolute bottom-0 left-0 right-0 h-0.5 bg-blue-500 rounded-full" />
            )}
          </button>
        ))}
      </div>

      {/* Tab Contents */}
      {activeTab === 'overview' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="p-5 rounded-xl border border-slate-800 bg-slate-900/40 space-y-4">
            <h3 className="text-base font-semibold text-white flex items-center gap-2">
              <Zap className="w-4 h-4 text-amber-400" />
              Dynamic Resource Accounting Meter
            </h3>
            <div className="space-y-3">
              <div>
                <div className="flex justify-between text-xs text-slate-400 mb-1">
                  <span>Actual Requests Consumed</span>
                  <span className="text-white font-medium">{stats.actualRequestsConsumed} / {stats.approvedRequestBudget}</span>
                </div>
                <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                  <div className="h-full bg-amber-500 rounded-full" style={{ width: `${(stats.actualRequestsConsumed / stats.approvedRequestBudget) * 100}%` }} />
                </div>
              </div>

              <div>
                <div className="flex justify-between text-xs text-slate-400 mb-1">
                  <span>Reserved Requests</span>
                  <span className="text-white font-medium">{stats.reservedRequests} requests</span>
                </div>
                <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                  <div className="h-full bg-blue-500 rounded-full" style={{ width: `${(stats.reservedRequests / stats.approvedRequestBudget) * 100}%` }} />
                </div>
              </div>

              <div className="p-3 rounded-lg border border-slate-800 bg-slate-900 text-xs text-slate-400 space-y-1">
                <div className="flex justify-between">
                  <span>Safety Invariant:</span>
                  <span className="text-emerald-400 font-mono">HZN-349-SAFE-MONITORING</span>
                </div>
                <div className="flex justify-between">
                  <span>Max Offline Network Requests:</span>
                  <span className="text-slate-200 font-mono">0 (Zero traffic)</span>
                </div>
                <div className="flex justify-between">
                  <span>Concurrent Capacity Double-Count Guard:</span>
                  <span className="text-emerald-400">ACTIVE</span>
                </div>
              </div>
            </div>
          </div>

          <div className="p-5 rounded-xl border border-slate-800 bg-slate-900/40 space-y-4">
            <h3 className="text-base font-semibold text-white flex items-center gap-2">
              <Shield className="w-4 h-4 text-emerald-400" />
              Safety & Invariant Status
            </h3>
            <div className="space-y-2 text-xs">
              <div className="p-2.5 rounded-lg border border-emerald-500/20 bg-emerald-500/5 flex items-center justify-between">
                <span className="text-slate-300">Non-Masking Health Invariant</span>
                <span className="text-emerald-400 font-medium">PASSED</span>
              </div>
              <div className="p-2.5 rounded-lg border border-emerald-500/20 bg-emerald-500/5 flex items-center justify-between">
                <span className="text-slate-300">Read-Only Replanning Model</span>
                <span className="text-emerald-400 font-medium">PASSED (execution_authorized=False)</span>
              </div>
              <div className="p-2.5 rounded-lg border border-emerald-500/20 bg-emerald-500/5 flex items-center justify-between">
                <span className="text-slate-300">Zero Target Substitution</span>
                <span className="text-emerald-400 font-medium">PASSED (marks_criterion_covered=False)</span>
              </div>
              <div className="p-2.5 rounded-lg border border-emerald-500/20 bg-emerald-500/5 flex items-center justify-between">
                <span className="text-slate-300">Event Stream Deduplication</span>
                <span className="text-emerald-400 font-medium">SHA-256 Fingerprinted</span>
              </div>
            </div>
          </div>
        </div>
      )}

      {activeTab === 'checkpoints' && (
        <div className="rounded-xl border border-slate-800 bg-slate-900/50 overflow-hidden">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="border-b border-slate-800 text-slate-400 font-medium bg-slate-900">
                <th className="p-3">Task ID</th>
                <th className="p-3">Strategy ID</th>
                <th className="p-3">State</th>
                <th className="p-3">Requests</th>
                <th className="p-3">Elapsed (s)</th>
                <th className="p-3">Security Conclusion</th>
                <th className="p-3">Evidence</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 text-slate-300">
              {checkpoints.map((cp) => (
                <tr key={cp.task_id} className="hover:bg-slate-800/30">
                  <td className="p-3 font-mono font-medium text-white">{cp.task_id}</td>
                  <td className="p-3 font-mono text-slate-400">{cp.strategy_id}</td>
                  <td className="p-3">
                    <span className={`px-2 py-0.5 rounded text-[10px] font-semibold ${
                      cp.state === 'completed' ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20' :
                      cp.state === 'running' ? 'bg-blue-500/10 text-blue-400 border border-blue-500/20' :
                      'bg-slate-500/10 text-slate-400 border border-slate-500/20'
                    }`}>
                      {cp.state.toUpperCase()}
                    </span>
                  </td>
                  <td className="p-3">{cp.actual_requests}</td>
                  <td className="p-3">{cp.elapsed_time_sec}s</td>
                  <td className="p-3">
                    <span className="font-mono text-slate-300">{cp.security_conclusion}</span>
                  </td>
                  <td className="p-3 text-slate-400 font-mono">
                    {cp.evidence_hashes.length > 0 ? `${cp.evidence_hashes.length} verified` : 'none'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {activeTab === 'deviations' && (
        <div className="space-y-3">
          {deviations.map((dev) => (
            <div key={dev.deviation_id} className="p-4 rounded-xl border border-yellow-500/20 bg-yellow-500/5 space-y-2">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <AlertTriangle className="w-4 h-4 text-yellow-400" />
                  <span className="font-semibold text-white text-sm">{dev.category}</span>
                  <span className="px-2 py-0.5 rounded text-[10px] uppercase font-bold bg-yellow-500/10 text-yellow-400 border border-yellow-500/20">
                    {dev.severity}
                  </span>
                </div>
                <span className="text-xs text-slate-400 font-mono">{dev.deviation_id}</span>
              </div>
              <div className="grid grid-cols-2 gap-4 text-xs text-slate-300">
                <div><span className="text-slate-500">Expected:</span> {dev.expected_condition}</div>
                <div><span className="text-slate-500">Observed:</span> {dev.observed_condition}</div>
              </div>
              <div className="text-xs text-slate-400 flex items-center justify-between pt-2 border-t border-slate-800">
                <span>Recommended Action: <strong className="text-white uppercase">{dev.recommended_action}</strong></span>
                <span>Human Review: {dev.requires_human_review ? 'Required' : 'Automatic Safe'}</span>
              </div>
            </div>
          ))}
        </div>
      )}

      {activeTab === 'health' && (
        <div className="rounded-xl border border-slate-800 bg-slate-900/50 overflow-hidden">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="border-b border-slate-800 text-slate-400 font-medium bg-slate-900">
                <th className="p-3">Dimension</th>
                <th className="p-3">Score</th>
                <th className="p-3">Status</th>
                <th className="p-3">Evaluation Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 text-slate-300">
              {healthDimensions.map((dim) => (
                <tr key={dim.name} className="hover:bg-slate-800/30">
                  <td className="p-3 font-medium text-white">{dim.name}</td>
                  <td className="p-3">
                    <span className="font-mono text-emerald-400">{(dim.score * 100).toFixed(0)}%</span>
                  </td>
                  <td className="p-3">
                    <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                      {dim.status}
                    </span>
                  </td>
                  <td className="p-3 text-slate-400">{dim.desc}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {activeTab === 'replanning' && (
        <div className="p-6 rounded-xl border border-slate-800 bg-slate-900/50 space-y-4">
          <h3 className="text-base font-semibold text-white">Safe Replanning Recommendation Engine</h3>
          <p className="text-xs text-slate-400">
            Formulates non-executing, bounded replanning proposals when runtime anomalies occur.
            Re-evaluates remaining unstarted candidates under available capacity without plan oscillation (&le; 3 attempts).
          </p>
          <div className="p-4 rounded-lg border border-slate-800 bg-slate-900 text-xs text-slate-300 space-y-2">
            <div className="flex justify-between">
              <span className="text-slate-500">Proposal Model Invariant:</span>
              <span className="text-emerald-400 font-mono">execution_authorized = False</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Coverage Resolution Invariant:</span>
              <span className="text-emerald-400 font-mono">marks_criterion_covered = False</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Scheduler Action Path:</span>
              <span className="text-blue-400 font-mono">Guarded Pause / Cancellation Controller</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
