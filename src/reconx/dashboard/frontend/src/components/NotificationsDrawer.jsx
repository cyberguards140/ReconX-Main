import React from 'react';
import { Bell, X, ShieldAlert, AlertTriangle, Info, CheckCircle2, Trash2 } from 'lucide-react';

export default function NotificationsDrawer({
  isOpen,
  onClose,
  notifications = [],
  onClearAll,
  onSelectNotification,
}) {
  if (!isOpen) return null;

  return (
    <div style={{
      position: 'fixed',
      top: '56px',
      right: '16px',
      width: '380px',
      maxHeight: 'calc(100vh - 80px)',
      background: '#0d1527',
      border: '1px solid rgba(255, 255, 255, 0.15)',
      borderRadius: '10px',
      boxShadow: '0 20px 40px rgba(0, 0, 0, 0.6)',
      display: 'flex',
      flexDirection: 'column',
      zIndex: 1500,
      overflow: 'hidden',
    }}>
      {/* Drawer Header */}
      <div style={{
        padding: '12px 16px',
        borderBottom: '1px solid rgba(255, 255, 255, 0.1)',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        background: '#0a101f',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Bell size={16} color="#3b82f6" />
          <strong style={{ fontSize: '0.9rem', color: '#f8fafc' }}>Notifications & Alerts</strong>
          <span className="badge badge-info" style={{ fontSize: '0.65rem' }}>{notifications.length}</span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
          {notifications.length > 0 && onClearAll && (
            <button 
              className="btn btn-ghost" 
              style={{ fontSize: '0.725rem', padding: '4px 6px', color: '#94a3b8' }}
              onClick={onClearAll}
              title="Clear all notifications"
            >
              <Trash2 size={13} /> Clear
            </button>
          )}
          <button className="btn btn-ghost" onClick={onClose} style={{ padding: '4px' }}>
            <X size={15} />
          </button>
        </div>
      </div>

      {/* Notifications List */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '8px' }}>
        {notifications.length === 0 ? (
          <div style={{ padding: '36px 16px', textAlign: 'center', color: '#64748b', fontSize: '0.825rem' }}>
            <CheckCircle2 size={24} color="#10b981" style={{ margin: '0 auto 8px', display: 'block' }} />
            No new notifications. Everything is operating normally.
          </div>
        ) : (
          notifications.map((n) => {
            const isCritical = n.severity === 'CRITICAL' || n.type === 'BLOCKER';
            const isImportant = n.severity === 'HIGH' || n.type === 'APPROVAL';
            return (
              <div
                key={n.id}
                onClick={() => {
                  if (onSelectNotification) onSelectNotification(n);
                }}
                style={{
                  padding: '10px 12px',
                  borderRadius: '6px',
                  background: isCritical ? 'rgba(239, 68, 68, 0.08)' : (isImportant ? 'rgba(249, 115, 22, 0.08)' : 'rgba(255, 255, 255, 0.03)'),
                  border: `1px solid ${isCritical ? 'rgba(239, 68, 68, 0.25)' : (isImportant ? 'rgba(249, 115, 22, 0.25)' : 'rgba(255, 255, 255, 0.06)')}`,
                  marginBottom: '6px',
                  cursor: onSelectNotification ? 'pointer' : 'default',
                  transition: 'background 0.15s ease',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'flex-start', gap: '8px' }}>
                  {isCritical ? (
                    <ShieldAlert size={16} color="#f87171" style={{ flexShrink: 0, marginTop: '2px' }} />
                  ) : isImportant ? (
                    <AlertTriangle size={16} color="#fb923c" style={{ flexShrink: 0, marginTop: '2px' }} />
                  ) : (
                    <Info size={16} color="#60a5fa" style={{ flexShrink: 0, marginTop: '2px' }} />
                  )}
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ fontSize: '0.825rem', fontWeight: 600, color: '#f1f5f9', marginBottom: '2px' }}>
                      {n.title}
                    </div>
                    <div style={{ fontSize: '0.75rem', color: '#94a3b8', lineHeight: '1.4' }}>
                      {n.message}
                    </div>
                    {n.time && (
                      <div className="text-xs" style={{ color: '#64748b', marginTop: '4px' }}>
                        {n.time}
                      </div>
                    )}
                  </div>
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
