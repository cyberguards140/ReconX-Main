import React, { useState } from 'react';
import {
  FolderSearch,
  Shield,
  ShieldAlert,
  FileText,
  Clock,
  Bug,
  Database,
  Terminal,
  Key,
  Link,
  Unlink,
  CheckCircle,
  AlertTriangle,
  Lightbulb,
  Send,
  Download,
  Copy,
  ChevronRight,
  PlusCircle,
  Archive,
  RefreshCw,
  GitBranch,
} from 'lucide-react';
import {
  transitionInvestigation,
  linkEntity,
  unlinkEntity,
  addInvestigationNote,
  recordConclusion,
  generateInvestigationReport,
} from '../api/investigations';
import InvestigationTimelineCockpit from './InvestigationTimelineCockpit';
import EvidenceIntelligenceCockpit from './EvidenceIntelligenceCockpit';
import ResearchKnowledgeGraphCockpit from './ResearchKnowledgeGraphCockpit';
import VulnerabilityTriageCockpit from './VulnerabilityTriageCockpit';
import ResearchWorkflowPlanCockpit from './ResearchWorkflowPlanCockpit';

const STATUS_COLORS = {
  OPEN: '#3b82f6',
  IN_PROGRESS: '#f59e0b',
  PAUSED: '#eab308',
  AWAITING_VALIDATION: '#8b5cf6',
  CONCLUDED: '#10b981',
  ARCHIVED: '#64748b',
};

const OUTCOME_COLORS = {
  VULNERABILITY_CONFIRMED: '#ef4444',
  VULNERABILITY_REFUTED: '#10b981',
  INCONCLUSIVE: '#f59e0b',
  DEFENSE_VERIFIED: '#3b82f6',
  RISK_ACCEPTED: '#8b5cf6',
};

export default function InvestigationDetailWorkspace({
  investigation,
  onUpdate,
  onNavigateToEntity,
}) {
  const [activeTab, setActiveTab] = useState('overview'); // overview, entities, notes, conclusions, timeline, report
  const [transitionStatus, setTransitionStatus] = useState('');
  const [transitionRationale, setTransitionRationale] = useState('');
  const [showTransitionModal, setShowTransitionModal] = useState(false);

  // New Note State
  const [noteTitle, setNoteTitle] = useState('');
  const [noteContent, setNoteContent] = useState('');

  // New Conclusion State
  const [concTitle, setConcTitle] = useState('');
  const [concSummary, setConcSummary] = useState('');
  const [concOutcome, setConcOutcome] = useState('INCONCLUSIVE');

  // New Link State
  const [showLinkModal, setShowLinkModal] = useState(false);
  const [linkType, setLinkType] = useState('ASSET');
  const [linkId, setLinkId] = useState('');
  const [linkLabel, setLinkLabel] = useState('');
  const [linkRationale, setLinkRationale] = useState('');

  // Report State
  const [generatedReport, setGeneratedReport] = useState(null);
  const [reportLoading, setReportLoading] = useState(false);
  const [actionError, setActionError] = useState(null);
  const [actionSuccess, setActionSuccess] = useState(null);

  if (!investigation) {
    return (
      <div style={{ padding: '32px', textAlign: 'center', color: '#64748b' }}>
        Select an investigation to view its workspace.
      </div>
    );
  }

  const handleTransition = async (e) => {
    e.preventDefault();
    if (!transitionStatus || !transitionRationale.trim()) return;
    try {
      setActionError(null);
      await transitionInvestigation(investigation.investigation_id, transitionStatus, transitionRationale);
      setShowTransitionModal(false);
      setTransitionRationale('');
      setTransitionStatus('');
      setActionSuccess(`Lifecycle state updated to ${transitionStatus}`);
      if (onUpdate) onUpdate();
    } catch (err) {
      setActionError(err.message || 'Transition failed');
    }
  };

  const handleAddNote = async (e) => {
    e.preventDefault();
    if (!noteContent.trim()) return;
    try {
      setActionError(null);
      await addInvestigationNote(investigation.investigation_id, {
        content: noteContent,
        title: noteTitle || 'Research Note',
      });
      setNoteContent('');
      setNoteTitle('');
      setActionSuccess('Research note recorded.');
      if (onUpdate) onUpdate();
    } catch (err) {
      setActionError(err.message || 'Failed to add note');
    }
  };

  const handleRecordConclusion = async (e) => {
    e.preventDefault();
    if (!concTitle.trim() || !concSummary.trim()) return;
    try {
      setActionError(null);
      await recordConclusion(investigation.investigation_id, {
        title: concTitle,
        summary: concSummary,
        outcome: concOutcome,
      });
      setConcTitle('');
      setConcSummary('');
      setActionSuccess('Conclusion successfully recorded.');
      if (onUpdate) onUpdate();
    } catch (err) {
      setActionError(err.message || 'Failed to record conclusion');
    }
  };

  const handleAddLink = async (e) => {
    e.preventDefault();
    if (!linkId.trim()) return;
    try {
      setActionError(null);
      await linkEntity(investigation.investigation_id, {
        entityType: linkType,
        entityId: linkId.trim(),
        displayLabel: linkLabel.trim() || linkId.trim(),
        rationale: linkRationale.trim() || 'Relevant to investigation scope.',
      });
      setShowLinkModal(false);
      setLinkId('');
      setLinkLabel('');
      setLinkRationale('');
      setActionSuccess('Entity linked to workspace.');
      if (onUpdate) onUpdate();
    } catch (err) {
      setActionError(err.message || 'Failed to link entity');
    }
  };

  const handleUnlink = async (linkTargetId) => {
    try {
      setActionError(null);
      await unlinkEntity(investigation.investigation_id, linkTargetId);
      setActionSuccess('Entity unlinked from workspace.');
      if (onUpdate) onUpdate();
    } catch (err) {
      setActionError(err.message || 'Failed to unlink entity');
    }
  };

  const handleGenerateReport = async () => {
    setReportLoading(true);
    setActionError(null);
    try {
      const rep = await generateInvestigationReport(investigation.investigation_id, 'markdown');
      setGeneratedReport(rep.markdown);
      setActiveTab('report');
      if (onUpdate) onUpdate();
    } catch (err) {
      setActionError(err.message || 'Failed to generate report');
    } finally {
      setReportLoading(false);
    }
  };

  const statusColor = STATUS_COLORS[investigation.status] || '#94a3b8';

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', overflow: 'hidden' }}>
      {/* Workspace Header */}
      <div style={{
        padding: '16px 20px',
        borderBottom: '1px solid rgba(255, 255, 255, 0.08)',
        background: 'rgba(15, 23, 42, 0.4)',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'flex-start',
        gap: '16px',
        flexShrink: 0,
      }}>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '6px' }}>
            <span style={{
              fontSize: '0.75rem',
              fontWeight: 700,
              padding: '2px 8px',
              borderRadius: '12px',
              background: `${statusColor}22`,
              color: statusColor,
              border: `1px solid ${statusColor}55`,
            }}>
              {investigation.status}
            </span>
            <span style={{ fontSize: '0.8rem', color: '#94a3b8' }}>{investigation.investigation_id}</span>
            {investigation.scope_reference && (
              <span style={{
                fontSize: '0.75rem',
                color: '#38bdf8',
                background: 'rgba(56, 189, 248, 0.1)',
                padding: '2px 6px',
                borderRadius: '4px',
              }}>
                Scope: {investigation.scope_reference}
              </span>
            )}
          </div>
          <h2 style={{ fontSize: '1.25rem', fontWeight: 600, margin: '0 0 6px 0', color: '#f8fafc' }}>
            {investigation.title}
          </h2>
          <div style={{
            fontSize: '0.85rem',
            color: '#cbd5e1',
            background: 'rgba(0, 0, 0, 0.2)',
            padding: '8px 12px',
            borderRadius: '6px',
            borderLeft: '3px solid #3b82f6',
          }}>
            <strong>Question:</strong> {investigation.question}
          </div>
        </div>

        {/* Action Controls */}
        <div style={{ display: 'flex', gap: '8px', flexShrink: 0 }}>
          <button
            className="btn btn-secondary btn-sm"
            onClick={() => setShowLinkModal(true)}
            title="Link Asset, Finding, or Operation"
          >
            <PlusCircle size={14} /> Link Entity
          </button>
          <button
            className="btn btn-secondary btn-sm"
            onClick={() => setShowTransitionModal(true)}
            title="Update Lifecycle State"
          >
            <Shield size={14} /> Status
          </button>
          <button
            className="btn btn-primary btn-sm"
            onClick={handleGenerateReport}
            disabled={reportLoading}
          >
            <FileText size={14} /> {reportLoading ? 'Generating...' : 'Report'}
          </button>
        </div>
      </div>

      {/* Notifications */}
      {actionError && (
        <div style={{ padding: '8px 16px', background: 'rgba(239, 68, 68, 0.15)', color: '#f87171', fontSize: '0.8rem' }}>
          {actionError}
        </div>
      )}
      {actionSuccess && (
        <div style={{ padding: '8px 16px', background: 'rgba(16, 185, 129, 0.15)', color: '#34d399', fontSize: '0.8rem' }}>
          {actionSuccess}
        </div>
      )}

      {/* Navigation Tabs */}
      <div style={{
        display: 'flex',
        borderBottom: '1px solid rgba(255, 255, 255, 0.08)',
        background: 'rgba(0, 0, 0, 0.15)',
        padding: '0 16px',
        flexShrink: 0,
      }}>
        {[
          { id: 'overview', label: 'Overview', icon: FolderSearch },
          {
            id: 'entities',
            label: `Linked Entities (${(investigation.linked_assets?.length || 0) + (investigation.linked_findings?.length || 0) + (investigation.linked_operations?.length || 0)})`,
            icon: Link,
          },
          { id: 'notes', label: `Notes (${investigation.notes?.length || 0})`, icon: FileText },
          { id: 'conclusions', label: `Conclusions (${investigation.conclusions?.length || 0})`, icon: CheckCircle },
          { id: 'timeline', label: `History (${investigation.history?.length || 0})`, icon: Clock },
          { id: 'evidence', label: 'Evidence & Integrity', icon: Shield },
          { id: 'knowledge_graph', label: 'Knowledge Graph', icon: Database },
          { id: 'triage_queue', label: 'Triage Queue', icon: ShieldAlert },
          { id: 'workflow_plans', label: 'Workflow Plans', icon: GitBranch },
          { id: 'report', label: 'Report', icon: Download },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '10px 14px',
                background: 'transparent',
                border: 'none',
                borderBottom: isActive ? '2px solid #3b82f6' : '2px solid transparent',
                color: isActive ? '#60a5fa' : '#94a3b8',
                fontSize: '0.8rem',
                fontWeight: isActive ? 600 : 400,
                cursor: 'pointer',
              }}
            >
              <Icon size={14} />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* Tab Panels */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '16px' }}>
        {/* OVERVIEW TAB */}
        {activeTab === 'overview' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            {investigation.description && (
              <div className="glass-panel" style={{ padding: '14px' }}>
                <h4 style={{ margin: '0 0 6px 0', fontSize: '0.9rem', color: '#94a3b8' }}>Context & Hypotheses</h4>
                <p style={{ margin: 0, fontSize: '0.85rem', color: '#e2e8f0', lineHeight: 1.5 }}>
                  {investigation.description}
                </p>
              </div>
            )}

            {/* Context-Aware Recommendations */}
            <div className="glass-panel" style={{ padding: '14px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '12px' }}>
                <Lightbulb size={16} color="#f59e0b" />
                <h4 style={{ margin: 0, fontSize: '0.9rem', color: '#f8fafc' }}>Context-Aware Next Actions</h4>
              </div>
              {(!investigation.recommendations || investigation.recommendations.length === 0) ? (
                <div style={{ color: '#64748b', fontSize: '0.8rem' }}>
                  No pending recommendations. All linked entities and findings have active validation or conclusions.
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  {investigation.recommendations.map((rec) => (
                    <div
                      key={rec.recommendation_id}
                      style={{
                        padding: '10px 12px',
                        borderRadius: '6px',
                        background: 'rgba(245, 158, 11, 0.08)',
                        border: '1px solid rgba(245, 158, 11, 0.25)',
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                      }}
                    >
                      <div>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                          <span style={{
                            fontSize: '0.65rem',
                            fontWeight: 700,
                            padding: '1px 6px',
                            borderRadius: '10px',
                            background: rec.priority === 'HIGH' ? '#ef444422' : '#f59e0b22',
                            color: rec.priority === 'HIGH' ? '#ef4444' : '#f59e0b',
                          }}>
                            {rec.priority}
                          </span>
                          <strong style={{ fontSize: '0.85rem', color: '#f8fafc' }}>{rec.title}</strong>
                        </div>
                        <p style={{ margin: '4px 0 0 0', fontSize: '0.8rem', color: '#94a3b8' }}>
                          {rec.description}
                        </p>
                        <span style={{ fontSize: '0.7rem', color: '#64748b' }}>
                          Reason: {rec.rationale}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Quick Metrics */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '12px' }}>
              <div className="glass-panel" style={{ padding: '12px', textAlign: 'center' }}>
                <span style={{ fontSize: '0.75rem', color: '#94a3b8' }}>LINKED ASSETS</span>
                <h3 style={{ margin: '4px 0 0 0', color: '#60a5fa' }}>{investigation.linked_assets?.length || 0}</h3>
              </div>
              <div className="glass-panel" style={{ padding: '12px', textAlign: 'center' }}>
                <span style={{ fontSize: '0.75rem', color: '#94a3b8' }}>FINDINGS</span>
                <h3 style={{ margin: '4px 0 0 0', color: '#f87171' }}>{investigation.linked_findings?.length || 0}</h3>
              </div>
              <div className="glass-panel" style={{ padding: '12px', textAlign: 'center' }}>
                <span style={{ fontSize: '0.75rem', color: '#94a3b8' }}>OPERATIONS</span>
                <h3 style={{ margin: '4px 0 0 0', color: '#fbbf24' }}>{investigation.linked_operations?.length || 0}</h3>
              </div>
              <div className="glass-panel" style={{ padding: '12px', textAlign: 'center' }}>
                <span style={{ fontSize: '0.75rem', color: '#94a3b8' }}>EVIDENCE REFS</span>
                <h3 style={{ margin: '4px 0 0 0', color: '#34d399' }}>{investigation.linked_evidence?.length || 0}</h3>
              </div>
            </div>
          </div>
        )}

        {/* LINKED ENTITIES TAB */}
        {activeTab === 'entities' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            {/* Linked Assets */}
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '8px' }}>
                <Database size={14} color="#60a5fa" />
                <h4 style={{ margin: 0, fontSize: '0.85rem', color: '#94a3b8' }}>
                  Target Assets ({investigation.linked_assets?.length || 0})
                </h4>
              </div>
              {(!investigation.linked_assets || investigation.linked_assets.length === 0) ? (
                <div style={{ padding: '12px', color: '#64748b', fontSize: '0.8rem' }}>No assets linked.</div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  {investigation.linked_assets.map((ast) => (
                    <div
                      key={ast.link_id}
                      style={{
                        padding: '8px 12px',
                        borderRadius: '6px',
                        background: 'rgba(255,255,255,0.02)',
                        border: '1px solid rgba(255,255,255,0.05)',
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                      }}
                    >
                      <div>
                        <strong style={{ color: '#60a5fa', fontSize: '0.85rem' }}>{ast.display_label}</strong>
                        <span style={{ marginLeft: '8px', fontSize: '0.75rem', color: '#64748b' }}>({ast.entity_id})</span>
                        <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>{ast.rationale}</div>
                      </div>
                      <button
                        className="btn btn-secondary btn-xs"
                        onClick={() => handleUnlink(ast.link_id)}
                        title="Unlink"
                      >
                        <Unlink size={12} />
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Linked Findings */}
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '8px' }}>
                <Bug size={14} color="#f87171" />
                <h4 style={{ margin: 0, fontSize: '0.85rem', color: '#94a3b8' }}>
                  Associated Findings ({investigation.linked_findings?.length || 0})
                </h4>
              </div>
              {(!investigation.linked_findings || investigation.linked_findings.length === 0) ? (
                <div style={{ padding: '12px', color: '#64748b', fontSize: '0.8rem' }}>No findings linked.</div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  {investigation.linked_findings.map((fnd) => (
                    <div
                      key={fnd.link_id}
                      style={{
                        padding: '8px 12px',
                        borderRadius: '6px',
                        background: 'rgba(255,255,255,0.02)',
                        border: '1px solid rgba(255,255,255,0.05)',
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                      }}
                    >
                      <div>
                        <strong style={{ color: '#f87171', fontSize: '0.85rem' }}>{fnd.display_label}</strong>
                        <span style={{ marginLeft: '8px', fontSize: '0.75rem', color: '#64748b' }}>({fnd.entity_id})</span>
                        <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>{fnd.rationale}</div>
                      </div>
                      <button
                        className="btn btn-secondary btn-xs"
                        onClick={() => handleUnlink(fnd.link_id)}
                        title="Unlink"
                      >
                        <Unlink size={12} />
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Linked Operations */}
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '8px' }}>
                <Terminal size={14} color="#fbbf24" />
                <h4 style={{ margin: 0, fontSize: '0.85rem', color: '#94a3b8' }}>
                  Operations & Executions ({investigation.linked_operations?.length || 0})
                </h4>
              </div>
              {(!investigation.linked_operations || investigation.linked_operations.length === 0) ? (
                <div style={{ padding: '12px', color: '#64748b', fontSize: '0.8rem' }}>No operations linked.</div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  {investigation.linked_operations.map((op) => (
                    <div
                      key={op.link_id}
                      style={{
                        padding: '8px 12px',
                        borderRadius: '6px',
                        background: 'rgba(255,255,255,0.02)',
                        border: '1px solid rgba(255,255,255,0.05)',
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                      }}
                    >
                      <div>
                        <strong style={{ color: '#fbbf24', fontSize: '0.85rem' }}>{op.display_label}</strong>
                        <span style={{ marginLeft: '8px', fontSize: '0.75rem', color: '#64748b' }}>({op.entity_id})</span>
                        <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>{op.rationale}</div>
                      </div>
                      <button
                        className="btn btn-secondary btn-xs"
                        onClick={() => handleUnlink(op.link_id)}
                        title="Unlink"
                      >
                        <Unlink size={12} />
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

        {/* NOTES TAB */}
        {activeTab === 'notes' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            {/* Note Creation Form */}
            <form onSubmit={handleAddNote} className="glass-panel" style={{ padding: '14px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
              <input
                type="text"
                className="input"
                placeholder="Note Title (e.g. CSRF Token Replay Observation)"
                value={noteTitle}
                onChange={(e) => setNoteTitle(e.target.value)}
              />
              <textarea
                className="input"
                rows={3}
                placeholder="Record markdown observation or technical note..."
                value={noteContent}
                onChange={(e) => setNoteContent(e.target.value)}
                required
              />
              <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
                <button type="submit" className="btn btn-primary btn-sm">
                  <Send size={12} /> Add Note
                </button>
              </div>
            </form>

            {/* Note Stream */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {(!investigation.notes || investigation.notes.length === 0) ? (
                <div style={{ color: '#64748b', fontSize: '0.85rem', textAlign: 'center', padding: '24px' }}>
                  No research notes recorded yet.
                </div>
              ) : (
                investigation.notes.map((note) => (
                  <div key={note.note_id} className="glass-panel" style={{ padding: '12px' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                      <strong style={{ fontSize: '0.9rem', color: '#f8fafc' }}>{note.title}</strong>
                      <span style={{ fontSize: '0.75rem', color: '#64748b' }}>
                        {note.created_at ? note.created_at.slice(0, 19).replace('T', ' ') : ''}
                      </span>
                    </div>
                    <div style={{ fontSize: '0.85rem', color: '#cbd5e1', lineHeight: 1.5, whiteSpace: 'pre-wrap' }}>
                      {note.content}
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        )}

        {/* CONCLUSIONS TAB */}
        {activeTab === 'conclusions' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            {/* Conclusion Form */}
            <form onSubmit={handleRecordConclusion} className="glass-panel" style={{ padding: '14px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
              <h4 style={{ margin: 0, fontSize: '0.9rem', color: '#f8fafc' }}>Record Research Assessment</h4>
              <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '8px' }}>
                <input
                  type="text"
                  className="input"
                  placeholder="Conclusion Title (e.g. Parameter is Sanitized Server-Side)"
                  value={concTitle}
                  onChange={(e) => setConcTitle(e.target.value)}
                  required
                />
                <select
                  className="input"
                  value={concOutcome}
                  onChange={(e) => setConcOutcome(e.target.value)}
                >
                  <option value="INCONCLUSIVE">INCONCLUSIVE</option>
                  <option value="VULNERABILITY_CONFIRMED">VULNERABILITY_CONFIRMED</option>
                  <option value="VULNERABILITY_REFUTED">VULNERABILITY_REFUTED</option>
                  <option value="DEFENSE_VERIFIED">DEFENSE_VERIFIED</option>
                  <option value="RISK_ACCEPTED">RISK_ACCEPTED</option>
                </select>
              </div>
              <textarea
                className="input"
                rows={3}
                placeholder="Reasoning, proof citations, and verification basis..."
                value={concSummary}
                onChange={(e) => setConcSummary(e.target.value)}
                required
              />
              <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
                <button type="submit" className="btn btn-primary btn-sm">
                  <CheckCircle size={12} /> Record Conclusion
                </button>
              </div>
            </form>

            {/* Existing Conclusions */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {(!investigation.conclusions || investigation.conclusions.length === 0) ? (
                <div style={{ color: '#64748b', fontSize: '0.85rem', textAlign: 'center', padding: '24px' }}>
                  No conclusions documented yet.
                </div>
              ) : (
                investigation.conclusions.map((conc) => {
                  const outColor = OUTCOME_COLORS[conc.outcome] || '#94a3b8';
                  return (
                    <div key={conc.conclusion_id} className="glass-panel" style={{ padding: '14px', borderLeft: `3px solid ${outColor}` }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                          <span style={{
                            fontSize: '0.7rem',
                            fontWeight: 700,
                            padding: '2px 8px',
                            borderRadius: '10px',
                            background: `${outColor}22`,
                            color: outColor,
                          }}>
                            {conc.outcome}
                          </span>
                          <strong style={{ fontSize: '0.95rem', color: '#f8fafc' }}>{conc.title}</strong>
                        </div>
                        <span style={{ fontSize: '0.75rem', color: '#64748b' }}>
                          {conc.created_at ? conc.created_at.slice(0, 19).replace('T', ' ') : ''}
                        </span>
                      </div>
                      <p style={{ margin: '6px 0 0 0', fontSize: '0.85rem', color: '#cbd5e1', lineHeight: 1.5 }}>
                        {conc.summary}
                      </p>
                    </div>
                  );
                })
              )}
            </div>
          </div>
        )}

        {/* TIMELINE TAB (Stage 371) */}
        {activeTab === 'timeline' && (
          <InvestigationTimelineCockpit
            investigationId={investigation.investigation_id}
            investigation={investigation}
            onInvestigationUpdated={onUpdate}
            onNavigateToAsset={(assetId) => onNavigateToEntity && onNavigateToEntity('ASSET', assetId)}
            onNavigateToFinding={(findingId) => onNavigateToEntity && onNavigateToEntity('FINDING', findingId)}
          />
        )}

        {/* EVIDENCE TAB (Stage 372) */}
        {activeTab === 'evidence' && (
          <EvidenceIntelligenceCockpit
            investigationId={investigation.investigation_id}
            onNavigateEntity={(type, id) => onNavigateToEntity && onNavigateToEntity(type, id)}
          />
        )}

        {/* KNOWLEDGE GRAPH TAB (Stage 373) */}
        {activeTab === 'knowledge_graph' && (
          <ResearchKnowledgeGraphCockpit
            investigationId={investigation.investigation_id}
            onNavigateNode={(nodeId) => onNavigateToEntity && onNavigateToEntity('NODE', nodeId)}
          />
        )}

        {/* TRIAGE QUEUE TAB (Stage 374) */}
        {activeTab === 'triage_queue' && (
          <VulnerabilityTriageCockpit
            investigationId={investigation.investigation_id}
            projectId={investigation.project_id}
          />
        )}

        {/* WORKFLOW PLANS TAB (Stage 376) */}
        {activeTab === 'workflow_plans' && (
          <ResearchWorkflowPlanCockpit
            investigationId={investigation.investigation_id}
            projectId={investigation.project_id}
          />
        )}

        {/* REPORT TAB */}
        {activeTab === 'report' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <h4 style={{ margin: 0, fontSize: '0.9rem', color: '#f8fafc' }}>Investigation Report Snapshot</h4>
              {generatedReport && (
                <button
                  className="btn btn-secondary btn-xs"
                  onClick={() => navigator.clipboard.writeText(generatedReport)}
                >
                  <Copy size={12} /> Copy Markdown
                </button>
              )}
            </div>
            <pre style={{
              background: '#0b1120',
              padding: '16px',
              borderRadius: '8px',
              fontSize: '0.8rem',
              color: '#94a3b8',
              overflowX: 'auto',
              maxHeight: '400px',
              border: '1px solid rgba(255, 255, 255, 0.08)',
            }}>
              {generatedReport || 'Click "Report" above to generate a fresh snapshot report.'}
            </pre>
          </div>
        )}
      </div>

      {/* TRANSITION MODAL */}
      {showTransitionModal && (
        <div style={{
          position: 'fixed',
          inset: 0,
          background: 'rgba(0,0,0,0.7)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 9999,
        }}>
          <form
            onSubmit={handleTransition}
            className="glass-panel"
            style={{ width: '420px', padding: '20px', display: 'flex', flexDirection: 'column', gap: '12px' }}
          >
            <h3 style={{ margin: 0, fontSize: '1.1rem' }}>Transition Investigation State</h3>
            <div>
              <label style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Target Lifecycle State</label>
              <select
                className="input"
                style={{ width: '100%', marginTop: '4px' }}
                value={transitionStatus}
                onChange={(e) => setTransitionStatus(e.target.value)}
                required
              >
                <option value="">Select Target State...</option>
                <option value="OPEN">OPEN</option>
                <option value="IN_PROGRESS">IN_PROGRESS</option>
                <option value="AWAITING_VALIDATION">AWAITING_VALIDATION</option>
                <option value="CONCLUDED">CONCLUDED</option>
                <option value="ARCHIVED">ARCHIVED</option>
              </select>
            </div>
            <div>
              <label style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Transition Rationale (Required)</label>
              <textarea
                className="input"
                rows={3}
                style={{ width: '100%', marginTop: '4px' }}
                placeholder="Reason for state transition..."
                value={transitionRationale}
                onChange={(e) => setTransitionRationale(e.target.value)}
                required
              />
            </div>
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px', marginTop: '8px' }}>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => setShowTransitionModal(false)}
              >
                Cancel
              </button>
              <button type="submit" className="btn btn-primary btn-sm">
                Apply Transition
              </button>
            </div>
          </form>
        </div>
      )}

      {/* LINK ENTITY MODAL */}
      {showLinkModal && (
        <div style={{
          position: 'fixed',
          inset: 0,
          background: 'rgba(0,0,0,0.7)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 9999,
        }}>
          <form
            onSubmit={handleAddLink}
            className="glass-panel"
            style={{ width: '420px', padding: '20px', display: 'flex', flexDirection: 'column', gap: '12px' }}
          >
            <h3 style={{ margin: 0, fontSize: '1.1rem' }}>Link Entity to Workspace</h3>
            <div>
              <label style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Entity Classification</label>
              <select
                className="input"
                style={{ width: '100%', marginTop: '4px' }}
                value={linkType}
                onChange={(e) => setLinkType(e.target.value)}
              >
                <option value="ASSET">ASSET (Host / Domain / Endpoint)</option>
                <option value="FINDING">FINDING (Stage 368 Finding)</option>
                <option value="OPERATION">OPERATION (Stage 367 Scan)</option>
                <option value="EVIDENCE">EVIDENCE (SHA-256 Hash)</option>
              </select>
            </div>
            <div>
              <label style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Entity Identifier (Required)</label>
              <input
                type="text"
                className="input"
                style={{ width: '100%', marginTop: '4px' }}
                placeholder="e.g. HZN-ASSET-01 or HZN-FIND-001"
                value={linkId}
                onChange={(e) => setLinkId(e.target.value)}
                required
              />
            </div>
            <div>
              <label style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Display Label (Optional)</label>
              <input
                type="text"
                className="input"
                style={{ width: '100%', marginTop: '4px' }}
                placeholder="e.g. api.target.local"
                value={linkLabel}
                onChange={(e) => setLinkLabel(e.target.value)}
              />
            </div>
            <div>
              <label style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Rationale</label>
              <input
                type="text"
                className="input"
                style={{ width: '100%', marginTop: '4px' }}
                placeholder="Reason for linking this entity"
                value={linkRationale}
                onChange={(e) => setLinkRationale(e.target.value)}
              />
            </div>
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px', marginTop: '8px' }}>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => setShowLinkModal(false)}
              >
                Cancel
              </button>
              <button type="submit" className="btn btn-primary btn-sm">
                Link Entity
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
