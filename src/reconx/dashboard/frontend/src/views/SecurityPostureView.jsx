import React, { useState, useEffect } from 'react';
import { 
  ShieldCheck, 
  Activity, 
  AlertTriangle, 
  Clock, 
  RefreshCw, 
  TrendingUp, 
  CheckCircle2, 
  AlertOctagon, 
  Globe, 
  Key, 
  Lock, 
  Layers
} from 'lucide-react';
import { apiFetch } from '../api/client';

export default function SecurityPostureView({ activeProject }) {
  const [posture, setPosture] = useState(null);
  const [timeline, setTimeline] = useState([]);
  const [loading, setLoading] = useState(false);

  const fetchData = async () => {
    if (!activeProject?.id) return;
    setLoading(true);
    try {
      const [postureData, timelineData] = await Promise.all([
        apiFetch(`/api/v1/projects/${activeProject.id}/assessments/posture`),
        apiFetch(`/api/v1/projects/${activeProject.id}/assessments/timeline?limit=20`),
      ]);
      setPosture(postureData);
      setTimeline(timelineData || []);
    } catch (err) {
      console.error('Failed to load security posture:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [activeProject?.id]);

  if (!activeProject) {
    return (
      <div className="p-8 text-center text-slate-400">
        Please select a project to view its continuous security posture.
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <Activity className="text-blue-500" size={26} />
            Continuous Security Posture & Exposure Delta
          </h1>
          <p className="text-sm text-slate-400">
            Real-time security telemetry, attack surface mutations, and regression tracking for <span className="text-slate-200 font-medium">{activeProject.name}</span>.
          </p>
        </div>
        <button
          onClick={fetchData}
          disabled={loading}
          className="btn btn-secondary flex items-center gap-2 px-3 py-1.5 text-xs"
        >
          <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
          Refresh Telemetry
        </button>
      </div>

      {/* Top Level Health Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="glass-panel p-4 rounded-xl border border-slate-800 flex items-center gap-4">
          <div className="p-3 bg-emerald-500/10 text-emerald-400 rounded-lg">
            <ShieldCheck size={28} />
          </div>
          <div>
            <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Health Status</div>
            <div className="text-xl font-bold text-white mt-0.5">{posture?.assessment_health || 'HEALTHY'}</div>
            <div className="text-xs text-slate-500 mt-1">
              Last run: {posture?.last_assessment_at ? new Date(posture.last_assessment_at).toLocaleTimeString() : 'Never'}
            </div>
          </div>
        </div>

        <div className="glass-panel p-4 rounded-xl border border-slate-800 flex items-center gap-4">
          <div className="p-3 bg-rose-500/10 text-rose-400 rounded-lg">
            <AlertOctagon size={28} />
          </div>
          <div>
            <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Confirmed Findings</div>
            <div className="text-xl font-bold text-rose-400 mt-0.5">{posture?.confirmed_findings_count || 0}</div>
            <div className="text-xs text-slate-500 mt-1">
              {posture?.candidates_count || 0} candidates in review
            </div>
          </div>
        </div>

        <div className="glass-panel p-4 rounded-xl border border-slate-800 flex items-center gap-4">
          <div className="p-3 bg-amber-500/10 text-amber-400 rounded-lg">
            <AlertTriangle size={28} />
          </div>
          <div>
            <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Security Regressions</div>
            <div className="text-xl font-bold text-amber-400 mt-0.5">{posture?.security_regressions_count || 0}</div>
            <div className="text-xs text-slate-500 mt-1">
              {posture?.reopened_count || 0} reopened findings
            </div>
          </div>
        </div>

        <div className="glass-panel p-4 rounded-xl border border-slate-800 flex items-center gap-4">
          <div className="p-3 bg-indigo-500/10 text-indigo-400 rounded-lg">
            <TrendingUp size={28} />
          </div>
          <div>
            <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Attack Paths</div>
            <div className="text-xl font-bold text-indigo-400 mt-0.5">{posture?.attack_paths_count || 0}</div>
            <div className="text-xs text-slate-500 mt-1">
              {posture?.resolved_count || 0} resolved weaknesses
            </div>
          </div>
        </div>
      </div>

      {/* Surface Footprint and Exposure Delta */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Footprint Card */}
        <div className="glass-panel p-5 rounded-xl border border-slate-800 space-y-4">
          <h2 className="text-base font-semibold text-white flex items-center gap-2">
            <Layers size={18} className="text-blue-400" />
            Attack Surface Footprint
          </h2>
          <div className="grid grid-cols-3 gap-3">
            <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-800/80 text-center">
              <div className="text-xs text-slate-400">Assets</div>
              <div className="text-2xl font-bold text-white mt-1">{posture?.assets_count || 0}</div>
            </div>
            <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-800/80 text-center">
              <div className="text-xs text-slate-400">Endpoints</div>
              <div className="text-2xl font-bold text-cyan-400 mt-1">{posture?.endpoints_count || 0}</div>
            </div>
            <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-800/80 text-center">
              <div className="text-xs text-slate-400">Parameters</div>
              <div className="text-2xl font-bold text-amber-400 mt-1">{posture?.parameters_count || 0}</div>
            </div>
          </div>
        </div>

        {/* Exposure Delta Card */}
        <div className="glass-panel p-5 rounded-xl border border-slate-800 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-white flex items-center gap-2">
              <Globe size={18} className="text-emerald-400" />
              Latest Exposure Delta
            </h2>
            <span className="badge badge-info text-xs">
              {posture?.exposure_delta?.exposure_change_significance || 'LOW'} DELTA
            </span>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-800/80 flex items-center justify-between">
              <span className="text-xs text-slate-400">New Endpoints</span>
              <span className="text-base font-semibold text-white">+{posture?.exposure_delta?.new_endpoints_count || 0}</span>
            </div>
            <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-800/80 flex items-center justify-between">
              <span className="text-xs text-slate-400">New Parameters</span>
              <span className="text-base font-semibold text-white">+{posture?.exposure_delta?.new_parameters_count || 0}</span>
            </div>
            <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-800/80 flex items-center justify-between">
              <span className="text-xs text-slate-400">New Auth Surfaces</span>
              <span className="text-base font-semibold text-rose-400">+{posture?.exposure_delta?.new_auth_surfaces_count || 0}</span>
            </div>
            <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-800/80 flex items-center justify-between">
              <span className="text-xs text-slate-400">Sensitive Params</span>
              <span className="text-base font-semibold text-amber-400">+{posture?.exposure_delta?.new_sensitive_params_count || 0}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Unified Timeline */}
      <div className="glass-panel p-5 rounded-xl border border-slate-800 space-y-4">
        <h2 className="text-base font-semibold text-white flex items-center gap-2">
          <Clock size={18} className="text-purple-400" />
          Continuous Assessment & Surface Mutation Timeline
        </h2>
        {timeline.length === 0 ? (
          <div className="text-sm text-slate-500 py-4 text-center">
            No continuous telemetry events recorded yet.
          </div>
        ) : (
          <div className="space-y-3">
            {timeline.map((evt, idx) => (
              <div
                key={idx}
                className="flex items-center justify-between p-3 rounded-lg bg-slate-900/40 border border-slate-800/60 text-sm"
              >
                <div className="flex items-center gap-3">
                  <span
                    className={`badge text-xs ${
                      evt.type === 'ASSESSMENT' ? 'badge-primary' : 'badge-warning'
                    }`}
                  >
                    {evt.type}
                  </span>
                  <span className="text-slate-200 font-medium">{evt.title}</span>
                </div>
                <div className="flex items-center gap-4 text-xs text-slate-400">
                  {evt.significance && (
                    <span className="text-amber-400 font-semibold">{evt.significance}</span>
                  )}
                  <span>{evt.timestamp ? new Date(evt.timestamp).toLocaleString() : '-'}</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
