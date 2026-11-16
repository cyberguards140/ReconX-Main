import React, { useState, useEffect } from 'react';
import { Wrench, CheckCircle, AlertTriangle, Play, ExternalLink, RefreshCw } from 'lucide-react';
import { apiFetch } from '../api/client';

export default function ToolsView() {
  const [tools, setTools] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedTool, setSelectedTool] = useState(null);
  const [target, setTarget] = useState('scanme.nmap.org');
  const [runLoading, setRunLoading] = useState(false);
  const [runResult, setRunResult] = useState(null);

  const fetchTools = async () => {
    try {
      const res = await apiFetch('/api/v1/tools');
      if (res.ok) {
        const data = await res.json();
        setTools(data);
        if (!selectedTool && data.length > 0) {
          setSelectedTool(data[0]);
        }
      }
    } catch (e) {
      console.error("Failed to fetch tools", e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTools();
  }, []);

  const handleManualRun = async (e) => {
    e.preventDefault();
    if (!selectedTool || !target) return;
    setRunLoading(true);
    setRunResult(null);
    try {
      const res = await apiFetch(`/api/v1/tools/${selectedTool.id}/run`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ target }),
      });
      const data = await res.json();
      setRunResult(data);
    } catch (e) {
      alert("Error executing tool: " + e.message);
    } finally {
      setRunLoading(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <h2>Tool Catalog & Doctor</h2>
          <p className="text-sm">Manage security tool binaries, environment health, and execute manual reconnaissance utilities.</p>
        </div>
        <button className="btn btn-secondary" onClick={fetchTools}>
          <RefreshCw size={14} /> Refresh Tools
        </button>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1.4fr 1fr', gap: '24px' }}>
        {/* Tools Catalog Table */}
        <div className="glass-panel" style={{ padding: '20px' }}>
          <h3 style={{ marginBottom: '16px' }}>Registered Tools</h3>
          <table className="data-table">
            <thead>
              <tr>
                <th>Tool</th>
                <th>Category</th>
                <th>Status</th>
                <th>Executable Path</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {tools.map((t) => (
                <tr key={t.id} style={{ background: selectedTool?.id === t.id ? 'rgba(59, 130, 246, 0.08)' : 'transparent' }}>
                  <td style={{ fontWeight: 'bold' }}>{t.name}</td>
                  <td><span className="badge badge-info">{t.category}</span></td>
                  <td>
                    {t.installed ? (
                      <span className="badge badge-success"><CheckCircle size={12} style={{ marginRight: 4 }} /> Installed</span>
                    ) : (
                      <span className="badge badge-warning"><AlertTriangle size={12} style={{ marginRight: 4 }} /> Missing</span>
                    )}
                  </td>
                  <td className="text-sm" style={{ fontFamily: 'monospace' }}>
                    {t.executable_path || 'Not on $PATH'}
                  </td>
                  <td>
                    <button
                      className="btn btn-secondary"
                      style={{ padding: '4px 8px', fontSize: '0.75rem' }}
                      onClick={() => setSelectedTool(t)}
                    >
                      Configure
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Manual Tool Execution & Details Card */}
        <div className="glass-panel" style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {selectedTool ? (
            <>
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <h3>{selectedTool.name}</h3>
                  <span className={selectedTool.installed ? "badge badge-success" : "badge badge-warning"}>
                    {selectedTool.installed ? "READY" : "MISSING (FALLBACK ACTIVE)"}
                  </span>
                </div>
                <p className="text-sm" style={{ marginTop: '6px' }}>{selectedTool.description}</p>
                {selectedTool.documentation_url && (
                  <a
                    href={selectedTool.documentation_url}
                    target="_blank"
                    rel="noreferrer"
                    className="text-xs"
                    style={{ color: '#38bdf8', display: 'inline-flex', alignItems: 'center', gap: '4px', marginTop: '4px' }}
                  >
                    Documentation <ExternalLink size={12} />
                  </a>
                )}
              </div>

              {!selectedTool.installed && (
                <div style={{ padding: '12px', background: 'rgba(234, 179, 8, 0.1)', border: '1px solid rgba(234, 179, 8, 0.2)', borderRadius: '8px' }}>
                  <div className="text-xs" style={{ color: '#facc15', fontWeight: 'bold' }}>Install Command:</div>
                  <div className="terminal-text" style={{ fontSize: '0.75rem', color: '#fef08a', marginTop: '4px' }}>
                    {selectedTool.install_command || 'No install guide available'}
                  </div>
                  <div className="text-xs" style={{ color: '#94a3b8', marginTop: '4px' }}>
                    * Built-in native Python fallback will execute safely until binary is installed.
                  </div>
                </div>
              )}

              <form onSubmit={handleManualRun} style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                <div>
                  <label className="text-sm" style={{ display: 'block', marginBottom: '6px' }}>Target</label>
                  <input
                    className="input-field"
                    style={{ width: '100%' }}
                    value={target}
                    onChange={(e) => setTarget(e.target.value)}
                    placeholder="e.g., example.com, 10.0.0.1"
                    required
                  />
                </div>
                <button
                  type="submit"
                  className="btn btn-primary"
                  disabled={runLoading}
                  style={{ alignSelf: 'flex-start' }}
                >
                  <Play size={14} /> {runLoading ? "Running..." : `Run ${selectedTool.name}`}
                </button>
              </form>

              {/* Output Display */}
              {runResult && (
                <div style={{ marginTop: '8px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                    <span className="text-sm" style={{ fontWeight: 'bold' }}>Output</span>
                    <span className="text-xs">{runResult.duration_seconds?.toFixed(2)}s | Exit: {runResult.exit_code}</span>
                  </div>
                  <div style={{ display: 'flex', gap: '8px', marginBottom: '8px' }}>
                    <span className={`badge ${runResult.execution_mode === 'native' ? 'badge-success' : runResult.execution_mode === 'fallback' ? 'badge-warning' : 'badge-danger'}`}>
                      Execution: {runResult.execution_mode?.toUpperCase() || 'NATIVE'}
                    </span>
                    <span className={`badge ${runResult.capability_level === 'full' ? 'badge-info' : 'badge-warning'}`}>
                      Capability: {runResult.capability_level?.toUpperCase() || 'FULL'}
                    </span>
                  </div>
                  {runResult.fallback_reason && (
                    <div style={{ padding: '8px 12px', background: 'rgba(234, 179, 8, 0.1)', border: '1px solid rgba(234, 179, 8, 0.3)', borderRadius: '6px', fontSize: '0.75rem', color: '#facc15', marginBottom: '8px' }}>
                      <strong>Notice:</strong> {runResult.fallback_reason}
                    </div>
                  )}
                  <div className="terminal-window" style={{ height: '220px', fontSize: '0.75rem' }}>
                    {runResult.stdout || runResult.stderr || "No output produced."}
                  </div>
                  <div style={{ marginTop: '8px', fontSize: '0.75rem', color: '#94a3b8' }}>
                    Normalized: {runResult.assets?.length || 0} assets, {runResult.findings?.length || 0} findings.
                  </div>
                </div>
              )}
            </>
          ) : (
            <p className="text-sm">Select a tool on the left to view configuration and run manually.</p>
          )}
        </div>
      </div>
    </div>
  );
}
