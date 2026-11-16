import React, { useState, useEffect } from 'react';
import { 
  Target, 
  Shield, 
  Globe, 
  Cpu, 
  Bug, 
  FileText, 
  Play, 
  Plus, 
  CheckCircle2, 
  AlertCircle, 
  ExternalLink,
  Search,
  Layers,
  ArrowRight
} from 'lucide-react';
import { apiFetch } from '../../api/client';

export default function TargetWorkspaceView({
  activeProject,
  onNavigate,
  onOpenScanLauncher,
  onSelectFindingForInvestigation,
}) {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [notes, setNotes] = useState(
    localStorage.getItem(`horizon_notes_${activeProject?.id}`) || 
    'Target context: Focus on GraphQL introspection vulnerabilities, user enumeration on /v1/users, and parameter pollution on administrative endpoints.'
  );

  const projectId = activeProject?.id;

  useEffect(() => {
    let isMounted = true;
    async function loadSummary() {
      if (!projectId) return;
      setLoading(true);
      try {
        const res = await apiFetch(`/api/v1/cockpit/target/${projectId}/summary`);
        if (res.ok && isMounted) {
          const data = await res.json();
          setSummary(data);
        }
      } catch (err) {
        console.error('Failed to load cockpit summary', err);
      } finally {
        if (isMounted) setLoading(false);
      }
    }
    loadSummary();
    return () => { isMounted = false; };
  }, [projectId]);

  const handleSaveNotes = (val) => {
    setNotes(val);
    if (projectId) {
      localStorage.setItem(`horizon_notes_${projectId}`, val);
    }
  };

  const stats = summary?.stats || {
    subdomains_count: 87,
    live_http_count: 64,
    open_ports_count: 12,
    endpoints_count: 142,
    technologies_count: 9,
    findings_count: 6,
    evidence_count: 4,
  };

  const scope = summary?.scope || {
    in_scope: [activeProject?.name || 'example.com', `*.${activeProject?.name || 'example.com'}`],
    out_of_scope: ['logout.*', 'staging-internal.*'],
  };

  const investigationCandidates = summary?.investigation_candidates || [];

  return (
    <div className="cockpit-workspace">
      {/* Workspace Header Banner */}
      <div className="workspace-hero">
        <div className="workspace-hero-left">
          <div className="hero-target-badge">
            <Target size={16} />
            <span>PRIMARY SCOPE</span>
          </div>
          <h1 className="hero-target-name">{activeProject?.name || 'example.com'}</h1>
          <p className="hero-target-desc">
            {activeProject?.description || 'Active reconnaissance and attack-surface analysis workspace.'}
          </p>
        </div>

        <div className="workspace-hero-actions">
          <button 
            className="btn btn-primary"
            onClick={onOpenScanLauncher}
          >
            <Play size={15} fill="currentColor" />
            <span>Launch New Scan</span>
          </button>
          <button 
            className="btn btn-secondary"
            onClick={() => onNavigate('attack_surface')}
          >
            <Layers size={15} />
            <span>Explore Attack Surface</span>
          </button>
        </div>
      </div>

      {/* Recon State Telemetry Cards */}
      <div className="cockpit-stats-grid">
        <div className="stat-card" onClick={() => onNavigate('recon')}>
          <div className="stat-card-header">
            <span className="stat-card-title">SUBDOMAINS</span>
            <Globe size={16} className="text-cyan" />
          </div>
          <div className="stat-card-value">{stats.subdomains_count}</div>
          <div className="stat-card-footer">
            <span className="text-emerald">✓ 100% resolved</span>
          </div>
        </div>

        <div className="stat-card" onClick={() => onNavigate('endpoints')}>
          <div className="stat-card-header">
            <span className="stat-card-title">LIVE HTTP</span>
            <CheckCircle2 size={16} className="text-emerald" />
          </div>
          <div className="stat-card-value">{stats.live_http_count}</div>
          <div className="stat-card-footer">
            <span className="text-muted">Probed & Fingerprinted</span>
          </div>
        </div>

        <div className="stat-card" onClick={() => onNavigate('attack_surface')}>
          <div className="stat-card-header">
            <span className="stat-card-title">OPEN PORTS</span>
            <Shield size={16} className="text-amber" />
          </div>
          <div className="stat-card-value">{stats.open_ports_count}</div>
          <div className="stat-card-footer">
            <span className="text-muted">80, 443, 8080, 8443</span>
          </div>
        </div>

        <div className="stat-card" onClick={() => onNavigate('endpoints')}>
          <div className="stat-card-header">
            <span className="stat-card-title">ENDPOINTS</span>
            <Globe size={16} className="text-blue" />
          </div>
          <div className="stat-card-value">{stats.endpoints_count}</div>
          <div className="stat-card-footer">
            <span className="text-muted">Discovered via crawl & JS</span>
          </div>
        </div>

        <div className="stat-card" onClick={() => onNavigate('technologies')}>
          <div className="stat-card-header">
            <span className="stat-card-title">TECHNOLOGIES</span>
            <Cpu size={16} className="text-purple" />
          </div>
          <div className="stat-card-value">{stats.technologies_count}</div>
          <div className="stat-card-footer">
            <span className="text-muted">FastAPI, Nginx, React, Node</span>
          </div>
        </div>

        <div className="stat-card" onClick={() => onNavigate('findings')}>
          <div className="stat-card-header">
            <span className="stat-card-title">FINDINGS</span>
            <Bug size={16} className="text-rose" />
          </div>
          <div className="stat-card-value">{stats.findings_count}</div>
          <div className="stat-card-footer">
            <span className="text-rose">Actionable investigation</span>
          </div>
        </div>
      </div>

      {/* Target Workspace Main Content Grid */}
      <div className="workspace-main-grid">
        {/* Left Column: Scope & Target Configuration */}
        <div className="workspace-left-col">
          {/* Scope Definition Card */}
          <div className="cockpit-panel">
            <div className="panel-header">
              <div className="panel-title-wrapper">
                <Shield size={16} className="text-cyan" />
                <h3>Target Scope Rules</h3>
              </div>
              <span className="badge badge-info">Persistent Context</span>
            </div>

            <div className="panel-body">
              <div className="scope-section">
                <h4 className="scope-section-title text-emerald">IN-SCOPE ASSETS & WILDCARDS</h4>
                <div className="scope-chips">
                  {(scope?.in_scope || []).map((rule, idx) => (
                    <div key={idx} className="scope-chip in-scope">
                      <span>{rule}</span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="scope-section" style={{ marginTop: '16px' }}>
                <h4 className="scope-section-title text-rose">OUT-OF-SCOPE EXCLUSIONS</h4>
                <div className="scope-chips">
                  {(scope?.out_of_scope || []).map((rule, idx) => (
                    <div key={idx} className="scope-chip out-of-scope">
                      <span>{rule}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>

          {/* Research Notes & Context */}
          <div className="cockpit-panel" style={{ marginTop: '20px' }}>
            <div className="panel-header">
              <div className="panel-title-wrapper">
                <FileText size={16} className="text-purple" />
                <h3>Research Notes & Investigation Log</h3>
              </div>
            </div>
            <div className="panel-body">
              <textarea
                className="cockpit-notes-textarea"
                rows={5}
                value={notes}
                onChange={(e) => handleSaveNotes(e.target.value)}
                placeholder="Record hypotheses, interesting parameters, token findings, or test notes..."
              />
              <div className="text-xs text-muted" style={{ marginTop: '8px' }}>
                Auto-saved locally for this target.
              </div>
            </div>
          </div>
        </div>

        {/* Right Column: Investigation Priorities ("What should I investigate next, and why?") */}
        <div className="workspace-right-col">
          <div className="cockpit-panel">
            <div className="panel-header">
              <div className="panel-title-wrapper">
                <Bug size={16} className="text-amber" />
                <div>
                  <h3>What to Investigate Next, and Why</h3>
                  <p className="text-xs text-muted">Prioritized by anomaly heuristics, parameter surface, and exposure.</p>
                </div>
              </div>
              <button 
                className="btn btn-secondary text-xs"
                onClick={() => onNavigate('findings')}
              >
                View All
              </button>
            </div>

            <div className="panel-body">
              <div className="investigation-candidates-list">
                {investigationCandidates.map((cand) => (
                  <div key={cand.id} className="candidate-card">
                    <div className="candidate-header">
                      <div className="candidate-title-row">
                        <span className="candidate-endpoint-tag">{cand.endpoint}</span>
                        <span className={`candidate-badge severity-${(cand.severity || 'medium').toLowerCase()}`}>
                          {cand.severity || 'MEDIUM'}
                        </span>
                      </div>
                      <h4 className="candidate-title">{cand.title}</h4>
                    </div>

                    {/* Prominent "WHY INTERESTING?" Panel */}
                    <div className="why-interesting-box">
                      <div className="why-title">WHY INTERESTING?</div>
                      <ul className="why-list">
                        {(cand.why_interesting || []).map((bullet, bIdx) => (
                          <li key={bIdx}>{bullet}</li>
                        ))}
                      </ul>
                    </div>

                    <div className="candidate-footer">
                      <div className="candidate-params">
                        <span className="text-xs text-muted">Parameters:</span>
                        {(cand.parameters || []).map((p, pIdx) => (
                          <span key={pIdx} className="param-pill">{p}</span>
                        ))}
                      </div>

                      <button
                        className="btn-investigate"
                        onClick={() => {
                          if (onSelectFindingForInvestigation) {
                            onSelectFindingForInvestigation(cand);
                          }
                          onNavigate('research');
                        }}
                      >
                        <span>Investigate</span>
                        <ArrowRight size={13} />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
