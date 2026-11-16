import React, { useState, useEffect } from 'react';
import {
  Package,
  Activity,
  ShieldCheck,
  ShieldAlert,
  AlertTriangle,
  CheckCircle,
  XCircle,
  Play,
  RefreshCw,
  Lock,
  Unlock,
  Layers,
  Database,
  Cpu,
  Clock,
  ArrowRight,
  RotateCcw,
  FileText,
  Sliders,
  CheckSquare,
  AlertOctagon
} from 'lucide-react';

export default function ReleaseManagementCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview');
  const [loading, setLoading] = useState(false);
  const [actionMessage, setActionMessage] = useState(null);

  // Core state
  const [inventory, setInventory] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [preflightReport, setPreflightReport] = useState(null);
  const [manifestText, setManifestText] = useState(
    JSON.stringify(
      {
        release_id: 'rel-3.1.0-prod',
        version: '3.1.0',
        build_id: 'build-9482',
        release_date: '2026-10-12',
        min_python_version: '3.11',
        target_db_schema_version: 'head',
        migrations: ['001_findings_partitioning', '002_evidence_audit_index'],
        config_keys: { 'EXECUTION_RECOVERY_MODE': 'STRICT' },
        breaking_changes: [],
        description: 'Horizon Phase 291 Certified Release'
      },
      null,
      2
    )
  );

  const [compatibility, setCompatibility] = useState(null);
  const [impact, setImpact] = useState(null);
  const [plan, setPlan] = useState(null);
  const [approval, setApproval] = useState(null);
  const [operatorName, setOperatorName] = useState('security-lead');
  const [executionResult, setExecutionResult] = useState(null);
  const [verificationReport, setVerificationReport] = useState(null);
  const [recoveryPlan, setRecoveryPlan] = useState(null);
  const [history, setHistory] = useState([]);
  const [labResults, setLabResults] = useState(null);
  const [runningLab, setRunningLab] = useState(false);

  const API_BASE = '/api/v1/release-management';

  const fetchData = async () => {
    setLoading(true);
    try {
      const [invRes, metRes, histRes] = await Promise.all([
        fetch(`${API_BASE}/inventory`).then((r) => (r.ok ? r.json() : null)),
        fetch(`${API_BASE}/metrics`).then((r) => (r.ok ? r.json() : null)),
        fetch(`${API_BASE}/history?limit=20`).then((r) => (r.ok ? r.json() : { records: [] }))
      ]);

      if (invRes) setInventory(invRes);
      if (metRes) setMetrics(metRes);
      if (histRes?.records) setHistory(histRes.records);
    } catch (err) {
      console.error('Failed to fetch release management data:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const showNotification = (msg, isErr = false) => {
    setActionMessage({ text: msg, isError: isErr });
    setTimeout(() => setActionMessage(null), 4000);
  };

  const runPreflight = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/preflight/run`, { method: 'POST' });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();
      setPreflightReport(data);
      showNotification(`Preflight completed: ${data.overall_status}`);
    } catch (err) {
      showNotification(`Preflight error: ${err.message}`, true);
    } finally {
      setLoading(false);
    }
  };

  const assessCompatibilityAndImpact = async () => {
    setLoading(true);
    try {
      const parsed = JSON.parse(manifestText);
      const [compatRes, impactRes] = await Promise.all([
        fetch(`${API_BASE}/compatibility/assess`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ manifest: parsed })
        }),
        fetch(`${API_BASE}/impact/analyze`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ manifest: parsed })
        })
      ]);

      if (!compatRes.ok) throw new Error(await compatRes.text());
      if (!impactRes.ok) throw new Error(await impactRes.text());

      const compatData = await compatRes.json();
      const impactData = await impactRes.json();

      setCompatibility(compatData);
      setImpact(impactData);
      showNotification('Compatibility and impact analysis completed successfully.');
    } catch (err) {
      showNotification(`Assessment error: ${err.message}`, true);
    } finally {
      setLoading(false);
    }
  };

  const generatePlan = async (isDryRun = true) => {
    setLoading(true);
    try {
      const parsed = JSON.parse(manifestText);
      const res = await fetch(`${API_BASE}/plans/dry-run`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ manifest: parsed, is_dry_run: isDryRun })
      });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();
      setPlan(data);
      setApproval(null);
      showNotification(`Plan ${data.plan_id} generated (${isDryRun ? 'DRY-RUN' : 'PREPARED'}).`);
    } catch (err) {
      showNotification(`Planning error: ${err.message}`, true);
    } finally {
      setLoading(false);
    }
  };

  const grantApproval = async () => {
    if (!plan) return;
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/plans/${plan.plan_id}/approve`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ approved_by: operatorName })
      });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();
      setApproval(data);
      showNotification(`Approval ${data.approval_id} cryptographically bound to plan!`);
    } catch (err) {
      showNotification(`Approval error: ${err.message}`, true);
    } finally {
      setLoading(false);
    }
  };

  const executePlan = async (simulate = false) => {
    if (!plan || !approval) return;
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/plans/${plan.plan_id}/execute`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ approval_id: approval.approval_id, simulate: simulate })
      });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();
      setExecutionResult(data);
      showNotification(`Upgrade executed successfully! ${data.checkpoints_count} checkpoints recorded.`);
      fetchData();
    } catch (err) {
      showNotification(`Execution error: ${err.message}`, true);
    } finally {
      setLoading(false);
    }
  };

  const verifyUpgrade = async () => {
    if (!plan) return;
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/plans/${plan.plan_id}/verify`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ target_version: plan.target_version })
      });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();
      setVerificationReport(data);
      showNotification(`Verification completed: ${data.acceptance_state}`);
      fetchData();
    } catch (err) {
      showNotification(`Verification error: ${err.message}`, true);
    } finally {
      setLoading(false);
    }
  };

  const runSyntheticLab = async () => {
    setRunningLab(true);
    try {
      const res = await fetch(`${API_BASE}/lab/run`, { method: 'POST' });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();
      setLabResults(data);
      showNotification(`Lab executed: ${data.passed_count}/${data.scenarios_count} scenarios passed.`);
    } catch (err) {
      showNotification(`Lab execution failed: ${err.message}`, true);
    } finally {
      setRunningLab(false);
    }
  };

  return (
    <div className="flex flex-col h-full bg-gray-950 text-gray-100 p-6 overflow-y-auto">
      {/* Header */}
      <div className="flex items-center justify-between pb-6 border-b border-gray-800">
        <div>
          <div className="flex items-center space-x-3">
            <Package className="w-8 h-8 text-blue-400" />
            <h1 className="text-2xl font-bold tracking-tight">Release Engineering & Safe Upgrade Cockpit</h1>
            <span className="px-2.5 py-0.5 rounded text-xs font-semibold bg-blue-900/40 text-blue-300 border border-blue-700/50">
              Phase 291
            </span>
          </div>
          <p className="text-sm text-gray-400 mt-1">
            Compatibility validation, deterministic preflight checks, cryptographic approval binding, and verified recovery.
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <button
            onClick={fetchData}
            disabled={loading}
            className="flex items-center space-x-2 px-3 py-2 bg-gray-900 hover:bg-gray-800 text-gray-300 rounded border border-gray-700 text-sm font-medium transition"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>
          <button
            onClick={runSyntheticLab}
            disabled={runningLab}
            className="flex items-center space-x-2 px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded text-sm font-semibold shadow transition"
          >
            <Activity className="w-4 h-4" />
            <span>{runningLab ? 'Running Lab...' : 'Run Certification Lab'}</span>
          </button>
        </div>
      </div>

      {/* Notifications */}
      {actionMessage && (
        <div
          className={`mt-4 p-3 rounded text-sm font-medium border flex items-center space-x-2 ${
            actionMessage.isError
              ? 'bg-red-950/60 border-red-800 text-red-200'
              : 'bg-emerald-950/60 border-emerald-800 text-emerald-200'
          }`}
        >
          {actionMessage.isError ? <AlertTriangle className="w-4 h-4" /> : <CheckCircle className="w-4 h-4" />}
          <span>{actionMessage.text}</span>
        </div>
      )}

      {/* Metric Tiles */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mt-6">
        <div className="bg-gray-900/60 border border-gray-800 rounded p-4">
          <div className="text-xs text-gray-400 uppercase tracking-wider">Running Version</div>
          <div className="text-2xl font-bold text-blue-400 mt-1">{inventory?.horizon_version || '3.0.0'}</div>
          <div className="text-xs text-gray-500 mt-1">Python {inventory?.python_version?.split(' ')[0] || '3.12'}</div>
        </div>

        <div className="bg-gray-900/60 border border-gray-800 rounded p-4">
          <div className="text-xs text-gray-400 uppercase tracking-wider">Database Tables</div>
          <div className="text-2xl font-bold text-emerald-400 mt-1">{inventory?.db_tables?.length || 0}</div>
          <div className="text-xs text-gray-500 mt-1">Revision: {inventory?.db_current_revision || 'head'}</div>
        </div>

        <div className="bg-gray-900/60 border border-gray-800 rounded p-4">
          <div className="text-xs text-gray-400 uppercase tracking-wider">Lifecycle State</div>
          <div className="text-2xl font-bold text-amber-400 mt-1">{metrics?.active_state || 'DISCOVERED'}</div>
          <div className="text-xs text-gray-500 mt-1">Total Upgrades: {metrics?.total_upgrades_attempted || 0}</div>
        </div>

        <div className="bg-gray-900/60 border border-gray-800 rounded p-4">
          <div className="text-xs text-gray-400 uppercase tracking-wider">Execution Lock</div>
          <div className="flex items-center space-x-2 mt-1">
            {metrics?.upgrade_locked ? (
              <>
                <Lock className="w-5 h-5 text-red-400" />
                <span className="text-xl font-bold text-red-400">LOCKED</span>
              </>
            ) : (
              <>
                <Unlock className="w-5 h-5 text-emerald-400" />
                <span className="text-xl font-bold text-emerald-400">AVAILABLE</span>
              </>
            )}
          </div>
          <div className="text-xs text-gray-500 mt-1">Anti-Concurrency Protection</div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex space-x-2 border-b border-gray-800 mt-6">
        {[
          { id: 'overview', label: 'Overview & Inventory', icon: Package },
          { id: 'compat', label: 'Compatibility & Impact', icon: Layers },
          { id: 'preflight', label: 'Preflight Checklist', icon: CheckSquare },
          { id: 'planner', label: 'Upgrade Planner & Approval', icon: Sliders },
          { id: 'execution', label: 'Execution & Checkpoints', icon: Play },
          { id: 'verification', label: 'Verification & Recovery', icon: ShieldCheck }
        ].map((tab) => {
          const Icon = tab.icon;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center space-x-2 px-4 py-2.5 text-sm font-medium border-b-2 transition ${
                activeTab === tab.id
                  ? 'border-blue-500 text-blue-400 bg-gray-900/40'
                  : 'border-transparent text-gray-400 hover:text-gray-200 hover:border-gray-700'
              }`}
            >
              <Icon className="w-4 h-4" />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* Tab 1: Overview & Inventory */}
      {activeTab === 'overview' && (
        <div className="mt-6 space-y-6">
          <div className="bg-gray-900/60 border border-gray-800 rounded p-5">
            <h3 className="text-lg font-semibold text-gray-200">Installation Source Snapshot</h3>
            <p className="text-sm text-gray-400 mt-1">
              Cryptographically fingerprinted running environment state (HZN-291-RELEASE).
            </p>

            <div className="grid grid-cols-2 gap-4 mt-4 text-sm">
              <div className="bg-gray-950 p-3 rounded border border-gray-800">
                <span className="text-gray-400">Snapshot Fingerprint (source_snapshot_hash):</span>
                <div className="font-mono text-xs text-emerald-400 mt-1 break-all">
                  {inventory?.source_snapshot_hash || 'Calculating...'}
                </div>
              </div>
              <div className="bg-gray-950 p-3 rounded border border-gray-800">
                <span className="text-gray-400">Configuration Fingerprint:</span>
                <div className="font-mono text-xs text-blue-400 mt-1 break-all">
                  {inventory?.config_fingerprint || 'Default'}
                </div>
              </div>
              <div className="bg-gray-950 p-3 rounded border border-gray-800">
                <span className="text-gray-400">Active Policy Rules Count:</span>
                <div className="text-sm font-semibold text-gray-200 mt-1">{inventory?.active_policy_count || 0}</div>
              </div>
              <div className="bg-gray-950 p-3 rounded border border-gray-800">
                <span className="text-gray-400">Data Lifecycle Records Count:</span>
                <div className="text-sm font-semibold text-gray-200 mt-1">
                  {inventory?.data_lifecycle_records_count || 0}
                </div>
              </div>
            </div>
          </div>

          <div className="bg-gray-900/60 border border-gray-800 rounded p-5">
            <h3 className="text-lg font-semibold text-gray-200">Target Release Manifest Definition</h3>
            <p className="text-sm text-gray-400 mt-1">
              Supply target JSON/YAML manifest to evaluate compatibility, dependency impacts, and preflight rules.
            </p>
            <textarea
              value={manifestText}
              onChange={(e) => setManifestText(e.target.value)}
              rows={12}
              className="w-full mt-3 p-3 bg-gray-950 font-mono text-xs text-gray-200 rounded border border-gray-800 focus:border-blue-500 focus:outline-none"
            />
            <div className="mt-3 flex justify-end">
              <button
                onClick={assessCompatibilityAndImpact}
                className="px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded text-sm font-medium transition"
              >
                Assess Compatibility & Impact
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Tab 2: Compatibility & Impact */}
      {activeTab === 'compat' && (
        <div className="mt-6 space-y-6">
          <div className="bg-gray-900/60 border border-gray-800 rounded p-5">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-lg font-semibold text-gray-200">Compatibility Assessment</h3>
                <p className="text-sm text-gray-400">Deterministic component evaluation against running installation.</p>
              </div>
              {compatibility && (
                <span
                  className={`px-3 py-1 rounded text-xs font-bold ${
                    compatibility.overall_status === 'COMPATIBLE'
                      ? 'bg-emerald-950 text-emerald-300 border border-emerald-800'
                      : compatibility.overall_status === 'COMPATIBLE_WITH_WARNINGS'
                      ? 'bg-amber-950 text-amber-300 border border-amber-800'
                      : 'bg-red-950 text-red-300 border border-red-800'
                  }`}
                >
                  {compatibility.overall_status}
                </span>
              )}
            </div>

            {compatibility ? (
              <div className="mt-4 space-y-3">
                {Object.entries(compatibility.component_evaluations || {}).map(([comp, val]) => (
                  <div key={comp} className="flex items-center justify-between p-3 bg-gray-950 rounded border border-gray-800 text-sm">
                    <div>
                      <div className="font-semibold text-gray-200 capitalize">{comp.replace('_', ' ')}</div>
                      <div className="text-xs text-gray-400 mt-0.5">{val.notes}</div>
                    </div>
                    <span className={`text-xs font-bold px-2 py-0.5 rounded ${val.is_compatible ? 'text-emerald-400 bg-emerald-950/60' : 'text-red-400 bg-red-950/60'}`}>
                      {val.is_compatible ? 'COMPATIBLE' : 'INCOMPATIBLE'}
                    </span>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-sm text-gray-500 mt-4">No compatibility assessment run yet. Click 'Assess Compatibility & Impact'.</p>
            )}
          </div>

          <div className="bg-gray-900/60 border border-gray-800 rounded p-5">
            <h3 className="text-lg font-semibold text-gray-200">Dependency Impact & Reversibility</h3>
            <p className="text-sm text-gray-400">Impact paths, risk classifications, and historical evidence safety.</p>

            {impact ? (
              <div className="mt-4 space-y-3">
                <div className="flex space-x-4 mb-4">
                  <div className="px-3 py-1.5 bg-gray-950 rounded border border-gray-800 text-xs">
                    Highest Risk: <span className="font-bold text-amber-400">{impact.highest_risk}</span>
                  </div>
                  <div className="px-3 py-1.5 bg-gray-950 rounded border border-gray-800 text-xs">
                    Irreversible Ops: <span className="font-bold text-magenta-400">{impact.irreversible_count}</span>
                  </div>
                  <div className="px-3 py-1.5 bg-gray-950 rounded border border-gray-800 text-xs">
                    Historical Evidence Risk:{' '}
                    <span className={`font-bold ${impact.historical_evidence_risk ? 'text-red-400' : 'text-emerald-400'}`}>
                      {impact.historical_evidence_risk ? 'YES' : 'NO'}
                    </span>
                  </div>
                </div>

                {impact.impact_entries?.map((e, idx) => (
                  <div key={idx} className="p-3 bg-gray-950 rounded border border-gray-800 text-xs flex justify-between items-center">
                    <div>
                      <span className="font-semibold text-gray-200">{e.operation}</span>
                      <div className="text-gray-400 mt-0.5">{e.dependency_path}</div>
                    </div>
                    <div className="flex space-x-2">
                      <span className="px-2 py-0.5 rounded bg-gray-800 text-yellow-300 font-mono">{e.risk}</span>
                      <span className="px-2 py-0.5 rounded bg-gray-800 text-purple-300 font-mono">{e.reversibility}</span>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-sm text-gray-500 mt-4">Run impact analysis to inspect affected database tables and policies.</p>
            )}
          </div>
        </div>
      )}

      {/* Tab 3: Preflight Checklist */}
      {activeTab === 'preflight' && (
        <div className="mt-6 space-y-6">
          <div className="bg-gray-900/60 border border-gray-800 rounded p-5">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-lg font-semibold text-gray-200">Executable Preflight Checklist</h3>
                <p className="text-sm text-gray-400">All checks must pass before any upgrade plan may be applied.</p>
              </div>
              <button
                onClick={runPreflight}
                className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded text-sm font-medium transition"
              >
                Run Preflight Checks
              </button>
            </div>

            {preflightReport ? (
              <div className="mt-4 space-y-3">
                <div className="flex space-x-4 mb-3">
                  <div className="px-3 py-1.5 bg-gray-950 rounded border border-gray-800 text-xs">
                    Passed: <span className="font-bold text-emerald-400">{preflightReport.passed_count}</span>
                  </div>
                  <div className="px-3 py-1.5 bg-gray-950 rounded border border-gray-800 text-xs">
                    Warnings: <span className="font-bold text-amber-400">{preflightReport.warnings_count}</span>
                  </div>
                  <div className="px-3 py-1.5 bg-gray-950 rounded border border-gray-800 text-xs">
                    Blockers: <span className="font-bold text-red-400">{preflightReport.blockers_count}</span>
                  </div>
                </div>

                {preflightReport.checks?.map((chk) => (
                  <div key={chk.check_id} className="p-3 bg-gray-950 rounded border border-gray-800 text-sm flex items-center justify-between">
                    <div>
                      <div className="font-semibold text-gray-200">{chk.name}</div>
                      <div className="text-xs text-gray-400 mt-0.5">{chk.reason}</div>
                      {chk.remediation && <div className="text-xs text-yellow-400 mt-0.5">Remediation: {chk.remediation}</div>}
                    </div>
                    <span
                      className={`text-xs font-bold px-2.5 py-1 rounded ${
                        chk.status === 'PASS'
                          ? 'bg-emerald-950 text-emerald-300 border border-emerald-800'
                          : chk.status === 'WARNING'
                          ? 'bg-amber-950 text-amber-300 border border-amber-800'
                          : 'bg-red-950 text-red-300 border border-red-800'
                      }`}
                    >
                      {chk.status}
                    </span>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-sm text-gray-500 mt-4">Click 'Run Preflight Checks' to inspect system readiness.</p>
            )}
          </div>
        </div>
      )}

      {/* Tab 4: Upgrade Planner & Approval */}
      {activeTab === 'planner' && (
        <div className="mt-6 space-y-6">
          <div className="bg-gray-900/60 border border-gray-800 rounded p-5">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-lg font-semibold text-gray-200">Declarative Upgrade Plan</h3>
                <p className="text-sm text-gray-400">Strictly ordered, deterministic operation sequence with SHA-256 fingerprint.</p>
              </div>
              <div className="flex space-x-3">
                <button
                  onClick={() => generatePlan(true)}
                  className="px-3 py-1.5 bg-gray-800 hover:bg-gray-700 text-gray-200 rounded text-sm font-medium border border-gray-700"
                >
                  Dry-Run Plan
                </button>
                <button
                  onClick={() => generatePlan(false)}
                  className="px-3 py-1.5 bg-blue-600 hover:bg-blue-500 text-white rounded text-sm font-medium"
                >
                  Prepare Plan
                </button>
              </div>
            </div>

            {plan ? (
              <div className="mt-4 space-y-4">
                <div className="p-3 bg-gray-950 rounded border border-gray-800 text-xs flex justify-between items-center">
                  <div>
                    <span className="text-gray-400">Plan ID:</span> <span className="font-mono text-blue-400">{plan.plan_id}</span>
                    <div className="text-gray-500 mt-0.5">Mode: {plan.is_dry_run ? 'DRY-RUN' : 'LIVE PREPARED'} | Reversibility: {plan.reversibility_summary}</div>
                  </div>
                  <div className="text-right">
                    <span className="text-gray-400">Plan Fingerprint:</span>
                    <div className="font-mono text-emerald-400">{plan.plan_fingerprint?.slice(0, 16)}...</div>
                  </div>
                </div>

                <div className="space-y-2">
                  {plan.operations?.map((op) => (
                    <div key={op.operation_id} className="p-2.5 bg-gray-950 rounded border border-gray-800 text-xs flex items-center justify-between">
                      <div className="flex items-center space-x-3">
                        <span className="font-bold text-gray-400">#{op.sequence}</span>
                        <span className="font-semibold text-gray-200">{op.description}</span>
                      </div>
                      <span className="px-2 py-0.5 rounded bg-gray-800 text-blue-300 font-mono">{op.operation_type}</span>
                    </div>
                  ))}
                </div>

                {/* Approval Section */}
                <div className="mt-6 p-4 bg-gray-950 rounded border border-gray-800">
                  <h4 className="text-sm font-bold text-gray-200">Cryptographic Operator Approval</h4>
                  <p className="text-xs text-gray-400 mt-0.5">
                    Approval is bound to the exact plan fingerprint and will be automatically invalidated if source state drifts.
                  </p>

                  <div className="flex items-center space-x-3 mt-3">
                    <input
                      type="text"
                      value={operatorName}
                      onChange={(e) => setOperatorName(e.target.value)}
                      placeholder="Operator Name"
                      className="px-3 py-1.5 bg-gray-900 border border-gray-700 rounded text-xs text-gray-200 focus:outline-none"
                    />
                    <button
                      onClick={grantApproval}
                      className="px-4 py-1.5 bg-emerald-600 hover:bg-emerald-500 text-white rounded text-xs font-semibold"
                    >
                      Grant Cryptographic Approval
                    </button>
                  </div>

                  {approval && (
                    <div className="mt-3 p-2 bg-emerald-950/40 border border-emerald-800 rounded text-xs text-emerald-300">
                      Approval ID: <span className="font-mono">{approval.approval_id}</span> | Status:{' '}
                      <span className="font-bold">{approval.is_valid ? 'VALID & BOUND' : 'INVALID'}</span>
                    </div>
                  )}
                </div>
              </div>
            ) : (
              <p className="text-sm text-gray-500 mt-4">No plan generated. Click 'Dry-Run Plan' or 'Prepare Plan'.</p>
            )}
          </div>
        </div>
      )}

      {/* Tab 5: Execution Progress & Checkpoints */}
      {activeTab === 'execution' && (
        <div className="mt-6 space-y-6">
          <div className="bg-gray-900/60 border border-gray-800 rounded p-5">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-lg font-semibold text-gray-200">Checkpointed Upgrade Execution</h3>
                <p className="text-sm text-gray-400">Atomic checkpoints recorded at every operational boundary.</p>
              </div>
              <div className="flex space-x-3">
                <button
                  onClick={() => executePlan(true)}
                  disabled={!approval}
                  className="px-3 py-1.5 bg-gray-800 hover:bg-gray-700 text-gray-200 rounded text-sm font-medium border border-gray-700 disabled:opacity-40"
                >
                  Simulate Execution
                </button>
                <button
                  onClick={() => executePlan(false)}
                  disabled={!approval}
                  className="px-4 py-1.5 bg-blue-600 hover:bg-blue-500 text-white rounded text-sm font-semibold disabled:opacity-40"
                >
                  Execute Live Upgrade
                </button>
              </div>
            </div>

            {executionResult ? (
              <div className="mt-4 space-y-3">
                <div className="p-3 bg-gray-950 rounded border border-gray-800 text-xs">
                  Execution State: <span className="font-bold text-emerald-400">{executionResult.lifecycle_state}</span> |
                  Checkpoints: <span className="font-bold text-gray-200">{executionResult.checkpoints_count}</span> | Total Duration:{' '}
                  <span className="font-bold text-blue-400">{executionResult.total_duration_ms?.toFixed(1)} ms</span>
                </div>

                <div className="space-y-2">
                  {executionResult.checkpoints?.map((chk) => (
                    <div key={chk.checkpoint_id} className="p-2.5 bg-gray-950 rounded border border-gray-800 text-xs flex justify-between items-center">
                      <div className="flex items-center space-x-2">
                        <CheckCircle className="w-4 h-4 text-emerald-400" />
                        <span className="font-semibold text-gray-200">{chk.checkpoint_id}</span>
                        <span className="text-gray-500">({chk.operation_id})</span>
                      </div>
                      <span className="px-2 py-0.5 rounded bg-emerald-950 text-emerald-300 font-mono">{chk.status}</span>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <p className="text-sm text-gray-500 mt-4">Approve a plan and trigger execution to view checkpoint progression.</p>
            )}
          </div>
        </div>
      )}

      {/* Tab 6: Verification & Recovery */}
      {activeTab === 'verification' && (
        <div className="mt-6 space-y-6">
          <div className="bg-gray-900/60 border border-gray-800 rounded p-5">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-lg font-semibold text-gray-200">Post-Upgrade Verification Suite</h3>
                <p className="text-sm text-gray-400">Independent validation of DB head, core tables, evidence readability, and secret redaction.</p>
              </div>
              <button
                onClick={verifyUpgrade}
                disabled={!plan}
                className="px-4 py-2 bg-purple-600 hover:bg-purple-500 text-white rounded text-sm font-medium disabled:opacity-40"
              >
                Run Verification Suite
              </button>
            </div>

            {verificationReport ? (
              <div className="mt-4 space-y-3">
                <div className="p-3 bg-gray-950 rounded border border-gray-800 text-xs flex items-center justify-between">
                  <div>
                    <span className="text-gray-400">Acceptance Verdict:</span>
                    <span
                      className={`ml-2 font-bold px-2 py-0.5 rounded ${
                        verificationReport.acceptance_state === 'VERIFIED'
                          ? 'bg-emerald-950 text-emerald-300'
                          : 'bg-red-950 text-red-300'
                      }`}
                    >
                      {verificationReport.acceptance_state}
                    </span>
                  </div>
                  <div className="text-gray-400">{verificationReport.justification}</div>
                </div>

                {verificationReport.checks?.map((chk, idx) => (
                  <div key={idx} className="p-2.5 bg-gray-950 rounded border border-gray-800 text-xs flex justify-between items-center">
                    <div>
                      <div className="font-semibold text-gray-200 capitalize">{chk.check_name.replace(/_/g, ' ')}</div>
                      <div className="text-gray-400">{chk.message}</div>
                    </div>
                    <span className="px-2 py-0.5 rounded bg-emerald-950 text-emerald-300 font-mono">{chk.status}</span>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-sm text-gray-500 mt-4">Click 'Run Verification Suite' following execution to generate acceptance report.</p>
            )}
          </div>

          {/* Synthetic Lab Certification Display */}
          {labResults && (
            <div className="bg-gray-900/60 border border-gray-800 rounded p-5">
              <h3 className="text-lg font-semibold text-gray-200">Release Lab Certification (Scenarios A–F)</h3>
              <div className="mt-3 grid grid-cols-2 md:grid-cols-3 gap-3">
                {Object.entries(labResults.scenarios || {}).map(([key, sc]) => (
                  <div key={key} className="p-3 bg-gray-950 rounded border border-gray-800 text-xs">
                    <div className="font-bold text-gray-300 uppercase">{key}</div>
                    <div className="text-gray-400 mt-1">{sc.name}</div>
                    <div className={`mt-2 font-bold ${sc.passed ? 'text-emerald-400' : 'text-red-400'}`}>
                      {sc.passed ? 'PASSED' : 'FAILED'}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
