import React from 'react';
import { AlertOctagon, X } from 'lucide-react';

export default function ConfirmDialog({
  isOpen,
  title = 'Confirm Security Operation',
  actionLabel = 'Execute Action',
  target,
  impact,
  riskLevel = 'HIGH',
  isIrreversible = true,
  onConfirm,
  onCancel,
  confirmButtonVariant = 'danger',
}) {
  if (!isOpen) return null;

  return (
    <div style={{
      position: 'fixed',
      top: 0,
      left: 0,
      right: 0,
      bottom: 0,
      background: 'rgba(0, 0, 0, 0.75)',
      backdropFilter: 'blur(6px)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      zIndex: 2000,
    }}>
      <div className="glass-panel" style={{ width: '480px', padding: '24px', borderRadius: '12px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <AlertOctagon size={22} color={riskLevel === 'CRITICAL' ? '#ef4444' : '#f97316'} />
            <h3 style={{ margin: 0, fontSize: '1.1rem' }}>{title}</h3>
          </div>
          <button className="btn btn-ghost" onClick={onCancel} style={{ padding: '4px' }}>
            <X size={16} />
          </button>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', marginBottom: '20px', fontSize: '0.85rem' }}>
          {target && (
            <div style={{ background: 'rgba(255, 255, 255, 0.04)', padding: '10px', borderRadius: '6px' }}>
              <span className="text-xs" style={{ color: '#94a3b8', display: 'block' }}>TARGET ENTITY</span>
              <strong style={{ color: '#f8fafc', wordBreak: 'break-all' }}>{target}</strong>
            </div>
          )}

          {impact && (
            <div style={{ background: 'rgba(255, 255, 255, 0.04)', padding: '10px', borderRadius: '6px' }}>
              <span className="text-xs" style={{ color: '#94a3b8', display: 'block' }}>OPERATIONAL IMPACT</span>
              <span style={{ color: '#cbd5e1' }}>{impact}</span>
            </div>
          )}

          <div style={{
            background: riskLevel === 'CRITICAL' ? 'rgba(239, 68, 68, 0.15)' : 'rgba(249, 115, 22, 0.15)',
            border: `1px solid ${riskLevel === 'CRITICAL' ? 'rgba(239, 68, 68, 0.4)' : 'rgba(249, 115, 22, 0.4)'}`,
            borderRadius: '6px',
            padding: '10px 12px',
            color: riskLevel === 'CRITICAL' ? '#fca5a5' : '#fdba74',
            fontSize: '0.8rem',
          }}>
            <strong>Safety Risk Level: {riskLevel}</strong>
            {isIrreversible && (
              <div style={{ marginTop: '4px', fontSize: '0.75rem', opacity: 0.9 }}>
                ⚠️ This action is irreversible once committed.
              </div>
            )}
          </div>
        </div>

        <div style={{ display: 'flex', gap: '10px', justifyContent: 'flex-end' }}>
          <button className="btn btn-secondary" onClick={onCancel}>
            Cancel
          </button>
          <button 
            className={confirmButtonVariant === 'danger' ? 'btn btn-danger' : 'btn btn-primary'} 
            onClick={onConfirm}
          >
            {actionLabel}
          </button>
        </div>
      </div>
    </div>
  );
}
