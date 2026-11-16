import React, { useState } from 'react';
import {
  Activity,
  FolderKanban,
  Award,
  Network,
  Database,
  Compass,
  Globe,
  PlaySquare,
  Play,
  Zap,
  Terminal,
  Cpu,
  Bug,
  FolderSearch,
  Shield,
  ShieldCheck,
  GitFork,
  CheckSquare,
  ShieldAlert,
  AlertOctagon,
  Target,
  Flag,
  Radio,
  Brain,
  Bot,
  FlaskConical,
  Briefcase,
  Eye,
  GitBranch,
  Server,
  Wrench,
  FileText,
  Settings,
  ChevronLeft,
  ChevronRight,
  HelpCircle,
  RotateCcw,
  BrainCircuit,
  Sparkles,
  TrendingUp,
  FileCheck,

  Share2,
  Scale,
  Layers,
  GitMerge,
  RefreshCw,
  Code2,
  Key,
  Users,
  GitCompare,
  GitPullRequest,
  Lock,
  History,
  Radar,
  Sliders,
  SlidersHorizontal,
  Tag,
  Gauge,
  Package,
  Archive
} from 'lucide-react';

export const NAV_SECTIONS = [
  {
    title: 'Core',
    items: [
      { id: 'overview', label: 'Analyst Home', icon: Activity },
      { id: 'targets', label: 'Target Workspace', icon: Target },
      { id: 'projects', label: 'Projects & Scope', icon: FolderKanban },
      { id: 'programs', label: 'Programs', icon: Award },
    ]
  },
  {
    title: 'Bug Bounty OS',
    items: [
      { id: 'bug_bounty_center', label: 'Bug Bounty Hub', icon: Award },
      { id: 'bug_bounty_queue', label: 'Research Queue', icon: Target },
      { id: 'bug_bounty_sessions', label: 'Hunting Sessions', icon: PlaySquare },
      { id: 'bug_bounty_reports', label: 'Report Builder', icon: FileText },
    ]
  },
  {
    title: 'Attack Surface',
    items: [
      { id: 'attack_surface', label: 'Attack Surface Graph', icon: Network },
      { id: 'auth_flows', label: 'Authentication Flows', icon: Shield },
      { id: 'cookies', label: 'Cookie Intelligence', icon: Layers },
      { id: 'sessions', label: 'Session Intelligence', icon: Key },
      { id: 'auth_crawl', label: 'Auth-Aware Crawling', icon: Globe },
      { id: 'role_context', label: 'Role & Context Mapping', icon: Users },
      { id: 'auth_apis', label: 'Authenticated APIs', icon: Code2 },
      { id: 'session_diff', label: 'Session Differential', icon: GitCompare },
      { id: 'access_control', label: 'Access Control', icon: Lock },
      { id: 'auth_access_regression', label: 'Access Regression', icon: History },
      { id: 'session_scan', label: 'Session Scanner', icon: Radar },
      { id: 'parameter_intel', label: 'Parameter Intelligence', icon: Sliders },
      { id: 'parameter_relationships', label: 'Parameter Relationships', icon: GitFork },
      { id: 'input_classification', label: 'Input Classification', icon: Tag },
      { id: 'reflection_analysis', label: 'Reflection Analysis', icon: Sparkles },
      { id: 'behavior_differential', label: 'Behavior Differential', icon: Activity },
      { id: 'detection_framework', label: 'Vulnerability Detections', icon: ShieldAlert },
      { id: 'vuln_validation', label: 'Vulnerability Validation', icon: ShieldCheck },
      { id: 'context_aware_detection', label: 'Context-Aware Detection', icon: Layers },
      { id: 'detection_confidence', label: 'Detection Confidence', icon: Gauge },
      { id: 'false_positive_reduction', label: 'False-Positive Reduction', icon: ShieldCheck },
      { id: 'detection_research', label: 'Detection Research Lab', icon: FlaskConical },
      { id: 'evidence_intelligence', label: 'Evidence Intelligence', icon: FileCheck },
      { id: 'assets', label: 'Asset Ledger', icon: Database },

      { id: 'discovery', label: 'Discovery Engine', icon: Compass },
      { id: 'websurface', label: 'Web Surface', icon: Globe },
      { id: 'apis', label: 'API Intelligence', icon: Code2 },
    ]
  },
  {
    title: 'Assessments',
    items: [
      { id: 'assessments', label: 'Assessment Center', icon: PlaySquare },
      { id: 'scans', label: 'Recon Scans & Tools', icon: Play },
      { id: 'terminal', label: 'Live Console', icon: Terminal },
      { id: 'orchestration', label: 'Continuous Orchestration', icon: Cpu },
    ]
  },
  {
    title: 'Findings & Analysis',
    items: [
      { id: 'security_research', label: 'Security Research', icon: FlaskConical },
      { id: 'burp_import', label: 'Burp Ingestion', icon: Layers },
      { id: 'http_history', label: 'HTTP History', icon: History },
      { id: 'finding_correlation', label: 'Finding Correlation', icon: GitMerge },
      { id: 'nuclei_orchestration', label: 'Nuclei Scanner', icon: Play },
      { id: 'nuclei_results', label: 'Nuclei Intelligence', icon: Zap },
      { id: 'adaptive_tools', label: 'Adaptive Tool Selection', icon: Sliders },
      { id: 'cross_tool', label: 'Cross-Tool Intelligence', icon: Share2 },
      { id: 'coverage_verification', label: 'Coverage & Verification', icon: ShieldCheck },
      { id: 'agents', label: 'Agent Center', icon: Bot },
      { id: 'findings', label: 'Findings Workspace', icon: Bug, badgeKey: 'findingsCount' },
      { id: 'vulnerability_triage', label: 'Triage Queue', icon: ShieldAlert },
      { id: 'workflow_plans', label: 'Workflow Plans', icon: GitBranch },
      { id: 'investigations', label: 'Investigation Workspace', icon: FolderSearch },
      { id: 'verification', label: 'Verification Center', icon: ShieldCheck },
      { id: 'attack_paths', label: 'Attack Paths', icon: GitFork },
    ]
  },
  {
    title: 'Operations & Remediation',
    items: [
      { id: 'response_center', label: 'Response Center', icon: ShieldAlert, badgeKey: 'activeResponsesCount', badgeColor: '#ef4444' },
      { id: 'operations_center', label: 'Continuous Operations', icon: Activity, badgeKey: 'activeOpsCount', badgeColor: '#3b82f6' },
      { id: 'remediation', label: 'Remediation Center', icon: CheckSquare },
      { id: 'approvals', label: 'Approval Center', icon: ShieldAlert, badgeKey: 'approvalsCount', badgeColor: '#ef4444' },
      { id: 'blockers', label: 'Blocker Center', icon: AlertOctagon, badgeKey: 'blockersCount', badgeColor: '#eab308' },
    ]
  },
  {
    title: 'Intelligence & Campaigns',
    items: [
      { id: 'intelligence_center', label: 'Security Intelligence Center', icon: GitFork },
      { id: 'campaigns', label: 'Campaigns', icon: Target },
      { id: 'intelligence', label: 'Threat Intelligence', icon: Radio },
      { id: 'security_knowledge', label: 'Security Knowledge & Learning', icon: BrainCircuit },
      { id: 'knowledge', label: 'Knowledge Graph', icon: Brain },
      { id: 'copilot', label: 'Analyst Copilot', icon: Bot },
    ]
  },
  {
    title: 'Assurance & Portfolio',
    items: [
      { id: 'mission_control', label: 'Mission Control', icon: Flag },
      { id: 'coordination_center', label: 'Security Coordination', icon: Network },
      { id: 'autonomy_center', label: 'Autonomy Governance', icon: Shield },
      { id: 'optimization_center', label: 'Optimization Center', icon: TrendingUp },
      { id: 'strategy_center', label: 'Adaptive Strategy Center', icon: Sparkles },
      { id: 'resilience_center', label: 'Resilience Center', icon: RotateCcw },
      { id: 'preparedness_center', label: 'Preparedness Center', icon: Compass },
      { id: 'continuous_assurance', label: 'Continuous Verification', icon: CheckSquare },
      { id: 'risk_center', label: 'Continuous Risk Center', icon: ShieldAlert },
      { id: 'architecture_intelligence', label: 'Architecture & Trust Boundaries', icon: Layers },
      { id: 'supply_chain_intelligence', label: 'Software Supply Chain', icon: Package },
      { id: 'secrets_intelligence', label: 'Secrets & Credential Intel', icon: Key },
      { id: 'runtime_validation', label: 'Runtime Validation & Testing', icon: Zap },
      { id: 'security_regression', label: 'Security Regression Intel', icon: RotateCcw },
      { id: 'assessment_orchestration', label: 'Assessment Orchestration', icon: Target },
      { id: 'assessment_intelligence', label: 'Assessment Intelligence', icon: Brain },
      { id: 'intelligence_validation', label: 'Intelligence Validation', icon: Scale },
      { id: 'evidence_provenance', label: 'Evidence Provenance', icon: FileCheck },
      { id: 'policy_governance', label: 'Policy Governance', icon: Sliders },
      { id: 'configuration_integrity', label: 'Configuration Integrity', icon: SlidersHorizontal },
      { id: 'health_diagnostics', label: 'Health & Diagnostics', icon: Activity },
      { id: 'performance_governance', label: 'Performance & Governance', icon: Gauge },
      { id: 'resilience_governance', label: 'Resilience & Recovery', icon: ShieldAlert },
      { id: 'data_lifecycle', label: 'Data Lifecycle & Retention', icon: Archive },
      { id: 'interoperability', label: 'Interoperability & Exchange', icon: Share2 },
      { id: 'observability', label: 'Observability & Tracing', icon: Network },
      { id: 'release_management', label: 'Release & Safe Upgrades', icon: Package },
      { id: 'release_quality', label: 'Release Quality & Acceptance', icon: Award },
      { id: 'capability_verification', label: 'Capability Verification & Conformance', icon: ShieldCheck },
      { id: 'change_intelligence', label: 'Change Impact & State Consistency', icon: GitPullRequest },
      { id: 'decision_lineage', label: 'Decision Lineage & Explainability', icon: GitFork },
      { id: 'knowledge_integrity', label: 'Knowledge Integrity & Fact Consistency', icon: Database },
      { id: 'temporal_intelligence', label: 'Temporal Intelligence & State Reconstruction', icon: History },
      { id: 'graph_integrity', label: 'Graph Integrity & Attack-Path Consistency', icon: Network },
      { id: 'security_simulation', label: 'Decision Simulation & What-If Reasoning', icon: Sliders },
      { id: 'certification', label: 'Capability Integrity & Stage 1–300 Certification', icon: Award },
      { id: 'portfolio', label: 'Security Portfolio', icon: Briefcase },
      { id: 'assurance', label: 'Security Assurance', icon: ShieldCheck },
      { id: 'evidence_federation', label: 'Evidence Federation & Exchange', icon: Share2 },
      { id: 'claims_center', label: 'Claims & Synthesis', icon: Scale },
      { id: 'security_cases', label: 'Security Cases & Composition', icon: Layers },
      { id: 'security_synthesis', label: 'Cross-Case Synthesis & Posture', icon: GitMerge },
      { id: 'continuous_posture', label: 'Continuous Posture & Revalidation', icon: RefreshCw },
      { id: 'validation_orchestration', label: 'Validation Orchestration', icon: Layers },
      { id: 'continuous_trust', label: 'Continuous Trust & Assurance', icon: ShieldCheck },
      { id: 'decisions', label: 'Decision Intelligence', icon: Brain },
      { id: 'exposure_center', label: 'Continuous Exposure', icon: Eye },
    ]
  },
  {
    title: 'Platform & System',
    items: [
      { id: 'data_plane', label: 'Security Data Plane', icon: Database },
      { id: 'execution_control', label: 'Execution Control Plane', icon: Activity },
      { id: 'admin_ops', label: 'Platform & Workers', icon: Server },
      { id: 'tools', label: 'Tool Catalog & Doctor', icon: Wrench },
      { id: 'capabilities', label: 'Capability Registry', icon: Layers },
      { id: 'results', label: 'Operation Results', icon: FileCheck },
      { id: 'reports', label: 'Reports Generator', icon: FileText },
      { id: 'settings', label: 'Settings', icon: Settings },
    ]
  }
];

export default function NavigationSidebar({
  activeTab,
  onSelectTab,
  counts = {},
  onOpenGlossary,
  onOpenLegacyDrawer,
}) {
  const [collapsed, setCollapsed] = useState(false);

  return (
    <aside 
      style={{
        width: collapsed ? '68px' : '250px',
        minWidth: collapsed ? '68px' : '250px',
        height: 'calc(100vh - 56px)',
        background: '#0a0e19',
        borderRight: '1px solid rgba(255, 255, 255, 0.08)',
        display: 'flex',
        flexDirection: 'column',
        transition: 'width 0.2s ease, min-width 0.2s ease',
        overflow: 'hidden',
        zIndex: 10,
        userSelect: 'none',
      }}
      aria-label="Primary Navigation"
    >
      {/* Navigation Links Scrollable Area */}
      <div style={{ flex: 1, overflowY: 'auto', padding: collapsed ? '12px 6px' : '12px 10px' }}>
        {NAV_SECTIONS.map((sec, sIdx) => (
          <div key={sIdx} style={{ marginBottom: '16px' }}>
            {!collapsed && (
              <div style={{
                fontSize: '0.675rem',
                fontWeight: 700,
                textTransform: 'uppercase',
                letterSpacing: '0.08em',
                color: '#64748b',
                padding: '4px 10px 6px',
              }}>
                {sec.title}
              </div>
            )}
            
            <div style={{ display: 'flex', flexDirection: 'column', gap: '2px' }}>
              {sec.items.map((item) => {
                const Icon = item.icon;
                const isActive = activeTab === item.id;
                const count = item.badgeKey ? counts[item.badgeKey] : null;

                return (
                  <button
                    key={item.id}
                    onClick={() => onSelectTab(item.id)}
                    title={collapsed ? item.label : undefined}
                    aria-current={isActive ? 'page' : undefined}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: '10px',
                      padding: collapsed ? '10px 0' : '7px 10px',
                      justifyContent: collapsed ? 'center' : 'flex-start',
                      width: '100%',
                      background: isActive ? 'rgba(59, 130, 246, 0.15)' : 'transparent',
                      color: isActive ? '#60a5fa' : '#94a3b8',
                      border: 'none',
                      borderRadius: '6px',
                      fontSize: '0.8125rem',
                      fontWeight: isActive ? 600 : 500,
                      cursor: 'pointer',
                      transition: 'all 0.15s ease',
                      position: 'relative',
                      textAlign: 'left',
                    }}
                    onMouseEnter={(e) => {
                      if (!isActive) {
                        e.currentTarget.style.background = 'rgba(255, 255, 255, 0.05)';
                        e.currentTarget.style.color = '#f1f5f9';
                      }
                    }}
                    onMouseLeave={(e) => {
                      if (!isActive) {
                        e.currentTarget.style.background = 'transparent';
                        e.currentTarget.style.color = '#94a3b8';
                      }
                    }}
                  >
                    <Icon size={17} style={{ flexShrink: 0, color: isActive ? '#3b82f6' : 'inherit' }} />
                    {!collapsed && (
                      <span style={{ 
                        flex: 1, 
                        overflow: 'hidden', 
                        textOverflow: 'ellipsis', 
                        whiteSpace: 'nowrap' 
                      }}>
                        {item.label}
                      </span>
                    )}

                    {!collapsed && count !== null && count !== undefined && count > 0 && (
                      <span style={{
                        fontSize: '0.675rem',
                        padding: '1px 6px',
                        borderRadius: '999px',
                        background: item.badgeColor ? `${item.badgeColor}22` : 'rgba(59, 130, 246, 0.2)',
                        color: item.badgeColor || '#60a5fa',
                        fontWeight: 'bold',
                        border: `1px solid ${item.badgeColor || 'rgba(59, 130, 246, 0.4)'}`,
                      }}>
                        {count}
                      </span>
                    )}
                  </button>
                );
              })}
            </div>
          </div>
        ))}
      </div>

      {/* Footer Area: Glossary, Legacy Tools & Sidebar Collapse Toggle */}
      <div style={{
        padding: '10px',
        borderTop: '1px solid rgba(255, 255, 255, 0.08)',
        display: 'flex',
        flexDirection: 'column',
        gap: '4px',
        background: '#090d17',
      }}>
        {onOpenLegacyDrawer && (
          <button
            onClick={onOpenLegacyDrawer}
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: collapsed ? 'center' : 'flex-start',
              gap: '8px',
              padding: '6px 8px',
              background: 'rgba(168, 85, 247, 0.1)',
              border: '1px solid rgba(168, 85, 247, 0.25)',
              borderRadius: '6px',
              color: '#c084fc',
              fontSize: '0.775rem',
              cursor: 'pointer',
              fontWeight: 500,
            }}
            title="Access Phase 1–100 Deep Engineering & Compliance Modules"
          >
            <Layers size={15} />
            {!collapsed && <span>Phase 1–100 Tools</span>}
          </button>
        )}

        {onOpenGlossary && (
          <button
            onClick={onOpenGlossary}
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: collapsed ? 'center' : 'flex-start',
              gap: '8px',
              padding: '6px 8px',
              background: 'transparent',
              border: 'none',
              borderRadius: '6px',
              color: '#94a3b8',
              fontSize: '0.775rem',
              cursor: 'pointer',
            }}
            title="View Canonical Glossary"
          >
            <HelpCircle size={15} />
            {!collapsed && <span>Product Glossary</span>}
          </button>
        )}

        <button
          onClick={() => setCollapsed(!collapsed)}
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: collapsed ? 'center' : 'flex-start',
            gap: '8px',
            padding: '6px 8px',
            background: 'transparent',
            border: 'none',
            borderRadius: '6px',
            color: '#64748b',
            fontSize: '0.775rem',
            cursor: 'pointer',
          }}
          title={collapsed ? 'Expand Sidebar' : 'Collapse Sidebar'}
          aria-label={collapsed ? 'Expand Sidebar' : 'Collapse Sidebar'}
        >
          {collapsed ? <ChevronRight size={16} /> : <><ChevronLeft size={16} /><span>Collapse Navigation</span></>}
        </button>
      </div>
    </aside>
  );
}
