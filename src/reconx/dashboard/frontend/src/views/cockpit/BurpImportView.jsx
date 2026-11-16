import React, { useState, useEffect } from 'react';
import {
  Upload,
  Download,
  FileText,
  CheckCircle,
  AlertTriangle,
  XCircle,
  RefreshCw,
  Search,
  Filter,
  Eye,
  Layers,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Lock,
  ArrowRight,
  Database,
  Fingerprint,
  Activity,
  Code,
  Globe,
  Clock,
  ChevronRight,
  Copy,
  Server,
  Package,
  CheckSquare,
  Square,
  Share2,
  FileCode
} from 'lucide-react';

const API_BASE = '/api/v1';

export default function BurpImportView({ activeProject }) {
  const projectId = activeProject?.id || activeProject?.target || 'default';

  // Navigation sub-tab
  const [activeSubTab, setActiveSubTab] = useState('transactions'); // 'transactions' | 'export_history'

  // Ingestion states
  const [selectedFile, setSelectedFile] = useState(null);
  const [rawText, setRawText] = useState('');
  const [isRawMode, setIsRawMode] = useState(false);
  const [detectedFormat, setDetectedFormat] = useState('BURP_XML');
  const [importing, setImporting] = useState(false);
  const [importProgress, setImportProgress] = useState(0);
  const [currentPhase, setCurrentPhase] = useState('');
  const [lastResult, setLastResult] = useState(null);
  const [importError, setImportError] = useState(null);

  // Transactions query & table states
  const [transactions, setTransactions] = useState([]);
  const [totalTxs, setTotalTxs] = useState(0);
  const [loadingTxs, setLoadingTxs] = useState(false);
  const [selectedTx, setSelectedTx] = useState(null);
  const [activeInspectorTab, setActiveInspectorTab] = useState('req_body');

  // Multi-selection for export
  const [selectedTxIds, setSelectedTxIds] = useState(new Set());

  // Filters
  const [filterMethod, setFilterMethod] = useState('');
  const [filterStatus, setFilterStatus] = useState('');
  const [filterScope, setFilterScope] = useState('');
  const [searchQuery, setSearchQuery] = useState('');

  // Export Modal states
  const [showExportModal, setShowExportModal] = useState(false);
  const [exportFormat, setExportFormat] = useState('BURP_XML');
  const [exportSanitize, setExportSanitize] = useState(false);
  const [customFilename, setCustomFilename] = useState('');
  const [exporting, setExporting] = useState(false);
  const [exportResult, setExportResult] = useState(null);
  const [exportError, setExportError] = useState(null);
  const [previewTxId, setPreviewTxId] = useState('');
  const [previewData, setPreviewData] = useState(null);
  const [loadingPreview, setLoadingPreview] = useState(false);

  // Export history states
  const [exportSessions, setExportSessions] = useState([]);
  const [loadingExports, setLoadingExports] = useState(false);

  // Auto-detect format on raw text change
  useEffect(() => {
    if (rawText) {
      if (rawText.trim().startsWith('<') || rawText.includes('<item')) {
        setDetectedFormat('BURP_XML');
      } else if (rawText.trim().startsWith('{') || rawText.trim().startsWith('[')) {
        setDetectedFormat('BURP_JSON');
      } else if (rawText.startsWith('GET') || rawText.startsWith('POST') || rawText.startsWith('HTTP/')) {
        setDetectedFormat('RAW_HTTP');
      }
    }
  }, [rawText]);

  // Fetch transactions on load and filter change
  const fetchTransactions = async () => {
    setLoadingTxs(true);
    try {
      const params = new URLSearchParams();
      params.append('project_id', projectId);
      if (filterMethod) params.append('method', filterMethod);
      if (filterStatus) params.append('status', filterStatus);
      if (filterScope) params.append('scope', filterScope);
      if (searchQuery) params.append('host', searchQuery);
      params.append('limit', '100');

      const res = await fetch(`${API_BASE}/http-transactions?${params.toString()}`);
      if (res.ok) {
        const data = await res.json();
        setTransactions(data.items || []);
        setTotalTxs(data.total || 0);
      }
    } catch (err) {
      console.error('Failed to load transactions:', err);
    } finally {
      setLoadingTxs(false);
    }
  };

  const fetchExportSessions = async () => {
    setLoadingExports(true);
    try {
      const res = await fetch(`${API_BASE}/exports?project_id=${projectId}&limit=50`);
      if (res.ok) {
        const data = await res.json();
        setExportSessions(data.items || []);
      }
    } catch (err) {
      console.error('Failed to load export sessions:', err);
    } finally {
      setLoadingExports(false);
    }
  };

  useEffect(() => {
    fetchTransactions();
  }, [projectId, filterMethod, filterStatus, filterScope]);

  useEffect(() => {
    if (activeSubTab === 'export_history') {
      fetchExportSessions();
    }
  }, [activeSubTab, projectId]);

  // Handle Import Execution
  const handleExecuteImport = async () => {
    setImporting(true);
    setImportProgress(10);
    setCurrentPhase('PARSING & FORMAT DETECTION');
    setImportError(null);
    setLastResult(null);

    try {
      let res;
      if (selectedFile) {
        const formData = new FormData();
        formData.append('file', selectedFile);
        formData.append('project_id', projectId);
        if (detectedFormat) formData.append('format', detectedFormat);

        setImportProgress(35);
        setCurrentPhase('VALIDATING & DECOMPRESSING PAYLOADS');

        res = await fetch(`${API_BASE}/imports/burp`, {
          method: 'POST',
          body: formData,
        });
      } else if (rawText.trim()) {
        setImportProgress(50);
        setCurrentPhase('NORMALIZING & SCOPE EVALUATION');

        res = await fetch(`${API_BASE}/imports/burp`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            content: rawText,
            filename: 'pasted_capture',
            project_id: projectId,
            format: detectedFormat,
          }),
        });
      } else {
        throw new Error('Please select a Burp export file or paste raw capture text.');
      }

      setImportProgress(85);
      setCurrentPhase('PERSISTING & EMITTING EVENTS');

      if (!res.ok) {
        const errJson = await res.json();
        throw new Error(errJson.detail || 'Import failed.');
      }

      const resultData = await res.json();
      setImportProgress(100);
      setCurrentPhase('COMPLETED');
      setLastResult(resultData.summary || resultData);
      setSelectedFile(null);
      setRawText('');
      await fetchTransactions();
    } catch (err) {
      setImportError(err.message || 'Import error');
    } finally {
      setImporting(false);
    }
  };

  // Selection handlers
  const toggleSelectAll = () => {
    if (selectedTxIds.size === transactions.length) {
      setSelectedTxIds(new Set());
    } else {
      setSelectedTxIds(new Set(transactions.map((t) => t.transaction_id)));
    }
  };

  const toggleSelectTx = (txId) => {
    const next = new Set(selectedTxIds);
    if (next.has(txId)) {
      next.delete(txId);
    } else {
      next.add(txId);
    }
    setSelectedTxIds(next);
  };

  // Open Export Modal
  const openExportModalForSelected = () => {
    if (selectedTxIds.size === 0) return;
    const firstId = Array.from(selectedTxIds)[0];
    setPreviewTxId(firstId);
    setExportResult(null);
    setExportError(null);
    setShowExportModal(true);
    fetchPreview(firstId, exportFormat, exportSanitize);
  };

  const openExportModalForSingle = (txId) => {
    setSelectedTxIds(new Set([txId]));
    setPreviewTxId(txId);
    setExportResult(null);
    setExportError(null);
    setShowExportModal(true);
    fetchPreview(txId, exportFormat, exportSanitize);
  };

  // Live Request Preview
  const fetchPreview = async (txId, fmt, sanitize) => {
    if (!txId) return;
    setLoadingPreview(true);
    try {
      const mode = sanitize ? 'SANITIZE' : 'PRESERVE';
      const res = await fetch(`${API_BASE}/exports/preview/${txId}?format=${fmt}&sanitization_mode=${mode}`);
      if (res.ok) {
        const data = await res.json();
        setPreviewData(data);
      }
    } catch (err) {
      console.error('Failed to generate preview:', err);
    } finally {
      setLoadingPreview(false);
    }
  };

  const handleFormatChange = (newFmt) => {
    setExportFormat(newFmt);
    fetchPreview(previewTxId, newFmt, exportSanitize);
  };

  const handleSanitizeChange = (newSanitize) => {
    setExportSanitize(newSanitize);
    fetchPreview(previewTxId, exportFormat, newSanitize);
  };

  // Execute Export
  const handleExecuteExport = async () => {
    setExporting(true);
    setExportError(null);
    setExportResult(null);

    try {
      const ids = Array.from(selectedTxIds);
      const payload = {
        transaction_ids: ids,
        format: exportFormat,
        sanitization_mode: exportSanitize ? 'SANITIZE' : 'PRESERVE',
        project_id: projectId,
        filename: customFilename.trim() || undefined,
        include_responses: true,
      };

      const res = await fetch(`${API_BASE}/exports/burp`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });

      if (!res.ok) {
        const errJson = await res.json();
        throw new Error(errJson.detail || 'Export request failed');
      }

      const data = await res.json();
      setExportResult(data);
      // Refresh exports if on history tab
      fetchExportSessions();
    } catch (err) {
      setExportError(err.message || 'Export error');
    } finally {
      setExporting(false);
    }
  };

  return (
    <div style={{ padding: '24px', backgroundColor: '#0f172a', minHeight: '100vh', color: '#e2e8f0', fontFamily: 'Inter, system-ui, sans-serif' }}>
      {/* Breadcrumb & Header */}
      <div style={{ marginBottom: '24px', borderBottom: '1px solid #1e293b', paddingBottom: '16px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '13px', color: '#94a3b8', marginBottom: '8px' }}>
          <span>Research</span>
          <ChevronRight size={14} />
          <span>Imports / Exports</span>
          <ChevronRight size={14} />
          <span style={{ color: '#818cf8', fontWeight: '600' }}>Burp Suite Intelligence</span>
        </div>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <div style={{ padding: '10px', borderRadius: '10px', backgroundColor: '#312e81', border: '1px solid #4338ca' }}>
              <Layers size={26} color="#a5b4fc" />
            </div>
            <div>
              <h1 style={{ fontSize: '22px', fontWeight: '700', color: '#f8fafc', margin: 0 }}>Burp Import & Export Intelligence</h1>
              <p style={{ fontSize: '13px', color: '#94a3b8', margin: '4px 0 0 0' }}>
                Burp Import Intelligence & Burp Export Intelligence: Loss-minimizing Ingestion & Burp-compatible Wire Reconstruction (Phases 161 & 162).
              </p>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <div style={{ backgroundColor: '#1e1b4b', border: '1px solid #4338ca', padding: '6px 12px', borderRadius: '6px', fontSize: '12px', color: '#c7d2fe', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <ShieldAlert size={14} color="#f43f5e" />
              <span style={{ fontWeight: '600' }}>INVARIANT:</span> DISCOVERED ≠ AUTHORIZED
            </div>

            {selectedTxIds.size > 0 && (
              <button
                onClick={openExportModalForSelected}
                style={{
                  backgroundColor: '#4f46e5',
                  color: '#ffffff',
                  border: 'none',
                  borderRadius: '6px',
                  padding: '8px 16px',
                  fontSize: '13px',
                  fontWeight: '600',
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  boxShadow: '0 4px 12px rgba(79, 70, 229, 0.4)'
                }}
              >
                <Download size={14} />
                Export to Burp ({selectedTxIds.size})
              </button>
            )}
          </div>
        </div>

        {/* Sub-Navigation Tabs */}
        <div style={{ display: 'flex', gap: '8px', marginTop: '16px' }}>
          <button
            onClick={() => setActiveSubTab('transactions')}
            style={{
              padding: '6px 14px',
              borderRadius: '6px',
              border: 'none',
              backgroundColor: activeSubTab === 'transactions' ? '#312e81' : 'transparent',
              color: activeSubTab === 'transactions' ? '#c7d2fe' : '#94a3b8',
              fontSize: '13px',
              fontWeight: '600',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px'
            }}
          >
            <Database size={14} />
            Ingestion & Transactions ({totalTxs})
          </button>
          <button
            onClick={() => setActiveSubTab('export_history')}
            style={{
              padding: '6px 14px',
              borderRadius: '6px',
              border: 'none',
              backgroundColor: activeSubTab === 'export_history' ? '#312e81' : 'transparent',
              color: activeSubTab === 'export_history' ? '#c7d2fe' : '#94a3b8',
              fontSize: '13px',
              fontWeight: '600',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px'
            }}
          >
            <Download size={14} />
            Export History
          </button>
        </div>
      </div>

      {activeSubTab === 'transactions' && (
        <>
          {/* KPI Dashboard */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px', marginBottom: '24px' }}>
            <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', color: '#94a3b8', fontSize: '12px' }}>
                <span>TOTAL TRANSACTIONS</span>
                <Database size={16} color="#818cf8" />
              </div>
              <div style={{ fontSize: '24px', fontWeight: '700', color: '#f8fafc', marginTop: '8px' }}>
                {totalTxs}
              </div>
              <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Active Project Scope</div>
            </div>

            <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', color: '#94a3b8', fontSize: '12px' }}>
                <span>IN-SCOPE CAPTURES</span>
                <ShieldCheck size={16} color="#34d399" />
              </div>
              <div style={{ fontSize: '24px', fontWeight: '700', color: '#34d399', marginTop: '8px' }}>
                {transactions.filter((t) => t.scope_state === 'IN_SCOPE').length}
              </div>
              <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Verified Against Scope Rules</div>
            </div>

            <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', color: '#94a3b8', fontSize: '12px' }}>
                <span>AUTH CONTEXTS</span>
                <Lock size={16} color="#a5b4fc" />
              </div>
              <div style={{ fontSize: '24px', fontWeight: '700', color: '#a5b4fc', marginTop: '8px' }}>
                {transactions.filter((t) => t.auth_context_hash && t.auth_context_hash !== 'NO_AUTH').length}
              </div>
              <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Authenticated Requests</div>
            </div>

            <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', color: '#94a3b8', fontSize: '12px' }}>
                <span>SELECTED FOR EXPORT</span>
                <CheckSquare size={16} color="#fbbf24" />
              </div>
              <div style={{ fontSize: '24px', fontWeight: '700', color: '#fbbf24', marginTop: '8px' }}>
                {selectedTxIds.size}
              </div>
              <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Ready for Burp Egress</div>
            </div>
          </div>

          {/* Ingestion Console Panel */}
          <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '20px', marginBottom: '24px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Upload size={18} color="#818cf8" />
                <h2 style={{ fontSize: '16px', fontWeight: '600', color: '#f8fafc', margin: 0 }}>Ingest Traffic Capture</h2>
              </div>
              <div style={{ display: 'flex', gap: '8px' }}>
                <button
                  onClick={() => setIsRawMode(false)}
                  style={{
                    backgroundColor: !isRawMode ? '#312e81' : '#0f172a',
                    color: !isRawMode ? '#c7d2fe' : '#94a3b8',
                    border: '1px solid #334155',
                    borderRadius: '6px',
                    padding: '6px 12px',
                    fontSize: '12px',
                    cursor: 'pointer'
                  }}
                >
                  File Upload (.xml / .json)
                </button>
                <button
                  onClick={() => setIsRawMode(true)}
                  style={{
                    backgroundColor: isRawMode ? '#312e81' : '#0f172a',
                    color: isRawMode ? '#c7d2fe' : '#94a3b8',
                    border: '1px solid #334155',
                    borderRadius: '6px',
                    padding: '6px 12px',
                    fontSize: '12px',
                    cursor: 'pointer'
                  }}
                >
                  Paste Raw / HTTP Stream
                </button>
              </div>
            </div>

            {!isRawMode ? (
              <div
                style={{
                  border: '2px dashed #4338ca',
                  borderRadius: '8px',
                  padding: '32px',
                  textAlign: 'center',
                  backgroundColor: '#0f172a',
                  marginBottom: '16px'
                }}
              >
                <Upload size={32} color="#818cf8" style={{ margin: '0 auto 12px auto' }} />
                <p style={{ fontSize: '14px', color: '#f8fafc', margin: '0 0 4px 0', fontWeight: '500' }}>
                  {selectedFile ? selectedFile.name : 'Select or drop a Burp Suite export file'}
                </p>
                <p style={{ fontSize: '12px', color: '#94a3b8', margin: '0 0 16px 0' }}>
                  Supports Burp XML exports, JSON exports, and raw HTTP transaction files up to 100 MB
                </p>
                <label
                  style={{
                    backgroundColor: '#4f46e5',
                    color: '#fff',
                    padding: '8px 16px',
                    borderRadius: '6px',
                    fontSize: '12px',
                    fontWeight: '600',
                    cursor: 'pointer',
                    display: 'inline-block'
                  }}
                >
                  Browse Files
                  <input
                    type="file"
                    style={{ display: 'none' }}
                    onChange={(e) => setSelectedFile(e.target.files[0])}
                    accept=".xml,.json,.txt,.http"
                  />
                </label>
              </div>
            ) : (
              <div style={{ marginBottom: '16px' }}>
                <textarea
                  value={rawText}
                  onChange={(e) => setRawText(e.target.value)}
                  placeholder="Paste Burp XML (<items>...), JSON export, or raw HTTP request/response stream..."
                  rows={8}
                  style={{
                    width: '100%',
                    backgroundColor: '#0f172a',
                    border: '1px solid #334155',
                    borderRadius: '6px',
                    padding: '12px',
                    color: '#e2e8f0',
                    fontFamily: 'monospace',
                    fontSize: '12px',
                    boxSizing: 'border-box'
                  }}
                />
              </div>
            )}

            {/* Live Progress Bar */}
            {importing && (
              <div style={{ marginBottom: '16px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', color: '#818cf8', marginBottom: '6px' }}>
                  <span>{currentPhase}</span>
                  <span>{importProgress}%</span>
                </div>
                <div style={{ height: '8px', backgroundColor: '#0f172a', borderRadius: '4px', overflow: 'hidden' }}>
                  <div
                    style={{
                      height: '100%',
                      width: `${importProgress}%`,
                      backgroundColor: '#6366f1',
                      transition: 'width 0.3s ease-in-out'
                    }}
                  />
                </div>
              </div>
            )}

            {importError && (
              <div style={{ backgroundColor: 'rgba(239, 68, 68, 0.15)', border: '1px solid #ef4444', borderRadius: '6px', padding: '12px', color: '#fca5a5', fontSize: '13px', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <AlertTriangle size={18} />
                <span>{importError}</span>
              </div>
            )}

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px' }}>
              <button
                onClick={handleExecuteImport}
                disabled={importing || (!selectedFile && !rawText.trim())}
                style={{
                  backgroundColor: importing ? '#475569' : '#4f46e5',
                  color: '#ffffff',
                  border: 'none',
                  borderRadius: '6px',
                  padding: '8px 20px',
                  fontSize: '13px',
                  fontWeight: '600',
                  cursor: importing ? 'not-allowed' : 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px'
                }}
              >
                {importing ? (
                  <>
                    <RefreshCw size={14} style={{ animation: 'spin 1s linear infinite' }} />
                    Processing Ingestion...
                  </>
                ) : (
                  <>
                    <Upload size={14} />
                    Execute Import
                  </>
                )}
              </button>
            </div>
          </div>

          {/* Transactions Explorer */}
          <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '20px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Database size={18} color="#818cf8" />
                <h2 style={{ fontSize: '16px', fontWeight: '600', color: '#f8fafc', margin: 0 }}>
                  Captured HTTP Transactions ({totalTxs})
                </h2>
              </div>

              <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                <div style={{ position: 'relative' }}>
                  <Search size={14} color="#94a3b8" style={{ position: 'absolute', left: '10px', top: '10px' }} />
                  <input
                    type="text"
                    placeholder="Search host or path..."
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && fetchTransactions()}
                    style={{
                      backgroundColor: '#0f172a',
                      border: '1px solid #334155',
                      borderRadius: '6px',
                      color: '#fff',
                      padding: '6px 12px 6px 30px',
                      fontSize: '12px',
                      width: '200px'
                    }}
                  />
                </div>

                <select
                  value={filterMethod}
                  onChange={(e) => setFilterMethod(e.target.value)}
                  style={{ backgroundColor: '#0f172a', border: '1px solid #334155', color: '#fff', borderRadius: '6px', padding: '6px 10px', fontSize: '12px' }}
                >
                  <option value="">All Methods</option>
                  <option value="GET">GET</option>
                  <option value="POST">POST</option>
                  <option value="PUT">PUT</option>
                  <option value="DELETE">DELETE</option>
                  <option value="PATCH">PATCH</option>
                </select>

                <select
                  value={filterScope}
                  onChange={(e) => setFilterScope(e.target.value)}
                  style={{ backgroundColor: '#0f172a', border: '1px solid #334155', color: '#fff', borderRadius: '6px', padding: '6px 10px', fontSize: '12px' }}
                >
                  <option value="">All Scopes</option>
                  <option value="IN_SCOPE">In-Scope Only</option>
                  <option value="OUT_OF_SCOPE">Out-of-Scope Only</option>
                </select>

                <button
                  onClick={fetchTransactions}
                  style={{ backgroundColor: '#0f172a', border: '1px solid #334155', color: '#fff', borderRadius: '6px', padding: '6px 12px', fontSize: '12px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '4px' }}
                >
                  <RefreshCw size={12} />
                  Refresh
                </button>
              </div>
            </div>

            {/* Selection Bar */}
            {selectedTxIds.size > 0 && (
              <div style={{ backgroundColor: '#312e81', border: '1px solid #4338ca', borderRadius: '6px', padding: '10px 16px', marginBottom: '16px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontSize: '13px', color: '#e0e7ff', fontWeight: '500' }}>
                  Selected <strong>{selectedTxIds.size}</strong> transaction{selectedTxIds.size > 1 ? 's' : ''}
                </span>
                <div style={{ display: 'flex', gap: '8px' }}>
                  <button
                    onClick={openExportModalForSelected}
                    style={{
                      backgroundColor: '#6366f1',
                      color: '#ffffff',
                      border: 'none',
                      borderRadius: '4px',
                      padding: '6px 14px',
                      fontSize: '12px',
                      fontWeight: '600',
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '6px'
                    }}
                  >
                    <Download size={13} />
                    Export to Burp Suite
                  </button>
                  <button
                    onClick={() => setSelectedTxIds(new Set())}
                    style={{
                      backgroundColor: 'transparent',
                      color: '#c7d2fe',
                      border: '1px solid #4338ca',
                      borderRadius: '4px',
                      padding: '6px 12px',
                      fontSize: '12px',
                      cursor: 'pointer'
                    }}
                  >
                    Clear Selection
                  </button>
                </div>
              </div>
            )}

            {/* Transactions Table */}
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '12px' }}>
                <thead>
                  <tr style={{ borderBottom: '1px solid #334155', textAlign: 'left', color: '#94a3b8' }}>
                    <th style={{ padding: '10px 8px', width: '32px' }}>
                      <input
                        type="checkbox"
                        checked={transactions.length > 0 && selectedTxIds.size === transactions.length}
                        onChange={toggleSelectAll}
                        style={{ cursor: 'pointer' }}
                      />
                    </th>
                    <th style={{ padding: '10px 8px' }}>Method</th>
                    <th style={{ padding: '10px 8px' }}>Status</th>
                    <th style={{ padding: '10px 8px' }}>Host</th>
                    <th style={{ padding: '10px 8px' }}>Path</th>
                    <th style={{ padding: '10px 8px' }}>Content-Type</th>
                    <th style={{ padding: '10px 8px' }}>Scope State</th>
                    <th style={{ padding: '10px 8px' }}>Auth / Flags</th>
                    <th style={{ padding: '10px 8px', textAlign: 'right' }}>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {loadingTxs ? (
                    <tr>
                      <td colSpan={9} style={{ textAlign: 'center', padding: '32px', color: '#94a3b8' }}>
                        Loading transactions...
                      </td>
                    </tr>
                  ) : transactions.length === 0 ? (
                    <tr>
                      <td colSpan={9} style={{ textAlign: 'center', padding: '32px', color: '#94a3b8' }}>
                        No HTTP transactions found. Ingest a Burp export above to begin analysis.
                      </td>
                    </tr>
                  ) : (
                    transactions.map((tx) => {
                      const is2xx = tx.response_status && tx.response_status >= 200 && tx.response_status < 300;
                      const is4xx = tx.response_status && tx.response_status >= 400 && tx.response_status < 500;
                      const is5xx = tx.response_status && tx.response_status >= 500;
                      const isSelected = selectedTxIds.has(tx.transaction_id);

                      return (
                        <tr
                          key={tx.transaction_id}
                          style={{
                            borderBottom: '1px solid #1e293b',
                            backgroundColor: isSelected ? 'rgba(99, 102, 241, 0.12)' : selectedTx?.transaction_id === tx.transaction_id ? '#1e1b4b' : 'transparent',
                            cursor: 'pointer'
                          }}
                          onClick={() => setSelectedTx(tx)}
                        >
                          <td style={{ padding: '8px' }} onClick={(e) => e.stopPropagation()}>
                            <input
                              type="checkbox"
                              checked={isSelected}
                              onChange={() => toggleSelectTx(tx.transaction_id)}
                              style={{ cursor: 'pointer' }}
                            />
                          </td>
                          <td style={{ padding: '8px' }}>
                            <span style={{
                              backgroundColor: tx.method === 'GET' ? 'rgba(59, 130, 246, 0.15)' :
                                               tx.method === 'POST' ? 'rgba(16, 185, 129, 0.15)' :
                                               tx.method === 'DELETE' ? 'rgba(239, 68, 68, 0.15)' : 'rgba(245, 158, 11, 0.15)',
                              color: tx.method === 'GET' ? '#60a5fa' :
                                     tx.method === 'POST' ? '#34d399' :
                                     tx.method === 'DELETE' ? '#f87171' : '#fbbf24',
                              padding: '2px 6px',
                              borderRadius: '4px',
                              fontWeight: '700',
                              fontSize: '11px'
                            }}>
                              {tx.method}
                            </span>
                          </td>
                          <td style={{ padding: '8px' }}>
                            <span style={{
                              color: is2xx ? '#34d399' : is4xx ? '#fbbf24' : is5xx ? '#f87171' : '#94a3b8',
                              fontWeight: '600'
                            }}>
                              {tx.response_status || '---'}
                            </span>
                          </td>
                          <td style={{ padding: '8px', color: '#38bdf8', fontWeight: '500' }}>
                            {tx.host}:{tx.port}
                          </td>
                          <td style={{ padding: '8px', color: '#f1f5f9', maxWidth: '260px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                            {tx.path}
                          </td>
                          <td style={{ padding: '8px', color: '#94a3b8' }}>
                            {tx.content_type || '---'}
                          </td>
                          <td style={{ padding: '8px' }}>
                            <span style={{
                              backgroundColor: tx.scope_state === 'IN_SCOPE' ? 'rgba(16, 185, 129, 0.15)' : 'rgba(239, 68, 68, 0.15)',
                              color: tx.scope_state === 'IN_SCOPE' ? '#34d399' : '#f87171',
                              padding: '2px 6px',
                              borderRadius: '4px',
                              fontSize: '11px',
                              fontWeight: '600'
                            }}>
                              {tx.scope_state}
                            </span>
                          </td>
                          <td style={{ padding: '8px' }}>
                            <div style={{ display: 'flex', gap: '4px' }}>
                              {tx.auth_context_hash !== 'NO_AUTH' && (
                                <span style={{ backgroundColor: '#312e81', color: '#a5b4fc', padding: '1px 4px', borderRadius: '3px', fontSize: '10px' }}>
                                  AUTH
                                </span>
                              )}
                              {tx.is_duplicate && (
                                <span style={{ backgroundColor: '#78350f', color: '#fde68a', padding: '1px 4px', borderRadius: '3px', fontSize: '10px' }}>
                                  DUP
                                </span>
                              )}
                              {tx.is_binary_response && (
                                <span style={{ backgroundColor: '#374151', color: '#9ca3af', padding: '1px 4px', borderRadius: '3px', fontSize: '10px' }}>
                                  BIN
                                </span>
                              )}
                            </div>
                          </td>
                          <td style={{ padding: '8px', textAlign: 'right' }}>
                            <div style={{ display: 'inline-flex', gap: '6px' }}>
                              <button
                                onClick={(e) => {
                                  e.stopPropagation();
                                  openExportModalForSingle(tx.transaction_id);
                                }}
                                title="Export transaction to Burp"
                                style={{
                                  backgroundColor: '#1e1b4b',
                                  border: '1px solid #4338ca',
                                  color: '#c7d2fe',
                                  borderRadius: '4px',
                                  padding: '4px 8px',
                                  fontSize: '11px',
                                  cursor: 'pointer',
                                  display: 'inline-flex',
                                  alignItems: 'center',
                                  gap: '4px'
                                }}
                              >
                                <Download size={11} />
                                Export
                              </button>
                              <button
                                onClick={(e) => {
                                  e.stopPropagation();
                                  setSelectedTx(tx);
                                }}
                                style={{
                                  backgroundColor: '#334155',
                                  border: 'none',
                                  color: '#e2e8f0',
                                  borderRadius: '4px',
                                  padding: '4px 8px',
                                  fontSize: '11px',
                                  cursor: 'pointer',
                                  display: 'inline-flex',
                                  alignItems: 'center',
                                  gap: '4px'
                                }}
                              >
                                <Eye size={12} />
                                Inspect
                              </button>
                            </div>
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}

      {/* Export History Sub-Tab */}
      {activeSubTab === 'export_history' && (
        <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '20px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Download size={18} color="#818cf8" />
              <h2 style={{ fontSize: '16px', fontWeight: '600', color: '#f8fafc', margin: 0 }}>
                Burp Export Sessions ({exportSessions.length})
              </h2>
            </div>
            <button
              onClick={fetchExportSessions}
              style={{ backgroundColor: '#0f172a', border: '1px solid #334155', color: '#fff', borderRadius: '6px', padding: '6px 12px', fontSize: '12px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '4px' }}
            >
              <RefreshCw size={12} />
              Refresh
            </button>
          </div>

          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '12px' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid #334155', textAlign: 'left', color: '#94a3b8' }}>
                  <th style={{ padding: '10px 8px' }}>Export ID</th>
                  <th style={{ padding: '10px 8px' }}>Filename</th>
                  <th style={{ padding: '10px 8px' }}>Format</th>
                  <th style={{ padding: '10px 8px' }}>Status</th>
                  <th style={{ padding: '10px 8px' }}>Exported / Total</th>
                  <th style={{ padding: '10px 8px' }}>Sanitized</th>
                  <th style={{ padding: '10px 8px' }}>Created At</th>
                  <th style={{ padding: '10px 8px', textAlign: 'right' }}>Action</th>
                </tr>
              </thead>
              <tbody>
                {loadingExports ? (
                  <tr>
                    <td colSpan={8} style={{ textAlign: 'center', padding: '32px', color: '#94a3b8' }}>
                      Loading exports...
                    </td>
                  </tr>
                ) : exportSessions.length === 0 ? (
                  <tr>
                    <td colSpan={8} style={{ textAlign: 'center', padding: '32px', color: '#94a3b8' }}>
                      No exports generated yet. Select transactions from the explorer to export.
                    </td>
                  </tr>
                ) : (
                  exportSessions.map((exp) => (
                    <tr key={exp.export_id} style={{ borderBottom: '1px solid #1e293b' }}>
                      <td style={{ padding: '8px', color: '#818cf8', fontWeight: '500' }}>
                        {exp.export_id}
                      </td>
                      <td style={{ padding: '8px', color: '#f8fafc' }}>
                        {exp.filename}
                      </td>
                      <td style={{ padding: '8px' }}>
                        <span style={{ backgroundColor: '#312e81', color: '#c7d2fe', padding: '2px 6px', borderRadius: '4px', fontSize: '11px' }}>
                          {exp.format}
                        </span>
                      </td>
                      <td style={{ padding: '8px' }}>
                        <span style={{
                          backgroundColor: exp.status === 'COMPLETED' ? 'rgba(16, 185, 129, 0.15)' : 'rgba(239, 68, 68, 0.15)',
                          color: exp.status === 'COMPLETED' ? '#34d399' : '#f87171',
                          padding: '2px 6px',
                          borderRadius: '4px',
                          fontWeight: '600'
                        }}>
                          {exp.status}
                        </span>
                      </td>
                      <td style={{ padding: '8px', fontWeight: '600' }}>
                        {exp.exported_count} / {exp.total_requested}
                      </td>
                      <td style={{ padding: '8px' }}>
                        {exp.sanitized_count > 0 ? (
                          <span style={{ color: '#fbbf24', fontWeight: '500' }}>Yes ({exp.sanitized_count})</span>
                        ) : (
                          <span style={{ color: '#94a3b8' }}>No (Preserved)</span>
                        )}
                      </td>
                      <td style={{ padding: '8px', color: '#94a3b8' }}>
                        {new Date(exp.started_at).toLocaleString()}
                      </td>
                      <td style={{ padding: '8px', textAlign: 'right' }}>
                        <a
                          href={`${API_BASE}/exports/${exp.export_id}/download`}
                          target="_blank"
                          rel="noreferrer"
                          style={{
                            backgroundColor: '#4f46e5',
                            color: '#fff',
                            textDecoration: 'none',
                            padding: '4px 10px',
                            borderRadius: '4px',
                            fontSize: '11px',
                            fontWeight: '600',
                            display: 'inline-flex',
                            alignItems: 'center',
                            gap: '4px'
                          }}
                        >
                          <Download size={12} />
                          Download
                        </a>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Export Configuration Modal */}
      {showExportModal && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          backgroundColor: 'rgba(0, 0, 0, 0.75)',
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          zIndex: 3000,
          backdropFilter: 'blur(4px)'
        }}>
          <div style={{
            backgroundColor: '#1e293b',
            border: '1px solid #4338ca',
            borderRadius: '10px',
            width: '740px',
            maxHeight: '90vh',
            display: 'flex',
            flexDirection: 'column',
            boxShadow: '0 20px 40px rgba(0, 0, 0, 0.6)'
          }}>
            {/* Modal Header */}
            <div style={{ padding: '16px 20px', borderBottom: '1px solid #334155', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <div style={{ padding: '6px', borderRadius: '6px', backgroundColor: '#312e81' }}>
                  <Download size={18} color="#a5b4fc" />
                </div>
                <div>
                  <h3 style={{ margin: 0, fontSize: '16px', color: '#f8fafc', fontWeight: '600' }}>Export to Burp Suite</h3>
                  <p style={{ margin: '2px 0 0 0', fontSize: '12px', color: '#94a3b8' }}>
                    Reconstruct and egress {selectedTxIds.size} transaction{selectedTxIds.size > 1 ? 's' : ''} for manual research.
                  </p>
                </div>
              </div>
              <button
                onClick={() => setShowExportModal(false)}
                style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
              >
                <XCircle size={20} />
              </button>
            </div>

            {/* Modal Body */}
            <div style={{ padding: '20px', overflowY: 'auto', flex: 1 }}>
              {/* Scope & Authorization Reminder */}
              <div style={{ backgroundColor: '#1e1b4b', border: '1px solid #4338ca', borderRadius: '6px', padding: '10px 14px', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '10px' }}>
                <ShieldAlert size={18} color="#f43f5e" />
                <div style={{ fontSize: '12px', color: '#e0e7ff' }}>
                  <strong>Rigid Invariant:</strong> DISCOVERED ≠ AUTHORIZED. Exporting traffic to Burp Suite is evidence egress for manual research. It does NOT authorize automated active scanning.
                </div>
              </div>

              {/* Format Selection */}
              <div style={{ marginBottom: '16px' }}>
                <label style={{ display: 'block', fontSize: '12px', fontWeight: '600', color: '#cbd5e1', marginBottom: '6px' }}>
                  Export Format
                </label>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '10px' }}>
                  <div
                    onClick={() => handleFormatChange('BURP_XML')}
                    style={{
                      border: exportFormat === 'BURP_XML' ? '2px solid #6366f1' : '1px solid #334155',
                      backgroundColor: exportFormat === 'BURP_XML' ? '#312e81' : '#0f172a',
                      borderRadius: '6px',
                      padding: '12px',
                      cursor: 'pointer'
                    }}
                  >
                    <div style={{ fontWeight: '600', fontSize: '13px', color: '#f8fafc', marginBottom: '4px' }}>Burp XML (.xml)</div>
                    <div style={{ fontSize: '11px', color: '#94a3b8' }}>Standard Burp Suite capture format with request, response, and provenance.</div>
                  </div>

                  <div
                    onClick={() => handleFormatChange('RAW_HTTP')}
                    style={{
                      border: exportFormat === 'RAW_HTTP' ? '2px solid #6366f1' : '1px solid #334155',
                      backgroundColor: exportFormat === 'RAW_HTTP' ? '#312e81' : '#0f172a',
                      borderRadius: '6px',
                      padding: '12px',
                      cursor: 'pointer'
                    }}
                  >
                    <div style={{ fontWeight: '600', fontSize: '13px', color: '#f8fafc', marginBottom: '4px' }}>Raw HTTP (.http)</div>
                    <div style={{ fontSize: '11px', color: '#94a3b8' }}>RFC 7230 request wire format for Burp Repeater, curl, and raw sockets.</div>
                  </div>

                  <div
                    onClick={() => handleFormatChange('BATCH_ARCHIVE')}
                    style={{
                      border: exportFormat === 'BATCH_ARCHIVE' ? '2px solid #6366f1' : '1px solid #334155',
                      backgroundColor: exportFormat === 'BATCH_ARCHIVE' ? '#312e81' : '#0f172a',
                      borderRadius: '6px',
                      padding: '12px',
                      cursor: 'pointer'
                    }}
                  >
                    <div style={{ fontWeight: '600', fontSize: '13px', color: '#f8fafc', marginBottom: '4px' }}>Batch Archive (.zip)</div>
                    <div style={{ fontSize: '11px', color: '#94a3b8' }}>ZIP package containing XML, individual .http requests, and manifest.json.</div>
                  </div>
                </div>
              </div>

              {/* Sensitive Data Handling Policy */}
              <div style={{ marginBottom: '16px' }}>
                <label style={{ display: 'block', fontSize: '12px', fontWeight: '600', color: '#cbd5e1', marginBottom: '6px' }}>
                  Sensitive Data Handling
                </label>
                <div style={{ display: 'flex', gap: '12px' }}>
                  <label style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '13px', cursor: 'pointer' }}>
                    <input
                      type="radio"
                      name="sanitization"
                      checked={!exportSanitize}
                      onChange={() => handleSanitizeChange(false)}
                    />
                    <span><strong>PRESERVE</strong> (Verbatim tokens, cookies & headers for exact research reproduction)</span>
                  </label>
                  <label style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '13px', cursor: 'pointer' }}>
                    <input
                      type="radio"
                      name="sanitization"
                      checked={exportSanitize}
                      onChange={() => handleSanitizeChange(true)}
                    />
                    <span><strong>SANITIZE</strong> (Redact tokens, passwords, cookies with [REDACTED])</span>
                  </label>
                </div>
              </div>

              {/* Custom Filename */}
              <div style={{ marginBottom: '16px' }}>
                <label style={{ display: 'block', fontSize: '12px', fontWeight: '600', color: '#cbd5e1', marginBottom: '6px' }}>
                  Custom Filename (Optional)
                </label>
                <input
                  type="text"
                  placeholder="e.g. auth-flow-investigation.xml"
                  value={customFilename}
                  onChange={(e) => setCustomFilename(e.target.value)}
                  style={{
                    width: '100%',
                    backgroundColor: '#0f172a',
                    border: '1px solid #334155',
                    borderRadius: '6px',
                    padding: '8px 12px',
                    color: '#e2e8f0',
                    fontSize: '12px',
                    boxSizing: 'border-box'
                  }}
                />
              </div>

              {/* Wire Reconstruction Live Preview */}
              <div style={{ marginBottom: '16px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                  <label style={{ fontSize: '12px', fontWeight: '600', color: '#cbd5e1' }}>
                    Wire Format Preview
                  </label>
                  {previewData && (
                    <span style={{ fontSize: '11px', color: '#818cf8', fontWeight: '500' }}>
                      Mode: {previewData.reconstruction_mode} | Sanitized: {previewData.sanitized ? 'Yes' : 'No'}
                    </span>
                  )}
                </div>

                <div style={{ backgroundColor: '#020617', border: '1px solid #334155', borderRadius: '6px', padding: '12px', maxHeight: '180px', overflowY: 'auto' }}>
                  {loadingPreview ? (
                    <div style={{ color: '#94a3b8', fontSize: '12px', textAlign: 'center' }}>Generating preview...</div>
                  ) : previewData?.preview ? (
                    <pre style={{ margin: 0, fontSize: '11px', color: '#e2e8f0', whiteSpace: 'pre-wrap', fontFamily: 'monospace' }}>
                      {previewData.preview}
                    </pre>
                  ) : (
                    <div style={{ color: '#94a3b8', fontSize: '12px' }}>Select a transaction to preview.</div>
                  )}
                </div>
              </div>

              {/* Result / Error Notification */}
              {exportError && (
                <div style={{ backgroundColor: 'rgba(239, 68, 68, 0.15)', border: '1px solid #ef4444', borderRadius: '6px', padding: '12px', color: '#fca5a5', fontSize: '13px', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <AlertTriangle size={18} />
                  <span>{exportError}</span>
                </div>
              )}

              {exportResult && (
                <div style={{ backgroundColor: 'rgba(16, 185, 129, 0.15)', border: '1px solid #10b981', borderRadius: '6px', padding: '14px', marginBottom: '16px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#34d399', fontWeight: '600', fontSize: '14px', marginBottom: '8px' }}>
                    <CheckCircle size={18} />
                    <span>Export Generated Successfully!</span>
                  </div>
                  <div style={{ fontSize: '12px', color: '#e2e8f0', display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '6px', marginBottom: '12px' }}>
                    <div>Filename: <strong>{exportResult.summary?.filename}</strong></div>
                    <div>Export ID: <strong>{exportResult.summary?.export_id}</strong></div>
                    <div>Exported Count: <strong>{exportResult.summary?.exported_count}</strong></div>
                    <div>File Size: <strong>{exportResult.summary?.file_size_bytes} bytes</strong></div>
                  </div>
                  <a
                    href={`${API_BASE}/exports/${exportResult.summary?.export_id}/download`}
                    target="_blank"
                    rel="noreferrer"
                    style={{
                      backgroundColor: '#10b981',
                      color: '#064e3b',
                      textDecoration: 'none',
                      padding: '6px 14px',
                      borderRadius: '4px',
                      fontSize: '12px',
                      fontWeight: '700',
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: '6px'
                    }}
                  >
                    <Download size={14} />
                    Download File Now
                  </a>
                </div>
              )}
            </div>

            {/* Modal Footer */}
            <div style={{ padding: '16px 20px', borderTop: '1px solid #334155', display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
              <button
                onClick={() => setShowExportModal(false)}
                style={{
                  backgroundColor: '#334155',
                  color: '#e2e8f0',
                  border: 'none',
                  borderRadius: '6px',
                  padding: '8px 16px',
                  fontSize: '13px',
                  cursor: 'pointer'
                }}
              >
                Close
              </button>
              <button
                onClick={handleExecuteExport}
                disabled={exporting || selectedTxIds.size === 0}
                style={{
                  backgroundColor: exporting ? '#475569' : '#4f46e5',
                  color: '#ffffff',
                  border: 'none',
                  borderRadius: '6px',
                  padding: '8px 20px',
                  fontSize: '13px',
                  fontWeight: '600',
                  cursor: exporting ? 'not-allowed' : 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px'
                }}
              >
                {exporting ? (
                  <>
                    <RefreshCw size={14} style={{ animation: 'spin 1s linear infinite' }} />
                    Generating Export...
                  </>
                ) : (
                  <>
                    <Download size={14} />
                    Generate & Save Export
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Deep Transaction Inspector Drawer */}
      {selectedTx && (
        <div style={{
          position: 'fixed',
          top: 0,
          right: 0,
          width: '680px',
          height: '100vh',
          backgroundColor: '#0f172a',
          borderLeft: '1px solid #334155',
          boxShadow: '-4px 0 20px rgba(0, 0, 0, 0.5)',
          zIndex: 2000,
          display: 'flex',
          flexDirection: 'column'
        }}>
          {/* Drawer Header */}
          <div style={{ padding: '16px 20px', borderBottom: '1px solid #334155', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                <span style={{
                  backgroundColor: selectedTx.method === 'GET' ? 'rgba(59, 130, 246, 0.15)' : 'rgba(16, 185, 129, 0.15)',
                  color: selectedTx.method === 'GET' ? '#60a5fa' : '#34d399',
                  padding: '2px 6px',
                  borderRadius: '4px',
                  fontWeight: 'bold',
                  fontSize: '11px'
                }}>
                  {selectedTx.method}
                </span>
                <span style={{ fontSize: '14px', fontWeight: '600', color: '#f8fafc' }}>
                  {selectedTx.path}
                </span>
              </div>
              <div style={{ fontSize: '11px', color: '#94a3b8' }}>
                Transaction ID: {selectedTx.transaction_id}
              </div>
            </div>

            <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
              <button
                onClick={() => openExportModalForSingle(selectedTx.transaction_id)}
                style={{
                  backgroundColor: '#4f46e5',
                  color: '#fff',
                  border: 'none',
                  borderRadius: '6px',
                  padding: '6px 12px',
                  fontSize: '12px',
                  fontWeight: '600',
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '4px'
                }}
              >
                <Download size={13} />
                Export
              </button>
              <button
                onClick={() => setSelectedTx(null)}
                style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
              >
                <XCircle size={20} />
              </button>
            </div>
          </div>

          {/* Drawer Subnav Tabs */}
          <div style={{ display: 'flex', borderBottom: '1px solid #334155', backgroundColor: '#1e293b' }}>
            {[
              { id: 'req_body', label: 'Request Body' },
              { id: 'req_headers', label: `Req Headers (${selectedTx.request_headers?.length || 0})` },
              { id: 'res_body', label: 'Response Body' },
              { id: 'res_headers', label: `Res Headers (${selectedTx.response_headers?.length || 0})` },
              { id: 'cookies_params', label: 'Parameters & Cookies' },
              { id: 'raw', label: 'Raw Captured' },
            ].map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveInspectorTab(tab.id)}
                style={{
                  padding: '10px 14px',
                  fontSize: '11px',
                  fontWeight: '600',
                  border: 'none',
                  borderBottom: activeInspectorTab === tab.id ? '2px solid #818cf8' : 'none',
                  backgroundColor: activeInspectorTab === tab.id ? '#0f172a' : 'transparent',
                  color: activeInspectorTab === tab.id ? '#818cf8' : '#94a3b8',
                  cursor: 'pointer'
                }}
              >
                {tab.label}
              </button>
            ))}
          </div>

          {/* Drawer Body View */}
          <div style={{ padding: '20px', overflowY: 'auto', flex: 1, fontSize: '12px' }}>
            {activeInspectorTab === 'req_body' && (
              <div>
                <div style={{ color: '#94a3b8', marginBottom: '8px', fontSize: '11px' }}>
                  Length: {selectedTx.request_length} bytes | Binary: {selectedTx.is_binary_request ? 'Yes' : 'No'}
                </div>
                <pre style={{ backgroundColor: '#020617', padding: '12px', borderRadius: '6px', overflowX: 'auto', color: '#e2e8f0', margin: 0, whiteSpace: 'pre-wrap' }}>
                  {selectedTx.request_body || (selectedTx.request_body_base64 ? `[Binary/Base64 Body]: ${selectedTx.request_body_base64.slice(0, 200)}...` : '<Empty Body>')}
                </pre>
              </div>
            )}

            {activeInspectorTab === 'req_headers' && (
              <div>
                <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                  <tbody>
                    {selectedTx.request_headers?.map((h, i) => (
                      <tr key={i} style={{ borderBottom: '1px solid #1e293b' }}>
                        <td style={{ color: '#818cf8', padding: '4px 8px 4px 0', verticalAlign: 'top', width: '160px' }}>{h.name}:</td>
                        <td style={{ color: '#e2e8f0', padding: '4px 0', wordBreak: 'break-all' }}>{h.value}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {activeInspectorTab === 'res_body' && (
              <div>
                <div style={{ color: '#94a3b8', marginBottom: '8px', fontSize: '11px' }}>
                  Status: {selectedTx.response_status} | Length: {selectedTx.response_length} bytes | MIME: {selectedTx.content_type || 'Unknown'}
                </div>
                <pre style={{ backgroundColor: '#020617', padding: '12px', borderRadius: '6px', overflowX: 'auto', color: '#e2e8f0', margin: 0, whiteSpace: 'pre-wrap' }}>
                  {selectedTx.response_body || (selectedTx.response_body_base64 ? `[Binary/Base64 Body]: ${selectedTx.response_body_base64.slice(0, 200)}...` : '<Empty Response>')}
                </pre>
              </div>
            )}

            {activeInspectorTab === 'res_headers' && (
              <div>
                <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                  <tbody>
                    {selectedTx.response_headers?.map((h, i) => (
                      <tr key={i} style={{ borderBottom: '1px solid #1e293b' }}>
                        <td style={{ color: '#34d399', padding: '4px 8px 4px 0', verticalAlign: 'top', width: '160px' }}>{h.name}:</td>
                        <td style={{ color: '#e2e8f0', padding: '4px 0', wordBreak: 'break-all' }}>{h.value}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {activeInspectorTab === 'cookies_params' && (
              <div>
                <h4 style={{ color: '#f8fafc', fontSize: '13px', margin: '0 0 8px 0' }}>Query & Body Parameters</h4>
                {selectedTx.query_parameters?.length ? (
                  <ul style={{ margin: '0 0 16px 0', paddingLeft: '20px' }}>
                    {selectedTx.query_parameters.map((p, i) => (
                      <li key={i} style={{ marginBottom: '4px' }}>
                        <span style={{ color: '#818cf8' }}>[{p.location}] {p.name}</span> = <span style={{ color: '#e2e8f0' }}>{p.value}</span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <div style={{ color: '#94a3b8', marginBottom: '16px' }}>No parameters detected.</div>
                )}

                <h4 style={{ color: '#f8fafc', fontSize: '13px', margin: '0 0 8px 0' }}>Set-Cookie Headers (Response)</h4>
                {selectedTx.response_cookies?.length ? (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                    {selectedTx.response_cookies.map((sc, i) => (
                      <div key={i} style={{ backgroundColor: '#020617', padding: '8px', borderRadius: '4px' }}>
                        <span style={{ color: '#34d399', fontWeight: 'bold' }}>{sc.name}</span> = {sc.value}
                        <div style={{ color: '#94a3b8', fontSize: '11px', marginTop: '2px' }}>
                          Path: {sc.path || '/'} | Domain: {sc.domain || 'host'} | Secure: {sc.secure ? 'Yes' : 'No'} | HttpOnly: {sc.http_only ? 'Yes' : 'No'}
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div style={{ color: '#94a3b8' }}>No Set-Cookie headers observed.</div>
                )}
              </div>
            )}

            {activeInspectorTab === 'raw' && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                <div>
                  <div style={{ color: '#818cf8', fontWeight: 'bold', marginBottom: '4px' }}>Raw Request:</div>
                  <pre style={{ backgroundColor: '#020617', padding: '10px', borderRadius: '4px', overflowX: 'auto', margin: 0 }}>
                    {selectedTx.raw_request || selectedTx.raw_request_base64 || '<No raw request>'}
                  </pre>
                </div>
                <div>
                  <div style={{ color: '#34d399', fontWeight: 'bold', marginBottom: '4px' }}>Raw Response:</div>
                  <pre style={{ backgroundColor: '#020617', padding: '10px', borderRadius: '4px', overflowX: 'auto', margin: 0 }}>
                    {selectedTx.raw_response || selectedTx.raw_response_base64 || '<No raw response>'}
                  </pre>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
