import React, { useState } from 'react';
import { 
  Settings, 
  User, 
  Building, 
  Shield, 
  Cpu, 
  Palette, 
  Key, 
  AlertTriangle, 
  Check, 
  Maximize2, 
  Minimize2,
  Archive
} from 'lucide-react';
import { getSavedUser } from '../api/client';
import BackupsView from './BackupsView';

export default function SettingsView({ density, onToggleDensity }) {
  const [activeCategory, setActiveCategory] = useState('appearance');
  const user = getSavedUser() || { username: 'analyst_test', role: 'operator' };

  const categories = [
    { id: 'appearance', label: 'Appearance & Density', icon: Palette },
    { id: 'account', label: 'Account & Security', icon: User },
    { id: 'backup_recovery', label: 'Local Backup & Recovery', icon: Archive },
    { id: 'scope', label: 'Scope & Boundary Policies', icon: Shield },
    { id: 'automation', label: 'Automation & Workers', icon: Cpu },
    { id: 'api_keys', label: 'API Integrations', icon: Key },
  ];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
      <div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Settings size={22} color="#3b82f6" />
          <h2>Platform Settings & Configuration</h2>
        </div>
        <p className="text-sm" style={{ marginTop: '2px' }}>
          Manage analyst workspace preferences, security bounds, and effective configuration.
        </p>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '220px 1fr', gap: '20px' }}>
        {/* Settings Categories Nav */}
        <div className="glass-panel" style={{ padding: '8px', display: 'flex', flexDirection: 'column', gap: '2px' }}>
          {categories.map((c) => {
            const Icon = c.icon;
            const isActive = activeCategory === c.id;
            return (
              <button
                key={c.id}
                onClick={() => setActiveCategory(c.id)}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                  padding: '10px 12px',
                  background: isActive ? 'rgba(59, 130, 246, 0.15)' : 'transparent',
                  color: isActive ? '#60a5fa' : '#94a3b8',
                  border: 'none',
                  borderRadius: '6px',
                  fontSize: '0.825rem',
                  fontWeight: isActive ? 600 : 500,
                  cursor: 'pointer',
                  textAlign: 'left',
                }}
              >
                <Icon size={16} />
                <span>{c.label}</span>
              </button>
            );
          })}
        </div>

        {/* Settings Body */}
        <div className="glass-panel" style={{ padding: '24px' }}>
          {/* Appearance & Density */}
          {activeCategory === 'appearance' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
              <div>
                <h3 style={{ fontSize: '1.05rem', margin: 0 }}>Information Density</h3>
                <p className="text-sm" style={{ marginTop: '4px' }}>
                  Adjust the layout spacing and density for high-throughput security review.
                </p>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px' }}>
                <div
                  onClick={() => density === 'compact' && onToggleDensity()}
                  style={{
                    padding: '16px',
                    borderRadius: '8px',
                    border: `1px solid ${density !== 'compact' ? '#3b82f6' : 'rgba(255,255,255,0.08)'}`,
                    background: density !== 'compact' ? 'rgba(59, 130, 246, 0.12)' : 'rgba(255,255,255,0.02)',
                    cursor: 'pointer',
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <Maximize2 size={16} color={density !== 'compact' ? '#3b82f6' : '#94a3b8'} />
                    <strong>Comfortable Mode (Default)</strong>
                  </div>
                  <div className="text-sm" style={{ color: '#94a3b8', marginTop: '6px' }}>
                    Standard row padding, larger touch targets, comfortable reading typography.
                  </div>
                </div>

                <div
                  onClick={() => density !== 'compact' && onToggleDensity()}
                  style={{
                    padding: '16px',
                    borderRadius: '8px',
                    border: `1px solid ${density === 'compact' ? '#3b82f6' : 'rgba(255,255,255,0.08)'}`,
                    background: density === 'compact' ? 'rgba(59, 130, 246, 0.12)' : 'rgba(255,255,255,0.02)',
                    cursor: 'pointer',
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <Minimize2 size={16} color={density === 'compact' ? '#3b82f6' : '#94a3b8'} />
                    <strong>Compact Mode (Analyst)</strong>
                  </div>
                  <div className="text-sm" style={{ color: '#94a3b8', marginTop: '6px' }}>
                    Higher data density, compact tables, minimized padding for multi-monitor workstations.
                  </div>
                </div>
              </div>

              <div style={{
                background: 'rgba(255,255,255,0.03)',
                padding: '12px',
                borderRadius: '6px',
                fontSize: '0.8rem',
                color: '#94a3b8',
              }}>
                Effective setting: <strong style={{ color: '#60a5fa' }}>{density === 'compact' ? 'COMPACT' : 'COMFORTABLE'}</strong> (saved to browser localStorage).
              </div>
            </div>
          )}

          {/* Account */}
          {activeCategory === 'account' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <h3 style={{ fontSize: '1.05rem', margin: 0 }}>Authenticated User Profile</h3>
              <div style={{ background: 'rgba(255,255,255,0.03)', padding: '16px', borderRadius: '8px' }}>
                <div style={{ fontSize: '0.9rem', color: '#f8fafc' }}>Username: <strong>{user.username}</strong></div>
                <div style={{ fontSize: '0.825rem', color: '#94a3b8', marginTop: '4px' }}>
                  Assigned Role: <span className="badge badge-info">{user.role}</span>
                </div>
                <div style={{ fontSize: '0.75rem', color: '#64748b', marginTop: '8px' }}>
                  Session token is authenticated with active refresh token rotation.
                </div>
              </div>
            </div>
          )}

          {/* Local Backup & Disaster Recovery */}
          {activeCategory === 'backup_recovery' && (
            <BackupsView />
          )}

          {/* Scope Policies */}
          {activeCategory === 'scope' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <h3 style={{ fontSize: '1.05rem', margin: 0 }}>Security Boundary & SSRF Invariants</h3>
              <div style={{
                background: 'rgba(239, 68, 68, 0.08)',
                border: '1px solid rgba(239, 68, 68, 0.25)',
                padding: '14px',
                borderRadius: '8px',
                fontSize: '0.825rem',
                color: '#fca5a5',
                lineHeight: '1.45',
              }}>
                <strong>Locked Invariants (Non-Overridable):</strong>
                <ul style={{ paddingLeft: '18px', marginTop: '6px' }}>
                  <li>Localhost loopback (127.0.0.1, ::1) is unconditionally rejected.</li>
                  <li>RFC-1918 private IPv4 subnets (10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16) are rejected.</li>
                  <li>Cloud instance metadata endpoints (169.254.169.254) are unconditionally blocked.</li>
                  <li>AST Zero-Shell invariant prevents raw string shell interpolation.</li>
                </ul>
              </div>
            </div>
          )}

          {/* Automation */}
          {activeCategory === 'automation' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <h3 style={{ fontSize: '1.05rem', margin: 0 }}>Background Workers & Job Orchestration</h3>
              <div style={{ background: 'rgba(255,255,255,0.03)', padding: '16px', borderRadius: '8px' }}>
                <div>Worker Engine: <strong>In-Process Lifespan Worker & Asyncio Task Queue</strong></div>
                <div className="text-xs" style={{ color: '#94a3b8', marginTop: '4px' }}>
                  Concurrency Limit: 10 tasks • Task Timeout: 300s • Retries: 3
                </div>
              </div>
            </div>
          )}

          {/* API Keys */}
          {activeCategory === 'api_keys' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <h3 style={{ fontSize: '1.05rem', margin: 0 }}>Threat Intelligence API Keys</h3>
              <p className="text-sm" style={{ color: '#94a3b8' }}>
                Configure optional Shodan, Censys, SecurityTrails, or AlienVault OTX integration credentials.
              </p>
              <div style={{ fontSize: '0.8rem', color: '#64748b' }}>
                Configured securely via environment variables (<code>SHODAN_API_KEY</code>, <code>OTX_API_KEY</code>).
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
