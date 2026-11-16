import React, { useState, useEffect } from 'react';
import { 
  Crosshair, 
  ShieldAlert, 
  CheckCircle2, 
  Clock, 
  AlertTriangle, 
  Zap, 
  ArrowRight, 
  Layers, 
  Sliders, 
  FileText, 
  RefreshCw, 
  Check, 
  X, 
  Pause, 
  HelpCircle,
  TrendingUp,
  Cpu
} from 'lucide-react';
import { apiFetch } from '../api/client';

export default function AssessmentPlanningView({ currentProject }) {
  const [activeSubTab, setActiveSubTab] = useState('overview');
  const [overview, setOverview] = useState(null);
  const [opportunities, setOpportunities] = useState([]);
  const [queue, setQueue] = useState([]);
  const [plans, setPlans] = useState([]);
  const [selectedOpportunity, setSelectedOpportunity] = useState(null);
  const [loading, setLoading] = useState(false);
  const [evaluating, setEvaluating] = useState(false);

  const projectId = currentProject?.id || 'default';

  useEffect(() => {
    fetchPlanningData();
  }, [projectId]);

  const fetchPlanningData = async () => {
    setLoading(true);
    try {
      const [ovData, qData, opData, plData] = await Promise.all([
        apiFetch(`/api/v1/assessment-planning/overview?project_id=${projectId}`).catch(() => null),
        apiFetch(`/api/v1/assessment-planning/queue?project_id=${projectId}`).catch(() => []),
        apiFetch(`/api/v1/assessment-planning/opportunities?project_id=${projectId}`).catch(() => []),
        apiFetch(`/api/v1/assessment-planning/plans?project_id=${projectId}`).catch(() => []),
      ]);
      setOverview(ovData);
      setQueue(qData || []);
      setOpportunities(opData || []);
      setPlans(plData || []);
    } catch (err) {
      console.error('Failed to load assessment planning data:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleEvaluate = async () => {
    setEvaluating(true);
    try {
      await apiFetch('/api/v1/assessment-planning/evaluate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ project_id: projectId }),
      });
      await fetchPlanningData();
    } catch (err) {
      alert(`Evaluation failed: ${err.message}`);
    } finally {
      setEvaluating(false);
    }
  };

  const handleAction = async (itemId, action) => {
    try {
      await apiFetch(`/api/v1/assessment-planning/${itemId}/${action}?project_id=${projectId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reason: `Operator ${action} action` }),
      });
      await fetchPlanningData();
    } catch (err) {
      alert(`Action ${action} failed: ${err.message}`);
    }
  };

  const handleInspectExplanation = async (oppId) => {
    try {
      const det = await apiFetch(`/api/v1/assessment-planning/opportunities/${oppId}?project_id=${projectId}`);
      setSelectedOpportunity(det);
    } catch (err) {
      alert(`Failed to load details: ${err.message}`);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between bg-slate-900 border border-slate-800 p-6 rounded-xl shadow-lg">
        <div>
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-indigo-500/20 text-indigo-400 rounded-lg">
              <Crosshair className="w-6 h-6" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-white tracking-wide">
                Adaptive Assessment Planning & Surface Optimization
              </h1>
              <p className="text-sm text-slate-400">
                Phase 17 — Uncertainty-first planning, expected value optimization, and bounded DAG execution
              </p>
            </div>
          </div>
        </div>
        <div className="mt-4 md:mt-0 flex items-center space-x-3">
          <button
            onClick={fetchPlanningData}
            disabled={loading}
            className="flex items-center space-x-2 px-3 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg text-sm transition"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>
          <button
            onClick={handleEvaluate}
            disabled={evaluating}
            className="flex items-center space-x-2 px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white font-medium rounded-lg text-sm shadow-md transition"
          >
            <Zap className={`w-4 h-4 ${evaluating ? 'animate-pulse' : ''}`} />
            <span>{evaluating ? 'Evaluating...' : 'Evaluate Surface'}</span>
          </button>
        </div>
      </div>

      {/* Navigation Sub-Tabs */}
      <div className="flex border-b border-slate-800 space-x-6 text-sm font-medium">
        {[
          { id: 'overview', label: 'Overview & Posture', icon: TrendingUp },
          { id: 'queue', label: 'Assessment Queue', icon: Crosshair, badge: queue.length },
          { id: 'opportunities', label: 'All Opportunities', icon: Layers, badge: opportunities.length },
          { id: 'plans', label: 'Active Assessment Plans', icon: FileText, badge: plans.length },
          { id: 'governance', label: 'Budgets & Governance', icon: Sliders },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeSubTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveSubTab(tab.id)}
              className={`flex items-center space-x-2 pb-3 border-b-2 transition ${
                isActive
                  ? 'border-indigo-500 text-indigo-400'
                  : 'border-transparent text-slate-400 hover:text-slate-200'
              }`}
            >
              <Icon className="w-4 h-4" />
              <span>{tab.label}</span>
              {tab.badge !== undefined && tab.badge > 0 && (
                <span className="px-1.5 py-0.5 text-xs rounded-full bg-slate-800 text-slate-300">
                  {tab.badge}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* Sub-Tab 1: Overview & Posture */}
      {activeSubTab === 'overview' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl">
              <span className="text-xs font-semibold uppercase text-slate-400 tracking-wider">Total Opportunities</span>
              <div className="text-2xl font-bold text-white mt-1">{overview?.total_opportunities ?? 0}</div>
              <p className="text-xs text-slate-500 mt-1">Identified across attack surface</p>
            </div>
            <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl">
              <span className="text-xs font-semibold uppercase text-slate-400 tracking-wider">Recommended for Action</span>
              <div className="text-2xl font-bold text-green-400 mt-1">{overview?.recommended_count ?? 0}</div>
              <p className="text-xs text-slate-500 mt-1">Ready for controlled execution</p>
            </div>
            <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl">
              <span className="text-xs font-semibold uppercase text-slate-400 tracking-wider">Pending Human Approval</span>
              <div className="text-2xl font-bold text-amber-400 mt-1">{overview?.approval_required_count ?? 0}</div>
              <p className="text-xs text-slate-500 mt-1">High-impact / production guardrail</p>
            </div>
            <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl">
              <span className="text-xs font-semibold uppercase text-slate-400 tracking-wider">Avg Uncertainty Level</span>
              <div className="text-2xl font-bold text-indigo-400 mt-1">{overview?.average_uncertainty?.toFixed(1) ?? '0.0'} / 100</div>
              <p className="text-xs text-slate-500 mt-1">Shannon entropy uncertainty index</p>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="bg-slate-900 border border-slate-800 p-6 rounded-xl space-y-4">
              <h2 className="text-base font-bold text-white flex items-center space-x-2">
                <Zap className="w-5 h-5 text-indigo-400" />
                <span>Adaptive Optimization Principles</span>
              </h2>
              <div className="space-y-3 text-sm text-slate-300">
                <div className="p-3 bg-slate-800/60 rounded-lg border border-slate-700/60 flex items-start space-x-3">
                  <CheckCircle2 className="w-4 h-4 text-green-400 mt-0.5 flex-shrink-0" />
                  <div>
                    <strong className="text-white">Target Differentiation:</strong> Assets with high exposure, unknown authorization, and external threat signals are prioritized over low-risk internal services.
                  </div>
                </div>
                <div className="p-3 bg-slate-800/60 rounded-lg border border-slate-700/60 flex items-start space-x-3">
                  <CheckCircle2 className="w-4 h-4 text-green-400 mt-0.5 flex-shrink-0" />
                  <div>
                    <strong className="text-white">Uncertainty-First Planning:</strong> Missing telemetry or unknown control states spawn targeted verification opportunities rather than unverified vulnerabilities.
                  </div>
                </div>
                <div className="p-3 bg-slate-800/60 rounded-lg border border-slate-700/60 flex items-start space-x-3">
                  <CheckCircle2 className="w-4 h-4 text-green-400 mt-0.5 flex-shrink-0" />
                  <div>
                    <strong className="text-white">Bounded Adaptation:</strong> Execution DAGs are bounded by 12 stop conditions, maximum steps, runtime budgets, and target stability monitoring.
                  </div>
                </div>
              </div>
            </div>

            <div className="bg-slate-900 border border-slate-800 p-6 rounded-xl space-y-4">
              <h2 className="text-base font-bold text-white flex items-center space-x-2">
                <Cpu className="w-5 h-5 text-indigo-400" />
                <span>Resource & Budget Governance</span>
              </h2>
              <div className="space-y-3 text-sm text-slate-300">
                <div className="flex justify-between items-center py-2 border-b border-slate-800">
                  <span className="text-slate-400">Total Expected Security Value:</span>
                  <span className="font-bold text-white">{overview?.total_expected_value?.toFixed(1) ?? '0.0'} pts</span>
                </div>
                <div className="flex justify-between items-center py-2 border-b border-slate-800">
                  <span className="text-slate-400">Active Assessment Plans:</span>
                  <span className="font-bold text-white">{overview?.active_plans_count ?? 0}</span>
                </div>
                <div className="flex justify-between items-center py-2 border-b border-slate-800">
                  <span className="text-slate-400">Completed Assessment Cycles:</span>
                  <span className="font-bold text-white">{overview?.completed_plans_count ?? 0}</span>
                </div>
                <div className="flex justify-between items-center py-2">
                  <span className="text-slate-400">Worker Lease Utilization:</span>
                  <span className="font-bold text-indigo-400">{((overview?.budget_utilization_ratio ?? 0) * 100).toFixed(0)}%</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Sub-Tab 2: Assessment Queue */}
      {activeSubTab === 'queue' && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-lg">
          <div className="p-4 border-b border-slate-800 flex justify-between items-center">
            <h2 className="text-base font-bold text-white">Execution & Human Review Queue</h2>
            <span className="text-xs text-slate-400">{queue.length} items queued</span>
          </div>
          {queue.length === 0 ? (
            <div className="p-8 text-center text-slate-500">
              No pending assessment opportunities in queue. Click "Evaluate Surface" to scan exposures.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm text-slate-300">
                <thead className="bg-slate-800/60 text-slate-400 uppercase text-xs">
                  <tr>
                    <th className="px-4 py-3">Target</th>
                    <th className="px-4 py-3">Type</th>
                    <th className="px-4 py-3 text-right">Priority</th>
                    <th className="px-4 py-3 text-right">Risk</th>
                    <th className="px-4 py-3 text-right">Info Gain</th>
                    <th className="px-4 py-3">Recommended Strategy</th>
                    <th className="px-4 py-3 text-center">Approval</th>
                    <th className="px-4 py-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {queue.map((item) => (
                    <tr key={item.id} className="hover:bg-slate-800/40 transition">
                      <td className="px-4 py-3 font-mono text-xs text-white max-w-[200px] truncate" title={item.target}>
                        {item.target}
                      </td>
                      <td className="px-4 py-3 text-xs text-indigo-400">{item.opportunity_type}</td>
                      <td className="px-4 py-3 text-right font-bold text-white">
                        <span className={`px-2 py-0.5 rounded ${item.priority >= 75 ? 'bg-red-500/20 text-red-400' : 'bg-amber-500/20 text-amber-400'}`}>
                          {item.priority}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-right text-xs">{Number(item.risk_score || 0).toFixed(1)}</td>
                      <td className="px-4 py-3 text-right text-xs font-semibold text-green-400">+{Number(item.information_gain || 0).toFixed(1)}</td>
                      <td className="px-4 py-3 text-xs font-mono text-slate-400">{item.recommended_strategy}</td>
                      <td className="px-4 py-3 text-center">
                        {item.approval_required ? (
                          <span className="px-2 py-0.5 text-xs bg-amber-500/20 text-amber-400 rounded">REQUIRED</span>
                        ) : (
                          <span className="px-2 py-0.5 text-xs bg-green-500/20 text-green-400 rounded">AUTO</span>
                        )}
                      </td>
                      <td className="px-4 py-3 text-right space-x-2">
                        <button
                          onClick={() => handleInspectExplanation(item.id)}
                          className="px-2 py-1 bg-slate-800 hover:bg-slate-700 text-xs text-slate-300 rounded transition"
                          title="Explain Why This Assessment"
                        >
                          Explain
                        </button>
                        {item.approval_required ? (
                          <>
                            <button
                              onClick={() => handleAction(item.id, 'approve')}
                              className="px-2 py-1 bg-green-600/20 hover:bg-green-600/30 text-xs text-green-400 rounded transition"
                              title="Approve Execution"
                            >
                              Approve
                            </button>
                            <button
                              onClick={() => handleAction(item.id, 'reject')}
                              className="px-2 py-1 bg-red-600/20 hover:bg-red-600/30 text-xs text-red-400 rounded transition"
                              title="Reject"
                            >
                              Reject
                            </button>
                          </>
                        ) : (
                          <button
                            onClick={() => handleAction(item.id, 'defer')}
                            className="px-2 py-1 bg-slate-800 hover:bg-slate-700 text-xs text-slate-400 rounded transition"
                          >
                            Defer
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* Sub-Tab 3: All Opportunities */}
      {activeSubTab === 'opportunities' && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-lg">
          <div className="p-4 border-b border-slate-800 flex justify-between items-center">
            <h2 className="text-base font-bold text-white">All Attack Surface Assessment Opportunities</h2>
            <span className="text-xs text-slate-400">{opportunities.length} total</span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm text-slate-300">
              <thead className="bg-slate-800/60 text-slate-400 uppercase text-xs">
                <tr>
                  <th className="px-4 py-3">ID</th>
                  <th className="px-4 py-3">Type</th>
                  <th className="px-4 py-3">Entity ID</th>
                  <th className="px-4 py-3 text-right">Priority</th>
                  <th className="px-4 py-3 text-right">Uncertainty</th>
                  <th className="px-4 py-3">Strategy</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {opportunities.map((opp) => (
                  <tr key={opp.id} className="hover:bg-slate-800/40 transition">
                    <td className="px-4 py-3 text-xs font-mono text-slate-500">{opp.id.slice(0, 8)}</td>
                    <td className="px-4 py-3 text-xs text-indigo-400">{opp.opportunity_type}</td>
                    <td className="px-4 py-3 text-xs font-mono text-white">{opp.entity_id.slice(0, 24)}</td>
                    <td className="px-4 py-3 text-right font-bold text-white">{opp.priority}</td>
                    <td className="px-4 py-3 text-right text-xs text-amber-400">{opp.uncertainty_score?.toFixed(1) ?? '0.0'}</td>
                    <td className="px-4 py-3 text-xs font-mono text-slate-400">{opp.recommended_strategy}</td>
                    <td className="px-4 py-3 text-xs">
                      <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300">{opp.status}</span>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <button
                        onClick={() => handleInspectExplanation(opp.id)}
                        className="px-2 py-1 bg-slate-800 hover:bg-slate-700 text-xs text-indigo-400 rounded transition"
                      >
                        Explain
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Sub-Tab 4: Active Plans */}
      {activeSubTab === 'plans' && (
        <div className="space-y-4">
          {plans.length === 0 ? (
            <div className="bg-slate-900 border border-slate-800 p-8 rounded-xl text-center text-slate-500">
              No active assessment plans currently recorded.
            </div>
          ) : (
            plans.map((plan) => (
              <div key={plan.id} className="bg-slate-900 border border-slate-800 p-5 rounded-xl space-y-3">
                <div className="flex justify-between items-start">
                  <div>
                    <h3 className="font-bold text-white text-base">{plan.objective}</h3>
                    <p className="text-xs text-slate-400 mt-0.5">
                      Strategy: <span className="text-indigo-400 font-mono">{plan.strategy}</span> | Version: v{plan.version} | Status: <span className="text-green-400 font-semibold">{plan.status}</span>
                    </p>
                  </div>
                  <span className="px-2.5 py-1 text-xs font-bold rounded-lg bg-indigo-500/20 text-indigo-400">
                    Priority: {plan.priority}
                  </span>
                </div>
                <div className="flex items-center space-x-6 text-xs text-slate-400 pt-2 border-t border-slate-800">
                  <span>Expected Value: <strong className="text-white">{plan.expected_value_score}</strong></span>
                  <span>Estimated Cost: <strong className="text-white">{plan.estimated_cost} units</strong></span>
                  <span>Stop Conditions: <strong className="text-slate-300">4 rules active</strong></span>
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {/* Sub-Tab 5: Budgets & Governance */}
      {activeSubTab === 'governance' && (
        <div className="bg-slate-900 border border-slate-800 p-6 rounded-xl space-y-6">
          <h2 className="text-base font-bold text-white flex items-center space-x-2">
            <Sliders className="w-5 h-5 text-indigo-400" />
            <span>Multi-Tier Assessment Budget & Rate-Limit Safeguards</span>
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
            <div className="p-4 bg-slate-800/40 rounded-lg border border-slate-800">
              <span className="text-xs text-slate-400 font-semibold uppercase">Request Quota</span>
              <div className="text-xl font-bold text-white mt-1">500 req / assessment</div>
              <p className="text-xs text-slate-500 mt-1">Inherited: Organization Budget</p>
            </div>
            <div className="p-4 bg-slate-800/40 rounded-lg border border-slate-800">
              <span className="text-xs text-slate-400 font-semibold uppercase">Maximum Duration</span>
              <div className="text-xl font-bold text-white mt-1">3600 seconds</div>
              <p className="text-xs text-slate-500 mt-1">Inherited: Project Safeguard</p>
            </div>
            <div className="p-4 bg-slate-800/40 rounded-lg border border-slate-800">
              <span className="text-xs text-slate-400 font-semibold uppercase">Concurrent Tasks</span>
              <div className="text-xl font-bold text-white mt-1">5 parallel workers</div>
              <p className="text-xs text-slate-500 mt-1">Target health bounded</p>
            </div>
          </div>
          <div className="p-4 bg-amber-500/10 border border-amber-500/30 rounded-lg text-xs text-amber-300 space-y-1">
            <strong>Hierarchical Precedence Rule:</strong>
            <p>Budgets inherit from Organization → Project → Program → Assessment → Task. The most restrictive limit strictly wins to prevent target resource exhaustion and rate-limit violations.</p>
          </div>
        </div>
      )}

      {/* "Why This Assessment?" Explainability Modal */}
      {selectedOpportunity && (
        <div className="fixed inset-0 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-slate-900 border border-slate-700 rounded-2xl max-w-2xl w-full p-6 space-y-5 shadow-2xl max-h-[90vh] overflow-y-auto">
            <div className="flex justify-between items-start">
              <div>
                <span className="text-xs text-indigo-400 font-semibold uppercase tracking-wider">Explainability Inspector</span>
                <h2 className="text-lg font-bold text-white mt-0.5">Why This Assessment?</h2>
                <p className="text-xs text-slate-400">Opportunity ID: {selectedOpportunity.id}</p>
              </div>
              <button
                onClick={() => setSelectedOpportunity(null)}
                className="p-1.5 text-slate-400 hover:text-white rounded-lg bg-slate-800 hover:bg-slate-700 transition"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="p-4 bg-slate-800/60 rounded-xl border border-slate-700/60 text-sm text-slate-200">
              <div className="font-semibold text-white mb-1">Decision Rationale:</div>
              {selectedOpportunity.rationale}
            </div>

            <div className="space-y-2">
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400">Factor Point Breakdown</h3>
              <div className="space-y-1.5">
                {selectedOpportunity.factors?.map((f, idx) => (
                  <div key={idx} className="flex justify-between items-center p-2.5 bg-slate-800/40 rounded-lg text-xs">
                    <div>
                      <span className="font-bold text-white">{f.factor_name}</span>
                      <p className="text-slate-400 text-[11px]">{f.description}</p>
                    </div>
                    <span className={`font-bold px-2 py-0.5 rounded text-xs ${f.contribution > 0 ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400'}`}>
                      {f.contribution > 0 ? `+${f.contribution.toFixed(1)}` : f.contribution.toFixed(1)}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            <div className="flex justify-end pt-3 border-t border-slate-800">
              <button
                onClick={() => setSelectedOpportunity(null)}
                className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 text-sm font-medium rounded-lg transition"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
