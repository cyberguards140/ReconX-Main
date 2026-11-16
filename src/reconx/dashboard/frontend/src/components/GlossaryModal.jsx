import React from 'react';
import { BookOpen, X, Shield, CheckCircle2 } from 'lucide-react';

export const CANONICAL_TERMS = [
  {
    term: 'Scan',
    definition: 'A single technical execution of an automated tool or engine against a specific target (e.g. Nmap port scan, DNS enumeration).',
    distinction: 'A Scan is a low-level execution building block, whereas an Assessment is the full end-to-end security evaluation.',
  },
  {
    term: 'Assessment',
    definition: 'A managed, policy-governed security evaluation session against a target scope, orchestrating discovery, web crawling, rule analysis, and active verification.',
    distinction: 'Consolidates multiple tools, jobs, and tasks under explicit authorization with unified reporting.',
  },
  {
    term: 'Campaign',
    definition: 'An objective-driven, milestone-tracked multi-stage security operation spanning days or weeks to achieve a defined security goal or reduce systemic exposure.',
    distinction: 'Strategic security initiative with risk reduction metrics, deadline tracking, and blocker management.',
  },
  {
    term: 'Observation',
    definition: 'An objective, uninterpreted empirical data point recorded by a sensor or engine (e.g. HTTP 200 response header, SSL certificate field, raw HTML comment).',
    distinction: 'Not yet a vulnerability or finding; represents purely what Horizon observed.',
  },
  {
    term: 'Hypothesis / Candidate',
    definition: 'A potential security flaw inferred from observations that has not yet undergone active verification or proof-of-concept testing.',
    distinction: 'Must never be reported as a confirmed vulnerability until validated.',
  },
  {
    term: 'Finding',
    definition: 'A security vulnerability supported by tangible evidence, assigned a severity, confidence score, and validation state.',
    distinction: 'Separated strictly into Observation, Interpretation, Evidence, Confidence, Validation, and Recommendation.',
  },
  {
    term: 'Assurance Claim',
    definition: 'A formal assertion that a specific security control or defensive property remains effective based on continuous or periodic validation evidence.',
    distinction: 'Distinguishes between validated, expiring, and stale security claims.',
  },
  {
    term: 'Blocker',
    definition: 'A technical, policy, or operational condition that halts progress (e.g. missing scope authorization, rate limit throttle, offline worker).',
    distinction: 'Provides impact analysis and recommended remediation action.',
  },
];

export default function GlossaryModal({ isOpen, onClose }) {
  if (!isOpen) return null;

  return (
    <div style={{
      position: 'fixed',
      top: 0, left: 0, right: 0, bottom: 0,
      background: 'rgba(0, 0, 0, 0.75)',
      backdropFilter: 'blur(6px)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      zIndex: 2500,
    }}>
      <div className="glass-panel" style={{ width: '680px', maxHeight: '80vh', display: 'flex', flexDirection: 'column', borderRadius: '12px', overflow: 'hidden' }}>
        <div style={{ padding: '20px 24px', borderBottom: '1px solid rgba(255,255,255,0.1)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <BookOpen size={22} color="#3b82f6" />
            <div>
              <h3 style={{ margin: 0, fontSize: '1.1rem' }}>Horizon Canonical Product Glossary</h3>
              <span className="text-xs">Standardized terminology across backend, CLI, API, and frontend</span>
            </div>
          </div>
          <button className="btn btn-ghost" onClick={onClose} style={{ padding: '6px' }}>
            <X size={16} />
          </button>
        </div>

        <div style={{ padding: '20px 24px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {CANONICAL_TERMS.map((item, idx) => (
            <div key={idx} style={{
              background: 'rgba(255, 255, 255, 0.03)',
              border: '1px solid rgba(255, 255, 255, 0.08)',
              borderRadius: '8px',
              padding: '14px 16px',
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '6px' }}>
                <span style={{ fontWeight: '700', color: '#60a5fa', fontSize: '0.95rem' }}>{item.term}</span>
                <span className="badge badge-info" style={{ fontSize: '0.65rem' }}>CANONICAL</span>
              </div>
              <p style={{ fontSize: '0.85rem', color: '#f1f5f9', lineHeight: '1.5', margin: '0 0 8px 0' }}>
                {item.definition}
              </p>
              <div style={{ fontSize: '0.775rem', color: '#94a3b8', background: 'rgba(0,0,0,0.2)', padding: '6px 10px', borderRadius: '4px' }}>
                <strong style={{ color: '#cbd5e1' }}>Key distinction:</strong> {item.distinction}
              </div>
            </div>
          ))}
        </div>

        <div style={{ padding: '16px 24px', borderTop: '1px solid rgba(255,255,255,0.1)', display: 'flex', justifyContent: 'flex-end' }}>
          <button className="btn btn-primary" onClick={onClose}>
            Close Glossary
          </button>
        </div>
      </div>
    </div>
  );
}
