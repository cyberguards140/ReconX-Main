import React, { useState, useEffect } from 'react';
import {
  Sparkles,
  Search,
  Filter,
  Layers,
  Database,
  ShieldCheck,
  AlertTriangle,
  HelpCircle,
  Download,
  CheckCircle,
  Clock,
  Eye,
  RefreshCw,
  ChevronRight,
  Code2,
  FileText,
  Tag,
  Hash,
  ArrowRight,
  ExternalLink
} from 'lucide-react';

const API_BASE = '/api/v1/reflections';

export default function ReflectionCockpitView({ activeProject, onNavigate }) {
  const targetId = activeProject?.id || activeProject?.target || 'default';

  const [activeTab, setActiveTab] = useState('all');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Data states
  const [reflections, setReflections] = useState([]);
  const [totalCount, setTotalCount] = useState(0);
  const [stats, setStats] = useState(null);
  const [selectedReflection, setSelectedReflection] = useState(null);

  // Filters
  const [searchTerm, setSearchTerm] = useState('');
  const [typeFilter, setTypeFilter] = useState('');
  const [contextFilter, setContextFilter] = useState('');
  const [locationFilter, setLocationFilter] = useState('');
  const [confidenceFilter, setConfidenceFilter] = useState('');

  // Fetch summary and reflections
  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      // 1. Fetch reflections
      const params = new URLSearchParams({ limit: '100' });
      if (typeFilter) params.append('ref_type', typeFilter);
      if (contextFilter) params.append('context_type', contextFilter);
      if (locationFilter) params.append('location', locationFilter);
      if (confidenceFilter) params.append('min_confidence', confidenceFilter);
      if (searchTerm) params.append('search', searchTerm);

      const res = await fetch(`${API_BASE}/${targetId}/list?${params.toString()}`);
      if (!res.ok) throw new Error(`HTTP error ${res.status}`);
      const data = await res.json();
      setReflections(data.reflections || []);
      setTotalCount(data.total || 0);

      // 2. Fetch stats
      const statsRes = await fetch(`${API_BASE}/${targetId}/stats`);
      if (statsRes.ok) {
        const statsData = await statsRes.json();
        setStats(statsData);
      }
    } catch (err) {
      console.error('Failed to load reflection intelligence:', err);
      setError(err.message || 'Failed to load reflection telemetry');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [targetId, typeFilter, contextFilter, locationFilter, confidenceFilter, searchTerm]);

  // Export report
  const handleExport = (format) => {
    window.open(`${API_BASE}/${targetId}/export?format=${format}`, '_blank');
  };

  const getConfidenceBadge = (confidence) => {
    const conf = (confidence || 'MEDIUM').toUpperCase();
    switch (conf) {
      case 'CONFIRMED':
        return <span className="badge badge-success" style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}><CheckCircle size={12} /> CONFIRMED</span>;
      case 'HIGH':
        return <span className="badge badge-primary">HIGH</span>;
      case 'MEDIUM':
        return <span className="badge badge-warning">MEDIUM</span>;
      case 'LOW':
        return <span className="badge badge-neutral">LOW</span>;
      default:
        return <span className="badge badge-neutral">{conf}</span>;
    }
  };

  const getContextBadge = (context) => {
    const c = context || 'UNKNOWN';
    if (c === 'HTML_TEXT') return <span className="badge" style={{ background: 'rgba(59, 130, 246, 0.2)', color: '#60a5fa' }}>HTML TEXT</span>;
    if (c === 'HTML_ATTRIBUTE') return <span className="badge" style={{ background: 'rgba(234, 179, 8, 0.2)', color: '#facc15' }}>HTML ATTRIBUTE</span>;
    if (c === 'SCRIPT_CONTEXT') return <span className="badge" style={{ background: 'rgba(168, 85, 247, 0.2)', color: '#c084fc' }}>SCRIPT</span>;
    if (c === 'JSON_CONTEXT') return <span className="badge" style={{ background: 'rgba(34, 197, 94, 0.2)', color: '#4ade80' }}>JSON</span>;
    if (c === 'REDIRECT_REFLECTION' || c === 'LOCATION_REFLECTION') return <span className="badge" style={{ background: 'rgba(236, 72, 153, 0.2)', color: '#f472b6' }}>REDIRECT / LOCATION</span>;
    if (c === 'HEADER_REFLECTION') return <span className="badge" style={{ background: 'rgba(20, 184, 166, 0.2)', color: '#2dd4bf' }}>HEADER</span>;
    if (c === 'COOKIE_REFLECTION') return <span className="badge" style={{ background: 'rgba(249, 115, 22, 0.2)', color: '#fb923c' }}>COOKIE</span>;
    if (c === 'NO_REFLECTION') return <span className="badge badge-neutral">NO REFLECTION</span>;
    return <span className="badge badge-neutral">{c}</span>;
  };

  return (
    <div className="view-container" style={{ padding: '24px', overflowY: 'auto', height: '100%' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <div style={{
              width: '40px',
              height: '40px',
              borderRadius: '10px',
              background: 'linear-gradient(135deg, rgba(236, 72, 153, 0.2) 0%, rgba(168, 85, 247, 0.2) 100%)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              border: '1px solid rgba(236, 72, 153, 0.3)'
            }}>
              <Sparkles size={22} color="#ec4899" />
            </div>
            <div>
              <h2 style={{ margin: 0, fontSize: '20px', fontWeight: 600 }}>Parameter Reflection Analysis</h2>
              <p style={{ margin: 0, fontSize: '13px', color: '#94a3b8' }}>
                Generation 5 Layer 4: Output placement, context detection, and transformation tracking
              </p>
            </div>
          </div>
        </div>

        {/* Global Actions */}
        <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
          <button
            className="btn btn-secondary"
            onClick={fetchData}
            style={{ display: 'flex', alignItems: 'center', gap: '6px' }}
          >
            <RefreshCw size={14} className={loading ? 'spin' : ''} />
            Refresh
          </button>

          <div style={{ display: 'flex', border: '1px solid rgba(255, 255, 255, 0.1)', borderRadius: '6px' }}>
            <button
              className="btn btn-ghost"
              style={{ fontSize: '12px', padding: '6px 10px' }}
              onClick={() => handleExport('json')}
            >
              JSON
            </button>
            <button
              className="btn btn-ghost"
              style={{ fontSize: '12px', padding: '6px 10px' }}
              onClick={() => handleExport('csv')}
            >
              CSV
            </button>
            <button
              className="btn btn-ghost"
              style={{ fontSize: '12px', padding: '6px 10px' }}
              onClick={() => handleExport('md')}
            >
              Markdown
            </button>
          </div>
        </div>
      </div>

      {/* Epistemic Alert */}
      <div style={{
        background: 'rgba(59, 130, 246, 0.08)',
        border: '1px solid rgba(59, 130, 246, 0.25)',
        borderRadius: '8px',
        padding: '12px 16px',
        marginBottom: '20px',
        display: 'flex',
        alignItems: 'center',
        gap: '12px'
      }}>
        <ShieldCheck size={18} color="#3b82f6" />
        <span style={{ fontSize: '13px', color: '#cbd5e1' }}>
          <strong>Observational Invariant:</strong> Reflection analysis maps where inputs appear in outputs.
          Reflected parameters are <em>not</em> automatically vulnerabilities (e.g. not XSS or open redirect).
          All secret tokens and credentials are automatically redacted.
        </span>
      </div>

      {/* Metrics Row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px', marginBottom: '24px' }}>
        <div className="glass-panel" style={{ padding: '16px', borderRadius: '8px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', textTransform: 'uppercase', marginBottom: '6px' }}>Total Observations</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#f8fafc' }}>{totalCount}</div>
        </div>
        <div className="glass-panel" style={{ padding: '16px', borderRadius: '8px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', textTransform: 'uppercase', marginBottom: '6px' }}>Reflected Parameters</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#38bdf8' }}>
            {stats?.total_reflected_parameters || 0}
          </div>
        </div>
        <div className="glass-panel" style={{ padding: '16px', borderRadius: '8px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', textTransform: 'uppercase', marginBottom: '6px' }}>Direct Reflections</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#4ade80' }}>
            {stats?.by_reflection_type?.DIRECT_REFLECTION || 0}
          </div>
        </div>
        <div className="glass-panel" style={{ padding: '16px', borderRadius: '8px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', textTransform: 'uppercase', marginBottom: '6px' }}>Transformed / Encoded</div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#facc15' }}>
            {(stats?.by_reflection_type?.TRANSFORMED_REFLECTION || 0) + (stats?.by_reflection_type?.ENCODED_REFLECTION || 0)}
          </div>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div style={{ display: 'flex', borderBottom: '1px solid rgba(255, 255, 255, 0.1)', marginBottom: '20px' }}>
        <button
          className={`tab-btn ${activeTab === 'all' ? 'active' : ''}`}
          onClick={() => setActiveTab('all')}
          style={{ padding: '10px 16px', background: 'none', border: 'none', color: activeTab === 'all' ? '#ec4899' : '#94a3b8', borderBottom: activeTab === 'all' ? '2px solid #ec4899' : 'none', cursor: 'pointer', fontWeight: 500 }}
        >
          All Observations ({reflections.length})
        </button>
        <button
          className={`tab-btn ${activeTab === 'contexts' ? 'active' : ''}`}
          onClick={() => setActiveTab('contexts')}
          style={{ padding: '10px 16px', background: 'none', border: 'none', color: activeTab === 'contexts' ? '#ec4899' : '#94a3b8', borderBottom: activeTab === 'contexts' ? '2px solid #ec4899' : 'none', cursor: 'pointer', fontWeight: 500 }}
        >
          Context Breakdown
        </button>
      </div>

      {/* Filter Toolbar */}
      <div style={{ display: 'flex', gap: '12px', marginBottom: '20px', flexWrap: 'wrap' }}>
        <div style={{ position: 'relative', flex: 1, minWidth: '240px' }}>
          <Search size={16} color="#64748b" style={{ position: 'absolute', left: '12px', top: '10px' }} />
          <input
            type="text"
            className="input-field"
            placeholder="Search parameter, endpoint URL, snippet..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            style={{ paddingLeft: '36px', width: '100%', height: '36px', background: 'rgba(255, 255, 255, 0.04)' }}
          />
        </div>

        <select
          className="input-field"
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          style={{ height: '36px', background: 'rgba(255, 255, 255, 0.04)' }}
        >
          <option value="">All Reflection Types</option>
          <option value="DIRECT_REFLECTION">Direct Reflection</option>
          <option value="TRANSFORMED_REFLECTION">Transformed Reflection</option>
          <option value="ENCODED_REFLECTION">Encoded Reflection</option>
          <option value="PARTIAL_REFLECTION">Partial Reflection</option>
          <option value="NO_REFLECTION">No Reflection</option>
        </select>

        <select
          className="input-field"
          value={contextFilter}
          onChange={(e) => setContextFilter(e.target.value)}
          style={{ height: '36px', background: 'rgba(255, 255, 255, 0.04)' }}
        >
          <option value="">All Contexts</option>
          <option value="HTML_TEXT">HTML Text</option>
          <option value="HTML_ATTRIBUTE">HTML Attribute</option>
          <option value="SCRIPT_CONTEXT">Script Context</option>
          <option value="JSON_CONTEXT">JSON Context</option>
          <option value="REDIRECT_REFLECTION">Redirect / Location</option>
          <option value="HEADER_REFLECTION">Response Header</option>
          <option value="COOKIE_REFLECTION">Set-Cookie</option>
        </select>

        <select
          className="input-field"
          value={confidenceFilter}
          onChange={(e) => setConfidenceFilter(e.target.value)}
          style={{ height: '36px', background: 'rgba(255, 255, 255, 0.04)' }}
        >
          <option value="">Min Confidence</option>
          <option value="CONFIRMED">Confirmed (&ge; 0.85)</option>
          <option value="HIGH">High (&ge; 0.65)</option>
          <option value="MEDIUM">Medium (&ge; 0.35)</option>
        </select>
      </div>

      {/* Main Tab Content */}
      {activeTab === 'all' && (
        <div className="glass-panel" style={{ borderRadius: '8px', overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
            <thead>
              <tr style={{ background: 'rgba(255, 255, 255, 0.02)', borderBottom: '1px solid rgba(255, 255, 255, 0.08)' }}>
                <th style={{ padding: '12px 16px', fontSize: '12px', color: '#94a3b8' }}>PARAMETER</th>
                <th style={{ padding: '12px 16px', fontSize: '12px', color: '#94a3b8' }}>ENDPOINT</th>
                <th style={{ padding: '12px 16px', fontSize: '12px', color: '#94a3b8' }}>TYPE</th>
                <th style={{ padding: '12px 16px', fontSize: '12px', color: '#94a3b8' }}>CONTEXT</th>
                <th style={{ padding: '12px 16px', fontSize: '12px', color: '#94a3b8' }}>PLACEMENT</th>
                <th style={{ padding: '12px 16px', fontSize: '12px', color: '#94a3b8' }}>CONFIDENCE</th>
                <th style={{ padding: '12px 16px', fontSize: '12px', color: '#94a3b8', textAlign: 'right' }}>ACTIONS</th>
              </tr>
            </thead>
            <tbody>
              {reflections.length === 0 ? (
                <tr>
                  <td colSpan={7} style={{ padding: '36px', textAlign: 'center', color: '#94a3b8' }}>
                    {loading ? 'Analyzing reflection observations...' : 'No reflection observations match the selected criteria.'}
                  </td>
                </tr>
              ) : (
                reflections.map((obs) => (
                  <tr
                    key={obs.reflection_id}
                    style={{
                      borderBottom: '1px solid rgba(255, 255, 255, 0.04)',
                      transition: 'background 0.15s ease',
                      cursor: 'pointer'
                    }}
                    onClick={() => setSelectedReflection(obs)}
                  >
                    <td style={{ padding: '12px 16px' }}>
                      <div style={{ fontWeight: 600, color: '#f8fafc' }}>{obs.parameter_name || obs.parameter_id}</div>
                      <div style={{ fontSize: '11px', color: '#64748b' }}>{obs.parameter_id}</div>
                    </td>
                    <td style={{ padding: '12px 16px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                        <span className="badge badge-neutral" style={{ fontSize: '10px' }}>{obs.http_method}</span>
                        <span style={{ fontSize: '12px', color: '#cbd5e1' }}>{obs.endpoint_url}</span>
                      </div>
                    </td>
                    <td style={{ padding: '12px 16px' }}>
                      <span style={{
                        fontSize: '12px',
                        fontWeight: 500,
                        color: obs.reflection_type === 'DIRECT_REFLECTION' ? '#4ade80' : '#facc15'
                      }}>
                        {obs.reflection_type}
                      </span>
                    </td>
                    <td style={{ padding: '12px 16px' }}>
                      {getContextBadge(obs.context_type)}
                    </td>
                    <td style={{ padding: '12px 16px', fontSize: '12px', color: '#94a3b8' }}>
                      {obs.json_path && <code>{obs.json_path}</code>}
                      {obs.attribute_name && <code>&lt;{obs.tag_name} {obs.attribute_name}=...&gt;</code>}
                      {obs.header_name && <code>Header: {obs.header_name}</code>}
                      {obs.cookie_name && <code>Cookie: {obs.cookie_name}</code>}
                      {!obs.json_path && !obs.attribute_name && !obs.header_name && !obs.cookie_name && obs.location}
                    </td>
                    <td style={{ padding: '12px 16px' }}>
                      {getConfidenceBadge(obs.confidence)}
                    </td>
                    <td style={{ padding: '12px 16px', textAlign: 'right' }}>
                      <button
                        className="btn btn-ghost"
                        style={{ padding: '4px 8px', fontSize: '12px' }}
                        onClick={(e) => {
                          e.stopPropagation();
                          setSelectedReflection(obs);
                        }}
                      >
                        Inspect
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}

      {/* Context Breakdown Tab */}
      {activeTab === 'contexts' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px' }}>
          {stats && Object.entries(stats.by_context_type || {}).map(([ctx, count]) => (
            <div key={ctx} className="glass-panel" style={{ padding: '20px', borderRadius: '8px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                {getContextBadge(ctx)}
                <span style={{ fontSize: '20px', fontWeight: 700, color: '#f8fafc' }}>{count}</span>
              </div>
              <p style={{ fontSize: '12px', color: '#94a3b8', margin: 0 }}>
                Parameters observed reflecting inside {ctx.replace('_', ' ').toLowerCase()} containers.
              </p>
            </div>
          ))}
        </div>
      )}

      {/* Slideout Snippet & Evidence Drawer */}
      {selectedReflection && (
        <div style={{
          position: 'fixed',
          top: 0, right: 0, bottom: 0,
          width: '540px',
          background: '#0d1322',
          borderLeft: '1px solid rgba(255, 255, 255, 0.1)',
          boxShadow: '-8px 0 24px rgba(0, 0, 0, 0.6)',
          zIndex: 2500,
          padding: '24px',
          overflowY: 'auto'
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
            <h3 style={{ margin: 0, fontSize: '18px', fontWeight: 600 }}>Reflection Inspector</h3>
            <button
              className="btn btn-ghost"
              onClick={() => setSelectedReflection(null)}
              style={{ fontSize: '16px', padding: '4px 8px' }}
            >
              ✕
            </button>
          </div>

          <div style={{ marginBottom: '16px' }}>
            <div style={{ fontSize: '12px', color: '#64748b' }}>REFLECTION ID</div>
            <code style={{ fontSize: '13px', color: '#38bdf8' }}>{selectedReflection.reflection_id}</code>
          </div>

          <div style={{ marginBottom: '16px' }}>
            <div style={{ fontSize: '12px', color: '#64748b' }}>PARAMETER</div>
            <div style={{ fontWeight: 600, color: '#f8fafc' }}>{selectedReflection.parameter_name} ({selectedReflection.parameter_id})</div>
          </div>

          <div style={{ marginBottom: '16px' }}>
            <div style={{ fontSize: '12px', color: '#64748b' }}>ENDPOINT</div>
            <div style={{ fontSize: '13px', color: '#cbd5e1' }}>
              <span className="badge badge-neutral" style={{ marginRight: '6px' }}>{selectedReflection.http_method}</span>
              {selectedReflection.endpoint_url}
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', marginBottom: '20px' }}>
            <div>
              <div style={{ fontSize: '12px', color: '#64748b' }}>TYPE</div>
              <div>{selectedReflection.reflection_type}</div>
            </div>
            <div>
              <div style={{ fontSize: '12px', color: '#64748b' }}>CONFIDENCE</div>
              <div>{getConfidenceBadge(selectedReflection.confidence)}</div>
            </div>
          </div>

          {/* Surrounding Context Excerpt */}
          <div style={{ marginBottom: '20px' }}>
            <div style={{ fontSize: '12px', color: '#64748b', marginBottom: '6px' }}>SURROUNDING CONTEXT SNIPPET</div>
            <pre style={{
              background: '#040711',
              padding: '12px',
              borderRadius: '6px',
              fontSize: '12px',
              color: '#38bdf8',
              overflowX: 'auto',
              border: '1px solid rgba(255, 255, 255, 0.08)',
              whiteSpace: 'pre-wrap',
              wordBreak: 'break-all'
            }}>
              {selectedReflection.snippet || '(No snippet recorded)'}
            </pre>
          </div>

          {/* Transformation details */}
          {selectedReflection.transformation && (
            <div style={{
              background: 'rgba(255, 255, 255, 0.02)',
              border: '1px solid rgba(255, 255, 255, 0.08)',
              borderRadius: '6px',
              padding: '12px',
              marginBottom: '20px'
            }}>
              <div style={{ fontSize: '12px', fontWeight: 600, color: '#facc15', marginBottom: '8px' }}>
                TRANSFORMATION: {selectedReflection.transformation.transformation_type}
              </div>
              <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '4px' }}>
                <strong>Evidence:</strong> {selectedReflection.transformation.evidence}
              </div>
              <div style={{ fontSize: '12px', color: '#94a3b8' }}>
                <strong>Input:</strong> <code>{selectedReflection.transformation.input_representation}</code>
              </div>
              <div style={{ fontSize: '12px', color: '#94a3b8' }}>
                <strong>Output:</strong> <code>{selectedReflection.transformation.output_representation}</code>
              </div>
            </div>
          )}

          {/* Placement Details */}
          <div style={{ marginBottom: '20px' }}>
            <div style={{ fontSize: '12px', color: '#64748b', marginBottom: '6px' }}>STRUCTURAL PLACEMENT</div>
            <ul style={{ margin: 0, paddingLeft: '18px', fontSize: '13px', color: '#cbd5e1' }}>
              <li>Location: <strong>{selectedReflection.location}</strong></li>
              <li>Context: <strong>{selectedReflection.context_type}</strong></li>
              {selectedReflection.json_path && <li>JSONPath: <code>{selectedReflection.json_path}</code></li>}
              {selectedReflection.tag_name && <li>HTML Tag: <code>&lt;{selectedReflection.tag_name}&gt;</code></li>}
              {selectedReflection.attribute_name && <li>Attribute: <code>{selectedReflection.attribute_name}</code></li>}
              {selectedReflection.header_name && <li>Header Name: <code>{selectedReflection.header_name}</code></li>}
              {selectedReflection.cookie_name && <li>Cookie Name: <code>{selectedReflection.cookie_name}</code></li>}
              <li>Offsets: [{selectedReflection.offset_start} .. {selectedReflection.offset_end}]</li>
              <li>Observation Count: {selectedReflection.observation_count}</li>
            </ul>
          </div>
        </div>
      )}
    </div>
  );
}
