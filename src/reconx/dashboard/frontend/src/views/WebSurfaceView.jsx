import React, { useState, useEffect } from 'react';
import {
  Globe,
  Play,
  CheckCircle,
  AlertTriangle,
  XCircle,
  Clock,
  Search,
  Filter,
  RefreshCw,
  Code,
  FileCode,
  Shield,
  Layers,
  FileText,
  Activity,
  StopCircle,
  Eye,
  Lock,
} from 'lucide-react';
import { apiFetch } from '../api/client';

export default function WebSurfaceView({ activeProjectId }) {
  const [activeTab, setActiveTab] = useState('endpoints');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Form State
  const [originUrl, setOriginUrl] = useState('');
  const [profile, setProfile] = useState('STANDARD');
  const [maxDepth, setMaxDepth] = useState(3);
  const [maxPages, setMaxPages] = useState(100);
  const [launching, setLaunching] = useState(false);
  const [dryRunResult, setDryRunResult] = useState(null);

  // Data States
  const [origins, setOrigins] = useState([]);
  const [endpoints, setEndpoints] = useState([]);
  const [parameters, setParameters] = useState([]);
  const [forms, setForms] = useState([]);
  const [javascriptAssets, setJavascriptAssets] = useState([]);
  const [crawls, setCrawls] = useState([]);
  const [selectedDelta, setSelectedDelta] = useState(null);
  const [selectedCrawlId, setSelectedCrawlId] = useState(null);

  // Filter States
  const [endpointSearch, setEndpointSearch] = useState('');
  const [methodFilter, setMethodFilter] = useState('');
  const [selectedOriginFilter, setSelectedOriginFilter] = useState('');

  useEffect(() => {
    if (activeProjectId) {
      loadAllData();
    }
  }, [activeProjectId]);

  const loadAllData = async () => {
    setLoading(true);
    setError(null);
    try {
      await Promise.all([
        fetchOrigins(),
        fetchEndpoints(),
        fetchParameters(),
        fetchForms(),
        fetchJavaScript(),
        fetchCrawls(),
      ]);
    } catch (err) {
      setError(err.message || 'Failed to load web surface intelligence data.');
    } finally {
      setLoading(false);
    }
  };

  const fetchOrigins = async () => {
    const res = await apiFetch(`/api/v1/projects/${activeProjectId}/web/origins`);
    setOrigins(res || []);
  };

  const fetchEndpoints = async () => {
    let url = `/api/v1/projects/${activeProjectId}/web/endpoints?limit=200`;
    if (methodFilter) url += `&method=${encodeURIComponent(methodFilter)}`;
    if (endpointSearch) url += `&search=${encodeURIComponent(endpointSearch)}`;
    if (selectedOriginFilter) url += `&origin_id=${encodeURIComponent(selectedOriginFilter)}`;
    const res = await apiFetch(url);
    setEndpoints(res || []);
  };

  const fetchParameters = async () => {
    const res = await apiFetch(`/api/v1/projects/${activeProjectId}/web/parameters`);
    setParameters(res || []);
  };

  const fetchForms = async () => {
    const res = await apiFetch(`/api/v1/projects/${activeProjectId}/web/forms`);
    setForms(res || []);
  };

  const fetchJavaScript = async () => {
    const res = await apiFetch(`/api/v1/projects/${activeProjectId}/web/javascript`);
    setJavascriptAssets(res || []);
  };

  const fetchCrawls = async () => {
    const res = await apiFetch(`/api/v1/projects/${activeProjectId}/crawls`);
    setCrawls(res || []);
  };

  const handleDryRun = async (e) => {
    e.preventDefault();
    if (!originUrl) return;
    setLaunching(true);
    setError(null);
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProjectId}/crawls/dry-run`, {
        method: 'POST',
        body: JSON.stringify({
          origin_url: originUrl,
          profile,
          max_depth: Number(maxDepth),
          max_pages: Number(maxPages),
        }),
      });
      setDryRunResult(res);
    } catch (err) {
      setError(err.message || 'Dry run simulation failed');
    } finally {
      setLaunching(false);
    }
  };

  const handleLaunchCrawl = async (e) => {
    e.preventDefault();
    if (!originUrl) return;
    setLaunching(true);
    setError(null);
    setDryRunResult(null);
    try {
      await apiFetch(`/api/v1/projects/${activeProjectId}/crawls`, {
        method: 'POST',
        body: JSON.stringify({
          origin_url: originUrl,
          profile,
          max_depth: Number(maxDepth),
          max_pages: Number(maxPages),
          dry_run: false,
        }),
      });
      setOriginUrl('');
      await fetchCrawls();
      setActiveTab('crawls');
    } catch (err) {
      setError(err.message || 'Failed to start crawl session');
    } finally {
      setLaunching(false);
    }
  };

  const handleCancelCrawl = async (crawlId) => {
    try {
      await apiFetch(`/api/v1/projects/${activeProjectId}/crawls/${crawlId}/cancel`, {
        method: 'POST',
      });
      await fetchCrawls();
    } catch (err) {
      setError(err.message || 'Failed to cancel crawl');
    }
  };

  const handleViewDelta = async (crawlId) => {
    try {
      setSelectedCrawlId(crawlId);
      const res = await apiFetch(`/api/v1/projects/${activeProjectId}/crawls/${crawlId}/delta`);
      setSelectedDelta(res);
    } catch (err) {
      setError(err.message || 'Failed to load delta');
    }
  };

  const getStatusBadge = (status) => {
    switch (status) {
      case 'COMPLETED':
        return <span style={{ color: '#10b981', display: 'flex', alignItems: 'center', gap: 4 }}><CheckCircle size={14} /> Completed</span>;
      case 'RUNNING':
        return <span style={{ color: '#3b82f6', display: 'flex', alignItems: 'center', gap: 4 }}><RefreshCw size={14} className="spin" /> Running</span>;
      case 'PARTIAL':
        return <span style={{ color: '#f59e0b', display: 'flex', alignItems: 'center', gap: 4 }}><AlertTriangle size={14} /> Partial</span>;
      case 'FAILED':
        return <span style={{ color: '#ef4444', display: 'flex', alignItems: 'center', gap: 4 }}><XCircle size={14} /> Failed</span>;
      case 'CANCELLED':
        return <span style={{ color: '#9ca3af', display: 'flex', alignItems: 'center', gap: 4 }}><StopCircle size={14} /> Cancelled</span>;
      default:
        return <span style={{ color: '#6b7280', display: 'flex', alignItems: 'center', gap: 4 }}><Clock size={14} /> {status}</span>;
    }
  };

  return (
    <div style={{ padding: '24px', maxWidth: '1400px', margin: '0 auto', color: '#e5e7eb' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
        <div>
          <h2 style={{ fontSize: '24px', fontWeight: 'bold', margin: '0 0 6px 0', display: 'flex', alignItems: 'center', gap: '10px' }}>
            <Globe color="#3b82f6" /> Web Surface Intelligence Engine
          </h2>
          <p style={{ margin: 0, color: '#9ca3af', fontSize: '14px' }}>
            Automated discovery, crawl, route indexing, parameter profiling, and delta intelligence.
          </p>
        </div>
        <button
          onClick={loadAllData}
          disabled={loading}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            background: 'rgba(59, 130, 246, 0.2)',
            border: '1px solid rgba(59, 130, 246, 0.4)',
            color: '#60a5fa',
            padding: '8px 16px',
            borderRadius: '6px',
            cursor: 'pointer',
          }}
        >
          <RefreshCw size={16} className={loading ? 'spin' : ''} /> Refresh Intelligence
        </button>
      </div>

      {error && (
        <div style={{ background: 'rgba(239, 68, 68, 0.15)', border: '1px solid #ef4444', padding: '12px 16px', borderRadius: '8px', marginBottom: '20px', color: '#fca5a5' }}>
          {error}
        </div>
      )}

      {/* KPI Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: '16px', marginBottom: '24px' }}>
        <div className="glass-panel" style={{ padding: '16px', borderRadius: '8px' }}>
          <div style={{ color: '#9ca3af', fontSize: '13px', marginBottom: '6px' }}>Web Origins</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#60a5fa' }}>{origins.length}</div>
        </div>
        <div className="glass-panel" style={{ padding: '16px', borderRadius: '8px' }}>
          <div style={{ color: '#9ca3af', fontSize: '13px', marginBottom: '6px' }}>Indexed Endpoints</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#34d399' }}>{endpoints.length}</div>
        </div>
        <div className="glass-panel" style={{ padding: '16px', borderRadius: '8px' }}>
          <div style={{ color: '#9ca3af', fontSize: '13px', marginBottom: '6px' }}>Discovered Parameters</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#fbbf24' }}>{parameters.length}</div>
        </div>
        <div className="glass-panel" style={{ padding: '16px', borderRadius: '8px' }}>
          <div style={{ color: '#9ca3af', fontSize: '13px', marginBottom: '6px' }}>HTML Forms</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#a78bfa' }}>{forms.length}</div>
        </div>
        <div className="glass-panel" style={{ padding: '16px', borderRadius: '8px' }}>
          <div style={{ color: '#9ca3af', fontSize: '13px', marginBottom: '6px' }}>JavaScript Assets</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#f472b6' }}>{javascriptAssets.length}</div>
        </div>
      </div>

      {/* Crawl Launcher */}
      <div className="glass-panel" style={{ padding: '20px', borderRadius: '10px', marginBottom: '24px' }}>
        <h3 style={{ margin: '0 0 14px 0', fontSize: '16px', fontWeight: 600, display: 'flex', alignItems: 'center', gap: 8 }}>
          <Play size={18} color="#10b981" /> Launch Authorized Web Surface Crawl
        </h3>
        <form onSubmit={handleLaunchCrawl} style={{ display: 'grid', gridTemplateColumns: '2fr 1fr 1fr 1fr auto auto', gap: '12px', alignItems: 'end' }}>
          <div>
            <label style={{ display: 'block', fontSize: '12px', color: '#9ca3af', marginBottom: '4px' }}>Web Origin URL</label>
            <input
              type="text"
              placeholder="https://example.com"
              value={originUrl}
              onChange={(e) => setOriginUrl(e.target.value)}
              style={{ width: '100%', padding: '8px 12px', borderRadius: '6px', background: '#111827', border: '1px solid #374151', color: '#fff' }}
              required
            />
          </div>
          <div>
            <label style={{ display: 'block', fontSize: '12px', color: '#9ca3af', marginBottom: '4px' }}>Profile</label>
            <select
              value={profile}
              onChange={(e) => setProfile(e.target.value)}
              style={{ width: '100%', padding: '8px 12px', borderRadius: '6px', background: '#111827', border: '1px solid #374151', color: '#fff' }}
            >
              <option value="PASSIVE">PASSIVE (No Active Crawl)</option>
              <option value="BASIC">BASIC (Depth 2, 50 Pages)</option>
              <option value="STANDARD">STANDARD (Depth 3, 100 Pages)</option>
              <option value="DEEP">DEEP (Depth 5, 500 Pages)</option>
            </select>
          </div>
          <div>
            <label style={{ display: 'block', fontSize: '12px', color: '#9ca3af', marginBottom: '4px' }}>Max Depth</label>
            <input
              type="number"
              min="1"
              max="10"
              value={maxDepth}
              onChange={(e) => setMaxDepth(e.target.value)}
              style={{ width: '100%', padding: '8px 12px', borderRadius: '6px', background: '#111827', border: '1px solid #374151', color: '#fff' }}
            />
          </div>
          <div>
            <label style={{ display: 'block', fontSize: '12px', color: '#9ca3af', marginBottom: '4px' }}>Max Pages</label>
            <input
              type="number"
              min="1"
              max="1000"
              value={maxPages}
              onChange={(e) => setMaxPages(e.target.value)}
              style={{ width: '100%', padding: '8px 12px', borderRadius: '6px', background: '#111827', border: '1px solid #374151', color: '#fff' }}
            />
          </div>
          <button
            type="button"
            onClick={handleDryRun}
            disabled={launching || !originUrl}
            style={{
              padding: '8px 16px',
              borderRadius: '6px',
              background: 'rgba(245, 158, 11, 0.2)',
              border: '1px solid rgba(245, 158, 11, 0.4)',
              color: '#fbbf24',
              cursor: 'pointer',
              fontWeight: 500,
            }}
          >
            Dry Run
          </button>
          <button
            type="submit"
            disabled={launching || !originUrl}
            style={{
              padding: '8px 20px',
              borderRadius: '6px',
              background: '#2563eb',
              border: 'none',
              color: '#fff',
              cursor: 'pointer',
              fontWeight: 600,
            }}
          >
            {launching ? 'Launching...' : 'Launch Crawl'}
          </button>
        </form>

        {dryRunResult && (
          <div style={{ marginTop: '16px', padding: '12px 16px', background: 'rgba(31, 41, 55, 0.8)', borderRadius: '8px', border: '1px solid #4b5563' }}>
            <div style={{ fontWeight: 600, color: '#fbbf24', marginBottom: '6px' }}>Dry-Run Scope & SSRF Validation</div>
            <div style={{ fontSize: '13px', display: 'flex', gap: '20px' }}>
              <span>Target: <code>{dryRunResult.origin}</code></span>
              <span>Scope: <b style={{ color: dryRunResult.allowed ? '#10b981' : '#ef4444' }}>{dryRunResult.scope_decision.status}</b></span>
              <span>Allowed: <b style={{ color: dryRunResult.allowed ? '#10b981' : '#ef4444' }}>{dryRunResult.allowed ? 'YES' : 'NO'}</b></span>
              <span>Reason: {dryRunResult.scope_decision.reason}</span>
            </div>
          </div>
        )}
      </div>

      {/* Navigation Sub-Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid #374151', marginBottom: '20px' }}>
        {[
          { id: 'endpoints', label: `Endpoints (${endpoints.length})`, icon: Layers },
          { id: 'origins', label: `Origins (${origins.length})`, icon: Globe },
          { id: 'parameters', label: `Parameters (${parameters.length})`, icon: Code },
          { id: 'forms', label: `Forms (${forms.length})`, icon: FileText },
          { id: 'javascript', label: `JavaScript (${javascriptAssets.length})`, icon: FileCode },
          { id: 'crawls', label: `Crawl Sessions (${crawls.length})`, icon: Activity },
        ].map((tab) => {
          const Icon = tab.icon;
          const isSelected = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '10px 18px',
                background: 'transparent',
                border: 'none',
                borderBottom: isSelected ? '2px solid #3b82f6' : '2px solid transparent',
                color: isSelected ? '#60a5fa' : '#9ca3af',
                cursor: 'pointer',
                fontWeight: isSelected ? 600 : 400,
                fontSize: '14px',
              }}
            >
              <Icon size={16} /> {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab: Endpoints */}
      {activeTab === 'endpoints' && (
        <div>
          <div style={{ display: 'flex', gap: '12px', marginBottom: '16px' }}>
            <div style={{ flex: 1, position: 'relative' }}>
              <Search size={16} style={{ position: 'absolute', left: 12, top: 11, color: '#6b7280' }} />
              <input
                type="text"
                placeholder="Search endpoints by path or URL..."
                value={endpointSearch}
                onChange={(e) => setEndpointSearch(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && fetchEndpoints()}
                style={{ width: '100%', padding: '8px 12px 8px 36px', borderRadius: '6px', background: '#111827', border: '1px solid #374151', color: '#fff' }}
              />
            </div>
            <select
              value={methodFilter}
              onChange={(e) => { setMethodFilter(e.target.value); setTimeout(fetchEndpoints, 50); }}
              style={{ padding: '8px 14px', borderRadius: '6px', background: '#111827', border: '1px solid #374151', color: '#fff' }}
            >
              <option value="">All Methods</option>
              <option value="GET">GET</option>
              <option value="POST">POST</option>
              <option value="PUT">PUT</option>
              <option value="DELETE">DELETE</option>
              <option value="PATCH">PATCH</option>
            </select>
          </div>

          <div className="glass-panel" style={{ borderRadius: '8px', overflow: 'hidden' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px' }}>
              <thead>
                <tr style={{ background: 'rgba(31, 41, 55, 0.6)', borderBottom: '1px solid #374151', textAlign: 'left', color: '#9ca3af' }}>
                  <th style={{ padding: '12px' }}>Method</th>
                  <th style={{ padding: '12px' }}>Normalized URL</th>
                  <th style={{ padding: '12px' }}>Status</th>
                  <th style={{ padding: '12px' }}>Content Type</th>
                  <th style={{ padding: '12px' }}>Source</th>
                  <th style={{ padding: '12px' }}>First Seen</th>
                </tr>
              </thead>
              <tbody>
                {endpoints.length === 0 ? (
                  <tr>
                    <td colSpan="6" style={{ padding: '32px', textAlign: 'center', color: '#6b7280' }}>
                      No web endpoints found. Launch a crawl session to index attack surface routes.
                    </td>
                  </tr>
                ) : (
                  endpoints.map((ep) => (
                    <tr key={ep.id} style={{ borderBottom: '1px solid #1f2937' }}>
                      <td style={{ padding: '10px 12px' }}>
                        <span style={{
                          padding: '2px 6px',
                          borderRadius: '4px',
                          fontSize: '11px',
                          fontWeight: 'bold',
                          background: ep.method === 'GET' ? 'rgba(59, 130, 246, 0.2)' : ep.method === 'POST' ? 'rgba(16, 185, 129, 0.2)' : 'rgba(245, 158, 11, 0.2)',
                          color: ep.method === 'GET' ? '#60a5fa' : ep.method === 'POST' ? '#34d399' : '#fbbf24',
                        }}>
                          {ep.method}
                        </span>
                      </td>
                      <td style={{ padding: '10px 12px', wordBreak: 'break-all', fontFamily: 'monospace' }}>
                        {ep.normalized_url}
                      </td>
                      <td style={{ padding: '10px 12px' }}>
                        <span style={{ color: ep.status_code < 300 ? '#10b981' : ep.status_code < 400 ? '#fbbf24' : '#ef4444' }}>
                          {ep.status_code || '—'}
                        </span>
                      </td>
                      <td style={{ padding: '10px 12px', color: '#9ca3af' }}>{ep.content_type || '—'}</td>
                      <td style={{ padding: '10px 12px', color: '#9ca3af' }}>{ep.source}</td>
                      <td style={{ padding: '10px 12px', color: '#6b7280' }}>{new Date(ep.first_seen).toLocaleDateString()}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab: Origins */}
      {activeTab === 'origins' && (
        <div className="glass-panel" style={{ borderRadius: '8px', overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px' }}>
            <thead>
              <tr style={{ background: 'rgba(31, 41, 55, 0.6)', borderBottom: '1px solid #374151', textAlign: 'left', color: '#9ca3af' }}>
                <th style={{ padding: '12px' }}>Web Origin</th>
                <th style={{ padding: '12px' }}>Scheme</th>
                <th style={{ padding: '12px' }}>Hostname</th>
                <th style={{ padding: '12px' }}>Port</th>
                <th style={{ padding: '12px' }}>Discovered</th>
              </tr>
            </thead>
            <tbody>
              {origins.map((orig) => (
                <tr key={orig.id} style={{ borderBottom: '1px solid #1f2937' }}>
                  <td style={{ padding: '10px 12px', fontWeight: 600, color: '#60a5fa' }}>{orig.origin}</td>
                  <td style={{ padding: '10px 12px' }}>{orig.scheme.toUpperCase()}</td>
                  <td style={{ padding: '10px 12px' }}>{orig.hostname}</td>
                  <td style={{ padding: '10px 12px' }}>{orig.port}</td>
                  <td style={{ padding: '10px 12px', color: '#6b7280' }}>{new Date(orig.created_at).toLocaleDateString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab: Parameters */}
      {activeTab === 'parameters' && (
        <div className="glass-panel" style={{ borderRadius: '8px', overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px' }}>
            <thead>
              <tr style={{ background: 'rgba(31, 41, 55, 0.6)', borderBottom: '1px solid #374151', textAlign: 'left', color: '#9ca3af' }}>
                <th style={{ padding: '12px' }}>Parameter Name</th>
                <th style={{ padding: '12px' }}>Type</th>
                <th style={{ padding: '12px' }}>Sensitivity</th>
                <th style={{ padding: '12px' }}>Value Hash</th>
                <th style={{ padding: '12px' }}>First Indexed</th>
              </tr>
            </thead>
            <tbody>
              {parameters.map((p) => (
                <tr key={p.id} style={{ borderBottom: '1px solid #1f2937' }}>
                  <td style={{ padding: '10px 12px', fontFamily: 'monospace', fontWeight: 600 }}>{p.name}</td>
                  <td style={{ padding: '10px 12px' }}>
                    <span style={{ padding: '2px 6px', borderRadius: '4px', fontSize: '11px', background: '#374151' }}>{p.param_type}</span>
                  </td>
                  <td style={{ padding: '10px 12px' }}>
                    {p.is_sensitive ? (
                      <span style={{ color: '#ef4444', display: 'flex', alignItems: 'center', gap: 4, fontWeight: 600 }}>
                        <Lock size={12} /> Sensitive Credential / Key
                      </span>
                    ) : (
                      <span style={{ color: '#6b7280' }}>Standard</span>
                    )}
                  </td>
                  <td style={{ padding: '10px 12px', fontFamily: 'monospace', fontSize: '11px', color: '#9ca3af' }}>
                    {p.sample_value_hash ? p.sample_value_hash.substring(0, 16) + '...' : '—'}
                  </td>
                  <td style={{ padding: '10px 12px', color: '#6b7280' }}>{new Date(p.created_at).toLocaleDateString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab: Forms */}
      {activeTab === 'forms' && (
        <div className="glass-panel" style={{ borderRadius: '8px', overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px' }}>
            <thead>
              <tr style={{ background: 'rgba(31, 41, 55, 0.6)', borderBottom: '1px solid #374151', textAlign: 'left', color: '#9ca3af' }}>
                <th style={{ padding: '12px' }}>Form Action Target</th>
                <th style={{ padding: '12px' }}>Method</th>
                <th style={{ padding: '12px' }}>Enctype</th>
                <th style={{ padding: '12px' }}>Extracted Inputs</th>
              </tr>
            </thead>
            <tbody>
              {forms.map((f) => {
                let parsedInputs = [];
                try { parsedInputs = JSON.parse(f.inputs_json); } catch (e) {}
                return (
                  <tr key={f.id} style={{ borderBottom: '1px solid #1f2937' }}>
                    <td style={{ padding: '10px 12px', fontFamily: 'monospace' }}>{f.action}</td>
                    <td style={{ padding: '10px 12px', fontWeight: 600 }}>{f.method}</td>
                    <td style={{ padding: '10px 12px', color: '#9ca3af' }}>{f.enctype}</td>
                    <td style={{ padding: '10px 12px' }}>
                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
                        {parsedInputs.map((inp, idx) => (
                          <span key={idx} style={{ background: '#1f2937', border: '1px solid #374151', padding: '2px 6px', borderRadius: 4, fontSize: '11px' }}>
                            {inp.name} <span style={{ color: '#9ca3af' }}>({inp.type})</span>
                          </span>
                        ))}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab: JavaScript Assets */}
      {activeTab === 'javascript' && (
        <div className="glass-panel" style={{ borderRadius: '8px', overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px' }}>
            <thead>
              <tr style={{ background: 'rgba(31, 41, 55, 0.6)', borderBottom: '1px solid #374151', textAlign: 'left', color: '#9ca3af' }}>
                <th style={{ padding: '12px' }}>JavaScript URL</th>
                <th style={{ padding: '12px' }}>Size</th>
                <th style={{ padding: '12px' }}>Source Map</th>
                <th style={{ padding: '12px' }}>Discovered Routes</th>
              </tr>
            </thead>
            <tbody>
              {javascriptAssets.map((js) => {
                let endpointsDiscovered = [];
                try { endpointsDiscovered = JSON.parse(js.endpoints_discovered_json); } catch (e) {}
                return (
                  <tr key={js.id} style={{ borderBottom: '1px solid #1f2937' }}>
                    <td style={{ padding: '10px 12px', fontFamily: 'monospace', wordBreak: 'break-all' }}>{js.url}</td>
                    <td style={{ padding: '10px 12px' }}>{(js.size_bytes / 1024).toFixed(1)} KB</td>
                    <td style={{ padding: '10px 12px' }}>
                      {js.source_map_url ? <span style={{ color: '#34d399' }}>Detected</span> : <span style={{ color: '#6b7280' }}>None</span>}
                    </td>
                    <td style={{ padding: '10px 12px' }}>
                      <span style={{ color: '#60a5fa', fontWeight: 600 }}>{endpointsDiscovered.length} routes</span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab: Crawl Sessions */}
      {activeTab === 'crawls' && (
        <div className="glass-panel" style={{ borderRadius: '8px', overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px' }}>
            <thead>
              <tr style={{ background: 'rgba(31, 41, 55, 0.6)', borderBottom: '1px solid #374151', textAlign: 'left', color: '#9ca3af' }}>
                <th style={{ padding: '12px' }}>Crawl ID</th>
                <th style={{ padding: '12px' }}>Profile</th>
                <th style={{ padding: '12px' }}>Status</th>
                <th style={{ padding: '12px' }}>Pages Crawled</th>
                <th style={{ padding: '12px' }}>Discovered</th>
                <th style={{ padding: '12px' }}>Started</th>
                <th style={{ padding: '12px' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {crawls.map((c) => (
                <tr key={c.id} style={{ borderBottom: '1px solid #1f2937' }}>
                  <td style={{ padding: '10px 12px', fontFamily: 'monospace' }}>{c.id.substring(0, 8)}...</td>
                  <td style={{ padding: '10px 12px' }}>{c.profile}</td>
                  <td style={{ padding: '10px 12px' }}>{getStatusBadge(c.status)}</td>
                  <td style={{ padding: '10px 12px' }}>{c.pages_crawled} / {c.max_pages}</td>
                  <td style={{ padding: '10px 12px' }}>{c.urls_discovered}</td>
                  <td style={{ padding: '10px 12px', color: '#9ca3af' }}>{c.started_at ? new Date(c.started_at).toLocaleTimeString() : '—'}</td>
                  <td style={{ padding: '10px 12px', display: 'flex', gap: 8 }}>
                    <button
                      onClick={() => handleViewDelta(c.id)}
                      style={{
                        padding: '4px 8px',
                        borderRadius: '4px',
                        background: 'rgba(59, 130, 246, 0.2)',
                        border: '1px solid rgba(59, 130, 246, 0.4)',
                        color: '#60a5fa',
                        cursor: 'pointer',
                        fontSize: '12px',
                        display: 'flex',
                        alignItems: 'center',
                        gap: 4,
                      }}
                    >
                      <Eye size={12} /> Delta
                    </button>
                    {(c.status === 'RUNNING' || c.status === 'QUEUED') && (
                      <button
                        onClick={() => handleCancelCrawl(c.id)}
                        style={{
                          padding: '4px 8px',
                          borderRadius: '4px',
                          background: 'rgba(239, 68, 68, 0.2)',
                          border: '1px solid rgba(239, 68, 68, 0.4)',
                          color: '#f87171',
                          cursor: 'pointer',
                          fontSize: '12px',
                        }}
                      >
                        Cancel
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Delta Inspection Modal */}
      {selectedDelta && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'rgba(0,0,0,0.75)',
          backdropFilter: 'blur(4px)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 1000,
        }}>
          <div className="glass-panel" style={{ width: '700px', maxHeight: '85vh', overflowY: 'auto', padding: '24px', borderRadius: '12px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <h3 style={{ margin: 0, fontSize: '18px', fontWeight: 600 }}>
                Attack Surface Delta — Crawl {selectedCrawlId ? selectedCrawlId.substring(0, 8) : ''}
              </h3>
              <button
                onClick={() => setSelectedDelta(null)}
                style={{ background: 'none', border: 'none', color: '#9ca3af', cursor: 'pointer', fontSize: '18px' }}
              >
                ✕
              </button>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px', marginBottom: '20px' }}>
              <div style={{ background: 'rgba(16, 185, 129, 0.1)', border: '1px solid rgba(16, 185, 129, 0.3)', padding: '12px', borderRadius: 6 }}>
                <div style={{ fontWeight: 600, color: '#34d399', marginBottom: 4 }}>+ New Endpoints ({selectedDelta.new_endpoints.length})</div>
                <div style={{ fontSize: '12px', maxHeight: '120px', overflowY: 'auto', fontFamily: 'monospace' }}>
                  {selectedDelta.new_endpoints.length === 0 ? <span style={{ color: '#6b7280' }}>None</span> : selectedDelta.new_endpoints.map((ep, i) => <div key={i}>{ep}</div>)}
                </div>
              </div>
              <div style={{ background: 'rgba(245, 158, 11, 0.1)', border: '1px solid rgba(245, 158, 11, 0.3)', padding: '12px', borderRadius: 6 }}>
                <div style={{ fontWeight: 600, color: '#fbbf24', marginBottom: 4 }}>~ Changed Endpoints ({selectedDelta.changed_endpoints.length})</div>
                <div style={{ fontSize: '12px', maxHeight: '120px', overflowY: 'auto', fontFamily: 'monospace' }}>
                  {selectedDelta.changed_endpoints.length === 0 ? <span style={{ color: '#6b7280' }}>None</span> : selectedDelta.changed_endpoints.map((ep, i) => <div key={i}>{ep}</div>)}
                </div>
              </div>
            </div>

            <div style={{ background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.3)', padding: '12px', borderRadius: 6, marginBottom: '20px' }}>
              <div style={{ fontWeight: 600, color: '#f87171', marginBottom: 4 }}>- Conservatively Missing ({selectedDelta.missing_endpoints.length})</div>
              <div style={{ fontSize: '11px', color: '#9ca3af', marginBottom: 4 }}>Only recorded on COMPLETED crawls to prevent false removals.</div>
              <div style={{ fontSize: '12px', maxHeight: '120px', overflowY: 'auto', fontFamily: 'monospace' }}>
                {selectedDelta.missing_endpoints.length === 0 ? <span style={{ color: '#6b7280' }}>None</span> : selectedDelta.missing_endpoints.map((ep, i) => <div key={i}>{ep}</div>)}
              </div>
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
              <button
                onClick={() => setSelectedDelta(null)}
                style={{ padding: '8px 16px', background: '#374151', border: 'none', color: '#fff', borderRadius: 6, cursor: 'pointer' }}
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
