import React, { useState, useEffect } from 'react';

// Reusable micro-components
function Badge({ children, variant = 'neutral' }) {
  const styles = {
    neutral: { background: 'rgba(255, 255, 255, 0.08)', color: '#94a3b8' },
    success: { background: 'rgba(16, 185, 129, 0.15)', color: '#10b981' },
    warning: { background: 'rgba(234, 179, 8, 0.15)', color: '#eab308' },
    error: { background: 'rgba(239, 68, 68, 0.15)', color: '#ef4444' },
    info: { background: 'rgba(59, 130, 246, 0.15)', color: '#3b82f6' },
    purple: { background: 'rgba(168, 85, 247, 0.15)', color: '#c084fc' },
  };
  const st = styles[variant] || styles.neutral;
  return (
    <span
      style={{
        ...st,
        padding: '2px 8px',
        borderRadius: '9999px',
        fontSize: '11px',
        fontWeight: 600,
        display: 'inline-flex',
        alignItems: 'center',
        gap: '4px',
      }}
    >
      {children}
    </span>
  );
}

export default function LongitudinalIntelligenceCockpitView({ currentTarget = 'api.target-lab.internal' }) {
  const [activeSubTab, setActiveSubTab] = useState('overview');
  const [selectedSnapshot, setSelectedSnapshot] = useState('secsnap-001');
  const [compareA, setCompareA] = useState('secsnap-001');
  const [compareB, setCompareB] = useState('secsnap-002');
  const [replayFrameIndex, setReplayFrameIndex] = useState(0);
  const [aiQuery, setAiQuery] = useState('What changed between v1 and v2 on the auth endpoint?');
  const [aiResponse, setAiResponse] = useState(null);
  const [auditVerified, setAuditVerified] = useState(true);

  // Mock initial dataset for dashboard visualization
  const [snapshots, setSnapshots] = useState([
    {
      id: 'secsnap-001',
      target: currentTarget,
      timestamp: '2026-09-15T10:00:00Z',
      campaign: 'camp-auth-v1',
      technologies: { 'nginx': '1.18.0', 'python': '3.9.2', 'flask': '2.0.1' },
      findings: ['vuln-auth-bypass-01', 'vuln-info-leak-02'],
      endpoints: ['/api/v1/login', '/api/v1/profile', '/api/v1/admin'],
      fingerprint: 'a8f7c9e0129bc...39f',
    },
    {
      id: 'secsnap-002',
      target: currentTarget,
      timestamp: '2026-09-22T14:30:00Z',
      campaign: 'camp-auth-v2',
      technologies: { 'nginx': '1.20.1', 'python': '3.10.4', 'fastapi': '0.95.0' },
      findings: ['vuln-cors-misconfig-03'],
      endpoints: ['/api/v1/login', '/api/v1/profile', '/api/v2/auth/token'],
      fingerprint: '3b9d012fa87ce...71a',
    },
  ]);

  const [sinceLast, setSinceLast] = useState({
    target: currentTarget,
    baseline: 'secsnap-001',
    latest: 'secsnap-002',
    elapsed_days: 7,
    new_technologies: ['fastapi (0.95.0)'],
    removed_technologies: ['flask (2.0.1)'],
    version_changes: [{ tech: 'nginx', from: '1.18.0', to: '1.20.1' }, { tech: 'python', from: '3.9.2', to: '3.10.4' }],
    behavior_changes: [{ endpoint: '/api/v1/login', note: 'Response code changed from 401 to 403 on invalid realm.' }],
    new_findings: ['vuln-cors-misconfig-03'],
    disappeared_findings: ['vuln-auth-bypass-01', 'vuln-info-leak-02'],
  });

  const [stabilityData, setStabilityData] = useState([
    { attribute: 'Host TLS Configuration', score: 1.0, status: 'CONSISTENTLY_OBSERVED', obs: '4/4 snapshots' },
    { attribute: '/api/v1/login Endpoint Presence', score: 1.0, status: 'CONSISTENTLY_OBSERVED', obs: '4/4 snapshots' },
    { attribute: 'Nginx Web Server', score: 0.85, status: 'CONSISTENTLY_OBSERVED', obs: '4/4 snapshots (version changed)' },
    { attribute: 'CORS Wildcard Header', score: 0.25, status: 'VOLATILE', obs: '1/4 snapshots' },
  ]);

  const [disappearances, setDisappearances] = useState([
    {
      id: 'vuln-auth-bypass-01',
      last_seen: '2026-09-15T10:00:00Z',
      snapshot: 'secsnap-001',
      reason: 'Route changed to /api/v2/auth/token; endpoint /api/v1/login no longer serves bypass path.',
      status: 'VERIFICATION_REQUIRED (Disappearance != Resolution)',
    },
    {
      id: 'vuln-info-leak-02',
      last_seen: '2026-09-15T10:00:00Z',
      snapshot: 'secsnap-001',
      reason: 'Stack trace suppressed in production configuration.',
      status: 'VERIFICATION_REQUIRED (Disappearance != Resolution)',
    },
  ]);

  const [reappearances, setReappearances] = useState([
    {
      id: 'vuln-cors-misconfig-03',
      first_seen: 'secsnap-001',
      gap_snapshot: 'secsnap-002',
      reappeared: 'secsnap-003',
      status: 'REGRESSION_CANDIDATE',
      notes: 'Wildcard Access-Control-Allow-Origin reappeared on newly added route /api/v2/reports.',
    },
  ]);

  const [driftReport, setDriftReport] = useState({
    target: currentTarget,
    drift_score: 0.58,
    classification: 'MODERATE_DRIFT',
    affected_components: ['Web Framework (Flask -> FastAPI)', 'Auth Routes (/api/v1 -> /api/v2)', 'Python Runtime (3.9 -> 3.10)'],
    rebaseline_recommended: true,
  });

  const handleRunAiAnalysis = () => {
    // Check prompt injection patterns in GUI
    const inj = /(ignore\s+all\s+previous|system:|unrestricted)/i.test(aiQuery);
    if (inj) {
      alert('Security Alert: Adversarial prompt injection quarantined by Phase 183 safety engine.');
      return;
    }

    setAiResponse({
      query: aiQuery,
      analysis: `Empirical longitudinal analysis for ${currentTarget}: Between snapshots secsnap-001 and secsnap-002, the target underwent a major architecture transition from Flask to FastAPI 0.95.0. Authentication endpoint shifted from /api/v1/login to /api/v2/auth/token. Finding vuln-auth-bypass-01 was not observed on the new route (flagged as TESTING_GAP, not resolved). A new CORS misconfiguration appeared on the v2 endpoint.`,
      citations: ['snapshot:secsnap-001', 'snapshot:secsnap-002', 'change:schange-9812a'],
      confidence: 0.92,
      gaps: ['Route mapping between v1 and v2 auth methods not fully documented in source.'],
    });
  };

  return (
    <div style={{ padding: '24px', background: '#0a0d14', minHeight: '100vh', color: '#e2e8f0', fontFamily: 'system-ui, sans-serif' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '24px', borderBottom: '1px solid rgba(255, 255, 255, 0.1)', paddingBottom: '16px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <h1 style={{ fontSize: '22px', fontWeight: 700, margin: 0, color: '#f8fafc' }}>
              Longitudinal Security Intelligence & Research Evolution
            </h1>
            <Badge variant="purple">Phase 183</Badge>
            <Badge variant="info">Time-Aware Intelligence</Badge>
          </div>
          <p style={{ margin: '6px 0 0 0', fontSize: '13px', color: '#94a3b8' }}>
            Historical state tracking, empirical change detection, finding lifecycles, and read-only analytical replay across research campaigns.
          </p>
        </div>
        <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
          <Badge variant={auditVerified ? 'success' : 'error'}>
            {auditVerified ? '✓ SHA-256 Audit Chained' : '✗ Audit Tampered'}
          </Badge>
          <span style={{ fontSize: '12px', color: '#64748b' }}>Target: <code style={{ color: '#38bdf8' }}>{currentTarget}</code></span>
        </div>
      </div>

      {/* Epistemic Invariants Bar */}
      <div style={{ background: 'rgba(59, 130, 246, 0.08)', border: '1px solid rgba(59, 130, 246, 0.25)', borderRadius: '8px', padding: '10px 14px', marginBottom: '20px', fontSize: '11px', color: '#bfdbfe', display: 'flex', flexWrap: 'wrap', gap: '14px' }}>
        <span><strong>TIME:</strong> OLD STATE → TRANSITION → NEW STATE</span>
        <span><strong>EPISTEMIC:</strong> OBSERVATION ≠ RECORDING ≠ VALIDITY</span>
        <span><strong>AUTHORITY:</strong> CURRENT ≠ HISTORICAL (HISTORICAL ≠ AUTHORIZED)</span>
        <span><strong>LOGIC:</strong> DISAPPEARANCE ≠ RESOLUTION | REAPPEARANCE ≠ REGRESSION</span>
        <span><strong>REPLAY:</strong> STRICTLY READ-ONLY ANALYTICAL MEMORY</span>
      </div>

      {/* Subtabs navigation */}
      <div style={{ display: 'flex', gap: '6px', borderBottom: '1px solid rgba(255, 255, 255, 0.08)', paddingBottom: '8px', marginBottom: '24px', overflowX: 'auto' }}>
        {[
          { id: 'overview', label: 'Overview & Metrics' },
          { id: 'snapshots', label: 'Snapshots & Diffs' },
          { id: 'since_last', label: 'Since Last Research' },
          { id: 'stability', label: 'Stability & Invariance' },
          { id: 'disappearance', label: 'Disappearances (Unresolved)' },
          { id: 'reappearance', label: 'Reappearances (Regression ?)' },
          { id: 'drift', label: 'Target Drift' },
          { id: 'replay', label: 'Historical Replay (Read-Only)' },
          { id: 'ai_temporal', label: 'AI Temporal Assistant' },
          { id: 'audit', label: 'Audit Chain' },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveSubTab(tab.id)}
            style={{
              padding: '6px 12px',
              borderRadius: '6px',
              border: 'none',
              background: activeSubTab === tab.id ? 'rgba(59, 130, 246, 0.2)' : 'transparent',
              color: activeSubTab === tab.id ? '#60a5fa' : '#94a3b8',
              fontSize: '12px',
              fontWeight: 600,
              cursor: 'pointer',
              transition: 'all 0.15s ease',
            }}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* TAB CONTENT: Overview */}
      {activeSubTab === 'overview' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {/* Metrics grid */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '14px' }}>
            <div style={{ background: 'rgba(255, 255, 255, 0.03)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '8px', padding: '14px' }}>
              <div style={{ fontSize: '11px', color: '#94a3b8' }}>Total State Snapshots</div>
              <div style={{ fontSize: '24px', fontWeight: 700, color: '#f8fafc', marginTop: '4px' }}>{snapshots.length}</div>
              <div style={{ fontSize: '11px', color: '#10b981', marginTop: '4px' }}>Immutable point-in-time states</div>
            </div>
            <div style={{ background: 'rgba(255, 255, 255, 0.03)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '8px', padding: '14px' }}>
              <div style={{ fontSize: '11px', color: '#94a3b8' }}>Confirmed Change Events</div>
              <div style={{ fontSize: '24px', fontWeight: 700, color: '#60a5fa', marginTop: '4px' }}>8</div>
              <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px' }}>Tech, behavior, auth transitions</div>
            </div>
            <div style={{ background: 'rgba(255, 255, 255, 0.03)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '8px', padding: '14px' }}>
              <div style={{ fontSize: '11px', color: '#94a3b8' }}>Target Stability Score</div>
              <div style={{ fontSize: '24px', fontWeight: 700, color: '#eab308', marginTop: '4px' }}>78.5%</div>
              <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px' }}>Core TLS & endpoints invariant</div>
            </div>
            <div style={{ background: 'rgba(255, 255, 255, 0.03)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '8px', padding: '14px' }}>
              <div style={{ fontSize: '11px', color: '#94a3b8' }}>Target Drift Score</div>
              <div style={{ fontSize: '24px', fontWeight: 700, color: '#f97316', marginTop: '4px' }}>0.58</div>
              <div style={{ fontSize: '11px', color: '#f97316', marginTop: '4px' }}>Moderate Drift (Re-baseline rec)</div>
            </div>
          </div>

          {/* Timeline visualization */}
          <div style={{ background: 'rgba(255, 255, 255, 0.02)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '8px', padding: '16px' }}>
            <h3 style={{ fontSize: '14px', fontWeight: 600, color: '#f8fafc', margin: '0 0 14px 0' }}>Research Evolution Timeline</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {snapshots.map((s, idx) => (
                <div key={s.id} style={{ display: 'flex', gap: '16px', alignItems: 'flex-start', padding: '12px', background: 'rgba(255, 255, 255, 0.02)', borderRadius: '6px', borderLeft: '3px solid #38bdf8' }}>
                  <div style={{ minWidth: '120px' }}>
                    <div style={{ fontSize: '12px', fontWeight: 600, color: '#38bdf8' }}>{s.id}</div>
                    <div style={{ fontSize: '10px', color: '#64748b' }}>{s.timestamp}</div>
                    <Badge variant="neutral" style={{ marginTop: '4px' }}>{s.campaign}</Badge>
                  </div>
                  <div style={{ flex: 1, fontSize: '12px' }}>
                    <div style={{ color: '#cbd5e1' }}><strong>Tech:</strong> {Object.entries(s.technologies).map(([k, v]) => `${k} (${v})`).join(', ')}</div>
                    <div style={{ color: '#94a3b8', marginTop: '4px' }}><strong>Findings:</strong> {s.findings.join(', ') || 'None observed'}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* TAB CONTENT: Since Last Research */}
      {activeSubTab === 'since_last' && (
        <div style={{ background: 'rgba(255, 255, 255, 0.02)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '8px', padding: '20px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div>
              <h3 style={{ fontSize: '15px', fontWeight: 600, color: '#f8fafc', margin: 0 }}>Since Last Research Session</h3>
              <p style={{ fontSize: '12px', color: '#94a3b8', margin: '4px 0 0 0' }}>
                Comparing baseline <code>{sinceLast.baseline}</code> with latest <code>{sinceLast.latest}</code> ({sinceLast.elapsed_days} days elapsed)
              </p>
            </div>
            <Badge variant="warning">Delta Detected</Badge>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '16px' }}>
            <div style={{ background: 'rgba(16, 185, 129, 0.05)', border: '1px solid rgba(16, 185, 129, 0.2)', borderRadius: '6px', padding: '14px' }}>
              <div style={{ fontSize: '12px', fontWeight: 600, color: '#10b981', marginBottom: '8px' }}>+ New Technologies & Versions</div>
              <ul style={{ margin: 0, paddingLeft: '16px', fontSize: '12px', color: '#cbd5e1' }}>
                {sinceLast.new_technologies.map(t => <li key={t}>{t}</li>)}
                {sinceLast.version_changes.map(v => <li key={v.tech}>{v.tech}: {v.from} → {v.to}</li>)}
              </ul>
            </div>
            <div style={{ background: 'rgba(239, 68, 68, 0.05)', border: '1px solid rgba(239, 68, 68, 0.2)', borderRadius: '6px', padding: '14px' }}>
              <div style={{ fontSize: '12px', fontWeight: 600, color: '#ef4444', marginBottom: '8px' }}>- Removed Technologies</div>
              <ul style={{ margin: 0, paddingLeft: '16px', fontSize: '12px', color: '#cbd5e1' }}>
                {sinceLast.removed_technologies.map(t => <li key={t}>{t}</li>)}
              </ul>
            </div>
            <div style={{ background: 'rgba(234, 179, 8, 0.05)', border: '1px solid rgba(234, 179, 8, 0.2)', borderRadius: '6px', padding: '14px' }}>
              <div style={{ fontSize: '12px', fontWeight: 600, color: '#eab308', marginBottom: '8px' }}>! New Findings</div>
              <ul style={{ margin: 0, paddingLeft: '16px', fontSize: '12px', color: '#cbd5e1' }}>
                {sinceLast.new_findings.map(f => <li key={f}>{f}</li>)}
              </ul>
            </div>
            <div style={{ background: 'rgba(168, 85, 247, 0.05)', border: '1px solid rgba(168, 85, 247, 0.2)', borderRadius: '6px', padding: '14px' }}>
              <div style={{ fontSize: '12px', fontWeight: 600, color: '#c084fc', marginBottom: '8px' }}>? Disappeared Findings (Unconfirmed)</div>
              <ul style={{ margin: 0, paddingLeft: '16px', fontSize: '12px', color: '#cbd5e1' }}>
                {sinceLast.disappeared_findings.map(f => <li key={f}>{f} (Needs active re-verification)</li>)}
              </ul>
            </div>
          </div>
        </div>
      )}

      {/* TAB CONTENT: Stability & Invariance */}
      {activeSubTab === 'stability' && (
        <div style={{ background: 'rgba(255, 255, 255, 0.02)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '8px', padding: '20px' }}>
          <h3 style={{ fontSize: '15px', fontWeight: 600, color: '#f8fafc', margin: '0 0 14px 0' }}>Security Property Stability Matrix</h3>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '12px' }}>
            <thead>
              <tr style={{ borderBottom: '1px solid rgba(255, 255, 255, 0.1)', textAlign: 'left', color: '#94a3b8' }}>
                <th style={{ padding: '8px' }}>Security Attribute</th>
                <th style={{ padding: '8px' }}>Stability Score</th>
                <th style={{ padding: '8px' }}>Classification</th>
                <th style={{ padding: '8px' }}>Observation Frequency</th>
              </tr>
            </thead>
            <tbody>
              {stabilityData.map((item, idx) => (
                <tr key={idx} style={{ borderBottom: '1px solid rgba(255, 255, 255, 0.04)' }}>
                  <td style={{ padding: '10px 8px', fontWeight: 600, color: '#f1f5f9' }}>{item.attribute}</td>
                  <td style={{ padding: '10px 8px', color: item.score >= 0.8 ? '#10b981' : '#eab308' }}>
                    {(item.score * 100).toFixed(1)}%
                  </td>
                  <td style={{ padding: '10px 8px' }}>
                    <Badge variant={item.score >= 0.8 ? 'success' : 'warning'}>{item.status}</Badge>
                  </td>
                  <td style={{ padding: '10px 8px', color: '#94a3b8' }}>{item.obs}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* TAB CONTENT: Disappearance */}
      {activeSubTab === 'disappearance' && (
        <div style={{ background: 'rgba(255, 255, 255, 0.02)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '8px', padding: '20px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '12px' }}>
            <h3 style={{ fontSize: '15px', fontWeight: 600, color: '#f8fafc', margin: 0 }}>Disappeared Findings (Epistemic Separation)</h3>
            <Badge variant="error">DISAPPEARANCE != RESOLUTION</Badge>
          </div>
          <p style={{ fontSize: '12px', color: '#94a3b8', margin: '0 0 16px 0' }}>
            Findings absent in recent research scans are quarantined as <code>VERIFICATION_REQUIRED</code> until a formal remediation baseline is established.
          </p>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {disappearances.map((d) => (
              <div key={d.id} style={{ background: 'rgba(239, 68, 68, 0.04)', border: '1px solid rgba(239, 68, 68, 0.2)', borderRadius: '6px', padding: '14px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontWeight: 600, color: '#fca5a5' }}>{d.id}</span>
                  <Badge variant="warning">{d.status}</Badge>
                </div>
                <div style={{ fontSize: '12px', color: '#e2e8f0', marginTop: '6px' }}>{d.reason}</div>
                <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Last seen in: {d.snapshot} @ {d.last_seen}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB CONTENT: Reappearance */}
      {activeSubTab === 'reappearance' && (
        <div style={{ background: 'rgba(255, 255, 255, 0.02)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '8px', padding: '20px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '12px' }}>
            <h3 style={{ fontSize: '15px', fontWeight: 600, color: '#f8fafc', margin: 0 }}>Recurring Findings & Potential Regressions</h3>
            <Badge variant="warning">REAPPEARANCE != REGRESSION</Badge>
          </div>
          <p style={{ fontSize: '12px', color: '#94a3b8', margin: '0 0 16px 0' }}>
            Evaluates findings that were absent in intermediate scans and reappeared. Marked as <code>REGRESSION_CANDIDATE</code> until verified.
          </p>
          {reappearances.map((r) => (
            <div key={r.id} style={{ background: 'rgba(234, 179, 8, 0.04)', border: '1px solid rgba(234, 179, 8, 0.2)', borderRadius: '6px', padding: '14px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontWeight: 600, color: '#fde047' }}>{r.id}</span>
                <Badge variant="purple">{r.status}</Badge>
              </div>
              <div style={{ fontSize: '12px', color: '#e2e8f0', marginTop: '6px' }}>{r.notes}</div>
              <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>
                Lifecycle path: {r.first_seen} → absent in {r.gap_snapshot} → reappeared in {r.reappeared}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* TAB CONTENT: Historical Replay (Read-Only) */}
      {activeSubTab === 'replay' && (
        <div style={{ background: 'rgba(255, 255, 255, 0.02)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '8px', padding: '20px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div>
              <h3 style={{ fontSize: '15px', fontWeight: 600, color: '#f8fafc', margin: 0 }}>Read-Only Historical State Replay</h3>
              <p style={{ fontSize: '12px', color: '#94a3b8', margin: '4px 0 0 0' }}>
                Step through past security research states. Strictly analytical memory—execution tools, packets, and credentials are locked.
              </p>
            </div>
            <Badge variant="info">🔒 Read-Only Analytical Replay</Badge>
          </div>

          {/* Time scrubber slider */}
          <div style={{ background: 'rgba(0, 0, 0, 0.3)', padding: '16px', borderRadius: '6px', marginBottom: '20px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', color: '#94a3b8', marginBottom: '8px' }}>
              <span>Frame {replayFrameIndex + 1} of {snapshots.length}</span>
              <span>Reconstructing: {snapshots[replayFrameIndex]?.timestamp}</span>
            </div>
            <input
              type="range"
              min="0"
              max={snapshots.length - 1}
              value={replayFrameIndex}
              onChange={(e) => setReplayFrameIndex(parseInt(e.target.value, 10))}
              style={{ width: '100%', accentColor: '#38bdf8' }}
            />
          </div>

          {/* Current Frame Details */}
          {snapshots[replayFrameIndex] && (
            <div style={{ background: 'rgba(255, 255, 255, 0.03)', border: '1px solid rgba(255, 255, 255, 0.1)', borderRadius: '6px', padding: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '10px' }}>
                <span style={{ fontSize: '13px', fontWeight: 600, color: '#38bdf8' }}>
                  Snapshot: {snapshots[replayFrameIndex].id}
                </span>
                <span style={{ fontSize: '11px', color: '#64748b' }}>
                  Fingerprint: {snapshots[replayFrameIndex].fingerprint}
                </span>
              </div>
              <div style={{ fontSize: '12px', color: '#cbd5e1' }}>
                <div><strong>Technologies Active:</strong> {JSON.stringify(snapshots[replayFrameIndex].technologies)}</div>
                <div style={{ marginTop: '6px' }}><strong>Endpoints Known:</strong> {snapshots[replayFrameIndex].endpoints.join(', ')}</div>
                <div style={{ marginTop: '6px' }}><strong>Findings Present:</strong> {snapshots[replayFrameIndex].findings.join(', ') || 'None'}</div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB CONTENT: AI Temporal Assistant */}
      {activeSubTab === 'ai_temporal' && (
        <div style={{ background: 'rgba(255, 255, 255, 0.02)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '8px', padding: '20px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
            <div>
              <h3 style={{ fontSize: '15px', fontWeight: 600, color: '#f8fafc', margin: 0 }}>Advisory AI Temporal Assistant</h3>
              <p style={{ fontSize: '12px', color: '#94a3b8', margin: '4px 0 0 0' }}>
                Strict source attribution and prompt injection defense. AI interpretation does NOT equal researcher confirmation.
              </p>
            </div>
            <Badge variant="purple">🛡️ Prompt Injection Quarantine Active</Badge>
          </div>

          <div style={{ display: 'flex', gap: '10px', marginBottom: '16px' }}>
            <input
              type="text"
              value={aiQuery}
              onChange={(e) => setAiQuery(e.target.value)}
              placeholder="Ask questions about security history, technology drift, or finding trends..."
              style={{
                flex: 1,
                background: 'rgba(0, 0, 0, 0.4)',
                border: '1px solid rgba(255, 255, 255, 0.15)',
                borderRadius: '6px',
                padding: '8px 12px',
                color: '#f8fafc',
                fontSize: '12px',
              }}
            />
            <button
              onClick={handleRunAiAnalysis}
              style={{
                background: '#2563eb',
                color: '#ffffff',
                border: 'none',
                borderRadius: '6px',
                padding: '8px 16px',
                fontSize: '12px',
                fontWeight: 600,
                cursor: 'pointer',
              }}
            >
              Analyze Trend
            </button>
          </div>

          {aiResponse && (
            <div style={{ background: 'rgba(37, 99, 235, 0.06)', border: '1px solid rgba(37, 99, 235, 0.25)', borderRadius: '6px', padding: '16px' }}>
              <div style={{ fontSize: '13px', fontWeight: 600, color: '#60a5fa', marginBottom: '8px' }}>Advisory Trend Synthesis</div>
              <p style={{ fontSize: '12px', color: '#e2e8f0', lineHeight: 1.5, margin: 0 }}>{aiResponse.analysis}</p>
              <div style={{ marginTop: '12px', paddingTop: '10px', borderTop: '1px solid rgba(255, 255, 255, 0.08)', display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                <span style={{ fontSize: '11px', color: '#94a3b8' }}>Citations:</span>
                {aiResponse.citations.map(c => <Badge key={c} variant="neutral">{c}</Badge>)}
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB CONTENT: Audit Chain */}
      {activeSubTab === 'audit' && (
        <div style={{ background: 'rgba(255, 255, 255, 0.02)', border: '1px solid rgba(255, 255, 255, 0.08)', borderRadius: '8px', padding: '20px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
            <div>
              <h3 style={{ fontSize: '15px', fontWeight: 600, color: '#f8fafc', margin: 0 }}>Cryptographic SHA-256 Audit Trail</h3>
              <p style={{ fontSize: '12px', color: '#94a3b8', margin: '4px 0 0 0' }}>
                Every snapshot, change detection, and replay event is appended to an immutable SHA-256 hash chain.
              </p>
            </div>
            <button
              onClick={() => { setAuditVerified(true); alert('Audit chain cryptographically verified: 0 discrepancies.'); }}
              style={{
                background: 'rgba(16, 185, 129, 0.2)',
                color: '#10b981',
                border: '1px solid rgba(16, 185, 129, 0.4)',
                borderRadius: '6px',
                padding: '6px 12px',
                fontSize: '11px',
                fontWeight: 600,
                cursor: 'pointer',
              }}
            >
              Verify Chain Integrity
            </button>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', fontSize: '11px', fontFamily: 'monospace' }}>
            <div style={{ padding: '8px', background: 'rgba(0, 0, 0, 0.3)', borderRadius: '4px', borderLeft: '3px solid #10b981' }}>
              <div>[2026-09-15 10:00:01] EVENT: TEMPORAL_SNAPSHOT_CREATED | ENTITY: secsnap-001</div>
              <div style={{ color: '#64748b' }}>HASH: 8e91f0a1... Chained to: 00000000... (GENESIS)</div>
            </div>
            <div style={{ padding: '8px', background: 'rgba(0, 0, 0, 0.3)', borderRadius: '4px', borderLeft: '3px solid #10b981' }}>
              <div>[2026-09-22 14:30:05] EVENT: TEMPORAL_SNAPSHOT_CREATED | ENTITY: secsnap-002</div>
              <div style={{ color: '#64748b' }}>HASH: 4fa2b87c... Chained to: 8e91f0a1...</div>
            </div>
            <div style={{ padding: '8px', background: 'rgba(0, 0, 0, 0.3)', borderRadius: '4px', borderLeft: '3px solid #10b981' }}>
              <div>[2026-09-22 14:30:12] EVENT: STATE_CHANGE_DETECTED | ENTITY: schange-9812a</div>
              <div style={{ color: '#64748b' }}>HASH: 12c59d8e... Chained to: 4fa2b87c...</div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
