import React from 'react';
import { X, Layers, ChevronRight } from 'lucide-react';
import { NAV_SECTIONS } from '../NavigationSidebar';

export default function LegacyPhaseDrawer({
  isOpen,
  onClose,
  onSelectLegacyView,
}) {
  if (!isOpen) return null;

  return (
    <div className="cockpit-drawer-overlay" onClick={onClose}>
      <div className="cockpit-drawer-container" onClick={(e) => e.stopPropagation()}>
        <div className="drawer-header">
          <div className="flex items-center gap-2">
            <Layers size={18} className="text-cyan" />
            <h3 className="drawer-title font-bold">Phase 1–100 Deep Engineering & Compliance Modules</h3>
          </div>
          <button className="btn-close-modal" onClick={onClose}>
            <X size={16} />
          </button>
        </div>

        <p className="drawer-intro text-xs text-muted" style={{ padding: '0 20px', marginBottom: '12px' }}>
          Access granular phase engines, continuous assurance cascades, autonomous verification, and telemetry dashboards built across phases 1–100.
        </p>

        <div className="drawer-body-scroll">
          {NAV_SECTIONS.map((sec) => (
            <div key={sec.title} className="drawer-section">
              <div className="drawer-section-title">{sec.title}</div>
              <div className="drawer-items-grid">
                {sec.items.map((item) => {
                  const Icon = item.icon;
                  return (
                    <button
                      key={item.id}
                      className="drawer-item-card"
                      onClick={() => {
                        onSelectLegacyView(item.id);
                        onClose();
                      }}
                    >
                      <Icon size={16} className="text-cyan" />
                      <span className="drawer-item-name">{item.label}</span>
                      <ChevronRight size={12} className="text-muted ml-auto" />
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
