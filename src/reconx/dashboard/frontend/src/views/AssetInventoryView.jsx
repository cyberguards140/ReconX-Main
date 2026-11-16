import React, { useState, useEffect } from 'react';
import { 
  Database, 
  Search, 
  Filter, 
  ShieldCheck, 
  ShieldAlert, 
  HelpCircle, 
  RefreshCw, 
  ChevronLeft, 
  ChevronRight,
  Upload,
  Download,
  XCircle,
  Activity
} from 'lucide-react';
import { apiFetch } from '../api/client';
import { fetchAssets as apiFetchAssets } from '../api/assets';
import AssetDetailWorkspace from '../components/AssetDetailWorkspace';

export default function AssetInventoryView({ activeProjectId }) {
  const [assets, setAssets] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [loading, setLoading] = useState(false);
  const [search, setSearch] = useState('');
  const [typeFilter, setTypeFilter] = useState('');
  const [scopeFilter, setScopeFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [reEvaluating, setReEvaluating] = useState(false);
  const [selectedAsset, setSelectedAsset] = useState(null);

  const fetchAssets = async () => {
    if (!activeProjectId) return;
    setLoading(true);
    try {
      let dataItems = [];
      let dataTotal = 0;

      // Try Stage 369 endpoint first
      try {
        const res = await apiFetchAssets({
          projectId: activeProjectId,
          type: typeFilter,
          scopeStatus: scopeFilter,
          search: search.trim(),
          limit: 25,
          offset: (page - 1) * 25,
        });
        dataItems = res.items || [];
        dataTotal = res.total || 0;
      } catch {
        // Fallback to legacy project assets endpoint
        const params = new URLSearchParams();
        params.append('page', page);
        params.append('limit', 25);
        if (search.trim()) params.append('search', search.trim());
        if (typeFilter) params.append('type', typeFilter);
        if (scopeFilter) params.append('scope_status', scopeFilter);
        if (statusFilter) params.append('status', statusFilter);

        const res = await apiFetch(`/api/v1/projects/${activeProjectId}/assets?${params.toString()}`);
        if (res.ok) {
          const raw = await res.json();
          dataItems = raw.items || [];
          dataTotal = raw.total || 0;
        }
      }

      setAssets(dataItems);
      setTotal(dataTotal);
      setPages(Math.max(1, Math.ceil(dataTotal / 25)));

      if (dataItems.length > 0) {
        const curId = selectedAsset?.asset_id || selectedAsset?.id;
        const found = dataItems.find(a => (a.asset_id || a.id) === curId);
        setSelectedAsset(found || dataItems[0]);
      } else {
        setSelectedAsset(null);
      }
    } catch (e) {
      console.error("Failed to load assets", e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    setPage(1);
  }, [activeProjectId, search, typeFilter, scopeFilter, statusFilter]);

  useEffect(() => {
    fetchAssets();
  }, [activeProjectId, page, search, typeFilter, scopeFilter, statusFilter]);

  const handleReEvaluateScope = async () => {
    if (!activeProjectId) return;
    setReEvaluating(true);
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProjectId}/scope/re-evaluate`, {
        method: 'POST'
      });
      if (res.ok) {
        await fetchAssets();
      }
    } catch (e) {
      console.error("Re-evaluation failed", e);
    } finally {
      setReEvaluating(false);
    }
  };

  // Safe CSV export with formula injection escaping
  const handleExportCSV = () => {
    if (!assets.length) return;
    const sanitizeCsvField = (val) => {
      if (val === null || val === undefined) return '""';
      let str = String(val);
      const code = str.charCodeAt(0);
      if (code === 61 || code === 43 || code === 45 || code === 64 || code === 9 || code === 13) {
        str = "'" + str;
      }
      return '"' + str.replace(/"/g, '""') + '"';
    };

    const headers = ['Asset ID', 'Type', 'Value', 'Scope Status', 'Active Probing Allowed', 'Findings Count', 'Last Observed'];
    const rows = assets.map(a => [
      sanitizeCsvField(a.asset_id || a.id),
      sanitizeCsvField(a.asset_type),
      sanitizeCsvField(a.canonical_value || a.value),
      sanitizeCsvField(a.scope_status),
      sanitizeCsvField(a.can_execute_active_probes ? 'YES' : 'NO'),
      sanitizeCsvField(a.associated_finding_ids?.length || 0),
      sanitizeCsvField(a.last_observed_at || a.last_seen || ''),
    ]);

    const csvContent = [headers.join(','), ...rows.map(r => r.join(','))].join("\n");
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `horizon_assets_${activeProjectId}_${new Date().toISOString().slice(0, 10)}.csv`;
    link.click();
    URL.revokeObjectURL(url);
  };

  const renderScopeBadge = (scopeStatus) => {
    if (scopeStatus === 'IN_SCOPE') {
      return (
        <span className="badge badge-success" style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
          <ShieldCheck size={12} /> IN SCOPE
        </span>
      );
    } else if (scopeStatus === 'OUT_OF_SCOPE') {
      return (
        <span className="badge badge-danger" style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
          <ShieldAlert size={12} /> OUT OF SCOPE
        </span>
      );
    } else if (scopeStatus === 'EVALUATION_FAILED') {
      return (
        <span className="badge badge-danger" style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', background: 'rgba(239, 68, 68, 0.2)' }}>
          <XCircle size={12} /> EVAL FAILED
        </span>
      );
    }
    return (
      <span className="badge badge-warning" style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', background: 'rgba(234, 179, 8, 0.2)', color: '#facc15' }}>
        <HelpCircle size={12} /> UNKNOWN
      </span>
    );
  };

  if (!activeProjectId) {
    return (
      <div className="glass-panel" style={{ padding: '30px', textAlign: 'center' }}>
        <h3>Asset Inventory</h3>
        <p className="text-sm">Please select an active assessment project to view authorized assets.</p>
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '18px' }}>
      {/* Header Bar */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '10px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <h2>Asset Intelligence & Attack-Surface Inventory</h2>
            <span className="badge badge-info">Stage 369 Unified Model</span>
          </div>
          <p className="text-sm" style={{ marginTop: '2px', color: '#94a3b8' }}>
            Continuous discovery normalization, server-authoritative scope enforcement, and finding linkage.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '8px' }}>
          <button className="btn btn-secondary" onClick={handleExportCSV} title="Export CSV (Safe)">
            <Download size={14} /> Export CSV
          </button>
          <button 
            className="btn btn-secondary" 
            onClick={handleReEvaluateScope} 
            disabled={reEvaluating}
            style={{ display: 'flex', alignItems: 'center', gap: '6px' }}
          >
            <RefreshCw size={14} className={reEvaluating ? "animate-spin" : ""} />
            {reEvaluating ? "Evaluating Scope..." : "Re-evaluate Scope"}
          </button>
        </div>
      </div>

      {/* Filters Bar */}
      <div className="glass-panel" style={{ padding: '14px', display: 'flex', gap: '10px', flexWrap: 'wrap', alignItems: 'center' }}>
        <div style={{ position: 'relative', flex: 1, minWidth: '220px' }}>
          <Search size={15} color="#94a3b8" style={{ position: 'absolute', left: '12px', top: '10px' }} />
          <input
            className="input-field"
            style={{ paddingLeft: '34px', width: '100%' }}
            placeholder="Search asset hostnames, IPs, endpoints, or technologies..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>

        <select 
          className="input-field" 
          style={{ width: '150px', fontSize: '0.75rem' }} 
          value={typeFilter} 
          onChange={(e) => setTypeFilter(e.target.value)}
        >
          <option value="">All Asset Types</option>
          <option value="DOMAIN">DOMAIN</option>
          <option value="SUBDOMAIN">SUBDOMAIN</option>
          <option value="IP_ADDRESS">IP_ADDRESS</option>
          <option value="NETWORK_SERVICE">NETWORK_SERVICE</option>
          <option value="WEB_APPLICATION">WEB_APPLICATION</option>
          <option value="ENDPOINT">ENDPOINT</option>
          <option value="TECHNOLOGY">TECHNOLOGY</option>
        </select>

        <select 
          className="input-field" 
          style={{ width: '160px', fontSize: '0.75rem' }} 
          value={scopeFilter} 
          onChange={(e) => setScopeFilter(e.target.value)}
        >
          <option value="">All Scope States</option>
          <option value="IN_SCOPE">IN_SCOPE</option>
          <option value="OUT_OF_SCOPE">OUT_OF_SCOPE</option>
          <option value="UNKNOWN">UNKNOWN</option>
          <option value="EVALUATION_FAILED">EVALUATION_FAILED</option>
        </select>

        <button className="btn btn-secondary" onClick={fetchAssets} style={{ padding: '6px 10px' }}>
          <RefreshCw size={13} />
        </button>
      </div>

      {/* Master-Detail Layout */}
      <div style={{ display: 'grid', gridTemplateColumns: selectedAsset ? '1.15fr 1.85fr' : '1fr', gap: '18px' }}>
        {/* Left Column: Asset Catalog List */}
        <div className="glass-panel" style={{ padding: '16px', overflowX: 'auto' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
            <h3 style={{ fontSize: '0.9rem', margin: 0, display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Database size={15} color="#3b82f6" /> Discovered Assets ({total})
            </h3>
            <span className="text-xs" style={{ color: '#94a3b8' }}>
              Page {page} of {pages}
            </span>
          </div>

          {loading && assets.length === 0 ? (
            <p className="text-sm" style={{ padding: '24px', textAlign: 'center' }}>Loading asset inventory...</p>
          ) : assets.length === 0 ? (
            <div style={{ padding: '28px', textAlign: 'center', color: '#64748b' }}>
              <Database size={32} style={{ margin: '0 auto 8px auto', color: '#475569' }} />
              <p className="text-sm">No assets found matching the specified filter criteria.</p>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
              {assets.map((asset) => {
                const aId = asset.asset_id || asset.id;
                const isSelected = (selectedAsset?.asset_id || selectedAsset?.id) === aId;
                const val = asset.canonical_value || asset.value;
                const canProbe = asset.can_execute_active_probes;

                return (
                  <div
                    key={aId}
                    onClick={() => setSelectedAsset(asset)}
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
                      <span className="badge badge-info" style={{ fontSize: '0.675rem' }}>
                        {asset.asset_type}
                      </span>
                      {renderScopeBadge(asset.scope_status)}
                    </div>

                    <div style={{ fontSize: '0.875rem', fontWeight: 600, color: isSelected ? '#f8fafc' : '#e2e8f0', wordBreak: 'break-all', marginTop: '2px' }}>
                      {val}
                    </div>

                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '2px' }}>
                      <span className="text-xs" style={{ fontFamily: 'monospace', color: '#64748b' }}>
                        {aId}
                      </span>
                      {asset.associated_finding_ids?.length > 0 && (
                        <span className="badge badge-danger" style={{ fontSize: '0.65rem' }}>
                          {asset.associated_finding_ids.length} Findings
                        </span>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}

          {/* Pagination */}
          {pages > 1 && (
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '14px', paddingTop: '10px', borderTop: '1px solid rgba(255, 255, 255, 0.05)' }}>
              <button 
                className="btn btn-secondary" 
                disabled={page <= 1} 
                onClick={() => setPage(p => Math.max(1, p - 1))}
                style={{ padding: '4px 8px', fontSize: '0.75rem' }}
              >
                <ChevronLeft size={14} /> Prev
              </button>
              <span className="text-xs" style={{ color: '#94a3b8' }}>
                {page} / {pages}
              </span>
              <button 
                className="btn btn-secondary" 
                disabled={page >= pages} 
                onClick={() => setPage(p => Math.min(pages, p + 1))}
                style={{ padding: '4px 8px', fontSize: '0.75rem' }}
              >
                Next <ChevronRight size={14} />
              </button>
            </div>
          )}
        </div>

        {/* Right Column: Detail Workspace */}
        {selectedAsset ? (
          <AssetDetailWorkspace
            asset={selectedAsset}
            onAssetUpdated={fetchAssets}
            onClose={() => setSelectedAsset(null)}
          />
        ) : (
          <div className="glass-panel" style={{ padding: '36px', textAlign: 'center', color: '#64748b' }}>
            <Database size={36} style={{ margin: '0 auto 12px auto', color: '#475569' }} />
            <p>Select an asset from the inventory to inspect its attack-surface profile, scope boundary, and relationships.</p>
          </div>
        )}
      </div>
    </div>
  );
}
