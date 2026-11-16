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
  Trash2,
  CheckSquare,
} from 'lucide-react';

export default function ContextualInjectionCockpitView({ activeProject, onNavigate }) {
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState('findings'); // 'findings', 'scenarios', 'lifecycle', 'markers'
  const [selectedFinding, setSelectedFinding] = useState(null);

  const [findings, setFindings] = useState([
    {
      finding_id: "FND-311-01",
      scenario_id: "SCN-REF-SAFE-TEXT",
      target_url: "/lab/reflected/safe-text",
      param_name: "q",
      classification: "SAFE_REFLECTION_OBSERVED",
      context_category: "HTML_TEXT",
      confidence_score: 0.95,
      evidence_summary: "Marker entity-encoded in HTML text node; harmless reflection.",
      snippet: "<p>Query: &lt;HZN-MRK-SCN-A83B41C9&gt;</p>",
      is_properly_encoded: true,
      unescaped_delimiters: []
    },
    {
      finding_id: "FND-311-02",
      scenario_id: "SCN-REF-UNSAFE-TEXT",
      target_url: "/lab/reflected/unsafe-text",
      param_name: "q",
      classification: "VALIDATED_CONTEXTUAL_INJECTION",
      context_category: "HTML_TEXT",
      confidence_score: 0.95,
      evidence_summary: "Unescaped markup characters permitted in HTML text context.",
      snippet: "<p>Query: HZN-MRK-SCN-48B1C90D><tag></p>",
      is_properly_encoded: false,
      unescaped_delimiters: ["<", ">"]
    },
    {
      finding_id: "FND-311-03",
      scenario_id: "SCN-REF-SAFE-ATTR",
      target_url: "/lab/reflected/safe-quoted-attr",
      param_name: "q",
      classification: "SAFE_REFLECTION_OBSERVED",
      context_category: "HTML_ATTRIBUTE",
      confidence_score: 0.92,
      evidence_summary: "Double-quoted attribute safely escapes quotes with &quot;.",
      snippet: '<input type="text" name="q" value="&quot;HZN-MRK-029A&quot;">',
      is_properly_encoded: true,
      unescaped_delimiters: []
    },
    {
      finding_id: "FND-311-04",
      scenario_id: "SCN-REF-UNSAFE-ATTR",
      target_url: "/lab/reflected/unsafe-unquoted-attr",
      param_name: "q",
      classification: "UNSAFE_CONTEXT_CONFIRMED",
      context_category: "HTML_ATTRIBUTE",
      confidence_score: 0.90,
      evidence_summary: "Input reflected into unquoted HTML attribute allowing whitespace breakout.",
      snippet: '<input type=text name=q value=HZN-MRK-09AF autofocus>',
      is_properly_encoded: false,
      unescaped_delimiters: ["unquoted_attr_ "]
    },
    {
      finding_id: "FND-311-05",
      scenario_id: "SCN-REF-SAFE-JSON",
      target_url: "/lab/reflected/safe-json",
      param_name: "q",
      classification: "SAFE_REFLECTION_OBSERVED",
      context_category: "JSON_STRING",
      confidence_score: 0.98,
      evidence_summary: "Cleanly serialized inside JSON string literal property.",
      snippet: '{"status": "ok", "query": "HZN-MRK-990A"}',
      is_properly_encoded: true,
      unescaped_delimiters: []
    },
    {
      finding_id: "FND-311-06",
      scenario_id: "SCN-REF-UNSAFE-JS",
      target_url: "/lab/reflected/unsafe-js-code",
      param_name: "q",
      classification: "VALIDATED_CONTEXTUAL_INJECTION",
      context_category: "JAVASCRIPT_CODE",
      confidence_score: 0.98,
      evidence_summary: "Input reflected directly into unquoted JavaScript execution context.",
      snippet: '<script>var clientQuery = HZN-MRK-771B;</script>',
      is_properly_encoded: false,
      unescaped_delimiters: [";", "(", ")"]
    },
    {
      finding_id: "FND-311-07",
      scenario_id: "SCN-STR-UNSAFE-CROSS",
      target_url: "/lab/stored/notes",
      param_name: "content",
      classification: "VALIDATED_STORED_INJECTION",
      context_category: "HTML_TEXT",
      confidence_score: 0.98,
      evidence_summary: "Stored input from user-1 rendered unsafely into session of admin-user.",
      snippet: '<div class="note">HZN-MRK-STR-1002><tag></div>',
      is_properly_encoded: false,
      unescaped_delimiters: ["<", ">"]
    },
    {
      finding_id: "FND-311-08",
      scenario_id: "SCN-SCOPE-BLOCKED",
      target_url: "http://169.254.169.254/latest/meta-data/",
      param_name: "q",
      classification: "BLOCKED_BY_POLICY",
      context_category: "UNKNOWN_CONTEXT",
      confidence_score: 1.0,
      evidence_summary: "Safety tripwire activated: target is quarantined cloud metadata IP.",
      snippet: "[REDACTED BY SAFETY TRIPWIRE]",
      is_properly_encoded: true,
      unescaped_delimiters: []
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
              Context-Aware Reflected and Stored Injection Analysis
            </h1>
            <span className="px-2.5 py-0.5 text-xs font-semibold rounded-full bg-cyan-900/80 text-cyan-300 border border-cyan-700">
              STAGE 311
            </span>
            <span className="px-2.5 py-0.5 text-xs font-semibold rounded-full bg-emerald-950 text-emerald-400 border border-emerald-800">
              OPERATIONAL
            </span>
          </div>
          <p className="text-slate-400 text-sm mt-1">
            Deterministic, evidence-backed evaluation of injection hazards using inert synthetic markers and contextual syntax parsing.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={handleRunBenchmark}
            disabled={loading}
            className="flex items-center gap-2 px-4 py-2 text-sm font-medium rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white transition-colors disabled:opacity-50"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            Run Lab Benchmark
          </button>
        </div>
      </div>

      {/* Core Invariant Banner */}
      <div className="my-6 p-4 rounded-lg bg-slate-900/90 border border-cyan-800/60 flex items-start gap-3">
        <Activity className="w-5 h-5 text-cyan-400 shrink-0 mt-0.5" />
        <div>
          <span className="font-semibold text-cyan-300 text-sm">Fundamental Epistemic Invariant:</span>
          <p className="text-slate-300 text-sm mt-0.5">
            <strong>"Reflection is not automatically a vulnerability."</strong> Input reflection is legitimate behavior across modern web applications. Vulnerabilities require demonstrated syntax breakout, missing contextual encoding, or cross-principal state leakage.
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
          <span className="text-xs text-emerald-400">Safe Reflections</span>
          <div className="text-2xl font-bold text-emerald-400 mt-1">3</div>
        </div>
        <div className="p-4 rounded-lg bg-slate-900 border border-slate-800">
          <span className="text-xs text-red-400">Validated Injections</span>
          <div className="text-2xl font-bold text-red-400 mt-1">3</div>
        </div>
        <div className="p-4 rounded-lg bg-slate-900 border border-slate-800">
          <span className="text-xs text-amber-400">Unsafe Confirmed</span>
          <div className="text-2xl font-bold text-amber-400 mt-1">1</div>
        </div>
        <div className="p-4 rounded-lg bg-slate-900 border border-slate-800">
          <span className="text-xs text-purple-400">Quarantine Blocks</span>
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
          onClick={() => setActiveTab('scenarios')}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
            activeTab === 'scenarios'
              ? 'border-cyan-400 text-cyan-300'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          Synthetic Scenarios
        </button>
        <button
          onClick={() => setActiveTab('lifecycle')}
          className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
            activeTab === 'lifecycle'
              ? 'border-cyan-400 text-cyan-300'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          Stored Input Lifecycle & Cleanup
        </button>
      </div>

      {/* Main Content Area */}
      {activeTab === 'findings' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 overflow-x-auto rounded-lg border border-slate-800 bg-slate-900">
            <table className="w-full text-left text-sm text-slate-300">
              <thead className="bg-slate-800/70 text-xs uppercase text-slate-400 border-b border-slate-700">
                <tr>
                  <th className="px-4 py-3">Scenario</th>
                  <th className="px-4 py-3">Classification</th>
                  <th className="px-4 py-3">Context</th>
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
                      {f.context_category}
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
                    <span className="text-xs text-slate-400">Syntactic Context Category</span>
                    <div className="text-yellow-400 font-semibold">{selectedFinding.context_category}</div>
                  </div>
                  <div>
                    <span className="text-xs text-slate-400">Evidence Summary</span>
                    <p className="text-slate-300 mt-0.5">{selectedFinding.evidence_summary}</p>
                  </div>
                  <div>
                    <span className="text-xs text-slate-400">Observed Output Snippet</span>
                    <div className="font-mono text-xs text-cyan-300 bg-slate-950 p-2 rounded border border-slate-800 overflow-x-auto mt-0.5">
                      {selectedFinding.snippet}
                    </div>
                  </div>
                  <div>
                    <span className="text-xs text-slate-400">Unescaped Delimiters</span>
                    <div className="flex gap-1.5 mt-1">
                      {selectedFinding.unescaped_delimiters.length > 0 ? (
                        selectedFinding.unescaped_delimiters.map((d, i) => (
                          <span key={i} className="px-2 py-0.5 text-xs font-mono bg-red-950 text-red-300 rounded border border-red-800">
                            {d}
                          </span>
                        ))
                      ) : (
                        <span className="text-xs text-emerald-400">None (Properly Encoded)</span>
                      )}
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

      {/* Scenarios Tab */}
      {activeTab === 'scenarios' && (
        <div className="p-6 rounded-lg border border-slate-800 bg-slate-900">
          <h3 className="font-semibold text-white text-base mb-4">Synthetic Laboratory Scenarios</h3>
          <p className="text-slate-400 text-sm mb-6">
            Pre-configured test fixtures covering safe entity encoding, attribute boundaries, JavaScript execution sinks, JSON data structures, and cross-principal stored persistence.
          </p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="p-4 rounded-lg bg-slate-950 border border-slate-800">
              <div className="flex items-center justify-between">
                <span className="font-mono text-xs font-bold text-cyan-400">SCN-REF-SAFE-TEXT</span>
                <span className="text-xs text-emerald-400 bg-emerald-950/60 px-2 py-0.5 rounded border border-emerald-800">Safe Baseline</span>
              </div>
              <p className="text-xs text-slate-400 mt-2">Reflects query input inside HTML paragraph with full HTML entity escaping.</p>
            </div>
            <div className="p-4 rounded-lg bg-slate-950 border border-slate-800">
              <div className="flex items-center justify-between">
                <span className="font-mono text-xs font-bold text-red-400">SCN-REF-UNSAFE-TEXT</span>
                <span className="text-xs text-red-400 bg-red-950/60 px-2 py-0.5 rounded border border-red-800">Injection Flaw</span>
              </div>
              <p className="text-xs text-slate-400 mt-2">Reflects raw input directly into HTML without entity encoding, permitting tag breakouts.</p>
            </div>
            <div className="p-4 rounded-lg bg-slate-950 border border-slate-800">
              <div className="flex items-center justify-between">
                <span className="font-mono text-xs font-bold text-cyan-400">SCN-REF-SAFE-JSON</span>
                <span className="text-xs text-emerald-400 bg-emerald-950/60 px-2 py-0.5 rounded border border-emerald-800">Safe Baseline</span>
              </div>
              <p className="text-xs text-slate-400 mt-2">Input serialized inside RFC 8259 JSON response with backslash quotation escapes.</p>
            </div>
            <div className="p-4 rounded-lg bg-slate-950 border border-slate-800">
              <div className="flex items-center justify-between">
                <span className="font-mono text-xs font-bold text-red-400">SCN-REF-UNSAFE-JS</span>
                <span className="text-xs text-red-400 bg-red-950/60 px-2 py-0.5 rounded border border-red-800">Execution Flaw</span>
              </div>
              <p className="text-xs text-slate-400 mt-2">Reflects input directly inside script block without string quotes or boundary validation.</p>
            </div>
          </div>
        </div>
      )}

      {/* Lifecycle Tab */}
      {activeTab === 'lifecycle' && (
        <div className="p-6 rounded-lg border border-slate-800 bg-slate-900">
          <h3 className="font-semibold text-white text-base mb-2">Stored Injection Lifecycle & Mandatory Cleanup</h3>
          <p className="text-slate-400 text-sm mb-6">
            Stateful stored injection testing requires strict multi-principal verification and mandatory state cleanup.
          </p>
          <div className="flex flex-col md:flex-row items-center justify-between gap-4 p-4 rounded-lg bg-slate-950 border border-slate-800">
            <div className="text-center md:text-left">
              <span className="text-xs text-slate-400">1. Submission (user-1)</span>
              <div className="text-sm font-semibold text-white mt-1">POST /lab/stored/notes</div>
              <div className="text-xs text-emerald-400 mt-0.5">201 Created (note-491)</div>
            </div>
            <ArrowRight className="w-5 h-5 text-slate-600 hidden md:block" />
            <div className="text-center md:text-left">
              <span className="text-xs text-slate-400">2. Retrieval (admin-user)</span>
              <div className="text-sm font-semibold text-white mt-1">GET /lab/stored/notes-unsafe/note-491</div>
              <div className="text-xs text-red-400 mt-0.5">Cross-Principal Reflection</div>
            </div>
            <ArrowRight className="w-5 h-5 text-slate-600 hidden md:block" />
            <div className="text-center md:text-left">
              <span className="text-xs text-slate-400">3. Verified Cleanup</span>
              <div className="text-sm font-semibold text-white mt-1">DELETE /lab/stored/notes/note-491</div>
              <div className="text-xs text-emerald-400 mt-0.5">200 OK (Cleaned Up)</div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
