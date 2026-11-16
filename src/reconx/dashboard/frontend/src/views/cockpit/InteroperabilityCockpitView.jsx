import React, { useState, useEffect } from 'react';
import {
  Share2,
  FileCode,
  Download,
  Upload,
  AlertTriangle,
  CheckCircle,
  XCircle,
  Play,
  RefreshCw,
  Shield,
  ShieldAlert,
  ShieldCheck,
  FileText,
  Sliders,
  Layers,
  Activity,
  Lock,
  ArrowRight
} from 'lucide-react';

export default function InteroperabilityCockpitView({ activeProject, onNavigate }) {
  const [activeTab, setActiveTab] = useState('adapters');
  const [formats, setFormats] = useState([]);
  const [metrics, setMetrics] = useState(null);
  const [history, setHistory] = useState({ imports: [], exports: [], previews: [] });
  const [loading, setLoading] = useState(false);
  const [actionMessage, setActionMessage] = useState(null);

  // Import workbench state
  const [importPayload, setImportPayload] = useState('');
  const [selectedImportFormat, setSelectedImportFormat] = useState('');
  const [importPreview, setImportPreview] = useState(null);
  const [importStrategy, setImportStrategy] = useState('SKIP_EXISTING');
  const [operatorApproved, setOperatorApproved] = useState(true);

  // Export studio state
  const [exportFormat, setExportFormat] = useState('horizon-exchange-v1.0.0');
  const [exportProfile, setExportProfile] = useState('FULL_BUNDLE');
  const [exportResult, setExportResult] = useState(null);

  // Synthetic lab state
  const [labResults, setLabResults] = useState(null);
  const [runningLab, setRunningLab] = useState(false);

  const API_BASE = '/api/v1/interoperability';

  const fetchData = async () => {
    setLoading(true);
    try {
      const [fmtRes, metRes, histRes] = await Promise.all([
        fetch(`${API_BASE}/formats`).then(r => r.ok ? r.json() : { formats: [] }).catch(() => ({ formats: [] })),
        fetch(`${API_BASE}/metrics`).then(r => r.ok ? r.json() : null).catch(() => null),
        fetch(`${API_BASE}/history?limit=50`).then(r => r.ok ? r.json() : { imports: [], exports: [], previews: [] }).catch(() => ({ imports: [], exports: [], previews: [] })),
      ]);
      setFormats(fmtRes.formats || []);
      setMetrics(metRes);
      setHistory(histRes || { imports: [], exports: [], previews: [] });
    } catch (err) {
      console.error('Failed to load interoperability data:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handlePreviewImport = async () => {
    if (!importPayload.trim()) {
      setActionMessage({ type: 'error', text: 'Please paste or upload payload content.' });
      return;
    }
    setLoading(true);
    setActionMessage(null);
    try {
      const res = await fetch(`${API_BASE}/preview-import`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          raw_content: importPayload,
          format_id: selectedImportFormat || null,
        }),
      });
      if (!res.ok) throw new Error('Preview failed.');
      const data = await res.json();
      setImportPreview(data);
      setActionMessage({ type: 'success', text: `Preview generated: ${data.total_records} records evaluated.` });
    } catch (err) {
      setActionMessage({ type: 'error', text: err.message });
    } finally {
      setLoading(false);
    }
  };

  const handleExecuteImport = async () => {
    if (!importPreview) return;
    setLoading(true);
    setActionMessage(null);
    try {
      const res = await fetch(`${API_BASE}/execute-import`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          preview_id: importPreview.preview_id,
          strategy: importStrategy,
          operator_approved: operatorApproved,
        }),
      });
      if (!res.ok) throw new Error('Import execution failed.');
      const data = await res.json();
      setActionMessage({
        type: 'success',
        text: `Committed ${data.committed_count} records. Outcome: ${data.execution.outcome}.`,
      });
      fetchData();
      setImportPreview(null);
      setImportPayload('');
    } catch (err) {
      setActionMessage({ type: 'error', text: err.message });
    } finally {
      setLoading(false);
    }
  };

  const handleTriggerExport = async () => {
    setLoading(true);
    setActionMessage(null);
    try {
      const res = await fetch(`${API_BASE}/export`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          format_id: exportFormat,
          profile: exportProfile,
          target_dir: 'exports',
        }),
      });
      if (!res.ok) throw new Error('Export failed.');
      const data = await res.json();
      setExportResult(data);
      setActionMessage({
        type: 'success',
        text: `Export artifact generated: ${data.artifact.export_id} (${data.artifact.total_findings_exported} findings).`,
      });
      fetchData();
    } catch (err) {
      setActionMessage({ type: 'error', text: err.message });
    } finally {
      setLoading(false);
    }
  };

  const handleRunLab = async () => {
    setRunningLab(true);
    setActionMessage(null);
    try {
      const res = await fetch(`${API_BASE}/lab/run`, { method: 'POST' });
      if (!res.ok) throw new Error('Lab execution failed.');
      const data = await res.json();
      setLabResults(data);
      setActionMessage({
        type: data.all_passed ? 'success' : 'warning',
        text: `Synthetic lab complete: ${data.passed_scenarios}/${data.total_scenarios} scenarios passed.`,
      });
    } catch (err) {
      setActionMessage({ type: 'error', text: err.message });
    } finally {
      setRunningLab(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="bg-slate-900 border border-slate-800 rounded-lg p-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-center space-x-3">
            <div className="p-3 bg-cyan-950/60 border border-cyan-800/80 rounded-lg text-cyan-400">
              <Share2 className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <h1 className="text-xl font-bold text-white tracking-wide">
                  Security Intelligence Interoperability & Data Exchange
                </h1>
                <span className="px-2 py-0.5 text-xs font-semibold bg-cyan-950 border border-cyan-800 text-cyan-300 rounded">
                  Phase 289
                </span>
                <span className="px-2 py-0.5 text-xs font-semibold bg-emerald-950 border border-emerald-800 text-emerald-300 rounded">
                  HZN-289-INTEROP
                </span>
              </div>
              <p className="text-sm text-slate-400 mt-1">
                Controlled import/export framework, schema compatibility, provenance preservation, and safe conflict resolution.
              </p>
            </div>
          </div>
          <div className="flex items-center space-x-2">
            <button
              onClick={fetchData}
              disabled={loading}
              className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 text-sm font-medium rounded border border-slate-700 flex items-center space-x-1.5 transition-colors"
            >
              <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
              <span>Refresh</span>
            </button>
            <button
              onClick={handleRunLab}
              disabled={runningLab}
              className="px-3 py-1.5 bg-cyan-600 hover:bg-cyan-500 text-white text-sm font-medium rounded flex items-center space-x-1.5 transition-colors"
            >
              <Play className={`w-4 h-4 ${runningLab ? 'animate-spin' : ''}`} />
              <span>{runningLab ? 'Running Lab...' : 'Run Verification Lab'}</span>
            </button>
          </div>
        </div>

        {/* Telemetry Summary Cards */}
        {metrics && (
          <div className="grid grid-cols-2 md:grid-cols-6 gap-3 mt-6 pt-6 border-t border-slate-800">
            <div className="bg-slate-950/60 p-3 rounded border border-slate-800/80">
              <div className="text-xs text-slate-500 font-medium">Supported Adapters</div>
              <div className="text-lg font-bold text-cyan-400 mt-0.5">{formats.length}</div>
            </div>
            <div className="bg-slate-950/60 p-3 rounded border border-slate-800/80">
              <div className="text-xs text-slate-500 font-medium">Imports Previewed</div>
              <div className="text-lg font-bold text-white mt-0.5">{metrics.total_imports_previewed}</div>
            </div>
            <div className="bg-slate-950/60 p-3 rounded border border-slate-800/80">
              <div className="text-xs text-slate-500 font-medium">Committed Records</div>
              <div className="text-lg font-bold text-emerald-400 mt-0.5">{metrics.total_records_imported}</div>
            </div>
            <div className="bg-slate-950/60 p-3 rounded border border-slate-800/80">
              <div className="text-xs text-slate-500 font-medium">Exports Generated</div>
              <div className="text-lg font-bold text-indigo-400 mt-0.5">{metrics.total_exports_generated}</div>
            </div>
            <div className="bg-slate-950/60 p-3 rounded border border-slate-800/80">
              <div className="text-xs text-slate-500 font-medium">Conflicts Resolved</div>
              <div className="text-lg font-bold text-amber-400 mt-0.5">{metrics.total_conflicts_resolved}</div>
            </div>
            <div className="bg-slate-950/60 p-3 rounded border border-slate-800/80">
              <div className="text-xs text-slate-500 font-medium">Security Rejections</div>
              <div className="text-lg font-bold text-rose-400 mt-0.5">{metrics.total_security_rejections}</div>
            </div>
          </div>
        )}

        {actionMessage && (
          <div className={`mt-4 p-3 rounded text-sm flex items-center space-x-2 ${
            actionMessage.type === 'error'
              ? 'bg-rose-950/60 text-rose-300 border border-rose-800'
              : actionMessage.type === 'warning'
              ? 'bg-amber-950/60 text-amber-300 border border-amber-800'
              : 'bg-emerald-950/60 text-emerald-300 border border-emerald-800'
          }`}>
            {actionMessage.type === 'error' ? <XCircle className="w-4 h-4 shrink-0" /> : <CheckCircle className="w-4 h-4 shrink-0" />}
            <span>{actionMessage.text}</span>
          </div>
        )}
      </div>

      {/* Navigation Tabs */}
      <div className="flex border-b border-slate-800 space-x-1">
        {[
          { id: 'adapters', label: 'Format Adapters', icon: FileCode },
          { id: 'import', label: 'Import Workbench', icon: Upload },
          { id: 'export', label: 'Export Studio', icon: Download },
          { id: 'conflicts', label: 'Conflicts & Mappings', icon: Sliders },
          { id: 'provenance', label: 'Provenance Trail', icon: ShieldCheck },
          { id: 'audit', label: 'Audit History & Lab', icon: Activity },
        ].map(tab => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center space-x-2 px-4 py-2.5 text-sm font-medium border-b-2 transition-colors ${
                isActive
                  ? 'border-cyan-500 text-cyan-400 bg-slate-900/50'
                  : 'border-transparent text-slate-400 hover:text-slate-200 hover:border-slate-700'
              }`}
            >
              <Icon className="w-4 h-4" />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* TAB 1: FORMAT ADAPTERS */}
      {activeTab === 'adapters' && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {formats.map(fmt => (
              <div key={fmt.format_id} className="bg-slate-900 border border-slate-800 rounded-lg p-5 space-y-3">
                <div className="flex items-start justify-between">
                  <div>
                    <h3 className="font-semibold text-white">{fmt.name}</h3>
                    <div className="text-xs font-mono text-cyan-400 mt-0.5">{fmt.format_id}</div>
                  </div>
                  <span className={`px-2 py-0.5 text-xs font-semibold rounded ${
                    fmt.is_lossless
                      ? 'bg-emerald-950 border border-emerald-800 text-emerald-300'
                      : 'bg-amber-950 border border-amber-800 text-amber-300'
                  }`}>
                    {fmt.is_lossless ? 'Lossless' : 'Lossy Mapping'}
                  </span>
                </div>
                <p className="text-xs text-slate-400 leading-relaxed">{fmt.description}</p>
                <div className="pt-3 border-t border-slate-800/80 flex items-center justify-between text-xs text-slate-500">
                  <div>Versions: <span className="text-slate-300 font-mono">{fmt.supported_versions.join(', ')}</span></div>
                  <div>Sidecar: <span className={fmt.requires_sidecar_for_provenance ? 'text-amber-400' : 'text-slate-400'}>
                    {fmt.requires_sidecar_for_provenance ? 'Required' : 'Embedded'}
                  </span></div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 2: IMPORT WORKBENCH */}
      {activeTab === 'import' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="bg-slate-900 border border-slate-800 rounded-lg p-5 space-y-4">
            <h3 className="text-base font-semibold text-white flex items-center space-x-2">
              <Upload className="w-5 h-5 text-cyan-400" />
              <span>External Payload Ingestion</span>
            </h3>
            <div>
              <label className="text-xs text-slate-400 block mb-1">Target Format (or leave Auto-Detect)</label>
              <select
                value={selectedImportFormat}
                onChange={e => setSelectedImportFormat(e.target.value)}
                className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-sm text-slate-200"
              >
                <option value="">Auto-Detect Format</option>
                {formats.map(f => (
                  <option key={f.format_id} value={f.format_id}>{f.name} ({f.format_id})</option>
                ))}
              </select>
            </div>
            <div>
              <label className="text-xs text-slate-400 block mb-1">Payload Content (JSON, XML, CSV)</label>
              <textarea
                value={importPayload}
                onChange={e => setImportPayload(e.target.value)}
                placeholder="Paste SARIF, CycloneDX JSON, Burp XML, or CSV content here..."
                rows={12}
                className="w-full bg-slate-950 border border-slate-800 rounded p-3 text-xs font-mono text-slate-300 focus:outline-none focus:border-cyan-600"
              />
            </div>
            <button
              onClick={handlePreviewImport}
              disabled={loading || !importPayload.trim()}
              className="w-full py-2 bg-cyan-600 hover:bg-cyan-500 text-white font-medium text-sm rounded transition-colors"
            >
              Generate Non-Mutating Dry-Run Preview
            </button>
          </div>

          <div className="bg-slate-900 border border-slate-800 rounded-lg p-5 space-y-4">
            <h3 className="text-base font-semibold text-white flex items-center space-x-2">
              <Sliders className="w-5 h-5 text-indigo-400" />
              <span>Dry-Run Preview & Staged Commit</span>
            </h3>

            {importPreview ? (
              <div className="space-y-4">
                <div className="bg-slate-950 p-4 rounded border border-slate-800 space-y-2">
                  <div className="flex items-center justify-between text-xs">
                    <span className="text-slate-400 font-mono">Preview Token: {importPreview.preview_id}</span>
                    <span className="text-emerald-400 font-semibold">{importPreview.compatibility_status}</span>
                  </div>
                  <div className="grid grid-cols-4 gap-2 pt-2 border-t border-slate-800 text-center">
                    <div><div className="text-xs text-slate-500">Total</div><div className="font-bold text-white">{importPreview.total_records}</div></div>
                    <div><div className="text-xs text-slate-500">New</div><div className="font-bold text-emerald-400">{importPreview.new_records}</div></div>
                    <div><div className="text-xs text-slate-500">Duplicate</div><div className="font-bold text-amber-400">{importPreview.duplicate_records}</div></div>
                    <div><div className="text-xs text-slate-500">Conflicts</div><div className="font-bold text-rose-400">{importPreview.conflicting_records}</div></div>
                  </div>
                </div>

                <div className="space-y-2">
                  <label className="text-xs text-slate-400 block">Conflict Resolution Strategy</label>
                  <select
                    value={importStrategy}
                    onChange={e => setImportStrategy(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-sm text-slate-200"
                  >
                    <option value="SKIP_EXISTING">SKIP_EXISTING (Idempotent)</option>
                    <option value="IMPORT_AS_NEW">IMPORT_AS_NEW (Generate Fresh IDs)</option>
                    <option value="MERGE_NON_CONFLICTING_FIELDS">MERGE_NON_CONFLICTING_FIELDS</option>
                    <option value="REQUIRE_MANUAL_REVIEW">REQUIRE_MANUAL_REVIEW</option>
                    <option value="REJECT_CONFLICT">REJECT_CONFLICT</option>
                  </select>
                </div>

                <div className="flex items-center space-x-2 pt-2">
                  <input
                    type="checkbox"
                    id="approvedCheckbox"
                    checked={operatorApproved}
                    onChange={e => setOperatorApproved(e.target.checked)}
                    className="rounded bg-slate-950 border-slate-800 text-cyan-600 focus:ring-0"
                  />
                  <label htmlFor="approvedCheckbox" className="text-xs text-slate-300">
                    I explicitly authorize persistent repository commit under HZN-289-INTEROP.
                  </label>
                </div>

                <button
                  onClick={handleExecuteImport}
                  disabled={loading || !operatorApproved}
                  className="w-full py-2 bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white font-medium text-sm rounded transition-colors"
                >
                  Commit Approved Import Batch
                </button>
              </div>
            ) : (
              <div className="py-16 text-center text-slate-500 text-sm">
                Paste payload and click preview to stage import without modifying repository state.
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 3: EXPORT STUDIO */}
      {activeTab === 'export' && (
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-6 space-y-6">
          <div className="flex items-center space-x-2">
            <Download className="w-5 h-5 text-indigo-400" />
            <h3 className="text-base font-semibold text-white">Policy-Aware Export Studio</h3>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="text-xs text-slate-400 block mb-1">Target Interchange Format</label>
              <select
                value={exportFormat}
                onChange={e => setExportFormat(e.target.value)}
                className="w-full bg-slate-950 border border-slate-800 rounded p-2.5 text-sm text-slate-200"
              >
                {formats.map(f => (
                  <option key={f.format_id} value={f.format_id}>{f.name} ({f.format_id})</option>
                ))}
              </select>
            </div>
            <div>
              <label className="text-xs text-slate-400 block mb-1">Export Profile</label>
              <select
                value={exportProfile}
                onChange={e => setExportProfile(e.target.value)}
                className="w-full bg-slate-950 border border-slate-800 rounded p-2.5 text-sm text-slate-200"
              >
                <option value="FULL_BUNDLE">FULL_BUNDLE (Complete metadata & provenance)</option>
                <option value="WITH_EVIDENCE_REFS">WITH_EVIDENCE_REFS (Includes evidence references)</option>
                <option value="WITH_METADATA">WITH_METADATA (Metadata & CWE/CVEs)</option>
                <option value="FINDINGS_ONLY">FINDINGS_ONLY (Lean finding definitions)</option>
              </select>
            </div>
          </div>

          <div className="bg-slate-950 p-4 rounded border border-slate-800 text-xs text-slate-400 space-y-1">
            <div className="font-semibold text-slate-200 flex items-center space-x-1.5">
              <Shield className="w-4 h-4 text-emerald-400" />
              <span>Automated Secret Redaction Enforced</span>
            </div>
            <p>
              All exported payloads automatically scrub Authorization headers, JWT tokens, API keys, and credentials before writing to disk.
            </p>
          </div>

          <button
            onClick={handleTriggerExport}
            disabled={loading}
            className="px-6 py-2.5 bg-indigo-600 hover:bg-indigo-500 text-white font-medium text-sm rounded transition-colors"
          >
            Generate Export Artifact
          </button>

          {exportResult && (
            <div className="mt-4 p-4 bg-slate-950 border border-slate-800 rounded space-y-2">
              <div className="flex items-center justify-between text-xs">
                <span className="text-emerald-400 font-semibold">Export Success: {exportResult.artifact.export_id}</span>
                <span className="font-mono text-slate-400">{exportResult.artifact.content_bytes} bytes</span>
              </div>
              <div className="text-xs text-slate-300 font-mono">
                SHA-256 Seal: <span className="text-cyan-400">{exportResult.artifact.sha256_seal}</span>
              </div>
              {exportResult.artifact.sidecar_path && (
                <div className="text-xs text-amber-400">
                  Sidecar Provenance Generated: {exportResult.artifact.sidecar_path}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* TAB 4: CONFLICTS & MAPPINGS */}
      {activeTab === 'conflicts' && (
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-6 space-y-4">
          <h3 className="text-base font-semibold text-white flex items-center space-x-2">
            <Sliders className="w-5 h-5 text-amber-400" />
            <span>Conflict Resolution Policies & Severity Mapping</span>
          </h3>
          <p className="text-sm text-slate-400">
            Rules governing entity collisions, deduplication identity, and safety invariants.
          </p>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
            <div className="bg-slate-950 p-4 rounded border border-slate-800 space-y-2">
              <h4 className="font-semibold text-slate-200 text-sm">Supported Conflict Strategies</h4>
              <ul className="text-xs text-slate-400 space-y-1.5">
                <li><span className="text-cyan-400 font-mono">SKIP_EXISTING</span>: Default idempotent mode; existing findings take precedence.</li>
                <li><span className="text-cyan-400 font-mono">IMPORT_AS_NEW</span>: Preserves both by minting fresh distinct identifiers.</li>
                <li><span className="text-cyan-400 font-mono">MERGE_NON_CONFLICTING_FIELDS</span>: Enriches missing descriptions without clobbering.</li>
                <li><span className="text-cyan-400 font-mono">REQUIRE_MANUAL_REVIEW</span>: Holds controversial findings for operator inspection.</li>
                <li><span className="text-cyan-400 font-mono">REJECT_CONFLICT</span>: Rejects batch upon conflicting finding detection.</li>
              </ul>
            </div>

            <div className="bg-slate-950 p-4 rounded border border-slate-800 space-y-2">
              <h4 className="font-semibold text-slate-200 text-sm">Safety Invariants (HZN-289-INTEROP)</h4>
              <ul className="text-xs text-slate-400 space-y-1.5">
                <li><span className="text-emerald-400 font-bold">Claim Distinction</span>: Imported findings marked as IMPORTED_CLAIM.</li>
                <li><span className="text-emerald-400 font-bold">No Weak Clobber</span>: Unverified claims never overwrite verified Horizon observations.</li>
                <li><span className="text-emerald-400 font-bold">Zero Silent Loss</span>: Incompatible formats record lossy conversion manifests.</li>
                <li><span className="text-emerald-400 font-bold">Dry-Run Safety</span>: Previews strictly guarantee zero storage mutation.</li>
              </ul>
            </div>
          </div>
        </div>
      )}

      {/* TAB 5: PROVENANCE TRAIL */}
      {activeTab === 'provenance' && (
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-6 space-y-4">
          <h3 className="text-base font-semibold text-white flex items-center space-x-2">
            <ShieldCheck className="w-5 h-5 text-emerald-400" />
            <span>Cryptographic Provenance & Sidecar Manifests</span>
          </h3>
          <p className="text-sm text-slate-400">
            Phase 282 Evidence Provenance integration guaranteeing traceability and tamper seals across tools.
          </p>

          <div className="bg-slate-950 p-4 rounded border border-slate-800 text-xs font-mono text-slate-300 space-y-2">
            <div className="text-slate-500">// Example Sidecar Manifest (horizon_export_*.provenance.json)</div>
            <pre className="text-cyan-400 overflow-x-auto">{`{
  "provenance_manifest_version": "1.0.0",
  "export_id": "exp-a1b2c3d4e5f6",
  "target_format": "sarif-2.1.0",
  "payload_sha256_seal": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
  "findings_provenance": [
    {
      "finding_id": "HZN-FINDING-001",
      "content_hash": "6b86b273ff34fce19d6b804eff5a3f5747ada4eaa22f1d49c01e52ddb7875b4b",
      "is_verified_observation": true,
      "provenance_classification": "HORIZON_OBSERVED"
    }
  ]
}`}</pre>
          </div>
        </div>
      )}

      {/* TAB 6: AUDIT HISTORY & LAB */}
      {activeTab === 'audit' && (
        <div className="space-y-6">
          {/* Synthetic Lab Results */}
          {labResults && (
            <div className="bg-slate-900 border border-slate-800 rounded-lg p-5 space-y-3">
              <h4 className="text-sm font-semibold text-white flex items-center space-x-2">
                <Activity className="w-4 h-4 text-cyan-400" />
                <span>Synthetic Verification Lab Scorecard (Scenarios A through E)</span>
              </h4>
              <div className="space-y-2">
                {Object.entries(labResults.scenarios || {}).map(([key, sc]) => (
                  <div key={key} className="flex items-center justify-between p-3 bg-slate-950 rounded border border-slate-800 text-xs">
                    <span className="font-medium text-slate-200">{sc.scenario}</span>
                    <span className={`px-2 py-0.5 font-bold rounded ${
                      sc.passed ? 'bg-emerald-950 text-emerald-300 border border-emerald-800' : 'bg-rose-950 text-rose-300 border border-rose-800'
                    }`}>
                      {sc.passed ? 'PASS' : 'FAIL'}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Recent Executions History Table */}
          <div className="bg-slate-900 border border-slate-800 rounded-lg p-5 space-y-4">
            <h4 className="text-sm font-semibold text-white">Recent Import Executions</h4>
            {history.imports && history.imports.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs text-slate-300">
                  <thead className="text-slate-500 uppercase border-b border-slate-800">
                    <tr>
                      <th className="py-2">Execution ID</th>
                      <th>Format</th>
                      <th>Outcome</th>
                      <th>Imported</th>
                      <th>Skipped</th>
                      <th>Timestamp</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60 font-mono">
                    {history.imports.slice(0, 10).map(i => (
                      <tr key={i.execution_id}>
                        <td className="py-2.5 text-cyan-400">{i.execution_id}</td>
                        <td>{i.format_id}</td>
                        <td className="text-emerald-400">{i.outcome}</td>
                        <td>{i.records_imported}</td>
                        <td className="text-slate-500">{i.records_skipped}</td>
                        <td className="text-slate-500">{i.executed_at.slice(0, 19)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="text-xs text-slate-500 py-4 text-center">No import execution records recorded yet.</div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
