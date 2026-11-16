import React, { useState, useEffect } from 'react';
import { 
  Bug, 
  Search, 
  ArrowRight, 
  Sparkles, 
  ShieldAlert, 
  ShieldCheck, 
  Code2, 
  Clock, 
  Filter 
} from 'lucide-react';
import { apiFetch } from '../../api/client';

export default function FindingsCockpitView({
  activeProject,
  onNavigate,
  onSelectFindingForInvestigation,
}) {
  const [candidates, setCandidates] = useState([]);
  const [search, setSearch] = useState('');
  const [severityFilter, setSeverityFilter] = useState('ALL');
  const [loading, setLoading] = useState(true);

  const projectId = activeProject?.id;

  useEffect(() => {
    let isMounted = true;
    async function loadFindings() {
      if (!projectId) return;
      setLoading(true);
      try {
        const res = await apiFetch(`/api/v1/cockpit/target/${projectId}/summary`);
        if (res.ok && isMounted) {
          const data = await res.json();
          setCandidates(data.investigation_candidates || []);
        }
      } catch (err) {
        console.error('Failed to load findings', err);
      } finally {
        if (isMounted) setLoading(false);
      }
    }
    loadFindings();
    return () => { isMounted = false; };
  }, [projectId]);

  const filtered = candidates.filter(c => {
    if (severityFilter !== 'ALL' && c.severity !== severityFilter) return false;
    if (search && !c.title.toLowerCase().includes(search.toLowerCase()) && !c.endpoint.toLowerCase().includes(search.toLowerCase())) return false;
    return true;
  });

  return (
    <div className="cockpit-findings-workspace">
      {/* Header */}
      <div className="findings-header">
        <div>
          <div className="findings-sub-tag">RESEARCH PRIORITIZATION</div>
          <h1 className="findings-title">Investigation Queue & Anomaly Surface</h1>
          <p className="findings-desc">
            Prioritized by analytical interest, parameter exposure, and anomaly indicators—not just generic vulnerability counts.
          </p>
        </div>

        <div className="findings-search-row">
          <div className="explorer-search-wrapper">
            <Search size={14} className="search-icon" />
            <input
              type="text"
              className="explorer-search-input"
              placeholder="Search findings, endpoints, parameters..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>

          <div className="findings-filters">
            {['ALL', 'CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].map((s) => (
              <button
                key={s}
                className={`terminal-filter-btn ${severityFilter === s ? 'active' : ''}`}
                onClick={() => setSeverityFilter(s)}
              >
                {s}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Cards List */}
      <div className="findings-cards-grid">
        {filtered.map((cand) => (
          <div key={cand.id} className="finding-cockpit-card">
            <div className="finding-cockpit-card-header">
              <div className="finding-target-pill">
                <span className="font-mono text-cyan">{cand.endpoint}</span>
                <span className={`candidate-badge severity-${cand.severity.toLowerCase()}`}>
                  {cand.severity}
                </span>
              </div>
              <h3 className="finding-cockpit-title">{cand.title}</h3>
            </div>

            {/* WHY INTERESTING? */}
            <div className="why-interesting-box">
              <div className="why-title flex items-center gap-1">
                <Sparkles size={13} className="text-amber" />
                <span>WHY INVESTIGATE THIS?</span>
              </div>
              <ul className="why-list">
                {cand.why_interesting.map((bullet, idx) => (
                  <li key={idx}>{bullet}</li>
                ))}
              </ul>
            </div>

            <div className="finding-cockpit-card-footer">
              <div className="candidate-params">
                <span className="text-xs text-muted">Parameters:</span>
                {cand.parameters.map((p, idx) => (
                  <span key={idx} className="param-pill">{p}</span>
                ))}
              </div>

              <button
                className="btn btn-primary text-xs"
                onClick={() => {
                  if (onSelectFindingForInvestigation) {
                    onSelectFindingForInvestigation(cand);
                  }
                  onNavigate('research');
                }}
              >
                <span>Open in Cockpit</span>
                <ArrowRight size={13} />
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
