import React, { useState, useEffect } from 'react';
import {
  Play,
  CheckCircle,
  AlertTriangle,
  XCircle,
  RefreshCw,
  Search,
  Filter,
  Eye,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Lock,
  ArrowRight,
  Database,
  Fingerprint,
  Activity,
  Code,
  Globe,
  Clock,
  ChevronRight,
  ChevronDown,
  Copy,
  Server,
  Package,
  Terminal,
  FileText,
  StopCircle,
  Sliders,
  AlertOctagon,
  Info,
  Check,
  Zap,
  X
} from 'lucide-react';
import NucleiResultsView from './NucleiResultsView';

const API_BASE = '/api/v1';

export default function NucleiOrchestrationView({ activeProject }) {
  const projectId = activeProject?.id || activeProject?.target || 'default';

  // Sub-tabs: 'launch' | 'jobs' | 'profiles'
  const [subTab, setSubTab] = useState('launch');

  // Tool Info & Health
  const [toolInfo, setToolInfo] = useState(null);
  const [loadingTool, setLoadingTool] = useState(false);

  // Profiles
  const [profiles, setProfiles] = useState([]);
  const [selectedProfileId, setSelectedProfileId] = useState('web-default');

  // Launch / Preflight Form State
  const [targetInput, setTargetInput] = useState('');
  const [inScopeInput, setInScopeInput] = useState('');
  const [outOfScopeInput, setOutOfScopeInput] = useState('');
  const [isAuthorized, setIsAuthorized] = useState(false);
  const [rateLimit, setRateLimit] = useState(100);
  const [concurrency, setConcurrency] = useState(25);
  const [timeoutSeconds, setTimeoutSeconds] = useState(30);
  const [showAdvanced, setShowAdvanced] = useState(false);

  // Preflight Plan State
  const [preflightLoading, setPreflightLoading] = useState(false);
  const [preflightPlan, setPreflightPlan] = useState(null);
  const [preflightError, setPreflightError] = useState(null);

  // Jobs State
  const [jobs, setJobs] = useState([]);
  const [totalJobs, setTotalJobs] = useState(0);
  const [loadingJobs, setLoadingJobs] = useState(false);
  const [statusFilter, setStatusFilter] = useState('');
  const [selectedJob, setSelectedJob] = useState(null);
  const [jobOutput, setJobOutput] = useState(null);
  const [loadingOutput, setLoadingOutput] = useState(false);

  // Statistics
  const [statistics, setStatistics] = useState(null);

  // Load Tool Info
  const fetchToolInfo = async (forceRefresh = false) => {
    setLoadingTool(true);
    try {
      const res = await fetch(`${API_BASE}/nuclei/tool?force_refresh=${forceRefresh}`);
      if (res.ok) {
        const data = await res.json();
        setToolInfo(data);
      }
    } catch (e) {
      console.error('Failed to fetch tool info', e);
    } finally {
      setLoadingTool(false);
    }
  };

  // Load Profiles
  const fetchProfiles = async () => {
    try {
      const res = await fetch(`${API_BASE}/nuclei/profiles`);
      if (res.ok) {
        const data = await res.json();
        setProfiles(data);
      }
    } catch (e) {
      console.error('Failed to fetch profiles', e);
    }
  };

  // Load Jobs
  const fetchJobs = async () => {
    setLoadingJobs(true);
    try {
      let url = `${API_BASE}/nuclei/jobs?project_id=${encodeURIComponent(projectId)}&limit=50`;
      if (statusFilter) {
        url += `&status=${encodeURIComponent(statusFilter)}`;
      }
      const res = await fetch(url);
      if (res.ok) {
        const data = await res.json();
        setJobs(data.items || []);
        setTotalJobs(data.total || 0);
      }
    } catch (e) {
      console.error('Failed to fetch jobs', e);
    } finally {
      setLoadingJobs(false);
    }
  };

  // Load Statistics
  const fetchStatistics = async () => {
    try {
      const res = await fetch(`${API_BASE}/nuclei/statistics?project_id=${encodeURIComponent(projectId)}`);
      if (res.ok) {
        const data = await res.json();
        setStatistics(data);
      }
    } catch (e) {
      console.error('Failed to fetch stats', e);
    }
  };

  useEffect(() => {
    fetchToolInfo();
    fetchProfiles();
    fetchJobs();
    fetchStatistics();
  }, [projectId]);

  useEffect(() => {
    fetchJobs();
  }, [statusFilter]);

  // Execute Preflight
  const handlePreflight = async () => {
    const rawLines = targetInput
      .split('\n')
      .map(s => s.trim())
      .filter(Boolean);

    if (rawLines.length === 0) {
      setPreflightError('Please provide at least one target candidate.');
      return;
    }

    setPreflightLoading(true);
    setPreflightError(null);
    setPreflightPlan(null);

    const inScopeList = inScopeInput
      .split('\n')
      .map(s => s.trim())
      .filter(Boolean);

    const outOfScopeList = outOfScopeInput
      .split('\n')
      .map(s => s.trim())
      .filter(Boolean);

    try {
      const res = await fetch(`${API_BASE}/nuclei/preflight`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          targets: rawLines,
          profile_id: selectedProfileId,
          project_id: projectId,
          approved_targets: isAuthorized ? rawLines : [],
          in_scope_patterns: inScopeList,
          out_of_scope_patterns: outOfScopeList,
          rate_limit: Number(rateLimit),
          concurrency: Number(concurrency),
          timeout_seconds: Number(timeoutSeconds),
        }),
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Preflight planning rejected');
      }

      const plan = await res.json();
      setPreflightPlan(plan);
    } catch (e) {
      setPreflightError(e.message);
    } finally {
      setPreflightLoading(false);
    }
  };

  // Launch Scan Job
  const handleLaunchScan = async () => {
    if (!isAuthorized) {
      alert('Target scanning requires explicit authorization confirmation (DISCOVERED != AUTHORIZED).');
      return;
    }

    const rawLines = targetInput
      .split('\n')
      .map(s => s.trim())
      .filter(Boolean);

    if (rawLines.length === 0) {
      alert('Please provide at least one target.');
      return;
    }

    const inScopeList = inScopeInput
      .split('\n')
      .map(s => s.trim())
      .filter(Boolean);

    const outOfScopeList = outOfScopeInput
      .split('\n')
      .map(s => s.trim())
      .filter(Boolean);

    try {
      const res = await fetch(`${API_BASE}/nuclei/jobs`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          targets: rawLines,
          profile_id: selectedProfileId,
          project_id: projectId,
          approved_targets: rawLines,
          in_scope_patterns: inScopeList,
          out_of_scope_patterns: outOfScopeList,
          auto_start: true,
          rate_limit: Number(rateLimit),
          concurrency: Number(concurrency),
          timeout_seconds: Number(timeoutSeconds),
        }),
      });

      if (!res.ok) {
        const err = await res.json();
        alert(`Failed to launch scan: ${err.detail || 'Unknown error'}`);
        return;
      }

      const job = await res.json();
      setSubTab('jobs');
      fetchJobs();
      fetchStatistics();
      setSelectedJob(job);
    } catch (e) {
      alert(`Error initiating scan: ${e.message}`);
    }
  };

  // Cancel Job
  const handleCancelJob = async (jobId) => {
    if (!window.confirm(`Are you sure you want to abort job ${jobId}?`)) return;
    try {
      const res = await fetch(`${API_BASE}/nuclei/jobs/${encodeURIComponent(jobId)}/cancel`, {
        method: 'POST',
      });
      if (res.ok) {
        fetchJobs();
        fetchStatistics();
      } else {
        const err = await res.json();
        alert(`Cancellation failed: ${err.detail}`);
      }
    } catch (e) {
      alert(`Cancellation error: ${e.message}`);
    }
  };

  // Inspect Job Output
  const handleViewOutput = async (job) => {
    setSelectedJob(job);
    setLoadingOutput(true);
    setJobOutput(null);
    try {
      const res = await fetch(`${API_BASE}/nuclei/jobs/${encodeURIComponent(job.job_id)}/output?max_lines=1000`);
      if (res.ok) {
        const data = await res.json();
        setJobOutput(data.content || '(No output lines recorded)');
      } else {
        setJobOutput('No output artifact available.');
      }
    } catch (e) {
      setJobOutput(`Error retrieving output: ${e.message}`);
    } finally {
      setLoadingOutput(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Top Banner / Environment Status */}
      <div className="bg-surface border border-border rounded-lg p-5">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="p-3 bg-primary/10 rounded-lg text-primary">
              <Play className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-xl font-bold text-text">Nuclei Scan Orchestrator</h1>
                <span className="text-xs px-2.5 py-0.5 rounded-full font-mono bg-primary/20 text-primary border border-primary/30">
                  Phase 165
                </span>
                {toolInfo?.available ? (
                  <span className="inline-flex items-center gap-1 text-xs px-2.5 py-0.5 rounded-full bg-success/20 text-success border border-success/30 font-medium">
                    <CheckCircle className="w-3.5 h-3.5" /> Engine Ready ({toolInfo.version})
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 text-xs px-2.5 py-0.5 rounded-full bg-error/20 text-error border border-error/30 font-medium">
                    <XCircle className="w-3.5 h-3.5" /> Engine Offline
                  </span>
                )}
              </div>
              <p className="text-xs text-text-secondary mt-1">
                Deterministic scan preparation, preflight boundary validation, and safe local subprocess execution.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => fetchToolInfo(true)}
              disabled={loadingTool}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-md border border-border bg-surface-secondary text-text hover:bg-surface-secondary/80 transition-colors"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loadingTool ? 'animate-spin' : ''}`} />
              Re-scan Binary
            </button>
          </div>
        </div>

        {/* Tool Info Strip */}
        {toolInfo && (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mt-4 pt-4 border-t border-border/60 text-xs">
            <div>
              <span className="text-text-secondary block">Binary Path</span>
              <span className="font-mono text-text truncate block" title={toolInfo.path || 'Not Found'}>
                {toolInfo.path || 'N/A'}
              </span>
            </div>
            <div>
              <span className="text-text-secondary block">Templates Version</span>
              <span className="font-mono text-text block">
                {toolInfo.template_version || 'v10.4.9'} ({toolInfo.template_count} templates)
              </span>
            </div>
            <div>
              <span className="text-text-secondary block">Templates Path</span>
              <span className="font-mono text-text truncate block" title={toolInfo.template_dir || 'N/A'}>
                {toolInfo.template_dir || 'N/A'}
              </span>
            </div>
            <div>
              <span className="text-text-secondary block">Safety Boundary</span>
              <span className="text-success font-medium block">
                Local Only • No Interactsh • Silent Mode
              </span>
            </div>
          </div>
        )}
      </div>

      {/* Aggregate Statistics Header */}
      {statistics && (
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-3">
          <div className="bg-surface border border-border rounded-lg p-3">
            <span className="text-xs text-text-secondary">Total Jobs</span>
            <div className="text-xl font-bold text-text mt-0.5">{statistics.total_jobs || 0}</div>
          </div>
          <div className="bg-surface border border-border rounded-lg p-3">
            <span className="text-xs text-text-secondary">Running</span>
            <div className="text-xl font-bold text-warning mt-0.5">{statistics.running_jobs || 0}</div>
          </div>
          <div className="bg-surface border border-border rounded-lg p-3">
            <span className="text-xs text-text-secondary">Completed</span>
            <div className="text-xl font-bold text-success mt-0.5">{statistics.completed_jobs || 0}</div>
          </div>
          <div className="bg-surface border border-border rounded-lg p-3">
            <span className="text-xs text-text-secondary">Failed</span>
            <div className="text-xl font-bold text-error mt-0.5">{statistics.failed_jobs || 0}</div>
          </div>
          <div className="bg-surface border border-border rounded-lg p-3">
            <span className="text-xs text-text-secondary">Rejected</span>
            <div className="text-xl font-bold text-text-secondary mt-0.5">{statistics.rejected_jobs || 0}</div>
          </div>
          <div className="bg-surface border border-border rounded-lg p-3">
            <span className="text-xs text-text-secondary">Cancelled</span>
            <div className="text-xl font-bold text-text-secondary mt-0.5">{statistics.cancelled_jobs || 0}</div>
          </div>
        </div>
      )}

      {/* Sub-tab Navigation */}
      <div className="flex border-b border-border space-x-2">
        <button
          onClick={() => setSubTab('launch')}
          className={`pb-2.5 px-3 text-xs md:text-sm font-medium border-b-2 transition-colors flex items-center gap-1.5 ${
            subTab === 'launch'
              ? 'border-primary text-primary'
              : 'border-transparent text-text-secondary hover:text-text'
          }`}
        >
          <Play className="w-4 h-4" /> Scan Preparation & Preflight
        </button>
        <button
          onClick={() => setSubTab('jobs')}
          className={`pb-2.5 px-3 text-xs md:text-sm font-medium border-b-2 transition-colors flex items-center gap-1.5 ${
            subTab === 'jobs'
              ? 'border-primary text-primary'
              : 'border-transparent text-text-secondary hover:text-text'
          }`}
        >
          <Activity className="w-4 h-4" /> Scan Jobs ({totalJobs})
        </button>
        <button
          onClick={() => setSubTab('profiles')}
          className={`pb-2.5 px-3 text-xs md:text-sm font-medium border-b-2 transition-colors flex items-center gap-1.5 ${
            subTab === 'profiles'
              ? 'border-primary text-primary'
              : 'border-transparent text-text-secondary hover:text-text'
          }`}
        >
          <Sliders className="w-4 h-4" /> Profiles ({profiles.length})
        </button>
      </div>

      {/* TAB 1: Scan Preparation & Preflight */}
      {subTab === 'launch' && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Target & Policy Input Column */}
          <div className="lg:col-span-6 space-y-4">
            <div className="bg-surface border border-border rounded-lg p-5 space-y-4">
              <h2 className="text-sm font-semibold text-text flex items-center gap-2">
                <Globe className="w-4 h-4 text-primary" /> Target Specification
              </h2>

              <div>
                <label className="block text-xs font-medium text-text-secondary mb-1">
                  Candidate Targets (URLs, Endpoints, or Hosts - one per line)
                </label>
                <textarea
                  rows={5}
                  value={targetInput}
                  onChange={e => setTargetInput(e.target.value)}
                  placeholder="https://example.com/api/v1&#10;https://target.internal:8443&#10;api.target.com"
                  className="w-full text-xs font-mono bg-surface-secondary border border-border rounded-md p-2.5 text-text focus:outline-none focus:border-primary"
                />
                <span className="text-[11px] text-text-secondary mt-1 block">
                  Fragments (#...) will be automatically stripped in canonical normalization.
                </span>
              </div>

              <div>
                <label className="block text-xs font-medium text-text-secondary mb-1">
                  Scan Profile
                </label>
                <select
                  value={selectedProfileId}
                  onChange={e => setSelectedProfileId(e.target.value)}
                  className="w-full text-xs bg-surface-secondary border border-border rounded-md p-2 text-text focus:outline-none focus:border-primary"
                >
                  {profiles.map(p => (
                    <option key={p.profile_id} value={p.profile_id}>
                      {p.name} ({p.profile_id}) - {p.profile_type}
                    </option>
                  ))}
                </select>
              </div>

              {/* Strict Authorization Checkbox */}
              <div className="p-3 bg-warning/10 border border-warning/30 rounded-md">
                <label className="flex items-start gap-2.5 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={isAuthorized}
                    onChange={e => setIsAuthorized(e.target.checked)}
                    className="mt-0.5 rounded border-border text-primary focus:ring-primary"
                  />
                  <div className="text-xs">
                    <span className="font-semibold text-warning block">
                      Explicit Target Authorization Confirmation
                    </span>
                    <span className="text-text-secondary">
                      I confirm explicit authorization for candidate targets. Discovered targets from Burp, crawler, or recon are strictly NOT authorized by default (<span className="font-mono">DISCOVERED ≠ AUTHORIZED</span>).
                    </span>
                  </div>
                </label>
              </div>

              {/* Advanced Boundaries Collapsible */}
              <div className="border border-border/80 rounded-md">
                <button
                  type="button"
                  onClick={() => setShowAdvanced(!showAdvanced)}
                  className="w-full flex items-center justify-between p-2.5 text-xs text-text-secondary hover:text-text bg-surface-secondary/40"
                >
                  <span className="font-medium flex items-center gap-1.5">
                    <Sliders className="w-3.5 h-3.5" /> Scope Boundaries & Policy Limits
                  </span>
                  {showAdvanced ? <ChevronDown className="w-3.5 h-3.5" /> : <ChevronRight className="w-3.5 h-3.5" />}
                </button>

                {showAdvanced && (
                  <div className="p-3 space-y-3 border-t border-border/80 bg-surface-secondary/20 text-xs">
                    <div>
                      <label className="block text-text-secondary mb-1">In-Scope Patterns (glob or regex, one per line)</label>
                      <textarea
                        rows={2}
                        value={inScopeInput}
                        onChange={e => setInScopeInput(e.target.value)}
                        placeholder="*target.com*&#10;api.internal.*"
                        className="w-full text-xs font-mono bg-surface-secondary border border-border rounded p-1.5 text-text"
                      />
                    </div>
                    <div>
                      <label className="block text-text-secondary mb-1">Out-of-Scope Patterns (excluded from scan)</label>
                      <textarea
                        rows={2}
                        value={outOfScopeInput}
                        onChange={e => setOutOfScopeInput(e.target.value)}
                        placeholder="*logout*&#10;*delete*"
                        className="w-full text-xs font-mono bg-surface-secondary border border-border rounded p-1.5 text-text"
                      />
                    </div>
                    <div className="grid grid-cols-3 gap-2">
                      <div>
                        <label className="block text-text-secondary mb-1">Rate Limit (req/s)</label>
                        <input
                          type="number"
                          value={rateLimit}
                          onChange={e => setRateLimit(e.target.value)}
                          className="w-full text-xs bg-surface-secondary border border-border rounded p-1.5 text-text"
                          min={1}
                          max={500}
                        />
                      </div>
                      <div>
                        <label className="block text-text-secondary mb-1">Concurrency</label>
                        <input
                          type="number"
                          value={concurrency}
                          onChange={e => setConcurrency(e.target.value)}
                          className="w-full text-xs bg-surface-secondary border border-border rounded p-1.5 text-text"
                          min={1}
                          max={100}
                        />
                      </div>
                      <div>
                        <label className="block text-text-secondary mb-1">Timeout (s)</label>
                        <input
                          type="number"
                          value={timeoutSeconds}
                          onChange={e => setTimeoutSeconds(e.target.value)}
                          className="w-full text-xs bg-surface-secondary border border-border rounded p-1.5 text-text"
                          min={5}
                          max={300}
                        />
                      </div>
                    </div>
                  </div>
                )}
              </div>

              {/* Action Buttons */}
              <div className="flex items-center gap-3 pt-2">
                <button
                  type="button"
                  onClick={handlePreflight}
                  disabled={preflightLoading}
                  className="flex-1 inline-flex justify-center items-center gap-1.5 px-4 py-2 text-xs font-medium rounded-md border border-border bg-surface-secondary text-text hover:bg-surface-secondary/80 transition-colors"
                >
                  <ShieldCheck className={`w-4 h-4 ${preflightLoading ? 'animate-spin' : ''}`} />
                  {preflightLoading ? 'Evaluating Targets...' : 'Run Preflight Assessment'}
                </button>

                <button
                  type="button"
                  onClick={handleLaunchScan}
                  disabled={!isAuthorized || !targetInput.trim()}
                  className={`flex-1 inline-flex justify-center items-center gap-1.5 px-4 py-2 text-xs font-medium rounded-md text-white transition-colors ${
                    isAuthorized && targetInput.trim()
                      ? 'bg-primary hover:bg-primary/90'
                      : 'bg-primary/40 cursor-not-allowed text-white/50'
                  }`}
                >
                  <Play className="w-4 h-4" />
                  Launch Authorized Scan
                </button>
              </div>
            </div>
          </div>

          {/* Preflight Results Column */}
          <div className="lg:col-span-6 space-y-4">
            <div className="bg-surface border border-border rounded-lg p-5 space-y-4 min-h-[420px]">
              <h2 className="text-sm font-semibold text-text flex items-center justify-between">
                <span className="flex items-center gap-2">
                  <Fingerprint className="w-4 h-4 text-primary" /> Preflight Planning Report
                </span>
                {preflightPlan && (
                  <span className="text-[11px] font-mono text-text-secondary">
                    Fingerprint: {preflightPlan.job_fingerprint?.substring(0, 16)}...
                  </span>
                )}
              </h2>

              {preflightError && (
                <div className="p-3 bg-error/10 border border-error/30 rounded-md text-xs text-error flex items-start gap-2">
                  <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                  <span>{preflightError}</span>
                </div>
              )}

              {!preflightPlan && !preflightError && !preflightLoading && (
                <div className="flex flex-col items-center justify-center py-16 text-center text-text-secondary">
                  <Shield className="w-10 h-10 text-border mb-2" />
                  <p className="text-xs font-medium">No preflight assessment executed yet.</p>
                  <p className="text-[11px] text-text-secondary mt-1 max-w-sm">
                    Enter target candidates and click "Run Preflight Assessment" to validate canonical formats, scope rules, and explicit authorization.
                  </p>
                </div>
              )}

              {preflightPlan && (
                <div className="space-y-4">
                  {/* Summary Bar */}
                  <div className="grid grid-cols-3 gap-2 text-center text-xs">
                    <div className="p-2.5 bg-surface-secondary border border-border rounded">
                      <span className="text-text-secondary block">Total Inputs</span>
                      <span className="text-base font-bold text-text">
                        {preflightPlan.preflight_summary?.requested_count}
                      </span>
                    </div>
                    <div className="p-2.5 bg-success/10 border border-success/30 rounded">
                      <span className="text-success block">Executable</span>
                      <span className="text-base font-bold text-success">
                        {preflightPlan.preflight_summary?.executable_count}
                      </span>
                    </div>
                    <div className="p-2.5 bg-error/10 border border-error/30 rounded">
                      <span className="text-error block">Rejected</span>
                      <span className="text-base font-bold text-error">
                        {preflightPlan.preflight_summary?.rejected_count}
                      </span>
                    </div>
                  </div>

                  {/* Validated Targets List */}
                  {preflightPlan.validated_targets?.length > 0 && (
                    <div className="space-y-1.5">
                      <span className="text-xs font-semibold text-success flex items-center gap-1.5">
                        <CheckCircle className="w-3.5 h-3.5" /> Validated Executable Targets
                      </span>
                      <div className="max-h-40 overflow-y-auto border border-border rounded divide-y divide-border text-xs">
                        {preflightPlan.validated_targets.map((t, i) => (
                          <div key={i} className="p-2 flex items-center justify-between bg-surface-secondary/40 font-mono">
                            <span className="truncate pr-2">{t.normalized_url}</span>
                            <span className="text-[10px] px-2 py-0.5 rounded bg-success/20 text-success shrink-0">
                              AUTHORIZED
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Rejected Targets List */}
                  {preflightPlan.rejected_targets?.length > 0 && (
                    <div className="space-y-1.5">
                      <span className="text-xs font-semibold text-error flex items-center gap-1.5">
                        <XCircle className="w-3.5 h-3.5" /> Rejected Candidates (Safety Policy Enforced)
                      </span>
                      <div className="max-h-40 overflow-y-auto border border-border rounded divide-y divide-border text-xs">
                        {preflightPlan.rejected_targets.map((t, i) => (
                          <div key={i} className="p-2 bg-error/5 text-xs">
                            <div className="flex items-center justify-between font-mono text-[11px]">
                              <span className="truncate font-semibold text-text">{t.raw_input}</span>
                              <span className="text-[10px] px-1.5 py-0.5 rounded bg-error/20 text-error shrink-0">
                                {t.validation_decision}
                              </span>
                            </div>
                            <p className="text-[11px] text-error mt-0.5">{t.rejection_reason}</p>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Safe Argument Vector Preview */}
                  {preflightPlan.safe_argv?.length > 0 && (
                    <div className="space-y-1">
                      <span className="text-xs font-medium text-text-secondary flex items-center gap-1">
                        <Terminal className="w-3.5 h-3.5" /> Safe Subprocess Command Vector (No shell=True)
                      </span>
                      <pre className="p-2.5 bg-surface-secondary border border-border rounded text-[11px] font-mono text-text overflow-x-auto whitespace-pre-wrap">
                        {preflightPlan.safe_argv.join(' ')}
                      </pre>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: Scan Jobs Management */}
      {subTab === 'jobs' && (
        <div className="space-y-4">
          {/* Controls Bar */}
          <div className="flex items-center justify-between gap-4">
            <div className="flex items-center gap-2">
              <select
                value={statusFilter}
                onChange={e => setStatusFilter(e.target.value)}
                className="text-xs bg-surface border border-border rounded-md p-1.5 text-text"
              >
                <option value="">All Statuses</option>
                <option value="RUNNING">Running</option>
                <option value="COMPLETED">Completed</option>
                <option value="FAILED">Failed</option>
                <option value="CANCELLED">Cancelled</option>
                <option value="REJECTED">Rejected</option>
              </select>
              <button
                onClick={fetchJobs}
                className="inline-flex items-center gap-1 px-2.5 py-1.5 text-xs rounded border border-border bg-surface text-text hover:bg-surface-secondary"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${loadingJobs ? 'animate-spin' : ''}`} />
                Refresh
              </button>
            </div>
          </div>

          {/* Jobs Table */}
          <div className="bg-surface border border-border rounded-lg overflow-hidden">
            <table className="w-full text-left text-xs">
              <thead className="bg-surface-secondary border-b border-border text-text-secondary">
                <tr>
                  <th className="p-3">Job ID</th>
                  <th className="p-3">Status</th>
                  <th className="p-3">Profile</th>
                  <th className="p-3">Targets</th>
                  <th className="p-3">Duration</th>
                  <th className="p-3">Created</th>
                  <th className="p-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {jobs.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="p-8 text-center text-text-secondary">
                      No scan jobs found matching filter.
                    </td>
                  </tr>
                ) : (
                  jobs.map(j => {
                    const isRunning = j.status === 'RUNNING';
                    const isCompleted = j.status === 'COMPLETED';
                    const isFailed = j.status === 'FAILED' || j.status === 'REJECTED';
                    return (
                      <tr key={j.job_id} className="hover:bg-surface-secondary/40 transition-colors">
                        <td className="p-3 font-mono font-medium text-text">{j.job_id}</td>
                        <td className="p-3">
                          <span
                            className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-medium ${
                              isCompleted
                                ? 'bg-success/20 text-success'
                                : isRunning
                                ? 'bg-warning/20 text-warning animate-pulse'
                                : isFailed
                                ? 'bg-error/20 text-error'
                                : 'bg-surface-secondary text-text-secondary'
                            }`}
                          >
                            {j.status}
                          </span>
                        </td>
                        <td className="p-3 text-text">
                          {j.plan?.resolved_profile?.name || j.plan?.resolved_profile?.profile_id || 'web-default'}
                        </td>
                        <td className="p-3 text-text font-mono">
                          {j.plan?.validated_targets?.length || 0}
                        </td>
                        <td className="p-3 text-text-secondary font-mono">
                          {j.execution_duration_seconds ? `${j.execution_duration_seconds.toFixed(1)}s` : '-'}
                        </td>
                        <td className="p-3 text-text-secondary">
                          {j.created_at ? new Date(j.created_at).toLocaleTimeString() : '-'}
                        </td>
                        <td className="p-3 text-right space-x-2">
                          <button
                            onClick={() => handleViewOutput(j)}
                            className="inline-flex items-center gap-1 px-2 py-1 text-xs rounded border border-border bg-surface-secondary text-text hover:bg-surface-secondary/80"
                          >
                            <Terminal className="w-3.5 h-3.5" /> Output
                          </button>
                          {isRunning && (
                            <button
                              onClick={() => handleCancelJob(j.job_id)}
                              className="inline-flex items-center gap-1 px-2 py-1 text-xs rounded border border-error/40 bg-error/10 text-error hover:bg-error/20"
                            >
                              <StopCircle className="w-3.5 h-3.5" /> Abort
                            </button>
                          )}
                        </td>
                      </tr>
                    );
                  })
                )}
              </tbody>
            </table>
          </div>

          {/* Job Output / Details Inspector Drawer */}
          {selectedJob && (
            <div className="bg-surface border border-border rounded-lg p-5 space-y-4">
              <div className="flex items-center justify-between border-b border-border pb-3">
                <div className="flex items-center gap-2">
                  <Terminal className="w-4 h-4 text-primary" />
                  <h3 className="text-sm font-semibold text-text">
                    Job Output & Artifact Inspector: <span className="font-mono text-primary">{selectedJob.job_id}</span>
                  </h3>
                </div>
                <button
                  onClick={() => setSelectedJob(null)}
                  className="text-text-secondary hover:text-text"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>

              <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
                <div>
                  <span className="text-text-secondary block">Exit Code</span>
                  <span className="font-mono text-text">{selectedJob.exit_code !== null ? selectedJob.exit_code : 'Running / Unset'}</span>
                </div>
                <div>
                  <span className="text-text-secondary block">Plan Fingerprint</span>
                  <span className="font-mono text-text truncate block">{selectedJob.plan?.job_fingerprint}</span>
                </div>
                <div>
                  <span className="text-text-secondary block">Output Artifact</span>
                  <span className="font-mono text-text truncate block">{selectedJob.output_artifact_path}</span>
                </div>
                <div>
                  <span className="text-text-secondary block">Authorization By</span>
                  <span className="text-text">{selectedJob.plan?.authorization_snapshot?.approved_by || 'analyst'}</span>
                </div>
              </div>

              <div>
                <div className="flex items-center justify-between mb-1.5">
                  <span className="text-xs font-semibold text-text">Raw JSONL Output Stream</span>
                  <button
                    onClick={() => handleViewOutput(selectedJob)}
                    className="text-xs text-primary hover:underline flex items-center gap-1"
                  >
                    <RefreshCw className={`w-3 h-3 ${loadingOutput ? 'animate-spin' : ''}`} /> Refresh Output
                  </button>
                </div>
                <pre className="p-3 bg-black/80 text-green-400 font-mono text-[11px] rounded-md max-h-72 overflow-y-auto whitespace-pre-wrap">
                  {loadingOutput ? 'Reading raw artifact...' : (jobOutput || 'No output data.')}
                </pre>
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 3: Scan Profiles */}
      {subTab === 'profiles' && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {profiles.map(p => (
            <div key={p.profile_id} className="bg-surface border border-border rounded-lg p-5 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-mono px-2 py-0.5 rounded bg-primary/10 text-primary border border-primary/20">
                  {p.profile_id}
                </span>
                <span className="text-[10px] text-text-secondary uppercase font-semibold">
                  {p.profile_type}
                </span>
              </div>
              <h3 className="text-sm font-bold text-text">{p.name}</h3>
              <p className="text-xs text-text-secondary min-h-[36px]">{p.description}</p>
              
              <div className="grid grid-cols-3 gap-2 pt-2 border-t border-border/60 text-center text-xs">
                <div>
                  <span className="text-text-secondary block text-[10px]">Rate Limit</span>
                  <span className="font-mono text-text font-semibold">{p.rate_limit}/s</span>
                </div>
                <div>
                  <span className="text-text-secondary block text-[10px]">Concurrency</span>
                  <span className="font-mono text-text font-semibold">{p.concurrency}</span>
                </div>
                <div>
                  <span className="text-text-secondary block text-[10px]">Timeout</span>
                  <span className="font-mono text-text font-semibold">{p.timeout_seconds}s</span>
                </div>
              </div>

              {p.severity_filter?.length > 0 && (
                <div className="pt-2">
                  <span className="text-[10px] text-text-secondary block mb-1">Severities</span>
                  <div className="flex flex-wrap gap-1">
                    {p.severity_filter.map(s => (
                      <span key={s} className="text-[10px] px-1.5 py-0.5 rounded bg-surface-secondary text-text border border-border">
                        {s}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
