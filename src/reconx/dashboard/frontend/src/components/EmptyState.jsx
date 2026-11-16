import React from 'react';
import { Inbox, ArrowRight } from 'lucide-react';

export default function EmptyState({ 
  icon: Icon = Inbox, 
  title = 'No items found', 
  message = 'There are currently no records to display.',
  warningNote,
  actionLabel, 
  onAction 
}) {
  return (
    <div style={{
      padding: '48px 24px',
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'center',
      textAlign: 'center',
      color: '#94a3b8',
    }}>
      <div style={{
        width: '48px',
        height: '48px',
        borderRadius: '12px',
        background: 'rgba(255, 255, 255, 0.04)',
        border: '1px solid rgba(255, 255, 255, 0.1)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        marginBottom: '16px',
        color: '#60a5fa'
      }}>
        <Icon size={24} aria-hidden="true" />
      </div>
      <h3 style={{ fontSize: '1.05rem', color: '#f8fafc', marginBottom: '6px' }}>{title}</h3>
      <p className="text-sm" style={{ maxWidth: '420px', lineHeight: '1.5', marginBottom: warningNote ? '10px' : '20px' }}>
        {message}
      </p>
      {warningNote && (
        <div style={{
          background: 'rgba(234, 179, 8, 0.1)',
          border: '1px solid rgba(234, 179, 8, 0.25)',
          borderRadius: '6px',
          padding: '8px 14px',
          color: '#fde047',
          fontSize: '0.775rem',
          maxWidth: '460px',
          marginBottom: '20px',
        }}>
          <strong>Notice:</strong> {warningNote}
        </div>
      )}
      {actionLabel && onAction && (
        <button className="btn btn-primary" onClick={onAction}>
          <span>{actionLabel}</span>
          <ArrowRight size={14} aria-hidden="true" />
        </button>
      )}
    </div>
  );
}
