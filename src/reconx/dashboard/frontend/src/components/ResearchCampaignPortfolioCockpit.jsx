/**
 * Horizon Stage 400: Research Campaign Portfolio Intelligence & Strategic Coordination Cockpit
 *
 * Provides a unified cockpit for Cross-Campaign Coordination, Relationship Discovery,
 * Duplicate/Overlap Governance, Evidence Reuse Intelligence, Dependency Blockers,
 * Non-Executing Optimization Simulations, Contradiction Governance, and Cross-Campaign Learning.
 *
 * Stage Identifier: HZN-400-PORTFOLIO-INTELLIGENCE
 * Safety Invariant: HZN-400-PORTFOLIO-INTELLIGENCE-SAFETY (max_offline_requests_budget = 0)
 */

import React, { useState, useEffect } from 'react';
import {
  Shield,
  Layers,
  AlertTriangle,
  CheckCircle,
  Clock,
  FileText,
  Search,
  Filter,
  RefreshCw,
  ChevronRight,
  Lock,
  GitFork,
  Activity,
  Award,
  PlaySquare,
  Sparkles,
  TrendingUp,
  TrendingDown,
  Repeat,
  AlertCircle,
  HelpCircle,
} from 'lucide-react';

import {
  fetchStage400Status,
  fetchSnapshots,
  createSnapshot,
  fetchRelationships,
  fetchOverlaps,
  fetchEvidenceReuse,
  reviewEvidenceReuse,
  fetchPriorities,
  fetchSimulations,
  runSimulation,
  fetchContradictions,
  reviewContradiction,
  fetchRecommendations,
  reviewRecommendation,
  fetchLearningRecords,
  fetchWorkload,
  fetchAISummary,
  fetchSimulationExplanation,
} from '../api/campaignPortfolioIntelligence';

export default function ResearchCampaignPortfolioCockpit() {
  const [activeTab, setActiveTab] = useState('priorities');
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [status, setStatus] = useState(null);
  const [aiSummary, setAiSummary] = useState(null);
  const [workload, setWorkload] = useState(null);
  const [priorities, setPriorities] = useState([]);
  const [relationships, setRelationships] = useState([]);
  const [overlaps, setOverlaps] = useState([]);
  const [evidenceReuse, setEvidenceReuse] = useState([]);
  const [simulations, setSimulations] = useState([]);
  const [contradictions, setContradictions] = useState([]);
  const [recommendations, setRecommendations] = useState([]);
  const [learnings, setLearnings] = useState([]);

  // Simulation controls
  const [selectedStrategy, setSelectedStrategy] = useState('DEPENDENCY_AWARE');
  const [simulationNotes, setSimulationNotes] = useState('');
  const [simulating, setSimulating] = useState(false);
  const [activeSimulation, setActiveSimulation] = useState(null);
  const [simulationExplanation, setSimulationExplanation] = useState(null);

  // Filters
  const [relFilter, setRelFilter] = useState('');
  const [recFilter, setRecFilter] = useState('');
  const [searchQuery, setSearchQuery] = useState('');

  const loadAllData = async () => {
    try {
      setRefreshing(true);
      const [
        statusRes,
        summaryRes,
        workloadRes,
        prioritiesRes,
        relationshipsRes,
        overlapsRes,
        reuseRes,
        simsRes,
        contradictionsRes,
        recsRes,
        learningsRes,
      ] = await Promise.all([
        fetchStage400Status(),
        fetchAISummary(),
        fetchWorkload(),
        fetchPriorities(),
        fetchRelationships(),
        fetchOverlaps(),
        fetchEvidenceReuse(),
        fetchSimulations(),
        fetchContradictions(),
        fetchRecommendations(),
        fetchLearningRecords(),
      ]);

      setStatus(statusRes);
      setAiSummary(summaryRes);
      setWorkload(workloadRes);
      setPriorities(prioritiesRes || []);
      setRelationships(relationshipsRes || []);
      setOverlaps(overlapsRes || []);
      setEvidenceReuse(reuseRes || []);
      setSimulations(simsRes || []);
      if (simsRes && simsRes.length > 0) {
        setActiveSimulation(simsRes[0]);
      }
      setContradictions(contradictionsRes || []);
      setRecommendations(recsRes || []);
      setLearnings(learningsRes || []);
    } catch (err) {
      console.error('[Stage 400 Cockpit] Failed to load portfolio data:', err);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    loadAllData();
  }, []);

  useEffect(() => {
    if (activeSimulation?.simulation_id) {
      fetchSimulationExplanation(activeSimulation.simulation_id).then((exp) => {
        setSimulationExplanation(exp);
      });
    }
  }, [activeSimulation]);

  const handleTakeSnapshot = async () => {
    try {
      setRefreshing(true);
      await createSnapshot();
      await loadAllData();
    } catch (err) {
      alert(`Snapshot creation failed: ${err.message}`);
    } finally {
      setRefreshing(false);
    }
  };

  const handleRunSimulation = async () => {
    try {
      setSimulating(true);
      const newSim = await runSimulation(selectedStrategy, simulationNotes);
      setActiveSimulation(newSim);
      await loadAllData();
    } catch (err) {
      alert(`Simulation failed: ${err.message}`);
    } finally {
      setSimulating(false);
    }
  };

  const handleReviewRecommendation = async (recId, decision) => {
    try {
      await reviewRecommendation(recId, {
        decision,
        notes: `Operator decision: ${decision} via Portfolio Cockpit`,
      });
      await loadAllData();
    } catch (err) {
      alert(`Failed to review recommendation: ${err.message}`);
    }
  };

  const handleReviewEvidenceReuse = async (reuseId, decision) => {
    try {
      await reviewEvidenceReuse(reuseId, {
        decision,
        notes: `Operator decision: ${decision} via Portfolio Cockpit`,
      });
      await loadAllData();
    } catch (err) {
      alert(`Failed to review evidence reuse: ${err.message}`);
    }
  };

  const handleReviewContradiction = async (contraId, resolution) => {
    try {
      await reviewContradiction(contraId, {
        resolution,
        notes: `Operator resolution: ${resolution} via Portfolio Cockpit`,
      });
      await loadAllData();
    } catch (err) {
      alert(`Failed to resolve contradiction: ${err.message}`);
    }
  };

  if (loading) {
    return (
      <div style={{ padding: '40px', textAlign: 'center', color: '#94a3b8' }}>
        <RefreshCw size={28} className="animate-spin" style={{ margin: '0 auto 16px' }} />
        <div>Loading Stage 400 Research Portfolio Intelligence...</div>
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px', fontFamily: 'inherit', color: '#f1f5f9' }}>
      {/* Top Banner / Cockpit Header */}
      <div
        style={{
          background: 'linear-gradient(135deg, #0f172a 0%, #1e293b 100%)',
          border: '1px solid #334155',
          borderRadius: '10px',
          padding: '20px 24px',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '16px',
        }}
      >
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '6px' }}>
            <Layers size={22} color="#38bdf8" />
            <h2 style={{ margin: 0, fontSize: '20px', fontWeight: 700, color: '#f8fafc' }}>
              Stage 400: Research Campaign Portfolio Intelligence
            </h2>
            <span
              style={{
                fontSize: '11px',
                fontWeight: 600,
                background: '#0369a1',
                color: '#e0f2fe',
                padding: '2px 8px',
                borderRadius: '4px',
                textTransform: 'uppercase',
              }}
            >
              HZN-400
            </span>
          </div>
          <div style={{ fontSize: '13px', color: '#94a3b8', display: 'flex', alignItems: 'center', gap: '16px', flexWrap: 'wrap' }}>
            <span>Cross-Campaign Coordination, Strategic Prioritization & Longitudinal Learning</span>
            <span style={{ display: 'flex', alignItems: 'center', gap: '4px', color: '#10b981' }}>
              <Shield size={14} /> HZN-400-PORTFOLIO-INTELLIGENCE-SAFETY
            </span>
            <span style={{ display: 'flex', alignItems: 'center', gap: '4px', color: '#38bdf8' }}>
              <Lock size={14} /> offline_budget: 0 (local-only)
            </span>
          </div>
        </div>

        <div style={{ display: 'flex', gap: '10px' }}>
          <button
            onClick={loadAllData}
            disabled={refreshing}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '8px 14px',
              background: '#1e293b',
              border: '1px solid #475569',
              borderRadius: '6px',
              color: '#e2e8f0',
              cursor: 'pointer',
              fontSize: '13px',
              fontWeight: 500,
            }}
          >
            <RefreshCw size={14} className={refreshing ? 'animate-spin' : ''} />
            Refresh
          </button>
          <button
            onClick={handleTakeSnapshot}
            disabled={refreshing}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '8px 16px',
              background: '#0284c7',
              border: 'none',
              borderRadius: '6px',
              color: '#ffffff',
              cursor: 'pointer',
              fontSize: '13px',
              fontWeight: 600,
            }}
          >
            <Activity size={14} /> Capture Portfolio Snapshot
          </button>
        </div>
      </div>

      {/* AI Qualitative Summary & Safety Guard Card */}
      {aiSummary && (
        <div
          style={{
            background: 'rgba(30, 41, 59, 0.7)',
            border: '1px solid #334155',
            borderRadius: '8px',
            padding: '16px 20px',
            display: 'flex',
            flexDirection: 'column',
            gap: '8px',
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '13px', fontWeight: 600, color: '#38bdf8' }}>
              <Sparkles size={16} /> AI Executive Strategic Assessment
            </span>
            <span
              style={{
                fontSize: '11px',
                color: '#64748b',
                background: '#0f172a',
                padding: '2px 8px',
                borderRadius: '4px',
                border: '1px solid #1e293b',
              }}
            >
              {aiSummary.epistemic_category}
            </span>
          </div>
          <div style={{ fontSize: '14px', color: '#cbd5e1', lineHeight: '1.5' }}>
            {aiSummary.executive_summary}
          </div>
          <div style={{ fontSize: '11px', color: '#94a3b8', fontStyle: 'italic', marginTop: '4px' }}>
            Posture: <strong style={{ color: '#f59e0b' }}>{aiSummary.workload_posture}</strong> — {aiSummary.disclaimer}
          </div>
        </div>
      )}

      {/* KPI Overview Grid */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
          gap: '12px',
        }}
      >
        <div style={{ background: '#1e293b', padding: '14px', borderRadius: '8px', border: '1px solid #334155' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase' }}>Campaigns Total</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#f8fafc', marginTop: '4px' }}>
            {workload?.total_campaigns ?? status?.campaigns_total ?? 15}
          </div>
          <div style={{ fontSize: '12px', color: '#10b981', marginTop: '2px' }}>
            {workload?.active_campaigns ?? 4} active investigations
          </div>
        </div>

        <div style={{ background: '#1e293b', padding: '14px', borderRadius: '8px', border: '1px solid #334155' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase' }}>Cross-Relationships</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#38bdf8', marginTop: '4px' }}>
            {relationships.length}
          </div>
          <div style={{ fontSize: '12px', color: '#64748b', marginTop: '2px' }}>across 12 categories</div>
        </div>

        <div style={{ background: '#1e293b', padding: '14px', borderRadius: '8px', border: '1px solid #334155' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase' }}>Overlaps / Duplicates</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#f59e0b', marginTop: '4px' }}>
            {overlaps.length}
          </div>
          <div style={{ fontSize: '12px', color: '#64748b', marginTop: '2px' }}>non-destructive flags</div>
        </div>

        <div style={{ background: '#1e293b', padding: '14px', borderRadius: '8px', border: '1px solid #334155' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase' }}>Evidence Reuse</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#a855f7', marginTop: '4px' }}>
            {evidenceReuse.length}
          </div>
          <div style={{ fontSize: '12px', color: '#64748b', marginTop: '2px' }}>cross-campaign shared</div>
        </div>

        <div style={{ background: '#1e293b', padding: '14px', borderRadius: '8px', border: '1px solid #334155' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase' }}>Contradictions</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#ef4444', marginTop: '4px' }}>
            {contradictions.length}
          </div>
          <div style={{ fontSize: '12px', color: '#64748b', marginTop: '2px' }}>claims under review</div>
        </div>

        <div style={{ background: '#1e293b', padding: '14px', borderRadius: '8px', border: '1px solid #334155' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase' }}>Recommendations</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#06b6d4', marginTop: '4px' }}>
            {recommendations.length}
          </div>
          <div style={{ fontSize: '12px', color: '#64748b', marginTop: '2px' }}>governed suggestions</div>
        </div>
      </div>

      {/* Tab Navigation */}
      <div style={{ display: 'flex', borderBottom: '1px solid #334155', gap: '8px', overflowX: 'auto' }}>
        {[
          { id: 'priorities', label: 'Portfolio Priorities & Shifts' },
          { id: 'relationships', label: `Relationships (${relationships.length})` },
          { id: 'overlaps', label: `Overlaps (${overlaps.length})` },
          { id: 'reuse', label: `Evidence Reuse (${evidenceReuse.length})` },
          { id: 'simulations', label: 'Sequencing Sandbox (5 Strategies)' },
          { id: 'contradictions', label: `Contradictions (${contradictions.length})` },
          { id: 'recommendations', label: `Recommendations (${recommendations.length})` },
          { id: 'learnings', label: `Cross-Campaign Learnings (${learnings.length})` },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            style={{
              padding: '10px 16px',
              background: 'none',
              border: 'none',
              borderBottom: activeTab === tab.id ? '2px solid #38bdf8' : '2px solid transparent',
              color: activeTab === tab.id ? '#38bdf8' : '#94a3b8',
              fontWeight: activeTab === tab.id ? 600 : 400,
              fontSize: '13px',
              cursor: 'pointer',
              whiteSpace: 'nowrap',
            }}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab 1: Priorities & Longitudinal Shifts */}
      {activeTab === 'priorities' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span style={{ fontSize: '14px', color: '#94a3b8' }}>
              Composite multi-factor ranking balancing Security Severity, Research Urgency, Readiness, and Uncertainty.
            </span>
          </div>

          <div style={{ overflowX: 'auto', background: '#1e293b', borderRadius: '8px', border: '1px solid #334155' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px' }}>
              <thead>
                <tr style={{ background: '#0f172a', textAlign: 'left', borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                  <th style={{ padding: '12px 16px' }}>Rank</th>
                  <th style={{ padding: '12px 16px' }}>Campaign ID</th>
                  <th style={{ padding: '12px 16px' }}>Composite Score</th>
                  <th style={{ padding: '12px 16px' }}>Severity</th>
                  <th style={{ padding: '12px 16px' }}>Urgency</th>
                  <th style={{ padding: '12px 16px' }}>Readiness</th>
                  <th style={{ padding: '12px 16px' }}>Uncertainty</th>
                  <th style={{ padding: '12px 16px' }}>Shift Direction</th>
                  <th style={{ padding: '12px 16px' }}>Rationale / Factor Breakdown</th>
                </tr>
              </thead>
              <tbody>
                {priorities.map((item) => (
                  <tr key={item.campaign_id} style={{ borderBottom: '1px solid #334155' }}>
                    <td style={{ padding: '12px 16px', fontWeight: 700, color: '#38bdf8' }}>#{item.rank}</td>
                    <td style={{ padding: '12px 16px', fontFamily: 'monospace', color: '#f8fafc' }}>
                      {item.campaign_id}
                    </td>
                    <td style={{ padding: '12px 16px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <div
                          style={{
                            width: '48px',
                            background: '#0f172a',
                            borderRadius: '3px',
                            height: '6px',
                            overflow: 'hidden',
                          }}
                        >
                          <div
                            style={{
                              width: `${Math.round(item.composite_priority * 100)}%`,
                              background: item.composite_priority >= 0.7 ? '#ef4444' : item.composite_priority >= 0.5 ? '#f59e0b' : '#10b981',
                              height: '100%',
                            }}
                          />
                        </div>
                        <span style={{ fontWeight: 600 }}>{item.composite_priority.toFixed(3)}</span>
                      </div>
                    </td>
                    <td style={{ padding: '12px 16px' }}>
                      <span
                        style={{
                          fontSize: '11px',
                          padding: '2px 6px',
                          borderRadius: '4px',
                          fontWeight: 600,
                          background: item.security_severity === 'CRITICAL' ? '#7f1d1d' : item.security_severity === 'HIGH' ? '#831843' : '#1e3a8a',
                          color: '#ffffff',
                        }}
                      >
                        {item.security_severity}
                      </span>
                    </td>
                    <td style={{ padding: '12px 16px' }}>{item.research_urgency.toFixed(2)}</td>
                    <td style={{ padding: '12px 16px' }}>
                      <span style={{ color: item.execution_readiness >= 1.0 ? '#10b981' : '#f59e0b' }}>
                        {(item.execution_readiness * 100).toFixed(0)}%
                      </span>
                    </td>
                    <td style={{ padding: '12px 16px', color: '#94a3b8' }}>{item.uncertainty.toFixed(2)}</td>
                    <td style={{ padding: '12px 16px' }}>
                      <span
                        style={{
                          display: 'inline-flex',
                          alignItems: 'center',
                          gap: '4px',
                          fontSize: '11px',
                          padding: '2px 6px',
                          borderRadius: '4px',
                          background: item.priority_change_direction === 'INCREASED' ? '#064e3b' : item.priority_change_direction === 'DECREASED' ? '#450a0a' : '#1e293b',
                          color: item.priority_change_direction === 'INCREASED' ? '#6ee7b7' : item.priority_change_direction === 'DECREASED' ? '#fca5a5' : '#cbd5e1',
                        }}
                      >
                        {item.priority_change_direction === 'INCREASED' && <TrendingUp size={12} />}
                        {item.priority_change_direction === 'DECREASED' && <TrendingDown size={12} />}
                        {item.priority_change_direction}
                      </span>
                    </td>
                    <td style={{ padding: '12px 16px', maxWidth: '300px' }}>
                      <div style={{ fontSize: '11px', color: '#cbd5e1' }}>
                        {item.positive_contributors.slice(0, 2).join(', ')}
                      </div>
                      {item.negative_contributors.length > 0 && (
                        <div style={{ fontSize: '11px', color: '#f87171', marginTop: '2px' }}>
                          {item.negative_contributors.join(', ')}
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab 2: Cross-Campaign Relationships */}
      {activeTab === 'relationships' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
          <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
            <Filter size={16} color="#94a3b8" />
            <select
              value={relFilter}
              onChange={(e) => setRelFilter(e.target.value)}
              style={{
                background: '#1e293b',
                color: '#f8fafc',
                border: '1px solid #334155',
                borderRadius: '6px',
                padding: '6px 12px',
                fontSize: '13px',
              }}
            >
              <option value="">All 12 Relationship Categories</option>
              <option value="PARENT_CHILD">PARENT_CHILD</option>
              <option value="ATTACK_PATH_CONTINUATION">ATTACK_PATH_CONTINUATION</option>
              <option value="MUTUALLY_EXCLUSIVE">MUTUALLY_EXCLUSIVE</option>
              <option value="SHARED_BLOCKED_DEPENDENCY">SHARED_BLOCKED_DEPENDENCY</option>
              <option value="ALTERNATIVE_EXPLANATION_COMPETITORS">ALTERNATIVE_EXPLANATION_COMPETITORS</option>
              <option value="REPAIR_VERIFICATION">REPAIR_VERIFICATION</option>
              <option value="TARGET_ENVIRONMENT_OVERLAP">TARGET_ENVIRONMENT_OVERLAP</option>
              <option value="CROSS_DOMAIN_CHAINING">CROSS_DOMAIN_CHAINING</option>
            </select>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(360px, 1fr))', gap: '14px' }}>
            {relationships
              .filter((r) => !relFilter || r.relationship_type === relFilter)
              .map((rel) => (
                <div
                  key={rel.relationship_id}
                  style={{
                    background: '#1e293b',
                    border: '1px solid #334155',
                    borderRadius: '8px',
                    padding: '16px',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '10px',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                    <span
                      style={{
                        fontSize: '11px',
                        fontWeight: 600,
                        background: '#0f172a',
                        color: '#38bdf8',
                        padding: '3px 8px',
                        borderRadius: '4px',
                        border: '1px solid #1e293b',
                      }}
                    >
                      {rel.relationship_type}
                    </span>
                    <span style={{ fontSize: '12px', color: '#94a3b8' }}>
                      Confidence: <strong>{(rel.confidence * 100).toFixed(0)}%</strong>
                    </span>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '13px', fontFamily: 'monospace' }}>
                    <span style={{ color: '#f8fafc', background: '#0f172a', padding: '2px 6px', borderRadius: '4px' }}>
                      {rel.source_campaign_id}
                    </span>
                    <ChevronRight size={14} color="#64748b" />
                    <span style={{ color: '#f8fafc', background: '#0f172a', padding: '2px 6px', borderRadius: '4px' }}>
                      {rel.target_campaign_id}
                    </span>
                  </div>

                  <div style={{ fontSize: '12px', color: '#cbd5e1', lineHeight: '1.4' }}>{rel.description}</div>

                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>
                    Evidence basis: {rel.confidence_basis.join(' • ')}
                  </div>
                </div>
              ))}
          </div>
        </div>
      )}

      {/* Tab 3: Overlaps & Duplicates */}
      {activeTab === 'overlaps' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
          <div style={{ fontSize: '14px', color: '#94a3b8' }}>
            Multi-factor Jaccard overlap detection across targets, objectives, and hypotheses. Non-destructive: Horizon never deletes or automatically merges campaigns.
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(400px, 1fr))', gap: '14px' }}>
            {overlaps.map((ov) => (
              <div
                key={ov.overlap_id}
                style={{
                  background: '#1e293b',
                  border: '1px solid #334155',
                  borderRadius: '8px',
                  padding: '16px',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '12px',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontSize: '12px', fontWeight: 600, color: '#f59e0b' }}>
                    Overlap Score: {(ov.composite_overlap_score * 100).toFixed(0)}%
                  </span>
                  <span
                    style={{
                      fontSize: '11px',
                      background: '#0f172a',
                      color: ov.is_likely_duplicate ? '#ef4444' : '#94a3b8',
                      padding: '2px 8px',
                      borderRadius: '4px',
                    }}
                  >
                    {ov.is_likely_duplicate ? 'LIKELY DUPLICATE' : 'PARTIAL OVERLAP'}
                  </span>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontFamily: 'monospace', fontSize: '13px' }}>
                  <span style={{ color: '#f8fafc' }}>{ov.campaign_a_id}</span>
                  <Repeat size={14} color="#64748b" />
                  <span style={{ color: '#f8fafc' }}>{ov.campaign_b_id}</span>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '8px', background: '#0f172a', padding: '10px', borderRadius: '6px', fontSize: '11px', textAlign: 'center' }}>
                  <div>
                    <div style={{ color: '#64748b' }}>Target</div>
                    <div style={{ fontWeight: 600, color: '#f8fafc', marginTop: '2px' }}>{(ov.target_overlap_score * 100).toFixed(0)}%</div>
                  </div>
                  <div>
                    <div style={{ color: '#64748b' }}>Objective</div>
                    <div style={{ fontWeight: 600, color: '#f8fafc', marginTop: '2px' }}>{(ov.objective_overlap_score * 100).toFixed(0)}%</div>
                  </div>
                  <div>
                    <div style={{ color: '#64748b' }}>Hypothesis</div>
                    <div style={{ fontWeight: 600, color: '#f8fafc', marginTop: '2px' }}>{(ov.hypothesis_overlap_score * 100).toFixed(0)}%</div>
                  </div>
                </div>

                <div style={{ fontSize: '12px', color: '#cbd5e1' }}>
                  <strong>Suggested Action:</strong> {ov.recommended_action}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab 4: Evidence Reuse */}
      {activeTab === 'reuse' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
          <div style={{ fontSize: '14px', color: '#94a3b8' }}>
            Evidence verified in one campaign can satisfy prerequisites in another, strictly subject to the receiving campaign's scope and freshness acceptance criteria.
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(420px, 1fr))', gap: '14px' }}>
            {evidenceReuse.map((item) => (
              <div
                key={item.reuse_id}
                style={{
                  background: '#1e293b',
                  border: '1px solid #334155',
                  borderRadius: '8px',
                  padding: '16px',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '12px',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span
                    style={{
                      fontSize: '11px',
                      fontWeight: 600,
                      padding: '2px 6px',
                      borderRadius: '4px',
                      background: item.reusability_status === 'REUSABLE_VALIDATED' ? '#064e3b' : '#450a0a',
                      color: item.reusability_status === 'REUSABLE_VALIDATED' ? '#6ee7b7' : '#fca5a5',
                    }}
                  >
                    {item.reusability_status}
                  </span>
                  <span style={{ fontSize: '12px', color: '#94a3b8' }}>Review: {item.review_status}</span>
                </div>

                <div style={{ fontSize: '13px', color: '#f8fafc' }}>
                  Artifact: <code style={{ color: '#38bdf8' }}>{item.evidence_artifact_id}</code>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '12px', fontFamily: 'monospace' }}>
                  <span>Source: {item.source_campaign_id}</span>
                  <ChevronRight size={14} color="#64748b" />
                  <span>Target: {item.target_campaign_id}</span>
                </div>

                <div style={{ fontSize: '12px', color: '#cbd5e1' }}>{item.applicability_rationale}</div>

                <div style={{ display: 'flex', gap: '10px', marginTop: '6px' }}>
                  <button
                    onClick={() => handleReviewEvidenceReuse(item.reuse_id, 'ACCEPT')}
                    disabled={item.review_status !== 'PENDING_REVIEW'}
                    style={{
                      flex: 1,
                      padding: '6px 12px',
                      background: '#059669',
                      border: 'none',
                      borderRadius: '4px',
                      color: '#ffffff',
                      fontSize: '12px',
                      cursor: item.review_status === 'PENDING_REVIEW' ? 'pointer' : 'not-allowed',
                      opacity: item.review_status === 'PENDING_REVIEW' ? 1 : 0.5,
                    }}
                  >
                    Accept Reuse
                  </button>
                  <button
                    onClick={() => handleReviewEvidenceReuse(item.reuse_id, 'REJECT')}
                    disabled={item.review_status !== 'PENDING_REVIEW'}
                    style={{
                      flex: 1,
                      padding: '6px 12px',
                      background: '#dc2626',
                      border: 'none',
                      borderRadius: '4px',
                      color: '#ffffff',
                      fontSize: '12px',
                      cursor: item.review_status === 'PENDING_REVIEW' ? 'pointer' : 'not-allowed',
                      opacity: item.review_status === 'PENDING_REVIEW' ? 1 : 0.5,
                    }}
                  >
                    Reject
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab 5: Simulations Sandbox */}
      {activeTab === 'simulations' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {/* Simulator Bar */}
          <div
            style={{
              background: '#0f172a',
              border: '1px solid #334155',
              borderRadius: '8px',
              padding: '16px',
              display: 'flex',
              flexDirection: 'column',
              gap: '12px',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ fontSize: '14px', fontWeight: 600, color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <PlaySquare size={16} color="#38bdf8" /> Non-Executing Strategy Sequencing Simulator
              </span>
              <span
                style={{
                  fontSize: '11px',
                  background: '#064e3b',
                  color: '#6ee7b7',
                  padding: '2px 8px',
                  borderRadius: '4px',
                  fontWeight: 600,
                }}
              >
                is_non_executing = true
              </span>
            </div>

            <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap', alignItems: 'center' }}>
              <select
                value={selectedStrategy}
                onChange={(e) => setSelectedStrategy(e.target.value)}
                style={{
                  background: '#1e293b',
                  color: '#f8fafc',
                  border: '1px solid #475569',
                  borderRadius: '6px',
                  padding: '8px 14px',
                  fontSize: '13px',
                }}
              >
                <option value="DEPENDENCY_AWARE">DEPENDENCY_AWARE (Unblock Prerequisites First)</option>
                <option value="PRIORITY_BASED">PRIORITY_BASED (Greedy Value / Severity)</option>
                <option value="SHARED_EVIDENCE_AWARE">SHARED_EVIDENCE_AWARE (Cluster by Shared Evidence)</option>
                <option value="RESOURCE_CONSTRAINED">RESOURCE_CONSTRAINED (Smooth Concurrent Asset Load)</option>
                <option value="CURRENT_ORDER">CURRENT_ORDER (Baseline Chronological)</option>
              </select>

              <input
                type="text"
                placeholder="Simulation notes / hypothesis..."
                value={simulationNotes}
                onChange={(e) => setSimulationNotes(e.target.value)}
                style={{
                  flex: 1,
                  minWidth: '220px',
                  background: '#1e293b',
                  color: '#f8fafc',
                  border: '1px solid #475569',
                  borderRadius: '6px',
                  padding: '8px 14px',
                  fontSize: '13px',
                }}
              />

              <button
                onClick={handleRunSimulation}
                disabled={simulating}
                style={{
                  padding: '8px 20px',
                  background: '#0284c7',
                  border: 'none',
                  borderRadius: '6px',
                  color: '#ffffff',
                  fontSize: '13px',
                  fontWeight: 600,
                  cursor: simulating ? 'not-allowed' : 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                }}
              >
                <PlaySquare size={14} /> Run What-If Simulation
              </button>
            </div>
          </div>

          {/* Active Simulation Result Card */}
          {activeSimulation && (
            <div
              style={{
                background: '#1e293b',
                border: '1px solid #38bdf8',
                borderRadius: '8px',
                padding: '20px',
                display: 'flex',
                flexDirection: 'column',
                gap: '14px',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div>
                  <span style={{ fontSize: '16px', fontWeight: 700, color: '#f8fafc' }}>
                    Simulation {activeSimulation.simulation_id}
                  </span>
                  <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '2px' }}>
                    Strategy: <strong style={{ color: '#38bdf8' }}>{activeSimulation.strategy}</strong>
                  </div>
                </div>
                <div style={{ textAlign: 'right' }}>
                  <div style={{ fontSize: '12px', color: '#94a3b8' }}>Total Effort</div>
                  <div style={{ fontSize: '18px', fontWeight: 700, color: '#f8fafc' }}>
                    ~{activeSimulation.total_estimated_effort_hours?.toFixed(1) ?? '27.0'} hrs
                  </div>
                </div>
              </div>

              {/* Proposed Sequence Pill Ribbon */}
              <div>
                <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '8px' }}>
                  Simulated Execution Sequence ({activeSimulation.proposed_sequence.length} campaigns):
                </div>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', alignItems: 'center' }}>
                  {activeSimulation.proposed_sequence.map((cid, idx) => (
                    <React.Fragment key={cid}>
                      <span
                        style={{
                          background: '#0f172a',
                          border: '1px solid #334155',
                          borderRadius: '4px',
                          padding: '4px 8px',
                          fontSize: '12px',
                          fontFamily: 'monospace',
                          color: '#38bdf8',
                        }}
                      >
                        {cid}
                      </span>
                      {idx < activeSimulation.proposed_sequence.length - 1 && (
                        <ChevronRight size={14} color="#64748b" />
                      )}
                    </React.Fragment>
                  ))}
                </div>
              </div>

              {/* Benefits & Trade-offs */}
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px' }}>
                <div style={{ background: '#0f172a', padding: '12px', borderRadius: '6px' }}>
                  <div style={{ fontSize: '12px', fontWeight: 600, color: '#10b981', marginBottom: '4px' }}>
                    Anticipated Benefits
                  </div>
                  <div style={{ fontSize: '12px', color: '#cbd5e1' }}>{activeSimulation.anticipated_benefits}</div>
                </div>
                <div style={{ background: '#0f172a', padding: '12px', borderRadius: '6px' }}>
                  <div style={{ fontSize: '12px', fontWeight: 600, color: '#f59e0b', marginBottom: '4px' }}>
                    Inherent Trade-Offs
                  </div>
                  <div style={{ fontSize: '12px', color: '#cbd5e1' }}>{activeSimulation.trade_offs}</div>
                </div>
              </div>

              {/* AI Qualitative Explanation */}
              {simulationExplanation && (
                <div
                  style={{
                    background: 'rgba(2, 132, 199, 0.1)',
                    border: '1px solid #0369a1',
                    borderRadius: '6px',
                    padding: '12px 16px',
                    fontSize: '12px',
                    color: '#e0f2fe',
                  }}
                >
                  <div style={{ fontWeight: 600, marginBottom: '4px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <Sparkles size={14} /> AI Qualitative Trade-off Explanation:
                  </div>
                  {simulationExplanation.explanation}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* Tab 6: Contradictions Governance */}
      {activeTab === 'contradictions' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
          <div style={{ fontSize: '14px', color: '#94a3b8' }}>
            Cross-campaign findings or hypotheses asserting conflicting claims. Requires explicit human researcher resolution.
          </div>

          {contradictions.length === 0 ? (
            <div style={{ padding: '32px', textAlign: 'center', background: '#1e293b', borderRadius: '8px', color: '#94a3b8' }}>
              <CheckCircle size={28} color="#10b981" style={{ margin: '0 auto 8px' }} />
              <div>No open cross-campaign contradictions detected across the active portfolio.</div>
            </div>
          ) : (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(400px, 1fr))', gap: '14px' }}>
              {contradictions.map((c) => (
                <div
                  key={c.contradiction_id}
                  style={{
                    background: '#1e293b',
                    border: '1px solid #ef4444',
                    borderRadius: '8px',
                    padding: '16px',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '12px',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontSize: '12px', fontWeight: 600, color: '#ef4444' }}>{c.contradiction_type}</span>
                    <span style={{ fontSize: '11px', color: '#94a3b8' }}>{c.review_status}</span>
                  </div>

                  <div style={{ fontSize: '13px', color: '#cbd5e1' }}>{c.description}</div>

                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', background: '#0f172a', padding: '10px', borderRadius: '6px', fontSize: '11px' }}>
                    <div>
                      <div style={{ color: '#38bdf8' }}>{c.campaign_a_id}</div>
                      <div style={{ color: '#94a3b8', marginTop: '2px' }}>{c.claim_a}</div>
                    </div>
                    <div>
                      <div style={{ color: '#f59e0b' }}>{c.campaign_b_id}</div>
                      <div style={{ color: '#94a3b8', marginTop: '2px' }}>{c.claim_b}</div>
                    </div>
                  </div>

                  <div style={{ display: 'flex', gap: '8px' }}>
                    <button
                      onClick={() => handleReviewContradiction(c.contradiction_id, 'ACCEPT_FIRST')}
                      style={{
                        flex: 1,
                        padding: '6px',
                        background: '#1e293b',
                        border: '1px solid #38bdf8',
                        color: '#38bdf8',
                        borderRadius: '4px',
                        fontSize: '11px',
                        cursor: 'pointer',
                      }}
                    >
                      Accept A
                    </button>
                    <button
                      onClick={() => handleReviewContradiction(c.contradiction_id, 'ACCEPT_SECOND')}
                      style={{
                        flex: 1,
                        padding: '6px',
                        background: '#1e293b',
                        border: '1px solid #f59e0b',
                        color: '#f59e0b',
                        borderRadius: '4px',
                        fontSize: '11px',
                        cursor: 'pointer',
                      }}
                    >
                      Accept B
                    </button>
                    <button
                      onClick={() => handleReviewContradiction(c.contradiction_id, 'FLAG_NEEDS_VALIDATION')}
                      style={{
                        flex: 1,
                        padding: '6px',
                        background: '#b91c1c',
                        border: 'none',
                        color: '#ffffff',
                        borderRadius: '4px',
                        fontSize: '11px',
                        cursor: 'pointer',
                      }}
                    >
                      Re-validate
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab 7: Strategic Recommendations */}
      {activeTab === 'recommendations' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span style={{ fontSize: '14px', color: '#94a3b8' }}>
              Actionable coordination recommendations across 11 strategic types. All actions require operator confirmation.
            </span>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(420px, 1fr))', gap: '14px' }}>
            {recommendations.map((rec) => (
              <div
                key={rec.recommendation_id}
                style={{
                  background: '#1e293b',
                  border: '1px solid #334155',
                  borderRadius: '8px',
                  padding: '16px',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '10px',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span
                    style={{
                      fontSize: '11px',
                      fontWeight: 600,
                      background: '#0f172a',
                      color: '#38bdf8',
                      padding: '2px 8px',
                      borderRadius: '4px',
                    }}
                  >
                    {rec.recommendation_type}
                  </span>
                  <span
                    style={{
                      fontSize: '11px',
                      padding: '2px 6px',
                      borderRadius: '4px',
                      background: rec.status === 'ACCEPTED' ? '#064e3b' : rec.status === 'REJECTED' ? '#450a0a' : '#1e293b',
                      color: rec.status === 'ACCEPTED' ? '#6ee7b7' : rec.status === 'REJECTED' ? '#fca5a5' : '#cbd5e1',
                    }}
                  >
                    {rec.status}
                  </span>
                </div>

                <div style={{ fontSize: '14px', fontWeight: 600, color: '#f8fafc' }}>{rec.title}</div>
                <div style={{ fontSize: '12px', color: '#cbd5e1' }}>{rec.rationale}</div>

                <div style={{ fontSize: '11px', color: '#94a3b8' }}>
                  Target campaigns: {rec.target_campaign_ids.join(', ')}
                </div>

                {rec.status === 'PENDING_REVIEW' && (
                  <div style={{ display: 'flex', gap: '8px', marginTop: '6px' }}>
                    <button
                      onClick={() => handleReviewRecommendation(rec.recommendation_id, 'ACCEPT')}
                      style={{
                        flex: 1,
                        padding: '6px 12px',
                        background: '#059669',
                        border: 'none',
                        borderRadius: '4px',
                        color: '#ffffff',
                        fontSize: '12px',
                        cursor: 'pointer',
                        fontWeight: 600,
                      }}
                    >
                      Accept
                    </button>
                    <button
                      onClick={() => handleReviewRecommendation(rec.recommendation_id, 'REJECT')}
                      style={{
                        flex: 1,
                        padding: '6px 12px',
                        background: '#dc2626',
                        border: 'none',
                        borderRadius: '4px',
                        color: '#ffffff',
                        fontSize: '12px',
                        cursor: 'pointer',
                        fontWeight: 600,
                      }}
                    >
                      Reject
                    </button>
                    <button
                      onClick={() => handleReviewRecommendation(rec.recommendation_id, 'DEFER')}
                      style={{
                        flex: 1,
                        padding: '6px 12px',
                        background: '#475569',
                        border: 'none',
                        borderRadius: '4px',
                        color: '#ffffff',
                        fontSize: '12px',
                        cursor: 'pointer',
                      }}
                    >
                      Defer
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab 8: Cross-Campaign Learning */}
      {activeTab === 'learnings' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
          <div style={{ fontSize: '14px', color: '#94a3b8' }}>
            Empirical patterns learned across multiple completed investigations, feeding back into Stages 391 & 392 without mutating global policy.
          </div>

          {learnings.length === 0 ? (
            <div style={{ padding: '32px', textAlign: 'center', background: '#1e293b', borderRadius: '8px', color: '#94a3b8' }}>
              <HelpCircle size={28} color="#64748b" style={{ margin: '0 auto 8px' }} />
              <div>No cross-campaign learnings synthesized yet. Run campaigns to completion to generate empirical insights.</div>
            </div>
          ) : (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(400px, 1fr))', gap: '14px' }}>
              {learnings.map((lr) => (
                <div
                  key={lr.learning_id}
                  style={{
                    background: '#1e293b',
                    border: '1px solid #334155',
                    borderRadius: '8px',
                    padding: '16px',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '10px',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontSize: '11px', fontWeight: 600, color: '#a855f7' }}>{lr.pattern_type}</span>
                    <span style={{ fontSize: '12px', color: '#94a3b8' }}>
                      Confidence: <strong>{(lr.confidence * 100).toFixed(0)}%</strong>
                    </span>
                  </div>

                  <div style={{ fontSize: '13px', fontWeight: 600, color: '#f8fafc' }}>{lr.summary}</div>
                  <div style={{ fontSize: '12px', color: '#cbd5e1' }}>{lr.empirical_observation}</div>

                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>
                    Source campaigns: {lr.contributing_campaign_ids.join(', ')}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
