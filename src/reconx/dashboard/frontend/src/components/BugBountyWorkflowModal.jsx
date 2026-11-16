import React, { useState } from 'react';
import { Award, ArrowRight, Check, X, Shield, FileText, Bug, ExternalLink } from 'lucide-react';

export default function BugBountyWorkflowModal({
  isOpen,
  onClose,
  onNavigate,
}) {
  const [currentStep, setCurrentStep] = useState(0);

  const workflowSteps = [
    {
      title: '1. Program & Policy',
      desc: 'Select bug bounty program, check scope rules, policy constraints, and safe-harbor eligibility.',
      tab: 'programs',
    },
    {
      title: '2. In-Scope Targets & Recon',
      desc: 'Ingest verified in-scope assets and execute non-intrusive discovery to enumerate subdomains and web endpoints.',
      tab: 'discovery',
    },
    {
      title: '3. Attack Surface & Interesting Surface',
      desc: 'Inspect web origins, exposed technologies, API parameters, and anomalous endpoints.',
      tab: 'websurface',
    },
    {
      title: '4. Vulnerability Hypothesis & Investigation',
      desc: 'Correlate candidate indicators in the Investigation Workspace without losing context.',
      tab: 'investigations',
    },
    {
      title: '5. Evidence Capture & Active Validation',
      desc: 'Execute safe authorized verification probes to confirm vulnerability reflection and proof of concept.',
      tab: 'verification',
    },
    {
      title: '6. Report-Ready Package Generation',
      desc: 'Export structured Markdown / JSON report package ready for manual submission to HackerOne / Bugcrowd.',
      tab: 'reports',
    },
  ];

  if (!isOpen) return null;

  return (
    <div style={{
      position: 'fixed',
      top: 0, left: 0, right: 0, bottom: 0,
      background: 'rgba(0, 0, 0, 0.8)',
      backdropFilter: 'blur(8px)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      zIndex: 2200,
    }}>
      <div className="glass-panel" style={{ width: '620px', borderRadius: '12px', padding: '24px', display: 'flex', flexDirection: 'column', gap: '20px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Award size={22} color="#eab308" />
            <h3 style={{ margin: 0, fontSize: '1.15rem' }}>Bug Bounty Hunter Workflow</h3>
          </div>
          <button className="btn btn-ghost" onClick={onClose} style={{ padding: '4px' }}>
            <X size={16} />
          </button>
        </div>

        <div style={{
          background: 'rgba(234, 179, 8, 0.08)',
          border: '1px solid rgba(234, 179, 8, 0.25)',
          borderRadius: '8px',
          padding: '12px 16px',
          fontSize: '0.8rem',
          color: '#fef08a',
          lineHeight: '1.45',
        }}>
          <strong>Researcher-In-Control Guarantee:</strong> Horizon never automatically submits vulnerability reports externally. All findings, evidence packages, and remediation steps remain strictly under your control.
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
          {workflowSteps.map((s, idx) => (
            <div
              key={idx}
              onClick={() => setCurrentStep(idx)}
              style={{
                display: 'flex',
                alignItems: 'flex-start',
                gap: '12px',
                padding: '12px 14px',
                borderRadius: '8px',
                background: currentStep === idx ? 'rgba(59, 130, 246, 0.12)' : 'rgba(255, 255, 255, 0.02)',
                border: `1px solid ${currentStep === idx ? '#3b82f6' : 'rgba(255, 255, 255, 0.06)'}`,
                cursor: 'pointer',
              }}
            >
              <div style={{
                width: '24px',
                height: '24px',
                borderRadius: '50%',
                background: currentStep === idx ? '#3b82f6' : 'rgba(255, 255, 255, 0.08)',
                color: 'white',
                fontSize: '0.75rem',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontWeight: 'bold',
                flexShrink: 0,
                marginTop: '2px',
              }}>
                {idx + 1}
              </div>

              <div style={{ flex: 1 }}>
                <strong style={{ fontSize: '0.875rem', color: currentStep === idx ? '#60a5fa' : '#f1f5f9' }}>
                  {s.title}
                </strong>
                <p className="text-sm" style={{ margin: '3px 0 0 0', color: '#94a3b8', lineHeight: '1.4' }}>
                  {s.desc}
                </p>
              </div>

              <button
                className="btn btn-secondary"
                style={{ padding: '4px 10px', fontSize: '0.725rem', alignSelf: 'center' }}
                onClick={(e) => {
                  e.stopPropagation();
                  onClose();
                  onNavigate(s.tab);
                }}
              >
                <span>Jump</span>
                <ArrowRight size={12} />
              </button>
            </div>
          ))}
        </div>

        <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
          <button className="btn btn-primary" onClick={onClose}>
            Done
          </button>
        </div>
      </div>
    </div>
  );
}
