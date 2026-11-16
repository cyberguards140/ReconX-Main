import React, { useState, useEffect } from 'react';
import {
  Globe,
  Shield,
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  RefreshCw,
  Eye,
  Layers,
  Filter,
  Search,
  Zap,
  Radio,
  Server,
  Terminal,
  Activity,
  GitCommit,
  CheckCircle,
  XCircle,
  Clock,
  ExternalLink,
  Flame,
} from 'lucide-react';

export default function ExposureCenterView({ activeProject }) {
  const [activeTab, setActiveTab] = useState('overview');
  const [loading, setLoading] = useState(false);
  const [selectedExposure, setSelectedExposure] = useState(null);
  const [filterType, setFilterType] = useState('ALL');
  const [filterInternet, setFilterInternet] = useState('ALL');
  const [searchQuery, setSearchQuery] = useState('');

  // Overview metrics state
  const [overview, setOverview] = useState({
    total_exposures: 14,
    internet_facing_count: 5,
    high_risk_count: 3,
    critical_count: 1,
    unexpected_count: 2,
    policy_violations_count: 1,
    unprotected_count: 3,
    detection_gaps_count: 4,
    control_gaps_count: 3,
    regressions_count: 1,
    exposure_debt_score: 42.5,
    overall_exposure_risk: 68.2,
    posture_trend: 'STABLE',
  });

  // Exposures sample list
  const [exposures, setExposures] = useState([
    {
      id: 'exp-admin-portal',
      canonical_identifier: 'https://admin.corp.internal/management',
      exposure_type: 'ADMIN_INTERFACE',
      exposure_state: 'MONITORED',
      exposure_status: 'SUSPICIOUS',
      internet_exposed: true,
      externally_reachable: true,
      authenticated: false,
      authorization_boundary: 'PUBLIC',
      production: true,
      business_criticality: 'CRITICAL',
      data_sensitivity: 'CONFIDENTIAL',
      risk_score: 92.0,
      blast_radius: 'ORGANIZATION',
      control_coverage: 'UNPROTECTED',
      detection_coverage: 'NOT_OBSERVED',
      first_observed: '2026-09-01T10:00:00Z',
      last_observed: new Date().toISOString(),
      contributors: [
        { name: 'Internet exposure', impact: 20 },
        { name: 'High-value asset', impact: 18 },
        { name: 'Weak control coverage', impact: 10 },
        { name: 'Detection gap', impact: 7 },
      ],
      mitigations: [],
    },
    {
      id: 'exp-mysql-prod',
      canonical_identifier: '198.51.100.24:3306/tcp',
      exposure_type: 'OPEN_PORT',
      exposure_state: 'REGRESSED',
      exposure_status: 'EXPOSED',
      internet_exposed: true,
      externally_reachable: true,
      authenticated: false,
      authorization_boundary: 'PUBLIC',
      production: true,
      business_criticality: 'CRITICAL',
      data_sensitivity: 'PCI',
      risk_score: 96.0,
      blast_radius: 'PROJECT',
      control_coverage: 'UNPROTECTED',
      detection_coverage: 'PARTIAL',
      first_observed: '2026-08-15T08:00:00Z',
      last_observed: new Date().toISOString(),
      contributors: [
        { name: 'Internet exposure', impact: 20 },
        { name: 'Direct database port', impact: 25 },
        { name: 'Historical recurrence', impact: 6 },
      ],
      mitigations: [],
    },
    {
      id: 'exp-api-gateway',
      canonical_identifier: 'https://api.example.com/v1/auth',
      exposure_type: 'AUTHENTICATION_SURFACE',
      exposure_state: 'ASSESSED',
      exposure_status: 'OBSERVED',
      internet_exposed: true,
      externally_reachable: true,
      authenticated: true,
      authorization_boundary: 'OAUTH2',
      production: true,
      business_criticality: 'HIGH',
      data_sensitivity: 'INTERNAL',
      risk_score: 48.0,
      blast_radius: 'SERVICE',
      control_coverage: 'PROTECTED',
      detection_coverage: 'COVERED',
      first_observed: '2026-08-01T12:00:00Z',
      last_observed: new Date().toISOString(),
      contributors: [
        { name: 'Internet exposure', impact: 20 },
        { name: 'Business criticality', impact: 12 },
      ],
      mitigations: [
        { name: 'Strong authentication', impact: -8 },
        { name: 'Active defensive controls', impact: -6 },
      ],
    },
    {
      id: 'exp-nginx-ingress',
      canonical_identifier: 'nginx:1.22.1',
      exposure_type: 'EXPOSED_TECHNOLOGY',
      exposure_state: 'MONITORED',
      exposure_status: 'OBSERVED',
      internet_exposed: true,
      externally_reachable: true,
      authenticated: true,
      authorization_boundary: 'PUBLIC',
      production: true,
      business_criticality: 'MEDIUM',
      data_sensitivity: 'INTERNAL',
      risk_score: 35.0,
      blast_radius: 'LIMITED',
      control_coverage: 'PROTECTED',
      detection_coverage: 'COVERED',
      first_observed: '2026-08-10T14:00:00Z',
      last_observed: new Date().toISOString(),
      contributors: [{ name: 'Internet exposure', impact: 20 }],
      mitigations: [{ name: 'Active defensive controls', impact: -6 }],
    },
  ]);

  // Toxic combinations sample list
  const [combinations, setCombinations] = useState([
    {
      id: 'combo-1',
      title: 'Internet-Facing Administrative Interface without Strong Authentication',
      combination_type: 'TOXIC_ADMIN_EXPOSURE',
      severity: 'CRITICAL',
      risk_score: 94.0,
      confidence: 0.92,
      components: ['exp-admin-portal'],
      recommended_action: 'Place administrative interface behind VPN/SSO and restrict public ingress',
      evidence: 'Administrative management surface is exposed directly to the Internet without an authenticated perimeter gate',
    },
    {
      id: 'combo-2',
      title: 'Direct Internet Exposure of Production Database Port',
      combination_type: 'TOXIC_DATABASE_EXPOSURE',
      severity: 'CRITICAL',
      risk_score: 96.0,
      confidence: 0.95,
      components: ['exp-mysql-prod'],
      recommended_action: 'Block database port ingress immediately via security group or firewall',
      evidence: 'Production database port (MySQL port 3306) observed reachable from public Internet without ACL',
    },
  ]);

  const filteredExposures = exposures.filter((e) => {
    if (filterType !== 'ALL' && e.exposure_type !== filterType) return false;
    if (filterInternet === 'INTERNET' && !e.internet_exposed) return false;
    if (filterInternet === 'INTERNAL' && e.internet_exposed) return false;
    if (searchQuery && !e.canonical_identifier.toLowerCase().includes(searchQuery.toLowerCase())) return false;
    return true;
  });

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', color: '#e2e8f0' }}>
      {/* Top Header */}
      <div
        style={{
          padding: '16px 24px',
          borderBottom: '1px solid #1e293b',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          background: 'rgba(15, 23, 42, 0.65)',
        }}
      >
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Globe style={{ color: '#38bdf8', width: 22, height: 22 }} />
            <h2 style={{ margin: 0, fontSize: '1.25rem', fontWeight: 600, color: '#f8fafc' }}>
              Continuous Exposure Management & Attack Surface Intelligence
            </h2>
            <span
              style={{
                fontSize: '0.7rem',
                background: '#0369a1',
                color: '#e0f2fe',
                padding: '2px 8px',
                borderRadius: '999px',
                fontWeight: 600,
              }}
            >
              PHASE 16
            </span>
          </div>
          <p style={{ margin: '4px 0 0 0', fontSize: '0.82rem', color: '#94a3b8' }}>
            Contextual Attack Surface Risk, Perimeter Reachability, Toxic Combinations & Drift Intelligence
          </p>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <button
            onClick={() => setLoading(!loading)}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '6px 12px',
              borderRadius: '6px',
              background: '#1e293b',
              color: '#e2e8f0',
              border: '1px solid #334155',
              cursor: 'pointer',
              fontSize: '0.8rem',
            }}
          >
            <RefreshCw style={{ width: 14, height: 14 }} className={loading ? 'spin' : ''} />
            Evaluate Surface
          </button>
        </div>
      </div>

      {/* Tabs */}
      <div
        style={{
          display: 'flex',
          gap: '8px',
          padding: '8px 24px',
          borderBottom: '1px solid #1e293b',
          background: '#090d16',
        }}
      >
        {[
          { id: 'overview', label: 'Overview & Posture', icon: Activity },
          { id: 'explorer', label: 'Exposure Explorer', icon: Globe },
          { id: 'combinations', label: 'Toxic Combinations', icon: Flame },
          { id: 'drift', label: 'Drift & Regressions', icon: GitCommit },
          { id: 'baselines', label: 'Baselines & Policies', icon: ShieldCheck },
        ].map((tab) => {
          const Icon = tab.icon;
          const active = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '8px 14px',
                borderRadius: '6px',
                background: active ? '#1e293b' : 'transparent',
                color: active ? '#38bdf8' : '#94a3b8',
                border: active ? '1px solid #38bdf8' : '1px solid transparent',
                cursor: 'pointer',
                fontSize: '0.82rem',
                fontWeight: active ? 600 : 500,
              }}
            >
              <Icon style={{ width: 16, height: 16 }} />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Main Content Area */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '20px 24px' }}>
        {activeTab === 'overview' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
            {/* KPI Cards Grid */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px' }}>
              <div className="glass-panel" style={{ padding: '16px', borderRadius: '8px' }}>
                <div style={{ fontSize: '0.75rem', color: '#94a3b8', textTransform: 'uppercase' }}>
                  Perimeter Risk Score
                </div>
                <div style={{ fontSize: '1.8rem', fontWeight: 700, color: '#f43f5e', marginTop: '6px' }}>
                  {overview.overall_exposure_risk} / 100
                </div>
                <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '4px' }}>
                  Trend: <span style={{ color: '#10b981', fontWeight: 600 }}>{overview.posture_trend}</span>
                </div>
              </div>

              <div className="glass-panel" style={{ padding: '16px', borderRadius: '8px' }}>
                <div style={{ fontSize: '0.75rem', color: '#94a3b8', textTransform: 'uppercase' }}>
                  Internet-Facing Surfaces
                </div>
                <div style={{ fontSize: '1.8rem', fontWeight: 700, color: '#fbbf24', marginTop: '6px' }}>
                  {overview.internet_facing_count}
                </div>
                <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '4px' }}>
                  Out of {overview.total_exposures} total tracked exposures
                </div>
              </div>

              <div className="glass-panel" style={{ padding: '16px', borderRadius: '8px' }}>
                <div style={{ fontSize: '0.75rem', color: '#94a3b8', textTransform: 'uppercase' }}>
                  Critical & High Risk
                </div>
                <div style={{ fontSize: '1.8rem', fontWeight: 700, color: '#f43f5e', marginTop: '6px' }}>
                  {overview.critical_count + overview.high_risk_count}
                </div>
                <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '4px' }}>
                  {overview.critical_count} critical, {overview.high_risk_count} high
                </div>
              </div>

              <div className="glass-panel" style={{ padding: '16px', borderRadius: '8px' }}>
                <div style={{ fontSize: '0.75rem', color: '#94a3b8', textTransform: 'uppercase' }}>
                  Exposure Technical Debt
                </div>
                <div style={{ fontSize: '1.8rem', fontWeight: 700, color: '#a78bfa', marginTop: '6px' }}>
                  {overview.exposure_debt_score}
                </div>
                <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '4px' }}>
                  {overview.unprotected_count} unprotected, {overview.policy_violations_count} policy violations
                </div>
              </div>
            </div>

            {/* Posture Bar & Philosophy */}
            <div className="glass-panel" style={{ padding: '20px', borderRadius: '8px' }}>
              <h3 style={{ margin: '0 0 10px 0', fontSize: '1.05rem', color: '#f8fafc' }}>
                Core Philosophy: Exposure is Not Automatically a Vulnerability
              </h3>
              <p style={{ margin: 0, fontSize: '0.85rem', color: '#94a3b8', lineHeight: 1.6 }}>
                An exposed service, endpoint, port, or cloud resource is an <em>observation</em>. Horizon Phase 16
                models exposure contextually: factoring in reachability boundaries, business criticality, authentication
                prerequisites, control coverage, attack-path position, and external threat signals. Never convert an
                exposure into a confirmed finding without ground-truth evidence.
              </p>
            </div>

            {/* Quick Summary of High Risk Exposures */}
            <div className="glass-panel" style={{ padding: '20px', borderRadius: '8px' }}>
              <h3 style={{ margin: '0 0 16px 0', fontSize: '1rem', color: '#f8fafc' }}>
                High Priority Perimeter Exposures
              </h3>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {exposures.map((e) => (
                  <div
                    key={e.id}
                    onClick={() => setSelectedExposure(e)}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      padding: '12px 16px',
                      borderRadius: '6px',
                      background: '#131b2e',
                      border: '1px solid #1e293b',
                      cursor: 'pointer',
                    }}
                  >
                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <span style={{ fontWeight: 600, color: '#f8fafc', fontSize: '0.9rem' }}>
                          {e.canonical_identifier}
                        </span>
                        <span
                          style={{
                            fontSize: '0.7rem',
                            background: '#334155',
                            padding: '2px 6px',
                            borderRadius: '4px',
                            color: '#94a3b8',
                          }}
                        >
                          {e.exposure_type}
                        </span>
                        {e.internet_exposed && (
                          <span
                            style={{
                              fontSize: '0.7rem',
                              background: '#7f1d1d',
                              color: '#fca5a5',
                              padding: '2px 6px',
                              borderRadius: '4px',
                              fontWeight: 600,
                            }}
                          >
                            INTERNET FACING
                          </span>
                        )}
                      </div>
                      <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '4px' }}>
                        Controls: {e.control_coverage} | Detection: {e.detection_coverage} | Blast Radius:{' '}
                        {e.blast_radius}
                      </div>
                    </div>

                    <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                      <div style={{ textAlign: 'right' }}>
                        <div style={{ fontSize: '0.7rem', color: '#94a3b8' }}>RISK SCORE</div>
                        <div
                          style={{
                            fontSize: '1.1rem',
                            fontWeight: 700,
                            color: e.risk_score >= 80 ? '#f43f5e' : '#fbbf24',
                          }}
                        >
                          {e.risk_score}
                        </div>
                      </div>
                      <Eye style={{ width: 18, height: 18, color: '#64748b' }} />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {activeTab === 'explorer' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            {/* Filter Bar */}
            <div
              style={{
                display: 'flex',
                gap: '12px',
                alignItems: 'center',
                padding: '12px 16px',
                background: '#0f172a',
                borderRadius: '8px',
                border: '1px solid #1e293b',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flex: 1 }}>
                <Search style={{ width: 16, height: 16, color: '#64748b' }} />
                <input
                  type="text"
                  placeholder="Search canonical identifier, port, endpoint..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  style={{
                    background: 'transparent',
                    border: 'none',
                    color: '#f8fafc',
                    outline: 'none',
                    fontSize: '0.85rem',
                    width: '100%',
                  }}
                />
              </div>

              <select
                value={filterInternet}
                onChange={(e) => setFilterInternet(e.target.value)}
                style={{
                  background: '#1e293b',
                  color: '#e2e8f0',
                  border: '1px solid #334155',
                  padding: '6px 12px',
                  borderRadius: '6px',
                  fontSize: '0.8rem',
                }}
              >
                <option value="ALL">All Reachability</option>
                <option value="INTERNET">Internet Exposed Only</option>
                <option value="INTERNAL">Internal Only</option>
              </select>

              <select
                value={filterType}
                onChange={(e) => setFilterType(e.target.value)}
                style={{
                  background: '#1e293b',
                  color: '#e2e8f0',
                  border: '1px solid #334155',
                  padding: '6px 12px',
                  borderRadius: '6px',
                  fontSize: '0.8rem',
                }}
              >
                <option value="ALL">All Exposure Types</option>
                <option value="ADMIN_INTERFACE">Admin Interface</option>
                <option value="OPEN_PORT">Open Port</option>
                <option value="AUTHENTICATION_SURFACE">Auth Surface</option>
                <option value="EXPOSED_TECHNOLOGY">Technology</option>
              </select>
            </div>

            {/* Table */}
            <div className="glass-panel" style={{ borderRadius: '8px', overflow: 'hidden' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.82rem' }}>
                <thead>
                  <tr style={{ borderBottom: '1px solid #1e293b', background: '#0b0f19', color: '#94a3b8' }}>
                    <th style={{ padding: '12px 16px' }}>Canonical Exposure</th>
                    <th style={{ padding: '12px 16px' }}>Type</th>
                    <th style={{ padding: '12px 16px' }}>Reachability</th>
                    <th style={{ padding: '12px 16px' }}>Controls</th>
                    <th style={{ padding: '12px 16px' }}>Detection</th>
                    <th style={{ padding: '12px 16px' }}>Risk</th>
                    <th style={{ padding: '12px 16px' }}>Status</th>
                    <th style={{ padding: '12px 16px' }}>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredExposures.map((e) => (
                    <tr key={e.id} style={{ borderBottom: '1px solid #1e293b', background: 'rgba(15, 23, 42, 0.4)' }}>
                      <td style={{ padding: '12px 16px', fontWeight: 600, color: '#f8fafc' }}>
                        {e.canonical_identifier}
                      </td>
                      <td style={{ padding: '12px 16px', color: '#94a3b8' }}>{e.exposure_type}</td>
                      <td style={{ padding: '12px 16px' }}>
                        {e.internet_exposed ? (
                          <span style={{ color: '#f87171', fontWeight: 600 }}>Internet</span>
                        ) : (
                          <span style={{ color: '#4ade80' }}>Internal</span>
                        )}
                      </td>
                      <td style={{ padding: '12px 16px', color: e.control_coverage === 'PROTECTED' ? '#4ade80' : '#fbbf24' }}>
                        {e.control_coverage}
                      </td>
                      <td style={{ padding: '12px 16px', color: '#94a3b8' }}>{e.detection_coverage}</td>
                      <td style={{ padding: '12px 16px', fontWeight: 700, color: e.risk_score >= 80 ? '#f43f5e' : '#fbbf24' }}>
                        {e.risk_score}
                      </td>
                      <td style={{ padding: '12px 16px' }}>
                        <span
                          style={{
                            background: '#1e293b',
                            padding: '3px 8px',
                            borderRadius: '4px',
                            fontSize: '0.75rem',
                            color: '#94a3b8',
                          }}
                        >
                          {e.exposure_status}
                        </span>
                      </td>
                      <td style={{ padding: '12px 16px' }}>
                        <button
                          onClick={() => setSelectedExposure(e)}
                          style={{
                            background: '#1e293b',
                            border: '1px solid #334155',
                            color: '#38bdf8',
                            padding: '4px 8px',
                            borderRadius: '4px',
                            cursor: 'pointer',
                            fontSize: '0.75rem',
                          }}
                        >
                          View Details
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {activeTab === 'combinations' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <div className="glass-panel" style={{ padding: '16px', borderRadius: '8px' }}>
              <h3 style={{ margin: '0 0 6px 0', fontSize: '1.05rem', color: '#f8fafc' }}>
                Active Toxic Exposure Combinations
              </h3>
              <p style={{ margin: 0, fontSize: '0.82rem', color: '#94a3b8' }}>
                Compound conditions where multiple exposures or missing controls combine to amplify systemic perimeter risk.
              </p>
            </div>

            {combinations.map((c) => (
              <div
                key={c.id}
                className="glass-panel"
                style={{ padding: '20px', borderRadius: '8px', borderLeft: '4px solid #f43f5e' }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                  <div>
                    <span
                      style={{
                        fontSize: '0.7rem',
                        fontWeight: 700,
                        background: '#7f1d1d',
                        color: '#fca5a5',
                        padding: '2px 8px',
                        borderRadius: '4px',
                      }}
                    >
                      {c.severity} RISK
                    </span>
                    <h4 style={{ margin: '8px 0 4px 0', fontSize: '1.1rem', color: '#f8fafc' }}>{c.title}</h4>
                    <div style={{ fontSize: '0.8rem', color: '#94a3b8' }}>Pattern: {c.combination_type}</div>
                  </div>

                  <div style={{ textAlign: 'right' }}>
                    <div style={{ fontSize: '0.7rem', color: '#94a3b8' }}>COMPOUND RISK</div>
                    <div style={{ fontSize: '1.4rem', fontWeight: 700, color: '#f43f5e' }}>{c.risk_score}</div>
                  </div>
                </div>

                <div style={{ margin: '14px 0', padding: '12px', background: '#0b0f19', borderRadius: '6px' }}>
                  <div style={{ fontSize: '0.75rem', color: '#64748b', fontWeight: 600 }}>EVIDENCE SUMMARY</div>
                  <div style={{ fontSize: '0.85rem', color: '#cbd5e1', marginTop: '4px' }}>{c.evidence}</div>
                </div>

                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div style={{ fontSize: '0.8rem', color: '#38bdf8' }}>
                    <strong>Recommended Action:</strong> {c.recommended_action}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}

        {activeTab === 'drift' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <div className="glass-panel" style={{ padding: '20px', borderRadius: '8px' }}>
              <h3 style={{ margin: '0 0 10px 0', fontSize: '1rem', color: '#f8fafc' }}>Exposure Regressions</h3>
              <p style={{ margin: '0 0 16px 0', fontSize: '0.82rem', color: '#94a3b8' }}>
                Previously remediated or resolved exposures that have re-emerged on the attack surface.
              </p>
              <div
                style={{
                  padding: '14px',
                  borderRadius: '6px',
                  background: '#131b2e',
                  border: '1px solid #7f1d1d',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                }}
              >
                <div>
                  <div style={{ fontWeight: 600, color: '#fca5a5' }}>
                    Database Port Exposure Regressed: 198.51.100.24:3306/tcp
                  </div>
                  <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '4px' }}>
                    Previously resolved on 2026-08-20, detected active again on 2026-09-07 | Risk Delta: +25.0
                  </div>
                </div>
                <span style={{ fontSize: '0.75rem', background: '#7f1d1d', color: '#fecaca', padding: '4px 8px', borderRadius: '4px', fontWeight: 700 }}>
                  ACTIVE REGRESSION
                </span>
              </div>
            </div>
          </div>
        )}

        {activeTab === 'baselines' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <div className="glass-panel" style={{ padding: '20px', borderRadius: '8px' }}>
              <h3 style={{ margin: '0 0 8px 0', fontSize: '1rem', color: '#f8fafc' }}>Active Attack Surface Baseline</h3>
              <p style={{ margin: '0 0 16px 0', fontSize: '0.82rem', color: '#94a3b8' }}>
                Defines expected domains, services, and ports. Any discovered public surface outside this baseline is flagged as UNEXPECTED.
              </p>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px' }}>
                <div style={{ background: '#0b0f19', padding: '14px', borderRadius: '6px' }}>
                  <div style={{ fontSize: '0.75rem', color: '#64748b', fontWeight: 600 }}>EXPECTED DOMAINS</div>
                  <div style={{ fontSize: '0.85rem', color: '#e2e8f0', marginTop: '6px' }}>
                    *.example.com, api.corp.internal, portal.example.com
                  </div>
                </div>
                <div style={{ background: '#0b0f19', padding: '14px', borderRadius: '6px' }}>
                  <div style={{ fontSize: '0.75rem', color: '#64748b', fontWeight: 600 }}>ALLOWED PORTS</div>
                  <div style={{ fontSize: '0.85rem', color: '#e2e8f0', marginTop: '6px' }}>
                    80 (HTTP), 443 (HTTPS), 8443 (Alt-HTTPS)
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Detail Modal */}
      {selectedExposure && (
        <div
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(0,0,0,0.8)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 1000,
          }}
        >
          <div
            className="glass-panel"
            style={{
              width: '700px',
              maxHeight: '80vh',
              overflowY: 'auto',
              borderRadius: '12px',
              padding: '24px',
              border: '1px solid #334155',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
              <div>
                <span
                  style={{
                    fontSize: '0.7rem',
                    background: '#0284c7',
                    color: '#e0f2fe',
                    padding: '2px 8px',
                    borderRadius: '4px',
                    fontWeight: 600,
                  }}
                >
                  {selectedExposure.exposure_type}
                </span>
                <h3 style={{ margin: '8px 0 4px 0', fontSize: '1.2rem', color: '#f8fafc' }}>
                  {selectedExposure.canonical_identifier}
                </h3>
                <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>ID: {selectedExposure.id}</div>
              </div>
              <button
                onClick={() => setSelectedExposure(null)}
                style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer', fontSize: '1.2rem' }}
              >
                ✕
              </button>
            </div>

            <div style={{ margin: '16px 0', padding: '12px', background: '#0b0f19', borderRadius: '8px' }}>
              <div style={{ fontSize: '0.75rem', color: '#64748b', fontWeight: 600 }}>RISK FACTOR BREAKDOWN</div>
              <div style={{ marginTop: '8px', display: 'flex', flexDirection: 'column', gap: '6px' }}>
                {selectedExposure.contributors && selectedExposure.contributors.map((c, i) => (
                  <div key={i} style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem' }}>
                    <span style={{ color: '#f8fafc' }}>{c.name}</span>
                    <span style={{ color: '#f43f5e', fontWeight: 600 }}>+{c.impact}</span>
                  </div>
                ))}
                {selectedExposure.mitigations && selectedExposure.mitigations.map((m, i) => (
                  <div key={i} style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem' }}>
                    <span style={{ color: '#f8fafc' }}>{m.name}</span>
                    <span style={{ color: '#10b981', fontWeight: 600 }}>{m.impact}</span>
                  </div>
                ))}
              </div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '12px', fontSize: '0.8rem' }}>
              <div><strong>Blast Radius:</strong> {selectedExposure.blast_radius}</div>
              <div><strong>Controls:</strong> {selectedExposure.control_coverage}</div>
              <div><strong>Detection:</strong> {selectedExposure.detection_coverage}</div>
              <div><strong>Production:</strong> {selectedExposure.production ? 'Yes' : 'No'}</div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
