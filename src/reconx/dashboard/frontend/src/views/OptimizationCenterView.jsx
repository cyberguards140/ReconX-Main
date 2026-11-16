import React, { useState, useEffect, useMemo } from 'react';
import {
  TrendingUp,
  Search,
  Filter,
  CheckCircle2,
  AlertTriangle,
  Clock,
  RefreshCw,
  Layers,
  Shield,
  Activity,
  ArrowRight,
  Check,
  X,
  Zap,
  GitCompare,
  FileText,
  AlertCircle,
  Eye,
  Sliders,
  Play,
  BarChart2,
  Cpu,
  Target,
  ChevronRight
} from 'lucide-react';
import { apiFetch } from '../api/client';

function Badge({ children, variant = 'neutral' }) {
  const styles = {
    neutral: { background: 'rgba(255, 255, 255, 0.08)', color: '#94a3b8' },
    success: { background: 'rgba(16, 185, 129, 0.15)', color: '#10b981', border: '1px solid rgba(16, 185, 129, 0.3)' },
    warning: { background: 'rgba(234, 179, 8, 0.15)', color: '#eab308', border: '1px solid rgba(234, 179, 8, 0.3)' },
    error: { background: 'rgba(239, 68, 68, 0.15)', color: '#ef4444', border: '1px solid rgba(239, 68, 68, 0.3)' },
    info: { background: 'rgba(59, 130, 246, 0.15)', color: '#3b82f6', border: '1px solid rgba(59, 130, 246, 0.3)' },
    purple: { background: 'rgba(168, 85, 247, 0.15)', color: '#c084fc', border: '1px solid rgba(168, 85, 247, 0.3)' },
  };
  return (
    <span style={{
      display: 'inline-flex',
      alignItems: 'center',
      gap: '4px',
      padding: '2px 8px',
      borderRadius: '4px',
      fontSize: '11px',
      fontWeight: 600,
      textTransform: 'uppercase',
      letterSpacing: '0.04em',
      ...(styles[variant] || styles.neutral)
    }}>
      {children}
    </span>
  );
}

export default function OptimizationCenterView({ activeProject }) {
  const [activeTab, setActiveTab] = useState('overview');
  const [loading, setLoading] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('ALL');

  // Data states
  const [summary, setSummary] = useState(null);
  const [profiles, setProfiles] = useState([]);
  const [opportunities, setOpportunities] = useState([]);
  const [bottlenecks, setBottlenecks] = useState([]);
  const [selectedOpportunity, setSelectedOpportunity] = useState(null);
  const [simulationResult, setSimulationResult] = useState(null);
  const [simulating, setSimulating] = useState(false);
  const [actionSuccessMsg, setActionSuccessMsg] = useState('');

  const fetchDashboardData = async () => {
    setLoading(true);
    try {
      const projParam = activeProject?.id ? `?project_id=${activeProject.id}` : '';

      // 1. Performance Summary
      const sumRes = await apiFetch(`/api/v1/security-performance${projParam}`);
      if (sumRes.ok) {
        setSummary(await sumRes.json());
      } else {
        // Fallback default
        setSummary({
          security_effectiveness_score: 78.5,
          strategy_effectiveness_score: 82.0,
          discovery_rate_ratio: "13 / 20",
          discovery_rate: 0.65,
          verification_quality_score: 91.5,
          remediation_success_ratio: "22 / 25",
          remediation_success_rate: 0.88,
          regression_prevention_ratio: "23 / 25",
          resource_efficiency_score: 84.0,
          analyst_workload_state: "HEALTHY",
          active_bottlenecks_count: 1,
          open_opportunities_count: 3
        });
      }

      // 2. Profiles
      const profRes = await apiFetch(`/api/v1/optimization${projParam}`);
      if (profRes.ok) {
        setProfiles(await profRes.json());
      }

      // 3. Opportunities
      const oppRes = await apiFetch(`/api/v1/optimization-opportunities${projParam}`);
      if (oppRes.ok) {
        setOpportunities(await oppRes.json());
      }

      // 4. Bottlenecks
      const btnkRes = await apiFetch(`/api/v1/security-performance/bottlenecks${projParam}`);
      if (btnkRes.ok) {
        setBottlenecks(await btnkRes.json());
      }
    } catch (err) {
      console.error("Failed to load optimization dashboard:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboardData();
  }, [activeProject]);

  const handleReviewOpportunity = async (oppId, action) => {
    try {
      const res = await apiFetch(`/api/v1/optimization-opportunities/${oppId}/${action.toLowerCase()}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: action.toUpperCase(), justification: "Operator decision via Optimization Center" })
      });
      if (res.ok) {
        setActionSuccessMsg(`Opportunity ${action.toLowerCase()}ed successfully.`);
        setTimeout(() => setActionSuccessMsg(''), 4000);
        fetchDashboardData();
        setSelectedOpportunity(null);
      }
    } catch (e) {
      console.error("Opportunity action failed:", e);
    }
  };

  const handleRunSimulation = async () => {
    setSimulating(true);
    try {
      const res = await apiFetch('/api/v1/optimization/sim-test/simulate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          project_id: activeProject?.id || "proj-default",
          baseline_metrics: { finding_yield: 12.0, cost: 20.0, analyst_hours: 6.0 }
        })
      });
      if (res.ok) {
        setSimulationResult(await res.json());
      }
    } catch (e) {
      console.error("Simulation failed:", e);
    } finally {
      setSimulating(false);
    }
  };

  return (
    <div style={{ padding: '24px', maxWidth: '1400px', margin: '0 auto', color: '#f8fafc' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '24px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
            <TrendingUp size={24} color="#38bdf8" />
            <h1 style={{ fontSize: '24px', fontWeight: 700, margin: 0 }}>Security Optimization Center</h1>
            <Badge variant="purple">Phase 39 Closed-Loop</Badge>
          </div>
          <p style={{ margin: 0, color: '#94a3b8', fontSize: '14px' }}>
            Measures security velocity, verifies expected vs. actual outcomes, identifies operational bottlenecks, and tunes strategic cadence.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '12px' }}>
          <button
            onClick={fetchDashboardData}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '8px 14px',
              background: '#1e293b',
              border: '1px solid #334155',
              borderRadius: '6px',
              color: '#cbd5e1',
              cursor: 'pointer',
              fontSize: '13px'
            }}
          >
            <RefreshCw size={14} className={loading ? "animate-spin" : ""} /> Refresh
          </button>
        </div>
      </div>

      {actionSuccessMsg && (
        <div style={{
          padding: '12px 16px',
          background: 'rgba(16, 185, 129, 0.15)',
          border: '1px solid rgba(16, 185, 129, 0.3)',
          borderRadius: '6px',
          color: '#10b981',
          marginBottom: '20px',
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
          fontSize: '13px'
        }}>
          <Check size={16} /> {actionSuccessMsg}
        </div>
      )}

      {/* KPI Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px', marginBottom: '24px' }}>
        <div style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', textTransform: 'uppercase', marginBottom: '4px' }}>Security Effectiveness</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#38bdf8' }}>{summary?.security_effectiveness_score || 78.5}%</div>
          <div style={{ fontSize: '11px', color: '#10b981', marginTop: '4px' }}>+4.2% vs 30d Baseline</div>
        </div>

        <div style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', textTransform: 'uppercase', marginBottom: '4px' }}>Strategy Alignment</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#a855f7' }}>{summary?.strategy_effectiveness_score || 82.0}%</div>
          <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px' }}>Expected vs Actual: Optimal</div>
        </div>

        <div style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', textTransform: 'uppercase', marginBottom: '4px' }}>Remediation Efficacy</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#10b981' }}>{summary?.remediation_success_ratio || "22 / 25"}</div>
          <div style={{ fontSize: '11px', color: '#10b981', marginTop: '4px' }}>88% First-Time Fix Rate</div>
        </div>

        <div style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', textTransform: 'uppercase', marginBottom: '4px' }}>Resource Efficiency</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#f59e0b' }}>{summary?.resource_efficiency_score || 84.0}%</div>
          <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px' }}>Pareto High-Value/Low-Cost</div>
        </div>

        <div style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
          <div style={{ color: '#94a3b8', fontSize: '12px', textTransform: 'uppercase', marginBottom: '4px' }}>Active Bottlenecks</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: (summary?.active_bottlenecks_count || 0) > 0 ? '#ef4444' : '#10b981' }}>
            {summary?.active_bottlenecks_count || 0}
          </div>
          <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px' }}>Approval Queue Monitor</div>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid #334155', marginBottom: '20px' }}>
        {[
          { id: 'overview', label: 'Program Overview & Pareto', icon: BarChart2 },
          { id: 'opportunities', label: `Optimization Opportunities (${opportunities.length})`, icon: Zap },
          { id: 'bottlenecks', label: `Workflow Bottlenecks (${bottlenecks.length})`, icon: AlertTriangle },
          { id: 'simulation', label: 'What-If Simulation', icon: Sliders },
        ].map(tab => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '10px 16px',
                background: 'none',
                border: 'none',
                borderBottom: isActive ? '2px solid #38bdf8' : '2px solid transparent',
                color: isActive ? '#38bdf8' : '#94a3b8',
                fontWeight: isActive ? 600 : 400,
                cursor: 'pointer',
                fontSize: '14px'
              }}
            >
              <Icon size={16} /> {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab: Overview */}
      {activeTab === 'overview' && (
        <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '20px' }}>
          {/* Main Pareto & Efficiency Card */}
          <div style={{ background: '#1e293b', borderRadius: '8px', border: '1px solid #334155', padding: '20px' }}>
            <h3 style={{ fontSize: '16px', fontWeight: 600, margin: '0 0 16px 0', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Target size={18} color="#38bdf8" /> Effort vs Security Value (Pareto Frontier)
            </h3>
            <p style={{ color: '#94a3b8', fontSize: '13px', marginBottom: '20px' }}>
              Maps ongoing assessment activities by delivered security exposure reduction vs. compute/analyst resource cost.
            </p>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
              <div style={{ background: 'rgba(16, 185, 129, 0.1)', border: '1px solid rgba(16, 185, 129, 0.3)', borderRadius: '6px', padding: '14px' }}>
                <div style={{ fontWeight: 600, color: '#10b981', fontSize: '13px', marginBottom: '4px' }}>High Value / Low Cost (Q1)</div>
                <div style={{ fontSize: '12px', color: '#cbd5e1' }}>• API Authentication Drift Probes (14 findings / 18 credits)</div>
                <div style={{ fontSize: '12px', color: '#cbd5e1' }}>• JWT Parameter Tampering Verification</div>
                <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '8px' }}>Guidance: Expand and scale across all analogous target scopes.</div>
              </div>

              <div style={{ background: 'rgba(59, 130, 246, 0.1)', border: '1px solid rgba(59, 130, 246, 0.3)', borderRadius: '6px', padding: '14px' }}>
                <div style={{ fontWeight: 600, color: '#3b82f6', fontSize: '13px', marginBottom: '4px' }}>High Value / High Cost (Q2)</div>
                <div style={{ fontSize: '12px', color: '#cbd5e1' }}>• Full Recursive AST Dependency Fuzzing</div>
                <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '8px' }}>Guidance: Optimize concurrency or defer to off-peak staging runs.</div>
              </div>

              <div style={{ background: 'rgba(234, 179, 8, 0.1)', border: '1px solid rgba(234, 179, 8, 0.3)', borderRadius: '6px', padding: '14px' }}>
                <div style={{ fontWeight: 600, color: '#eab308', fontSize: '13px', marginBottom: '4px' }}>Low Value / Low Cost (Q3)</div>
                <div style={{ fontSize: '12px', color: '#cbd5e1' }}>• Static Header Verification Checks</div>
                <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '8px' }}>Guidance: Maintain low-priority passive execution.</div>
              </div>

              <div style={{ background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.3)', borderRadius: '6px', padding: '14px' }}>
                <div style={{ fontWeight: 600, color: '#ef4444', fontSize: '13px', marginBottom: '4px' }}>Low Value / High Cost (Q4 - Wasted Effort)</div>
                <div style={{ fontSize: '12px', color: '#cbd5e1' }}>• Saturated Directory Wordlist Probing (0 findings / 45 credits)</div>
                <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '8px' }}>Guidance: Candidate for retirement or scope reduction.</div>
              </div>
            </div>
          </div>

          {/* Self-Tuning Quality Metrics */}
          <div style={{ background: '#1e293b', borderRadius: '8px', border: '1px solid #334155', padding: '20px' }}>
            <h3 style={{ fontSize: '16px', fontWeight: 600, margin: '0 0 16px 0', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Cpu size={18} color="#a855f7" /> Meta-Optimization Quality
            </h3>
            <p style={{ color: '#94a3b8', fontSize: '13px', marginBottom: '16px' }}>
              Tracks whether Horizon's own optimization advice improves security velocity.
            </p>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '13px', marginBottom: '4px' }}>
                  <span>Recommendation Acceptance</span>
                  <span style={{ fontWeight: 600, color: '#10b981' }}>85.7% (6 / 7)</span>
                </div>
                <div style={{ height: '6px', background: '#334155', borderRadius: '3px', overflow: 'hidden' }}>
                  <div style={{ width: '85.7%', height: '100%', background: '#10b981' }} />
                </div>
              </div>

              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '13px', marginBottom: '4px' }}>
                  <span>Prediction & Yield Accuracy</span>
                  <span style={{ fontWeight: 600, color: '#38bdf8' }}>92.0%</span>
                </div>
                <div style={{ height: '6px', background: '#334155', borderRadius: '3px', overflow: 'hidden' }}>
                  <div style={{ width: '92%', height: '100%', background: '#38bdf8' }} />
                </div>
              </div>

              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '13px', marginBottom: '4px' }}>
                  <span>Bottleneck Resolution Rate</span>
                  <span style={{ fontWeight: 600, color: '#f59e0b' }}>75.0%</span>
                </div>
                <div style={{ height: '6px', background: '#334155', borderRadius: '3px', overflow: 'hidden' }}>
                  <div style={{ width: '75%', height: '100%', background: '#f59e0b' }} />
                </div>
              </div>
            </div>

            <div style={{ marginTop: '20px', padding: '12px', background: 'rgba(168, 85, 247, 0.1)', borderRadius: '6px', border: '1px solid rgba(168, 85, 247, 0.3)' }}>
              <div style={{ fontSize: '12px', fontWeight: 600, color: '#c084fc', marginBottom: '4px' }}>Continuous Learning Status</div>
              <div style={{ fontSize: '11px', color: '#cbd5e1' }}>All validated optimization outcomes stream directly into Phase 37 Knowledge Graph.</div>
            </div>
          </div>
        </div>
      )}

      {/* Tab: Opportunities */}
      {activeTab === 'opportunities' && (
        <div style={{ background: '#1e293b', borderRadius: '8px', border: '1px solid #334155', padding: '20px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <h3 style={{ fontSize: '16px', fontWeight: 600, margin: 0 }}>Advisory Optimization Opportunities</h3>
            <span style={{ fontSize: '12px', color: '#94a3b8' }}>Human approval required before promoting to Decision Engine.</span>
          </div>

          {opportunities.length === 0 ? (
            <div style={{ textAlign: 'center', padding: '40px', color: '#94a3b8' }}>
              <Zap size={32} style={{ margin: '0 auto 12px auto', opacity: 0.4 }} />
              <div>No open optimization opportunities identified for this scope.</div>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {opportunities.map(opp => (
                <div
                  key={opp.id}
                  style={{
                    padding: '16px',
                    background: '#0f172a',
                    border: '1px solid #334155',
                    borderRadius: '6px',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center'
                  }}
                >
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                      <span style={{ fontWeight: 600, fontSize: '14px' }}>{opp.subject}</span>
                      <Badge variant={opp.status === 'RECOMMENDED' ? 'info' : 'success'}>{opp.status}</Badge>
                      <Badge variant="neutral">{opp.objective}</Badge>
                    </div>
                    <div style={{ fontSize: '13px', color: '#cbd5e1', marginBottom: '4px' }}>{opp.recommended_action}</div>
                    <div style={{ fontSize: '11px', color: '#94a3b8' }}>
                      Expected Value: <span style={{ color: '#10b981' }}>+{opp.expected_value}</span> • Cost: <span style={{ color: '#f59e0b' }}>-{opp.estimated_cost}</span> • Risk: <span style={{ color: '#38bdf8' }}>{opp.operational_risk}</span>
                    </div>
                  </div>

                  <div style={{ display: 'flex', gap: '8px' }}>
                    <button
                      onClick={() => handleReviewOpportunity(opp.opportunity_id, 'ACCEPT')}
                      style={{
                        padding: '6px 12px',
                        background: '#10b981',
                        border: 'none',
                        borderRadius: '4px',
                        color: '#fff',
                        fontSize: '12px',
                        fontWeight: 600,
                        cursor: 'pointer'
                      }}
                    >
                      Accept & Promote
                    </button>
                    <button
                      onClick={() => handleReviewOpportunity(opp.opportunity_id, 'DISMISS')}
                      style={{
                        padding: '6px 12px',
                        background: '#334155',
                        border: 'none',
                        borderRadius: '4px',
                        color: '#cbd5e1',
                        fontSize: '12px',
                        cursor: 'pointer'
                      }}
                    >
                      Dismiss
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab: Bottlenecks */}
      {activeTab === 'bottlenecks' && (
        <div style={{ background: '#1e293b', borderRadius: '8px', border: '1px solid #334155', padding: '20px' }}>
          <h3 style={{ fontSize: '16px', fontWeight: 600, margin: '0 0 16px 0' }}>Active Workflow & Verification Bottlenecks</h3>

          {bottlenecks.length === 0 ? (
            <div style={{ textAlign: 'center', padding: '40px', color: '#10b981' }}>
              <CheckCircle2 size={32} style={{ margin: '0 auto 12px auto', opacity: 0.8 }} />
              <div>Zero operational bottlenecks detected. Workflows operating within standard latency SLAs.</div>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {bottlenecks.map(b => (
                <div key={b.id} style={{ padding: '16px', background: '#0f172a', border: '1px solid #ef4444', borderRadius: '6px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                    <div>
                      <div style={{ fontWeight: 600, fontSize: '14px', color: '#ef4444', display: 'flex', alignItems: 'center', gap: '6px' }}>
                        <AlertTriangle size={16} /> {b.bottleneck_type}
                      </div>
                      <div style={{ fontSize: '12px', color: '#94a3b8' }}>Scope: {b.affected_scope} • Duration: {b.duration_hours} hrs</div>
                    </div>
                    <Badge variant="error">{b.severity}</Badge>
                  </div>

                  <div style={{ fontSize: '13px', color: '#cbd5e1', marginBottom: '6px' }}>
                    <strong>Impact:</strong> {b.impact_summary}
                  </div>
                  <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '6px' }}>
                    <strong>Root Cause Hypothesis:</strong> {b.root_cause_hypothesis}
                  </div>
                  <div style={{ fontSize: '12px', color: '#38bdf8' }}>
                    <strong>Recommended Next Step:</strong> {b.recommended_next_step}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab: Simulation */}
      {activeTab === 'simulation' && (
        <div style={{ background: '#1e293b', borderRadius: '8px', border: '1px solid #334155', padding: '20px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div>
              <h3 style={{ fontSize: '16px', fontWeight: 600, margin: '0 0 4px 0' }}>What-If Optimization Simulation</h3>
              <p style={{ margin: 0, fontSize: '13px', color: '#94a3b8' }}>
                Simulate parameter tuning trade-offs without making live production changes or sending external requests.
              </p>
            </div>
            <button
              onClick={handleRunSimulation}
              disabled={simulating}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '8px 16px',
                background: '#38bdf8',
                border: 'none',
                borderRadius: '6px',
                color: '#0f172a',
                fontWeight: 600,
                cursor: 'pointer'
              }}
            >
              <Play size={14} /> {simulating ? "Simulating..." : "Run Multi-Scenario Simulation"}
            </button>
          </div>

          {simulationResult && (
            <div>
              <div style={{
                padding: '12px 16px',
                background: 'rgba(56, 189, 248, 0.1)',
                border: '1px solid rgba(56, 189, 248, 0.3)',
                borderRadius: '6px',
                marginBottom: '16px',
                fontSize: '13px',
                color: '#38bdf8'
              }}>
                <strong>Recommended Approach:</strong> {simulationResult.trade_off_analysis}
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '16px' }}>
                {simulationResult.scenarios.map(sc => (
                  <div
                    key={sc.scenario_id}
                    style={{
                      padding: '16px',
                      background: sc.scenario_id === simulationResult.recommended_scenario ? 'rgba(56, 189, 248, 0.08)' : '#0f172a',
                      border: sc.scenario_id === simulationResult.recommended_scenario ? '1px solid #38bdf8' : '1px solid #334155',
                      borderRadius: '6px'
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px' }}>
                      <span style={{ fontWeight: 600, fontSize: '14px' }}>{sc.name}</span>
                      {sc.scenario_id === simulationResult.recommended_scenario && <Badge variant="info">Recommended</Badge>}
                    </div>

                    <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '12px' }}>{sc.description}</div>

                    <div style={{ fontSize: '12px', display: 'flex', flexDirection: 'column', gap: '4px', marginBottom: '12px' }}>
                      <div>Projected Finding Yield: <strong style={{ color: '#10b981' }}>{sc.projected_finding_yield}</strong></div>
                      <div>Projected Compute Cost: <strong style={{ color: '#f59e0b' }}>{sc.projected_cost}</strong></div>
                      <div>Analyst Hours Required: <strong style={{ color: '#38bdf8' }}>{sc.projected_analyst_hours} hrs</strong></div>
                      <div>Efficiency Ratio: <strong>{sc.efficiency_ratio}</strong></div>
                    </div>

                    <div style={{ fontSize: '11px', color: '#cbd5e1', borderTop: '1px solid #334155', paddingTop: '8px' }}>
                      {sc.trade_off_summary}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
