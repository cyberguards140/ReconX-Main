import React from 'react';
import { AlertTriangle, RefreshCw, ShieldAlert, Lock } from 'lucide-react';

export default function ErrorState({ 
  title = 'Unable to complete request', 
  error,
  onRetry 
}) {
  const errMsg = typeof error === 'string' ? error : (error?.message || 'An unexpected error occurred while communicating with the Horizon backend.');
  const isAuthError = errMsg.toLowerCase().includes('403') || errMsg.toLowerCase().includes('permission') || errMsg.toLowerCase().includes('forbidden');

  return (
    <div className="glass-panel" style={{
      padding: '32px 24px',
      margin: '16px 0',
      border: '1px solid rgba(239, 68, 68, 0.3)',
      background: 'rgba(239, 68, 68, 0.06)',
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      textAlign: 'center',
      borderRadius: '8px',
    }}>
      <div style={{
        width: '44px',
        height: '44px',
        borderRadius: '50%',
        background: 'rgba(239, 68, 68, 0.15)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        color: '#f87171',
        marginBottom: '14px',
      }}>
        {isAuthError ? <Lock size={22} /> : <AlertTriangle size={22} />}
      </div>
      
      <h3 style={{ color: '#fee2e2', fontSize: '1.05rem', marginBottom: '8px' }}>{title}</h3>
      
      <div style={{
        maxWidth: '520px',
        fontSize: '0.825rem',
        color: '#fca5a5',
        lineHeight: '1.5',
        marginBottom: '16px',
        background: 'rgba(0, 0, 0, 0.2)',
        padding: '10px 14px',
        borderRadius: '6px',
        wordBreak: 'break-word',
      }}>
        <strong>What happened:</strong> {errMsg}
      </div>

      <div style={{
        fontSize: '0.775rem',
        color: '#94a3b8',
        maxWidth: '480px',
        marginBottom: '20px',
        textAlign: 'left',
      }}>
        <div><strong>Why:</strong> {isAuthError ? 'Your role or project scope token does not authorize this operation.' : 'The requested backend service was temporarily unreachable or returned an unhandled status.'}</div>
        <div style={{ marginTop: '4px' }}><strong>What can I do:</strong> Check that the target service is running, verify your role in Settings, or try again.</div>
      </div>

      {onRetry && (
        <button className="btn btn-secondary" onClick={onRetry} style={{ borderColor: 'rgba(239, 68, 68, 0.4)' }}>
          <RefreshCw size={14} />
          <span>Retry Operation</span>
        </button>
      )}
    </div>
  );
}
