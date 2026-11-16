import React, { useState, useEffect } from 'react';

export default function CustomDetectorCockpitView({ currentTarget }) {
  const [activeSubTab, setActiveSubTab] = useState('detectors');
  const [detectors, setDetectors] = useState([]);
  const [selectedDetector, setSelectedDetector] = useState(null);
  const [inspectionData, setInspectionData] = useState(null);
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(false);
  const [executing, setExecuting] = useState(false);
  const [executionResult, setExecutionResult] = useState(null);

  // Playground state
  const [testPayload, setTestPayload] = useState(JSON.stringify({
    input_type: "HTTP_RESPONSE",
    url: "https://lab.horizon.internal/api/test",
    status_code: 200,
    headers: {
      "content-type": "application/json",
      "x-frame-options": "DENY"
    },
    body: '{"status":"ok"}'
  }, null, 2));
  const [evalMode, setEvalMode] = useState("BLIND");

  // Scaffold state
  const [scaffoldName, setScaffoldName] = useState("JWT Signature Detector");
  const [scaffoldDir, setScaffoldDir] = useState("./custom_detector");
  const [scaffoldCat, setScaffoldCat] = useState("AUTHENTICATION");
  const [scaffoldResult, setScaffoldResult] = useState(null);

  // Version compare state
  const [compDetId, setCompDetId] = useState("horizon.web.header_anomaly");
  const [compV1, setCompV1] = useState("1.0.0");
  const [compV2, setCompV2] = useState("1.1.0");
  const [compareResult, setCompareResult] = useState(null);

  const fetchDetectors = async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/v1/detector-sdk/detectors');
      if (res.ok) {
        const data = await res.json();
        setDetectors(data);
        if (data.length > 0 && !selectedDetector) {
          setSelectedDetector(data[0]);
          fetchInspection(data[0].detector_id);
        }
      }
    } catch (e) {
      console.warn("Could not fetch detectors:", e);
    } finally {
      setLoading(false);
    }
  };

  const fetchInspection = async (detId) => {
    try {
      const res = await fetch(`/api/v1/detector-sdk/detectors/${detId}`);
      if (res.ok) {
        const data = await res.json();
        setInspectionData(data);
      }
    } catch (e) {
      console.warn("Could not inspect detector:", e);
    }
  };

  const fetchEvents = async () => {
    try {
      const res = await fetch('/api/v1/detector-sdk/events?limit=30');
      if (res.ok) {
        const data = await res.json();
        setEvents(data);
      }
    } catch (e) {
      console.warn("Could not fetch events:", e);
    }
  };

  useEffect(() => {
    fetchDetectors();
    fetchEvents();
  }, []);

  const handleSelectDetector = (d) => {
    setSelectedDetector(d);
    fetchInspection(d.detector_id);
  };

  const handleToggleStatus = async (d) => {
    const endpoint = d.enabled ? 'disable' : 'enable';
    try {
      const res = await fetch(`/api/v1/detector-sdk/detectors/${d.detector_id}/${endpoint}`, {
        method: 'POST',
      });
      if (res.ok) {
        fetchDetectors();
        fetchEvents();
      }
    } catch (e) {
      console.warn("Toggle status error:", e);
    }
  };

  const handleRunExecution = async () => {
    if (!selectedDetector) return;
    setExecuting(true);
    setExecutionResult(null);
    try {
      let parsedInput;
      try {
        parsedInput = JSON.parse(testPayload);
      } catch (err) {
        alert("Invalid JSON test payload: " + err.message);
        setExecuting(false);
        return;
      }

      const res = await fetch(`/api/v1/detector-sdk/detectors/${selectedDetector.detector_id}/execute`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          input_data: parsedInput,
          evaluation_mode: evalMode,
        }),
      });
      if (res.ok) {
        const data = await res.json();
        setExecutionResult(data);
        fetchEvents();
      } else {
        const err = await res.json();
        alert("Execution failed: " + (err.detail || res.statusText));
      }
    } catch (e) {
      alert("Execution error: " + e.message);
    } finally {
      setExecuting(false);
    }
  };

  const handleCreateScaffold = async () => {
    try {
      const res = await fetch('/api/v1/detector-sdk/detectors/scaffold', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: scaffoldName,
          directory: scaffoldDir,
          category: scaffoldCat,
        }),
      });
      if (res.ok) {
        const data = await res.json();
        setScaffoldResult(data);
      } else {
        const err = await res.json();
        alert("Scaffold error: " + (err.detail || res.statusText));
      }
    } catch (e) {
      alert("Error: " + e.message);
    }
  };

  const handleCompareVersions = async () => {
    try {
      const res = await fetch('/api/v1/detector-sdk/detectors/compare-versions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          detector_id: compDetId,
          version_baseline: compV1,
          version_candidate: compV2,
        }),
      });
      if (res.ok) {
        const data = await res.json();
        setCompareResult(data);
      } else {
        const err = await res.json();
        alert("Comparison failed: " + (err.detail || res.statusText));
      }
    } catch (e) {
      alert("Error: " + e.message);
    }
  };

  return (
    <div style={{ color: '#cbd5e1', padding: '16px', background: '#090d16', minHeight: '800px', fontFamily: 'monospace' }}>
      {/* Header Banner */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid #1e293b', paddingBottom: '14px', marginBottom: '16px' }}>
        <div>
          <h2 style={{ margin: 0, fontSize: '20px', color: '#38bdf8', fontWeight: 700 }}>
            Horizon Custom Detector SDK
          </h2>
          <span style={{ fontSize: '12px', color: '#64748b' }}>
            Phase 192 • Generation 10: Research & Personal Security Laboratory • Extensible Detection Contract
          </span>
        </div>
        <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
          <span style={{ background: '#0284c7', color: '#fff', padding: '3px 8px', borderRadius: '4px', fontSize: '11px', fontWeight: 600 }}>
            SDK v192.1.0
          </span>
          <span style={{ background: '#10b981', color: '#000', padding: '3px 8px', borderRadius: '4px', fontSize: '11px', fontWeight: 700 }}>
            LOCAL-FIRST REGISTRY
          </span>
        </div>
      </div>

      {/* Sub Tabs */}
      <div style={{ display: 'flex', gap: '8px', marginBottom: '16px', borderBottom: '1px solid #1e293b', paddingBottom: '8px' }}>
        {[
          { id: 'detectors', label: '1. Registered Detectors' },
          { id: 'inspection', label: '2. Detector Contract & Spec' },
          { id: 'playground', label: '3. Execution Playground' },
          { id: 'research', label: '4. Phase 191 Research Bridge' },
          { id: 'scaffold', label: '5. Scaffolding & Packaging' },
          { id: 'events', label: '6. Telemetry & Observability' },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveSubTab(tab.id)}
            style={{
              background: activeSubTab === tab.id ? '#1e293b' : 'transparent',
              color: activeSubTab === tab.id ? '#38bdf8' : '#94a3b8',
              border: activeSubTab === tab.id ? '1px solid #38bdf8' : '1px solid transparent',
              padding: '6px 12px',
              borderRadius: '4px',
              fontSize: '12px',
              cursor: 'pointer',
              fontWeight: 600,
            }}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab 1: Registered Detectors */}
      {activeSubTab === 'detectors' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 340px', gap: '16px' }}>
          <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '6px', padding: '14px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
              <span style={{ fontSize: '14px', fontWeight: 600, color: '#f8fafc' }}>
                Active Registry ({detectors.length} Detectors)
              </span>
              <button
                onClick={fetchDetectors}
                style={{ background: '#334155', color: '#cbd5e1', border: 'none', padding: '4px 8px', borderRadius: '4px', cursor: 'pointer', fontSize: '11px' }}
              >
                Refresh
              </button>
            </div>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '12px' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid #334155', textAlign: 'left', color: '#94a3b8' }}>
                  <th style={{ padding: '8px' }}>Tag / ID</th>
                  <th style={{ padding: '8px' }}>Category</th>
                  <th style={{ padding: '8px' }}>Lifecycle</th>
                  <th style={{ padding: '8px' }}>Trust</th>
                  <th style={{ padding: '8px' }}>Mode</th>
                  <th style={{ padding: '8px' }}>Status</th>
                  <th style={{ padding: '8px' }}>Action</th>
                </tr>
              </thead>
              <tbody>
                {detectors.map((d) => (
                  <tr
                    key={d.detector_id}
                    onClick={() => handleSelectDetector(d)}
                    style={{
                      borderBottom: '1px solid #1e293b',
                      background: selectedDetector?.detector_id === d.detector_id ? '#1e293b' : 'transparent',
                      cursor: 'pointer',
                    }}
                  >
                    <td style={{ padding: '8px', color: '#38bdf8', fontWeight: 600 }}>{d.canonical_tag || `${d.detector_id}@${d.version}`}</td>
                    <td style={{ padding: '8px', color: '#fbbf24' }}>{d.category}</td>
                    <td style={{ padding: '8px', color: '#a855f7' }}>{d.lifecycle}</td>
                    <td style={{ padding: '8px', color: '#60a5fa' }}>{d.trust_level}</td>
                    <td style={{ padding: '8px', color: '#94a3b8' }}>{d.execution_mode}</td>
                    <td style={{ padding: '8px' }}>
                      <span style={{ color: d.enabled ? '#10b981' : '#ef4444', fontWeight: 600 }}>
                        {d.enabled ? 'ENABLED' : 'DISABLED'}
                      </span>
                    </td>
                    <td style={{ padding: '8px' }}>
                      <button
                        onClick={(e) => { e.stopPropagation(); handleToggleStatus(d); }}
                        style={{
                          background: d.enabled ? '#ef444422' : '#10b98122',
                          color: d.enabled ? '#ef4444' : '#10b981',
                          border: '1px solid ' + (d.enabled ? '#ef4444' : '#10b981'),
                          borderRadius: '3px',
                          padding: '2px 6px',
                          fontSize: '10px',
                          cursor: 'pointer',
                        }}
                      >
                        {d.enabled ? 'Disable' : 'Enable'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Quick Inspector sidebar */}
          <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '6px', padding: '14px' }}>
            <span style={{ fontSize: '13px', fontWeight: 600, color: '#f8fafc', display: 'block', marginBottom: '10px' }}>
              Quick Inspector
            </span>
            {selectedDetector ? (
              <div style={{ fontSize: '11px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                <div><strong style={{ color: '#94a3b8' }}>Name:</strong> {selectedDetector.name}</div>
                <div><strong style={{ color: '#94a3b8' }}>Author:</strong> {selectedDetector.author}</div>
                <div><strong style={{ color: '#94a3b8' }}>Description:</strong> {selectedDetector.description}</div>
                <div><strong style={{ color: '#94a3b8' }}>Entrypoint:</strong> <span style={{ color: '#38bdf8' }}>{selectedDetector.entrypoint}</span></div>
                <div><strong style={{ color: '#94a3b8' }}>Capabilities:</strong> {selectedDetector.capabilities?.join(', ')}</div>
                <div><strong style={{ color: '#94a3b8' }}>Findings:</strong> {selectedDetector.output_finding_types?.join(', ')}</div>
                <div><strong style={{ color: '#94a3b8' }}>Code Hash:</strong> <span style={{ color: '#64748b' }}>{selectedDetector.code_hash ? selectedDetector.code_hash.substring(0, 16) + '...' : 'none'}</span></div>
                <div><strong style={{ color: '#94a3b8' }}>Executions:</strong> {selectedDetector.executed_count || 0} runs</div>
                <div style={{ marginTop: '8px' }}>
                  <button
                    onClick={() => setActiveSubTab('playground')}
                    style={{ width: '100%', background: '#0284c7', color: '#fff', border: 'none', padding: '6px', borderRadius: '4px', cursor: 'pointer', fontWeight: 600 }}
                  >
                    Open in Playground →
                  </button>
                </div>
              </div>
            ) : (
              <div style={{ color: '#64748b', fontSize: '12px' }}>Select a detector to inspect</div>
            )}
          </div>
        </div>
      )}

      {/* Tab 2: Detector Contract & Spec */}
      {activeSubTab === 'inspection' && (
        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '6px', padding: '16px' }}>
          <h3 style={{ margin: '0 0 12px 0', fontSize: '16px', color: '#38bdf8' }}>
            Specification & Contract: {selectedDetector ? selectedDetector.detector_id : 'None Selected'}
          </h3>
          {inspectionData ? (
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
              <div>
                <h4 style={{ color: '#f8fafc', fontSize: '13px', borderBottom: '1px solid #334155', paddingBottom: '4px' }}>Metadata & Identity</h4>
                <pre style={{ background: '#020617', padding: '10px', borderRadius: '4px', fontSize: '11px', color: '#38bdf8', overflowX: 'auto' }}>
                  {JSON.stringify(inspectionData.definition, null, 2)}
                </pre>
              </div>
              <div>
                <h4 style={{ color: '#f8fafc', fontSize: '13px', borderBottom: '1px solid #334155', paddingBottom: '4px' }}>Runtime Status & Immutability</h4>
                <div style={{ background: '#020617', padding: '10px', borderRadius: '4px', fontSize: '12px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  <div><strong>Implementation Class Loaded:</strong> <span style={{ color: inspectionData.has_implementation ? '#10b981' : '#ef4444' }}>{inspectionData.has_implementation ? 'YES' : 'NO'}</span></div>
                  <div><strong>Version Locked (Executed in Experiment):</strong> <span style={{ color: inspectionData.is_locked ? '#eab308' : '#94a3b8' }}>{inspectionData.is_locked ? 'LOCKED (Immutable)' : 'MUTABLE'}</span></div>
                  <div><strong>Health Status:</strong> <span style={{ color: '#10b981' }}>{inspectionData.status}</span></div>
                </div>
              </div>
            </div>
          ) : (
            <div style={{ color: '#64748b' }}>Select a detector from the registry to view specification.</div>
          )}
        </div>
      )}

      {/* Tab 3: Execution Playground */}
      {activeSubTab === 'playground' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
          <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '6px', padding: '16px' }}>
            <h3 style={{ margin: '0 0 10px 0', fontSize: '15px', color: '#38bdf8' }}>
              Input & Configuration Sandbox
            </h3>
            <div style={{ marginBottom: '10px', display: 'flex', gap: '12px', alignItems: 'center' }}>
              <div>
                <label style={{ fontSize: '11px', color: '#94a3b8', display: 'block' }}>Target Detector:</label>
                <select
                  value={selectedDetector?.detector_id || ''}
                  onChange={(e) => {
                    const found = detectors.find(d => d.detector_id === e.target.value);
                    if (found) setSelectedDetector(found);
                  }}
                  style={{ background: '#1e293b', color: '#f8fafc', border: '1px solid #334155', borderRadius: '4px', padding: '4px 8px', fontSize: '12px' }}
                >
                  {detectors.map(d => (
                    <option key={d.detector_id} value={d.detector_id}>{d.canonical_tag || d.detector_id}</option>
                  ))}
                </select>
              </div>
              <div>
                <label style={{ fontSize: '11px', color: '#94a3b8', display: 'block' }}>Evaluation Mode:</label>
                <select
                  value={evalMode}
                  onChange={(e) => setEvalMode(e.target.value)}
                  style={{ background: '#1e293b', color: '#f8fafc', border: '1px solid #334155', borderRadius: '4px', padding: '4px 8px', fontSize: '12px' }}
                >
                  <option value="BLIND">BLIND (Anti-Bias Research)</option>
                  <option value="STANDARD">STANDARD</option>
                </select>
              </div>
            </div>

            <div style={{ marginBottom: '10px' }}>
              <label style={{ fontSize: '11px', color: '#94a3b8', display: 'block', marginBottom: '4px' }}>DetectorInput Payload (JSON):</label>
              <textarea
                value={testPayload}
                onChange={(e) => setTestPayload(e.target.value)}
                rows={14}
                style={{ width: '100%', background: '#020617', color: '#f8fafc', border: '1px solid #334155', borderRadius: '4px', padding: '8px', fontSize: '11px', fontFamily: 'monospace' }}
              />
            </div>

            <button
              onClick={handleRunExecution}
              disabled={executing}
              style={{
                background: executing ? '#64748b' : '#0284c7',
                color: '#fff',
                border: 'none',
                padding: '8px 16px',
                borderRadius: '4px',
                fontWeight: 700,
                cursor: executing ? 'not-allowed' : 'pointer',
              }}
            >
              {executing ? 'Executing Sandbox...' : 'Run Detector Execution ▶'}
            </button>
          </div>

          <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '6px', padding: '16px' }}>
            <h3 style={{ margin: '0 0 10px 0', fontSize: '15px', color: '#38bdf8' }}>
              Execution Outcome & Diagnostics
            </h3>
            {executionResult ? (
              <div style={{ fontSize: '12px', display: 'flex', flexDirection: 'column', gap: '10px' }}>
                <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
                  <span style={{
                    padding: '4px 8px',
                    borderRadius: '4px',
                    fontWeight: 700,
                    background: executionResult.triggered ? '#ef444422' : '#10b98122',
                    color: executionResult.triggered ? '#ef4444' : '#10b981',
                    border: '1px solid ' + (executionResult.triggered ? '#ef4444' : '#10b981'),
                  }}>
                    {executionResult.state}
                  </span>
                  <span><strong>Confidence:</strong> {(executionResult.confidence * 100).toFixed(1)}%</span>
                  {executionResult.severity && <span><strong>Severity:</strong> {executionResult.severity}</span>}
                </div>

                <div>
                  <strong>Explanation:</strong>
                  <div style={{ background: '#020617', padding: '8px', borderRadius: '4px', color: '#e2e8f0', marginTop: '4px' }}>
                    {executionResult.explanation || 'No explanation provided.'}
                  </div>
                </div>

                <div>
                  <strong>Generated Evidence ({executionResult.evidence?.length || 0}):</strong>
                  <div style={{ maxHeight: '120px', overflowY: 'auto', background: '#020617', padding: '8px', borderRadius: '4px', marginTop: '4px' }}>
                    {executionResult.evidence?.length > 0 ? (
                      executionResult.evidence.map((ev, i) => (
                        <div key={i} style={{ borderBottom: '1px solid #1e293b', paddingBottom: '4px', marginBottom: '4px' }}>
                          <span style={{ color: '#38bdf8' }}>{ev.type}</span>: {ev.relevance}
                        </div>
                      ))
                    ) : (
                      <span style={{ color: '#64748b' }}>None</span>
                    )}
                  </div>
                </div>

                <div>
                  <strong>Provenance & Fingerprint:</strong>
                  <div style={{ background: '#020617', padding: '6px', borderRadius: '4px', fontSize: '10px', color: '#94a3b8' }}>
                    <div>Execution ID: <span style={{ color: '#f8fafc' }}>{executionResult.provenance?.execution_id}</span></div>
                    <div>Output Hash: <span style={{ color: '#f8fafc' }}>{executionResult.output_hash}</span></div>
                    <div>Duration: {((executionResult.provenance?.duration_seconds || 0) * 1000).toFixed(2)} ms</div>
                  </div>
                </div>
              </div>
            ) : (
              <div style={{ color: '#64748b', fontSize: '12px' }}>
                Run an execution to see structured outcomes, reasons, evidence, and provenance traces.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab 4: Phase 191 Research Bridge */}
      {activeSubTab === 'research' && (
        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '6px', padding: '16px' }}>
          <h3 style={{ margin: '0 0 10px 0', fontSize: '16px', color: '#38bdf8' }}>
            Phase 191 Detection Research Integration & Regression Diffing
          </h3>
          <p style={{ fontSize: '12px', color: '#94a3b8', margin: '0 0 16px 0' }}>
            Custom detectors interface seamlessly with Phase 191's research experiments, providing blind execution, ground-truth classification, and multi-version comparison.
          </p>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
            <div style={{ background: '#020617', border: '1px solid #334155', borderRadius: '4px', padding: '12px' }}>
              <h4 style={{ margin: '0 0 8px 0', color: '#f8fafc', fontSize: '13px' }}>Detector Version Comparator</h4>
              <div style={{ display: 'flex', gap: '8px', marginBottom: '8px' }}>
                <input
                  type="text"
                  value={compDetId}
                  onChange={(e) => setCompDetId(e.target.value)}
                  placeholder="Detector ID"
                  style={{ flex: 2, background: '#1e293b', color: '#fff', border: '1px solid #334155', borderRadius: '3px', padding: '4px 8px', fontSize: '11px' }}
                />
                <input
                  type="text"
                  value={compV1}
                  onChange={(e) => setCompV1(e.target.value)}
                  placeholder="v1"
                  style={{ flex: 1, background: '#1e293b', color: '#fff', border: '1px solid #334155', borderRadius: '3px', padding: '4px 8px', fontSize: '11px' }}
                />
                <input
                  type="text"
                  value={compV2}
                  onChange={(e) => setCompV2(e.target.value)}
                  placeholder="v2"
                  style={{ flex: 1, background: '#1e293b', color: '#fff', border: '1px solid #334155', borderRadius: '3px', padding: '4px 8px', fontSize: '11px' }}
                />
                <button
                  onClick={handleCompareVersions}
                  style={{ background: '#0284c7', color: '#fff', border: 'none', padding: '4px 10px', borderRadius: '3px', cursor: 'pointer', fontSize: '11px', fontWeight: 600 }}
                >
                  Compare
                </button>
              </div>

              {compareResult && (
                <div style={{ fontSize: '11px', background: '#0f172a', padding: '8px', borderRadius: '4px' }}>
                  <div><strong>Code Hash Changed:</strong> <span style={{ color: compareResult.code_hash_changed ? '#eab308' : '#10b981' }}>{compareResult.code_hash_changed ? 'YES (Altered)' : 'NO (Identical)'}</span></div>
                  <div><strong>Added Capabilities:</strong> {compareResult.capability_diff?.added_capabilities?.join(', ') || 'None'}</div>
                  <div><strong>Added Findings:</strong> {compareResult.output_diff?.added_findings?.join(', ') || 'None'}</div>
                  <div><strong>Lifecycle:</strong> {compareResult.lifecycle_v1} → {compareResult.lifecycle_v2}</div>
                </div>
              )}
            </div>

            <div style={{ background: '#020617', border: '1px solid #334155', borderRadius: '4px', padding: '12px' }}>
              <h4 style={{ margin: '0 0 8px 0', color: '#f8fafc', fontSize: '13px' }}>Blind Testing & Bias Prevention</h4>
              <p style={{ fontSize: '11px', color: '#94a3b8' }}>
                When running under Phase 191 experiments, the SDK executes detectors with <code>evaluation_mode = BLIND</code>.
                Test ground truth (e.g. expected triggers and classifications) is quarantined from detector context to prevent research leakage or overfitting.
              </p>
              <div style={{ background: '#0f172a', padding: '6px', borderRadius: '4px', fontSize: '10px', color: '#10b981' }}>
                ✓ Blind execution enforced by DetectorContext mask<br />
                ✓ Ground truth preserved strictly in evaluation layer<br />
                ✓ Fully deterministic TP/TN/FP/FN confusion metrics
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tab 5: Scaffolding & Packaging */}
      {activeSubTab === 'scaffold' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
          <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '6px', padding: '16px' }}>
            <h3 style={{ margin: '0 0 10px 0', fontSize: '15px', color: '#38bdf8' }}>
              Detector Scaffold Generator
            </h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              <div>
                <label style={{ fontSize: '11px', color: '#94a3b8', display: 'block' }}>Detector Name:</label>
                <input
                  type="text"
                  value={scaffoldName}
                  onChange={(e) => setScaffoldName(e.target.value)}
                  style={{ width: '100%', background: '#1e293b', color: '#fff', border: '1px solid #334155', borderRadius: '3px', padding: '6px', fontSize: '12px' }}
                />
              </div>
              <div>
                <label style={{ fontSize: '11px', color: '#94a3b8', display: 'block' }}>Target Directory:</label>
                <input
                  type="text"
                  value={scaffoldDir}
                  onChange={(e) => setScaffoldDir(e.target.value)}
                  style={{ width: '100%', background: '#1e293b', color: '#fff', border: '1px solid #334155', borderRadius: '3px', padding: '6px', fontSize: '12px' }}
                />
              </div>
              <div>
                <label style={{ fontSize: '11px', color: '#94a3b8', display: 'block' }}>Category:</label>
                <select
                  value={scaffoldCat}
                  onChange={(e) => setScaffoldCat(e.target.value)}
                  style={{ width: '100%', background: '#1e293b', color: '#fff', border: '1px solid #334155', borderRadius: '3px', padding: '6px', fontSize: '12px' }}
                >
                  {['WEB', 'API', 'AUTHENTICATION', 'AUTHORIZATION', 'INJECTION', 'LOGIC'].map(c => (
                    <option key={c} value={c}>{c}</option>
                  ))}
                </select>
              </div>
              <button
                onClick={handleCreateScaffold}
                style={{ background: '#0284c7', color: '#fff', border: 'none', padding: '8px', borderRadius: '4px', fontWeight: 700, cursor: 'pointer', marginTop: '6px' }}
              >
                Generate Scaffold Project
              </button>
            </div>
          </div>

          <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '6px', padding: '16px' }}>
            <h3 style={{ margin: '0 0 10px 0', fontSize: '15px', color: '#38bdf8' }}>
              Generated Artifacts
            </h3>
            {scaffoldResult ? (
              <div style={{ fontSize: '11px', display: 'flex', flexDirection: 'column', gap: '6px' }}>
                <div style={{ color: '#10b981', fontWeight: 600 }}>Scaffold project generated successfully!</div>
                <div><strong>Directory:</strong> {scaffoldResult.files?.directory}</div>
                <div><strong>Manifest:</strong> {scaffoldResult.files?.manifest}</div>
                <div><strong>Implementation:</strong> {scaffoldResult.files?.implementation}</div>
                <div><strong>Unit Tests:</strong> {scaffoldResult.files?.tests}</div>
                <div><strong>Fixtures:</strong> {scaffoldResult.files?.fixtures}</div>
              </div>
            ) : (
              <div style={{ color: '#64748b', fontSize: '12px' }}>
                Fill in the form to generate standard detector.yaml, detector.py, test cases, and fixtures.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab 6: Telemetry & Observability */}
      {activeSubTab === 'events' && (
        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '6px', padding: '16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
            <h3 style={{ margin: 0, fontSize: '15px', color: '#38bdf8' }}>
              Detector Execution Telemetry & Event Stream
            </h3>
            <button
              onClick={fetchEvents}
              style={{ background: '#334155', color: '#cbd5e1', border: 'none', padding: '4px 8px', borderRadius: '4px', cursor: 'pointer', fontSize: '11px' }}
            >
              Refresh
            </button>
          </div>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '11px' }}>
            <thead>
              <tr style={{ borderBottom: '1px solid #334155', textAlign: 'left', color: '#94a3b8' }}>
                <th style={{ padding: '6px' }}>Timestamp</th>
                <th style={{ padding: '6px' }}>Event Type</th>
                <th style={{ padding: '6px' }}>Detector ID</th>
                <th style={{ padding: '6px' }}>Execution ID</th>
                <th style={{ padding: '6px' }}>Payload</th>
              </tr>
            </thead>
            <tbody>
              {events.map((e, idx) => (
                <tr key={idx} style={{ borderBottom: '1px solid #1e293b' }}>
                  <td style={{ padding: '6px', color: '#64748b' }}>{e.timestamp ? e.timestamp.split('T')[1].split('.')[0] : '-'}</td>
                  <td style={{ padding: '6px', color: '#a855f7', fontWeight: 600 }}>{e.event_type}</td>
                  <td style={{ padding: '6px', color: '#38bdf8' }}>{e.detector_id}@{e.detector_version}</td>
                  <td style={{ padding: '6px', color: '#f8fafc' }}>{e.execution_id || '-'}</td>
                  <td style={{ padding: '6px', color: '#94a3b8', maxWidth: '300px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {JSON.stringify(e.data)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
