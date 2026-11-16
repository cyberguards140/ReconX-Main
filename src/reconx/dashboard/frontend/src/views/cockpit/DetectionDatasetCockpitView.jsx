import React, { useState, useEffect } from 'react';

export default function DetectionDatasetCockpitView({ currentTarget }) {
  const [activeSubTab, setActiveSubTab] = useState('datasets');
  const [datasets, setDatasets] = useState([]);
  const [selectedDataset, setSelectedDataset] = useState(null);
  const [selectedVersion, setSelectedVersion] = useState("1.0");
  const [cases, setCases] = useState([]);
  const [selectedCase, setSelectedCase] = useState(null);
  const [qualityReport, setQualityReport] = useState(null);
  const [healthReport, setHealthReport] = useState(null);
  const [auditEvents, setAuditEvents] = useState([]);
  const [diffResult, setDiffResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState(null);
  const [successMsg, setSuccessMsg] = useState(null);

  // Filters
  const [searchFilter, setSearchFilter] = useState('');
  const [caseTypeFilter, setCaseTypeFilter] = useState('');
  const [splitFilter, setSplitFilter] = useState('');

  // Version diff inputs
  const [diffVersionA, setDiffVersionA] = useState('1.0');
  const [diffVersionB, setDiffVersionB] = useState('2.0');

  // Review & Relabel modal state
  const [reviewAgreement, setReviewAgreement] = useState(true);
  const [reviewComments, setReviewComments] = useState('');
  const [relabelState, setRelabelState] = useState('TRIGGERED');
  const [relabelReason, setRelabelReason] = useState('');

  const fetchDatasets = async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await fetch('/api/v1/detection-datasets');
      if (res.ok) {
        const data = await res.json();
        setDatasets(data);
        if (data.length > 0 && !selectedDataset) {
          setSelectedDataset(data[0]);
          setSelectedVersion(data[0].current_version || "1.0");
        }
      }
    } catch (e) {
      console.warn("Could not fetch datasets:", e);
    } finally {
      setLoading(false);
    }
  };

  const seedReferenceDataset = async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await fetch('/api/v1/detection-datasets/reference/init-demo');
      if (res.ok) {
        const data = await res.json();
        setSuccessMsg("Seeded canonical 'authorization-detector-demo' reference dataset!");
        fetchDatasets();
        setSelectedDataset(data);
        setSelectedVersion(data.current_version || "1.0");
      }
    } catch (e) {
      setErrorMsg("Failed to initialize reference dataset: " + e.message);
    } finally {
      setLoading(false);
    }
  };

  const fetchCases = async (datasetId, version) => {
    if (!datasetId) return;
    setLoading(true);
    try {
      let url = `/api/v1/detection-datasets/${datasetId}/versions/${version}/cases?limit=200`;
      if (caseTypeFilter) url += `&case_type=${caseTypeFilter}`;
      if (splitFilter) url += `&split=${splitFilter}`;
      if (searchFilter) url += `&search=${encodeURIComponent(searchFilter)}`;
      const res = await fetch(url);
      if (res.ok) {
        const data = await res.json();
        setCases(data);
        if (data.length > 0) {
          setSelectedCase(data[0]);
        } else {
          setSelectedCase(null);
        }
      }
    } catch (e) {
      console.warn("Could not fetch cases:", e);
    } finally {
      setLoading(false);
    }
  };

  const fetchQualityAndHealth = async (datasetId, version) => {
    if (!datasetId) return;
    try {
      const [qRes, hRes] = await Promise.all([
        fetch(`/api/v1/detection-datasets/${datasetId}/versions/${version}/quality`),
        fetch(`/api/v1/detection-datasets/${datasetId}/versions/${version}/health`),
      ]);
      if (qRes.ok) setQualityReport(await qRes.json());
      if (hRes.ok) setHealthReport(await hRes.json());
    } catch (e) {
      console.warn("Could not fetch quality/health:", e);
    }
  };

  const fetchAuditEvents = async (datasetId) => {
    if (!datasetId) return;
    try {
      const res = await fetch(`/api/v1/detection-datasets/${datasetId}/audit`);
      if (res.ok) {
        const data = await res.json();
        setAuditEvents(data);
      }
    } catch (e) {
      console.warn("Could not fetch audit events:", e);
    }
  };

  const handleFreezeVersion = async () => {
    if (!selectedDataset) return;
    try {
      const res = await fetch(`/api/v1/detection-datasets/${selectedDataset.dataset_id}/versions/${selectedVersion}/freeze`, {
        method: 'POST'
      });
      if (res.ok) {
        setSuccessMsg(`Version ${selectedVersion} frozen and locked permanently!`);
        fetchDatasets();
      } else {
        const err = await res.json();
        setErrorMsg(err.detail || "Failed to freeze version");
      }
    } catch (e) {
      setErrorMsg("Error freezing version: " + e.message);
    }
  };

  const handleDiffVersions = async () => {
    if (!selectedDataset) return;
    try {
      const res = await fetch(`/api/v1/detection-datasets/${selectedDataset.dataset_id}/diff?v_a=${diffVersionA}&v_b=${diffVersionB}`);
      if (res.ok) {
        setDiffResult(await res.json());
      } else {
        const err = await res.json();
        setErrorMsg(err.detail || "Failed to compute diff");
      }
    } catch (e) {
      setErrorMsg("Error computing diff: " + e.message);
    }
  };

  const handleAddReview = async () => {
    if (!selectedDataset || !selectedCase) return;
    try {
      const res = await fetch(
        `/api/v1/detection-datasets/${selectedDataset.dataset_id}/versions/${selectedVersion}/cases/${selectedCase.case_id}/review`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            reviewer_id: "jai",
            agreed_with_label: reviewAgreement,
            comments: reviewComments || "Cockpit manual review decision",
          })
        }
      );
      if (res.ok) {
        setSuccessMsg(`Review recorded for ${selectedCase.case_id}`);
        fetchCases(selectedDataset.dataset_id, selectedVersion);
      }
    } catch (e) {
      setErrorMsg("Review error: " + e.message);
    }
  };

  const handleRelabel = async () => {
    if (!selectedDataset || !selectedCase) return;
    try {
      const res = await fetch(
        `/api/v1/detection-datasets/${selectedDataset.dataset_id}/versions/${selectedVersion}/cases/${selectedCase.case_id}/relabel`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            expected_state: relabelState,
            reason: relabelReason || "Cockpit researcher adjustment",
            actor: "jai",
          })
        }
      );
      if (res.ok) {
        setSuccessMsg(`Case ${selectedCase.case_id} relabeled successfully with historical preservation.`);
        fetchCases(selectedDataset.dataset_id, selectedVersion);
        fetchAuditEvents(selectedDataset.dataset_id);
      }
    } catch (e) {
      setErrorMsg("Relabel error: " + e.message);
    }
  };

  useEffect(() => {
    fetchDatasets();
  }, []);

  useEffect(() => {
    if (selectedDataset) {
      fetchCases(selectedDataset.dataset_id, selectedVersion);
      fetchQualityAndHealth(selectedDataset.dataset_id, selectedVersion);
      fetchAuditEvents(selectedDataset.dataset_id);
    }
  }, [selectedDataset, selectedVersion, caseTypeFilter, splitFilter, searchFilter]);

  const badgeStyle = (type) => {
    switch (type) {
      case 'POSITIVE':
        return { background: 'rgba(239, 68, 68, 0.2)', color: '#f87171', border: '1px solid rgba(239,68,68,0.4)' };
      case 'NEGATIVE':
        return { background: 'rgba(16, 185, 129, 0.2)', color: '#34d399', border: '1px solid rgba(16,185,129,0.4)' };
      case 'EDGE':
        return { background: 'rgba(234, 179, 8, 0.2)', color: '#facc15', border: '1px solid rgba(234,179,8,0.4)' };
      case 'FALSE_POSITIVE':
        return { background: 'rgba(168, 85, 247, 0.2)', color: '#c084fc', border: '1px solid rgba(168,85,247,0.4)' };
      case 'REGRESSION':
        return { background: 'rgba(249, 115, 22, 0.2)', color: '#fb923c', border: '1px solid rgba(249,115,22,0.4)' };
      case 'SYNTHETIC':
        return { background: 'rgba(6, 182, 212, 0.2)', color: '#22d3ee', border: '1px solid rgba(6,182,212,0.4)' };
      case 'REAL_OBSERVATION':
        return { background: 'rgba(59, 130, 246, 0.2)', color: '#60a5fa', border: '1px solid rgba(59,130,246,0.4)' };
      default:
        return { background: 'rgba(148, 163, 184, 0.2)', color: '#cbd5e1', border: '1px solid rgba(148,163,184,0.4)' };
    }
  };

  return (
    <div style={{ padding: '24px', background: '#0b1120', minHeight: '100vh', color: '#f8fafc', fontFamily: 'system-ui, -apple-system, sans-serif' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px', borderBottom: '1px solid #1e293b', paddingBottom: '16px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <h1 style={{ fontSize: '22px', fontWeight: 700, margin: 0, color: '#e2e8f0' }}>Detection Dataset System</h1>
            <span style={{ fontSize: '11px', padding: '3px 8px', borderRadius: '12px', background: '#1e293b', color: '#38bdf8', fontWeight: 600, border: '1px solid #0284c7' }}>
              Phase 193 • Gen 10
            </span>
            <span style={{ fontSize: '11px', padding: '3px 8px', borderRadius: '12px', background: 'rgba(16, 185, 129, 0.15)', color: '#10b981', fontWeight: 600 }}>
              Local Air-Gapped Store
            </span>
          </div>
          <p style={{ margin: '6px 0 0 0', fontSize: '13px', color: '#94a3b8' }}>
            Structured, versioned, provenance-aware detector dataset repository feeding Phase 192 Detectors and Phase 194 Benchmarks.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '10px' }}>
          <button
            onClick={seedReferenceDataset}
            style={{ padding: '8px 14px', background: '#2563eb', color: '#fff', border: 'none', borderRadius: '6px', fontSize: '12px', fontWeight: 600, cursor: 'pointer' }}
          >
            Seed Demo Dataset
          </button>
          <button
            onClick={fetchDatasets}
            style={{ padding: '8px 14px', background: '#1e293b', color: '#cbd5e1', border: '1px solid #334155', borderRadius: '6px', fontSize: '12px', fontWeight: 600, cursor: 'pointer' }}
          >
            Refresh
          </button>
        </div>
      </div>

      {/* Messages */}
      {successMsg && (
        <div style={{ padding: '10px 14px', background: 'rgba(16, 185, 129, 0.15)', border: '1px solid #059669', borderRadius: '6px', color: '#34d399', fontSize: '12px', marginBottom: '16px' }}>
          {successMsg}
        </div>
      )}
      {errorMsg && (
        <div style={{ padding: '10px 14px', background: 'rgba(239, 68, 68, 0.15)', border: '1px solid #dc2626', borderRadius: '6px', color: '#f87171', fontSize: '12px', marginBottom: '16px' }}>
          {errorMsg}
        </div>
      )}

      {/* Sub Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid #1e293b', marginBottom: '20px' }}>
        {[
          { id: 'datasets', label: 'Datasets Overview' },
          { id: 'cases', label: 'Case Browser & Inspector' },
          { id: 'curation', label: 'Curation & Review' },
          { id: 'compare', label: 'Version Diff' },
          { id: 'health', label: 'Health & Quality Report' },
          { id: 'audit', label: 'Audit Journal' },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveSubTab(tab.id)}
            style={{
              padding: '10px 16px',
              background: activeSubTab === tab.id ? '#1e293b' : 'transparent',
              color: activeSubTab === tab.id ? '#38bdf8' : '#94a3b8',
              border: 'none',
              borderBottom: activeSubTab === tab.id ? '2px solid #38bdf8' : '2px solid transparent',
              cursor: 'pointer',
              fontWeight: 600,
              fontSize: '13px',
            }}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* TAB 1: Datasets Overview */}
      {activeSubTab === 'datasets' && (
        <div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '16px' }}>
            {datasets.map((d) => (
              <div
                key={d.dataset_id}
                onClick={() => {
                  setSelectedDataset(d);
                  setSelectedVersion(d.current_version || "1.0");
                }}
                style={{
                  background: selectedDataset?.dataset_id === d.dataset_id ? '#1e293b' : '#0f172a',
                  border: selectedDataset?.dataset_id === d.dataset_id ? '1px solid #38bdf8' : '1px solid #1e293b',
                  borderRadius: '8px',
                  padding: '18px',
                  cursor: 'pointer',
                  transition: 'all 0.15s ease',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                  <h3 style={{ margin: 0, fontSize: '15px', color: '#f1f5f9' }}>{d.name}</h3>
                  <span style={{ fontSize: '11px', padding: '2px 8px', borderRadius: '4px', background: '#334155', color: '#94a3b8' }}>
                    v{d.current_version}
                  </span>
                </div>
                <div style={{ fontSize: '12px', color: '#64748b', marginBottom: '12px' }}>
                  ID: <span style={{ fontFamily: 'monospace', color: '#cbd5e1' }}>{d.dataset_id}</span>
                </div>
                <p style={{ fontSize: '12px', color: '#94a3b8', margin: '0 0 14px 0', minHeight: '36px' }}>
                  {d.description || "No description provided."}
                </p>

                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginBottom: '12px' }}>
                  <span style={{ fontSize: '10px', padding: '2px 6px', borderRadius: '4px', background: '#1e3a8a', color: '#93c5fd' }}>
                    {d.category}
                  </span>
                  <span style={{ fontSize: '10px', padding: '2px 6px', borderRadius: '4px', background: '#064e3b', color: '#6ee7b7' }}>
                    {d.trust_level}
                  </span>
                  <span style={{ fontSize: '10px', padding: '2px 6px', borderRadius: '4px', background: '#312e81', color: '#c7d2fe' }}>
                    {Object.keys(d.versions || {}).length} Version(s)
                  </span>
                </div>

                <div style={{ fontSize: '11px', color: '#64748b' }}>
                  SDK: {d.sdk_compatibility} • Schema: {d.schema_version}
                </div>
              </div>
            ))}
          </div>

          {datasets.length === 0 && !loading && (
            <div style={{ textAlign: 'center', padding: '60px 20px', color: '#64748b', background: '#0f172a', borderRadius: '8px', border: '1px dashed #334155' }}>
              <p style={{ fontSize: '15px', marginBottom: '12px' }}>No detection datasets registered yet.</p>
              <button
                onClick={seedReferenceDataset}
                style={{ padding: '8px 16px', background: '#2563eb', color: '#fff', border: 'none', borderRadius: '6px', cursor: 'pointer', fontWeight: 600 }}
              >
                Seed Reference Demo Dataset
              </button>
            </div>
          )}
        </div>
      )}

      {/* TAB 2: Case Browser & Inspector */}
      {activeSubTab === 'cases' && selectedDataset && (
        <div style={{ display: 'grid', gridTemplateColumns: '400px 1fr', gap: '16px' }}>
          {/* Left: Filter & List */}
          <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px', display: 'flex', flexDirection: 'column', height: '75vh' }}>
            <div style={{ marginBottom: '12px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
                <span style={{ fontSize: '13px', fontWeight: 600, color: '#e2e8f0' }}>{selectedDataset.name}</span>
                <select
                  value={selectedVersion}
                  onChange={(e) => setSelectedVersion(e.target.value)}
                  style={{ background: '#1e293b', color: '#f8fafc', border: '1px solid #334155', borderRadius: '4px', padding: '3px 8px', fontSize: '12px' }}
                >
                  {Object.keys(selectedDataset.versions || {}).map(v => (
                    <option key={v} value={v}>v{v} {selectedDataset.versions[v].immutable ? '(FROZEN)' : '(DRAFT)'}</option>
                  ))}
                </select>
              </div>

              <input
                type="text"
                placeholder="Search cases by URL, name, class..."
                value={searchFilter}
                onChange={(e) => setSearchFilter(e.target.value)}
                style={{ width: '100%', padding: '8px', background: '#1e293b', border: '1px solid #334155', borderRadius: '4px', color: '#fff', fontSize: '12px', marginBottom: '8px', boxSizing: 'border-box' }}
              />

              <div style={{ display: 'flex', gap: '6px' }}>
                <select
                  value={caseTypeFilter}
                  onChange={(e) => setCaseTypeFilter(e.target.value)}
                  style={{ flex: 1, background: '#1e293b', color: '#94a3b8', border: '1px solid #334155', borderRadius: '4px', padding: '4px', fontSize: '11px' }}
                >
                  <option value="">All Case Types</option>
                  <option value="POSITIVE">Positive</option>
                  <option value="NEGATIVE">Negative</option>
                  <option value="EDGE">Edge</option>
                  <option value="FALSE_POSITIVE">False Positive</option>
                  <option value="REGRESSION">Regression</option>
                  <option value="SYNTHETIC">Synthetic</option>
                  <option value="REAL_OBSERVATION">Real Obs</option>
                </select>

                <select
                  value={splitFilter}
                  onChange={(e) => setSplitFilter(e.target.value)}
                  style={{ flex: 1, background: '#1e293b', color: '#94a3b8', border: '1px solid #334155', borderRadius: '4px', padding: '4px', fontSize: '11px' }}
                >
                  <option value="">All Splits</option>
                  <option value="TRAIN">Train</option>
                  <option value="VALIDATION">Validation</option>
                  <option value="TEST">Test</option>
                  <option value="HOLDOUT">Holdout</option>
                </select>
              </div>
            </div>

            {/* Cases Scroll List */}
            <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {cases.map((c) => (
                <div
                  key={c.case_id}
                  onClick={() => setSelectedCase(c)}
                  style={{
                    padding: '10px',
                    borderRadius: '6px',
                    background: selectedCase?.case_id === c.case_id ? '#1e293b' : '#0b1120',
                    border: selectedCase?.case_id === c.case_id ? '1px solid #38bdf8' : '1px solid #1e293b',
                    cursor: 'pointer',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                    <span style={{ fontSize: '11px', fontWeight: 600, color: '#f1f5f9' }}>{c.name || c.case_id}</span>
                    <span style={{ ...badgeStyle(c.case_type), padding: '2px 6px', borderRadius: '4px', fontSize: '10px', fontWeight: 600 }}>
                      {c.case_type}
                    </span>
                  </div>
                  <div style={{ fontSize: '11px', color: '#64748b', fontFamily: 'monospace', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {c.input_fixture?.method} {c.input_fixture?.url || 'No URL'}
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '6px', fontSize: '10px', color: '#94a3b8' }}>
                    <span>Exp: <strong style={{ color: c.expected_detection?.expected_state === 'TRIGGERED' ? '#f87171' : '#34d399' }}>{c.expected_detection?.expected_state}</strong></span>
                    <span>Split: {c.split}</span>
                  </div>
                </div>
              ))}
              {cases.length === 0 && (
                <div style={{ textAlign: 'center', color: '#64748b', padding: '30px', fontSize: '12px' }}>
                  No cases match filters.
                </div>
              )}
            </div>
          </div>

          {/* Right: Case Detail Inspector */}
          <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px', height: '75vh', overflowY: 'auto' }}>
            {selectedCase ? (
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', borderBottom: '1px solid #1e293b', paddingBottom: '14px', marginBottom: '16px' }}>
                  <div>
                    <h2 style={{ margin: '0 0 6px 0', fontSize: '18px', color: '#f8fafc' }}>{selectedCase.name}</h2>
                    <div style={{ fontSize: '12px', color: '#64748b', fontFamily: 'monospace' }}>
                      ID: {selectedCase.case_id} • Hash: {selectedCase.case_hash ? selectedCase.case_hash.substring(0, 16) + '...' : 'N/A'}
                    </div>
                  </div>
                  <div style={{ display: 'flex', gap: '8px' }}>
                    <span style={{ ...badgeStyle(selectedCase.case_type), padding: '4px 10px', borderRadius: '6px', fontSize: '11px', fontWeight: 700 }}>
                      {selectedCase.case_type}
                    </span>
                    <span style={{ padding: '4px 10px', borderRadius: '6px', background: '#334155', color: '#e2e8f0', fontSize: '11px', fontWeight: 600 }}>
                      {selectedCase.split}
                    </span>
                  </div>
                </div>

                {/* Section 1: Ground Truth Expectations */}
                <div style={{ background: '#1e293b', borderRadius: '6px', padding: '14px', marginBottom: '16px' }}>
                  <div style={{ fontSize: '12px', fontWeight: 700, color: '#38bdf8', marginBottom: '8px', textTransform: 'uppercase' }}>
                    Expected Detection Behavior (Ground Truth Assertion)
                  </div>
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '10px', fontSize: '12px' }}>
                    <div>
                      <div style={{ color: '#94a3b8' }}>Expected State:</div>
                      <div style={{ fontWeight: 700, color: selectedCase.expected_detection.expected_state === 'TRIGGERED' ? '#f87171' : '#34d399' }}>
                        {selectedCase.expected_detection.expected_state}
                      </div>
                    </div>
                    <div>
                      <div style={{ color: '#94a3b8' }}>Classification:</div>
                      <div style={{ fontWeight: 600, color: '#f1f5f9' }}>
                        {selectedCase.expected_detection.expected_classification || 'None (Normal)'}
                      </div>
                    </div>
                    <div>
                      <div style={{ color: '#94a3b8' }}>Min Confidence:</div>
                      <div style={{ fontWeight: 600, color: '#f1f5f9' }}>
                        {selectedCase.expected_detection.minimum_expected_confidence}
                      </div>
                    </div>
                  </div>
                  <div style={{ marginTop: '10px', fontSize: '12px', color: '#cbd5e1', fontStyle: 'italic' }}>
                    Rationale: {selectedCase.expected_detection.rationale || 'No formal rationale documented.'}
                  </div>
                  <div style={{ marginTop: '8px', fontSize: '11px', color: '#64748b' }}>
                    Source: {selectedCase.expected_detection.label_source} • Author: {selectedCase.expected_detection.label_author} • Certainty: {selectedCase.expected_detection.label_certainty}
                  </div>
                </div>

                {/* Section 2: Input Fixture */}
                <div style={{ background: '#0b1120', border: '1px solid #1e293b', borderRadius: '6px', padding: '14px', marginBottom: '16px' }}>
                  <div style={{ fontSize: '12px', fontWeight: 700, color: '#94a3b8', marginBottom: '8px' }}>
                    INPUT FIXTURE
                  </div>
                  <div style={{ fontSize: '12px', fontFamily: 'monospace', color: '#f1f5f9', marginBottom: '6px' }}>
                    <span style={{ color: '#38bdf8' }}>{selectedCase.input_fixture.method}</span> {selectedCase.input_fixture.url}
                    {selectedCase.input_fixture.status_code && (
                      <span style={{ marginLeft: '10px', color: '#34d399' }}>Status: {selectedCase.input_fixture.status_code}</span>
                    )}
                  </div>

                  <div style={{ marginTop: '10px' }}>
                    <div style={{ fontSize: '11px', fontWeight: 600, color: '#64748b', marginBottom: '4px' }}>Normalized Headers (Sanitized):</div>
                    <pre style={{ margin: 0, padding: '8px', background: '#0f172a', borderRadius: '4px', fontSize: '11px', color: '#94a3b8', maxHeight: '120px', overflowY: 'auto' }}>
                      {JSON.stringify(selectedCase.input_fixture.headers, null, 2)}
                    </pre>
                  </div>

                  {selectedCase.input_fixture.body && (
                    <div style={{ marginTop: '10px' }}>
                      <div style={{ fontSize: '11px', fontWeight: 600, color: '#64748b', marginBottom: '4px' }}>Body Payload:</div>
                      <pre style={{ margin: 0, padding: '8px', background: '#0f172a', borderRadius: '4px', fontSize: '11px', color: '#38bdf8', maxHeight: '120px', overflowY: 'auto' }}>
                        {selectedCase.input_fixture.body}
                      </pre>
                    </div>
                  )}
                </div>

                {/* Section 3: Context & Lineage */}
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                  <div style={{ background: '#0b1120', border: '1px solid #1e293b', borderRadius: '6px', padding: '12px', fontSize: '12px' }}>
                    <div style={{ fontWeight: 600, color: '#94a3b8', marginBottom: '6px' }}>RESEARCH CONTEXT</div>
                    <div style={{ color: '#64748b' }}>Auth State: <span style={{ color: '#cbd5e1' }}>{selectedCase.context.authentication_state}</span></div>
                    <div style={{ color: '#64748b' }}>Target Ref: <span style={{ color: '#cbd5e1' }}>{selectedCase.context.sanitized_target_reference || selectedCase.context.target_reference || 'Synthetic'}</span></div>
                    <div style={{ color: '#64748b' }}>Replayable: <span style={{ color: '#34d399' }}>{String(selectedCase.context.replayable)}</span></div>
                  </div>

                  <div style={{ background: '#0b1120', border: '1px solid #1e293b', borderRadius: '6px', padding: '12px', fontSize: '12px' }}>
                    <div style={{ fontWeight: 600, color: '#94a3b8', marginBottom: '6px' }}>LINEAGE & SANITIZATION</div>
                    <div style={{ color: '#64748b' }}>Sanitized: <span style={{ color: selectedCase.sanitization.sanitized ? '#34d399' : '#f87171' }}>{String(selectedCase.sanitization.sanitized)}</span></div>
                    <div style={{ color: '#64748b' }}>Rules: <span style={{ color: '#cbd5e1' }}>{selectedCase.sanitization.rules_applied?.join(', ') || 'Standard Inspection'}</span></div>
                    <div style={{ color: '#64748b' }}>Derived From: <span style={{ color: '#cbd5e1' }}>{selectedCase.lineage.derived_from_case_id || 'Original Observation'}</span></div>
                  </div>
                </div>
              </div>
            ) : (
              <div style={{ textAlign: 'center', color: '#64748b', padding: '60px' }}>
                Select a case from the roster to inspect inputs and assertions.
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 3: Curation & Review */}
      {activeSubTab === 'curation' && selectedDataset && (
        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
          <h2 style={{ fontSize: '16px', color: '#e2e8f0', margin: '0 0 16px 0' }}>Dataset Version Curation & Review Gate</h2>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px', marginBottom: '24px' }}>
            {/* Version Status Card */}
            <div style={{ background: '#1e293b', borderRadius: '6px', padding: '16px' }}>
              <div style={{ fontSize: '13px', fontWeight: 600, color: '#38bdf8', marginBottom: '10px' }}>
                Current Version Control: v{selectedVersion}
              </div>
              <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '14px' }}>
                Status: <strong style={{ color: selectedDataset.versions[selectedVersion]?.immutable ? '#38bdf8' : '#facc15' }}>
                  {selectedDataset.versions[selectedVersion]?.status}
                </strong>
                {selectedDataset.versions[selectedVersion]?.immutable && " (LOCKED IMMUTABLE)"}
              </div>

              {!selectedDataset.versions[selectedVersion]?.immutable ? (
                <div>
                  <p style={{ fontSize: '12px', color: '#94a3b8', margin: '0 0 12px 0' }}>
                    Freezing will calculate the final deterministic content hash and prevent any subsequent case additions or modifications.
                  </p>
                  <button
                    onClick={handleFreezeVersion}
                    style={{ padding: '8px 16px', background: '#e11d48', color: '#fff', border: 'none', borderRadius: '6px', cursor: 'pointer', fontWeight: 600, fontSize: '12px' }}
                  >
                    Permanently Freeze Version {selectedVersion}
                  </button>
                </div>
              ) : (
                <div style={{ fontSize: '12px', color: '#34d399', background: 'rgba(16, 185, 129, 0.1)', padding: '10px', borderRadius: '4px', border: '1px solid rgba(16, 185, 129, 0.3)' }}>
                  ✓ This version is certified frozen. All case fingerprints and hashes are permanent and immutable.
                </div>
              )}
            </div>

            {/* Case Review & Relabel Interface */}
            {selectedCase && (
              <div style={{ background: '#1e293b', borderRadius: '6px', padding: '16px' }}>
                <div style={{ fontSize: '13px', fontWeight: 600, color: '#38bdf8', marginBottom: '10px' }}>
                  Review Case: {selectedCase.case_id}
                </div>

                <div style={{ marginBottom: '12px' }}>
                  <label style={{ fontSize: '12px', color: '#94a3b8', display: 'block', marginBottom: '4px' }}>Peer Review Agreement:</label>
                  <div style={{ display: 'flex', gap: '10px' }}>
                    <label style={{ fontSize: '12px', color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '4px' }}>
                      <input type="radio" checked={reviewAgreement} onChange={() => setReviewAgreement(true)} />
                      Agree with Label
                    </label>
                    <label style={{ fontSize: '12px', color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '4px' }}>
                      <input type="radio" checked={!reviewAgreement} onChange={() => setReviewAgreement(false)} />
                      Disagree / Challenge
                    </label>
                  </div>
                </div>

                <div style={{ marginBottom: '12px' }}>
                  <input
                    type="text"
                    placeholder="Review comments or rationale..."
                    value={reviewComments}
                    onChange={(e) => setReviewComments(e.target.value)}
                    style={{ width: '100%', padding: '6px 8px', background: '#0f172a', border: '1px solid #334155', borderRadius: '4px', color: '#fff', fontSize: '12px', boxSizing: 'border-box' }}
                  />
                </div>

                <button
                  onClick={handleAddReview}
                  style={{ padding: '6px 12px', background: '#0284c7', color: '#fff', border: 'none', borderRadius: '4px', cursor: 'pointer', fontSize: '11px', fontWeight: 600 }}
                >
                  Submit Review
                </button>

                <hr style={{ border: 'none', borderTop: '1px solid #334155', margin: '16px 0' }} />

                <div style={{ fontSize: '12px', fontWeight: 600, color: '#e2e8f0', marginBottom: '6px' }}>Relabel Case (Preserves History):</div>
                <div style={{ display: 'flex', gap: '8px', marginBottom: '8px' }}>
                  <select
                    value={relabelState}
                    onChange={(e) => setRelabelState(e.target.value)}
                    style={{ background: '#0f172a', color: '#fff', border: '1px solid #334155', borderRadius: '4px', padding: '4px', fontSize: '11px' }}
                  >
                    <option value="TRIGGERED">TRIGGERED (Positive)</option>
                    <option value="NOT_TRIGGERED">NOT_TRIGGERED (Negative/FP)</option>
                    <option value="INCONCLUSIVE">INCONCLUSIVE</option>
                  </select>
                  <input
                    type="text"
                    placeholder="Relabel rationale..."
                    value={relabelReason}
                    onChange={(e) => setRelabelReason(e.target.value)}
                    style={{ flex: 1, padding: '4px 8px', background: '#0f172a', border: '1px solid #334155', borderRadius: '4px', color: '#fff', fontSize: '11px' }}
                  />
                </div>
                <button
                  onClick={handleRelabel}
                  style={{ padding: '6px 12px', background: '#4f46e5', color: '#fff', border: 'none', borderRadius: '4px', cursor: 'pointer', fontSize: '11px', fontWeight: 600 }}
                >
                  Execute Relabel
                </button>
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 4: Version Diff */}
      {activeSubTab === 'compare' && selectedDataset && (
        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
          <h2 style={{ fontSize: '16px', color: '#e2e8f0', margin: '0 0 16px 0' }}>Dataset Version Diff & Regression Tracker</h2>

          <div style={{ display: 'flex', gap: '10px', alignItems: 'center', marginBottom: '20px' }}>
            <span style={{ fontSize: '13px', color: '#94a3b8' }}>Compare Version:</span>
            <input
              type="text"
              value={diffVersionA}
              onChange={(e) => setDiffVersionA(e.target.value)}
              style={{ width: '80px', padding: '6px', background: '#1e293b', border: '1px solid #334155', borderRadius: '4px', color: '#fff', fontSize: '12px' }}
            />
            <span style={{ fontSize: '13px', color: '#94a3b8' }}>with Version:</span>
            <input
              type="text"
              value={diffVersionB}
              onChange={(e) => setDiffVersionB(e.target.value)}
              style={{ width: '80px', padding: '6px', background: '#1e293b', border: '1px solid #334155', borderRadius: '4px', color: '#fff', fontSize: '12px' }}
            />
            <button
              onClick={handleDiffVersions}
              style={{ padding: '6px 14px', background: '#2563eb', color: '#fff', border: 'none', borderRadius: '4px', cursor: 'pointer', fontWeight: 600, fontSize: '12px' }}
            >
              Compute Diff
            </button>
          </div>

          {diffResult && (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '12px', marginBottom: '20px' }}>
              <div style={{ background: '#1e293b', padding: '14px', borderRadius: '6px', textAlign: 'center' }}>
                <div style={{ fontSize: '20px', fontWeight: 700, color: '#34d399' }}>{diffResult.added_case_ids?.length || 0}</div>
                <div style={{ fontSize: '11px', color: '#94a3b8' }}>Added Cases</div>
              </div>
              <div style={{ background: '#1e293b', padding: '14px', borderRadius: '6px', textAlign: 'center' }}>
                <div style={{ fontSize: '20px', fontWeight: 700, color: '#f87171' }}>{diffResult.removed_case_ids?.length || 0}</div>
                <div style={{ fontSize: '11px', color: '#94a3b8' }}>Removed Cases</div>
              </div>
              <div style={{ background: '#1e293b', padding: '14px', borderRadius: '6px', textAlign: 'center' }}>
                <div style={{ fontSize: '20px', fontWeight: 700, color: '#fb923c' }}>{diffResult.modified_cases?.length || 0}</div>
                <div style={{ fontSize: '11px', color: '#94a3b8' }}>Modified Cases</div>
              </div>
              <div style={{ background: '#1e293b', padding: '14px', borderRadius: '6px', textAlign: 'center' }}>
                <div style={{ fontSize: '20px', fontWeight: 700, color: '#c084fc' }}>{diffResult.reclassified_cases?.length || 0}</div>
                <div style={{ fontSize: '11px', color: '#94a3b8' }}>Reclassified</div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 5: Health & Quality Report */}
      {activeSubTab === 'health' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
          {/* Quality Summary */}
          <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
            <h2 style={{ fontSize: '16px', color: '#e2e8f0', margin: '0 0 16px 0' }}>Dataset Quality & Completeness</h2>
            {qualityReport ? (
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px', background: '#1e293b', padding: '12px', borderRadius: '6px' }}>
                  <div>
                    <div style={{ fontSize: '11px', color: '#94a3b8' }}>Completeness Score</div>
                    <div style={{ fontSize: '24px', fontWeight: 700, color: '#38bdf8' }}>
                      {(qualityReport.completeness_score * 100).toFixed(1)}%
                    </div>
                  </div>
                  <div>
                    <div style={{ fontSize: '11px', color: '#94a3b8' }}>Total Cases</div>
                    <div style={{ fontSize: '24px', fontWeight: 700, color: '#f8fafc' }}>
                      {qualityReport.total_cases}
                    </div>
                  </div>
                </div>

                {qualityReport.imbalance_warning && (
                  <div style={{ background: 'rgba(234, 179, 8, 0.15)', border: '1px solid rgba(234, 179, 8, 0.4)', borderRadius: '6px', padding: '10px 14px', color: '#facc15', fontSize: '12px', marginBottom: '16px' }}>
                    ⚠ {qualityReport.imbalance_message}
                  </div>
                )}

                <div style={{ fontSize: '12px', fontWeight: 600, color: '#cbd5e1', marginBottom: '8px' }}>Class Distribution:</div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  {Object.entries(qualityReport.class_distribution || {}).map(([cType, count]) => (
                    <div key={cType} style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', background: '#0b1120', padding: '6px 10px', borderRadius: '4px' }}>
                      <span style={{ color: '#94a3b8' }}>{cType}</span>
                      <span style={{ fontWeight: 600, color: '#f1f5f9' }}>{count} ({qualityReport.class_percentages[cType]}%)</span>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <div style={{ color: '#64748b', fontSize: '12px' }}>Loading quality report...</div>
            )}
          </div>

          {/* Health Diagnostics */}
          <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
            <h2 style={{ fontSize: '16px', color: '#e2e8f0', margin: '0 0 16px 0' }}>Health & Anomaly Diagnostics</h2>
            {healthReport ? (
              <div>
                <div style={{ display: 'flex', gap: '10px', marginBottom: '16px' }}>
                  <span style={{ padding: '4px 10px', borderRadius: '4px', background: healthReport.healthy ? 'rgba(16, 185, 129, 0.2)' : 'rgba(239, 68, 68, 0.2)', color: healthReport.healthy ? '#34d399' : '#f87171', fontWeight: 700, fontSize: '12px' }}>
                    {healthReport.integrity_status}
                  </span>
                </div>

                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', fontSize: '12px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', background: '#1e293b', padding: '8px 12px', borderRadius: '4px' }}>
                    <span>Exact Duplicates</span>
                    <strong style={{ color: healthReport.duplicate_cases.length > 0 ? '#f87171' : '#34d399' }}>{healthReport.duplicate_cases.length}</strong>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', background: '#1e293b', padding: '8px 12px', borderRadius: '4px' }}>
                    <span>Near-Duplicates</span>
                    <strong style={{ color: '#fb923c' }}>{healthReport.near_duplicate_cases.length}</strong>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', background: '#1e293b', padding: '8px 12px', borderRadius: '4px' }}>
                    <span>Missing Provenance</span>
                    <strong style={{ color: healthReport.missing_provenance_cases.length > 0 ? '#facc15' : '#34d399' }}>{healthReport.missing_provenance_cases.length}</strong>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', background: '#1e293b', padding: '8px 12px', borderRadius: '4px' }}>
                    <span>Stale / Inapplicable</span>
                    <strong style={{ color: '#94a3b8' }}>{healthReport.stale_cases.length}</strong>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', background: '#1e293b', padding: '8px 12px', borderRadius: '4px' }}>
                    <span>Conflicted Labels</span>
                    <strong style={{ color: healthReport.conflicted_label_cases.length > 0 ? '#f87171' : '#34d399' }}>{healthReport.conflicted_label_cases.length}</strong>
                  </div>
                </div>
              </div>
            ) : (
              <div style={{ color: '#64748b', fontSize: '12px' }}>Loading health diagnostics...</div>
            )}
          </div>
        </div>
      )}

      {/* TAB 6: Audit Journal */}
      {activeSubTab === 'audit' && (
        <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
          <h2 style={{ fontSize: '16px', color: '#e2e8f0', margin: '0 0 16px 0' }}>Dataset Mutation & Provenance Audit Log</h2>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            {auditEvents.map((ev) => (
              <div key={ev.event_id} style={{ background: '#1e293b', padding: '10px 14px', borderRadius: '6px', fontSize: '12px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                  <span style={{ fontWeight: 700, color: '#38bdf8' }}>{ev.event_type}</span>
                  <span style={{ color: '#64748b', fontSize: '11px' }}>{new Date(ev.timestamp).toLocaleString()}</span>
                </div>
                <div style={{ color: '#94a3b8' }}>
                  Dataset: {ev.dataset_id}@{ev.version} {ev.case_id && `• Case: ${ev.case_id}`} • Actor: {ev.actor}
                </div>
                {ev.details && Object.keys(ev.details).length > 0 && (
                  <pre style={{ margin: '6px 0 0 0', padding: '6px', background: '#0b1120', borderRadius: '4px', fontSize: '10px', color: '#cbd5e1' }}>
                    {JSON.stringify(ev.details, null, 2)}
                  </pre>
                )}
              </div>
            ))}
            {auditEvents.length === 0 && (
              <div style={{ color: '#64748b', fontSize: '12px', textAlign: 'center', padding: '40px' }}>
                No audit events recorded yet.
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
