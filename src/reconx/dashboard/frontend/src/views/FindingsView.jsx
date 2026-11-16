import React, { useState, useEffect } from 'react';
import { 
  ShieldAlert, 
  Search, 
  RefreshCw, 
  Play, 
  CheckCircle, 
  Download, 
  Ban,
  FolderSearch,
  Eye,
  AlertTriangle,
  FileCode,
  ShieldCheck,
  Clock,
  HelpCircle,
  Filter,
  CheckCircle2
} from 'lucide-react';
import { apiFetch } from '../api/client';
import { fetchFindings as apiFetchFindings } from '../api/findings';
import { SeverityBadge, ConfidenceBadge, ValidationBadge } from '../components/Badge';
import EmptyState from '../components/EmptyState';
import ErrorState from '../components/ErrorState';
import { TableSkeleton } from '../components/LoadingSkeleton';
import FindingDetailWorkspace from '../components/FindingDetailWorkspace';

export default function FindingsView({ activeProject, onOpenInvestigation }) {
  const [findings, setFindings] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [selectedFinding, setSelectedFinding] = useState(null);

  // Filter state
  const [filterSeverity, setFilterSeverity] = useState('ALL');
  const [filterConfidence, setFilterConfidence] = useState('ALL');
  const [filterStatus, setFilterStatus] = useState('ALL');
  const [search, setSearch] = useState('');

  // Analysis modal state
  const [showModal, setShowModal] = useState(false);
  const [analysisProfile, setAnalysisProfile] = useState('PASSIVE');
  const [isDryRun, setIsDryRun] = useState(false);
  const [dryRunResult, setDryRunResult] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const projectId = activeProject?.id;

  const fetchFindings = async () => {
    if (!projectId) return;
    setLoading(true);
    setError(null);
    try {
      let data = [];
      try {
        const res = await apiFetchFindings({
          projectId,
          severity: filterSeverity,
          confidence: filterConfidence,
          lifecycleStatus: filterStatus,
          search: search.trim(),
          limit: 200,
        });
        data = res.items || (Array.isArray(res) ? res : []);
      } catch {
        // Fallback to project endpoint
        let url = `/api/v1/projects/${projectId}/findings?limit=200`;
        if (filterSeverity !== 'ALL') url += `&severity=${filterSeverity}`;
        if (filterConfidence !== 'ALL') url += `&confidence=${filterConfidence}`;
        if (filterStatus !== 'ALL') url += `&status=${filterStatus}`;
        if (search.trim()) url += `&search=${encodeURIComponent(search.trim())}`;
        const res = await apiFetch(url);
        if (res.ok) {
          const raw = await res.json();
          data = Array.isArray(raw) ? raw : (raw.items || []);
        }
      }
      setFindings(data);
      if (data.length > 0) {
        const curSelectedId = selectedFinding?.finding_id || selectedFinding?.id;
        const found = data.find(d => (d.finding_id || d.id) === curSelectedId);
        setSelectedFinding(found || data[0]);
      } else {
        setSelectedFinding(null);
      }
    } catch (e) {
      setError(e.message || 'Error loading findings');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchFindings();
  }, [projectId, filterSeverity, filterConfidence, filterStatus]);

  const handleStartAnalysis = async () => {
    if (!projectId) return;
    setSubmitting(true);
    try {
      const endpoint = isDryRun 
        ? `/api/v1/projects/${projectId}/analysis/dry-run` 
        : `/api/v1/projects/${projectId}/analysis`;

      const res = await apiFetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          profile: analysisProfile,
          dry_run: isDryRun,
        }),
      });

      if (res.ok) {
        const data = await res.json();
        if (isDryRun) {
          setDryRunResult(data);
        } else {
          setShowModal(false);
          await fetchFindings();
        }
      }
    } catch (e) {
      console.error('Analysis launch failed', e);
    } finally {
      setSubmitting(false);
    }
  };

  // Safe CSV Export with Formula Injection Escaping
  const handleExportCSV = () => {
    if (!findings.length) return;
    
    // Neutralize formula triggers: '=' (61), '+' (43), '-' (45), '@' (64), tab (9), CR (13)
    const sanitizeCsvField = (val) => {
      if (val === null || val === undefined) return '""';
      let str = String(val);
      const code = str.charCodeAt(0);
      if (code === 61 || code === 43 || code === 45 || code === 64 || code === 9 || code === 13) {
        str = "'" + str;
      }
      return '"' + str.replace(/"/g, '""') + '"';
    };

    const headers = ['ID', 'Severity', 'Confidence', 'Lifecycle State', 'Validation Status', 'Title', 'Affected Endpoint', 'Parameter', 'Summary'];
    const rows = findings.map(f => [
      sanitizeCsvField(f.finding_id || f.id),
      sanitizeCsvField(f.severity),
      sanitizeCsvField(f.confidence_level || f.confidence),
      sanitizeCsvField(f.lifecycle_status || f.status),
      sanitizeCsvField(f.validation_status || 'NOT_VALIDATED'),
      sanitizeCsvField(f.title),
      sanitizeCsvField(f.affected_endpoint || f.affected_asset),
      sanitizeCsvField(f.parameter),
      sanitizeCsvField(f.summary),
    ]);

    const csvContent = [headers.join(','), ...rows.map(r => r.join(','))].join("\n");
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `horizon_findings_${projectId}_${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (!activeProject) {
    return (
      <EmptyState
        icon={ShieldAlert}
        title="No Project Selected"
        message="Please select a project to inspect security findings and evidence packages."
      />
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '18px' }}>
      {/* Header Bar */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '10px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <h2>Findings Intelligence & Lifecycle Workspace</h2>
            <span className="badge badge-info">Stage 368 Unified Model</span>
          </div>
          <p className="text-sm" style={{ marginTop: '2px', color: '#94a3b8' }}>
            Multi-dimensional fingerprinting, non-destructive deduplication, cryptographic evidence provenance, and verified state transitions.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '8px' }}>
          <button className="btn btn-secondary" onClick={fetchFindings} title="Refresh Findings">
            <RefreshCw size={14} /> Refresh
          </button>
          <button className="btn btn-secondary" onClick={handleExportCSV} title="Export CSV (Formula Injection Safe)">
            <Download size={14} /> Export CSV
          </button>
          <button className="btn btn-primary" onClick={() => { setDryRunResult(null); setShowModal(true); }}>
            <Play size={14} /> Run Analysis
          </button>
        </div>
      </div>

      {error && <ErrorState error={error} onRetry={fetchFindings} />}

      {/* Filter Row */}
      <div className="glass-panel" style={{ padding: '12px 16px', display: 'flex', gap: '12px', alignItems: 'center', flexWrap: 'wrap' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flex: 1, minWidth: '220px' }}>
          <Search size={15} style={{ color: '#94a3b8' }} />
          <input
            className="input-field"
            style={{ width: '100%' }}
            placeholder="Search findings by title, parameter, endpoint, or category..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && fetchFindings()}
          />
        </div>

        {/* Severity Filter */}
        <div style={{ display: 'flex', gap: '4px', alignItems: 'center' }}>
          <span className="text-xs" style={{ color: '#94a3b8', marginRight: '4px' }}>Severity:</span>
          {['ALL', 'CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].map((s) => (
            <button
              key={s}
              className={filterSeverity === s ? 'btn btn-primary' : 'btn btn-secondary'}
              style={{ padding: '3px 7px', fontSize: '0.725rem' }}
              onClick={() => setFilterSeverity(s)}
            >
              {s}
            </button>
          ))}
        </div>

        {/* Confidence Filter */}
        <div style={{ display: 'flex', gap: '4px', alignItems: 'center' }}>
          <span className="text-xs" style={{ color: '#94a3b8', marginRight: '4px' }}>Confidence:</span>
          {['ALL', 'HIGH', 'MEDIUM', 'LOW'].map((c) => (
            <button
              key={c}
              className={filterConfidence === c ? 'btn btn-primary' : 'btn btn-secondary'}
              style={{ padding: '3px 7px', fontSize: '0.725rem' }}
              onClick={() => setFilterConfidence(c)}
            >
              {c}
            </button>
          ))}
        </div>

        {/* Lifecycle State Filter */}
        <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
          <span className="text-xs" style={{ color: '#94a3b8' }}>State:</span>
          <select
            className="input-field"
            style={{ padding: '4px 8px', fontSize: '0.75rem', width: 'auto' }}
            value={filterStatus}
            onChange={(e) => setFilterStatus(e.target.value)}
          >
            <option value="ALL">ALL (Any State)</option>
            <option value="OBSERVATION">OBSERVATION</option>
            <option value="CANDIDATE">CANDIDATE</option>
            <option value="UNDER_REVIEW">UNDER_REVIEW</option>
            <option value="VALIDATED">VALIDATED</option>
            <option value="CONFIRMED">CONFIRMED</option>
            <option value="FALSE_POSITIVE">FALSE_POSITIVE</option>
            <option value="ACCEPTED_RISK">ACCEPTED_RISK</option>
            <option value="RESOLVED">RESOLVED</option>
            <option value="REOPENED">REOPENED</option>
          </select>
        </div>
      </div>

      {/* Master-Detail Layout */}
      <div style={{ display: 'grid', gridTemplateColumns: selectedFinding ? '1.15fr 1.85fr' : '1fr', gap: '18px' }}>
        {/* Left Column: Findings List */}
        <div className="glass-panel" style={{ padding: '14px', overflowX: 'auto' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
            <h3 style={{ fontSize: '0.9rem', margin: 0 }}>Findings Catalog ({findings.length})</h3>
          </div>

          {loading && findings.length === 0 ? (
            <TableSkeleton rows={5} cols={3} />
          ) : findings.length === 0 ? (
            <EmptyState
              icon={ShieldAlert}
              title="No Findings Recorded"
              message="No security vulnerabilities detected matching your active filter criteria."
              warningNote="This does not prove the target is secure. Active probes or deeper crawl profiles may reveal further surface."
            />
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
              {findings.map((f) => {
                const fId = f.finding_id || f.id;
                const isSelected = (selectedFinding?.finding_id || selectedFinding?.id) === fId;
                const state = f.lifecycle_status || f.status || 'CANDIDATE';
                return (
                  <div
                    key={fId}
                    onClick={() => setSelectedFinding(f)}
                    style={{
                      padding: '10px 12px',
                      borderRadius: '6px',
                      background: isSelected ? 'rgba(59, 130, 246, 0.16)' : 'rgba(255, 255, 255, 0.02)',
                      border: `1px solid ${isSelected ? '#3b82f6' : 'rgba(255, 255, 255, 0.05)'}`,
                      cursor: 'pointer',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: '4px',
                      transition: 'all 0.1s ease',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <SeverityBadge severity={f.severity} size={11} />
                      <span className="badge badge-secondary" style={{ fontSize: '0.675rem', padding: '1px 6px' }}>
                        {state}
                      </span>
                    </div>

                    <div style={{ fontSize: '0.85rem', fontWeight: 600, color: isSelected ? '#f8fafc' : '#e2e8f0', marginTop: '2px' }}>
                      {f.title}
                    </div>

                    <div className="text-xs" style={{ fontFamily: 'monospace', color: '#64748b', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {f.affected_endpoint || f.affected_asset || 'General Project Scope'}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Right Column: Unified Detail & Lifecycle Workspace */}
        {selectedFinding ? (
          <FindingDetailWorkspace
            finding={selectedFinding}
            onFindingUpdated={fetchFindings}
            onOpenInvestigation={onOpenInvestigation}
            onClose={() => setSelectedFinding(null)}
          />
        ) : (
          <div className="glass-panel" style={{ padding: '36px', textAlign: 'center', color: '#64748b' }}>
            <ShieldAlert size={36} style={{ margin: '0 auto 12px auto', color: '#475569' }} />
            <p>Select a finding from the catalog to inspect intelligence, evidence provenance, and execute lifecycle state transitions.</p>
          </div>
        )}
      </div>

      {/* Analysis Modal */}
      {showModal && (
        <div style={{
          position: 'fixed',
          top: 0, left: 0, right: 0, bottom: 0,
          background: 'rgba(0, 0, 0, 0.75)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 1000
        }}>
          <div className="glass-panel" style={{ width: '480px', padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <h3>Launch Security Analysis</h3>
            <p className="text-sm">Execute evidence-driven security analysis rules against discovered web assets.</p>

            <div>
              <label className="text-sm" style={{ display: 'block', marginBottom: '4px' }}>Analysis Profile</label>
              <select 
                className="input-field" 
                style={{ width: '100%' }}
                value={analysisProfile} 
                onChange={(e) => setAnalysisProfile(e.target.value)}
              >
                <option value="PASSIVE">PASSIVE (Zero active probes, inspects observations)</option>
                <option value="STANDARD">STANDARD (Passive + safe authorized verification)</option>
                <option value="DEEP">DEEP (Comprehensive rule set + deep differential)</option>
              </select>
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <input 
                type="checkbox" 
                id="dryRunToggle" 
                checked={isDryRun} 
                onChange={(e) => setIsDryRun(e.target.checked)} 
              />
              <label htmlFor="dryRunToggle" className="text-sm">
                Dry Run Mode (Simulate rules & counts without running probes)
              </label>
            </div>

            {dryRunResult && (
              <div style={{ background: 'rgba(59, 130, 246, 0.1)', padding: '12px', borderRadius: '6px', fontSize: '0.85rem' }}>
                <div style={{ fontWeight: 'bold', color: '#60a5fa', marginBottom: '4px' }}>Dry Run Preview</div>
                <div>Endpoints in Scope: {dryRunResult.endpoints_count}</div>
                <div>Parameters: {dryRunResult.parameters_count}</div>
                <div>Observations: {dryRunResult.observations_count}</div>
                <div>Rules Applicable: {dryRunResult.rules_applicable?.length}</div>
                <div>Estimated Probes: {dryRunResult.estimated_requests}</div>
              </div>
            )}

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '12px' }}>
              <button className="btn btn-secondary" onClick={() => setShowModal(false)} disabled={submitting}>
                Cancel
              </button>
              <button className="btn btn-primary" onClick={handleStartAnalysis} disabled={submitting}>
                {submitting ? "Launching..." : (isDryRun ? "Run Preview" : "Start Analysis")}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
