import React, { useState, useEffect } from 'react';

export default function DetectionResearchCockpitView({ currentTarget = 'target.local' }) {
  const [activeTab, setActiveTab] = useState('projects');
  const [projects, setProjects] = useState([]);
  const [selectedProjectId, setSelectedProjectId] = useState(null);
  const [selectedProject, setSelectedProject] = useState(null);
  const [testCases, setTestCases] = useState([]);
  const [experiments, setExperiments] = useState([]);
  const [validationReport, setValidationReport] = useState(null);
  const [graphData, setGraphData] = useState({ nodes: [], edges: [] });
  const [templates, setTemplates] = useState(['NEW_DETECTOR', 'FALSE_POSITIVE_INVESTIGATION', 'FALSE_NEGATIVE_INVESTIGATION', 'REGRESSION_ANALYSIS']);
  const [filterState, setFilterState] = useState('ALL');
  const [filterMaturity, setFilterMaturity] = useState('ALL');
  const [loading, setLoading] = useState(false);
  const [feedbackMsg, setFeedbackMsg] = useState('');

  // Form states
  const [newTitle, setNewTitle] = useState('');
  const [newDetectorId, setNewDetectorId] = useState('sqli_error_detector');
  const [newObjective, setNewObjective] = useState('');
  const [newPriority, setNewPriority] = useState('MEDIUM');
  const [selectedTemplate, setSelectedTemplate] = useState('NEW_DETECTOR');

  // Test case form
  const [tcType, setTcType] = useState('POSITIVE');
  const [tcTitle, setTcTitle] = useState('');
  const [tcExpectedTrigger, setTcExpectedTrigger] = useState(true);

  useEffect(() => {
    fetchProjects();
    fetchTemplates();
  }, [currentTarget]);

  useEffect(() => {
    if (selectedProjectId) {
      fetchProjectDetail(selectedProjectId);
      fetchTestCases(selectedProjectId);
      fetchExperiments(selectedProjectId);
      fetchGraph(selectedProjectId);
    }
  }, [selectedProjectId]);

  const fetchProjects = () => {
    setLoading(true);
    fetch('/api/v1/research/projects')
      .then((res) => (res.ok ? res.json() : []))
      .then((data) => {
        setProjects(data);
        if (data.length > 0 && !selectedProjectId) {
          setSelectedProjectId(data[0].research_id);
        }
        setLoading(false);
      })
      .catch(() => {
        // Fallback demo data if backend is offline
        const mockProjects = [
          {
            research_id: 'DR-2026-0001',
            version: 2,
            detector_id: 'sqli_error_detector',
            title: 'SQL Injection Error-Based Pattern Falsification',
            state: 'EXPERIMENTING',
            detector_maturity: 'EXPERIMENTAL',
            priority: 'HIGH',
            hypothesis: {
              statement: 'Differential SQL error extraction identifies syntax flaws without tripping on benign SELECT input.',
              status: 'TESTING',
              falsification_criteria: 'A false positive occurs on natural queries containing reserved SQL tokens.',
            },
            threat_model: {
              asset: 'database_layer',
              actor: 'remote_attacker',
              attack_surface: 'query_params',
              security_property: 'input_integrity',
              expected_failure_mode: 'unauthorized_query_execution',
            },
            scope: {
              environment: 'LOCAL_LAB',
              target_references: [currentTarget],
            },
            test_cases: [
              { test_case_id: 'TC-POS-001', version: 1, test_case_type: 'POSITIVE', title: 'Single-quote syntax break probe', expected_result: { triggered: true }, severity: 'HIGH' },
              { test_case_id: 'TC-NEG-001', version: 1, test_case_type: 'NEGATIVE', title: 'Natural language search with select word', expected_result: { triggered: false }, severity: 'LOW' },
            ],
            experiments: [
              {
                experiment_id: 'EXP-0001-001',
                name: 'Baseline Lab Verification',
                status: 'COMPLETED',
                detector_version: '1.0',
                metrics: { total_cases: 2, true_positives: 1, true_negatives: 1, false_positives: 0, false_negatives: 0, precision: 1.0, recall: 1.0, f1_score: 1.0 },
                observations: [
                  { observation_id: 'OBS-001', test_case_id: 'TC-POS-001', observed_trigger: true, classification: 'TRUE_POSITIVE', observed_confidence: 0.96, execution_cost_ms: 1.4 },
                  { observation_id: 'OBS-002', test_case_id: 'TC-NEG-001', observed_trigger: false, classification: 'TRUE_NEGATIVE', observed_confidence: 0.05, execution_cost_ms: 0.9 },
                ],
              },
            ],
            conclusions: [],
          },
        ];
        setProjects(mockProjects);
        if (!selectedProjectId) setSelectedProjectId(mockProjects[0].research_id);
        setLoading(false);
      });
  };

  const fetchTemplates = () => {
    fetch('/api/v1/research/templates')
      .then((res) => (res.ok ? res.json() : []))
      .then((data) => {
        if (Array.isArray(data) && data.length > 0) setTemplates(data);
      })
      .catch(() => {});
  };

  const fetchProjectDetail = (rId) => {
    fetch(`/api/v1/research/projects/${rId}`)
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (data) setSelectedProject(data);
      })
      .catch(() => {});
  };

  const fetchTestCases = (rId) => {
    fetch(`/api/v1/research/projects/${rId}/test-cases`)
      .then((res) => (res.ok ? res.json() : []))
      .then((data) => setTestCases(data))
      .catch(() => {});
  };

  const fetchExperiments = (rId) => {
    fetch(`/api/v1/research/projects/${rId}/experiments`)
      .then((res) => (res.ok ? res.json() : []))
      .then((data) => setExperiments(data))
      .catch(() => {});
  };

  const fetchGraph = (rId) => {
    fetch(`/api/v1/research/projects/${rId}/graph`)
      .then((res) => (res.ok ? res.json() : { nodes: [], edges: [] }))
      .then((data) => setGraphData(data))
      .catch(() => {});
  };

  const handleCreateProject = (e) => {
    e.preventDefault();
    if (!newTitle) return;
    fetch('/api/v1/research/projects', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        detector_id: newDetectorId,
        title: newTitle,
        objective: newObjective,
        priority: newPriority,
      }),
    })
      .then((res) => res.json())
      .then((created) => {
        setFeedbackMsg(`Created research project: ${created.research_id}`);
        setNewTitle('');
        setNewObjective('');
        fetchProjects();
        setSelectedProjectId(created.research_id);
      })
      .catch((err) => setFeedbackMsg(`Error creating project: ${err.message}`));
  };

  const handleInstantiateTemplate = () => {
    fetch(`/api/v1/research/templates/${selectedTemplate}/instantiate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        detector_id: newDetectorId || 'template_detector',
      }),
    })
      .then((res) => res.json())
      .then((created) => {
        setFeedbackMsg(`Instantiated ${selectedTemplate} as project ${created.research_id}`);
        fetchProjects();
        setSelectedProjectId(created.research_id);
      })
      .catch((err) => setFeedbackMsg(`Template instantiation error: ${err.message}`));
  };

  const handleTransitionState = (targetState) => {
    if (!selectedProjectId) return;
    fetch(`/api/v1/research/projects/${selectedProjectId}/transition`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ state: targetState }),
    })
      .then((res) => {
        if (!res.ok) throw new Error('Transition rejected by lifecycle rules');
        return res.json();
      })
      .then((updated) => {
        setSelectedProject(updated);
        setFeedbackMsg(`Transitioned project state to: ${targetState}`);
        fetchProjects();
      })
      .catch((err) => setFeedbackMsg(err.message));
  };

  const handleAddTestCase = (e) => {
    e.preventDefault();
    if (!selectedProjectId || !tcTitle) return;
    fetch(`/api/v1/research/projects/${selectedProjectId}/test-cases`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        test_case_type: tcType,
        title: tcTitle,
        expected_triggered: tcExpectedTrigger,
        min_confidence: tcExpectedTrigger ? 0.6 : 0.0,
      }),
    })
      .then((res) => res.json())
      .then((tc) => {
        setFeedbackMsg(`Added test case: ${tc.test_case_id}`);
        setTcTitle('');
        fetchTestCases(selectedProjectId);
        fetchProjectDetail(selectedProjectId);
      })
      .catch((err) => setFeedbackMsg(`Error adding test case: ${err.message}`));
  };

  const handleRunExperiment = () => {
    if (!selectedProjectId) return;
    fetch(`/api/v1/research/projects/${selectedProjectId}/experiments`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: `Experiment Run @ ${new Date().toLocaleTimeString()}`,
        run_immediately: true,
      }),
    })
      .then((res) => res.json())
      .then((exp) => {
        setFeedbackMsg(`Completed experiment: ${exp.experiment_id} (F1: ${exp.metrics?.f1_score || 0})`);
        fetchExperiments(selectedProjectId);
        fetchProjectDetail(selectedProjectId);
      })
      .catch((err) => setFeedbackMsg(`Error running experiment: ${err.message}`));
  };

  const handleEvaluateValidation = () => {
    if (!selectedProjectId) return;
    fetch(`/api/v1/research/projects/${selectedProjectId}/validate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        min_positive_cases: 1,
        min_negative_cases: 1,
        max_false_positives: 0,
        max_false_negatives: 0,
        max_error_count: 0,
        required_evidence_completeness: 0.5,
      }),
    })
      .then((res) => res.json())
      .then((rep) => {
        setValidationReport(rep);
        setFeedbackMsg(`Validation verdict: ${rep.recommendation}`);
        fetchProjectDetail(selectedProjectId);
      })
      .catch((err) => setFeedbackMsg(`Validation error: ${err.message}`));
  };

  const handleExport = (format) => {
    if (!selectedProjectId) return;
    fetch(`/api/v1/research/projects/${selectedProjectId}/export?format=${format}`)
      .then((res) => res.json())
      .then((data) => {
        const blob = new Blob([typeof data.content === 'object' ? JSON.stringify(data.content, null, 2) : data.content], {
          type: format === 'markdown' ? 'text/markdown' : 'application/json',
        });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${selectedProjectId}_report.${format === 'markdown' ? 'md' : 'json'}`;
        a.click();
      })
      .catch((err) => setFeedbackMsg(`Export failed: ${err.message}`));
  };

  const filteredProjects = projects.filter((p) => {
    if (filterState !== 'ALL' && p.state !== filterState) return false;
    if (filterMaturity !== 'ALL' && p.detector_maturity !== filterMaturity) return false;
    return true;
  });

  const currentProj = selectedProject || projects.find((p) => p.research_id === selectedProjectId);

  // Confusion matrix calculation from latest experiment
  const latestExp = experiments.length > 0 ? experiments[experiments.length - 1] : currentProj?.experiments?.[0];
  const metrics = latestExp?.metrics || {};

  return (
    <div className="space-y-6 text-sm text-text">
      {/* Top Header & Overview */}
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-border pb-4">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-text">
            Detection Research Framework <span className="text-xs font-semibold px-2 py-0.5 rounded bg-primary/20 text-primary border border-primary/30">Phase 191 • Generation 10</span>
          </h1>
          <p className="text-xs text-text-secondary mt-1">
            Systematic hypothesis testing, empirical test-case validation, observation classification, and detector maturity gating.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => handleExport('markdown')}
            className="px-3 py-1.5 rounded bg-surface border border-border hover:bg-surface-hover text-xs font-medium text-text flex items-center gap-1.5 transition-colors"
          >
            <span>📄</span> Export Report
          </button>
          <button
            onClick={() => handleExport('json')}
            className="px-3 py-1.5 rounded bg-surface border border-border hover:bg-surface-hover text-xs font-medium text-text flex items-center gap-1.5 transition-colors"
          >
            <span>📦</span> Export Snapshot
          </button>
        </div>
      </div>

      {feedbackMsg && (
        <div className="p-3 rounded bg-primary/10 border border-primary/30 text-primary text-xs flex justify-between items-center">
          <span>{feedbackMsg}</span>
          <button onClick={() => setFeedbackMsg('')} className="font-bold text-sm">×</button>
        </div>
      )}

      {/* Navigation Tabs */}
      <div className="flex border-b border-border overflow-x-auto space-x-1">
        {[
          { id: 'projects', label: 'Research Projects' },
          { id: 'detail', label: 'Hypothesis & Threat Model' },
          { id: 'test_cases', label: 'Test Case Manager' },
          { id: 'experiments', label: 'Experiment Runner & Matrix' },
          { id: 'observations', label: 'Observations' },
          { id: 'validation', label: 'Maturity Gating' },
          { id: 'graph', label: 'Research Graph' },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`px-3 py-2 text-xs font-medium border-b-2 whitespace-nowrap transition-colors ${
              activeTab === tab.id
                ? 'border-primary text-primary font-semibold'
                : 'border-transparent text-text-secondary hover:text-text'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* TAB 1: PROJECTS LIST & CREATION */}
      {activeTab === 'projects' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 space-y-4">
            {/* Filters */}
            <div className="flex flex-wrap items-center justify-between gap-3 p-3 bg-surface rounded border border-border">
              <div className="flex items-center gap-2">
                <span className="text-xs text-text-secondary font-medium">State:</span>
                <select
                  value={filterState}
                  onChange={(e) => setFilterState(e.target.value)}
                  className="bg-background border border-border rounded px-2 py-1 text-xs text-text focus:outline-none"
                >
                  <option value="ALL">All States</option>
                  <option value="DRAFT">DRAFT</option>
                  <option value="HYPOTHESIS_DEFINED">HYPOTHESIS_DEFINED</option>
                  <option value="DESIGNED">DESIGNED</option>
                  <option value="READY">READY</option>
                  <option value="EXPERIMENTING">EXPERIMENTING</option>
                  <option value="ANALYZING">ANALYZING</option>
                  <option value="CONCLUDED">CONCLUDED</option>
                  <option value="ARCHIVED">ARCHIVED</option>
                </select>
              </div>

              <div className="flex items-center gap-2">
                <span className="text-xs text-text-secondary font-medium">Maturity:</span>
                <select
                  value={filterMaturity}
                  onChange={(e) => setFilterMaturity(e.target.value)}
                  className="bg-background border border-border rounded px-2 py-1 text-xs text-text focus:outline-none"
                >
                  <option value="ALL">All Tiers</option>
                  <option value="IDEA">IDEA</option>
                  <option value="EXPERIMENTAL">EXPERIMENTAL</option>
                  <option value="PROTOTYPE">PROTOTYPE</option>
                  <option value="VALIDATING">VALIDATING</option>
                  <option value="VALIDATED">VALIDATED</option>
                  <option value="STABLE">STABLE</option>
                </select>
              </div>

              <button
                onClick={fetchProjects}
                className="text-xs text-text-secondary hover:text-text px-2 py-1 border border-border rounded"
              >
                ↻ Refresh
              </button>
            </div>

            {/* Projects Table */}
            <div className="border border-border rounded overflow-hidden">
              <table className="min-w-full divide-y divide-border text-xs">
                <thead className="bg-surface">
                  <tr>
                    <th className="px-3 py-2 text-left font-medium text-text-secondary">Project</th>
                    <th className="px-3 py-2 text-left font-medium text-text-secondary">Detector</th>
                    <th className="px-3 py-2 text-left font-medium text-text-secondary">State</th>
                    <th className="px-3 py-2 text-left font-medium text-text-secondary">Maturity</th>
                    <th className="px-3 py-2 text-right font-medium text-text-secondary">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border bg-background">
                  {filteredProjects.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="px-4 py-8 text-center text-text-secondary">
                        No detection research projects match selected criteria.
                      </td>
                    </tr>
                  ) : (
                    filteredProjects.map((p) => {
                      const isSelected = p.research_id === selectedProjectId;
                      return (
                        <tr
                          key={p.research_id}
                          onClick={() => setSelectedProjectId(p.research_id)}
                          className={`cursor-pointer hover:bg-surface-hover transition-colors ${
                            isSelected ? 'bg-primary/10' : ''
                          }`}
                        >
                          <td className="px-3 py-2.5">
                            <div className="font-semibold text-text">{p.title}</div>
                            <div className="text-[11px] text-text-secondary font-mono">
                              {p.research_id} • v{p.version}
                            </div>
                          </td>
                          <td className="px-3 py-2.5 font-mono text-text-secondary">{p.detector_id}</td>
                          <td className="px-3 py-2.5">
                            <span className="px-1.5 py-0.5 rounded text-[10px] font-semibold bg-surface border border-border text-text">
                              {p.state}
                            </span>
                          </td>
                          <td className="px-3 py-2.5">
                            <span className="px-1.5 py-0.5 rounded text-[10px] font-semibold bg-green-500/10 border border-green-500/30 text-green-400">
                              {p.detector_maturity}
                            </span>
                          </td>
                          <td className="px-3 py-2.5 text-right">
                            <button
                              onClick={(e) => {
                                e.stopPropagation();
                                setSelectedProjectId(p.research_id);
                                setActiveTab('detail');
                              }}
                              className="text-xs text-primary hover:underline font-medium"
                            >
                              Inspect →
                            </button>
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>
          </div>

          {/* Create & Instantiate Templates Panel */}
          <div className="space-y-6">
            <div className="p-4 bg-surface rounded border border-border space-y-3">
              <h2 className="text-xs font-bold text-text uppercase tracking-wider">Fast Template Instantiate</h2>
              <p className="text-xs text-text-secondary">
                Pre-configured hypothesis, threat model, and standard test cases.
              </p>
              <div className="space-y-2">
                <label className="text-xs text-text-secondary block">Select Template</label>
                <select
                  value={selectedTemplate}
                  onChange={(e) => setSelectedTemplate(e.target.value)}
                  className="w-full bg-background border border-border rounded px-2.5 py-1.5 text-xs text-text focus:outline-none"
                >
                  {templates.map((t) => (
                    <option key={t} value={t}>{t}</option>
                  ))}
                </select>

                <label className="text-xs text-text-secondary block mt-2">Target Detector ID</label>
                <input
                  type="text"
                  value={newDetectorId}
                  onChange={(e) => setNewDetectorId(e.target.value)}
                  placeholder="e.g. sqli_error_detector"
                  className="w-full bg-background border border-border rounded px-2.5 py-1.5 text-xs text-text focus:outline-none font-mono"
                />

                <button
                  type="button"
                  onClick={handleInstantiateTemplate}
                  className="w-full mt-3 py-2 rounded bg-primary text-black font-semibold text-xs hover:bg-primary-hover transition-colors"
                >
                  ⚡ Instantiate Template
                </button>
              </div>
            </div>

            <form onSubmit={handleCreateProject} className="p-4 bg-surface rounded border border-border space-y-3">
              <h2 className="text-xs font-bold text-text uppercase tracking-wider">Custom Research Project</h2>
              <div>
                <label className="text-xs text-text-secondary block mb-1">Title</label>
                <input
                  type="text"
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                  placeholder="e.g. JWT Key Confusion Heuristic Falsification"
                  className="w-full bg-background border border-border rounded px-2.5 py-1.5 text-xs text-text focus:outline-none"
                  required
                />
              </div>
              <div>
                <label className="text-xs text-text-secondary block mb-1">Detector ID</label>
                <input
                  type="text"
                  value={newDetectorId}
                  onChange={(e) => setNewDetectorId(e.target.value)}
                  placeholder="e.g. jwt_verifier"
                  className="w-full bg-background border border-border rounded px-2.5 py-1.5 text-xs text-text focus:outline-none font-mono"
                  required
                />
              </div>
              <div>
                <label className="text-xs text-text-secondary block mb-1">Scientific Objective</label>
                <textarea
                  value={newObjective}
                  onChange={(e) => setNewObjective(e.target.value)}
                  rows={2}
                  placeholder="What question or vulnerability invariant is this testing?"
                  className="w-full bg-background border border-border rounded px-2.5 py-1.5 text-xs text-text focus:outline-none"
                />
              </div>
              <button
                type="submit"
                className="w-full py-1.5 rounded bg-surface border border-border hover:bg-surface-hover text-xs font-semibold text-text transition-colors"
              >
                + Create Research Project
              </button>
            </form>
          </div>
        </div>
      )}

      {/* TAB 2: HYPOTHESIS & THREAT MODEL */}
      {activeTab === 'detail' && (
        <div className="space-y-6">
          {currentProj ? (
            <div className="space-y-6">
              {/* State Transition Action Bar */}
              <div className="p-4 bg-surface rounded border border-border flex flex-wrap items-center justify-between gap-4">
                <div>
                  <span className="text-xs text-text-secondary font-medium">Lifecycle State:</span>
                  <span className="ml-2 px-2 py-0.5 rounded text-xs font-bold bg-primary/20 text-primary border border-primary/30">
                    {currentProj.state}
                  </span>
                  <span className="ml-4 text-xs text-text-secondary font-medium">Maturity:</span>
                  <span className="ml-2 px-2 py-0.5 rounded text-xs font-bold bg-green-500/20 text-green-400 border border-green-500/30">
                    {currentProj.detector_maturity}
                  </span>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-xs text-text-secondary">Transition:</span>
                  {['HYPOTHESIS_DEFINED', 'DESIGNED', 'READY', 'EXPERIMENTING', 'ANALYZING', 'CONCLUDED', 'ARCHIVED'].map((st) => (
                    <button
                      key={st}
                      onClick={() => handleTransitionState(st)}
                      disabled={currentProj.state === st}
                      className={`px-2.5 py-1 rounded text-[11px] font-semibold transition-colors border ${
                        currentProj.state === st
                          ? 'opacity-40 cursor-not-allowed border-border text-text-secondary'
                          : 'bg-surface hover:bg-surface-hover text-text border-border'
                      }`}
                    >
                      → {st}
                    </button>
                  ))}
                </div>
              </div>

              {/* Hypothesis & Threat Model Grid */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="p-4 bg-surface rounded border border-border space-y-4">
                  <h3 className="text-xs font-bold text-text uppercase tracking-wider flex items-center gap-2">
                    <span>🔬</span> Scientific Hypothesis
                  </h3>
                  <div className="p-3 bg-background rounded border border-border font-serif text-sm italic text-text">
                    "{currentProj.hypothesis?.statement || 'No hypothesis defined.'}"
                  </div>
                  <div>
                    <span className="text-xs font-semibold text-text-secondary block mb-1">Falsification Criteria:</span>
                    <div className="p-2.5 bg-background rounded border border-border text-xs text-text">
                      {currentProj.hypothesis?.falsification_criteria || 'None specified.'}
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs text-text-secondary">Validation Status:</span>
                    <span className="px-2 py-0.5 rounded text-[11px] font-bold bg-yellow-500/10 border border-yellow-500/30 text-yellow-400">
                      {currentProj.hypothesis?.status || 'PROPOSED'}
                    </span>
                  </div>
                </div>

                <div className="p-4 bg-surface rounded border border-border space-y-3">
                  <h3 className="text-xs font-bold text-text uppercase tracking-wider flex items-center gap-2">
                    <span>🛡️</span> Threat Model Parameters
                  </h3>
                  <div className="grid grid-cols-2 gap-3 text-xs">
                    <div className="p-2 bg-background rounded border border-border">
                      <span className="text-text-secondary block text-[10px] uppercase">Target Asset</span>
                      <span className="font-semibold text-text">{currentProj.threat_model?.asset}</span>
                    </div>
                    <div className="p-2 bg-background rounded border border-border">
                      <span className="text-text-secondary block text-[10px] uppercase">Threat Actor</span>
                      <span className="font-semibold text-text">{currentProj.threat_model?.actor}</span>
                    </div>
                    <div className="p-2 bg-background rounded border border-border">
                      <span className="text-text-secondary block text-[10px] uppercase">Attack Surface</span>
                      <span className="font-semibold text-text">{currentProj.threat_model?.attack_surface}</span>
                    </div>
                    <div className="p-2 bg-background rounded border border-border">
                      <span className="text-text-secondary block text-[10px] uppercase">Security Property</span>
                      <span className="font-semibold text-text">{currentProj.threat_model?.security_property}</span>
                    </div>
                  </div>
                  <div className="p-2.5 bg-background rounded border border-border text-xs">
                    <span className="text-text-secondary block text-[10px] uppercase">Expected Failure Mode</span>
                    <span className="text-red-400 font-medium">{currentProj.threat_model?.expected_failure_mode}</span>
                  </div>
                </div>
              </div>

              {/* Research Scope & Assumptions */}
              <div className="p-4 bg-surface rounded border border-border space-y-3">
                <h3 className="text-xs font-bold text-text uppercase tracking-wider">Research Scope & Guardrails</h3>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
                  <div>
                    <span className="text-text-secondary block mb-1">Execution Environment</span>
                    <span className="px-2 py-0.5 rounded bg-background border border-border font-mono text-text">
                      {currentProj.scope?.environment || 'LOCAL_LAB'}
                    </span>
                  </div>
                  <div>
                    <span className="text-text-secondary block mb-1">Target References</span>
                    <div className="font-mono text-text">
                      {currentProj.scope?.target_references?.join(', ') || currentTarget}
                    </div>
                  </div>
                  <div>
                    <span className="text-text-secondary block mb-1">Authorization Guardrail</span>
                    <span className="text-text-secondary italic">
                      Strict isolation: Scope declaration never creates authorization.
                    </span>
                  </div>
                </div>
              </div>
            </div>
          ) : (
            <div className="p-8 text-center text-text-secondary">Please select a research project from the list.</div>
          )}
        </div>
      )}

      {/* TAB 3: TEST CASE MANAGER */}
      {activeTab === 'test_cases' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-bold uppercase tracking-wider text-text">
                Test Suite ({testCases.length} Cases)
              </h3>
              <span className="text-xs text-text-secondary">Versioned stimulative stimuli with ground truth</span>
            </div>

            <div className="border border-border rounded overflow-hidden">
              <table className="min-w-full divide-y divide-border text-xs">
                <thead className="bg-surface">
                  <tr>
                    <th className="px-3 py-2 text-left font-medium text-text-secondary">Case ID</th>
                    <th className="px-3 py-2 text-left font-medium text-text-secondary">Type</th>
                    <th className="px-3 py-2 text-left font-medium text-text-secondary">Title</th>
                    <th className="px-3 py-2 text-center font-medium text-text-secondary">Expect Trigger</th>
                    <th className="px-3 py-2 text-left font-medium text-text-secondary">Severity</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border bg-background">
                  {testCases.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="px-4 py-8 text-center text-text-secondary">
                        No test cases defined yet. Use the authoring form to add positive, negative, or edge cases.
                      </td>
                    </tr>
                  ) : (
                    testCases.map((tc) => (
                      <tr key={tc.test_case_id} className="hover:bg-surface-hover">
                        <td className="px-3 py-2.5 font-mono font-bold text-text">
                          {tc.test_case_id} <span className="text-[10px] text-text-secondary">v{tc.version}</span>
                        </td>
                        <td className="px-3 py-2.5">
                          <span className={`px-1.5 py-0.5 rounded text-[10px] font-semibold border ${
                            tc.test_case_type === 'POSITIVE'
                              ? 'bg-blue-500/10 border-blue-500/30 text-blue-400'
                              : tc.test_case_type === 'NEGATIVE'
                              ? 'bg-purple-500/10 border-purple-500/30 text-purple-400'
                              : 'bg-yellow-500/10 border-yellow-500/30 text-yellow-400'
                          }`}>
                            {tc.test_case_type}
                          </span>
                        </td>
                        <td className="px-3 py-2.5 font-medium text-text">{tc.title}</td>
                        <td className="px-3 py-2.5 text-center font-mono">
                          {tc.expected_result?.triggered ? (
                            <span className="text-green-400 font-bold">YES</span>
                          ) : (
                            <span className="text-text-secondary">NO</span>
                          )}
                        </td>
                        <td className="px-3 py-2.5 text-text-secondary">{tc.severity}</td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>

          {/* Test Case Authoring Form */}
          <form onSubmit={handleAddTestCase} className="p-4 bg-surface rounded border border-border space-y-4">
            <h3 className="text-xs font-bold text-text uppercase tracking-wider">Author Test Case</h3>
            <div>
              <label className="text-xs text-text-secondary block mb-1">Type</label>
              <select
                value={tcType}
                onChange={(e) => {
                  setTcType(e.target.value);
                  setTcExpectedTrigger(e.target.value === 'POSITIVE');
                }}
                className="w-full bg-background border border-border rounded px-2.5 py-1.5 text-xs text-text focus:outline-none"
              >
                <option value="POSITIVE">POSITIVE (Should trigger)</option>
                <option value="NEGATIVE">NEGATIVE (Benign, should NOT trigger)</option>
                <option value="EDGE">EDGE (Boundary/encoding case)</option>
                <option value="REGRESSION">REGRESSION (Historical baseline)</option>
                <option value="BOUNDARY">BOUNDARY (Size/type limit)</option>
                <option value="ROBUSTNESS">ROBUSTNESS (Malformed payload)</option>
              </select>
            </div>

            <div>
              <label className="text-xs text-text-secondary block mb-1">Title</label>
              <input
                type="text"
                value={tcTitle}
                onChange={(e) => setTcTitle(e.target.value)}
                placeholder="e.g. Header-based SQLi with quote bypass"
                className="w-full bg-background border border-border rounded px-2.5 py-1.5 text-xs text-text focus:outline-none"
                required
              />
            </div>

            <div className="flex items-center gap-2 pt-2">
              <input
                type="checkbox"
                id="expectTrig"
                checked={tcExpectedTrigger}
                onChange={(e) => setTcExpectedTrigger(e.target.checked)}
                className="rounded border-border"
              />
              <label htmlFor="expectTrig" className="text-xs text-text font-medium">
                Expect Detector to Trigger
              </label>
            </div>

            <button
              type="submit"
              className="w-full py-2 rounded bg-primary text-black font-semibold text-xs hover:bg-primary-hover transition-colors"
            >
              + Add Test Case
            </button>
          </form>
        </div>
      )}

      {/* TAB 4: EXPERIMENTS & CONFUSION MATRIX */}
      {activeTab === 'experiments' && (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-bold uppercase tracking-wider text-text">
              Experiment Execution & Benchmark
            </h3>
            <button
              onClick={handleRunExperiment}
              className="px-3 py-1.5 rounded bg-primary text-black font-semibold text-xs hover:bg-primary-hover flex items-center gap-1.5 transition-colors"
            >
              <span>▶</span> Execute Experiment Run
            </button>
          </div>

          {/* Confusion Matrix & Key Metrics Card */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="p-3 bg-surface rounded border border-border">
              <span className="text-[11px] text-text-secondary uppercase">Precision</span>
              <div className="text-xl font-bold text-green-400 mt-1">
                {(metrics.precision !== undefined ? metrics.precision * 100 : 100).toFixed(1)}%
              </div>
              <span className="text-[10px] text-text-secondary">TP / (TP + FP)</span>
            </div>

            <div className="p-3 bg-surface rounded border border-border">
              <span className="text-[11px] text-text-secondary uppercase">Recall (Sensitivity)</span>
              <div className="text-xl font-bold text-blue-400 mt-1">
                {(metrics.recall !== undefined ? metrics.recall * 100 : 100).toFixed(1)}%
              </div>
              <span className="text-[10px] text-text-secondary">TP / (TP + FN)</span>
            </div>

            <div className="p-3 bg-surface rounded border border-border">
              <span className="text-[11px] text-text-secondary uppercase">F1-Score</span>
              <div className="text-xl font-bold text-primary mt-1">
                {(metrics.f1_score !== undefined ? metrics.f1_score : 1.0).toFixed(4)}
              </div>
              <span className="text-[10px] text-text-secondary">Harmonic Mean</span>
            </div>

            <div className="p-3 bg-surface rounded border border-border">
              <span className="text-[11px] text-text-secondary uppercase">Average Latency</span>
              <div className="text-xl font-bold text-text mt-1">
                {(metrics.average_latency_ms || 1.2).toFixed(1)} ms
              </div>
              <span className="text-[10px] text-text-secondary">Per test case cost</span>
            </div>
          </div>

          {/* 2x2 Confusion Matrix */}
          <div className="p-4 bg-surface rounded border border-border space-y-3">
            <h4 className="text-xs font-bold text-text uppercase tracking-wider">Confusion Matrix</h4>
            <div className="grid grid-cols-2 gap-3 max-w-md">
              <div className="p-3 rounded bg-green-500/10 border border-green-500/30 text-center">
                <span className="text-[11px] text-green-400 font-semibold block">True Positive (TP)</span>
                <span className="text-2xl font-bold text-green-400">{metrics.true_positives || 0}</span>
                <span className="text-[10px] text-text-secondary block mt-1">Correct Trigger</span>
              </div>
              <div className="p-3 rounded bg-red-500/10 border border-red-500/30 text-center">
                <span className="text-[11px] text-red-400 font-semibold block">False Positive (FP)</span>
                <span className="text-2xl font-bold text-red-400">{metrics.false_positives || 0}</span>
                <span className="text-[10px] text-text-secondary block mt-1">Spurious Trigger</span>
              </div>
              <div className="p-3 rounded bg-red-500/10 border border-red-500/30 text-center">
                <span className="text-[11px] text-red-400 font-semibold block">False Negative (FN)</span>
                <span className="text-2xl font-bold text-red-400">{metrics.false_negatives || 0}</span>
                <span className="text-[10px] text-text-secondary block mt-1">Missed Vulnerability</span>
              </div>
              <div className="p-3 rounded bg-blue-500/10 border border-blue-500/30 text-center">
                <span className="text-[11px] text-blue-400 font-semibold block">True Negative (TN)</span>
                <span className="text-2xl font-bold text-blue-400">{metrics.true_negatives || 0}</span>
                <span className="text-[10px] text-text-secondary block mt-1">Correct Benign Rejection</span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* TAB 5: OBSERVATIONS TABLE */}
      {activeTab === 'observations' && (
        <div className="space-y-4">
          <div className="border border-border rounded overflow-hidden">
            <table className="min-w-full divide-y divide-border text-xs">
              <thead className="bg-surface">
                <tr>
                  <th className="px-3 py-2 text-left font-medium text-text-secondary">Observation</th>
                  <th className="px-3 py-2 text-left font-medium text-text-secondary">Case</th>
                  <th className="px-3 py-2 text-center font-medium text-text-secondary">Triggered</th>
                  <th className="px-3 py-2 text-left font-medium text-text-secondary">Classification</th>
                  <th className="px-3 py-2 text-right font-medium text-text-secondary">Confidence</th>
                  <th className="px-3 py-2 text-right font-medium text-text-secondary">Cost</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border bg-background">
                {experiments.flatMap((e) => e.observations).length === 0 ? (
                  <tr>
                    <td colSpan={6} className="px-4 py-8 text-center text-text-secondary">
                      No empirical observations recorded. Run an experiment to collect observations.
                    </td>
                  </tr>
                ) : (
                  experiments
                    .flatMap((e) => e.observations)
                    .map((obs) => (
                      <tr key={obs.observation_id} className="hover:bg-surface-hover">
                        <td className="px-3 py-2.5 font-mono text-text">{obs.observation_id}</td>
                        <td className="px-3 py-2.5 font-mono text-text-secondary">{obs.test_case_id}</td>
                        <td className="px-3 py-2.5 text-center font-mono">
                          {obs.observed_trigger ? (
                            <span className="text-green-400 font-bold">YES</span>
                          ) : (
                            <span className="text-text-secondary">NO</span>
                          )}
                        </td>
                        <td className="px-3 py-2.5">
                          <span
                            className={`px-1.5 py-0.5 rounded text-[10px] font-semibold border ${
                              obs.classification === 'TRUE_POSITIVE' || obs.classification === 'TRUE_NEGATIVE'
                                ? 'bg-green-500/10 border-green-500/30 text-green-400'
                                : 'bg-red-500/10 border-red-500/30 text-red-400'
                            }`}
                          >
                            {obs.classification}
                          </span>
                        </td>
                        <td className="px-3 py-2.5 text-right font-mono text-text">
                          {(obs.observed_confidence || 0).toFixed(2)}
                        </td>
                        <td className="px-3 py-2.5 text-right font-mono text-text-secondary">
                          {(obs.execution_cost_ms || 0).toFixed(1)} ms
                        </td>
                      </tr>
                    ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 6: MATURITY GATING */}
      {activeTab === 'validation' && (
        <div className="space-y-6">
          <div className="p-4 bg-surface rounded border border-border flex items-center justify-between">
            <div>
              <h3 className="text-xs font-bold text-text uppercase tracking-wider">
                Maturity Gate Evaluation
              </h3>
              <p className="text-xs text-text-secondary mt-0.5">
                Evaluates positive/negative cases, zero false-positives rule, and evidence completeness.
              </p>
            </div>
            <button
              onClick={handleEvaluateValidation}
              className="px-3 py-1.5 rounded bg-primary text-black font-semibold text-xs hover:bg-primary-hover transition-colors"
            >
              ⚖️ Run Maturity Audit
            </button>
          </div>

          {validationReport && (
            <div className="p-4 bg-surface rounded border border-border space-y-4">
              <div className="flex items-center gap-3">
                <span className="text-xs text-text-secondary">Validation Result:</span>
                <span
                  className={`px-2.5 py-1 rounded text-xs font-bold border ${
                    validationReport.is_valid
                      ? 'bg-green-500/20 border-green-500/40 text-green-400'
                      : 'bg-red-500/20 border-red-500/40 text-red-400'
                  }`}
                >
                  {validationReport.recommendation}
                </span>
                <span className="text-xs text-text-secondary">
                  Promotion Eligible: {validationReport.promotion_eligible ? 'YES' : 'NO'}
                </span>
              </div>

              <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
                <div className="p-2.5 bg-background rounded border border-border">
                  <span className="text-text-secondary block text-[10px]">Positive Cases</span>
                  <span className="font-bold text-text">{validationReport.positive_cases_tested}</span>
                </div>
                <div className="p-2.5 bg-background rounded border border-border">
                  <span className="text-text-secondary block text-[10px]">Negative Cases</span>
                  <span className="font-bold text-text">{validationReport.negative_cases_tested}</span>
                </div>
                <div className="p-2.5 bg-background rounded border border-border">
                  <span className="text-text-secondary block text-[10px]">False Positives</span>
                  <span className="font-bold text-text">{validationReport.false_positives}</span>
                </div>
                <div className="p-2.5 bg-background rounded border border-border">
                  <span className="text-text-secondary block text-[10px]">Evidence Complete</span>
                  <span className="font-bold text-text">{validationReport.evidence_completeness_pct}%</span>
                </div>
              </div>

              {validationReport.notes?.length > 0 && (
                <div className="space-y-1">
                  <span className="text-xs font-semibold text-text-secondary block">Audit Notes:</span>
                  <ul className="list-disc pl-5 text-xs text-text space-y-0.5">
                    {validationReport.notes.map((n, idx) => (
                      <li key={idx}>{n}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* TAB 7: RESEARCH GRAPH */}
      {activeTab === 'graph' && (
        <div className="p-4 bg-surface rounded border border-border space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-bold text-text uppercase tracking-wider">
              Research Relationship & Lineage Graph
            </h3>
            <span className="text-xs text-text-secondary">Circular dependency protection active</span>
          </div>
          <div className="p-6 bg-background rounded border border-border min-h-[240px] flex flex-col items-center justify-center space-y-4">
            <div className="flex items-center gap-6">
              <div className="p-3 rounded bg-surface border border-primary/40 text-center">
                <span className="text-xs font-bold text-primary block">{selectedProjectId}</span>
                <span className="text-[10px] text-text-secondary">Current Project</span>
              </div>
              <span className="text-text-secondary font-bold">⟶ [VALIDATES] ⟶</span>
              <div className="p-3 rounded bg-surface border border-border text-center">
                <span className="text-xs font-bold text-text block">{currentProj?.detector_id || 'detector'}</span>
                <span className="text-[10px] text-text-secondary">Executable Contract</span>
              </div>
            </div>
            <p className="text-xs text-text-secondary max-w-md text-center">
              Graph tracking ensures reproducible scientific lineage across detector versions, hypotheses, and empirical evidence.
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
