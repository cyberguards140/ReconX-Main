import React from 'react';

export function TableSkeleton({ rows = 5, cols = 4 }) {
  return (
    <div style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: '8px', padding: '12px 0' }}>
      {Array.from({ length: rows }).map((_, r) => (
        <div key={r} style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
          {Array.from({ length: cols }).map((_, c) => (
            <div 
              key={c} 
              className="skeleton" 
              style={{ 
                height: '28px', 
                flex: c === 1 ? 2 : 1, 
                borderRadius: '4px' 
              }} 
            />
          ))}
        </div>
      ))}
    </div>
  );
}

export function CardSkeleton({ count = 4 }) {
  return (
    <div style={{ display: 'grid', gridTemplateColumns: `repeat(${count}, 1fr)`, gap: '12px' }}>
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="glass-panel" style={{ padding: '16px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
          <div className="skeleton" style={{ height: '14px', width: '60%' }} />
          <div className="skeleton" style={{ height: '28px', width: '40%' }} />
        </div>
      ))}
    </div>
  );
}

export function PanelSkeleton({ height = '260px' }) {
  return (
    <div className="glass-panel" style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '12px', height }}>
      <div className="skeleton" style={{ height: '20px', width: '30%' }} />
      <div className="skeleton" style={{ height: '14px', width: '70%' }} />
      <div className="skeleton" style={{ flex: 1 }} />
    </div>
  );
}
