import React from 'react';
import { 
  Shield, 
  ChevronDown, 
  Play, 
  Settings as SettingsIcon, 
  Layers, 
  Cpu, 
  Command, 
  Minimize2, 
  Maximize2,
  Terminal 
} from 'lucide-react';

export default function CockpitHeader({
  projects = [],
  activeProjectId = '',
  onSelectProject,
  onOpenScanLauncher,
  onNavigate,
  density = 'comfortable',
  onToggleDensity,
  isScanActive = false,
  activeScanAction = '',
  onOpenCommandPalette,
  activeTab = 'targets',
}) {
  const activeProject = projects.find(p => p.id === activeProjectId) || projects[0];

  return (
    <header className="cockpit-header">
      {/* 1. Branding & Identity */}
      <div className="cockpit-header-left">
        <div className="cockpit-brand" onClick={() => onNavigate('targets')}>
          <div className="brand-logo-container">
            <Shield size={20} className="brand-icon" />
            <div className="brand-ping" />
          </div>
          <span className="brand-title">HORIZON</span>
          <span className="brand-badge">COCKPIT 100.5</span>
        </div>

        {/* 2. Target / Project Selector */}
        <div className="target-selector-wrapper">
          <label className="target-label">TARGET:</label>
          <div className="target-dropdown-container">
            <select
              className="target-select"
              value={activeProjectId}
              onChange={(e) => onSelectProject(e.target.value)}
            >
              {projects.length === 0 && (
                <option value="">Default Target (example.com)</option>
              )}
              {projects.map((proj) => (
                <option key={proj.id} value={proj.id}>
                  {proj.name} ({proj.status || 'active'})
                </option>
              ))}
            </select>
            <ChevronDown size={14} className="dropdown-arrow" />
          </div>
        </div>

        {/* 3. ReconX Classic Switcher */}
        <button
          className={`btn-reconx-switch ${activeTab === 'reconx_classic' ? 'active' : ''}`}
          onClick={() => onNavigate(activeTab === 'reconx_classic' ? 'targets' : 'reconx_classic')}
          title="Switch between Modern Cockpit and ReconX Classic"
        >
          <Terminal size={14} />
          <span>ReconX Classic</span>
          {activeTab === 'reconx_classic' ? (
            <span className="reconx-pill-active">ACTIVE</span>
          ) : (
            <span className="reconx-pill-badge">THEME</span>
          )}
        </button>
      </div>

      {/* 3. Center: Live Engine & Scan Status Indicator */}
      <div className="cockpit-header-center">
        <div className="engine-status-pill">
          <span className="status-dot online" />
          <span className="engine-text">Python Core: Online</span>
        </div>

        {isScanActive ? (
          <div className="scan-active-ticker">
            <span className="pulse-dot" />
            <span className="ticker-label">SCAN RUNNING:</span>
            <span className="ticker-action">{activeScanAction || 'Probing attack surface...'}</span>
          </div>
        ) : (
          <div className="scan-idle-pill">
            <span className="status-dot idle" />
            <span className="engine-text">Scanner: Standby</span>
          </div>
        )}
      </div>

      {/* 4. Right: Quick Actions & Controls */}
      <div className="cockpit-header-right">
        {/* Quick Scan Launch Button */}
        <button 
          className="btn-cockpit-primary" 
          onClick={onOpenScanLauncher}
          title="Launch Target Recon Scan"
        >
          <Play size={14} fill="currentColor" />
          <span>Launch Scan</span>
        </button>

        {/* Command Palette Trigger */}
        <button 
          className="btn-cockpit-icon" 
          onClick={onOpenCommandPalette}
          title="Command Palette (Ctrl+K)"
        >
          <Command size={16} />
          <span className="kbd-shortcut">Ctrl+K</span>
        </button>

        {/* Density Mode Toggle */}
        <button 
          className="btn-cockpit-icon" 
          onClick={onToggleDensity}
          title={`Toggle Density Mode (Current: ${density})`}
        >
          {density === 'compact' ? <Maximize2 size={16} /> : <Minimize2 size={16} />}
        </button>

        {/* Settings Toggle */}
        <button 
          className="btn-cockpit-icon" 
          onClick={() => onNavigate('settings')}
          title="Cockpit Settings"
        >
          <SettingsIcon size={16} />
        </button>
      </div>
    </header>
  );
}
