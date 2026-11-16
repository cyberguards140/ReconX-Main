import React, { useState, useEffect } from 'react';
import {
  Activity,
  AlertCircle,
  AlertTriangle,
  Award,
  Bot,
  BrainCircuit,
  CheckCircle,
  ChevronRight,
  Clock,
  Cpu,
  Database,
  Eye,
  FileSearch,
  FileText,
  Fingerprint,
  HelpCircle,
  Info,
  Layers,
  Lock,
  MessageSquare,
  Network,
  Play,
  RefreshCw,
  Search,
  Send,
  Server,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Tag,
  Terminal,
  ThumbsDown,
  ThumbsUp,
  Zap,
} from 'lucide-react';

export default function AIResearchCockpitView({ targetId = 'default' }) {
  const [activeTab, setActiveTab] = useState('ask');
  const [query, setQuery] = useState('');
  const [selectedTarget, setSelectedTarget] = useState(targetId || 'default');
  const [scopeType, setScopeType] = useState('TARGET');
  const [scopeId, setScopeId] = useState('');
  const [researchMode, setResearchMode] = useState('GENERAL_RESEARCH');
  const [loading, setLoading] = useState(false);
  const [currentResponse, setCurrentResponse] = useState(null);
  const [suggestions, setSuggestions] = useState([]);
  const [history, setHistory] = useState([]);
  const [providers, setProviders] = useState([]);
  const [metrics, setMetrics] = useState(null);
  const [selectedCitation, setSelectedCitation] = useState(null);
  const [feedbackSuccess, setFeedbackSuccess] = useState('');
  const [errorMsg, setErrorMsg] = useState('');

  const EXAMPLE_QUERIES = [
    'Explain the unresolved findings and their supporting evidence.',
    'What information and empirical evidence is missing across the scope?',
    'Why is finding F-1 still unverified?',
    'Analyze research gaps and recommend prioritized next steps.',
    'What has changed between historical research points?',
  ];

  const fetchData = async () => {
    try {
      const [suggRes, histRes, provRes, metRes] = await Promise.all([
        fetch(`/api/v1/ai/suggestions?target_id=${selectedTarget}`).then((r) => (r.ok ? r.json() : [])),
        fetch(`/api/v1/ai/history?target_id=${selectedTarget}`).then((r) => (r.ok ? r.json() : [])),
        fetch('/api/v1/ai/providers').then((r) => (r.ok ? r.json() : [])),
        fetch('/api/v1/ai/metrics').then((r) => (r.ok ? r.json() : null)),
      ]);
      setSuggestions(suggRes || []);
      setHistory(histRes || []);
      setProviders(provRes || []);
      setMetrics(metRes);
    } catch (err) {
      console.error('Failed to load AI research state:', err);
    }
  };

  useEffect(() => {
    fetchData();
  }, [selectedTarget]);

  const handleAsk = async (customQuery) => {
    const q = customQuery || query;
    if (!q.trim()) return;

    setLoading(true);
    setErrorMsg('');
    try {
      const res = await fetch('/api/v1/ai/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          target_id: selectedTarget,
          query: q,
          scope_type: scopeType,
          scope_id: scopeId || undefined,
        }),
      });

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || `HTTP ${res.status}`);
      }

      const data = await res.json();
      setCurrentResponse(data);
      setActiveTab('answer');
      fetchData();
    } catch (err) {
      setErrorMsg(err.message || 'Inquiry failed');
    } finally {
      setLoading(false);
    }
  };

  const handleReview = async (rating) => {
    if (!currentResponse) return;
    try {
      const res = await fetch(`/api/v1/ai/responses/${currentResponse.response_id}/review`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          target_id: selectedTarget,
          rating,
          reviewer: 'operator',
        }),
      });
      if (res.ok) {
        setFeedbackSuccess(`Feedback recorded: ${rating}`);
        setTimeout(() => setFeedbackSuccess(''), 3000);
      }
    } catch (err) {
      console.error('Feedback error:', err);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center space-x-3 mb-1">
            <BrainCircuit className="h-6 w-6 text-cyan-400" />
            <h2 className="text-xl font-bold text-white tracking-wide">
              AI Security Research Assistant
            </h2>
            <span className="px-2.5 py-0.5 text-xs font-semibold rounded-full bg-cyan-900/60 text-cyan-300 border border-cyan-700/50">
              Phase 171 Foundation
            </span>
            <span className="px-2.5 py-0.5 text-xs font-semibold rounded-full bg-emerald-950/60 text-emerald-300 border border-emerald-700/50 flex items-center space-x-1">
              <Lock className="h-3 w-3 inline mr-1" />
              Local-First
            </span>
          </div>
          <p className="text-slate-400 text-sm">
            Grounded security research reasoning strictly separated from execution, authorization, and finding verification.
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <div className="flex items-center space-x-2 bg-slate-950 px-3 py-1.5 rounded-lg border border-slate-800">
            <span className="text-xs text-slate-500">Target:</span>
            <input
              type="text"
              value={selectedTarget}
              onChange={(e) => setSelectedTarget(e.target.value)}
              className="bg-transparent text-xs text-slate-200 font-mono focus:outline-none w-28"
            />
          </div>

          <button
            onClick={fetchData}
            className="flex items-center space-x-1.5 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-medium rounded-lg transition border border-slate-700"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            <span>Sync</span>
          </button>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex space-x-1 border-b border-slate-800 pb-1">
        {[
          { id: 'ask', label: 'Ask Assistant', icon: MessageSquare },
          { id: 'answer', label: 'Current Answer', icon: Sparkles, badge: currentResponse ? 'Ready' : null },
          { id: 'suggestions', label: 'Research Suggestions', icon: Bot, count: suggestions.length },
          { id: 'context', label: 'Context Inspector', icon: Eye },
          { id: 'history', label: 'Inquiry History', icon: Clock, count: history.length },
          { id: 'settings', label: 'Providers & Telemetry', icon: Cpu },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center space-x-2 px-4 py-2 text-sm font-medium rounded-t-lg transition border-b-2 ${
                isActive
                  ? 'border-cyan-500 text-cyan-400 bg-slate-800/40'
                  : 'border-transparent text-slate-400 hover:text-slate-200 hover:bg-slate-800/20'
              }`}
            >
              <Icon className="h-4 w-4" />
              <span>{tab.label}</span>
              {tab.count !== undefined && (
                <span className="ml-1.5 px-1.5 py-0.5 text-xs rounded-full bg-slate-800 text-slate-300">
                  {tab.count}
                </span>
              )}
              {tab.badge && (
                <span className="ml-1.5 px-1.5 py-0.5 text-xs rounded-full bg-cyan-950 text-cyan-400 border border-cyan-800">
                  {tab.badge}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {errorMsg && (
        <div className="p-4 bg-red-950/40 border border-red-800/60 rounded-lg flex items-center space-x-3 text-red-300 text-sm">
          <AlertCircle className="h-5 w-5 text-red-400 flex-shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {feedbackSuccess && (
        <div className="p-3 bg-emerald-950/40 border border-emerald-800/60 rounded-lg flex items-center space-x-3 text-emerald-300 text-sm">
          <CheckCircle className="h-4 w-4 text-emerald-400 flex-shrink-0" />
          <span>{feedbackSuccess}</span>
        </div>
      )}

      {/* Tab 1: Ask Assistant */}
      {activeTab === 'ask' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 space-y-4">
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 space-y-4">
              <label className="block text-sm font-semibold text-slate-200">
                Submit Research Question
              </label>
              <div className="relative">
                <textarea
                  rows={4}
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="Ask about findings, observations, endpoints, evidence, or research gaps..."
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg p-3 text-slate-100 placeholder-slate-500 focus:outline-none focus:border-cyan-500 text-sm"
                />
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
                <div className="flex items-center space-x-3">
                  <div>
                    <label className="block text-xs text-slate-500 mb-1">Scope</label>
                    <select
                      value={scopeType}
                      onChange={(e) => setScopeType(e.target.value)}
                      className="bg-slate-950 border border-slate-800 text-slate-300 text-xs rounded-lg px-2.5 py-1.5 focus:outline-none focus:border-cyan-500"
                    >
                      <option value="TARGET">Entire Target</option>
                      <option value="FINDING">Specific Finding</option>
                      <option value="ENDPOINT">Specific Endpoint</option>
                      <option value="RESEARCH_GAP">Research Gap</option>
                    </select>
                  </div>

                  {scopeType !== 'TARGET' && (
                    <div>
                      <label className="block text-xs text-slate-500 mb-1">Scope Ref / ID</label>
                      <input
                        type="text"
                        placeholder="e.g. finding:F-1"
                        value={scopeId}
                        onChange={(e) => setScopeId(e.target.value)}
                        className="bg-slate-950 border border-slate-800 text-slate-300 text-xs rounded-lg px-2.5 py-1.5 focus:outline-none focus:border-cyan-500 w-32 font-mono"
                      />
                    </div>
                  )}
                </div>

                <button
                  onClick={() => handleAsk()}
                  disabled={loading || !query.trim()}
                  className="flex items-center space-x-2 px-5 py-2.5 bg-cyan-600 hover:bg-cyan-500 disabled:bg-slate-800 disabled:text-slate-600 text-white text-sm font-medium rounded-lg transition shadow-md"
                >
                  {loading ? (
                    <>
                      <RefreshCw className="h-4 w-4 animate-spin" />
                      <span>Reasoning...</span>
                    </>
                  ) : (
                    <>
                      <Send className="h-4 w-4" />
                      <span>Ask Horizon AI</span>
                    </>
                  )}
                </button>
              </div>
            </div>

            {/* Example Queries */}
            <div className="bg-slate-900/60 border border-slate-800/80 rounded-xl p-5 space-y-3">
              <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
                Quick Inquiries
              </span>
              <div className="space-y-2">
                {EXAMPLE_QUERIES.map((eq, idx) => (
                  <button
                    key={idx}
                    onClick={() => {
                      setQuery(eq);
                      handleAsk(eq);
                    }}
                    className="w-full text-left text-xs text-slate-300 hover:text-cyan-300 hover:bg-slate-800/60 p-2.5 rounded-lg transition flex items-center justify-between border border-transparent hover:border-slate-700"
                  >
                    <span>{eq}</span>
                    <ChevronRight className="h-3.5 w-3.5 text-slate-500" />
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Epistemic Axioms Guardrail Card */}
          <div className="space-y-4">
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4 text-xs">
              <div className="flex items-center space-x-2 text-cyan-400 font-semibold uppercase tracking-wider text-xs border-b border-slate-800 pb-2">
                <ShieldCheck className="h-4 w-4" />
                <span>Epistemic Guardrails</span>
              </div>
              <ul className="space-y-2.5 text-slate-300">
                <li className="flex items-start space-x-2">
                  <span className="text-cyan-400 font-mono">•</span>
                  <span><strong>AI Output ≠ Evidence</strong>: Responses are interpretations, never empirical artifacts.</span>
                </li>
                <li className="flex items-start space-x-2">
                  <span className="text-cyan-400 font-mono">•</span>
                  <span><strong>AI Hypothesis ≠ Finding</strong>: Untested predictions cannot create findings.</span>
                </li>
                <li className="flex items-start space-x-2">
                  <span className="text-cyan-400 font-mono">•</span>
                  <span><strong>AI Suggestion ≠ Execution</strong>: Suggestions require explicit researcher approval.</span>
                </li>
                <li className="flex items-start space-x-2">
                  <span className="text-cyan-400 font-mono">•</span>
                  <span><strong>Target Data Is Untrusted</strong>: Scanner outputs & HTTP responses are isolated from prompt instructions.</span>
                </li>
              </ul>
            </div>
          </div>
        </div>
      )}

      {/* Tab 2: Answer & Grounded Insights */}
      {activeTab === 'answer' && (
        <div className="space-y-6">
          {!currentResponse ? (
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-12 text-center text-slate-400">
              <Sparkles className="h-10 w-10 mx-auto mb-3 text-slate-600" />
              <p className="text-sm">No inquiry submitted yet. Use the Ask tab to generate grounded research analysis.</p>
            </div>
          ) : (
            <div className="space-y-6">
              {/* Answer Card */}
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 space-y-6 shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-4">
                  <div className="flex items-center space-x-3">
                    <span className="px-2.5 py-1 text-xs font-semibold rounded bg-cyan-950 text-cyan-300 border border-cyan-800">
                      Model: {currentResponse.model}
                    </span>
                    <span className="px-2.5 py-1 text-xs font-semibold rounded bg-slate-800 text-slate-300">
                      Latency: {currentResponse.duration_ms.toFixed(1)}ms
                    </span>
                    <span className="px-2.5 py-1 text-xs font-semibold rounded bg-emerald-950 text-emerald-300 border border-emerald-800 flex items-center space-x-1">
                      <CheckCircle className="h-3 w-3 inline mr-1" />
                      {currentResponse.validation_state}
                    </span>
                  </div>

                  <div className="flex items-center space-x-2">
                    <span className="text-xs text-slate-400 mr-1">Feedback:</span>
                    <button
                      onClick={() => handleReview('USEFUL')}
                      className="p-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded hover:text-emerald-400 transition"
                      title="Mark Useful"
                    >
                      <ThumbsUp className="h-4 w-4" />
                    </button>
                    <button
                      onClick={() => handleReview('INCORRECT')}
                      className="p-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded hover:text-red-400 transition"
                      title="Mark Incorrect"
                    >
                      <ThumbsDown className="h-4 w-4" />
                    </button>
                  </div>
                </div>

                {/* Summary Section */}
                <div className="space-y-2">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                    Executive Summary
                  </h3>
                  <div className="p-4 bg-slate-950 border border-slate-800 rounded-lg text-slate-100 text-sm leading-relaxed">
                    {currentResponse.structured_output.summary}
                  </div>
                </div>

                {/* Detailed Analysis */}
                {currentResponse.structured_output.details && (
                  <div className="space-y-2">
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                      Evidence-Grounded Details
                    </h3>
                    <div className="p-4 bg-slate-950 border border-slate-800 rounded-lg text-slate-300 text-sm whitespace-pre-line leading-relaxed">
                      {currentResponse.structured_output.details}
                    </div>
                  </div>
                )}

                {/* Claims & Citations Table */}
                {currentResponse.structured_output.claims.length > 0 && (
                  <div className="space-y-3">
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center space-x-2">
                      <FileSearch className="h-4 w-4 text-cyan-400" />
                      <span>Factual Claims & Traceable Citations</span>
                    </h3>
                    <div className="space-y-2">
                      {currentResponse.structured_output.claims.map((claim, idx) => (
                        <div key={idx} className="p-3 bg-slate-950/70 border border-slate-800/80 rounded-lg flex items-start justify-between gap-4 text-xs">
                          <span className="text-slate-200">{claim.text}</span>
                          <div className="flex items-center space-x-1.5 flex-shrink-0">
                            {claim.source_refs.map((ref, rIdx) => (
                              <button
                                key={rIdx}
                                onClick={() => setSelectedCitation(ref)}
                                className="px-2 py-0.5 bg-cyan-950 hover:bg-cyan-900 text-cyan-300 border border-cyan-800 rounded font-mono transition"
                              >
                                [{ref}]
                              </button>
                            ))}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Uncertainties Section */}
                {currentResponse.structured_output.uncertainties.length > 0 && (
                  <div className="p-3.5 bg-amber-950/30 border border-amber-800/50 rounded-lg space-y-1.5 text-xs">
                    <div className="flex items-center space-x-2 text-amber-400 font-semibold uppercase tracking-wide">
                      <AlertTriangle className="h-4 w-4" />
                      <span>Explicit Uncertainties</span>
                    </div>
                    <ul className="list-disc list-inside text-amber-200/90 space-y-1">
                      {currentResponse.structured_output.uncertainties.map((u, idx) => (
                        <li key={idx}>{u}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Tab 3: Research Suggestions */}
      {activeTab === 'suggestions' && (
        <div className="space-y-4">
          <div className="p-3.5 bg-slate-900 border border-slate-800 rounded-lg flex items-center justify-between text-xs text-slate-400">
            <span>Proposed candidate actions require explicit researcher approval before scheduling or execution.</span>
            <span className="font-semibold text-cyan-400">Requires Review: 100%</span>
          </div>

          {suggestions.length === 0 ? (
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-10 text-center text-slate-500 text-sm">
              No pending research suggestions recorded.
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {suggestions.map((sugg, idx) => (
                <div key={idx} className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="px-2 py-0.5 text-xs font-mono font-semibold rounded bg-cyan-950 text-cyan-300 border border-cyan-800">
                      {sugg.suggestion_id}
                    </span>
                    <span className="text-xs px-2 py-0.5 rounded bg-amber-950 text-amber-400 border border-amber-800">
                      Confidence: {sugg.confidence}
                    </span>
                  </div>

                  <h4 className="text-sm font-bold text-slate-200">{sugg.objective}</h4>
                  <p className="text-xs text-slate-400">{sugg.reason}</p>

                  <div className="text-xs space-y-1 pt-2 border-t border-slate-800/80 text-slate-400">
                    <div><strong>Capability:</strong> {sugg.suggested_capability}</div>
                    <div><strong>Affected:</strong> {sugg.affected_entities.join(', ') || 'N/A'}</div>
                  </div>

                  <div className="pt-2 flex items-center space-x-2">
                    <button className="flex-1 py-1.5 bg-cyan-700 hover:bg-cyan-600 text-white rounded text-xs font-medium transition">
                      Accept to Plan
                    </button>
                    <button className="py-1.5 px-3 bg-slate-800 hover:bg-slate-700 text-slate-400 rounded text-xs transition">
                      Dismiss
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab 4: Context Inspector */}
      {activeTab === 'context' && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 space-y-4">
          <h3 className="text-sm font-semibold text-slate-200 flex items-center space-x-2">
            <Eye className="h-4 w-4 text-cyan-400" />
            <span>Context Manifest Inspector ("Why did AI say this?")</span>
          </h3>

          {currentResponse ? (
            <div className="space-y-4 text-xs">
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg">
                  <div className="text-slate-500 mb-1">Manifest ID</div>
                  <div className="font-mono text-cyan-400 truncate">{currentResponse.response_id}</div>
                </div>
                <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg">
                  <div className="text-slate-500 mb-1">Prompt Policy</div>
                  <div className="text-slate-200">v1.0.0 (Strict Separation)</div>
                </div>
                <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg">
                  <div className="text-slate-500 mb-1">Tokens (In / Out)</div>
                  <div className="text-slate-200 font-mono">
                    {currentResponse.tokens_used.input} / {currentResponse.tokens_used.output}
                  </div>
                </div>
                <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg">
                  <div className="text-slate-500 mb-1">Validation State</div>
                  <div className="text-emerald-400 font-semibold">{currentResponse.validation_state}</div>
                </div>
              </div>

              <div>
                <span className="block text-slate-400 font-semibold mb-2">Raw Generation JSON Payload:</span>
                <pre className="p-4 bg-slate-950 border border-slate-800 rounded-lg text-slate-300 font-mono text-xs overflow-x-auto max-h-80">
                  {currentResponse.raw_output}
                </pre>
              </div>
            </div>
          ) : (
            <p className="text-slate-500 text-xs">No active response loaded to inspect.</p>
          )}
        </div>
      )}

      {/* Tab 5: Inquiry History */}
      {activeTab === 'history' && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden">
          <div className="px-6 py-4 border-b border-slate-800 font-semibold text-sm text-slate-200">
            Historical Inquiries for Target '{selectedTarget}'
          </div>
          {history.length === 0 ? (
            <div className="p-8 text-center text-slate-500 text-xs">No inquiry history found.</div>
          ) : (
            <div className="divide-y divide-slate-800">
              {history.map((h, idx) => (
                <div key={idx} className="p-4 hover:bg-slate-800/40 transition flex items-center justify-between text-xs">
                  <div className="space-y-1">
                    <div className="font-semibold text-slate-200">{h.structured_output.summary}</div>
                    <div className="text-slate-500 font-mono">{h.response_id} | {new Date(h.created_at).toLocaleString()}</div>
                  </div>
                  <div className="flex items-center space-x-3">
                    <span className="px-2 py-0.5 bg-slate-800 text-slate-300 rounded font-mono">
                      {h.duration_ms.toFixed(1)}ms
                    </span>
                    <button
                      onClick={() => {
                        setCurrentResponse(h);
                        setActiveTab('answer');
                      }}
                      className="px-2.5 py-1 bg-cyan-900/60 hover:bg-cyan-800 text-cyan-300 rounded transition"
                    >
                      View
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab 6: Providers & Telemetry */}
      {activeTab === 'settings' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {providers.map((p, idx) => (
              <div key={idx} className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-sm text-slate-200">{p.provider_id}</span>
                  <span className={`px-2 py-0.5 text-xs rounded font-semibold ${
                    p.healthy ? 'bg-emerald-950 text-emerald-400 border border-emerald-800' : 'bg-red-950 text-red-400 border border-red-800'
                  }`}>
                    {p.healthy ? 'ONLINE' : 'OFFLINE'}
                  </span>
                </div>
                <div className="text-xs text-slate-400 space-y-1 font-mono">
                  <div>Type: {p.provider_type}</div>
                  <div>Model: {p.model}</div>
                  <div>Endpoint: {p.endpoint}</div>
                  <div>Local Only: {p.local_only ? 'YES' : 'NO'}</div>
                </div>
              </div>
            ))}
          </div>

          {metrics && (
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 space-y-4">
              <h3 className="text-sm font-semibold text-slate-200 flex items-center space-x-2">
                <Activity className="h-4 w-4 text-cyan-400" />
                <span>Resource & Token Telemetry</span>
              </h3>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-xs">
                <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg">
                  <div className="text-slate-500 mb-1">Total Inquiries</div>
                  <div className="text-lg font-bold text-slate-100">{metrics.requests_count}</div>
                </div>
                <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg">
                  <div className="text-slate-500 mb-1">Cache Hits</div>
                  <div className="text-lg font-bold text-emerald-400">{metrics.cache_hits}</div>
                </div>
                <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg">
                  <div className="text-slate-500 mb-1">Tokens Consumed</div>
                  <div className="text-lg font-bold text-cyan-400">{metrics.total_tokens}</div>
                </div>
                <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg">
                  <div className="text-slate-500 mb-1">Avg Latency</div>
                  <div className="text-lg font-bold text-slate-100">{metrics.average_duration_ms}ms</div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
