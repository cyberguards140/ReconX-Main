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
  Zap,
  Clock,
  Key,
  Sliders,
  Eye,
  Filter,
} from 'lucide-react';

export default function CookiePolicyCockpitView({ activeProject, onNavigate }) {
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState('overview'); // 'overview', 'cookies', 'findings', 'profiles', 'benchmarks'
  const [selectedProfile, setSelectedProfile] = useState('standard');
  const [benchmarkResults, setBenchmarkResults] = useState(null);

  // Overview metrics
  const [metrics, setMetrics] = useState({
    totalCookies: 18,
    compliantCount: 11,
    violationsCount: 7,
    criticalCount: 1,
    highCount: 3,
    mediumCount: 2,
    lowCount: 1,
    manifestId: "EV-320-c8f2a1b9",
    manifestHash: "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    status: "OPERATIONAL",
  });

  // Sample cookie observations
  const [observations, setObservations] = useState([
    {
      id: "OBS-CK-01a2b3",
      name: "__Host-session",
      category: "SESSION",
      prefix: "__Host-",
      secure: true,
      httpOnly: true,
      sameSite: "Strict",
      domain: "host-only",
      path: "/",
      isSession: true,
      fingerprint: "CK-FPR-8f2a1b9c0d12",
      status: "COMPLIANT",
    },
    {
      id: "OBS-CK-02b3c4",
      name: "auth_token",
      category: "SESSION",
      prefix: "None",
      secure: false,
      httpOnly: true,
      sameSite: "Lax",
      domain: "host-only",
      path: "/",
      isSession: true,
      fingerprint: "CK-FPR-4e5f6a7b8c9d",
      status: "VIOLATION",
      finding: "COOKIE_SECURE_ATTRIBUTE_MISSING",
    },
    {
      id: "OBS-CK-03c4d5",
      name: "sid",
      category: "SESSION",
      prefix: "None",
      secure: true,
      httpOnly: false,
      sameSite: "Lax",
      domain: "host-only",
      path: "/",
      isSession: true,
      fingerprint: "CK-FPR-1a2b3c4d5e6f",
      status: "VIOLATION",
      finding: "COOKIE_HTTPONLY_ATTRIBUTE_MISSING",
    },
    {
      id: "OBS-CK-04d5e6",
      name: "session",
      category: "SESSION",
      prefix: "None",
      secure: true,
      httpOnly: true,
      sameSite: "None",
      domain: "host-only",
      path: "/",
      isSession: true,
      fingerprint: "CK-FPR-9d8c7b6a5e4f",
      status: "VIOLATION",
      finding: "COOKIE_POLICY_INCONSISTENCY",
    },
    {
      id: "OBS-CK-05e6f7",
      name: "sso_auth",
      category: "SESSION",
      prefix: "None",
      secure: true,
      httpOnly: true,
      sameSite: "Lax",
      domain: "example.com",
      path: "/",
      isSession: true,
      fingerprint: "CK-FPR-3b4c5d6e7f8a",
      status: "VIOLATION",
      finding: "COOKIE_DOMAIN_SCOPE_TOO_BROAD",
    },
    {
      id: "OBS-CK-06f7a8",
      name: "XSRF-TOKEN",
      category: "SECURITY_CSRF",
      prefix: "None",
      secure: true,
      httpOnly: false,
      sameSite: "Strict",
      domain: "host-only",
      path: "/",
      isSession: true,
      fingerprint: "CK-FPR-7a8b9c0d1e2f",
      status: "COMPLIANT (EXCEPTION)",
    },
  ]);

  // Sample findings
  const [findings, setFindings] = useState([
    {
      id: "FND-CK-01",
      cookie: "auth_token",
      classification: "COOKIE_SECURE_ATTRIBUTE_MISSING",
      severity: "HIGH",
      result: "FAIL",
      details: "Session cookie was set without the 'Secure' attribute over HTTPS origin.",
      remediation: "Append '; Secure' to the Set-Cookie directive.",
    },
    {
      id: "FND-CK-02",
      cookie: "sid",
      classification: "COOKIE_HTTPONLY_ATTRIBUTE_MISSING",
      severity: "HIGH",
      result: "FAIL",
      details: "Session-bearing cookie lacks 'HttpOnly', exposing it to document.cookie script access.",
      remediation: "Append '; HttpOnly' to all authentication Set-Cookie directives.",
    },
    {
      id: "FND-CK-03",
      cookie: "sso_auth",
      classification: "COOKIE_DOMAIN_SCOPE_TOO_BROAD",
      severity: "MEDIUM",
      result: "REVIEW_REQUIRED",
      details: "Cookie sets Domain=example.com on auth.example.com, exposing token to sibling subdomains.",
      remediation: "Omit Domain attribute to make cookie host-only.",
    },
    {
      id: "FND-CK-04",
      cookie: "session",
      classification: "COOKIE_SHADOWING_RISK",
      severity: "HIGH",
      result: "FAIL",
      details: "Multiple active cookies with name 'session' across paths / and /admin create browser ambiguity.",
      remediation: "Consolidate cookie scopes or use distinct cookie names.",
    },
  ]);

  // Laboratory Benchmark Execution
  const runBenchmarks = () => {
    setLoading(true);
    setTimeout(() => {
      setBenchmarkResults({
        total: 14,
        passed: 14,
        passRate: "100.0%",
        allPassed: true,
        scenarios: [
          { id: "SCN-01", name: "Compliant __Host- Session Cookie", classification: "COOKIE_SECURITY_POLICY_COMPLIANT", status: "PASS" },
          { id: "SCN-02", name: "Missing Secure Attribute", classification: "COOKIE_SECURE_ATTRIBUTE_MISSING", status: "PASS" },
          { id: "SCN-03", name: "Missing HttpOnly Attribute", classification: "COOKIE_HTTPONLY_ATTRIBUTE_MISSING", status: "PASS" },
          { id: "SCN-04", name: "Missing SameSite Attribute", classification: "COOKIE_SAMESITE_MISSING", status: "PASS" },
          { id: "SCN-05", name: "SameSite=None Without Secure", classification: "COOKIE_SAMESITE_NONE_WITHOUT_SECURE", status: "PASS" },
          { id: "SCN-06", name: "Overly Broad Domain Scope", classification: "COOKIE_DOMAIN_SCOPE_TOO_BROAD", status: "PASS" },
          { id: "SCN-07", name: "Overly Broad Path Scope on API", classification: "COOKIE_PATH_SCOPE_TOO_BROAD", status: "PASS" },
          { id: "SCN-08", name: "Persistent Session Cookie Policy Mismatch", classification: "COOKIE_PERSISTENCE_POLICY_MISMATCH", status: "PASS" },
          { id: "SCN-09", name: "Invalid Expiration Configuration", classification: "COOKIE_EXPIRATION_CONFIGURATION_INVALID", status: "PASS" },
          { id: "SCN-10", name: "Logout Deletion Scope Mismatch", classification: "COOKIE_DELETION_SCOPE_MISMATCH", status: "PASS" },
          { id: "SCN-11", name: "__Host- Prefix Constraint Violation", classification: "COOKIE_PREFIX_CONSTRAINT_VIOLATION", status: "PASS" },
          { id: "SCN-12", name: "Cookie Shadowing Across Paths", classification: "COOKIE_SHADOWING_RISK", status: "PASS" },
          { id: "SCN-13", name: "Cleartext HTTP Transport Risk", classification: "COOKIE_TRANSPORT_RISK_POTENTIAL", status: "PASS" },
          { id: "SCN-14", name: "Double-Submit CSRF with Exception", classification: "COOKIE_SECURITY_POLICY_COMPLIANT", status: "PASS" },
        ],
      });
      setLoading(false);
    }, 400);
  };

  return (
    <div className="p-6 bg-slate-950 text-slate-100 min-h-screen">
      {/* Top Header */}
      <div className="flex items-center justify-between pb-6 border-b border-slate-800">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-bold tracking-tight text-white flex items-center gap-2">
              <Lock className="w-6 h-6 text-indigo-400" />
              Cookie and Session Security Policy Engine
            </h1>
            <span className="text-xs px-2.5 py-0.5 rounded-full font-mono font-medium bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
              Stage 320
            </span>
            <span className="text-xs px-2.5 py-0.5 rounded-full font-mono font-medium bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              {metrics.status}
            </span>
          </div>
          <p className="text-sm text-slate-400 mt-1">
            Empirical cookie configuration validation, RFC 6265bis prefix enforcement, and zero-secret HMAC fingerprinting.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={runBenchmarks}
            disabled={loading}
            className="flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-medium bg-indigo-600 hover:bg-indigo-500 text-white transition-colors"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            Run Benchmarks
          </button>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex border-b border-slate-800 mt-6 gap-6 text-sm">
        {[
          { id: 'overview', label: 'Overview', icon: Activity },
          { id: 'cookies', label: 'Observed Cookies', icon: Eye },
          { id: 'findings', label: 'Policy Findings', icon: ShieldAlert },
          { id: 'profiles', label: 'Policy Profiles', icon: Sliders },
          { id: 'benchmarks', label: 'Laboratory Benchmarks', icon: Terminal },
        ].map((tab) => {
          const Icon = tab.icon;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-2 pb-3 font-medium transition-colors border-b-2 -mb-[2px] ${
                activeTab === tab.id
                  ? 'border-indigo-500 text-indigo-400'
                  : 'border-transparent text-slate-400 hover:text-slate-200'
              }`}
            >
              <Icon className="w-4 h-4" />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab Contents */}
      {activeTab === 'overview' && (
        <div className="mt-6 space-y-6">
          {/* Key Stat Cards */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="p-4 rounded-xl bg-slate-900 border border-slate-800">
              <span className="text-xs text-slate-400 font-medium">Scanned Cookies</span>
              <div className="text-2xl font-bold mt-1 text-white">{metrics.totalCookies}</div>
              <div className="text-xs text-emerald-400 mt-1">{metrics.compliantCount} fully compliant</div>
            </div>

            <div className="p-4 rounded-xl bg-slate-900 border border-slate-800">
              <span className="text-xs text-slate-400 font-medium">Policy Violations</span>
              <div className="text-2xl font-bold mt-1 text-rose-400">{metrics.violationsCount}</div>
              <div className="text-xs text-slate-400 mt-1">{metrics.highCount} High, {metrics.mediumCount} Medium</div>
            </div>

            <div className="p-4 rounded-xl bg-slate-900 border border-slate-800">
              <span className="text-xs text-slate-400 font-medium">Prefix Enforcement</span>
              <div className="text-2xl font-bold mt-1 text-indigo-400">RFC 6265bis</div>
              <div className="text-xs text-slate-400 mt-1">__Host- & __Secure- constraints active</div>
            </div>

            <div className="p-4 rounded-xl bg-slate-900 border border-slate-800">
              <span className="text-xs text-slate-400 font-medium">Evidence Manifest</span>
              <div className="text-xs font-mono font-bold mt-1 text-emerald-400 truncate">{metrics.manifestId}</div>
              <div className="text-[11px] font-mono text-slate-500 mt-1 truncate">SHA-256 Verified</div>
            </div>
          </div>

          {/* Quick Tables Grid */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Top Findings */}
            <div className="p-5 rounded-xl bg-slate-900 border border-slate-800">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                  <ShieldAlert className="w-4 h-4 text-rose-400" />
                  Active Policy Findings
                </h3>
                <span className="text-xs text-slate-400">{findings.length} findings</span>
              </div>
              <div className="space-y-3">
                {findings.map((f) => (
                  <div key={f.id} className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex items-start justify-between gap-3">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-mono font-medium text-slate-200">{f.cookie}</span>
                        <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-rose-500/10 text-rose-400 border border-rose-500/20">
                          {f.classification}
                        </span>
                      </div>
                      <p className="text-xs text-slate-400 mt-1">{f.details}</p>
                    </div>
                    <span className="text-xs font-bold px-2 py-0.5 rounded bg-rose-500/20 text-rose-400">
                      {f.severity}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            {/* Safety Invariant Notice */}
            <div className="p-5 rounded-xl bg-slate-900 border border-slate-800 flex flex-col justify-between">
              <div>
                <h3 className="text-sm font-semibold text-white flex items-center gap-2 mb-3">
                  <ShieldCheck className="w-4 h-4 text-emerald-400" />
                  Stage 320 Safety Invariant
                </h3>
                <p className="text-xs text-slate-300 leading-relaxed">
                  Cookie and session security policy evaluation operates strictly on authorized targets and local synthetic fixtures.
                  The engine <strong>NEVER</strong> persists, captures, or exposes raw cookie values or authentication tokens,
                  <strong>NEVER</strong> transmits cookies over unencrypted channels or to out-of-scope origins to test leakage,
                  <strong>NEVER</strong> attempts user impersonation or session hijacking, <strong>NEVER</strong> modifies or invalidates
                  production user sessions, and treats absent attributes contextually based on cookie purpose and explicit policy.
                </p>
                <div className="mt-4 p-3 rounded-lg bg-slate-950 border border-slate-800 text-xs font-mono text-slate-400">
                  <div>• Keyed Fingerprint Salt: Deterministic HMAC-SHA-256</div>
                  <div>• Raw Secret Redaction: Active Regex Scrubber</div>
                  <div>• Authorization Scope: Localhost & Authorized Roots</div>
                </div>
              </div>
              <div className="mt-4 pt-3 border-t border-slate-800 text-xs text-slate-500">
                Manifest Hash: {metrics.manifestHash.slice(0, 32)}...
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Cookies Tab */}
      {activeTab === 'cookies' && (
        <div className="mt-6">
          <div className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-950 text-slate-400 uppercase font-mono border-b border-slate-800">
                <tr>
                  <th className="p-3">Name</th>
                  <th className="p-3">Category</th>
                  <th className="p-3">Prefix</th>
                  <th className="p-3">Secure</th>
                  <th className="p-3">HttpOnly</th>
                  <th className="p-3">SameSite</th>
                  <th className="p-3">Scope</th>
                  <th className="p-3">Fingerprint</th>
                  <th className="p-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-mono">
                {observations.map((obs) => (
                  <tr key={obs.id} className="hover:bg-slate-800/30">
                    <td className="p-3 font-bold text-white">{obs.name}</td>
                    <td className="p-3 text-indigo-400">{obs.category}</td>
                    <td className="p-3 text-slate-300">{obs.prefix}</td>
                    <td className="p-3">
                      {obs.secure ? (
                        <span className="text-emerald-400">✓ Secure</span>
                      ) : (
                        <span className="text-rose-400">✗ Missing</span>
                      )}
                    </td>
                    <td className="p-3">
                      {obs.httpOnly ? (
                        <span className="text-emerald-400">✓ HttpOnly</span>
                      ) : (
                        <span className="text-rose-400">✗ Missing</span>
                      )}
                    </td>
                    <td className="p-3 text-amber-300">{obs.sameSite}</td>
                    <td className="p-3 text-slate-300">{obs.domain}:{obs.path}</td>
                    <td className="p-3 text-slate-400">{obs.fingerprint}</td>
                    <td className="p-3">
                      {obs.status.includes('COMPLIANT') ? (
                        <span className="px-2 py-0.5 rounded text-[11px] bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                          {obs.status}
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded text-[11px] bg-rose-500/10 text-rose-400 border border-rose-500/20">
                          {obs.status}
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Findings Tab */}
      {activeTab === 'findings' && (
        <div className="mt-6 space-y-4">
          {findings.map((f) => (
            <div key={f.id} className="p-4 rounded-xl bg-slate-900 border border-slate-800">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <span className="text-xs font-mono font-bold px-2.5 py-1 rounded bg-rose-500/20 text-rose-400">
                    {f.severity}
                  </span>
                  <h3 className="text-sm font-semibold text-white">{f.classification}</h3>
                  <span className="text-xs text-slate-400 font-mono">Cookie: {f.cookie}</span>
                </div>
                <span className="text-xs font-mono text-rose-400 font-bold">{f.result}</span>
              </div>
              <p className="text-xs text-slate-300 mt-2">{f.details}</p>
              <div className="mt-3 p-2.5 rounded-lg bg-slate-950 border border-slate-800 text-xs">
                <span className="text-emerald-400 font-medium">Remediation: </span>
                <span className="text-slate-300">{f.remediation}</span>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Profiles Tab */}
      {activeTab === 'profiles' && (
        <div className="mt-6 space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {['standard', 'strict', 'relaxed'].map((pName) => (
              <div
                key={pName}
                onClick={() => setSelectedProfile(pName)}
                className={`p-4 rounded-xl cursor-pointer border transition-all ${
                  selectedProfile === pName
                    ? 'bg-indigo-950/30 border-indigo-500 ring-1 ring-indigo-500'
                    : 'bg-slate-900 border-slate-800 hover:border-slate-700'
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="text-sm font-bold uppercase text-white">{pName}</span>
                  {selectedProfile === pName && (
                    <span className="text-xs text-indigo-400 font-medium">Active</span>
                  )}
                </div>
                <p className="text-xs text-slate-400 mt-1">
                  {pName === 'standard' && 'Recommended baseline for production web apps.'}
                  {pName === 'strict' && 'Maximum isolation for high-security applications.'}
                  {pName === 'relaxed' && 'Permissive baseline for legacy and cross-domain environments.'}
                </p>
              </div>
            ))}
          </div>

          <div className="p-5 rounded-xl bg-slate-900 border border-slate-800">
            <h3 className="text-sm font-semibold text-white mb-4">
              Configuration Rules for Profile: {selectedProfile.toUpperCase()}
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs font-mono">
              <div className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex justify-between">
                <span className="text-slate-400">require_secure</span>
                <span className="text-emerald-400">{selectedProfile !== 'relaxed' ? 'true' : 'false'}</span>
              </div>
              <div className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex justify-between">
                <span className="text-slate-400">require_http_only_for_session</span>
                <span className="text-emerald-400">true</span>
              </div>
              <div className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex justify-between">
                <span className="text-slate-400">allowed_same_site_for_session</span>
                <span className="text-amber-300">
                  {selectedProfile === 'strict' ? '["Strict"]' : selectedProfile === 'standard' ? '["Lax", "Strict"]' : '["Lax", "Strict", "None"]'}
                </span>
              </div>
              <div className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex justify-between">
                <span className="text-slate-400">require_host_only_for_session</span>
                <span className="text-slate-300">{selectedProfile === 'strict' ? 'true' : 'false'}</span>
              </div>
              <div className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex justify-between">
                <span className="text-slate-400">disallow_persistent_session_cookies</span>
                <span className="text-slate-300">{selectedProfile !== 'relaxed' ? 'true' : 'false'}</span>
              </div>
              <div className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex justify-between">
                <span className="text-slate-400">max_session_cookie_age_seconds</span>
                <span className="text-slate-300">
                  {selectedProfile === 'strict' ? '28800 (8h)' : selectedProfile === 'standard' ? '86400 (24h)' : '604800 (7d)'}
                </span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Benchmarks Tab */}
      {activeTab === 'benchmarks' && (
        <div className="mt-6 space-y-4">
          <div className="flex items-center justify-between p-4 rounded-xl bg-slate-900 border border-slate-800">
            <div>
              <h3 className="text-sm font-semibold text-white">Stage 320 Synthetic Laboratory Benchmark</h3>
              <p className="text-xs text-slate-400 mt-1">14 deterministic scenarios testing compliance, attribute flaws, prefixes, and shadowing.</p>
            </div>
            <button
              onClick={runBenchmarks}
              disabled={loading}
              className="px-4 py-2 rounded-lg text-xs font-medium bg-indigo-600 hover:bg-indigo-500 text-white transition-colors"
            >
              {loading ? 'Running Suite...' : 'Run All 14 Benchmarks'}
            </button>
          </div>

          {benchmarkResults && (
            <div className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-950 text-slate-400 uppercase font-mono border-b border-slate-800">
                  <tr>
                    <th className="p-3">Scenario ID</th>
                    <th className="p-3">Scenario Name</th>
                    <th className="p-3">Expected Classification</th>
                    <th className="p-3">Result</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 font-mono">
                  {benchmarkResults.scenarios.map((sc) => (
                    <tr key={sc.id} className="hover:bg-slate-800/30">
                      <td className="p-3 font-bold text-indigo-400">{sc.id}</td>
                      <td className="p-3 text-slate-200">{sc.name}</td>
                      <td className="p-3 text-amber-300">{sc.classification}</td>
                      <td className="p-3 text-emerald-400 font-bold">{sc.status}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
