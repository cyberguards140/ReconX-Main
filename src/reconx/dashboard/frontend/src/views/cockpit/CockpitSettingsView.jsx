import React, { useState } from 'react';
import { Settings, Cpu, Wifi, Shield, Sliders, Database, Check } from 'lucide-react';
import { getToken } from '../../api/client';

export default function CockpitSettingsView({ density, onToggleDensity }) {
  const [apiHost, setApiHost] = useState('http://localhost:8000');
  const [saved, setSaved] = useState(false);
  const token = getToken();

  const handleSave = (e) => {
    e.preventDefault();
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  };

  return (
    <div className="cockpit-settings-workspace">
      <div className="settings-header">
        <div>
          <div className="settings-sub-tag">CONFIGURATION</div>
          <h1 className="settings-title">Cockpit & Horizon Core Settings</h1>
          <p className="settings-desc">
            Local engine connectivity, WebSocket telemetry, and visual density preferences.
          </p>
        </div>
      </div>

      <div className="settings-grid">
        {/* Engine Connectivity */}
        <div className="cockpit-panel">
          <div className="panel-header">
            <div className="panel-title-wrapper">
              <Cpu size={16} className="text-cyan" />
              <h3>Local Engine & API Connectivity</h3>
            </div>
            <span className="badge badge-success">Online (localhost)</span>
          </div>
          <div className="panel-body">
            <form onSubmit={handleSave} style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              <div>
                <label className="text-xs text-muted">Horizon Backend API Base URL</label>
                <input
                  type="text"
                  className="input-field"
                  value={apiHost}
                  onChange={(e) => setApiHost(e.target.value)}
                  style={{ width: '100%', marginTop: '4px' }}
                />
              </div>

              <div>
                <label className="text-xs text-muted">Active Session JWT Token</label>
                <input
                  type="text"
                  className="input-field"
                  readOnly
                  value={token || 'Authenticated as local operator (development bypass)'}
                  style={{ width: '100%', marginTop: '4px', opacity: 0.8 }}
                />
              </div>

              <button type="submit" className="btn btn-primary" style={{ alignSelf: 'flex-start' }}>
                {saved ? <Check size={14} /> : null}
                <span>{saved ? 'Settings Saved' : 'Save Connectivity'}</span>
              </button>
            </form>
          </div>
        </div>

        {/* UI Density & Preferences */}
        <div className="cockpit-panel">
          <div className="panel-header">
            <div className="panel-title-wrapper">
              <Sliders size={16} className="text-purple" />
              <h3>UI Density & Visualization</h3>
            </div>
          </div>
          <div className="panel-body">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <div className="font-bold text-sm">Information Density Mode</div>
                <div className="text-xs text-muted">Switch between high-information density (compact) and standard layout.</div>
              </div>
              <button className="btn btn-secondary" onClick={onToggleDensity}>
                Current: {density.toUpperCase()}
              </button>
            </div>

            <div style={{ marginTop: '20px', paddingTop: '16px', borderTop: '1px solid rgba(255,255,255,0.08)' }}>
              <div className="font-bold text-sm">Color System</div>
              <div className="text-xs text-muted">
                Horizon Security Dark Theme (#080c16 / #0f172a / #38bdf8 cyan / #34d399 emerald / #f43f5e rose)
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
