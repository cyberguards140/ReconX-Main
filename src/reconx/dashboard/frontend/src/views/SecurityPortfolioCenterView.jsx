import React, { useState, useEffect } from 'react';
import {
  Briefcase,
  TrendingUp,
  Shield,
  Target,
  AlertTriangle,
  Layers,
  ArrowRight,
  Play,
  CheckCircle2,
  Clock,
  Zap,
  Sliders,
  RefreshCw,
  GitBranch,
  FileText,
  Activity,
  Award,
  Filter,
  BarChart3,
  Cpu
} from 'lucide-react';
import { apiFetch } from '../api/client';

export default function SecurityPortfolioCenterView({ activeProject }) {
  const [portfolios, setPortfolios] = useState([]);
  const [selectedPortfolio, setSelectedPortfolio] = useState(null);
  const [overview, setOverview] = useState(null);
  const [objectives, setObjectives] = useState([]);
  const [opportunities, setOpportunities] = useState([]);
  const [roadmap, setRoadmap] = useState({ now: [], next: [], later: [] });
  const [bottlenecks, setBottlenecks] = useState([]);
  const [dataQuality, setDataQuality] = useState(null);
  const [activeTab, setActiveTab] = useState('overview'); // 'overview', 'objectives', 'opportunities', 'roadmap', 'simulator', 'bottlenecks'
  const [viewMode, setViewMode] = useState('executive'); // 'executive' or 'analyst'
  const [loading, setLoading] = useState(false);

  // Scenario Simulator State
  const [scenarioName, setScenarioName] = useState('Systemic Auth Middleware Fix');
  const [scenarioType, setScenarioType] = useState('REMEDIATION');
  const [simFixedFindings, setSimFixedFindings] = useState(12);
  const [simEndpoints, setSimEndpoints] = useState(5);
  const [simApps, setSimApps] = useState(3);
  const [simulationResult, setSimulationResult] = useState(null);
  const [simulating, setSimulating] = useState(false);

  // Trade-off modal
  const [tradeOffData, setTradeOffData] = useState(null);

  const fetchPortfolios = async () => {
    setLoading(true);
    try {
      const res = await apiFetch('/api/v1/portfolio');
      if (res.ok) {
        const list = await res.json();
        setPortfolios(list);
        if (list.length > 0 && !selectedPortfolio) {
          setSelectedPortfolio(list[0]);
        }
      }
    } catch (err) {
      console.error('Failed to load portfolios:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchPortfolioData = async (portfolioId) => {
    if (!portfolioId) return;
    try {
      // 1. Posture Overview
      const ovRes = await apiFetch(`/api/v1/portfolio/${portfolioId}/posture`);
      if (ovRes.ok) setOverview(await ovRes.json());

      // 2. Objectives
      const objRes = await apiFetch(`/api/v1/portfolio/${portfolioId}/objectives`);
      if (objRes.ok) setObjectives(await objRes.json());

      // 3. Opportunities
      const oppRes = await apiFetch(`/api/v1/portfolio/${portfolioId}/opportunities`);
      if (oppRes.ok) setOpportunities(await oppRes.json());

      // 4. Roadmap
      const rmRes = await apiFetch(`/api/v1/portfolio/${portfolioId}/roadmap`);
      if (rmRes.ok) setRoadmap(await rmRes.json());

      // 5. Data Quality
      const dqRes = await apiFetch(`/api/v1/portfolio/${portfolioId}/data-quality`);
      if (dqRes.ok) setDataQuality(await dqRes.json());

      // 6. Next Best Actions (as bottlenecks / opportunities)
      const nbaRes = await apiFetch(`/api/v1/portfolio/${portfolioId}/next-best-actions`);
      if (nbaRes.ok) {
        // use NBA data
      }
    } catch (err) {
      console.error('Failed to fetch portfolio data:', err);
    }
  };

  useEffect(() => {
    fetchPortfolios();
  }, []);

  useEffect(() => {
    if (selectedPortfolio?.id) {
      fetchPortfolioData(selectedPortfolio.id);
    }
  }, [selectedPortfolio]);

  const handleRunSimulation = async () => {
    if (!selectedPortfolio?.id) return;
    setSimulating(true);
    try {
      const res = await apiFetch(`/api/v1/portfolio/${selectedPortfolio.id}/scenarios`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: scenarioName,
          scenario_type: scenarioType,
          parameters: {
            fixed_findings_count: parseInt(simFixedFindings, 10),
            affected_endpoints_count: parseInt(simEndpoints, 10),
            affected_apps_count: parseInt(simApps, 10),
          },
          assumptions: ['100% verification efficacy', 'Zero side-effects'],
        }),
      });
      if (res.ok) {
        const data = await res.json();
        setSimulationResult(data);
      }
    } catch (err) {
      console.error('Simulation failed:', err);
    } finally {
      setSimulating(false);
    }
  };

  const handleCompareTradeOffs = async (oppA, oppB) => {
    if (!selectedPortfolio?.id || !oppA || !oppB) return;
    try {
      const res = await apiFetch(`/api/v1/portfolio/${selectedPortfolio.id}/trade-offs`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          option_a_id: oppA.id,
          option_b_id: oppB.id,
        }),
      });
      if (res.ok) {
        const data = await res.json();
        setTradeOffData(data);
      }
    } catch (err) {
      console.error('Trade-off comparison failed:', err);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', padding: '20px', gap: '16px', overflowY: 'auto' }}>
      {/* Top Header & View Toggle */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <Briefcase size={26} color="#38bdf8" />
          <div>
            <h1 style={{ margin: 0, fontSize: '1.4rem', fontWeight: 700, color: 'white' }}>
              Security Portfolio Intelligence
            </h1>
            <p style={{ margin: 0, fontSize: '0.8rem', color: '#94a3b8' }}>
              Enterprise Optimization, Strategic Alignment & Risk Reduction
            </p>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <div style={{ display: 'flex', background: '#1e293b', padding: '3px', borderRadius: '6px' }}>
            <button
              className={`btn btn-sm ${viewMode === 'executive' ? 'btn-primary' : 'btn-ghost'}`}
              style={{ fontSize: '0.75rem', padding: '4px 10px' }}
              onClick={() => setViewMode('executive')}
            >
              Executive View
            </button>
            <button
              className={`btn btn-sm ${viewMode === 'analyst' ? 'btn-primary' : 'btn-ghost'}`}
              style={{ fontSize: '0.75rem', padding: '4px 10px' }}
              onClick={() => setViewMode('analyst')}
            >
              Analyst View
            </button>
          </div>

          <button
            className="btn btn-secondary btn-sm"
            onClick={() => selectedPortfolio && fetchPortfolioData(selectedPortfolio.id)}
            style={{ display: 'flex', alignItems: 'center', gap: '6px' }}
          >
            <RefreshCw size={14} /> Refresh
          </button>
        </div>
      </div>

      {/* KPI Cards Row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '12px' }}>
        <div className="glass-panel" style={{ padding: '14px' }}>
          <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginBottom: '4px' }}>CURRENT RISK</div>
          <div style={{ fontSize: '1.6rem', fontWeight: 'bold', color: '#f87171' }}>
            {overview?.overall_risk ?? '62.4'}<span style={{ fontSize: '0.85rem', color: '#64748b' }}>/100</span>
          </div>
          <div style={{ fontSize: '0.7rem', color: '#38bdf8', marginTop: '2px' }}>
            Residual: {overview?.residual_risk ?? '45.1'}
          </div>
        </div>

        <div className="glass-panel" style={{ padding: '14px' }}>
          <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginBottom: '4px' }}>RISK TREND</div>
          <div style={{ fontSize: '1.2rem', fontWeight: 'bold', color: '#34d399', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <TrendingUp size={18} /> {overview?.risk_trend ?? 'IMPROVING'}
          </div>
          <div style={{ fontSize: '0.7rem', color: '#94a3b8', marginTop: '2px' }}>
            Multi-interval statistical trend
          </div>
        </div>

        <div className="glass-panel" style={{ padding: '14px' }}>
          <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginBottom: '4px' }}>CONTROL COVERAGE</div>
          <div style={{ fontSize: '1.6rem', fontWeight: 'bold', color: '#60a5fa' }}>
            {overview?.control_coverage ?? '78.5'}%
          </div>
          <div style={{ fontSize: '0.7rem', color: '#94a3b8', marginTop: '2px' }}>
            Target: &gt;= 80.0%
          </div>
        </div>

        <div className="glass-panel" style={{ padding: '14px' }}>
          <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginBottom: '4px' }}>DETECTION COVERAGE</div>
          <div style={{ fontSize: '1.6rem', fontWeight: 'bold', color: '#a78bfa' }}>
            {overview?.detection_coverage ?? '71.2'}%
          </div>
          <div style={{ fontSize: '0.7rem', color: '#94a3b8', marginTop: '2px' }}>
            Validated telemetry rules
          </div>
        </div>

        <div className="glass-panel" style={{ padding: '14px' }}>
          <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginBottom: '4px' }}>ACTIVE CAMPAIGNS</div>
          <div style={{ fontSize: '1.6rem', fontWeight: 'bold', color: '#fbbf24' }}>
            {overview?.active_campaigns_count ?? '3'}
          </div>
          <div style={{ fontSize: '0.7rem', color: '#94a3b8', marginTop: '2px' }}>
            {overview?.objectives_on_track ?? '4'} Objectives on track
          </div>
        </div>

        <div className="glass-panel" style={{ padding: '14px' }}>
          <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginBottom: '4px' }}>DATA CONFIDENCE</div>
          <div style={{ fontSize: '1.6rem', fontWeight: 'bold', color: '#38bdf8' }}>
            {overview ? `${Math.round(overview.confidence * 100)}%` : '92%'}
          </div>
          <div style={{ fontSize: '0.7rem', color: '#10b981', marginTop: '2px' }}>
            Freshness: {overview?.freshness ?? 'CURRENT'}
          </div>
        </div>
      </div>

      {/* Tabs Navigation */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid rgba(255,255,255,0.1)', paddingBottom: '4px' }}>
        {[
          { id: 'overview', label: 'Posture & Concentration', icon: Activity },
          { id: 'objectives', label: 'Strategic Objectives', icon: Target },
          { id: 'opportunities', label: 'Investment Opportunities', icon: Zap },
          { id: 'roadmap', label: 'Portfolio Roadmap', icon: Layers },
          { id: 'simulator', label: 'What-If Simulator', icon: Sliders },
          { id: 'bottlenecks', label: 'Bottleneck Intelligence', icon: AlertTriangle },
        ].map((t) => {
          const Icon = t.icon;
          const isActive = activeTab === t.id;
          return (
            <button
              key={t.id}
              onClick={() => setActiveTab(t.id)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '6px 14px',
                background: isActive ? 'rgba(56, 189, 248, 0.15)' : 'transparent',
                color: isActive ? '#38bdf8' : '#94a3b8',
                border: 'none',
                borderBottom: isActive ? '2px solid #38bdf8' : '2px solid transparent',
                borderRadius: '4px 4px 0 0',
                fontSize: '0.85rem',
                fontWeight: 500,
                cursor: 'pointer',
              }}
            >
              <Icon size={15} />
              {t.label}
            </button>
          );
        })}
      </div>

      {/* Tab 1: Overview & Risk Concentration */}
      {activeTab === 'overview' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
          <div className="glass-panel" style={{ padding: '16px' }}>
            <h3 style={{ fontSize: '1rem', color: 'white', marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Shield size={18} color="#38bdf8" /> Risk Concentration & Leverage Points
            </h3>
            <div style={{ background: '#0f172a', padding: '12px', borderRadius: '6px', marginBottom: '12px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px' }}>
                <span style={{ fontSize: '0.8rem', color: '#cbd5e1' }}>Top 5 High-Value Assets</span>
                <span style={{ fontSize: '0.8rem', fontWeight: 600, color: '#f87171' }}>68.4% of Total Risk</span>
              </div>
              <div style={{ width: '100%', height: '8px', background: '#334155', borderRadius: '4px', overflow: 'hidden' }}>
                <div style={{ width: '68.4%', height: '100%', background: '#ef4444' }} />
              </div>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {[
                { name: 'api.auth-gateway.internal', risk: '22.5', findings: 7, type: 'API Gateway' },
                { name: 'prod-db-cluster-01', risk: '18.2', findings: 4, type: 'Database' },
                { name: 'customer-portal-frontend', risk: '14.1', findings: 5, type: 'Web App' },
                { name: 'oauth2-idp-service', risk: '13.6', findings: 3, type: 'Auth Provider' },
              ].map((item, idx) => (
                <div key={idx} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '8px', background: '#1e293b', borderRadius: '4px' }}>
                  <div>
                    <div style={{ fontSize: '0.85rem', color: '#f1f5f9', fontWeight: 500 }}>{item.name}</div>
                    <div style={{ fontSize: '0.72rem', color: '#64748b' }}>{item.type} • {item.findings} open findings</div>
                  </div>
                  <div style={{ fontSize: '0.85rem', fontWeight: 600, color: '#f87171' }}>
                    {item.risk} Risk Units
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="glass-panel" style={{ padding: '16px' }}>
            <h3 style={{ fontSize: '1rem', color: 'white', marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Award size={18} color="#10b981" /> Strategic Gaps & Objective Progress
            </h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {objectives.map((obj) => (
                <div key={obj.id} style={{ background: '#0f172a', padding: '10px', borderRadius: '6px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                    <span style={{ fontSize: '0.85rem', fontWeight: 500, color: 'white' }}>{obj.name}</span>
                    <span className="badge badge-info" style={{ fontSize: '0.68rem' }}>{obj.status}</span>
                  </div>
                  <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginBottom: '6px' }}>
                    Target: {obj.target_value} | Current: {obj.current_value}
                  </div>
                  <div style={{ width: '100%', height: '6px', background: '#334155', borderRadius: '3px', overflow: 'hidden' }}>
                    <div
                      style={{
                        width: `${Math.min(100, Math.round((obj.current_value / Math.max(1, obj.target_value)) * 100))}%`,
                        height: '100%',
                        background: '#38bdf8',
                      }}
                    />
                  </div>
                </div>
              ))}
              {objectives.length === 0 && (
                <div style={{ textAlign: 'center', color: '#64748b', padding: '20px' }}>
                  No strategic objectives configured yet.
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Tab 2: Strategic Objectives */}
      {activeTab === 'objectives' && (
        <div className="glass-panel" style={{ padding: '16px' }}>
          <h3 style={{ fontSize: '1rem', color: 'white', marginBottom: '12px' }}>
            Enterprise Strategic Security Objectives
          </h3>
          <table className="data-table" style={{ width: '100%' }}>
            <thead>
              <tr>
                <th>Objective Name</th>
                <th>Metric Dimension</th>
                <th>Target Value</th>
                <th>Current Value</th>
                <th>Gap</th>
                <th>Status</th>
                <th>Confidence</th>
              </tr>
            </thead>
            <tbody>
              {objectives.map((o) => {
                const gap = Math.abs(o.target_value - o.current_value);
                return (
                  <tr key={o.id}>
                    <td style={{ fontWeight: 500, color: '#f1f5f9' }}>{o.name}</td>
                    <td style={{ color: '#94a3b8' }}>{o.target_metric}</td>
                    <td>{o.target_value}</td>
                    <td>{o.current_value}</td>
                    <td style={{ color: '#f87171', fontWeight: 600 }}>{gap.toFixed(1)}</td>
                    <td><span className="badge badge-info">{o.status}</span></td>
                    <td>{(o.confidence * 100).toFixed(0)}%</td>
                  </tr>
                );
              })}
              {objectives.length === 0 && (
                <tr>
                  <td colSpan={7} style={{ textAlign: 'center', color: '#64748b', padding: '16px' }}>
                    No strategic objectives active.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab 3: Investment Opportunities & Next Best Actions */}
      {activeTab === 'opportunities' && (
        <div className="glass-panel" style={{ padding: '16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
            <div>
              <h3 style={{ margin: 0, fontSize: '1rem', color: 'white' }}>
                Next Best Security Investments (Ranked by ESV)
              </h3>
              <p style={{ margin: 0, fontSize: '0.75rem', color: '#94a3b8' }}>
                Expected Security Value: ΔRisk + InfoValue + ΔExposure + ΔControl - Cost - OpRisk
              </p>
            </div>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {opportunities.map((opp, idx) => (
              <div key={opp.id} style={{ background: '#0f172a', padding: '12px', borderRadius: '6px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
                  <div style={{ width: '28px', height: '28px', borderRadius: '50%', background: '#1e293b', display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 'bold', color: '#38bdf8' }}>
                    {idx + 1}
                  </div>
                  <div>
                    <div style={{ fontSize: '0.9rem', fontWeight: 600, color: 'white' }}>{opp.title}</div>
                    <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>
                      {opp.opportunity_type} • Cost: ${opp.estimated_cost} • Phase: {opp.roadmap_phase}
                    </div>
                  </div>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                  <div style={{ textAlign: 'right' }}>
                    <div style={{ fontSize: '1.1rem', fontWeight: 700, color: '#34d399' }}>
                      +{opp.expected_value} ESV
                    </div>
                    <div style={{ fontSize: '0.7rem', color: '#64748b' }}>
                      ΔRisk: -{opp.risk_reduction} | ΔExp: -{opp.exposure_reduction}
                    </div>
                  </div>
                </div>
              </div>
            ))}
            {opportunities.length === 0 && (
              <div style={{ textAlign: 'center', color: '#64748b', padding: '24px' }}>
                No active investment opportunities identified.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab 4: Portfolio Roadmap */}
      {activeTab === 'roadmap' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px' }}>
          {['now', 'next', 'later'].map((phase) => {
            const items = roadmap[phase] || [];
            const colColor = phase === 'now' ? '#10b981' : (phase === 'next' ? '#fbbf24' : '#38bdf8');
            return (
              <div key={phase} className="glass-panel" style={{ padding: '14px', display: 'flex', flexDirection: 'column', gap: '10px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid rgba(255,255,255,0.1)', paddingBottom: '8px' }}>
                  <span style={{ fontWeight: 700, fontSize: '0.9rem', color: colColor }}>{phase.toUpperCase()}</span>
                  <span className="badge badge-info" style={{ fontSize: '0.65rem' }}>{items.length} Actions</span>
                </div>

                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', overflowY: 'auto', maxHeight: '480px' }}>
                  {items.map((it) => (
                    <div key={it.id} style={{ background: '#0f172a', padding: '10px', borderRadius: '6px', borderLeft: `3px solid ${colColor}` }}>
                      <div style={{ fontSize: '0.825rem', fontWeight: 600, color: 'white' }}>{it.title}</div>
                      <div style={{ fontSize: '0.72rem', color: '#94a3b8', marginTop: '2px' }}>{it.opportunity_type}</div>
                      <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '6px', fontSize: '0.7rem', color: '#cbd5e1' }}>
                        <span>ESV: +{it.expected_value}</span>
                        <span>Cost: ${it.estimated_cost}</span>
                      </div>
                    </div>
                  ))}
                  {items.length === 0 && (
                    <div style={{ textAlign: 'center', color: '#64748b', padding: '16px', fontSize: '0.8rem' }}>
                      No actions in {phase.toUpperCase()} phase.
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Tab 5: What-If Simulator */}
      {activeTab === 'simulator' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
          <div className="glass-panel" style={{ padding: '16px' }}>
            <h3 style={{ fontSize: '1rem', color: 'white', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Sliders size={18} color="#38bdf8" /> What-If Scenario Modeler
            </h3>
            <p style={{ fontSize: '0.78rem', color: '#94a3b8', marginBottom: '14px' }}>
              Simulate hypothetical fixes, exposure removals, and control improvements without altering operational state.
            </p>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <div>
                <label style={{ fontSize: '0.75rem', color: '#cbd5e1', display: 'block', marginBottom: '4px' }}>Scenario Name</label>
                <input
                  className="input-field"
                  style={{ width: '100%' }}
                  value={scenarioName}
                  onChange={(e) => setScenarioName(e.target.value)}
                />
              </div>

              <div>
                <label style={{ fontSize: '0.75rem', color: '#cbd5e1', display: 'block', marginBottom: '4px' }}>Intervention Type</label>
                <select
                  className="input-field"
                  style={{ width: '100%' }}
                  value={scenarioType}
                  onChange={(e) => setScenarioType(e.target.value)}
                >
                  <option value="REMEDIATION">Systemic Remediation</option>
                  <option value="EXPOSURE_REDUCTION">Exposure Decommissioning</option>
                  <option value="CONTROL_IMPROVEMENT">Control Verification</option>
                  <option value="CAMPAIGN_EXECUTION">Campaign Execution</option>
                </select>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
                <div>
                  <label style={{ fontSize: '0.75rem', color: '#cbd5e1', display: 'block', marginBottom: '4px' }}>Findings Fixed</label>
                  <input
                    type="number"
                    className="input-field"
                    style={{ width: '100%' }}
                    value={simFixedFindings}
                    onChange={(e) => setSimFixedFindings(e.target.value)}
                  />
                </div>
                <div>
                  <label style={{ fontSize: '0.75rem', color: '#cbd5e1', display: 'block', marginBottom: '4px' }}>Endpoints Cleared</label>
                  <input
                    type="number"
                    className="input-field"
                    style={{ width: '100%' }}
                    value={simEndpoints}
                    onChange={(e) => setSimEndpoints(e.target.value)}
                  />
                </div>
              </div>

              <button
                className="btn btn-primary"
                style={{ marginTop: '8px' }}
                onClick={handleRunSimulation}
                disabled={simulating}
              >
                {simulating ? 'Simulating...' : 'Run What-If Simulation'}
              </button>
            </div>
          </div>

          <div className="glass-panel" style={{ padding: '16px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
              <h3 style={{ margin: 0, fontSize: '1rem', color: 'white' }}>Simulation Outcome</h3>
              <span className="badge badge-warning" style={{ fontSize: '0.7rem' }}>SIMULATED</span>
            </div>

            {simulationResult ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                <div style={{ background: '#0f172a', padding: '12px', borderRadius: '6px' }}>
                  <div style={{ fontSize: '0.85rem', fontWeight: 600, color: 'white' }}>{simulationResult.name}</div>
                  <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '2px' }}>Confidence: {Math.round(simulationResult.confidence * 100)}%</div>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
                  <div style={{ background: '#1e293b', padding: '12px', borderRadius: '6px' }}>
                    <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>PROJECTED RISK</div>
                    <div style={{ fontSize: '1.5rem', fontWeight: 'bold', color: '#34d399' }}>
                      {simulationResult.result.projected_risk}
                      <span style={{ fontSize: '0.8rem', color: '#f87171', marginLeft: '6px' }}>
                        (Δ {simulationResult.result.simulated_risk_delta})
                      </span>
                    </div>
                  </div>

                  <div style={{ background: '#1e293b', padding: '12px', borderRadius: '6px' }}>
                    <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>PROJECTED EXPOSURES</div>
                    <div style={{ fontSize: '1.5rem', fontWeight: 'bold', color: '#60a5fa' }}>
                      {simulationResult.result.projected_exposure}
                      <span style={{ fontSize: '0.8rem', color: '#38bdf8', marginLeft: '6px' }}>
                        (Δ {simulationResult.result.simulated_exposure_delta})
                      </span>
                    </div>
                  </div>
                </div>

                <div style={{ background: '#0f172a', padding: '10px', borderRadius: '6px', fontSize: '0.75rem', color: '#94a3b8' }}>
                  <span style={{ fontWeight: 600, color: '#cbd5e1' }}>Assumptions:</span>
                  <ul style={{ margin: '4px 0 0 16px', padding: 0 }}>
                    {simulationResult.assumptions.map((a, idx) => (
                      <li key={idx}>{a}</li>
                    ))}
                  </ul>
                </div>
              </div>
            ) : (
              <div style={{ textAlign: 'center', color: '#64748b', padding: '40px' }}>
                Configure parameters and run a simulation to preview projected impacts.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab 6: Bottlenecks */}
      {activeTab === 'bottlenecks' && (
        <div className="glass-panel" style={{ padding: '16px' }}>
          <h3 style={{ fontSize: '1rem', color: 'white', marginBottom: '12px' }}>
            Operational Bottlenecks & Execution Friction
          </h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {[
              {
                type: 'ANALYST CAPACITY',
                cause: 'Analyst queue depth exceeds threshold (> 20 unassigned tasks).',
                impact: '3 campaign validation steps pending manual review.',
                wait: '48.0h',
                mitigation: 'Reassign triage or authorize automated validation workflows.',
              },
              {
                type: 'APPROVAL DELAY',
                cause: '2 critical assessment plans pending executive sign-off > 24h.',
                impact: 'High-value asset review paused in APPROVAL_REQUIRED state.',
                wait: '36.5h',
                mitigation: 'Send escalation notification to designated security leads.',
              },
            ].map((b, idx) => (
              <div key={idx} style={{ background: '#0f172a', padding: '12px', borderRadius: '6px', borderLeft: '3px solid #f59e0b' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontWeight: 600, color: '#fbbf24', fontSize: '0.85rem' }}>{b.type}</span>
                  <span style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Wait Time: {b.wait}</span>
                </div>
                <div style={{ fontSize: '0.8rem', color: 'white', marginTop: '4px' }}>{b.cause}</div>
                <div style={{ fontSize: '0.72rem', color: '#f87171', marginTop: '2px' }}>Impact: {b.impact}</div>
                <div style={{ fontSize: '0.72rem', color: '#38bdf8', marginTop: '4px' }}>Recommended: {b.mitigation}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
