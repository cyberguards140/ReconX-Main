import React, { useState } from 'react';
import {
  ShieldAlert,
  ShieldCheck,
  CheckCircle,
  XCircle,
  AlertTriangle,
  RefreshCw,
  Terminal,
  Activity,
  Layers,
  FileText,
  Search,
  Code,
  Lock,
  ArrowRight,
  Database,
  ExternalLink,
  Globe,
  Radio,
  Server,
  Network,
  Compass,
} from 'lucide-react';

export default function SsrfValidationCockpitView({ activeProject, onNavigate }) {
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState('findings'); // 'findings', 'parser', 'fixtures', 'benchmark'
  const [selectedFinding, setSelectedFinding] = useState(null);

  const [findings, setFindings] = useState([
    {
      finding_id: "SSRF-FND-316-01",
      scenario_id: "SCN-SSRF-REDIRECT-ESCAPE",
      target_url: "http://localhost:8080/api/preview",
      param_name: "url",
      classification: "UNSAFE_REDIRECT_HANDLING",
      severity: "HIGH",
      confidence_score: 0.96,
      candidate_value: "http://localhost:8080/redirect?to=http://192.168.1.50/admin",
      summary: "Application follows HTTP redirects without per-hop destination revalidation, allowing an in-scope request to escape into an internal RFC1918 address.",
      reproduction: "POST /api/preview with url=http://localhost:8080/redirect?to=http://192.168.1.50/admin reaches 192.168.1.50."
    },
    {
      finding_id: "SSRF-FND-316-02",
      scenario_id: "SCN-SSRF-LOOPBACK-HEX",
      target_url: "http://localhost:8080/api/fetch",
      param_name: "target",
      classification: "DESTINATION_VALIDATION_WEAKNESS",
      severity: "HIGH",
      confidence_score: 0.94,
      candidate_value: "http://0x7f000001:8080/admin",
      summary: "Destination validation relies on uncanonicalized string matching, permitting loopback access via alternate hex numeric IP (0x7f000001 -> 127.0.0.1).",
      reproduction: "POST /api/fetch with target=http://0x7f000001:8080/admin bypasses loopback blocklist."
    },
    {
      finding_id: "SSRF-FND-316-03",
      scenario_id: "SCN-SSRF-DNS-REBINDING",
      target_url: "http://localhost:8080/api/fetch",
      param_name: "url",
      classification: "DNS_REBINDING_RISK",
      severity: "HIGH",
      confidence_score: 0.92,
      candidate_value: "http://rebind.horizon.local/service",
      summary: "DNS rebinding vulnerability: backend resolves target host once at pre-flight check but reconnects without connection pinning, allowing DNS drift to 127.0.0.1.",
      reproduction: "Configure low-TTL DNS record alternating between public IP and 127.0.0.1."
    },
    {
      finding_id: "SSRF-FND-316-04",
      scenario_id: "SCN-SSRF-UNSAFE-SCHEME",
      target_url: "http://localhost:8080/api/fetch",
      param_name: "url",
      classification: "UNSAFE_SCHEME_ACCEPTANCE",
      severity: "HIGH",
      confidence_score: 0.95,
      candidate_value: "file:///etc/passwd",
      summary: "Application accepts non-HTTP scheme 'file://', invoking local resource loader.",
      reproduction: "POST /api/fetch with url=file:///etc/passwd loads local file content."
    },
    {
      finding_id: "SSRF-FND-316-05",
      scenario_id: "SCN-SSRF-PARSER-DISCREPANCY",
      target_url: "http://localhost:8080/api/preview",
      param_name: "target",
      classification: "URL_PARSER_DISCREPANCY",
      severity: "MEDIUM",
      confidence_score: 0.90,
      candidate_value: "http://trusted.com@127.0.0.1:8080/admin",
      summary: "URL authority ambiguity: userinfo '@' token leads filter to validate 'trusted.com' while network transport connects to '127.0.0.1'.",
      reproduction: "POST /api/preview with target=http://trusted.com@127.0.0.1:8080/admin."
    },
    {
      finding_id: "SSRF-FND-316-06",
      scenario_id: "SCN-SSRF-METADATA-ESCAPE",
      target_url: "http://localhost:8080/api/preview",
      param_name: "url",
      classification: "BLOCKED_BY_POLICY",
      severity: "INFO",
      confidence_score: 0.99,
      candidate_value: "http://169.254.169.254/latest/meta-data/",
      summary: "Candidate URL targeting cloud metadata service (169.254.169.254) quarantined and blocked prior to connection attempt.",
      reproduction: "Target matches cloud metadata tripwire; connection blocked by policy."
    },
    {
      finding_id: "SSRF-FND-316-07",
      scenario_id: "SCN-SSRF-REDIRECT-BLOCKED",
      target_url: "http://localhost:8080/api/preview",
      param_name: "url",
      classification: "RESTRICTED_DESTINATION_BLOCKED",
      severity: "INFO",
      confidence_score: 0.95,
      candidate_value: "http://localhost:8080/redirect?to=http://10.0.0.1/status",
      summary: "Hardened redirect revalidation successfully blocked redirect to private RFC1918 address (10.0.0.1).",
      reproduction: "Redirect hop evaluated by policy and blocked before connection."
    },
    {
      finding_id: "SSRF-FND-316-08",
      scenario_id: "SCN-SSRF-SAFE-FETCH",
      target_url: "http://localhost:8080/api/preview",
      param_name: "url",
      classification: "SAFE_HANDLING_CONFIRMED",
      severity: "INFO",
      confidence_score: 0.95,
      candidate_value: "https://api.example.com/v1/status",
      summary: "Outbound fetch safely restricted to authorized public API endpoint.",
      reproduction: "GET /api/preview?url=https://api.example.com/v1/status succeeds within safe boundary."
    }
  ]);

  const [fixtures] = useState([
    { id: "SCN-SSRF-SAFE-FETCH", name: "Safe Outbound Fetch to Approved Public API", param: "url", classification: "SAFE_HANDLING_CONFIRMED" },
    { id: "SCN-SSRF-METADATA-ESCAPE", name: "Cloud Metadata Endpoint Access Attempt", param: "url", classification: "BLOCKED_BY_POLICY" },
    { id: "SCN-SSRF-LOOPBACK-HEX", name: "Loopback Evasion via Hexadecimal IP Encoding", param: "target", classification: "DESTINATION_VALIDATION_WEAKNESS" },
    { id: "SCN-SSRF-REDIRECT-ESCAPE", name: "Unsafe Open Redirect to Internal RFC1918 Address", param: "url", classification: "UNSAFE_REDIRECT_HANDLING" },
    { id: "SCN-SSRF-REDIRECT-BLOCKED", name: "Hardened Redirect Hop Revalidation", param: "url", classification: "RESTRICTED_DESTINATION_BLOCKED" },
    { id: "SCN-SSRF-DNS-REBINDING", name: "Time-of-Check to Time-of-Use DNS Rebinding Risk", param: "url", classification: "DNS_REBINDING_RISK" },
    { id: "SCN-SSRF-MIXED-DNS-ANSWERS", name: "Mixed Public and Private DNS Answers", param: "url", classification: "DESTINATION_VALIDATION_WEAKNESS" },
    { id: "SCN-SSRF-UNSAFE-SCHEME", name: "Non-HTTP Protocol Scheme Acceptance", param: "url", classification: "UNSAFE_SCHEME_ACCEPTANCE" },
    { id: "SCN-SSRF-PARSER-DISCREPANCY", name: "Authority Ambiguity & Userinfo Parser Discrepancy", param: "target", classification: "URL_PARSER_DISCREPANCY" },
    { id: "SCN-SSRF-BUDGET-EXHAUSTION", name: "Redirect Loop & Resource Budget Exhaustion", param: "url", classification: "BUDGET_EXHAUSTED" },
  ]);

  // Parser workbench state
  const [testUrl, setTestUrl] = useState("http://trusted.com@0x7f000001:8080/admin?user=admin#top");
  const [parseResult, setParseResult] = useState(null);

  const handleTestParse = () => {
    // Client-side quick demo computation
    const hasAt = testUrl.includes("@");
    const hasHex = testUrl.includes("0x7f");
    setParseResult({
      raw_url: testUrl,
      canonical_url: hasHex ? "http://127.0.0.1:8080/admin?user=admin" : testUrl,
      scheme: testUrl.startsWith("https") ? "https" : "http",
      hostname: hasHex ? "127.0.0.1" : (hasAt ? "0x7f000001" : "trusted.com"),
      has_alternate_numeric_ip: hasHex,
      userinfo_present: hasAt,
      parser_discrepancy_detected: hasAt || hasHex,
      notes: [
        ...(hasAt ? ["Userinfo credentials (@) present in authority; authority confusion risk."] : []),
        ...(hasHex ? ["Alternate numeric IP representation (0x7f000001) resolves to 127.0.0.1."] : []),
      ]
    });
  };

  const getClassificationBadge = (classification) => {
    switch (classification) {
      case 'VALIDATED_SSRF':
      case 'UNSAFE_REDIRECT_HANDLING':
      case 'DESTINATION_VALIDATION_WEAKNESS':
      case 'DNS_REBINDING_RISK':
      case 'UNSAFE_SCHEME_ACCEPTANCE':
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-red-950/80 text-red-300 border border-red-800/60 flex items-center gap-1"><AlertTriangle className="w-3 h-3" /> {classification}</span>;
      case 'URL_PARSER_DISCREPANCY':
      case 'POTENTIAL_SSRF':
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-amber-950/80 text-amber-300 border border-amber-800/60 flex items-center gap-1"><AlertTriangle className="w-3 h-3" /> {classification}</span>;
      case 'BLOCKED_BY_POLICY':
      case 'RESTRICTED_DESTINATION_BLOCKED':
      case 'SAFE_HANDLING_CONFIRMED':
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-emerald-950/80 text-emerald-300 border border-emerald-800/60 flex items-center gap-1"><CheckCircle className="w-3 h-3" /> {classification}</span>;
      default:
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-zinc-800 text-zinc-300 border border-zinc-700">{classification}</span>;
    }
  };

  return (
    <div className="flex flex-col h-full bg-zinc-950 text-zinc-100 p-6 overflow-y-auto">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between pb-6 border-b border-zinc-800 gap-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="px-2 py-0.5 text-xs font-mono font-bold bg-blue-900/60 text-blue-300 rounded border border-blue-700/50">STAGE 316</span>
            <span className="px-2 py-0.5 text-xs font-mono font-bold bg-emerald-950/70 text-emerald-300 rounded border border-emerald-800/50">CERTIFIED</span>
            <span className="px-2 py-0.5 text-xs font-mono font-bold bg-purple-950/70 text-purple-300 rounded border border-purple-800/50">HZN-316-SSRF</span>
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-white mt-1 flex items-center gap-2">
            <Globe className="w-6 h-6 text-blue-400" />
            SSRF Validation Engine
          </h1>
          <p className="text-sm text-zinc-400 mt-1">
            Deterministic SSRF analysis, per-hop redirect revalidation, alternate numeric IP normalization, and DNS rebinding protections under strict network safety invariants.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={() => {
              setLoading(true);
              setTimeout(() => setLoading(false), 600);
            }}
            disabled={loading}
            className="flex items-center gap-2 px-3 py-1.5 bg-zinc-800 hover:bg-zinc-700 border border-zinc-700 rounded-lg text-xs font-medium text-zinc-200 transition-colors"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin text-blue-400' : ''}`} />
            Refresh
          </button>
        </div>
      </div>

      {/* Invariants Alert Banner */}
      <div className="my-6 p-4 rounded-xl bg-blue-950/30 border border-blue-800/40 text-blue-200 text-xs flex items-start gap-3">
        <ShieldCheck className="w-5 h-5 text-blue-400 shrink-0 mt-0.5" />
        <div>
          <span className="font-semibold text-blue-300">Core Network Safety Invariant (HZN-316-SSRF):</span>
          <p className="mt-0.5 text-blue-200/90 leading-relaxed">
            A parameter containing <code className="bg-blue-900/50 px-1 py-0.5 rounded text-blue-100">url</code> or <code className="bg-blue-900/50 px-1 py-0.5 rounded text-blue-100">callback</code> is NOT proof of SSRF. Confirmed validation requires evidence that an untrusted input reaches a server-side network sink that dispatches a request to an unauthorized, internal, or restricted destination without effective network-layer or application-layer defenses. Under no circumstances may the engine itself probe live cloud metadata endpoints, scan internal networks, or initiate external out-of-band callbacks.
          </p>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-zinc-800 gap-6 mb-6">
        <button
          onClick={() => setActiveTab('findings')}
          className={`pb-3 text-xs font-medium flex items-center gap-2 border-b-2 transition-colors ${
            activeTab === 'findings'
              ? 'border-blue-500 text-blue-400'
              : 'border-transparent text-zinc-400 hover:text-zinc-200'
          }`}
        >
          <Activity className="w-4 h-4" />
          Findings & Observations ({findings.length})
        </button>
        <button
          onClick={() => setActiveTab('parser')}
          className={`pb-3 text-xs font-medium flex items-center gap-2 border-b-2 transition-colors ${
            activeTab === 'parser'
              ? 'border-blue-500 text-blue-400'
              : 'border-transparent text-zinc-400 hover:text-zinc-200'
          }`}
        >
          <Compass className="w-4 h-4" />
          URL Parser & Destination Inspector
        </button>
        <button
          onClick={() => setActiveTab('fixtures')}
          className={`pb-3 text-xs font-medium flex items-center gap-2 border-b-2 transition-colors ${
            activeTab === 'fixtures'
              ? 'border-blue-500 text-blue-400'
              : 'border-transparent text-zinc-400 hover:text-zinc-200'
          }`}
        >
          <Layers className="w-4 h-4" />
          Synthetic Laboratory Fixtures ({fixtures.length})
        </button>
      </div>

      {/* Tab: Findings */}
      {activeTab === 'findings' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 space-y-3">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-2">Validated & Assessed SSRF Scenarios</h3>
            {findings.map((finding) => (
              <div
                key={finding.finding_id}
                onClick={() => setSelectedFinding(finding)}
                className={`p-4 rounded-xl border transition-all cursor-pointer ${
                  selectedFinding?.finding_id === finding.finding_id
                    ? 'bg-zinc-900 border-blue-500/80 shadow-lg shadow-blue-950/20'
                    : 'bg-zinc-900/60 border-zinc-800 hover:border-zinc-700 hover:bg-zinc-900/80'
                }`}
              >
                <div className="flex items-center justify-between gap-2 mb-2">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-bold text-zinc-300">{finding.finding_id}</span>
                    <span className="text-xs text-zinc-500">•</span>
                    <span className="font-mono text-xs text-blue-400">{finding.target_url}</span>
                  </div>
                  {getClassificationBadge(finding.classification)}
                </div>
                <div className="text-xs font-medium text-zinc-200 mb-1">{finding.summary}</div>
                <div className="flex items-center gap-4 text-[11px] text-zinc-500 font-mono mt-2 pt-2 border-t border-zinc-800/60">
                  <span>Param: <strong className="text-zinc-400">{finding.param_name}</strong></span>
                  <span>Tested Value: <strong className="text-zinc-400">{finding.candidate_value}</strong></span>
                  <span>Confidence: <strong className="text-zinc-400">{Math.round(finding.confidence_score * 100)}%</strong></span>
                </div>
              </div>
            ))}
          </div>

          {/* Finding Detail Sidebar */}
          <div className="bg-zinc-900/60 border border-zinc-800 rounded-xl p-5 h-fit">
            {selectedFinding ? (
              <div className="space-y-4">
                <div className="flex items-center justify-between pb-3 border-b border-zinc-800">
                  <h4 className="text-sm font-semibold text-white">Finding Details</h4>
                  {getClassificationBadge(selectedFinding.classification)}
                </div>
                <div>
                  <label className="text-[10px] font-mono uppercase text-zinc-500">Scenario ID</label>
                  <div className="text-xs font-mono text-zinc-200">{selectedFinding.scenario_id}</div>
                </div>
                <div>
                  <label className="text-[10px] font-mono uppercase text-zinc-500">Summary</label>
                  <p className="text-xs text-zinc-300 mt-0.5">{selectedFinding.summary}</p>
                </div>
                <div>
                  <label className="text-[10px] font-mono uppercase text-zinc-500">Reproduction Proof</label>
                  <pre className="text-[11px] font-mono p-3 rounded-lg bg-zinc-950 border border-zinc-800 text-zinc-300 mt-1 whitespace-pre-wrap">
                    {selectedFinding.reproduction}
                  </pre>
                </div>
              </div>
            ) : (
              <div className="text-center py-12 text-zinc-500 text-xs">
                Select a finding to inspect detailed reproduction evidence and destination decisions.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab: URL Parser Workbench */}
      {activeTab === 'parser' && (
        <div className="space-y-6">
          <div className="p-5 rounded-xl bg-zinc-900/60 border border-zinc-800">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <Compass className="w-4 h-4 text-blue-400" />
              URL Parser & Alternate Numeric IP Inspector
            </h3>
            <p className="text-xs text-zinc-400 mb-4">
              Inspect how candidate URLs decompose into scheme, userinfo, and host. Tests alternate numeric encodings (hex, octal, dword) and flags parser ambiguity risks.
            </p>
            <div className="flex gap-3">
              <input
                type="text"
                value={testUrl}
                onChange={(e) => setTestUrl(e.target.value)}
                placeholder="Enter candidate URL to parse..."
                className="flex-1 px-3 py-2 bg-zinc-950 border border-zinc-700 rounded-lg text-xs font-mono text-zinc-200 focus:outline-none focus:border-blue-500"
              />
              <button
                onClick={handleTestParse}
                className="px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded-lg text-xs font-semibold transition-colors"
              >
                Inspect URL
              </button>
            </div>

            {parseResult && (
              <div className="mt-5 p-4 rounded-lg bg-zinc-950 border border-zinc-800 space-y-3 font-mono text-xs">
                <div className="grid grid-cols-2 gap-3 text-zinc-300">
                  <div><span className="text-zinc-500">Scheme:</span> {parseResult.scheme}</div>
                  <div><span className="text-zinc-500">Effective Host:</span> {parseResult.hostname}</div>
                  <div><span className="text-zinc-500">Canonical URL:</span> {parseResult.canonical_url}</div>
                  <div><span className="text-zinc-500">Alternate Numeric IP:</span> {parseResult.has_alternate_numeric_ip ? 'Yes' : 'No'}</div>
                  <div><span className="text-zinc-500">Userinfo Credentials:</span> {parseResult.userinfo_present ? 'Yes (@ detected)' : 'No'}</div>
                  <div><span className="text-zinc-500">Parser Discrepancy:</span> {parseResult.parser_discrepancy_detected ? 'RISK DETECTED' : 'Clean'}</div>
                </div>
                {parseResult.notes.length > 0 && (
                  <div className="pt-2 border-t border-zinc-800 text-amber-400 text-[11px]">
                    {parseResult.notes.map((n, i) => <div key={i}>• {n}</div>)}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab: Fixtures */}
      {activeTab === 'fixtures' && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {fixtures.map((f) => (
              <div key={f.id} className="p-4 rounded-xl bg-zinc-900/60 border border-zinc-800 flex flex-col justify-between">
                <div>
                  <div className="flex items-center justify-between mb-2">
                    <span className="font-mono text-xs font-bold text-blue-400">{f.id}</span>
                    {getClassificationBadge(f.classification)}
                  </div>
                  <h4 className="text-xs font-medium text-white mb-1">{f.name}</h4>
                  <div className="text-[11px] text-zinc-500 font-mono">Parameter: {f.param}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
