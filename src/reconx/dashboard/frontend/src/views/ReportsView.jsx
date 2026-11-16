import React, { useState } from 'react';
import { FileText, Download, CheckCircle, Loader } from 'lucide-react';
import { apiFetch } from '../api/client';

export default function ReportsView() {
  const [format, setFormat] = useState('json');
  const [generating, setGenerating] = useState(false);
  const [result, setResult] = useState(null);

  const handleGenerate = async () => {
    setGenerating(true);
    setResult(null);
    try {
      const res = await apiFetch(`/api/v1/reports/generate?format=${format}`, {
        method: 'POST',
      });
      const data = await res.json();
      if (res.ok) {
        setResult(data);
      } else {
        alert(data.detail || "Failed to generate report");
      }
    } catch (e) {
      alert("Error: " + e.message);
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <div>
        <h2>Security Assessment Reports</h2>
        <p className="text-sm">Generate comprehensive reports across discovered attack surfaces, assets, and findings.</p>
      </div>

      <div className="glass-panel" style={{ padding: '24px', maxWidth: '600px' }}>
        <h3 style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '16px' }}>
          <FileText size={20} color="#3b82f6" /> Export Intelligence Report
        </h3>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <div>
            <label className="text-sm" style={{ display: 'block', marginBottom: '8px' }}>Report Format</label>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '10px' }}>
              {[
                { id: 'json', label: 'JSON (Raw)' },
                { id: 'markdown', label: 'Markdown' },
                { id: 'html', label: 'HTML (Interactive)' },
                { id: 'csv', label: 'CSV (Table)' },
              ].map((fmt) => (
                <button
                  key={fmt.id}
                  className={format === fmt.id ? "btn btn-primary" : "btn btn-secondary"}
                  style={{ justifyContent: 'center' }}
                  onClick={() => setFormat(fmt.id)}
                >
                  {fmt.label}
                </button>
              ))}
            </div>
          </div>

          <p className="text-xs" style={{ color: '#94a3b8' }}>
            Reports contain executive summary, target scope, assets (domains, subdomains, IPs, ports), and categorized vulnerability findings.
          </p>

          <button
            className="btn btn-primary"
            onClick={handleGenerate}
            disabled={generating}
            style={{ alignSelf: 'flex-start', marginTop: '8px' }}
          >
            {generating ? <Loader size={16} className="spin" /> : <Download size={16} />}
            {generating ? "Generating..." : `Generate ${format.toUpperCase()} Report`}
          </button>

          {result && (
            <div style={{ marginTop: '16px', padding: '16px', background: 'rgba(16, 185, 129, 0.1)', border: '1px solid rgba(16, 185, 129, 0.2)', borderRadius: '8px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#34d399', fontWeight: 'bold' }}>
                <CheckCircle size={16} /> Report Generated Successfully
              </div>
              <div className="terminal-text" style={{ fontSize: '0.75rem', marginTop: '8px', color: '#a7f3d0' }}>
                File: {result.path}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
