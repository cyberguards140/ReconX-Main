import React, { useState } from 'react';
import {
  ShieldAlert,
  ShieldCheck,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Clock,
  ExternalLink,
  Layers,
  FileText,
  Activity,
  ArrowRight,
  Hash,
  Database,
  Lock,
  RotateCcw,
  Sparkles,
  ChevronRight,
  GitFork,
  Copy,
  Check,
  Send,
  HelpCircle,
  Eye,
  Terminal
} from 'lucide-react';
import { transitionFindingState, validateFinding } from '../api/findings';

/**
 * FindingDetailWorkspace - Authoritative Unified Finding Detail & Lifecycle Control (Stage 368)
 *
 * Provides deep inspection across vulnerability descriptions, separate severity/confidence ratings,
 * cryptographic evidence provenance, correlation topology, and validated lifecycle state changes.
 */
export default function FindingDetailWorkspace({
  finding,
  onFindingUpdated = null,
  onOpenInvestigation = null,
  onClose = null,
}) {
  const [activeTab, setActiveTab] = useState('overview'); // overview, evidence, relationships, history, lifecycle
  const [copiedField, setCopiedField] = useState(null);

  // Transition form state
  const [targetState, setTargetState] = useState('');
  const [transitionReason, setTransitionReason] = useState('');
  const [transitioning, setTransitioning] = useState(false);
  const [transitionError, setTransitionError] = useState(null);
  const [transitionSuccess, setTransitionSuccess] = useState(null);

  // Validation execution state
  const [validating, setValidating] = useState(false);
  const [validationError, setValidationError] = useState(null);
  const [validationSuccess, setValidationSuccess] = useState(null);

  if (!finding) {
    return (
      <div className="p-8 text-center text-gray-500 bg-gray-950 border border-gray-800 rounded-lg">
        <ShieldAlert size={36} className="mx-auto text-gray-700 mb-2" />
        <p className="text-sm font-medium">Select a finding to inspect its intelligence profile and evidence provenance.</p>
      </div>
    );
  }

  const findingId = finding.finding_id || finding.id || 'HZN-FINDING';

  const copyToClipboard = (text, fieldName) => {
    navigator.clipboard.writeText(text);
    setCopiedField(fieldName);
    setTimeout(() => setCopiedField(null), 2000);
  };

  const handleExecuteTransition = async (e) => {
    e.preventDefault();
    if (!targetState || !transitionReason.trim()) {
      setTransitionError('Both a target state and a descriptive rationale are required.');
      return;
    }
    setTransitioning(true);
    setTransitionError(null);
    setTransitionSuccess(null);
    try {
      await transitionFindingState(findingId, {
        toState: targetState,
        reason: transitionReason.trim(),
        actor: 'analyst',
      });
      setTransitionSuccess(`State successfully transitioned to ${targetState}.`);
      setTransitionReason('');
      setTargetState('');
      if (onFindingUpdated) onFindingUpdated();
    } catch (err) {
      setTransitionError(err.message || 'Failed to update lifecycle state.');
    } finally {
      setTransitioning(false);
    }
  };

  const handleTriggerValidation = async () => {
    setValidating(true);
    setValidationError(null);
    setValidationSuccess(null);
    try {
      await validateFinding(findingId, 'safe_replay');
      setValidationSuccess('Controlled offline validation executed successfully.');
      if (onFindingUpdated) onFindingUpdated();
    } catch (err) {
      setValidationError(err.message || 'Validation request failed.');
    } finally {
      setValidating(false);
    }
  };

  // Severity style helper
  const getSeverityBadge = (sev) => {
    switch (sev) {
      case 'CRITICAL':
        return 'bg-purple-950 text-purple-300 border-purple-800';
      case 'HIGH':
        return 'bg-red-950 text-red-300 border-red-800';
      case 'MEDIUM':
        return 'bg-amber-950 text-amber-300 border-amber-800';
      case 'LOW':
        return 'bg-blue-950 text-blue-300 border-blue-800';
      default:
        return 'bg-gray-850 text-gray-400 border-gray-700';
    }
  };

  // Lifecycle state style helper
  const getLifecycleBadge = (state) => {
    switch (state) {
      case 'CONFIRMED':
      case 'VALIDATED':
        return 'bg-emerald-950 text-emerald-300 border-emerald-800';
      case 'RESOLVED':
        return 'bg-cyan-950 text-cyan-300 border-cyan-800';
      case 'CANDIDATE':
      case 'UNDER_REVIEW':
        return 'bg-amber-950 text-amber-300 border-amber-800';
      case 'FALSE_POSITIVE':
        return 'bg-rose-950 text-rose-300 border-rose-800';
      case 'ACCEPTED_RISK':
        return 'bg-indigo-950 text-indigo-300 border-indigo-800';
      case 'REOPENED':
        return 'bg-orange-950 text-orange-300 border-orange-800';
      default:
        return 'bg-gray-800 text-gray-300 border-gray-700';
    }
  };

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-lg overflow-hidden flex flex-col h-full text-xs">
      {/* Workspace Header */}
      <div className="p-4 bg-gray-950/80 border-b border-gray-800">
        <div className="flex items-start justify-between gap-4">
          <div className="space-y-1 min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <span className="font-mono text-[11px] text-cyan-400 font-bold bg-cyan-950/60 px-2 py-0.5 rounded border border-cyan-800">
                {findingId}
              </span>
              <button
                type="button"
                onClick={() => copyToClipboard(findingId, 'finding_id')}
                className="text-gray-500 hover:text-gray-300 transition-colors"
                title="Copy Finding ID"
              >
                {copiedField === 'finding_id' ? <Check size={12} className="text-emerald-400" /> : <Copy size={12} />}
              </button>

              <span className={`px-2 py-0.5 rounded border font-semibold text-[10px] ${getSeverityBadge(finding.severity)}`}>
                {finding.severity}
              </span>

              <span className={`px-2 py-0.5 rounded border font-semibold text-[10px] ${getLifecycleBadge(finding.lifecycle_status)}`}>
                {finding.lifecycle_status}
              </span>

              <span className="px-2 py-0.5 rounded border border-yellow-800/80 bg-yellow-950/40 text-yellow-300 text-[10px]">
                Confidence: {Math.round(finding.confidence_score * 100)}% ({finding.confidence_level})
              </span>

              {finding.duplicate_group_id && (
                <span className="px-2 py-0.5 rounded border border-purple-800/60 bg-purple-950/30 text-purple-300 text-[10px] flex items-center gap-1">
                  <GitFork size={10} /> Clustered: {finding.source_observation_count} obs
                </span>
              )}
            </div>

            <h3 className="text-sm font-semibold text-gray-100 truncate mt-1">
              {finding.title}
            </h3>

            <div className="flex items-center gap-2 text-gray-400 text-[11px]">
              <span className="font-mono text-gray-300">{finding.affected_asset}</span>
              {finding.affected_endpoint && (
                <>
                  <span className="text-gray-600">/</span>
                  <span className="font-mono text-cyan-300 truncate">{finding.affected_endpoint}</span>
                </>
              )}
              {finding.parameter && (
                <span className="bg-gray-800 text-yellow-300 px-1.5 py-0.5 rounded font-mono text-[10px]">
                  param: {finding.parameter}
                </span>
              )}
            </div>
          </div>

          <div className="flex items-center gap-2 flex-shrink-0">
            {onOpenInvestigation && (
              <button
                type="button"
                onClick={() => onOpenInvestigation(finding)}
                className="px-2.5 py-1 bg-cyan-900/60 hover:bg-cyan-800 text-cyan-200 border border-cyan-700 rounded text-xs flex items-center gap-1.5 transition-colors"
              >
                <Terminal size={12} />
                <span>Investigate</span>
              </button>
            )}
            {onClose && (
              <button
                type="button"
                onClick={onClose}
                className="text-gray-500 hover:text-gray-300 px-1.5 py-1"
              >
                ✕
              </button>
            )}
          </div>
        </div>

        {/* Tab Navigation */}
        <div className="flex items-center gap-1 mt-4 border-b border-gray-800/80 -mb-4 pt-1">
          {[
            { id: 'overview', label: 'Overview & Analysis', icon: FileText },
            { id: 'evidence', label: `Evidence (${finding.evidence_refs?.length || 0})`, icon: Database },
            { id: 'relationships', label: `Correlations (${finding.relationships?.length || 0})`, icon: GitFork },
            { id: 'history', label: `Timeline (${finding.history?.length || 0})`, icon: Clock },
            { id: 'lifecycle', label: 'Lifecycle Actions', icon: Activity },
          ].map((tab) => {
            const Icon = tab.icon;
            const active = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => setActiveTab(tab.id)}
                className={`flex items-center gap-1.5 px-3 py-1.5 font-medium border-b-2 text-xs transition-colors ${
                  active
                    ? 'border-cyan-500 text-cyan-400 bg-gray-900'
                    : 'border-transparent text-gray-400 hover:text-gray-200'
                }`}
              >
                <Icon size={13} />
                <span>{tab.label}</span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Tab Content Body */}
      <div className="p-4 flex-1 overflow-y-auto space-y-4">
        {/* TAB 1: OVERVIEW & ANALYSIS */}
        {activeTab === 'overview' && (
          <div className="space-y-4">
            {/* Executive Summary */}
            <div className="p-3 bg-gray-950 border border-gray-800 rounded">
              <h4 className="text-[11px] font-semibold text-gray-300 uppercase tracking-wide mb-1">Summary</h4>
              <p className="text-gray-300 leading-relaxed">{finding.summary}</p>
            </div>

            {/* Technical Description */}
            {finding.description && (
              <div className="p-3 bg-gray-950 border border-gray-800 rounded">
                <h4 className="text-[11px] font-semibold text-gray-300 uppercase tracking-wide mb-1">Technical Assessment</h4>
                <p className="text-gray-300 leading-relaxed font-sans">{finding.description}</p>
              </div>
            )}

            {/* Classification & Metadata Grid */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              <div className="p-2.5 bg-gray-950 border border-gray-800 rounded">
                <span className="text-[10px] text-gray-500 uppercase block">Category</span>
                <span className="font-semibold text-gray-200 font-mono text-xs">{finding.category}</span>
              </div>
              <div className="p-2.5 bg-gray-950 border border-gray-800 rounded">
                <span className="text-[10px] text-gray-500 uppercase block">Specific Flaw</span>
                <span className="font-semibold text-gray-200 font-mono text-xs">{finding.finding_type}</span>
              </div>
              <div className="p-2.5 bg-gray-950 border border-gray-800 rounded">
                <span className="text-[10px] text-gray-500 uppercase block">CWE Classification</span>
                <span className="font-semibold text-cyan-300 font-mono text-xs">{finding.cwe_id || 'Unassigned'}</span>
              </div>
              <div className="p-2.5 bg-gray-950 border border-gray-800 rounded">
                <span className="text-[10px] text-gray-500 uppercase block">CVSS Base Score</span>
                <span className="font-semibold text-red-300 font-mono text-xs">{finding.cvss_score ? finding.cvss_score.toFixed(1) : 'N/A'}</span>
              </div>
            </div>

            {/* Confidence vs Severity Decoupling Note */}
            <div className="p-3 bg-gray-950/60 border border-gray-800/80 rounded flex items-start gap-3">
              <HelpCircle size={16} className="text-yellow-400 flex-shrink-0 mt-0.5" />
              <div className="space-y-0.5">
                <span className="font-semibold text-gray-200">Decoupled Severity & Confidence</span>
                <p className="text-gray-400 text-[11px] leading-relaxed">
                  Severity reflects potential vulnerability impact ({finding.severity}). Confidence ({Math.round(finding.confidence_score * 100)}%) is derived from analytical evidence ({finding.confidence_source}). Classifications reflect empirical evidence rather than scanner presence.
                </p>
              </div>
            </div>

            {/* Remediation Guidance */}
            {finding.remediation_guidance && (
              <div className="p-3 bg-emerald-950/20 border border-emerald-900/40 rounded">
                <h4 className="text-[11px] font-semibold text-emerald-400 uppercase tracking-wide mb-1">Recommended Remediation</h4>
                <p className="text-gray-300 text-xs leading-relaxed">{finding.remediation_guidance}</p>
              </div>
            )}
          </div>
        )}

        {/* TAB 2: EVIDENCE & PROVENANCE */}
        {activeTab === 'evidence' && (
          <div className="space-y-3">
            <div className="flex items-center justify-between pb-2 border-b border-gray-800">
              <span className="text-gray-400">Cryptographically Verifiable Artifacts</span>
              <span className="text-[11px] text-cyan-400 font-mono">
                {finding.evidence_refs?.length || 0} Records Attached
              </span>
            </div>

            {finding.evidence_refs && finding.evidence_refs.length > 0 ? (
              <div className="space-y-2">
                {finding.evidence_refs.map((ev, idx) => (
                  <div key={idx} className="p-3 bg-gray-950 border border-gray-800 rounded space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-gray-300 flex items-center gap-1.5">
                        <Database size={12} className="text-blue-400" /> Evidence Reference #{idx + 1}
                      </span>
                      <button
                        type="button"
                        onClick={() => copyToClipboard(ev, `ev_${idx}`)}
                        className="text-gray-500 hover:text-gray-300 text-[10px] flex items-center gap-1"
                      >
                        {copiedField === `ev_${idx}` ? <Check size={11} className="text-emerald-400" /> : <Copy size={11} />}
                        <span>Copy Hash</span>
                      </button>
                    </div>
                    <div className="font-mono text-[11px] text-cyan-300 bg-gray-900 p-1.5 rounded break-all border border-gray-800">
                      {ev}
                    </div>
                    <span className="text-[10px] text-gray-500 block">
                      Provenance Origin: {finding.source_capability} (Operation: {finding.source_operation_id || 'direct_ingest'})
                    </span>
                  </div>
                ))}
              </div>
            ) : (
              <div className="p-6 text-center text-gray-500 bg-gray-950 border border-gray-800 rounded">
                No external evidence records currently linked to this finding.
              </div>
            )}
          </div>
        )}

        {/* TAB 3: RELATIONSHIPS & CORRELATION */}
        {activeTab === 'relationships' && (
          <div className="space-y-3">
            <div className="flex items-center justify-between pb-2 border-b border-gray-800">
              <span className="text-gray-400">Semantic Finding Topology</span>
              <span className="text-[11px] text-purple-400 font-mono">
                {finding.relationships?.length || 0} Relationships
              </span>
            </div>

            {finding.relationships && finding.relationships.length > 0 ? (
              <div className="space-y-2">
                {finding.relationships.map((rel) => (
                  <div key={rel.relationship_id} className="p-3 bg-gray-950 border border-gray-800 rounded space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="px-2 py-0.5 rounded font-mono text-[10px] font-semibold bg-purple-950 text-purple-300 border border-purple-800">
                        {rel.relationship_type}
                      </span>
                      <span className={`text-[10px] px-1.5 py-0.5 rounded ${rel.is_hypothesis ? 'bg-amber-950/60 text-amber-300 border border-amber-800' : 'bg-emerald-950/60 text-emerald-300 border border-emerald-800'}`}>
                        {rel.is_hypothesis ? 'Correlation Hypothesis' : 'Empirical Observation'}
                      </span>
                    </div>

                    <div className="flex items-center gap-2 text-xs text-gray-300 font-mono">
                      <span>{rel.source_finding_id}</span>
                      <ArrowRight size={12} className="text-gray-600" />
                      <span>{rel.target_finding_id}</span>
                    </div>

                    <p className="text-gray-400 text-xs">{rel.rationale}</p>
                  </div>
                ))}
              </div>
            ) : (
              <div className="p-6 text-center text-gray-500 bg-gray-950 border border-gray-800 rounded">
                No semantic correlation relationships detected with other findings.
              </div>
            )}
          </div>
        )}

        {/* TAB 4: HISTORY & AUDIT TIMELINE */}
        {activeTab === 'history' && (
          <div className="space-y-3">
            <div className="flex items-center justify-between pb-2 border-b border-gray-800">
              <span className="text-gray-400">State Transition Audit Stream</span>
              <span className="text-[11px] text-gray-500">
                First seen: {finding.first_observed_at?.slice(0, 19).replace('T', ' ')}
              </span>
            </div>

            {finding.history && finding.history.length > 0 ? (
              <div className="space-y-2">
                {finding.history.map((tr) => (
                  <div key={tr.transition_id} className="p-3 bg-gray-950 border border-gray-800 rounded space-y-1.5">
                    <div className="flex items-center justify-between text-[11px]">
                      <div className="flex items-center gap-1.5">
                        <span className={`px-1.5 py-0.2 rounded font-mono text-[10px] ${getLifecycleBadge(tr.from_state)}`}>
                          {tr.from_state}
                        </span>
                        <ArrowRight size={10} className="text-gray-600" />
                        <span className={`px-1.5 py-0.2 rounded font-mono text-[10px] ${getLifecycleBadge(tr.to_state)}`}>
                          {tr.to_state}
                        </span>
                      </div>
                      <span className="text-gray-500 font-mono text-[10px]">
                        {tr.timestamp?.slice(11, 19)} by {tr.actor}
                      </span>
                    </div>

                    <p className="text-gray-300 text-xs italic">"{tr.reason}"</p>
                  </div>
                ))}
              </div>
            ) : (
              <div className="p-6 text-center text-gray-500 bg-gray-950 border border-gray-800 rounded">
                No state transitions recorded since initial discovery.
              </div>
            )}
          </div>
        )}

        {/* TAB 5: LIFECYCLE ACTIONS & VALIDATION */}
        {activeTab === 'lifecycle' && (
          <div className="space-y-4">
            {/* Validation Launcher Card */}
            <div className="p-3 bg-gray-950 border border-gray-800 rounded space-y-2">
              <div className="flex items-center justify-between">
                <div>
                  <h4 className="text-xs font-semibold text-gray-200">Controlled Vulnerability Validation</h4>
                  <p className="text-[11px] text-gray-400">
                    Triggers authoritative offline replay verification via <span className="font-mono text-cyan-400">CAP-VULN-VALIDATION-CORE</span>.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={handleTriggerValidation}
                  disabled={validating}
                  className="px-3 py-1.5 bg-emerald-900/60 hover:bg-emerald-800 text-emerald-200 border border-emerald-700 rounded text-xs flex items-center gap-1.5 transition-colors disabled:opacity-50"
                >
                  <ShieldCheck size={14} />
                  <span>{validating ? 'Validating...' : 'Validate Finding'}</span>
                </button>
              </div>

              {validationSuccess && (
                <div className="p-2 bg-emerald-950/60 border border-emerald-800 rounded text-emerald-300 text-xs flex items-center gap-2">
                  <CheckCircle2 size={13} /> {validationSuccess}
                </div>
              )}
              {validationError && (
                <div className="p-2 bg-rose-950/60 border border-rose-800 rounded text-rose-300 text-xs flex items-center gap-2">
                  <XCircle size={13} /> {validationError}
                </div>
              )}
            </div>

            {/* Lifecycle Transition Form */}
            <form onSubmit={handleExecuteTransition} className="p-4 bg-gray-950 border border-gray-800 rounded space-y-3">
              <h4 className="text-xs font-semibold text-gray-200">Request Lifecycle State Transition</h4>
              <p className="text-[11px] text-gray-400">
                All transitions require explicit analyst rationale and are preserved in the permanent audit ledger.
              </p>

              <div className="space-y-1">
                <label className="text-[11px] text-gray-400 font-medium">Target State</label>
                <select
                  value={targetState}
                  onChange={(e) => setTargetState(e.target.value)}
                  className="w-full bg-gray-900 border border-gray-700 rounded px-2.5 py-1.5 text-xs text-gray-200 focus:outline-none focus:border-cyan-500"
                >
                  <option value="">Select Target State...</option>
                  <option value="UNDER_REVIEW">UNDER_REVIEW - Active Investigation</option>
                  <option value="VALIDATED">VALIDATED - Passed Empirical Validation</option>
                  <option value="CONFIRMED">CONFIRMED - Verified Flaw (High Proof)</option>
                  <option value="FALSE_POSITIVE">FALSE_POSITIVE - Non-Issue (Requires Justification)</option>
                  <option value="ACCEPTED_RISK">ACCEPTED_RISK - Business Risk Acceptance</option>
                  <option value="RESOLVED">RESOLVED - Verified Fixed / Absent</option>
                  <option value="REOPENED">REOPENED - Resurfaced Finding</option>
                </select>
              </div>

              <div className="space-y-1">
                <label className="text-[11px] text-gray-400 font-medium">Mandatory Justification / Rationale</label>
                <textarea
                  rows={3}
                  value={transitionReason}
                  onChange={(e) => setTransitionReason(e.target.value)}
                  placeholder="Explain why this transition is warranted by evidence..."
                  className="w-full bg-gray-900 border border-gray-700 rounded p-2 text-xs text-gray-200 focus:outline-none focus:border-cyan-500"
                />
              </div>

              {transitionSuccess && (
                <div className="p-2 bg-emerald-950/60 border border-emerald-800 rounded text-emerald-300 text-xs flex items-center gap-2">
                  <CheckCircle2 size={13} /> {transitionSuccess}
                </div>
              )}
              {transitionError && (
                <div className="p-2 bg-rose-950/60 border border-rose-800 rounded text-rose-300 text-xs flex items-center gap-2">
                  <XCircle size={13} /> {transitionError}
                </div>
              )}

              <div className="flex justify-end pt-1">
                <button
                  type="submit"
                  disabled={transitioning || !targetState || !transitionReason.trim()}
                  className="px-4 py-1.5 bg-cyan-700 hover:bg-cyan-600 disabled:opacity-50 text-white rounded text-xs font-semibold flex items-center gap-1.5 transition-colors"
                >
                  <Send size={12} />
                  <span>{transitioning ? 'Recording...' : 'Execute Transition'}</span>
                </button>
              </div>
            </form>
          </div>
        )}
      </div>
    </div>
  );
}
