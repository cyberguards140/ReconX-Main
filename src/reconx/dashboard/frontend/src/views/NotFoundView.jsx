import React from 'react';
import { AlertTriangle, Home, Target, Layers, Search, ArrowLeft } from 'lucide-react';

export default function NotFoundView({
  requestedTab,
  onNavigate,
  onOpenCommandPalette,
}) {
  return (
    <div style={{
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'center',
      minHeight: '70vh',
      padding: '40px 20px',
      textAlign: 'center',
    }}>
      <div className="glass-panel" style={{
        maxWidth: '540px',
        width: '100%',
        padding: '36px',
        borderRadius: '12px',
        border: '1px solid rgba(239, 68, 68, 0.3)',
        background: 'rgba(15, 23, 42, 0.85)',
        boxShadow: '0 20px 40px rgba(0,0,0,0.5)',
      }}>
        <div style={{
          width: '54px',
          height: '54px',
          borderRadius: '50%',
          background: 'rgba(239, 68, 68, 0.15)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          margin: '0 auto 20px auto',
          color: '#ef4444',
        }}>
          <AlertTriangle size={28} />
        </div>

        <span className="badge" style={{
          background: 'rgba(239, 68, 68, 0.2)',
          color: '#f87171',
          border: '1px solid rgba(239, 68, 68, 0.4)',
          fontSize: '0.75rem',
          padding: '2px 8px',
          marginBottom: '12px',
          display: 'inline-block',
        }}>
          404 — UNKNOWN ROUTE
        </span>

        <h2 style={{ fontSize: '1.25rem', fontWeight: 'bold', color: '#f8fafc', margin: '8px 0 12px 0' }}>
          Navigation Destination Not Found
        </h2>

        <p style={{ fontSize: '0.875rem', color: '#94a3b8', lineHeight: '1.5', marginBottom: '24px' }}>
          The requested route identifier <code style={{
            background: 'rgba(255,255,255,0.08)',
            padding: '2px 6px',
            borderRadius: '4px',
            color: '#38bdf8',
          }}>#{requestedTab}</code> is not registered in the Horizon Unified Navigation Registry or has been relocated.
        </p>

        <div style={{
          display: 'flex',
          flexDirection: 'column',
          gap: '10px',
        }}>
          <button
            className="btn btn-primary"
            onClick={() => onNavigate('overview')}
            style={{ width: '100%', justifyContent: 'center', gap: '8px', padding: '10px' }}
          >
            <Home size={16} />
            <span>Return to Analyst Home</span>
          </button>

          <button
            className="btn btn-secondary"
            onClick={() => onNavigate('targets')}
            style={{ width: '100%', justifyContent: 'center', gap: '8px', padding: '10px' }}
          >
            <Target size={16} />
            <span>Go to Target Workspace</span>
          </button>

          <button
            className="btn btn-secondary"
            onClick={() => onNavigate('capabilities')}
            style={{ width: '100%', justifyContent: 'center', gap: '8px', padding: '10px' }}
          >
            <Layers size={16} />
            <span>Open Capability Registry</span>
          </button>

          {onOpenCommandPalette && (
            <button
              className="btn btn-ghost"
              onClick={onOpenCommandPalette}
              style={{ width: '100%', justifyContent: 'center', gap: '8px', padding: '8px', color: '#94a3b8' }}
            >
              <Search size={14} />
              <span>Search Available Cockpit Views (⌘K)</span>
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
