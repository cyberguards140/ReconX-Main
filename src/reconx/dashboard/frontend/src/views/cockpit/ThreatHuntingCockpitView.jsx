import React, { useState, useEffect } from 'react';

export default function ThreatHuntingCockpitView() {
  const [activeTab, setActiveTab] = useState('overview');
  const [statusData, setStatusData] = useState(null);
  const [rules, setRules] = useState([]);
  const [findings, setFindings] = useState([]);
  const [runs, setRuns] = useState([]);
  const [selectedFinding, setSelectedFinding] = useState(null);
  const [selectedChain, setSelectedChain] = useState(null);
  const [timelineEntity, setTimelineEntity] = useState('alice');
  const [timelineData, setTimelineData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [dispositionForm, setDispositionForm] = useState({ disposition: 'INVESTIGATING', notes: '' });

  useEffect(() => {
    fetchStatus();
    fetchRules();
    fetchFindings();
    fetchRuns();
  }, []);

  const fetchStatus = async () => {
    try {
      const res = await fetch('/api/v1/threat-hunting/status');
      if (res.ok) {
        const data = await res.json();
        setStatusData(data);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchRules = async () => {
    try {
      const res = await fetch('/api/v1/threat-hunting/rules');
      if (res.ok) {
        const data = await res.json();
        setRules(data);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchFindings = async () => {
    try {
      const res = await fetch('/api/v1/threat-hunting/findings');
      if (res.ok) {
        const data = await res.json();
        setFindings(data);
        if (data.length > 0 && !selectedFinding) {
          setSelectedFinding(data[0]);
          fetchChain(data[0].finding_id);
        }
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchRuns = async () => {
    try {
      const res = await fetch('/api/v1/threat-hunting/runs');
      if (res.ok) {
        const data = await res.json();
        setRuns(data);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchChain = async (findingId) => {
    try {
      const res = await fetch(`/api/v1/threat-hunting/chains/${findingId}`);
      if (res.ok) {
        const data = await res.json();
        setSelectedChain(data);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchTimeline = async (entity) => {
    try {
      const res = await fetch(`/api/v1/threat-hunting/entities/${entity}/timeline?entity_type=user`);
      if (res.ok) {
        const data = await res.json();
        setTimelineData(data);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handleRunHunt = async (ruleId) => {
    setLoading(true);
    try {
      const res = await fetch('/api/v1/threat-hunting/runs', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ rule_id: ruleId }),
      });
      if (res.ok) {
        await fetchFindings();
        await fetchRuns();
        await fetchStatus();
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleUpdateDisposition = async () => {
    if (!selectedFinding) return;
    try {
      const res = await fetch(`/api/v1/threat-hunting/findings/${selectedFinding.finding_id}/disposition`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          disposition: dispositionForm.disposition,
          notes: dispositionForm.notes,
          analyst_name: 'analyst_gui',
        }),
      });
      if (res.ok) {
        const updated = await res.json();
        setSelectedFinding(updated);
        await fetchFindings();
      }
    } catch (e) {
      console.error(e);
    }
  };

  return (
    <div style={{ padding: '24px', backgroundColor: '#0f172a', color: '#f8fafc', minHeight: '100vh', fontFamily: 'sans-serif' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid #334155', paddingBottom: '16px' }}>
        <div>
          <h1 style={{ fontSize: '24px', fontWeight: 'bold', margin: 0, color: '#38bdf8' }}>
            Phase 269: Threat Hunting & Behavioral Analytics Cockpit
          </h1>
          <p style={{ margin: '4px 0 0 0', color: '#94a3b8', fontSize: '14px' }}>
            Multi-Source Attack-Chain Reconstruction & Evidence Correlation [Safe Tag: HZN-269-SAFE]
          </p>
        </div>
        <div style={{ display: 'flex', gap: '8px' }}>
          <span style={{ backgroundColor: '#1e293b', padding: '6px 12px', borderRadius: '4px', fontSize: '12px', border: '1px solid #38bdf8' }}>
            Local-First Mode
          </span>
          <span style={{ backgroundColor: '#14532d', color: '#4ade80', padding: '6px 12px', borderRadius: '4px', fontSize: '12px' }}>
            Read-Only Guard Active
          </span>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '8px', marginTop: '16px', borderBottom: '1px solid #1e293b' }}>
        {['overview', 'library', 'runs', 'findings', 'chain', 'timeline', 'analyst', 'settings'].map((tab) => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            style={{
              padding: '8px 16px',
              backgroundColor: activeTab === tab ? '#1e293b' : 'transparent',
              color: activeTab === tab ? '#38bdf8' : '#94a3b8',
              border: 'none',
              borderBottom: activeTab === tab ? '2px solid #38bdf8' : 'none',
              cursor: 'pointer',
              textTransform: 'capitalize',
              fontWeight: activeTab === tab ? 'bold' : 'normal',
            }}
          >
            {tab}
          </button>
        ))}
      </div>

      {/* Overview Tab */}
      {activeTab === 'overview' && (
        <div style={{ marginTop: '20px' }}>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px' }}>
            <div style={{ backgroundColor: '#1e293b', padding: '16px', borderRadius: '8px' }}>
              <div style={{ color: '#94a3b8', fontSize: '12px' }}>Total Registered Rules</div>
              <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#38bdf8' }}>{statusData?.registered_rules || rules.length}</div>
            </div>
            <div style={{ backgroundColor: '#1e293b', padding: '16px', borderRadius: '8px' }}>
              <div style={{ color: '#94a3b8', fontSize: '12px' }}>Recorded Runs</div>
              <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#a855f7' }}>{statusData?.total_runs || runs.length}</div>
            </div>
            <div style={{ backgroundColor: '#1e293b', padding: '16px', borderRadius: '8px' }}>
              <div style={{ color: '#94a3b8', fontSize: '12px' }}>Discovered Findings</div>
              <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#f59e0b' }}>{statusData?.total_findings || findings.length}</div>
            </div>
            <div style={{ backgroundColor: '#1e293b', padding: '16px', borderRadius: '8px' }}>
              <div style={{ color: '#94a3b8', fontSize: '12px' }}>Stored Observations</div>
              <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#10b981' }}>{statusData?.stored_observations || 0}</div>
            </div>
          </div>

          <div style={{ marginTop: '24px', backgroundColor: '#1e293b', padding: '16px', borderRadius: '8px' }}>
            <h3 style={{ margin: '0 0 12px 0', fontSize: '16px' }}>Core Investigation Invariants</h3>
            <ul style={{ color: '#cbd5e1', fontSize: '14px', lineHeight: '1.6', margin: 0, paddingLeft: '20px' }}>
              <li><strong>Hypothesis vs Proof:</strong> Findings are evidence-supported hypotheses, never proof of compromise.</li>
              <li><strong>No Fabricated Transitions:</strong> Attack chains explicitly show gaps and unknown steps rather than inventing missing events.</li>
              <li><strong>Absence Logic Guard:</strong> Incomplete telemetry returns <code>INSUFFICIENT_TELEMETRY</code> rather than false negative assertions.</li>
              <li><strong>Provenance Preservation:</strong> Every observation retains source record timestamps, ingestion timestamps, and correlation timestamps.</li>
            </ul>
          </div>
        </div>
      )}

      {/* Library Tab */}
      {activeTab === 'library' && (
        <div style={{ marginTop: '20px' }}>
          <h3 style={{ marginBottom: '12px' }}>Versioned Behavioral Hunt Rules ({rules.length})</h3>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px' }}>
            {rules.map((rule) => (
              <div key={rule.rule_id} style={{ backgroundColor: '#1e293b', padding: '16px', borderRadius: '8px', borderLeft: '4px solid #38bdf8' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ fontWeight: 'bold', color: '#38bdf8' }}>{rule.rule_id} (v{rule.version})</span>
                  <span style={{ backgroundColor: '#334155', padding: '2px 8px', borderRadius: '4px', fontSize: '12px' }}>{rule.severity_guidance}</span>
                </div>
                <h4 style={{ margin: '8px 0 4px 0', fontSize: '15px' }}>{rule.name}</h4>
                <p style={{ color: '#94a3b8', fontSize: '13px', margin: '4px 0 12px 0' }}>{rule.explanation}</p>
                <button
                  onClick={() => handleRunHunt(rule.rule_id)}
                  disabled={loading}
                  style={{
                    backgroundColor: '#2563eb',
                    color: 'white',
                    border: 'none',
                    padding: '6px 14px',
                    borderRadius: '4px',
                    cursor: 'pointer',
                    fontSize: '13px',
                  }}
                >
                  {loading ? 'Running...' : 'Execute Hunt'}
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Findings Tab */}
      {activeTab === 'findings' && (
        <div style={{ marginTop: '20px', display: 'grid', gridTemplateColumns: '1fr 2fr', gap: '20px' }}>
          <div style={{ backgroundColor: '#1e293b', padding: '16px', borderRadius: '8px', maxHeight: '75vh', overflowY: 'auto' }}>
            <h3 style={{ margin: '0 0 12px 0' }}>Findings ({findings.length})</h3>
            {findings.map((f) => (
              <div
                key={f.finding_id}
                onClick={() => {
                  setSelectedFinding(f);
                  fetchChain(f.finding_id);
                }}
                style={{
                  padding: '12px',
                  marginBottom: '8px',
                  borderRadius: '6px',
                  backgroundColor: selectedFinding?.finding_id === f.finding_id ? '#334155' : '#0f172a',
                  cursor: 'pointer',
                  borderLeft: `4px solid ${f.operational_severity === 'CRITICAL' ? '#ef4444' : f.operational_severity === 'HIGH' ? '#f97316' : '#38bdf8'}`,
                }}
              >
                <div style={{ fontSize: '12px', color: '#94a3b8' }}>{f.rule_id} &bull; {f.primary_entity}</div>
                <div style={{ fontWeight: 'bold', fontSize: '14px', marginTop: '2px' }}>{f.hypothesis_type}</div>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '6px', fontSize: '12px' }}>
                  <span style={{ color: '#4ade80' }}>Priority: {f.investigation_priority}/100</span>
                  <span style={{ color: '#cbd5e1' }}>{f.analyst_disposition}</span>
                </div>
              </div>
            ))}
          </div>

          {selectedFinding && (
            <div style={{ backgroundColor: '#1e293b', padding: '20px', borderRadius: '8px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <h3 style={{ margin: 0 }}>Finding: {selectedFinding.finding_id}</h3>
                <span style={{ backgroundColor: '#2563eb', padding: '4px 8px', borderRadius: '4px', fontSize: '12px' }}>
                  {selectedFinding.hypothesis_status}
                </span>
              </div>
              <p style={{ color: '#cbd5e1', fontSize: '14px', marginTop: '10px' }}>{selectedFinding.explanation}</p>

              <h4 style={{ marginTop: '16px', marginBottom: '8px', color: '#38bdf8' }}>9 Score Dimensions</h4>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '8px', fontSize: '12px', backgroundColor: '#0f172a', padding: '12px', borderRadius: '6px' }}>
                <div>Evidence Quality: <strong>{selectedFinding.evidence_quality_score}</strong></div>
                <div>Source Reliability: <strong>{selectedFinding.source_reliability_score}</strong></div>
                <div>Telemetry Coverage: <strong>{selectedFinding.telemetry_coverage_score}</strong></div>
                <div>Relationship Confidence: <strong>{selectedFinding.relationship_confidence_score}</strong></div>
                <div>Hypothesis Confidence: <strong>{selectedFinding.hypothesis_confidence_score}</strong></div>
                <div>Chain Completeness: <strong>{selectedFinding.chain_completeness_score}</strong></div>
                <div>Indicator Confidence: <strong>{selectedFinding.threat_indicator_confidence_score}</strong></div>
                <div>Severity: <strong>{selectedFinding.operational_severity}</strong></div>
                <div>Priority: <strong>{selectedFinding.investigation_priority}/100</strong></div>
              </div>

              <h4 style={{ marginTop: '16px', marginBottom: '8px', color: '#38bdf8' }}>Alternative Explanations</h4>
              <ul style={{ color: '#94a3b8', fontSize: '13px', margin: 0, paddingLeft: '20px' }}>
                {selectedFinding.alternative_explanations.map((alt, i) => (
                  <li key={i}>{alt}</li>
                ))}
              </ul>

              <h4 style={{ marginTop: '16px', marginBottom: '8px', color: '#38bdf8' }}>Remediation & Next Actions</h4>
              <p style={{ color: '#a7f3d0', fontSize: '13px', margin: 0 }}>{selectedFinding.remediation_guidance}</p>
            </div>
          )}
        </div>
      )}

      {/* Attack Chain Tab */}
      {activeTab === 'chain' && (
        <div style={{ marginTop: '20px' }}>
          {selectedChain ? (
            <div style={{ backgroundColor: '#1e293b', padding: '20px', borderRadius: '8px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <h3 style={{ margin: 0 }}>{selectedChain.title}</h3>
                <span style={{ color: '#4ade80', fontSize: '14px' }}>Completeness: {Math.round(selectedChain.completeness_ratio * 100)}%</span>
              </div>
              <p style={{ color: '#94a3b8', fontSize: '13px', marginTop: '6px' }}>
                Directly Observed Nodes: {selectedChain.nodes.filter(n => n.is_observed).length} | Missing Transitions: {selectedChain.unresolved_transitions.length}
              </p>

              <div style={{ marginTop: '16px', backgroundColor: '#0f172a', padding: '16px', borderRadius: '8px' }}>
                <h4 style={{ margin: '0 0 8px 0', fontSize: '14px', color: '#38bdf8' }}>Mermaid Graph Definition</h4>
                <pre style={{ margin: 0, color: '#e2e8f0', fontSize: '12px', whiteSpace: 'pre-wrap' }}>
                  {selectedChain.mermaid_diagram}
                </pre>
              </div>
            </div>
          ) : (
            <div style={{ color: '#94a3b8' }}>Select a finding to visualize its reconstructed attack chain.</div>
          )}
        </div>
      )}

      {/* Timeline Tab */}
      {activeTab === 'timeline' && (
        <div style={{ marginTop: '20px' }}>
          <div style={{ display: 'flex', gap: '8px', marginBottom: '16px' }}>
            <input
              type="text"
              value={timelineEntity}
              onChange={(e) => setTimelineEntity(e.target.value)}
              placeholder="Entity identifier (e.g. alice, srv-db-01)"
              style={{ padding: '8px 12px', backgroundColor: '#1e293b', border: '1px solid #334155', color: 'white', borderRadius: '4px' }}
            />
            <button
              onClick={() => fetchTimeline(timelineEntity)}
              style={{ backgroundColor: '#2563eb', color: 'white', border: 'none', padding: '8px 16px', borderRadius: '4px', cursor: 'pointer' }}
            >
              Fetch Timeline
            </button>
          </div>

          {timelineData && (
            <div style={{ backgroundColor: '#1e293b', padding: '16px', borderRadius: '8px' }}>
              <h4 style={{ margin: '0 0 12px 0' }}>Normalized Timeline ({timelineData.events.length} events)</h4>
              {timelineData.events.map((evt, idx) => (
                <div key={idx} style={{ padding: '8px 12px', borderBottom: '1px solid #334155', fontSize: '13px' }}>
                  <span style={{ color: '#38bdf8', marginRight: '12px' }}>{new Date(evt.event_timestamp * 1000).toLocaleTimeString()}</span>
                  <span style={{ color: '#f8fafc', fontWeight: 'bold', marginRight: '12px' }}>{evt.event_type}</span>
                  <span style={{ color: '#94a3b8', marginRight: '12px' }}>[{evt.source_type}]</span>
                  <span style={{ color: '#a7f3d0' }}>Ref: {evt.evidence_ref}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Analyst Review Tab */}
      {activeTab === 'analyst' && selectedFinding && (
        <div style={{ marginTop: '20px', backgroundColor: '#1e293b', padding: '20px', borderRadius: '8px' }}>
          <h3>Analyst Review: {selectedFinding.finding_id}</h3>
          <div style={{ marginTop: '16px', display: 'flex', flexDirection: 'column', gap: '12px', maxWidth: '500px' }}>
            <div>
              <label style={{ display: 'block', fontSize: '13px', color: '#94a3b8', marginBottom: '4px' }}>Disposition</label>
              <select
                value={dispositionForm.disposition}
                onChange={(e) => setDispositionForm({ ...dispositionForm, disposition: e.target.value })}
                style={{ width: '100%', padding: '8px', backgroundColor: '#0f172a', border: '1px solid #334155', color: 'white', borderRadius: '4px' }}
              >
                <option value="OPEN">OPEN</option>
                <option value="INVESTIGATING">INVESTIGATING</option>
                <option value="BENIGN_EXPLANATION">BENIGN_EXPLANATION</option>
                <option value="FALSE_POSITIVE">FALSE_POSITIVE</option>
                <option value="NEEDS_MORE_DATA">NEEDS_MORE_DATA</option>
                <option value="ESCALATED">ESCALATED</option>
                <option value="RESOLVED">RESOLVED</option>
              </select>
            </div>
            <div>
              <label style={{ display: 'block', fontSize: '13px', color: '#94a3b8', marginBottom: '4px' }}>Investigation Notes</label>
              <textarea
                value={dispositionForm.notes}
                onChange={(e) => setDispositionForm({ ...dispositionForm, notes: e.target.value })}
                rows={4}
                style={{ width: '100%', padding: '8px', backgroundColor: '#0f172a', border: '1px solid #334155', color: 'white', borderRadius: '4px' }}
                placeholder="Document verification steps, corroborating logs, or benign explanations..."
              />
            </div>
            <button
              onClick={handleUpdateDisposition}
              style={{ backgroundColor: '#10b981', color: 'white', border: 'none', padding: '10px', borderRadius: '4px', cursor: 'pointer', fontWeight: 'bold' }}
            >
              Save Analyst Disposition
            </button>
          </div>
        </div>
      )}

      {/* Settings Tab */}
      {activeTab === 'settings' && (
        <div style={{ marginTop: '20px', backgroundColor: '#1e293b', padding: '20px', borderRadius: '8px' }}>
          <h3>Threat Hunting Subsystem Settings</h3>
          <ul style={{ color: '#cbd5e1', fontSize: '14px', lineHeight: '1.8' }}>
            <li><strong>Max Query Window:</strong> 7 days (604,800 seconds)</li>
            <li><strong>Max Events Examined per Run:</strong> 50,000</li>
            <li><strong>Max Sequences Evaluated:</strong> 5,000</li>
            <li><strong>Execution Timeout:</strong> 30.0 seconds</li>
            <li><strong>Network Egress Policy:</strong> STRICT LOCAL-FIRST (zero external calls)</li>
            <li><strong>Safety Invariant Tag:</strong> <code>HZN-269-SAFE</code></li>
          </ul>
        </div>
      )}
    </div>
  );
}
