/**
 * Horizon Stage 391 — Research Intelligence Memory, Longitudinal Learning
 * & Institutional Knowledge Continuity Cockpit.
 *
 * Stage Identifier: HZN-391-RESEARCH-MEMORY
 * Safety Invariant: HZN-391-NO-IMPLICIT-EXECUTION-RESEARCH-MEMORY
 * Strict Offline Budget: max_offline_requests_budget = 0
 */

import React, { useState, useEffect } from 'react';
import {
  fetchStatus,
  fetchOverview,
  fetchMemories,
  fetchMemory,
  queryMemories,
  assembleInvestigationContext,
  fetchNegativeKnowledge,
  registerNegativePattern,
  evaluateHypothesis,
  fetchPatterns,
  fetchConflicts,
  resolveConflict,
  setRetentionState,
  triggerConsolidation
} from '../api/researchMemory';

export default function ResearchMemoryCockpit() {
  const [activeTab, setActiveTab] = useState('explorer');
  const [statusData, setStatusData] = useState(null);
  const [overview, setOverview] = useState(null);
  const [memories, setMemories] = useState([]);
  const [selectedMemory, setSelectedMemory] = useState(null);
  const [loading, setLoading] = useState(false);
  const [actionMessage, setActionMessage] = useState(null);

  // Filters for Explorer
  const [filterCategory, setFilterCategory] = useState('');
  const [filterTrust, setFilterTrust] = useState('');
  const [filterTarget, setFilterTarget] = useState('');

  // Contextual Search State
  const [queryText, setQueryText] = useState('');
  const [queryTarget, setQueryTarget] = useState('');
  const [queryTech, setQueryTech] = useState('');
  const [queryCategory, setQueryCategory] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [searching, setSearching] = useState(false);

  // Context Assembly State
  const [assemblyInvId, setAssemblyInvId] = useState('INV-NEW-901');
  const [assemblyScope, setAssemblyScope] = useState('svc-auth-gw, api-v2.internal');
  const [assembledPackage, setAssembledPackage] = useState(null);
  const [assembling, setAssembling] = useState(false);

  // Negative Knowledge State
  const [negativePatterns, setNegativePatterns] = useState([]);
  const [hypothesisText, setHypothesisText] = useState('Possible rate limiting bypass on login endpoint');
  const [hypothesisTarget, setHypothesisTarget] = useState('edge-cf-proxy');
  const [hypothesisResult, setHypothesisResult] = useState(null);
  const [evaluatingHypo, setEvaluatingHypo] = useState(false);

  // Conflicts & Governance State
  const [conflicts, setConflicts] = useState([]);
  const [selectedConflict, setSelectedConflict] = useState(null);
  const [conflictResolutionNotes, setConflictResolutionNotes] = useState('');
  const [conflictResolutionStatus, setConflictResolutionStatus] = useState('RESOLVED_SUPERSEDED');
  const [retentionStateInput, setRetentionStateInput] = useState('DEPRECATED');
  const [retentionRationale, setRetentionRationale] = useState('');

  useEffect(() => {
    loadInitialData();
  }, []);

  const loadInitialData = async () => {
    setLoading(true);
    try {
      const [st, ov, mems, negs, confs] = await Promise.all([
        fetchStatus(),
        fetchOverview(),
        fetchMemories(),
        fetchNegativeKnowledge(),
        fetchConflicts()
      ]);
      setStatusData(st);
      setOverview(ov);
      setMemories(mems || []);
      if (mems && mems.length > 0) {
        setSelectedMemory(mems[0]);
      }
      setNegativePatterns(negs || []);
      setConflicts(confs || []);
      if (confs && confs.length > 0) {
        setSelectedConflict(confs[0]);
      }
    } catch (err) {
      console.error('Error loading research memory data:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleFilterMemories = async () => {
    setLoading(true);
    try {
      const params = {};
      if (filterCategory) params.category = filterCategory;
      if (filterTrust) params.trust_state = filterTrust;
      if (filterTarget) params.target_id = filterTarget;
      const filtered = await fetchMemories(params);
      setMemories(filtered || []);
      if (filtered && filtered.length > 0) {
        setSelectedMemory(filtered[0]);
      }
    } catch (err) {
      setActionMessage('Filter error: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleSearchMemories = async () => {
    setSearching(true);
    try {
      const req = {
        query_text: queryText || undefined,
        target_asset_id: queryTarget || undefined,
        technology: queryTech || undefined,
        category: queryCategory || undefined,
        limit: 20
      };
      const res = await queryMemories(req);
      setSearchResults(res || []);
    } catch (err) {
      setActionMessage('Query error: ' + err.message);
    } finally {
      setSearching(false);
    }
  };

  const handleAssembleContext = async () => {
    setAssembling(true);
    try {
      const targets = assemblyScope
        .split(',')
        .map(s => s.trim())
        .filter(Boolean);
      const pkg = await assembleInvestigationContext(assemblyInvId, targets);
      setAssembledPackage(pkg);
      setActionMessage(`Context successfully assembled for ${assemblyInvId}`);
    } catch (err) {
      setActionMessage('Context assembly error: ' + err.message);
    } finally {
      setAssembling(false);
    }
  };

  const handleEvaluateHypothesis = async () => {
    setEvaluatingHypo(true);
    try {
      const res = await evaluateHypothesis(hypothesisText, hypothesisTarget, { vendor: 'Cloudflare', waf_enabled: true });
      setHypothesisResult(res);
    } catch (err) {
      setActionMessage('Hypothesis evaluation error: ' + err.message);
    } finally {
      setEvaluatingHypo(false);
    }
  };

  const handleResolveConflict = async () => {
    if (!selectedConflict) return;
    try {
      const res = await resolveConflict(
        selectedConflict.conflict_id,
        conflictResolutionStatus,
        conflictResolutionNotes || 'Resolved through cockpit audit review.'
      );
      setActionMessage(`Conflict ${selectedConflict.conflict_id} updated: ${res.resolution_status}`);
      const updatedConflicts = await fetchConflicts();
      setConflicts(updatedConflicts || []);
    } catch (err) {
      setActionMessage('Conflict resolution error: ' + err.message);
    }
  };

  const handleRetentionTransition = async () => {
    if (!selectedMemory) return;
    try {
      const updated = await setRetentionState(
        selectedMemory.memory_id,
        retentionStateInput,
        retentionRationale || 'Lifecycle state update from operator review',
        'operator-web'
      );
      setSelectedMemory(updated);
      setActionMessage(`Memory ${updated.memory_id} retention transitioned to ${updated.retention_state}`);
      const refreshed = await fetchMemories();
      setMemories(refreshed || []);
    } catch (err) {
      setActionMessage('Retention transition error: ' + err.message);
    }
  };

  const handleTriggerConsolidation = async () => {
    try {
      const consolidated = await triggerConsolidation();
      setActionMessage(`Knowledge consolidation executed: ${consolidated.length} new semantic cluster(s) created.`);
      loadInitialData();
    } catch (err) {
      setActionMessage('Consolidation error: ' + err.message);
    }
  };

  return (
    <div style={{
      color: '#e2e8f0',
      background: '#090d16',
      borderRadius: '8px',
      padding: '20px',
      fontFamily: 'Inter, system-ui, sans-serif'
    }}>
      {/* Header */}
      <div style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        borderBottom: '1px solid rgba(255,255,255,0.08)',
        paddingBottom: '16px',
        marginBottom: '20px'
      }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <span style={{
              background: 'linear-gradient(135deg, #10b981, #06b6d4)',
              color: '#000',
              fontSize: '11px',
              fontWeight: 800,
              padding: '4px 8px',
              borderRadius: '6px',
              letterSpacing: '0.05em'
            }}>
              STAGE 391
            </span>
            <h2 style={{ margin: 0, fontSize: '20px', fontWeight: 600, color: '#f8fafc' }}>
              Research Intelligence Memory & Longitudinal Knowledge Continuity
            </h2>
          </div>
          <p style={{ margin: '6px 0 0 0', fontSize: '13px', color: '#94a3b8' }}>
            Longitudinal research intelligence memory distinguishing remembered historical observations from verified facts, with false-positive prevention and lifecycle governance.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '10px' }}>
          <button
            onClick={handleTriggerConsolidation}
            disabled={loading}
            style={{
              background: '#059669',
              color: '#fff',
              border: 'none',
              padding: '8px 14px',
              borderRadius: '6px',
              cursor: 'pointer',
              fontSize: '13px',
              fontWeight: 500,
              display: 'flex',
              alignItems: 'center',
              gap: '6px'
            }}
          >
            <span>⚡</span> Consolidate Memories
          </button>
          <button
            onClick={loadInitialData}
            disabled={loading}
            style={{
              background: '#2563eb',
              color: '#fff',
              border: 'none',
              padding: '8px 14px',
              borderRadius: '6px',
              cursor: 'pointer',
              fontSize: '13px',
              fontWeight: 500
            }}
          >
            <span>↻</span> Refresh
          </button>
        </div>
      </div>

      {/* Safety Invariant Badges */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(4, 1fr)',
        gap: '12px',
        marginBottom: '20px'
      }}>
        <div style={{ background: 'rgba(30, 41, 59, 0.6)', padding: '12px', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.06)' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase' }}>Safety Invariant</div>
          <div style={{ fontSize: '13px', fontWeight: 600, color: '#38bdf8', marginTop: '4px' }}>NO-IMPLICIT-EXECUTION</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px' }}>Memory never confers active auth</div>
        </div>
        <div style={{ background: 'rgba(30, 41, 59, 0.6)', padding: '12px', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.06)' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase' }}>Offline Request Budget</div>
          <div style={{ fontSize: '13px', fontWeight: 600, color: '#4ade80', marginTop: '4px' }}>0 Packets Dispatched</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px' }}>max_offline_requests_budget = 0</div>
        </div>
        <div style={{ background: 'rgba(30, 41, 59, 0.6)', padding: '12px', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.06)' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase' }}>Verified Factual Memories</div>
          <div style={{ fontSize: '13px', fontWeight: 600, color: '#10b981', marginTop: '4px' }}>
            {overview ? overview.verified_memories_count : memories.filter(m => m.trust_state === 'VERIFIED_FACT').length} Verified
          </div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px' }}>
            {overview ? overview.provisional_memories_count : memories.filter(m => m.trust_state === 'PROVISIONAL').length} Provisional
          </div>
        </div>
        <div style={{ background: 'rgba(30, 41, 59, 0.6)', padding: '12px', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.06)' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase' }}>Negative Patterns & Conflicts</div>
          <div style={{ fontSize: '13px', fontWeight: 600, color: '#f59e0b', marginTop: '4px' }}>
            {negativePatterns.length} Patterns / {conflicts.length} Conflicts
          </div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px' }}>Contextual suppression guarded</div>
        </div>
      </div>

      {actionMessage && (
        <div style={{
          background: 'rgba(16, 185, 129, 0.15)',
          border: '1px solid rgba(16, 185, 129, 0.4)',
          color: '#6ee7b7',
          padding: '10px 14px',
          borderRadius: '6px',
          marginBottom: '16px',
          fontSize: '13px',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center'
        }}>
          <span>{actionMessage}</span>
          <button
            onClick={() => setActionMessage(null)}
            style={{ background: 'transparent', border: 'none', color: '#6ee7b7', cursor: 'pointer' }}
          >
            ✕
          </button>
        </div>
      )}

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid rgba(255,255,255,0.08)', paddingBottom: '10px', marginBottom: '20px' }}>
        {[
          { id: 'explorer', label: '1. Memory Explorer' },
          { id: 'query', label: '2. Contextual Query & Search' },
          { id: 'assembly', label: '3. Investigation Context Assembly' },
          { id: 'negative', label: '4. Negative Knowledge & FP Prevention' },
          { id: 'governance', label: '5. Conflicts & Lifecycle Governance' }
        ].map(tab => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            style={{
              background: activeTab === tab.id ? 'rgba(16, 185, 129, 0.2)' : 'transparent',
              color: activeTab === tab.id ? '#10b981' : '#94a3b8',
              border: activeTab === tab.id ? '1px solid #10b981' : '1px solid transparent',
              padding: '6px 14px',
              borderRadius: '6px',
              fontSize: '13px',
              cursor: 'pointer',
              fontWeight: activeTab === tab.id ? 600 : 400
            }}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* TAB 1: MEMORY EXPLORER */}
      {activeTab === 'explorer' && (
        <div>
          {/* Filters Bar */}
          <div style={{
            background: 'rgba(30, 41, 59, 0.4)',
            padding: '12px',
            borderRadius: '8px',
            display: 'flex',
            gap: '12px',
            alignItems: 'center',
            marginBottom: '16px',
            fontSize: '13px'
          }}>
            <div>
              <label style={{ color: '#94a3b8', marginRight: '6px' }}>Category:</label>
              <select
                value={filterCategory}
                onChange={e => setFilterCategory(e.target.value)}
                style={{ background: '#1e293b', color: '#f8fafc', border: '1px solid #475569', borderRadius: '4px', padding: '4px 8px' }}
              >
                <option value="">All Categories</option>
                <option value="EPISODIC">EPISODIC</option>
                <option value="SEMANTIC">SEMANTIC</option>
                <option value="PROCEDURAL">PROCEDURAL</option>
                <option value="NEGATIVE">NEGATIVE</option>
              </select>
            </div>

            <div>
              <label style={{ color: '#94a3b8', marginRight: '6px' }}>Trust State:</label>
              <select
                value={filterTrust}
                onChange={e => setFilterTrust(e.target.value)}
                style={{ background: '#1e293b', color: '#f8fafc', border: '1px solid #475569', borderRadius: '4px', padding: '4px 8px' }}
              >
                <option value="">All Trust States</option>
                <option value="VERIFIED_FACT">VERIFIED_FACT</option>
                <option value="PROVISIONAL">PROVISIONAL</option>
                <option value="DISPUTED">DISPUTED</option>
                <option value="REFUTED">REFUTED</option>
              </select>
            </div>

            <div style={{ flex: 1 }}>
              <input
                type="text"
                placeholder="Filter by Target ID (e.g. svc-auth-gw)..."
                value={filterTarget}
                onChange={e => setFilterTarget(e.target.value)}
                style={{ width: '100%', background: '#1e293b', color: '#f8fafc', border: '1px solid #475569', borderRadius: '4px', padding: '4px 8px' }}
              />
            </div>

            <button
              onClick={handleFilterMemories}
              style={{ background: '#3b82f6', color: '#fff', border: 'none', borderRadius: '4px', padding: '6px 14px', cursor: 'pointer' }}
            >
              Filter
            </button>
          </div>

          {/* Master Detail View */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1.2fr', gap: '16px' }}>
            {/* List */}
            <div style={{ background: 'rgba(15, 23, 42, 0.6)', borderRadius: '8px', padding: '12px', border: '1px solid rgba(255,255,255,0.06)', maxHeight: '520px', overflowY: 'auto' }}>
              <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '8px', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                Memory Records ({memories.length})
              </div>
              {memories.length === 0 ? (
                <div style={{ color: '#64748b', fontSize: '13px', padding: '20px', textAlign: 'center' }}>No memories matching criteria.</div>
              ) : (
                memories.map(mem => (
                  <div
                    key={mem.memory_id}
                    onClick={() => setSelectedMemory(mem)}
                    style={{
                      background: selectedMemory?.memory_id === mem.memory_id ? 'rgba(16, 185, 129, 0.15)' : 'rgba(30, 41, 59, 0.4)',
                      border: selectedMemory?.memory_id === mem.memory_id ? '1px solid #10b981' : '1px solid rgba(255,255,255,0.06)',
                      borderRadius: '6px',
                      padding: '10px 12px',
                      marginBottom: '8px',
                      cursor: 'pointer'
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span style={{ fontSize: '11px', fontWeight: 700, color: mem.category === 'NEGATIVE' ? '#ef4444' : mem.category === 'SEMANTIC' ? '#a855f7' : '#38bdf8' }}>
                        {mem.category}
                      </span>
                      <span style={{
                        fontSize: '10px',
                        padding: '2px 6px',
                        borderRadius: '4px',
                        background: mem.trust_state === 'VERIFIED_FACT' ? 'rgba(16, 185, 129, 0.2)' : 'rgba(234, 179, 8, 0.2)',
                        color: mem.trust_state === 'VERIFIED_FACT' ? '#10b981' : '#f59e0b'
                      }}>
                        {mem.trust_state}
                      </span>
                    </div>
                    <div style={{ fontSize: '13px', fontWeight: 600, color: '#f8fafc', marginTop: '4px' }}>
                      {mem.summary}
                    </div>
                    <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px', display: 'flex', justifyContent: 'space-between' }}>
                      <span>ID: {mem.memory_id}</span>
                      <span>Confidence: {Math.round(mem.confidence_score * 100)}%</span>
                    </div>
                  </div>
                ))
              )}
            </div>

            {/* Detail Inspector */}
            <div style={{ background: 'rgba(15, 23, 42, 0.8)', borderRadius: '8px', padding: '16px', border: '1px solid rgba(255,255,255,0.08)' }}>
              {selectedMemory ? (
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                    <div>
                      <span style={{ fontSize: '11px', color: '#64748b' }}>Memory Identifier</span>
                      <h3 style={{ margin: '2px 0 0 0', fontSize: '16px', color: '#f8fafc' }}>{selectedMemory.memory_id}</h3>
                    </div>
                    <div style={{ display: 'flex', gap: '6px' }}>
                      <span style={{ fontSize: '11px', padding: '4px 8px', borderRadius: '4px', background: 'rgba(14, 165, 233, 0.2)', color: '#38bdf8' }}>
                        Freshness: {selectedMemory.freshness || 'CURRENT'}
                      </span>
                      <span style={{ fontSize: '11px', padding: '4px 8px', borderRadius: '4px', background: 'rgba(99, 102, 241, 0.2)', color: '#818cf8' }}>
                        Retention: {selectedMemory.retention_state || 'ACTIVE'}
                      </span>
                    </div>
                  </div>

                  <div style={{ marginTop: '16px' }}>
                    <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase' }}>Summary</div>
                    <p style={{ margin: '4px 0 0 0', fontSize: '13px', color: '#f1f5f9', fontWeight: 500 }}>
                      {selectedMemory.summary}
                    </p>
                  </div>

                  <div style={{ marginTop: '14px' }}>
                    <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase' }}>Detailed Observations</div>
                    <div style={{
                      marginTop: '4px',
                      background: 'rgba(0,0,0,0.3)',
                      padding: '10px',
                      borderRadius: '6px',
                      fontSize: '12px',
                      color: '#cbd5e1',
                      whiteSpace: 'pre-wrap'
                    }}>
                      {selectedMemory.detailed_observations}
                    </div>
                  </div>

                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', marginTop: '14px', fontSize: '12px' }}>
                    <div style={{ background: 'rgba(30, 41, 59, 0.4)', padding: '10px', borderRadius: '6px' }}>
                      <div style={{ color: '#94a3b8', marginBottom: '4px' }}>Canonical Finding Refs</div>
                      {selectedMemory.canonical_finding_refs?.length > 0 ? (
                        selectedMemory.canonical_finding_refs.map(f => (
                          <span key={f} style={{ display: 'inline-block', background: '#1e293b', padding: '2px 6px', borderRadius: '3px', marginRight: '4px', color: '#38bdf8' }}>
                            {f}
                          </span>
                        ))
                      ) : <span style={{ color: '#64748b' }}>None</span>}
                    </div>

                    <div style={{ background: 'rgba(30, 41, 59, 0.4)', padding: '10px', borderRadius: '6px' }}>
                      <div style={{ color: '#94a3b8', marginBottom: '4px' }}>Canonical Evidence Refs</div>
                      {selectedMemory.canonical_evidence_refs?.length > 0 ? (
                        selectedMemory.canonical_evidence_refs.map(e => (
                          <span key={e} style={{ display: 'inline-block', background: '#1e293b', padding: '2px 6px', borderRadius: '3px', marginRight: '4px', color: '#4ade80' }}>
                            {e}
                          </span>
                        ))
                      ) : <span style={{ color: '#64748b' }}>None</span>}
                    </div>
                  </div>

                  <div style={{ marginTop: '14px', fontSize: '12px' }}>
                    <div style={{ color: '#94a3b8', marginBottom: '4px' }}>Associated Entity References</div>
                    {selectedMemory.entity_refs?.length > 0 ? (
                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                        {selectedMemory.entity_refs.map((e, idx) => (
                          <div key={idx} style={{ background: '#1e293b', border: '1px solid #334155', borderRadius: '4px', padding: '4px 8px' }}>
                            <span style={{ color: '#a855f7', fontWeight: 600 }}>{e.label || e.entity_id}</span>
                            <span style={{ color: '#64748b', marginLeft: '6px' }}>({e.entity_type})</span>
                          </div>
                        ))}
                      </div>
                    ) : <span style={{ color: '#64748b' }}>None</span>}
                  </div>

                  {selectedMemory.technology_stack?.length > 0 && (
                    <div style={{ marginTop: '14px', fontSize: '12px' }}>
                      <div style={{ color: '#94a3b8', marginBottom: '4px' }}>Technology Stack</div>
                      <div style={{ display: 'flex', gap: '6px' }}>
                        {selectedMemory.technology_stack.map(t => (
                          <span key={t} style={{ background: 'rgba(56, 189, 248, 0.1)', color: '#38bdf8', padding: '2px 8px', borderRadius: '4px' }}>
                            {t}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              ) : (
                <div style={{ color: '#64748b', textAlign: 'center', padding: '40px' }}>Select a memory to view details.</div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: CONTEXTUAL QUERY & SEARCH */}
      {activeTab === 'query' && (
        <div>
          <div style={{ background: 'rgba(30, 41, 59, 0.4)', padding: '16px', borderRadius: '8px', marginBottom: '20px' }}>
            <div style={{ fontSize: '14px', fontWeight: 600, color: '#f8fafc', marginBottom: '12px' }}>
              Multi-Criteria Contextual Retrieval
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '12px', marginBottom: '12px' }}>
              <div>
                <label style={{ fontSize: '11px', color: '#94a3b8', display: 'block', marginBottom: '4px' }}>Query Text / Keyword</label>
                <input
                  type="text"
                  placeholder="e.g. JWT algorithm confusion..."
                  value={queryText}
                  onChange={e => setQueryText(e.target.value)}
                  style={{ width: '100%', background: '#1e293b', color: '#f8fafc', border: '1px solid #475569', borderRadius: '4px', padding: '6px 8px', fontSize: '12px' }}
                />
              </div>

              <div>
                <label style={{ fontSize: '11px', color: '#94a3b8', display: 'block', marginBottom: '4px' }}>Target Asset ID</label>
                <input
                  type="text"
                  placeholder="e.g. svc-auth-gw..."
                  value={queryTarget}
                  onChange={e => setQueryTarget(e.target.value)}
                  style={{ width: '100%', background: '#1e293b', color: '#f8fafc', border: '1px solid #475569', borderRadius: '4px', padding: '6px 8px', fontSize: '12px' }}
                />
              </div>

              <div>
                <label style={{ fontSize: '11px', color: '#94a3b8', display: 'block', marginBottom: '4px' }}>Technology Stack</label>
                <input
                  type="text"
                  placeholder="e.g. GraphQL, Node.js..."
                  value={queryTech}
                  onChange={e => setQueryTech(e.target.value)}
                  style={{ width: '100%', background: '#1e293b', color: '#f8fafc', border: '1px solid #475569', borderRadius: '4px', padding: '6px 8px', fontSize: '12px' }}
                />
              </div>

              <div>
                <label style={{ fontSize: '11px', color: '#94a3b8', display: 'block', marginBottom: '4px' }}>Category Filter</label>
                <select
                  value={queryCategory}
                  onChange={e => setQueryCategory(e.target.value)}
                  style={{ width: '100%', background: '#1e293b', color: '#f8fafc', border: '1px solid #475569', borderRadius: '4px', padding: '6px 8px', fontSize: '12px' }}
                >
                  <option value="">All Categories</option>
                  <option value="EPISODIC">EPISODIC</option>
                  <option value="SEMANTIC">SEMANTIC</option>
                  <option value="PROCEDURAL">PROCEDURAL</option>
                  <option value="NEGATIVE">NEGATIVE</option>
                </select>
              </div>
            </div>

            <button
              onClick={handleSearchMemories}
              disabled={searching}
              style={{
                background: '#10b981',
                color: '#000',
                border: 'none',
                borderRadius: '4px',
                padding: '8px 18px',
                fontWeight: 600,
                cursor: 'pointer',
                fontSize: '13px'
              }}
            >
              {searching ? 'Querying...' : 'Execute Contextual Retrieval'}
            </button>
          </div>

          <div>
            <div style={{ fontSize: '13px', fontWeight: 600, color: '#f8fafc', marginBottom: '10px' }}>
              Retrieval Results ({searchResults.length})
            </div>
            {searchResults.length === 0 ? (
              <div style={{ background: 'rgba(15, 23, 42, 0.4)', borderRadius: '8px', padding: '30px', textAlign: 'center', color: '#64748b' }}>
                Run a contextual query to retrieve ranked research memories with relevance explanations.
              </div>
            ) : (
              searchResults.map((res, i) => (
                <div
                  key={i}
                  style={{
                    background: 'rgba(30, 41, 59, 0.4)',
                    border: '1px solid rgba(255,255,255,0.06)',
                    borderRadius: '8px',
                    padding: '14px',
                    marginBottom: '10px'
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                      <span style={{ fontSize: '12px', fontWeight: 700, color: '#10b981' }}>
                        Relevance: {Math.round(res.relevance_score * 100)}%
                      </span>
                      <span style={{ fontSize: '11px', background: '#1e293b', padding: '2px 6px', borderRadius: '4px', color: '#94a3b8' }}>
                        {res.memory.category}
                      </span>
                      <span style={{ fontSize: '11px', background: 'rgba(16, 185, 129, 0.1)', padding: '2px 6px', borderRadius: '4px', color: '#10b981' }}>
                        {res.memory.trust_state}
                      </span>
                    </div>
                    <span style={{ fontSize: '11px', color: '#64748b' }}>ID: {res.memory.memory_id}</span>
                  </div>

                  <div style={{ fontSize: '14px', fontWeight: 600, color: '#f8fafc', marginTop: '6px' }}>
                    {res.memory.summary}
                  </div>

                  <div style={{ fontSize: '12px', color: '#cbd5e1', marginTop: '6px' }}>
                    {res.explanation}
                  </div>

                  <div style={{ marginTop: '8px', display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                    {res.matched_factors?.map((f, idx) => (
                      <span key={idx} style={{ fontSize: '10px', background: 'rgba(56, 189, 248, 0.15)', color: '#38bdf8', padding: '2px 6px', borderRadius: '4px' }}>
                        ✓ {f}
                      </span>
                    ))}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* TAB 3: INVESTIGATION CONTEXT ASSEMBLY */}
      {activeTab === 'assembly' && (
        <div>
          <div style={{ background: 'rgba(30, 41, 59, 0.4)', padding: '16px', borderRadius: '8px', marginBottom: '20px' }}>
            <div style={{ fontSize: '14px', fontWeight: 600, color: '#f8fafc', marginBottom: '8px' }}>
              Assemble Scoped Investigation Historical Context
            </div>
            <p style={{ margin: '0 0 14px 0', fontSize: '12px', color: '#94a3b8' }}>
              Provides new investigations with relevant remembered findings, verified facts, provisional leads, and negative patterns without conferring automatic authorization.
            </p>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 2fr auto', gap: '12px', alignItems: 'flex-end' }}>
              <div>
                <label style={{ fontSize: '11px', color: '#94a3b8', display: 'block', marginBottom: '4px' }}>Investigation ID</label>
                <input
                  type="text"
                  value={assemblyInvId}
                  onChange={e => setAssemblyInvId(e.target.value)}
                  style={{ width: '100%', background: '#1e293b', color: '#f8fafc', border: '1px solid #475569', borderRadius: '4px', padding: '6px 8px', fontSize: '12px' }}
                />
              </div>

              <div>
                <label style={{ fontSize: '11px', color: '#94a3b8', display: 'block', marginBottom: '4px' }}>Target Scope (comma-separated asset IDs)</label>
                <input
                  type="text"
                  value={assemblyScope}
                  onChange={e => setAssemblyScope(e.target.value)}
                  style={{ width: '100%', background: '#1e293b', color: '#f8fafc', border: '1px solid #475569', borderRadius: '4px', padding: '6px 8px', fontSize: '12px' }}
                />
              </div>

              <button
                onClick={handleAssembleContext}
                disabled={assembling}
                style={{
                  background: '#2563eb',
                  color: '#fff',
                  border: 'none',
                  borderRadius: '4px',
                  padding: '8px 18px',
                  fontWeight: 600,
                  cursor: 'pointer',
                  fontSize: '13px'
                }}
              >
                {assembling ? 'Assembling...' : 'Assemble Package'}
              </button>
            </div>
          </div>

          {assembledPackage ? (
            <div style={{ background: 'rgba(15, 23, 42, 0.7)', borderRadius: '8px', padding: '16px', border: '1px solid rgba(255,255,255,0.08)' }}>
              {/* Mandatory Disclaimer */}
              <div style={{
                background: 'rgba(234, 179, 8, 0.1)',
                border: '1px solid rgba(234, 179, 8, 0.3)',
                color: '#fde047',
                padding: '12px 14px',
                borderRadius: '6px',
                fontSize: '12px',
                marginBottom: '16px',
                display: 'flex',
                gap: '8px',
                alignItems: 'center'
              }}>
                <span style={{ fontSize: '16px' }}>⚠️</span>
                <span>{assembledPackage.historical_observation_disclaimer}</span>
              </div>

              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '14px' }}>
                <span style={{ fontSize: '13px', fontWeight: 600, color: '#f8fafc' }}>
                  Package: {assembledPackage.package_id}
                </span>
                <span style={{ fontSize: '11px', color: '#94a3b8' }}>
                  Assembled: {new Date(assembledPackage.assembled_at).toLocaleTimeString()}
                </span>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '12px' }}>
                <div style={{ background: 'rgba(30, 41, 59, 0.4)', borderRadius: '6px', padding: '12px' }}>
                  <div style={{ fontSize: '11px', color: '#10b981', fontWeight: 700, textTransform: 'uppercase' }}>
                    Verified Factual Memories ({assembledPackage.verified_factual_memories?.length || 0})
                  </div>
                  <div style={{ marginTop: '8px', fontSize: '12px' }}>
                    {assembledPackage.verified_factual_memories?.map(m => (
                      <div key={m.memory_id} style={{ background: '#1e293b', padding: '6px 8px', borderRadius: '4px', marginBottom: '6px' }}>
                        <div style={{ fontWeight: 600, color: '#f8fafc' }}>{m.summary}</div>
                        <div style={{ fontSize: '10px', color: '#64748b' }}>{m.memory_id}</div>
                      </div>
                    ))}
                  </div>
                </div>

                <div style={{ background: 'rgba(30, 41, 59, 0.4)', borderRadius: '6px', padding: '12px' }}>
                  <div style={{ fontSize: '11px', color: '#f59e0b', fontWeight: 700, textTransform: 'uppercase' }}>
                    Provisional Observations ({assembledPackage.provisional_memories?.length || 0})
                  </div>
                  <div style={{ marginTop: '8px', fontSize: '12px' }}>
                    {assembledPackage.provisional_memories?.map(m => (
                      <div key={m.memory_id} style={{ background: '#1e293b', padding: '6px 8px', borderRadius: '4px', marginBottom: '6px' }}>
                        <div style={{ fontWeight: 600, color: '#f8fafc' }}>{m.summary}</div>
                        <div style={{ fontSize: '10px', color: '#64748b' }}>{m.memory_id}</div>
                      </div>
                    ))}
                  </div>
                </div>

                <div style={{ background: 'rgba(30, 41, 59, 0.4)', borderRadius: '6px', padding: '12px' }}>
                  <div style={{ fontSize: '11px', color: '#ef4444', fontWeight: 700, textTransform: 'uppercase' }}>
                    Negative Patterns ({assembledPackage.negative_knowledge_patterns?.length || 0})
                  </div>
                  <div style={{ marginTop: '8px', fontSize: '12px' }}>
                    {assembledPackage.negative_knowledge_patterns?.map(p => (
                      <div key={p.pattern_id} style={{ background: '#1e293b', padding: '6px 8px', borderRadius: '4px', marginBottom: '6px' }}>
                        <div style={{ fontWeight: 600, color: '#f8fafc' }}>{p.title}</div>
                        <div style={{ fontSize: '10px', color: '#64748b' }}>{p.pattern_id}</div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          ) : (
            <div style={{ background: 'rgba(15, 23, 42, 0.4)', borderRadius: '8px', padding: '30px', textAlign: 'center', color: '#64748b' }}>
              Click "Assemble Package" to generate a scoped historical knowledge dossier for an active investigation.
            </div>
          )}
        </div>
      )}

      {/* TAB 4: NEGATIVE KNOWLEDGE & FP PREVENTION */}
      {activeTab === 'negative' && (
        <div>
          {/* Safety Rule Card */}
          <div style={{
            background: 'rgba(59, 130, 246, 0.1)',
            border: '1px solid rgba(59, 130, 246, 0.3)',
            borderRadius: '8px',
            padding: '12px 16px',
            marginBottom: '16px',
            fontSize: '12px',
            color: '#93c5fd'
          }}>
            <strong>Negative Knowledge Safety Guarantee:</strong> Negative knowledge preserves lessons from prior false-positives and failed leads. Under no circumstances does a negative pattern permanently or globally suppress vulnerability testing (`is_globally_suppressed` must remain `false`). Suppression evaluates only when environment, technology, and scope strictly align.
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 1fr', gap: '16px' }}>
            {/* Pattern List */}
            <div style={{ background: 'rgba(15, 23, 42, 0.6)', borderRadius: '8px', padding: '14px', border: '1px solid rgba(255,255,255,0.06)' }}>
              <div style={{ fontSize: '13px', fontWeight: 600, color: '#f8fafc', marginBottom: '10px' }}>
                Active Negative Knowledge Patterns ({negativePatterns.length})
              </div>
              {negativePatterns.length === 0 ? (
                <div style={{ color: '#64748b', fontSize: '12px', padding: '20px' }}>No negative patterns registered.</div>
              ) : (
                negativePatterns.map(p => (
                  <div key={p.pattern_id} style={{ background: 'rgba(30, 41, 59, 0.4)', border: '1px solid rgba(255,255,255,0.06)', borderRadius: '6px', padding: '10px 12px', marginBottom: '8px' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                      <span style={{ fontSize: '12px', fontWeight: 600, color: '#ef4444' }}>{p.title}</span>
                      <span style={{ fontSize: '10px', background: '#1e293b', color: '#94a3b8', padding: '2px 6px', borderRadius: '4px' }}>
                        ID: {p.pattern_id}
                      </span>
                    </div>
                    <div style={{ fontSize: '11px', color: '#cbd5e1', marginTop: '4px' }}>
                      {p.description}
                    </div>
                    <div style={{ fontSize: '10px', color: '#64748b', marginTop: '4px', display: 'flex', gap: '8px' }}>
                      <span>Category: {p.category}</span>
                      <span>Globally Suppressed: {p.is_globally_suppressed ? 'TRUE' : 'FALSE (Guarded)'}</span>
                      <span>Confidence: {Math.round(p.confidence * 100)}%</span>
                    </div>
                  </div>
                ))
              )}
            </div>

            {/* Interactive Hypothesis Evaluator */}
            <div style={{ background: 'rgba(15, 23, 42, 0.8)', borderRadius: '8px', padding: '14px', border: '1px solid rgba(255,255,255,0.08)' }}>
              <div style={{ fontSize: '13px', fontWeight: 600, color: '#f8fafc', marginBottom: '10px' }}>
                Contextual Suppression Tester
              </div>
              <div style={{ fontSize: '11px', color: '#94a3b8', marginBottom: '12px' }}>
                Test whether a proposed research hypothesis matches historical false-positive conditions.
              </div>

              <div style={{ marginBottom: '10px' }}>
                <label style={{ fontSize: '11px', color: '#94a3b8', display: 'block', marginBottom: '4px' }}>Research Hypothesis</label>
                <input
                  type="text"
                  value={hypothesisText}
                  onChange={e => setHypothesisText(e.target.value)}
                  style={{ width: '100%', background: '#1e293b', color: '#f8fafc', border: '1px solid #475569', borderRadius: '4px', padding: '6px 8px', fontSize: '12px' }}
                />
              </div>

              <div style={{ marginBottom: '12px' }}>
                <label style={{ fontSize: '11px', color: '#94a3b8', display: 'block', marginBottom: '4px' }}>Target Asset</label>
                <input
                  type="text"
                  value={hypothesisTarget}
                  onChange={e => setHypothesisTarget(e.target.value)}
                  style={{ width: '100%', background: '#1e293b', color: '#f8fafc', border: '1px solid #475569', borderRadius: '4px', padding: '6px 8px', fontSize: '12px' }}
                />
              </div>

              <button
                onClick={handleEvaluateHypothesis}
                disabled={evaluatingHypo}
                style={{
                  background: '#f59e0b',
                  color: '#000',
                  border: 'none',
                  borderRadius: '4px',
                  padding: '8px 16px',
                  fontWeight: 600,
                  cursor: 'pointer',
                  fontSize: '12px',
                  width: '100%'
                }}
              >
                {evaluatingHypo ? 'Evaluating...' : 'Test Against Negative Knowledge'}
              </button>

              {hypothesisResult && (
                <div style={{
                  marginTop: '14px',
                  padding: '10px',
                  borderRadius: '6px',
                  background: hypothesisResult.is_contextually_suppressed ? 'rgba(239, 68, 68, 0.15)' : 'rgba(16, 185, 129, 0.15)',
                  border: hypothesisResult.is_contextually_suppressed ? '1px solid #ef4444' : '1px solid #10b981',
                  fontSize: '12px'
                }}>
                  <div style={{ fontWeight: 600, color: hypothesisResult.is_contextually_suppressed ? '#ef4444' : '#10b981' }}>
                    {hypothesisResult.is_contextually_suppressed ? '⚠️ Contextually Suppressed (Known Dead-End)' : '✓ Not Suppressed (Eligible for Research)'}
                  </div>
                  <div style={{ color: '#cbd5e1', marginTop: '4px', fontSize: '11px' }}>
                    {hypothesisResult.rationale}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* TAB 5: CONFLICTS & LIFECYCLE GOVERNANCE */}
      {activeTab === 'governance' && (
        <div>
          <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 1fr', gap: '16px' }}>
            {/* Active Conflicts */}
            <div style={{ background: 'rgba(15, 23, 42, 0.6)', borderRadius: '8px', padding: '14px', border: '1px solid rgba(255,255,255,0.06)' }}>
              <div style={{ fontSize: '13px', fontWeight: 600, color: '#f8fafc', marginBottom: '10px' }}>
                Active Memory Conflicts ({conflicts.length})
              </div>
              {conflicts.length === 0 ? (
                <div style={{ color: '#64748b', fontSize: '12px', padding: '20px', textAlign: 'center' }}>
                  No conflicting memories detected. All historical observations are consistent.
                </div>
              ) : (
                conflicts.map(c => (
                  <div
                    key={c.conflict_id}
                    onClick={() => setSelectedConflict(c)}
                    style={{
                      background: selectedConflict?.conflict_id === c.conflict_id ? 'rgba(239, 68, 68, 0.15)' : 'rgba(30, 41, 59, 0.4)',
                      border: selectedConflict?.conflict_id === c.conflict_id ? '1px solid #ef4444' : '1px solid rgba(255,255,255,0.06)',
                      borderRadius: '6px',
                      padding: '10px 12px',
                      marginBottom: '8px',
                      cursor: 'pointer'
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                      <span style={{ fontSize: '11px', fontWeight: 700, color: '#ef4444' }}>{c.conflict_type}</span>
                      <span style={{ fontSize: '10px', color: '#94a3b8' }}>{c.resolution_status}</span>
                    </div>
                    <div style={{ fontSize: '12px', color: '#f8fafc', marginTop: '4px' }}>
                      {c.nature_of_contradiction}
                    </div>
                    <div style={{ fontSize: '10px', color: '#64748b', marginTop: '4px' }}>
                      ID: {c.conflict_id} | Mem A: {c.memory_a_id} vs Mem B: {c.memory_b_id}
                    </div>
                  </div>
                ))
              )}

              {selectedConflict && (
                <div style={{ marginTop: '14px', borderTop: '1px solid rgba(255,255,255,0.08)', paddingTop: '12px' }}>
                  <div style={{ fontSize: '12px', fontWeight: 600, color: '#f8fafc', marginBottom: '8px' }}>
                    Submit Conflict Resolution
                  </div>
                  <div style={{ display: 'flex', gap: '8px', marginBottom: '8px' }}>
                    <select
                      value={conflictResolutionStatus}
                      onChange={e => setConflictResolutionStatus(e.target.value)}
                      style={{ background: '#1e293b', color: '#f8fafc', border: '1px solid #475569', borderRadius: '4px', padding: '4px 8px', fontSize: '11px' }}
                    >
                      <option value="RESOLVED_SUPERSEDED">RESOLVED_SUPERSEDED</option>
                      <option value="RESOLVED_COEXISTING_DIFFERING_CONTEXT">RESOLVED_COEXISTING_DIFFERING_CONTEXT</option>
                      <option value="RESOLVED_INVALIDATED_PRIOR">RESOLVED_INVALIDATED_PRIOR</option>
                    </select>
                    <input
                      type="text"
                      placeholder="Resolution notes..."
                      value={conflictResolutionNotes}
                      onChange={e => setConflictResolutionNotes(e.target.value)}
                      style={{ flex: 1, background: '#1e293b', color: '#f8fafc', border: '1px solid #475569', borderRadius: '4px', padding: '4px 8px', fontSize: '11px' }}
                    />
                  </div>
                  <button
                    onClick={handleResolveConflict}
                    style={{ background: '#ef4444', color: '#fff', border: 'none', borderRadius: '4px', padding: '6px 14px', fontSize: '11px', fontWeight: 600, cursor: 'pointer' }}
                  >
                    Resolve Conflict
                  </button>
                </div>
              )}
            </div>

            {/* Retention State Management */}
            <div style={{ background: 'rgba(15, 23, 42, 0.8)', borderRadius: '8px', padding: '14px', border: '1px solid rgba(255,255,255,0.08)' }}>
              <div style={{ fontSize: '13px', fontWeight: 600, color: '#f8fafc', marginBottom: '8px' }}>
                Memory Retention Lifecycle Management
              </div>
              <p style={{ margin: '0 0 12px 0', fontSize: '11px', color: '#94a3b8' }}>
                Manage retention transitions: ACTIVE → DEPRECATED → ARCHIVED with audit rationale.
              </p>

              {selectedMemory ? (
                <div>
                  <div style={{ background: '#1e293b', padding: '8px', borderRadius: '6px', marginBottom: '10px', fontSize: '12px' }}>
                    <div><span style={{ color: '#64748b' }}>Target Memory:</span> {selectedMemory.memory_id}</div>
                    <div><span style={{ color: '#64748b' }}>Current Retention:</span> <strong style={{ color: '#10b981' }}>{selectedMemory.retention_state}</strong></div>
                  </div>

                  <div style={{ marginBottom: '10px' }}>
                    <label style={{ fontSize: '11px', color: '#94a3b8', display: 'block', marginBottom: '4px' }}>New Retention State</label>
                    <select
                      value={retentionStateInput}
                      onChange={e => setRetentionStateInput(e.target.value)}
                      style={{ width: '100%', background: '#1e293b', color: '#f8fafc', border: '1px solid #475569', borderRadius: '4px', padding: '6px 8px', fontSize: '12px' }}
                    >
                      <option value="ACTIVE">ACTIVE</option>
                      <option value="DEPRECATED">DEPRECATED</option>
                      <option value="ARCHIVED">ARCHIVED</option>
                    </select>
                  </div>

                  <div style={{ marginBottom: '12px' }}>
                    <label style={{ fontSize: '11px', color: '#94a3b8', display: 'block', marginBottom: '4px' }}>Audit Rationale</label>
                    <textarea
                      rows={2}
                      value={retentionRationale}
                      placeholder="Explain justification for state transition..."
                      onChange={e => setRetentionRationale(e.target.value)}
                      style={{ width: '100%', background: '#1e293b', color: '#f8fafc', border: '1px solid #475569', borderRadius: '4px', padding: '6px 8px', fontSize: '12px' }}
                    />
                  </div>

                  <button
                    onClick={handleRetentionTransition}
                    style={{ background: '#3b82f6', color: '#fff', border: 'none', borderRadius: '4px', padding: '8px 16px', fontSize: '12px', fontWeight: 600, cursor: 'pointer', width: '100%' }}
                  >
                    Commit Retention Transition
                  </button>
                </div>
              ) : (
                <div style={{ color: '#64748b', fontSize: '12px', padding: '20px', textAlign: 'center' }}>
                  Select a memory in Tab 1 to manage its retention state.
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
