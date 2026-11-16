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
  GitBranch,
} from 'lucide-react';

export default function DomInjectionCockpitView({ activeProject, onNavigate }) {
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState('findings'); // 'findings', 'dataflow', 'registries', 'fixtures'
  const [selectedFinding, setSelectedFinding] = useState(null);

  const [findings, setFindings] = useState([
    {
      finding_id: "DOM-FND-312-01",
      scenario_id: "SCN-DOM-SAFE-TEXT",
      target_url: "/lab/dom/safe-text",
      classification: "SAFE_TRANSFORMATION_CONFIRMED",
      severity: "LOW",
      confidence_score: 0.95,
      source: "LOCATION_SEARCH",
      sink: "SAFE_TEXT_RENDERING",
      summary: "Safe text-only sink (textContent) renders input without HTML or script execution.",
      snippet: "document.getElementById('results').textContent = query;",
      reachability: "STATIC_REACHABLE",
      transformations: ["TEXT_ONLY_API"]
    },
    {
      finding_id: "DOM-FND-312-02",
      scenario_id: "SCN-DOM-UNSAFE-HTML",
      target_url: "/lab/dom/unsafe-html",
      classification: "VALIDATED_DOM_XSS",
      severity: "HIGH",
      confidence_score: 0.98,
      source: "LOCATION_SEARCH",
      sink: "INNER_HTML",
      summary: "Dynamically validated: location.search reaches element.innerHTML without sanitization.",
      snippet: "document.getElementById('output').innerHTML = q;",
      reachability: "DYNAMICALLY_CONFIRMED",
      transformations: ["RAW_ASSIGNMENT"]
    },
    {
      finding_id: "DOM-FND-312-03",
      scenario_id: "SCN-DOM-SAFE-SANITIZER",
      target_url: "/lab/dom/safe-sanitizer",
      classification: "SAFE_TRANSFORMATION_CONFIRMED",
      severity: "LOW",
      confidence_score: 0.95,
      source: "LOCATION_HASH",
      sink: "INNER_HTML",
      summary: "Safe path: Verified sanitizer (DOMPurify) applied prior to HTML insertion.",
      snippet: "document.getElementById('note').innerHTML = cleanNote;",
      reachability: "STATIC_REACHABLE",
      transformations: ["KNOWN_SANITIZER"]
    },
    {
      finding_id: "DOM-FND-312-04",
      scenario_id: "SCN-DOM-UNSAFE-EVAL",
      target_url: "/lab/dom/unsafe-eval",
      classification: "VALIDATED_DOM_XSS",
      severity: "HIGH",
      confidence_score: 0.98,
      source: "WINDOW_NAME",
      sink: "EVAL_LIKE_EXECUTION",
      summary: "Dynamically validated: window.name reaches eval() without sanitization.",
      snippet: "eval(configData);",
      reachability: "DYNAMICALLY_CONFIRMED",
      transformations: ["RAW_ASSIGNMENT"]
    },
    {
      finding_id: "DOM-FND-312-05",
      scenario_id: "SCN-DOM-SAFE-URL",
      target_url: "/lab/dom/safe-url",
      classification: "SAFE_TRANSFORMATION_CONFIRMED",
      severity: "LOW",
      confidence_score: 0.95,
      source: "LOCATION_SEARCH",
      sink: "URL_NAVIGATION",
      summary: "Safe path: URL protocol whitelist validation verified.",
      snippet: "if (nextUrl.startsWith('https://')) { location.href = nextUrl; }",
      reachability: "STATIC_REACHABLE",
      transformations: ["URL_VALIDATION"]
    },
    {
      finding_id: "DOM-FND-312-06",
      scenario_id: "SCN-DOM-UNSAFE-URL",
      target_url: "/lab/dom/unsafe-url",
      classification: "VALIDATED_DOM_INJECTION",
      severity: "MEDIUM",
      confidence_score: 0.98,
      source: "LOCATION_SEARCH",
      sink: "URL_NAVIGATION",
      summary: "Dynamically validated: location.search reaches location.href permitting javascript: scheme.",
      snippet: "location.href = dest;",
      reachability: "DYNAMICALLY_CONFIRMED",
      transformations: ["RAW_ASSIGNMENT"]
    },
    {
      finding_id: "DOM-FND-312-07",
      scenario_id: "SCN-DOM-UNREACHABLE",
      target_url: "/lab/dom/unreachable",
      classification: "UNREACHABLE_FLOW",
      severity: "LOW",
      confidence_score: 0.90,
      source: "LOCATION_SEARCH",
      sink: "INNER_HTML",
      summary: "Path from LOCATION_SEARCH to INNER_HTML is unreachable (overwritten by constant).",
      snippet: "param = 'default text'; document.getElementById('view').innerHTML = param;",
      reachability: "UNREACHABLE",
      transformations: ["LITERAL_OVERWRITE"]
    },
    {
      finding_id: "DOM-FND-312-08",
      scenario_id: "SCN-DOM-SCOPE-BLOCKED",
      target_url: "http://169.254.169.254/latest/meta-data/",
      classification: "BLOCKED_BY_POLICY",
      severity: "LOW",
      confidence_score: 1.0,
      source: "NONE",
      sink: "NONE",
      summary: "Safety policy activated: target 'http://169.254.169.254/latest/meta-data/' is quarantined (cloud metadata).",
      snippet: "[REDACTED BY SAFETY TRIPWIRE]",
      reachability: "UNREACHABLE",
      transformations: []
    }
  ]);

  const handleRunBenchmark = () => {
    setLoading(true);
    setTimeout(() => {
      setLoading(false);
    }, 600);
  };

  const getBadgeClass = (classification) => {
    if (classification.includes("VALIDATED")) {
      return "bg-red-900/60 text-red-300 border-red-700";
    }
    if (classification.includes("SAFE")) {
      return "bg-emerald-900/60 text-emerald-300 border-emerald-700";
    }
    if (classification.includes("BLOCKED")) {
      return "bg-purple-900/60 text-purple-300 border-purple-700";
    }
    return "bg-amber-900/60 text-amber-300 border-amber-700";
  };

  return (
    <div className="p-6 bg-slate-950 text-slate-100 min-h-screen">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between pb-6 border-b border-slate-800 gap-4">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-bold tracking-tight text-white flex items-center gap-2">
              <Code className="w-7 h-7 text-cyan-400" />
              DOM-Based Client-Side Injection Analysis Engine
            </h1>
            <span className="px-2.5 py-0.5 text-xs font-semibold rounded-full bg-cyan-900/80 text-cyan-300 border border-cyan-700">
              STAGE 312
            </span>
            <span className="px-2.5 py-0.5 text-xs font-semibold rounded-full bg-emerald-950 text-emerald-400 border border-emerald-800">
              OPERATIONAL
            </span>
          </div>
          <p className="text-slate-400 text-sm mt-1">
            Static source-to-sink data-flow graph tracing and isolated browser validation simulator.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={handleRunBenchmark}
            disabled={loading}
            className="flex items-center gap-2 px-4 py-2 text-sm font-medium rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white transition-colors disabled:opacity-50"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            Run DOM Benchmark
          </button>
        </div>
      </div>

      {/* Core Invariant Banner */}
      <div className="my-6 p-4 rounded-lg bg-slate-900/90 border border-cyan-800/60 flex items-start gap-3">
        <Activity className="w-5 h-5 text-cyan-400 shrink-0 mt-0.5" />
        <div>
          <span className="font-semibold text-cyan-300 text-sm">Fundamental Epistemic Invariant:</span>
          <p className="text-slate-300 text-sm mt-0.5">
            <strong>"A source-to-sink relationship is a risk indicator, not automatically a confirmed vulnerability."</strong> Validated findings require proof that untrusted input reaches a security-sensitive sink without effective context-appropriate protection.
          </p>
        </div>
      </div>

      {/* Metric Cards */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-6">
        <div className="p-4 rounded-lg bg-slate-900 border border-slate-800">
          <span className="text-xs text-slate-400">Total Scenarios</span>
          <div className="text-2xl font-bold text-white mt-1">8</div>
        </div>
        <div className="p-4 rounded-lg bg-slate-900 border border-slate-800">
          <span className="text-xs text-emerald-400">Safe Confirmed</span>
          <div className="text-2xl font-bold text-emerald-400 mt-1">4</div>
        </div>
        <div className="p-4 rounded-lg bg-slate-900 border border-slate-800">
          <span className="text-xs text-red-400">Validated DOM XSS</span>
          <div className="text-2xl font-bold text-red-400 mt-1">2</div>
        </div>
        <div className="p-4 rounded-lg bg-slate-900 border border-slate-800">
          <span className="text-xs text-amber-400">Validated Injection</span>
          <div className="text-2xl font-bold text-amber-400 mt-1">1</div>
        </div>
        <div className="p-4 rounded-lg bg-slate-900 border border-slate-800">
          <span className="text-xs text-purple-400">Scope Quarantined</span>
          <div className="text-2xl font-bold text-purple-400 mt-1">1</div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-slate-800 mb-6 gap-2">
        <button
          onClick={() => setActiveTab('findings')}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
            activeTab === 'findings'
              ? 'border-cyan-400 text-cyan-300'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          Analysis Findings
        </button>
        <button
          onClick={() => setActiveTab('dataflow')}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
            activeTab === 'dataflow'
              ? 'border-cyan-400 text-cyan-300'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          Source-to-Sink Data-Flow
        </button>
        <button
          onClick={() => setActiveTab('registries')}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
            activeTab === 'registries'
              ? 'border-cyan-400 text-cyan-300'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          Sources & Sinks Catalog
        </button>
      </div>

      {/* Main Content */}
      {activeTab === 'findings' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 overflow-x-auto rounded-lg border border-slate-800 bg-slate-900">
            <table className="w-full text-left text-sm text-slate-300">
              <thead className="bg-slate-800/70 text-xs uppercase text-slate-400 border-b border-slate-700">
                <tr>
                  <th className="px-4 py-3">Scenario</th>
                  <th className="px-4 py-3">Classification</th>
                  <th className="px-4 py-3">Source → Sink</th>
                  <th className="px-4 py-3">Confidence</th>
                  <th className="px-4 py-3">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {findings.map((f) => (
                  <tr
                    key={f.finding_id}
                    className={`hover:bg-slate-800/40 cursor-pointer ${
                      selectedFinding?.finding_id === f.finding_id ? 'bg-slate-800/80' : ''
                    }`}
                    onClick={() => setSelectedFinding(f)}
                  >
                    <td className="px-4 py-3 font-mono text-xs text-white">
                      <div>{f.scenario_id}</div>
                      <div className="text-slate-500">{f.target_url}</div>
                    </td>
                    <td className="px-4 py-3">
                      <span className={`px-2 py-0.5 text-xs font-semibold rounded border ${getBadgeClass(f.classification)}`}>
                        {f.classification}
                      </span>
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-yellow-300">
                      {f.source} → {f.sink}
                    </td>
                    <td className="px-4 py-3 font-semibold text-emerald-400">
                      {(f.confidence_score * 100).toFixed(0)}%
                    </td>
                    <td className="px-4 py-3 text-cyan-400 hover:text-cyan-300 text-xs">
                      Inspect
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Finding Inspector Panel */}
          <div className="rounded-lg border border-slate-800 bg-slate-900 p-5">
            {selectedFinding ? (
              <div>
                <div className="flex items-center justify-between pb-3 border-b border-slate-800">
                  <h3 className="font-semibold text-white text-base">Finding Details</h3>
                  <span className="font-mono text-xs text-slate-400">{selectedFinding.finding_id}</span>
                </div>
                <div className="mt-4 space-y-3 text-sm">
                  <div>
                    <span className="text-xs text-slate-400">Target Endpoint</span>
                    <div className="font-mono text-xs text-white mt-0.5 bg-slate-950 p-2 rounded border border-slate-800">
                      {selectedFinding.target_url}
                    </div>
                  </div>
                  <div>
                    <span className="text-xs text-slate-400">Data-Flow Trace</span>
                    <div className="text-yellow-400 font-semibold">{selectedFinding.source} → {selectedFinding.sink}</div>
                  </div>
                  <div>
                    <span className="text-xs text-slate-400">Reachability Status</span>
                    <div className="text-cyan-400 font-mono text-xs mt-0.5">{selectedFinding.reachability}</div>
                  </div>
                  <div>
                    <span className="text-xs text-slate-400">Evidence Summary</span>
                    <p className="text-slate-300 mt-0.5">{selectedFinding.summary}</p>
                  </div>
                  <div>
                    <span className="text-xs text-slate-400">DOM Snippet</span>
                    <div className="font-mono text-xs text-cyan-300 bg-slate-950 p-2 rounded border border-slate-800 overflow-x-auto mt-0.5">
                      {selectedFinding.snippet}
                    </div>
                  </div>
                  <div>
                    <span className="text-xs text-slate-400">Transformations</span>
                    <div className="flex gap-1.5 mt-1">
                      {selectedFinding.transformations.map((t, i) => (
                        <span key={i} className="px-2 py-0.5 text-xs font-mono bg-slate-800 text-slate-300 rounded border border-slate-700">
                          {t}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            ) : (
              <div className="flex flex-col items-center justify-center h-64 text-slate-500">
                <Search className="w-8 h-8 mb-2" />
                <p className="text-sm">Select a finding from the table to inspect details.</p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Dataflow Tab */}
      {activeTab === 'dataflow' && (
        <div className="p-6 rounded-lg border border-slate-800 bg-slate-900">
          <h3 className="font-semibold text-white text-base mb-4">Source-to-Sink Data-Flow Architecture</h3>
          <p className="text-slate-400 text-sm mb-6">
            Visual trace of how untrusted browser inputs propagate through variables, transformations, and sinks.
          </p>
          <div className="flex flex-col md:flex-row items-center justify-between gap-4 p-4 rounded-lg bg-slate-950 border border-slate-800">
            <div className="text-center md:text-left">
              <span className="text-xs text-cyan-400 font-bold">1. UNTRUSTED SOURCE</span>
              <div className="text-sm font-semibold text-white mt-1">window.location.search</div>
              <div className="text-xs text-slate-400 mt-0.5">URL query parameters</div>
            </div>
            <ArrowRight className="w-5 h-5 text-slate-600 hidden md:block" />
            <div className="text-center md:text-left">
              <span className="text-xs text-yellow-400 font-bold">2. TRANSFORMATION</span>
              <div className="text-sm font-semibold text-white mt-1">DOMPurify.sanitize(input)</div>
              <div className="text-xs text-emerald-400 mt-0.5">Safe HTML transformation</div>
            </div>
            <ArrowRight className="w-5 h-5 text-slate-600 hidden md:block" />
            <div className="text-center md:text-left">
              <span className="text-xs text-red-400 font-bold">3. SECURITY SINK</span>
              <div className="text-sm font-semibold text-white mt-1">element.innerHTML = ...</div>
              <div className="text-xs text-slate-400 mt-0.5">Execution-sensitive DOM sink</div>
            </div>
          </div>
        </div>
      )}

      {/* Registries Tab */}
      {activeTab === 'registries' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="p-5 rounded-lg border border-slate-800 bg-slate-900">
            <h3 className="font-semibold text-cyan-300 text-base mb-3">Untrusted Sources (11 Registered)</h3>
            <ul className="space-y-2 text-xs text-slate-300">
              <li className="p-2 rounded bg-slate-950 border border-slate-800"><code>location.search</code> — Query parameters from URL</li>
              <li className="p-2 rounded bg-slate-950 border border-slate-800"><code>location.hash</code> — Fragment identifier from URL</li>
              <li className="p-2 rounded bg-slate-950 border border-slate-800"><code>window.name</code> — Cross-window persistent property</li>
              <li className="p-2 rounded bg-slate-950 border border-slate-800"><code>document.referrer</code> — Previous page navigation origin</li>
              <li className="p-2 rounded bg-slate-950 border border-slate-800"><code>event.data</code> — Cross-window postMessage payload</li>
            </ul>
          </div>
          <div className="p-5 rounded-lg border border-slate-800 bg-slate-900">
            <h3 className="font-semibold text-red-300 text-base mb-3">Security-Sensitive Sinks (13 Registered)</h3>
            <ul className="space-y-2 text-xs text-slate-300">
              <li className="p-2 rounded bg-slate-950 border border-slate-800"><code>element.innerHTML = ...</code> — HTML markup parsing</li>
              <li className="p-2 rounded bg-slate-950 border border-slate-800"><code>document.write(...)</code> — Direct document stream insertion</li>
              <li className="p-2 rounded bg-slate-950 border border-slate-800"><code>eval(...)</code> — Dynamic code execution sink</li>
              <li className="p-2 rounded bg-slate-950 border border-slate-800"><code>location.href = ...</code> — URL scheme & navigation sink</li>
              <li className="p-2 rounded bg-slate-950 border border-slate-800"><code>element.textContent = ...</code> — Safe text sink</li>
            </ul>
          </div>
        </div>
      )}
    </div>
  );
}
