import React, { useState } from 'react';
import { HelpCircle } from 'lucide-react';

export default function ExplanationTooltip({ title, explanation, factors = [], children }) {
  const [visible, setVisible] = useState(false);

  return (
    <span style={{ position: 'relative', display: 'inline-flex', alignItems: 'center', cursor: 'help' }}
      onMouseEnter={() => setVisible(true)}
      onMouseLeave={() => setVisible(false)}
      onFocus={() => setVisible(true)}
      onBlur={() => setVisible(false)}
      tabIndex={0}
      aria-label={title || 'Security metric explanation'}
    >
      {children || <HelpCircle size={13} color="#94a3b8" style={{ marginLeft: '4px' }} />}
      
      {visible && (
        <div style={{
          position: 'absolute',
          bottom: '100%',
          left: '50%',
          transform: 'translateX(-50%)',
          marginBottom: '8px',
          width: '280px',
          padding: '12px',
          background: '#0f172a',
          border: '1px solid #334155',
          borderRadius: '8px',
          boxShadow: '0 10px 25px -5px rgba(0,0,0,0.5)',
          color: '#e2e8f0',
          fontSize: '0.775rem',
          lineHeight: '1.45',
          zIndex: 3000,
          pointerEvents: 'none',
        }}>
          {title && (
            <div style={{ fontWeight: '600', color: '#60a5fa', marginBottom: '4px' }}>
              {title}
            </div>
          )}
          <div>{explanation}</div>
          {factors && factors.length > 0 && (
            <div style={{ marginTop: '8px', borderTop: '1px solid #1e293b', paddingTop: '6px' }}>
              <div className="text-xs" style={{ color: '#94a3b8', marginBottom: '3px' }}>Contributing Factors:</div>
              <ul style={{ paddingLeft: '14px', margin: 0 }}>
                {factors.map((fact, idx) => (
                  <li key={idx} style={{ color: '#cbd5e1' }}>{fact}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </span>
  );
}
