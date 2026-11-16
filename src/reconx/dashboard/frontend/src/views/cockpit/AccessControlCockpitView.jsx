import React, { useState, useEffect } from 'react';
import {
  Lock,
  Unlock,
  Shield,
  Layers,
  Key,
  Users,
  Grid,
  Search,
  Filter,
  RefreshCw,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  FileText,
  Activity,
  ChevronRight,
  Eye,
  Sliders,
  Copy,
  Check,
  Clock,
  Sparkles,
  HelpCircle
} from 'lucide-react';

export default function AccessControlCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('MATRIX');
  const [searchQuery, setSearchQuery] = useState('');
  const [stateFilter, setStateFilter] = useState('ALL');
  const [selectedObsId, setSelectedObsId] = useState(null);
  const [selectedCellData, setSelectedCellData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [copied, setCopied] = useState(false);

  // Data states
  const [matrixData, setMatrixData] = useState(null);
  const [observations, setObservations] = useState([]);
  const [behaviors, setBehaviors] = useState({});
  const [history, setHistory] = useState([]);
  const [report, setReport] = useState(null);
  const [explanation, setExplanation] = useState(null);

  const targetId = activeProject?.target || 'demo-saas.com';

  useEffect(() => {
    fetchAccessControlData();
  }, [targetId]);

  const fetchAccessControlData = async () => {
    setLoading(true);
    try {
      const [matrixRes, obsRes, behRes, histRes, repRes] = await Promise.all([
        fetch(`/api/v1/access/${targetId}/matrix`),
        fetch(`/api/v1/access/${targetId}/observations`),
        fetch(`/api/v1/access/${targetId}/behaviors`),
        fetch(`/api/v1/access/${targetId}/history`),
        fetch(`/api/v1/access/${targetId}/report`),
      ]);

      if (matrixRes.ok && obsRes.ok) {
        const mData = await matrixRes.json();
        const oData = await obsRes.json();
        const bData = behRes.ok ? await behRes.json() : { behaviors: {} };
        const hData = histRes.ok ? await histRes.json() : { history: [] };
        const rData = repRes.ok ? await repRes.json() : null;

        setMatrixData(mData.matrix);
        setObservations(oData.observations || []);
        setBehaviors(bData.behaviors || {});
        setHistory(hData.history || []);
        setReport(rData);

        if (oData.observations && oData.observations.length > 0) {
          setSelectedObsId(oData.observations[0].observation_id);
          fetchExplanation(oData.observations[0].observation_id);
        }
      } else {
        createSampleData();
      }
    } catch (e) {
      console.error('Error fetching access control data:', e);
      createSampleData();
    } finally {
      setLoading(false);
    }
  };

  const createSampleData = () => {
    const sampleOps = [
      'GET:/api/v1/profile',
      'GET:/api/v1/projects',
      'GET:/api/v1/projects/{id}',
      'GET:/api/v1/reports',
      'POST:/api/v1/reports/export',
      'GET:/api/v1/admin/users',
      'GET:/api/v1/admin/settings',
      'GET:/api/v1/guest/info'
    ];
    const sampleCols = ['anonymous', 'user', 'manager', 'admin'];

    const sampleCells = {
      'GET:/api/v1/profile:anonymous': { access_state: 'AUTHENTICATION_REQUIRED', sample_status_codes: [401], evidence_refs: ['ev_net_01'] },
      'GET:/api/v1/profile:user': { access_state: 'ALLOWED_OBSERVED', sample_status_codes: [200], evidence_refs: ['ev_net_02'] },
      'GET:/api/v1/profile:manager': { access_state: 'ALLOWED_OBSERVED', sample_status_codes: [200], evidence_refs: ['ev_net_03'] },
      'GET:/api/v1/profile:admin': { access_state: 'ALLOWED_OBSERVED', sample_status_codes: [200], evidence_refs: ['ev_net_04'] },

      'GET:/api/v1/reports:anonymous': { access_state: 'AUTHENTICATION_REQUIRED', sample_status_codes: [401], evidence_refs: ['ev_net_11'] },
      'GET:/api/v1/reports:user': { access_state: 'DENIED_OBSERVED', sample_status_codes: [403], evidence_refs: ['ev_net_12'] },
      'GET:/api/v1/reports:manager': { access_state: 'ALLOWED_OBSERVED', sample_status_codes: [200], evidence_refs: ['ev_net_13'] },
      'GET:/api/v1/reports:admin': { access_state: 'ALLOWED_OBSERVED', sample_status_codes: [200], evidence_refs: ['ev_net_14'] },

      'GET:/api/v1/admin/users:anonymous': { access_state: 'AUTHENTICATION_REQUIRED', sample_status_codes: [401], evidence_refs: ['ev_net_21'] },
      'GET:/api/v1/admin/users:user': { access_state: 'DENIED_OBSERVED', sample_status_codes: [403], evidence_refs: ['ev_net_22'] },
      'GET:/api/v1/admin/users:manager': { access_state: 'DENIED_OBSERVED', sample_status_codes: [403], evidence_refs: ['ev_net_23'] },
      'GET:/api/v1/admin/users:admin': { access_state: 'ALLOWED_OBSERVED', sample_status_codes: [200], evidence_refs: ['ev_net_24'] },

      'GET:/api/v1/projects/{id}:user': { access_state: 'CONFLICTING', sample_status_codes: [200, 404], evidence_refs: ['ev_net_31'], is_conflicting: true },
      'GET:/api/v1/guest/info:anonymous': { access_state: 'ALLOWED_OBSERVED', sample_status_codes: [200], evidence_refs: ['ev_net_41'] },
    };

    setMatrixData({
      target_id: targetId,
      columns: sampleCols,
      rows: sampleOps,
      cells: sampleCells
    });

    const sampleObs = [
      {
        observation_id: 'aobs_sample_01',
        operation_id: 'GET:/api/v1/profile',
        context_id: 'ctx_user_01',
        role_ids: ['user'],
        identity_id: 'user_alice',
        status_code: 200,
        access_state: 'ALLOWED_OBSERVED',
        source: 'NETWORK',
        confidence: 'DIRECTLY_OBSERVED',
        evidence_reference: 'ev_net_02',
        observed_at: new Date().toISOString(),
        current_state: 'HTTP 200 successful interaction observed'
      },
      {
        observation_id: 'aobs_sample_02',
        operation_id: 'GET:/api/v1/reports',
        context_id: 'ctx_user_01',
        role_ids: ['user'],
        identity_id: 'user_alice',
        status_code: 403,
        access_state: 'DENIED_OBSERVED',
        source: 'NETWORK',
        confidence: 'DIRECTLY_OBSERVED',
        evidence_reference: 'ev_net_12',
        observed_at: new Date().toISOString(),
        current_state: 'HTTP 403 Forbidden: Principal lacks access privilege'
      }
    ];

    setObservations(sampleObs);
    setSelectedObsId(sampleObs[0].observation_id);
    setBehaviors({
      'GET:/api/v1/reports': { behavior_state: 'ROLE_DEPENDENT', description: 'Access varies across roles: user (403) vs manager/admin (200)' },
      'GET:/api/v1/projects/{id}': { behavior_state: 'IDENTITY_DEPENDENT', description: 'Access varies across identities sharing role user: Alice (200) vs Bob (404)' }
    });
  };

  const fetchExplanation = async (obsId) => {
    try {
      const res = await fetch(`/api/v1/access/${targetId}/explain/${obsId}`);
      if (res.ok) {
        const data = await res.json();
        setExplanation(data);
      }
    } catch (e) {
      console.error('Error fetching observation explanation:', e);
    }
  };

  const handleCellClick = (row, col) => {
    const key = `${row}:${col}`;
    const cell = matrixData?.cells?.[key] || {
      operation_id: row,
      column_key: col,
      access_state: 'NOT_OBSERVED',
      sample_status_codes: [],
      evidence_refs: []
    };
    setSelectedCellData({ ...cell, row, col });
  };

  const handleCopyReport = () => {
    if (report?.markdown_content) {
      navigator.clipboard.writeText(report.markdown_content);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const filteredObservations = observations.filter(o => {
    const matchesSearch =
      o.operation_id.toLowerCase().includes(searchQuery.toLowerCase()) ||
      (o.identity_id && o.identity_id.toLowerCase().includes(searchQuery.toLowerCase())) ||
      (o.current_state && o.current_state.toLowerCase().includes(searchQuery.toLowerCase()));
    const matchesState = stateFilter === 'ALL' || o.access_state === stateFilter;
    return matchesSearch && matchesState;
  });

  const selectedObs = observations.find(o => o.observation_id === selectedObsId) || observations[0];

  const renderBadge = (state) => {
    switch (state) {
      case 'ALLOWED_OBSERVED':
        return <span className="px-2 py-0.5 text-xs font-bold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 rounded">✓ ALLOWED</span>;
      case 'DENIED_OBSERVED':
        return <span className="px-2 py-0.5 text-xs font-bold bg-rose-500/10 text-rose-400 border border-rose-500/20 rounded">✕ DENIED</span>;
      case 'AUTHENTICATION_REQUIRED':
        return <span className="px-2 py-0.5 text-xs font-bold bg-yellow-500/10 text-yellow-400 border border-yellow-500/20 rounded">🔒 AUTH REQUIRED</span>;
      case 'RESOURCE_NOT_FOUND':
        return <span className="px-2 py-0.5 text-xs font-bold bg-slate-500/10 text-slate-400 border border-slate-500/20 rounded">∅ NOT FOUND</span>;
      case 'CONFLICTING':
        return <span className="px-2 py-0.5 text-xs font-bold bg-amber-500/10 text-amber-400 border border-amber-500/20 rounded">⚠ CONFLICTING</span>;
      case 'NOT_OBSERVED':
        return <span className="px-2 py-0.5 text-xs font-mono text-slate-500 bg-slate-900 border border-slate-800 rounded">? NOT OBSERVED</span>;
      default:
        return <span className="px-2 py-0.5 text-xs text-slate-400 bg-slate-800 rounded">{state}</span>;
    }
  };

  const getCellSymbol = (state) => {
    switch (state) {
      case 'ALLOWED_OBSERVED': return { sym: '✓', color: 'text-emerald-400 bg-emerald-950/40 border-emerald-500/30' };
      case 'DENIED_OBSERVED': return { sym: '✕', color: 'text-rose-400 bg-rose-950/40 border-rose-500/30' };
      case 'AUTHENTICATION_REQUIRED': return { sym: '🔒', color: 'text-yellow-400 bg-yellow-950/40 border-yellow-500/30' };
      case 'RESOURCE_NOT_FOUND': return { sym: '∅', color: 'text-slate-400 bg-slate-900/60 border-slate-700' };
      case 'CONFLICTING': return { sym: '⚠', color: 'text-amber-400 bg-amber-950/40 border-amber-500/40 animate-pulse' };
      case 'NOT_OBSERVED': return { sym: '?', color: 'text-slate-600 bg-slate-950 border-slate-800/60' };
      default: return { sym: '-', color: 'text-slate-500 bg-slate-900 border-slate-800' };
    }
  };

  return (
    <div className="p-6 bg-slate-950 text-slate-100 min-h-screen">
      {/* Header */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center pb-6 border-b border-slate-800 gap-4">
        <div>
          <div className="flex items-center gap-3">
            <div className="p-2.5 bg-blue-500/10 border border-blue-500/30 rounded-lg text-blue-400">
              <Shield className="w-6 h-6" />
            </div>
            <div>
              <h1 className="text-2xl font-bold tracking-tight">Access-Control Observation Intelligence</h1>
              <p className="text-sm text-slate-400">
                Phase 138 • Evidence-Backed Multi-Context Access Matrix & Behavioral Boundaries
              </p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={fetchAccessControlData}
            disabled={loading}
            className="p-2 border border-slate-800 hover:border-slate-700 bg-slate-900 rounded-lg text-slate-400 hover:text-slate-200 transition-colors"
          >
            <RefreshCw className={`w-5 h-5 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {/* Epistemic Guardrail Notice */}
      <div className="mt-4 p-3 bg-blue-500/10 border border-blue-500/20 rounded-lg flex items-center gap-3 text-xs text-blue-300">
        <AlertTriangle className="w-4 h-4 text-blue-400 shrink-0" />
        <span>
          <strong>Epistemic Principle:</strong> Observe access behavior first. Interpret security implications separately.
          Differences across roles or identities represent factual behavioral boundaries, NOT automated IDOR, BOLA, or privilege escalation vulnerabilities.
        </span>
      </div>

      {/* Metrics Row */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mt-6">
        <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-xl">
          <div className="flex justify-between items-center text-slate-400 text-xs font-medium">
            <span>OBSERVED INTERACTIONS</span>
            <Activity className="w-4 h-4 text-blue-400" />
          </div>
          <div className="text-2xl font-bold mt-2 text-white">
            {observations.length}
          </div>
          <div className="text-xs text-slate-500 mt-1">Directly recorded HTTP exchanges</div>
        </div>

        <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-xl">
          <div className="flex justify-between items-center text-slate-400 text-xs font-medium">
            <span>CATALOGED OPERATIONS</span>
            <Layers className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="text-2xl font-bold mt-2 text-emerald-400">
            {matrixData?.rows?.length || 0}
          </div>
          <div className="text-xs text-slate-500 mt-1">Unique normalized application endpoints</div>
        </div>

        <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-xl">
          <div className="flex justify-between items-center text-slate-400 text-xs font-medium">
            <span>ROLE-DEPENDENT BOUNDARIES</span>
            <Users className="w-4 h-4 text-indigo-400" />
          </div>
          <div className="text-2xl font-bold mt-2 text-indigo-400">
            {Object.values(behaviors).filter(b => b.behavior_state === 'ROLE_DEPENDENT').length}
          </div>
          <div className="text-xs text-slate-500 mt-1">Divergent access between distinct roles</div>
        </div>

        <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-xl">
          <div className="flex justify-between items-center text-slate-400 text-xs font-medium">
            <span>IDENTITY-DEPENDENT BOUNDARIES</span>
            <Key className="w-4 h-4 text-amber-400" />
          </div>
          <div className="text-2xl font-bold mt-2 text-amber-400">
            {Object.values(behaviors).filter(b => b.behavior_state === 'IDENTITY_DEPENDENT').length}
          </div>
          <div className="text-xs text-slate-500 mt-1">Divergence across same-role identities</div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-slate-800 mt-8 gap-6 text-sm font-medium">
        {[
          { id: 'MATRIX', label: '2D Access Matrix', icon: Grid },
          { id: 'OBSERVATIONS', label: 'Observations Ledger', icon: Shield },
          { id: 'BEHAVIORS', label: 'Behavioral Boundaries', icon: Sliders },
          { id: 'HISTORY', label: 'State Transitions', icon: Clock },
          { id: 'AUDIT_REPORT', label: 'Audit Report', icon: FileText },
        ].map(tab => {
          const Icon = tab.icon;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`pb-3 flex items-center gap-2 transition-colors relative ${
                activeTab === tab.id ? 'text-blue-400' : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <Icon className="w-4 h-4" />
              {tab.label}
              {activeTab === tab.id && (
                <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-blue-500" />
              )}
            </button>
          );
        })}
      </div>

      {/* Tab: MATRIX */}
      {activeTab === 'MATRIX' && (
        <div className="mt-6 space-y-6">
          <div className="flex justify-between items-center">
            <span className="text-xs text-slate-400">
              Canonical matrix mapping operations across authorized roles/contexts. Click any cell to inspect underlying evidence.
            </span>
            <div className="flex items-center gap-4 text-xs font-mono text-slate-400">
              <span><strong className="text-emerald-400">✓</strong> Allowed</span>
              <span><strong className="text-rose-400">✕</strong> Denied</span>
              <span><strong className="text-yellow-400">🔒</strong> Auth Req</span>
              <span><strong className="text-slate-400">∅</strong> 404 Not Found</span>
              <span><strong className="text-amber-400">⚠</strong> Conflicting</span>
              <span><strong className="text-slate-600">?</strong> Not Observed</span>
            </div>
          </div>

          <div className="border border-slate-800 rounded-xl overflow-x-auto bg-slate-900/40">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-900 text-slate-400 uppercase font-semibold border-b border-slate-800">
                <tr>
                  <th className="p-3.5 min-w-[280px]">Operation / Resource</th>
                  {matrixData?.columns?.map(col => (
                    <th key={col} className="p-3.5 text-center min-w-[110px]">{col}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/80 font-mono">
                {matrixData?.rows?.map(row => (
                  <tr key={row} className="hover:bg-slate-800/30">
                    <td className="p-3 font-semibold text-slate-300 font-mono flex items-center gap-2">
                      <span className="px-1.5 py-0.5 text-[10px] bg-slate-800 text-blue-400 rounded">
                        {row.split(':')[0]}
                      </span>
                      <span>{row.split(':')[1] || row}</span>
                    </td>
                    {matrixData.columns.map(col => {
                      const key = `${row}:${col}`;
                      const cell = matrixData.cells?.[key];
                      const state = cell?.access_state || 'NOT_OBSERVED';
                      const { sym, color } = getCellSymbol(state);

                      return (
                        <td key={col} className="p-2 text-center">
                          <button
                            onClick={() => handleCellClick(row, col)}
                            className={`w-9 h-8 rounded-lg border text-sm font-bold transition-transform hover:scale-110 ${color}`}
                          >
                            {sym}
                          </button>
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Cell Detail Modal / Inspector */}
          {selectedCellData && (
            <div className="p-5 bg-slate-900/90 border border-slate-800 rounded-xl space-y-3">
              <div className="flex justify-between items-center pb-2 border-b border-slate-800">
                <span className="text-sm font-bold text-slate-200">
                  Matrix Cell Evidence: <span className="text-blue-400 font-mono">{selectedCellData.row}</span> under <span className="text-emerald-400">{selectedCellData.col}</span>
                </span>
                <button
                  onClick={() => setSelectedCellData(null)}
                  className="text-xs text-slate-500 hover:text-slate-300"
                >
                  Close
                </button>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
                <div>
                  <span className="text-slate-500 block">Observed State:</span>
                  <div className="mt-1">{renderBadge(selectedCellData.access_state)}</div>
                </div>
                <div>
                  <span className="text-slate-500 block">Sample HTTP Status Codes:</span>
                  <span className="font-mono text-slate-300 mt-1 block">
                    {selectedCellData.sample_status_codes?.length
                      ? selectedCellData.sample_status_codes.join(', ')
                      : 'None observed'}
                  </span>
                </div>
                <div>
                  <span className="text-slate-500 block">Evidence References:</span>
                  <div className="flex flex-wrap gap-1 mt-1">
                    {selectedCellData.evidence_refs?.length
                      ? selectedCellData.evidence_refs.map(ev => (
                          <span key={ev} className="px-2 py-0.5 bg-slate-800 text-slate-300 rounded font-mono text-[10px]">
                            {ev}
                          </span>
                        ))
                      : <span className="text-slate-600 italic">None</span>}
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Tab: OBSERVATIONS */}
      {activeTab === 'OBSERVATIONS' && (
        <div className="mt-6 space-y-6">
          {/* Filter Bar */}
          <div className="flex flex-col md:flex-row justify-between gap-4">
            <div className="relative flex-1 max-w-md">
              <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-500" />
              <input
                type="text"
                placeholder="Filter observations by operation or identity..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full pl-9 pr-4 py-1.5 bg-slate-900 border border-slate-800 rounded-lg text-sm text-slate-200 focus:outline-none focus:border-blue-500"
              />
            </div>

            <div className="flex items-center gap-3">
              <span className="text-xs text-slate-400">State:</span>
              <select
                value={stateFilter}
                onChange={(e) => setStateFilter(e.target.value)}
                className="bg-slate-900 border border-slate-800 rounded-lg px-2.5 py-1.5 text-xs text-slate-300 focus:outline-none focus:border-blue-500"
              >
                <option value="ALL">All States</option>
                <option value="ALLOWED_OBSERVED">Allowed (200)</option>
                <option value="DENIED_OBSERVED">Denied (403)</option>
                <option value="AUTHENTICATION_REQUIRED">Auth Required (401)</option>
                <option value="RESOURCE_NOT_FOUND">Not Found (404)</option>
                <option value="CONFLICTING">Conflicting</option>
              </select>
            </div>
          </div>

          {/* Master-Detail Split */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* List */}
            <div className="lg:col-span-2 space-y-2">
              {filteredObservations.length === 0 ? (
                <div className="p-8 text-center text-slate-500 bg-slate-900/40 border border-slate-800 rounded-xl">
                  No access observations match the selected criteria.
                </div>
              ) : (
                filteredObservations.map(obs => (
                  <div
                    key={obs.observation_id}
                    onClick={() => {
                      setSelectedObsId(obs.observation_id);
                      fetchExplanation(obs.observation_id);
                    }}
                    className={`p-4 rounded-xl border transition-all cursor-pointer ${
                      selectedObsId === obs.observation_id
                        ? 'bg-slate-900 border-blue-500/60 shadow-lg shadow-blue-500/5'
                        : 'bg-slate-900/40 border-slate-800/80 hover:border-slate-700'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2.5">
                        <span className="px-2 py-0.5 text-xs font-mono font-bold bg-slate-800 text-blue-400 rounded">
                          {obs.operation_id.split(':')[0]}
                        </span>
                        <span className="text-sm font-semibold text-slate-200">
                          {obs.operation_id.split(':')[1] || obs.operation_id}
                        </span>
                      </div>
                      <div>{renderBadge(obs.access_state)}</div>
                    </div>

                    <div className="mt-2.5 flex items-center justify-between text-xs text-slate-400">
                      <div>
                        Context: <span className="text-slate-200 font-medium">{obs.context_id}</span>
                        {obs.identity_id && (
                          <span className="ml-2 text-slate-500">({obs.identity_id})</span>
                        )}
                      </div>
                      <span className="font-mono text-slate-500">Status: {obs.status_code}</span>
                    </div>

                    <p className="text-xs text-slate-400 mt-2 line-clamp-2">
                      {obs.current_state}
                    </p>

                    <div className="mt-3 flex items-center justify-between text-[11px] text-slate-500 pt-2 border-t border-slate-800/60">
                      <span>Source: <strong className="text-slate-300">{obs.source}</strong></span>
                      <span className="text-blue-400 flex items-center gap-1 font-medium">
                        Forensic Explanation <ChevronRight className="w-3.5 h-3.5" />
                      </span>
                    </div>
                  </div>
                ))
              )}
            </div>

            {/* Inspector Panel */}
            <div className="p-5 bg-slate-900/80 border border-slate-800 rounded-xl space-y-4">
              <h3 className="text-sm font-bold text-slate-300 uppercase tracking-wider flex items-center gap-2">
                <Eye className="w-4 h-4 text-blue-400" />
                Forensic Audit Breakdown
              </h3>

              {explanation ? (
                <div className="space-y-4 text-xs">
                  <div>
                    <span className="text-slate-500">Principal (WHO):</span>
                    <div className="mt-1 p-2.5 bg-slate-950 border border-slate-800 rounded-lg space-y-1">
                      <div>Identity: <strong className="text-slate-200">{explanation.who.identity_id}</strong></div>
                      <div>Roles: <span className="text-blue-400">{explanation.who.role_ids?.join(', ') || 'N/A'}</span></div>
                      <div>Context: <span className="font-mono text-slate-300">{explanation.who.context_id}</span></div>
                    </div>
                  </div>

                  <div>
                    <span className="text-slate-500">Resource (WHAT):</span>
                    <div className="mt-1 p-2.5 bg-slate-950 border border-slate-800 rounded-lg space-y-1">
                      <div>Operation: <strong className="text-slate-200 font-mono">{explanation.what.operation_id}</strong></div>
                      <div>Type: <span className="text-slate-300">{explanation.what.resource_type}</span></div>
                      <div>Family: <span className="text-slate-300">{explanation.what.resource_family}</span></div>
                    </div>
                  </div>

                  <div>
                    <span className="text-slate-500">Evidence & Provenance:</span>
                    <div className="mt-1 p-2.5 bg-slate-950 border border-slate-800 rounded-lg space-y-1 font-mono text-[11px]">
                      <div>Evidence Ref: <span className="text-emerald-400">{explanation.evidence.evidence_reference}</span></div>
                      <div>Confidence: <span className="text-purple-400">{explanation.evidence.confidence}</span></div>
                      <div>Source: <span className="text-slate-300">{explanation.evidence.source}</span></div>
                    </div>
                  </div>

                  <div className="pt-2">
                    <span className="text-slate-500 block mb-1">Full Explainer Text:</span>
                    <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg font-mono text-[10px] text-slate-400 whitespace-pre-wrap leading-relaxed max-h-[160px] overflow-y-auto">
                      {explanation.explanation_text}
                    </div>
                  </div>
                </div>
              ) : (
                <div className="text-slate-500 text-center py-8">Select an observation to inspect</div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Tab: BEHAVIORS */}
      {activeTab === 'BEHAVIORS' && (
        <div className="mt-6 space-y-4">
          <div className="border border-slate-800 rounded-xl overflow-hidden bg-slate-900/40">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-900 text-slate-400 uppercase font-semibold border-b border-slate-800">
                <tr>
                  <th className="p-3.5">Operation</th>
                  <th className="p-3.5">Behavioral Pattern</th>
                  <th className="p-3.5">Forensic Rationale</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800 text-slate-300">
                {Object.entries(behaviors).map(([op, b]) => (
                  <tr key={op} className="hover:bg-slate-800/30">
                    <td className="p-3.5 font-mono font-bold text-slate-200">{op}</td>
                    <td className="p-3.5">
                      <span className="px-2 py-0.5 text-xs font-bold bg-blue-500/10 text-blue-400 border border-blue-500/20 rounded">
                        {b.behavior_state}
                      </span>
                    </td>
                    <td className="p-3.5 text-slate-400">{b.description}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab: HISTORY */}
      {activeTab === 'HISTORY' && (
        <div className="mt-6 space-y-4">
          <div className="border border-slate-800 rounded-xl overflow-hidden bg-slate-900/40">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-900 text-slate-400 uppercase font-semibold border-b border-slate-800">
                <tr>
                  <th className="p-3.5">Timestamp</th>
                  <th className="p-3.5">Operation</th>
                  <th className="p-3.5">Context</th>
                  <th className="p-3.5">Change Type</th>
                  <th className="p-3.5">Previous</th>
                  <th className="p-3.5">Current State</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800 text-slate-300">
                {history.map(rec => (
                  <tr key={rec.history_id} className="hover:bg-slate-800/30 font-mono">
                    <td className="p-3 text-slate-500">{rec.timestamp?.substring(0, 19)}</td>
                    <td className="p-3 text-slate-200 font-bold">{rec.operation_id}</td>
                    <td className="p-3 text-blue-400">{rec.context_id}</td>
                    <td className="p-3 text-purple-400">{rec.change_type}</td>
                    <td className="p-3 text-slate-500">{rec.previous_state || '-'}</td>
                    <td className="p-3 text-emerald-400 font-bold">{rec.current_state}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab: AUDIT_REPORT */}
      {activeTab === 'AUDIT_REPORT' && (
        <div className="mt-6 space-y-4">
          <div className="flex justify-between items-center">
            <span className="text-xs text-slate-400">Generated Access-Control Markdown Audit Report</span>
            <button
              onClick={handleCopyReport}
              className="px-3 py-1.5 bg-slate-900 border border-slate-800 hover:border-slate-700 text-slate-300 text-xs rounded-lg flex items-center gap-1.5 transition-colors"
            >
              {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
              {copied ? 'Copied' : 'Copy Markdown'}
            </button>
          </div>
          <div className="p-5 bg-slate-900/90 border border-slate-800 rounded-xl font-mono text-xs text-slate-300 whitespace-pre-wrap leading-relaxed max-h-[600px] overflow-y-auto">
            {report?.markdown_content || 'Loading report...'}
          </div>
        </div>
      )}
    </div>
  );
}
