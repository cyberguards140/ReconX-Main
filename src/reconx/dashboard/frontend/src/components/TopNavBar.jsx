import React from 'react';
import { 
  Shield, 
  Search, 
  Plus, 
  Play,
  Bell, 
  Maximize2, 
  Minimize2, 
  LogOut, 
  LogIn, 
  Award,
  ChevronDown
} from 'lucide-react';

export default function TopNavBar({
  projects = [],
  activeProjectId,
  onSelectProject,
  onOpenCommandPalette,
  onOpenNewTargetWizard,
  onOpenBugBountyModal,
  onNavigate,
  density,
  onToggleDensity,
  notificationsCount = 0,
  onToggleNotifications,
  currentUser,
  onOpenAuth,
  onLogout,
}) {
  return (
    <header
      style={{
        height: '56px',
        borderBottom: '1px solid rgba(255, 255, 255, 0.08)',
        background: '#090d18',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '0 20px',
        zIndex: 20,
        userSelect: 'none',
      }}
    >
      {/* Brand & Project Switcher */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '18px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '9px', fontWeight: 'bold', fontSize: '1.15rem', letterSpacing: '0.06em' }}>
          <Shield size={22} color="#3b82f6" />
          <span style={{ color: 'white' }}>HORIZON</span>
          <span className="badge badge-info" style={{ fontSize: '0.625rem', padding: '1px 6px' }}>v3.0.0</span>
          <span
            className="badge"
            style={{
              fontSize: '0.625rem',
              padding: '1px 6px',
              background: 'rgba(16, 185, 129, 0.15)',
              color: '#34d399',
              border: '1px solid rgba(16, 185, 129, 0.3)',
              display: 'flex',
              alignItems: 'center',
              gap: '4px',
            }}
            title="Offline Sandbox Enforcement: max_offline_requests_budget = 0"
          >
            <span style={{ width: 6, height: 6, borderRadius: '50%', background: '#10b981' }} />
            OFFLINE SAFE
          </span>
        </div>

        {/* Project Selector */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginLeft: '12px' }}>
          <span className="text-xs" style={{ color: '#64748b', fontWeight: 600 }}>PROJECT:</span>
          <select
            className="input-field"
            style={{ 
              padding: '4px 10px', 
              fontSize: '0.8125rem', 
              background: '#131b2e',
              borderColor: 'rgba(255,255,255,0.12)',
              minWidth: '170px'
            }}
            value={activeProjectId}
            onChange={(e) => onSelectProject(e.target.value)}
            aria-label="Select active security project"
          >
            {projects.map((p) => (
              <option key={p.id} value={p.id}>{p.name}</option>
            ))}
          </select>
        </div>

        {/* Primary Workflow Triggers */}
        <button
          className="btn btn-primary"
          style={{ padding: '5px 12px', fontSize: '0.78rem', gap: '6px' }}
          onClick={onOpenNewTargetWizard}
          title="Guided New Target Setup & Scan (Workflow A)"
        >
          <Plus size={14} />
          <span>New Target</span>
        </button>

        <button
          className="btn btn-secondary"
          style={{ padding: '5px 12px', fontSize: '0.78rem', gap: '6px' }}
          onClick={() => onNavigate && onNavigate('scans')}
          title="Reconnaissance Scans & Tool Execution"
        >
          <Play size={13} fill="currentColor" color="#38bdf8" />
          <span>Launch Scan</span>
        </button>

        <button
          className="btn btn-secondary"
          style={{ padding: '5px 10px', fontSize: '0.78rem', gap: '6px' }}
          onClick={onOpenBugBountyModal}
          title="Bug Bounty Workflow (Program -> Target -> Finding -> Package)"
        >
          <Award size={14} color="#eab308" />
          <span>Bug Bounty</span>
        </button>
      </div>

      {/* Center Search / Command Palette Shortcut */}
      <div style={{ flex: 1, maxWidth: '380px', margin: '0 20px' }}>
        <button
          onClick={onOpenCommandPalette}
          style={{
            width: '100%',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            padding: '6px 12px',
            background: 'rgba(255, 255, 255, 0.04)',
            border: '1px solid rgba(255, 255, 255, 0.1)',
            borderRadius: '6px',
            color: '#94a3b8',
            fontSize: '0.8rem',
            cursor: 'pointer',
            transition: 'border-color 0.15s ease',
          }}
          onMouseEnter={(e) => e.currentTarget.style.borderColor = '#3b82f6'}
          onMouseLeave={(e) => e.currentTarget.style.borderColor = 'rgba(255, 255, 255, 0.1)'}
          title="Open global search and command palette (Ctrl+K or Cmd+K)"
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Search size={14} color="#60a5fa" />
            <span>Search or command...</span>
          </div>
          <kbd style={{
            background: 'rgba(255, 255, 255, 0.08)',
            padding: '2px 6px',
            borderRadius: '4px',
            fontSize: '0.675rem',
            color: '#cbd5e1',
          }}>
            ⌘K
          </kbd>
        </button>
      </div>

      {/* Right Actions: Density Toggle, Notifications, Auth */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
        {/* Density Mode Switch */}
        <button
          className="btn btn-ghost"
          style={{ padding: '6px 8px', fontSize: '0.75rem', color: '#94a3b8' }}
          onClick={onToggleDensity}
          title={`Current layout: ${density === 'compact' ? 'Compact Density' : 'Comfortable Density'}. Click to toggle.`}
          aria-label="Toggle UI information density"
        >
          {density === 'compact' ? (
            <><Minimize2 size={15} color="#38bdf8" /> <span className="text-xs">Compact</span></>
          ) : (
            <><Maximize2 size={15} /> <span className="text-xs">Comfortable</span></>
          )}
        </button>

        {/* Notifications Bell */}
        <button
          className="btn btn-ghost"
          style={{ position: 'relative', padding: '6px 8px', color: '#cbd5e1' }}
          onClick={onToggleNotifications}
          title="View active alerts and notifications"
          aria-label="Notifications"
        >
          <Bell size={17} />
          {notificationsCount > 0 && (
            <span style={{
              position: 'absolute',
              top: '4px',
              right: '4px',
              width: '8px',
              height: '8px',
              borderRadius: '50%',
              background: '#ef4444',
            }} />
          )}
        </button>

        {/* User Auth Pill */}
        {currentUser ? (
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', lineHeight: '1.2' }}>
              <span style={{ fontSize: '0.8rem', color: '#38bdf8', fontWeight: 600 }}>{currentUser.username}</span>
              <span className="text-xs" style={{ color: '#64748b' }}>{currentUser.role}</span>
            </div>
            <button
              className="btn btn-secondary"
              style={{ padding: '4px 8px', fontSize: '0.725rem' }}
              onClick={onLogout}
              title="Sign out"
            >
              <LogOut size={13} />
            </button>
          </div>
        ) : (
          <button
            className="btn btn-primary"
            style={{ padding: '4px 10px', fontSize: '0.75rem' }}
            onClick={onOpenAuth}
          >
            <LogIn size={13} /> Sign In
          </button>
        )}

        {/* Platform Status Indicator */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', borderLeft: '1px solid rgba(255,255,255,0.1)', paddingLeft: '12px' }}>
          <span style={{ display: 'inline-block', width: '7px', height: '7px', borderRadius: '50%', background: '#10b981' }} />
          <span className="text-xs" style={{ color: '#94a3b8', fontWeight: 600 }}>READY</span>
        </div>
      </div>
    </header>
  );
}
