import React, { useState, useEffect } from 'react';
import {
  FlaskConical,
  ShieldCheck,
  Filter,
  Search,
  RefreshCw,
  AlertTriangle,
  Copy,
  CheckCircle,
  XCircle,
  Eye,
  Info,
  Clock,
  Play,
  FileText,
  Lock,
  Layers,
  ChevronRight,
  Database,
  ArrowRight,
  Terminal,
  Activity,
  Plus,
  GitCompare,
  BookOpen,
  Award
} from 'lucide-react';

const API_BASE = '/api/v1/research';

export default function ResearchCockpitView({ activeProject, onNavigate }) {
  const targetId = activeProject?.id || activeProject?.target || 'target_research';

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [activeTab, setActiveTab] = useState('experiments');

  // Data states
  const [experiments, setExperiments] = useState([]);
  const [datasets, setDatasets] = useState([]);
  const [detectors, setDetectors] = useState([]);
  const [selectedExperiment, setSelectedExperiment] = useState(null);
  const [timelineEvents, setTimelineEvents] = useState([]);
  const [notebookEntries, setNotebookEntries] = useState([]);

  // Comparison State
  const [baselineExpId, setBaselineExpId] = useState('');
  const [candidateExpId, setCandidateExpId] = useState('');
  const [comparisonResult, setComparisonResult] = useState(null);

  // New Experiment Form State
  const [newExpForm, setNewExpForm] = useState({
    name: 'Benchmark Experiment',
    detector_id: 'sqli_error_detector',
    dataset_id: 'positive_dataset',
    detector_version: '2.0',
    dataset_version: '1.0',
    max_cases: 50,
  });

  // Note Form State
  const [noteForm, setNoteForm] = useState({
    title: '',
    content: '',
  });

  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [expRes, dsRes, detRes, timeRes, nbRes] = await Promise.all([
        fetch(`${API_BASE}/experiments?target_id=${encodeURIComponent(targetId)}`),
        fetch(`${API_BASE}/datasets`),
        fetch(`${API_BASE}/detectors`),
        fetch(`${API_BASE}/timeline?target_id=${encodeURIComponent(targetId)}`),
        fetch(`${API_BASE}/notebook?target_id=${encodeURIComponent(targetId)}`),
      ]);

      if (expRes.ok) setExperiments(await expRes.json());
      if (dsRes.ok) setDatasets(await dsRes.json());
      if (detRes.ok) setDetectors(await detRes.json());
      if (timeRes.ok) setTimelineEvents(await timeRes.json());
      if (nbRes.ok) setNotebookEntries(await nbRes.json());
    } catch (err) {
      setError(err.message || 'Failed to fetch laboratory data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [targetId]);

  const handleLaunchExperiment = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const createRes = await fetch(`${API_BASE}/experiments`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          target_id: targetId,
          name: newExpForm.name,
          detector_id: newExpForm.detector_id,
          dataset_id: newExpForm.dataset_id,
          detector_version: newExpForm.detector_version || undefined,
          dataset_version: newExpForm.dataset_version || undefined,
        }),
      });
      if (!createRes.ok) {
        const errData = await createRes.json();
        throw new Error(errData.detail || 'Failed to create experiment');
      }
      const exp = await createRes.json();

      const runRes = await fetch(`${API_BASE}/experiments/${exp.experiment_id}/run`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          target_id: targetId,
          max_cases: parseInt(newExpForm.max_cases) || 50,
        }),
      });
      if (!runRes.ok) {
        const errData = await runRes.json();
        throw new Error(errData.detail || 'Failed to execute experiment');
      }
      const executed = await runRes.json();
      setSelectedExperiment(executed);
      await fetchData();
      setActiveTab('experiments');
    } catch (err) {
      alert(`Launch Failed: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleCompare = async (e) => {
    e.preventDefault();
    if (!baselineExpId || !candidateExpId) return;
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/compare`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          target_id: targetId,
          baseline_experiment_id: baselineExpId,
          candidate_experiment_id: candidateExpId,
        }),
      });
      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || 'Comparison failed');
      }
      setComparisonResult(await res.json());
    } catch (err) {
      alert(`Comparison Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleAddNote = async (e) => {
    e.preventDefault();
    if (!noteForm.title || !noteForm.content) return;
    try {
      const res = await fetch(`${API_BASE}/notebook`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          target_id: targetId,
          author: 'security_analyst',
          title: noteForm.title,
          content_markdown: noteForm.content,
          tags: ['analyst_log'],
        }),
      });
      if (res.ok) {
        setNoteForm({ title: '', content: '' });
        await fetchData();
      }
    } catch (err) {
      alert(`Error saving note: ${err.message}`);
    }
  };

  return (
    <div style={{ padding: '24px', backgroundColor: '#0f172a', minHeight: '100vh', color: '#e2e8f0', fontFamily: 'Inter, sans-serif' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px', borderBottom: '1px solid #1e293b', paddingBottom: '16px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <div style={{ padding: '8px', borderRadius: '8px', backgroundColor: '#1e1b4b', border: '1px solid #4338ca' }}>
              <FlaskConical style={{ width: '28px', height: '28px', color: '#818cf8' }} />
            </div>
            <div>
              <h1 style={{ fontSize: '24px', fontWeight: '700', color: '#f8fafc', margin: 0 }}>Detection Research Laboratory</h1>
              <p style={{ fontSize: '13px', color: '#94a3b8', margin: '4px 0 0 0' }}>
                Controlled empirical benchmarking, hypothesis falsification, and detector promotion gates (Generation 5 Layer 10)
              </p>
            </div>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <button
            onClick={fetchData}
            disabled={loading}
            style={{ display: 'flex', alignItems: 'center', gap: '6px', backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '6px', color: '#cbd5e1', padding: '8px 14px', cursor: 'pointer', fontSize: '13px' }}
          >
            <RefreshCw style={{ width: '14px', height: '14px', animation: loading ? 'spin 1s linear infinite' : 'none' }} />
            Refresh Lab
          </button>
          <button
            onClick={() => setActiveTab('runner')}
            style={{ display: 'flex', alignItems: 'center', gap: '6px', backgroundColor: '#4f46e5', border: 'none', borderRadius: '6px', color: '#ffffff', padding: '8px 16px', cursor: 'pointer', fontWeight: '600', fontSize: '13px' }}
          >
            <Play style={{ width: '14px', height: '14px' }} />
            Launch Experiment
          </button>
        </div>
      </div>

      {/* KPI Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px', marginBottom: '24px' }}>
        <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', color: '#94a3b8', fontSize: '13px' }}>
            <span>Datasets in Registry</span>
            <Database style={{ width: '16px', height: '16px', color: '#38bdf8' }} />
          </div>
          <div style={{ fontSize: '26px', fontWeight: '700', color: '#f8fafc', marginTop: '8px' }}>{datasets.length}</div>
          <div style={{ fontSize: '12px', color: '#38bdf8', marginTop: '4px' }}>100% Cryptographically Verified</div>
        </div>

        <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', color: '#94a3b8', fontSize: '13px' }}>
            <span>Registered Detectors</span>
            <ShieldCheck style={{ width: '16px', height: '16px', color: '#4ade80' }} />
          </div>
          <div style={{ fontSize: '26px', fontWeight: '700', color: '#f8fafc', marginTop: '8px' }}>{detectors.length}</div>
          <div style={{ fontSize: '12px', color: '#4ade80', marginTop: '4px' }}>Multi-version tracking</div>
        </div>

        <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', color: '#94a3b8', fontSize: '13px' }}>
            <span>Completed Experiments</span>
            <Activity style={{ width: '16px', height: '16px', color: '#a855f7' }} />
          </div>
          <div style={{ fontSize: '26px', fontWeight: '700', color: '#f8fafc', marginTop: '8px' }}>{experiments.length}</div>
          <div style={{ fontSize: '12px', color: '#a855f7', marginTop: '4px' }}>Empirical benchmark logs</div>
        </div>

        <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', color: '#94a3b8', fontSize: '13px' }}>
            <span>Promotion Gate Tier</span>
            <Award style={{ width: '16px', height: '16px', color: '#f59e0b' }} />
          </div>
          <div style={{ fontSize: '26px', fontWeight: '700', color: '#f8fafc', marginTop: '8px' }}>VALIDATED</div>
          <div style={{ fontSize: '12px', color: '#f59e0b', marginTop: '4px' }}>Zero regression threshold</div>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid #1e293b', marginBottom: '20px' }}>
        {[
          { id: 'experiments', label: 'Experiments', icon: FlaskConical },
          { id: 'runner', label: 'Experiment Runner', icon: Play },
          { id: 'comparison', label: 'Side-by-Side Comparison', icon: GitCompare },
          { id: 'datasets', label: 'Dataset Registry', icon: Database },
          { id: 'detectors', label: 'Detectors & Tiers', icon: ShieldCheck },
          { id: 'notebook_timeline', label: 'Notebook & Timeline', icon: BookOpen },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '10px 16px',
                border: 'none',
                background: 'none',
                borderBottom: isActive ? '2px solid #6366f1' : '2px solid transparent',
                color: isActive ? '#818cf8' : '#94a3b8',
                fontWeight: isActive ? '600' : '400',
                cursor: 'pointer',
                fontSize: '14px',
              }}
            >
              <Icon style={{ width: '16px', height: '16px' }} />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* TAB 1: Experiments List */}
      {activeTab === 'experiments' && (
        <div>
          {experiments.length === 0 ? (
            <div style={{ padding: '48px', textAlign: 'center', backgroundColor: '#1e293b', borderRadius: '8px', border: '1px dashed #334155' }}>
              <FlaskConical style={{ width: '40px', height: '40px', color: '#64748b', margin: '0 auto 12px auto' }} />
              <h3 style={{ fontSize: '16px', color: '#f1f5f9', margin: '0 0 6px 0' }}>No Experiments Executed Yet</h3>
              <p style={{ fontSize: '13px', color: '#94a3b8', margin: '0 0 16px 0' }}>Launch an experiment to benchmark a detector against curated ground-truth datasets.</p>
              <button
                onClick={() => setActiveTab('runner')}
                style={{ backgroundColor: '#4f46e5', border: 'none', borderRadius: '6px', color: '#ffffff', padding: '8px 16px', cursor: 'pointer', fontWeight: '600', fontSize: '13px' }}
              >
                Launch First Experiment
              </button>
            </div>
          ) : (
            <div style={{ display: 'grid', gridTemplateColumns: selectedExperiment ? '1fr 1fr' : '1fr', gap: '20px' }}>
              <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', border: '1px solid #334155', overflow: 'hidden' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px', textAlign: 'left' }}>
                  <thead>
                    <tr style={{ backgroundColor: '#0f172a', borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                      <th style={{ padding: '12px 16px' }}>Name / ID</th>
                      <th style={{ padding: '12px 16px' }}>Detector</th>
                      <th style={{ padding: '12px 16px' }}>Dataset</th>
                      <th style={{ padding: '12px 16px' }}>Precision</th>
                      <th style={{ padding: '12px 16px' }}>Recall</th>
                      <th style={{ padding: '12px 16px' }}>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {experiments.map((exp) => (
                      <tr
                        key={exp.experiment_id}
                        style={{
                          borderBottom: '1px solid #334155',
                          backgroundColor: selectedExperiment?.experiment_id === exp.experiment_id ? '#312e81' : 'transparent',
                          cursor: 'pointer',
                        }}
                        onClick={() => setSelectedExperiment(exp)}
                      >
                        <td style={{ padding: '12px 16px' }}>
                          <div style={{ fontWeight: '600', color: '#f8fafc' }}>{exp.name}</div>
                          <div style={{ fontSize: '11px', color: '#94a3b8' }}>{exp.experiment_id}</div>
                        </td>
                        <td style={{ padding: '12px 16px', color: '#38bdf8' }}>{exp.detector_id}@{exp.detector_version}</td>
                        <td style={{ padding: '12px 16px', color: '#cbd5e1' }}>{exp.dataset_id}@{exp.dataset_version}</td>
                        <td style={{ padding: '12px 16px', color: '#4ade80', fontWeight: '600' }}>
                          {exp.metrics ? `${(exp.metrics.precision * 100).toFixed(1)}%` : 'N/A'}
                        </td>
                        <td style={{ padding: '12px 16px', color: '#a78bfa', fontWeight: '600' }}>
                          {exp.metrics ? `${(exp.metrics.recall * 100).toFixed(1)}%` : 'N/A'}
                        </td>
                        <td style={{ padding: '12px 16px' }}>
                          <Eye style={{ width: '16px', height: '16px', color: '#94a3b8' }} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {selectedExperiment && (
                <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', border: '1px solid #334155', padding: '20px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px', borderBottom: '1px solid #334155', paddingBottom: '12px' }}>
                    <div>
                      <h3 style={{ fontSize: '16px', fontWeight: '700', color: '#f8fafc', margin: 0 }}>{selectedExperiment.name}</h3>
                      <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '2px' }}>Fingerprint: {selectedExperiment.fingerprint?.slice(0, 24)}...</div>
                    </div>
                    <button
                      onClick={() => setSelectedExperiment(null)}
                      style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer', fontSize: '14px' }}
                    >
                      Close
                    </button>
                  </div>

                  {selectedExperiment.metrics && (
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '10px', marginBottom: '20px' }}>
                      <div style={{ backgroundColor: '#0f172a', padding: '10px', borderRadius: '6px' }}>
                        <div style={{ fontSize: '11px', color: '#94a3b8' }}>Precision</div>
                        <div style={{ fontSize: '18px', fontWeight: '700', color: '#4ade80' }}>{(selectedExperiment.metrics.precision * 100).toFixed(1)}%</div>
                      </div>
                      <div style={{ backgroundColor: '#0f172a', padding: '10px', borderRadius: '6px' }}>
                        <div style={{ fontSize: '11px', color: '#94a3b8' }}>Recall</div>
                        <div style={{ fontSize: '18px', fontWeight: '700', color: '#a78bfa' }}>{(selectedExperiment.metrics.recall * 100).toFixed(1)}%</div>
                      </div>
                      <div style={{ backgroundColor: '#0f172a', padding: '10px', borderRadius: '6px' }}>
                        <div style={{ fontSize: '11px', color: '#94a3b8' }}>F1 Score</div>
                        <div style={{ fontSize: '18px', fontWeight: '700', color: '#38bdf8' }}>{selectedExperiment.metrics.f1_score.toFixed(4)}</div>
                      </div>
                      <div style={{ backgroundColor: '#0f172a', padding: '10px', borderRadius: '6px' }}>
                        <div style={{ fontSize: '11px', color: '#94a3b8' }}>FPR</div>
                        <div style={{ fontSize: '18px', fontWeight: '700', color: '#f87171' }}>{(selectedExperiment.metrics.false_positive_rate * 100).toFixed(1)}%</div>
                      </div>
                      <div style={{ backgroundColor: '#0f172a', padding: '10px', borderRadius: '6px' }}>
                        <div style={{ fontSize: '11px', color: '#94a3b8' }}>Accuracy</div>
                        <div style={{ fontSize: '18px', fontWeight: '700', color: '#f8fafc' }}>{(selectedExperiment.metrics.accuracy * 100).toFixed(1)}%</div>
                      </div>
                      <div style={{ backgroundColor: '#0f172a', padding: '10px', borderRadius: '6px' }}>
                        <div style={{ fontSize: '11px', color: '#94a3b8' }}>Latency P50</div>
                        <div style={{ fontSize: '18px', fontWeight: '700', color: '#fbbf24' }}>{selectedExperiment.metrics.latency_p50_ms.toFixed(1)}ms</div>
                      </div>
                    </div>
                  )}

                  <h4 style={{ fontSize: '14px', color: '#f8fafc', marginBottom: '10px' }}>Executed Cases ({selectedExperiment.results?.length || 0})</h4>
                  <div style={{ maxHeight: '240px', overflowY: 'auto' }}>
                    <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '12px' }}>
                      <thead>
                        <tr style={{ borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                          <th style={{ padding: '6px 8px', textAlign: 'left' }}>Case</th>
                          <th style={{ padding: '6px 8px' }}>Expected</th>
                          <th style={{ padding: '6px 8px' }}>Actual</th>
                          <th style={{ padding: '6px 8px' }}>Class</th>
                        </tr>
                      </thead>
                      <tbody>
                        {selectedExperiment.results?.map((r, i) => (
                          <tr key={i} style={{ borderBottom: '1px solid #1e293b' }}>
                            <td style={{ padding: '6px 8px', color: '#cbd5e1' }}>{r.case_id}</td>
                            <td style={{ padding: '6px 8px', textAlign: 'center', color: '#94a3b8' }}>{r.expected}</td>
                            <td style={{ padding: '6px 8px', textAlign: 'center', color: '#38bdf8' }}>{r.actual}</td>
                            <td style={{ padding: '6px 8px', textAlign: 'center' }}>
                              <span style={{
                                padding: '2px 6px',
                                borderRadius: '4px',
                                fontSize: '11px',
                                fontWeight: '600',
                                backgroundColor: r.classification === 'TRUE_POSITIVE' || r.classification === 'TRUE_NEGATIVE' ? '#065f46' : '#991b1b',
                                color: '#ffffff',
                              }}>
                                {r.classification}
                              </span>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* TAB 2: Experiment Runner Form */}
      {activeTab === 'runner' && (
        <div style={{ maxWidth: '640px', backgroundColor: '#1e293b', borderRadius: '8px', border: '1px solid #334155', padding: '24px' }}>
          <h2 style={{ fontSize: '18px', fontWeight: '700', color: '#f8fafc', marginBottom: '8px' }}>Launch Research Experiment</h2>
          <p style={{ fontSize: '13px', color: '#94a3b8', marginBottom: '20px' }}>
            Execute a controlled benchmark testing candidate detector logic against immutable datasets.
          </p>

          <form onSubmit={handleLaunchExperiment}>
            <div style={{ marginBottom: '16px' }}>
              <label style={{ display: 'block', fontSize: '13px', fontWeight: '600', color: '#cbd5e1', marginBottom: '6px' }}>Experiment Name</label>
              <input
                type="text"
                value={newExpForm.name}
                onChange={(e) => setNewExpForm({ ...newExpForm, name: e.target.value })}
                required
                style={{ width: '100%', padding: '10px', backgroundColor: '#0f172a', border: '1px solid #334155', borderRadius: '6px', color: '#ffffff', fontSize: '13px' }}
              />
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px', marginBottom: '16px' }}>
              <div>
                <label style={{ display: 'block', fontSize: '13px', fontWeight: '600', color: '#cbd5e1', marginBottom: '6px' }}>Detector</label>
                <select
                  value={newExpForm.detector_id}
                  onChange={(e) => setNewExpForm({ ...newExpForm, detector_id: e.target.value })}
                  style={{ width: '100%', padding: '10px', backgroundColor: '#0f172a', border: '1px solid #334155', borderRadius: '6px', color: '#ffffff', fontSize: '13px' }}
                >
                  {detectors.map((d) => (
                    <option key={d.canonical_tag} value={d.detector_id}>{d.name} ({d.version})</option>
                  ))}
                </select>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '13px', fontWeight: '600', color: '#cbd5e1', marginBottom: '6px' }}>Dataset</label>
                <select
                  value={newExpForm.dataset_id}
                  onChange={(e) => setNewExpForm({ ...newExpForm, dataset_id: e.target.value })}
                  style={{ width: '100%', padding: '10px', backgroundColor: '#0f172a', border: '1px solid #334155', borderRadius: '6px', color: '#ffffff', fontSize: '13px' }}
                >
                  {datasets.map((ds) => (
                    <option key={ds.canonical_tag} value={ds.dataset_id}>{ds.name} ({ds.dataset_type})</option>
                  ))}
                </select>
              </div>
            </div>

            <div style={{ marginBottom: '24px' }}>
              <label style={{ display: 'block', fontSize: '13px', fontWeight: '600', color: '#cbd5e1', marginBottom: '6px' }}>Max Test Cases Bound</label>
              <input
                type="number"
                value={newExpForm.max_cases}
                onChange={(e) => setNewExpForm({ ...newExpForm, max_cases: e.target.value })}
                min="1"
                max="500"
                style={{ width: '100%', padding: '10px', backgroundColor: '#0f172a', border: '1px solid #334155', borderRadius: '6px', color: '#ffffff', fontSize: '13px' }}
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              style={{
                width: '100%',
                backgroundColor: '#4f46e5',
                border: 'none',
                borderRadius: '6px',
                color: '#ffffff',
                padding: '12px',
                cursor: 'pointer',
                fontWeight: '600',
                fontSize: '14px',
              }}
            >
              {loading ? 'Executing Test Cases...' : 'Start Benchmark Execution'}
            </button>
          </form>
        </div>
      )}

      {/* TAB 3: Comparison View */}
      {activeTab === 'comparison' && (
        <div>
          <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', border: '1px solid #334155', padding: '20px', marginBottom: '24px' }}>
            <h3 style={{ fontSize: '16px', fontWeight: '700', color: '#f8fafc', marginBottom: '12px' }}>Side-by-Side Experiment Comparison</h3>
            <form onSubmit={handleCompare} style={{ display: 'grid', gridTemplateColumns: '1fr 1fr auto', gap: '16px', alignItems: 'flex-end' }}>
              <div>
                <label style={{ display: 'block', fontSize: '13px', color: '#cbd5e1', marginBottom: '6px' }}>Baseline Run</label>
                <select
                  value={baselineExpId}
                  onChange={(e) => setBaselineExpId(e.target.value)}
                  style={{ width: '100%', padding: '10px', backgroundColor: '#0f172a', border: '1px solid #334155', borderRadius: '6px', color: '#ffffff', fontSize: '13px' }}
                >
                  <option value="">Select Baseline...</option>
                  {experiments.map((e) => (
                    <option key={e.experiment_id} value={e.experiment_id}>{e.name} ({e.experiment_id})</option>
                  ))}
                </select>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '13px', color: '#cbd5e1', marginBottom: '6px' }}>Candidate Run</label>
                <select
                  value={candidateExpId}
                  onChange={(e) => setCandidateExpId(e.target.value)}
                  style={{ width: '100%', padding: '10px', backgroundColor: '#0f172a', border: '1px solid #334155', borderRadius: '6px', color: '#ffffff', fontSize: '13px' }}
                >
                  <option value="">Select Candidate...</option>
                  {experiments.map((e) => (
                    <option key={e.experiment_id} value={e.experiment_id}>{e.name} ({e.experiment_id})</option>
                  ))}
                </select>
              </div>

              <button
                type="submit"
                disabled={loading || !baselineExpId || !candidateExpId}
                style={{ backgroundColor: '#6366f1', border: 'none', borderRadius: '6px', color: '#ffffff', padding: '10px 20px', fontWeight: '600', cursor: 'pointer', fontSize: '13px' }}
              >
                Compare Runs
              </button>
            </form>
          </div>

          {comparisonResult && (
            <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', border: '1px solid #334155', padding: '24px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
                <h4 style={{ fontSize: '16px', fontWeight: '700', color: '#f8fafc', margin: 0 }}>Comparison Outcome</h4>
                <span style={{
                  padding: '4px 12px',
                  borderRadius: '12px',
                  fontSize: '12px',
                  fontWeight: '700',
                  backgroundColor: comparisonResult.verdict === 'STRICTLY_SUPERIOR' ? '#065f46' : '#991b1b',
                  color: '#ffffff',
                }}>
                  {comparisonResult.verdict}
                </span>
              </div>
              <p style={{ fontSize: '13px', color: '#cbd5e1', marginBottom: '20px' }}>{comparisonResult.verdict_description}</p>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '12px', marginBottom: '24px' }}>
                <div style={{ backgroundColor: '#0f172a', padding: '12px', borderRadius: '6px' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>Delta Precision</div>
                  <div style={{ fontSize: '18px', fontWeight: '700', color: comparisonResult.deltas.delta_precision >= 0 ? '#4ade80' : '#f87171' }}>
                    {comparisonResult.deltas.delta_precision > 0 ? '+' : ''}{(comparisonResult.deltas.delta_precision * 100).toFixed(1)}%
                  </div>
                </div>
                <div style={{ backgroundColor: '#0f172a', padding: '12px', borderRadius: '6px' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>Delta Recall</div>
                  <div style={{ fontSize: '18px', fontWeight: '700', color: comparisonResult.deltas.delta_recall >= 0 ? '#4ade80' : '#f87171' }}>
                    {comparisonResult.deltas.delta_recall > 0 ? '+' : ''}{(comparisonResult.deltas.delta_recall * 100).toFixed(1)}%
                  </div>
                </div>
                <div style={{ backgroundColor: '#0f172a', padding: '12px', borderRadius: '6px' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>Delta F1</div>
                  <div style={{ fontSize: '18px', fontWeight: '700', color: comparisonResult.deltas.delta_f1 >= 0 ? '#4ade80' : '#f87171' }}>
                    {comparisonResult.deltas.delta_f1 > 0 ? '+' : ''}{comparisonResult.deltas.delta_f1.toFixed(4)}
                  </div>
                </div>
                <div style={{ backgroundColor: '#0f172a', padding: '12px', borderRadius: '6px' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>Regressions</div>
                  <div style={{ fontSize: '18px', fontWeight: '700', color: comparisonResult.regression_count === 0 ? '#4ade80' : '#f87171' }}>
                    {comparisonResult.regression_count}
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 4: Dataset Registry */}
      {activeTab === 'datasets' && (
        <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', border: '1px solid #334155', overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px', textAlign: 'left' }}>
            <thead>
              <tr style={{ backgroundColor: '#0f172a', borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                <th style={{ padding: '12px 16px' }}>Dataset Tag</th>
                <th style={{ padding: '12px 16px' }}>Name & Purpose</th>
                <th style={{ padding: '12px 16px' }}>Type</th>
                <th style={{ padding: '12px 16px' }}>Cases</th>
                <th style={{ padding: '12px 16px' }}>Checksum Integrity</th>
              </tr>
            </thead>
            <tbody>
              {datasets.map((ds) => (
                <tr key={ds.canonical_tag} style={{ borderBottom: '1px solid #334155' }}>
                  <td style={{ padding: '12px 16px', fontWeight: '600', color: '#38bdf8' }}>{ds.canonical_tag}</td>
                  <td style={{ padding: '12px 16px' }}>
                    <div style={{ color: '#f8fafc', fontWeight: '500' }}>{ds.name}</div>
                    <div style={{ fontSize: '11px', color: '#94a3b8' }}>{ds.description}</div>
                  </td>
                  <td style={{ padding: '12px 16px' }}>
                    <span style={{ padding: '2px 8px', borderRadius: '10px', fontSize: '11px', backgroundColor: '#334155', color: '#e2e8f0' }}>
                      {ds.dataset_type}
                    </span>
                  </td>
                  <td style={{ padding: '12px 16px', color: '#f8fafc' }}>{ds.case_count || ds.cases?.length}</td>
                  <td style={{ padding: '12px 16px', fontFamily: 'monospace', fontSize: '11px', color: '#4ade80' }}>
                    {ds.checksum?.slice(0, 16)}...
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* TAB 5: Detectors & Lifecycle */}
      {activeTab === 'detectors' && (
        <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', border: '1px solid #334155', overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px', textAlign: 'left' }}>
            <thead>
              <tr style={{ backgroundColor: '#0f172a', borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                <th style={{ padding: '12px 16px' }}>Detector</th>
                <th style={{ padding: '12px 16px' }}>Type</th>
                <th style={{ padding: '12px 16px' }}>Maturity Lifecycle</th>
                <th style={{ padding: '12px 16px' }}>Description</th>
                <th style={{ padding: '12px 16px' }}>Promotion Gate</th>
              </tr>
            </thead>
            <tbody>
              {detectors.map((d) => (
                <tr key={d.canonical_tag} style={{ borderBottom: '1px solid #334155' }}>
                  <td style={{ padding: '12px 16px' }}>
                    <div style={{ fontWeight: '600', color: '#f8fafc' }}>{d.name}</div>
                    <div style={{ fontSize: '11px', color: '#38bdf8' }}>{d.canonical_tag}</div>
                  </td>
                  <td style={{ padding: '12px 16px', color: '#e2e8f0' }}>{d.detection_type}</td>
                  <td style={{ padding: '12px 16px' }}>
                    <span style={{
                      padding: '3px 8px',
                      borderRadius: '6px',
                      fontSize: '11px',
                      fontWeight: '700',
                      backgroundColor: d.lifecycle === 'VALIDATED' || d.lifecycle === 'ACTIVE' ? '#065f46' : '#1e1b4b',
                      color: d.lifecycle === 'VALIDATED' || d.lifecycle === 'ACTIVE' ? '#6ee7b7' : '#c7d2fe',
                    }}>
                      {d.lifecycle}
                    </span>
                  </td>
                  <td style={{ padding: '12px 16px', color: '#94a3b8', fontSize: '12px' }}>{d.description}</td>
                  <td style={{ padding: '12px 16px' }}>
                    <button
                      onClick={() => alert(`Promotion gate for ${d.canonical_tag}: Requires P >= 90%, R >= 85%, and 0 regressions.`)}
                      style={{ padding: '4px 8px', fontSize: '11px', backgroundColor: '#334155', border: 'none', borderRadius: '4px', color: '#cbd5e1', cursor: 'pointer' }}
                    >
                      Audit Gates
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* TAB 6: Notebook & Timeline */}
      {activeTab === 'notebook_timeline' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '24px' }}>
          {/* Notebook */}
          <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', border: '1px solid #334155', padding: '20px' }}>
            <h3 style={{ fontSize: '16px', fontWeight: '700', color: '#f8fafc', marginBottom: '12px' }}>Lab Notebook</h3>
            <form onSubmit={handleAddNote} style={{ marginBottom: '20px' }}>
              <input
                type="text"
                placeholder="Observation Title..."
                value={noteForm.title}
                onChange={(e) => setNoteForm({ ...noteForm, title: e.target.value })}
                required
                style={{ width: '100%', padding: '8px', backgroundColor: '#0f172a', border: '1px solid #334155', borderRadius: '6px', color: '#ffffff', fontSize: '13px', marginBottom: '8px' }}
              />
              <textarea
                placeholder="Empirical observations, rationale, failure modes..."
                value={noteForm.content}
                onChange={(e) => setNoteForm({ ...noteForm, content: e.target.value })}
                required
                rows={3}
                style={{ width: '100%', padding: '8px', backgroundColor: '#0f172a', border: '1px solid #334155', borderRadius: '6px', color: '#ffffff', fontSize: '13px', marginBottom: '8px' }}
              />
              <button
                type="submit"
                style={{ backgroundColor: '#4f46e5', border: 'none', borderRadius: '4px', color: '#ffffff', padding: '6px 12px', fontSize: '12px', fontWeight: '600', cursor: 'pointer' }}
              >
                Log Entry
              </button>
            </form>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {notebookEntries.map((n) => (
                <div key={n.entry_id} style={{ backgroundColor: '#0f172a', padding: '12px', borderRadius: '6px', border: '1px solid #334155' }}>
                  <div style={{ fontWeight: '600', color: '#f8fafc', fontSize: '13px' }}>{n.title}</div>
                  <div style={{ color: '#cbd5e1', fontSize: '12px', marginTop: '4px' }}>{n.content_markdown}</div>
                  <div style={{ fontSize: '11px', color: '#64748b', marginTop: '6px' }}>{n.author} • {new Date(n.timestamp).toLocaleTimeString()}</div>
                </div>
              ))}
            </div>
          </div>

          {/* Timeline */}
          <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', border: '1px solid #334155', padding: '20px' }}>
            <h3 style={{ fontSize: '16px', fontWeight: '700', color: '#f8fafc', marginBottom: '16px' }}>Lab Timeline Audit Trail</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', maxHeight: '500px', overflowY: 'auto' }}>
              {timelineEvents.map((evt) => (
                <div key={evt.event_id} style={{ display: 'flex', gap: '12px', alignItems: 'flex-start' }}>
                  <div style={{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: '#818cf8', marginTop: '6px' }} />
                  <div>
                    <div style={{ fontSize: '13px', color: '#f8fafc', fontWeight: '500' }}>{evt.summary}</div>
                    <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '2px' }}>
                      {evt.event_type} • {new Date(evt.timestamp).toLocaleString()}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
