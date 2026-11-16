import React from 'react';
import {
  Target,
  Radar,
  Network,
  Globe,
  Code2,
  Cpu,
  Bug,
  FileCheck,
  History,
  FlaskConical,
  Sparkles,
  Settings,
  Layers,
  ChevronRight,
  Terminal,
} from 'lucide-react';

export const COCKPIT_NAV = [
  {
    category: 'OVERVIEW',
    items: [
      { id: 'targets', label: 'Targets', icon: Target, badgeKey: 'targetsCount' },
      { id: 'recon', label: 'Recon & Live Scan', icon: Radar, badgeKey: 'activeScansCount', highlight: true },
      { id: 'attack_surface', label: 'Attack Surface', icon: Network },
      { id: 'endpoints', label: 'Endpoints', icon: Globe, badgeKey: 'endpointsCount' },
      { id: 'apis', label: 'APIs', icon: Code2 },
      { id: 'technologies', label: 'Technologies', icon: Cpu, badgeKey: 'techCount' },
      { id: 'findings', label: 'Findings', icon: Bug, badgeKey: 'findingsCount' },
      { id: 'evidence', label: 'Evidence', icon: FileCheck },
      { id: 'history', label: 'History', icon: History },
    ],
  },
  {
    category: 'RECONX',
    items: [
      { id: 'reconx_classic', label: 'ReconX Classic', icon: Terminal, highlight: true },
    ],
  },
  {
    category: 'RESEARCH',
    items: [
      { id: 'research', label: 'Research Cockpit', icon: FlaskConical },
      { id: 'experiments', label: 'Experiments', icon: Sparkles },
    ],
  },
  {
    category: 'SETTINGS',
    items: [
      { id: 'capabilities', label: 'Capability Registry', icon: Layers },
      { id: 'settings', label: 'Settings', icon: Settings },
    ],
  },
];

export default function CockpitSidebar({
  activeTab = 'targets',
  onSelectTab,
  counts = {},
  onOpenLegacyDrawer,
}) {
  return (
    <aside className="cockpit-sidebar">
      <div className="sidebar-scroll-container">
        {COCKPIT_NAV.map((section) => (
          <div key={section.category} className="nav-group">
            <div className="nav-group-title">{section.category}</div>
            <ul className="nav-items-list">
              {section.items.map((item) => {
                const Icon = item.icon;
                const isActive = activeTab === item.id;
                const badge = item.badgeKey ? counts[item.badgeKey] : null;

                return (
                  <li key={item.id}>
                    <button
                      className={`nav-button ${isActive ? 'active' : ''} ${item.highlight ? 'highlight-item' : ''}`}
                      onClick={() => onSelectTab(item.id)}
                    >
                      <span className="nav-icon-wrapper">
                        <Icon size={16} />
                      </span>
                      <span className="nav-label">{item.label}</span>
                      {badge !== undefined && badge !== null && badge > 0 && (
                        <span className="nav-badge">{badge}</span>
                      )}
                    </button>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </div>

      {/* Advanced Legacy Tools Drawer Trigger */}
      <div className="sidebar-footer">
        <button
          className="legacy-tools-button"
          onClick={onOpenLegacyDrawer}
          title="Access Phase 1-100 Deep Engineering & Compliance Modules"
        >
          <Layers size={15} />
          <span className="footer-label">Phase 1–100 Tools</span>
          <ChevronRight size={14} className="footer-chevron" />
        </button>
      </div>
    </aside>
  );
}
