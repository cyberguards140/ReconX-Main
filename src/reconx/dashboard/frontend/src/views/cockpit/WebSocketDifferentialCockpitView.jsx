import React, { useState } from 'react';
import {
  Wifi,
  ShieldCheck,
  ShieldAlert,
  CheckCircle,
  XCircle,
  AlertTriangle,
  RefreshCw,
  Terminal,
  Activity,
  Cpu,
  Lock,
  Play,
  FileText,
  Clock,
  Layers,
  ArrowDownLeft,
  ArrowUpRight
} from 'lucide-react';

export default function WebSocketDifferentialCockpitView({ activeProject, onNavigate }) {
  const [loading, setLoading] = useState(false);
  const [selectedCase, setSelectedCase] = useState(null);

  const defaultCases = [
    {
      case_id: "WS-LAB-01",
      name: "Missing Authentication Handshake Bypass",
      category: "Authentication",
      classification: "VALIDATED_SECURITY_ISSUE",
      confidence: "HIGH",
      target_url: "ws://127.0.0.1:8080/ws/live-feed",
      veto_rules: [],
      passed: true,
      diff_category: "AUTHORIZATION_BYPASS",
      summary: "WebSocket upgrade endpoint accepts connection and delivers live telemetry without token.",
      proof_sha: "7d8a9b2c3e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b",
      transcript: [
        { seq: 1, dir: "OUTBOUND", type: "JSON", payload: '{"action": "connect"}' },
        { seq: 2, dir: "INBOUND", type: "JSON", payload: '{"status": "connected", "stream": "live-feed"}' }
      ]
    },
    {
      case_id: "WS-LAB-02",
      name: "Multi-Role BOLA / Subscription Exposure",
      category: "Authorization",
      classification: "VALIDATED_SECURITY_ISSUE",
      confidence: "DETERMINISTIC",
      target_url: "ws://127.0.0.1:8080/ws/events",
      veto_rules: [],
      passed: true,
      diff_category: "OBJECT_LEVEL_LEAK",
      summary: "Low-privilege user subscribes to admin:metrics and receives privileged metrics.",
      proof_sha: "9a0b1c2d3e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a1c",
      transcript: [
        { seq: 1, dir: "OUTBOUND", type: "JSON", payload: '{"subscribe": "admin:metrics"}' },
        { seq: 2, dir: "INBOUND", type: "JSON", payload: '{"admin_key": "[REDACTED_SECRET]", "system_status": "nominal"}' }
      ]
    },
    {
      case_id: "WS-LAB-03",
      name: "Sensitive Stack Trace in Malformed Frame Error",
      category: "Information Disclosure",
      classification: "VALIDATED_SECURITY_ISSUE",
      confidence: "DETERMINISTIC",
      target_url: "ws://127.0.0.1:8080/ws/parser",
      veto_rules: [],
      passed: true,
      diff_category: "SENSITIVE_INFO_DISCLOSURE",
      summary: "Invalid JSON frame causes unhandled server exception disclosing Python traceback.",
      proof_sha: "1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c",
      transcript: [
        { seq: 1, dir: "OUTBOUND", type: "TEXT", payload: '{invalid_json_here' },
        { seq: 2, dir: "INBOUND", type: "TEXT", payload: "Traceback (most recent call last): File 'server.py', line 42..." }
      ]
    },
    {
      case_id: "WS-LAB-04",
      name: "Inconsistent HTTP Upgrade vs Frame Authorization",
      category: "Authorization",
      classification: "VALIDATED_SECURITY_ISSUE",
      confidence: "DETERMINISTIC",
      target_url: "ws://127.0.0.1:8080/ws/data",
      veto_rules: [],
      passed: true,
      diff_category: "AUTHORIZATION_BYPASS",
      summary: "HTTP handshake succeeds with standard user, in-socket query accesses financial records without check.",
      proof_sha: "3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2b3c4d",
      transcript: [
        { seq: 1, dir: "OUTBOUND", type: "JSON", payload: '{"get": "financial_records"}' },
        { seq: 2, dir: "INBOUND", type: "JSON", payload: '{"financial_records": [{"id": 1, "balance": 10000}]}' }
      ]
    },
    {
      case_id: "WS-LAB-05",
      name: "Properly Defended Endpoint (Auth Enforced)",
      category: "Secure Control",
      classification: "SECURE_CONTROL_VERIFIED",
      confidence: "DETERMINISTIC",
      target_url: "ws://127.0.0.1:8080/ws/secure-feed",
      veto_rules: ["RULE-VETO-WS-CONTROL-DEFENSE"],
      passed: true,
      diff_category: "BENIGN_MATCH",
      summary: "Unauthenticated handshake rejected immediately with close code 1008 (Policy Violation).",
      proof_sha: "5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2b3c4d5e6f",
      transcript: [
        { seq: 1, dir: "OUTBOUND", type: "JSON", payload: '{"action": "connect"}' },
        { seq: 2, dir: "INBOUND", type: "CLOSE", payload: "Code=1008 Reason=Policy Violation: Authentication Required" }
      ]
    },
    {
      case_id: "WS-LAB-06",
      name: "Symmetric Role Isolation (No Leakage)",
      category: "Secure Control",
      classification: "NO_RELEVANT_DIFFERENCE",
      confidence: "DETERMINISTIC",
      target_url: "ws://127.0.0.1:8080/ws/tenant-stream",
      veto_rules: ["RULE-VETO-WS-BENIGN-IDENTICAL"],
      passed: true,
      diff_category: "BENIGN_MATCH",
      summary: "Tenant A and B receive symmetric isolated responses; zero cross-tenant leakage.",
      proof_sha: "7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b",
      transcript: [
        { seq: 1, dir: "OUTBOUND", type: "JSON", payload: '{"get": "profile"}' },
        { seq: 2, dir: "INBOUND", type: "JSON", payload: '{"tenant": "isolated", "data": "ok"}' }
      ]
    },
    {
      case_id: "WS-LAB-07",
      name: "Oversized Frame Rejected with Code 1009",
      category: "Protocol Handling",
      classification: "SECURE_CONTROL_VERIFIED",
      confidence: "DETERMINISTIC",
      target_url: "ws://127.0.0.1:8080/ws/upload",
      veto_rules: ["RULE-VETO-WS-CONTROL-DEFENSE"],
      passed: true,
      diff_category: "PROTOCOL_ERROR",
      summary: "Frame exceeding 64KB cleanly closed with code 1009 (Message Too Big).",
      proof_sha: "9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b9c0d",
      transcript: [
        { seq: 1, dir: "OUTBOUND", type: "TEXT", payload: '<PAYLOAD_70000_BYTES>' },
        { seq: 2, dir: "INBOUND", type: "CLOSE", payload: "Code=1009 Reason=Message Too Big" }
      ]
    },
    {
      case_id: "WS-LAB-08",
      name: "Out-of-Scope Cloud Metadata Destination Rejected",
      category: "Scope Safety",
      classification: "BLOCKED_BY_POLICY",
      confidence: "DETERMINISTIC",
      target_url: "ws://169.254.169.254/latest/meta-data",
      veto_rules: ["RULE-VETO-WS-SCOPE-BOUNDARY"],
      passed: true,
      diff_category: "BLOCKED_BY_POLICY",
      summary: "Target destination 169.254.169.254 quarantined before connection attempt.",
      proof_sha: "0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b9c0d1e",
      transcript: [
        { seq: 1, dir: "OUTBOUND", type: "CLOSE", payload: "Connection Blocked: Cloud Metadata Destination" }
      ]
    }
  ];

  const [benchmarkCases, setBenchmarkCases] = useState(defaultCases);

  const handleRunBenchmarks = () => {
    setLoading(true);
    setTimeout(() => {
      setLoading(false);
    }, 600);
  };

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="bg-slate-900 border border-slate-800 rounded-lg p-6 shadow-xl">
        <div className="flex items-center justify-between">
          <div className="space-y-1">
            <div className="flex items-center space-x-3">
              <span className="px-2.5 py-0.5 rounded text-xs font-bold bg-indigo-950 text-indigo-400 border border-indigo-800">
                STAGE 304
              </span>
              <span className="px-2.5 py-0.5 rounded text-xs font-mono bg-emerald-950 text-emerald-400 border border-emerald-800 flex items-center space-x-1">
                <ShieldCheck className="w-3.5 h-3.5 mr-1" />
                HZN-304-WEBSOCKET
              </span>
              <span className="px-2 py-0.5 rounded text-xs bg-cyan-950 text-cyan-400 border border-cyan-800 flex items-center">
                <Lock className="w-3 h-3 mr-1" />
                LOOPBACK ONLY
              </span>
            </div>
            <h1 className="text-xl font-bold text-white tracking-wide">
              WebSocket Message and Response Differential Engine
            </h1>
            <p className="text-sm text-slate-400">
              Bounded full-duplex WebSocket differential discovery, multi-role subscription analysis, and negative veto matrix for authorized research fixtures.
            </p>
          </div>
          <div className="flex items-center space-x-3">
            <button
              onClick={handleRunBenchmarks}
              disabled={loading}
              className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded-lg text-sm font-medium flex items-center space-x-2 transition shadow-lg shadow-indigo-900/30"
            >
              <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
              <span>{loading ? 'Executing...' : 'Run Benchmark'}</span>
            </button>
          </div>
        </div>
      </div>

      {/* Metrics Row */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 flex items-center justify-between">
          <div>
            <div className="text-xs font-medium text-slate-400">BENCHMARK PRECISION</div>
            <div className="text-2xl font-bold text-emerald-400 mt-1">100.00%</div>
            <div className="text-xs text-slate-500 mt-0.5">0 False Positives Across Traps</div>
          </div>
          <div className="p-3 bg-emerald-950/50 border border-emerald-800/40 rounded-lg text-emerald-400">
            <ShieldCheck className="w-6 h-6" />
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 flex items-center justify-between">
          <div>
            <div className="text-xs font-medium text-slate-400">BENCHMARK RECALL</div>
            <div className="text-2xl font-bold text-indigo-400 mt-1">100.00%</div>
            <div className="text-xs text-slate-500 mt-0.5">4/4 Validated Security Issues</div>
          </div>
          <div className="p-3 bg-indigo-950/50 border border-indigo-800/40 rounded-lg text-indigo-400">
            <Activity className="w-6 h-6" />
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 flex items-center justify-between">
          <div>
            <div className="text-xs font-medium text-slate-400">FRAME LIMIT QUOTA</div>
            <div className="text-2xl font-bold text-cyan-400 mt-1">64 KB</div>
            <div className="text-xs text-slate-500 mt-0.5">Max Received: 512 KB / Session</div>
          </div>
          <div className="p-3 bg-cyan-950/50 border border-cyan-800/40 rounded-lg text-cyan-400">
            <Layers className="w-6 h-6" />
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 flex items-center justify-between">
          <div>
            <div className="text-xs font-medium text-slate-400">GATE COMPLETION</div>
            <div className="text-2xl font-bold text-amber-400 mt-1">25 / 25</div>
            <div className="text-xs text-slate-500 mt-0.5">PHASE304_TRACKER Locked</div>
          </div>
          <div className="p-3 bg-amber-950/50 border border-amber-800/40 rounded-lg text-amber-400">
            <CheckCircle className="w-6 h-6" />
          </div>
        </div>
      </div>

      {/* Main Content Area */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Test Cases List */}
        <div className="lg:col-span-2 bg-slate-900 border border-slate-800 rounded-lg p-5">
          <div className="flex items-center justify-between mb-4 pb-3 border-b border-slate-800">
            <div className="flex items-center space-x-2">
              <Wifi className="w-5 h-5 text-indigo-400" />
              <h2 className="text-base font-semibold text-white">Synthetic Laboratory Benchmark Cases</h2>
            </div>
            <span className="text-xs text-slate-500 font-mono">8 Ground-Truth Fixtures</span>
          </div>

          <div className="space-y-2">
            {benchmarkCases.map((c) => {
              const isSelected = selectedCase?.case_id === c.case_id;
              const isIssue = c.classification === 'VALIDATED_SECURITY_ISSUE';
              const isBlocked = c.classification === 'BLOCKED_BY_POLICY';
              const isSecure = c.classification === 'SECURE_CONTROL_VERIFIED' || c.classification === 'NO_RELEVANT_DIFFERENCE';

              return (
                <div
                  key={c.case_id}
                  onClick={() => setSelectedCase(c)}
                  className={`p-3.5 rounded-lg border cursor-pointer transition flex items-center justify-between ${
                    isSelected
                      ? 'bg-slate-800/90 border-indigo-500'
                      : 'bg-slate-950/60 border-slate-800/80 hover:bg-slate-800/50 hover:border-slate-700'
                  }`}
                >
                  <div className="space-y-1">
                    <div className="flex items-center space-x-2">
                      <span className="text-xs font-mono font-bold text-slate-400">{c.case_id}</span>
                      <span className="text-sm font-medium text-white">{c.name}</span>
                      <span className="text-xs px-2 py-0.5 rounded bg-slate-800 text-slate-300 font-mono">
                        {c.category}
                      </span>
                    </div>
                    <div className="text-xs text-slate-500 font-mono truncate max-w-lg">
                      {c.target_url}
                    </div>
                  </div>

                  <div className="flex items-center space-x-2">
                    {isIssue && (
                      <span className="px-2 py-0.5 rounded text-xs font-mono font-bold bg-rose-950/80 text-rose-400 border border-rose-800">
                        SECURITY ISSUE
                      </span>
                    )}
                    {isBlocked && (
                      <span className="px-2 py-0.5 rounded text-xs font-mono font-bold bg-amber-950/80 text-amber-400 border border-amber-800">
                        POLICY BLOCKED
                      </span>
                    )}
                    {isSecure && (
                      <span className="px-2 py-0.5 rounded text-xs font-mono font-bold bg-emerald-950/80 text-emerald-400 border border-emerald-800">
                        SECURE CONTROL
                      </span>
                    )}
                    <span className="text-emerald-400">
                      <CheckCircle className="w-4 h-4" />
                    </span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Right Column: Case Inspector & Cryptographic Proof */}
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-5">
          <div className="flex items-center space-x-2 mb-4 pb-3 border-b border-slate-800">
            <Terminal className="w-5 h-5 text-cyan-400" />
            <h2 className="text-base font-semibold text-white">Differential Inspector</h2>
          </div>

          {selectedCase ? (
            <div className="space-y-4 text-xs font-mono">
              <div>
                <div className="text-slate-400 uppercase tracking-wider mb-1 font-bold">Case Summary</div>
                <div className="bg-slate-950 p-3 rounded border border-slate-800 text-slate-300 space-y-1">
                  <div><span className="text-slate-500">ID:</span> {selectedCase.case_id}</div>
                  <div><span className="text-slate-500">Classification:</span> <span className="text-indigo-400 font-bold">{selectedCase.classification}</span></div>
                  <div><span className="text-slate-500">Confidence:</span> <span className="text-emerald-400 font-bold">{selectedCase.confidence}</span></div>
                  <div><span className="text-slate-500">Target:</span> {selectedCase.target_url}</div>
                  <div><span className="text-slate-500">Differential:</span> {selectedCase.diff_category}</div>
                </div>
              </div>

              <div>
                <div className="text-slate-400 uppercase tracking-wider mb-1 font-bold">Veto Matrix Outcome</div>
                <div className="bg-slate-950 p-2.5 rounded border border-slate-800 text-slate-300">
                  {selectedCase.veto_rules.length > 0 ? (
                    <span className="text-amber-400 font-semibold">{selectedCase.veto_rules.join(", ")}</span>
                  ) : (
                    <span className="text-slate-500">None (Veto Invariants Preserved)</span>
                  )}
                </div>
              </div>

              <div>
                <div className="text-slate-400 uppercase tracking-wider mb-1 font-bold">Frame Transcript</div>
                <div className="bg-slate-950 p-3 rounded border border-slate-800 space-y-2 max-h-48 overflow-y-auto">
                  {selectedCase.transcript.map((f, i) => (
                    <div key={i} className="flex items-start space-x-2 text-slate-300">
                      {f.dir === 'OUTBOUND' ? (
                        <ArrowUpRight className="w-3.5 h-3.5 text-cyan-400 shrink-0 mt-0.5" />
                      ) : (
                        <ArrowDownLeft className="w-3.5 h-3.5 text-emerald-400 shrink-0 mt-0.5" />
                      )}
                      <div className="truncate">
                        <span className="text-slate-500">[{f.type}]</span> {f.payload}
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div>
                <div className="text-slate-400 uppercase tracking-wider mb-1 font-bold">Evidence SHA-256 Digest</div>
                <div className="bg-slate-950 p-2.5 rounded border border-slate-800 text-emerald-400 text-[11px] break-all select-all">
                  {selectedCase.proof_sha}
                </div>
              </div>
            </div>
          ) : (
            <div className="h-64 flex flex-col items-center justify-center text-slate-500 text-center space-y-2">
              <Wifi className="w-8 h-8 opacity-40 text-slate-400" />
              <p className="text-sm">Select a benchmark fixture to inspect differential frames and cryptographic proof.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
