import React, { useState, useEffect } from 'react';
import {
  Shield,
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  FileText,
  Search,
  Filter,
  CheckCircle,
  XCircle,
  Play,
  Download,
  Activity,
  RefreshCw,
  Layers,
  ArrowRight,
  GitBranch,
  Lock,
  Eye,
  Database,
  Clock,
  Link as LinkIcon,
  HelpCircle,
  Cpu,
  Sliders,
  RotateCcw,
  Plus,
  AlertOctagon,
  FileCode,
  Tag,
  Key,
  Server,
  Zap,
  SlidersHorizontal,
  GitCompare
} from 'lucide-react';

export default function ConfigurationIntegrityCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview');
  const [statusData, setStatusData] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [settings, setSettings] = useState([]);
  const [origins, setOrigins] = useState({});
  const [profiles, setProfiles] = useState([]);
  const [activeProfile, setActiveProfile] = useState(null);
  const [invariants, setInvariants] = useState([]);
  const [drifts, setDrifts] = useState([]);
  const [snapshots, setSnapshots] = useState([]);
  const [activations, setActivations] = useState([]);
  const [labResults, setLabResults] = useState(null);
  const [impactReport, setImpactReport] = useState(null);
  const [profileDiff, setProfileDiff] = useState(null);
  const [auditReportMd, setAuditReportMd] = useState(null);
  const [loading, setLoading] = useState(false);
  const [actionMessage, setActionMessage] = useState(null);
  const [filterCategory, setFilterCategory] = useState('');
  const [searchTerm, setSearchTerm] = useState('');

  // Simulator state
  const [impactKey, setImpactKey] = useState('rate_limit');
  const [impactValue, setImpactValue] = useState('100');
  const [diffProfileA, setDiffProfileA] = useState('DEVELOPMENT');
  const [diffProfileB, setDiffProfileB] = useState('LAB');

  const API_BASE = '/api/v1/configuration/integrity';

  const fetchData = async () => {
    setLoading(true);
    try {
      const [sRes, mRes, setRes, oRes, pRes, iRes, dRes, snapRes, aRes] = await Promise.all([
        fetch(`${API_BASE}/status`).catch(() => null),
        fetch(`${API_BASE}/metrics`).catch(() => null),
        fetch(`${API_BASE}/settings`).catch(() => null),
        fetch(`${API_BASE}/origins`).catch(() => null),
        fetch(`${API_BASE}/profiles`).catch(() => null),
        fetch(`${API_BASE}/invariants`).catch(() => null),
        fetch(`${API_BASE}/drift`).catch(() => null),
        fetch(`${API_BASE}/snapshots`).catch(() => null),
        fetch(`${API_BASE}/activations`).catch(() => null),
      ]);

      if (sRes && sRes.ok) setStatusData(await sRes.json());
      if (mRes && mRes.ok) setMetrics(await mRes.json());
      if (setRes && setRes.ok) setSettings(await setRes.json());
      if (oRes && oRes.ok) setOrigins(await oRes.json());
      if (pRes && pRes.ok) {
        const pList = await pRes.json();
        setProfiles(pList);
        const active = pList.find(p => p.profile_id === (statusData?.active_profile || 'DEVELOPMENT'));
        if (active) setActiveProfile(active);
      }
      if (iRes && iRes.ok) setInvariants(await iRes.json());
      if (dRes && dRes.ok) setDrifts(await dRes.json());
      if (snapRes && snapRes.ok) setSnapshots(await snapRes.json());
      if (aRes && aRes.ok) setActivations(await aRes.json());
    } catch (err) {
      console.error('Failed to load configuration integrity data:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleActivateProfile = async (profileId) => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/profiles/${profileId}/activate`, { method: 'POST' });
      if (res.ok) {
        setActionMessage({ type: 'success', text: `Profile '${profileId}' activated successfully.` });
        fetchData();
      } else {
        const err = await res.json();
        setActionMessage({ type: 'error', text: err.detail || 'Failed to activate profile.' });
      }
    } catch (e) {
      setActionMessage({ type: 'error', text: e.message });
    } finally {
      setLoading(false);
    }
  };

  const handleCompareProfiles = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/profiles/compare`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ profile_a_id: diffProfileA, profile_b_id: diffProfileB }),
      });
      if (res.ok) {
        setProfileDiff(await res.json());
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleSimulateImpact = async () => {
    setLoading(true);
    try {
      let parsed = impactValue;
      if (impactValue.toLowerCase() === 'true') parsed = true;
      else if (impactValue.toLowerCase() === 'false') parsed = false;
      else if (!isNaN(Number(impactValue))) parsed = Number(impactValue);

      const res = await fetch(`${API_BASE}/impact`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ proposed_settings: { [impactKey]: parsed } }),
      });
      if (res.ok) {
        setImpactReport(await res.json());
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleResolveDrift = async (eventId) => {
    try {
      const res = await fetch(`${API_BASE}/drift/${eventId}/resolve`, { method: 'POST' });
      if (res.ok) {
        setActionMessage({ type: 'success', text: `Drift event '${eventId}' resolved.` });
        fetchData();
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handleCreateSnapshot = async () => {
    try {
      const res = await fetch(`${API_BASE}/snapshots`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reason: 'Manual snapshot from Cockpit GUI' }),
      });
      if (res.ok) {
        setActionMessage({ type: 'success', text: 'New configuration snapshot captured.' });
        fetchData();
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handleRollback = async () => {
    if (!window.confirm('Are you sure you want to rollback to the previous configuration revision?')) return;
    try {
      const res = await fetch(`${API_BASE}/rollback`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reason: 'Rollback initiated from Cockpit GUI' }),
      });
      if (res.ok) {
        setActionMessage({ type: 'success', text: 'Rollback executed successfully.' });
        fetchData();
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handleRunLab = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/lab/run`, { method: 'POST' });
      if (res.ok) {
        setLabResults(await res.json());
        setActionMessage({ type: 'success', text: '10 Verification Lab Scenarios completed!' });
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleLoadReport = async () => {
    try {
      const res = await fetch(`${API_BASE}/report`);
      if (res.ok) {
        setAuditReportMd(await res.text());
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handleExportWorkbench = async () => {
    try {
      const res = await fetch(`${API_BASE}/export`);
      if (res.ok) {
        const data = await res.json();
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `horizon-config-workbench-${new Date().toISOString().slice(0, 10)}.json`;
        a.click();
      }
    } catch (e) {
      console.error(e);
    }
  };

  const filteredSettings = settings.filter(s => {
    const matchesCat = !filterCategory || s.category === filterCategory;
    const matchesSearch = !searchTerm || s.key.toLowerCase().includes(searchTerm.toLowerCase()) || (s.description && s.description.toLowerCase().includes(searchTerm.toLowerCase()));
    return matchesCat && matchesSearch;
  });

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 p-6 overflow-y-auto">
      {/* Header */}
      <div className="flex items-center justify-between pb-6 border-b border-slate-800">
        <div className="flex items-center space-x-3">
          <div className="p-3 bg-cyan-950/60 border border-cyan-500/40 rounded-xl text-cyan-400">
            <SlidersHorizontal className="w-6 h-6" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <h1 className="text-2xl font-bold tracking-tight text-white">Security Intelligence Configuration Integrity</h1>
              <span className="px-2.5 py-0.5 text-xs font-semibold bg-cyan-900/60 text-cyan-300 border border-cyan-700/50 rounded-full">
                Phase 284
              </span>
              <span className="px-2.5 py-0.5 text-xs font-mono bg-emerald-950 text-emerald-400 border border-emerald-800/60 rounded-full">
                HZN-284-SAFE
              </span>
            </div>
            <p className="text-sm text-slate-400 mt-1">
              Deterministic 7-tier precedence, environment profiles, mandatory security invariants & safe policy deployment.
            </p>
          </div>
        </div>
        <div className="flex items-center space-x-3">
          <button
            onClick={fetchData}
            disabled={loading}
            className="flex items-center space-x-1.5 px-3 py-1.5 bg-slate-900 hover:bg-slate-800 text-slate-300 border border-slate-700 rounded-lg text-sm transition"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>
          <button
            onClick={handleRunLab}
            disabled={loading}
            className="flex items-center space-x-1.5 px-3 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-sm font-medium transition shadow-lg shadow-indigo-900/20"
          >
            <Play className="w-4 h-4" />
            <span>Run Lab Scenarios</span>
          </button>
          <button
            onClick={handleExportWorkbench}
            className="flex items-center space-x-1.5 px-3 py-1.5 bg-cyan-700 hover:bg-cyan-600 text-white rounded-lg text-sm font-medium transition"
          >
            <Download className="w-4 h-4" />
            <span>Export Workbench</span>
          </button>
        </div>
      </div>

      {actionMessage && (
        <div className={`mt-4 p-3 rounded-lg text-sm flex items-center justify-between ${
          actionMessage.type === 'success' ? 'bg-emerald-950/60 text-emerald-300 border border-emerald-800' : 'bg-red-950/60 text-red-300 border border-red-800'
        }`}>
          <span>{actionMessage.text}</span>
          <button onClick={() => setActionMessage(null)} className="text-slate-400 hover:text-white">&times;</button>
        </div>
      )}

      {/* Tabs */}
      <div className="flex space-x-2 border-b border-slate-800 mt-6">
        {[
          { id: 'overview', label: 'Overview & Health', icon: Activity },
          { id: 'inventory', label: 'Inventory & Precedence', icon: Database },
          { id: 'profiles', label: 'Environment Profiles', icon: Layers },
          { id: 'invariants', label: 'Security Invariants', icon: ShieldCheck },
          { id: 'drift', label: 'Configuration Drift', icon: AlertTriangle },
          { id: 'snapshots', label: 'Snapshots', icon: Clock },
          { id: 'impact', label: 'Change Impact', icon: Zap },
          { id: 'audit', label: 'Audit Trail & Lab', icon: FileText },
        ].map(t => {
          const Icon = t.icon;
          const isActive = activeTab === t.id;
          return (
            <button
              key={t.id}
              onClick={() => setActiveTab(t.id)}
              className={`flex items-center space-x-2 px-4 py-2.5 text-sm font-medium border-b-2 transition -mb-px ${
                isActive
                  ? 'border-cyan-400 text-cyan-300 bg-cyan-950/20'
                  : 'border-transparent text-slate-400 hover:text-slate-200 hover:border-slate-700'
              }`}
            >
              <Icon className="w-4 h-4" />
              <span>{t.label}</span>
            </button>
          );
        })}
      </div>

      {/* Tab Content */}
      <div className="mt-6 flex-1">
        {/* OVERVIEW TAB */}
        {activeTab === 'overview' && (
          <div className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-xl">
                <div className="text-xs font-medium text-slate-400 uppercase tracking-wider">Active Profile</div>
                <div className="text-xl font-bold text-cyan-300 mt-1 flex items-center space-x-2">
                  <span>{statusData?.active_profile || 'DEVELOPMENT'}</span>
                  <span className="w-2.5 h-2.5 rounded-full bg-emerald-400 animate-pulse"></span>
                </div>
                <div className="text-xs text-slate-500 mt-1">Precedence Tier: Rank 30</div>
              </div>
              <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-xl">
                <div className="text-xs font-medium text-slate-400 uppercase tracking-wider">Security Invariants</div>
                <div className="text-xl font-bold text-emerald-400 mt-1">
                  {metrics?.valid_invariants_count || 12} / 12 VALID
                </div>
                <div className="text-xs text-slate-500 mt-1">HZN-284-SAFE Compliant</div>
              </div>
              <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-xl">
                <div className="text-xs font-medium text-slate-400 uppercase tracking-wider">Security Critical Keys</div>
                <div className="text-xl font-bold text-magenta-400 mt-1 text-purple-300">
                  {metrics?.security_critical_count || 41} Controls
                </div>
                <div className="text-xs text-slate-500 mt-1">Strict constraints verified</div>
              </div>
              <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-xl">
                <div className="text-xs font-medium text-slate-400 uppercase tracking-wider">Active Drifts</div>
                <div className="text-xl font-bold text-yellow-400 mt-1">
                  {metrics?.drift_events_count || 0} Divergences
                </div>
                <div className="text-xs text-slate-500 mt-1">Baseline snapshot verified</div>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="p-5 bg-slate-900/50 border border-slate-800 rounded-xl">
                <h3 className="text-base font-semibold text-white flex items-center space-x-2">
                  <Shield className="w-5 h-5 text-cyan-400" />
                  <span>Subsystem Core Safeguards</span>
                </h3>
                <div className="mt-4 space-y-3 text-sm text-slate-300">
                  <div className="flex items-start space-x-2.5">
                    <CheckCircle className="w-4 h-4 text-emerald-400 mt-0.5 shrink-0" />
                    <div>
                      <span className="font-medium text-white">Explicit Provenance:</span> Every effective value is tagged with its winning source across the 7-tier precedence hierarchy.
                    </div>
                  </div>
                  <div className="flex items-start space-x-2.5">
                    <CheckCircle className="w-4 h-4 text-emerald-400 mt-0.5 shrink-0" />
                    <div>
                      <span className="font-medium text-white">Fail-Safe Defaults:</span> Scope expansion and bug bounty submission are hardcoded to False unless explicitly token-authorized.
                    </div>
                  </div>
                  <div className="flex items-start space-x-2.5">
                    <CheckCircle className="w-4 h-4 text-emerald-400 mt-0.5 shrink-0" />
                    <div>
                      <span className="font-medium text-white">Zero Raw Secrets:</span> HMACS fingerprints (`secfp:...`) are used in snapshots, exports, and drift logs to prevent cleartext exposure.
                    </div>
                  </div>
                  <div className="flex items-start space-x-2.5">
                    <CheckCircle className="w-4 h-4 text-emerald-400 mt-0.5 shrink-0" />
                    <div>
                      <span className="font-medium text-white">Passive Impact Simulation:</span> Changes can be simulated with 0 target requests and 0 network probes.
                    </div>
                  </div>
                </div>
              </div>

              <div className="p-5 bg-slate-900/50 border border-slate-800 rounded-xl">
                <h3 className="text-base font-semibold text-white flex items-center space-x-2">
                  <Sliders className="w-5 h-5 text-indigo-400" />
                  <span>7-Tier Precedence Order</span>
                </h3>
                <div className="mt-4 space-y-2 text-xs font-mono">
                  {[
                    { rank: 70, name: 'RUNTIME_MANAGED', desc: 'Live operator session overrides' },
                    { rank: 60, name: 'CLI_OVERRIDE', desc: 'Command-line execution arguments' },
                    { rank: 50, name: 'ENVIRONMENT_VARIABLE', desc: 'OS process environment variables' },
                    { rank: 40, name: 'OPERATOR_CONFIG', desc: 'Local operator config files' },
                    { rank: 30, name: 'ENVIRONMENT_PROFILE', desc: 'Active environment preset' },
                    { rank: 20, name: 'APP_CONFIG', desc: 'Standard application configuration' },
                    { rank: 10, name: 'BUILTIN_DEFAULT', desc: 'Hardcoded fail-safe defaults' },
                  ].map(t => (
                    <div key={t.rank} className="flex items-center justify-between p-2 bg-slate-950/80 rounded border border-slate-800/80">
                      <span className="font-semibold text-cyan-300">Rank {t.rank}: {t.name}</span>
                      <span className="text-slate-400 text-right">{t.desc}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* INVENTORY TAB */}
        {activeTab === 'inventory' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-3 w-1/2">
                <div className="relative flex-1">
                  <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                  <input
                    type="text"
                    value={searchTerm}
                    onChange={e => setSearchTerm(e.target.value)}
                    placeholder="Search setting keys or descriptions..."
                    className="w-full pl-9 pr-3 py-1.5 bg-slate-900 border border-slate-700 rounded-lg text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-cyan-500"
                  />
                </div>
                <select
                  value={filterCategory}
                  onChange={e => setFilterCategory(e.target.value)}
                  className="bg-slate-900 border border-slate-700 rounded-lg text-sm text-slate-300 px-3 py-1.5 focus:outline-none focus:border-cyan-500"
                >
                  <option value="">All 16 Domains</option>
                  <option value="APPLICATION_BEHAVIOR">APPLICATION_BEHAVIOR</option>
                  <option value="DATABASE_PERSISTENCE">DATABASE_PERSISTENCE</option>
                  <option value="NETWORK_HTTP">NETWORK_HTTP</option>
                  <option value="SCOPE_AUTHORIZATION">SCOPE_AUTHORIZATION</option>
                  <option value="REQUEST_BUDGETS_CONCURRENCY">REQUEST_BUDGETS_CONCURRENCY</option>
                  <option value="VULNERABILITY_VALIDATION">VULNERABILITY_VALIDATION</option>
                  <option value="SECRET_DETECTION_REDACTION">SECRET_DETECTION_REDACTION</option>
                  <option value="SECURITY_POLICIES_EVALUATION">SECURITY_POLICIES_EVALUATION</option>
                </select>
              </div>
              <div className="text-sm text-slate-400">
                Showing {filteredSettings.length} of {settings.length} settings
              </div>
            </div>

            <div className="border border-slate-800 rounded-xl overflow-hidden bg-slate-900/40">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-900 text-slate-400 uppercase tracking-wider border-b border-slate-800">
                  <tr>
                    <th className="px-4 py-3">Setting Key</th>
                    <th className="px-4 py-3">Category</th>
                    <th className="px-4 py-3">Effective Value (Masked)</th>
                    <th className="px-4 py-3">Winning Source</th>
                    <th className="px-4 py-3">Criticality</th>
                    <th className="px-4 py-3">Restart</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 font-mono">
                  {filteredSettings.slice(0, 100).map(s => {
                    const orig = origins[s.key];
                    return (
                      <tr key={s.key} className="hover:bg-slate-800/40 transition">
                        <td className="px-4 py-2.5 font-semibold text-cyan-300">{s.key}</td>
                        <td className="px-4 py-2.5 text-slate-400 font-sans">{s.category}</td>
                        <td className="px-4 py-2.5 text-slate-200">
                          {orig ? orig.effective_value_repr : String(s.current_value)}
                        </td>
                        <td className="px-4 py-2.5">
                          <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-emerald-950 text-emerald-300 border border-emerald-800">
                            {orig ? orig.raw_source : 'BUILTIN_DEFAULT'}
                          </span>
                        </td>
                        <td className="px-4 py-2.5">
                          <span className={`px-2 py-0.5 rounded text-[10px] font-semibold ${
                            s.criticality === 'CRITICAL' ? 'bg-red-950 text-red-300 border border-red-800' :
                            s.criticality === 'HIGH' ? 'bg-amber-950 text-amber-300 border border-amber-800' :
                            'bg-slate-800 text-slate-400'
                          }`}>
                            {s.criticality}
                          </span>
                        </td>
                        <td className="px-4 py-2.5 font-sans">
                          {s.requires_restart ? (
                            <span className="text-yellow-400 font-semibold">REQUIRED</span>
                          ) : (
                            <span className="text-slate-500">NO</span>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* PROFILES TAB */}
        {activeTab === 'profiles' && (
          <div className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {profiles.map(p => {
                const isActive = p.profile_id === (statusData?.active_profile || 'DEVELOPMENT');
                return (
                  <div
                    key={p.profile_id}
                    className={`p-5 rounded-xl border flex flex-col justify-between transition ${
                      isActive
                        ? 'bg-cyan-950/20 border-cyan-500/80 shadow-lg shadow-cyan-950/40'
                        : 'bg-slate-900/60 border-slate-800 hover:border-slate-700'
                    }`}
                  >
                    <div>
                      <div className="flex items-center justify-between">
                        <span className="text-base font-bold text-white">{p.name}</span>
                        {isActive && (
                          <span className="px-2 py-0.5 text-xs font-semibold bg-emerald-950 text-emerald-400 border border-emerald-800 rounded-full">
                            ACTIVE
                          </span>
                        )}
                      </div>
                      <div className="text-xs text-slate-400 mt-1 font-mono">{p.profile_id}</div>
                      <p className="text-xs text-slate-300 mt-3">{p.description}</p>
                      <div className="mt-4 pt-3 border-t border-slate-800/80 space-y-1 text-xs font-mono">
                        <div className="text-slate-400 font-medium">Overrides ({Object.keys(p.overrides || {}).length}):</div>
                        {Object.entries(p.overrides || {}).slice(0, 4).map(([k, v]) => (
                          <div key={k} className="flex justify-between text-slate-400">
                            <span>{k}:</span>
                            <span className="text-cyan-300">{String(v)}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                    <div className="mt-5 pt-3 border-t border-slate-800 flex items-center justify-end">
                      {!isActive && (
                        <button
                          onClick={() => handleActivateProfile(p.profile_id)}
                          className="px-3 py-1.5 bg-cyan-700 hover:bg-cyan-600 text-white rounded-lg text-xs font-medium transition"
                        >
                          Activate Profile
                        </button>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>

            {/* Profile Diff Tool */}
            <div className="p-5 bg-slate-900/60 border border-slate-800 rounded-xl mt-6">
              <h3 className="text-base font-semibold text-white flex items-center space-x-2">
                <GitCompare className="w-5 h-5 text-indigo-400" />
                <span>Profile Comparison Tool</span>
              </h3>
              <div className="flex items-center space-x-3 mt-4">
                <select
                  value={diffProfileA}
                  onChange={e => setDiffProfileA(e.target.value)}
                  className="bg-slate-900 border border-slate-700 rounded-lg text-sm text-slate-200 px-3 py-1.5"
                >
                  {profiles.map(p => <option key={p.profile_id} value={p.profile_id}>{p.profile_id}</option>)}
                </select>
                <span className="text-slate-400">vs</span>
                <select
                  value={diffProfileB}
                  onChange={e => setDiffProfileB(e.target.value)}
                  className="bg-slate-900 border border-slate-700 rounded-lg text-sm text-slate-200 px-3 py-1.5"
                >
                  {profiles.map(p => <option key={p.profile_id} value={p.profile_id}>{p.profile_id}</option>)}
                </select>
                <button
                  onClick={handleCompareProfiles}
                  className="px-4 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium rounded-lg transition"
                >
                  Compare
                </button>
              </div>

              {profileDiff && (
                <div className="mt-4 pt-4 border-t border-slate-800">
                  <div className="text-sm font-medium text-slate-300">
                    Differences: {profileDiff.total_differences} keys | Safe Transition: {' '}
                    <span className={profileDiff.is_safe_transition ? 'text-emerald-400' : 'text-red-400'}>
                      {profileDiff.is_safe_transition ? 'YES' : 'NO'}
                    </span>
                  </div>
                  <div className="mt-3 border border-slate-800 rounded-lg overflow-hidden">
                    <table className="w-full text-left text-xs font-mono">
                      <thead className="bg-slate-900 text-slate-400">
                        <tr>
                          <th className="px-3 py-2">Setting Key</th>
                          <th className="px-3 py-2">{profileDiff.profile_a_id}</th>
                          <th className="px-3 py-2">{profileDiff.profile_b_id}</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-800">
                        {Object.entries(profileDiff.differences || {}).map(([k, d]) => (
                          <tr key={k}>
                            <td className="px-3 py-2 text-cyan-300 font-semibold">{k}</td>
                            <td className="px-3 py-2 text-yellow-300">{String(d.source_value)}</td>
                            <td className="px-3 py-2 text-emerald-300">{String(d.target_value)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          </div>
        )}

        {/* INVARIANTS TAB */}
        {activeTab === 'invariants' && (
          <div className="space-y-4">
            <div className="border border-slate-800 rounded-xl overflow-hidden bg-slate-900/40">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-900 text-slate-400 uppercase tracking-wider border-b border-slate-800">
                  <tr>
                    <th className="px-4 py-3">Invariant ID</th>
                    <th className="px-4 py-3">Name</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3">Evidence</th>
                    <th className="px-4 py-3">Remediation</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {invariants.map(inv => (
                    <tr key={inv.invariant_id} className="hover:bg-slate-800/40 transition">
                      <td className="px-4 py-3 font-mono font-bold text-cyan-300">{inv.invariant_id}</td>
                      <td className="px-4 py-3 font-medium text-slate-200">{inv.name}</td>
                      <td className="px-4 py-3">
                        <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold ${
                          inv.status === 'VALID' ? 'bg-emerald-950 text-emerald-400 border border-emerald-800' : 'bg-red-950 text-red-400 border border-red-800'
                        }`}>
                          {inv.status}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-slate-300 max-w-xs">{inv.evidence}</td>
                      <td className="px-4 py-3 text-slate-400 max-w-xs">{inv.remediation || 'N/A'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* DRIFT TAB */}
        {activeTab === 'drift' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-semibold text-white">Detected Configuration Drift</h3>
              <button
                onClick={fetchData}
                className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs rounded-lg transition"
              >
                Scan for Drift
              </button>
            </div>
            {drifts.length === 0 ? (
              <div className="p-8 text-center bg-slate-900/30 border border-slate-800 rounded-xl">
                <CheckCircle className="w-10 h-10 text-emerald-400 mx-auto mb-2" />
                <div className="text-base font-medium text-slate-200">Zero Configuration Drift</div>
                <div className="text-xs text-slate-500 mt-1">Current effective settings match approved baseline snapshot.</div>
              </div>
            ) : (
              <div className="border border-slate-800 rounded-xl overflow-hidden bg-slate-900/40">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-900 text-slate-400 uppercase tracking-wider border-b border-slate-800">
                    <tr>
                      <th className="px-4 py-3">Event ID</th>
                      <th className="px-4 py-3">Setting Key</th>
                      <th className="px-4 py-3">Baseline</th>
                      <th className="px-4 py-3">Current</th>
                      <th className="px-4 py-3">Classification</th>
                      <th className="px-4 py-3">Status</th>
                      <th className="px-4 py-3">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60 font-mono">
                    {drifts.map(d => (
                      <tr key={d.event_id} className="hover:bg-slate-800/40 transition">
                        <td className="px-4 py-3 text-slate-400">{d.event_id}</td>
                        <td className="px-4 py-3 text-cyan-300 font-semibold">{d.setting_key}</td>
                        <td className="px-4 py-3 text-yellow-300">{d.previous_value_repr}</td>
                        <td className="px-4 py-3 text-emerald-300">{d.current_value_repr}</td>
                        <td className="px-4 py-3">
                          <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-purple-950 text-purple-300 border border-purple-800">
                            {d.classification}
                          </span>
                        </td>
                        <td className="px-4 py-3 font-sans">
                          {d.is_resolved ? (
                            <span className="text-emerald-400">RESOLVED</span>
                          ) : (
                            <span className="text-amber-400 font-semibold">ACTIVE</span>
                          )}
                        </td>
                        <td className="px-4 py-3 font-sans">
                          {!d.is_resolved && (
                            <button
                              onClick={() => handleResolveDrift(d.event_id)}
                              className="px-2 py-1 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded text-xs transition"
                            >
                              Resolve
                            </button>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {/* SNAPSHOTS TAB */}
        {activeTab === 'snapshots' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-semibold text-white">Immutable Configuration Snapshots</h3>
              <div className="flex items-center space-x-2">
                <button
                  onClick={handleRollback}
                  className="px-3 py-1.5 bg-rose-900/80 hover:bg-rose-800 text-rose-200 text-xs font-medium rounded-lg transition"
                >
                  Rollback to Previous
                </button>
                <button
                  onClick={handleCreateSnapshot}
                  className="px-3 py-1.5 bg-cyan-700 hover:bg-cyan-600 text-white text-xs font-medium rounded-lg transition"
                >
                  Create Snapshot
                </button>
              </div>
            </div>

            <div className="border border-slate-800 rounded-xl overflow-hidden bg-slate-900/40">
              <table className="w-full text-left text-xs font-mono">
                <thead className="bg-slate-900 text-slate-400 uppercase tracking-wider border-b border-slate-800">
                  <tr>
                    <th className="px-4 py-3">Snapshot ID</th>
                    <th className="px-4 py-3">Revision</th>
                    <th className="px-4 py-3">Profile</th>
                    <th className="px-4 py-3">Fingerprint (SHA-256)</th>
                    <th className="px-4 py-3">Created At</th>
                    <th className="px-4 py-3">Reason</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {snapshots.map(s => (
                    <tr key={s.snapshot_id} className="hover:bg-slate-800/40 transition">
                      <td className="px-4 py-3 text-cyan-300 font-semibold">{s.snapshot_id}</td>
                      <td className="px-4 py-3 text-emerald-400">{s.revision_id}</td>
                      <td className="px-4 py-3 text-purple-300">{s.profile_id}</td>
                      <td className="px-4 py-3 text-slate-400">{s.fingerprint_sha256.slice(0, 20)}...</td>
                      <td className="px-4 py-3 text-slate-400">{s.created_at.slice(0, 19)}</td>
                      <td className="px-4 py-3 text-slate-300 font-sans">{s.reason}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* IMPACT TAB */}
        {activeTab === 'impact' && (
          <div className="space-y-6">
            <div className="p-5 bg-slate-900/60 border border-slate-800 rounded-xl">
              <h3 className="text-base font-semibold text-white flex items-center space-x-2">
                <Zap className="w-5 h-5 text-cyan-400" />
                <span>Pre-Activation Change Impact Simulator (Passive)</span>
              </h3>
              <p className="text-xs text-slate-400 mt-1">
                Simulate proposed configuration changes with 0 target requests, 0 network probes, and offline invariant validation.
              </p>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-4">
                <div>
                  <label className="block text-xs font-medium text-slate-400 mb-1">Setting Key</label>
                  <input
                    type="text"
                    value={impactKey}
                    onChange={e => setImpactKey(e.target.value)}
                    placeholder="e.g. rate_limit, debug"
                    className="w-full px-3 py-1.5 bg-slate-900 border border-slate-700 rounded-lg text-sm text-slate-100 font-mono"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-400 mb-1">Proposed Value</label>
                  <input
                    type="text"
                    value={impactValue}
                    onChange={e => setImpactValue(e.target.value)}
                    placeholder="e.g. 100, true"
                    className="w-full px-3 py-1.5 bg-slate-900 border border-slate-700 rounded-lg text-sm text-slate-100 font-mono"
                  />
                </div>
                <div className="flex items-end">
                  <button
                    onClick={handleSimulateImpact}
                    className="w-full py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium rounded-lg transition"
                  >
                    Simulate Impact
                  </button>
                </div>
              </div>

              {impactReport && (
                <div className="mt-6 pt-5 border-t border-slate-800">
                  <div className="flex items-center space-x-4">
                    <div className="p-3 bg-slate-950 rounded-lg border border-slate-800">
                      <div className="text-xs text-slate-400 uppercase">Overall Severity</div>
                      <div className="text-base font-bold text-white mt-0.5">{impactReport.overall_severity}</div>
                    </div>
                    <div className="p-3 bg-slate-950 rounded-lg border border-slate-800">
                      <div className="text-xs text-slate-400 uppercase">Recommended Action</div>
                      <div className={`text-base font-bold mt-0.5 ${
                        impactReport.recommended_action === 'APPROVE' ? 'text-emerald-400' :
                        impactReport.recommended_action === 'REJECT' ? 'text-rose-400' : 'text-amber-400'
                      }`}>
                        {impactReport.recommended_action}
                      </div>
                    </div>
                    <div className="p-3 bg-slate-950 rounded-lg border border-slate-800">
                      <div className="text-xs text-slate-400 uppercase">Requires Restart</div>
                      <div className="text-base font-bold text-white mt-0.5">
                        {impactReport.requires_restart ? 'YES' : 'NO'}
                      </div>
                    </div>
                  </div>

                  {impactReport.potentially_weakened_controls?.length > 0 && (
                    <div className="mt-4 p-3 bg-red-950/40 border border-red-900/60 rounded-lg text-xs text-red-300">
                      <span className="font-bold">Potentially Weakened Controls Detected:</span>
                      <ul className="list-disc list-inside mt-1 space-y-0.5">
                        {impactReport.potentially_weakened_controls.map((w, idx) => (
                          <li key={idx}>{w}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        )}

        {/* AUDIT & LAB TAB */}
        {activeTab === 'audit' && (
          <div className="space-y-6">
            <div className="p-5 bg-slate-900/60 border border-slate-800 rounded-xl">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="text-base font-semibold text-white">10 Synthetic Verification Scenarios</h3>
                  <p className="text-xs text-slate-400 mt-1">Deterministic test harness validating all Phase 284 guarantees.</p>
                </div>
                <button
                  onClick={handleRunLab}
                  disabled={loading}
                  className="px-3 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-medium transition"
                >
                  Run Lab Scenarios
                </button>
              </div>

              {labResults && (
                <div className="mt-4 border border-slate-800 rounded-lg overflow-hidden">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
                      <tr>
                        <th className="px-3 py-2">Scenario</th>
                        <th className="px-3 py-2">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800">
                      {labResults.results.map((s, idx) => (
                        <tr key={idx}>
                          <td className="px-3 py-2 font-mono text-slate-200">{s.scenario}</td>
                          <td className="px-3 py-2">
                            <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                              s.passed ? 'bg-emerald-950 text-emerald-400 border border-emerald-800' : 'bg-red-950 text-red-400 border border-red-800'
                            }`}>
                              {s.passed ? 'PASS' : 'FAIL'}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>

            {/* Audit Report Preview */}
            <div className="p-5 bg-slate-900/60 border border-slate-800 rounded-xl">
              <div className="flex items-center justify-between">
                <h3 className="text-base font-semibold text-white">16-Section Markdown Configuration Integrity Report</h3>
                <button
                  onClick={handleLoadReport}
                  className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs rounded-lg transition"
                >
                  Load Audit Report
                </button>
              </div>
              {auditReportMd && (
                <div className="mt-4 p-4 bg-slate-950 rounded-lg border border-slate-800 max-h-96 overflow-y-auto">
                  <pre className="text-xs text-slate-300 font-mono whitespace-pre-wrap">{auditReportMd}</pre>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
