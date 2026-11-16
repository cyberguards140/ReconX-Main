/**
 * Horizon Stage 390 — Autonomous Research Intelligence Orchestration,
 * Decision Support & Controlled Knowledge Evolution Cockpit.
 *
 * Stage Identifier: HZN-390-RESEARCH-ORCHESTRATION
 * Safety Invariant: HZN-390-NO-IMPLICIT-EXECUTION-DECISION-ORCHESTRATION
 * Strict Offline Budget: max_offline_requests_budget = 0
 */

import React, { useState, useEffect } from 'react';
import {
  fetchStatus,
  fetchOverview,
  fetchOpportunities,
  detectOpportunities,
  generateStrategies,
  fetchDecisions,
  createDecision,
  createPlan,
  simulatePlan,
  submitApproval,
  prepareHandoff,
  evaluateOutcome,
  fetchExplanation
} from '../api/researchOrchestration';

export default function ResearchOrchestrationCockpit() {
  const [activeTab, setActiveTab] = useState('opportunities');
  const [statusData, setStatusData] = useState(null);
  const [overview, setOverview] = useState(null);
  const [opportunities, setOpportunities] = useState([]);
  const [selectedOpportunity, setSelectedOpportunity] = useState(null);
  const [candidateStrategies, setCandidateStrategies] = useState([]);
  const [decisions, setDecisions] = useState([]);
  const [selectedDecision, setSelectedDecision] = useState(null);
  const [simulationResult, setSimulationResult] = useState(null);
  const [explanation, setExplanation] = useState(null);
  const [loading, setLoading] = useState(false);
  const [actionMessage, setActionMessage] = useState(null);

  useEffect(() => {
    loadInitialData();
  }, []);

  const loadInitialData = async () => {
    setLoading(true);
    try {
      const [st, ov, opps, decs] = await Promise.all([
        fetchStatus(),
        fetchOverview(),
        fetchOpportunities(),
        fetchDecisions()
      ]);
      setStatusData(st);
      setOverview(ov);
      setOpportunities(opps);
      if (opps && opps.length > 0) {
        setSelectedOpportunity(opps[0]);
      }
      setDecisions(decs);
      if (decs && decs.length > 0) {
        setSelectedDecision(decs[0]);
      }
    } catch (err) {
      console.error('Error loading initial data:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleTriggerDetection = async () => {
    setLoading(true);
    try {
      const detected = await detectOpportunities({
        assets: [{ id: 'target-api.corp', name: 'target-api.corp', type: 'service' }]
      });
      setOpportunities(detected);
      if (detected.length > 0) setSelectedOpportunity(detected[0]);
      setActionMessage('Successfully refreshed research opportunities.');
    } catch (err) {
      setActionMessage('Detection error: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleGenerateStrategies = async (oppId) => {
    setLoading(true);
    try {
      const res = await generateStrategies(oppId);
      setCandidateStrategies(res);
      setActiveTab('strategies');
      setActionMessage(`Derived and evaluated ${res.length} candidate strategies.`);
    } catch (err) {
      setActionMessage('Strategy error: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateDecisionAndPlan = async (oppId, strategyId) => {
    setLoading(true);
    try {
      const dec = await createDecision({ opportunity_id: oppId, title: `Orchestration Plan for ${oppId}` });
      await createPlan(dec.decision_id, { strategy_id: strategyId, target_scope: selectedOpportunity ? selectedOpportunity.target_asset_ids : [] });
      const updatedDecs = await fetchDecisions();
      setDecisions(updatedDecs);
      const match = updatedDecs.find(d => d.decision_id === dec.decision_id) || dec;
      setSelectedDecision(match);
      setActiveTab('planning');
      setActionMessage(`Created Decision ${dec.decision_id} with synthesized plan.`);
    } catch (err) {
      setActionMessage('Plan creation error: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleSimulate = async (decisionId) => {
    setLoading(true);
    try {
      const sim = await simulatePlan(decisionId);
      setSimulationResult(sim);
      setActiveTab('simulation');
      setActionMessage(`Plan simulation completed: ${sim.readiness_status} (Packets: 0).`);
    } catch (err) {
      setActionMessage('Simulation error: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleApprove = async (decisionId, decisionType) => {
    setLoading(true);
    try {
      const appr = await submitApproval(decisionId, {
        decision: decisionType,
        rationale: `Human operator decision ${decisionType} recorded via cockpit.`,
        reviewer: 'operator-local'
      });
      const updatedDecs = await fetchDecisions();
      setDecisions(updatedDecs);
      const updated = updatedDecs.find(d => d.decision_id === decisionId);
      if (updated) setSelectedDecision(updated);
      setActionMessage(`Recorded approval ${appr.approval_id} (Audit Hash: ${appr.audit_hash.substring(0, 10)}...).`);
    } catch (err) {
      setActionMessage('Approval error: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleHandoff = async (decisionId) => {
    setLoading(true);
    try {
      const hnd = await prepareHandoff(decisionId, {
        operator_id: 'operator-local',
        authorized_scope: selectedDecision ? selectedDecision.target_asset_ids : []
      });
      const updatedDecs = await fetchDecisions();
      setDecisions(updatedDecs);
      const updated = updatedDecs.find(d => d.decision_id === decisionId);
      if (updated) setSelectedDecision(updated);
      setActionMessage(`Authorized handoff prepared: ${hnd.handoff_id} -> ${hnd.workflow_plan_id}.`);
    } catch (err) {
      setActionMessage('Handoff error: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleExplain = async (decisionId) => {
    setLoading(true);
    try {
      const exp = await fetchExplanation(decisionId);
      setExplanation(exp);
      setActionMessage('Generated decision explanation chain.');
    } catch (err) {
      setActionMessage('Explain error: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{
      background: 'rgba(10, 15, 29, 0.95)',
      color: '#e2e8f0',
      padding: '24px',
      borderRadius: '12px',
      border: '1px solid rgba(59, 130, 246, 0.25)',
      boxShadow: '0 8px 32px rgba(0, 0, 0, 0.4)',
      fontFamily: 'Inter, system-ui, sans-serif'
    }}>
      {/* Header & Invariants Banner */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <span style={{
              background: 'linear-gradient(135deg, #3b82f6, #8b5cf6)',
              color: '#fff',
              fontSize: '11px',
              fontWeight: 700,
              padding: '4px 8px',
              borderRadius: '6px',
              letterSpacing: '0.05em'
            }}>
              STAGE 390
            </span>
            <h2 style={{ margin: 0, fontSize: '20px', fontWeight: 600, color: '#f8fafc' }}>
              Autonomous Research Intelligence Orchestration & Decision Support
            </h2>
          </div>
          <p style={{ margin: '6px 0 0 0', fontSize: '13px', color: '#94a3b8' }}>
            Connecting opportunity detection, multi-criteria strategy prioritization, offline plan simulation, and versioned human approvals.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '10px' }}>
          <button
            onClick={handleTriggerDetection}
            disabled={loading}
            style={{
              background: '#2563eb',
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
            <span>↻</span> Detect Opportunities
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
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px' }}>Human approval strictly mandatory</div>
        </div>
        <div style={{ background: 'rgba(30, 41, 59, 0.6)', padding: '12px', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.06)' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase' }}>Offline Request Budget</div>
          <div style={{ fontSize: '13px', fontWeight: 600, color: '#4ade80', marginTop: '4px' }}>0 Packets Dispatched</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px' }}>max_offline_requests_budget = 0</div>
        </div>
        <div style={{ background: 'rgba(30, 41, 59, 0.6)', padding: '12px', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.06)' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase' }}>Active Opportunities</div>
          <div style={{ fontSize: '13px', fontWeight: 600, color: '#f59e0b', marginTop: '4px' }}>
            {overview ? overview.total_opportunities_detected : opportunities.length} Discovered
          </div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px' }}>
            {overview ? overview.high_priority_evidence_gaps : 0} High-Priority Gaps
          </div>
        </div>
        <div style={{ background: 'rgba(30, 41, 59, 0.6)', padding: '12px', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.06)' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase' }}>Approved Plans</div>
          <div style={{ fontSize: '13px', fontWeight: 600, color: '#a855f7', marginTop: '4px' }}>
            {overview ? overview.approved_plans_count : 0} Active Seals
          </div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px' }}>Cryptographically bound hash</div>
        </div>
      </div>

      {actionMessage && (
        <div style={{
          background: 'rgba(59, 130, 246, 0.15)',
          border: '1px solid rgba(59, 130, 246, 0.4)',
          color: '#93c5fd',
          padding: '10px 14px',
          borderRadius: '6px',
          fontSize: '13px',
          marginBottom: '16px'
        }}>
          {actionMessage}
        </div>
      )}

      {/* Cockpit Navigation Tabs */}
      <div style={{
        display: 'flex',
        borderBottom: '1px solid rgba(255, 255, 255, 0.1)',
        marginBottom: '16px',
        gap: '8px'
      }}>
        {[
          { id: 'opportunities', label: '1. Opportunity Explorer' },
          { id: 'strategies', label: '2. Strategy Suitability & Prioritization' },
          { id: 'planning', label: '3. Investigation Plan & DAG' },
          { id: 'simulation', label: '4. Offline Simulation' },
          { id: 'governance', label: '5. Human Review & Execution Handoff' }
        ].map(tab => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            style={{
              background: activeTab === tab.id ? 'rgba(59, 130, 246, 0.2)' : 'transparent',
              color: activeTab === tab.id ? '#60a5fa' : '#94a3b8',
              border: 'none',
              borderBottom: activeTab === tab.id ? '2px solid #3b82f6' : '2px solid transparent',
              padding: '10px 16px',
              cursor: 'pointer',
              fontSize: '13px',
              fontWeight: 500,
              transition: 'all 0.15s ease'
            }}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab 1: Opportunity Explorer */}
      {activeTab === 'opportunities' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
          <div>
            <h4 style={{ margin: '0 0 12px 0', fontSize: '14px', color: '#cbd5e1' }}>Detected Opportunities</h4>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', maxHeight: '420px', overflowY: 'auto' }}>
              {opportunities.map(opp => (
                <div
                  key={opp.opportunity_id}
                  onClick={() => setSelectedOpportunity(opp)}
                  style={{
                    padding: '12px',
                    borderRadius: '8px',
                    background: selectedOpportunity && selectedOpportunity.opportunity_id === opp.opportunity_id
                      ? 'rgba(59, 130, 246, 0.18)'
                      : 'rgba(30, 41, 59, 0.5)',
                    border: selectedOpportunity && selectedOpportunity.opportunity_id === opp.opportunity_id
                      ? '1px solid #3b82f6'
                      : '1px solid rgba(255, 255, 255, 0.05)',
                    cursor: 'pointer'
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{
                      fontSize: '11px',
                      fontWeight: 600,
                      padding: '2px 6px',
                      borderRadius: '4px',
                      background: opp.category === 'COVERAGE_GAP' ? '#1e3a8a' : opp.category === 'EVIDENCE_GAP' ? '#831843' : '#14532d',
                      color: '#e2e8f0'
                    }}>
                      {opp.category}
                    </span>
                    <span style={{ fontSize: '11px', color: '#94a3b8' }}>
                      Value: {(opp.potential_research_value * 100).toFixed(0)}%
                    </span>
                  </div>
                  <div style={{ fontSize: '13px', fontWeight: 600, color: '#f1f5f9', marginTop: '6px' }}>
                    {opp.title}
                  </div>
                  <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '4px', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                    {opp.description}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div>
            <h4 style={{ margin: '0 0 12px 0', fontSize: '14px', color: '#cbd5e1' }}>Opportunity Detail & Actions</h4>
            {selectedOpportunity ? (
              <div style={{ background: 'rgba(30, 41, 59, 0.6)', padding: '16px', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.08)' }}>
                <div style={{ fontSize: '16px', fontWeight: 600, color: '#f8fafc' }}>{selectedOpportunity.title}</div>
                <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '4px' }}>ID: {selectedOpportunity.opportunity_id}</div>
                <div style={{ marginTop: '12px', fontSize: '13px', color: '#cbd5e1', lineHeight: '1.5' }}>
                  {selectedOpportunity.description}
                </div>
                <div style={{ marginTop: '14px', display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
                  <div style={{ background: 'rgba(15, 23, 42, 0.6)', padding: '8px', borderRadius: '6px' }}>
                    <span style={{ fontSize: '11px', color: '#94a3b8' }}>Confidence:</span>
                    <div style={{ fontSize: '14px', fontWeight: 600, color: '#38bdf8' }}>
                      {(selectedOpportunity.confidence_score * 100).toFixed(1)}%
                    </div>
                  </div>
                  <div style={{ background: 'rgba(15, 23, 42, 0.6)', padding: '8px', borderRadius: '6px' }}>
                    <span style={{ fontSize: '11px', color: '#94a3b8' }}>Targets:</span>
                    <div style={{ fontSize: '13px', color: '#e2e8f0' }}>
                      {selectedOpportunity.target_asset_ids.join(', ') || 'Global'}
                    </div>
                  </div>
                </div>

                <div style={{ marginTop: '14px', padding: '10px', background: 'rgba(15, 23, 42, 0.5)', borderRadius: '6px' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase' }}>Suggested Next Step</div>
                  <div style={{ fontSize: '13px', color: '#fcd34d', marginTop: '2px' }}>
                    {selectedOpportunity.suggested_next_step}
                  </div>
                </div>

                <div style={{ marginTop: '20px' }}>
                  <button
                    onClick={() => handleGenerateStrategies(selectedOpportunity.opportunity_id)}
                    disabled={loading}
                    style={{
                      width: '100%',
                      background: 'linear-gradient(135deg, #2563eb, #7c3aed)',
                      color: '#fff',
                      border: 'none',
                      padding: '10px',
                      borderRadius: '6px',
                      cursor: 'pointer',
                      fontSize: '13px',
                      fontWeight: 600
                    }}
                  >
                    Generate & Prioritize Strategies →
                  </button>
                </div>
              </div>
            ) : (
              <div style={{ color: '#64748b', fontSize: '13px' }}>Select an opportunity from the left panel.</div>
            )}
          </div>
        </div>
      )}

      {/* Tab 2: Strategy Suitability & Prioritization */}
      {activeTab === 'strategies' && (
        <div>
          <h4 style={{ margin: '0 0 14px 0', fontSize: '14px', color: '#cbd5e1' }}>
            Candidate Strategies (9-Dimensional Suitability Evaluation)
          </h4>
          {candidateStrategies.length === 0 ? (
            <div style={{ color: '#64748b', fontSize: '13px', padding: '20px', textAlign: 'center' }}>
              No candidate strategies derived yet. Select an opportunity and click "Generate Strategies".
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              {candidateStrategies.map(({ strategy, evaluation }) => (
                <div
                  key={strategy.strategy_id}
                  style={{
                    background: 'rgba(30, 41, 59, 0.5)',
                    padding: '16px',
                    borderRadius: '8px',
                    border: evaluation.is_eligible ? '1px solid rgba(59, 130, 246, 0.3)' : '1px solid rgba(239, 68, 68, 0.3)'
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <span style={{
                          background: evaluation.is_eligible ? '#065f46' : '#7f1d1d',
                          color: '#fff',
                          fontSize: '11px',
                          padding: '2px 8px',
                          borderRadius: '4px'
                        }}>
                          {evaluation.is_eligible ? 'ELIGIBLE' : 'BLOCKED'}
                        </span>
                        <span style={{ fontSize: '15px', fontWeight: 600, color: '#f8fafc' }}>
                          {strategy.name}
                        </span>
                        <span style={{ fontSize: '11px', color: '#94a3b8' }}>
                          ({strategy.strategy_type})
                        </span>
                      </div>
                      <div style={{ fontSize: '13px', color: '#94a3b8', marginTop: '4px' }}>
                        Objective: {strategy.objective}
                      </div>
                    </div>
                    <div style={{ textAlign: 'right' }}>
                      <div style={{ fontSize: '11px', color: '#94a3b8' }}>Suitability Score</div>
                      <div style={{ fontSize: '20px', fontWeight: 700, color: evaluation.is_eligible ? '#34d399' : '#f87171' }}>
                        {evaluation.overall_suitability_score.toFixed(1)} / 100
                      </div>
                    </div>
                  </div>

                  {/* 9 Dimensions Mini Grid */}
                  <div style={{
                    display: 'grid',
                    gridTemplateColumns: 'repeat(5, 1fr)',
                    gap: '8px',
                    marginTop: '12px',
                    background: 'rgba(15, 23, 42, 0.4)',
                    padding: '10px',
                    borderRadius: '6px'
                  }}>
                    {evaluation.dimension_scores && Object.entries(evaluation.dimension_scores).slice(0, 5).map(([dim, score]) => (
                      <div key={dim} style={{ textAlign: 'center' }}>
                        <div style={{ fontSize: '10px', color: '#94a3b8' }}>{dim.replace(/_/g, ' ')}</div>
                        <div style={{ fontSize: '13px', fontWeight: 600, color: '#38bdf8', marginTop: '2px' }}>
                          {score.toFixed(0)}%
                        </div>
                      </div>
                    ))}
                  </div>

                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '14px' }}>
                    <div style={{ fontSize: '12px', color: '#64748b' }}>
                      Budget: {strategy.estimated_request_budget} reqs | Duration: {strategy.estimated_duration_seconds}s | Capabilities: {strategy.required_capabilities.join(', ')}
                    </div>
                    {evaluation.is_eligible && (
                      <button
                        onClick={() => handleCreateDecisionAndPlan(strategy.opportunity_id, strategy.strategy_id)}
                        disabled={loading}
                        style={{
                          background: '#10b981',
                          color: '#fff',
                          border: 'none',
                          padding: '6px 14px',
                          borderRadius: '6px',
                          cursor: 'pointer',
                          fontSize: '12px',
                          fontWeight: 600
                        }}
                      >
                        Synthesize Plan →
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab 3: Investigation Plan & DAG */}
      {activeTab === 'planning' && (
        <div>
          <h4 style={{ margin: '0 0 14px 0', fontSize: '14px', color: '#cbd5e1' }}>
            Structured Investigation Plan & DAG Dependency Ordering
          </h4>
          {selectedDecision ? (
            <div style={{ background: 'rgba(30, 41, 59, 0.6)', padding: '16px', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.08)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div>
                  <span style={{ fontSize: '12px', color: '#94a3b8' }}>Decision: {selectedDecision.decision_id}</span>
                  <div style={{ fontSize: '16px', fontWeight: 600, color: '#f8fafc', marginTop: '2px' }}>
                    {selectedDecision.title}
                  </div>
                </div>
                <div style={{
                  background: 'rgba(59, 130, 246, 0.2)',
                  color: '#60a5fa',
                  padding: '4px 10px',
                  borderRadius: '6px',
                  fontSize: '12px',
                  fontWeight: 600
                }}>
                  Status: {selectedDecision.lifecycle_status}
                </div>
              </div>

              <div style={{ marginTop: '16px', padding: '12px', background: 'rgba(15, 23, 42, 0.6)', borderRadius: '6px' }}>
                <div style={{ fontSize: '12px', color: '#94a3b8' }}>Plan Reference</div>
                <div style={{ fontSize: '14px', fontWeight: 600, color: '#e2e8f0', marginTop: '2px' }}>
                  {selectedDecision.plan_id || 'Plan Synthesis Ready'} (Version: {selectedDecision.plan_version || 1})
                </div>
              </div>

              <div style={{ display: 'flex', gap: '10px', marginTop: '20px' }}>
                <button
                  onClick={() => handleSimulate(selectedDecision.decision_id)}
                  disabled={loading}
                  style={{
                    background: '#2563eb',
                    color: '#fff',
                    border: 'none',
                    padding: '8px 16px',
                    borderRadius: '6px',
                    cursor: 'pointer',
                    fontSize: '13px',
                    fontWeight: 600
                  }}
                >
                  Simulate Plan Offline (0 Packets) →
                </button>
                <button
                  onClick={() => handleExplain(selectedDecision.decision_id)}
                  disabled={loading}
                  style={{
                    background: 'rgba(255,255,255,0.08)',
                    color: '#e2e8f0',
                    border: '1px solid rgba(255,255,255,0.15)',
                    padding: '8px 16px',
                    borderRadius: '6px',
                    cursor: 'pointer',
                    fontSize: '13px',
                    fontWeight: 500
                  }}
                >
                  Generate Decision Explanation
                </button>
              </div>
            </div>
          ) : (
            <div style={{ color: '#64748b', fontSize: '13px' }}>No active research decision selected.</div>
          )}

          {explanation && (
            <div style={{ marginTop: '20px', background: 'rgba(15, 23, 42, 0.7)', padding: '16px', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.08)' }}>
              <div style={{ fontSize: '14px', fontWeight: 600, color: '#38bdf8', marginBottom: '8px' }}>
                Decision Explanation Rationale
              </div>
              <pre style={{ whiteSpace: 'pre-wrap', fontSize: '12px', color: '#cbd5e1', lineHeight: '1.5' }}>
                {explanation.markdown_report}
              </pre>
            </div>
          )}
        </div>
      )}

      {/* Tab 4: Offline Simulation */}
      {activeTab === 'simulation' && (
        <div>
          <h4 style={{ margin: '0 0 14px 0', fontSize: '14px', color: '#cbd5e1' }}>
            Pre-Execution Simulation Results (Strict Offline Verification)
          </h4>
          {simulationResult ? (
            <div style={{ background: 'rgba(30, 41, 59, 0.6)', padding: '16px', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.08)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div>
                  <span style={{ fontSize: '12px', color: '#94a3b8' }}>Simulation ID: {simulationResult.simulation_id}</span>
                  <div style={{ fontSize: '18px', fontWeight: 700, color: simulationResult.is_executable ? '#34d399' : '#f87171', marginTop: '4px' }}>
                    {simulationResult.readiness_status}
                  </div>
                </div>
                <div style={{ textAlign: 'right' }}>
                  <span style={{ fontSize: '11px', color: '#94a3b8' }}>Target Packets Dispatched</span>
                  <div style={{ fontSize: '18px', fontWeight: 700, color: '#38bdf8' }}>
                    {simulationResult.actual_requests_dispatched} (Invariant 0)
                  </div>
                </div>
              </div>

              <div style={{ marginTop: '16px', display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '10px' }}>
                <div style={{ background: 'rgba(15, 23, 42, 0.6)', padding: '10px', borderRadius: '6px' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>Capability Verification</div>
                  <div style={{ fontSize: '13px', fontWeight: 600, color: '#4ade80', marginTop: '4px' }}>
                    {Object.values(simulationResult.capability_check_results || {}).every(Boolean) ? 'All Satisfied' : 'Deficit Detected'}
                  </div>
                </div>
                <div style={{ background: 'rgba(15, 23, 42, 0.6)', padding: '10px', borderRadius: '6px' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>Cycle Safety</div>
                  <div style={{ fontSize: '13px', fontWeight: 600, color: '#4ade80', marginTop: '4px' }}>
                    {simulationResult.dependency_cycle_detected ? 'Cycle Detected' : 'DAG Verified'}
                  </div>
                </div>
                <div style={{ background: 'rgba(15, 23, 42, 0.6)', padding: '10px', borderRadius: '6px' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>Sandbox Mode</div>
                  <div style={{ fontSize: '13px', fontWeight: 600, color: '#38bdf8', marginTop: '4px' }}>
                    Strict Offline (True)
                  </div>
                </div>
              </div>

              {simulationResult.simulation_notes && simulationResult.simulation_notes.length > 0 && (
                <div style={{ marginTop: '14px', padding: '10px', background: 'rgba(15, 23, 42, 0.4)', borderRadius: '6px' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase' }}>Simulation Notes</div>
                  <ul style={{ margin: '6px 0 0 16px', padding: 0, fontSize: '12px', color: '#cbd5e1' }}>
                    {simulationResult.simulation_notes.map((note, idx) => (
                      <li key={idx}>{note}</li>
                    ))}
                  </ul>
                </div>
              )}

              <div style={{ marginTop: '20px' }}>
                <button
                  onClick={() => setActiveTab('governance')}
                  style={{
                    background: '#10b981',
                    color: '#fff',
                    border: 'none',
                    padding: '8px 16px',
                    borderRadius: '6px',
                    cursor: 'pointer',
                    fontSize: '13px',
                    fontWeight: 600
                  }}
                >
                  Proceed to Human Review & Approval Workspace →
                </button>
              </div>
            </div>
          ) : (
            <div style={{ color: '#64748b', fontSize: '13px' }}>No simulation results available yet. Run simulation from Tab 3.</div>
          )}
        </div>
      )}

      {/* Tab 5: Human Review & Execution Handoff */}
      {activeTab === 'governance' && (
        <div>
          <h4 style={{ margin: '0 0 14px 0', fontSize: '14px', color: '#cbd5e1' }}>
            Human Review Workspace, Cryptographic Proposal Sealing & Authorized Execution Handoff
          </h4>
          {selectedDecision ? (
            <div style={{ background: 'rgba(30, 41, 59, 0.6)', padding: '16px', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.08)' }}>
              <div style={{ fontSize: '16px', fontWeight: 600, color: '#f8fafc' }}>
                Reviewing Decision: {selectedDecision.title}
              </div>
              <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '4px' }}>
                Lifecycle Status: <span style={{ color: '#60a5fa', fontWeight: 600 }}>{selectedDecision.lifecycle_status}</span> | Approval ID: {selectedDecision.active_approval_id || 'None'}
              </div>

              <div style={{
                background: 'rgba(15, 23, 42, 0.6)',
                padding: '12px',
                borderRadius: '6px',
                marginTop: '16px',
                borderLeft: '3px solid #3b82f6'
              }}>
                <div style={{ fontSize: '12px', fontWeight: 600, color: '#93c5fd' }}>
                  Cryptographic Proposal Binding Notice
                </div>
                <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '4px', lineHeight: '1.4' }}>
                  Human approval is cryptographically locked to the exact SHA-256 content hash of the plan. Any subsequent edits to targets, stages, or request budgets will automatically invalidate the approval seal.
                </div>
              </div>

              {/* Review Buttons */}
              <div style={{ display: 'flex', gap: '10px', marginTop: '20px' }}>
                <button
                  onClick={() => handleApprove(selectedDecision.decision_id, 'APPROVE')}
                  disabled={loading}
                  style={{
                    background: '#10b981',
                    color: '#fff',
                    border: 'none',
                    padding: '8px 16px',
                    borderRadius: '6px',
                    cursor: 'pointer',
                    fontSize: '13px',
                    fontWeight: 600
                  }}
                >
                  ✓ Approve Plan (Cryptographic Seal)
                </button>
                <button
                  onClick={() => handleApprove(selectedDecision.decision_id, 'REQUEST_REVISION')}
                  disabled={loading}
                  style={{
                    background: '#f59e0b',
                    color: '#fff',
                    border: 'none',
                    padding: '8px 16px',
                    borderRadius: '6px',
                    cursor: 'pointer',
                    fontSize: '13px',
                    fontWeight: 600
                  }}
                >
                  Request Revision
                </button>
                <button
                  onClick={() => handleApprove(selectedDecision.decision_id, 'REJECT')}
                  disabled={loading}
                  style={{
                    background: '#ef4444',
                    color: '#fff',
                    border: 'none',
                    padding: '8px 16px',
                    borderRadius: '6px',
                    cursor: 'pointer',
                    fontSize: '13px',
                    fontWeight: 600
                  }}
                >
                  Reject
                </button>
              </div>

              {/* Handoff Section */}
              {selectedDecision.lifecycle_status === 'APPROVED' && (
                <div style={{ marginTop: '24px', paddingTop: '16px', borderTop: '1px solid rgba(255,255,255,0.1)' }}>
                  <div style={{ fontSize: '14px', fontWeight: 600, color: '#f8fafc' }}>
                    Authorized Execution Handoff
                  </div>
                  <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '4px' }}>
                    Transition approved plan to downstream workflow execution engine. Scope and authorization are revalidated dynamically at handoff time.
                  </div>

                  <div style={{ marginTop: '12px' }}>
                    <button
                      onClick={() => handleHandoff(selectedDecision.decision_id)}
                      disabled={loading}
                      style={{
                        background: '#8b5cf6',
                        color: '#fff',
                        border: 'none',
                        padding: '8px 16px',
                        borderRadius: '6px',
                        cursor: 'pointer',
                        fontSize: '13px',
                        fontWeight: 600
                      }}
                    >
                      Prepare Authorized Execution Handoff →
                    </button>
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div style={{ color: '#64748b', fontSize: '13px' }}>Select an active decision to manage human review.</div>
          )}
        </div>
      )}
    </div>
  );
}
