/**
 * Horizon Stage 398: Security Research Campaign Orchestration Cockpit
 *
 * Provides a unified cockpit for Campaign Lifecycles, Adaptive Investigation Planning,
 * Work-Item Dependency Traversal, Evidence Review Governance, and Audited Outcomes.
 *
 * Stage Identifier: HZN-398-SECURITY-RESEARCH-CAMPAIGN-ORCHESTRATION
 * Safety Invariant: HZN-398-NO-SILENT-ACTIVE-OPERATIONS (max_offline_requests_budget = 0)
 */

import React, { useState, useEffect } from 'react';
import {
  Target,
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
} from 'lucide-react';

import {
  fetchStage398Status,
  fetchCampaigns,
  fetchCampaignDetails,
  fetchCampaignWorkItems,
  fetchCampaignEvidenceRequirements,
  fetchActivePlan,
  fetchCampaignProgress,
  approveCampaign,
  fetchCampaignTemplates,
  fetchAuditTrail,
} from '../api/researchCampaignOrchestration';

export default function ResearchCampaignOrchestrationCockpit() {
  const [activeSubTab, setActiveSubTab] = useState('overview');
  const [loading, setLoading] = useState(true);
  const [statusOverview, setStatusOverview] = useState(null);
  const [campaigns, setCampaigns] = useState([]);
  const [selectedCampaignId, setSelectedCampaignId] = useState(null);
  const [selectedCampaign, setSelectedCampaign] = useState(null);
  const [workItems, setWorkItems] = useState([]);
  const [evidenceRequirements, setEvidenceRequirements] = useState([]);
  const [activePlan, setActivePlan] = useState(null);
  const [progress, setProgress] = useState(null);
  const [templates, setTemplates] = useState([]);
  const [auditEvents, setAuditEvents] = useState([]);
  const [filterType, setFilterType] = useState('ALL');

  useEffect(() => {
    loadDashboardData();
  }, []);

  useEffect(() => {
    if (selectedCampaignId) {
      loadCampaignDetails(selectedCampaignId);
    }
  }, [selectedCampaignId]);

  const loadDashboardData = async () => {
    setLoading(true);
    try {
      const [st, camps, tpls, events] = await Promise.all([
        fetchStage398Status(),
        fetchCampaigns(),
        fetchCampaignTemplates(),
        fetchAuditTrail(),
      ]);
      setStatusOverview(st);
      setCampaigns(camps);
      setTemplates(tpls);
      setAuditEvents(events);
      if (camps.length > 0 && !selectedCampaignId) {
        setSelectedCampaignId(camps[0].campaign_id);
      }
    } catch (err) {
      console.error('Failed to load Stage 398 data:', err);
    } finally {
      setLoading(false);
    }
  };

  const loadCampaignDetails = async (campId) => {
    try {
      const [camp, items, evs, plan, prog] = await Promise.all([
        fetchCampaignDetails(campId),
        fetchCampaignWorkItems(campId),
        fetchCampaignEvidenceRequirements(campId),
        fetchActivePlan(campId),
        fetchCampaignProgress(campId),
      ]);
      setSelectedCampaign(camp || campaigns.find((c) => c.campaign_id === campId));
      setWorkItems(items);
      setEvidenceRequirements(evs);
      setActivePlan(plan);
      setProgress(prog);
    } catch (err) {
      console.error('Failed to load campaign details:', err);
    }
  };

  const handleApprove = async () => {
    if (!selectedCampaignId) return;
    try {
      await approveCampaign(selectedCampaignId, 'OPERATOR');
      await loadDashboardData();
      await loadCampaignDetails(selectedCampaignId);
    } catch (err) {
      alert(`Approval error: ${err.message}`);
    }
  };

  const filteredCampaigns = campaigns.filter((c) => {
    if (filterType === 'ALL') return true;
    return c.campaign_type === filterType;
  });

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '16px', color: '#e2e8f0', fontFamily: 'sans-serif' }}>
      {/* Header Banner */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: '#1e293b', padding: '16px 20px', borderRadius: '8px', border: '1px solid #334155' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Target size={22} color="#38bdf8" />
            <h2 style={{ margin: 0, fontSize: '18px', fontWeight: 600 }}>Stage 398: Security Research Campaign Orchestration</h2>
            <span style={{ fontSize: '11px', background: '#0284c7', color: '#fff', padding: '2px 8px', borderRadius: '12px', fontWeight: 500 }}>
              HZN-398
            </span>
          </div>
          <p style={{ margin: '4px 0 0', fontSize: '12px', color: '#94a3b8' }}>
            Adaptive Investigation Planning, Work-Item Dependency Management & Evidence Collection Governance
          </p>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <div style={{ textAlign: 'right' }}>
            <span style={{ fontSize: '11px', color: '#10b981', display: 'flex', alignItems: 'center', gap: '4px' }}>
              <Shield size={13} /> HZN-398-NO-SILENT-ACTIVE-OPERATIONS
            </span>
            <span style={{ fontSize: '10px', color: '#64748b' }}>Offline Budget: 0 requests</span>
          </div>
          <button
            onClick={loadDashboardData}
            style={{ display: 'flex', alignItems: 'center', gap: '6px', background: '#334155', border: 'none', color: '#fff', padding: '6px 12px', borderRadius: '6px', cursor: 'pointer', fontSize: '12px' }}
          >
            <RefreshCw size={13} /> Refresh
          </button>
        </div>
      </div>

      {/* Metric Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: '12px' }}>
        <div style={{ background: '#1e293b', padding: '12px 16px', borderRadius: '6px', border: '1px solid #334155' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8' }}>Total Campaigns</div>
          <div style={{ fontSize: '20px', fontWeight: 700, color: '#f8fafc', marginTop: '4px' }}>
            {statusOverview?.campaigns_total ?? campaigns.length}
          </div>
          <div style={{ fontSize: '10px', color: '#38bdf8', marginTop: '2px' }}>
            {statusOverview?.campaigns_active ?? 1} Active
          </div>
        </div>

        <div style={{ background: '#1e293b', padding: '12px 16px', borderRadius: '6px', border: '1px solid #334155' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8' }}>Work Items</div>
          <div style={{ fontSize: '20px', fontWeight: 700, color: '#f8fafc', marginTop: '4px' }}>
            {statusOverview?.work_items_total ?? 4}
          </div>
          <div style={{ fontSize: '10px', color: '#10b981', marginTop: '2px' }}>
            Topological DAG Active
          </div>
        </div>

        <div style={{ background: '#1e293b', padding: '12px 16px', borderRadius: '6px', border: '1px solid #334155' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8' }}>Evidence Requirements</div>
          <div style={{ fontSize: '20px', fontWeight: 700, color: '#f8fafc', marginTop: '4px' }}>
            {statusOverview?.evidence_requirements_total ?? 1}
          </div>
          <div style={{ fontSize: '10px', color: '#f59e0b', marginTop: '2px' }}>
            {statusOverview?.evidence_gaps_count ?? 1} Gaps Open
          </div>
        </div>

        <div style={{ background: '#1e293b', padding: '12px 16px', borderRadius: '6px', border: '1px solid #334155' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8' }}>Approvals Binding</div>
          <div style={{ fontSize: '20px', fontWeight: 700, color: '#f8fafc', marginTop: '4px' }}>
            {statusOverview?.approvals_issued ?? 1}
          </div>
          <div style={{ fontSize: '10px', color: '#a855f7', marginTop: '2px' }}>
            Version Bound
          </div>
        </div>

        <div style={{ background: '#1e293b', padding: '12px 16px', borderRadius: '6px', border: '1px solid #334155' }}>
          <div style={{ fontSize: '11px', color: '#94a3b8' }}>Safety State</div>
          <div style={{ fontSize: '16px', fontWeight: 700, color: '#10b981', marginTop: '4px' }}>
            ENFORCED
          </div>
          <div style={{ fontSize: '10px', color: '#64748b', marginTop: '2px' }}>
            Zero Silent Probes
          </div>
        </div>
      </div>

      {/* Sub-Navigation Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid #334155', paddingBottom: '4px' }}>
        {[
          { id: 'overview', label: 'Campaign Workspace', icon: Target },
          { id: 'planner', label: 'Investigation Planner & DAG', icon: GitFork },
          { id: 'evidence', label: 'Evidence Review Governance', icon: FileText },
          { id: 'templates', label: 'Playbook Templates', icon: Layers },
          { id: 'audit', label: 'Audit Timeline', icon: Clock },
        ].map((tab) => {
          const Icon = tab.icon;
          const isSelected = activeSubTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveSubTab(tab.id)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                background: isSelected ? '#334155' : 'transparent',
                color: isSelected ? '#38bdf8' : '#94a3b8',
                border: 'none',
                padding: '8px 14px',
                borderRadius: '6px',
                cursor: 'pointer',
                fontSize: '13px',
                fontWeight: isSelected ? 600 : 400,
              }}
            >
              <Icon size={14} /> {tab.label}
            </button>
          );
        })}
      </div>

      {/* Main Content Area */}
      {activeSubTab === 'overview' && (
        <div style={{ display: 'grid', gridTemplateColumns: '320px 1fr', gap: '16px' }}>
          {/* Campaign Selector Column */}
          <div style={{ background: '#1e293b', padding: '14px', borderRadius: '8px', border: '1px solid #334155' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
              <span style={{ fontSize: '13px', fontWeight: 600 }}>Campaigns ({filteredCampaigns.length})</span>
              <select
                value={filterType}
                onChange={(e) => setFilterType(e.target.value)}
                style={{ background: '#0f172a', border: '1px solid #334155', color: '#94a3b8', fontSize: '11px', padding: '2px 6px', borderRadius: '4px' }}
              >
                <option value="ALL">All Types</option>
                <option value="ATTACK_PATH_INVESTIGATION">Attack Path</option>
                <option value="EMERGING_THREAT_RESEARCH">Emerging Threat</option>
                <option value="HISTORICAL_CHANGE_INVESTIGATION">Historical Drift</option>
              </select>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', maxHeight: '540px', overflowY: 'auto' }}>
              {filteredCampaigns.map((c) => {
                const isSelected = c.campaign_id === selectedCampaignId;
                return (
                  <div
                    key={c.campaign_id}
                    onClick={() => setSelectedCampaignId(c.campaign_id)}
                    style={{
                      background: isSelected ? '#0f172a' : '#1e293b',
                      border: isSelected ? '1px solid #38bdf8' : '1px solid #334155',
                      padding: '10px',
                      borderRadius: '6px',
                      cursor: 'pointer',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span style={{ fontSize: '11px', fontWeight: 600, color: '#38bdf8' }}>{c.campaign_id}</span>
                      <span style={{ fontSize: '10px', padding: '2px 6px', borderRadius: '4px', background: c.status === 'ACTIVE' ? '#065f46' : '#334155', color: c.status === 'ACTIVE' ? '#34d399' : '#cbd5e1' }}>
                        {c.status}
                      </span>
                    </div>
                    <div style={{ fontSize: '12px', fontWeight: 500, color: '#f8fafc', marginTop: '4px' }}>{c.title}</div>
                    <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px' }}>{c.campaign_type}</div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Campaign Workspace Card */}
          <div style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
            {selectedCampaign ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                  <div>
                    <h3 style={{ margin: 0, fontSize: '16px', color: '#f8fafc' }}>{selectedCampaign.title}</h3>
                    <p style={{ margin: '4px 0 0', fontSize: '12px', color: '#94a3b8' }}>{selectedCampaign.description}</p>
                  </div>
                  {selectedCampaign.status !== 'APPROVED' && selectedCampaign.status !== 'ACTIVE' && (
                    <button
                      onClick={handleApprove}
                      style={{ background: '#0284c7', border: 'none', color: '#fff', padding: '6px 12px', borderRadius: '6px', cursor: 'pointer', fontSize: '12px', fontWeight: 600 }}
                    >
                      Grant Approval
                    </button>
                  )}
                </div>

                {/* Scope & Posture */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '10px', background: '#0f172a', padding: '10px 14px', borderRadius: '6px', border: '1px solid #334155' }}>
                  <div>
                    <span style={{ fontSize: '11px', color: '#64748b' }}>Priority Tier</span>
                    <div style={{ fontSize: '13px', fontWeight: 600, color: '#ef4444' }}>{selectedCampaign.priority}</div>
                  </div>
                  <div>
                    <span style={{ fontSize: '11px', color: '#64748b' }}>Plan Version</span>
                    <div style={{ fontSize: '13px', fontWeight: 600, color: '#38bdf8' }}>v{activePlan?.plan_version ?? 1}</div>
                  </div>
                  <div>
                    <span style={{ fontSize: '11px', color: '#64748b' }}>Targets</span>
                    <div style={{ fontSize: '13px', fontWeight: 600, color: '#e2e8f0' }}>{selectedCampaign.related_asset_ids?.join(', ') || '127.0.0.1'}</div>
                  </div>
                  <div>
                    <span style={{ fontSize: '11px', color: '#64748b' }}>Work Progress</span>
                    <div style={{ fontSize: '13px', fontWeight: 600, color: '#10b981' }}>
                      {progress ? `${(progress.work_completion_ratio * 100).toFixed(0)}%` : '0%'}
                    </div>
                  </div>
                </div>

                {/* Objectives */}
                <div>
                  <h4 style={{ margin: '0 0 8px', fontSize: '13px', color: '#cbd5e1' }}>Campaign Objectives ({selectedCampaign.objectives?.length || 0})</h4>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                    {selectedCampaign.objectives?.map((obj) => (
                      <div key={obj.objective_id} style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '12px', background: '#0f172a', padding: '6px 10px', borderRadius: '4px' }}>
                        <span style={{ color: obj.satisfied ? '#10b981' : '#f59e0b' }}>
                          {obj.satisfied ? <CheckCircle size={14} /> : <Clock size={14} />}
                        </span>
                        <span>{obj.description}</span>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Work Item Summary */}
                <div>
                  <h4 style={{ margin: '0 0 8px', fontSize: '13px', color: '#cbd5e1' }}>Associated Work Items ({workItems.length})</h4>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                    {workItems.map((wi) => (
                      <div key={wi.work_item_id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: '#0f172a', padding: '8px 12px', borderRadius: '4px', border: '1px solid #334155' }}>
                        <div>
                          <div style={{ fontSize: '12px', fontWeight: 500, color: '#f8fafc' }}>{wi.title}</div>
                          <div style={{ fontSize: '11px', color: '#64748b' }}>{wi.category} • Ref: {wi.responsible_capability_ref}</div>
                        </div>
                        <span style={{ fontSize: '11px', padding: '2px 8px', borderRadius: '4px', background: wi.status === 'COMPLETED' ? '#065f46' : '#334155', color: wi.status === 'COMPLETED' ? '#34d399' : '#cbd5e1' }}>
                          {wi.status}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            ) : (
              <div style={{ padding: '40px', textAlign: 'center', color: '#64748b' }}>Select a campaign to inspect its workspace.</div>
            )}
          </div>
        </div>
      )}

      {/* Investigation Planner & DAG Tab */}
      {activeSubTab === 'planner' && (
        <div style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
          <h3 style={{ margin: '0 0 8px', fontSize: '15px' }}>Topological Execution Sequence (Plan v{activePlan?.plan_version ?? 1})</h3>
          <p style={{ margin: '0 0 16px', fontSize: '12px', color: '#94a3b8' }}>
            Deterministic dependency execution graph with bounded cycle detection and blocker isolation.
          </p>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {workItems.map((item, idx) => {
              const hasDeps = item.dependencies && item.dependencies.length > 0;
              return (
                <div key={item.work_item_id} style={{ display: 'flex', alignItems: 'center', gap: '12px', background: '#0f172a', padding: '12px 16px', borderRadius: '6px', border: '1px solid #334155' }}>
                  <div style={{ fontSize: '12px', fontWeight: 700, color: '#38bdf8', width: '30px' }}>#{idx + 1}</div>
                  <div style={{ flex: 1 }}>
                    <div style={{ fontSize: '13px', fontWeight: 600, color: '#f8fafc' }}>{item.title}</div>
                    <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px' }}>
                      ID: {item.work_item_id} • Prerequisites: {hasDeps ? item.dependencies.join(', ') : 'None (Ready)'}
                    </div>
                  </div>
                  <div style={{ textAlign: 'right' }}>
                    <span style={{ fontSize: '11px', padding: '3px 8px', borderRadius: '4px', background: item.status === 'COMPLETED' ? '#065f46' : '#1e293b', color: item.status === 'COMPLETED' ? '#34d399' : '#94a3b8', border: '1px solid #334155' }}>
                      {item.status}
                    </span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Evidence Review Tab */}
      {activeSubTab === 'evidence' && (
        <div style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
          <h3 style={{ margin: '0 0 8px', fontSize: '15px' }}>Formal Evidence Requirements & Review</h3>
          <p style={{ margin: '0 0 16px', fontSize: '12px', color: '#94a3b8' }}>
            Governs empirical evidence validation against maximum freshness windows (max age) and provenance criteria.
          </p>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {evidenceRequirements.length > 0 ? (
              evidenceRequirements.map((ev) => (
                <div key={ev.requirement_id} style={{ background: '#0f172a', padding: '14px', borderRadius: '6px', border: '1px solid #334155' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontSize: '12px', fontWeight: 600, color: '#38bdf8' }}>{ev.requirement_id}</span>
                    <span style={{ fontSize: '11px', padding: '2px 8px', borderRadius: '4px', background: ev.status === 'ACCEPTED' ? '#065f46' : '#854d0e', color: ev.status === 'ACCEPTED' ? '#34d399' : '#fef08a' }}>
                      {ev.status}
                    </span>
                  </div>
                  <div style={{ fontSize: '13px', fontWeight: 500, color: '#f8fafc', marginTop: '4px' }}>{ev.description}</div>
                  <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>
                    Category: {ev.evidence_category} • Source Class: {ev.source_class} • Max Age: {ev.max_age_days}d
                  </div>
                  <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '6px', background: '#1e293b', padding: '6px 10px', borderRadius: '4px' }}>
                    <strong>Acceptance Criteria:</strong> {ev.acceptance_criteria}
                  </div>
                </div>
              ))
            ) : (
              <div style={{ padding: '30px', textAlign: 'center', color: '#64748b' }}>No evidence requirements registered for this campaign.</div>
            )}
          </div>
        </div>
      )}

      {/* Templates Tab */}
      {activeSubTab === 'templates' && (
        <div style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
          <h3 style={{ margin: '0 0 8px', fontSize: '15px' }}>Canonical Investigation Playbook Blueprints</h3>
          <p style={{ margin: '0 0 16px', fontSize: '12px', color: '#94a3b8' }}>
            Versioned templates are deep-copied into independent campaigns to avoid mutable hidden dependencies.
          </p>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '12px' }}>
            {templates.map((tpl) => (
              <div key={tpl.template_id} style={{ background: '#0f172a', padding: '14px', borderRadius: '6px', border: '1px solid #334155' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontSize: '12px', fontWeight: 600, color: '#38bdf8' }}>{tpl.template_id}</span>
                  <span style={{ fontSize: '10px', color: '#64748b' }}>v{tpl.version}</span>
                </div>
                <div style={{ fontSize: '13px', fontWeight: 600, color: '#f8fafc', marginTop: '4px' }}>{tpl.title_pattern}</div>
                <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px' }}>{tpl.description}</div>
                <div style={{ fontSize: '11px', color: '#64748b', marginTop: '8px' }}>
                  Default Objectives: {tpl.default_objectives?.length || 0}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Audit Timeline Tab */}
      {activeSubTab === 'audit' && (
        <div style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
          <h3 style={{ margin: '0 0 8px', fontSize: '15px' }}>Immutable Campaign Audit Trail</h3>
          <p style={{ margin: '0 0 16px', fontSize: '12px', color: '#94a3b8' }}>
            Append-only event log with credentials redaction and provenance correlation.
          </p>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', maxHeight: '500px', overflowY: 'auto' }}>
            {auditEvents.slice(-30).reverse().map((evt) => (
              <div key={evt.event_id} style={{ display: 'flex', alignItems: 'center', gap: '12px', background: '#0f172a', padding: '10px 14px', borderRadius: '6px', border: '1px solid #334155', fontSize: '12px' }}>
                <span style={{ color: '#38bdf8', fontSize: '11px', width: '130px' }}>{evt.timestamp?.slice(0, 19)}</span>
                <span style={{ fontWeight: 600, color: '#e2e8f0', width: '180px' }}>{evt.event_type}</span>
                <span style={{ color: '#94a3b8', flex: 1 }}>{evt.reason}</span>
                <span style={{ color: '#64748b', fontSize: '11px' }}>{evt.actor}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
