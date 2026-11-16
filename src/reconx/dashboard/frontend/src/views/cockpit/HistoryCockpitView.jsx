import React from 'react';
import { History, Clock, CheckCircle2, Play, GitCommit, AlertTriangle } from 'lucide-react';

export default function HistoryCockpitView({ activeProject, onNavigate }) {
  const historyEvents = [
    {
      id: 'h_1',
      type: 'SCAN',
      title: 'Full Reconnaissance Scan Completed',
      timestamp: 'Today, 16:42:40',
      duration: '42 seconds',
      details: 'Discovered 87 subdomains, 64 HTTP endpoints, 12 open ports, and 3 high-interest anomaly targets.',
      status: 'completed',
    },
    {
      id: 'h_2',
      type: 'DRIFT',
      title: 'New Subdomain Discovered',
      timestamp: 'Today, 16:42:31',
      details: 'Subdomain api.example.com was identified via Certificate Transparency log crt.sh.',
      status: 'info',
    },
    {
      id: 'h_3',
      type: 'DRIFT',
      title: 'Port State Change Detected',
      timestamp: 'Yesterday, 14:15:00',
      details: 'Port 8443 on admin.example.com transitioned from CLOSED to OPEN.',
      status: 'warning',
    },
    {
      id: 'h_4',
      type: 'SCAN',
      title: 'Fast Probing Scan',
      timestamp: '2 days ago',
      duration: '18 seconds',
      details: 'Validated alive HTTP endpoints across 40 subdomains.',
      status: 'completed',
    }
  ];

  return (
    <div className="cockpit-history-workspace">
      <div className="history-header">
        <div>
          <div className="history-sub-tag">TEMPORAL AUDIT</div>
          <h1 className="history-title">Target History & Attack-Surface Timeline</h1>
          <p className="history-desc">
            Chronological audit of scans, asset discoveries, and attack-surface drift for {activeProject?.name || 'example.com'}.
          </p>
        </div>
      </div>

      <div className="history-timeline-container">
        {historyEvents.map((evt) => (
          <div key={evt.id} className="history-timeline-item">
            <div className="history-timeline-indicator">
              {evt.type === 'SCAN' ? (
                <div className="timeline-node-icon scan">
                  <Play size={12} fill="currentColor" />
                </div>
              ) : evt.status === 'warning' ? (
                <div className="timeline-node-icon warning">
                  <AlertTriangle size={12} />
                </div>
              ) : (
                <div className="timeline-node-icon drift">
                  <GitCommit size={12} />
                </div>
              )}
              <div className="timeline-line" />
            </div>

            <div className="history-timeline-card">
              <div className="history-card-header">
                <span className="font-bold text-sm">{evt.title}</span>
                <span className="text-xs text-muted font-mono">{evt.timestamp}</span>
              </div>
              <p className="history-card-details">{evt.details}</p>
              {evt.duration && (
                <div className="history-card-meta">
                  <Clock size={12} />
                  <span>Duration: {evt.duration}</span>
                </div>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
