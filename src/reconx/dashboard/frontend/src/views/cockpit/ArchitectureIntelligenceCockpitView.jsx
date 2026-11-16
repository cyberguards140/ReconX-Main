import React, { useState, useEffect } from 'react';
import {
  Layers,
  Shield,
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  GitFork,
  ArrowRight,
  Database,
  Server,
  Lock,
  Unlock,
  RefreshCw,
  FileText,
  Search,
  Filter,
  CheckCircle,
  XCircle,
  HelpCircle,
  Play,
  Download,
  Activity
} from 'lucide-react';

export default function ArchitectureIntelligenceCockpitView() {
  const [activeTab, setActiveTab] = useState('overview');
  const [metrics, setMetrics] = useState(null);
  const [models, setModels] = useState([]);
  const [selectedModelId, setSelectedModelId] = useState('');
  const [components, setComponents] = useState([]);
  const [trustBoundaries, setTrustBoundaries] = useState([]);
  const [dataFlows, setDataFlows] = useState([]);
  const [responsibilities, setResponsibilities] = useState([]);
  const [findings, setFindings] = useState([]);
  const [driftEvents, setDriftEvents] = useState([]);
  const [reportMarkdown, setReportMarkdown] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [labResults, setLabResults] = useState(null);

  // Filters & selection
  const [componentFilter, setComponentFilter] = useState('');
  const [boundaryFilter, setBoundaryFilter] = useState('');
  const [findingSeverityFilter, setFindingSeverityFilter] = useState('');
  const [selectedComponent, setSelectedComponent] = useState(null);
  const [selectedBoundary, setSelectedBoundary] = useState(null);

  // Import form state
  const [importSourceType, setImportSourceType] = useState('horizon_manifest');
  const [importContent, setImportContent] = useState('');
  const [importMessage, setImportMessage] = useState(null);

  useEffect(() => {
    fetchInitialData();
  }, []);

  const fetchInitialData = async () => {
    setLoading(true);
    setError(null);
    try {
      await Promise.all([
        fetchMetrics(),
        fetchModels(),
        fetchComponents(),
        fetchBoundaries(),
        fetchDataFlows(),
        fetchResponsibilities(),
        fetchFindings(),
        fetchDriftEvents(),
      ]);
    } catch (err) {
      setError(err.message || 'Failed to load architecture intelligence data');
    } finally {
      setLoading(false);
    }
  };

  const fetchMetrics = async () => {
    try {
      const res = await fetch('/api/v1/architecture/metrics');
      if (res.ok) {
        const data = await res.json();
        setMetrics(data);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchModels = async () => {
    try {
      const res = await fetch('/api/v1/architecture/models');
      if (res.ok) {
        const data = await res.json();
        setModels(data);
        if (data.length > 0 && !selectedModelId) {
          setSelectedModelId(data[0].id);
        }
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchComponents = async () => {
    try {
      const res = await fetch('/api/v1/architecture/components');
      if (res.ok) {
        const data = await res.json();
        setComponents(data);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchBoundaries = async () => {
    try {
      const res = await fetch('/api/v1/architecture/trust-boundaries');
      if (res.ok) {
        const data = await res.json();
        setTrustBoundaries(data);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchDataFlows = async () => {
    try {
      const res = await fetch('/api/v1/architecture/data-flows');
      if (res.ok) {
        const data = await res.json();
        setDataFlows(data);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchResponsibilities = async () => {
    try {
      const res = await fetch('/api/v1/architecture/responsibilities');
      if (res.ok) {
        const data = await res.json();
        setResponsibilities(data);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchFindings = async () => {
    try {
      const res = await fetch('/api/v1/architecture/findings');
      if (res.ok) {
        const data = await res.json();
        setFindings(data);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchDriftEvents = async () => {
    try {
      const res = await fetch('/api/v1/architecture/drift');
      if (res.ok) {
        const data = await res.json();
        setDriftEvents(data);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchReport = async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/v1/architecture/report');
      if (res.ok) {
        const text = await res.text();
        setReportMarkdown(text);
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleEvaluateRules = async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/v1/architecture/evaluate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ model_id: selectedModelId || 'default' }),
      });
      if (res.ok) {
        const data = await res.json();
        setFindings(data);
        await fetchMetrics();
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleRunLabScenarios = async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/v1/architecture/lab/run-scenarios', {
        method: 'POST',
      });
      if (res.ok) {
        const data = await res.json();
        setLabResults(data);
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleImportManifest = async (e) => {
    e.preventDefault();
    if (!importContent.trim()) {
      alert('Manifest content cannot be empty');
      return;
    }
    setLoading(true);
    setImportMessage(null);
    try {
      const res = await fetch('/api/v1/architecture/models/import', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          source_type: importSourceType,
          content: importContent,
          name: 'Imported Model',
        }),
      });
      if (res.ok) {
        const imported = await res.json();
        setImportMessage(`Model '${imported.name || imported.id}' successfully imported!`);
        setImportContent('');
        await fetchInitialData();
      } else {
        const errJson = await res.json();
        setImportMessage(`Import error: ${errJson.detail || 'Failed to import'}`);
      }
    } catch (e) {
      setImportMessage(`Import exception: ${e.message}`);
    } finally {
      setLoading(false);
    }
  };

  const exportWorkbenchJSON = () => {
    window.open('/api/v1/architecture/workbench/export', '_blank');
  };

  // Filtered lists
  const filteredComponents = components.filter(c => {
    if (!componentFilter) return true;
    const q = componentFilter.toLowerCase();
    return c.name.toLowerCase().includes(q) || c.type.toLowerCase().includes(q) || c.id.toLowerCase().includes(q);
  });

  const filteredBoundaries = trustBoundaries.filter(b => {
    if (!boundaryFilter) return true;
    const q = boundaryFilter.toLowerCase();
    return b.name.toLowerCase().includes(q) || b.boundary_type.toLowerCase().includes(q);
  });

  const filteredFindings = findings.filter(f => {
    if (!findingSeverityFilter) return true;
    return f.severity === findingSeverityFilter;
  });

  return (
    <div style={{ padding: '24px', color: '#e2e8f0', background: '#0f172a', minHeight: '100vh', fontFamily: 'Inter, system-ui, sans-serif' }}>
      {/* Top Banner */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px', borderBottom: '1px solid #1e293b', paddingBottom: '16px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <Layers size={28} color="#38bdf8" />
            <h1 style={{ fontSize: '24px', fontWeight: '700', color: '#f8fafc', margin: 0 }}>
              Security Architecture & Trust-Boundary Intelligence
            </h1>
            <span style={{ background: '#0369a1', color: '#e0f2fe', padding: '2px 8px', borderRadius: '4px', fontSize: '11px', fontWeight: '600' }}>
              Phase 274
            </span>
          </div>
          <p style={{ margin: '6px 0 0 0', color: '#94a3b8', fontSize: '13px' }}>
            Evidence-backed trust-boundary modeling, data flow validation, systemic weakness correlation & drift analysis
          </p>
        </div>
        <div style={{ display: 'flex', gap: '10px' }}>
          <button
            onClick={fetchInitialData}
            style={{ display: 'flex', alignItems: 'center', gap: '6px', background: '#1e293b', border: '1px solid #334155', color: '#f1f5f9', padding: '8px 14px', borderRadius: '6px', cursor: 'pointer', fontSize: '12px' }}
          >
            <RefreshCw size={14} /> Refresh
          </button>
          <button
            onClick={handleEvaluateRules}
            style={{ display: 'flex', alignItems: 'center', gap: '6px', background: '#2563eb', border: 'none', color: '#ffffff', padding: '8px 14px', borderRadius: '6px', cursor: 'pointer', fontSize: '12px', fontWeight: '600' }}
          >
            <Play size={14} /> Evaluate Rules
          </button>
          <button
            onClick={exportWorkbenchJSON}
            style={{ display: 'flex', alignItems: 'center', gap: '6px', background: '#0f766e', border: 'none', color: '#ffffff', padding: '8px 14px', borderRadius: '6px', cursor: 'pointer', fontSize: '12px', fontWeight: '600' }}
          >
            <Download size={14} /> Export Workbench
          </button>
        </div>
      </div>

      {error && (
        <div style={{ background: '#451a1a', border: '1px solid #b91c1c', color: '#fecaca', padding: '12px', borderRadius: '6px', marginBottom: '16px', fontSize: '13px' }}>
          {error}
        </div>
      )}

      {/* Navigation Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid #1e293b', marginBottom: '24px' }}>
        {[
          { id: 'overview', label: 'Overview', icon: Activity },
          { id: 'components', label: 'Component Inventory', icon: Server, badge: components.length },
          { id: 'boundaries', label: 'Trust Boundaries', icon: Shield, badge: trustBoundaries.length },
          { id: 'flows', label: 'Data Flows', icon: ArrowRight, badge: dataFlows.length },
          { id: 'findings', label: 'Architecture Findings', icon: ShieldAlert, badge: findings.length },
          { id: 'drift', label: 'Drift & Comparison', icon: GitFork, badge: driftEvents.length },
          { id: 'import', label: 'Import Manifest', icon: FileText },
          { id: 'lab', label: 'Architecture Lab', icon: CheckCircle },
          { id: 'reports', label: 'Executive Report', icon: FileText },
        ].map(tab => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => {
                setActiveTab(tab.id);
                if (tab.id === 'reports') fetchReport();
              }}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '10px 16px',
                background: isActive ? '#1e293b' : 'transparent',
                border: 'none',
                borderBottom: isActive ? '2px solid #38bdf8' : '2px solid transparent',
                color: isActive ? '#f8fafc' : '#94a3b8',
                fontWeight: isActive ? '600' : '400',
                cursor: 'pointer',
                fontSize: '13px',
                borderRadius: '6px 6px 0 0',
              }}
            >
              <Icon size={16} color={isActive ? '#38bdf8' : '#94a3b8'} />
              {tab.label}
              {tab.badge !== undefined && tab.badge > 0 && (
                <span style={{ background: '#334155', color: '#e2e8f0', padding: '1px 6px', borderRadius: '10px', fontSize: '10px' }}>
                  {tab.badge}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* 1. OVERVIEW WORKSPACE */}
      {activeTab === 'overview' && (
        <div>
          {/* Key Metric Tiles */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px', marginBottom: '24px' }}>
            <div style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
              <div style={{ color: '#94a3b8', fontSize: '12px', textTransform: 'uppercase', marginBottom: '6px' }}>Components</div>
              <div style={{ fontSize: '24px', fontWeight: '700', color: '#38bdf8' }}>{metrics?.total_components || components.length}</div>
              <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Services, DBs, gateways & buckets</div>
            </div>
            <div style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
              <div style={{ color: '#94a3b8', fontSize: '12px', textTransform: 'uppercase', marginBottom: '6px' }}>Trust Boundaries</div>
              <div style={{ fontSize: '24px', fontWeight: '700', color: '#10b981' }}>{metrics?.total_boundaries || trustBoundaries.length}</div>
              <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Enforced perimeter demarcations</div>
            </div>
            <div style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
              <div style={{ color: '#94a3b8', fontSize: '12px', textTransform: 'uppercase', marginBottom: '6px' }}>Data Flows</div>
              <div style={{ fontSize: '24px', fontWeight: '700', color: '#a855f7' }}>{metrics?.total_data_flows || dataFlows.length}</div>
              <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Inter-component communications</div>
            </div>
            <div style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
              <div style={{ color: '#94a3b8', fontSize: '12px', textTransform: 'uppercase', marginBottom: '6px' }}>Architecture Findings</div>
              <div style={{ fontSize: '24px', fontWeight: '700', color: findings.length > 0 ? '#f43f5e' : '#10b981' }}>{findings.length}</div>
              <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Systemic weaknesses & policy violations</div>
            </div>
            <div style={{ background: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
              <div style={{ color: '#94a3b8', fontSize: '12px', textTransform: 'uppercase', marginBottom: '6px' }}>Drift Events</div>
              <div style={{ fontSize: '24px', fontWeight: '700', color: '#f59e0b' }}>{driftEvents.length}</div>
              <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Structural version differentials</div>
            </div>
          </div>

          {/* Safety Invariant Notice */}
          <div style={{ background: '#1e293b', border: '1px solid #0284c7', borderRadius: '8px', padding: '16px', marginBottom: '24px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
              <ShieldCheck size={18} color="#38bdf8" />
              <h3 style={{ margin: 0, fontSize: '14px', fontWeight: '600', color: '#e0f2fe' }}>
                HZN-274-SAFE Invariant Enforcement
              </h3>
            </div>
            <p style={{ margin: 0, fontSize: '12px', color: '#94a3b8', lineHeight: 1.5 }}>
              • <strong>Declared ≠ Enforced</strong>: A trust boundary marked <code>DECLARED</code> is never assumed safe without live telemetry observations.<br />
              • <strong>Missing Evidence = Unknown</strong>: Unobserved controls produce explicit uncertainty, preventing false security illusions.<br />
              • <strong>Cross-Phase Correlation</strong>: Architectural findings link with Phase 272 assurance controls and Phase 273 candidate attack paths without double-counting risk.
            </p>
          </div>

          {/* Top High-Severity Findings */}
          <div style={{ background: '#1e293b', borderRadius: '8px', border: '1px solid #334155', padding: '16px', marginBottom: '24px' }}>
            <h3 style={{ margin: '0 0 16px 0', fontSize: '15px', color: '#f8fafc', fontWeight: '600' }}>
              High-Risk Architectural Weaknesses
            </h3>
            {findings.filter(f => f.severity === 'CRITICAL' || f.severity === 'HIGH').length === 0 ? (
              <div style={{ color: '#64748b', fontSize: '13px', textAlign: 'center', padding: '24px' }}>
                No critical or high architectural weaknesses detected.
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {findings.filter(f => f.severity === 'CRITICAL' || f.severity === 'HIGH').slice(0, 5).map(f => (
                  <div key={f.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: '#0f172a', padding: '12px', borderRadius: '6px', borderLeft: f.severity === 'CRITICAL' ? '4px solid #ef4444' : '4px solid #f97316' }}>
                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <span style={{ fontSize: '11px', fontWeight: '700', color: f.severity === 'CRITICAL' ? '#f87171' : '#fb923c' }}>
                          [{f.rule_id}]
                        </span>
                        <span style={{ fontSize: '13px', fontWeight: '600', color: '#f1f5f9' }}>{f.title}</span>
                      </div>
                      <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '4px' }}>{f.description}</div>
                    </div>
                    <span style={{ background: '#334155', color: '#cbd5e1', padding: '3px 8px', borderRadius: '4px', fontSize: '11px' }}>
                      {f.severity}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* 2. COMPONENT INVENTORY WORKSPACE */}
      {activeTab === 'components' && (
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div style={{ position: 'relative', width: '320px' }}>
              <Search size={14} style={{ position: 'absolute', left: '10px', top: '10px', color: '#64748b' }} />
              <input
                type="text"
                placeholder="Filter components by name, type, ID..."
                value={componentFilter}
                onChange={e => setComponentFilter(e.target.value)}
                style={{ width: '100%', padding: '8px 10px 8px 32px', background: '#1e293b', border: '1px solid #334155', color: '#f8fafc', borderRadius: '6px', fontSize: '12px', outline: 'none' }}
              />
            </div>
            <div style={{ color: '#94a3b8', fontSize: '12px' }}>
              Showing {filteredComponents.length} of {components.length} components
            </div>
          </div>

          <div style={{ background: '#1e293b', borderRadius: '8px', border: '1px solid #334155', overflow: 'hidden' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '12px' }}>
              <thead style={{ background: '#0f172a', color: '#94a3b8', textTransform: 'uppercase', fontSize: '11px' }}>
                <tr>
                  <th style={{ padding: '12px' }}>ID / Name</th>
                  <th style={{ padding: '12px' }}>Type</th>
                  <th style={{ padding: '12px' }}>Exposure</th>
                  <th style={{ padding: '12px' }}>Sensitivity</th>
                  <th style={{ padding: '12px' }}>Evidence</th>
                  <th style={{ padding: '12px' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {filteredComponents.map(c => (
                  <tr key={c.id} style={{ borderBottom: '1px solid #334155' }}>
                    <td style={{ padding: '12px' }}>
                      <div style={{ fontWeight: '600', color: '#f8fafc' }}>{c.name}</div>
                      <div style={{ color: '#64748b', fontSize: '11px' }}>{c.id}</div>
                    </td>
                    <td style={{ padding: '12px' }}>
                      <span style={{ background: '#0284c7', color: '#e0f2fe', padding: '2px 6px', borderRadius: '4px', fontSize: '10px' }}>
                        {c.type}
                      </span>
                    </td>
                    <td style={{ padding: '12px', color: c.exposure === 'PUBLIC_INTERNET' ? '#f87171' : '#94a3b8' }}>
                      {c.exposure}
                    </td>
                    <td style={{ padding: '12px' }}>
                      <span style={{ color: c.sensitivity === 'RESTRICTED_PII' || c.sensitivity === 'HIGH_VALUE_CREDENTIALS' ? '#fb923c' : '#94a3b8' }}>
                        {c.sensitivity}
                      </span>
                    </td>
                    <td style={{ padding: '12px' }}>
                      <span style={{ background: c.evidence_status === 'OBSERVED' ? '#065f46' : '#334155', color: c.evidence_status === 'OBSERVED' ? '#34d399' : '#cbd5e1', padding: '2px 6px', borderRadius: '4px', fontSize: '10px' }}>
                        {c.evidence_status}
                      </span>
                    </td>
                    <td style={{ padding: '12px' }}>
                      <button
                        onClick={() => setSelectedComponent(c)}
                        style={{ background: '#334155', border: 'none', color: '#f8fafc', padding: '4px 8px', borderRadius: '4px', cursor: 'pointer', fontSize: '11px' }}
                      >
                        Inspect
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Component Details Modal */}
          {selectedComponent && (
            <div style={{ position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, background: 'rgba(0,0,0,0.7)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000 }}>
              <div style={{ background: '#1e293b', padding: '24px', borderRadius: '8px', border: '1px solid #475569', maxWidth: '600px', width: '90%', color: '#e2e8f0' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
                  <h3 style={{ margin: 0, fontSize: '16px', color: '#f8fafc' }}>Component Details: {selectedComponent.name}</h3>
                  <button onClick={() => setSelectedComponent(null)} style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer', fontSize: '16px' }}>✕</button>
                </div>
                <div style={{ fontSize: '13px', lineHeight: 1.6 }}>
                  <div><strong>ID:</strong> {selectedComponent.id}</div>
                  <div><strong>Type:</strong> {selectedComponent.type}</div>
                  <div><strong>Exposure:</strong> {selectedComponent.exposure}</div>
                  <div><strong>Sensitivity:</strong> {selectedComponent.sensitivity}</div>
                  <div><strong>Evidence Status:</strong> {selectedComponent.evidence_status}</div>
                  <div><strong>Hosting:</strong> {selectedComponent.hosting_environment || 'N/A'}</div>
                  <div style={{ marginTop: '12px' }}>
                    <strong>Technologies:</strong>
                    <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap', marginTop: '4px' }}>
                      {selectedComponent.technologies?.map(t => (
                        <span key={t} style={{ background: '#334155', padding: '2px 6px', borderRadius: '4px', fontSize: '11px' }}>{t}</span>
                      )) || 'None recorded'}
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* 3. TRUST BOUNDARIES WORKSPACE */}
      {activeTab === 'boundaries' && (
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div style={{ position: 'relative', width: '320px' }}>
              <Search size={14} style={{ position: 'absolute', left: '10px', top: '10px', color: '#64748b' }} />
              <input
                type="text"
                placeholder="Filter boundaries by name or type..."
                value={boundaryFilter}
                onChange={e => setBoundaryFilter(e.target.value)}
                style={{ width: '100%', padding: '8px 10px 8px 32px', background: '#1e293b', border: '1px solid #334155', color: '#f8fafc', borderRadius: '6px', fontSize: '12px', outline: 'none' }}
              />
            </div>
            <div style={{ color: '#94a3b8', fontSize: '12px' }}>
              {trustBoundaries.length} Trust Boundaries Demarcated
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(360px, 1fr))', gap: '16px' }}>
            {filteredBoundaries.map(b => (
              <div key={b.id} style={{ background: '#1e293b', borderRadius: '8px', border: '1px solid #334155', padding: '16px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                  <div>
                    <h4 style={{ margin: 0, fontSize: '14px', color: '#f8fafc' }}>{b.name}</h4>
                    <span style={{ fontSize: '11px', color: '#64748b' }}>{b.id}</span>
                  </div>
                  <span style={{
                    padding: '2px 8px',
                    borderRadius: '4px',
                    fontSize: '10px',
                    fontWeight: '600',
                    background: b.validation_status === 'TESTED_VERIFIED' ? '#065f46' : b.validation_status === 'UNVERIFIED_ASSUMPTION' ? '#854d0e' : '#1e293b',
                    color: b.validation_status === 'TESTED_VERIFIED' ? '#34d399' : b.validation_status === 'UNVERIFIED_ASSUMPTION' ? '#fde047' : '#94a3b8',
                  }}>
                    {b.validation_status}
                  </span>
                </div>
                <div style={{ fontSize: '12px', color: '#cbd5e1', marginBottom: '8px' }}>
                  {b.description || 'No description provided'}
                </div>
                <div style={{ fontSize: '11px', color: '#94a3b8', display: 'flex', flexDirection: 'column', gap: '4px', borderTop: '1px solid #334155', paddingTop: '8px' }}>
                  <div><strong>Category:</strong> {b.boundary_type}</div>
                  <div><strong>From Trust Level:</strong> {b.higher_trust_side} ↔ {b.lower_trust_side}</div>
                  <div><strong>Required Controls:</strong> {b.required_security_controls?.join(', ') || 'None'}</div>
                  <div><strong>Supporting Evidence:</strong> {b.supporting_evidence_refs?.length || 0} observations</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 4. DATA FLOWS WORKSPACE */}
      {activeTab === 'flows' && (
        <div>
          <div style={{ background: '#1e293b', borderRadius: '8px', border: '1px solid #334155', overflow: 'hidden' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '12px' }}>
              <thead style={{ background: '#0f172a', color: '#94a3b8', textTransform: 'uppercase', fontSize: '11px' }}>
                <tr>
                  <th style={{ padding: '12px' }}>Source → Destination</th>
                  <th style={{ padding: '12px' }}>Protocol</th>
                  <th style={{ padding: '12px' }}>Encryption</th>
                  <th style={{ padding: '12px' }}>Authentication</th>
                  <th style={{ padding: '12px' }}>Data Classification</th>
                  <th style={{ padding: '12px' }}>Status</th>
                </tr>
              </thead>
              <tbody>
                {dataFlows.map(f => (
                  <tr key={f.id} style={{ borderBottom: '1px solid #334155' }}>
                    <td style={{ padding: '12px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                        <span style={{ fontWeight: '600', color: '#38bdf8' }}>{f.source_component_id}</span>
                        <ArrowRight size={12} color="#64748b" />
                        <span style={{ fontWeight: '600', color: '#10b981' }}>{f.target_component_id}</span>
                      </div>
                      <div style={{ fontSize: '10px', color: '#64748b' }}>{f.id}</div>
                    </td>
                    <td style={{ padding: '12px' }}>{f.protocol || 'HTTP/REST'}</td>
                    <td style={{ padding: '12px' }}>
                      <span style={{ display: 'flex', alignItems: 'center', gap: '4px', color: f.is_encrypted ? '#34d399' : '#f87171' }}>
                        {f.is_encrypted ? <Lock size={12} /> : <Unlock size={12} />}
                        {f.is_encrypted ? (f.encryption_details?.protocol || 'TLS') : 'PLAINTEXT'}
                      </span>
                    </td>
                    <td style={{ padding: '12px' }}>{f.auth_mechanism || 'NONE'}</td>
                    <td style={{ padding: '12px' }}>
                      <span style={{ color: f.data_classification === 'RESTRICTED_PII' || f.data_classification === 'CONFIDENTIAL' ? '#fb923c' : '#94a3b8' }}>
                        {f.data_classification || 'INTERNAL'}
                      </span>
                    </td>
                    <td style={{ padding: '12px' }}>
                      <span style={{ background: f.evidence_status === 'OBSERVED' ? '#065f46' : '#334155', color: f.evidence_status === 'OBSERVED' ? '#34d399' : '#cbd5e1', padding: '2px 6px', borderRadius: '4px', fontSize: '10px' }}>
                        {f.evidence_status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* 5. ARCHITECTURE FINDINGS WORKSPACE */}
      {activeTab === 'findings' && (
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div style={{ display: 'flex', gap: '8px' }}>
              {['', 'CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].map(sev => (
                <button
                  key={sev}
                  onClick={() => setFindingSeverityFilter(sev)}
                  style={{
                    padding: '6px 12px',
                    borderRadius: '4px',
                    border: '1px solid #334155',
                    background: findingSeverityFilter === sev ? '#0284c7' : '#1e293b',
                    color: '#f8fafc',
                    cursor: 'pointer',
                    fontSize: '11px',
                  }}
                >
                  {sev || 'All Severities'}
                </button>
              ))}
            </div>
            <div style={{ color: '#94a3b8', fontSize: '12px' }}>
              {filteredFindings.length} findings
            </div>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {filteredFindings.map(f => (
              <div key={f.id} style={{ background: '#1e293b', borderRadius: '8px', border: '1px solid #334155', padding: '16px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <span style={{
                      padding: '2px 8px',
                      borderRadius: '4px',
                      fontSize: '10px',
                      fontWeight: '700',
                      background: f.severity === 'CRITICAL' ? '#ef4444' : f.severity === 'HIGH' ? '#f97316' : f.severity === 'MEDIUM' ? '#eab308' : '#3b82f6',
                      color: '#ffffff',
                    }}>
                      {f.severity}
                    </span>
                    <span style={{ fontSize: '14px', fontWeight: '600', color: '#f8fafc' }}>{f.title}</span>
                  </div>
                  <span style={{ fontSize: '11px', color: '#64748b' }}>{f.rule_id}</span>
                </div>
                <div style={{ fontSize: '12px', color: '#cbd5e1', marginBottom: '8px', lineHeight: 1.5 }}>
                  {f.description}
                </div>
                <div style={{ background: '#0f172a', padding: '10px', borderRadius: '6px', fontSize: '11px', color: '#94a3b8', marginBottom: '8px' }}>
                  <strong>Remediation Guidance:</strong> {f.remediation_guidance || 'Audit and apply verified enforcement controls.'}
                </div>
                {f.mitigating_controls && f.mitigating_controls.length > 0 && (
                  <div style={{ fontSize: '11px', color: '#38bdf8' }}>
                    <strong>Associated Controls:</strong> {f.mitigating_controls.join(', ')}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 6. DRIFT & COMPARISON WORKSPACE */}
      {activeTab === 'drift' && (
        <div>
          <div style={{ background: '#1e293b', borderRadius: '8px', border: '1px solid #334155', padding: '16px', marginBottom: '24px' }}>
            <h3 style={{ margin: '0 0 8px 0', fontSize: '14px', color: '#f8fafc' }}>
              Architecture Drift Intelligence & Historical Changes
            </h3>
            <p style={{ margin: 0, fontSize: '12px', color: '#94a3b8' }}>
              Evaluates differences between architecture model baselines, discovering boundary regressions, unannounced new components, or lost encryption.
            </p>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {driftEvents.length === 0 ? (
              <div style={{ color: '#64748b', fontSize: '13px', textAlign: 'center', padding: '24px' }}>
                No architecture drift recorded yet. Compare two model versions to generate drift events.
              </div>
            ) : (
              driftEvents.map(e => (
                <div key={e.id} style={{ background: '#1e293b', borderRadius: '8px', border: '1px solid #334155', padding: '16px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span style={{ background: '#d97706', color: '#ffffff', padding: '2px 6px', borderRadius: '4px', fontSize: '10px', fontWeight: '700' }}>
                        {e.change_type}
                      </span>
                      <span style={{ fontSize: '13px', fontWeight: '600', color: '#f8fafc' }}>{e.entity_type}: {e.entity_id}</span>
                    </div>
                    <span style={{ fontSize: '11px', color: '#64748b' }}>{new Date(e.timestamp).toLocaleString()}</span>
                  </div>
                  <div style={{ fontSize: '12px', color: '#cbd5e1', marginBottom: '6px' }}>{e.description}</div>
                  {e.impacted_controls && e.impacted_controls.length > 0 && (
                    <div style={{ fontSize: '11px', color: '#f87171' }}>
                      <strong>Impacted Phase 272 Controls:</strong> {e.impacted_controls.join(', ')}
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* 7. IMPORT MANIFEST WORKSPACE */}
      {activeTab === 'import' && (
        <div style={{ maxWidth: '800px' }}>
          <form onSubmit={handleImportManifest} style={{ background: '#1e293b', padding: '24px', borderRadius: '8px', border: '1px solid #334155' }}>
            <h3 style={{ margin: '0 0 16px 0', fontSize: '16px', color: '#f8fafc' }}>Import Architecture Manifest</h3>
            <div style={{ marginBottom: '16px' }}>
              <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '6px' }}>Source Format</label>
              <select
                value={importSourceType}
                onChange={e => setImportSourceType(e.target.value)}
                style={{ width: '100%', padding: '8px', background: '#0f172a', border: '1px solid #334155', color: '#f8fafc', borderRadius: '6px', fontSize: '12px' }}
              >
                <option value="horizon_manifest">Horizon Architecture Manifest (YAML / JSON)</option>
                <option value="openapi">OpenAPI 3.x Specification</option>
                <option value="kubernetes">Kubernetes Manifests</option>
                <option value="docker_compose">Docker Compose Configuration</option>
              </select>
            </div>
            <div style={{ marginBottom: '16px' }}>
              <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '6px' }}>Manifest Content</label>
              <textarea
                rows={12}
                value={importContent}
                onChange={e => setImportContent(e.target.value)}
                placeholder="Paste YAML or JSON definition here..."
                style={{ width: '100%', padding: '12px', background: '#0f172a', border: '1px solid #334155', color: '#f8fafc', borderRadius: '6px', fontSize: '12px', fontFamily: 'monospace', outline: 'none' }}
              />
            </div>
            <button
              type="submit"
              disabled={loading}
              style={{ background: '#2563eb', border: 'none', color: '#ffffff', padding: '10px 20px', borderRadius: '6px', cursor: 'pointer', fontSize: '13px', fontWeight: '600' }}
            >
              {loading ? 'Importing...' : 'Import & Model System'}
            </button>
            {importMessage && (
              <div style={{ marginTop: '16px', padding: '12px', background: '#0f172a', borderRadius: '6px', fontSize: '12px', color: '#38bdf8' }}>
                {importMessage}
              </div>
            )}
          </form>
        </div>
      )}

      {/* 8. ARCHITECTURE LAB WORKSPACE */}
      {activeTab === 'lab' && (
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div>
              <h3 style={{ margin: 0, fontSize: '15px', color: '#f8fafc' }}>Phase 274 ArchitectureLab Synthetic Invariant Suite</h3>
              <p style={{ margin: '4px 0 0 0', color: '#94a3b8', fontSize: '12px' }}>
                Runs the 10 core deterministic safety invariant scenarios directly in the environment.
              </p>
            </div>
            <button
              onClick={handleRunLabScenarios}
              style={{ display: 'flex', alignItems: 'center', gap: '6px', background: '#059669', border: 'none', color: '#ffffff', padding: '8px 16px', borderRadius: '6px', cursor: 'pointer', fontSize: '12px', fontWeight: '600' }}
            >
              <Play size={14} /> Run All Scenarios
            </button>
          </div>

          {labResults && (
            <div style={{ background: '#1e293b', borderRadius: '8px', border: '1px solid #334155', padding: '16px' }}>
              <div style={{ fontSize: '13px', fontWeight: '600', color: labResults.status === 'ALL_PASSED' ? '#34d399' : '#f87171', marginBottom: '12px' }}>
                Status: {labResults.status} ({labResults.passed}/{labResults.total} scenarios passed)
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {labResults.results?.map(r => (
                  <div key={r.scenario} style={{ display: 'flex', justifyContent: 'space-between', background: '#0f172a', padding: '10px', borderRadius: '6px' }}>
                    <span style={{ fontSize: '12px', color: '#f1f5f9' }}>{r.scenario}</span>
                    <span style={{ fontSize: '12px', color: r.status === 'PASS' ? '#34d399' : '#f87171', fontWeight: '700' }}>{r.status}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* 9. EXECUTIVE REPORT WORKSPACE */}
      {activeTab === 'reports' && (
        <div>
          <div style={{ background: '#1e293b', borderRadius: '8px', border: '1px solid #334155', padding: '24px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <h3 style={{ margin: 0, fontSize: '16px', color: '#f8fafc' }}>Security Architecture Intelligence Report</h3>
              <button
                onClick={fetchReport}
                style={{ background: '#334155', border: 'none', color: '#f8fafc', padding: '6px 12px', borderRadius: '4px', cursor: 'pointer', fontSize: '12px' }}
              >
                Refresh Report
              </button>
            </div>
            <div style={{ background: '#0f172a', padding: '16px', borderRadius: '6px', maxHeight: '600px', overflowY: 'auto' }}>
              <pre style={{ margin: 0, fontSize: '12px', color: '#cbd5e1', whiteSpace: 'pre-wrap', fontFamily: 'monospace' }}>
                {reportMarkdown || 'Loading architecture report...'}
              </pre>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
