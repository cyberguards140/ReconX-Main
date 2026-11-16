import React, { useState, useEffect } from 'react';
import { 
  Shield
} from 'lucide-react';

import NavigationSidebar from './components/NavigationSidebar';
import TopNavBar from './components/TopNavBar';
import CommandPalette from './components/CommandPalette';
import NewTargetWizard from './components/NewTargetWizard';
import BugBountyWorkflowModal from './components/BugBountyWorkflowModal';
import GlossaryModal from './components/GlossaryModal';
import NotificationsDrawer from './components/NotificationsDrawer';
import LegacyPhaseDrawer from './components/cockpit/LegacyPhaseDrawer';
import ScanLauncherModal from './components/cockpit/ScanLauncherModal';
import BreadcrumbNavigation from './components/BreadcrumbNavigation';
import NotFoundView from './views/NotFoundView';

// Core Views
import AnalystHomeView from './views/AnalystHomeView';
import ProjectsView from './views/ProjectsView';
import ProgramManagementView from './views/ProgramManagementView';
import BugBountyCenterView from './views/BugBountyCenterView';

// Attack Surface Views
import AttackSurface from './views/AttackSurface';
import AssetExplorer from './views/AssetExplorer';
import GraphViewer from './components/GraphViewer';
import AssetInventoryView from './views/AssetInventoryView';
import DiscoveryView from './views/DiscoveryView';
import WebSurfaceView from './views/WebSurfaceView';
import ApiCockpitView from './views/cockpit/ApiCockpitView';
import UnifiedAttackSurfaceView from './views/cockpit/UnifiedAttackSurfaceView';
import AuthFlowCockpitView from './views/cockpit/AuthFlowCockpitView';
import CookieIntelligenceCockpitView from './views/cockpit/CookieIntelligenceCockpitView';
import SessionStateCockpitView from './views/cockpit/SessionStateCockpitView';
import AuthAwareCrawlCockpitView from './views/cockpit/AuthAwareCrawlCockpitView';
import RoleContextCockpitView from './views/cockpit/RoleContextCockpitView';
import AuthenticatedAPICockpitView from './views/cockpit/AuthenticatedAPICockpitView';
import SessionDifferentialCockpitView from './views/cockpit/SessionDifferentialCockpitView';
import AccessControlCockpitView from './views/cockpit/AccessControlCockpitView';
import AuthAccessRegressionCockpitView from './views/cockpit/AuthAccessRegressionCockpitView';
import SessionAwareScannerCockpitView from './views/cockpit/SessionAwareScannerCockpitView';
import ParameterIntelligenceCockpitView from './views/cockpit/ParameterIntelligenceCockpitView';
import ParameterRelationshipCockpitView from './views/cockpit/ParameterRelationshipCockpitView';
import InputClassificationCockpitView from './views/cockpit/InputClassificationCockpitView';
import ReflectionCockpitView from './views/cockpit/ReflectionCockpitView';
import BehaviorDifferentialCockpitView from './views/cockpit/BehaviorDifferentialCockpitView';
import DetectionsCockpitView from './views/cockpit/DetectionsCockpitView';
import ContextAwareDetectionCockpitView from './views/cockpit/ContextAwareDetectionCockpitView';
import ConfidenceCockpitView from './views/cockpit/ConfidenceCockpitView';
import FalsePositiveCockpitView from './views/cockpit/FalsePositiveCockpitView';
import ResearchCockpitView from './views/cockpit/ResearchCockpitView';
import EvidenceCockpitView from './views/cockpit/EvidenceCockpitView';
import ArchitectureIntelligenceCockpitView from './views/cockpit/ArchitectureIntelligenceCockpitView';
import SupplyChainCockpitView from './views/cockpit/SupplyChainCockpitView';
import SecretsIntelligenceCockpitView from './views/cockpit/SecretsIntelligenceCockpitView';
import RuntimeValidationCockpitView from './views/cockpit/RuntimeValidationCockpitView';
import SecurityRegressionCockpitView from './views/cockpit/SecurityRegressionCockpitView';
import AssessmentOrchestrationCockpitView from './views/cockpit/AssessmentOrchestrationCockpitView';
import AssessmentIntelligenceCockpitView from './views/cockpit/AssessmentIntelligenceCockpitView';
import IntelligenceValidationCockpitView from './views/cockpit/IntelligenceValidationCockpitView';
import EvidenceProvenanceCockpitView from './views/cockpit/EvidenceProvenanceCockpitView';
import PolicyGovernanceCockpitView from './views/cockpit/PolicyGovernanceCockpitView';
import ConfigurationIntegrityCockpitView from './views/cockpit/ConfigurationIntegrityCockpitView';
import HealthDiagnosticsCockpitView from './views/cockpit/HealthDiagnosticsCockpitView';
import PerformanceGovernanceCockpitView from './views/cockpit/PerformanceGovernanceCockpitView';
import ResilienceCockpitView from './views/cockpit/ResilienceCockpitView';
import DataLifecycleCockpitView from './views/cockpit/DataLifecycleCockpitView';
import InteroperabilityCockpitView from './views/cockpit/InteroperabilityCockpitView';
import ObservabilityCockpitView from './views/cockpit/ObservabilityCockpitView';
import ReleaseManagementCockpitView from './views/cockpit/ReleaseManagementCockpitView';
import ReleaseQualityCockpitView from './views/cockpit/ReleaseQualityCockpitView';
import CapabilityVerificationCockpitView from './views/cockpit/CapabilityVerificationCockpitView';
import ChangeIntelligenceCockpitView from './views/cockpit/ChangeIntelligenceCockpitView';
import DecisionLineageCockpitView from './views/cockpit/DecisionLineageCockpitView';
import KnowledgeIntegrityCockpitView from './views/cockpit/KnowledgeIntegrityCockpitView';
import TemporalIntelligenceCockpitView from './views/cockpit/TemporalIntelligenceCockpitView';
import GraphIntegrityCockpitView from './views/cockpit/GraphIntegrityCockpitView';
import SecuritySimulationCockpitView from './views/cockpit/SecuritySimulationCockpitView';
import CertificationCockpitView from './views/cockpit/CertificationCockpitView';
import VulnerabilityValidationCockpitView from './views/cockpit/VulnerabilityValidationCockpitView';
import GraphQLDifferentialCockpitView from './views/cockpit/GraphQLDifferentialCockpitView';
import LoopbackCanaryCockpitView from './views/cockpit/LoopbackCanaryCockpitView';
import WebSocketDifferentialCockpitView from './views/cockpit/WebSocketDifferentialCockpitView';
import AuthStateComparisonCockpitView from './views/cockpit/AuthStateComparisonCockpitView';
import ObjectAuthorizationCockpitView from './views/cockpit/ObjectAuthorizationCockpitView';
import CrossEndpointCorrelationCockpitView from './views/cockpit/CrossEndpointCorrelationCockpitView';
import DetectionQualityBenchmarkCockpitView from './views/cockpit/DetectionQualityBenchmarkCockpitView';
import ValidationCertificationCockpitView from './views/cockpit/ValidationCertificationCockpitView';
import ContextualInjectionCockpitView from './views/cockpit/ContextualInjectionCockpitView';
import DomInjectionCockpitView from './views/cockpit/DomInjectionCockpitView';
import SstiCockpitView from './views/cockpit/SstiCockpitView';
import PathTraversalCockpitView from './views/cockpit/PathTraversalCockpitView';
import FileHandlingCockpitView from './views/cockpit/FileHandlingCockpitView';
import SsrfValidationCockpitView from './views/cockpit/SsrfValidationCockpitView';
import SmugglingValidationCockpitView from './views/cockpit/SmugglingValidationCockpitView';
import CorrelationCockpitView from './views/cockpit/CorrelationCockpitView';
import SessionLifecycleCockpitView from './views/cockpit/SessionLifecycleCockpitView';
import CookiePolicyCockpitView from './views/cockpit/CookiePolicyCockpitView';
import AuthWorkflowCockpitView from './views/cockpit/AuthWorkflowCockpitView';
import HorizontalPrivilegeCockpitView from './views/cockpit/HorizontalPrivilegeCockpitView';
import VerticalPrivilegeCockpitView from './views/cockpit/VerticalPrivilegeCockpitView';
import MultiRoleDiffCockpitView from './views/cockpit/MultiRoleDiffCockpitView';
import AuthCorrelationCockpitView from './views/cockpit/AuthCorrelationCockpitView';
import AuthzCertificationCockpitView from './views/cockpit/AuthzCertificationCockpitView';
import UnifiedEvidenceCockpitView from './views/cockpit/UnifiedEvidenceCockpitView';
import EvidenceIntegrityCockpitView from './views/cockpit/EvidenceIntegrityCockpitView';
import ConfidenceCalibrationCockpitView from './views/cockpit/ConfidenceCalibrationCockpitView';
import ConfidenceDriftCockpitView from './views/cockpit/ConfidenceDriftCockpitView';
import BehavioralBaselineCockpitView from './views/cockpit/BehavioralBaselineCockpitView';
import StateTransitionCockpitView from './views/cockpit/StateTransitionCockpitView';
import WorkflowGraphCockpitView from './views/cockpit/WorkflowGraphCockpitView';
import WorkflowInvariantsCockpitView from './views/cockpit/WorkflowInvariantsCockpitView';
import RootCauseCockpitView from './views/cockpit/RootCauseCockpitView';
import HypothesisTestingCockpitView from './views/cockpit/HypothesisTestingCockpitView';
import InvestigationOrchestrationCockpitView from './views/cockpit/InvestigationOrchestrationCockpitView';
import InvestigationCoordinationCockpitView from './views/cockpit/InvestigationCoordinationCockpitView';
import InvestigationFeedbackCockpitView from './views/cockpit/InvestigationFeedbackCockpitView';
import IntelligenceQACockpitView from './views/cockpit/IntelligenceQACockpitView';
import SecurityCoverageCockpitView from './views/cockpit/SecurityCoverageCockpitView';
import CoverageOptimizationCockpitView from './views/cockpit/CoverageOptimizationCockpitView';
import OutcomeReconciliationCockpitView from './views/cockpit/OutcomeReconciliationCockpitView';
import InvestigationKnowledgeCockpitView from './views/cockpit/InvestigationKnowledgeCockpitView';
import PatternValidationCockpitView from './views/cockpit/PatternValidationCockpitView';
import StrategySynthesisCockpitView from './views/cockpit/StrategySynthesisCockpitView';
import StrategyEvaluationCockpitView from './views/cockpit/StrategyEvaluationCockpitView';
import PortfolioOptimizationCockpitView from './views/cockpit/PortfolioOptimizationCockpitView';
import ExecutionMonitoringCockpitView from './views/cockpit/ExecutionMonitoringCockpitView';
import InvestigationAssuranceCockpitView from './views/cockpit/InvestigationAssuranceCockpitView';
import InvestigationRepairCockpitView from './views/cockpit/InvestigationRepairCockpitView';
import IntegrityMonitoringCockpitView from './views/cockpit/IntegrityMonitoringCockpitView';
import TrustAnalyticsCockpitView from './views/cockpit/TrustAnalyticsCockpitView';
import IntegrityResponseCockpitView from './views/cockpit/IntegrityResponseCockpitView';
import ResponseEffectivenessCockpitView from './views/cockpit/ResponseEffectivenessCockpitView';
import ResponseIntelligenceCockpitView from './views/cockpit/ResponseIntelligenceCockpitView';
import DecisionQualityCockpitView from './views/cockpit/DecisionQualityCockpitView';
import PolicyEvolutionCockpitView from './views/cockpit/PolicyEvolutionCockpitView';
import RecommendationPolicyGovernanceCockpitView from './views/cockpit/RecommendationPolicyGovernanceCockpitView';
import DecisionGovernanceAssuranceCockpitView from './views/cockpit/DecisionGovernanceAssuranceCockpitView';



// Assessment Views
import AssessmentCenterView from './views/AssessmentCenterView';
import ScansView from './views/ScansView';
import LiveTerminalView from './views/LiveTerminalView';
import OrchestrationView from './views/OrchestrationView';

// Findings & Analysis Views
import SecurityResearchView from './views/SecurityResearchView';
import BurpImportView from './views/cockpit/BurpImportView';
import HTTPHistoryView from './views/cockpit/HTTPHistoryView';
import FindingCorrelationView from './views/cockpit/FindingCorrelationView';
import NucleiOrchestrationView from './views/cockpit/NucleiOrchestrationView';
import NucleiResultsView from './views/cockpit/NucleiResultsView';
import AdaptiveToolSelectionView from './views/cockpit/AdaptiveToolSelectionView';
import CrossToolIntelligenceView from './views/cockpit/CrossToolIntelligenceView';
import CoverageVerificationView from './views/cockpit/CoverageVerificationView';
import AgentCenterView from './views/AgentCenterView';
import FindingsView from './views/FindingsView';
import InvestigationWorkspaceView from './views/InvestigationWorkspaceView';
import EvidenceIntelligenceCockpit from './components/EvidenceIntelligenceCockpit';
import ResearchKnowledgeGraphCockpit from './components/ResearchKnowledgeGraphCockpit';
import VulnerabilityTriageCockpit from './components/VulnerabilityTriageCockpit';
import ResearchWorkflowPlanCockpit from './components/ResearchWorkflowPlanCockpit';
import WorkflowSimulationCockpit from './components/WorkflowSimulationCockpit';
import WorkflowPolicyApprovalCockpit from './components/WorkflowPolicyApprovalCockpit';
import OperationTrackingCockpit from './components/OperationTrackingCockpit';
import WorkflowVerificationCockpit from './components/WorkflowVerificationCockpit';
import WorkflowQualityCockpit from './components/WorkflowQualityCockpit';
import CrossWorkflowIntelligenceCockpit from './components/CrossWorkflowIntelligenceCockpit';
import ResearchExperimentCockpit from './components/ResearchExperimentCockpit';
import ResearchPlaybookCockpit from './components/ResearchPlaybookCockpit';
import PlaybookIntelligenceCockpit from './components/PlaybookIntelligenceCockpit';
import PlaybookMaintenanceCockpit from './components/PlaybookMaintenanceCockpit';
import PlaybookGovernanceCockpit from './components/PlaybookGovernanceCockpit';
import UnifiedResearchIntelligenceCockpit from './components/UnifiedResearchIntelligenceCockpit';
import ResearchIntelligenceGovernanceCockpit from './components/ResearchIntelligenceGovernanceCockpit';
import ResearchOrchestrationCockpit from './components/ResearchOrchestrationCockpit';
import ResearchMemoryCockpit from './components/ResearchMemoryCockpit';
import ResearchReasoningCockpit from './components/ResearchReasoningCockpit';
import AttackPathIntelligenceCockpit from './components/AttackPathIntelligenceCockpit';
import AttackPathValidationCockpit from './components/AttackPathValidationCockpit';
import AttackPathPrioritizationCockpit from './components/AttackPathPrioritizationCockpit';
import ExposureDriftMonitoringCockpit from './components/ExposureDriftMonitoringCockpit';
import PredictiveExposureIntelligenceCockpit from './components/PredictiveExposureIntelligenceCockpit';
import ResearchCampaignOrchestrationCockpit from './components/ResearchCampaignOrchestrationCockpit';
import ResearchCampaignPortfolioCockpit from './components/ResearchCampaignPortfolioCockpit';
import VerificationView from './views/VerificationView';
import AttackPathsView from './views/AttackPathsView';

// Operations & Remediation Views
import SecurityResponseCenterView from './views/SecurityResponseCenterView';
import SecurityOperationsCenterView from './views/SecurityOperationsCenterView';
import SecurityOperationsView from './views/SecurityOperationsView';
import ApprovalCenterView from './views/ApprovalCenterView';
import BlockerCenterView from './views/BlockerCenterView';

// Intelligence & Campaigns Views
import CampaignDashboardView from './views/CampaignDashboardView';
import IntelligenceCenterView from './views/IntelligenceCenterView';
import KnowledgeCenterView from './views/KnowledgeCenterView';
import SecurityKnowledgeView from './views/SecurityKnowledgeView';
import CopilotView from './views/CopilotView';
import SecurityIntelligenceCenterView from './views/SecurityIntelligenceCenterView';

// Portfolio & Assurance Views
import SecurityPortfolioCenterView from './views/SecurityPortfolioCenterView';
import AssuranceCenterView from './views/AssuranceCenterView';
import SecurityDecisionIntelligenceView from './views/SecurityDecisionIntelligenceView';
import ExposureCenterView from './views/ExposureCenterView';
import SecurityRiskCenterView from './views/SecurityRiskCenterView';
import ResilienceCenterView from './views/ResilienceCenterView';
import PreparednessCenterView from './views/PreparednessCenterView';
import ContinuousAssuranceView from './views/ContinuousAssuranceView';
import SecurityStrategyView from './views/SecurityStrategyView';
import OptimizationCenterView from './views/OptimizationCenterView';
import AutonomyCenterView from './views/AutonomyCenterView';
import CoordinationCenterView from './views/CoordinationCenterView';
import MissionControlView from './views/MissionControlView';
import EvidenceFederationCenterView from './views/EvidenceFederationCenterView';
import ClaimIntelligenceCenterView from './views/ClaimIntelligenceCenterView';
import SecurityCaseCenterView from './views/SecurityCaseCenterView';
import SecuritySynthesisCenterView from './views/SecuritySynthesisCenterView';
import ContinuousSecurityCenterView from './views/ContinuousSecurityCenterView';
import ValidationOrchestrationView from './views/ValidationOrchestrationView';
import SecurityAssuranceView from './views/SecurityAssuranceView';

// System & Admin Views
import SecurityDataCenterView from './views/SecurityDataCenterView';
import ExecutionControlCenterView from './views/ExecutionControlCenterView';
import AdminOperationsDashboardView from './views/AdminOperationsDashboardView';
import ToolsView from './views/ToolsView';
import TargetWorkspaceView from './views/cockpit/TargetWorkspaceView';
import ReconXClassicView from './views/cockpit/ReconXClassicView';
import CapabilityBrowserView from './views/CapabilityBrowserView';
import OperationResultsWorkspaceView from './views/OperationResultsWorkspaceView';
import ReportsView from './views/ReportsView';
import SettingsView from './views/SettingsView';

import { apiFetch, ensureAuth, getSavedUser, login, register, logout } from './api/client';

function AuthModal({ onClose, onAuthSuccess }) {
  const [isRegister, setIsRegister] = useState(false);
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState('admin');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      if (isRegister) {
        await register(username, email, password, role);
      } else {
        await login(username, password);
      }
      onAuthSuccess(getSavedUser());
      onClose();
    } catch (err) {
      setError(err.message || 'Authentication failed');
    } finally {
      setLoading(false);
    }
  };

  const handleDemoLogin = async () => {
    setError('');
    setLoading(true);
    try {
      await login('analyst_test', 'Passw0rd1234!');
      onAuthSuccess(getSavedUser());
      onClose();
    } catch (err) {
      setError('Demo analyst account not pre-seeded. Please register a new operator account.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{
      position: 'fixed',
      top: 0, left: 0, right: 0, bottom: 0,
      background: 'rgba(0, 0, 0, 0.75)',
      backdropFilter: 'blur(6px)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      zIndex: 3000,
    }}>
      <div className="glass-panel" style={{ width: '420px', padding: '28px', borderRadius: '12px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '20px' }}>
          <Shield size={24} color="#3b82f6" />
          <h3 style={{ margin: 0 }}>{isRegister ? 'Create Horizon Account' : 'Horizon Authentication'}</h3>
        </div>

        {error && (
          <div style={{
            background: 'rgba(239, 68, 68, 0.15)',
            border: '1px solid rgba(239, 68, 68, 0.3)',
            color: '#f87171',
            padding: '10px',
            borderRadius: '6px',
            fontSize: '0.8rem',
            marginBottom: '16px',
          }}>
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
          <div>
            <label className="text-xs" style={{ display: 'block', marginBottom: '4px', color: '#94a3b8' }}>Username</label>
            <input
              className="input-field"
              type="text"
              required
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="e.g. lead_analyst"
              style={{ width: '100%' }}
            />
          </div>

          {isRegister && (
            <div>
              <label className="text-xs" style={{ display: 'block', marginBottom: '4px', color: '#94a3b8' }}>Email Address</label>
              <input
                className="input-field"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="analyst@domain.com"
                style={{ width: '100%' }}
              />
            </div>
          )}

          <div>
            <label className="text-xs" style={{ display: 'block', marginBottom: '4px', color: '#94a3b8' }}>Password</label>
            <input
              className="input-field"
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••••••"
              style={{ width: '100%' }}
            />
          </div>

          {isRegister && (
            <div>
              <label className="text-xs" style={{ display: 'block', marginBottom: '4px', color: '#94a3b8' }}>Role</label>
              <select
                className="input-field"
                value={role}
                onChange={(e) => setRole(e.target.value)}
                style={{ width: '100%' }}
              >
                <option value="admin">Administrator (Full Access & Personal Mode)</option>
                <option value="operator">Operator (Create & Run Scans)</option>
                <option value="viewer">Viewer (Read Only)</option>
              </select>
            </div>
          )}

          <div style={{ display: 'flex', gap: '10px', marginTop: '10px' }}>
            <button
              type="submit"
              className="btn btn-primary"
              disabled={loading}
              style={{ flex: 1, justifyContent: 'center' }}
            >
              {loading ? 'Processing...' : (isRegister ? 'Register & Sign In' : 'Sign In')}
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setIsRegister(!isRegister)}
              style={{ flex: 1, justifyContent: 'center' }}
            >
              {isRegister ? 'Back to Login' : 'Create Account'}
            </button>
          </div>

          {!isRegister && (
            <button
              type="button"
              onClick={handleDemoLogin}
              disabled={loading}
              style={{
                background: 'transparent',
                border: 'none',
                color: '#64748b',
                fontSize: '0.75rem',
                cursor: 'pointer',
                textAlign: 'center',
                marginTop: '4px',
                textDecoration: 'underline',
              }}
            >
              Quick Test: Sign in with demo account
            </button>
          )}
        </form>
      </div>
    </div>
  );
}

const KNOWN_TABS = new Set([
  'overview', 'projects', 'targets', 'target_workspace', 'programs',
  'bug_bounty_center', 'bug_bounty_queue', 'bug_bounty_sessions', 'bug_bounty_reports',
  'attack_surface', 'auth_flows', 'cookies', 'sessions', 'auth_crawl', 'role_context',
  'auth_apis', 'session_diff', 'access_control', 'auth_access_regression', 'session_scan',
  'parameter_intel', 'parameter_relationships', 'input_classification', 'reflection_analysis',
  'behavior_differential', 'detection_framework', 'context_aware_detection',
  'detection_confidence', 'false_positive_reduction', 'detection_research',
  'evidence_intelligence', 'evidence', 'stage372', 'unified_evidence_intelligence', 'assets', 'discovery', 'websurface', 'apis',
  'assessments', 'scans', 'recon', 'terminal', 'orchestration',
  'security_research', 'burp_import', 'http_history', 'history', 'finding_correlation',
  'nuclei_orchestration', 'nuclei_results', 'adaptive_tools', 'cross_tool',
  'coverage_verification', 'agents', 'agent_center', 'findings', 'investigations',
  'verification', 'attack_paths', 'response_center', 'operations_center', 'remediation',
  'approvals', 'blockers', 'campaigns', 'intelligence_center', 'intelligence',
  'security_knowledge', 'knowledge', 'copilot', 'mission_control', 'coordination_center',
  'autonomy_center', 'optimization_center', 'strategy_center', 'resilience_center',
  'preparedness_center', 'continuous_assurance', 'risk_center',
  'architecture_intelligence', 'supply_chain_intelligence', 'secrets_intelligence',
  'runtime_validation', 'security_regression', 'assessment_orchestration',
  'assessment_intelligence', 'intelligence_validation', 'evidence_provenance',
  'cross_endpoint_correlation', 'policy_governance', 'configuration_integrity',
  'health_diagnostics', 'performance_governance', 'resilience_governance',
  'data_lifecycle', 'interoperability', 'observability', 'release_management',
  'release_quality', 'capability_verification', 'change_intelligence',
  'decision_lineage', 'knowledge_integrity', 'temporal_intelligence',
  'graph_integrity', 'security_simulation', 'certification', 'vuln_validation',
  'graphql_diff', 'loopback_canary', 'websocket_diff', 'auth_state_comparison',
  'object_authorization', 'detection_quality_benchmark', 'validation_certification',
  'contextual_injection', 'dom_injection', 'ssti', 'path_traversal',
  'file_handling', 'ssrf_validation', 'smuggling_validation', 'correlation',
  'session_lifecycle', 'cookie_policy', 'auth_workflow', 'horizontal_privilege',
  'vertical_privilege', 'multi_role_diff', 'auth_correlation', 'authz_certification',
  'unified_evidence', 'evidence_integrity', 'confidence_calibration', 'confidence_drift',
  'behavioral_baseline', 'state_transition', 'workflow_graph', 'workflow_invariants',
  'root_cause', 'hypothesis_testing', 'evidence_discrimination', 'investigation_planning',
  'investigation_orchestration', 'investigation_coordination', 'investigation_scheduling',
  'investigation_feedback', 'investigation_optimization', 'intelligence_qa',
  'intelligence_certification', 'security_coverage', 'coverage_intelligence',
  'coverage_optimization', 'remediation_planning', 'outcome_reconciliation',
  'coverage_reconciliation', 'investigation_knowledge', 'knowledge_graph',
  'pattern_validation', 'cross_case_generalization', 'strategy_synthesis',
  'context_adaptation', 'strategy_evaluation', 'strategy_selection',
  'portfolio_optimization', 'investigation_portfolio', 'execution_monitoring',
  'investigation_monitoring', 'investigation_assurance', 'assurance_capstone',
  'investigation_repair', 'repair_recovery', 'integrity_monitoring', 'continuous_trust',
  'trust_analytics', 'incident_correlation', 'integrity_response',
  'incident_response_354', 'response_effectiveness', 'incident_effectiveness',
  'response_intelligence', 'incident_intelligence', 'response_benchmarking',
  'decision_quality', 'decision_calibration', 'policy_evolution', 'drift_detection',
  'recommendation_policy_governance', 'governance_assurance',
  'decision_governance_assurance', 'portfolio', 'assurance', 'decisions',
  'evidence_federation', 'claims_center', 'security_cases', 'security_synthesis',
  'continuous_posture', 'validation_orchestration', 'exposure_center',
  'data_plane', 'execution_control', 'admin_ops', 'tools', 'reconx_classic',
  'capabilities', 'results', 'operations', 'operation_results', 'operation-results', 'reports', 'settings',
  ...Array.from({ length: 65 }, (_, i) => `stage${301 + i}`),
]);

function getInitialTab() {
  const hash = window.location.hash.replace(/^#\/?/, '').trim();
  if (hash) {
    return hash;
  }
  const params = new URLSearchParams(window.location.search);
  const tabParam = params.get('tab');
  if (tabParam) {
    return tabParam.trim();
  }
  return 'overview';
}

export default function App() {
  const [activeTab, setActiveTab] = useState(getInitialTab);
  const [currentUser, setCurrentUser] = useState(getSavedUser());
  const [showAuthModal, setShowAuthModal] = useState(false);
  const [projects, setProjects] = useState([]);
  const [activeProjectId, setActiveProjectId] = useState(
    localStorage.getItem('horizon_active_project') || localStorage.getItem('reconx_active_project') || ''
  );
  const [selectedScanId, setSelectedScanId] = useState('');
  const [selectedNode, setSelectedNode] = useState(null);
  const [graphData, setGraphData] = useState({ nodes: [], edges: [] });
  const [investigationContextFinding, setInvestigationContextFinding] = useState(null);

  // Density Mode State
  const [density, setDensity] = useState(
    localStorage.getItem('horizon_density') || 'comfortable'
  );

  // Modals & Drawers
  const [showCommandPalette, setShowCommandPalette] = useState(false);
  const [showNewTargetWizard, setShowNewTargetWizard] = useState(false);
  const [showBugBountyModal, setShowBugBountyModal] = useState(false);
  const [showGlossaryModal, setShowGlossaryModal] = useState(false);
  const [showNotificationsDrawer, setShowNotificationsDrawer] = useState(false);
  const [showLegacyDrawer, setShowLegacyDrawer] = useState(false);
  const [showScanLauncher, setShowScanLauncher] = useState(false);

  // Counts & Notifications
  const [badgeCounts, setBadgeCounts] = useState({
    approvalsCount: 0,
    blockersCount: 0,
    findingsCount: 0,
  });
  const [notifications, setNotifications] = useState([]);
  const [selectedOperationId, setSelectedOperationId] = useState(null);

  // Unified navigation handler synchronizing URL hash & browser history
  const handleNavigate = (tabId, options = {}) => {
    if (!tabId) return;
    if (options && options.operationId) {
      setSelectedOperationId(options.operationId);
    }
    setActiveTab(tabId);
    const targetHash = `#/${tabId}`;
    if (window.location.hash !== targetHash) {
      window.history.pushState({ tab: tabId }, '', targetHash);
    }
    const cleanLabel = tabId.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
    document.title = `Horizon - ${cleanLabel}`;
  };

  // Browser Back/Forward navigation listener
  useEffect(() => {
    const handleLocationChange = () => {
      const rawHash = window.location.hash.replace(/^#\/?/, '').trim();
      if (rawHash && rawHash !== activeTab) {
        setActiveTab(rawHash);
        const cleanLabel = rawHash.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
        document.title = `Horizon - ${cleanLabel}`;
      }
    };

    window.addEventListener('popstate', handleLocationChange);
    window.addEventListener('hashchange', handleLocationChange);
    return () => {
      window.removeEventListener('popstate', handleLocationChange);
      window.removeEventListener('hashchange', handleLocationChange);
    };
  }, [activeTab]);

  // Sync Density Mode with Document
  useEffect(() => {
    document.documentElement.setAttribute('data-density', density);
    localStorage.setItem('horizon_density', density);
  }, [density]);

  const toggleDensity = () => {
    setDensity(prev => prev === 'compact' ? 'comfortable' : 'compact');
  };

  // Keyboard shortcut listener for Ctrl+K / Cmd+K
  useEffect(() => {
    const handleGlobalKeyDown = (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setShowCommandPalette(prev => !prev);
      }
    };
    window.addEventListener('keydown', handleGlobalKeyDown);
    return () => window.removeEventListener('keydown', handleGlobalKeyDown);
  }, []);

  const fetchProjects = async () => {
    try {
      await ensureAuth();
      const res = await apiFetch('/api/v1/projects');
      if (res.ok) {
        const data = await res.json();
        setProjects(data);
        if (!activeProjectId && data.length > 0) {
          handleSelectProject(data[0].id);
        }
      }
    } catch (e) {
      console.error('Failed to load projects', e);
    }
  };

  const fetchGraphAndCounts = async () => {
    if (!activeProjectId) return;

    try {
      const res = await apiFetch('/api/v1/assets/all/graph');
      if (res.ok) {
        const data = await res.json();
        if (data.nodes && data.nodes.length > 0) {
          setGraphData({
            nodes: data.nodes.map(n => ({
              id: n.id,
              label: n.value,
              group: n.type?.toLowerCase() || 'asset',
              val: 4,
            })),
            edges: (data.edges || []).map(e => ({
              source: e.source,
              target: e.target,
            })),
          });
        }
      }
    } catch (e) {}

    try {
      const [apprRes, blkRes, findRes] = await Promise.all([
        apiFetch(`/api/v1/projects/${activeProjectId}/approvals`).catch(() => null),
        apiFetch(`/api/v1/projects/${activeProjectId}/assessments/blockers`).catch(() => null),
        apiFetch(`/api/v1/projects/${activeProjectId}/findings?limit=100`).catch(() => null),
      ]);

      const notifs = [];
      let apprCount = 0;
      let blkCount = 0;
      let findCount = 0;

      if (apprRes && apprRes.ok) {
        const apprs = await apprRes.json();
        const pending = apprs.filter(a => a.status === 'PENDING');
        apprCount = pending.length;
        pending.forEach(p => {
          notifs.push({
            id: `notif_appr_${p.id}`,
            title: `Pending Verification Approval: Plan #${p.plan_id}`,
            message: p.reason || 'Operator sign-off required before active verification.',
            severity: 'HIGH',
            type: 'APPROVAL',
            time: 'Pending review',
          });
        });
      }

      if (blkRes && blkRes.ok) {
        const blks = await blkRes.json();
        blkCount = blks.length;
        blks.forEach(b => {
          notifs.push({
            id: `notif_blk_${b.id}`,
            title: b.title,
            message: b.recommended_action,
            severity: b.severity || 'CRITICAL',
            type: 'BLOCKER',
            time: 'Active bottleneck',
          });
        });
      }

      if (findRes && findRes.ok) {
        const finds = await findRes.json();
        findCount = finds.length;
      }

      setBadgeCounts({
        approvalsCount: apprCount,
        blockersCount: blkCount,
        findingsCount: findCount,
      });
      setNotifications(notifs);
    } catch (e) {}
  };

  useEffect(() => {
    fetchProjects();
  }, []);

  useEffect(() => {
    if (activeProjectId) {
      fetchGraphAndCounts();
    }
  }, [activeProjectId]);

  const handleSelectProject = (projId) => {
    setActiveProjectId(projId);
    localStorage.setItem('horizon_active_project', projId);
    localStorage.setItem('reconx_active_project', projId);
  };

  const handleOpenTerminal = (scanId) => {
    setSelectedScanId(scanId);
    handleNavigate('terminal');
  };

  const handleOpenInvestigationWithFinding = (finding) => {
    setInvestigationContextFinding(finding);
    handleNavigate('investigations');
  };

  const activeProject = projects.find(p => p.id === activeProjectId);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100vh', background: '#080c16', overflow: 'hidden' }}>
      {/* Top Navigation Bar */}
      <TopNavBar
        projects={projects}
        activeProjectId={activeProjectId}
        onSelectProject={handleSelectProject}
        onOpenCommandPalette={() => setShowCommandPalette(true)}
        onOpenNewTargetWizard={() => setShowNewTargetWizard(true)}
        onOpenBugBountyModal={() => setShowBugBountyModal(true)}
        onNavigate={handleNavigate}
        density={density}
        onToggleDensity={toggleDensity}
        notificationsCount={notifications.length}
        onToggleNotifications={() => setShowNotificationsDrawer(prev => !prev)}
        currentUser={currentUser}
        onOpenAuth={() => setShowAuthModal(true)}
        onLogout={() => {
          logout();
          setCurrentUser(null);
          setShowAuthModal(true);
        }}
      />

      {/* Main Layout: Left Categorized Sidebar + Center Content View */}
      <div style={{ display: 'flex', flex: 1, overflow: 'hidden', position: 'relative' }}>
        <NavigationSidebar
          activeTab={activeTab}
          onSelectTab={handleNavigate}
          counts={badgeCounts}
          onOpenGlossary={() => setShowGlossaryModal(true)}
          onOpenLegacyDrawer={() => setShowLegacyDrawer(true)}
        />

        <main style={{ flex: 1, overflow: 'auto', position: 'relative' }}>
          {/* Breadcrumb & Contextual Navigation Trail */}
          <BreadcrumbNavigation
            activeTab={activeTab}
            onNavigate={handleNavigate}
            activeProject={activeProject}
            activeFinding={investigationContextFinding}
          />
          {/* 1. Core Views */}
          {activeTab === 'overview' && (
            <div className="main-view">
              <AnalystHomeView
                activeProject={activeProject}
                onNavigate={setActiveTab}
                onOpenNewTargetWizard={() => setShowNewTargetWizard(true)}
                onOpenBugBountyModal={() => setShowBugBountyModal(true)}
                graphData={graphData}
                selectedNode={selectedNode}
                onSelectNode={setSelectedNode}
              />
            </div>
          )}
          {activeTab === 'projects' && (
            <div className="main-view">
              <ProjectsView activeProjectId={activeProjectId} onSelectProject={handleSelectProject} />
            </div>
          )}
          {(activeTab === 'targets' || activeTab === 'target_workspace') && (
            <div className="main-view" style={{ padding: 0 }}>
              <TargetWorkspaceView
                activeProject={activeProject}
                onNavigate={setActiveTab}
                onOpenScanLauncher={() => setShowScanLauncher(true)}
                onSelectFindingForInvestigation={handleOpenInvestigationWithFinding}
              />
            </div>
          )}
          {activeTab === 'programs' && (
            <div className="main-view">
              <ProgramManagementView activeProject={activeProject} />
            </div>
          )}

          {/* Bug Bounty OS Views */}
          {activeTab === 'bug_bounty_center' && (
            <div className="main-view">
              <BugBountyCenterView activeProject={activeProject} initialTab="programs" />
            </div>
          )}
          {activeTab === 'bug_bounty_queue' && (
            <div className="main-view">
              <BugBountyCenterView activeProject={activeProject} initialTab="queue" />
            </div>
          )}
          {activeTab === 'bug_bounty_sessions' && (
            <div className="main-view">
              <BugBountyCenterView activeProject={activeProject} initialTab="sessions" />
            </div>
          )}
          {activeTab === 'bug_bounty_reports' && (
            <div className="main-view">
              <BugBountyCenterView activeProject={activeProject} initialTab="reports" />
            </div>
          )}

          {/* 2. Attack Surface Views */}
          {activeTab === 'attack_surface' && (
            <div className="main-view" style={{ padding: 0 }}>
              <UnifiedAttackSurfaceView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'auth_flows' && (
            <div className="main-view" style={{ padding: 0 }}>
              <AuthFlowCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'cookies' && (
            <div className="main-view" style={{ padding: 0 }}>
              <CookieIntelligenceCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'sessions' && (
            <div className="main-view" style={{ padding: 0 }}>
              <SessionStateCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'auth_crawl' && (
            <div className="main-view" style={{ padding: 0 }}>
              <AuthAwareCrawlCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'role_context' && (
            <div className="main-view" style={{ padding: 0 }}>
              <RoleContextCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'auth_apis' && (
            <div className="main-view" style={{ padding: 0 }}>
              <AuthenticatedAPICockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'session_diff' && (
            <div className="main-view" style={{ padding: 0 }}>
              <SessionDifferentialCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'access_control' && (
            <div className="main-view" style={{ padding: 0 }}>
              <AccessControlCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'auth_access_regression' && (
            <div className="main-view" style={{ padding: 0 }}>
              <AuthAccessRegressionCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'session_scan' && (
            <div className="main-view" style={{ padding: 0 }}>
              <SessionAwareScannerCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'parameter_intel' && (
            <div className="main-view" style={{ padding: 0 }}>
              <ParameterIntelligenceCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'parameter_relationships' && (
            <div className="main-view" style={{ padding: 0 }}>
              <ParameterRelationshipCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'input_classification' && (
            <div className="main-view" style={{ padding: 0 }}>
              <InputClassificationCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'reflection_analysis' && (
            <div className="main-view" style={{ padding: 0 }}>
              <ReflectionCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'behavior_differential' && (
            <div className="main-view" style={{ padding: 0 }}>
              <BehaviorDifferentialCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'detection_framework' && (
            <div className="main-view" style={{ padding: 0 }}>
              <DetectionsCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'context_aware_detection' && (
            <div className="main-view" style={{ padding: 0 }}>
              <ContextAwareDetectionCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'detection_confidence' && (
            <div className="main-view" style={{ padding: 0 }}>
              <ConfidenceCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'false_positive_reduction' && (
            <div className="main-view" style={{ padding: 0 }}>
              <FalsePositiveCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'detection_research' && (
            <div className="main-view" style={{ padding: 0 }}>
              <ResearchCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'evidence_intelligence' || activeTab === 'evidence') && (
            <div className="main-view" style={{ padding: 0 }}>
              <EvidenceCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'stage372' || activeTab === 'unified_evidence_intelligence') && (
            <div className="main-view" style={{ padding: '16px' }}>
              <EvidenceIntelligenceCockpit />
            </div>
          )}
          {(activeTab === 'stage373' || activeTab === 'research_knowledge_graph') && (
            <div className="main-view" style={{ padding: '16px' }}>
              <ResearchKnowledgeGraphCockpit />
            </div>
          )}
          {(activeTab === 'stage374' || activeTab === 'vulnerability_triage' || activeTab === 'triage_queue') && (
            <div className="main-view" style={{ padding: '16px' }}>
              <VulnerabilityTriageCockpit projectId={activeProjectId} />
            </div>
          )}
          {(activeTab === 'stage376' || activeTab === 'workflow_plans' || activeTab === 'workflow_plan') && (
            <div className="main-view" style={{ padding: '16px' }}>
              <ResearchWorkflowPlanCockpit projectId={activeProjectId} />
            </div>
          )}
          {(activeTab === 'stage377' || activeTab === 'workflow_simulation' || activeTab === 'simulation_preview') && (
            <div className="main-view" style={{ padding: '16px' }}>
              <WorkflowSimulationCockpit planId="PLAN-HZN-STAGE376-001" />
            </div>
          )}
          {(activeTab === 'stage378' || activeTab === 'workflow_policy' || activeTab === 'policy_enforcement') && (
            <div className="main-view" style={{ padding: '16px' }}>
              <WorkflowPolicyApprovalCockpit planId="PLAN-HZN-STAGE376-001" />
            </div>
          )}
          {(activeTab === 'stage379' || activeTab === 'operation_tracking' || activeTab === 'operations_observability') && (
            <div className="main-view" style={{ padding: '16px' }}>
              <OperationTrackingCockpit planId="PLAN-HZN-STAGE376-001" />
            </div>
          )}
          {(activeTab === 'stage380' || activeTab === 'workflow_verification' || activeTab === 'completion_integrity') && (
            <div className="main-view" style={{ padding: '16px' }}>
              <WorkflowVerificationCockpit planId="PLAN-HZN-STAGE376-001" />
            </div>
          )}
          {(activeTab === 'stage381' || activeTab === 'workflow_quality' || activeTab === 'quality_assurance') && (
            <div className="main-view" style={{ padding: '16px' }}>
              <WorkflowQualityCockpit planId="PLAN-HZN-STAGE376-001" />
            </div>
          )}
          {(activeTab === 'stage382' || activeTab === 'cross_workflow_intelligence' || activeTab === 'cross_intelligence') && (
            <div className="main-view" style={{ padding: '16px' }}>
              <CrossWorkflowIntelligenceCockpit />
            </div>
          )}
          {(activeTab === 'stage383' || activeTab === 'research_optimization' || activeTab === 'optimization' || activeTab === 'experiments') && (
            <div className="main-view" style={{ padding: '16px' }}>
              <ResearchExperimentCockpit />
            </div>
          )}
          {(activeTab === 'stage384' || activeTab === 'research_playbooks' || activeTab === 'playbooks') && (
            <div className="main-view" style={{ padding: '16px' }}>
              <ResearchPlaybookCockpit />
            </div>
          )}
          {(activeTab === 'stage385' || activeTab === 'playbook_intelligence' || activeTab === 'intelligence') && (
            <div className="main-view" style={{ padding: '16px' }}>
              <PlaybookIntelligenceCockpit />
            </div>
          )}
          {(activeTab === 'stage386' || activeTab === 'playbook_maintenance' || activeTab === 'maintenance') && (
            <div className="main-view" style={{ padding: '16px' }}>
              <PlaybookMaintenanceCockpit />
            </div>
          )}
          {(activeTab === 'stage387' || activeTab === 'playbook_governance' || activeTab === 'governance') && (
            <div className="main-view" style={{ padding: '16px' }}>
              <PlaybookGovernanceCockpit />
            </div>
          )}
          {(activeTab === 'stage388' || activeTab === 'research_intelligence' || activeTab === 'research_intel' || activeTab === 'research-intelligence') && (
            <div className="main-view" style={{ padding: '16px' }}>
              <UnifiedResearchIntelligenceCockpit />
            </div>
          )}
          {(activeTab === 'stage389' || activeTab === 'intelligence_governance' || activeTab === 'intel_governance' || activeTab === 'intelligence-governance') && (
            <div className="main-view" style={{ padding: '16px' }}>
              <ResearchIntelligenceGovernanceCockpit />
            </div>
          )}
          {(activeTab === 'stage390' || activeTab === 'research_orchestration' || activeTab === 'research-orchestration') && (
            <div className="main-view" style={{ padding: '16px' }}>
              <ResearchOrchestrationCockpit />
            </div>
          )}
          {(activeTab === 'stage391' || activeTab === 'research_memory' || activeTab === 'research-memory') && (
            <div className="main-view" style={{ padding: '16px' }}>
              <ResearchMemoryCockpit />
            </div>
          )}
          {(activeTab === 'stage392' || activeTab === 'research_reasoning' || activeTab === 'research-reasoning') && (
            <div className="main-view" style={{ padding: '16px' }}>
              <ResearchReasoningCockpit />
            </div>
          )}
          {(activeTab === 'stage393' || activeTab === 'attack_path_intelligence' || activeTab === 'attack-path-intelligence') && (
            <div className="main-view" style={{ padding: '16px' }}>
              <AttackPathIntelligenceCockpit />
            </div>
          )}
          {(activeTab === 'stage394' || activeTab === 'attack_path_validation' || activeTab === 'attack-path-validation') && (
            <div className="main-view" style={{ padding: '16px' }}>
              <AttackPathValidationCockpit />
            </div>
          )}
          {(activeTab === 'stage395' || activeTab === 'attack_path_prioritization' || activeTab === 'attack-path-prioritization') && (
            <div className="main-view" style={{ padding: '16px' }}>
              <AttackPathPrioritizationCockpit />
            </div>
          )}
          {(activeTab === 'stage396' || activeTab === 'exposure_drift_monitoring' || activeTab === 'exposure-drift-monitoring' || activeTab === 'exposure-drift') && (
            <div className="main-view" style={{ padding: '16px' }}>
              <ExposureDriftMonitoringCockpit />
            </div>
          )}
          {(activeTab === 'stage397' || activeTab === 'predictive_exposure_intelligence' || activeTab === 'predictive-exposure-intelligence' || activeTab === 'predictive-exposure') && (
            <div className="main-view" style={{ padding: '16px' }}>
              <PredictiveExposureIntelligenceCockpit />
            </div>
          )}
          {(activeTab === 'stage398' || activeTab === 'research_campaign_orchestration' || activeTab === 'research-campaign-orchestration' || activeTab === 'campaign-orchestration' || activeTab === 'research-campaigns') && (
            <div className="main-view" style={{ padding: '16px' }}>
              <ResearchCampaignOrchestrationCockpit />
            </div>
          )}
          {(activeTab === 'stage400' || activeTab === 'campaign_portfolio_intelligence' || activeTab === 'campaign-portfolio-intelligence' || activeTab === 'portfolio-intelligence') && (
            <div className="main-view" style={{ padding: '16px' }}>
              <ResearchCampaignPortfolioCockpit />
            </div>
          )}
          {activeTab === 'assets' && (

            <div className="main-view">
              <AssetInventoryView activeProjectId={activeProjectId} />
            </div>
          )}
          {activeTab === 'discovery' && (
            <div className="main-view">
              <DiscoveryView activeProjectId={activeProjectId} />
            </div>
          )}
          {activeTab === 'websurface' && (
            <div className="main-view">
              <WebSurfaceView activeProjectId={activeProjectId} />
            </div>
          )}
          {activeTab === 'apis' && (
            <div className="main-view" style={{ padding: 0 }}>
              <ApiCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}

          {/* 3. Assessment Views */}
          {activeTab === 'assessments' && (
            <div className="main-view">
              <AssessmentCenterView
                activeProject={activeProject}
                onOpenTerminal={handleOpenTerminal}
                onOpenNewTargetWizard={() => setShowNewTargetWizard(true)}
              />
            </div>
          )}
          {(activeTab === 'scans' || activeTab === 'recon') && (
            <div className="main-view">
              <ScansView
                activeProjectId={activeProjectId}
                onOpenTerminal={handleOpenTerminal}
              />
            </div>
          )}
          {activeTab === 'terminal' && (
            <div className="main-view">
              <LiveTerminalView scanId={selectedScanId} />
            </div>
          )}
          {activeTab === 'orchestration' && (
            <div className="main-view">
              <OrchestrationView activeProject={activeProject} />
            </div>
          )}

          {/* 4. Findings & Analysis Views */}
          {activeTab === 'security_research' && (
            <div className="main-view">
              <SecurityResearchView currentProject={activeProject} />
            </div>
          )}
          {activeTab === 'burp_import' && (
            <div className="main-view">
              <BurpImportView activeProject={activeProject} />
            </div>
          )}
          {(activeTab === 'http_history' || activeTab === 'history') && (
            <div className="main-view">
              <HTTPHistoryView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'finding_correlation' && (
            <div className="main-view">
              <FindingCorrelationView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'nuclei_orchestration' && (
            <div className="main-view">
              <NucleiOrchestrationView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'nuclei_results' && (
            <div className="main-view">
              <NucleiResultsView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'adaptive_tools' && (
            <div className="main-view">
              <AdaptiveToolSelectionView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'cross_tool' && (
            <div className="main-view">
              <CrossToolIntelligenceView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'coverage_verification' && (
            <div className="main-view">
              <CoverageVerificationView activeProject={activeProject} />
            </div>
          )}
          {(activeTab === 'agents' || activeTab === 'agent_center') && (
            <div className="main-view">
              <AgentCenterView currentProject={activeProject} />
            </div>
          )}
          {activeTab === 'findings' && (
            <div className="main-view">
              <FindingsView
                activeProject={activeProject}
                onOpenInvestigation={handleOpenInvestigationWithFinding}
              />
            </div>
          )}
          {activeTab === 'investigations' && (
            <div className="main-view">
              <InvestigationWorkspaceView
                activeProject={activeProject}
                initialFinding={investigationContextFinding}
              />
            </div>
          )}
          {activeTab === 'verification' && (
            <div className="main-view">
              <VerificationView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'attack_paths' && (
            <div className="main-view">
              <AttackPathsView activeProject={activeProject} />
            </div>
          )}

          {/* 5. Operations & Remediation Views */}
          {activeTab === 'response_center' && (
            <div className="main-view">
              <SecurityResponseCenterView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'operations_center' && (
            <div className="main-view">
              <SecurityOperationsCenterView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'remediation' && (
            <div className="main-view">
              <SecurityOperationsView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'approvals' && (
            <div className="main-view">
              <ApprovalCenterView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'blockers' && (
            <div className="main-view">
              <BlockerCenterView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}

          {/* 6. Intelligence & Campaigns Views */}
          {activeTab === 'campaigns' && (
            <div className="main-view">
              <CampaignDashboardView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'intelligence_center' && (
            <div className="main-view">
              <SecurityIntelligenceCenterView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'intelligence' && (
            <div className="main-view">
              <IntelligenceCenterView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'security_knowledge' && (
            <div className="main-view">
              <SecurityKnowledgeView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'knowledge' && (
            <div className="main-view">
              <KnowledgeCenterView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'copilot' && (
            <div className="main-view">
              <CopilotView activeProject={activeProject} />
            </div>
          )}

          {/* 7. Portfolio & Assurance Views */}
          {activeTab === 'mission_control' && (
            <div className="main-view">
              <MissionControlView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'coordination_center' && (
            <div className="main-view">
              <CoordinationCenterView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'autonomy_center' && (
            <div className="main-view">
              <AutonomyCenterView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'optimization_center' && (
            <div className="main-view">
              <OptimizationCenterView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'strategy_center' && (
            <div className="main-view">
              <SecurityStrategyView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'resilience_center' && (
            <div className="main-view">
              <ResilienceCenterView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'preparedness_center' && (
            <div className="main-view">
              <PreparednessCenterView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'continuous_assurance' && (
            <div className="main-view">
              <ContinuousAssuranceView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'risk_center' && (
            <div className="main-view">
              <SecurityRiskCenterView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'architecture_intelligence' && (
            <div className="main-view" style={{ padding: 0 }}>
              <ArchitectureIntelligenceCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'supply_chain_intelligence' && (
            <div className="main-view" style={{ padding: 0 }}>
              <SupplyChainCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'secrets_intelligence' && (
            <div className="main-view" style={{ padding: 0 }}>
              <SecretsIntelligenceCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'runtime_validation' && (
            <div className="main-view" style={{ padding: 0 }}>
              <RuntimeValidationCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'security_regression' && (
            <div className="main-view" style={{ padding: 0 }}>
              <SecurityRegressionCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'assessment_orchestration' && (
            <div className="main-view" style={{ padding: 0 }}>
              <AssessmentOrchestrationCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'assessment_intelligence' && (
            <div className="main-view" style={{ padding: 0 }}>
              <AssessmentIntelligenceCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'intelligence_validation' && (
            <div className="main-view" style={{ padding: 0 }}>
              <IntelligenceValidationCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'evidence_provenance' && (
            <div className="main-view" style={{ padding: 0 }}>
              <EvidenceProvenanceCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'cross_endpoint_correlation' && (
            <div className="main-view" style={{ padding: 0 }}>
              <CrossEndpointCorrelationCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'policy_governance' && (
            <div className="main-view" style={{ padding: 0 }}>
              <PolicyGovernanceCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'configuration_integrity' && (
            <div className="main-view" style={{ padding: 0 }}>
              <ConfigurationIntegrityCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'health_diagnostics' && (
            <div className="main-view" style={{ padding: 0 }}>
              <HealthDiagnosticsCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'performance_governance' && (
            <div className="main-view" style={{ padding: 0 }}>
              <PerformanceGovernanceCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'resilience_governance' && (
            <div className="main-view" style={{ padding: 0 }}>
              <ResilienceCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'data_lifecycle' && (
            <div className="main-view" style={{ padding: 0 }}>
              <DataLifecycleCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'interoperability' && (
            <div className="main-view" style={{ padding: 0 }}>
              <InteroperabilityCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'observability' && (
            <div className="main-view" style={{ padding: 0 }}>
              <ObservabilityCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'release_management' && (
            <div className="main-view" style={{ padding: 0 }}>
              <ReleaseManagementCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'release_quality' && (
            <div className="main-view" style={{ padding: 0 }}>
              <ReleaseQualityCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'capability_verification' && (
            <div className="main-view" style={{ padding: 0 }}>
              <CapabilityVerificationCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'change_intelligence' && (
            <div className="main-view" style={{ padding: 0 }}>
              <ChangeIntelligenceCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'decision_lineage' && (
            <div className="main-view" style={{ padding: 0 }}>
              <DecisionLineageCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'knowledge_integrity' && (
            <div className="main-view" style={{ padding: 0 }}>
              <KnowledgeIntegrityCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'temporal_intelligence' && (
            <div className="main-view" style={{ padding: 0 }}>
              <TemporalIntelligenceCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'graph_integrity' && (
            <div className="main-view" style={{ padding: 0 }}>
              <GraphIntegrityCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'security_simulation' && (
            <div className="main-view" style={{ padding: 0 }}>
              <SecuritySimulationCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'certification' && (
            <div className="main-view" style={{ padding: 0 }}>
              <CertificationCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'vuln_validation' && (
            <div className="main-view" style={{ padding: 0 }}>
              <VulnerabilityValidationCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'gql_differential' && (
            <div className="main-view" style={{ padding: 0 }}>
              <GraphQLDifferentialCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'loopback_canary' && (
            <div className="main-view" style={{ padding: 0 }}>
              <LoopbackCanaryCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'ws_differential' && (
            <div className="main-view" style={{ padding: 0 }}>
              <WebSocketDifferentialCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'auth_state' && (
            <div className="main-view" style={{ padding: 0 }}>
              <AuthStateComparisonCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'object_authz' && (
            <div className="main-view" style={{ padding: 0 }}>
              <ObjectAuthorizationCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'evidence_provenance' && (
            <div className="main-view" style={{ padding: 0 }}>
              <EvidenceProvenanceCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'cross_endpoint_correlation' && (
            <div className="main-view" style={{ padding: 0 }}>
              <CrossEndpointCorrelationCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'detection_quality_benchmark' && (
            <div className="main-view" style={{ padding: 0 }}>
              <DetectionQualityBenchmarkCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'validation_certification' && (
            <div className="main-view" style={{ padding: 0 }}>
              <ValidationCertificationCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'contextual_injection' && (
            <div className="main-view" style={{ padding: 0 }}>
              <ContextualInjectionCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {activeTab === 'dom_injection' && (
            <div className="main-view" style={{ padding: 0 }}>
              <DomInjectionCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'ssti_analysis' || activeTab === 'ssti') && (
            <div className="main-view" style={{ padding: 0 }}>
              <SstiCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'path_traversal' || activeTab === 'path') && (
            <div className="main-view" style={{ padding: 0 }}>
              <PathTraversalCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'file_handling' || activeTab === 'file') && (
            <div className="main-view" style={{ padding: 0 }}>
              <FileHandlingCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'ssrf_validation' || activeTab === 'ssrf') && (
            <div className="main-view" style={{ padding: 0 }}>
              <SsrfValidationCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'smuggling_validation' || activeTab === 'smuggling') && (
            <div className="main-view" style={{ padding: 0 }}>
              <SmugglingValidationCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'cross_category_correlation' || activeTab === 'correlation' || activeTab === 'stage318') && (
            <div className="main-view" style={{ padding: 0 }}>
              <CorrelationCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'session_lifecycle' || activeTab === 'stage319') && (
            <div className="main-view" style={{ padding: 0 }}>
              <SessionLifecycleCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'cookie_policy' || activeTab === 'stage320') && (
            <div className="main-view" style={{ padding: 0 }}>
              <CookiePolicyCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'auth_workflow' || activeTab === 'stage321') && (
            <div className="main-view" style={{ padding: 0 }}>
              <AuthWorkflowCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'horizontal_privilege' || activeTab === 'stage322') && (
            <div className="main-view" style={{ padding: 0 }}>
              <HorizontalPrivilegeCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'vertical_privilege' || activeTab === 'stage323') && (
            <div className="main-view" style={{ padding: 0 }}>
              <VerticalPrivilegeCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'multi_role_diff' || activeTab === 'stage324') && (
            <div className="main-view" style={{ padding: 0 }}>
              <MultiRoleDiffCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'auth_correlation' || activeTab === 'stage325') && (
            <div className="main-view" style={{ padding: 0 }}>
              <AuthCorrelationCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'authz_certification' || activeTab === 'stage326') && (
            <div className="main-view" style={{ padding: 0 }}>
              <AuthzCertificationCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'evidence_schema' || activeTab === 'stage327') && (
            <div className="main-view" style={{ padding: 0 }}>
              <UnifiedEvidenceCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'evidence_integrity' || activeTab === 'stage328') && (
            <div className="main-view" style={{ padding: 0 }}>
              <EvidenceIntegrityCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'confidence_calibration' || activeTab === 'stage329') && (
            <div className="main-view" style={{ padding: 0 }}>
              <ConfidenceCalibrationCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'confidence_drift' || activeTab === 'stage330') && (
            <div className="main-view" style={{ padding: 0 }}>
              <ConfidenceDriftCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'behavioral_baseline' || activeTab === 'stage331') && (
            <div className="main-view" style={{ padding: 0 }}>
              <BehavioralBaselineCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'state_transition' || activeTab === 'stage332') && (
            <div className="main-view" style={{ padding: 0 }}>
              <StateTransitionCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'workflow_graph' || activeTab === 'stage333') && (
            <div className="main-view" style={{ padding: 0 }}>
              <WorkflowGraphCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'workflow_invariants' || activeTab === 'stage334') && (
            <div className="main-view" style={{ padding: 0 }}>
              <WorkflowInvariantsCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'root_cause' || activeTab === 'stage335') && (
            <div className="main-view" style={{ padding: 0 }}>
              <RootCauseCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'hypothesis_testing' || activeTab === 'evidence_discrimination' || activeTab === 'stage336') && (
            <div className="main-view" style={{ padding: 0 }}>
              <HypothesisTestingCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'investigation_planning' || activeTab === 'investigation_orchestration' || activeTab === 'stage337') && (
            <div className="main-view" style={{ padding: 0 }}>
              <InvestigationOrchestrationCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'investigation_coordination' || activeTab === 'investigation_scheduling' || activeTab === 'stage338') && (
            <div className="main-view" style={{ padding: 0 }}>
              <InvestigationCoordinationCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'investigation_feedback' || activeTab === 'investigation_optimization' || activeTab === 'stage339') && (
            <div className="main-view" style={{ padding: 0 }}>
              <InvestigationFeedbackCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'intelligence_qa' || activeTab === 'intelligence_certification' || activeTab === 'stage340') && (
            <div className="main-view" style={{ padding: 0 }}>
              <IntelligenceQACockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'security_coverage' || activeTab === 'coverage_intelligence' || activeTab === 'stage341') && (
            <div className="main-view" style={{ padding: 0 }}>
              <SecurityCoverageCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'coverage_optimization' || activeTab === 'remediation_planning' || activeTab === 'stage342') && (
            <div className="main-view" style={{ padding: 0 }}>
              <CoverageOptimizationCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'outcome_reconciliation' || activeTab === 'coverage_reconciliation' || activeTab === 'stage343') && (
            <div className="main-view" style={{ padding: 0 }}>
              <OutcomeReconciliationCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'investigation_knowledge' || activeTab === 'knowledge_graph' || activeTab === 'stage344') && (
            <div className="main-view" style={{ padding: 0 }}>
              <InvestigationKnowledgeCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'pattern_validation' || activeTab === 'cross_case_generalization' || activeTab === 'stage345') && (
            <div className="main-view" style={{ padding: 0 }}>
              <PatternValidationCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'strategy_synthesis' || activeTab === 'context_adaptation' || activeTab === 'stage346') && (
            <div className="main-view" style={{ padding: 0 }}>
              <StrategySynthesisCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'strategy_evaluation' || activeTab === 'strategy_selection' || activeTab === 'stage347') && (
            <div className="main-view" style={{ padding: 0 }}>
              <StrategyEvaluationCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'portfolio_optimization' || activeTab === 'investigation_portfolio' || activeTab === 'stage348') && (
            <div className="main-view" style={{ padding: 0 }}>
              <PortfolioOptimizationCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'execution_monitoring' || activeTab === 'investigation_monitoring' || activeTab === 'stage349') && (
            <div className="main-view" style={{ padding: 0 }}>
              <ExecutionMonitoringCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'investigation_assurance' || activeTab === 'assurance_capstone' || activeTab === 'stage350') && (
            <div className="main-view" style={{ padding: 0 }}>
              <InvestigationAssuranceCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'investigation_repair' || activeTab === 'repair_recovery' || activeTab === 'stage351') && (
            <div className="main-view" style={{ padding: 0 }}>
              <InvestigationRepairCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'integrity_monitoring' || activeTab === 'continuous_trust' || activeTab === 'stage352') && (
            <div className="main-view" style={{ padding: 0 }}>
              <IntegrityMonitoringCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'trust_analytics' || activeTab === 'incident_correlation' || activeTab === 'stage353') && (
            <div className="main-view" style={{ padding: 0 }}>
              <TrustAnalyticsCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'integrity_response' || activeTab === 'incident_response_354' || activeTab === 'stage354') && (
            <div className="main-view" style={{ padding: 0 }}>
              <IntegrityResponseCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'response_effectiveness' || activeTab === 'stage355' || activeTab === 'incident_effectiveness') && (
            <div className="main-view" style={{ padding: 0 }}>
              <ResponseEffectivenessCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'response_intelligence' || activeTab === 'stage356' || activeTab === 'incident_intelligence' || activeTab === 'response_benchmarking') && (
            <div className="main-view" style={{ padding: 0 }}>
              <ResponseIntelligenceCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'decision_quality' || activeTab === 'stage357' || activeTab === 'decision_calibration') && (
            <div className="main-view" style={{ padding: 0 }}>
              <DecisionQualityCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'policy_evolution' || activeTab === 'stage358' || activeTab === 'drift_detection') && (
            <div className="main-view" style={{ padding: 0 }}>
              <PolicyEvolutionCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'recommendation_policy_governance' || activeTab === 'stage359') && (
            <div className="main-view" style={{ padding: 0 }}>
              <RecommendationPolicyGovernanceCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}
          {(activeTab === 'governance_assurance' || activeTab === 'decision_governance_assurance' || activeTab === 'stage360') && (
            <div className="main-view" style={{ padding: 0 }}>
              <DecisionGovernanceAssuranceCockpitView activeProject={activeProject} onNavigate={setActiveTab} />
            </div>
          )}


          {activeTab === 'portfolio' && (
            <div className="main-view">
              <SecurityPortfolioCenterView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'assurance' && (
            <div className="main-view">
              <AssuranceCenterView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'decisions' && (
            <div className="main-view">
              <SecurityDecisionIntelligenceView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'evidence_federation' && (
            <div className="main-view">
              <EvidenceFederationCenterView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'claims_center' && (
            <div className="main-view">
              <ClaimIntelligenceCenterView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'security_cases' && (
            <div className="main-view">
              <SecurityCaseCenterView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'security_synthesis' && (
            <div className="main-view">
              <SecuritySynthesisCenterView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'continuous_posture' && (
            <div className="main-view">
              <ContinuousSecurityCenterView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'validation_orchestration' && (
            <div className="main-view">
              <ValidationOrchestrationView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'continuous_trust' && (
            <div className="main-view">
              <SecurityAssuranceView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'exposure_center' && (
            <div className="main-view">
              <ExposureCenterView activeProject={activeProject} />
            </div>
          )}

          {/* 8. System & Admin Views */}
          {activeTab === 'data_plane' && (
            <div className="main-view">
              <SecurityDataCenterView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'execution_control' && (
            <div className="main-view">
              <ExecutionControlCenterView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'admin_ops' && (
            <div className="main-view">
              <AdminOperationsDashboardView activeProject={activeProject} />
            </div>
          )}
          {activeTab === 'tools' && (
            <div className="main-view">
              <ToolsView />
            </div>
          )}
          {activeTab === 'reconx_classic' && (
            <div className="main-view" style={{ padding: 0 }}>
              <ReconXClassicView
                activeProject={activeProject}
                onNavigate={setActiveTab}
                onOpenScanLauncher={() => setShowScanLauncher(true)}
              />
            </div>
          )}
          {activeTab === 'capabilities' && (
            <div className="main-view">
              <CapabilityBrowserView onNavigate={handleNavigate} />
            </div>
          )}
          {(activeTab === 'results' || activeTab === 'operations' || activeTab === 'operation_results' || activeTab === 'operation-results') && (
            <div className="main-view">
              <OperationResultsWorkspaceView
                selectedOperationId={selectedOperationId}
                onSelectOperation={setSelectedOperationId}
                onNavigate={handleNavigate}
              />
            </div>
          )}
          {activeTab === 'reports' && (
            <div className="main-view">
              <ReportsView />
            </div>
          )}
          {activeTab === 'settings' && (
            <div className="main-view">
              <SettingsView density={density} onToggleDensity={toggleDensity} />
            </div>
          )}

          {/* 404 Unknown Route Fallback */}
          {!KNOWN_TABS.has(activeTab) && (
            <div className="main-view">
              <NotFoundView
                requestedTab={activeTab}
                onNavigate={handleNavigate}
                onOpenCommandPalette={() => setShowCommandPalette(true)}
              />
            </div>
          )}
        </main>
      </div>

      {/* Global Modals & Drawers */}
      <LegacyPhaseDrawer
        isOpen={showLegacyDrawer}
        onClose={() => setShowLegacyDrawer(false)}
        onSelectLegacyView={handleNavigate}
      />

      <CommandPalette
        isOpen={showCommandPalette}
        onClose={() => setShowCommandPalette(false)}
        activeProjectId={activeProjectId}
        onNavigate={handleNavigate}
        onOpenNewTargetWizard={() => setShowNewTargetWizard(true)}
        onOpenBugBountyModal={() => setShowBugBountyModal(true)}
        density={density}
        onToggleDensity={toggleDensity}
      />

      <NewTargetWizard
        isOpen={showNewTargetWizard}
        onClose={() => setShowNewTargetWizard(false)}
        projects={projects}
        activeProjectId={activeProjectId}
        onProjectCreated={(newProj) => {
          setProjects([newProj, ...projects]);
          handleSelectProject(newProj.id);
        }}
        onAssessmentLaunched={(scan) => {
          handleOpenTerminal(scan.id);
        }}
      />

      <BugBountyWorkflowModal
        isOpen={showBugBountyModal}
        onClose={() => setShowBugBountyModal(false)}
        onNavigate={handleNavigate}
      />

      <GlossaryModal
        isOpen={showGlossaryModal}
        onClose={() => setShowGlossaryModal(false)}
      />

      <NotificationsDrawer
        isOpen={showNotificationsDrawer}
        onClose={() => setShowNotificationsDrawer(false)}
        notifications={notifications}
        onClearAll={() => setNotifications([])}
        onSelectNotification={(n) => {
          setShowNotificationsDrawer(false);
          if (n.type === 'APPROVAL') handleNavigate('approvals');
          else if (n.type === 'BLOCKER') handleNavigate('blockers');
          else handleNavigate('overview');
        }}
      />

      <ScanLauncherModal
        isOpen={showScanLauncher}
        onClose={() => setShowScanLauncher(false)}
        activeProject={activeProject}
        onScanLaunched={(scanId) => {
          handleOpenTerminal(scanId);
        }}
      />

      {showAuthModal && (
        <AuthModal
          onClose={() => setShowAuthModal(false)}
          onAuthSuccess={(user) => {
            setCurrentUser(user);
            fetchProjects();
          }}
        />
      )}
    </div>
  );
}
