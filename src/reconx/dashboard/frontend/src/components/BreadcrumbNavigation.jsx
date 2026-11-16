import React from 'react';
import { 
  ChevronRight, 
  Home, 
  Shield, 
  FolderKanban, 
  Target, 
  Database, 
  Globe, 
  Bug, 
  FolderSearch, 
  FileCheck, 
  FileText,
  Layers,
  Sparkles
} from 'lucide-react';

// Workflow Pipeline Steps for Contextual Research
const PIPELINE_STEPS = [
  { id: 'targets', label: 'Targets', icon: Target },
  { id: 'assets', label: 'Assets', icon: Database },
  { id: 'endpoints', label: 'Endpoints', icon: Globe },
  { id: 'findings', label: 'Findings', icon: Bug },
  { id: 'investigations', label: 'Investigation', icon: FolderSearch },
  { id: 'evidence', label: 'Evidence', icon: FileCheck },
  { id: 'reports', label: 'Report', icon: FileText },
];

// Mapping of tabId to human readable labels & top areas
const TAB_METADATA = {
  overview: { label: 'Analyst Home', area: 'Analyst Overview' },
  projects: { label: 'Projects & Scope', area: 'Analyst Overview' },
  programs: { label: 'Programs & Safe Harbor', area: 'Analyst Overview' },
  bug_bounty_center: { label: 'Bug Bounty Hub', area: 'Security Research' },
  bug_bounty_queue: { label: 'Research Queue', area: 'Security Research' },
  targets: { label: 'Target Workspace', area: 'Security Research', cap: 'CAP-RECON-TARGET-WS' },
  attack_surface: { label: 'Attack Surface Graph', area: 'Security Research', cap: 'CAP-RECON-ATTACK-SURFACE-GRAPH' },
  assets: { label: 'Asset Ledger', area: 'Security Research' },
  discovery: { label: 'Discovery Engine', area: 'Security Research' },
  websurface: { label: 'Web Surface', area: 'Security Research' },
  recon: { label: 'Recon & Live Scan', area: 'Security Research', cap: 'CAP-RECON-ACTIVE-SCAN' },
  endpoints: { label: 'Endpoints Inventory', area: 'Security Research' },
  apis: { label: 'API Intelligence', area: 'Security Research' },
  technologies: { label: 'Technologies Fingerprinting', area: 'Security Research', cap: 'CAP-RECON-TECH-INTEL' },
  dns_intel: { label: 'DNS Infrastructure', area: 'Security Research', cap: 'CAP-RECON-DNS-INFRA' },
  auth_crawl: { label: 'Auth-Aware Crawling', area: 'Security Research', cap: 'CAP-RECON-ENDPOINT-CRAWLER' },
  vuln_validation: { label: 'Vulnerability Validation', area: 'Security Research', cap: 'CAP-VULN-VALIDATION-CORE' },
  session_diff: { label: 'Session Differential', area: 'Security Research', cap: 'CAP-VULN-AUTH-DIFF' },
  parameter_intel: { label: 'Parameter Intelligence', area: 'Security Research', cap: 'CAP-VULN-PARAM-INTEL' },
  confidence_calibration: { label: 'Confidence Calibration', area: 'Security Research', cap: 'CAP-VULN-CONFIDENCE-CALIB' },
  custom_detector: { label: 'Custom Detections', area: 'Security Research', cap: 'CAP-VULN-CUSTOM-DETECTOR' },
  research: { label: 'Research Cockpit', area: 'Security Research' },
  findings: { label: 'Findings Workspace', area: 'Security Research' },
  finding_correlation: { label: 'Finding Correlation', area: 'Security Research', cap: 'CAP-EVID-FINDING-RELATIONS' },
  evidence: { label: 'Evidence Intelligence', area: 'Security Research' },
  evidence_provenance: { label: 'Evidence Provenance', area: 'Security Research', cap: 'CAP-EVID-PROVENANCE-AUDIT' },
  investigations: { label: 'Investigation Workspace', area: 'Security Research', cap: 'CAP-EVID-INVESTIGATION-WS' },
  decision_lineage: { label: 'Decision Lineage', area: 'Security Research', cap: 'CAP-EVID-DECISION-QUALITY' },
  tools: { label: 'Platform Doctor & Tools', area: 'Security Research', cap: 'CAP-TOOL-HEALTH-DOCTOR' },
  reconx_classic: { label: 'ReconX Classic', area: 'Security Research' },
  burp_import: { label: 'Burp Ingestion', area: 'Security Research', cap: 'CAP-TOOL-BURP-INGEST' },
  http_history: { label: 'HTTP History', area: 'Security Research', cap: 'CAP-TOOL-HTTP-HISTORY' },
  nuclei_orchestration: { label: 'Nuclei Orchestration', area: 'Security Research', cap: 'CAP-TOOL-NUCLEI-ORCHESTRATOR' },
  scans: { label: 'Recon Scans', area: 'Security Research' },
  terminal: { label: 'Live Console', area: 'Security Research' },
  reports: { label: 'Security Report Builder', area: 'Security Research', cap: 'CAP-SYS-REPORT-BUILDER' },
  certification: { label: 'Certification Cockpit', area: 'Security Research', cap: 'CAP-SYS-CERTIFICATION-RUNNER' },
  policy_governance: { label: 'Policy Governance', area: 'Security Research', cap: 'CAP-SYS-POLICY-GOVERNANCE' },
  decision_governance_assurance: { label: 'Decision Governance Assurance', area: 'Security Research', cap: 'CAP-SYS-DECISION-GOVERNANCE-ASSURANCE' },
  capabilities: { label: 'Capability Registry', area: 'Settings' },
  results: { label: 'Operation Results & Monitoring', area: 'Platform & System' },
  operations: { label: 'Operation Results & Monitoring', area: 'Platform & System' },
  settings: { label: 'Cockpit Settings', area: 'Settings', cap: 'CAP-SYS-SETTINGS-RESOURCE' },
  approvals: { label: 'Approval Center', area: 'Settings' },
  blockers: { label: 'Blocker Center', area: 'Settings' },
};

export default function BreadcrumbNavigation({
  activeTab,
  onNavigate,
  activeProject,
  activeFinding,
}) {
  const currentMeta = TAB_METADATA[activeTab] || {
    label: activeTab.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase()),
    area: 'Cockpit',
  };

  const isResearchWorkflow = [
    'targets', 'assets', 'endpoints', 'apis', 'attack_surface',
    'findings', 'investigations', 'evidence', 'reports', 'vuln_validation'
  ].includes(activeTab);

  return (
    <div style={{
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'space-between',
      padding: '8px 18px',
      background: 'rgba(9, 13, 24, 0.95)',
      borderBottom: '1px solid rgba(255, 255, 255, 0.06)',
      fontSize: '0.8125rem',
      userSelect: 'none',
    }}>
      {/* Left: Breadcrumb Trail */}
      <nav aria-label="Breadcrumb" style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
        {/* Area Crumb */}
        <button
          onClick={() => onNavigate(currentMeta.area === 'Analyst Overview' ? 'overview' : currentMeta.area === 'Settings' ? 'settings' : 'targets')}
          style={{
            background: 'transparent',
            border: 'none',
            color: '#64748b',
            display: 'flex',
            alignItems: 'center',
            gap: '5px',
            cursor: 'pointer',
            padding: '2px 4px',
            borderRadius: '4px',
          }}
          onMouseEnter={(e) => e.currentTarget.style.color = '#38bdf8'}
          onMouseLeave={(e) => e.currentTarget.style.color = '#64748b'}
        >
          <Home size={13} />
          <span>{currentMeta.area}</span>
        </button>

        <ChevronRight size={13} color="#475569" />

        {/* Project Context Crumb (if in project-aware view) */}
        {activeProject && (
          <>
            <button
              onClick={() => onNavigate('projects')}
              style={{
                background: 'rgba(59, 130, 246, 0.1)',
                border: '1px solid rgba(59, 130, 246, 0.25)',
                color: '#60a5fa',
                display: 'flex',
                alignItems: 'center',
                gap: '5px',
                cursor: 'pointer',
                padding: '2px 8px',
                borderRadius: '4px',
                fontSize: '0.75rem',
                fontWeight: 600,
              }}
              title={`Project: ${activeProject.name}. Click to switch project.`}
            >
              <FolderKanban size={12} />
              <span>{activeProject.name}</span>
            </button>
            <ChevronRight size={13} color="#475569" />
          </>
        )}

        {/* Context Finding Crumb (if passed) */}
        {activeFinding && (
          <>
            <span style={{
              background: 'rgba(239, 68, 68, 0.15)',
              border: '1px solid rgba(239, 68, 68, 0.3)',
              color: '#f87171',
              padding: '2px 8px',
              borderRadius: '4px',
              fontSize: '0.75rem',
              maxWidth: '200px',
              overflow: 'hidden',
              textOverflow: 'ellipsis',
              whiteSpace: 'nowrap',
            }}>
              Finding: {activeFinding.title || activeFinding.name || activeFinding.id}
            </span>
            <ChevronRight size={13} color="#475569" />
          </>
        )}

        {/* Active Endpoint */}
        <span style={{
          color: '#f8fafc',
          fontWeight: 600,
          display: 'flex',
          alignItems: 'center',
          gap: '6px',
        }}>
          {currentMeta.label}
        </span>

        {/* Capability Binding Badge */}
        {currentMeta.cap && (
          <span 
            className="badge" 
            style={{ 
              fontSize: '0.625rem', 
              padding: '1px 6px',
              background: 'rgba(168, 85, 247, 0.15)',
              color: '#c084fc',
              border: '1px solid rgba(168, 85, 247, 0.3)',
              cursor: 'pointer',
            }}
            onClick={() => onNavigate('capabilities')}
            title={`Bound to Capability ${currentMeta.cap}. Click to view in Capability Registry.`}
          >
            {currentMeta.cap}
          </span>
        )}
      </nav>

      {/* Right: Contextual Jump Pipeline (Target -> Assets -> Endpoints -> Findings -> Investigation -> Evidence -> Report) */}
      {isResearchWorkflow && (
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '4px',
          background: 'rgba(15, 23, 42, 0.6)',
          border: '1px solid rgba(255, 255, 255, 0.08)',
          borderRadius: '6px',
          padding: '2px 6px',
        }}>
          <span style={{ fontSize: '0.675rem', color: '#64748b', marginRight: '4px', fontWeight: 600 }}>FLOW:</span>
          {PIPELINE_STEPS.map((step, idx) => {
            const Icon = step.icon;
            const isActive = activeTab === step.id;
            return (
              <React.Fragment key={step.id}>
                {idx > 0 && <span style={{ color: '#334155', fontSize: '0.65rem' }}>›</span>}
                <button
                  onClick={() => onNavigate(step.id)}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '4px',
                    padding: '2px 6px',
                    background: isActive ? 'rgba(59, 130, 246, 0.25)' : 'transparent',
                    border: isActive ? '1px solid rgba(59, 130, 246, 0.4)' : '1px solid transparent',
                    borderRadius: '4px',
                    color: isActive ? '#38bdf8' : '#94a3b8',
                    fontSize: '0.7rem',
                    fontWeight: isActive ? 600 : 500,
                    cursor: 'pointer',
                    transition: 'all 0.1s ease',
                  }}
                  title={`Jump to ${step.label}`}
                >
                  <Icon size={11} />
                  <span>{step.label}</span>
                </button>
              </React.Fragment>
            );
          })}
        </div>
      )}
    </div>
  );
}
