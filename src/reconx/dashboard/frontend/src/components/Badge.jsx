import React from 'react';
import { 
  ShieldAlert, 
  AlertTriangle, 
  AlertCircle, 
  Info, 
  HelpCircle,
  CheckCircle2,
  Clock,
  Ban,
  ShieldCheck
} from 'lucide-react';

export function SeverityBadge({ severity, size = 12 }) {
  const sev = (severity || 'INFO').toUpperCase();
  
  if (sev === 'CRITICAL') {
    return (
      <span className="badge badge-severity-critical" title="Critical severity vulnerability">
        <ShieldAlert size={size} aria-hidden="true" />
        <span>CRITICAL</span>
      </span>
    );
  }
  if (sev === 'HIGH') {
    return (
      <span className="badge badge-severity-high" title="High severity issue">
        <AlertTriangle size={size} aria-hidden="true" />
        <span>HIGH</span>
      </span>
    );
  }
  if (sev === 'MEDIUM') {
    return (
      <span className="badge badge-severity-medium" title="Medium severity issue">
        <AlertCircle size={size} aria-hidden="true" />
        <span>MEDIUM</span>
      </span>
    );
  }
  if (sev === 'LOW') {
    return (
      <span className="badge badge-severity-low" title="Low severity issue">
        <Info size={size} aria-hidden="true" />
        <span>LOW</span>
      </span>
    );
  }
  return (
    <span className="badge badge-severity-info" title="Informational notice">
      <HelpCircle size={size} aria-hidden="true" />
      <span>INFO</span>
    </span>
  );
}

export function ConfidenceBadge({ confidence, score, size = 12 }) {
  const conf = (confidence || 'MEDIUM').toUpperCase();
  let color = '#94a3b8';
  let bg = 'rgba(148, 163, 184, 0.15)';
  let border = 'rgba(148, 163, 184, 0.3)';

  if (conf === 'VERY_HIGH' || conf === 'HIGH') {
    color = '#4ade80';
    bg = 'rgba(74, 222, 128, 0.15)';
    border = 'rgba(74, 222, 128, 0.3)';
  } else if (conf === 'MEDIUM') {
    color = '#facc15';
    bg = 'rgba(250, 204, 21, 0.15)';
    border = 'rgba(250, 204, 21, 0.3)';
  }

  return (
    <span 
      className="badge" 
      style={{ background: bg, color, border: `1px solid ${border}` }}
      title={score ? `Confidence Score: ${score}/100` : `Confidence: ${conf}`}
    >
      <ShieldCheck size={size} aria-hidden="true" />
      <span>{conf.replace('_', ' ')} {score !== undefined ? `(${score}%)` : ''}</span>
    </span>
  );
}

export function ValidationBadge({ status, size = 12 }) {
  const st = (status || 'CANDIDATE').toUpperCase();
  
  if (st === 'CONFIRMED' || st === 'VALIDATED') {
    return (
      <span className="badge badge-success" title="Behavior verified by Horizon active verification engine">
        <CheckCircle2 size={size} aria-hidden="true" />
        <span>VALIDATED</span>
      </span>
    );
  }
  if (st === 'CANDIDATE' || st === 'PENDING') {
    return (
      <span className="badge badge-info" title="Observation candidate under analysis">
        <Clock size={size} aria-hidden="true" />
        <span>CANDIDATE</span>
      </span>
    );
  }
  if (st === 'SUPPRESSED' || st === 'REJECTED') {
    return (
      <span className="badge badge-muted" title="Suppressed or rejected finding">
        <Ban size={size} aria-hidden="true" />
        <span>{st}</span>
      </span>
    );
  }
  return (
    <span className="badge badge-warning" title={st}>
      <Info size={size} aria-hidden="true" />
      <span>{st}</span>
    </span>
  );
}
