import React, { useState, useEffect } from 'react';
import BurpImportView from './cockpit/BurpImportView';
import HTTPHistoryView from './cockpit/HTTPHistoryView';
import FindingCorrelationView from './cockpit/FindingCorrelationView';
import NucleiOrchestrationView from './cockpit/NucleiOrchestrationView';
import NucleiResultsView from './cockpit/NucleiResultsView';
import AdaptiveToolSelectionView from './cockpit/AdaptiveToolSelectionView';
import CrossToolIntelligenceView from './cockpit/CrossToolIntelligenceView';
import CoverageVerificationView from './cockpit/CoverageVerificationView';
import GenerationCertificationView from './cockpit/GenerationCertificationView';
import AIResearchCockpitView from './cockpit/AIResearchCockpitView';
import EvidenceUnderstandingCockpitView from './cockpit/EvidenceUnderstandingCockpitView';
import ResearchCorrelationCockpitView from './cockpit/ResearchCorrelationCockpitView';
import JavaScriptSemanticCockpitView from './cockpit/JavaScriptSemanticCockpitView';
import APISchemaCockpitView from './cockpit/APISchemaCockpitView';
import FindingTriageCockpitView from './cockpit/FindingTriageCockpitView';
import ResearchOrchestrationCockpitView from './cockpit/ResearchOrchestrationCockpitView';
import AdaptiveResearchCockpitView from './cockpit/AdaptiveResearchCockpitView';
import ResearchKnowledgeCockpitView from './cockpit/ResearchKnowledgeCockpitView';
import ResearchSynthesisCockpitView from './cockpit/ResearchSynthesisCockpitView';
import ResearchCampaignCockpitView from './cockpit/ResearchCampaignCockpitView';
import ResearchPortfolioCockpitView from './cockpit/ResearchPortfolioCockpitView';
import LongitudinalIntelligenceCockpitView from './cockpit/LongitudinalIntelligenceCockpitView';

import ResearchPlanningCockpitView from './cockpit/ResearchPlanningCockpitView';
import RegressionDetectionCockpitView from './cockpit/RegressionDetectionCockpitView';
import DNSInfrastructureCockpitView from './cockpit/DNSInfrastructureCockpitView';
import FindingHistoryCockpitView from './cockpit/FindingHistoryCockpitView';
import FindingRecurrenceCockpitView from './cockpit/FindingRecurrenceCockpitView';
import WorkflowAutomationCockpitView from './cockpit/WorkflowAutomationCockpitView';
import ContinuousIntelligenceCockpitView from './cockpit/ContinuousIntelligenceCockpitView';
import DetectionResearchCockpitView from './cockpit/DetectionResearchCockpitView';
import CustomDetectorCockpitView from './cockpit/CustomDetectorCockpitView';
import DetectionDatasetCockpitView from './cockpit/DetectionDatasetCockpitView';
import BenchmarkCockpitView from './cockpit/BenchmarkCockpitView';
import RegressionCockpitView from './cockpit/RegressionCockpitView';
import ExplainabilityCockpitView from './cockpit/ExplainabilityCockpitView';
import CorrelationCockpitView from './cockpit/CorrelationCockpitView';
import EvidenceFindingsCockpitView from './cockpit/EvidenceFindingsCockpitView';
import ControlledValidationCockpitView from './cockpit/ControlledValidationCockpitView';
import IntelligenceCoreCockpitView from './cockpit/IntelligenceCoreCockpitView';



function Badge({ children, variant = 'neutral' }) {
  const styles = {
    neutral: { background: 'rgba(255, 255, 255, 0.08)', color: '#94a3b8' },
    success: { background: 'rgba(16, 185, 129, 0.15)', color: '#10b981' },
    warning: { background: 'rgba(234, 179, 8, 0.15)', color: '#eab308' },
    error: { background: 'rgba(239, 68, 68, 0.15)', color: '#ef4444' },
    info: { background: 'rgba(59, 130, 246, 0.15)', color: '#3b82f6' },
    outline: { background: 'transparent', border: '1px solid rgba(255, 255, 255, 0.2)', color: '#cbd5e1' },
  };
  const st = styles[variant] || styles.neutral;
  return (
    <span
      style={{
        ...st,
        padding: '2px 8px',
        borderRadius: '9999px',
        fontSize: '11px',
        fontWeight: 600,
        display: 'inline-flex',
        alignItems: 'center',
        gap: '4px',
      }}
    >
      {children}
    </span>
  );
}

export default function SecurityResearchView({ currentProject }) {
  const [activeTab, setActiveTab] = useState('intel_overview');
  const [invariants, setInvariants] = useState([
    { id: 'inv_1', subject: 'AUTHENTICATED_PRINCIPAL', predicate: 'MUST_ONLY_ACCESS_OWN_RESOURCE', scope: '/api/v1/documents/{id}', status: 'VIOLATED', confidence: 0.92 },
    { id: 'inv_2', subject: 'ROLE_MEMBER', predicate: 'CANNOT_ACCESS_ADMIN_ENDPOINTS', scope: '/api/v1/admin/*', status: 'VIOLATED', confidence: 0.95 },
    { id: 'inv_3', subject: 'SAFE_HTTP_GET', predicate: 'MUST_NOT_MUTATE_RESOURCE_STATE', scope: 'GLOBAL', status: 'SUPPORTED', confidence: 0.99 },
  ]);

  const [insights, setInsights] = useState([
    { id: 'ins_1', title: 'Cross-Tenant BOLA via Parameter Shadowing', type: 'PARAMETER_INTERACTION', novelty: 0.88, research_val: 0.92, chain_pot: 0.85, status: 'DISCOVERED' },
    { id: 'ins_2', title: 'Unauthenticated User Enumeration via Status Timing', type: 'NOVEL_BEHAVIOR', novelty: 0.82, research_val: 0.78, chain_pot: 0.70, status: 'INVESTIGATING' },
    { id: 'ins_3', title: 'Admin Endpoint Exposes Internal Config to Member', type: 'AUTHORIZATION_BOUNDARY', novelty: 0.91, research_val: 0.96, chain_pot: 0.90, status: 'CONFIRMED' },
  ]);

  const [experiments, setExperiments] = useState([
    { id: 'exp_1', objective: 'Verify cross-tenant document isolation under ID mutation', target: 'api.target.com', endpoint: '/api/v1/documents/{id}', budget: '4/10', status: 'READY' },
    { id: 'exp_2', objective: 'Evaluate parameter precedence with duplicate role parameter', target: 'api.target.com', endpoint: '/api/v1/admin/users', budget: '2/10', status: 'COMPLETED' },
  ]);

  const [chains, setChains] = useState([
    {
      id: 'chn_1',
      title: 'User Enumeration -> BOLA Access -> Ownership Transfer',
      target: 'api.target.com',
      potential: 0.92,
      exploitability: 'HIGH',
      status: 'SUPPORTED',
      steps: ['ENUMERATE (/users)', 'LEAK_METADATA (/profile)', 'SUBSTITUTE_ID (/documents/100)', 'STATE_MUTATION (/transfer)'],
    }
  ]);

  const [observations, setObservations] = useState([
    {
      id: 'obs_1',
      endpoint: '/api/v1/documents/doc_100',
      method: 'GET',
      status_code: 200,
      content_type: 'application/json',
      auth_state: 'USER_B',
      response_time_ms: 32.5,
      response_length: 128,
    },
    {
      id: 'obs_2',
      endpoint: '/api/v1/admin/users',
      method: 'GET',
      status_code: 200,
      content_type: 'application/json',
      auth_state: 'ROLE_A (Member)',
      response_time_ms: 45.1,
      response_length: 312,
    },
    {
      id: 'obs_3',
      endpoint: '/api/v1/profile',
      method: 'GET',
      status_code: 200,
      content_type: 'application/json',
      auth_state: 'AUTHENTICATED',
      response_time_ms: 22.0,
      response_length: 96,
    }
  ]);

  const [parameters, setParameters] = useState([
    { name: 'user_id', endpoint: '/api/v2/users', classification: 'OWNERSHIP_ID', influence_score: 0.95, influences_authz: true },
    { name: 'redirect', endpoint: '/login', classification: 'REDIRECT', influence_score: 0.85, influences_redirect: true },
    { name: 'file', endpoint: '/api/v1/download', classification: 'FILE', influence_score: 0.80, influences_resource: true },
    { name: 'page', endpoint: '/api/v1/items', classification: 'PAGINATION', influence_score: 0.25, influences_response: true },
  ]);

  const [queue, setQueue] = useState([
    { score: 95.0, type: 'BFLA_ANOMALY', target: '/api/v1/admin/users', reason: 'Member role successfully queried administrative endpoint.' },
    { score: 90.0, type: 'BOLA_CANDIDATE', target: '/api/v1/documents/{id}', reason: "Parameter 'doc_id' leaked record across distinct principals." },
    { score: 85.0, type: 'CORS_MISCONFIG', target: '/api/v1/profile', reason: 'Reflected arbitrary origin with credentials allowed.' },
    { score: 75.0, type: 'UNDOCUMENTED_API', target: '/api/v1/internal/export', reason: 'Active endpoint discovered not present in OpenAPI spec.' },
  ]);

  const [diffInputs, setDiffInputs] = useState({
    baseStatus: 200,
    baseBody: '{"id": 100, "owner": "user_a", "data": "private"}',
    varStatus: 200,
    varBody: '{"id": 100, "owner": "user_a", "data": "private", "accessed_by": "user_b"}',
    compType: 'BOLA_IDOR',
  });
  const [diffOutput, setDiffOutput] = useState(null);

  const runAdHocDiff = () => {
    const isDifferent = diffInputs.baseBody !== diffInputs.varBody;
    setDiffOutput({
      statusChanged: diffInputs.baseStatus !== diffInputs.varStatus,
      authDivergence: diffInputs.compType === 'BOLA_IDOR' ? 'ANOMALOUS_ACCESS' : 'NONE',
      divergenceScore: isDifferent ? 0.85 : 0.1,
      summary: isDifferent ? 'Body exposed data to alternate identity without authorization check.' : 'No variance detected.',
    });
  };

  const tabs = [
    { id: 'intel_overview', label: 'Research Intelligence' },
    { id: 'opportunities', label: 'Opportunity Explorer' },
    { id: 'experiments', label: 'Experiment Workspace' },
    { id: 'invariants', label: 'Invariant Explorer' },
    { id: 'chains', label: 'Chain Explorer' },
    { id: 'coverage', label: 'Coverage Matrix' },
    { id: 'web', label: 'Web Analysis' },
    { id: 'api', label: 'API Analysis' },
    { id: 'authz', label: 'Authorization' },
    { id: 'params', label: 'Parameters' },
    { id: 'diff', label: 'Differential Testing' },
    { id: 'validation', label: 'Validation' },
    { id: 'burp_import', label: 'Imports > Burp' },
    { id: 'http_history', label: 'HTTP History' },
    { id: 'finding_correlation', label: 'Finding Correlation' },
    { id: 'nuclei_orchestration', label: 'External Tools > Nuclei' },
    { id: 'nuclei_results', label: 'Nuclei Results & Intelligence' },
    { id: 'adaptive_tools', label: 'Adaptive Tool Selection' },
    { id: 'cross_tool', label: 'Cross-Tool Intelligence' },
    { id: 'coverage_verification', label: 'Coverage & Verification' },
    { id: 'generation_certification', label: 'Generation 161–170 Certification' },
    { id: 'ai_research', label: 'AI Research Assistant (Phase 171)' },
    { id: 'evidence_understanding', label: 'Evidence Understanding (Phase 172)' },
    { id: 'research_correlation', label: 'Research Correlation & Hypotheses (Phase 173)' },
    { id: 'js_semantic', label: 'JS Semantic Intelligence (Phase 174)' },
    { id: 'api_schema', label: 'API Schema Reasoning (Phase 175)' },
    { id: 'finding_triage', label: 'Finding Triage & Prioritization (Phase 176)' },
    { id: 'research_orchestration', label: 'Research Decision & Verification (Phase 177)' },
    { id: 'adaptive_research', label: 'Adaptive Research & Hypothesis Evolution (Phase 178)' },
    { id: 'research_knowledge', label: 'Knowledge Graph & Cross-Case Intelligence (Phase 179)' },
    { id: 'research_synthesis', label: 'Research Synthesis & Capstone (Phase 180)' },
    { id: 'research_campaign', label: 'Campaign Orchestration (Phase 181)' },
    { id: 'research_portfolio', label: 'Research Portfolio & Cross-Campaign (Phase 182)' },
    { id: 'longitudinal_intelligence', label: 'Longitudinal Intelligence & Evolution (Phase 183)' },
    { id: 'research_planning', label: 'Predictive Research Planning (Phase 184)' },
    { id: 'regression_detection', label: 'Regression Detection (Phase 185)' },
    { id: 'dns_infrastructure_change', label: 'DNS & Infra Change (Phase 186)' },
    { id: 'finding_regression', label: 'Finding Regression Detection (Phase 187)' },
    { id: 'finding_recurrence', label: 'Finding Recurrence & Patterns (Phase 188)' },
    { id: 'workflow_automation', label: 'Workflow Automation (Phase 189)' },
    { id: 'continuous_intelligence', label: 'Continuous Intelligence (Phase 190)' },
    { id: 'detection_research', label: 'Detection Research Framework (Phase 191)' },
    { id: 'custom_detector_sdk', label: 'Custom Detector SDK (Phase 192)' },
    { id: 'detection_datasets', label: 'Detection Dataset System (Phase 193)' },
    { id: 'automated_benchmark', label: 'Automated Detection Benchmark (Phase 194)' },
    { id: 'detector_regression', label: 'Detector Regression Intelligence (Phase 195)' },
    { id: 'detector_explainability', label: 'Detector Explainability & Attribution (Phase 196)' },
    { id: 'cross_detector_correlation', label: 'Cross-Detector Correlation & Fusion (Phase 197)' },
    { id: 'evidence_findings', label: 'Evidence-Backed Finding Construction (Phase 198)' },
    { id: 'controlled_validation', label: 'Controlled Validation & Retesting (Phase 199)' },
    { id: 'intelligence_core', label: 'Horizon Intelligence Core (Phase 200 Capstone)' },
  ];



  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-border pb-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-text">Security Research Engine</h1>
          <p className="text-sm text-text-secondary mt-1">
            Deep web and API security analysis: behavioral modeling, differential testing, and authorization research.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant="outline" size="sm">Phase 24 Engine</Badge>
          <Badge variant="success" size="sm">Conservative Defaults Active</Badge>
        </div>
      </div>

      {/* Metrics Cards */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
        <div className="bg-surface border border-border rounded-lg p-4">
          <div className="text-xs text-text-secondary uppercase font-semibold">Observations</div>
          <div className="text-2xl font-bold text-text mt-1">124</div>
        </div>
        <div className="bg-surface border border-border rounded-lg p-4">
          <div className="text-xs text-text-secondary uppercase font-semibold">Baselines</div>
          <div className="text-2xl font-bold text-primary mt-1">18</div>
        </div>
        <div className="bg-surface border border-border rounded-lg p-4">
          <div className="text-xs text-text-secondary uppercase font-semibold">Tracked Params</div>
          <div className="text-2xl font-bold text-text mt-1">42</div>
        </div>
        <div className="bg-surface border border-border rounded-lg p-4">
          <div className="text-xs text-text-secondary uppercase font-semibold">Auth Anomalies</div>
          <div className="text-2xl font-bold text-error mt-1">3</div>
        </div>
        <div className="bg-surface border border-border rounded-lg p-4">
          <div className="text-xs text-text-secondary uppercase font-semibold">Validated Proofs</div>
          <div className="text-2xl font-bold text-success mt-1">4</div>
        </div>
      </div>

      {/* Tab Navigation */}
      <div className="flex border-b border-border space-x-1 overflow-x-auto pb-px">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`px-3 py-2 text-xs md:text-sm font-medium border-b-2 whitespace-nowrap transition-colors ${
              activeTab === tab.id
                ? 'border-primary text-primary'
                : 'border-transparent text-text-secondary hover:text-text hover:border-border'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab Content */}
      <div className="bg-surface border border-border rounded-lg p-6">
        {activeTab === 'intel_overview' && (
          <div className="space-y-6">
            <div className="border-b border-border pb-3">
              <h2 className="text-base font-semibold text-text">Research Intelligence & Reasoning Overview</h2>
              <p className="text-xs text-text-secondary mt-1">
                Higher-order security insight synthesis: invariant violations, novelty clustering, and mutation strategy learning.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="p-4 border border-border rounded-md bg-surface-secondary">
                <div className="text-xs text-text-secondary uppercase font-semibold">Active Hypotheses / Chains</div>
                <div className="text-2xl font-bold text-primary mt-1">3 Active Chains</div>
                <div className="text-xs text-text-secondary mt-2">Highest Potential: 92% (BOLA Chain)</div>
              </div>
              <div className="p-4 border border-border rounded-md bg-surface-secondary">
                <div className="text-xs text-text-secondary uppercase font-semibold">Invariant Status</div>
                <div className="text-2xl font-bold text-error mt-1">2 Violations Detected</div>
                <div className="text-xs text-text-secondary mt-2">1 Stable Invariant Supported</div>
              </div>
              <div className="p-4 border border-border rounded-md bg-surface-secondary">
                <div className="text-xs text-text-secondary uppercase font-semibold">Strategy Yield Efficiency</div>
                <div className="text-2xl font-bold text-success mt-1">0.86 / Req</div>
                <div className="text-xs text-text-secondary mt-2">Top: IDENTIFIER_SUBSTITUTION</div>
              </div>
            </div>

            <div>
              <h3 className="text-sm font-semibold text-text mb-2">High-Novelty Discoveries</h3>
              <div className="divide-y divide-border border border-border rounded-md overflow-hidden">
                {insights.map((ins) => (
                  <div key={ins.id} className="p-3 bg-surface hover:bg-surface-hover flex items-center justify-between text-xs">
                    <div>
                      <div className="font-semibold text-text">{ins.title}</div>
                      <div className="text-text-secondary mt-0.5">Type: {ins.type} | Chain Potential: {(ins.chain_pot * 100).toFixed(0)}%</div>
                    </div>
                    <div className="flex items-center gap-3">
                      <div className="text-right">
                        <div className="text-xs font-bold text-primary">Novelty: {(ins.novelty * 100).toFixed(0)}%</div>
                        <div className="text-[10px] text-text-secondary">Val: {(ins.research_val * 100).toFixed(0)}%</div>
                      </div>
                      <Badge variant="warning" size="sm">{ins.status}</Badge>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {activeTab === 'opportunities' && (
          <div className="space-y-4">
            <h2 className="text-base font-semibold text-text">Research Opportunity Explorer</h2>
            <p className="text-xs text-text-secondary">Prioritized queue of high-yield research questions based on novelty and chain potential.</p>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs text-text">
                <thead className="bg-surface-secondary text-text-secondary uppercase font-mono text-[10px]">
                  <tr>
                    <th className="py-2 px-3">Opportunity</th>
                    <th className="py-2 px-3">Category</th>
                    <th className="py-2 px-3">Novelty</th>
                    <th className="py-2 px-3">Research Value</th>
                    <th className="py-2 px-3">Status</th>
                    <th className="py-2 px-3 text-right">Recommended Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {insights.map((ins) => (
                    <tr key={ins.id} className="hover:bg-surface-hover">
                      <td className="py-2 px-3 font-semibold text-text">{ins.title}</td>
                      <td className="py-2 px-3 font-mono text-text-secondary">{ins.type}</td>
                      <td className="py-2 px-3 font-bold text-primary">{(ins.novelty * 100).toFixed(0)}%</td>
                      <td className="py-2 px-3 font-bold text-success">{(ins.research_val * 100).toFixed(0)}%</td>
                      <td className="py-2 px-3"><Badge variant="info" size="sm">{ins.status}</Badge></td>
                      <td className="py-2 px-3 text-right">
                        <button className="px-2 py-1 bg-primary text-white rounded text-[11px] font-semibold hover:bg-primary-hover">
                          Design Experiment
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {activeTab === 'experiments' && (
          <div className="space-y-4">
            <h2 className="text-base font-semibold text-text">Research Experiment Workspace</h2>
            <p className="text-xs text-text-secondary">Bounded, hypothesis-driven mutation plans with deterministic reproducibility.</p>
            <div className="space-y-3">
              {experiments.map((exp) => (
                <div key={exp.id} className="p-4 border border-border rounded-md bg-surface-secondary space-y-2 text-xs">
                  <div className="flex items-center justify-between">
                    <div className="font-bold text-text text-sm">{exp.objective}</div>
                    <Badge variant={exp.status === 'COMPLETED' ? 'success' : 'warning'} size="sm">{exp.status}</Badge>
                  </div>
                  <div className="text-text-secondary font-mono">Target: {exp.target} | Endpoint: {exp.endpoint}</div>
                  <div className="flex items-center justify-between pt-2 border-t border-border">
                    <div className="text-text-secondary">Request Budget: <span className="font-bold text-text">{exp.budget}</span></div>
                    <button className="px-3 py-1 bg-surface-hover hover:bg-border text-text rounded font-semibold text-[11px]">
                      Reproduce Experiment
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === 'invariants' && (
          <div className="space-y-4">
            <h2 className="text-base font-semibold text-text">Application Invariant Explorer</h2>
            <p className="text-xs text-text-secondary">Stable security assertions monitored for runtime divergence.</p>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs text-text">
                <thead className="bg-surface-secondary text-text-secondary uppercase font-mono text-[10px]">
                  <tr>
                    <th className="py-2 px-3">Subject</th>
                    <th className="py-2 px-3">Predicate</th>
                    <th className="py-2 px-3">Scope</th>
                    <th className="py-2 px-3">Confidence</th>
                    <th className="py-2 px-3 text-right">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {invariants.map((inv) => (
                    <tr key={inv.id} className="hover:bg-surface-hover">
                      <td className="py-2 px-3 font-semibold text-text">{inv.subject}</td>
                      <td className="py-2 px-3 font-mono text-text-secondary">{inv.predicate}</td>
                      <td className="py-2 px-3 font-mono">{inv.scope}</td>
                      <td className="py-2 px-3 font-bold text-primary">{(inv.confidence * 100).toFixed(0)}%</td>
                      <td className="py-2 px-3 text-right">
                        <Badge variant={inv.status === 'VIOLATED' ? 'error' : 'success'} size="sm">
                          {inv.status}
                        </Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {activeTab === 'chains' && (
          <div className="space-y-4">
            <h2 className="text-base font-semibold text-text">Multi-Step Attack Chain Explorer</h2>
            <p className="text-xs text-text-secondary">Synthesized multi-stage attack hypotheses connecting discrete observations.</p>
            <div className="space-y-4">
              {chains.map((c) => (
                <div key={c.id} className="p-4 border border-border rounded-md bg-surface-secondary space-y-3 text-xs">
                  <div className="flex items-center justify-between">
                    <div className="font-bold text-text text-sm">{c.title}</div>
                    <div className="flex items-center gap-2">
                      <Badge variant="error" size="sm">Exploitability: {c.exploitability}</Badge>
                      <Badge variant="primary" size="sm">Potential: {(c.potential * 100).toFixed(0)}%</Badge>
                    </div>
                  </div>
                  <div className="flex items-center gap-2 overflow-x-auto py-2">
                    {c.steps.map((st, idx) => (
                      <React.Fragment key={idx}>
                        <div className="p-2 border border-border rounded bg-surface font-mono text-[11px] whitespace-nowrap">
                          {idx + 1}. {st}
                        </div>
                        {idx < c.steps.length - 1 && <span className="text-text-secondary">→</span>}
                      </React.Fragment>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === 'coverage' && (
          <div className="space-y-4">
            <h2 className="text-base font-semibold text-text">Research Depth & Coverage Matrix</h2>
            <p className="text-xs text-text-secondary">Measures meaningful security inquiry across endpoints, parameters, and roles.</p>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div className="p-4 border border-border rounded bg-surface-secondary text-center">
                <div className="text-xs text-text-secondary">Endpoints Explored</div>
                <div className="text-2xl font-bold text-primary mt-1">18 / 20</div>
                <div className="text-[11px] text-text-secondary mt-1">90% Coverage</div>
              </div>
              <div className="p-4 border border-border rounded bg-surface-secondary text-center">
                <div className="text-xs text-text-secondary">Parameters Tracked</div>
                <div className="text-2xl font-bold text-primary mt-1">14 / 16</div>
                <div className="text-[11px] text-text-secondary mt-1">87.5% Coverage</div>
              </div>
              <div className="p-4 border border-border rounded bg-surface-secondary text-center">
                <div className="text-xs text-text-secondary">Auth States Tested</div>
                <div className="text-2xl font-bold text-success mt-1">3 States</div>
                <div className="text-[11px] text-text-secondary mt-1">Unauth, User A, User B</div>
              </div>
              <div className="p-4 border border-border rounded bg-surface-secondary text-center">
                <div className="text-xs text-text-secondary">Roles Evaluated</div>
                <div className="text-2xl font-bold text-success mt-1">3 Roles</div>
                <div className="text-[11px] text-text-secondary mt-1">Guest, Member, Admin</div>
              </div>
            </div>
          </div>
        )}

        {activeTab === 'web' && (
          <div className="space-y-4">
            <h2 className="text-base font-semibold text-text">Empirical HTTP Behavior Models</h2>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs text-text">
                <thead className="bg-surface-secondary text-text-secondary uppercase font-mono text-[10px]">
                  <tr>
                    <th className="py-2 px-3">Method</th>
                    <th className="py-2 px-3">Endpoint</th>
                    <th className="py-2 px-3">Status</th>
                    <th className="py-2 px-3">Content-Type</th>
                    <th className="py-2 px-3">Auth State</th>
                    <th className="py-2 px-3">Latency</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {observations.map((obs) => (
                    <tr key={obs.id} className="hover:bg-surface-hover font-mono">
                      <td className="py-2 px-3 font-semibold text-primary">{obs.method}</td>
                      <td className="py-2 px-3">{obs.endpoint}</td>
                      <td className="py-2 px-3">
                        <Badge variant={obs.status_code < 400 ? 'success' : 'error'} size="sm">
                          {obs.status_code}
                        </Badge>
                      </td>
                      <td className="py-2 px-3 text-text-secondary">{obs.content_type}</td>
                      <td className="py-2 px-3 text-warning">{obs.auth_state}</td>
                      <td className="py-2 px-3">{obs.response_time_ms} ms</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {activeTab === 'api' && (
          <div className="space-y-4">
            <h2 className="text-base font-semibold text-text">OpenAPI & GraphQL Differential</h2>
            <p className="text-xs text-text-secondary">Comparing documented API schema against observed runtime endpoints.</p>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="p-4 border border-border rounded-md bg-surface-secondary">
                <div className="font-semibold text-xs text-text mb-2">Undocumented Endpoints Discovered</div>
                <ul className="space-y-2 text-xs font-mono text-error">
                  <li>• GET /api/v1/internal/export (Missing from Swagger schema)</li>
                  <li>• POST /api/v1/debug/replay (Unadvertised administrative endpoint)</li>
                </ul>
              </div>
              <div className="p-4 border border-border rounded-md bg-surface-secondary">
                <div className="font-semibold text-xs text-text mb-2">GraphQL Security Analysis</div>
                <ul className="space-y-2 text-xs">
                  <li className="flex items-center justify-between">
                    <span className="text-text-secondary">Introspection:</span>
                    <Badge variant="error" size="sm">Enabled (__schema exposed)</Badge>
                  </li>
                  <li className="flex items-center justify-between">
                    <span className="text-text-secondary">Field Disclosure:</span>
                    <Badge variant="warning" size="sm">PII fields visible to unauth</Badge>
                  </li>
                </ul>
              </div>
            </div>
          </div>
        )}

        {activeTab === 'authz' && (
          <div className="space-y-4">
            <h2 className="text-base font-semibold text-text">Authorization Matrix (BOLA / BFLA / Cross-Tenant)</h2>
            <div className="space-y-3">
              <div className="p-4 border border-error/30 rounded-lg bg-error/5 flex justify-between items-start">
                <div>
                  <div className="font-semibold text-sm text-error">Broken Object Level Authorization (BOLA/IDOR)</div>
                  <div className="text-xs text-text-secondary mt-1 font-mono">
                    Endpoint: /api/v1/documents/doc_100 | Requester: user_b | Owner: user_a
                  </div>
                  <p className="text-xs text-text mt-2">
                    Principal 'user_b' successfully read private document owned by 'user_a'.
                  </p>
                </div>
                <Badge variant="error" size="sm">HIGH SEVERITY</Badge>
              </div>

              <div className="p-4 border border-error/30 rounded-lg bg-error/5 flex justify-between items-start">
                <div>
                  <div className="font-semibold text-sm text-error">Broken Function Level Authorization (BFLA)</div>
                  <div className="text-xs text-text-secondary mt-1 font-mono">
                    Endpoint: /api/v1/admin/users | Requester Role: MEMBER
                  </div>
                  <p className="text-xs text-text mt-2">
                    Non-privileged member token was permitted to query administrative user management route.
                  </p>
                </div>
                <Badge variant="error" size="sm">CRITICAL</Badge>
              </div>
            </div>
          </div>
        )}

        {activeTab === 'params' && (
          <div className="space-y-4">
            <h2 className="text-base font-semibold text-text">Parameter Catalog & Behavioral Influence</h2>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs text-text">
                <thead className="bg-surface-secondary text-text-secondary uppercase font-mono text-[10px]">
                  <tr>
                    <th className="py-2 px-3">Parameter</th>
                    <th className="py-2 px-3">Endpoint</th>
                    <th className="py-2 px-3">Classification</th>
                    <th className="py-2 px-3">Influence Score</th>
                    <th className="py-2 px-3">Impact Flags</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {parameters.map((p, i) => (
                    <tr key={i} className="hover:bg-surface-hover">
                      <td className="py-2 px-3 font-mono font-bold text-primary">{p.name}</td>
                      <td className="py-2 px-3 font-mono text-text-secondary">{p.endpoint}</td>
                      <td className="py-2 px-3">
                        <Badge variant="outline" size="sm">{p.classification}</Badge>
                      </td>
                      <td className="py-2 px-3 font-semibold">
                        {(p.influence_score * 100).toFixed(0)}%
                      </td>
                      <td className="py-2 px-3">
                        {p.influences_authz && <span className="mr-1 text-error text-[10px] font-bold">[AUTHZ]</span>}
                        {p.influences_redirect && <span className="mr-1 text-warning text-[10px] font-bold">[REDIRECT]</span>}
                        {p.influences_resource && <span className="mr-1 text-primary text-[10px] font-bold">[RESOURCE]</span>}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {activeTab === 'diff' && (
          <div className="space-y-4">
            <h2 className="text-base font-semibold text-text">Side-by-Side Differential Testing Workbench</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="text-xs font-semibold text-text-secondary block mb-1">Baseline Payload / Response</label>
                <textarea
                  className="w-full h-28 bg-surface-secondary border border-border rounded p-2 text-xs font-mono text-text"
                  value={diffInputs.baseBody}
                  onChange={(e) => setDiffInputs({ ...diffInputs, baseBody: e.target.value })}
                />
              </div>
              <div>
                <label className="text-xs font-semibold text-text-secondary block mb-1">Variant Payload / Response</label>
                <textarea
                  className="w-full h-28 bg-surface-secondary border border-border rounded p-2 text-xs font-mono text-text"
                  value={diffInputs.varBody}
                  onChange={(e) => setDiffInputs({ ...diffInputs, varBody: e.target.value })}
                />
              </div>
            </div>
            <button
              onClick={runAdHocDiff}
              className="px-4 py-2 bg-primary hover:bg-primary-hover text-white rounded text-xs font-semibold"
            >
              Execute Differential Analysis
            </button>

            {diffOutput && (
              <div className="mt-4 p-4 border border-border rounded bg-surface-secondary font-mono text-xs space-y-1">
                <div className="text-primary font-bold">Differential Outcome:</div>
                <div>Status Delta: {diffOutput.statusChanged ? 'Status changed' : 'No status change'}</div>
                <div>Auth Divergence: <span className="text-error font-bold">{diffOutput.authDivergence}</span></div>
                <div>Divergence Score: {(diffOutput.divergenceScore * 100).toFixed(0)}%</div>
                <div className="text-text-secondary">{diffOutput.summary}</div>
              </div>
            )}
          </div>
        )}

        {activeTab === 'queue' && (
          <div className="space-y-4">
            <h2 className="text-base font-semibold text-text">Prioritized Research Queue</h2>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs text-text">
                <thead className="bg-surface-secondary text-text-secondary uppercase font-mono text-[10px]">
                  <tr>
                    <th className="py-2 px-3">Score</th>
                    <th className="py-2 px-3">Type</th>
                    <th className="py-2 px-3">Target Endpoint</th>
                    <th className="py-2 px-3">Rationale</th>
                    <th className="py-2 px-3 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {queue.map((q, i) => (
                    <tr key={i} className="hover:bg-surface-hover">
                      <td className="py-2 px-3 font-bold text-primary">{q.score}</td>
                      <td className="py-2 px-3"><Badge variant="warning" size="sm">{q.type}</Badge></td>
                      <td className="py-2 px-3 font-mono">{q.target}</td>
                      <td className="py-2 px-3 text-text-secondary">{q.reason}</td>
                      <td className="py-2 px-3 text-right">
                        <button className="px-2 py-1 bg-surface-hover hover:bg-border text-text rounded text-[11px]">
                          Investigate
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {activeTab === 'validation' && (
          <div className="space-y-4">
            <h2 className="text-base font-semibold text-text">Controlled Validation & False-Positive Reduction</h2>
            <p className="text-xs text-text-secondary">
              Bounded validation tests using non-destructive safe payloads with strict pre-flight safety gates.
            </p>
            <div className="p-4 border border-border rounded bg-surface-secondary text-xs space-y-2">
              <div className="font-semibold text-text">Active Safety Checks:</div>
              <div className="text-success">✓ In-Scope Verification (Strict Policy)</div>
              <div className="text-success">✓ Non-Destructive Payload Verification</div>
              <div className="text-success">✓ Soft-404 / WAF Pattern Filter</div>
              <div className="text-success">✓ Zero-Differential Filter</div>
            </div>
          </div>
        )}

        {activeTab === 'burp_import' && (
          <BurpImportView activeProject={currentProject} />
        )}

        {activeTab === 'http_history' && (
          <HTTPHistoryView activeProject={currentProject} />
        )}

        {activeTab === 'finding_correlation' && (
          <FindingCorrelationView activeProject={currentProject} />
        )}

        {activeTab === 'nuclei_orchestration' && (
          <NucleiOrchestrationView activeProject={currentProject} />
        )}

        {activeTab === 'nuclei_results' && (
          <NucleiResultsView activeProject={currentProject} />
        )}

        {activeTab === 'adaptive_tools' && (
          <AdaptiveToolSelectionView activeProject={currentProject} />
        )}

        {activeTab === 'cross_tool' && (
          <CrossToolIntelligenceView activeProject={currentProject} />
        )}

        {activeTab === 'coverage_verification' && (
          <CoverageVerificationView activeProject={currentProject} />
        )}

        {activeTab === 'generation_certification' && (
          <GenerationCertificationView projectId={currentProject} />
        )}

        {activeTab === 'ai_research' && (
          <AIResearchCockpitView targetId={currentProject} />
        )}

        {activeTab === 'evidence_understanding' && (
          <EvidenceUnderstandingCockpitView targetId={currentProject} />
        )}

        {activeTab === 'research_correlation' && (
          <ResearchCorrelationCockpitView targetId={currentProject} />
        )}

        {activeTab === 'js_semantic' && (
          <JavaScriptSemanticCockpitView targetId={currentProject} />
        )}

        {activeTab === 'api_schema' && (
          <APISchemaCockpitView targetId={currentProject} />
        )}

        {activeTab === 'finding_triage' && (
          <FindingTriageCockpitView targetId={currentProject} />
        )}

        {activeTab === 'research_orchestration' && (
          <ResearchOrchestrationCockpitView targetId={currentProject} />
        )}

        {activeTab === 'adaptive_research' && (
          <AdaptiveResearchCockpitView targetId={currentProject} />
        )}

        {activeTab === 'research_knowledge' && (
          <ResearchKnowledgeCockpitView currentCaseId={currentProject || 'case-101'} />
        )}

        {activeTab === 'research_synthesis' && (
          <ResearchSynthesisCockpitView currentCaseId={currentProject || 'case-101'} />
        )}

        {activeTab === 'research_campaign' && (
          <ResearchCampaignCockpitView currentCampaignId={currentProject || 'camp-phase181-lead'} />
        )}

        {activeTab === 'research_portfolio' && (
          <ResearchPortfolioCockpitView currentPortfolioId={currentProject || 'port-auth-matrix'} />
        )}

        {activeTab === 'longitudinal_intelligence' && (
          <LongitudinalIntelligenceCockpitView currentTarget={currentProject || 'api.target-lab.internal'} />
        )}

        {activeTab === 'research_planning' && (
          <ResearchPlanningCockpitView currentTarget={currentProject || 'api.target-lab.internal'} />
        )}

        {activeTab === 'regression_detection' && (
          <RegressionDetectionCockpitView currentTarget={currentProject || 'api.target-lab.internal'} />
        )}

        {activeTab === 'dns_infrastructure_change' && (
          <DNSInfrastructureCockpitView currentTarget={currentProject || 'api.target-lab.internal'} />
        )}

        {activeTab === 'finding_regression' && (
          <FindingHistoryCockpitView currentTarget={currentProject || 'api.target-lab.internal'} />
        )}

        {activeTab === 'finding_recurrence' && (
          <FindingRecurrenceCockpitView currentTarget={currentProject || 'api.target-lab.internal'} />
        )}

        {activeTab === 'workflow_automation' && (
          <WorkflowAutomationCockpitView currentTarget={currentProject || 'api.target-lab.internal'} />
        )}

        {activeTab === 'continuous_intelligence' && (
          <ContinuousIntelligenceCockpitView currentTarget={currentProject || 'api.target-lab.internal'} />
        )}

        {activeTab === 'detection_research' && (
          <DetectionResearchCockpitView currentTarget={currentProject || 'api.target-lab.internal'} />
        )}

        {activeTab === 'custom_detector_sdk' && (
          <CustomDetectorCockpitView currentTarget={currentProject || 'api.target-lab.internal'} />
        )}

        {activeTab === 'detection_datasets' && (
          <DetectionDatasetCockpitView currentTarget={currentProject || 'api.target-lab.internal'} />
        )}

        {activeTab === 'automated_benchmark' && (
          <BenchmarkCockpitView currentTarget={currentProject || 'api.target-lab.internal'} />
        )}

        {activeTab === 'detector_regression' && (
          <RegressionCockpitView currentTarget={currentProject || 'api.target-lab.internal'} />
        )}

        {activeTab === 'detector_explainability' && (
          <ExplainabilityCockpitView currentTarget={currentProject || 'api.target-lab.internal'} />
        )}

        {activeTab === 'cross_detector_correlation' && (
          <CorrelationCockpitView currentTarget={currentProject || 'api.target-lab.internal'} />
        )}

        {activeTab === 'evidence_findings' && (
          <EvidenceFindingsCockpitView currentTarget={currentProject || 'api.target-lab.internal'} />
        )}

        {activeTab === 'controlled_validation' && (
          <ControlledValidationCockpitView currentTarget={currentProject || 'api.target-lab.internal'} />
        )}

        {activeTab === 'intelligence_core' && (
          <IntelligenceCoreCockpitView currentTarget={currentProject || 'api.target-lab.internal'} />
        )}



        {['authn', 'logic', 'js'].includes(activeTab) && (
          <div className="space-y-4 text-xs text-text">
            <h2 className="text-base font-semibold capitalize text-text">{activeTab} Research</h2>
            <p className="text-text-secondary">
              Empirical behavioral analysis module for {activeTab}. Live metrics and state transitions synced with research database.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
