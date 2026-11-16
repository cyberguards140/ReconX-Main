import React, { useState, useEffect } from 'react';
import {
  Key,
  Shield,
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  Lock,
  Unlock,
  EyeOff,
  GitBranch,
  Terminal,
  FileText,
  Search,
  Filter,
  CheckCircle,
  XCircle,
  Play,
  Download,
  Activity,
  RefreshCw,
  ArrowRight,
  Database,
  ExternalLink,
  Layers,
  Cpu
} from 'lucide-react';

export default function SecretsIntelligenceCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('overview');
  const [metrics, setMetrics] = useState(null);
  const [findings, setFindings] = useState([]);
  const [dataFlows, setDataFlows] = useState([]);
  const [controls, setControls] = useState([]);
  const [riskInfo, setRiskInfo] = useState(null);
  const [rules, setRules] = useState([]);
  const [reportMarkdown, setReportMarkdown] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [labResults, setLabResults] = useState(null);
  const [runningLab, setRunningLab] = useState(false);

  // Filters & selection
  const [searchFilter, setSearchFilter] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [severityFilter, setSeverityFilter] = useState('');
  const [selectedFinding, setSelectedFinding] = useState(null);

  // Ad-hoc scanner state
  const [scanContent, setScanContent] = useState('');
  const [scanFilePath, setScanFilePath] = useState('src/config/secrets.py');
  const [scanStatus, setScanStatus] = useState(null);

  useEffect(() => {
    fetchInitialData();
  }, [activeProject]);

  const fetchInitialData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [metricsRes, findingsRes, flowsRes, controlsRes, riskRes, rulesRes, reportRes] = await Promise.all([
        fetch('/api/v1/secrets-intelligence/metrics'),
        fetch('/api/v1/secrets-intelligence/findings'),
        fetch('/api/v1/secrets-intelligence/data-flows'),
        fetch('/api/v1/secrets-intelligence/assurance-controls'),
        fetch('/api/v1/secrets-intelligence/risk-prioritization'),
        fetch('/api/v1/secrets-intelligence/rules'),
        fetch('/api/v1/secrets-intelligence/report'),
      ]);

      if (metricsRes.ok) setMetrics(await metricsRes.json());
      if (findingsRes.ok) setFindings(await findingsRes.json());
      if (flowsRes.ok) setDataFlows(await flowsRes.json());
      if (controlsRes.ok) setControls(await controlsRes.json());
      if (riskRes.ok) setRiskInfo(await riskRes.json());
      if (rulesRes.ok) setRules(await rulesRes.json());
      if (reportRes.ok) setReportMarkdown(await reportRes.text());
    } catch (err) {
      console.warn('API error fetching secrets intelligence data, using baseline fallback:', err);
      // Fallback mock metrics for offline preview
      setMetrics({
        total_findings: 5,
        confirmed_count: 3,
        high_confidence_count: 2,
        active_source_count: 4,
        historical_only_count: 1,
        pii_observations_count: 2,
        data_flow_violations_count: 2,
        severity_breakdown: { CRITICAL: 2, HIGH: 2, MEDIUM: 1, LOW: 0 },
        category_breakdown: {
          CLOUD_CREDENTIAL: 1,
          API_KEY_SERVICE_TOKEN: 2,
          DATABASE_CONNECTION_STRING: 1,
          PASSWORD_HARDCODED_AUTH: 1,
        },
        confidence_breakdown: {
          CONFIRMED_SECRET_PATTERN: 3,
          HIGH_CONFIDENCE_CANDIDATE: 2,
        },
      });
      setFindings([
        {
          finding_id: 'SEC-2026-0001',
          rule_id: 'RULE-SEC-001',
          title: 'Cloud Infrastructure Credential Exposure: AWS Access Key in src/config/aws.py:12',
          category: 'CLOUD_CREDENTIAL',
          severity: 'CRITICAL',
          confidence: 'CONFIRMED_SECRET_PATTERN',
          lifecycle_status: 'PRESENT_IN_CURRENT_SOURCE',
          file_path: 'src/config/aws.py',
          line_number: 12,
          scoped_fingerprint: 'secfp:9a8b7c6d5e4f3a2b',
          remediation_guidance: 'Revoke key in AWS IAM console and switch to IAM Roles / OIDC federation.',
          verification_criteria: 'Key fingerprint absent from repository and AWS reports key deactivated.',
          redacted_evidence: { redacted_sample: 'AKIA****************[secfp:9a8b7c6d5e4f3a2b]' }
        },
        {
          finding_id: 'SEC-2026-0002',
          rule_id: 'RULE-SEC-002',
          title: 'Source Control Access Token Exposed: GitHub PAT in config/sync.py:8',
          category: 'API_KEY_SERVICE_TOKEN',
          severity: 'HIGH',
          confidence: 'CONFIRMED_SECRET_PATTERN',
          lifecycle_status: 'PRESENT_IN_CURRENT_SOURCE',
          file_path: 'config/sync.py',
          line_number: 8,
          scoped_fingerprint: 'secfp:1c2d3e4f5a6b7c8d',
          remediation_guidance: 'Revoke token in GitHub Security settings and use short-lived workflow tokens.',
          verification_criteria: 'Token string absent from git commits.',
          redacted_evidence: { redacted_sample: 'ghp_****************[secfp:1c2d3e4f5a6b7c8d]' }
        },
        {
          finding_id: 'SEC-2026-0003',
          rule_id: 'RULE-SEC-010',
          title: 'Unsafe Database Connection String in src/db.py:22',
          category: 'DATABASE_CONNECTION_STRING',
          severity: 'HIGH',
          confidence: 'CONFIRMED_SECRET_PATTERN',
          lifecycle_status: 'PRESENT_IN_CURRENT_SOURCE',
          file_path: 'src/db.py',
          line_number: 22,
          scoped_fingerprint: 'secfp:3e4f5a6b7c8d9e0f',
          remediation_guidance: 'Use IAM DB authentication or inject connection URI via secret store.',
          verification_criteria: 'Connection string contains parameter placeholders.',
          redacted_evidence: { redacted_sample: 'postgresql://dbuser:[REDACTED_PASSWORD:secfp:3e4f5a6b7c8d9e0f]@db.internal:5432/core' }
        },
      ]);
      setDataFlows([
        {
          flow_id: 'FLOW-0001',
          sensitive_data_category: 'PII_EMAIL',
          exposure_channel: 'LOGS',
          trust_boundary_id: 'TB-OBSERVABILITY',
          boundary_violation: true,
          details: { masked_sample: 'u***@corp.internal', file_path: 'src/middleware/logger.py' }
        },
        {
          flow_id: 'FLOW-0002',
          sensitive_data_category: 'INTERNAL_NETWORK_ENDPOINT',
          exposure_channel: 'CLIENT_RESPONSES',
          trust_boundary_id: 'TB-CLIENT-EDGE',
          boundary_violation: true,
          details: { masked_sample: '10.*** (RFC1918)', file_path: 'src/api/health.py' }
        }
      ]);
      setControls([
        { control_id: 'CTRL-SEC-001', name: 'Credential Storage & Encryption at Rest', status: 'FAILED', violation_count: 3, drift_detected: true },
        { control_id: 'CTRL-SEC-002', name: 'Sensitive Data Transport & Logging Protection', status: 'DRIFT_DETECTED', violation_count: 2, drift_detected: true },
        { control_id: 'CTRL-SEC-003', name: 'Source Control & Commit Hygiene', status: 'PASSED', violation_count: 0, drift_detected: false },
        { control_id: 'CTRL-SEC-004', name: 'Build Pipeline & CI/CD Credential Isolation', status: 'PASSED', violation_count: 0, drift_detected: false },
        { control_id: 'CTRL-SEC-005', name: 'Asymmetric Key Material Lifecycle', status: 'PASSED', violation_count: 0, drift_detected: false },
      ]);
      setRiskInfo({
        composite_risk_score: 72.5,
        risk_tier: 'HIGH',
        remediation_queue: [
          { finding_id: 'SEC-2026-0001', severity: 'CRITICAL', risk_contribution: 52.5, title: 'AWS Access Key in src/config/aws.py' },
          { finding_id: 'SEC-2026-0002', severity: 'HIGH', risk_contribution: 30.0, title: 'GitHub PAT in config/sync.py' },
        ]
      });
    } finally {
      setLoading(false);
    }
  };

  const handleRunLab = async () => {
    setRunningLab(true);
    try {
      const res = await fetch('/api/v1/secrets-intelligence/lab/run', { method: 'POST' });
      if (res.ok) {
        setLabResults(await res.json());
      }
    } catch (err) {
      console.warn('Error running lab:', err);
    } finally {
      setRunningLab(false);
    }
  };

  const handleAdHocScan = async () => {
    if (!scanContent.trim()) return;
    setScanStatus('Scanning snippet...');
    try {
      const res = await fetch('/api/v1/secrets-intelligence/scan', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          content_sample: scanContent,
          file_path: scanFilePath,
          project_id: activeProject?.id || 'default'
        })
      });
      if (res.ok) {
        const data = await res.json();
        setScanStatus(`Scan complete: Discovered ${data.findings_count} findings, ${data.flows_count} data flows.`);
        fetchInitialData();
      } else {
        setScanStatus('Scan failed');
      }
    } catch (err) {
      setScanStatus('Scan error: ' + err.message);
    }
  };

  const filteredFindings = findings.filter(f => {
    if (categoryFilter && f.category !== categoryFilter) return false;
    if (severityFilter && f.severity !== severityFilter) return false;
    if (searchFilter) {
      const q = searchFilter.toLowerCase();
      return (
        f.title.toLowerCase().includes(q) ||
        f.scoped_fingerprint.toLowerCase().includes(q) ||
        f.file_path.toLowerCase().includes(q)
      );
    }
    return true;
  });

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-100 overflow-hidden font-sans">
      {/* Header Bar */}
      <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800 bg-slate-900/50 backdrop-blur">
        <div className="flex items-center space-x-3">
          <div className="p-2 bg-rose-500/10 border border-rose-500/30 rounded-lg text-rose-400">
            <Key className="w-6 h-6" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <h1 className="text-xl font-bold tracking-tight text-white">Secrets Intelligence</h1>
              <span className="px-2 py-0.5 text-xs font-semibold bg-rose-500/20 text-rose-300 rounded border border-rose-500/30">
                Phase 276
              </span>
              <span className="px-2 py-0.5 text-xs font-medium bg-emerald-500/10 text-emerald-400 rounded border border-emerald-500/20 flex items-center gap-1">
                <ShieldCheck className="w-3.5 h-3.5" /> HZN-276-SAFE (Zero Raw Secrets)
              </span>
            </div>
            <p className="text-xs text-slate-400">
              Credential Exposure, Sensitive Data Flow & Scoped Non-Reversible Fingerprinting
            </p>
          </div>
        </div>

        <div className="flex items-center space-x-3">
          <button
            onClick={fetchInitialData}
            disabled={loading}
            className="flex items-center space-x-1.5 px-3 py-1.5 text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-md transition border border-slate-700"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>
          <button
            onClick={handleRunLab}
            disabled={runningLab}
            className="flex items-center space-x-1.5 px-3 py-1.5 text-xs font-medium bg-rose-600 hover:bg-rose-500 text-white rounded-md shadow-sm transition"
          >
            <Play className={`w-3.5 h-3.5 ${runningLab ? 'animate-spin' : ''}`} />
            <span>Run SecretsLab</span>
          </button>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex px-6 border-b border-slate-800 bg-slate-900/30 space-x-6 text-sm">
        {[
          { id: 'overview', label: 'Overview & Posture', icon: Activity },
          { id: 'inventory', label: 'Secrets Inventory', icon: Lock, count: findings.length },
          { id: 'dataflows', label: 'Sensitive Data Flows', icon: ArrowRight, count: dataFlows.length },
          { id: 'controls', label: 'Assurance Controls', icon: ShieldCheck, count: controls.length },
          { id: 'risk', label: 'Risk Prioritization', icon: AlertTriangle },
          { id: 'scanner', label: 'Ad-hoc Snippet Scanner', icon: Terminal },
          { id: 'lab', label: 'SecretsLab Test Suite', icon: Cpu },
          { id: 'report', label: 'Audit Report', icon: FileText },
        ].map(tab => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center space-x-2 py-3 border-b-2 font-medium transition ${
                isActive
                  ? 'border-rose-500 text-rose-400'
                  : 'border-transparent text-slate-400 hover:text-slate-200 hover:border-slate-700'
              }`}
            >
              <Icon className="w-4 h-4" />
              <span>{tab.label}</span>
              {tab.count !== undefined && (
                <span className={`px-1.5 py-0.2 text-xs rounded-full ${
                  isActive ? 'bg-rose-500/20 text-rose-300' : 'bg-slate-800 text-slate-400'
                }`}>
                  {tab.count}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* Main Workspace Body */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        {/* OVERVIEW TAB */}
        {activeTab === 'overview' && (
          <div className="space-y-6">
            {/* Top Stat Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl relative overflow-hidden">
                <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
                  <span>Total Discovered Findings</span>
                  <Key className="w-4 h-4 text-rose-400" />
                </div>
                <div className="mt-2 text-2xl font-bold text-white">
                  {metrics?.total_findings || 0}
                </div>
                <div className="mt-1 text-xs text-rose-400 flex items-center gap-1">
                  <span>{metrics?.confirmed_count || 0} confirmed patterns</span>
                </div>
              </div>

              <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl relative overflow-hidden">
                <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
                  <span>Present in Current Source</span>
                  <Lock className="w-4 h-4 text-amber-400" />
                </div>
                <div className="mt-2 text-2xl font-bold text-white">
                  {metrics?.active_source_count || 0}
                </div>
                <div className="mt-1 text-xs text-slate-400">
                  Active in working tree files
                </div>
              </div>

              <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl relative overflow-hidden">
                <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
                  <span>Historical Only (Git History)</span>
                  <GitBranch className="w-4 h-4 text-blue-400" />
                </div>
                <div className="mt-2 text-2xl font-bold text-white">
                  {metrics?.historical_only_count || 0}
                </div>
                <div className="mt-1 text-xs text-slate-400">
                  Preserved in git commit log
                </div>
              </div>

              <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl relative overflow-hidden">
                <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
                  <span>Data Flow Egress Violations</span>
                  <ArrowRight className="w-4 h-4 text-rose-400" />
                </div>
                <div className="mt-2 text-2xl font-bold text-white">
                  {metrics?.data_flow_violations_count || 0}
                </div>
                <div className="mt-1 text-xs text-slate-400">
                  Sensitive PII/IPs in logs or URLs
                </div>
              </div>
            </div>

            {/* Severity and Safety Banner */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <div className="lg:col-span-2 p-5 bg-slate-900 border border-slate-800 rounded-xl space-y-4">
                <h3 className="text-sm font-semibold text-slate-200">Severity Distribution</h3>
                <div className="grid grid-cols-4 gap-3">
                  {['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].map(sev => {
                    const count = metrics?.severity_breakdown?.[sev] || 0;
                    const colors = {
                      CRITICAL: 'border-rose-500/30 bg-rose-500/10 text-rose-400',
                      HIGH: 'border-orange-500/30 bg-orange-500/10 text-orange-400',
                      MEDIUM: 'border-amber-500/30 bg-amber-500/10 text-amber-400',
                      LOW: 'border-emerald-500/30 bg-emerald-500/10 text-emerald-400',
                    }[sev];
                    return (
                      <div key={sev} className={`p-3 rounded-lg border ${colors} text-center`}>
                        <div className="text-xs font-medium">{sev}</div>
                        <div className="text-xl font-bold mt-1">{count}</div>
                      </div>
                    );
                  })}
                </div>

                <div className="pt-2">
                  <h4 className="text-xs font-medium text-slate-400 mb-2">Category Breakdown</h4>
                  <div className="flex flex-wrap gap-2">
                    {metrics?.category_breakdown && Object.entries(metrics.category_breakdown).map(([cat, cnt]) => (
                      <span key={cat} className="px-2.5 py-1 text-xs bg-slate-800 border border-slate-700 text-slate-300 rounded-md">
                        {cat}: <strong className="text-white">{cnt}</strong>
                      </span>
                    ))}
                  </div>
                </div>
              </div>

              {/* Safety Guarantees Card */}
              <div className="p-5 bg-slate-900/60 border border-emerald-500/30 rounded-xl space-y-3">
                <div className="flex items-center space-x-2 text-emerald-400">
                  <ShieldCheck className="w-5 h-5" />
                  <h3 className="text-sm font-semibold text-white">HZN-276-SAFE Invariants</h3>
                </div>
                <p className="text-xs text-slate-300 leading-relaxed">
                  Horizon maintains complete zero raw secret disclosure. All detected credentials
                  are irreversibly fingerprinted using project-scoped HMAC-SHA256 (`secfp:...`).
                </p>
                <div className="space-y-2 text-xs text-slate-400">
                  <div className="flex items-center gap-2">
                    <CheckCircle className="w-3.5 h-3.5 text-emerald-400" />
                    <span>Zero provider authentication attempts</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <CheckCircle className="w-3.5 h-3.5 text-emerald-400" />
                    <span>Zero raw secret strings persisted or logged</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <CheckCircle className="w-3.5 h-3.5 text-emerald-400" />
                    <span>Zero network calls or external egress</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* SECRETS INVENTORY TAB */}
        {activeTab === 'inventory' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between gap-4">
              <div className="relative flex-1">
                <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-500" />
                <input
                  type="text"
                  placeholder="Search by title, scoped fingerprint (secfp:...), or file path..."
                  value={searchFilter}
                  onChange={e => setSearchFilter(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-800 pl-9 pr-4 py-2 text-xs text-slate-200 rounded-lg focus:outline-none focus:border-rose-500"
                />
              </div>
              <select
                value={severityFilter}
                onChange={e => setSeverityFilter(e.target.value)}
                className="bg-slate-900 border border-slate-800 px-3 py-2 text-xs text-slate-300 rounded-lg"
              >
                <option value="">All Severities</option>
                <option value="CRITICAL">Critical</option>
                <option value="HIGH">High</option>
                <option value="MEDIUM">Medium</option>
                <option value="LOW">Low</option>
              </select>
              <select
                value={categoryFilter}
                onChange={e => setCategoryFilter(e.target.value)}
                className="bg-slate-900 border border-slate-800 px-3 py-2 text-xs text-slate-300 rounded-lg"
              >
                <option value="">All Categories</option>
                <option value="CLOUD_CREDENTIAL">Cloud Credential</option>
                <option value="API_KEY_SERVICE_TOKEN">API Token</option>
                <option value="DATABASE_CONNECTION_STRING">Connection String</option>
                <option value="PASSWORD_HARDCODED_AUTH">Password</option>
                <option value="PRIVATE_KEY_CERTIFICATE">Private Key</option>
                <option value="SENSITIVE_PII">PII / Internal Endpoint</option>
              </select>
            </div>

            <div className="border border-slate-800 rounded-xl overflow-hidden bg-slate-900">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-800/60 text-slate-400 border-b border-slate-800">
                  <tr>
                    <th className="px-4 py-3">Finding ID</th>
                    <th className="px-4 py-3">Severity</th>
                    <th className="px-4 py-3">Category</th>
                    <th className="px-4 py-3">Scoped Fingerprint</th>
                    <th className="px-4 py-3">Location</th>
                    <th className="px-4 py-3">Confidence</th>
                    <th className="px-4 py-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800 text-slate-300">
                  {filteredFindings.map(f => (
                    <tr key={f.finding_id} className="hover:bg-slate-800/40 transition">
                      <td className="px-4 py-3 font-mono font-medium text-rose-400">{f.finding_id}</td>
                      <td className="px-4 py-3">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                          f.severity === 'CRITICAL' ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30' :
                          f.severity === 'HIGH' ? 'bg-orange-500/20 text-orange-400 border border-orange-500/30' :
                          'bg-amber-500/20 text-amber-400 border border-amber-500/30'
                        }`}>
                          {f.severity}
                        </span>
                      </td>
                      <td className="px-4 py-3">{f.category}</td>
                      <td className="px-4 py-3 font-mono text-xs text-purple-400">{f.scoped_fingerprint}</td>
                      <td className="px-4 py-3 text-slate-400">{f.file_path}:{f.line_number}</td>
                      <td className="px-4 py-3 text-emerald-400">{f.confidence}</td>
                      <td className="px-4 py-3 text-right">
                        <button
                          onClick={() => setSelectedFinding(f)}
                          className="px-2 py-1 text-xs bg-slate-800 hover:bg-slate-700 text-slate-200 rounded border border-slate-700"
                        >
                          Details
                        </button>
                      </td>
                    </tr>
                  ))}
                  {filteredFindings.length === 0 && (
                    <tr>
                      <td colSpan="7" className="px-4 py-8 text-center text-slate-500">
                        No secrets findings match the selected filters.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>

            {/* Finding Details Modal / Drawer */}
            {selectedFinding && (
              <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4 z-50">
                <div className="bg-slate-900 border border-slate-800 rounded-xl max-w-2xl w-full p-6 space-y-4 max-h-[85vh] overflow-y-auto">
                  <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                    <div>
                      <h3 className="text-base font-bold text-white">{selectedFinding.finding_id}: {selectedFinding.rule_id}</h3>
                      <p className="text-xs text-slate-400">{selectedFinding.title}</p>
                    </div>
                    <button
                      onClick={() => setSelectedFinding(null)}
                      className="text-slate-400 hover:text-white text-sm"
                    >
                      ✕
                    </button>
                  </div>

                  <div className="space-y-3 text-xs">
                    <div>
                      <span className="text-slate-400 font-medium">Scoped Fingerprint: </span>
                      <code className="text-purple-400 font-mono bg-slate-950 px-2 py-0.5 rounded">{selectedFinding.scoped_fingerprint}</code>
                    </div>

                    <div>
                      <span className="text-slate-400 font-medium">Safe Redacted Representation:</span>
                      <pre className="mt-1 p-2 bg-slate-950 border border-slate-800 rounded text-slate-300 font-mono overflow-x-auto">
                        {selectedFinding.redacted_evidence?.redacted_sample || '[REDACTED]'}
                      </pre>
                    </div>

                    <div>
                      <span className="text-slate-400 font-medium">Potential Impact:</span>
                      <p className="mt-0.5 text-slate-300">{selectedFinding.potential_impact}</p>
                    </div>

                    <div>
                      <span className="text-slate-400 font-medium">Remediation Guidance:</span>
                      <p className="mt-0.5 text-slate-300">{selectedFinding.remediation_guidance}</p>
                    </div>

                    <div>
                      <span className="text-slate-400 font-medium">Verification Criteria:</span>
                      <p className="mt-0.5 text-emerald-400">{selectedFinding.verification_criteria}</p>
                    </div>
                  </div>

                  <div className="flex justify-end pt-3 border-t border-slate-800">
                    <button
                      onClick={() => setSelectedFinding(null)}
                      className="px-4 py-1.5 bg-slate-800 hover:bg-slate-700 text-white rounded text-xs"
                    >
                      Close
                    </button>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* SENSITIVE DATA FLOWS TAB */}
        {activeTab === 'dataflows' && (
          <div className="space-y-4">
            <div className="border border-slate-800 rounded-xl overflow-hidden bg-slate-900">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-800/60 text-slate-400 border-b border-slate-800">
                  <tr>
                    <th className="px-4 py-3">Flow ID</th>
                    <th className="px-4 py-3">Sensitive Category</th>
                    <th className="px-4 py-3">Egress Channel</th>
                    <th className="px-4 py-3">Trust Boundary</th>
                    <th className="px-4 py-3">Boundary Violation</th>
                    <th className="px-4 py-3">Masked Sample</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800 text-slate-300">
                  {dataFlows.map(df => (
                    <tr key={df.flow_id} className="hover:bg-slate-800/40 transition">
                      <td className="px-4 py-3 font-mono font-medium text-amber-400">{df.flow_id}</td>
                      <td className="px-4 py-3">{df.sensitive_data_category}</td>
                      <td className="px-4 py-3 font-semibold text-rose-400">{df.exposure_channel}</td>
                      <td className="px-4 py-3 text-slate-400">{df.trust_boundary_id || 'N/A'}</td>
                      <td className="px-4 py-3">
                        {df.boundary_violation ? (
                          <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-rose-500/20 text-rose-400 border border-rose-500/30">
                            VIOLATION
                          </span>
                        ) : (
                          <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
                            SAFE
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-3 font-mono text-slate-400">{df.details?.masked_sample || '***'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* ASSURANCE CONTROLS TAB */}
        {activeTab === 'controls' && (
          <div className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {controls.map(c => (
                <div key={c.control_id} className="p-4 bg-slate-900 border border-slate-800 rounded-xl space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-xs text-rose-400 font-bold">{c.control_id}</span>
                    <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                      c.status === 'PASSED' ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' :
                      c.status === 'FAILED' ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30' :
                      'bg-amber-500/20 text-amber-400 border border-amber-500/30'
                    }`}>
                      {c.status}
                    </span>
                  </div>
                  <h4 className="text-sm font-semibold text-white">{c.name}</h4>
                  <div className="text-xs text-slate-400 flex justify-between pt-2 border-t border-slate-800/80">
                    <span>Violations: <strong className="text-white">{c.violation_count}</strong></span>
                    <span>Drift Detected: <strong className="text-amber-400">{String(c.drift_detected)}</strong></span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* RISK PRIORITIZATION TAB */}
        {activeTab === 'risk' && (
          <div className="space-y-4">
            <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl flex items-center justify-between">
              <div>
                <span className="text-xs text-slate-400">Composite Risk Score</span>
                <div className="text-2xl font-bold text-white mt-0.5">{riskInfo?.composite_risk_score || 0} / 100</div>
              </div>
              <div>
                <span className={`px-3 py-1 rounded text-xs font-bold ${
                  riskInfo?.risk_tier === 'CRITICAL' ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30' :
                  riskInfo?.risk_tier === 'HIGH' ? 'bg-orange-500/20 text-orange-400 border border-orange-500/30' :
                  'bg-amber-500/20 text-amber-400 border border-amber-500/30'
                }`}>
                  {riskInfo?.risk_tier || 'LOW'} TIER
                </span>
              </div>
            </div>

            <div className="border border-slate-800 rounded-xl overflow-hidden bg-slate-900">
              <div className="px-4 py-3 bg-slate-800/60 border-b border-slate-800 text-xs font-semibold text-slate-300">
                Prioritized Remediation Queue
              </div>
              <div className="divide-y divide-slate-800 text-xs">
                {riskInfo?.remediation_queue?.map((item, idx) => (
                  <div key={item.finding_id} className="p-4 flex items-center justify-between hover:bg-slate-800/40 transition">
                    <div className="space-y-1">
                      <div className="flex items-center space-x-2">
                        <span className="font-mono text-slate-500">#{idx + 1}</span>
                        <span className="font-mono text-rose-400 font-bold">{item.finding_id}</span>
                        <span className="px-1.5 py-0.2 rounded text-[10px] font-bold bg-slate-800 text-slate-300">{item.severity}</span>
                      </div>
                      <p className="text-slate-300">{item.title}</p>
                    </div>
                    <div className="text-right">
                      <span className="text-xs text-slate-400">Risk Weight: </span>
                      <strong className="text-rose-400">{item.risk_contribution}</strong>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* AD-HOC SNIPPET SCANNER TAB */}
        {activeTab === 'scanner' && (
          <div className="space-y-4 max-w-3xl">
            <div className="space-y-2">
              <label className="text-xs text-slate-300 font-medium">Virtual File Path Context</label>
              <input
                type="text"
                value={scanFilePath}
                onChange={e => setScanFilePath(e.target.value)}
                className="w-full bg-slate-900 border border-slate-800 px-3 py-2 text-xs text-slate-200 rounded-lg"
              />
            </div>
            <div className="space-y-2">
              <label className="text-xs text-slate-300 font-medium">Snippet Content (Code, Env, or Config)</label>
              <textarea
                rows={8}
                value={scanContent}
                onChange={e => setScanContent(e.target.value)}
                placeholder="Paste code or config snippet with candidate credentials..."
                className="w-full bg-slate-900 border border-slate-800 p-3 text-xs text-slate-200 rounded-lg font-mono"
              />
            </div>
            <button
              onClick={handleAdHocScan}
              className="px-4 py-2 bg-rose-600 hover:bg-rose-500 text-white rounded text-xs font-semibold"
            >
              Scan Snippet
            </button>
            {scanStatus && (
              <div className="p-3 bg-slate-900 border border-slate-800 rounded text-xs text-slate-300">
                {scanStatus}
              </div>
            )}
          </div>
        )}

        {/* SECRETS LAB TAB */}
        {activeTab === 'lab' && (
          <div className="space-y-4">
            <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl flex items-center justify-between">
              <div>
                <h3 className="text-sm font-bold text-white">SecretsLab Synthetic Invariant Suite</h3>
                <p className="text-xs text-slate-400">10 deterministic scenarios certifying pattern fidelity, context discounting, and zero raw secrets leakage.</p>
              </div>
              <button
                onClick={handleRunLab}
                disabled={runningLab}
                className="px-4 py-2 bg-rose-600 hover:bg-rose-500 text-white rounded text-xs font-semibold flex items-center gap-2"
              >
                <Play className={`w-3.5 h-3.5 ${runningLab ? 'animate-spin' : ''}`} />
                <span>Execute 10 Scenarios</span>
              </button>
            </div>

            {labResults && (
              <div className="space-y-3">
                <div className="p-3 bg-emerald-500/10 border border-emerald-500/30 rounded-lg text-emerald-400 text-xs font-semibold">
                  Lab Pass Rate: {labResults.pass_rate_percent}% ({labResults.passed_scenarios}/{labResults.total_scenarios} passed)
                </div>
                <div className="border border-slate-800 rounded-xl overflow-hidden bg-slate-900">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-800/60 text-slate-400 border-b border-slate-800">
                      <tr>
                        <th className="px-4 py-3">Scenario</th>
                        <th className="px-4 py-3">Name</th>
                        <th className="px-4 py-3">Status</th>
                        <th className="px-4 py-3">Details</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800 text-slate-300">
                      {labResults.results?.map(r => (
                        <tr key={r.scenario_id}>
                          <td className="px-4 py-3 font-mono text-slate-400">{r.scenario_id}</td>
                          <td className="px-4 py-3">{r.name}</td>
                          <td className="px-4 py-3">
                            <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                              r.passed ? 'bg-emerald-500/20 text-emerald-400' : 'bg-rose-500/20 text-rose-400'
                            }`}>
                              {r.passed ? 'PASS' : 'FAIL'}
                            </span>
                          </td>
                          <td className="px-4 py-3 text-slate-400">{r.details}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        )}

        {/* AUDIT REPORT TAB */}
        {activeTab === 'report' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-white">17-Section Markdown Audit Report</h3>
              <button
                onClick={() => {
                  const blob = new Blob([reportMarkdown], { type: 'text/markdown' });
                  const url = URL.createObjectURL(blob);
                  const a = document.createElement('a');
                  a.href = url;
                  a.download = 'HORIZON_SECRETS_INTELLIGENCE_REPORT.md';
                  a.click();
                }}
                className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded text-xs border border-slate-700 flex items-center gap-1.5"
              >
                <Download className="w-3.5 h-3.5" />
                <span>Download Report (.md)</span>
              </button>
            </div>
            <pre className="p-6 bg-slate-900 border border-slate-800 rounded-xl text-xs font-mono text-slate-300 whitespace-pre-wrap overflow-x-auto leading-relaxed max-h-[70vh]">
              {reportMarkdown || 'Loading audit report...'}
            </pre>
          </div>
        )}
      </div>
    </div>
  );
}
